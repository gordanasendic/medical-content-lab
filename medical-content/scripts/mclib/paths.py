# Where each package and each step's files live.
from pathlib import Path
from typing import Optional

# The file(s) each pipeline step writes inside a version folder.
STEP_FILES = {
    1: ["01-sources"],
    2: ["02-objectives.md"],
    3: ["03-lesson.md"],
    4: ["04-questions.md"],
    5: ["05-checks.md", "05-checks.json"],
    6: ["06-review.md"],
    7: ["07-approval-sheet.md"],
}


def package_dir(root: Path, topic_id: str) -> Path:
    # All versions of one topic live in packages/<topic-id>/.
    return Path(root) / "packages" / topic_id


def version_dir(root: Path, topic_id: str, n: int) -> Path:
    # One version folder: packages/<topic-id>/v<n>/.
    return package_dir(root, topic_id) / f"v{n}"


def latest_version(root: Path, topic_id: str) -> Optional[int]:
    # The highest version number that exists, or None if the topic has no package yet.
    folder = package_dir(root, topic_id)
    if not folder.is_dir():
        return None
    numbers = [int(p.name[1:]) for p in folder.iterdir()
               if p.is_dir() and p.name.startswith("v") and p.name[1:].isdigit()]
    return max(numbers) if numbers else None
