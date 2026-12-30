# Documentation: what each repo owes

Keep instructions and current behaviour in the repository. Use GitHub issues for plans,
unfinished work and verification steps. Record test evidence in the issue or pull request.
When retiring a plan, move any lasting instructions into the appropriate guide. If a check
fails, open or update an issue with the expected result and a way to reproduce the failure,
then remove the plan and links to it.

## The files

One page answers one kind of question (Diátaxis): a first run, a task, a fact, or how it is built.
Never two in one page.
For: a person following steps loses the thread at the first paragraph about settings.

| File | Answers | Needed |
|---|---|---|
| `README.md` | What is this, is it for me, how do I get it | always, under 100 lines |
| `docs/start.md` | My first working result, step by step from nothing | HMC; an app whose first use takes more than three steps |
| `docs/user.md` | How do I do X, everyday tasks | always |
| `docs/admin.md` | How do I do X, tasks only an administrator does | where there are more than five |
| `docs/troubleshooting.md` | It does not work: symptom, cause, fix | where a person can meet a failure |
| `docs/reference.md` | What does this setting or word mean | where `user.md` would need a table |
| `docs/architecture.md` | How is it built: context, building blocks, data, deployment, interfaces, quality rules | always, under 200 lines |
| `docs/operations.md` | How do I run it: configuration, backup, monitoring, upgrade | server apps |
| `docs/development.md` | How do I change it: setup, tests, CI, release | always |
| `CHANGELOG.md` | What changed, one line each, current major only | always |
| `SECURITY.md`, `CONTRIBUTING.md`, `LICENSE` | How to report a hole, how to help, what I may do | always |
| `AGENTS.md` (+ `CLAUDE.md` importing it) | Which file answers what, for an agent | always, one screen |
| `docs/images/` | Screenshots, with invented data only | where a screen exists |

- Keep decision logs, acceptance reports, dated quotes and internal discussions out of published guides.
  Explain a design constraint in the architecture guide when it affects current behaviour.
- The rulesets keep the same top level (`README.md` as the map, `CHANGELOG.md`, `AGENTS.md`) and
  their topic files; the contract spec is one reference document.
- `THIRD-PARTY.md` and `AI-DECLARATION.md` are described in `oss.md`. A note
  that sits beside its files (a `README.md` in `tools/`) moves into `docs/development.md`.
- `tools/docs-check <repo>` checks the structure and the limits below.

## The README

Start with the problem the product solves and who benefits. Help readers decide whether
they can use it by stating platform requirements, distribution options and limits early.
Link to HMC when it is a prerequisite. Standalone tools should explain how to run independently.

Choose examples that show useful results. A screenshot with fictional data, a short table
or a few concrete tasks may communicate more than a feature list. Use headings that suit the product.

Give readers a working installation path or link to a tested first-run guide. Include the
working directory for commands and explain where to obtain any required values. Distinguish
default behaviour from optional services. Link the user and developer guides and licence.

## Reproduce a README screenshot

- Capture the real interface in a browser with a fresh local fixture. Review the rendered image
  at full size for mixed languages, clipped text and real names or details.
- Keep the fixture with the app and document its capture command. An ASGI app can use
  `tools/readme_shot.py` from HMKit with Playwright and its Chromium installed. Its fixture
  defines a `scenario(scratch)` context manager that yields a test client, the page path,
  viewport size and a callback to check the rendered page.
- Keep external services out of screenshot runs. The ASGI capture tool fulfills requests
  through the test client and blocks other origins.


## A guide a new reader can follow

- One task, one heading, and the heading names the task: "Add a person", not "People".
- Steps are numbered, one action each. Say what the person sees when it worked.
- A list item is at most 3 lines; a section at most 40 lines. A longer item is a section of its own.
  For: a wall of bullets scores as easy to read and is still impossible to find anything in.
- The common way first; the exception after it, or in `reference.md`.
- Name a button exactly as the screen does, in bold. Name the way to it: **System › Backup**.
- Explain an HM term where it first appears, or link it to `reference.md`.
- Internals (a file, a table, a queue, a threshold) belong in `architecture.md`.
- Before a page is called done, somebody who has not seen the product follows it, using nothing
  else. For: a readability score cannot tell that a step is missing.

## How to write

Write natural, professional English for the reader of each page. Reviewers assess the
wording. `tools/docs-check` checks structure, file links, length limits and dependency notices.

- Address readers directly when explaining actions. Identify the app that performs each automatic step.
- Use familiar technical terms such as *rollback* and *validation*. Explain unfamiliar terms at first use.
- Describe observable results. For example, “HMFin imports statements that pass validation.”
- Preserve exact labels, commands and configuration names. Use one language per example and fictional data.
- Lead with the usual case. Explain prerequisites, optional features, failure conditions and recovery steps.
- Keep sentences concise and vary their length. Avoid slogans, rhetorical questions and personification.
- Document what ships. Update the relevant guides with the code and verify cross-app claims at both ends.
- Give the reason for an engineering constraint where it affects a decision.

## When something generalises

If a second app could hit it, it belongs in this kit, in its own PR, in the same change as the fix.
The routing table for which file it lands in is `../guardrails.md` §11.
