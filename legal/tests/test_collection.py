import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import requests
from collect_guidance import extract_html
from collect_laws import amendment_date, hierarchy_for, norm_for, parse_archive
from common import Client, Skipped, digest, manifest, save_document


class ExtractionTests(unittest.TestCase):
    def test_antibot_200_is_rejected(self):
        with self.assertRaises(Skipped):
            extract_html(b"<html><title>Radware Page</title><main><h1>Wait</h1></main></html>")

    def test_shell_and_empty_pages_are_rejected(self):
        for content in (b"", b"<html>Enable JavaScript</html>", b"<main><h1>Opportunity card</h1></main>"):
            with self.subTest(content=content), self.assertRaises(ValueError):
                extract_html(content)

    def test_headings_faq_tables_and_german_preserved(self):
        content = ("<title>Opportunity card</title><main><nav>MENU</nav><h1>Chancenkarte</h1>"
                   "<h2>FAQ</h2><details><summary>Frage?</summary><p>" + "Grüße für Fachkräfte. " * 50 +
                   "</p></details><table><tr><td>€1,091</td></tr></table>"
                   "<script>SECRET</script><footer>FOOTER</footer></main>").encode("utf-8")
        title, html = extract_html(content)
        text = html.decode("utf-8")
        for kept in ("FAQ", "summary", "table", "Grüße", "€1,091"):
            self.assertIn(kept, text)
        for removed in ("MENU", "SECRET", "FOOTER"):
            self.assertNotIn(removed, text)

    def test_zip_schema_validation(self):
        for content in (b"not a zip", self.zip_xml(b"<html/>")):
            with self.assertRaises((ValueError, zipfile.BadZipFile)):
                parse_archive(content)

    @staticmethod
    def zip_xml(content):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as z:
            z.writestr("act.xml", content)
        return stream.getvalue()

    def test_missing_and_duplicate_norms_fail(self):
        root = ET.fromstring("<dokumente><norm><metadaten><enbez>§ 20a</enbez></metadaten><textdaten><text>" + "Text"*30 + "</text></textdaten></norm></dokumente>")
        self.assertIsNotNone(norm_for(root, "20a"))
        with self.assertRaises(ValueError):
            norm_for(root, "20b")
        root.append(root[0])
        with self.assertRaises(ValueError):
            norm_for(root, "20a")

    def test_dates_are_explicit_not_build_dates(self):
        meta = ET.fromstring("<metadaten><standangabe><standtyp>Stand</standtyp><standkommentar>zuletzt geändert durch Art. 5 G v. 22.10.2026 I Nr. 318</standkommentar></standangabe></metadaten>")
        self.assertEqual(amendment_date(meta), "2026-10-22")
        self.assertIsNone(amendment_date(ET.fromstring("<metadaten/>")))


class TransportTests(unittest.TestCase):
    def response(self, status=200, content=b"", url="https://digital.diplo.de/robots.txt"):
        r = requests.Response()
        r.status_code, r._content, r.url = status, content, url
        return r

    @patch("common.time.sleep")
    def test_single_line_robots_disallows(self, sleep):
        with tempfile.TemporaryDirectory() as temp:
            session = Mock()
            session.get.return_value = self.response(content=b"User-agent: * Disallow: /")
            client = Client(temp, session=session)
            with self.assertRaises(Skipped):
                client.get("https://digital.diplo.de/chancenkarte")
            self.assertEqual(session.get.call_count, 1)

    @patch("common.time.sleep")
    def test_transient_retries_bounded(self, sleep):
        session = Mock()
        session.get.return_value = self.response(status=503)
        client = Client(session=session)
        with self.assertRaises(requests.HTTPError):
            client.request("https://digital.diplo.de/robots.txt")
        self.assertEqual(session.get.call_count, 3)

    @patch("common.time.sleep")
    def test_permanent_error_not_retried(self, sleep):
        session = Mock()
        session.get.return_value = self.response(status=403)
        with self.assertRaises(requests.HTTPError):
            Client(session=session).request("https://digital.diplo.de/robots.txt")
        self.assertEqual(session.get.call_count, 1)

    @patch("common.time.sleep")
    def test_redirect_to_unreviewed_host_is_blocked(self, sleep):
        session = Mock()
        r = self.response(status=302)
        r.headers["Location"] = "https://example.com/"
        session.get.return_value = r
        with self.assertRaises(Skipped):
            Client(session=session).request("https://digital.diplo.de/robots.txt")
        self.assertEqual(session.get.call_count, 1)

    def test_repeatable_storage_and_duplicate_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            client = Client(temp)
            record = save_document(client, {"id": "one"}, b"German data", "xml", "laws")
            path = Path(temp) / record["path"]
            timestamp = path.stat().st_mtime_ns
            save_document(client, {"id": "one"}, b"German data", "xml", "laws")
            self.assertEqual(path.stat().st_mtime_ns, timestamp)
            other = save_document(client, {"id": "two"}, b"German data", "xml", "laws")
            result = manifest(client, "test", [record, other])
            self.assertEqual(result["documents"][1]["duplicate_of"], "one")
            self.assertEqual(record["sha256"], digest(path.read_bytes()))


class DatasetTests(unittest.TestCase):
    def test_committed_extracts_validate_without_optional_archives(self):
        from common import ROOT
        from validate import validate
        import shutil
        source = json.loads((ROOT / "data/manifests/phase1-latest.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "data/manifests/phase1-latest.json"
            target.parent.mkdir(parents=True)
            target.write_text(json.dumps(source), encoding="utf-8")
            for record in source["documents"]:
                if record["status"] == "success":
                    path = root / record["path"]
                    path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ROOT / record["path"], path)
            report = validate(root)
            self.assertEqual(report["integrity_issues"], [])
            self.assertEqual(report["statutory_documents_checked"], 13)
            self.assertEqual(report["archive_comparison"], "unavailable_for_some_sources")
            self.assertEqual(len(report["unavailable_provenance_artifacts"]), 4)

    def test_downloaded_dataset_integrity(self):
        from common import ROOT
        if not (ROOT / "data/manifests/phase1-latest.json").exists():
            self.skipTest("Run collection to enable real-data validation")
        from validate import validate
        report = validate()
        self.assertEqual(report["integrity_issues"], [])
        self.assertEqual(report["statutory_documents_checked"], 13)
        self.assertEqual(len(report["points_table_rows"]), 12)


if __name__ == "__main__":
    unittest.main()
