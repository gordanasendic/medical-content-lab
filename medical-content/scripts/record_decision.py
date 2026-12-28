# The owner records her decision on a package. Run it yourself in the Terminal app:
#   python3 medical-content/scripts/record_decision.py packages/<topic-id>/v<N>
# It reads your filled-in approval sheet and saves your decision with a content fingerprint.
# If anything is missing, it records nothing and lists exactly what to fix.
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mclib import decision  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Record the owner's decision on one package version")
    parser.add_argument("version_dir", help="for example: packages/heart-blood-flow/v1")
    args = parser.parse_args(argv)
    folder = Path(args.version_dir)
    if not folder.is_dir():
        print(f"No package folder at {folder}")
        return 1
    # The project folder is the one that holds "packages" (two levels above the version folder).
    root = folder.resolve().parent.parent.parent
    try:
        entry = decision.record(folder, root)
    except decision.DecisionError as e:
        print("Nothing was recorded. Please fix these in the approval sheet, save it, and run this again:")
        for problem in e.problems:
            print(f"- {problem}")
        return 1
    issues = sum(1 for c in entry["checklist"].values() if c["status"] == "issue")
    print(f"Recorded: {entry['decision']} for {entry['topic']} {entry['version']} "
          f"({len(entry['checklist'])} questions checked, {issues} with an issue).")
    print(f"Content fingerprint: {entry['content_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
