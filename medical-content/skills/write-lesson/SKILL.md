---
name: write-lesson
description: Step 3 of the medical content pipeline. Writes the lesson (03-lesson.md) for one topic, following the owner's lesson rules and using only the source pages saved in step 1. Use when asked to write the lesson for a topic's package version.
argument-hint: <topic-id> <version-dir>
---

# Write the lesson (step 3)

Arguments: topic id = `$0`, version folder = `$1` (for example `heart-blood-flow packages/heart-blood-flow/v1`). Work from the project folder (the one that holds `topics/` and `profiles/`).

## Before you start

1. Read the owner's lesson rules: `${CLAUDE_PLUGIN_ROOT}/rules/lesson-style.md`. If the file contains `STATUS: DRAFT` or starts with `STAND-IN`, stop and say the owner has not finished the lesson rules. Never write a lesson without her finished rules.
2. If `$1/03-lesson.md` already exists, stop. Say so, and do not change it.
3. If `$1/02-objectives.md` or `$1/01-sources/SOURCES.md` is missing, stop and say which earlier step must run first.

## Read these, and only these

- The lesson rules (above). They are written by the owner, a physician. Follow every rule in them.
- `$1/02-objectives.md`: the lesson must teach everything each objective asks for.
- Every saved page in `$1/01-sources/`, and `$1/01-sources/SOURCES.md`.
- `topics/teas-ap.toml`: the entry for `$0` (its `title` and `out_of_scope`).
- `profiles/teas-ap.toml`: `reading_minutes`, `banned_phrases` and `calls_to_action`.
- If `$1/revision-notes.md` exists: the owner's notes from a previous version. Follow them.

Use only what the saved pages say. Never add facts from your own knowledge, other packages or other websites (the no-gaps rule). If the sources disagree with each other, or a source contains a known mistake, leave that point out of the lesson and mention it to the owner in the chat afterwards.

## Exact file format

Write `$1/03-lesson.md` with a title line and these five headings, in this order, each written exactly like this:

```
# <topic title from the topic list>

## Core lesson
## Diagram brief
## Why it matters
## Common confusions
## Sources
```

- Sub-headings inside a section use `###`, never `##` (a `##` line would be read as a new section).
- **Source tags:** tag every key fact with the page it came from, as a Markdown link whose text is the page's title exactly as it appears in that page's `title:` header line, for example `[SEER: Structure of the Heart](https://training.seer.cancer.gov/anatomy/cardiovascular/heart/structure.html)`. Link only to pages saved in `$1/01-sources/`, using the `url:` from the page's header. Never link anywhere else.
- **Core lesson:** about `reading_minutes` of reading (10 to 12 minutes, roughly 1,500 to 2,000 words). Shorter is fine when the saved pages teach less; never pad.
- **Diagram brief:** a description for an illustrator, as the lesson rules describe. Never point to or copy an existing figure.
- **Why it matters:** as the lesson rules describe; taken from the saved pages wherever possible, and tagged with its page. No medical advice.
- **Common confusions:** as the lesson rules describe.
- **Sources:** copy everything in `$1/01-sources/SOURCES.md` below its `## Sources` line, exactly: the page list, then the credit lines. Change nothing.
- No images and no links to image files.
- Never use any phrase from `banned_phrases` (for example "verified") or `calls_to_action` (for example "watch a video", "visit our", "see your doctor").

## Afterwards

1. Run the automatic checks:
   `python3 medical-content/scripts/mcl.py check $0 $1`
   Before the questions exist, the question checks fail; that is expected. If a lesson check fails (`source-links`, `sources-block`, `no-images`, `no-verified-claims`, `no-calls-to-action`, `lesson-length`, or a missing lesson heading in `parts-present`), fix the lesson and run the checks again.
2. Tell the owner, in the chat: about how many words the core lesson has, any point you left out because the sources disagree or look wrong, and any objective the saved pages could only partly support.
