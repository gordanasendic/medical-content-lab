# Step 5: automatic checks on a package. Each check gives {"id", "passed", "detail"}.
# A failed check never stops the pipeline; it is shown on the approval sheet.
import json
import re
from pathlib import Path

from mclib import parse

LESSON_HEADINGS = ["Core lesson", "Diagram brief", "Why it matters", "Common confusions", "Sources"]
IMAGE_ENDINGS = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".bmp", ".tif", ".tiff")
CONTENT_FILES = ["02-objectives.md", "03-lesson.md", "04-questions.md"]


def _read(folder: Path, name: str) -> str:
    # A missing file reads as empty text, so every check can still run.
    path = folder / name
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _result(check_id: str, problems: list) -> dict:
    return {"id": check_id, "passed": not problems, "detail": "; ".join(problems)}


def _saved_pages(folder: Path) -> dict:
    # The source pages saved in step 1, as {normalized url: title}.
    pages = {}
    for path in sorted((folder / "01-sources").glob("*.md")):
        if path.name == "SOURCES.md":
            continue
        header = parse.read_header(path.read_text(encoding="utf-8"))
        if header.get("url"):
            pages[parse.normalize_url(header["url"])] = (header.get("title", ""), header.get("agency", ""))
    return pages


def _find_phrases(phrases, texts: dict) -> list:
    # Which phrases appear (as whole words, any capitals) in which files.
    found = []
    for name, text in texts.items():
        for phrase in phrases:
            if re.search(r"\b" + re.escape(phrase.lower()) + r"\b", text.lower()):
                found.append(f'"{phrase}" in {name}')
    return found


def _wording(explanation: str, option: str) -> str:
    # The explanation's wording with the option's own name taken out, so that
    # "Mitral valve is not the answer" and "Aortic valve is not the answer" look the same.
    text = explanation.lower()
    if option.strip():
        text = text.replace(option.lower().strip(), "{option}")
    return " ".join(re.sub(r"[^a-z0-9{}]+", " ", text).split())


def _explanation_problems(questions: list, min_words: int) -> list:
    # Catch explanations that say nothing: too short, the same sentence pattern
    # reused across options, or two options in one question explained identically.
    problems, uses = [], {}
    for q in questions:
        qid = f"Q{q['number']}"
        seen_in_question = {}
        for letter, text in q["explanations"].items():
            words = len(text.split())
            if words < min_words:
                problems.append(f"{qid} option {letter}: only {words} words")
            wording = _wording(text, q["options"].get(letter, ""))
            uses.setdefault(wording, []).append(f"{qid}{letter}")
            if wording in seen_in_question:
                problems.append(f"{qid}: options {seen_in_question[wording]} and {letter} have the same explanation")
            seen_in_question[wording] = letter
    for wording, where in uses.items():
        if len(where) >= 3:
            problems.append(f"same wording in {len(where)} explanations ({', '.join(where[:6])}"
                            f"{', ...' if len(where) > 6 else ''}): \"{wording[:60]}\"")
    return problems


LIST_ITEM = re.compile(r"^\s*(?:[-*]|\d+\.)\s+")


def _sentences(text: str) -> list:
    # Split text into sentences at ".", "!" or "?" followed by a space (or the end).
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+", text.strip()) if x.strip()]


def _length_problems(lesson: str, max_words: int, max_sentences: int) -> list:
    # Measure only what the student reads: source tags and bold marks are removed,
    # headings are skipped, and each list item counts as its own short paragraph.
    problems = []
    for heading in ["Core lesson", "Why it matters", "Common confusions"]:
        text = parse.section(lesson, heading) or ""
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", "", text).replace("**", "")
        blocks = []
        for para in re.split(r"\n\s*\n", text):
            current = []
            for line in para.splitlines():
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                if LIST_ITEM.match(line):
                    if current:
                        blocks.append(" ".join(current))
                    current = [LIST_ITEM.sub("", line)]
                else:
                    current.append(line.strip())
            if current:
                blocks.append(" ".join(current))
        for block in blocks:
            sentences = _sentences(block)
            if len(sentences) > max_sentences:
                problems.append(f'{heading}: a paragraph has {len(sentences)} sentences ("{block[:50]}...")')
            for sentence in sentences:
                words = len(sentence.split())
                if words > max_words:
                    problems.append(f'{heading}: a sentence has {words} words ("{sentence[:50]}...")')
    return problems


def run_checks(version_dir: Path, profile: dict, topic: dict) -> list:
    # topic: the topic being checked (from the topic list); its pages are the ones saved in 01-sources.
    folder = Path(version_dir)
    objectives_md, lesson, questions_md = (_read(folder, n) for n in CONTENT_FILES)
    objectives, plan = parse.parse_objectives(objectives_md)
    questions = parse.parse_questions(questions_md)
    results = []

    # 1. parts-present: every step's file exists, and the lesson has its five headings in order.
    problems = [f"{n} is missing or empty" for n in ["01-sources/SOURCES.md"] + CONTENT_FILES
                if not _read(folder, n).strip()]
    if lesson.strip():
        positions = []
        for h in LESSON_HEADINGS:
            m = re.search(rf"^##\s*{re.escape(h)}\s*$", lesson, re.MULTILINE | re.IGNORECASE)
            if m:
                positions.append(m.start())
            else:
                problems.append(f'lesson has no "## {h}" heading')
        if len(positions) == len(LESSON_HEADINGS) and positions != sorted(positions):
            problems.append("lesson headings are out of order")
    results.append(_result("parts-present", problems))

    # 2. objective-count: between the profile's minimum and maximum.
    low, high = profile["objectives"]["min"], profile["objectives"]["max"]
    n = len(objectives)
    results.append(_result("objective-count", [] if low <= n <= high else [f"{n} objectives; need {low} to {high}"]))

    # 3. objective-verbs: each objective starts with an allowed, observable verb.
    allowed = set(profile["allowed_verbs"])
    problems = []
    for oid, text in objectives:
        first = re.sub(r"[^A-Za-z]", "", text.split()[0]) if text.split() else ""
        if first.lower() not in allowed:
            problems.append(f'{oid} starts with "{first}" (not an allowed verb)')
    results.append(_result("objective-verbs", problems))

    # 4. question-plan: the plan covers every objective, and each question's tag matches the plan.
    problems = []
    objective_ids = [oid for oid, _ in objectives]
    for oid in objective_ids:
        if oid not in plan:
            problems.append(f"{oid} has no line in the question plan")
    for oid in plan:
        if oid not in objective_ids:
            problems.append(f"question plan names {oid}, which is not an objective")
    planned = {q: oid for oid, qs in plan.items() for q in qs}
    written = {f"Q{q['number']}": q["objective"] for q in questions}
    for qid, oid in planned.items():
        if qid not in written:
            problems.append(f"{qid} is in the plan but not written")
        elif written[qid] != oid:
            problems.append(f"{qid} is tagged {written[qid]} but planned for {oid}")
    for qid in written:
        if qid not in planned:
            problems.append(f"{qid} is written but not in the plan")
    results.append(_result("question-plan", problems))

    # 5. question-format: one stem, options A-D, exactly one key, every option explained.
    letters = profile["options"]
    problems = [] if questions else ["no questions found"]
    for q in questions:
        qid = f"Q{q['number']}"
        if not q["objective"]:
            problems.append(f"{qid} has no objective tag")
        if not q["stem"]:
            problems.append(f"{qid} has no question text")
        if list(q["options"]) != letters:
            problems.append(f"{qid} has options {', '.join(q['options']) or 'none'}; needs {', '.join(letters)}")
        if len(q["answer_lines"]) != 1:
            problems.append(f'{qid} has {len(q["answer_lines"])} "Answer:" lines; needs exactly 1')
        elif q["answer"] not in letters:
            problems.append(f'{qid} answer "{q["answer_lines"][0]}" is not one of {", ".join(letters)}')
        missing = [L for L in letters if not q["explanations"].get(L)]
        if missing:
            problems.append(f"{qid} has no explanation for option {', '.join(missing)}")
    results.append(_result("question-format", problems))

    # 6. questions-per-objective: exactly the profile's number of questions for each objective.
    need = profile["questions_per_objective"]
    counts = {oid: 0 for oid in objective_ids}
    for q in questions:
        if q["objective"] in counts:
            counts[q["objective"]] += 1
    problems = [f"{oid} has {c} questions; needs {need}" for oid, c in counts.items() if c != need]
    results.append(_result("questions-per-objective", problems))

    # 7. source-links: every link points to a saved source page, and its text is that page's title.
    pages = _saved_pages(folder)
    problems = []
    for name, text in [("03-lesson.md", lesson), ("04-questions.md", questions_md)]:
        for link_text, url in parse.find_links(text):
            page = pages.get(parse.normalize_url(url))
            if page is None:
                problems.append(f"{name}: {url} is not a saved source page")
            elif link_text != page[0]:
                problems.append(f'{name}: link text "{link_text}" should be "{page[0]}"')
    results.append(_result("source-links", problems))

    # 8. sources-block: the lesson's "## Sources" holds the page list and every needed credit line.
    block = parse.section(lesson, "Sources") or ""
    block_lines = {line.strip() for line in block.splitlines()}
    sources_md = _read(folder, "01-sources/SOURCES.md")
    needed = [line.strip() for line in sources_md.splitlines() if line.strip() and not line.startswith("#")]
    credits = profile["credits"]
    for agency in sorted({a for _, a in pages.values()}):
        if agency in credits and credits[agency] not in needed:
            needed.append(credits[agency])
    if credits["ALL"] not in needed:
        needed.append(credits["ALL"])
    problems = [f'missing: "{line}"' for line in needed if line not in block_lines]
    results.append(_result("sources-block", problems))

    # 9. no-images: no pictures and no links to picture files (text only).
    problems = []
    for name in CONTENT_FILES:
        text = _read(folder, name)
        problems += [f"{name}: image {src}" for src in parse.find_images(text)]
        problems += [f"{name}: link to image file {url}" for _, url in parse.find_links(text)
                     if url.lower().split("?")[0].endswith(IMAGE_ENDINGS)]
    results.append(_result("no-images", problems))

    # 10. no-verified-claims: nothing calls the content verified, fact-checked or similar.
    texts = {name: _read(folder, name) for name in CONTENT_FILES}
    results.append(_result("no-verified-claims", _find_phrases(profile["banned_phrases"], texts)))

    # 11. no-calls-to-action: no "watch a video", "visit our ...", "see your doctor" and the like.
    texts = {name: _read(folder, name) for name in ["03-lesson.md", "04-questions.md"]}
    results.append(_result("no-calls-to-action", _find_phrases(profile.get("calls_to_action", []), texts)))

    # 12. explanations-substantive: no empty or copy-paste explanations (quality is judged by people).
    problems = _explanation_problems(questions, profile.get("explanation_min_words", 8))
    if len(problems) > 8:
        problems = problems[:8] + [f"and {len(problems) - 8} more"]
    results.append(_result("explanations-substantive", problems))

    # 13. lesson-length: sentence and paragraph length limits from the profile (the owner's rules).
    problems = _length_problems(lesson, profile.get("max_sentence_words", 20), profile.get("max_paragraph_sentences", 3))
    if len(problems) > 8:
        problems = problems[:8] + [f"and {len(problems) - 8} more"]
    results.append(_result("lesson-length", problems))

    return results


def write_report(results: list, version_dir: Path) -> None:
    # 05-checks.md for people (failures first) and 05-checks.json for the scripts.
    folder = Path(version_dir)
    passed = [r for r in results if r["passed"]]
    failed = [r for r in results if not r["passed"]]
    lines = ["# Automatic checks", "", f"{len(passed)} of {len(results)} checks passed.", ""]
    if failed:
        lines += ["## Failed", ""] + [f"- **{r['id']}**: {r['detail']}" for r in failed] + [""]
    lines += ["## Passed", ""] + [f"- {r['id']}" for r in passed] + [""]
    (folder / "05-checks.md").write_text("\n".join(lines), encoding="utf-8")
    (folder / "05-checks.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
