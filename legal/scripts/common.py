"""Shared Phase 1 transport, provenance and storage. No credentials required."""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
import re
import time
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
AGENT = "ChancenPilotLegalCollector/0.1 (local official-source research)"
LOG = logging.getLogger("legal")


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(content):
    return hashlib.sha256(content).hexdigest()


def write(path, content):
    """Atomic replacement; identical content leaves the existing file intact."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() == content:
        return
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_bytes(content)
    temp.replace(path)


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


class Skipped(Exception):
    pass


class Client:
    def __init__(self, root=ROOT, delay=1.2, session=None):
        self.root = Path(root)
        self.delay = delay
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": AGENT})
        self.last = 0.0
        self.rules = {}
        self.evidence = []

    def request(self, url, redirects=0):
        """Three total attempts; no retries of challenges or permanent errors."""
        if redirects > 5:
            raise ValueError("Too many redirects")
        for attempt in range(3):
            time.sleep(max(0, self.delay - (time.monotonic() - self.last)))
            try:
                self.last = time.monotonic()
                response = self.session.get(url, timeout=(10, 40), allow_redirects=False)
                if response.status_code in (301, 302, 303, 307, 308):
                    target = urljoin(url, response.headers["Location"])
                    self.allowed(target)
                    return self.request(target, redirects + 1)
                if response.status_code in (429, 500, 502, 503, 504):
                    response.raise_for_status()
                response.raise_for_status()
                return response
            except (requests.Timeout, requests.ConnectionError, requests.HTTPError) as exc:
                status = getattr(getattr(exc, "response", None), "status_code", None)
                if attempt == 2 or (status is not None and status not in (429, 500, 502, 503, 504)):
                    raise
                wait = min(30, 2 ** (attempt + 1))
                if status == 429:
                    retry_after = exc.response.headers.get("Retry-After", "")
                    if retry_after.isdigit():
                        if int(retry_after) > 30:
                            raise Skipped("Retry-After exceeds this bounded collection window")
                        wait = max(wait, int(retry_after))
                LOG.warning("Temporary fetch failure %s; retry %s/2", url, attempt + 1)
                time.sleep(wait)

    def evidence_file(self, label, response):
        content = response.content
        path = Path("data/access") / (label + "-" + digest(content)[:16] + ".txt")
        write(self.root / path, content)
        self.evidence.append({"url": response.url, "retrieved_at": now(),
                              "sha256": digest(content), "path": path.as_posix()})

    def allowed(self, url):
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.hostname not in {
            "www.gesetze-im-internet.de", "www.make-it-in-germany.com",
            "digital.diplo.de", "bern.diplo.de",
        }:
            raise Skipped("Redirect/source outside reviewed HTTPS hosts: " + url)
        origin = f"https://{parsed.netloc}"
        if origin not in self.rules:
            # Install conservative placeholder to prevent robots redirect recursion.
            self.rules[origin] = None
            response = self.request(origin + "/robots.txt")
            self.evidence_file(parsed.hostname + "-robots", response)
            text = response.content.decode("utf-8", errors="strict")
            if "<html" in text.lower():
                raise Skipped("Robots response is HTML; access policy unknown")
            # Diplo currently serializes directives on a single line.
            text = re.sub(r"(?i)(?<=\S)\s+(?=(?:Disallow|Allow|User-agent|Sitemap):)", "\n", text)
            rules = RobotFileParser()
            rules.parse(text.splitlines())
            self.rules[origin] = rules
        rules = self.rules[origin]
        if rules is None or not rules.can_fetch(AGENT, url):
            raise Skipped("robots.txt disallows collection or policy unavailable: " + url)
        time.sleep(0 if rules.crawl_delay(AGENT) is None else rules.crawl_delay(AGENT))

    def get(self, url):
        self.allowed(url)
        return self.request(url)

    def review(self, label, url):
        response = self.get(url)
        soup = BeautifulSoup(response.content, "html.parser")
        reject_page(soup)
        self.evidence_file(label, response)
        return soup.get_text(" ", strip=True)


def reject_page(soup):
    title = soup.title.get_text(" ", strip=True).lower() if soup.title else ""
    if any(token in title for token in ("radware", "access denied", "just a moment", "captcha", "404", "error")):
        raise Skipped("Anti-bot/error page rejected: " + title)


def save_document(client, record, content, suffix, category):
    if not content:
        raise ValueError("Empty document")
    sha = digest(content)
    path = Path("data/raw") / category / f"{record['id']}-{sha[:16]}.{suffix}"
    write(client.root / path, content)
    record.update(status="success", sha256=sha, size_bytes=len(content),
                  path=path.as_posix(), content_format=suffix)
    return record


def metadata(doc_id, source, title, url, language, section=None):
    return {"id": doc_id, "source_name": source, "title": title,
            "original_url": url, "final_url": None, "language": language,
            "retrieved_at": None, "legal_section": section,
            "publication_date": None, "amendment_date": None, "valid_from": None,
            "content_format": None, "sha256": None}


def outcome(record, exc):
    record.update(status="skipped" if isinstance(exc, Skipped) else "failed", error=str(exc),
                  attempted_at=now())
    LOG.error("%s: %s", record["id"], exc)
    return record


def manifest(client, name, records):
    seen = {}
    for row in records:
        if row.get("sha256"):
            if row["sha256"] in seen:
                row["duplicate_of"] = seen[row["sha256"]]
            else:
                seen[row["sha256"]] = row["id"]
    result = {"schema_version": 1, "phase": 1, "generated_at": now(),
              "documents": records, "access_evidence": client.evidence,
              "counts": {s: sum(r["status"] == s for r in records)
                         for s in ("success", "failed", "skipped")},
              "document_bytes": sum(r.get("size_bytes", 0) for r in records)}
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    write(client.root / f"data/manifests/{name}-{stamp}.json", json_bytes(result))
    write(client.root / f"data/manifests/{name}-latest.json", json_bytes(result))
    return result
