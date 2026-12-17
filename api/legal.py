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
    answer = _normalize(answer)
    if chunk["kind"] == "guidance":
        return re.search(r"1[.,  ]?091", answer) is not None
    section, law = chunk["label"].rsplit(" ", 1)
    other = "BeschV" if law == "AufenthG" else "AufenthG"
    # "§2 Abs. 1" must not match "§2 Abs. 11", "§2 Abs. 1a" or "§2 Abs. 1 Satz 2" of the other law.
    return re.search(rf"{re.escape(section)}(?![0-9a-z])(?!(?: (?:Satz|Nr\.) \w+)* {other})", answer) is not None


def _normalize(answer: str) -> str:
    """Writes every citation as "§20a Abs. 3", also in "§ 20a Absatz 3 und 4 AufenthG"."""
    answer = " ".join(answer.split()).replace("§ ", "§")
    answer = re.sub(r"(?:Absatz|Abs\.?) ?(?=\d)", "Abs. ", answer)
    answer = re.sub(r"\bAnnex\b", "Anlage", answer)
    number, joint = r"\d+[a-z]?", r"(?:, ?| ?(?:und|and|和|及|、|và) ?)"
    # The ending keeps "§20a Abs. 3 and 6 points" from citing Abs. 6.
    return re.sub(
        rf"(§{number}) Abs\. ({number}(?:{joint}(?:Abs\. )?{number})+)(?= ?(?:AufenthG|BeschV)|[).,;，。）]|$)",
        lambda match: ", ".join(f"{match[1]} Abs. {item}" for item in re.findall(number, match[2])), answer)
