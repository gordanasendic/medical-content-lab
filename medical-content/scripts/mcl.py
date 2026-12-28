# The command-line entry for the pipeline's scripts.
# Example: python3 medical-content/scripts/mcl.py validate
import argparse
import sys
from pathlib import Path

from mclib import checks, config, fetch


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


def cmd_fetch(args) -> int:
    # Step 1: save every source page of one topic into <version-dir>/01-sources/.
    root = Path(args.root)
    profile = config.load_profile(root / "profiles" / f"{args.exam}.toml")
    topics = config.load_topics(root / "topics" / f"{args.exam}.toml")
    try:
        topic = config.get_topic(topics, args.topic_id)
    except KeyError as e:
        print(e.args[0])
        return 1
    out_dir = root / args.version_dir / "01-sources"
    try:
        paths = fetch.save_sources(topic, profile, out_dir)
    except fetch.SourceError as e:
        print(f"Nothing was saved. {e}")
        return 1
    print(f"Saved {len(paths)} pages and SOURCES.md in {out_dir}")
    return 0


def cmd_check(args) -> int:
    # Step 5: run the automatic checks on a package and write 05-checks.md and 05-checks.json.
    # Always ends normally: a failed check is reported, it never stops the pipeline.
    root = Path(args.root)
    profile = config.load_profile(root / "profiles" / f"{args.exam}.toml")
    topics = config.load_topics(root / "topics" / f"{args.exam}.toml")
    try:
        topic = config.get_topic(topics, args.topic_id)
    except KeyError as e:
        print(e.args[0])
        return 1
    folder = root / args.version_dir
    if not folder.is_dir():
        print(f"No package folder at {folder}")
        return 1
    results = checks.run_checks(folder, profile, topic)
    checks.write_report(results, folder)
    passed = sum(r["passed"] for r in results)
    print(f"{passed} of {len(results)} checks passed")
    for r in results:
        if not r["passed"]:
            print(f"- FAILED {r['id']}: {r['detail']}")
    print(f"Report: {folder / '05-checks.md'}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="mcl", description="Medical content pipeline scripts")
    parser.add_argument("--root", default=".", help="the project folder (default: current folder)")
    parser.add_argument("--exam", default="teas-ap", help="exam profile id (default: teas-ap)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate", help="check the topic list").set_defaults(func=cmd_validate)
    p_fetch = sub.add_parser("fetch", help="step 1: save a topic's source pages as text")
    p_fetch.add_argument("topic_id", help="for example: heart-blood-flow")
    p_fetch.add_argument("version_dir", help="for example: packages/heart-blood-flow/v1")
    p_fetch.set_defaults(func=cmd_fetch)
    p_check = sub.add_parser("check", help="step 5: run the automatic checks on a package")
    p_check.add_argument("topic_id", help="for example: heart-blood-flow")
    p_check.add_argument("version_dir", help="for example: packages/heart-blood-flow/v1")
    p_check.set_defaults(func=cmd_check)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
