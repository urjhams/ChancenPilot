"""Offline Phase 2: preserve complete statutory Absätze as citation-ready JSONL."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime
import json
import math
from pathlib import Path
import re
from statistics import mean
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from common import ROOT, digest, json_bytes, write

VERSION = "phase2-v1"
TOKEN_METHOD = "ceil(UTF-8 text bytes / 4); heuristic, not a model tokenizer"
REQUIRED = ("_id", "source", "section", "lang", "text", "text_en", "url", "valid_from")
SOURCE_SLUGS = {"AufenthG": "aufenthg", "BeschV": "beschv"}


def normalize(text):
    """Normalize layout whitespace only, retaining explicit block/list boundaries."""
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def estimate_tokens(text):
    return math.ceil(len(text.encode("utf-8")) / 4)


def render(node):
    """Render XML mixed content without fusing list labels or losing inline tails."""
    if node.tag == "BR":
        return "\n"
    if node.tag == "row":
        return "\t".join(render(cell) for cell in node) + "\n"
    text = node.text or ""
    for child in node:
        text += render(child) + (child.tail or "")
    if node.tag == "DT":
        return "\n" + text + " "
    if node.tag == "DD":
        return text + "\n"
    if node.tag in {"P", "Title", "DL", "table", "thead", "tbody"}:
        return "\n" + text + "\n"
    return text


def compact(text):
    return re.sub(r"\s+", "", text)


def tables_in(element):
    tables = []
    for table in element.findall(".//table"):
        headers = [[normalize(render(e)) for e in row.findall("entry")]
                   for row in table.findall(".//thead/row")]
        body = table.findall(".//tbody/row")
        rows = [[normalize(render(e)) for e in row.findall("entry")] for row in body]
        spans = [{"row_index": i, "cell_index": j, **{k: v for k, v in cell.attrib.items()
                  if k in {"namest", "nameend", "morerows"}}}
                 for i, row in enumerate(body) for j, cell in enumerate(row.findall("entry"))
                 if any(k in cell.attrib for k in ("namest", "nameend", "morerows"))]
        tables.append({"headers": headers, "rows": rows, "spans": spans})
    return tables


def scoped_path(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to((root / "data/raw/laws").resolve()) or "archives" in path.parts:
        raise ValueError("Processing only accepts manifest-selected norm extracts, not archives")
    return path


def check_record(record):
    for key in ("id", "source_name", "legal_section", "language", "retrieved_at", "sha256",
                "path", "citation_url", "xml_doknr", "original_url", "final_url"):
        if not record.get(key):
            raise ValueError(f"Missing required source metadata {key}: {record.get('id')}")
    if record["source_name"] not in SOURCE_SLUGS or record["language"] != "de":
        raise ValueError("Unreviewed statutory source/language")
    url = urlsplit(record["citation_url"])
    section = record["legal_section"].replace(" ", "")
    suffix = "anlage.html" if section == "Anlage" else f"__{section.removeprefix('§')}.html"
    act = "aufenthg_2004" if record["source_name"] == "AufenthG" else "beschv_2013"
    if url.scheme != "https" or url.netloc != "www.gesetze-im-internet.de" or url.path != f"/{act}/{suffix}":
        raise ValueError("Citation URL disagrees with source section")
    timestamp = datetime.fromisoformat(record["retrieved_at"])
    if timestamp.tzinfo is None:
        raise ValueError("Source retrieval timestamp must include timezone")


def chunk_document(record, raw, long_threshold=800):
    check_record(record)
    if digest(raw) != record["sha256"]:
        raise ValueError("Input content hash mismatch: " + record["id"])
    raw.decode("utf-8", errors="strict")
    root = ET.fromstring(raw)
    matches = [n for n in root.findall("norm") if n.get("doknr") == record["xml_doknr"]]
    if len(matches) != 1:
        raise ValueError("Selected norm is missing or ambiguous: " + record["id"])
    norm = matches[0]
    enbez = norm.findtext("metadaten/enbez", "").strip()
    if enbez != record["legal_section"]:
        raise ValueError("Norm section disagrees with manifest")
    content = norm.find("textdaten/text/Content")
    if content is None or not len(content):
        raise ValueError("Selected norm contains no legal body")
    title = norm.find("metadaten/titel")
    section_title = normalize(render(title)) if title is not None else None
    if not section_title:
        raise ValueError("Selected norm contains no section title")
    notes_node = norm.find("textdaten/fussnoten")
    notes = normalize(render(notes_node)) if notes_node is not None else ""
    slug = SOURCE_SLUGS[record["source_name"]]
    section_number = enbez.removeprefix("§").strip() if enbez != "Anlage" else None
    base_id = f"{slug}-{section_number or 'anlage'}"

    # Only direct body P elements are Absatz candidates. Nested P/DT/DD are
    # retained inside their owning Absatz and never become independent chunks.
    if enbez == "Anlage":
        groups = [(None, [content], "annex_table")]
    else:
        groups = []
        for node in content:
            if node.tag != "P":
                raise ValueError("Unrecognized statutory body block; review before processing")
            text = normalize(render(node))
            match = re.match(r"^\((\d+[a-z]?)\)\s", text)
            if match:
                groups.append((match[1], [node], "paragraph"))
            elif groups:
                # Extra layout blocks belong to the preceding numbered Absatz.
                groups[-1][1].append(node)
            elif len(content) == 1:
                groups.append((None, [node], "unnumbered_section"))
            else:
                raise ValueError("Ambiguous unnumbered statutory body; manual review required")
    chunks = []
    numbers = set()
    for paragraph, nodes, kind in groups:
        if paragraph in numbers:
            raise ValueError("Duplicate paragraph number within a norm")
        numbers.add(paragraph)
        text = normalize("\n".join(render(n) for n in nodes))
        original = "".join("".join(n.itertext()) for n in nodes)
        if compact(text) != compact(original):
            raise ValueError("Rendering changed source wording")
        tables = [t for n in nodes for t in tables_in(n)]
        if kind == "annex_table" and not tables:
            raise ValueError("Annex must contain its complete table")
        label = enbez.replace("§ ", "§")
        if paragraph is not None:
            label += " Abs. " + paragraph
        provenance_keys = ("id", "title", "source_name", "language", "path", "sha256", "original_url", "final_url", "retrieved_at",
                           "xml_doknr", "full_xml_path", "full_xml_sha256", "archive_path",
                           "archive_sha256", "amendment_information", "amendment_date",
                           "amendment_date_scope", "execution_date", "publication_date", "xml_builddate")
        chunks.append({
            "_id": base_id + (f"-abs{paragraph}" if paragraph is not None else ""),
            "source": record["source_name"], "section": label, "lang": "de",
            "text": text, "text_en": None, "url": record["citation_url"],
            # Only carry forward verified validity, never act dates or retrieval time.
            "valid_from": record.get("valid_from"),
            "section_number": section_number, "paragraph_number": paragraph,
            "section_title": section_title, "chunk_kind": kind,
            "legal_hierarchy": record.get("legal_hierarchy", []),
            "retrieved_at": record["retrieved_at"],
            "source_notes": {"scope": "whole norm; editorial notes, not paragraph text", "text": notes} if notes else None,
            "tables": tables, "text_sha256": digest(text.encode("utf-8")),
            "size": {"characters": len(text), "utf8_bytes": len(text.encode("utf-8")),
                     "estimated_tokens": estimate_tokens(text)},
            "review_flags": ["long_paragraph"] if paragraph is not None and estimate_tokens(text) > long_threshold else [],
            "provenance": {k: record.get(k) for k in provenance_keys},
        })
    # Coverage invariant: every character of the selected body remains present.
    if compact("".join(c["text"] for c in chunks)) != compact("".join(content.itertext())):
        raise ValueError("Paragraph extraction dropped or reordered statutory text")
    return chunks


def deduplicate_chunks(chunks):
    unique = {}
    removed = []
    hashes = defaultdict(list)
    for chunk in chunks:
        key = chunk["_id"]
        if key in unique:
            if chunk != unique[key]:
                raise ValueError("Conflicting chunks for deterministic ID " + key)
            removed.append(key)
            continue
        unique[key] = chunk
        hashes[chunk["text_sha256"]].append(key)
    # Same text at distinct citations is retained, not collapsed.
    groups = [ids for _, ids in sorted(hashes.items()) if len(ids) > 1]
    return list(unique.values()), removed, groups


def validate_chunks(chunks):
    ids = set()
    for chunk in chunks:
        if any(key not in chunk for key in REQUIRED):
            raise ValueError("Missing PRD schema fields")
        if chunk["_id"] in ids:
            raise ValueError("Duplicate output ID")
        ids.add(chunk["_id"])
        if not chunk["text"].strip() or "\ufffd" in chunk["text"] or "\x00" in chunk["text"]:
            raise ValueError("Empty or corrupted output chunk")
        if chunk["text_en"] is not None or "embedding" in chunk:
            raise ValueError("Phase 2 output must not have translations or embeddings")
        if chunk["valid_from"] is not None:
            datetime.strptime(chunk["valid_from"], "%Y-%m-%d")


def stats(values):
    return {"min": min(values), "max": max(values), "average": round(mean(values), 2), "total": sum(values)}


def process(root=ROOT, output=None, long_threshold=800):
    root = Path(root).resolve()
    output = Path(output).resolve() if output is not None else root / "data/processed"
    # --output must never overwrite collection inputs or Phase 1 metadata.
    if output == root or output.is_relative_to(root / "data/raw") or output.is_relative_to(root / "data/manifests") or output.is_relative_to(root / "data/access"):
        raise ValueError("Output cannot overwrite source data")
    if long_threshold < 1:
        raise ValueError("Long-paragraph threshold must be positive")
    manifest_path = root / "data/manifests/phase1-latest.json"
    manifest_raw = manifest_path.read_bytes()
    source_manifest = json.loads(manifest_raw)
    records = sorted((r for r in source_manifest["documents"] if r["status"] == "success"), key=lambda r: r["id"])
    if not records:
        raise ValueError("No accepted input documents")
    chunks, inputs, removed_documents = [], [], []
    identities = {}
    document_hashes = defaultdict(list)
    for record in records:
        if record["content_format"] != "xml":
            raise ValueError("Phase 2 run accepts statutory XML only; future guidance uses process_guidance.py")
        check_record(record)
        raw = scoped_path(root, record["path"]).read_bytes()
        if digest(raw) != record["sha256"]:
            raise ValueError("Input content hash mismatch: " + record["id"])
        identity = (record["source_name"], record["xml_doknr"], record["citation_url"])
        if identity in identities:
            previous = identities[identity]
            if previous != record:
                raise ValueError("Conflicting metadata/content for repeated source identity")
            removed_documents.append({"id": record["id"], "reason": "identical repeated source record"})
            continue
        identities[identity] = record
        document_hashes[record["sha256"]].append(record["id"])
        generated = chunk_document(record, raw, long_threshold)
        chunks.extend(generated)
        inputs.append({"id": record["id"], "path": record["path"], "sha256": record["sha256"],
                       "chunk_ids": [c["_id"] for c in generated]})
    chunks, removed_chunks, text_groups = deduplicate_chunks(chunks)
    validate_chunks(chunks)
    data = b"".join((json.dumps(c, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8") for c in chunks)
    policy = {"version": VERSION, "token_estimation": TOKEN_METHOD,
              "long_paragraph_threshold_estimated_tokens": long_threshold,
              "statutory_splitting": "one complete Absatz; unnumbered sections have no invented Absatz; one complete annex",
              "guidance_target_estimated_tokens": 400}
    manifest = {"phase": 2, "policy": policy, "source_manifest_sha256": digest(manifest_raw),
                "processor_sha256": digest(Path(__file__).read_bytes()), "inputs": inputs,
                "output": {"path": "legal_chunks.jsonl", "sha256": digest(data), "size_bytes": len(data), "chunks": len(chunks)},
                "chunks": [{"id": c["_id"], "source_document_id": c["provenance"]["id"],
                            "text_sha256": c["text_sha256"], "size": c["size"]} for c in chunks]}
    count_sections = Counter(f"{c['source']} {c['section'].split(' Abs.')[0]}" for c in chunks)
    examples = {c["_id"]: c for c in chunks if c["_id"] in {"aufenthg-20a-abs1", "aufenthg-20a-abs2", "aufenthg-anlage"}}
    report = {"phase": 2, "policy": policy, "input_manifest_success_records": len(records),
              "input_documents": len(inputs), "total_chunks": len(chunks),
              "chunks_per_source": dict(sorted(Counter(c["source"] for c in chunks).items())),
              "chunks_per_section": dict(sorted(count_sections.items())),
              "chunk_sizes": {key: stats([c["size"][key] for c in chunks]) for key in ("characters", "utf8_bytes", "estimated_tokens")},
              "duplicate_documents_removed": removed_documents, "duplicate_chunks_removed": removed_chunks,
              "identical_document_content_groups_retained": [ids for _, ids in sorted(document_hashes.items()) if len(ids) > 1],
              "identical_chunk_text_groups_retained": text_groups,
              "missing_required_metadata_fields": 0,
              "expected_null_fields": {key: sum(c[key] is None for c in chunks) for key in ("text_en", "valid_from", "paragraph_number")},
              "unknown_source_metadata": {key: sum(r.get(key) is None for r in identities.values()) for key in ("publication_date", "valid_from", "amendment_date")},
              "flagged_long_paragraphs": [{"id": c["_id"], "estimated_tokens": c["size"]["estimated_tokens"]} for c in chunks if c["review_flags"]],
              "validation": {"schema": "passed", "source_wording_and_coverage": "passed", "input_hashes": "passed"},
              "accepted_missing_sources": [{"id": r["id"], "reason": r.get("error")} for r in source_manifest["documents"] if r["status"] != "success"],
              "limitations": ["Statutory MVP subset only; four guidance gaps accepted for Phase 2",
                              "Token counts are byte-based estimates, not Voyage tokenization",
                              "Long paragraphs are flagged and never subdivided automatically",
                              "No verified translations or individual validity dates available",
                              "No embeddings, indexes, database connection or retrieval evaluation"],
              "prd_errata": [{"topic": "employment permissions", "incorrect_sample": "aufenthg-20a-abs4", "correct_chunk": "aufenthg-20a-abs2", "reference": "§20a Abs. 2"}],
              "representative_documents": list(examples.values()), "ready_for_phase3_review": True}
    # All parsing and validation finish before writing the three derived outputs.
    write(output / "legal_chunks.jsonl", data)
    write(output / "chunk_manifest.json", json_bytes(manifest))
    write(output / "chunking_report.json", json_bytes(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--long-paragraph-tokens", type=int, default=800)
    args = parser.parse_args()
    try:
        report = process(args.data_root, args.output, args.long_paragraph_tokens)
    except (ValueError, KeyError, OSError, ET.ParseError) as exc:
        parser.exit(1, f"Phase 2 processing failed: {exc}\n")
    print(json.dumps({k: report[k] for k in ("input_documents", "total_chunks", "chunks_per_source", "chunk_sizes", "flagged_long_paragraphs")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
