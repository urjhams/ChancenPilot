"""Collect reviewed official guidance; fail closed on access or reuse limits."""
import logging

from bs4 import BeautifulSoup
from common import Client, Skipped, manifest, metadata, now, outcome, reject_page, save_document

SOURCES = [
    ("miig-job-search", "Make it in Germany", "en",
     "https://www.make-it-in-germany.com/en/visa-recognition/opportunity-card/job-search"),
    ("miig-faq", "Make it in Germany", "en",
     "https://www.make-it-in-germany.com/en/visa-recognition/opportunity-card/questions-answers"),
    ("diplo-portal", "Federal Foreign Office", "de",
     "https://digital.diplo.de/chancenkarte"),
    ("diplo-bern", "Federal Foreign Office — Embassy Bern", "de",
     "https://bern.diplo.de/ch-de/service/visumundeinreise/chancenkarte-2658810"),
]


def extract_html(content):
    if not content.strip():
        raise ValueError("Empty guidance response")
    soup = BeautifulSoup(content, "html.parser")
    reject_page(soup)
    main = soup.select_one("main") or soup.select_one("article")
    if main is None:
        raise ValueError("No main/article content; possible JavaScript shell")
    for node in main.select("script,style,nav,footer,header,aside,form,iframe,video,img,svg,[role='navigation'],.cookie-banner"):
        node.decompose()
    if not main.select_one("h1,h2") or len(main.get_text(" ", strip=True)) < 700:
        raise ValueError("Insufficient substantive guidance content")
    if not any(term in main.get_text(" ", strip=True).lower() for term in ("opportunity card", "chancenkarte")):
        raise ValueError("Page does not concern the Opportunity Card")
    # Keep headings, definition lists/FAQ, tables, links and original text order.
    # The unmodified HTTP response is separately retained, not used as clean text.
    title = soup.title.get_text(" ", strip=True) if soup.title else None
    return title, str(main).encode("utf-8")


def collect(client):
    rows = []
    terms_error = None
    try:
        terms = client.review("miig-terms", "https://www.make-it-in-germany.com/en/footer-meta/legal-notice")
        if "non-commercial" not in terms or "unaltered" not in terms:
            raise Skipped("Make it in Germany terms changed; manual review required")
    except Exception as exc:
        terms_error = exc
    for doc_id, source, lang, url in SOURCES:
        record = metadata(doc_id, source, None, url, lang)
        try:
            client.allowed(url)
            if doc_id == "diplo-bern":
                client.review("bern-terms", "https://bern.diplo.de/ch-de/impressum")
                raise Skipped("Mission terms reserve all content rights; corpus reuse permission unestablished. Link/manual reference or obtain permission/export.")
            if doc_id.startswith("miig") and terms_error:
                raise Skipped("Reuse terms could not be verified: " + str(terms_error))
            response = client.get(url)
            record.update(final_url=response.url, retrieved_at=now())
            title, clean = extract_html(response.content)
            record.update(title=title, reuse="Attributed unaltered local non-commercial research only; broader use requires rights review")
            # Only save raw pages after substantive-content validation succeeds.
            from common import digest, write
            raw_path = f"data/raw/guidance/{doc_id}-{digest(response.content)[:16]}.response.html"
            write(client.root / raw_path, response.content)
            record.update(response_path=raw_path, response_sha256=digest(response.content))
            rows.append(save_document(client, record, clean, "html", "guidance"))
        except Exception as exc:
            rows.append(outcome(record, exc))
    return rows


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    client = Client()
    result = manifest(client, "guidance", collect(client))
    print(result["counts"])
    raise SystemExit(bool(result["counts"]["failed"] or result["counts"]["skipped"]))
