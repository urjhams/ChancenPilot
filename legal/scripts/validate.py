"""Offline integrity/coverage validation of the latest Phase 1 manifest."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from collect_laws import ACTS, norm_for
from common import ROOT, digest, json_bytes, write


def validate(root=ROOT):
    manifest = json.loads((root / "data/manifests/phase1-latest.json").read_text(encoding="utf-8"))
    rows = manifest["documents"]
    issues = []
    by_id = {r["id"]: r for r in rows}
    checked = 0
    unavailable_archives = set()
    points = None
    for act, (_, sections) in ACTS.items():
        for section in sections:
            row = by_id.get(f"{act}-{section}")
            if not row or row["status"] != "success":
                issues.append(f"Missing statutory document {act}-{section}")
                continue
            data = (root / row["path"]).read_bytes()
            archive = root / row["full_xml_path"]
            if digest(data) != row["sha256"] or len(data) != row["size_bytes"]:
                issues.append("Content hash/size mismatch: " + row["id"])
            saved = ET.fromstring(data)
            saved_norm = norm_for(saved, section)
            if archive.exists():
                if digest(archive.read_bytes()) != row["full_xml_sha256"]:
                    issues.append("Full XML hash mismatch: " + row["id"])
                original_norm = norm_for(ET.parse(archive).getroot(), section)
                if ET.tostring(original_norm) != ET.tostring(saved_norm):
                    issues.append("Norm structure/text differs from original: " + row["id"])
            else:
                unavailable_archives.add(row["full_xml_path"])
            zip_path = root / row["archive_path"]
            if zip_path.exists():
                if digest(zip_path.read_bytes()) != row["archive_sha256"]:
                    issues.append("ZIP hash mismatch: " + row["id"])
            else:
                unavailable_archives.add(row["archive_path"])
            if "\ufffd" in data.decode("utf-8"):
                issues.append("Unicode replacement character: " + row["id"])
            if section == "anlage":
                table_rows = saved_norm.findall(".//tbody/row")
                pairs = [["".join(e.itertext()).strip() for e in r.findall("entry")] for r in table_rows]
                points = [p for p in pairs if len(p) == 2]
                expected = [[str(i), str(v)] for i, v in enumerate([4,3,2,1,1,3,2,1,2,1,1,1], 1)]
                if points != expected or "Die Mindestpunktzahl beträgt sechs Punkte." not in "".join(saved_norm.itertext()):
                    issues.append("Official points table/threshold differs from PRD expectation")
            checked += 1
    success = [r for r in rows if r["status"] == "success"]
    for row in success:
        for key in ("id", "source_name", "title", "original_url", "final_url", "language", "retrieved_at", "content_format", "sha256"):
            if not row.get(key):
                issues.append(f"Missing {key}: {row['id']}")
    result = {"statutory_documents_checked": checked, "integrity_issues": issues,
              "archive_comparison": "unavailable_for_some_sources" if unavailable_archives else "performed",
              "unavailable_provenance_artifacts": sorted(unavailable_archives),
              "points_table_rows": points,
              "counts": manifest["counts"], "document_bytes": manifest["document_bytes"],
              "raw_artifact_bytes": sum(p.stat().st_size for p in (root / "data/raw").rglob("*") if p.is_file()),
              "gaps": [{"id": r["id"], "status": r["status"], "reason": r.get("error")} for r in rows if r["status"] != "success"],
              "ready_for_phase2": not issues and all(r["status"] == "success" for r in rows)}
    write(root / "data/manifests/validation-latest.json", json_bytes(result))
    return result


if __name__ == "__main__":
    result = validate()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(bool(result["integrity_issues"] or not result["ready_for_phase2"]))
