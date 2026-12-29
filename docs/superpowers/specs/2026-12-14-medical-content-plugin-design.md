# Medical Content Plugin: Design

**Date:** 2026-12-14
**Status:** approved by the owner on 2026-12-17
**Covers:** part A of the project plan (the Claude Code plugin). Part B (batch script with the Claude Agent SDK) and the Evaluation get their own designs later; this design lists what the plugin must provide for them.

## Summary

A Claude Code plugin that turns one exam topic (ATI TEAS anatomy & physiology) into a study package: 4–5 learning objectives, a short phone-friendly lesson, a diagram brief, a real-life example, common confusions, and 12–15 single-best-answer questions with every option explained. It works only from copyright-free US government sources (NCI SEER Training Modules, plus NHLBI and NIDDK pages), and every key fact links to the page it came from. Each package passes through seven saved steps:

**save sources → objectives → lesson → questions → automatic checks → independent AI review → physician approval**

Code, not the AI, does the checking and record-keeping. The AI reviewer quotes the source for every claim and never recommends approval. Only the physician can approve, and every decision is logged with a fingerprint of the exact content it covers. Section 4 lists the approaches that were considered and rejected.

## 1. Intent: what this is and why

A Claude Code plugin that turns one TEAS anatomy & physiology topic into a checked study package: a short lesson plus practice questions. An independent AI reviewer checks the package against the saved source text, automatic checks catch format and sourcing errors, and a human subject-matter expert (the project owner, a physician) approves or rejects it. Nothing counts as finished without a logged human approval.

The aim is an AI content pipeline that produces accurate, genuinely useful exam-prep content at scale, with expert judgement built into the process rather than added at the end, and with every part transparent enough to inspect and change.

**Learners:** US students preparing for the ATI TEAS (Test of Essential Academic Skills), which checks "how prepared you are academically for nursing or allied health programs" (ATI). They are pre-nursing / pre-allied-health students, often studying on a phone alongside work or school. Not clinicians; not physician-level (no USMLE/NBME-style clinical vignettes).

**What "good" means:** a student who knew nothing about the topic can follow it in one sitting, understands the why and not just the facts, and ends up able to answer a question they haven't seen before.

## 2. Scope

**Goals**

- One exam: ATI TEAS 7, Science, Human Anatomy & Physiology.
- Copyright-free US government sources, text only:
  - **Main source:** NCI SEER Training Modules: *Anatomy & Physiology* (training.seer.cancer.gov/anatomy/). NCI's reuse policy states that "all text within National Cancer Institute (NCI) products is free of copyright".
  - **Supplements, where SEER doesn't go far enough:** NHLBI "How the Heart Works" and "How the Lungs Work" (NHLBI: "Most of the information on the NHLBI website is in the public domain"), and NIDDK pages on the kidneys, the urinary tract and diabetes/insulin.
- One topic in, one study package out, via a step-by-step pipeline where every step leaves a file the owner can open.
- Independent medical-accuracy review, automatic checks, and a logged human decision.

**Non-goals (version 1)**

- Other exams (NCLEX, other licensing exams): a future extension only. The design keeps exam-specific settings in one profile file so another exam could be added later, but nothing else is built for it.
- TEAS alternate question formats (multiple-select, fill-in, ordered response, hot spot). Version 1 uses standard four-option single-best-answer only (about 80% of TEAS items, per ATI).
- Images of any kind, copied or generated. Some images on the source sites belong to third parties, so version 1 uses text only and writes a diagram brief instead.
- A student-facing app, website or dashboard.
- Spaced re-quizzing across sessions (future extension).
- Per-objective "mastery" scores (3 questions per objective cannot support that claim).

**Anti-goals: the pipeline fails if any of these is true, even if it technically works**

1. **"It's just a prompt."** Pasting "write a TEAS lesson on X" into a chatbot gives something just as good.
2. **Expert review is a rubber stamp.** The human reviewer's judgement isn't recorded or doesn't change anything.
3. **Errors slip through silently**, or anything is claimed as verified when it wasn't. (An error that is caught or honestly reported is a finding, not a failure.)
4. **Fake or wrong citations**: a source tag pointing at a section that doesn't say the claim.
5. **Trivia questions** that test isolated recall rather than understanding or application.
6. **It doesn't scale**: works on one hand-picked topic, falls apart on the tenth.
7. **A black box**: any part of the pipeline can't be read, explained or changed without digging through code.
8. **A licensing slip in public**: missing source credit, a third-party image, or copied text from NBME or other copyrighted guides.

## 3. Constraints

- The repository is public. No API keys, `.env` files or personal notes.
- Never invent medical references. Never call content "verified" unless the specific check was done.
- No patient data.
- Item-writing rules follow NBME principles **in our own words** (the NBME guide is copyrighted). `titulartarantula/mcq-item-writer` is reference only; don't copy its text.
- **Source rules:**
  - Credit the National Cancer Institute as the source, and link each SEER page by its title. Mark lessons "adapted from the National Cancer Institute". Never use the NCI logo, which NCI allows only on wholly unchanged NCI products.
  - Credit NHLBI as "Source: National Heart, Lung, and Blood Institute; National Institutes of Health; U.S. Department of Health and Human Services." Never use the NHLBI logo.
  - Credit "the National Institute of Diabetes and Digestive and Kidney Diseases (NIDDK)" as the source. In edited content, NIDDK and NIH logos must be removed, and the content must not "recommend specific medical advice, treatments, or referrals" or imply endorsement (NIDDK copyright page, niddk.nih.gov/copyright).
  - Never imply that NCI, NHLBI, NIDDK or NIH endorse this project or its content.
  - Text only. Never copy images from these sites.
- **Excluded sources:** OpenStax textbooks (any edition) and any books adapted from them. Their pages state that they may not be ingested into large language models or generative AI offerings without OpenStax's written permission, and the current licence is CC BY-NC-SA.
- Runs on macOS.
- **Build process:** one task at a time, each ending with a checkpoint where the owner reviews and tries the result before the next task starts.

## 4. Approaches considered

- **A. One writer, one reviewer.** One instruction set writes the whole package in one go; reviewer and checks follow. Fewest parts, but closest to "just a prompt" (anti-goal 1) and hard to tell which part caused an error.
- **B. Step-by-step pipeline, every step saved as a file.** Fixed steps, each with its own instructions file and output file; the writer works from saved source text. More parts, but source-grounded (anti-goals 1, 4), each part small and findable (7), and each step can be timed and costed (6). **Chosen by the owner.**
- **C. Team of agents** (research, instructional design, writer, reviewers). With one exam and a fixed, pre-selected set of source pages, a research agent has nothing to find beyond the saved source, and every extra hand-off between agents is another place where errors or inconsistencies can creep in. It also raises cost and run time per package, and makes it harder to trace which agent caused a problem. Rejected.

## 5. The study package (decided with the owner)

Each package covers one sub-topic within a body system (for example "blood flow through the heart" within the cardiovascular system) and contains:

1. **Learning objectives:** 4–5 (default 4), each with one observable verb (identify, explain, predict, compare…, never "understand" or "know"), at the Remember/Understand/Apply levels.
2. **Core lesson:** plain language, one idea at a time, key terms defined the first time they appear, short paragraphs that read well on a phone. About 10–12 minutes of reading.
3. **Diagram brief:** a written description of the diagram that's needed, detailed enough for an illustrator to draw it: what it shows, the view or orientation, every label, and what the student should notice. It doesn't point to any existing figure.
4. **Why it matters:** a short real-life or clinical example that makes the idea stick, taken from the source pages wherever possible (for example an NHLBI or NIDDK page on a related condition), so it is traceable. It explains; it never gives specific medical advice.
5. **Common confusions:** the terms or concepts students typically mix up, and how to tell them apart.
6. **Practice questions:** **3 per objective** (so 12 by default, 15 with 5 objectives). Four options, one best answer, no trick wording, answerable in about a minute (TEAS allows about 1.2 minutes per science question). Each question has one main objective (its testing point) and may draw on other knowledge. The 3 questions for an objective approach it from different angles, at least one asking the student to apply the idea to a new situation. Each question explains why the right answer is right and why every wrong option is wrong.
7. **Sources:** every key fact is tagged with the page it came from, by page title and link, for example `[SEER: Structure of the Heart](https://training.seer.cancer.gov/anatomy/cardiovascular/heart/structure.html)`. The package ends with a sources list (every page used, with its title, link and date retrieved) and the credit lines from section 3, including "Adapted from the National Cancer Institute".

One sitting is about 25–30 minutes in total. If grading shows that is too long, trim the lesson, not the questions.

**Evidence behind these numbers** (from research during brainstorming): 3–5 objectives per session is teaching-centre advice (Yale, Carnegie Mellon, Michigan Tech); "one testing point per item" is from the NBME item-writing guide and Haladyna & Downing; no authoritative source gives a number of items per objective, so "3 per objective" is the owner's practical choice, made because very short quizzes (under ~10 items) give unreliable scores. The design and the final report must say so honestly.

**Topic list (decided with the owner):** a "topic" is one entry in a topic list file. Each entry names the sub-topic, its body system, its intended depth, and the exact source pages it draws on (title and link): SEER first, then any NIH supplement pages needed to fill gaps. Claude drafts the list from the SEER module's navigation and the NIH pages, and the owner checks and corrects it. The pipeline only saves the pages the list names; the AI never chooses pages itself. The list is also part B's batch input.

**No-gaps rule (decided with the owner):** a topic's depth is limited to what its source pages actually teach. Anything the sources don't cover is out of scope for that package; the writer doesn't fill it from the AI's own knowledge, and the reviewer flags any claim that goes beyond the sources. Before a topic enters the topic list, its intended depth is checked concept by concept against the source pages, and a topic is only accepted if every concept at its depth is covered.

**First topics (chosen by the owner after a coverage check of nine candidates):**

| Topic | Body system | Depth (all covered by the sources) | Out of scope (not covered, or too deep for TEAS) |
|---|---|---|---|
| Blood flow through the heart / cardiac cycle | Cardiovascular | Chambers, valves and their locations, path of blood through heart and lungs, pulmonary vs systemic circuits, systole vs diastole, valves opening and closing, heart sounds ("lub-dub") linked to valve closure | Isovolumic phases, pressure and volume values, S3/S4, pressure–time graphs |
| Bone structure and the skeleton | Skeletal | Functions of the skeleton; the four bone shapes (long, short, flat, irregular); parts of a long bone (diaphysis, epiphysis, periosteum, medullary cavity, articular cartilage); compact vs spongy bone; osteoblasts, osteocytes, osteoclasts; axial vs appendicular skeleton | Sesamoid bones, yellow marrow |
| Kidneys and urinary tract: structure and functions | Urinary | Kidney regions (cortex, medulla, renal pelvis); glomerulus filters blood, tubule returns needed substances and removes wastes; what normally stays out of urine (proteins, blood cells); path of urine (kidney → ureter → bladder → urethra); ADH and water reabsorption; other kidney functions (erythropoietin, renin and blood pressure, electrolytes, blood pH) | Named tubule segments (proximal/distal tubule, loop of Henle in detail), "secretion" as a named process |

The owner confirms that each depth is still a solid TEAS topic. Source pages and known source problems are in section 14.

**Part A is done when** 3 topics from 3 different body systems have each run all the way through and received the owner's decision.

**Topic scope:** the official TEAS 7 A&P objective list could not be retrieved (ATI shows it only as an image). As a provisional scope we use the 11 body systems in ATI's 2016 (TEAS 6) outline: general anatomy & physiology, respiratory, cardiovascular, gastrointestinal, neuromuscular, reproductive, integumentary, endocrine, genitourinary, immune, skeletal. Labelled provisional until checked against the current ATI outline.

## 6. The pipeline (approach B)

The owner starts a run with one command naming the topic. The pipeline creates a folder for the package and runs these steps in order. Each step has its own instructions file and leaves its own output file.

1. **Source extract.** Saves the text of the pages named in the topic list into the package folder: text only, no images. Each saved page records its title, web address, date retrieved, the page's own "last updated/reviewed" date if it shows one, and its credit line. Everything after this step works from this saved text, not from the AI's memory.
2. **Objectives and question plan.** 4–5 objectives, and which 3 questions will cover each objective.
3. **Lesson.** Parts 2–5 of the package (lesson, diagram brief, why it matters, common confusions), with source tags.
4. **Questions.** Part 6, with explanations for every option and an objective tag per question.
5. **Automatic checks.** A script (not the AI) checks the package; see section 7.
6. **Independent review.** A separate reviewer subagent checks medical accuracy; see section 8.
7. **Approval sheet.** Gathers the check results and reviewer findings into one sheet for the owner; see section 9.

**Re-running steps.** Any step can be re-run on its own for an existing package. This is needed for revisions, and for the evaluation, where the owner plants deliberate errors into a finished package and then re-runs steps 5–7 to see whether they are caught.

**Exam profile.** One short settings file holds everything exam-specific: exam name and section, topic scope, allowed question format, number of objectives and questions, reading-time targets, the approved source and its licence/credit line. The instructions files read it rather than hard-coding these.

**Timing.** Each run records when each step started and finished, so part B can report time per step. (Cost is measured in part B, where the Agent SDK reports it.)

## 7. Automatic checks (hooks and scripts)

Deterministic checks, run by code rather than the AI, before any human or AI review. At minimum:

- every required package part is present;
- objectives: 4–5, each starting with an allowed observable verb;
- every question has exactly four options, exactly one marked correct, an explanation for each option, and one objective tag;
- exactly 3 questions per objective;
- every source tag's link matches a page that is actually in the saved source extract, and its title matches that page. This catches invented or mistyped sources. It can't tell whether the page supports the claim; that's the reviewer's job;
- the sources list and the required credit lines are present, including "Adapted from the National Cancer Institute" whenever a SEER page is used;
- the package contains no images and no links to image files;
- the words "verified", "fact-checked" or similar do not appear in the package unless the owner has approved it;
- the lesson and questions contain no calls to action copied from the source pages ("watch a video", "visit our … page", "find out if …", suggestions to see a doctor or join a trial). The saved source pages keep them word for word, because they are the record of what the source said; NIDDK's reuse terms forbid edited versions that recommend treatments or referrals. (Added by the owner on 2026-12-22, after reviewing the saved pages.)
- no explanation is empty or copy-paste: each option's explanation has at least 8 words, the same sentence pattern is not reused across options with only the option's name swapped in, and no two options in one question share an explanation. This only catches explanations that say nothing; whether an explanation teaches well is judged by the reviewer and the owner. (Added by the owner on 2026-12-28.)
- the lesson text the student reads (core lesson, why it matters, common confusions) keeps the owner's length limits: at most `max_sentence_words` words per sentence and `max_paragraph_sentences` sentences per paragraph, set in the exam profile in step with her lesson rules (20 and 2 for TEAS). (Added by the owner on 2026-12-29, after a test lesson broke her paragraph rule without any check noticing.)

Failures are listed on the approval sheet. A failed check doesn't stop the pipeline; it is shown prominently.

## 8. Independent medical reviewer

A separate reviewer subagent with its own instructions file.

- **Independence:** it sees only the saved source extract, the package, the exam profile and its own review rules. It never sees the writer's reasoning or instructions. It can read files but cannot change the package.
- **Claim by claim:** for each key claim in the lesson and each question's explanations, it records one of: *supported* / *not found on the cited page* / *contradicted by the source* / *sources disagree* / *beyond the source*. It quotes the exact source sentence it relied on.
- **Source problems:** the sources themselves can be wrong, dated or inconsistent. (SEER's pages carry no "last updated" date, and one SEER page says the atria and ventricles contract "at the same time", which conflicts with SEER's own conduction text and with NHLBI.) The reviewer flags any claim where sources disagree, or where a source looks questionable, for the owner to decide. It never silently picks one source over another.
- **No medical advice:** it flags any sentence that reads as specific medical advice to the student.
- **Question by question:** it checks that the keyed answer is correct and is the only defensible best answer; the distractors are plausible and from the same category; the question passes the cover-the-options test (answerable without seeing the options); it fits its objective; it is at TEAS level and not trivia; the wording is clear and fair.
- **No verdict.** It reports findings with severity, flagged items first. It never recommends "approve". (Showing evidence rather than a recommendation reduces automation bias, per NIST AI 600-1 and the human-oversight literature.)
- **States its limits.** It lists what it did not check (for example teaching quality, the diagram brief, anything beyond the saved sources).
- **PubMed: not in this plan.** Claims marked *beyond the source* (for example a clinical example not on the saved pages) are flagged for the owner to judge. Checking them with Anthropic's PubMed connector is a planned extension after part A. Before designing it, confirm the connector works both in Claude Code and in the Agent SDK used by part B. The reviewer never invents a reference. *(Proposed by Claude, approved by the owner: the saved sources cover the TEAS level, and the connector isn't set up yet.)*

## 9. Approval sheet and the owner's decision

One sheet per package version, flagged problems at the top:

```
PACKAGE: Blood flow through the heart · version 3
A. Automatic checks   (pass/fail list)
B. Reviewer findings  (flagged first, each with the quoted source sentence)
C. Not checked by the AI
D. Owner's checklist per question: one best answer · plausible distractors · clear · fits objective · right level
E. Decision: Approve / Revise (notes go back to the writer) / Reject, with a reason
```

- **The decision is the owner's own action.** The AI must not be able to write or change an approval. The decision record is created from what she does (for example a command she types, captured by code), and a hook blocks the AI from writing to the decision record.
- **Every decision is logged** with date, package version, decision, reason, and a fingerprint (a SHA-256 hash) of that version's content. A package only counts as finished when an *Approve* record exists for its current version and the content still matches the fingerprint, so any later change to approved content is visible.
- **Her per-question checklist is saved** as part of the decision record (per question: fine / issue + short note). This keeps a record of the expert's judgement (anti-goal 2) and gives the Evaluation data, such as how often she and the AI reviewer disagree. *(Proposed by Claude, approved by the owner.)*
- **Versions are separate folders** inside the package folder (`v1`, `v2`, …), not just Git history, so the owner can open and compare them directly. An approval belongs to one version folder. *(Proposed by Claude, approved by the owner.)*
- **Revise** saves her notes; nothing re-runs automatically. Re-running is a separate command she gives. Claude proposes the earliest step her notes affect, she confirms it, and that step **and every step after it** re-run into a new version folder. Later steps are never skipped. *(Proposed by Claude, approved by the owner: keeps the decision capture free of AI work, and avoids silently skipping a dependent step.)*
- **Approval doesn't change the package content.** The approval record sits beside the version it approves.

**What is public (decided with the owner):** everything the pipeline produces goes into the public repository: approved, revised and rejected versions, review sheets and decision records. Publishing what the review caught makes the review process auditable (anti-goals 2 and 3). Copies with planted errors live in a separate, clearly labelled evaluation folder ("contains deliberate errors"). Every saved source file carries its page title, link and credit line. Whether approved packages show the reviewer's name is decided before the first package is published.

## 10. Who writes what ("in between", decided with the owner)

- **The owner writes** the medical and educational rules: the lesson style rules, the item-writing rules (in her own words, following NBME principles), and the reviewer's medical rules. Claude advises and suggests.
- **Claude writes** the technical wiring: plugin structure, command, step orchestration, hooks, check scripts, file layout. Kept small, with a plain-English comment on every step.
- **Order of work:** the build task for each writing or review step starts with a session where the owner writes that step's rules, with Claude advising. To test the wiring before her rules exist, Claude may use a minimal stand-in rules file. It is clearly labelled `STAND-IN — to be replaced by the owner` and is never used to produce a package she grades. *(Proposed by Claude, approved by the owner.)*

## 11. Transparency (anti-goal 7)

These are requirements, not extras:

- Most of the plugin is plain-English text files (instructions, reviewer rules, exam profile) that anyone can read and edit like documents.
- Code is kept small, with a plain-English comment on every step.
- Every design decision has a written "why" (this document plus a decision log).
- Each build task ends with a result that can be tried before the next task starts.
- `docs/how-it-works.md`: a one-page map of every part, what it does and why it exists. It is the first thing a visitor to the repository reads.

## 12. What the plugin must provide for part B and the Evaluation

- Runnable without manual steps other than the owner's decision (so the batch script can run many topics).
- Per-step timing and clear success/failure per step.
- Re-running individual steps on an existing package (for planted-error tests).
- **Baseline comparison (anti-goal 1):** the Evaluation will also generate a plain-chatbot version of the same topics and the owner grades both blind. The plugin doesn't build this, but its package format should be easy to compare side by side with a plain version.

## 13. Left to the builder

- Plugin folder layout, file names, and how the plugin is installed for this project.
- The file formats of each step's output (readable by the owner; structured enough for the check scripts).
- How the source pages' text is fetched and saved (text only).
- Exactly how the owner's decision is captured, as long as the AI cannot write it.
- How timing is recorded.
- The order of build tasks, provided each one ends with something the owner can see or try.

## 14. Source coverage for the first three topics (checked 2026-12-14 and 2026-12-17)

Nine candidate topics were checked concept by concept against the SEER module and the NIH pages. Anatomical terminology, blood glucose regulation, breathing and gas exchange, components of blood, skeletal muscle and skin were rejected because their sources leave out core concepts (for example anatomical position, glycogen, lung volumes, blood types, the sliding filament mechanism), or because the only source contradicts itself (skin). The three chosen topics:

**Blood flow through the heart / cardiac cycle.** Pages: [SEER: Structure of the Heart](https://training.seer.cancer.gov/anatomy/cardiovascular/heart/structure.html), [SEER: Physiology of the Heart](https://training.seer.cancer.gov/anatomy/cardiovascular/heart/physiology.html); supplements [NHLBI: How Blood Flows through the Heart](https://www.nhlbi.nih.gov/health/heart/blood-flow), [NHLBI: How the Heart Beats](https://www.nhlbi.nih.gov/health/heart/heart-beats).
- Covered: everything at the chosen depth. NHLBI supplies the venae cavae and lungs steps, valve opening, and "lub-DUB" linked to valve closure. The pulmonary and systemic circuits are described; the lesson names them.
- Known source problems: SEER says both atria and ventricles contract "at the same time", which conflicts with SEER's own conduction text and with NHLBI. SEER's statement that heart rate is "reliant on the atrioventricular node" is unclear next to its description of the SA node as the pacemaker.

**Bone structure and the skeleton.** Pages: [SEER: Introduction to the Skeletal System](https://training.seer.cancer.gov/anatomy/skeletal/), [SEER: Structure of Bone Tissue](https://training.seer.cancer.gov/anatomy/skeletal/tissue.html), [SEER: Classification of Bones](https://training.seer.cancer.gov/anatomy/skeletal/classification.html), [SEER: Bone Development & Growth](https://training.seer.cancer.gov/anatomy/skeletal/growth.html), [SEER: Divisions of the Skeleton](https://training.seer.cancer.gov/anatomy/skeletal/divisions/).
- Covered: all five functions; four bone shapes; compact vs spongy bone; the three bone cells; axial (80 bones) vs appendicular (126 bones), 206 in total.
- Note: the parts of a long bone are described within the bone-growth text rather than as a labelled list, so the source extract must include the growth page.
- Known source problems: "about 20 percent of the body weight" for the skeleton, worth the owner's check.

**Kidneys and urinary tract: structure and functions.** Pages: [SEER: Introduction to the Urinary System](https://training.seer.cancer.gov/anatomy/urinary/), [SEER: Components of the Urinary System](https://training.seer.cancer.gov/anatomy/urinary/components/), [SEER: Kidneys](https://training.seer.cancer.gov/anatomy/urinary/components/kidney.html), SEER ureter, bladder and urethra pages, [SEER: Pituitary](https://training.seer.cancer.gov/anatomy/endocrine/glands/pituitary.html) (for ADH); supplements [NIDDK: Your Kidneys & How They Work](https://www.niddk.nih.gov/health-information/kidney-disease/kidneys-how-they-work), [NIDDK: The Urinary Tract & How It Works](https://www.niddk.nih.gov/health-information/urologic-diseases/urinary-tract-how-it-works).
- Covered: everything at the chosen depth. NIDDK supplies "the glomerulus filters your blood, and the tubule returns needed substances to your blood and removes wastes" and that proteins and blood cells stay in the blood.
- Known source problems: the NIDDK kidney page was last reviewed in June 2018. Its figures ("about a half cup of blood every minute" vs "about 150 quarts" a day; the urinary-tract page says "120 to 150 quarts") don't agree, and it calls the filtered fluid "blood". The lesson avoids these figures unless the owner confirms them.

**Every page is saved with its date.** SEER anatomy pages show no last-updated date; this is recorded as "no date shown".

## Sources used in this design

- ATI help centre: TEAS overview, question types, content areas (help.atitesting.com); ATI TEAS outline 2016 (Bucks County Community College copy).
- Reuse policies: NCI (cancer.gov/policies/copyright-reuse), NHLBI (nhlbi.nih.gov/about/contact/trademark-branding-and-logo), NIDDK (niddk.nih.gov/copyright); OpenStax *Anatomy and Physiology 2e* preface (reason for exclusion).
- NBME, *Constructing Written Test Questions for the Basic and Clinical Sciences* (2016 edition).
- Haladyna & Downing item-writing rules (Penn State Schreyer Institute handout).
- ETS *Standards for Quality and Fairness* (2014); ITC/ATP *Guidelines for Technology-Based Assessment* (2022).
- NIST AI 600-1 *Generative AI Profile* (2024); EU AI Act Article 14.
- Yale Poorvu Center, Carnegie Mellon Eberly Center, Michigan Tech (learning objectives); Peeters et al. 2021 and Sinharay 2010 (reliability of short quizzes); Roediger & Karpicke 2006; Dunlosky et al. (retrieval practice).
