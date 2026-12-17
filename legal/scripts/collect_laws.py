"""Download official XML packages and retain complete scoped norms, never chunks."""
import io
from datetime import date
import logging
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from common import Client, ROOT, digest, json_bytes, manifest, metadata, now, outcome, save_document, write

ACTS = {
    "aufenthg_2004": ("AufenthG", ["16d", "18", "18a", "18b", "20a", "20b", "81a", "18g", "2", "anlage"]),
    "beschv_2013": ("BeschV", ["2a", "8", "36"]),
}


def parse_archive(content):
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        files = [f for f in archive.infolist() if f.filename.endswith(".xml")]
        if len(files) != 1 or files[0].file_size > 30_000_000:
            raise ValueError("Expected one bounded XML document in official ZIP")
        xml = archive.read(files[0])
    root = ET.fromstring(xml)  # stdlib does not load the remote DTD.
    if root.tag != "dokumente" or not root.findall("norm"):
        raise ValueError("Unexpected official XML schema")
    return xml, root


def norm_for(root, section):
    target = "Anlage" if section == "anlage" else "§ " + section
    matches = [n for n in root.findall("norm")
               if n.findtext("metadaten/enbez", "").strip() == target]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one {target}; found {len(matches)}")
    norm = matches[0]
    text = norm.find("textdaten/text")
    if text is None or len("".join(text.itertext()).strip()) < 80:
        raise ValueError("Missing or truncated statutory text: " + target)
    if section == "anlage" and not norm.findall(".//table"):
        raise ValueError("Points annex has no table")
    return norm


def amendment_date(meta):
    for item in meta.findall("standangabe"):
        if item.findtext("standtyp") == "Stand":
            match = re.search(r"\bv\.\s*(\d{1,2})\.(\d{1,2})\.(\d{4})", item.findtext("standkommentar", ""))
            if match:
                day, month, year = map(int, match.groups())
                return date(year, month, day).isoformat()
    return None


def hierarchy_for(root, selected):
    headings = []
    for node in root.findall("norm"):
        if node is selected:
            return headings
        heading = node.find("metadaten/gliederungseinheit")
        if heading is not None:
            code = heading.findtext("gliederungskennzahl", "")
            headings = [n for n in headings if code.startswith(n.findtext("metadaten/gliederungseinheit/gliederungskennzahl", "!"))]
            headings.append(node)
    return headings


def collect(client):
    rows = []
    for act, (source, sections) in ACTS.items():
        base = f"https://www.gesetze-im-internet.de/{act}/"
        records = [metadata(f"{act}-{s}", source, None,
                            base + ("anlage.html" if s == "anlage" else f"__{s}.html"),
                            "de", "Anlage" if s == "anlage" else "§ " + s) for s in sections]
        try:
            index = client.get(base + "index.html")
            soup = BeautifulSoup(index.content, "html.parser")
            link = next((a["href"] for a in soup.select("a[href]") if a["href"].endswith("xml.zip")), None)
            if not link:
                raise ValueError("Official XML link absent from act index")
            response = client.get(urljoin(index.url, link))
            retrieved = now()
            xml, root = parse_archive(response.content)
            archive_path = f"data/raw/laws/archives/{act}-{digest(response.content)[:16]}.zip"
            write(client.root / archive_path, response.content)
            xml_path = f"data/raw/laws/archives/{act}-{digest(xml)[:16]}.xml"
            write(client.root / xml_path, xml)
            act_meta = root.find("norm/metadaten")
            amendment = ["".join(e.itertext()) for e in act_meta.findall("standangabe")]
            for record, section in zip(records, sections):
                try:
                    norm = norm_for(root, section)
                    title_node = norm.find("metadaten/titel")
                    record.update(title=source + " " + record["legal_section"] + " " + ("".join(title_node.itertext()) if title_node is not None else ""),
                                  final_url=response.url, retrieved_at=retrieved,
                                  execution_date=act_meta.findtext("ausfertigung-datum"),
                                  amendment_date=amendment_date(act_meta),
                                  amendment_date_scope="act-level, not individual norm validity",
                                  amendment_information=amendment, xml_builddate=root.get("builddate"),
                                  xml_doknr=norm.get("doknr"), archive_path=archive_path,
                                  archive_sha256=digest(response.content), full_xml_path=xml_path,
                                  full_xml_sha256=digest(xml),
                                  citation_url=record["original_url"])
                    record["entrypoint_url"] = base + "index.html"
                    record["original_url"] = urljoin(index.url, link)
                    # Preserve the full act-level header and norm, including hierarchy,
                    # numbering, lists, tables, tails, and footnotes. No text shortening.
                    document = ET.Element("dokumente", root.attrib)
                    document.append(root.find("norm"))
                    headings = hierarchy_for(root, norm)
                    record["legal_hierarchy"] = [" ".join(n.find("metadaten/gliederungseinheit").itertext()) for n in headings]
                    document.extend(headings)
                    document.append(norm)
                    content = ET.tostring(document, encoding="utf-8", xml_declaration=True)
                    text = " ".join(norm.itertext())
                    record["cross_references"] = sorted(set(re.findall(r"§{1,2}\s*\d+[a-z]*", text)))
                    record["table_count"] = len(norm.findall(".//table"))
                    rows.append(save_document(client, record, content, "xml", "laws"))
                except Exception as exc:
                    rows.append(outcome(record, exc))
        except Exception as exc:
            rows.extend(outcome(record, exc) for record in records)
    return rows


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    client = Client()
    result = manifest(client, "laws", collect(client))
    print(result["counts"])
    raise SystemExit(bool(result["counts"]["failed"] or result["counts"]["skipped"]))
