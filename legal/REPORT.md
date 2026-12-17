# Phase 2 processing report

## GitHub handoff verification

The accepted MVP remains 63 chunks from 13 source extracts. Git includes only
the current extracts/manifests, processed outputs, access evidence, documentation,
scripts, tests and dependencies. Credentials, `.env` files, caches, full-act
transport archives, obsolete extracts and timestamped manifest history are
excluded. Original local raw files are retained unchanged.

The full test suite now contains **29 tests**: the original 28 plus a fresh-clone
validation case that uses only committed extracts and explicitly reports four
unavailable optional archive artifacts. Full comparisons still run when those
archives exist locally; absent archives are never reported as verified. This is
packaging support for the accepted corpus, not Phase 3 work. Reproduction from a
fresh clone and archive regeneration instructions are in `README.md`.

Before committing, all 29 tests passed both in the working tree and in an export
of the exact staged files with a newly created virtual environment and freshly
installed documented dependencies. The archive-free staged export reproduced
all three processed files byte-for-byte. The staged-file audit confirmed 63
unique chunks, 13 selected extracts, legal-only paths and no matches for the
credential patterns checked. No credentials or `.env` files were included.

The Phase 1/2 results and original 28-test run below are historical processing
results; the dataset and its chunking policy have not changed.

Run date: 2026-12-17. Phase 2 is complete for the **13-document statutory MVP
subset accepted by the user**. The four guidance gaps remain documented and
are not blockers for this phase. No additional collection occurred. Raw data,
the original PRD, and Engineers A/C's components were unchanged.

## Actual processing result

| Measure | Result |
| --- | ---: |
| Input documents | 13 |
| Generated independent chunks | 63 |
| AufenthG chunks | 54 |
| BeschV chunks | 9 |
| Duplicate documents removed | 0 |
| Duplicate chunks removed | 0 |
| Identical text at distinct citations found | 0 |
| Missing mandatory metadata fields | 0 |
| JSONL output bytes, including metadata | 168,982 |

| Statutory section | Chunks |
| --- | ---: |
| AufenthG §2 | 18 |
| AufenthG §16d | 6 |
| AufenthG §18 | 5 |
| AufenthG §18a | 1 |
| AufenthG §18b | 1 |
| AufenthG §18g | 7 |
| AufenthG §20a | 7 |
| AufenthG §20b | 3 |
| AufenthG §81a | 5 |
| AufenthG Anlage | 1 |
| BeschV §2a | 2 |
| BeschV §8 | 3 |
| BeschV §36 | 4 |

| Text size measure | Minimum | Maximum | Average | Total |
| --- | ---: | ---: | ---: | ---: |
| Characters | 65 | 3,734 | 730.52 | 46,023 |
| UTF-8 bytes | 67 | 3,809 | 744.11 | 46,879 |
| Estimated tokens | 17 | 953 | 186.38 | 11,742 |

Token estimation is **ceil(UTF-8 text bytes / 4)**. This is a reproducible
heuristic, not a Voyage tokenizer count or context-limit guarantee. The one
paragraph above the default 800-token review threshold is **§16d(3)**:
3,734 characters, 3,809 UTF-8 bytes, 953 estimated tokens. It is flagged and
retained whole; no subdivision was introduced.

Output files are `data/processed/legal_chunks.jsonl`,
`data/processed/chunk_manifest.json`, and
`data/processed/chunking_report.json`. All output bytes are deterministic for
unchanged inputs, processor and settings. The manifest binds the output hash
to the input manifest, selected raw hashes, processor hash and chunk IDs.

## Schema and preservation decisions

One chunk is emitted per numbered Absatz. Lettered paragraphs such as §2(11a)
are preserved. §§18a and 18b have no printed Absatz numbering, so each remains
one section chunk with null `paragraph_number`; no artificial Absatz 1 exists.
The annex remains one coherent chunk, including the Fundstelle, table headings,
all 12 allocation rows and the six-point threshold; the threshold's spanning
cell is represented in structured table metadata.

All 63 chunks have German `text`, official HTML section URLs, title/paragraph
references and original source retrieval metadata. `text_en` and `valid_from`
are intentionally null in all 63 chunks. At source-document level, publication
dates and individual validity dates remain unknown for all 13 inputs; act-level
amendment dates are present for all 13. These expected unknowns are not missing
mandatory metadata. Three chunks have null paragraph numbers (two unnumbered
sections and the annex). Source editorial notes, including BeschV §36's note,
remain in scoped metadata, without being mistaken for operative paragraph text.

No translations, embeddings, placeholder vectors, database connections, search
indexes or `legal_search()` were added. The original German is preserved for a
later multilingual embedding model; English-query retrieval has not been tested.

## Validation and tests

Actual command: `python -X utf8 -m unittest discover -s legal/tests -v`.
**28 tests passed**: the original 12 plus 16 processing/extension tests.
Coverage includes source/paragraph extraction, nested clauses, lettered Absatz
numbers, unnumbered sections, correct demo citations, UTF-8 and inline text tails,
complete points table/spans, metadata/schema and empty/corrupted input rejection,
exact duplicate removal versus retention of legally distinct citations,
long-paragraph flags, blocked raw-output paths and full-run reproducibility.

Every selected body's non-whitespace text sequence is compared against all its
emitted paragraphs; input hashes must match. Tests verify that all raw files
retain their original hashes. The integration test disables socket creation and
compares all three generated files byte-for-byte across two runs.

The §20a work-permission chunk is **`aufenthg-20a-abs2` / §20a Abs. 2**, including
both numbered permissions and the a)–c) trial-work conditions. §20a(4) remains
the distinct prerequisites paragraph. See [PRD_ERRATA.md](PRD_ERRATA.md);
the original PRD has not been edited. §20b(1) retains its 12 numbered criteria,
nested alternatives and concluding exception in one chunk.

## Reproduce Phase 2 only

From `ChancenPilot`, using Python with `legal/requirements.txt` already installed:

```powershell
python -X utf8 legal/scripts/process_legal.py
python -X utf8 -m unittest discover -s legal/tests -v
```

Both commands return zero. No network, MongoDB credentials or Voyage key are
needed. See README for the optional virtual environment and output parameters.
Do not rerun collection to reproduce Phase 2.

## Limitations and review status

The four missing government guidance sources, associated reuse/access limits,
and the lack of reusable current financial guidance remain as in Phase 1 below.
They were explicitly accepted for this hackathon processing phase. Full-act
archives remain provenance only; unrelated provisions and act preambles were
not ingested. BeschV selection remains the documented Phase 1 scope assumption.
Future guidance has a fixture-tested heading/block processing interface near
400 estimated tokens, but no real guidance is present or claimed validated.
Long-paragraph subdivision, actual model tokenization and retrieval quality
remain later decisions. The statutory MVP output is **ready for Phase 3 review**;
Phase 3 has not begun and requires separate user approval.

## Three representative actual output documents

The following are complete emitted JSON documents, including provenance and
table metadata, copied from the generated output without truncation. They also
appear in `chunking_report.json` under `representative_documents`.

```json
{
  "_id": "aufenthg-20a-abs1",
  "source": "AufenthG",
  "section": "§20a Abs. 1",
  "lang": "de",
  "text": "(1) Eine Chancenkarte ist eine Aufenthaltserlaubnis zur Suche nach einer Erwerbstätigkeit oder nach Maßnahmen zur Anerkennung ausländischer Berufsqualifikationen.",
  "text_en": null,
  "url": "https://www.gesetze-im-internet.de/aufenthg_2004/__20a.html",
  "valid_from": null,
  "section_number": "20a",
  "paragraph_number": "1",
  "section_title": "Chancenkarte; Verordnungsermächtigung",
  "chunk_kind": "paragraph",
  "legal_hierarchy": [
    "020 Kapitel 2 Einreise und Aufenthalt im Bundesgebiet",
    "020040 Abschnitt 4 Aufenthalt zum Zweck der Erwerbstätigkeit"
  ],
  "retrieved_at": "2026-12-17T11:52:08.553059+00:00",
  "source_notes": null,
  "tables": [],
  "text_sha256": "91c7e6356e7722139b698371af4c91f3602c1db993ad6d89ce2d7d4e469ebf08",
  "size": {
    "characters": 162,
    "utf8_bytes": 165,
    "estimated_tokens": 42
  },
  "review_flags": [],
  "provenance": {
    "id": "aufenthg_2004-20a",
    "title": "AufenthG § 20a Chancenkarte; Verordnungsermächtigung",
    "source_name": "AufenthG",
    "language": "de",
    "path": "data/raw/laws/aufenthg_2004-20a-c13da83231620ad1.xml",
    "sha256": "c13da83231620ad1554171512c07f405e53b3df72b4a6122ab28dfc079c1ceea",
    "original_url": "https://www.gesetze-im-internet.de/aufenthg_2004/xml.zip",
    "final_url": "https://www.gesetze-im-internet.de/aufenthg_2004/xml.zip",
    "retrieved_at": "2026-12-17T11:52:08.553059+00:00",
    "xml_doknr": "BJNR195010004BJNE022801311",
    "full_xml_path": "data/raw/laws/archives/aufenthg_2004-10c7246cd575d364.xml",
    "full_xml_sha256": "10c7246cd575d364e1eea85556a7f468f5a28b2408ca5b7a7007c223182fdb90",
    "archive_path": "data/raw/laws/archives/aufenthg_2004-b35c0a5c7cca92a5.zip",
    "archive_sha256": "b35c0a5c7cca92a57c745e103fdacb226c9506ef4850e9cabc017f60a6cff83e",
    "amendment_information": [
      "NeufNeugefasst durch Bek. v. 25.2.2008 I 162;",
      "Standzuletzt geändert durch Art. 5 G v. 22.10.2026 I Nr. 318",
      "SonstMittelbare Änderung durch Art. 4 G v. 20.12.2023 I Nr. 390 betreffend § 104 Abs. 17 ist nicht mehr ausführbar"
    ],
    "amendment_date": "2026-10-22",
    "amendment_date_scope": "act-level, not individual norm validity",
    "execution_date": "2004-07-30",
    "publication_date": null,
    "xml_builddate": "20261027220042"
  }
}
```

```json
{
  "_id": "aufenthg-20a-abs2",
  "source": "AufenthG",
  "section": "§20a Abs. 2",
  "lang": "de",
  "text": "(2) Die Chancenkarte berechtigt nur dazu,\n1. eine Beschäftigung von durchschnittlich insgesamt höchstens 20 Stunden je Woche auszuüben und\n2. eine Probebeschäftigung für jeweils höchstens zwei Wochen auszuüben, die jeweils\na) qualifiziert sein muss,\nb) auf eine Ausbildung abzielen muss oder\nc) geeignet sein muss, im Rahmen einer Maßnahme zur Anerkennung ausländischer Berufsqualifikationen nach § 16d aufgenommen zu werden.",
  "text_en": null,
  "url": "https://www.gesetze-im-internet.de/aufenthg_2004/__20a.html",
  "valid_from": null,
  "section_number": "20a",
  "paragraph_number": "2",
  "section_title": "Chancenkarte; Verordnungsermächtigung",
  "chunk_kind": "paragraph",
  "legal_hierarchy": [
    "020 Kapitel 2 Einreise und Aufenthalt im Bundesgebiet",
    "020040 Abschnitt 4 Aufenthalt zum Zweck der Erwerbstätigkeit"
  ],
  "retrieved_at": "2026-12-17T11:52:08.553059+00:00",
  "source_notes": null,
  "tables": [],
  "text_sha256": "bfac5dcb11cbb904ac54b4fd6736bc438ef57a436fb3e813db9b20e0556aa2f1",
  "size": {
    "characters": 425,
    "utf8_bytes": 435,
    "estimated_tokens": 109
  },
  "review_flags": [],
  "provenance": {
    "id": "aufenthg_2004-20a",
    "title": "AufenthG § 20a Chancenkarte; Verordnungsermächtigung",
    "source_name": "AufenthG",
    "language": "de",
    "path": "data/raw/laws/aufenthg_2004-20a-c13da83231620ad1.xml",
    "sha256": "c13da83231620ad1554171512c07f405e53b3df72b4a6122ab28dfc079c1ceea",
    "original_url": "https://www.gesetze-im-internet.de/aufenthg_2004/xml.zip",
    "final_url": "https://www.gesetze-im-internet.de/aufenthg_2004/xml.zip",
    "retrieved_at": "2026-12-17T11:52:08.553059+00:00",
    "xml_doknr": "BJNR195010004BJNE022801311",
    "full_xml_path": "data/raw/laws/archives/aufenthg_2004-10c7246cd575d364.xml",
    "full_xml_sha256": "10c7246cd575d364e1eea85556a7f468f5a28b2408ca5b7a7007c223182fdb90",
    "archive_path": "data/raw/laws/archives/aufenthg_2004-b35c0a5c7cca92a5.zip",
    "archive_sha256": "b35c0a5c7cca92a57c745e103fdacb226c9506ef4850e9cabc017f60a6cff83e",
    "amendment_information": [
      "NeufNeugefasst durch Bek. v. 25.2.2008 I 162;",
      "Standzuletzt geändert durch Art. 5 G v. 22.10.2026 I Nr. 318",
      "SonstMittelbare Änderung durch Art. 4 G v. 20.12.2023 I Nr. 390 betreffend § 104 Abs. 17 ist nicht mehr ausführbar"
    ],
    "amendment_date": "2026-10-22",
    "amendment_date_scope": "act-level, not individual norm validity",
    "execution_date": "2004-07-30",
    "publication_date": null,
    "xml_builddate": "20261027220042"
  }
}
```

```json
{
  "_id": "aufenthg-anlage",
  "source": "AufenthG",
  "section": "Anlage",
  "lang": "de",
  "text": "(Fundstelle: BGBl. 2023 I Nr. 217, S. 20)\nTabelle\nMerkmal nach § 20b Absatz 1 Nummer Punkte bei Erfüllung des Merkmals\n1 4\n2 3\n3 2\n4 1\n5 1\n6 3\n7 2\n8 1\n9 2\n10 1\n11 1\n12 1\nDie Mindestpunktzahl beträgt sechs Punkte.",
  "text_en": null,
  "url": "https://www.gesetze-im-internet.de/aufenthg_2004/anlage.html",
  "valid_from": null,
  "section_number": null,
  "paragraph_number": null,
  "section_title": "(zu § 20a Absatz 3 Nummer 2, § 20b)",
  "chunk_kind": "annex_table",
  "legal_hierarchy": [
    "100 Kapitel 10 Verordnungsermächtigungen; Übergangs- und Schlussvorschriften"
  ],
  "retrieved_at": "2026-12-17T11:52:08.553059+00:00",
  "source_notes": null,
  "tables": [
    {
      "headers": [
        [
          "Merkmal nach § 20b Absatz 1 Nummer",
          "Punkte bei Erfüllung des Merkmals"
        ]
      ],
      "rows": [
        [
          "1",
          "4"
        ],
        [
          "2",
          "3"
        ],
        [
          "3",
          "2"
        ],
        [
          "4",
          "1"
        ],
        [
          "5",
          "1"
        ],
        [
          "6",
          "3"
        ],
        [
          "7",
          "2"
        ],
        [
          "8",
          "1"
        ],
        [
          "9",
          "2"
        ],
        [
          "10",
          "1"
        ],
        [
          "11",
          "1"
        ],
        [
          "12",
          "1"
        ],
        [
          "Die Mindestpunktzahl beträgt sechs Punkte."
        ]
      ],
      "spans": [
        {
          "row_index": 12,
          "cell_index": 0,
          "nameend": "col2",
          "namest": "col1"
        }
      ]
    }
  ],
  "text_sha256": "a24a6c8a20396e365c37b516219bc9c53fa2b5d3d057d9d4747e4dde51f4c37f",
  "size": {
    "characters": 212,
    "utf8_bytes": 215,
    "estimated_tokens": 54
  },
  "review_flags": [],
  "provenance": {
    "id": "aufenthg_2004-anlage",
    "title": "AufenthG Anlage (zu § 20a Absatz 3 Nummer 2, § 20b)",
    "source_name": "AufenthG",
    "language": "de",
    "path": "data/raw/laws/aufenthg_2004-anlage-b2064d976964f28a.xml",
    "sha256": "b2064d976964f28ae6447df8082516d34140ac824b9dcb8da0f1ee7a76a4aa88",
    "original_url": "https://www.gesetze-im-internet.de/aufenthg_2004/xml.zip",
    "final_url": "https://www.gesetze-im-internet.de/aufenthg_2004/xml.zip",
    "retrieved_at": "2026-12-17T11:52:08.553059+00:00",
    "xml_doknr": "BJNR195010004BJNE023000311",
    "full_xml_path": "data/raw/laws/archives/aufenthg_2004-10c7246cd575d364.xml",
    "full_xml_sha256": "10c7246cd575d364e1eea85556a7f468f5a28b2408ca5b7a7007c223182fdb90",
    "archive_path": "data/raw/laws/archives/aufenthg_2004-b35c0a5c7cca92a5.zip",
    "archive_sha256": "b35c0a5c7cca92a57c745e103fdacb226c9506ef4850e9cabc017f60a6cff83e",
    "amendment_information": [
      "NeufNeugefasst durch Bek. v. 25.2.2008 I 162;",
      "Standzuletzt geändert durch Art. 5 G v. 22.10.2026 I Nr. 318",
      "SonstMittelbare Änderung durch Art. 4 G v. 20.12.2023 I Nr. 390 betreffend § 104 Abs. 17 ist nicht mehr ausführbar"
    ],
    "amendment_date": "2026-10-22",
    "amendment_date_scope": "act-level, not individual norm validity",
    "execution_date": "2004-07-30",
    "publication_date": null,
    "xml_builddate": "20261027220042"
  }
}
```

# Historical Phase 1 collection report

The Phase 1 findings below are retained for provenance. Their original readiness
decision is superseded for the accepted statutory MVP by the Phase 2 authorization
and result above; the collection manifests themselves have not been changed.

Run date: 2026-12-17 UTC. Python 3.13.3. All work is isolated under `legal/`.
Existing application files, PRD, README and `.env` were not changed or read for
credentials. No Phase 2 work was started.

## Actual collection result

| Item | Result |
| --- | ---: |
| Successful whole-norm corpus documents | 13 |
| AufenthG documents | 10 |
| BeschV documents | 3 |
| Guidance documents | 0 |
| Failed sources | 0 |
| Explicitly skipped sources | 4 |
| Current corpus document bytes | 144,575 |
| Exact full-act XML bytes (two acts) | 920,168 |
| Exact source ZIP bytes (two acts) | 183,867 |
| Total raw bytes including earlier preserved extracts | 1,384,044 |

Required AufenthG §§16d, 18, 18a, 18b, 20a, 20b, 81a and Anlage are present.
Additional scoped documents are AufenthG §§2, 18g and BeschV §§2a, 8, 36.
The initial and corrected collection runs are both retained. Earlier extract
versions account for the difference between current corpus bytes and total raw
bytes; they are not extra current corpus documents.

The combined manifest is `data/manifests/phase1-latest.json`. It records every
planned source, statuses, paths, SHA-256 values, source URLs, dates and access
evidence. The validator writes `data/manifests/validation-latest.json`.

## Validation and tests

`python -X utf8 -m unittest discover -s legal/tests -v`: **12 tests passed**.
Tests cover genuine dataset integrity/coverage, all 12 annex points rows,
anti-bot rejection, shells/empty content, FAQ/headings/tables/German preservation,
bad ZIP/schema, missing/duplicate norms, explicit date handling, single-line
robots restrictions, bounded transient retries, permanent failures, redirect
host restrictions, idempotent writes and duplicate detection.

Offline validation: **13 statutory documents checked; zero integrity issues**.
Each complete norm is compared structurally and textually with the downloaded
full-act XML, and document, XML and ZIP hashes are recomputed. German text is
UTF-8 without replacement characters. The complete CALS annex table is retained:
criteria 1–12 map to `4, 3, 2, 1, 1, 3, 2, 1, 2, 1, 1, 1`; the stated minimum
is six points. This verifies the table values in the PRD without implementing a
points calculator.

The source act amendment note is preserved verbatim in XML and separately in
metadata. Publication and effective dates are not inferred from download dates,
build timestamps or execution dates.

## Guidance gaps and alternatives

| Source | Actual disposition | Compliant next step |
| --- | --- | --- |
| Make it in Germany job-search article | Skipped: automated terms fetch returned HTTP-200 Radware challenge | Obtain publisher-approved static export and establish intended reuse rights |
| Make it in Germany FAQ | Skipped for the same unverified terms condition; direct inspection also returned a Radware challenge | Same; do not solve/bypass the challenge |
| digital.diplo.de/chancenkarte | Skipped before fetching content: robots disallows all | Link users to the portal or request an approved static guidance export |
| Embassy Bern Chancenkarte page | Skipped: legal notice reserves all content rights; corpus reuse permission unestablished | Link for manual reading or obtain permission; retain Switzerland-specific scope |

The mission page covers application steps and funds; its terms were collected as
review evidence, not treated as a licence for corpus ingestion. No unavailable
guidance was fabricated from snippets or browser summaries.

## Findings for the later handoff

- The collected §20a places the average 20-hour weekly employment limit and
  qualifying trial work of at most two weeks each in **Absatz 2**. The PRD
  `legal_search` sample's `aufenthg-20a-abs4` would be the wrong citation for that
  question. Absatz 4 concerns subsistence and other prerequisites. PRD unchanged.
- Financial amount discovery was checked against the live official
  [Make it in Germany job-search page](https://www.make-it-in-germany.com/en/visa-recognition/opportunity-card/job-search)
  and [FAQ](https://www.make-it-in-germany.com/en/visa-recognition/opportunity-card/questions-answers)
  using web inspection: both state EUR 1,091 net/month applicable in 2026;
  the FAQ describes part-time income and covering any shortfall with a blocked
  account. This is a source-review observation, **not a collected corpus
  document or a licence to ingest it**. No publication or validity metadata has
  been inferred from that observation. A reusable financial-guidance document
  remains missing. Do not extrapolate the 2026 amount to 2027.
- §20b(1)9 says not older than 35, and (1)10 older than 35 and not older than
  40; retain that precise wording. The English C1 points criterion is distinct
  from the English B2 entry prerequisite.
- Full archives preserve all cross-references, but only the selected sections
  are corpus documents. The documented BeschV selection remains an assumption
  for team review because the PRD gives no numbered list.

## Readiness

**Statutory subset: ready for subsequent processing. Complete PRD corpus: not
ready for Phase 2**, because the official guidance and reusable financial
evidence are missing. The collector/validator deliberately return exit code 1
for this incomplete run, and the machine-readable readiness flag is false.
No embeddings, chunking, indexes, retrieval evaluation or MongoDB operations
were performed. Phase 2 requires the user's separate approval.
