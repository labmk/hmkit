# Accounts, authorisation and login defence

**An app runs only under HMC (contract 2.0), so it holds no accounts.** HMC signs the person in and
the token's `apps` claim carries their level in the app (`contract/spec.md` §3, §7): the app keeps no
account table, no local login, no passkey and no second factor of its own.
For: an app that grows one has a second sign-in that HMC's throttling, revocation and audit never
see.

What an app still owns is **authorisation inside its own data** (the grant relation and membership
below). The sections on removing accounts, system accounts, self-service, passkeys and a second
factor describe **the account holder, which is HMC** (hmc repo); they stay here because their
reasons are the ones HMC's code is held to, and an app does not repeat them.

## Authorisation in one module

Keep the checks in one module (`access.py`) that opens with the reason it exists.
For: scattered checks are not a weaker version of centralised ones, they are the absence of a model.
Write the grant relation down first:

- `person` is a shared bank of records; a person exists once, whatever references them
- `person_tree` is **the grant**: you may see a person iff you can see a tree containing them
- **creating a container grants nothing**: a new tree is empty, so there is no path from "I made a
  tree" to "I can read someone else's records"

State the consequence in the UI rather than hiding it: once two trees share a person, they share
edits, because there is one record.

## Roles and membership

Two roles (`admin`, `user`) and **membership as a separate relation**: an admin is not implicitly
inside every trip or tree. Where an outside channel already carries the authorisation decision, use
it: create a Telegram sender automatically and attach them to the trip whose chat they wrote in.
For: chat membership *is* the decision, and a second web form would be ceremony.

## A connection names whom it concerns

A connection the admin sets up in the app's Plugins (a school portal login, a mailbox, a Telegram
chat; `plugins.md`) has **`concerns`**, the household people its data is
about: handles from App state `household` (contract 2.1), which includes children who never sign in.
A parent's school-portal login concerns the children on that account; a mailbox concerns the
people whose mail it is. Ask for `concerns` when the connection is made, default it to the whole
household, and **tag every row
read through the connection with it**, so the app can show one person's part later (a page per
child) without guessing from the content.
For: data stored untagged cannot be split afterwards.

When the person changes the answer, **re-tag what the connection already brought in**, and leave each
row's change time alone: a tag is not an edit.
For: an ORM bulk update that bumps `updated_at` makes the source undo, which compares a row with its
snapshot, refuse every undo after a sync.

No connection is made in Account: an instance serves one household (contract 2.12).

## Removing an account

Creating one is easy. The half that has to be designed is removal: three refusals plus one decision.

**The three refusals, each of which locks a household out of its own instance:**

- **The last active admin cannot go.** There are *three doors to that room*: delete, demote to
  `user`, deactivate. Guard all three in one predicate (`admins_remaining(excluding=…) == 0`) and
  call it from every route that can reduce the count.
- **Not yourself, through the admin route.** Self-deletion goes through Settings, which asks for the
  current secret.
  For: a role says who you are *allowed* to be; only the secret says you are still the person who
  signed in, and a household tablet is left unlocked.
- **Not a system account.** See below.

**The decision is what happens to what they made,** and it is the app's, not the kit's: a privacy
question about data that is partly about other people, whose shape lives in `data.md`. Choose it
explicitly: a foreign key that is `NOT NULL` forces the answer at delete time, and "whatever the
database does" is not one.

## A system account is a row, and it must be inert

Where the answer above is "somebody else owns it now", the owner is **a real row, not a NULL**.
For: a tombstone account keeps every join, listing and "who made this" working with no special case
downstream; a nullable owner puts a branch in each of them and one will be missed.

Inert means all four:

- **cannot sign in**: random secret, thrown away, *and* inactive. A row whose hash is a known
  constant is an account; `is_active = false` alone is a flag somebody can flip.
- **cannot be edited or deleted**, by anyone, through any route.
- **is not offered** as a target in any admin picker.
- **is created at startup, idempotently**, and *adopted* rather than duplicated if the name already
  exists (two accounts called `deleted` is worse than one that has to be locked).

Its existence is an invariant of a live database, so create it where the schema is created,
including in the test fixture. A test database that lacks it tests a state no deployment is in.

## Self-service asks for the current secret

Change of password, export, deletion: each one, every time, even though the session is already
authenticated.
For: the session proves an account; the secret proves the person, which matters on a shared device.

**Say what changing the password did NOT do.** With stateless tokens and no revocation list,
sessions already signed in stay signed in until they expire. Somebody changing their password
because they are worried needs to know which of the two things they just got.

## Passkeys, and the one decision that is permanent

A passkey is the right daily credential for a household: nothing to remember, nothing to type on a
phone, phishing-resistant by construction, and on Apple devices it syncs through iCloud Keychain so
a new phone inherits it. Nothing new has to be deployed: one server library (`webauthn` in Python,
pure, no native build), one table, and two browser calls that already exist.

**It needs a secure context.** `https://<app>.example.com` answers 200 and so does
`http://192.168.15.10:8160`, the same app by two routes, and **WebAuthn works on the first and cannot
work on the second**: anyone reaching an app by `IP:port` on the LAN finds the passkey button
absent. So either everybody moves to the name, or **passwords stay as the fallback**, which they
should anyway, for recovery.

### The RP ID is the permanent decision

**HMC's RP ID is the apex; an app has none** (contract 2.0). An app draws no passkey control and its
sign-in is HMC's.
For: HMC is the one sign-in for every household app (`governance.md`: SSO on one origin), so its
credential *is* the household identity, and the apex keeps it valid if HMC moves host under
`*.example.com`. An RP ID can be widened later but never narrowed, and a second place that can sign
a person in is a second place HMC's throttling, revocation and audit never see.

**There is no federated user directory, and authentication never crosses between apps**: the moment
one app can sign you in to another, the apps are no longer independent. **HMC is the one sanctioned
identity provider**: it signs people in once and each app verifies its short-lived token locally
(`governance.md`, HMC `docs/architecture.md`, "Identity").

Credentials are bound to the Relying Party ID and **cannot be moved afterwards**. The two choices
are not equivalent:

| RP ID | A passkey works on | Cost |
|---|---|---|
| `hmeme.example.com` | that one app | a separate passkey per app, per person |
| `example.com` | **every** `*.example.com` app | any app on the apex can assert it |

The apex gives one passkey for the household and the wider blast radius, and cannot be narrowed
later without re-enrolling everybody. **Choose it once, deliberately, and write down why.** Choose
it before anybody enrols: after the first enrolment it describes something unchangeable rather than
making a decision. Per-app keeps both doors open (the apex can be bought afterwards, "apps not built
yet cannot assert this credential" cannot be bought back); the apex fits one product deployed
several times, where enrolling a passkey per archive stops a household at the second.

### The RP ID is configuration, and no deployment may require one

HMC and its apps are for other households too, so HMC runs on `http://192.168.1.40:8080` somewhere, where
there is no registrable domain and no secure context, and passkeys are impossible. Unset RP ID means
**the feature is not offered**, never "guess from the Host header", and **the passphrase is the
floor rather than a legacy fallback** (`blocks/deployment.md`, "A stranger's deployment"). A design
in which some deployment can end up with passkeys as its only way in is wrong. This is HMC's
configuration; an app has no RP ID.

### The apex is a wider blast radius; be honest about what it is

Any origin under `*.example.com` can request an assertion for a household passkey. What it gets is
an assertion, **not the private key**, and only the ability to authenticate that person *to itself*,
which a compromised app could already do. The real exposure is a **rogue or forgotten subdomain** on
that wildcard, so the wildcard's DNS is part of the authentication boundary and is reviewed like
one.

### Rules

- **Passkeys are added beside the passphrase, never instead of it.**
  For: a household locks itself out otherwise, and account recovery has to go somewhere.
- **More than one per account**, listed, nicknamed, individually revocable.
  For: a passkey is bound to a device and people have several.
- **Removing the last one must not remove the way in.** The same shape as "the last admin cannot be
  deleted".
- **Enrolment belongs to the person, in Settings; a configured back end is not a shipped feature.**
  Add, nickname, list and revoke, done by the account holder with no administrator in the loop: a
  passkey proves possession of a device the administrator does not have. A server side with tests
  and an RP ID set, and no `passkey` string in the frontend, is a feature present to an audit and
  absent to every person.
- **An admin may turn passkeys OFF for one account, and that is not the way back from a lost
  phone.** The toggle lives in the administration page's per-account controls, beside the
  passphrase reset (`blocks/onboarding.md` §4), and changes only whether this account may *offer* a
  passkey; the rows stay, so switching it back on restores the devices already enrolled. **Clearing
  somebody's last factor when the phone is gone remains a HOST lever** (§"A second factor, and the
  four ways it becomes a lockout").
  For: an administrator who could do that from the web is a way round the second factor for anyone
  holding an administrator's session.
  Turning it off is a change to what can sign in, so it goes through `token_epoch` like a
  revocation, and it is never a lockout because the passphrase is the floor. Where the deployment
  has no RP ID the toggle is **absent, not greyed**.
- **Revocation goes through the existing epoch.** `users.token_epoch` invalidates every live session
  on a credential change; a removed passkey is a credential change.
- **The button is drawn only where it can work**: a secure context and `PublicKeyCredential`
  present, **and an origin the RP ID actually covers**. `127.0.0.1` is a secure context with the API
  present and is not under `hmtree.example.com`, so a check that stops at "is it supported" draws a
  button that cannot work. The host must equal the RP ID or be a subdomain of it, **with the dot**.
  For: `endsWith(rp)` accepts `evilhmtree.example.com` and an `in` test accepts
  `x.com/hmtree.example.com`. A control that is always there and silently does nothing is worse than
  one honestly absent (as with the clipboard button).
- **Verify the origin; that is the phishing resistance.** Nothing else in WebAuthn provides it.
  Along with it: the challenge, the RP ID hash, the user-present flag, the signature over **both**
  the authenticator data and the hash of the client data (checking only the first leaves the
  challenge and the origin swappable under a good signature), and the counter where the
  authenticator keeps one, with **0 exempt at both ends** because every synced passkey reports 0
  forever and means it.
- **A passkey that signs in on its own must REQUIRE user verification**: `userVerification:
  "required"` in both option sets **and** the UV flag checked in the authenticator data
  (`py_webauthn`'s `verify_authentication_response` needs `require_user_verification=True`).
  For: without it a passkey is one factor, the thing in your pocket (a security key with no PIN, or
  an unlocked phone in someone else's hand answers by itself); "preferred" is the libraries' default
  and means the authenticator may skip it.
  **The test is which door the passkey opens:** a whole sign-in needs the device to have verified its
  owner, a second factor behind the passphrase does not.
- **Do not verify attestation.** Ask for `attestation: "none"` and ignore the statement.
  For: it answers "what make and model of authenticator is this", which matters to an enterprise
  with an approved-device list and nothing to a household; verifying it buys a certificate chain and
  a metadata service for a policy nobody wants to enforce.

## A second factor, and the four ways it becomes a lockout

Whether it is a code or a passkey, the same four rules apply, and each turns the factor into a way
of keeping the right person out if it is missed.

- **The honest first half must not cost anything.** A two-step sign-in where the passphrase was
  correct and the second factor has not been supplied yet is not a failed attempt. A **wrong** code
  or a bad assertion is a failed attempt and must be counted.
  For: counting the first half fires the throttle on the path *everybody* takes; six digits is a
  million, which a script walks in an afternoon.
- **Enrolment is two steps.** Store the secret when setup begins and switch the factor ON only once
  a code has proved the authenticator really has it.
  For: one flag for both lets a setup somebody abandoned half way take the account with it.
- **A factor with exactly one way to satisfy it is a lockout waiting for a flat battery.** Where an
  account has both a code and a passkey, either satisfies the second step.
  For: the phone with the passkey on it is the phone somebody leaves at home.
- **Removing a factor must not require that factor.** The passphrase alone is the right gate for a
  passkey; a *code*, which can be re-enrolled from a secret its owner still holds, may reasonably ask
  for both. Write down which you chose and why.
  For: somebody whose only passkey is on a phone they no longer have cannot produce one, exactly
  when they need it off the account.

**A code is spent when it is used.** Store the counter it was minted for and refuse anything at or
below it.
For: otherwise a code read over a shoulder or left in a chat works for the rest of its half-minute,
and the factor's claim is that using it consumes it. (A check that mints a code twice in one
30-second step tests the replay guard whether it meant to or not.)

**The way back when the authenticator is gone is a HOST lever, not an admin button**
(`blocks/admin.md`). Requiring a shell on the box is the cost and it is the point. It must not touch
the passphrase and must not drop the sessions. **Run the lever in a test**, as a real process
against a real database.
For: the person cannot sign in to ask, and an administrator who could clear it from the web would be
a way round the second factor for anybody who took over an administrator's session; resetting both
turns a support request into an account takeover; a documented lever nobody has run is a paragraph.

## The rules that keep coming back

The first two are every app's; the rest are the account holder's, HMC's.

- **The app authenticates every route itself.** For: WAN arrives through the tunnel on `localhost`
  and never traverses Traefik.
- **Unauthorised reads return 404, not 403.** For: existence is information, including through
  relation counts, search results, error codes and timing.
- **A 429 speaks the same shape as every other error.** slowapi answers `{"error": "…"}` where
  FastAPI, and therefore your client, uses `detail`, so a rate-limited caller is shown a bare status
  code. Write your own handler, return `detail` plus `Retry-After`. The limit is keyed on the
  **IP, not the account**: right for a brute-force defence, and the reason two test browsers on one
  host share one budget.
- **Sign in with the username OR the email, in one field.** People remember one or the other, not
  the one this app chose. Four details:
  - **One field, `type="text"`, `autocomplete="username"`, `autocapitalize="none"`,
    `spellcheck="false"`.** `type="email"` refuses a username in the browser before the server sees
    it, and shows iOS the email keyboard.
  - **A username may not contain `@`**, so the two namespaces cannot collide: input with `@` is
    looked up as an email, anything else as a username. Both compared case-insensitively, after
    trimming.
  - **Throttle on the account, not on the string typed**, once it resolves. An input that resolves
    to nothing is keyed on its normalised form, and costs the same hash check.
    For: keyed on the raw input, alternating the username and the email doubles an attacker's
    budget.
  - **The failure message and the timing are the same for "no such name" and "wrong secret"**: two
    lookups must not make the unknown case measurably faster.

  An app that has no email for its people still accepts the field and says so in the label only when
  it can use it; it does not invent addresses to satisfy this rule.
- **A web hold-to-reveal passphrase** follows `mobile.md` "Sign-in input continuity and momentary
  reveal" (Username label, mask on every exit). Four web traps:
  - **Mask on every exit**: `pointerup`, `pointercancel`, `lostpointercapture`, the field's `blur`,
    `visibilitychange` to hidden, `pagehide`, and the form's `submit` in the capture phase.
    For: a submit while shown sends a `type="text"` field, and a password manager saves nothing.
  - **Prevent `pointerdown`'s default** (and `mousedown`'s). Keyboard: Space/Enter `keydown` shows,
    `keyup` masks, and the button's `click` is prevented so Enter never submits.
    For: otherwise the press moves focus to the button, the field's `blur` masks it, and the eye
    flickers once and does nothing.
  - **Ship the button `hidden` and unhide it from script.** For: without JavaScript a visible eye is
    a control that does nothing.
  - **`touch-action: none` and `-webkit-touch-callout: none`** on the eye.
    For: a long press on iOS otherwise scrolls or opens the callout instead of revealing.
- **Throttle failed sign-ins on the `(username, address)` pair, persisted, never lock the
  account** (`security.md` has the rule and its three details). For: a per-account lock is the
  denial of service the throttle exists to prevent.
- **List the trusted proxies explicitly**, or the throttle keys on the tunnel's address and every
  visitor shares one bucket: the defence becomes a self-DoS. **List the proxy's peer address, never
  the LAN subnet.**
  For: a trusted peer may set `X-Forwarded-For`, so trusting `192.168.15.0/24` lets any LAN device
  that reaches the host port name its own address and walk out of the throttle.
  On homesrv, **Traefik arrives as the podman bridge gateway `10.89.0.1`**, because it reaches the app
  through a host port and is SNATed; a tunnel sidecar in the pod arrives as `127.0.0.1`. uvicorn
  trusts only `127.0.0.1` by default, so without `forwarded_allow_ips` every LAN request is
  `10.89.0.1`. Measure it from the access log (one request through Traefik) rather than assume it.
- **No self-registration.** HMC's first admin is created **once** by a bootstrap that is inert
  afterwards (a startup path that rewrites a credential it did not just create is the worst bug in
  this kit). Where the secret comes from is a per-app choice with three legitimate answers (a hash
  in the SOPS Secret, the environment, or generated and printed once); `onboarding.md` §1 has the
  table and the trade.
- **Session keys are rotatable**: rotating signs everyone out and does nothing worse.
- **Two-factor is a personal setting** (see `settings.md`) with a host-side recovery lever (see
  `admin.md`).
- **Invite links expire** and carry exactly one grant.
