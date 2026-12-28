# Step 7: build the approval sheet the owner fills in (sections A to E).
import json
import re
from datetime import date
from pathlib import Path

from mclib import parse

SHEET_NAME = "07-approval-sheet.md"


def _checks_section(folder: Path) -> list:
    # A. Automatic checks, failures first (read from 05-checks.json).
    path = folder / "05-checks.json"
    if not path.is_file():
        return ["**The automatic checks have not been run for this version.**"]
    results = json.loads(path.read_text(encoding="utf-8"))
    failed = [r for r in results if not r["passed"]]
    passed = [r for r in results if r["passed"]]
    lines = [f"{len(passed)} of {len(results)} checks passed.", ""]
    if failed:
        lines += ["**Failed:**", ""] + [f"- FAILED **{r['id']}**: {r['detail']}" for r in failed] + [""]
    lines += ["Passed: " + ", ".join(r["id"] for r in passed)] if passed else []
    return lines


def _review_section(review: str, heading: str) -> str:
    # One section of 06-review.md, copied word for word.
    text = parse.section(review, heading)
    return text.strip() if text and text.strip() else "(nothing listed)"


def build_sheet(version_dir: Path, topic: dict) -> str:
    folder = Path(version_dir)
    version = folder.name[1:] if folder.name.startswith("v") else folder.name
    questions = parse.parse_questions((folder / "04-questions.md").read_text(encoding="utf-8")
                                      if (folder / "04-questions.md").is_file() else "")
    review_path = folder / "06-review.md"
    review = review_path.read_text(encoding="utf-8") if review_path.is_file() else None

    lines = [
        "# Approval sheet",
        "",
        f"PACKAGE: {topic['title']} · version {version}",
        f"Topic id: {topic['id']} · sheet built {date.today().isoformat()}",
        "",
        "> How to fill this in: read sections A to C, then fill in D and E below and save.",
        "> Then record your decision yourself in the Terminal app:",
        f"> `python3 medical-content/scripts/record_decision.py {folder.as_posix()}`",
        "",
        "## A. Automatic checks",
        "",
    ] + _checks_section(folder) + ["", "## B. Reviewer findings", ""]

    if review is None:
        lines += ["**No review found (06-review.md is missing). The independent review has not been done.**"]
    else:
        for heading in ["Flagged findings", "Claim by claim", "Question by question"]:
            lines += [f"### {heading}", "", _review_section(review, heading), ""]

    lines += ["## C. Not checked by the AI", ""]
    lines += [_review_section(review, "Not checked by the AI") if review else "(no review, so nothing was checked by the AI reviewer)"]

    lines += [
        "",
        "## D. Your checklist",
        "",
        "> For each question: one best answer · plausible distractors · clear · fits objective · right level.",
        "> After each question number write `ok`, or `issue - ` and a short note.",
        "",
    ] + [f"Q{q['number']}: " for q in questions] + [
        "",
        "## E. Your decision",
        "",
        "> Decision: approve, revise or reject. Reason: required.",
        "> Notes for the writer: required when the decision is revise.",
        "",
        "Decision: ",
        "Reason: ",
        "Notes for the writer: ",
        "",
    ]
    return "\n".join(lines)


def write_sheet(version_dir: Path, topic: dict) -> Path:
    # Never overwrite a sheet: the owner may already have filled it in.
    path = Path(version_dir) / SHEET_NAME
    if path.exists():
        raise FileExistsError(f"An approval sheet already exists at {path}; it was not changed.")
    path.write_text(build_sheet(version_dir, topic), encoding="utf-8")
    return path
