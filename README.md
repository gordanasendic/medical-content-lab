# Medical Content Lab

An AI pipeline that turns an exam topic into a checked study package: a short lesson plus practice questions, grounded in copyright-free US government sources, checked by code and by an independent AI reviewer, and approved by a physician before it counts as finished.

**Status:** design approved; build in progress. First target: ATI TEAS anatomy & physiology.

## How it works

Each topic goes through seven steps, and each step saves a file that can be opened and checked:

**save sources → objectives → lesson → questions → automatic checks → independent AI review → physician approval**

- **Grounded in sources.** The writer works only from saved text of the source pages, and every key fact links to the page it came from.
- **Checked by code.** Scripts, not the AI, check the format, the source links and the credits.
- **Independent review.** A separate, read-only AI reviewer quotes the source for every claim, flags disagreements between sources, and never recommends approval.
- **Human approval.** Only the physician can approve. Every decision is logged with a fingerprint of the exact content it covers.

## Documents

- [Design](docs/superpowers/specs/2026-12-14-medical-content-plugin-design.md): what is being built and why, including the approaches that were rejected.
- [Build plan](docs/superpowers/plans/2026-12-17-medical-content-plugin.md): the step-by-step plan, one tested task at a time.

## Roadmap

1. **Plugin (part A):** the seven-step pipeline as a Claude Code plugin (skills, a reviewer subagent, hooks).
2. **Batch runs (part B):** a Python script using the Claude Agent SDK to run many topics and log results, time and cost.
3. **Evaluation:** physician grading with a rubric, deliberately planted errors, and a comparison against plain chatbot output, reported honestly.

## Sources and credits

Content is adapted from copyright-free US government sources, text only:

- National Cancer Institute (NCI), [SEER Training Modules: Anatomy & Physiology](https://training.seer.cancer.gov/anatomy/). Adapted from the National Cancer Institute.
- National Heart, Lung, and Blood Institute; National Institutes of Health; U.S. Department of Health and Human Services.
- National Institute of Diabetes and Digestive and Kidney Diseases (NIDDK).

NCI, NHLBI, NIDDK and NIH do not endorse this project or its content. The content is for exam study only and is not medical advice.
