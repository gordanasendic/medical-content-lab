---
name: write-questions
description: Step 4 of the medical content pipeline. Writes the practice questions (04-questions.md) for one topic, following the owner's item-writing rules and using only the lesson and the source pages saved in step 1. Use when asked to write the questions for a topic's package version.
argument-hint: <topic-id> <version-dir>
---

# Write the questions (step 4)

Arguments: topic id = `$0`, version folder = `$1` (for example `heart-blood-flow packages/heart-blood-flow/v1`). Work from the project folder (the one that holds `topics/` and `profiles/`).

## Before you start

1. Read the owner's item-writing rules: `${CLAUDE_PLUGIN_ROOT}/rules/item-writing.md`. If the file contains `STATUS: DRAFT` or starts with `STAND-IN`, stop and say the owner has not finished the item-writing rules. Never write questions without her finished rules.
2. If `$1/04-questions.md` already exists, stop. Say so, and do not change it.
3. If `$1/02-objectives.md`, `$1/03-lesson.md` or `$1/01-sources/` is missing, stop and say which earlier step must run first.

## Read these, and only these

- The item-writing rules (above). They are written by the owner, a physician. Follow every rule in them.
- `$1/02-objectives.md`: the objectives and the question plan (which questions belong to which objective).
- `$1/03-lesson.md`: every question tests something the lesson explains, using the lesson's exact terms.
- Every saved page in `$1/01-sources/` (to ground each explanation).
- `topics/teas-ap.toml`: the entry for `$0` (its `out_of_scope`).
- `profiles/teas-ap.toml`: `options`, `questions_per_objective`, `explanation_min_words`, `banned_phrases` and `calls_to_action`.
- If `$1/revision-notes.md` exists: the owner's notes from a previous version. Follow them.

Never add facts from your own knowledge, other packages or other websites. Nothing from `out_of_scope`.

## What to write

- Exactly the questions in the question plan, in plan order: `questions_per_objective` (3) per objective, numbered Q1, Q2, … as the plan says, each tagged with its objective.
- For each objective, the 3 questions take different angles (for example recall, explain why, apply to a new case, predict what happens if something fails). At least one applies the idea to a new situation. Never repeat a fact across one objective's 3 questions.
- Four options, A to D, exactly one best answer.
- Vary the position of the right answer: across the whole set, use each letter about equally often, and never the same letter three times in a row.
- **Explanations:** one per option. Say why the right answer is right and why each wrong option is wrong, saying what that option actually is or does. At least `explanation_min_words` (8) words, at most 2 sentences. Where an explanation states a fact, tag it with the page it came from: a Markdown link whose text is the page's `title:` header line exactly, using the page's `url:` (for example `[SEER: Structure of the Heart](https://training.seer.cancer.gov/anatomy/cardiovascular/heart/structure.html)`). Link only to saved pages.
- Optional line `Also draws on: O<k>` when a question also needs another objective.
- No images. Never use any phrase from `banned_phrases` or `calls_to_action`.

## Exact file format

Write `$1/04-questions.md`, one block per question, exactly like this (the check script depends on it):

```
## Q1 (O1)
<stem: one or more lines, ending with a complete question>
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
Also draws on: O3
```

Leave one empty line between questions. Do not start any other line with `## `.

## Afterwards

1. Run the automatic checks:
   `python3 medical-content/scripts/mcl.py check $0 $1`
   All checks should pass now. If one fails, fix the questions (not the check) and run the checks again.
2. Tell the owner, in the chat: how often each answer letter is used, the angle of each objective's 3 questions, and any question you could not ground fully in the saved pages.
