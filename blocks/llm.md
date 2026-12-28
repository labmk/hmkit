# Using a model, when a model is the right tool

## Deterministic first, model for the long tail

For anything with a barcode, a schema or a standard, a parser beats a model on accuracy and cost.
Run **two paths as peers on every source**: KItinerary (vendor extractors; IATA/UIC/ERA barcodes,
Apple Wallet, JSON-LD in confirmation emails) and an LLM. Path A reads a signed barcode to the
second and no model is trusted over it; path A is also **silent about prices, addresses and door
codes even on documents it parses perfectly**, and path B reads those.

Neither is a fallback. They are reconciled **per field, with provenance**, which makes a model's
output trustworthy rather than a guess.

## No list of providers in an app

- **An app accepts the backend HMC holds as it comes.** It names a purpose, HMC's gateway picks the
  provider and the model; the value is for display. A text or picture purpose declares no `choices`
  (contract 2.27), and nothing in the app branches on a provider's name to decide whether to ask.
  For: an app's own list refuses the model the household chose, and every new provider is a release of
  every app.
- News or papers that may not leave the house are **Local only** on HMC's Models page, where the
  gateway enforces it, not a list in the app.

## Making a small local model reliable

None of these is fixable by instruction alone:

- **A flat 36-field schema puts the hotel name in `address`.** Extract in **two passes**: classify
  the document into item kinds, then extract against a schema **narrowed to just those kinds**.
  For: scoping fields per kind removes the wrong answer from the option set instead of arguing
  against it.
- Fields with similar names attract each other's values (`valid_from` pulling in stay dates); keep
  them out of the same narrowed schema.
- Ask for exactly what you will store, and validate it on the way in.
- **The model quotes the date's own words, code computes the date.** Ask for the text it read
  (*Wednesday 11:15*, *next Friday*) beside the date, and let code resolve a weekday against the
  document's day; where they disagree the words win. List the coming days with their weekdays in
  the prompt.
  For: a small model reads *Mittwoch* correctly and writes Thursday's date, and nothing flags it.
- **Validate an answer of many rows row by row.** A bad row (an unknown key, a value outside the
  listed set) is dropped with its reason and the rest kept; a value the model used without listing
  it, where the list was the model's own, is added. Refuse the whole answer only when its shape is
  wrong or no row is left. Ask for a few words of why per row and show them beside it.
  For: one stray row voided a whole slow call, and the person saw only "failed".

## Local versus hosted is a measurement, not a preference

Choose the default on measured latency (a local 7B needs ~60s for a one-item document and 400s+ on
a five-passenger ticket, against 3.5s and 11.5s hosted). Keep the local stack deployed so "documents
never leave the box" remains a live option, selectable per ingest. The shared Ollama service is
**unauthenticated**, so it is never tunnelled.

Make the provider pluggable behind one interface, make the choice explicit per operation rather than
a global default, and say in the UI which one ran.

## A scan is text first: OCR here, then the text model, and only the head

A document's purpose, sender and date are in the header of its first page, so a reader that names or
files documents needs that head, not the whole file, and not a picture of it:

- **OCR a scan on the box (`ocr`), then send the text to `text.extract`.** Only a picture OCR finds
  too few words in (a photo of a thing) still goes to `vision.extract`. PP-OCRv5 (`ppocrv5-eslav`,
  RapidOCR) reads a synthetic German letter at 99 % of its characters in 5 s a page.
  For: `vision.extract` goes to a cloud model in the `full` tier, so every family scan leaves the
  house, and a local vision model is slower than OCR plus the text model.
- **Render for OCR larger than for a vision model**: an A4 page at 150 dpi (1754 px); fit it down to
  the vision model's size only if it goes there.
- **Render a PDF page to a pixel side, never at a fixed dpi.** Scale = min(dpi / 72, side / long
  side in points) (pypdfium2), or `pdftoppm -scale-to <side>`; rendering large and shrinking
  afterwards still peaks.
  For: a phone's scan declares one point per camera pixel; a 632 KB receipt is a 2720 x 3627 pt
  page, 150 dpi makes it 5667 x 7556 px and 358 MB, and a 384 Mi pod is killed.
- **Check a PDF's text layer before a model reads it.** Drop a font's ToUnicode map when it names
  codes outside FirstChar to LastChar and moves plain letters (it is keyed by glyph number; the
  WinAnsiEncoding is right), and take pdfium's text when it holds twice the digits pypdf's does.
  Copy `_drop_glyph_maps` and `_pdfium_pages` from HMFin's `reader.py`.
  For: the page prints right and the text is a cipher ("PNK August OMOM"); a model spends 32,000
  tokens solving it, or guesses.
- **Cap the prompt to the head.** The prompt carries 2,500 characters; keep the full text for
  search, the cap is the prompt's only.
  For: on homesrv's CPU the 30B text model reads 24 tokens a second, so 8,000 characters are 117 s
  before the first word of the answer.
- **An embedding model beside the text model needs both loaded** (`OLLAMA_MAX_LOADED_MODELS` 2).
  For: with one, each embed between two readings reloads the 19 GB text model (~89 loads in 12 h).

## The providers are a registry, and there is exactly ONE AI configuration

- **Declare each provider once**, with its base URL, its default model, the setting its key lives in,
  the environment variable that is that key's default, whether it leaves the house, and whether it
  can see a picture. The settings page, the key list, the config route and the call path all walk
  that one table, so a provider added to it appears in the interface with its own section, key field
  and state light, and nothing else is touched.
- **Group by REQUEST SHAPE, not by vendor.** Gemini publishes an OpenAI-compatible surface and costs
  no code; **Anthropic is not a base-URL swap** (`/v1/messages`, `x-api-key`, content blocks), so it
  is a second shape, carried as a field on the provider rather than an `if` at each call site.
- **The environment is the DEFAULT for a key, never the configuration.** A deployment that already
  set one keeps working with nobody visiting the page, and a key saved in the interface wins.
- **NEVER let a second AI config live beside the one on the settings page.** AI routes that read
  `settings.AI_*` directly while the page writes its own leave the page saying OpenAI is live while
  the one AI control most people press is pointed somewhere else. **A light reporting on a
  configuration nobody uses is worse than no light**, because it is believed.
- **Managed, the provider registry is central and the model is not** (`governance.md`). Under HMC, a
  provider's base URL and key are central entries every app references; the model, the prompt and
  the per-deployment advice below stay with the app. Still one configuration: the app's field holds
  either a value or a reference, never both.
- **Advise the model per DEPLOYMENT, next to the field.** Each provider's section names the model
  that fits *this* profile and, where the job is text, a cheaper one. As a choice offered, not a
  choice taken.
  For: one image running several deployments asks a model different questions (text in, categories
  out is not a picture in, a sentence out).
- **Ask the local stack what it actually has.** One `curl /api/tags` is the whole question, and the
  answer ("one model, text-only") is written down as a fact, which lets the page say *this model
  cannot look at pictures*.
  For: a default model that is not installed fails every local call with a 404 naming a model
  nobody has heard of.

## When a local-only app makes one deliberate call outward

Most of what we build never talks to anybody: search, text recognition and picture matching run on
our own machine, and the About screen promises it in plain words. A feature that sends something out
**is the first exception to a stated promise**, and it has to look like one (for example, filling in
a painting's artist, date and a short history by asking a hosted model).

- **Opt-in per deployment, off by default**, and named in the About screen alongside the promise it
  qualifies. A person who reads "nothing is sent anywhere else" must not be able to be wrong.
- **Show what will be sent, before it is sent.** Not a policy paragraph: the actual title, the
  actual picture, in the dialog with the button. Sending a *photograph* is a bigger step than
  sending a title somebody typed; make that difference visible rather than averaging it into one
  "use AI" switch.
- **It is a BUTTON, never a background pass.** A per-item action somebody chose, so the count of
  things that left the machine equals the count of presses.
  For: a sweep that enriches the archive overnight is the same feature with the consent removed.
- **Everything it returns is machine-written and marked as such.** A person's correction wins for
  ever afterwards, and no later machine pass writes over it.
- **A generated history is labelled as generated**, beside the fields, not in them.
  For: it is plausible prose about a real object, the most convincing kind of wrong.

## Rules

- **Budget the complete request, not a row count.** Retrieval excerpts, instructions and the
  question share the model's input allowance; reserve chat framing and output space too. Rank
  evidence before trimming and accept references only to evidence actually sent. A tokenizer for the
  chosen model gives the closest bound; a conservative UTF-8 byte budget also works when portability
  matters more than filling the window. Exercise a large multilingual archive against a deliberately
  small input budget.
  For: count limits alone let long or multilingual rows overflow a small local model with an upstream
  context error.
- **The model thinks and answers in the interface language; the source keeps its own.** Names the
  model invents (areas, categories) and its reasons are in the household's interface language,
  with a setting to override it; names copied from the source (a sender, a person, a year) stay
  as they are written. The model understanding German or Russian input is not a reason to answer
  in it. For: a proposal over a German tree came back half German, half English, for a reader
  whose interface was neither.
- **The model proposes; nothing is written until a person accepts.** An assistant that reads a
  photographed chart drafts changes; Apply is a human action.
- **Never ask the model for an id it cannot see.** Take the tree from the request context.
  For: a model asked to supply a tree id hallucinates one.
- Store what the model returned alongside what was kept, so a bad extraction is diagnosable.
- An LLM feature must degrade to "unavailable" with no key set, not fail.
- **A sampling parameter is a request the model may refuse.** OpenAI's reasoning models accept only
  the default `temperature` (and refuse `max_tokens`). When the API names the refused field
  (`error.param`), ask once more without it rather than keep a list of which models take what; and
  put the provider's `error.message` in the failure.
  For: a bare "HTTP 400" hides the cause.

## A suggestion fills an empty field and OFFERS itself under a full one

A model that describes a thing must not write the description down. The existing rule, *a machine
may write over a machine, and nothing writes over a person*, would otherwise break invisibly: the
route succeeds and the field looks fine.

**Ask on demand, return the words, and let the person save them.** If the field is empty, put them
straight in (nothing to lose, and a confirmation would be a tap for nothing). If somebody has
already written something, render the suggestion **below** the field with a control that replaces
it. Either way nothing is stored until the person's own save, which marks the text as theirs.

**Name the KIND in the prompt, from the app's own vocabulary.** The word comes from wherever the app
already keeps its nouns, never a table beside the model call.
For: "Describe this image" answers with a photograph *of* a painting ("a framed canvas on a pale
wall") where the painting was wanted; and two vocabularies drift, one of them the one people read.

**Send the thumbnail.** It already exists, is bounded, and is the same picture.
For: a 48 MP photograph is 20-30 MB, base64 adds a third, and a tunnelled app has a 100 MB body
limit before the model has an opinion.

## No result is no result

When the model is unreachable, switched off or has nothing to say, return **nothing** and say which.
Do not substitute something plausible from your own data and label it a fallback.
For: a random item tagged `random_fallback` is the answer to a question nobody asked, in the place
where the answer to the real one belongs; it makes a broken integration indistinguishable from a
working one at a glance, and "the AI is a bit useless" becomes a belief instead of a bug report.

- **A 200 with an empty answer, not a 500.** The model being switched off is not a server error, and
  an error status gives the screen nothing to say.
- **Say which of "off", "unconfigured" and "unreachable" it was.** Those need different actions from
  whoever runs it; only one of them is a fault.
- **Offer what does work.** An empty answer with two working buttons under it is a screen; an empty
  answer alone is a dead end.
- **The client raises; it never returns `[]` from an `except`.** Raise a typed "unavailable"
  carrying the state, and let the edge turn it into the 200 that says which. Tests assert the
  result's content, not `isinstance(result, list)`, which the failure satisfies too.
  For: an extraction function that swallows its error makes "nothing found" and "never asked" the
  same value, and every caller inherits the lie (a stopped Ollama, a wrong key and a timeout all
  tell a parent the school letter held no dates).

Keep the genuine 404 separate: *no resource* and *no answer about the resource* are different, and
conflating them tells a household with 700 pictures that their archive is missing whenever an API
key expires.
