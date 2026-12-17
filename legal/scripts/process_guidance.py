"""Offline extension interface for future, approved guidance HTML.

Not called by the statutory MVP pipeline. Returned blocks still need approved
source metadata before becoming PRD documents. Fixtures are never corpus data.
"""
from bs4 import BeautifulSoup, NavigableString

from process_legal import estimate_tokens, normalize


def guidance_sections(html, target_tokens=400):
    """Split at headings and group whole body blocks near a 400-token estimate.

    Preserve sentences, FAQ details, lists and tables as atomic blocks; flag
    oversized blocks instead of silently truncating/splitting them.
    """
    if target_tokens < 1:
        raise ValueError("Guidance target must be positive")
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("main,article")
    if main is None:
        raise ValueError("Future guidance must have a reviewed main/article container")
    for node in main.select("script,style,nav,footer,aside,form,iframe,img,svg,.cookie-banner,[role='navigation']"):
        node.decompose()

    def events(node):
        if isinstance(node, NavigableString):
            if str(node).strip():
                yield "body", normalize(str(node)), []
        elif node.name in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            yield node.name, node.get_text(" ", strip=True), []
        elif node.name in {"p", "ul", "ol", "dl", "table", "details", "blockquote"}:
            tables = []
            for table in ([node] if node.name == "table" else node.select("table")):
                tables.append({"rows": [[cell.get_text(" ", strip=True) for cell in row.select("th,td")]
                                         for row in table.select("tr")]})
            yield "body", node.get_text(" ", strip=True), tables
        else:
            for child in node.children:
                yield from events(child)

    chunks, path, pending = [], [], []

    def flush():
        if not pending:
            return
        text = "\n".join([title for _, title in path] + [text for text, _ in pending])
        chunks.append({"heading_path": [title for _, title in path], "text": text,
                       "estimated_tokens": estimate_tokens(text),
                       "tables": [table for _, tables in pending for table in tables],
                       "review_flags": ["oversized_guidance_block"] if estimate_tokens(text) > target_tokens else []})
        pending.clear()

    for kind, text, tables in events(main):
        if not text:
            continue
        if kind.startswith("h"):
            flush()
            level = int(kind[1])
            path = [(l, t) for l, t in path if l < level] + [(level, text)]
        else:
            candidate = "\n".join([title for _, title in path] + [t for t, _ in pending] + [text])
            if pending and estimate_tokens(candidate) > target_tokens:
                flush()
            pending.append((text, tables))
    flush()
    return chunks
