# Reads the exam profile and the topic list, and checks the topic list for mistakes.
import tomllib
from pathlib import Path

# Information every topic and every source page must have.
TOPIC_KEYS = ["id", "title", "body_system", "depth", "out_of_scope", "sources"]
SOURCE_KEYS = ["id", "title", "url", "agency"]

# Sources we never use (their pages forbid use with AI without permission).
EXCLUDED_SITES = ["openstax.org"]


def load_profile(path: Path) -> dict:
    # Read the exam profile (TOML file) into a Python dictionary.
    with open(path, "rb") as f:
        return tomllib.load(f)


def load_topics(path: Path) -> dict:
    # Read the topic list (TOML file) into a Python dictionary.
    with open(path, "rb") as f:
        return tomllib.load(f)


def get_topic(topics: dict, topic_id: str) -> dict:
    # Find one topic by its id; say clearly which id is unknown.
    for topic in topics.get("topics", []):
        if topic.get("id") == topic_id:
            return topic
    raise KeyError(f"Unknown topic id: {topic_id!r}")


def validate_topics(topics: dict, profile: dict) -> list:
    # Return a list of problems in plain words; an empty list means all is well.
    errors = []
    agencies = [name for name in profile.get("credits", {}) if name != "ALL"]

    # The topic list must be meant for this exam profile.
    if topics.get("exam_profile") != profile.get("id"):
        errors.append(f"exam_profile is {topics.get('exam_profile')!r}, expected {profile.get('id')!r}")

    seen_topic_ids = set()
    for topic in topics.get("topics", []):
        name = topic.get("id", "(topic without id)")

        # Every topic needs all its parts.
        for key in TOPIC_KEYS:
            if key not in topic:
                errors.append(f"{name}: missing {key!r}")

        # Topic ids must be unique, because each one names a package folder.
        if name in seen_topic_ids:
            errors.append(f"{name}: duplicate topic id")
        seen_topic_ids.add(name)

        if not topic.get("depth"):
            errors.append(f"{name}: depth list is empty")

        seen_source_ids = set()
        for source in topic.get("sources", []):
            sid = source.get("id", "(source without id)")
            for key in SOURCE_KEYS:
                if key not in source:
                    errors.append(f"{name}/{sid}: missing {key!r}")

            # Source ids must be unique within a topic, because each one names a saved file.
            if sid in seen_source_ids:
                errors.append(f"{name}/{sid}: duplicate source id")
            seen_source_ids.add(sid)

            # Only agencies we have a credit line for.
            agency = source.get("agency")
            if agency not in agencies:
                errors.append(f"{name}/{sid}: unknown agency {agency!r} (allowed: {', '.join(agencies)})")

            # Secure web addresses only, and never an excluded site.
            url = source.get("url", "")
            if not url.startswith("https://"):
                errors.append(f"{name}/{sid}: url must start with https://")
            for site in EXCLUDED_SITES:
                if site in url.lower():
                    errors.append(f"{name}/{sid}: {site} is an excluded source (OpenStax forbids AI use)")

        if not topic.get("sources"):
            errors.append(f"{name}: no source pages listed")

    return errors
