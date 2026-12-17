# ChancenPilot PRD: Chancenkarte agent chatbot

Last updated: 2026-12-17 · Living version: [ChancenPilot PRD (Claude doc)](https://claude.ai/artifact/2CDtmtxZo9LZmRSkocczF9)

## Overview

ChancenPilot is a chat agent that tells a non-EU skilled worker in a few minutes whether they qualify for Germany's Opportunity Card (Chancenkarte, §20a AufenthG). It also shows how many points they score and what to do next. It combines three sources: the anabin recognition database in MongoDB, a vector index of the relevant law and official guidance, and a deterministic points calculator.

**Problem.** Applicants have to read the law, the points table and anabin (German-only and hard to search) together. Most cannot tell whether their university is "H+" or whether their degree counts. They pay consultants or give up.

**Event.** [Buildathon Berlin by MongoDB & HYPE](https://luma.com/buildathonberlin): a networking start, a MongoDB show-and-tell, a build block, then demos. Teams apply to demo and the hosts pick the top 6. MongoDB is the sponsor, so the stack is built on MongoDB Atlas: Atlas for anabin and Atlas Vector Search with Voyage AI embeddings for the law.

**Goals for the buildathon**

1. Get picked for the top 6 demos with a working end-to-end flow, from a user profile to an eligibility verdict with citations.
2. Show MongoDB doing real work: structured lookup (anabin), fuzzy search (Atlas Search) and semantic retrieval (Vector Search) in one cluster.
3. Make every legal claim in an answer trace back to a cited paragraph or an anabin record.

## Users and user stories

The primary user is a skilled worker outside the EU, such as an engineer in India, China, Turkey or Brazil. They have a degree or vocational qualification, read English and are thinking about moving to Germany to look for work.

| ID | As a… | I want to… | So that… |
| --- | --- | --- | --- |
| U1 | Applicant | type my university and degree in plain words | I learn its anabin status (H+, H+/-, H-) and whether the degree counts |
| U2 | Applicant | answer a few questions about my age, languages and experience | I see my points score and whether I pass the 6-point threshold |
| U3 | Applicant | ask follow-ups such as "Can I work part-time on the card?" | I get an answer that cites the paragraph it comes from |
| U4 | Applicant | get a checklist of my missing items | I know what to do next, for example a language test or a ZAB statement |
| U5 | Applicant | chat in English, German or Chinese | I don't need a translator |

Secondary users are relocation consultants and university career offices. They are out of scope for the MVP but are part of the pitch.

## MVP scope and non-goals

The MVP is one web chat page backed by one agent and three tools. Anything that is not needed for the demo flow is cut.

**In scope**

- A web chat UI with streaming answers and citation chips that link to an anabin record or a law paragraph.
- Profile extraction from free text, plus a short structured follow-up for any missing fields.
- An anabin lookup with fuzzy matching on institution name across scripts and spellings, for all 176 countries in the existing dump.
- Legal Q&A over §20a AufenthG, the related BeschV and AufenthG sections, and the official Make it in Germany and Federal Foreign Office guidance.
- A deterministic points calculator and an eligibility verdict: Route A (recognized skilled worker), Route B (points) or not eligible.
- A next-steps checklist.

**Non-goals**

- Legal advice or a guaranteed outcome. Every verdict carries a disclaimer.
- Visa application filing, appointment booking or document upload.
- User accounts or long-term storage of personal data (session-only).
- anabin occupations, school certificates and recognition offices (in the dump, not loaded).
- Other visa types such as the EU Blue Card or §18a/§18b. They are mentioned in answers only as alternatives.

## Requirements

The P0 rows are the demo. P1 rows ship only if P0 is green by the midpoint of the build block.

| ID | Requirement | Priority | Owner |
| --- | --- | --- | --- |
| F1 | Extract a profile (country, institution, degree, field, years of experience, German and English levels, age, prior stay in Germany, spouse) from chat into a typed JSON object | P0 | Agent |
| F2 | `anabin_lookup` returns institution candidates with status, and degree candidates in the same country with all their ratings, each with a confidence score | P0 | anabin |
| F3 | `legal_search` returns the top-k law or guidance chunks with source, paragraph number and URL | P0 | Legal |
| F4 | `points_calculator` scores the profile in code, never in the LLM, and lists the reason for each point | P0 | Agent |
| F5 | Every factual sentence about law or anabin carries a citation | P0 | Agent |
| F6 | When an anabin match is ambiguous, the agent asks the user to choose from up to 3 candidates | P0 | Agent + anabin |
| F7 | Streaming chat UI with citation chips and a points breakdown card | P0 | Agent |
| F8 | Next-steps checklist (for example "Get a ZAB statement" or "Book a Goethe B1 exam") | P1 | Agent + Legal |
| F9 | Answers in English, German and Chinese | P1 | Agent |
| F10 | "What if" replay: "If I reach German B1, how many points?" | P1 | Agent |

**Non-functional**

- Latency: first token within 2 s and a full answer within 10 s on the demo laptop.
- Accuracy: 20 golden test profiles produce the expected verdict and points (see Demo and success metrics).
- Privacy: no personal data is persisted after the session ends; logs are redacted.
- Safety: a fixed disclaimer line, and no answer on topics outside the Opportunity Card without a redirect.
- Demo resilience: cached tool results for the scripted demo in case the venue Wi-Fi fails.

## Architecture

One agent service calls three tools. Two tools read from a single MongoDB Atlas cluster; the third is pure code. The workstreams meet only at the tool contracts, so each engineer can build and test alone.

```mermaid
flowchart LR
    U["User (browser)"] --> UI["Chat UI<br/>Next.js, streaming"]
    UI <-->|SSE| AG["Agent service<br/>FastAPI + Claude tool use"]

    subgraph Tools["Tool layer (JSON contracts)"]
        T1["anabin_lookup"]
        T2["legal_search"]
        T3["points_calculator<br/>(pure Python)"]
    end

    AG --> T1
    AG --> T2
    AG --> T3

    subgraph Atlas["MongoDB Atlas cluster"]
        C1[("anabin.institutions / degrees / degree_types<br/>Atlas Search indexes")]
        C2[("legal.chunks<br/>Atlas Vector Search index")]
    end

    T1 --> C1
    T2 --> C2
    T2 -.->|query embedding| V["Voyage AI embeddings"]

    subgraph Ingest["Offline ingestion"]
        I0["anabin snapshot<br/>private, 2026-10-09"] --> I1["Atlas loader"] --> C1
        I2["Law and guidance crawler<br/>chunk + embed"] --> C2
    end
    I2 -.-> V
```

The request sequence for one eligibility question:

```mermaid
sequenceDiagram
    actor User
    participant UI as Chat UI
    participant AG as Agent (Claude)
    participant AN as anabin_lookup
    participant PC as points_calculator
    participant LS as legal_search

    User->>UI: "B.Tech from VIT Vellore, 4 yrs exp, German A2, 29"
    UI->>AG: message + session profile
    AG->>AG: extract profile JSON
    AG->>AN: {iso3: IND, institution: "VIT Vellore", degree: "B.Tech"}
    AN-->>AG: institution H+; degree Entspricht to Bachelor (university level)
    AG->>PC: profile + anabin result
    PC-->>AG: route A (no points needed); backup score 6 points (age 2, A2 1, experience 2, shortage occupation 1)
    AG->>LS: "Chancenkarte skilled worker route, proof of funds"
    LS-->>AG: chunks from §20a AufenthG + guidance, with URLs
    AG-->>UI: verdict + breakdown card + citations (streamed)
    UI-->>User: answer + next-steps checklist
```

**Stack**

| Layer | Choice | Why |
| --- | --- | --- |
| LLM | Claude (`claude-sonnet-5-5` for chat; `claude-opus-5-5` as a fallback for hard cases) | Reliable tool use and citations |
| Agent service | Python, FastAPI, Anthropic SDK tool runner | Same language as both data pipelines |
| Database | MongoDB Atlas (one free or credit-backed cluster) | Sponsor; document model fits anabin; Search and Vector Search in one place |
| Embeddings | Voyage AI (`voyage-3.5` or a multilingual model) | Included in the MongoDB startup credits; strong on German text |
| Frontend | Next.js + Vercel AI SDK UI | Fast streaming chat |
| Hosting | Vercel (UI) + Render or Fly (API) | Deploys in minutes |

## Data design

Both datasets live in one Atlas cluster in two databases, `anabin` and `legal`. Each record keeps its source and fetch date so the agent can cite it.

### anabin (MongoDB)

The prototype runs on a private research snapshot of anabin (as of 2026-10-09). The snapshot is not part of this repository and is not distributed. A production version needs a data license from the ZAB (see Risks). At the event, the remaining work is loading the snapshot into Atlas and writing the lookup tool.

anabin is the ZAB's database for assessing foreign qualifications. An institution's status (H+ counted as a university in Germany, H+/- decided case by case, H- not counted) comes from its institution type. A degree's rating against a German degree is Entspricht, Gleichwertig or Bedingt vergleichbar (comparable with conditions).

**What we have**

The snapshot lives outside the repo. The loader reads its location from the `ANABIN_SNAPSHOT_PATH` environment variable.

| Collection | Rows | Breakdown |
| --- | --- | --- |
| Institutions | 32,630 | H+ 21,643 · H+/- 8,731 · H- 2,022 · no status 234 |
| Degrees | 41,278 | A5 16,817 · A4 9,898 · A3 8,349 · PGS 2,006 · D1 1,796 · A2 1,280 · other 1,132 |
| Degree ratings | 46,849 | Entspricht 43,163 · Bedingt vergleichbar 2,698 · Gleichwertig 988 |
| Degree types | 1,668 | Plus 1,755 type-level ratings |
| Degree–institution links | 72,205 | Up to 2,100 institutions per degree; average 2.1 |
| Institution types | 916 | Carry the H status |
| Countries | 176 | ISO3 code, German and English names |
| Occupations, school certificates, offices | 898 · 1,136 · 1,131 + 133 | Not needed for the MVP |

**Atlas collections**

The raw records already use Mongo-style 24-hex ObjectIds, so `_id` is kept as anabin's own id. The loader normalizes text (`text()` strips HTML, `fold()` removes diacritics, `names()` gathers aliases). It writes four collections the tool reads, plus `countries` and `meta`. Each record repeats its country's `iso3`, so lookups never need a join. Normalized, the data is about 110 MB, which fits in an M0 free cluster (512 MB).

```json
// anabin.institutions  (32,630)
{
  "_id": ObjectId("6729e7d34a3c434b0b3cd04d"),
  "iso3": "IND",
  "country_id": ObjectId("..."),
  "name": "Vellore Institute of Technology",
  "name_de": null,
  "abbreviation": null,
  "other_names": ["VIT University"],          // alternative, outdated, alias; Chinese names live here
  "city": "Vellore (Tamil Nadu)",
  "type": { "_id": ObjectId("..."), "name": "Deemed to be University" },
  "status": "H+",                              // from the type: H+ | H+/- | H- | null
  "parent_id": null,                           // 5,606 institutions are branches of another
  "homepage": "...", "address": "...", "description": "..."
}

// anabin.degrees  (41,278)
{
  "_id": ObjectId("6729e73f4a3c434b0b3befba"),
  "iso3": "IND",
  "name": "Bachelor of Technology",
  "other_names": [],
  "degree_type": { "_id": ObjectId("..."), "name": "Bachelor (4-jährig)", "degree_class": "A4" },
  "field_of_study": "alle Studienrichtungen",
  "studies_years": null,
  "comment": null,
  "equivalences": [                          // may hold 2+ ratings; show all with comments
    { "class": "Entspricht", "german_degree_type": "Bachelor 3j",
      "german_degree_class": "A3", "comment": null }
  ],
  "equivalence_source": "degree",             // "degree" | "degree_type" (fallback) | null
  "university_level": true,                    // derived at load; false for Fachschule etc.
  "institution_ids": [ObjectId("...")]         // often empty, see quirk 1
}

// anabin.degree_types  (1,668): name, abbreviation, degree_class,
//   studies_years {min, max}, comment, requirement, equivalences[] (same shape)
// anabin.countries  (176): iso3, name_de, name_en, name_official, region
// anabin.meta: { _id: "anabin", source: "anabin snapshot",
//                fetched_at: "2026-10-09T15:33:42+0200" }
```

**Indexes**

| Collection | Index | Serves |
| --- | --- | --- |
| institutions | Atlas Search `inst_search`: `name`, `name_de`, `abbreviation`, `city` with `lucene.standard` (diacritics folded); `other_names` with both `lucene.standard` and `lucene.cjk` | Fuzzy name match (maxEdits 2); "清华" finds Tsinghua |
| institutions | `{iso3: 1, status: 1}` | Filter by country before scoring |
| degrees | Atlas Search `deg_search`: `name`, `other_names`, `degree_type.name`, `field_of_study` | "B.Tech", "BTech" and "Bachelor of Technology" all match |
| degrees | `{iso3: 1, "degree_type.degree_class": 1}` and `{institution_ids: 1}` | Degrees by country; degrees of one institution |

**Data quirks the lookup must handle** (from the research report, section 6)

1. **Degree–institution links are sparse.** Only 10,104 institutions have any degree linked, and 7,326 degrees have no institution. India has 57 degrees (4 linked) and China 93 (42 linked), registered per country rather than per school. So `anabin_lookup` runs two independent queries: institution by name in the country, then degree by name in the same country.
2. **Entspricht does not always mean a German university degree.** 1,583 ratings point to "Fachschule" (not university level), and some to "Postgraduale Studienangebote". Example: Chinese professional master's degrees (MPAcc, MPA) are Entspricht to postgraduate courses, not to a Master. The loader sets `university_level` from `german_degree_type`, and Route A requires it.
3. **One degree can have two ratings.** For example, India's Bachelor of Arts is both Entspricht and Bedingt vergleichbar, depending on length. Show both with their `comment`.
4. **7,056 degrees have no rating of their own.** For 6,023 of them the loader copies the degree type's rating and sets `equivalence_source: "degree_type"`.
5. **Degree class is not the German level.** India's B.Tech is A4 (4 years) but maps to a German 3-year Bachelor (A3). Decide on `equivalences`, never on `degree_class` alone.
6. **No deep links.** anabin's detail views are pop-ups, so a citation shows the record name and fetch date and links to the country search page. The embassy wants the user's own printout of the institution and degree pages, and the checklist says so.

### Legal corpus (Atlas Vector Search)

| Source | Content | Chunking |
| --- | --- | --- |
| [§20a AufenthG](https://www.gesetze-im-internet.de/aufenthg_2004/__20a.html) | Opportunity Card law, points system | One chunk per paragraph (Absatz) |
| AufenthG §§16d, 18, 18a, 18b, 81a | Recognition, skilled workers, fast-track procedure | One chunk per paragraph |
| BeschV (relevant sections) | Employment permissions while searching | One chunk per paragraph |
| [Make it in Germany: Opportunity Card](https://www.make-it-in-germany.com/en/visa-residence/types/job-search-opportunity-card) | Official plain-language guidance and points table | About 400 tokens, split on headings |
| Federal Foreign Office and mission pages | Proof of funds, application steps | About 400 tokens, split on headings |

```json
// legal.chunks
{
  "_id": "aufenthg-20a-abs1",
  "source": "AufenthG",
  "section": "§20a Abs. 1",
  "lang": "de",
  "text": "...",
  "text_en": "...",
  "url": "https://www.gesetze-im-internet.de/aufenthg_2004/__20a.html",
  "valid_from": "2024-06-01",
  "embedding": [/* 1024 floats */]
}
```

Retrieval uses Vector Search on `embedding`, with a pre-filter on `source` when the agent asks for law only. The team cluster is a free M0, which allows at most 3 Search and Vector Search indexes in total. anabin already uses 2 (`inst_search`, `deg_search`), so the legal corpus gets one Vector Search index. Hybrid retrieval (adding Atlas Search on `text` with reciprocal rank fusion) needs a paid tier or the event credits.

## Agent design

The LLM talks to the user, extracts the profile and explains results. Code decides the points and the verdict. The LLM never does that arithmetic itself, so a demo answer cannot hallucinate a score.

### Tool contracts (frozen in the first hour)

```json
// anabin_lookup(input) -> output
{ "iso3": "IND", "institution": "VIT Vellore", "degree": "B.Tech" }
{ "institution_candidates": [
    { "id": "6729e7d34a3c434b0b3cd04d", "name": "Vellore Institute of Technology",
      "type": "Deemed to be University", "status": "H+", "score": 0.93 } ],
  "degree_candidates": [
    { "id": "6729e73f4a3c434b0b3befba", "name": "Bachelor of Technology",
      "degree_class": "A4", "linked_to_institution": false, "score": 0.95,
      "equivalences": [ { "class": "Entspricht", "german_degree_type": "Bachelor 3j",
                          "university_level": true, "comment": null } ],
      "equivalence_source": "degree" } ],
  "fetched_at": "2026-10-09",
  "citations": [ { "label": "anabin: Vellore Institute of Technology (IND)",
                   "url": "https://anabin.kmk.org/..." } ] }

// legal_search(input) -> output
{ "query": "part-time work on Opportunity Card", "k": 5, "sources": ["AufenthG", "guidance"] }
{ "chunks": [ { "id": "aufenthg-20a-abs4", "section": "§20a Abs. 4", "text": "...",
                "url": "...", "score": 0.82 } ] }

// points_calculator(input) -> output
{ "profile": { /* F1 profile */ }, "anabin": { /* anabin_lookup output, user-confirmed */ } }
{ "route": "A" | "B" | "none", "points": 5, "threshold": 6,
  "breakdown": [ { "criterion": "age_35_or_under", "points": 2, "legal_ref": "§20b Abs. 1 Nr. 9" } ],
  "missing": [ "proof_of_funds" ] }
```

### Eligibility logic

```mermaid
flowchart TD
    S["Profile + anabin result"] --> A{"Institution H+ and degree Entspricht or Gleichwertig<br/>to a German university-level degree?<br/>(or full recognition by a German authority)"}
    A -->|yes| RA["Route A: eligible as a skilled worker<br/>no points needed; print both anabin pages"]
    A -->|no| B{"State-recognized degree, 2+ years of vocational training<br/>or an AHK qualification?"}
    B -->|unclear: H+/-, H- or not found| Z["Suggest a ZAB statement<br/>(EUR 208, about 3 months)"]
    B -->|no| N["Not eligible: suggest the recognition path"]
    B -->|yes| L{"German A1 or English B2?"}
    L -->|no| N2["Not eligible yet: language gap"]
    L -->|yes| P{"Points >= 6?"}
    P -->|yes| RB["Route B: eligible by points"]
    P -->|no| G["Not eligible yet: show the cheapest points to gain"]
    RA --> F["All routes: proof of funds<br/>EUR 1,091 a month in 2026"]
    RB --> F
```

### Points table (§20b AufenthG and its annex)

Values are from the annex to [§20b AufenthG](https://www.gesetze-im-internet.de/aufenthg_2004/__20b.html), as summarized in the research report. Rows marked exclusive are scored once, at the highest level that applies. The minimum is 6 points; German A1 is only an entry condition and earns no points.

| §20b Abs. 1 Nr. | Criterion | Points |
| --- | --- | --- |
| 1 | Partial recognition by a German authority (compensation measures needed) | 4 |
| 2 / 3 / 4 | German B2 or higher / B1 / A2 (exclusive) | 3 / 2 / 1 |
| 5 | English C1 | 1 |
| 6 / 7 | 5+ years of relevant experience in the last 7 / 2+ years in the last 5 (exclusive) | 3 / 2 |
| 8 | Qualification in a shortage occupation (§18g: ISCO-08 groups 132, 133, 134, 21, 221, 222, 225, 226, 23, 25) | 1 |
| 9 / 10 | Age 35 or under / 36 to 40 at application (exclusive) | 2 / 1 |
| 11 | 6+ months of continuous legal stay in Germany in the last 5 years (Schengen short stays do not count) | 1 |
| 12 | Spouse or partner also eligible and applying together | 1 |

Some secondary sources wrongly score English B2. It is the entry condition, not a points row.

### Guardrails

- The system prompt requires a citation for every legal or anabin claim. Uncited claims are rewritten as "I could not verify this."
- If the top anabin candidate scores below 0.8, the agent asks the user to choose instead of guessing (F6).
- A fixed footer: "Information, not legal advice. Check with the German mission or the ZAB."
- Off-topic questions get one sentence and a redirect.
- The proof-of-funds amount (EUR 1,091 a month in 2026) changes every January. It is read from a corpus chunk and never hard-coded.

## Team and ownership

The team has four people and four workstreams, connected by the three tool contracts and the demo script. Names are left as roles until the team confirms them.

| Workstream | Owner | Delivers | Depends on | Done when |
| --- | --- | --- | --- | --- |
| anabin data (MongoDB) | Engineer A | Atlas loader from the 2026-10-09 dump, `anabin.*` collections, Atlas Search index, `anabin_lookup` as a Python module with tests | The contract from Agent | 10 test institutions resolve, including 2 misspelled and 1 Chinese name; tests cover the 6 data quirks |
| Legal vector store | Engineer B | Crawled and chunked corpus, Voyage embeddings, Vector Search index, `legal_search` module, re-check of the points table and funds amount, with `legal_ref` | The contract from Agent | 15 golden questions return the right paragraph in the top 3 |
| Agent and chat UI | Engineer C | FastAPI agent, system prompt, `points_calculator`, profile extraction, Next.js UI, deployment | Modules from A and B (stubs until then) | 20 golden profiles give the expected verdict end to end |
| Pitch deck and demo | Product | Problem framing, user persona, golden profiles and questions, demo script, 5 to 7 slides, demo application | Screenshots from C; numbers from A and B | Two dry runs within the time limit |

**Handoffs**

- Product writes the 20 golden profiles and 15 golden questions first. They are the shared test set for all three engineers.
- Engineer C ships stub tools that return fixed JSON in the first hour, so the UI and agent never wait for data.
- Engineers A and B ship plain Python functions with the agreed signature. C imports them; there are no extra services.

## Timeline

The slow work (scraping anabin, crawling and embedding the law) happens before the event, so the build block is only for integration and polish. The event page gives no date or duration. The plan assumes an 8-hour build block starting at 10:00 and should be rescaled once the schedule is known.

```mermaid
gantt
    title ChancenPilot build plan (assumed 8 h build block)
    dateFormat HH:mm
    axisFormat %H:%M

    section Before the event
    Freeze tool contracts + golden set      :pre1, 00:00, 1h
    anabin dump (done 2026-10-09)           :done, pre2, 01:00, 1h
    anabin Atlas loader + indexes           :pre3, 02:00, 2h
    Legal crawl + chunk + embed             :pre4, 01:00, 3h

    section Engineer A (anabin)
    Re-run loader, check counts             :a1, 10:00, 1h
    anabin_lookup two-step + fuzzy tests    :a2, after a1, 2h
    Quirks (ratings, fallback, Chinese)     :a3, after a2, 2h

    section Engineer B (legal)
    Vector index + hybrid search            :b1, 10:00, 2h
    Re-check points + funds, golden Qs      :b2, after b1, 2h
    Next-steps content                      :b3, after b2, 1h

    section Engineer C (agent)
    Stubs + agent loop + UI skeleton        :c1, 10:00, 2h
    points_calculator + extraction          :c2, after c1, 2h
    Swap stubs for real tools               :crit, c3, 14:00, 1h
    Polish, cache demo path, deploy         :c4, after c3, 2h

    section Product (deck)
    Deck draft + demo script                :p1, 10:00, 3h
    Screenshots + numbers                   :p2, 14:00, 1h
    Dry runs                                :p3, 16:00, 2h

    section Gates
    Integration gate (P0 end to end)        :milestone, m1, 14:00, 0m
    Code freeze                             :milestone, m2, 17:00, 0m
```

**Gates**

1. **14:00 integration gate.** Real tools are connected and one golden profile works end to end. If it fails, cut the P1 items and keep the stubs for the failing tool.
2. **17:00 code freeze.** Only demo-path fixes after this point. Product runs the final dry run.

## Demo and success metrics

The demo is three minutes with three personas. Each one shows a different part of the system.

1. **Priya, India, B.Tech from VIT Vellore, 29, German A2.** The institution is H+ and the degree is Entspricht to a German Bachelor, so she qualifies via Route A with no points needed. Shows the anabin lookup and citations.
2. **Wei, China, MPAcc from 清华大学, typed in Chinese.** The Chinese name resolves to Tsinghua (H+). The degree is Entspricht only to postgraduate courses, not to a Master, so Route A fails. The calculator then scores Route B. Shows Atlas Search on Chinese names and why the agent does not trust "Entspricht" alone.
3. **Follow-up question: "Can I work while I'm searching?"** The answer cites the paragraph from the vector store (up to 20 hours a week, plus trial work of up to 2 weeks). Shows legal RAG.
4. Close on the deck slide: one Atlas cluster runs structured, full-text and vector search.

| Metric | Target |
| --- | --- |
| Golden profiles with the correct verdict and points | 20 / 20 |
| Golden questions with the right paragraph in the top 3 | 13 / 15 or better |
| anabin test institutions resolved | 10 / 10 |
| Answers with at least one valid citation | 100% |
| Full answer latency on the demo path | 10 s or less |

## Risks

| Risk | Impact | Mitigation |
| --- | --- | --- |
| anabin terms of use allow copies only for personal, non-commercial use; storing it in another database needs prior written consent, and §87b UrhG protects the database | A public demo or startup pitch on a copy may breach the terms | Repo contains no anabin data or collection code; snapshot and cluster stay private; ask the ZAB (zabservice@kmk.org) for permission; fallback: use the snapshot only as a search index and send users to anabin for the result. |
| Legal Services Act (RDG): judging an individual case is a licensed legal service | Legal exposure if this becomes a product | Verdicts come from deterministic public rules and are worded as information; review by a legal-tech lawyer before any launch |
| Points table or funds amount out of date | Wrong verdict on stage | Legal owner re-checks against the official sources; show the as-of date in the UI |
| anabin data ages (snapshot from 2026-10-09) | Stale status for a few institutions | Show the fetch date in every anabin citation; refresh the snapshot before launch |
| LLM skips a tool or invents a citation | Loss of trust in the demo | Code computes the verdict; citation check in post-processing; cached demo path |
| Venue Wi-Fi fails | Live demo breaks | Cached tool results and a recorded backup video |
| Integration is late | No end-to-end flow | Contracts frozen in hour 1; stubs from the start; 14:00 gate |

## Open questions

- [ ] What are the event date, build-block length and demo time limit? The Luma page lists none.
- [ ] Has anyone emailed the ZAB about reusing the anabin data? Until there is an answer, can we show it on stage from a private cluster?
- [ ] Which Voyage model should we use: an English model plus translated chunks, or a multilingual model on the German originals?
- [x] Which cluster do we use? The team's free M0 cluster. anabin is loaded (about 67 MB of data) and both search indexes are READY.
- [ ] Can we get event credits for a paid tier, to lift the M0 limit of 3 search indexes?
- [ ] Should we pitch this as a startup (B2C, or B2B for relocation firms) or as a public-good tool?
