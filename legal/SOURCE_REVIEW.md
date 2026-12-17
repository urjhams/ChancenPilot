# Phase 1 source review

Scope: PRD read in full, Engineer B, collection only. No chunking, translations,
embeddings, retrieval, database access, uploads, or Anabin collection.

## Selection recorded before implementation

Required AufenthG: §§16d, 18, 18a, 18b, 20a, 20b, 81a and Anlage (zu §20a
Absatz 3 Nummer 2). Select the complete norm, including footnotes, not paragraphs.
Also select §18g: §20b(1)8 explicitly refers to §18g(1) sentence 2 number 1 for
shortage occupations. Select §2: §20b refers to language definitions in §2 and
the subsistence definition is relevant to the PRD's financial question. These
two additions support explicit cross-references; they do not add visa features.

The PRD does not enumerate BeschV sections. Working selection: §2a
(recognition partnership, related to §16d), §8 (training and recognition of
foreign qualifications), §36 (consent procedure, related to the §20a follow-up
card). This is an explicit scope assumption, not a claim that BeschV establishes
the 20-hour or two-week permission: those come from §20a itself. Other
cross-references will be recorded from selected text for review, not recursively
crawled. Full-act XML archives are retained as transport/provenance artifacts;
only selected norms are corpus documents.

## Access and reuse review

- Gesetze im Internet: index links to `xml.zip`, not an act-named ZIP. Inspected
  XML: `dokumente/norm/metadaten`, `textdaten/text/Content`, CALS `table/row/entry`,
  `gliederungseinheit`, `standangabe/standkommentar`, root `builddate`.
  Robots allow crawling. Official legislation is collected with source attribution.
  Consolidated portal text is not the authoritative promulgation in the BGBl.
  See https://www.gesetze-im-internet.de/hinweise.html and
  https://www.gesetze-im-internet.de/urhg/__5.html (§5 UrhG).
- Make it in Germany legal notice:
  https://www.make-it-in-germany.com/en/footer-meta/legal-notice
  permits attributed, unaltered contributions for non-commercial and
  journalistic/editorial purposes subject to reserved rights. This collection is
  local research only. No blanket licence for commercial use, transformed RAG,
  embedding or publication is inferred. Seek permission for broader use.
  Robots allow the requested article paths. Direct HTTPS inspection returned a
  `Radware Page` anti-bot response (HTTP 200) for the FAQ. Reject such responses;
  do not change identity, solve challenges, rotate proxies, or use cached search
  text as a substitute dataset. Apply the same validation to the main page.
- https://digital.diplo.de/robots.txt returns `User-agent: * Disallow: /` on
  one line. Interpret conservatively as disallow-all. Skip the requested page.
  Web inspection also showed only a JavaScript shell. Use manual reading/linking
  or request an approved static export; no private application APIs.
- Static mission alternative identified:
  https://bern.diplo.de/ch-de/service/visumundeinreise/chancenkarte-2658810
  covers application steps and funds, but is Switzerland-specific.
  Robots allow this path. https://bern.diplo.de/ch-de/impressum reserves all
  content rights; no reuse permission established for this corpus. Skip corpus
  collection pending permission; retain the terms as access-review evidence.
  Compliant alternative: cite/link for readers or obtain a licensed export.

The collectors save fetched robots/terms evidence with timestamps and hashes.
Unavailable or blocked guidance is a delivery gap, never a successful document.
Search/browser observations are discovery evidence only, not a raw dataset.
