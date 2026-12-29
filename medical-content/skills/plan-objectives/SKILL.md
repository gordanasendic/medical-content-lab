---
name: plan-objectives
description: Step 2 of the medical content pipeline. Writes the learning objectives and the question plan (02-objectives.md) for one topic, using only the topic list and the source pages saved in step 1. Use when asked to plan objectives for a topic's package version.
argument-hint: <topic-id> <version-dir>
---

# Plan objectives (step 2)

Arguments: topic id = `$0`, version folder = `$1` (for example `heart-blood-flow packages/heart-blood-flow/v1`). Work from the project folder (the one that holds `topics/` and `profiles/`).

## Before you start

1. If `$1/02-objectives.md` already exists, stop. Say so, and do not change it: a new version or a re-run is a separate decision.
2. If `$1/01-sources/` is missing or has no saved pages, stop and say that step 1 must run first:
   `python3 medical-content/scripts/mcl.py fetch $0 $1`

## Read these, and only these

- `topics/teas-ap.toml`: the entry whose `id` is `$0` (its `title`, `depth` and `out_of_scope`).
- `profiles/teas-ap.toml`: `objectives` (min, max, default), `questions_per_objective` and `allowed_verbs`.
- Every saved page in `$1/01-sources/` (the text below each page's `---` header).

Do not use your own medical knowledge, other packages or other websites. The objectives may only ask for what the saved pages actually teach (the no-gaps rule).

## Write the objectives

- Use the profile's default number of objectives (4). Use the maximum (5) only when the topic's depth list cannot be covered well in 4.
- Each objective starts with one verb from `allowed_verbs`, written with a capital letter (for example "Trace", "Compare"). Never "understand", "know" or "learn".
- Each objective names one observable thing the student can do after the lesson, at the Remember, Understand or Apply level.
- Together the objectives cover every item in the topic's `depth` list, and nothing in `out_of_scope`.
- Every objective must be answerable from the saved pages. If a depth item is not actually taught on the saved pages, do not write an objective for it; report it instead (see below).

## Write the question plan

`questions_per_objective` questions per objective (3), numbered in order: O1 gets Q1, Q2, Q3; O2 gets Q4, Q5, Q6; and so on.

## Exact file format

Write `$1/02-objectives.md` exactly like this (the check script depends on it):

```
# Objectives: <topic title from the topic list>
- O1: <objective>
- O2: <objective>
- O3: <objective>
- O4: <objective>
## Question plan
- O1: Q1, Q2, Q3
- O2: Q4, Q5, Q6
- O3: Q7, Q8, Q9
- O4: Q10, Q11, Q12
```

## Afterwards, tell the owner (in the chat, not in the file)

- Which objective covers each depth item.
- Any depth item the saved pages do not teach well enough, so it was left out.
