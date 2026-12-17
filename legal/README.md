# Legal workstream — Phases 1 and 2

Standalone Python collection for Engineer B. The PRD is `../docs/PRD.md`.
Whole-document collection and offline statutory Absatz processing are implemented.
No translations, embeddings, MongoDB connections, retrieval functions, Anabin
data, agent code or uploads are included. No secrets are required or read.

## Shared repository handoff

Python 3.10+ is required (verified with Python 3.13.3). The committed snapshot
contains the 63 processed chunks, current source/chunk manifests, reports and
the 13 accepted XML extracts (144,575 bytes). A fresh clone can reproduce Phase 2
and run the full test suite **without collecting data or supplying credentials**.
From the repository root:

```powershell
python -m venv legal/.venv
legal/.venv/Scripts/python.exe -m pip install -r legal/requirements.txt
legal/.venv/Scripts/python.exe -X utf8 legal/scripts/process_legal.py
legal/.venv/Scripts/python.exe -X utf8 -m unittest discover -s legal/tests -v
```

Backend handoff: read one JSON document per line from
`legal/data/processed/legal_chunks.jsonl`; use `_id`, `text`, `source`, `section`,
`lang` and `url`. No MongoDB credentials or embedding vectors are included.
Frontend handoff: `section`, `section_title` and `url` supply citation labels and
links through the backend. `text_en` and `valid_from` are intentionally null.
The employment-permission citation is `aufenthg-20a-abs2`.

Full-act XML/ZIP transport archives, obsolete extracts and timestamped run history
are intentionally excluded from Git. Their original hashes/paths remain in the
provenance metadata. The validator always checks committed extract hashes,
coverage and the points table; full-archive comparisons run only when those
optional local artifacts exist, and missing artifacts are explicitly reported.
The existing Phase 1 validation report records the original full-archive check.

To regenerate excluded archives from the current official source, run
`legal/.venv/Scripts/python.exe -X utf8 legal/scripts/collect_laws.py`.
This command fetches current acts, re-creates archives and writes `laws-latest.json`;
it does not update the combined Phase 1 manifest used by processing. Use an
isolated refresh root to avoid replacing the accepted snapshot:

```powershell
legal/.venv/Scripts/python.exe -X utf8 legal/scripts/collect_all.py --data-root legal/refresh
legal/.venv/Scripts/python.exe -X utf8 legal/scripts/process_legal.py --data-root legal/refresh
```

The complete collector can return 1 for the documented guidance gaps. A refresh
may differ from the accepted snapshot because source amendments, access and
timestamps change; it is not a byte-identical historical archive recovery.
Review refreshed manifests before using them. No recollection is needed for
the committed 63-chunk dataset. Ignore rules and LF/raw-byte attributes are
scoped to `legal/`; other engineers' exclusions and components remain unchanged.

## Phase 2: reproduce offline (PowerShell, from ChancenPilot)

Use the existing environment with `legal/requirements.txt` installed, or create
the virtual environment shown below. Do **not** rerun collection for Phase 2.

```powershell
python -X utf8 legal/scripts/process_legal.py
python -X utf8 -m unittest discover -s legal/tests -v
```

Replace `python` with `legal/.venv/Scripts/python.exe` when using that environment.
The processor returns zero for the accepted statutory MVP despite the four
documented guidance gaps. It never makes a network request. Phase 1's historical
readiness flag remains false; the user explicitly accepted its statutory subset
for Phase 2. Source collection behavior and manifests remain unchanged.

Outputs under `data/processed/`:

- `legal_chunks.jsonl`: 63 independent PRD-compatible UTF-8 documents, one per
  complete numbered Absatz, one for each unnumbered section, one for the annex.
- `chunk_manifest.json`: input paths/hashes, processor hash, configuration,
  document-to-chunk mapping, chunk sizes/text hashes and output hash.
- `chunking_report.json`: per-source/section counts, sizes, duplicate findings,
  expected unknown fields, review flags, accepted gaps, and three full examples.

The default script reads only successful, manifest-selected XML extracts; it
does not scan archives or ingest the act-level preambles copied into extracts.
Input hashes and source/section/URL identities must match before output is written.
All non-whitespace body characters must survive rendering in their original
order; unexpected schemas, missing metadata, corrupted/empty text and conflicting
IDs fail the run. The tests also compare original raw hashes before/after.

IDs are `aufenthg-20a-abs2`, `aufenthg-2-abs11a`, etc. Unnumbered §§18a and 18b
use `aufenthg-18a` / `aufenthg-18b` with null `paragraph_number`, rather than an
invented Absatz 1. The annex is `aufenthg-anlage`, with its complete text and
`tables` containing headers, all rows and spanning-cell information. Paragraph
numbers are strings to retain lettered insertions. Numbered clauses and nested
lists remain with their parent Absatz. Editorial norm notes are preserved in
`source_notes` with explicit scope, outside the operative paragraph text.

Original German wording is retained; only layout whitespace changes. Text is
not case-folded, translated, or stripped of accents. `text_en` and `valid_from`
are null throughout the current output. `retrieved_at` remains the original
Phase 1 retrieval time; act amendment/execution dates are provenance only.
Additional `section_title`, paragraph fields, sizes, tables, notes and provenance
are metadata extensions; the PRD's base fields and later tool contract remain
compatible. No embedding field exists. The German `text` is suitable for a
future multilingual embedding model; cross-language retrieval is not yet tested.

Token counts use the explicit heuristic **ceil(UTF-8 text bytes / 4)**, not a
Voyage or other model tokenizer. Statutory paragraphs above 800 estimated tokens
are flagged, never subdivided. Override only the review threshold with
`--long-paragraph-tokens 1000`; this does not change legal chunk boundaries.
`--data-root` selects another legal root with a Phase 1 manifest, and `--output`
selects a derived-output directory. Raw/access/manifest output locations are
rejected. All three default outputs reproduce byte-for-byte for unchanged
inputs, processor and configuration; no processing-time clock field is injected.

Deduplication removes only identical repeated source identities or identical
repeated chunk IDs. Conflicting metadata/content for the same identity fails.
Identical content at legally distinct citations is reported and retained.
The real dataset contained no duplicates to remove.

`process_guidance.guidance_sections()` is a tested, offline extension interface
for future **approved** HTML: split at headings, pack whole blocks toward 400
estimated tokens, keep FAQ/details/lists/tables together, flag oversized blocks.
It does not fetch sources or fabricate PRD records. Guidance still needs approved
source metadata and live-format validation before enabling it in the main
statutory pipeline. Its tests use fixtures only; none enter the corpus.

See [PRD_ERRATA.md](PRD_ERRATA.md) for the §20a(2) employment-permission citation.
Phase 2 output is ready for review. Phase 3 is not implemented or authorized.

## Phase 1: reproduce collection (PowerShell, from ChancenPilot)

```powershell
python -m venv legal/.venv
legal/.venv/Scripts/python.exe -m pip install -r legal/requirements.txt
legal/.venv/Scripts/python.exe -X utf8 legal/scripts/collect_all.py
legal/.venv/Scripts/python.exe -X utf8 -m unittest discover -s legal/tests -v
legal/.venv/Scripts/python.exe -X utf8 legal/scripts/validate.py
```

The collection and validation commands intentionally return **exit code 1** when
any source is missing/skipped. In the recorded run, this means four guidance
gaps, not failed law downloads. Tests return zero when behavior is correct,
including rejection of blocked pages. Do not mask the collector's exit code in
automation. Source accessibility and legal amendments may change on later runs.

Individual collection commands:

```powershell
legal/.venv/Scripts/python.exe -X utf8 legal/scripts/collect_laws.py
legal/.venv/Scripts/python.exe -X utf8 legal/scripts/collect_guidance.py
```

Each writes its own manifest. Run `collect_all.py` to produce the combined
`phase1-latest.json` consumed by validation. An isolated output directory is
available with `collect_all.py --data-root legal/trial`; the directory represents
an alternative legal root and receives its own `data/` subtree. Default request
delay is 1.2 seconds; `--delay` can increase it.

## Layout and data contract

- `scripts/`: independent law/guidance collectors, shared transport, complete-run
  entry point, offline validator.
- `tests/`: offline unit tests and downloaded-dataset integrity check.
- `data/raw/laws/archives/`: exact official ZIP responses and contained full-act
  XML. The package is transport provenance, not permission to expand scope.
- `data/raw/laws/`: complete selected norms with original act metadata and legal
  hierarchy. German XML lists, Absatz numbering, tables and footnotes survive.
- `data/raw/guidance/`: validated, unmodified HTTP responses and separate cleaned
  article HTML when access/reuse conditions permit. Currently empty because
  all guidance sources are skipped. No challenge pages are saved as documents.
- `data/access/`: timestamped, hashed robots/terms evidence referenced by manifests.
- `data/manifests/`: immutable run reports and latest pointers; validation report.

Each document record contains `id`, `source_name`, `title`, `original_url`,
`final_url`, `language`, `retrieved_at` (UTC), `legal_section`, `publication_date`,
`amendment_date`, `content_format`, and `sha256`. Unknown dates are null.
`execution_date` is the act's Ausfertigungsdatum, **not** its publication date.
`amendment_date` is parsed only from the act's explicit `Stand` note and is not
an individual provision's effective date. `valid_from` stays null.

For law, `original_url` is the requested XML download, `final_url` is its actual
response URL, `citation_url` is the section's public HTML link, and
`entrypoint_url` is the index where the XML link was discovered. `path` and
`sha256` describe the preserved whole-norm artifact. Separate full XML and ZIP
paths/hashes allow exact source comparison. Content-addressed paths keep prior
versions; same bytes are not rewritten. Duplicate hashes are marked
`duplicate_of` in the manifest. Earlier run manifests are historical snapshots;
consume `*-latest.json` for the corrected current metadata/schema values.

Guidance extraction retains headings, FAQ/details and tables, removing unrelated
navigation and active/media elements. It does not summarize or translate text.
The original response would be retained alongside it. Guidance extraction has
fixture coverage but has not been validated against live usable MIIG HTML in
this environment because access was blocked.

## Access, failure behavior and scope

Read [SOURCE_REVIEW.md](SOURCE_REVIEW.md) for selections, explicit
cross-references, robots checks, reuse restrictions and compliant alternatives.
The PRD does not specify BeschV section numbers; the documented working
selection is §§2a, 8, 36. Additional AufenthG §§2 and 18g support definitions and
the explicit shortage-occupation reference. Other reference tokens are recorded
in the manifest for review, without recursive scope expansion. This reference
list is a discovery aid, not a complete legal dependency graph.

Requests are sequential, HTTPS-only on reviewed hosts, with connect/read timeouts
of 10/40 seconds, a minimum 1.2-second interval, three total attempts for
transient errors and bounded exponential backoff. Permanent errors and anti-bot
responses are not retried. Robots are checked before sources and redirects;
unavailable policies fail closed. No challenge-solving or access-control bypass
is implemented. Files are atomically replaced and content-addressed. Run only
one collector per output root at a time.

Source failures remain visible as `failed` or `skipped`, with reasons and attempt
timestamps; they never become successful documents. See
[REPORT.md](REPORT.md) for the actual run, totals and readiness decision.
