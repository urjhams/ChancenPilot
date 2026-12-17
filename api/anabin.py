"""Stand-in for the anabin workstream's `anabin_lookup`. Output follows issue #4, so their module can replace it."""
import os
import re
import unicodedata
from functools import cache

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient

# Colloquial short names that anabin does not list: (country, short name) -> full local names.
SHORT_NAMES = {("CHN", "华工"): ["华中科技大学", "华南理工大学"]}
CJK = re.compile("[㐀-鿿]+")


@cache
def _db():
    client = MongoClient(os.environ["MONGODB_URI"], appname="chancenpilot-api", serverSelectionTimeoutMS=8000)
    return client[os.environ.get("ANABIN_DB", "anabin")]


@cache
def fetched_at() -> str:
    return _db().meta.find_one({"_id": "anabin"})["fetched_at"][:10]


def get_institution(institution_id: str) -> dict | None:
    try:
        doc = _db().institutions.find_one({"_id": ObjectId(institution_id)})
    except InvalidId:
        return None
    return _institution(doc) if doc else None


def find_institutions(iso3: str, query: str) -> dict:
    mode, candidates = _match(iso3, query.strip())
    return {"mode": mode, "query": query, "institution_candidates": candidates, "fetched_at": fetched_at()}


def _match(iso3: str, query: str) -> tuple[str, list[dict]]:
    query = " ".join(query.split()[:20])
    if not query:
        return "not_found", []
    full_names = SHORT_NAMES.get((iso3, query))
    if full_names:
        # Entries look like "华中科技大学 / Huazhong Keji Daxue". Branch campuses have a longer Chinese part.
        pattern = f"^({'|'.join(map(re.escape, full_names))})( /|$)"
        docs = _db().institutions.find({"iso3": iso3, "other_names": {"$regex": pattern}}).limit(3)
        return "choose", [_institution(doc) for doc in docs]

    names = ["name", "name_de", "abbreviation", "other_names"]
    # Atlas Search allows 1024 clauses per query. Fuzzy matching uses up to words x fields x expansions of them.
    expansions = max(1, min(50, 600 // (len(query.split()) * 5)))
    docs = _search("institutions", "inst_search", iso3, 20, [
        {"text": {"query": query, "path": [*names, "city"], "fuzzy": {"maxEdits": 2, "prefixLength": 1, "maxExpansions": expansions}}},
        {"phrase": {"query": query, "path": names, "score": {"boost": {"value": 3}}}},
        {"text": {"query": query, "path": [{"value": "name", "multi": "cjk"}, {"value": "other_names", "multi": "cjk"}]}},
    ])
    if not docs:
        return "not_found", []
    docs = [doc for doc in docs if _fold(query) in _names(doc)] or docs
    if len(docs) == 1 or docs[1]["score"] < 0.6 * docs[0]["score"]:
        return "confirm", [_institution(docs[0])]
    return "choose", [_institution(doc) for doc in docs[:3]]


def find_degrees(iso3: str, names: list[str]) -> list[dict]:
    if not names:
        return []
    docs = _search("degrees", "deg_search", iso3, 10, [
        {"text": {"query": names, "path": ["name", "other_names", "degree_type.name", "field_of_study"]}},
        {"phrase": {"query": names, "path": ["name", "other_names"], "score": {"boost": {"value": 3}}}},
        {"text": {"query": names, "path": [{"value": "name", "multi": "cjk"}, {"value": "other_names", "multi": "cjk"}]}},
    ])
    return [{
        "id": str(doc["_id"]), "name": doc["name"], "field_of_study": doc["field_of_study"],
        "degree_type": doc["degree_type"]["name"], "university_level": doc["university_level"],
        "equivalences": doc["equivalences"], "equivalence_source": doc["equivalence_source"],
    } for doc in docs]


def _search(collection: str, index: str, iso3: str, limit: int, should: list[dict]) -> list[dict]:
    return list(_db()[collection].aggregate([
        {"$search": {"index": index, "compound": {
            "filter": [{"equals": {"path": "iso3", "value": iso3}}], "should": should, "minimumShouldMatch": 1}}},
        {"$limit": limit},
        {"$set": {"score": {"$meta": "searchScore"}}},
    ]))


def _institution(doc: dict) -> dict:
    # Former names carry years in brackets, so the first one without brackets is the current name.
    local = next((match[0] for name in doc["other_names"] if "(" not in name and (match := CJK.search(name))), None)
    return {"id": str(doc["_id"]), "name": doc["name"], "name_local": local, "city": doc["city"], "status": doc["status"]}


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return " ".join("".join(char for char in decomposed if not unicodedata.combining(char)).casefold().split())


def _names(doc: dict) -> set[str]:
    """All names of a record. "华南工学院 / Huanan Gongxueyuan (1952-88)" counts as two names."""
    raw = [doc["name"], doc["name_de"], doc["abbreviation"], *doc["other_names"]]
    return {_fold(re.sub("[(][^)]*[)]$", "", part)) for name in raw if name for part in name.split(" / ")}
