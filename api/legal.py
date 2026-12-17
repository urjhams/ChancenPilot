"""Law paragraphs from the legal workstream (legal/data/processed/legal_chunks.jsonl).

Claude names the sections it needs and gets all their paragraphs.
ponytail: no embeddings, 13 sections fit in a tool description. Use Vector Search once the corpus outgrows that.
"""
import json
import re
from pathlib import Path

CORPUS = Path(__file__).parent.parent / "legal/data/processed/legal_chunks.jsonl"
POINTS_LAW = "law:aufenthg-20b-abs1"
# The corpus has no guidance pages yet, so the funds amount stays here.
FUNDS = {
    "id": "guidance:funds", "kind": "guidance", "label": "Make it in Germany", "group": "Proof of funds",
    "title": "monthly amount",
    "url": "https://www.make-it-in-germany.com/en/visa-residence/types/job-search-opportunity-card",
    "text": "Proof of funds for the Opportunity Card: EUR 1,091 per month (2026 amount), for example in a blocked "
            "account. The amount changes every January.",
}


def _chunk(doc: dict) -> dict:
    return {
        "id": f"law:{doc['_id']}", "kind": "law", "label": f"{doc['section']} {doc['source']}", "url": doc["url"],
        "group": f"{doc['section'].split(' Abs. ')[0]} {doc['source']}", "title": doc["section_title"], "text": doc["text"],
    }


with CORPUS.open(encoding="utf-8") as lines:
    CHUNKS = {chunk["id"]: chunk for chunk in [*(_chunk(json.loads(line)) for line in lines), FUNDS]}
SECTIONS = {chunk["group"]: chunk["title"] for chunk in CHUNKS.values()}


def search(sections: list[str]) -> list[dict]:
    return [chunk for chunk in CHUNKS.values() if chunk["group"] in sections]


def is_cited(chunk: dict, answer: str) -> bool:
    answer = " ".join(answer.split()).replace("§ ", "§")
    if chunk["kind"] == "guidance":
        return re.search(r"1[.,  ]?091", answer) is not None
    # "§2 Abs. 1" must not match "§2 Abs. 11" or "§2 Abs. 1a".
    section = chunk["label"].rsplit(" ", 1)[0]
    return re.search(re.escape(section) + "(?![0-9a-z])", answer) is not None
