# /// script
# requires-python = ">=3.10"
# dependencies = ["pymongo>=4.9", "python-dotenv>=1.0"]
# ///
"""Load the private anabin snapshot into MongoDB Atlas.

Reads the normalized SQLite snapshot (never committed to this repo) and writes
the collections described in docs/PRD.md, "Data design > anabin":

    institutions, degrees, degree_types, countries, meta

Configuration comes from the environment (or a local .env):

    MONGODB_URI            Atlas connection string (required unless --dry-run)
    ANABIN_SNAPSHOT_PATH   path to anabin.sqlite, or to the folder that holds it
    ANABIN_DB              target database name (default: anabin)

    uv run scripts/load_anabin.py --dry-run   # build documents, print counts, no writes
    uv run scripts/load_anabin.py             # drop and reload the anabin collections
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

from bson import ObjectId
from dotenv import load_dotenv

BATCH = 1000

# Ratings that count as equal to a German degree.
EQUAL_CLASSES = {"Entspricht", "Gleichwertig"}

# German degree types that are university-level degrees (Hochschulabschluss).
# Anything else ("Fachschule", "Postgraduale Studienangebote", "Abschluss
# ZEA-Studium", "Vordiplom/Zwischenpruefung", "Hochschulreife", "Ehrendoktor")
# does not qualify for Route A. Legal workstream to confirm this list.
UNIVERSITY_LEVEL_PREFIXES = (
    "Bachelor",
    "Magister / Master",
    "Magister Artium",
    "Diplomgrad",
    "Diplom I",
    "Doktorgrad",
    "Habilitation",
    "Lizentiatengrad",
    "Staatsexamen",
)


def oid(value):
    if isinstance(value, str) and len(value) == 24:
        try:
            return ObjectId(value)
        except Exception:  # noqa: BLE001
            pass
    return value


def is_university_level(german_type):
    if not german_type:
        return None
    return german_type.strip().startswith(UNIVERSITY_LEVEL_PREFIXES)


def equivalence(row):
    cls, german_type, german_class, comment = row
    return {
        "class": cls,
        "german_degree_type": german_type,
        "german_degree_class": german_class,
        "university_level": is_university_level(german_type),
        "comment": comment,
    }


def counts_for_route_a(equivalences):
    if not equivalences:
        return None
    return any(e["class"] in EQUAL_CLASSES and e["university_level"] for e in equivalences)


def snapshot_path():
    raw = os.environ.get("ANABIN_SNAPSHOT_PATH")
    if not raw:
        sys.exit("ANABIN_SNAPSHOT_PATH is not set")
    path = Path(raw).expanduser()
    if path.is_dir():
        path = path / "anabin.sqlite"
    if not path.is_file():
        sys.exit(f"snapshot not found: {path}")
    return path


def grouped(db, sql):
    out = {}
    for key, *rest in db.execute(sql):
        out.setdefault(key, []).append(rest)
    return out


def build(db):
    """Yield (collection, document) pairs built from the SQLite snapshot."""
    iso3 = dict(db.execute("SELECT id, iso3 FROM country"))

    for cid, code, name_de, name_en, official, region in db.execute(
        "SELECT id, iso3, name_de, name_en, name_official, region FROM country"
    ):
        yield "countries", {
            "_id": oid(cid), "iso3": code, "name_de": name_de, "name_en": name_en,
            "name_official": official, "region": region,
        }

    for r in db.execute(
        "SELECT id, country_id, name, name_de, abbreviation, city, type_id, type_name, status,"
        " parent_id, homepage, address, description, other_names FROM institution"
    ):
        (iid, cid, name, name_de, abbr, city, type_id, type_name, status,
         parent, homepage, address, description, other) = r
        yield "institutions", {
            "_id": oid(iid), "iso3": iso3.get(cid), "country_id": oid(cid),
            "name": name, "name_de": name_de, "abbreviation": abbr,
            "other_names": json.loads(other or "[]"), "city": city,
            "type": {"_id": oid(type_id), "name": type_name}, "status": status,
            "parent_id": oid(parent), "homepage": homepage, "address": address,
            "description": description,
        }

    type_eq = {
        k: [equivalence(v) for v in rows]
        for k, rows in grouped(db, "SELECT degree_type_id, equivalence_class, german_degree_type,"
                                   " german_degree_class, comment FROM degree_type_equivalence").items()
    }
    for r in db.execute(
        "SELECT id, country_id, name, name_de, abbreviation, degree_class, studies_min_years,"
        " studies_max_years, comment, requirement FROM degree_type"
    ):
        tid, cid, name, name_de, abbr, dclass, lo, hi, comment, requirement = r
        yield "degree_types", {
            "_id": oid(tid), "iso3": iso3.get(cid), "country_id": oid(cid),
            "name": name, "name_de": name_de, "abbreviation": abbr, "degree_class": dclass,
            "studies_years": {"min": lo, "max": hi}, "comment": comment,
            "requirement": requirement, "equivalences": type_eq.get(tid, []),
        }

    degree_eq = {
        k: [equivalence(v) for v in rows]
        for k, rows in grouped(db, "SELECT degree_id, equivalence_class, german_degree_type,"
                                   " german_degree_class, comment FROM degree_equivalence").items()
    }
    links = {k: [oid(v[0]) for v in rows]
             for k, rows in grouped(db, "SELECT degree_id, institution_id FROM degree_institution").items()}
    for r in db.execute(
        "SELECT id, country_id, name, degree_type_id, degree_type_name, degree_class,"
        " field_of_study, studies_years, comment, other_names FROM degree"
    ):
        did, cid, name, tid, tname, dclass, field, years, comment, other = r
        eqs, source = degree_eq.get(did), "degree"
        if not eqs and type_eq.get(tid):
            eqs, source = type_eq[tid], "degree_type"
        if not eqs:
            eqs, source = [], None
        yield "degrees", {
            "_id": oid(did), "iso3": iso3.get(cid), "country_id": oid(cid),
            "name": name, "other_names": json.loads(other or "[]"),
            "degree_type": {"_id": oid(tid), "name": tname, "degree_class": dclass},
            "field_of_study": field, "studies_years": years, "comment": comment,
            "equivalences": eqs, "equivalence_source": source,
            "university_level": counts_for_route_a(eqs),
            "institution_ids": links.get(did, []),
        }


FOLDING = {
    "name": "folding",
    "tokenizer": {"type": "standard"},
    "tokenFilters": [{"type": "lowercase"}, {"type": "icuFolding"}],
}
NAME_FIELD = {"type": "string", "analyzer": "folding",
              "multi": {"cjk": {"type": "string", "analyzer": "lucene.cjk"}}}

SEARCH_INDEXES = {
    "institutions": {
        "name": "inst_search",
        "definition": {
            "analyzer": "folding",
            "analyzers": [FOLDING],
            "mappings": {"dynamic": False, "fields": {
                "name": NAME_FIELD,
                "name_de": {"type": "string", "analyzer": "folding"},
                "abbreviation": {"type": "string", "analyzer": "folding"},
                "city": {"type": "string", "analyzer": "folding"},
                "other_names": NAME_FIELD,
                "iso3": {"type": "token"},
                "status": {"type": "token"},
            }},
        },
    },
    "degrees": {
        "name": "deg_search",
        "definition": {
            "analyzer": "folding",
            "analyzers": [FOLDING],
            "mappings": {"dynamic": False, "fields": {
                "name": NAME_FIELD,
                "other_names": NAME_FIELD,
                "degree_type": {"type": "document", "fields": {
                    "name": {"type": "string", "analyzer": "folding"},
                    "degree_class": {"type": "token"},
                }},
                "field_of_study": {"type": "string", "analyzer": "folding"},
                "iso3": {"type": "token"},
            }},
        },
    },
}

INDEXES = {
    "institutions": [[("iso3", 1), ("status", 1)]],
    "degrees": [[("iso3", 1), ("degree_type.degree_class", 1)], [("institution_ids", 1)]],
    "degree_types": [[("iso3", 1)]],
    "countries": [[("iso3", 1)]],
}

COLLECTIONS = ("countries", "institutions", "degree_types", "degrees")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="build documents, write nothing")
    args = ap.parse_args()

    load_dotenv()
    src = sqlite3.connect(f"file:{snapshot_path()}?mode=ro", uri=True)
    fetched_at = (src.execute("SELECT value FROM meta WHERE key='fetched_at'").fetchone() or [None])[0]

    target = None
    if not args.dry_run:
        from pymongo import MongoClient
        from pymongo.operations import SearchIndexModel

        uri = os.environ.get("MONGODB_URI")
        if not uri:
            sys.exit("MONGODB_URI is not set")
        client = MongoClient(uri, appname="chancenpilot-loader")
        client.admin.command("ping")
        target = client[os.environ.get("ANABIN_DB", "anabin")]
        for name in (*COLLECTIONS, "meta"):
            target.drop_collection(name)

    started = time.time()
    counts, buffers, samples = {}, {}, {}

    def flush(name):
        if buffers.get(name):
            if target is not None:
                target[name].insert_many(buffers[name], ordered=False)
            buffers[name] = []

    for name, doc in build(src):
        counts[name] = counts.get(name, 0) + 1
        samples.setdefault(name, doc)
        buffers.setdefault(name, []).append(doc)
        if len(buffers[name]) >= BATCH:
            flush(name)
    for name in list(buffers):
        flush(name)

    meta = {"_id": "anabin", "source": "anabin snapshot", "fetched_at": fetched_at,
            "loaded_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "counts": counts}

    if target is not None:
        target["meta"].insert_one(meta)
        for name, keys in INDEXES.items():
            for key in keys:
                target[name].create_index(key)
        for name, spec in SEARCH_INDEXES.items():
            try:
                target[name].create_search_index(SearchIndexModel(**spec))
                print(f"search index {spec['name']} on {name}: requested")
            except Exception as e:  # noqa: BLE001
                print(f"search index {spec['name']} on {name}: FAILED {e}", file=sys.stderr)
        live = {name: target[name].count_documents({}) for name in COLLECTIONS}
        if live != {k: counts.get(k, 0) for k in COLLECTIONS}:
            sys.exit(f"count mismatch: wrote {counts}, found {live}")
        stats = target.command("dbStats")
        print(f"storage: data {stats['dataSize'] / 1e6:.1f} MB, "
              f"storage {stats['storageSize'] / 1e6:.1f} MB, indexes {stats['indexSize'] / 1e6:.1f} MB")

    for name in COLLECTIONS:
        print(f"{name:14} {counts.get(name, 0):>7}")
    print(f"fetched_at {fetched_at}; {time.time() - started:.0f} s"
          + (" (dry run, nothing written)" if args.dry_run else ""))
    if args.dry_run:
        print(json.dumps(samples.get("degrees"), default=str, ensure_ascii=False, indent=1)[:1200])


if __name__ == "__main__":
    main()
