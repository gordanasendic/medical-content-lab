# The owner's decision: read her filled-in sheet, fingerprint the content, save the record.
# Only the owner runs this (through record_decision.py in the Terminal app).
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

from mclib import parse

SHEET_NAME = "07-approval-sheet.md"
RECORD_NAME = "decision.json"
LOG_NAME = "decision-log.md"
NOT_HASHED = {SHEET_NAME, RECORD_NAME, ".DS_Store"}   # files that are not package content
DECISIONS = {"approve": "approve", "approved": "approve", "approval": "approve",
             "revise": "revise", "revised": "revise", "revision": "revise",
             "reject": "reject", "rejected": "reject"}
CHECK_LINE = re.compile(r"^q(\d+)\s*:\s*(.*?)\s*$", re.IGNORECASE)
ISSUE = re.compile(r"^issue\s*[-–—:]?\s*(.*)$", re.IGNORECASE)


class DecisionError(Exception):
    """The sheet is incomplete or a decision already exists; .problems lists what to fix."""

    def __init__(self, problems):
        super().__init__("; ".join(problems))
        self.problems = list(problems)


def _labelled(text: str, label: str, stop_labels) -> str:
    # The value after "Label:", plus any following lines until the next label.
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.lower().startswith(label.lower() + ":"):
            value = [line[len(label) + 1:].strip()]
            for nxt in lines[i + 1:]:
                if any(nxt.lower().startswith(s.lower() + ":") for s in stop_labels) or nxt.startswith(">"):
                    break
                value.append(nxt.strip())
            return " ".join(v for v in value if v).strip()
    return None


def parse_filled_sheet(sheet_md: str, question_numbers: list) -> dict:
    # Read sections D and E only (section B may quote the reviewer's own "Q1:" lines).
    problems = []
    checklist_text = parse.section(sheet_md, "D. Your checklist") or ""
    decision_text = parse.section(sheet_md, "E. Your decision") or ""
    if not checklist_text:
        problems.append('The sheet has no "## D. Your checklist" section')
    if not decision_text:
        problems.append('The sheet has no "## E. Your decision" section')

    found = {}
    for line in checklist_text.splitlines():
        m = CHECK_LINE.match(line.strip())
        if m:
            found[int(m.group(1))] = m.group(2)
    checklist = {}
    for n in question_numbers:
        value = found.get(n)
        if value is None:
            problems.append(f"Q{n}: the line is missing")
        elif not value:
            problems.append(f"Q{n}: not filled in (write ok, or issue - and a short note)")
        elif value.lower().rstrip(".!") in ("ok", "okay", "fine"):
            checklist[f"Q{n}"] = {"status": "ok", "note": ""}
        elif ISSUE.match(value):
            note = ISSUE.match(value).group(1).strip()
            if note:
                checklist[f"Q{n}"] = {"status": "issue", "note": note}
            else:
                problems.append(f"Q{n}: an issue needs a short note (issue - what is wrong)")
        else:
            problems.append(f'Q{n}: "{value}" is unclear (write ok, or issue - and a short note)')

    labels = ["Decision", "Reason", "Notes for the writer"]
    raw = _labelled(decision_text, "Decision", labels)
    word = (raw or "").split()[0].lower().strip(".,!") if (raw or "").split() else ""
    chosen = DECISIONS.get(word)
    if raw is None:
        problems.append("Decision: the line is missing")
    elif not chosen:
        problems.append(f'Decision: "{raw}" is not approve, revise or reject' if raw else "Decision: not filled in")
    reason = _labelled(decision_text, "Reason", labels)
    if not reason:
        problems.append("Reason: required, please write one")
    notes = _labelled(decision_text, "Notes for the writer", labels) or ""
    if chosen == "revise" and not notes:
        problems.append("Notes for the writer: required when the decision is revise")

    if problems:
        raise DecisionError(problems)
    return {"decision": chosen, "reason": reason, "notes": notes, "checklist": checklist}


def content_hash(version_dir: Path) -> str:
    # One SHA-256 fingerprint over every content file's name and bytes, in a fixed order.
    folder = Path(version_dir)
    digest = hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.is_file() and p.name not in NOT_HASHED):
        digest.update(path.relative_to(folder).as_posix().encode("utf-8") + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


def read_record(version_dir: Path):
    path = Path(version_dir) / RECORD_NAME
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def record(version_dir: Path, root: Path, now: str = None) -> dict:
    # Check everything first; write the record and the log row only if the sheet is complete.
    folder = Path(version_dir)
    if (folder / RECORD_NAME).exists():
        raise DecisionError([f"A decision is already recorded for {folder}; it cannot be changed. "
                             "To change course, start a new version."])
    sheet_path = folder / SHEET_NAME
    if not sheet_path.is_file():
        raise DecisionError([f"No approval sheet at {sheet_path}. Build it first with: mcl.py sheet"])
    questions_path = folder / "04-questions.md"
    numbers = [q["number"] for q in parse.parse_questions(
        questions_path.read_text(encoding="utf-8") if questions_path.is_file() else "")]
    if not numbers:
        raise DecisionError(["The package has no questions (04-questions.md is missing or empty)"])

    result = parse_filled_sheet(sheet_path.read_text(encoding="utf-8"), numbers)
    entry = {
        "topic": folder.parent.name,
        "version": folder.name,
        "decision": result["decision"],
        "reason": result["reason"],
        "notes": result["notes"],
        "checklist": result["checklist"],
        "content_sha256": content_hash(folder),
        "recorded_at": now or datetime.now().isoformat(timespec="seconds"),
    }
    (folder / RECORD_NAME).write_text(json.dumps(entry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    log = Path(root) / "packages" / LOG_NAME
    log.parent.mkdir(parents=True, exist_ok=True)
    if not log.exists():
        log.write_text("# Decision log\n\nEvery decision the owner recorded, oldest first.\n\n"
                       "| Recorded | Topic | Version | Decision | Reason | Content fingerprint (SHA-256) |\n"
                       "|---|---|---|---|---|---|\n", encoding="utf-8")
    reason = entry["reason"].replace("|", "/")
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"| {entry['recorded_at']} | {entry['topic']} | {entry['version']} | "
                f"{entry['decision']} | {reason} | {entry['content_sha256']} |\n")
    return entry


def is_finished(version_dir: Path) -> bool:
    # Finished = an "approve" record exists AND the content still matches its fingerprint.
    entry = read_record(version_dir)
    return bool(entry and entry.get("decision") == "approve"
                and entry.get("content_sha256") == content_hash(version_dir))
