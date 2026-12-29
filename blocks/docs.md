# Documentation: what each repo owes

State lives in the forge as issues; knowledge lives in markdown. There is no backlog file. Every
open issue carries a `verify:`, the one command that closes it.
For: a document has no close event, so state written into one goes stale silently.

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
| `docs/plans/<issue>-<slug>.md` | A work plan while its issue is open; deleted by the PR that closes it | transient |

- Not kept in a repo: decision logs, audits, reviews, retrospectives, migration notes, finished
  plans, "why we changed X" sections, dated quotes. A decision that still binds is one line in
  `architecture.md`; the rest goes to a private archive.
- The rulesets keep the same top level (`README.md` as the map, `CHANGELOG.md`, `AGENTS.md`) and
  their topic files; the contract spec is one reference document.
- `THIRD-PARTY.md` and `AI-DECLARATION.md` are described in `oss.md`. A note
  that sits beside its files (a `README.md` in `tools/`) moves into `docs/development.md`.
- `tools/docs-check <repo>` checks the structure and the limits below.

## The README

In this order, and nothing else:

1. **What it is**: two or three short paragraphs without a heading. What it is for, who has that
   problem. The same words go on the app's About screen (`design/webapp.md` §7c).
2. **One picture** of the main screen with invented data, where a screen exists.
3. **What you get**: five to ten features, each as what the person gets, one line each.
4. **Install**: what is needed first, then a command or clicks that work as written. An app says
   that it needs HMC, in one sentence what HMC is, and links to it.
5. **Limits**: what it does not do.
6. **Documentation**: links to the files above.
7. **Licence**: one line.

- A command is complete. No `<image>`, no "your image here": a real public address, or a sentence
  that says where the value comes from. For: a reader cannot guess it.
- No engineering notes, no "run on its own" section: an app runs only under HMC (contract 2.0).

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

- Neutral and impersonal: no "we", "our" or "us", no story, no judgement of a rule or its author.
  Write "Decided against:", not "What we deliberately do not do". `tools/docs-check` finds the words.
  For: a reader outside the house looks for the rule, not for who made it or how.
- State the rule or the fact first. No introduction, no metaphor, no punch line, no word in
  capitals for emphasis.
- Present tense, what is true now. No dates, no names, no incidents, no issue numbers in prose,
  except a `refs #N` line where an open issue still owns the work.
- User docs say what the person gets and does, never how it is built.
- Write for someone who may not read English first: short sentences, one idea each.
- A rule is one imperative line plus `For:` and one line of purpose.
  For: a rule without its purpose gets removed by the next person it inconveniences.
- No version numbers or counts in prose. For: they rot while reading as authoritative.
- Use one language for the interface and invented data in each example, English in English documentation, with fictional names for people, brands, artists and cards.
  For: readers can follow the example, and the documentation keeps personal data and real identities out of it.
- Plain words, short sentences; a table or a list where it is shorter than prose.
- Put a rule where it will be met (a sizing trap beside the sizing table), and prefer a comment in
  the file that carries the setting.
- Name the known problem, not only the normal case: "podman rewrites `httpGet` into an in-container
  `curl`", not "configure a probe".
- Update every doc in the same change as the code. A plan describes the change while its issue is
  open; on close, what holds moves into `architecture.md` or `user.md` and the plan is deleted.
- Do not assert another app's behaviour without re-reading it; a brief carries the command that
  establishes each claim. For: these repos change daily.

## When something generalises

If a second app could hit it, it belongs in this kit, in its own PR, in the same change as the fix.
The routing table for which file it lands in is `../guardrails.md` §11.
