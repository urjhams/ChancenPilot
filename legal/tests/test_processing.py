import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import ROOT, digest
from process_legal import (REQUIRED, chunk_document, compact, deduplicate_chunks,
                           estimate_tokens, process, render, validate_chunks)
from process_guidance import guidance_sections


class ProcessingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((ROOT / "data/manifests/phase1-latest.json").read_text(encoding="utf-8"))
        cls.records = {r["id"]: r for r in cls.manifest["documents"] if r["status"] == "success"}

    def extract(self, name):
        record = self.records[name]
        return chunk_document(record, (ROOT / record["path"]).read_bytes())

    def test_correct_demo_paragraphs_and_nested_conditions(self):
        chunks = self.extract("aufenthg_2004-20a")
        self.assertEqual([c["_id"] for c in chunks], [f"aufenthg-20a-abs{i}" for i in range(1, 8)])
        work, requirements = chunks[1], chunks[3]
        self.assertEqual(work["section"], "§20a Abs. 2")
        self.assertEqual(work["paragraph_number"], "2")
        self.assertEqual(work["section_title"], "Chancenkarte; Verordnungsermächtigung")
        for phrase in ("höchstens 20 Stunden je Woche", "jeweils höchstens zwei Wochen", "a) qualifiziert", "b) auf eine Ausbildung", "c) geeignet"):
            self.assertIn(phrase, work["text"])
        self.assertIn("Lebensunterhalt gesichert", requirements["text"])
        self.assertNotIn("höchstens 20 Stunden", requirements["text"])
        self.assertIn("aa) die von dem Staat", requirements["text"])
        self.assertIn("bb) deren Erlangung", requirements["text"])

    def test_twenty_b_numbered_criteria_not_split(self):
        chunks = self.extract("aufenthg_2004-20b")
        self.assertEqual(len(chunks), 3)
        first = chunks[0]["text"]
        for i in range(1, 13):
            self.assertIn(f"\n{i}. ", first)
        self.assertIn("a) für die Feststellung", first)
        self.assertIn("b) für die Erteilung", first)
        self.assertIn("es sei denn", first)
        self.assertIn("keine Punkte nach Nummer 6", first)

    def test_alphanumeric_absatz_numbers_and_unnumbered_sections(self):
        chunks = self.extract("aufenthg_2004-2")
        self.assertEqual(len(chunks), 18)
        for paragraph in ("11a", "12a", "12b", "12c"):
            chunk = next(c for c in chunks if c["paragraph_number"] == paragraph)
            self.assertEqual(chunk["_id"], f"aufenthg-2-abs{paragraph}")
            self.assertEqual(chunk["section"], f"§2 Abs. {paragraph}")
        for section in ("18a", "18b"):
            chunk, = self.extract("aufenthg_2004-" + section)
            self.assertIsNone(chunk["paragraph_number"])
            self.assertEqual(chunk["_id"], "aufenthg-" + section)
            self.assertEqual(chunk["section"], "§" + section)

    def test_complete_table_and_threshold(self):
        chunk, = self.extract("aufenthg_2004-anlage")
        self.assertEqual(chunk["_id"], "aufenthg-anlage")
        self.assertEqual(chunk["chunk_kind"], "annex_table")
        table, = chunk["tables"]
        self.assertEqual(table["headers"], [["Merkmal nach § 20b Absatz 1 Nummer", "Punkte bei Erfüllung des Merkmals"]])
        expected = [[str(i), str(value)] for i, value in enumerate([4,3,2,1,1,3,2,1,2,1,1,1], 1)]
        self.assertEqual(table["rows"][:12], expected)
        self.assertEqual(table["rows"][12], ["Die Mindestpunktzahl beträgt sechs Punkte."])
        self.assertEqual(table["spans"], [{"row_index": 12, "cell_index": 0, "nameend": "col2", "namest": "col1"}])
        self.assertIn("Fundstelle: BGBl. 2023 I Nr. 217, S. 20", chunk["text"])

    def test_render_preserves_inline_tails_and_nested_numbering(self):
        node = ET.fromstring("<P>(1) Grüße für <I>Fachkräfte</I>, nur wenn <DL><DT>1.</DT><DD><LA>eins <DL><DT>a)</DT><DD>zwei</DD></DL>danach</LA></DD></DL>Ende.</P>")
        text = render(node)
        self.assertEqual(compact(text), compact("".join(node.itertext())))
        self.assertIn("Fachkräfte, nur wenn", text)
        self.assertIn("1. ", text)
        self.assertIn("a) ", text)
        self.assertIn("danach", text)

    def test_all_bodies_covered_without_act_boilerplate(self):
        for record in self.records.values():
            with self.subTest(id=record["id"]):
                raw = (ROOT / record["path"]).read_bytes()
                root = ET.fromstring(raw)
                norm = next(n for n in root.findall("norm") if n.get("doknr") == record["xml_doknr"])
                chunks = chunk_document(record, raw)
                self.assertEqual(compact("".join(c["text"] for c in chunks)), compact("".join(norm.find("textdaten/text/Content").itertext())))
                self.assertNotIn("Dieses Gesetz dient der Umsetzung", "".join(c["text"] for c in chunks))
                notes = norm.find("textdaten/fussnoten")
                if notes is not None and "".join(notes.itertext()).strip():
                    self.assertIn("Schwarzarbeitsbekämpfungsgesetz", chunks[-1]["source_notes"]["text"])

    def test_schema_encoding_source_and_provenance(self):
        all_chunks = []
        for record in self.records.values():
            for chunk in self.extract(record["id"]):
                self.assertTrue(set(REQUIRED) <= chunk.keys())
                self.assertEqual(chunk["url"], record["citation_url"])
                self.assertEqual(chunk["lang"], "de")
                self.assertEqual(chunk["retrieved_at"], record["retrieved_at"])
                self.assertEqual(chunk["provenance"]["sha256"], record["sha256"])
                self.assertIsNone(chunk["valid_from"])
                self.assertIsNone(chunk["text_en"])
                self.assertNotIn("embedding", chunk)
                self.assertTrue(chunk["text"].strip())
                self.assertNotIn("\ufffd", chunk["text"])
                encoded = json.dumps(chunk, ensure_ascii=False).encode("utf-8")
                self.assertEqual(json.loads(encoded), chunk)
                self.assertEqual(estimate_tokens(chunk["text"]), chunk["size"]["estimated_tokens"])
                all_chunks.append(chunk)
        validate_chunks(all_chunks)
        self.assertEqual(len(all_chunks), len({c["_id"] for c in all_chunks}))

    def test_duplicate_identity_removed_but_distinct_citations_retained(self):
        chunk = self.extract("aufenthg_2004-20a")[0]
        distinct = copy.deepcopy(chunk)
        distinct.update(_id="different-id", section="different citation")
        unique, removed, groups = deduplicate_chunks([chunk, copy.deepcopy(chunk), distinct])
        self.assertEqual(len(unique), 2)
        self.assertEqual(removed, [chunk["_id"]])
        self.assertEqual(groups, [[chunk["_id"], "different-id"]])
        distinct["_id"] = chunk["_id"]
        with self.assertRaises(ValueError):
            deduplicate_chunks([chunk, distinct])

    def test_input_hash_metadata_and_selected_norm_errors(self):
        record = self.records["aufenthg_2004-20a"]
        raw = (ROOT / record["path"]).read_bytes()
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            chunk_document(record, raw + b" ")
        for key in ("retrieved_at", "citation_url", "xml_doknr"):
            invalid = copy.deepcopy(record)
            invalid[key] = None
            with self.subTest(key=key), self.assertRaises(ValueError):
                chunk_document(invalid, raw)
        invalid = copy.deepcopy(record)
        invalid["citation_url"] = "https://www.gesetze-im-internet.de/aufenthg_2004/__20b.html"
        with self.assertRaises(ValueError):
            chunk_document(invalid, raw)
        invalid = copy.deepcopy(record)
        invalid["xml_doknr"] = "wrong"
        with self.assertRaises(ValueError):
            chunk_document(invalid, raw)

    def test_long_absatz_flagged_without_subdivision(self):
        record = self.records["aufenthg_2004-20b"]
        raw = (ROOT / record["path"]).read_bytes()
        chunks = chunk_document(record, raw, long_threshold=10)
        self.assertEqual(len(chunks), 3)
        self.assertIn("long_paragraph", chunks[0]["review_flags"])
        self.assertEqual(chunks[0]["text"], chunk_document(record, raw)[0]["text"])

    def test_missing_empty_corrupt_schema_output_rejected(self):
        chunk = self.extract("aufenthg_2004-20a")[0]
        for value in ("", "broken\ufffd", "nul\x00"):
            invalid = dict(chunk, text=value)
            with self.assertRaises(ValueError):
                validate_chunks([invalid])
        invalid = dict(chunk)
        del invalid["url"]
        with self.assertRaises(ValueError):
            validate_chunks([invalid])

    def test_full_pipeline_deterministic_offline_and_raw_unchanged(self):
        before = {p: digest(p.read_bytes()) for p in (ROOT / "data/raw").rglob("*") if p.is_file()}
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            with patch("socket.socket", side_effect=AssertionError("Phase 2 must remain offline")):
                report = process(output=out)
                first = {p.name: p.read_bytes() for p in out.iterdir()}
                process(output=out)
                self.assertEqual(first, {p.name: p.read_bytes() for p in out.iterdir()})
            self.assertEqual(report["total_chunks"], 63)
            self.assertEqual(report["input_documents"], 13)
            self.assertEqual(report["missing_required_metadata_fields"], 0)
            manifest = json.loads((out / "chunk_manifest.json").read_bytes())
            self.assertEqual(manifest["output"]["sha256"], digest((out / "legal_chunks.jsonl").read_bytes()))
        self.assertEqual(before, {p: digest(p.read_bytes()) for p in (ROOT / "data/raw").rglob("*") if p.is_file()})

    def test_duplicate_documents_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "data/manifests").mkdir(parents=True)
            record = self.records["aufenthg_2004-20a"]
            raw_path = root / record["path"]
            raw_path.parent.mkdir(parents=True)
            raw_path.write_bytes((ROOT / record["path"]).read_bytes())
            (root / "data/manifests/phase1-latest.json").write_text(json.dumps({"documents": [record, record]}), encoding="utf-8")
            report = process(root=root)
            self.assertEqual(report["input_documents"], 1)
            self.assertEqual(report["total_chunks"], 7)
            self.assertEqual(len(report["duplicate_documents_removed"]), 1)

    def test_output_cannot_overwrite_raw(self):
        with self.assertRaisesRegex(ValueError, "overwrite"):
            process(output=ROOT / "data/raw/laws")


class FutureGuidanceTests(unittest.TestCase):
    def test_headings_atomic_faq_and_table_and_boilerplate(self):
        fixture = "<main><nav>DROP</nav><h1>Fixture title</h1><h2>First</h2><details><summary>Question?</summary><p>Answer condition.</p></details><table><tr><th>Heading</th></tr><tr><td>Value</td></tr></table><h2>Second</h2><p>Separate sentence.</p><footer>DROP</footer></main>"
        chunks = guidance_sections(fixture)
        self.assertEqual(len(chunks), 2)
        self.assertEqual(chunks[0]["heading_path"], ["Fixture title", "First"])
        self.assertIn("Question? Answer condition.", chunks[0]["text"])
        self.assertEqual(chunks[0]["tables"], [{"rows": [["Heading"], ["Value"]]}])
        self.assertNotIn("Separate sentence", chunks[0]["text"])
        self.assertNotIn("DROP", "".join(c["text"] for c in chunks))

    def test_near_target_with_oversize_blocks_intact(self):
        blocks = ["Sentence " * 100, "Last sentence. " * 200, "Conclusion."]
        fixture = "<main><h1>Fixture</h1>" + "".join(f"<p>{b}</p>" for b in blocks) + "</main>"
        chunks = guidance_sections(fixture, target_tokens=400)
        self.assertEqual(len(chunks), 3)
        self.assertIn("Last sentence. " * 199 + "Last sentence.", chunks[1]["text"])
        self.assertIn("oversized_guidance_block", chunks[1]["review_flags"])
        self.assertEqual(chunks, guidance_sections(fixture, target_tokens=400))


if __name__ == "__main__":
    unittest.main()
