# Step 1: download each source page and save only its teaching text (no menus, no images).
import html as html_lib
import re
import urllib.error
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Optional

USER_AGENT = "medical-content-lab/0.1"
MIN_TEXT_CHARS = 200  # less text than this means the page has probably moved or is empty

# Parts of a page we never keep: scripts, menus, headers, footers, images and figures.
SKIP_TAGS = {"script", "style", "nav", "header", "footer", "noscript", "img", "figure", "svg", "aside", "form", "button"}
VOID_TAGS = {"img", "br", "hr", "meta", "link", "input", "source", "wbr"}
# Page parts marked with these words (in their class or id) are menus, page links or
# citation boxes, not teaching text, so they are skipped too.
SKIP_CLASS_WORDS = ("breadcrumb", "menu", "pgnav", "citation", "visually-hidden", "language",
                    "more-info", "share", "social", "book-name", "page-links")
SKIP_ROLES = {"navigation", "banner", "contentinfo", "search"}
BLOCK_TAGS = {"p", "div", "section", "article", "ul", "ol", "li", "table", "tr", "td", "th",
              "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "dd", "dt", "br", "main", "body"}


class SourceError(Exception):
    """A source page could not be saved (missing, moved or almost empty)."""


class _TextParser(HTMLParser):
    # Walks through the page's HTML and collects readable lines of text.
    def __init__(self, main_only: bool):
        super().__init__(convert_charrefs=True)
        self.main_only = main_only
        self.in_main = 0        # how deep we are inside <main>
        self.skip_depth = 0     # how deep we are inside something we skip
        self.stack = []         # open tags, each with a flag "did this start a skip?"
        self.lines = []         # finished lines: (kind, text)
        self.buffer = []        # text of the line being built
        self.kind = "p"         # what the current line is: p, li or h1..h6

    def _flush(self):
        # Finish the current line, if it has any text.
        text = " ".join("".join(self.buffer).split())
        if text:
            self.lines.append((self.kind, text))
        self.buffer = []
        self.kind = "p"

    def _capturing(self) -> bool:
        # Keep text only inside <main> (when asked) and outside skipped parts.
        return self.skip_depth == 0 and (self.in_main > 0 or not self.main_only)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        marker = (attrs.get("class") or "") + " " + (attrs.get("id") or "")
        skip = (tag in SKIP_TAGS
                or (attrs.get("role") or "") in SKIP_ROLES
                or any(w in marker.lower() for w in SKIP_CLASS_WORDS))
        if tag in BLOCK_TAGS:
            self._flush()
            if re.fullmatch(r"h[1-6]", tag):
                self.kind = tag
            elif tag == "li":
                self.kind = "li"
        if tag in VOID_TAGS:
            return  # tags like <img> have no end tag and no text of their own
        if tag == "main":
            self.in_main += 1
        if skip:
            self.skip_depth += 1
        self.stack.append((tag, skip))

    def handle_endtag(self, tag):
        if tag in VOID_TAGS or not any(t == tag for t, _ in self.stack):
            return
        if tag in BLOCK_TAGS:
            self._flush()
        # Close tags until we reach the matching one (pages are not always tidy).
        while self.stack:
            open_tag, skip = self.stack.pop()
            if skip:
                self.skip_depth -= 1
            if open_tag == "main":
                self.in_main -= 1
            if open_tag == tag:
                break

    def handle_data(self, data):
        if self._capturing():
            self.buffer.append(data)

    def result(self) -> str:
        # Turn lines into simple Markdown: "#" headings, "- " list items, blank lines between blocks.
        self._flush()
        out = []
        for kind, text in self.lines:
            if kind.startswith("h"):
                out.append("\n" + "#" * int(kind[1]) + " " + text + "\n")
            elif kind == "li":
                out.append("- " + text)
            else:
                out.append("\n" + text + "\n")
        return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"


def html_to_text(html: str) -> str:
    # Keep only the teaching text: inside <main> when the page has one, otherwise the whole page.
    has_main = re.search(r"<main\b", html, re.IGNORECASE) is not None
    parser = _TextParser(main_only=has_main)
    parser.feed(html)
    parser.close()
    return parser.result()


def find_last_updated(text: str) -> Optional[str]:
    # Find a "Last updated on June 25, 2025" or "Last Reviewed June 2018" date, if the page shows one.
    m = re.search(r"Last (?:updated|reviewed)(?: on)?:?\s+([A-Z][a-z]+(?: \d{1,2},)? \d{4})", text, re.IGNORECASE)
    return m.group(1) if m else None


def _all_text(html: str) -> str:
    # The whole page as plain text (used only to look for the page's date, which may sit outside <main>).
    return " ".join(html_lib.unescape(re.sub(r"<[^>]+>", " ", html)).split())


def fetch_page(url: str, timeout: int = 30) -> str:
    # Download one page (following redirects) and return its HTML.
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


def save_sources(topic: dict, profile: dict, out_dir: Path, fetcher=fetch_page, today: str = None) -> list:
    # Download every page the topic lists; save nothing unless every page worked.
    today = today or date.today().isoformat()
    pages = []
    for source in topic["sources"]:
        url = source["url"]
        try:
            html = fetcher(url)
        except urllib.error.HTTPError as e:
            raise SourceError(f"Could not fetch {url}: the website answered {e.code} {e.reason}") from e
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise SourceError(f"Could not fetch {url}: {e}") from e
        text = html_to_text(html)
        if len(text) < MIN_TEXT_CHARS:
            raise SourceError(f"Almost no text found at {url} ({len(text)} characters): the page may have moved")
        last_updated = find_last_updated(_all_text(html)) or "no date shown"
        pages.append((source, text, last_updated))

    # Every page worked: now write one file per page, plus the sources list.
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    credits = profile["credits"]
    written = []
    for source, text, last_updated in pages:
        header = (
            "---\n"
            f"title: {source['title']}\n"
            f"url: {source['url']}\n"
            f"agency: {source['agency']}\n"
            f"retrieved: {today}\n"
            f"source_last_updated: {last_updated}\n"
            f"credit: {credits[source['agency']]}\n"
            "---\n\n"
        )
        path = out_dir / f"{source['id']}.md"
        path.write_text(header + text, encoding="utf-8")
        written.append(path)

    # SOURCES.md: the list of pages and the credit lines, ready to copy into the lesson.
    agencies = []
    for source, _, _ in pages:
        if source["agency"] not in agencies:
            agencies.append(source["agency"])
    lines = ["## Sources", ""]
    lines += [f"- [{s['title']}]({s['url']}), retrieved {today}" for s, _, _ in pages]
    lines += [""] + [credits[a] for a in agencies] + [credits["ALL"]]
    (out_dir / "SOURCES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return written
