# The command-line entry for the pipeline's scripts.
# Example: python3 medical-content/scripts/mcl.py validate
import argparse
import sys
from pathlib import Path

from mclib import config


def cmd_validate(args) -> int:
    # Check the topic list against the exam profile and report in plain words.
    root = Path(args.root)
    profile = config.load_profile(root / "profiles" / f"{args.exam}.toml")
    topics = config.load_topics(root / "topics" / f"{args.exam}.toml")
    errors = config.validate_topics(topics, profile)
    if errors:
        print("Problems in the topic list:")
        for e in errors:
            print(f"- {e}")
        return 1
    print(f"Topic list OK: {len(topics['topics'])} topics")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="mcl", description="Medical content pipeline scripts")
    parser.add_argument("--root", default=".", help="the project folder (default: current folder)")
    parser.add_argument("--exam", default="teas-ap", help="exam profile id (default: teas-ap)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate", help="check the topic list").set_defaults(func=cmd_validate)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
