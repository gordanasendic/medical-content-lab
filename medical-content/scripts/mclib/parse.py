# Reads the package files (objectives, questions, links) into simple Python data.
import re
from typing import Optional
from urllib.parse import urlsplit, urlunsplit

OBJECTIVE_LINE = re.compile(r"^-\s*(O\d+):\s*(.+?)\s*$")
QUESTION_HEADING = re.compile(r"^##\s*Q(\d+)\s*(?:\((O\d+)\))?\s*$")
OPTION_LINE = re.compile(r"^([A-Z])\.\s+(.*?)\s*$")
ANSWER_LINE = re.compile(r"^Answer:\s*(.*?)\s*$", re.IGNORECASE)
EXPLANATION_LINE = re.compile(r"^-\s*([A-Z]):\s*(.*?)\s*$")
LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)\)")          # [text](url), but not ![...](...)
IMAGE_MD = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")              # ![alt](url)
IMAGE_HTML = re.compile(r"<img\b[^>]*?(?:src=[\"']([^\"']*)[\"'])?[^>]*>", re.IGNORECASE)


def parse_objectives(md: str):
    # Objectives come before "## Question plan"; the plan lines come after it.
    objectives, plan = [], {}
    in_plan = False
    for line in md.splitlines():
        if line.strip().lower().startswith("## question plan"):
            in_plan = True
            continue
        m = OBJECTIVE_LINE.match(line.strip())
        if not m:
            continue
        if in_plan:
            plan[m.group(1)] = [q.strip() for q in m.group(2).split(",") if q.strip()]
        else:
            objectives.append((m.group(1), m.group(2)))
    return objectives, plan


def parse_questions(md: str) -> list:
    # Split the file at each "## Q<n> (O<k>)" heading and read each block's parts.
    questions, current = [], None
    for raw in md.splitlines():
        line = raw.strip()
        heading = QUESTION_HEADING.match(line)
        if heading:
            current = {"number": int(heading.group(1)), "objective": heading.group(2), "stem": "",
                       "options": {}, "answer": None, "answer_lines": [], "explanations": {},
                       "_stem": [], "_in_why": False}
            questions.append(current)
            continue
        if current is None or not line:
            continue
        if line.lower().startswith("why each option"):
            current["_in_why"] = True
        elif line.lower().startswith("also draws on"):
            continue
        elif current["_in_why"] and EXPLANATION_LINE.match(line):
            m = EXPLANATION_LINE.match(line)
            current["explanations"][m.group(1)] = m.group(2)
        elif ANSWER_LINE.match(line):
            current["answer_lines"].append(ANSWER_LINE.match(line).group(1))
        elif OPTION_LINE.match(line) and not current["_in_why"]:
            m = OPTION_LINE.match(line)
            current["options"][m.group(1)] = m.group(2)
        elif not current["options"] and not current["_in_why"]:
            current["_stem"].append(line)  # lines before the first option are the stem
    for q in questions:
        q["stem"] = " ".join(q.pop("_stem"))
        q.pop("_in_why")
        # The key counts only when there is exactly one "Answer:" line holding one letter.
        if len(q["answer_lines"]) == 1 and re.fullmatch(r"[A-Z]", q["answer_lines"][0]):
            q["answer"] = q["answer_lines"][0]
    return questions


def find_links(md: str) -> list:
    # Every [text](url) link, as (text, url); images are left out (see find_images).
    return [(m.group(1).strip(), m.group(2)) for m in LINK.finditer(md)]


def find_images(md: str) -> list:
    # Every image, written as ![alt](url) or as an HTML <img> tag.
    return [m.group(1) for m in IMAGE_MD.finditer(md)] + [m.group(1) or "<img>" for m in IMAGE_HTML.finditer(md)]


def normalize_url(url: str) -> str:
    # Make small spelling differences match: http/https, capital letters in the host,
    # a trailing slash, and a "#section" ending all point to the same page.
    parts = urlsplit(url.strip())
    path = parts.path.rstrip("/")
    return urlunsplit(("https", parts.netloc.lower(), path, parts.query, ""))


def read_header(md: str) -> dict:
    # Read the "---" header at the top of a saved source page into a dictionary.
    header = {}
    lines = md.splitlines()
    if not lines or lines[0].strip() != "---":
        return header
    for line in lines[1:]:
        if line.strip() == "---":
            break
        key, _, value = line.partition(":")
        header[key.strip()] = value.strip()
    return header


def section(md: str, heading: str) -> Optional[str]:
    # The text under "## <heading>", up to the next "## " heading; None if the heading is missing.
    m = re.search(rf"^##\s*{re.escape(heading)}\s*$", md, re.MULTILINE | re.IGNORECASE)
    if not m:
        return None
    rest = md[m.end():]
    nxt = re.search(r"^##\s", rest, re.MULTILINE)
    return rest[: nxt.start()] if nxt else rest
