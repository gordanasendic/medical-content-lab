# Medical Content Plugin Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. **For this project the owner has fixed the method: one task at a time, with a checkpoint after each (see Global Constraints).**

**Goal:** A Claude Code plugin, `medical-content`, that turns one TEAS anatomy & physiology topic into a checked study package through seven saved steps, ending in an approval only the owner can record.

**Architecture:** Plain-English skill and agent files drive the AI steps (objectives, lesson, questions, independent review). Small Python scripts, run by code rather than the AI, do everything deterministic: saving source pages, the automatic checks, building the approval sheet, recording the owner's decision, versioning, timing, and a hook that blocks the AI from touching decision files. Data (exam profile, topic list, packages) lives in the repository; the plugin lives in `medical-content/` and is installed through a marketplace file at the repository root.

**Tech Stack:** Claude Code plugin (skills, one subagent, one PreToolUse hook); Python 3.11 or newer from python.org, standard library only (`urllib`, `html.parser`, `tomllib`, `json`, `hashlib`, `argparse`, `unittest`); Markdown, TOML (settings the owner edits) and JSON (records written by code).

**Spec:** `docs/superpowers/specs/2026-12-14-medical-content-plugin-design.md`

## Global Constraints

- Python 3.11 or newer, installed from python.org in Task 0 (Apple's built-in 3.9 no longer receives security fixes). Standard library only; no packages to install. Tests use `unittest`: `python3 -m unittest discover -s tests -v`.
- Every code step gets a plain-English comment (spec §11). Keep each script small.
- **Checkpoint after every task:** stop; explain in plain words what was made; show the owner how to see or try it (Mac); wait for her OK. Commit only after her OK. Never start the next task without it.
- Public repository: no secrets, no personal notes, no mention of any company or private folder; every reason written as a product reason. Before each commit, grep the staged files for private words.
- Sources: text only, never images. Credit lines, exactly (spec §3):
  - NCI: `Source: National Cancer Institute (NCI), SEER Training Modules. Adapted from the National Cancer Institute.`
  - NHLBI: `Source: National Heart, Lung, and Blood Institute; National Institutes of Health; U.S. Department of Health and Human Services.`
  - NIDDK: `Source: National Institute of Diabetes and Digestive and Kidney Diseases (NIDDK).`
  - Always: `NCI, NHLBI, NIDDK and NIH do not endorse this content.` No agency logos.
- Never use OpenStax (any edition) or books adapted from it.
- Never invent references. The words "verified", "fact-checked", "fact checked", "medically reviewed", "physician-approved" must not appear in package content (spec §7).
- The rules files `medical-content/rules/lesson-style.md`, `item-writing.md` and `medical-review.md` are written by the owner, in her own words (NBME principles, not NBME text). Claude provides headings and advice only. Stand-in rules, if ever needed to test wiring, start with `STAND-IN — to be replaced by the owner` and are never used for a graded package.
- Package numbers from the exam profile: 4–5 objectives (default 4), exactly 3 questions per objective, 4 options (A–D), one key.

## Review Focus

1. **A source page fails or changes shape** (404, redirect to a different page, almost no text): saving must stop with a clear message naming the page, never write an empty or near-empty extract. Test in Task 2.
2. **The owner's filled-in sheet has small slips** ("Decision: Approved", "q3: OK", a missing question line, an empty reason): accept harmless variants (case, "approved"/"approve"), reject real gaps with a list of exactly what's missing, and record nothing until it's complete. Test in Task 4.
3. **Package content changes after approval** (a step re-run or a manual edit in the approved version folder): status must stop calling it finished. Test in Task 4.
4. **A link written slightly differently from the saved page** (trailing slash, `http` vs `https`, `#section` fragment, upper-case host): must still match, while a genuinely different page must fail. Test in Task 3.
5. **Re-running or regenerating over the owner's work** (making the sheet again after she filled it; starting a new version when the latest decision isn't "revise"): refuse with a clear message. Test in Task 4 (sheet) and Task 8 (versions).

Known limit, stated honestly in `docs/how-it-works.md`: the hook stops the AI's normal file edits and commands on decision files, but it is not a security boundary against deliberate bypass. The content hash in each decision is what proves an approval matches its content.

---

## File structure

```
.claude-plugin/marketplace.json          marketplace that lists the local plugin (Task 1)
medical-content/                          the plugin
  .claude-plugin/plugin.json              plugin name and description (Task 1)
  skills/make-package/SKILL.md            runs steps 1–7 for a topic (Task 8)
  skills/rerun-from-step/SKILL.md         makes a new version after "revise" (Task 8)
  skills/plan-objectives/SKILL.md         step 2 (Task 5)
  skills/write-lesson/SKILL.md            step 3 (Task 5)
  skills/write-questions/SKILL.md         step 4 (Task 6)
  agents/medical-reviewer.md              step 6, read-only subagent (Task 7)
  rules/lesson-style.md                   OWNER-written (Task 5)
  rules/item-writing.md                   OWNER-written (Task 6)
  rules/medical-review.md                 OWNER-written (Task 7)
  hooks/hooks.json                        PreToolUse guard (Task 4)
  scripts/mcl.py                          command-line entry for all pipeline scripts
  scripts/record_decision.py              the OWNER runs this herself (Task 4)
  scripts/guard.py                        the hook's script (Task 4)
  scripts/mclib/config.py                 exam profile + topic list (Task 1)
  scripts/mclib/paths.py                  folder and file names (Task 1)
  scripts/mclib/fetch.py                  step 1 (Task 2)
  scripts/mclib/parse.py                  reads objectives, questions, links (Task 3)
  scripts/mclib/checks.py                 step 5 (Task 3)
  scripts/mclib/sheet.py                  step 7 (Task 4)
  scripts/mclib/decision.py               decision record + content hash (Task 4)
  scripts/mclib/versions.py               v1, v2… and timing (Task 8)
profiles/teas-ap.toml                     exam profile (Task 1)
topics/teas-ap.toml                       topic list (Task 1)
packages/<topic-id>/v<N>/                 one folder per package version
packages/decision-log.md                  every decision, appended by record_decision.py
tests/                                    unittest files + fixtures
README.md                                 front page (exists; updated in Task 9)
docs/how-it-works.md, docs/design-decisions.md   (Task 9)
```

**Version folder contents** (`paths.STEP_FILES`):

| Step | File(s) |
|---|---|
| 1 | `01-sources/<source-id>.md`, `01-sources/SOURCES.md` |
| 2 | `02-objectives.md` |
| 3 | `03-lesson.md` |
| 4 | `04-questions.md` |
| 5 | `05-checks.md`, `05-checks.json` |
| 6 | `06-review.md` |
| 7 | `07-approval-sheet.md` |
| — | `timing.json`, `decision.json` (owner), `revision-notes.md` (v2+) |

**Package file formats** (the check scripts depend on these exactly):

`02-objectives.md`
```
# Objectives: <topic title>
- O1: Trace the path of blood from the right atrium to the aorta.
- O2: ...
## Question plan
- O1: Q1, Q2, Q3
- O2: Q4, Q5, Q6
```

`03-lesson.md` has these four headings in order, then the sources block copied from `01-sources/SOURCES.md`:
`## Core lesson`, `## Diagram brief`, `## Why it matters`, `## Common confusions`, `## Sources`.
Source tags are Markdown links whose text is the page title: `[SEER: Structure of the Heart](https://training.seer.cancer.gov/anatomy/cardiovascular/heart/structure.html)`.

`04-questions.md`, one block per question:
```
## Q1 (O1)
<stem: one or more lines>
A. <option>
B. <option>
C. <option>
D. <option>
Answer: B
Why each option:
- A: <why wrong>
- B: <why right>
- C: <why wrong>
- D: <why wrong>
Also draws on: O3          (optional line)
```

`06-review.md` (written by the reviewer subagent): headings `## Flagged findings`, `## Claim by claim`, `## Question by question`, `## Not checked by the AI`. Claim statuses are exactly: `supported`, `not found on the cited page`, `contradicted by the source`, `sources disagree`, `beyond the source`.

`07-approval-sheet.md` (built by script, then filled in by the owner): sections `A. Automatic checks`, `B. Reviewer findings`, `C. Not checked by the AI`, `D. Your checklist`, `E. Your decision`. Owner-filled lines:
```
Q1: ok
Q2: issue - option C is also defensible
...
Decision: approve        (approve | revise | reject)
Reason: <required>
Notes for the writer: <required when the decision is revise>
```

---

### Task 0: Update Python

**Files:** none in the repository. The check runs from the Terminal.

- [ ] **Step 1: Owner installs Python.** She downloads the current macOS installer from python.org (Downloads → macOS → latest stable Python 3 release), double-clicks it and follows the steps; it asks for her Mac password. Claude guides her screen by screen.
- [ ] **Step 2: Verify.** In a new Terminal window: `python3 --version`. Expected: 3.11 or newer (not 3.9.6). `python3 -c "import tomllib; print('ok')"`. Expected: `ok`. If the old version still shows, check `which python3` (expected `/usr/local/bin/python3`) and open a new Terminal window. Then run the installer's `Install Certificates.command` (in `/Applications/Python 3.x/`); without it, `urllib` fails on https pages with `CERTIFICATE_VERIFY_FAILED`. Verify that an https request to `https://training.seer.cancer.gov/anatomy/` returns status 200.
- [ ] **Step 3: Checkpoint.** Explain what changed: the new Python sits alongside Apple's and is now the one `python3` runs. Wait for OK. Nothing to commit.

### Task 1: Plugin skeleton, exam profile and topic list

**Files:**
- Create: `.claude-plugin/marketplace.json`, `medical-content/.claude-plugin/plugin.json`, `medical-content/scripts/mcl.py`, `medical-content/scripts/mclib/__init__.py`, `medical-content/scripts/mclib/config.py`, `medical-content/scripts/mclib/paths.py`, `profiles/teas-ap.toml`, `topics/teas-ap.toml`, `tests/_path.py`, `tests/test_config.py`

**Interfaces:**
- Produces: `config.load_profile(path: Path) -> dict`; `config.load_topics(path: Path) -> dict`; `config.get_topic(topics: dict, topic_id: str) -> dict` (raises `KeyError` naming the unknown id); `config.validate_topics(topics: dict, profile: dict) -> list[str]` (empty list = valid); `paths.STEP_FILES: dict[int, list[str]]`; `paths.package_dir(root: Path, topic_id: str) -> Path`; `paths.version_dir(root: Path, topic_id: str, n: int) -> Path`; `paths.latest_version(root: Path, topic_id: str) -> Optional[int]`; `tests/_path.py` puts `medical-content/scripts` on `sys.path`. `mcl.py` uses `argparse` subcommands, `--root` (default: current folder); this task adds `mcl.py validate`.

Profile `profiles/teas-ap.toml` keys (read with `tomllib`): `id`, `exam` ("ATI TEAS 7"), `section` ("Science: Human Anatomy & Physiology"), `objectives` {`min`: 4, `max`: 5, `default`: 4}, `questions_per_objective`: 3, `options`: ["A","B","C","D"], `allowed_verbs` (identify, describe, explain, trace, compare, contrast, distinguish, differentiate, predict, classify, label, locate, name, list, outline, sequence, relate, apply, summarize, define), `banned_phrases` (the five from Global Constraints), `credits` {`NCI`, `NHLBI`, `NIDDK`, `ALL`} (exact lines from Global Constraints), `reading_minutes`: [10, 12].

Topic list `topics/teas-ap.toml`: top-level `exam_profile = "teas-ap"` and one `[[topics]]` table per topic, with `[[topics.sources]]` tables for its pages; each topic has `id`, `title`, `body_system`, `depth` (list), `out_of_scope` (list), `sources` (list of `{id, title, url, agency}`). Fill in the three topics and every page listed in spec §5 and §14: `heart-blood-flow`, `bone-skeleton`, `kidneys-urinary`. Source titles use the form `SEER: <page title>`, `NHLBI: <page title>`, `NIDDK: <page title>`. For the SEER ureter, bladder and urethra pages, look up their exact URLs from the SEER urinary menu.

- [ ] **Step 1: Write the failing tests** in `tests/test_config.py`: `test_real_profile_loads` (default 4, 3 per objective, options A–D); `test_real_topics_are_valid` (`validate_topics` returns `[]` for the real files); `test_validate_reports_unknown_agency` (a source with agency `"WHO"` gives an error naming it); `test_validate_reports_duplicate_ids`; `test_validate_rejects_openstax` (any URL containing `openstax.org` is an error); `test_get_topic_unknown_id` (raises `KeyError` with the id in the message).
- [ ] **Step 2: Run** `python3 -m unittest tests.test_config -v`. Expected: FAIL (module not found).
- [ ] **Step 3: Implement** `config.py`, `paths.py`, the two TOML files, `mcl.py validate` (prints "Topic list OK: 3 topics" or each error, exit 1 on errors).
- [ ] **Step 4: Run** the tests. Expected: all PASS. Run `python3 medical-content/scripts/mcl.py validate`. Expected: `Topic list OK: 3 topics`.
- [ ] **Step 5: Install the plugin.** Write `marketplace.json` (marketplace name `medical-content`, plugin `medical-content`, `"source": "./medical-content"`) and `plugin.json` (`name`, `version` "0.1.0", `description`). Run `claude plugin install --help`; if it offers a project scope, install with it, otherwise use the default and say so at the checkpoint. Commands: `claude plugin marketplace add ./` then `claude plugin install medical-content@medical-content`. Expected: `/plugin` lists `medical-content` as enabled.
- [ ] **Step 6: Checkpoint.** Show the owner: `topics/teas-ap.toml` in TextEdit (she checks each topic's depth and pages, spec §5), and `/plugin` in Claude Code. She makes one small change (for example, rewording a depth line) and re-runs `validate`. Wait for OK.
- [ ] **Step 7: Commit** after OK: `git add .claude-plugin medical-content profiles topics tests` and `git commit -m "Add plugin skeleton, exam profile and topic list"`.

### Task 2: Step 1, saving the source pages

**Files:**
- Create: `medical-content/scripts/mclib/fetch.py`, `tests/test_fetch.py`, `tests/fixtures/page_ok.html`, `tests/fixtures/page_empty.html` (short synthetic pages written in our own words, with a nav bar, an image, a script tag and a "Last updated on June 25, 2025" line)
- Modify: `medical-content/scripts/mcl.py` (add `fetch <topic-id> <version-dir>`)

**Interfaces:**
- Consumes: `config.get_topic`, `config.load_profile`.
- Produces: `fetch.html_to_text(html: str) -> str`; `fetch.find_last_updated(text: str) -> Optional[str]`; `fetch.fetch_page(url: str, timeout: int = 30) -> str`; `fetch.save_sources(topic: dict, profile: dict, out_dir: Path, fetcher=fetch_page, today: str = None) -> list[Path]`; `class SourceError(Exception)`.

Each saved page `01-sources/<source-id>.md` starts with:
```
---
title: SEER: Structure of the Heart
url: https://training.seer.cancer.gov/anatomy/cardiovascular/heart/structure.html
agency: NCI
retrieved: 2026-12-17
source_last_updated: no date shown
credit: <the agency's credit line>
---
```
`SOURCES.md` holds `## Sources`: one `- [title](url), retrieved <date>` line per page, then every needed credit line, then the `ALL` line.

- [ ] **Step 1: Write the failing tests:** `test_text_keeps_headings_and_paragraphs` (headings become `#`/`##` lines, list items `- `); `test_text_drops_nav_script_and_images` (no nav text, no script text, no `<img` or alt text); `test_finds_last_updated` (returns "June 25, 2025"); `test_no_date_gives_none`; `test_save_sources_writes_header_and_index` (fake fetcher; checks header fields and the `SOURCES.md` credit lines, including "Adapted from the National Cancer Institute" for an NCI page); `test_near_empty_page_raises` (under 200 characters of text → `SourceError` naming the URL, and no file written); `test_http_error_raises` (fake fetcher raising `urllib.error.HTTPError` → `SourceError`).
- [ ] **Step 2: Run** `python3 -m unittest tests.test_fetch -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `fetch.py` with `html.parser.HTMLParser`; skip `script`, `style`, `nav`, `header`, `footer`, `noscript`, `img`, `figure`, `svg`. `fetch_page` sends a generic `User-Agent` (`medical-content-lab/0.1`) and follows redirects. Add `mcl.py fetch`.
- [ ] **Step 4: Run** the tests. Expected: PASS. Then a real run inside the project (never `/tmp`): `python3 medical-content/scripts/mcl.py fetch heart-blood-flow packages/_trial/v1`. Expected: `packages/_trial/v1/01-sources/` with one file per page plus `SOURCES.md`, each with readable text.
- [ ] **Step 5: Checkpoint.** The owner opens two saved pages in TextEdit and compares them with the live pages in her browser: is all the teaching text there, and nothing else? Wait for OK. Delete `packages/_trial`.
- [ ] **Step 6: Commit** after OK: `git commit -m "Add step 1: save source pages as text"`.

### Task 3: Step 5, the automatic checks

**Files:**
- Create: `medical-content/scripts/mclib/parse.py`, `medical-content/scripts/mclib/checks.py`, `tests/test_parse.py`, `tests/test_checks.py`, `tests/fixtures/package_good/` (a tiny made-up package in our own words: `01-sources/` with 2 pages + `SOURCES.md`, `02-objectives.md` with 4 objectives, `03-lesson.md`, `04-questions.md` with 12 questions)
- Modify: `mcl.py` (add `check <topic-id> <version-dir>`)

**Interfaces:**
- Produces: `parse.parse_objectives(md: str) -> tuple[list[tuple[str, str]], dict[str, list[str]]]` (objectives as `(id, text)`; plan as `{"O1": ["Q1","Q2","Q3"]}`); `parse.parse_questions(md: str) -> list[dict]` (keys `number: int`, `objective: str`, `stem: str`, `options: dict[str,str]`, `answer: Optional[str]`, `explanations: dict[str,str]`); `parse.find_links(md: str) -> list[tuple[str, str]]`; `parse.normalize_url(url: str) -> str`; `checks.run_checks(version_dir: Path, profile: dict, topic: dict) -> list[dict]` (each `{"id", "passed", "detail"}`); `checks.write_report(results: list[dict], version_dir: Path) -> None` (writes `05-checks.md` with failures first and `05-checks.json`).

Check ids, in this order: `parts-present`, `objective-count`, `objective-verbs`, `question-plan`, `question-format`, `questions-per-objective`, `source-links`, `sources-block`, `no-images`, `no-verified-claims`, `no-calls-to-action`, `explanations-substantive`, `lesson-length`.

Add to `profiles/teas-ap.toml`: `calls_to_action` = ["watch a video", "watch the video", "visit our", "find out if", "learn more", "read more", "click here", "talk to your doctor", "talk with your doctor", "ask your doctor", "see your doctor", "health care provider", "clinical trial"] (case-insensitive; checked in `03-lesson.md` and `04-questions.md` only, never in `01-sources`). Owner decision 2026-12-22: saved source pages stay word for word; calls to action are caught in the lesson.

Also add `explanation_min_words = 8`. `explanations-substantive` (owner decision 2026-12-28) fails an explanation under that many words, the same wording (option name taken out) used in 3 or more explanations, or two identical explanations in one question. The sample package's explanations say why each option is right or wrong.

- [ ] **Step 1: Write the failing tests.** `test_parse.py`: `test_parse_objectives_and_plan`; `test_parse_question_block` (all fields from the format above); `test_normalize_url_variants` (`http://Training.seer.cancer.gov/anatomy/` and `https://training.seer.cancer.gov/anatomy#x` both normalize to `https://training.seer.cancer.gov/anatomy`); `test_find_links_ignores_image_syntax_as_link` (an `![alt](x.png)` is reported separately so `no-images` can fail it). `test_checks.py`: `test_good_package_passes_all` (all twelve ids pass); one test per check that copies the good fixture to a temp folder (`tempfile.TemporaryDirectory`), breaks one thing and asserts only that check fails with a useful detail: three objectives; an objective starting "Understand"; a question with 3 options; two answers / no answer; a missing explanation for C; an objective with 2 questions; a link to a page not in `01-sources` (detail names the URL); a link whose text doesn't match the saved title; the NCI "Adapted from" line missing; an image; the word "verified" in the lesson; "Watch a video about what the kidneys do." in the lesson; an explanation of 3 words; the same explanation pattern in 3 options; two identical explanations in one question; a missing `## Why it matters`.
- [ ] **Step 2: Run** `python3 -m unittest tests.test_parse tests.test_checks -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `parse.py`, `checks.py` and `mcl.py check` (always exits 0; prints "N of 13 checks passed" and writes the report; a failed check is shown, never stops the pipeline, spec §7).
- [ ] **Step 4: Run** the tests. Expected: PASS.
- [ ] **Step 5: Checkpoint.** The owner opens a copy of the good fixture, deliberately breaks something (for example deletes option D from one question), runs `python3 medical-content/scripts/mcl.py check <topic> <copy-folder>`, and reads `05-checks.md`. Wait for OK.
- [ ] **Step 6: Commit** after OK: `git commit -m "Add step 5: automatic package checks"`.

### Task 4: Step 7, the approval sheet, the owner's decision and the guard

**Files:**
- Create: `medical-content/scripts/mclib/sheet.py`, `medical-content/scripts/mclib/decision.py`, `medical-content/scripts/record_decision.py`, `medical-content/scripts/guard.py`, `medical-content/hooks/hooks.json`, `tests/test_sheet.py`, `tests/test_decision.py`, `tests/test_guard.py`, `tests/fixtures/review_sample.md`
- Modify: `mcl.py` (add `sheet <topic-id> <version-dir>` and `status [topic-id]`)

**Interfaces:**
- Consumes: `parse.parse_questions`, `checks` JSON report, `06-review.md` headings.
- Produces: `sheet.build_sheet(version_dir: Path, topic: dict) -> str`; `sheet.write_sheet(version_dir: Path, topic: dict) -> Path` (raises `FileExistsError` if the sheet exists); `decision.parse_filled_sheet(sheet_md: str, question_numbers: list[int]) -> dict` (keys `decision`, `reason`, `notes`, `checklist` = `{"Q1": {"status": "ok"|"issue", "note": str}}`; raises `DecisionError` with `.problems: list[str]`); `decision.content_hash(version_dir: Path) -> str` (SHA-256 over every file's relative path and bytes, sorted, excluding `07-approval-sheet.md` and `decision.json`); `decision.record(version_dir: Path, root: Path, now: str = None) -> dict` (writes `decision.json` with `topic`, `version`, `decision`, `reason`, `notes`, `checklist`, `content_sha256`, `recorded_at`; appends one table row to `packages/decision-log.md`; refuses if `decision.json` already exists); `decision.is_finished(version_dir: Path) -> bool` (decision is `approve` and hash still matches); `guard.check(payload: dict) -> Optional[str]` (block message or `None`).

Guard rules: block tool `Write`, `Edit`, `MultiEdit` or `NotebookEdit` whose `file_path` ends with `07-approval-sheet.md`, `decision.json` or `decision-log.md`; block `Bash` whose `command` contains `record_decision`, `07-approval-sheet`, `decision.json` or `decision-log.md`. `hooks.json` runs `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/guard.py"` on `PreToolUse` with matcher `Write|Edit|MultiEdit|NotebookEdit|Bash`. Block = exit 2 with the message on stderr: "Only the owner can create or change approval records. Ask her to run record_decision.py herself."

- [ ] **Step 1: Write the failing tests.** `test_sheet.py`: `test_sheet_has_all_sections` (A–E, failed checks listed first, review findings included word for word, "Not checked by the AI" taken from the review, one `Qn:` line per question); `test_sheet_refuses_to_overwrite`. `test_decision.py`: `test_parse_complete_sheet`; `test_parse_accepts_variants` ("Decision: Approved", "q3: OK", "Q4: Issue – unclear stem"); `test_parse_lists_every_gap` (missing Q5 line + empty reason → both in `.problems`); `test_revise_requires_notes`; `test_record_writes_json_and_log`; `test_record_refuses_second_decision`; `test_finished_only_when_approved_and_unchanged` (approve → True; edit `03-lesson.md` afterwards → False; revise → False). `test_guard.py`: one test per blocked case, plus `test_allows_normal_lesson_edit` and `test_allows_running_mcl_sheet` (`python3 .../mcl.py sheet …` is allowed).
- [ ] **Step 2: Run** `python3 -m unittest tests.test_sheet tests.test_decision tests.test_guard -v`. Expected: FAIL.
- [ ] **Step 3: Implement** the four scripts, `hooks.json`, `mcl.py sheet` and `mcl.py status` (per topic: latest version, decision or "awaiting decision", and `FINISHED` only when `is_finished`). `record_decision.py <version-dir>` prints the problems and exits 1 when the sheet is incomplete; otherwise prints the recorded decision.
- [ ] **Step 4: Run** the tests. Expected: PASS. Run `/reload-plugins`, then ask Claude in the session to add a line to a fixture's `decision.json`. Expected: blocked, with the guard's message.
- [ ] **Step 5: Checkpoint.** On a copy of the fixture package, the owner opens `07-approval-sheet.md` in TextEdit, fills in D and E, then runs in the **Terminal app** (not in Claude Code): `python3 medical-content/scripts/record_decision.py <copy-folder>`. She tries once with a missing line to see the error message, then completes it, then runs `mcl.py status`. Wait for OK. Delete the copy and its log row.
- [ ] **Step 6: Commit** after OK: `git commit -m "Add approval sheet, owner decision record and guard hook"`.

### Task 5: Steps 2 and 3, objectives and lesson (owner writes the lesson rules first)

**Files:**
- Create: `medical-content/rules/lesson-style.md` (OWNER), `medical-content/skills/plan-objectives/SKILL.md`, `medical-content/skills/write-lesson/SKILL.md`

**Interfaces:**
- Consumes: `01-sources/*`, `profiles/teas-ap.toml`, `topics/teas-ap.toml`, the formats above.
- Produces: skills `medical-content:plan-objectives` and `medical-content:write-lesson`, each taking `<topic-id> <version-dir>` and writing `02-objectives.md` / `03-lesson.md` in the exact formats above.

- [ ] **Step 1: Owner writing session.** Claude creates `lesson-style.md` with headings only: *Who the reader is; Reading level and sentence length; One idea at a time; Defining terms; Paragraph length on a phone; Diagram brief: what it must contain; Why it matters: what makes a good example, and the no-medical-advice rule; Common confusions: format; Things never to do (including calls to action copied from the sources: "watch", "visit", "find out if", seeing a doctor, joining a trial).* The owner writes the content; Claude advises and points to spec §5. Wait until she says it's done.
- [ ] **Step 2: Write the two skills.** Each `SKILL.md` has frontmatter (`name`, `description`, `argument-hint: <topic-id> <version-dir>`) and plain-English instructions:
  - **plan-objectives:** read the topic's `depth` and `out_of_scope`, the saved sources and the profile. Write 4–5 objectives (default 4), each starting with an allowed verb and covering only what the saved sources teach (no-gaps rule, spec §5), plus the question plan (3 per objective).
  - **write-lesson:** read `${CLAUDE_PLUGIN_ROOT}/rules/lesson-style.md`, `02-objectives.md` and the saved sources only, never the AI's own knowledge. Write the five headings. Tag every key fact with a page link. Copy `## Sources` from `SOURCES.md` exactly.
- [ ] **Step 3: Test on a real topic.** Make `packages/_trial/v1`, run `mcl.py fetch heart-blood-flow …`, invoke both skills, then `mcl.py check …`. Expected: `parts-present`, `objective-*`, `question-plan`, `source-links`, `sources-block`, `no-images`, `no-verified-claims`, `no-calls-to-action` and `lesson-length` pass (`explanations-substantive` fails until Task 6, with the question checks) (question checks fail until Task 6; that's expected).
- [ ] **Step 4: Checkpoint.** The owner reads `02-objectives.md` and `03-lesson.md`. She changes one rule in `lesson-style.md`, Claude re-runs `write-lesson`, and she sees the effect. Wait for OK. Keep `_trial` for Task 6.
- [ ] **Step 5: Commit** after OK (not `packages/_trial`): `git commit -m "Add objective and lesson steps with the owner's lesson rules"`.

### Task 6: Step 4, questions (owner writes the item-writing rules first)

**Files:**
- Create: `medical-content/rules/item-writing.md` (OWNER), `medical-content/skills/write-questions/SKILL.md`

**Interfaces:**
- Consumes: `02-objectives.md`, `03-lesson.md`, `01-sources/*`, the profile.
- Produces: skill `medical-content:write-questions` (`<topic-id> <version-dir>`) writing `04-questions.md` in the exact format above.

- [ ] **Step 1: Owner writing session.** Headings only from Claude: *What a question tests (one testing point, understanding not trivia); The stem and lead-in (the cover-the-options test); The four options (same category, similar length, plausible); Things never to use (for example "all of the above", negatives, absolutes, trick wording); Three angles per objective (at least one applies the idea to a new situation); Explanations for every option; TEAS level and about one minute per question.* The owner writes the content in her own words.
- [ ] **Step 2: Write the skill.** It reads `${CLAUDE_PLUGIN_ROOT}/rules/item-writing.md`, the objectives and question plan, the lesson and the saved sources. It writes exactly 3 questions per objective, in plan order. Each explanation is grounded in the saved sources, with a page link where it states a fact.
- [ ] **Step 3: Test.** Run the skill on `packages/_trial/v1`, then `mcl.py check`. Expected: all 13 checks pass. If one fails, fix the skill's instructions, not the check.
- [ ] **Step 4: Checkpoint.** The owner reads the 12 questions against her rules, changes one rule, re-runs the skill, and compares. Wait for OK.
- [ ] **Step 5: Commit** after OK: `git commit -m "Add question step with the owner's item-writing rules"`.

### Task 7: Step 6, the independent medical reviewer (owner writes the review rules first)

**Files:**
- Create: `medical-content/rules/medical-review.md` (OWNER), `medical-content/agents/medical-reviewer.md`

**Interfaces:**
- Consumes: `01-sources/*`, `02`–`04`, the profile, `rules/medical-review.md`.
- Produces: subagent `medical-content:medical-reviewer`. It returns the full text of `06-review.md` in the format above; the caller saves that text unchanged.

- [ ] **Step 1: Owner writing session.** Headings only: *What counts as a key claim; How to judge each claim status; When a question's key is "the only best answer"; Distractor quality; TEAS level vs trivia; Source problems (disagreement, dated or questionable statements, spec §14); Medical advice; Severity: what is high, medium or low.*
- [ ] **Step 2: Write the agent file.** Frontmatter: `name: medical-reviewer`, `description`, `tools: Read, Grep, Glob`, `disallowedTools: Write, Edit, Bash`, `model: opus`, `omitClaudeMd: true`. Body: it receives only file paths. It reads `${CLAUDE_PLUGIN_ROOT}/rules/medical-review.md`, the saved sources and the package; never any writer instructions. It quotes the exact source sentence for every status, never recommends approve/reject, never invents a reference, flags `sources disagree` instead of choosing, and always fills "Not checked by the AI".
- [ ] **Step 3: Test with a planted error.** Copy `_trial/v1` to `_trial/v1-planted`. Change one fact in the lesson (for example, swap which valve sits between the right atrium and ventricle). Dispatch the reviewer on both. Expected: the planted copy has a high-severity `contradicted by the source` finding quoting the source; the reviewer also flags the known SEER "at the same time" statement if the lesson relies on it.
- [ ] **Step 4: Checkpoint.** The owner reads both reviews side by side. Wait for OK. Delete `v1-planted`.
- [ ] **Step 5: Commit** after OK: `git commit -m "Add independent medical reviewer with the owner's review rules"`.

### Task 8: Running the whole pipeline: one command, versions, timing

**Files:**
- Create: `medical-content/scripts/mclib/versions.py`, `tests/test_versions.py`, `medical-content/skills/make-package/SKILL.md`, `medical-content/skills/rerun-from-step/SKILL.md`
- Modify: `mcl.py` (add `new-package <topic-id>`, `new-version <topic-id> --from-step N`, `timing <version-dir> <step> start|end`)

**Interfaces:**
- Produces: `versions.new_package(root: Path, topic_id: str) -> Path` (creates `v1`; refuses if the topic already has a version); `versions.new_version(root: Path, topic_id: str, from_step: int) -> Path` (only when the latest version's decision is `revise`; copies the files of steps below `from_step`; writes `revision-notes.md` from that decision's reason and notes); `versions.mark_time(version_dir: Path, step: str, event: str, now: str = None) -> None` (writes `timing.json` as `{"steps": {"<step>": {"start", "end", "seconds"}}}`).

- [ ] **Step 1: Write the failing tests:** `test_new_package_creates_v1`; `test_new_package_refuses_existing`; `test_new_version_requires_revise` (no decision, approve and reject each refused with a clear message); `test_new_version_copies_earlier_steps_only` (from step 3: `01-sources` and `02` copied; `03`–`07` and `decision.json` not copied); `test_revision_notes_written`; `test_timing_records_seconds`.
- [ ] **Step 2: Run** `python3 -m unittest tests.test_versions -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `versions.py` and the `mcl.py` subcommands. Run the tests. Expected: PASS.
- [ ] **Step 4: Write the two skills.**
  - **make-package** (`/medical-content:make-package <topic-id>`): `mcl.py new-package`, then for each step 1–7 mark start, run it, mark end:
    1. `fetch`
    2. `plan-objectives`
    3. `write-lesson`
    4. `write-questions`
    5. `check`
    6. dispatch `medical-content:medical-reviewer` with only the file paths, and save its reply unchanged as `06-review.md`
    7. `sheet`
    
    If a step errors, stop and report it. A failed check doesn't stop the run. End by telling the owner where the sheet is, and that she records her decision by running `record_decision.py` in the Terminal app.
  - **rerun-from-step** (`/medical-content:rerun-from-step <topic-id> <step>`): read the revision notes and propose the earliest affected step. The owner confirms. Then run `mcl.py new-version`, and that step and every later step, into the new version. Later steps are never skipped.
    - **Evaluation mode:** `/medical-content:rerun-from-step --copy <folder>` runs steps 5–7 (checks, reviewer, sheet) on an evaluation copy containing planted errors, without creating a version (spec §6).
- [ ] **Step 5: Full run.** `/medical-content:make-package heart-blood-flow`. Expected: `packages/heart-blood-flow/v1/` with all step files and `timing.json`.
- [ ] **Step 6: Checkpoint.** The owner reviews the real sheet and records a real decision. If she chooses revise, run `rerun-from-step` and show v2 beside v1. Before anything in `packages/` is committed, she confirms what the published decision record may show: whether it names the reviewer, and whether her reasons are published as written (spec §9). Wait for OK. Delete `packages/_trial`.
- [ ] **Step 7: Commit** after OK, including `packages/heart-blood-flow` (spec §9: everything produced is public): `git commit -m "Add one-command pipeline, versions and timing; first package"`.

### Task 9: Documentation: how it works and why

**Files:**
- Create: `docs/how-it-works.md`, `docs/design-decisions.md`
- Modify: `README.md` (add how to run one topic and the current status)

- [ ] **Step 1: Draft with the owner.** `how-it-works.md` is a one-page map: each part (step files, scripts, skills, reviewer, hook, decision record), what it does and why it exists. It states the hook's limit and the content hash (Review Focus). `design-decisions.md` lists each decision from the spec with its reason. `README.md` covers what the project is, how to run one topic, the source credits and the no-endorsement line, and links to both docs. The owner rewrites any part in her own words.
- [ ] **Step 2: Verify.** Every file and command named in the docs exists (grep). The privacy grep finds nothing.
- [ ] **Step 3: Checkpoint.** The owner reads all three. Wait for OK.
- [ ] **Step 4: Commit** after OK: `git commit -m "Add how-it-works, design decisions and README"`.

### Task 10: The remaining two topics (part A done)

- [ ] **Step 1:** `/medical-content:make-package bone-skeleton`. The owner reviews and decides.
- [ ] **Step 2:** `/medical-content:make-package kidneys-urinary`. The owner reviews and decides. The reviewer should flag the NIDDK figures noted in spec §14 if the lesson uses them.
- [ ] **Step 3: Verify.** `mcl.py status` shows a decision for all three topics. Run the full test suite. Expected: all PASS.
- [ ] **Step 4: Checkpoint.** Review together what worked and what didn't, and write it down for the Evaluation. Wait for OK.
- [ ] **Step 5: Commit** after OK: `git commit -m "Run the pipeline on all three first topics"`.
