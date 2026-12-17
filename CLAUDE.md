# Medical Content Lab

An AI pipeline that turns a medical exam topic into a checked study package (a lesson plus multiple-choice questions). An independent medical-accuracy reviewer checks it, and a human approves it before it counts as finished.

## Plan

1. **A: our own Claude Code plugin** for medical content: a lesson/MCQ-writing skill, an independent medical-reviewer subagent, automatic checks (hooks), and a human approval step.
2. **B: a Python script using the Claude Agent SDK** that runs the plugin on many topics in a batch and logs results, time and cost.
3. **Evaluation:** a physician grades outputs using a rubric and deliberately planted errors. We report what worked and what failed, honestly.

We use Superpowers (installed for this project only) for brainstorming and planning. We may adapt its MIT-licensed skills; if we do, keep the copyright notice crediting Jesse Vincent.

## Sources and reuse

- Main source text: NCI SEER Training Modules, *Anatomy & Physiology* (training.seer.cancer.gov/anatomy/). The text is free of copyright under NCI's reuse policy (cancer.gov/policies/copyright-reuse). Credit NCI as the source, mark our lessons "adapted from the National Cancer Institute", and never use the NCI logo.
- Supplements: NHLBI "How the Heart Works" and "How the Lungs Work" (public domain), and NIDDK pages on the kidneys, the urinary tract and diabetes/insulin (copyright-free; edited versions must not give specific medical advice). Credit each agency and never use their logos.
- Text only: never copy images from these sites, because some belong to third parties. Diagram briefs describe the diagram that's needed instead.
- Never use OpenStax textbooks (any edition) or books adapted from them. Their pages forbid use with AI without permission, and their licence is CC BY-NC-SA.
- Never imply that NCI, NIH or any agency endorses this project.
- Question-writing: follow NBME item-writing principles, written in our own words (the guide itself is copyrighted).
- Medical reviewer: Anthropic's PubMed connector. Ideas from K-Dense `citation-management` / `scientific-critical-thinking` (MIT).
- `titulartarantula/mcq-item-writer` is a reference only (its docs are CC BY-NC); don't copy its text.

## Rules

- This repository will be public. Never commit API keys, `.env` files or personal notes.
- Never invent medical references, and never claim content is verified when it isn't.
- No patient data.
