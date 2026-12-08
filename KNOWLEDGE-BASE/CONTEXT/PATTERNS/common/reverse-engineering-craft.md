# Reverse-engineering craft — the legal frame, the notations and the value lens of a study

> **Owner:** agent `reverse-engineer`. **Consumers:** skill `noc-reverse-engineer` (procedure), skill `noc-contract-first` (build stage), the owner deciding what to rebuild.
> **Status:** craft canon, 2026-11-05 (agent-refinement W1-S6). Sources verified 2026-11-05 (§11). Not legal advice: where §2 says "owner / legal", a lawyer decides.

**What this is.** The craft half of studying an external app: the legal and ethical frame, how evidence is kept, the standard notations a study emits so a build contract can cite it, how APIs are inferred, and how features are judged by the job they do for the customer.

**Why it exists.** `KB § PATTERNS/common/app-reverse-engineering.md` is the *technique* doc (stages, safety classes, browser tricks, gotchas) and stays the procedure's depth. The 2026-11-05 audit found what it lacks: no legal frame (the line between mapping behaviour and copying expression), free-form outputs that a contract cannot cite precisely, and no lens for *why* customers use a feature. It also found the agent file contradicting the technique doc on where study material goes; this doc and the agent now say the same thing.

**How to use it.** The technique doc's rules win wherever both speak (safety classes, own-ids-only, the two folder homes). Use this doc at S0 (§2 legal check), while writing S1/S3 outputs (§4 notations, §5 API inference), and at S4 (§6 value lens, §7 mapping). Copy the §8 checklist for the stage you are in.

## Contents
0. Standard term ↔ house term · 1. Purpose · 2. Legal and ethical frame · 3. Evidence discipline · 4. Output notations · 5. API discovery · 6. Feature-value lens · 7. Mapping onto noc · 8. Stage checklists · 8a. Running a study · 9. Worked examples · 10. Anti-patterns · 11. Sources

## 0 · Standard term ↔ house term

| Standard term | House term |
|---|---|
| Black-box / clean-room study | read-only study from the owner's own account; our version re-authored from specs, never from their code |
| Safe vs unsafe HTTP method | safety class READ · SIDE-EFFECT-GET · WRITE · SEND (`app-reverse-engineering.md §2`) |
| Confidence level | evidence tag **C** (seen) · **I** (inferred) · **U** (unknown) |
| System context / container diagram (C4 L1–L2) | `analysis/c4-context.md` in the private study |
| Inferred API description (OpenAPI) | `analysis/openapi-inferred.yaml` with `x-safety-class` |
| Domain event timeline (EventStorming) | `specs/mechanisms.md` §events |
| Jobs-to-be-done | S4 JTBD table → seed organ → gap |
| Clean-room handoff | the build contract under `products/<slug>/projects/<module>-build/specs/` |
| Study vault | `~/Documents/repository/NoctusAI/_private-studies/<target>/` (outside every git tree) |

## 1 · Purpose — technique vs craft; when a study is worth it

A study is worth running when the owner is deciding whether and what to build, and a working app already embodies answers we would otherwise interview for (data model, states, plan gates, pricing unit). It is not worth running to copy a look, a prompt or a text. Every study ends in **our** decisions (`DECISIONS.md`), not in a replica.

## 2 · Legal and ethical frame

**S0 legal check (before S1, recorded in the private study's README).**

1. **Terms of service.** Read the target's ToS / acceptable-use terms for clauses on reverse engineering, scraping, automated access and benchmarking. Record the clause (quote + URL + date) in the private study. A clause that forbids what the stage needs ⇒ STOP and tell the owner; whether the clause binds and how far is a question for a lawyer (Wave-2 `legal-advisor`), never decided by the agent. We never bypass a technical measure (auth, CSP, rate limits, plan gates) whatever the ToS says.
2. **Software copyright — behaviour vs expression (Lei 9.609/1998).** Software is protected as a literary work (art. 2). Art. 6 III says it is **not** an infringement when a program resembles a pre-existing one "por força das características funcionais de sua aplicação", by following normative/technical rules, or because alternative forms of expression are limited. Art. 12 makes violating software copyright a crime; §1 raises the penalty for reproducing a program, in whole or in part, for commerce without authorisation.
   - **House reading:** mapping *what the app does* (routes, fields, states, rules, pricing unit) and building our own version of that functionality is the art. 6 III side. Copying *their expression* (code, bundled JS, prompts, UI copy, help texts, assets) into our product is the art. 12 side.
   - So: their prompts are captured only as `prompts/*-DRAFT.md` **study notes inside the private study**; our prompts are written from our JTBD statement and our specs, never by editing theirs. Config *values* that are product content (template lists, plan names) are recorded as facts about their product, not shipped as ours.
3. **Personal data (LGPD, Lei 13.709/2018).** A study processes personal data the moment a page shows a lead, patient, staff member or commenter (art. 5 I: "informação relacionada a pessoa natural identificada ou identificável").
   - Our processing is economic, so the private-use exclusion (art. 4 I, "fins exclusivamente particulares e não econômicos") does **not** apply.
   - Data being visible to the owner's account does not give *us* a purpose. Even public data must be processed "considerando a finalidade, a boa-fé e o interesse público" that justified making it available (art. 7 §3); the "manifestly public" consent waiver (art. 7 §4) does not reach a SaaS back-office, and new purposes need "propósitos legítimos e específicos" (art. 7 §7).
   - **Sensitive data** (art. 5 II — health, sex life, genetic/biometric, religion, politics, union, race) may be processed only in the art. 11 cases. A health-adjacent target (clinic, therapy) ⇒ **zero sample capture**: shapes and field names only.
   - **House rule:** summarise structure, never retain samples; reduce responses to shapes in the tab (`app-reverse-engineering.md §3.11`) before anything leaves it. Depth on categories, retention and the ANPD side: security-owned `KB § PATTERNS/security/lgpd.md`.
4. **Own account only, read only.** The owner's account, the owner's ids, READ-class calls (technique doc §2). A suspected tenant-isolation hole is reported as **U** and never tested.

**Anti-patterns.** "It's public in the app, so we can keep it." Pasting a vendor prompt into our product and "tweaking". Testing whether a guessed id returns someone else's row.

## 3 · Evidence discipline

- Tag every non-trivial claim **C** / **I** / **U** with its citation (screenshot `NN-<page>.jpg`, file, endpoint) — technique doc §5.
- Two concepts are the same only by definition **and** real data (memory `feedback-concepts-by-definition-not-name`).
- Give each artifact a confidence line at the top: `Confidence: C 62 · I 25 · U 13 (claims)`. A build contract cites only C claims as facts; I claims become interview questions.

### 3a · The same marks on a spec (product-manager specs, rebuilds of absorbed products)

The C/I/U scale is not only for studies of someone else's app. A product-manager spec, and the spec for rebuilding a product we absorbed, marks every claim on the same scale, written as colour circles (owner decision, 2026-12-03): 🟢 = C, 🟡 = I, 🔴 = U. One vocabulary, read the same by the tech-lead, the engineer and the owner:

| Mark | Meaning on a spec | Evidence it needs |
|---|---|---|
| 🟢 confirmed (C) | a fact about the code, the data or the owner's intent | `file:line`, a query result, or "owner said, <date>" |
| 🟡 inferred (I) | a reasonable reading nobody has confirmed | the reasoning in one clause; it becomes a question for the owner |
| 🔴 gap (U) | nobody knows yet | none: it is written as an open question, never as a value |

- **Count line at the top:** `Confidence: 🟢 14 · 🟡 5 · 🔴 3 (claims)`, recomputed when the spec changes. A spec with any 🔴 on an acceptance criterion is not ready for dispatch.
- **No evidence means a gap, not a guess.** A claim you cannot point at is written as 🔴 and sent to the owner; you never fill it with a plausible value. A plausible value reads as 🟢 to the next agent and ships.
- **Only 🟢 feeds a contract.** Same rule as a study: 🟡 claims are interview questions, 🔴 claims are owner questions.
- **Circles on a spec, letters in a study's machine fields.** On a spec claim or its `Confidence:` line the circles mean confidence; everywhere else they keep their severity meaning (`KB § PATTERNS/common/doc-symbology.md`). Study artefacts keep the letters where a parser reads them (`x-evidence: C|I|U`).

Idea absorbed from sandeco/reversa @ `0d4e01d` (MIT), re-expressed on the existing scale (`KB § PATTERNS/common/vendored-skills.md` §6a).

### 3b · Recheck the doubts, hunt the contradictions

Two passes, both helped by `noctus.dev.absorb_check` (read-only; it finds candidates, you decide):

1. **Recheck what we were not sure of** (`action=marks path=<spec or study>`), when a study or spec is finished and again before a contract cites it. Take each 🟡 / I and 🔴 / U back to the code or the captures: found → confirmed, with `file:line`; the code says otherwise → correct the claim; cannot be known from there → an owner question. Then recount the `Confidence:` line. The tool also reports cited evidence that no longer exists and confirmations with no evidence.
2. **Hunt contradictions** (`action=contradictions path=<product folder>`), when we absorb a product (`noc-absorb-product` gate 3). Documents go stale; code runs. The tool looks up every path, file, variable, script and route the documents name. You then read what it cannot check, the behaviour claims ("hidden", "only admins", "sends an e-mail"), against the code. The code wins; when the document looks like the intent, ask the owner, because then the code may be the bug.

`unmeasured` means there was nothing to check, not that all is well. First real catch (2026-12-04): a README named the wrong migration and called a live page hidden. Idea absorbed from sandeco/reversa @ `0d4e01d` (MIT).

## 4 · Output notations

Free prose stays for the narrative. Everything a contract will cite uses a standard notation, written in Markdown/Mermaid/YAML inside the private study.

| Output (stage) | Notation | Conventions |
|---|---|---|
| System + hosts (S1) | **C4 model** levels 1–2: system context, containers (C4's four levels are system, container, component, code; the model is notation-independent) | boxes = their system, embedded legacy apps (e.g. a Bubble.io iframe app), third-party services; arrows labelled with protocol and direction |
| Domain model (S1/S3) | **ERD** (Mermaid `erDiagram`) | entity names as *they* name them + our gloss; cardinalities only when C; PK/FK inferred from payload shapes marked I |
| Endpoints (S1/S2) | **OpenAPI 3.x** (`openapi-inferred.yaml`; spec latest 3.2.1) | one path per observed route; params learned from 400 bodies; enums harvested from responses; **`x-safety-class: READ\|SIDE-EFFECT-GET\|WRITE\|SEND`** and **`x-evidence: C\|I\|U`** on every operation (OpenAPI extension fields must begin with `x-`); no real values in examples |
| State machines (S3) | **state diagram** (Mermaid `stateDiagram-v2`) | states from enum values (C), transitions from UI actions/service calls (C/I), guards from FAQ text or validators |
| Mechanisms (S3) | **EventStorming** timeline (domain events, commands, policies, read models, external systems) | past-tense events (`QuestionnaireAnswered`), command → event → policy ("whenever X then Y"), hot spots for U |
| Synthesis (S4) | JTBD table + teardown scorecard (§6) + mapping table (§7) | — |

## 5 · API discovery and inference

1. **Bundle route mining first** (technique §3.1–3.4): service classes, zod schemas, enum objects and MSW mocks give shapes without calling anything.
2. **XHR capture** of READ calls only, on the owner's ids (S2 allowlist).
3. **Schema inference from N samples:** a field is `required` only if present in every sample; type from all samples (null-union when seen null); enums only from observed values (mark the list I — more may exist).
4. **Parameter learning:** one retry per 400, adding the parameter the validator named (technique §3.10).
5. **HAR rule.** A HAR export carries cookies, auth headers and full bodies; even the abandoned W3C HAR draft warns it "may contain privacy & security sensitive data". If the owner exports a HAR: it lands only in the private study's `captures/`; before any reading pass, strip `Cookie`, `Set-Cookie`, `Authorization`, CSRF/XSRF headers, `eyJ…` tokens and query-string secrets, and reduce bodies to shapes; delete the raw HAR after the redacted copy is verified. A HAR never reaches a git tree (keeper `check_no_vendor_study_in_git` covers the capture paths).

## 6 · Feature-value lens (S4)

**Jobs to be done (Christensen, Hall, Dillon, Duncan, HBR 2016).** Customers "hire" a product to make progress in a circumstance; a feature matters only through the job it serves. S4 writes one row per job, not per screen:

| Job statement ("When I…, I want to…, so I can…") | Their feature(s) (C) | Evidence of use (C/I) | Our seed organ / product | Gap |
|---|---|---|---|---|

**Teardown scorecard.** Pricing unit (seat, conversation, credit) · plan gates and what they lock · onboarding path · time-to-first-value · integrations · observed defects **as rebuild opportunities** (technique §3.15) · what we must *not* copy (expression, dark patterns).

**Rule.** The owner chooses jobs, then we choose screens. Options are presented as options (memory `feedback-interview-never-assume-specs`).

## 7 · Mapping onto noc

Each job row lands on: an existing seed organ (consume it; `KB § PATTERNS/architect/seed-organ-canonical-set.md`), an existing product, or a gap (a new organ or seam — architect decision). The mapping table is ours and goes to the repo (`DECISIONS.md` / the build contract), citing the private study by pointer `[private study: <name>]`, never by quote. Build only on "go all the way" via skill `noc-contract-first`.

## 8 · Stage checklists

```
S0 legal      - [ ] ToS clause recorded (quote+URL+date) - [ ] health/sensitive domain? ⇒ zero samples
              - [ ] private study folder created outside git - [ ] owner logged in (never type credentials)
S1 map        - [ ] C4 L1–L2 - [ ] routes from bundle, not menu - [ ] openapi-inferred.yaml with x-safety-class + x-evidence
              - [ ] ERD draft (C/I marked) - [ ] "never call" list
S2 data       - [ ] READ only, own ids only - [ ] shapes not samples - [ ] HAR (if any) redacted + raw deleted
S3 mechanisms - [ ] state diagrams - [ ] EventStorming timeline - [ ] their prompts as *-DRAFT.md (private only)
S4 synthesis  - [ ] JTBD table - [ ] teardown scorecard - [ ] mapping onto organs - [ ] DECISIONS.md (ours, in git)
Every stage   - [ ] HANDOFF.md "Resume here" current - [ ] findings register numbered (KEEP too)
              - [ ] confidence line - [ ] open questions for the owner - [ ] what the procedure got wrong (noc-learn-refine)
```

## 8a · Running a study — process lessons

What made studies resumable, citable and safe, and what went wrong when it was missing.

**Files every study keeps (private study folder, never git).**

| File | Holds | Rule |
|---|---|---|
| `HANDOFF.md` | goal, stage reached, what is where, and a **"Resume here"** block: state in one line, the open owner questions verbatim with the date asked, the next steps | written at every pause; a fresh session must be able to continue from it alone. A paused study without one had to be reconstructed |
| `CHECKPOINT-S<n>.md` | one page for the owner at each stage gate: page map, architecture, mechanisms, never-call list, numbered questions | the owner reads one page, not the folder |
| `FINDINGS.md` | the **findings register**: `# · Kind · Area · Finding · Evidence · Implication for ours`; kinds BUG · GAP · REFINE · IDEA · KEEP · INSIGHT; evidence C/I | one numbered register is the single source; everything else cites `#n` |
| `GAP-MATRIX.md` | capability rows mapped onto our product, with decision and cut-over priority | format in `KB § PATTERNS/product/product-management-canon.md` §12 |
| hardening backlog | every BUG/GAP/REFINE turned into a "fixed by construction" item | **generated by a script from the register**, header says so; never edited by hand. Hand-kept copies drifted |

**Capture discipline.**
- **Record KEEP as carefully as BUG.** A study that lists only defects tells the rebuild what to avoid but not what users rely on; the good behaviours are half the value.
- **Correct in place, dated.** When later evidence refutes an earlier claim, mark the old line refuted with the date and the evidence; do not delete it. The refutation is itself a finding (a "two-pass" hypothesis refuted by six captures saved a wrong build).
- **Same label, different mechanism.** Name each mechanism by input → output before naming it by its UI label; one study found three features sharing one verb.
- **Batch long captures in the foreground** and persist after every batch: a backgrounded capture loop was killed silently after about two minutes; batches of five pages held. Scripted scrolling may not trigger lazy loading where real key presses do; check counts grow.
- **Resumable collection state.** A long collection keeps its progress in a keyed store that a rerun skips over, so a pause or a dropped extension costs nothing.
- **Known-but-unprobed is a list, not a test.** Endpoints, admin routes and tables seen only in a bundle go on the never-call list; they are never probed, including "just to see if it is open".

**Keeping vendor material out of git — the full surface.** Not only files: branch names, commit messages, branch-pointer briefs, release requests and KB text are all public. Before anything from a study lands, generalise it into a pattern stated in our words with no product name, page name, copy, prompt, price or data of the target, then grep the staged diff for the study folder names. A design study yields **patterns** (a display + body type pair, eyebrow labels, motion that honours reduced-motion), never the target's palette, fonts or identity.

**Owner gates.** Each stage ends at a checkpoint and waits for the go. Downloads of third-party media need a yes per batch. For a knowledge study (a content library, a creator's catalogue) the deliverable is an inventory with a recommendation per item; nothing is built, applied or discarded until the owner triages it (`product-management-canon.md` §13).

## 9 · Worked examples

### A · CoreStudio → social-wiring

- **S1 endpoints** become `_private-studies/core-studio/analysis/openapi-inferred.yaml`. `headlines/reprocess/{id}` is tagged `x-safety-class: SIDE-EFFECT-GET` (a GET that re-runs a job — the technique doc §2 example) and goes on the "never call" list.
- **What lands in git:** only our derived specs under `products/social-wiring/projects/core-studio-build/` (e.g. `specs/geracao-contract.md`, `specs/pesquisa-contract.md`, `DECISIONS.md`), citing the private study by pointer.
- **Prompts:** their headline prompts stay `prompts/*-DRAFT.md` in the private study. Our generation prompt is authored from the job statement — "When I publish a post, I want headline variants that match my brand voice, so I can test hooks without writing each one" — and our own specs, not by editing their text (Lei 9.609 art. 6 III vs art. 12, §2).
- **Lesson carried:** guessed ids returned other customers' rows (technique doc "Why"); under §2 item 4 that is now a **U** finding reported to the owner, never a test.

### B · geizelima-clinica (single-file app, clinic)

- **S0:** a clinic ⇒ health-adjacent ⇒ patient names, answers and records are sensitive personal data (LGPD art. 5 II) ⇒ **zero sample capture**. The ERD records entity and field *shapes* only.
- **S1/S3:** the single-file branch (technique §3.12) and the content-as-code catalog (§3.14) produce an interaction-primitive taxonomy, expressed as an EventStorming timeline: `QuestionnaireStarted` → `QuestionnaireAnswered` → `ScoreComputed` → `ReportLinkSent`, with the policy "whenever a score is computed, send the report link".
- **S4:** JTBD rows map to the questionnaire / agents seed organs; the defects already observed (answers keyed by display text, no versioning, results travelling only in links) go into the teardown scorecard as rebuild opportunities, not as features to copy.

## 10 · Anti-patterns

- **Committing redacted vendor captures** "because they are redacted" — vendor material never reaches git, redacted or not (owner decision 2026-10-19; keeper `check_no_vendor_study_in_git`).
- **Copying prompts or copy verbatim into our product.**
- **Testing tenant isolation** with a guessed id.
- **Menu-only route discovery** (misses gated routes).
- **Free-prose endpoint lists** that a contract cannot cite; OpenAPI without `x-safety-class`.
- **Screen-first synthesis** (cloning screens instead of serving jobs).
- **Keeping sample records "for realism"**, worst of all in a health domain.

## 11 · Sources

| Title | URL | Supports | Accessed |
|---|---|---|---|
| Lei 9.609/1998 (Lei do Software), Planalto | https://www.planalto.gov.br/ccivil_03/leis/l9609.htm | §2 art. 2, art. 6 I–IV (III functional similarity), art. 12 caput + §1 | 2026-11-05 |
| Lei 13.709/2018 (LGPD), Planalto | https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm | §2 arts. 4 I, 5 I–II, 7 §§3, 4, 7, 11 | 2026-11-05 |
| C4 model | https://c4model.com/ | §4 four levels; notation-independent | 2026-11-05 |
| OpenAPI Specification (latest, v3.2.1) | https://spec.openapis.org/oas/latest.html | §4 specification extensions must begin with `x-` | 2026-11-05 |
| EventStorming | https://www.eventstorming.com/ | §4 workshop format for exploring complex business domains (Brandolini, author of the book) | 2026-11-05 |
| W3C HAR draft (abandoned, "DO NOT USE") | https://webperfwg.org/specs/HAR/Overview.html | §5 HAR "may contain privacy & security sensitive data" | 2026-11-05 |
| Christensen, Hall, Dillon, Duncan — Know Your Customers' "Jobs to Be Done" (HBR, 2016-09) | https://hbr.org/2016/09/know-your-customers-jobs-to-be-done | §6 JTBD (authors + premise confirmed; article body paywalled — the "hire a product" framing is the article's well-known thesis, re-read before quoting) | 2026-11-05 |

Open (not verified, do not cite as law yet): whether circumvention of technical protection measures is separately sanctioned in Brazilian copyright law (Lei 9.610/1998) — the house rule "no bypass" stands on its own.
