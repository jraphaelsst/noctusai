# The course professor: research dossier (front page)

**Date:** 2026-12-05 · **Status:** research input for the Phase 2 owner interview. This page proposes and does not decide.
Every design choice about the professor belongs to the owner.

## What this is

NoctusAI's digital school is building one **professor** agent with three jobs:

- **[tutor]** teaches the owner (an adult Brazilian beginner in system design) the course 1:1, lesson by lesson, in chat.
- **[narrator]** is the teaching voice of the lessons: short narrated videos plus interactive screens, and later an
  **[avatar]** that chats and teaches alongside the animations.
- **[reviewer]** reviews lesson scripts (roteiros) for didactic quality against a research-backed rubric.

This page sums up six research sections. It adds no new sources. Every factual statement points to a claim in a
section, and the URLs live in the sections.

| File | Area | Claims |
|---|---|---|
| `01-teaching-methods-and-tutoring.md` | guidance, worked examples, tutoring effect sizes, feedback, hints, LLM tutors | 36 |
| `02-learning-science.md` | retrieval, spacing, self-explanation, interleaving, multimedia principles, metacognition | 26 |
| `03-learning-flows-and-curves.md` | expertise reversal, fading, 4C/ID, learning curves, video length, andragogy | 25 |
| `04-memory-brain-motivation.md` | working memory, sleep, attention, stress, curiosity, motivation (SDT) | 29 |
| `05-struggle-mindset-neuromyths.md` | productive failure, confusion, errors, praise, mindset, politeness, neuromyths | 31 |
| `06-avatars-and-pedagogical-agents.md` | pedagogical agents, on-screen instructor, voice/TTS, AI avatars, EU AI Act | 27 |

### Method

- **Six researchers** worked in parallel from one shared brief. All pages were read on 2026-12-05.
- **Source tiers:** T1 = peer-reviewed papers, meta-analyses, official legal text; T2 = institutions (EEF, IES, OECD,
  UNESCO, APA); T3 = recognised specialists and company technical reports; T4 = blogs, press and law firms. T4 counts
  as a signal only, never as the basis of a claim.
- **Claim status:** `verified` = at least 2 independent sources, at least 1 of them primary · `contested` = sources
  disagree · `unverified` = one source only, or the source could not be opened. A few rows carry their own label:
  "myth" (04 #9), "theory" (04 #21), "not tested" (06 #21).
- **Replication** is recorded per claim: replicated / mixed / failed to replicate / not tested.
- **What could not be opened.** Many publisher pages refused automated fetches (403, login redirect, cookie wall or bot
  check). The register has **37 "unreachable" rows**. Researchers then fell back to Europe PMC, OpenAlex, Crossref,
  ERIC or arXiv abstracts, or to author copies, and confidence was lowered. Notable gaps:
  - **Primary or full texts not opened:** Chase & Simon 1973, Chi et al. 1981, Heathcote et al. 2000 (03 #5, #24, #25);
    Mueller & Dweck 1998 (05 #10); D'Mello et al. 2014 "Confusion can be beneficial" (05 #5); Pietschnig et al. 2010
    on the Mozart effect (05 #27); Sweller 2010, Kalyuga 2011 and Sweller et al. 2019 on germane load (02 #24); the
    De Simone 2025 World Bank paper (01 #32); the UNESCO guidance PDF (06 #26).
  - **Numbers read from summaries or abstracts only:** Barbieri 2023 (01 #5), Bisra 2018 (01 #19, 02 #9), Castro-Alonso
    2021 (06 #4).
- **Most evidence is about rather different learners.** It comes from K-12 pupils or undergraduates, from short lab
  lessons, and from human tutors or scripted agents. **None of it is about system design**, and very little is about
  an LLM tutor that chats. Each section flags this per claim.

### How to read this page and the sections

- `02 #14` means claim 14 in the claims table of section 02. Each section has six parts: summary · claims table ·
  contested points · proposals · owner questions · register rows (JSON).
- Here, **"evidence says"** (§1–§5, §8) is kept apart from **"our proposal"** (§6). Proposals are ours, not the sources'.
- **Strength words** used in §1–§2:
  - **strong:** meta-analytic and replicated
  - **moderate:** a meta-analysis or several studies, with caveats
  - **weak:** a single study, own-lab only, or abstract only
  - **contested:** sources disagree
- The consolidated source register (228 rows) is a separate JSON file: `register-rows.json` in the research scratchpad.
  It is not in this folder.

---

## 1 · The short answer

These are the evidence-backed principles that matter most for this professor.

1. **Guide the beginner, then fade.** Unguided discovery loses to explicit instruction (d = −0.38). Worked examples
   help (g = 0.48). Support that helps novices stops helping, or hurts, as knowledge grows (d = +0.51 vs −0.43).
   *Strong.* → 01 #1, #2, #5, #6 · 02 #23 · 03 #11
2. **Make the learner retrieve and explain, and always give feedback that explains.** Testing beats restudy
   (g ≈ 0.50, lab and classroom). Self-explanation prompts give g = 0.55. Without feedback, retrieval helps only when
   the learner mostly succeeds. *Strong* (the feedback moderator is *moderate*). → 02 #1–#3, #9 · 01 #19
3. **Feedback must be about the task and carry information.** Overall d = 0.48. High-information feedback gives
   d = 0.99. More than a third of feedback interventions made performance *worse*. Feedback aimed at the person is the
   weakest kind. *Strong on direction.* → 01 #21, #23, #24
4. **Give hints, not answers, and keep reference solutions in the tutor's context.** An unrestricted GPT-4 lowered
   the later exam by 17%. A guarded tutor removed the harm **but produced no gain**. Nobody knows the right moment to
   give a hint. *Moderate* (one large high-school RCT). → 01 #26, #28, #31
5. **Do not trust the feeling of learning.** Learners rate effortful methods as worse while learning more from them,
   and they over-estimated what they learned with an AI tutor. Check with unassisted questions. *Strong.*
   → 02 #20 · 05 #18, #19 · 01 #28
6. **Let the animation own the screen. A face is for affect, not for learning.** Agents gave g ≈ 0.20, a visible
   instructor gave no transfer gain, and learners spent 30–41% of their gaze on the face. Gesture, gaze and pointing at
   the content do help (g ≈ 0.28–0.39; d = .54). *Moderate.* → 06 #4, #5, #9, #12, #14
7. **Modern TTS and AI-avatar video teach about as well as human ones.** Engagement results are mixed, and today's
   neural voices are untested. *Moderate.* → 06 #8, #16, #17
8. **Keep promised effects realistic.** Tutoring gives about 0.3–0.8 SD, not "2 sigma". One widely cited ChatGPT
   meta-analysis (g = 0.867) was retracted. *Strong.* → 01 #11, #12, #14, #36

---

## 2 · Principles table

Deduplicated across the six sections. "Job" = which part of the professor the principle serves.

| # | Principle | Strength | Effect size (vs what) | Key caveat | Refs | Job |
|---|---|---|---|---|---|---|
| P1 | Novices need strong guidance. Unguided discovery fails them, and guided ("enhanced") discovery works. | strong | unassisted discovery vs explicit d = −0.38; enhanced discovery vs other d = +0.30 | Mixed ages. KSC 2006 is an argument review. The live debate is about *how* to guide, not *whether*. | 01 #1–#3 · 05 #3 | tutor · narrator · reviewer |
| P2 | Worked examples before independent problems. | strong | g = 0.48 vs problem solving alone | Mathematics, mixed ages, I² ≈ 94%. Numbers read from a university summary page. | 01 #5 | tutor · narrator · reviewer |
| P3 | Expertise reversal: fade support as knowledge grows. | strong | low prior knowledge d = 0.505 for high assistance; high prior knowledge d = −0.428 | Asymmetric. Weaker for younger students and for humanities. Prior knowledge did *not* moderate multimedia principles in Noetel 2022. | 01 #6 · 02 #23 · 03 #11 | tutor · reviewer |
| P4 | Fading: full example → completion problem → independent problem, paced by prior knowledge. Scaffolds are contingent and fade. | moderate | computer scaffolding ḡ = 0.46 (largest for adults); 4C/ID d = 0.79 | Belland found fading vs no fading made **no difference**. Fading pace rests on one dissertation. The 4C/ID meta has 12 heterogeneous studies. | 01 #7–#9 · 03 #12, #14, #15 | tutor · narrator · reviewer |
| P5 | Problem first, then instruction (productive failure). | contested | g = 0.36 [0.20, 0.51] vs instruction-first; author's bias-corrected estimate g = 0.87 | One meta-analysis, by the method's originator. Reverses for grades 2–5 and for domain-general skills. Not tested with adults learning system design or with AI tutors. | 01 #3, #4 · 05 #1–#3 | tutor · reviewer |
| P6 | Retrieval practice beats restudy, and recall beats recognition. | strong | g = 0.50 lab; g = 0.499 classroom; ≥ 1-day retention g = 0.69; free recall 0.81 vs recognition 0.36 | Mostly undergraduates; the classroom meta mixes K-12 and higher education. Publication bias was indicated. | 02 #1, #2 | tutor · narrator · reviewer |
| P7 | Retrieval works without feedback only when the learner mostly succeeds. With feedback it works at any success rate. | moderate | no feedback: ≤ 50% success g = 0.03, > 75% success g = 0.56; with feedback g = 0.73 | A moderator in one meta-analysis. Rosenshine's "80% success" is a correlational K-12 observation. | 02 #3, #19 · 01 #10 | tutor · reviewer |
| P8 | Spacing. The best gap grows with how long the material must be remembered. | strong | 839 assessments, 317 experiments | Verbal recall, mostly adults in the lab. | 02 #5, #22 | tutor |
| P9 | Self-explanation and generative activities: "why/how" prompts, self-testing, teaching back. | strong | self-explanation g = 0.55 (vs instructor explanation 0.35); "teaching" d = 0.77 (own lab) | Time on task was often uncontrolled. Multiple-choice "explain" prompts were not significant. Self-explanation prompts *added to worked examples* went with lower effects (01 #5). | 01 #18, #19 · 02 #9, #10 | tutor · reviewer |
| P10 | Interleave only to tell similar types apart. | moderate | g = 0.42 overall; word lists g = −0.39; expository text n.s. | Harmful for vocabulary-like material. One field study (physics). | 02 #7, #8 | tutor · reviewer |
| P11 | Teach for transfer explicitly: vary the scenario, ask application questions. | moderate | testing → transfer d = 0.40, which shrinks toward zero after bias correction unless moderators are present | Far-transfer data come from children (Sala & Gobet). | 02 #4, #26 | tutor · reviewer |
| P12 | Feedback that is task-level and elaborated (what is right, what is missing, why). | strong (direction) | overall d = 0.48; high-information 0.99; elaborated 0.49 vs correct-answer-only 0.32 vs right/wrong 0.05; > 1/3 of interventions hurt | I² = 86.5%, mostly school students. Kluger & DeNisi was mostly adults in the workplace. | 01 #21–#24 | tutor · narrator · reviewer |
| P13 | Praise the process, not the person. | weak | — | The iconic intelligence-praise result failed a close replication with children. One adult study (n = 111) supports process praise. Effects in children vary by gender and age. | 05 #10–#12 · 01 #21 | tutor · narrator · reviewer |
| P14 | Informational feedback and support for autonomy and competence raise motivation. | moderate | verbal rewards d = 0.33; choice strongest for small, instructionally irrelevant choices | Correlational meta-analyses from one group. Choice effects are weaker in adults. Whether tangible rewards undermine motivation is contested. Mastery experience is the main source of self-efficacy (school data). | 04 #21–#25 · 05 #7 | tutor |
| P15 | When to give a hint is an unsolved problem. Learners seek help badly and click through to the bottom-out hint. | moderate (that the problem exists) | no validated threshold; about 10% "gaming" in one sample | Mostly K-12 data. Training learners to seek help changed their behaviour, not their learning. | 01 #26, #27 | tutor · reviewer |
| P16 | An unrestricted LLM becomes a crutch. A guarded tutor removes the harm but showed no gain. | moderate | GPT Base: exam −17%; GPT Tutor: −0.004 on a 0–1 scale (no gain) | One field RCT, high school, Turkey. The crutch pattern is consistent with two weaker studies. | 01 #28–#30 | tutor |
| P17 | A purpose-built AI tutor, with step-by-step solutions in its prompt, beat an active-learning class on an immediate test. | weak | 0.73–1.3 SD (quantile); 0.63 (linear, ceiling-limited) | One study, two lessons, Harvard adults, **no retention test**. The human-supervised LearnLM study found no gain on a broad standardised test. | 01 #31, #35 | tutor |
| P18 | Realistic effects: tutoring ≈ 0.3–0.8 SD; step-based tutoring systems ≈ human tutors; narrow tests inflate effects. | strong | human tutoring d = 0.79 (VanLehn), 0.37 SD pooled preK-12; ITS d = 0.76, median 0.66; ITS vs human g = −0.11 n.s. | Mostly K-12 STEM. Narrow vs broad tests: 0.84 vs 0.27. | 01 #11, #12, #14–#16 | reviewer |
| P19 | Learners misjudge their own learning, so self-reports mislead. | strong | — | Replicated in the lab and in classrooms, including adults. Bastani's students over-estimated what they learned. | 02 #20 · 05 #18, #19 · 01 #28 | tutor · narrator · reviewer |
| P20 | Tutorial dialogue beats reading only when the content is a step above the learner. | moderate | — | One paper, 7 experiments, university physics. Tutors who only prompted taught as well as tutors who explained (one small study). | 01 #17, #20 | tutor |
| P21 | Multimedia layout: words next to and in sync with the visuals; signalling; instructor-chosen segments; cut seductive details. Matters most for complex, system-paced (video) material. | strong (contiguity) · moderate (the rest) | contiguity g = 0.74; signalling 0.43; segmenting 0.34 (instructor-chosen 0.41 vs learner-chosen 0.20); coherence 0.33; decorative animation −0.05; complex 0.70 vs simple 0.20; system-paced 0.41 vs learner-paced 0.27 | Mayer's own-lab medians are much larger than the independent estimates (e.g. modality 1.00 vs 0.38). The meta-meta included weak reviews. | 02 #11–#13, #16, #17 | narrator · reviewer |
| P22 | Pre-train key terms. Print technical terms when they are first spoken. | weak | pre-training d = 0.78 (own lab only); modality g = 0.20 after bias correction | Pre-training was not independently meta-analysed. | 02 #15, #17 | narrator · reviewer |
| P23 | On-screen text added to narration (captions). | contested | text added to narration g = +0.29 (k = 34) vs Mayer own-lab d = 0.10 against | The boundary conditions (technical terms, second language, learner control, short text) favour closed captions. | 02 #14 · 06 #3 | narrator |
| P24 | Conversational, second-person style. Politeness specifically is mixed. | moderate (style) · contested (politeness) | personalisation independent g = 0.33; own lab 1.00 / 1.3 | Politeness failed overall in a classroom replication. In adults it raised self-efficacy but not quiz scores. | 02 #11, #12 · 06 #7 · 05 #8, #9 | narrator · tutor · reviewer |
| P25 | A visible face or agent gives a small or no learning gain, costs attention, and raises affect. | moderate (direction) · contested (load) | agents g = 0.20; face 30–41% of gaze; small retention gain, no transfer gain; self-efficacy and interest up | Larger for K-12 than post-secondary. Short lab videos. One meta found *higher* cognitive load and another *lower*. | 06 #1–#4, #9–#13, #19, #20 | narrator · avatar |
| P26 | If the agent is visible, it should gesture, gaze or draw at the content. | moderate | gesture: near transfer g = 0.39, retention 0.28; eye contact d = .54; live drawing d = .54 | One study per contrast for eye contact and drawing. Cartoon agents slightly *raised* load (g = −0.18). | 06 #5, #6, #14 | narrator · avatar |
| P27 | Modern TTS ≈ human voice on learning, but voice quality moves trust. AI-avatar video ≈ human video on learning, with mixed engagement. | moderate | 3 TTS studies, learning equal; 4 avatar studies, learning equal | Voices of about 2017–2019; current neural voices untested. Short, declarative content. Engagement went down in some studies and up in one. | 06 #8, #16–#18 · 02 #18 | narrator · avatar |
| P28 | Curiosity: asking for a prediction raises curiosity, and curiosity improves memory for the answer. | strong (answer memory) · contested (spill-over) | 70.6% vs 54.1% at ~20 min; 45.9% vs 28.1% at 1 day | Trivia paradigm. Spill-over to unrelated material is fragile and reversed for short facts. The predict-first effect comes from one study. | 04 #18–#20 | tutor · narrator |
| P29 | Struggle must be resolved. Errors used as learning material help transfer. | weak (confusion) · moderate (errors) | error-management training d = 0.44; transfer to structurally different tasks d = 0.80 | Confusion evidence comes from one lab. Error-management training was skill training, not conceptual design. | 05 #4–#6 | tutor · reviewer |
| P30 | Acute stress before recall hurts retrieval. | moderate | — | Lab, young adults. Test-anxiety links are correlational. Pre-exam expressive writing failed to replicate. | 04 #14–#17 | tutor |
| P31 | Working memory is limited for new elements, counted in chunks relative to prior knowledge. | weak (labelled unverified) | about 4 chunks (3–5) with rehearsal blocked | This is not a "4 bullets per screen" rule. The germane-load construct has been redefined. | 04 #1–#3 · 02 #24 | narrator · reviewer |
| P32 | Persistence: one-off nudges shrink at scale. Self-paced mastery can lower completion. | strong (nudges) · contested (mastery) | nudges about 10× smaller at scale; SRL training g = 0.38 (university) | Mastery learning shows no effect on standardised tests in group-based K-12 use. | 03 #23 · 02 #21 · 01 #13 | tutor |
| P33 | The "≤ 6 min" video length is an engagement proxy, not a learning threshold. | weak | median watch time ≤ ~6 min; 5–8 min peak in self-reported confidence | 2012 edX math/science logs, retrospective. The 2022 study is small and self-report. | 03 #1–#4 | narrator · reviewer |

---

## 3 · Where the sections disagree or overlap

**Settled by the sources themselves**

- **Voice.** 02 #18 left modern TTS "unverified". 06 #8 opened three independent primary studies in which modern TTS
  matched a recorded human voice on learning. → Settled for learning, at the 2017–2019 TTS level. Trust and social
  ratings still favour good voices (06 #8). Current neural voices are untested (06 §3).
- **Expertise reversal status.** 03 #11 labels it unverified because it opened only one source. 02 #23 opened the 2003
  review plus a 2025 meta-analysis (60 studies). → Verified, as in P3.
- **Image vs embodiment.** A static image gives about d = 0.19–0.2 (02 #11, 06 #7) and the image itself had no effect
  (06 #2). Gesture and embodiment help (06 #5, #6; 02 #11, d = 0.58 own-lab). → Consistent: *what the agent does*
  matters, not whether it is visible.
- **Self-reports.** 01 #28, 02 #20, 05 #18–#19 and 06 #12 (learners prefer the face) all converge: preference and
  feeling are not learning.
- **Attention-span claims vs video length.** 04 #9–#10 (myths) and 03 #1–#2 (an engagement proxy) agree that no
  source supports a time threshold for *learning*.

**Open contradictions (the sources do not settle them)**

1. **Guidance first vs attempt first.** 01 #1 / 05 #3 vs 01 #4 / 05 #1. Both sides agree that *unguided* discovery
   fails novices, and productive failure does end with instruction (05 §3). Whether a short attempt *before*
   instruction helps an adult beginner is open. The pro side rests on one meta-analysis by the method's originator.
   Section 01 labels it contested and section 05 labels it unverified.
2. **Self-explanation prompts with worked examples.** Strong on their own (01 #19, 02 #9), but associated with
   *lower* effects when added to worked examples (01 #5, a moderator from one source). Unresolved.
3. **Does fading matter?** 01 #7 and 03 #12 recommend fading, paced by prior knowledge. Belland's meta-analysis found
   fading vs no fading made no difference to the scaffolding effect (01 #9). Unresolved.
4. **Text alongside speech.** Redundancy is contested (02 #14). Schroeder found agents using on-screen text did
   *better* than narrating agents (06 #3). This tensions with the modality principle (02 #15, bias-corrected
   g = 0.20). Unresolved. The boundary conditions are the only guide.
5. **Instructor presence and cognitive load.** Beege 2023 found lower load, Alemdag 2022 higher, Li 2025 slightly
   lower for agents (06 #9, #10, #20). All of it is self-reported load. Gu 2024 (one fMRI study) found a post-test
   gain where the meta-analyses found none for transfer (06 #15).
6. **AI-avatar engagement.** Lower in Arkün-Kocadere 2024 and slightly lower in Netland 2025, higher in Zhang 2025
   (06 #16, #17).
7. **Realism.** 2D agents beat 3D (06 #4), humanoid agents beat cartoon ones on load (06 #5), and the uncanny-valley
   result concerns affect, not learning (06 #22). Section 06 concludes there is no clean rule.
8. **Conversational style vs politeness.** Personalisation shows d = 1.0–1.3 in Mayer's own lab and g = 0.33
   independently (02 #11–#12, 06 #7). The politeness effect failed in a classroom replication (05 #9). These are
   different constructs; no source compares them directly.
9. **Prior knowledge as moderator.** Expertise reversal is robust (02 #23), yet Noetel 2022 found prior knowledge did
   not significantly moderate multimedia principles (02 #23 note, p = 0.14).
10. **Growth mindset.** Two 2023 meta-analyses disagree on whether a subgroup effect exists (05 #15–#17). They agree
    the *average* effect is small.
11. **Tangible rewards.** Deci 1999 says they undermine intrinsic motivation; Cameron 2001 says only under narrow
    conditions (04 #25).
12. **Does knowledge protect against neuromyths?** Dekker 2012 says more brain knowledge goes with more myths;
    Macdonald 2017 says training reduces myths (05 #22, #23).
13. **Where agent effects are larger.** Agent effects were larger for K-12 than post-secondary learners (06 #3), and
    computer scaffolding was largest for adults (01 #9). These are different interventions, so this is not a direct
    contradiction, but neither source settles which applies to an adult learning with an AI tutor.

**Overlaps worth noting** (same finding, several sections): guidance and expertise reversal (01, 02, 03, 05); success
rate (01 #10 Rosenshine 80% and 02 #3 Rowland >75%: both point to high success, and neither is an experimentally
established optimum); learning styles (02 #25, 05 #21, 04 #29); Sinha & Kapur (01 #4, 05 #1); Deslauriers 2019
(02 #20, 05 #18).

---

## 4 · Myths and weak claims to keep OUT of the professor and the lessons

| Myth / weak claim | What the evidence says | Ref |
|---|---|---|
| "Tutoring (or AI) gives 2 sigma" | Bloom's 2 SD came from two bundled, short, narrow-test dissertations and was never replicated. Realistic: 0.3–0.8 SD. | 01 #11, #12, #14 |
| "ChatGPT boosts learning, g = 0.867" | That meta-analysis was **retracted** (2026-04-22). The remaining ChatGPT studies are methodologically weak. | 01 #36 |
| "Feedback d = 0.70–0.79" | Revised to d = 0.48 with huge heterogeneity, and more than 1/3 of feedback interventions hurt. | 01 #21–#23 |
| "Formative assessment has an effect of 0.4–0.7" | The best available estimate is about 0.20, from a small and contested evidence base. | 01 #25 |
| "Socratic questioning is a proven method" | Little direct evidence as a named method. It is a reasonable design, not a proven one. | 01 §3, #17, #20 |
| "An 80% success rate is optimal" | A correlational K-12 observation, not tested experimentally. | 01 #10 |
| Learning styles / "for visual learners…" | The matching (meshing) hypothesis has virtually no support. Dual coding / multimedia is a different claim. | 02 #25 · 05 #21 |
| Left-brained vs right-brained people | No individual hemispheric dominance (n = 1,011). | 05 #25 |
| "We use only 10% of our brain" | Classified as a myth by T1 sources. The direct refutation was not opened. | 05 #26 |
| Brain Gym | No credible theory or peer-reviewed support. | 05 #29 |
| Learning pyramid / Dale's-cone percentages ("90% of what we teach") | Untraceable numbers; Dale's cone never had percentages. | 05 #28 |
| Mozart effect | Classified as a myth. The cognitive primary meta-analysis was **unreachable**, so the debunk itself is unverified here. | 05 #27 |
| "Myth of three" (learning is fixed after early childhood) | Little neurodevelopmental support (one source). | 05 #30 |
| "Digital natives" are information-skilled; people multitask | No evidence for the first. People task-switch (one source). | 05 #31 · 04 #11 |
| "Attention span is 8 seconds / shorter than a goldfish's" | No primary data; traces to a marketing report. | 04 #9 |
| "Attention collapses after 10–15 minutes" | Not supported by primary data. Variation between teachers matters more. | 04 #10 |
| "Multitasking costs 40% of productive time" | Could not be traced. Lab switch costs are real but measured in milliseconds. | 04 #11 |
| "Heavy media multitaskers are more distractible" | Largely failed to replicate. | 04 #12 |
| "4 chunks = max 4 bullets / 4 ideas per lesson" | Cowan's 4 applies to novel, unrelated items with grouping blocked. | 04 #1, #2 |
| "Recall a memory, then overwrite the misconception" (reconsolidation) | The flagship human study failed four direct replications. | 04 #4 |
| "Write about your worries before the test" | Failed in larger replications. | 04 #17 |
| "Exercise / sleep make you learn better" (unhedged) | Exercise effect in healthy adults d = 0.05 after bias correction. Sleep is real but moderate (g = 0.28 after correction), and mechanism stories are hypotheses. | 04 #5–#8, #27, #28 |
| "You forget 70% in 24 hours" / a fixed forgetting-curve percentage | The curve's shape replicated with n = 1; specific percentages are not laws. | 02 #6 |
| "Increase germane load" as a measurable rubric target | The construct has been redefined and its measurement is disputed. | 02 #24 |
| Mayer own-lab effect sizes (d ≈ 1) as the expected impact | Independent meta-analyses: about 0.2–0.7. | 02 #11, #12 |
| "Never put narrated words on screen" | An over-reading. The systematic review slightly favours text added to audio. | 02 #14 |
| "Praising intelligence makes learners collapse after failure" (strong form) | Failed a close replication in children. | 05 #10 |
| Growth-mindset lessons as an achievement intervention / "your brain is a muscle" | Average effects are tiny (d ≈ 0.02–0.14); subgroup effects are disputed. | 05 #13–#17 |
| Designing around "impostor syndrome" | Prevalence 9–82% depending on the tool; no treatment evidence. | 05 #20 |
| "10,000 hours / deliberate practice explains expertise" | Explains 4% of variance in education and < 1% in professions. The founding study failed a preregistered replication. | 03 #8–#10 |
| The power law of practice as an individual's curve | Partly an averaging artifact; individual curves can start slowly, plateau or dip. | 03 #5–#7 |
| "Adults learn this way" (andragogy) as evidence | Stated assumptions; experimental tests are inconsistent. | 03 #19, #20 |
| "The spiral curriculum works" | No direct evidence. Justify revisiting topics with spacing and retrieval instead. | 03 #18 |
| "Adaptive / prerequisite systems raise learning" | ALEKS was "as good as, not better than" traditional teaching. | 03 #17 |
| "Learning drops after 6 minutes" | 6 min is median watch time, an engagement proxy. | 03 #1, #2 |
| "The persona effect proves avatars improve learning" | No no-agent control in the original; it measured perception. The gain came from spoken words and interactivity. | 06 #1, #2 |
| "A human voice always beats a machine voice" | Outdated: based on 2000s-era TTS. | 06 #6–#8 |
| "The avatar makes you learn more" (in course copy) | No study shows it; at best a small effect, mainly on affect. | 06 #3, #4, #9–#11, #21 |

---

## 5 · Corrections to our prior research (`produto-e-experiencia.md`)

Applied 2026-12-05 as a correction note at the top of that file (the original text stays, so nothing is lost).

1. **GPT Tutor (Bastani 2025): no harm AND no gain.** §0 item 2, §1.4 guardrail 2 and the §2 table say "with
   guardrails there was no harm". That is right but incomplete. The guarded tutor's exam effect was −0.004 on a 0–1
   scale, so there was no gain, and its users over-estimated what they had learned. → 01 #28, 01 §1
2. **Kestin 2025's "more than 2×" is an immediate post-test after a single lesson pair.** There was no retention
   measure, and the tutor had step-by-step solutions supplied in its prompt (a prompt alone could not keep multi-part
   problems in order). §0 item 2, §1.4 guardrail 3 and the §2 table should carry that caveat. → 01 #31
3. **Guo 2014's 6 minutes is median watch time, an engagement proxy, not a learning threshold.** Section 03 judges the
   prior phrasing ("engajamento mediano ≤ 6 min") accurate and asks only for the caveat. The wording in §0 item 1
   ("o 'corte' de engajamento") should not be read as "learning drops after 6 min". → 03 #1–#3, 03 §3
4. **The interleaved "quiz de módulo" (§1.7) fits topics that need telling apart, not glossary or vocabulary items.**
   Interleaving reversed for word lists (g = −0.39) and was null for expository text. → 02 #7, 02 §3
5. **"Socrático por padrão" (§0 item 2, §1.4) is a design choice, not an evidence-backed method.** The nearest
   evidence: prompting-only tutors did as well as explaining tutors (one small study), and dialogue helps only when the
   content is a step above the learner. → 01 #17, #20, 01 §3
6. **"Interactivity before explanation" (§1.4, Brilliant, already marked [incerto]) is the contested
   productive-failure question**, not a settled pattern. → 01 #4, 05 #1–#3

Sections 04, 05 and 06 found nothing in the prior file to correct. Section 02 found its claims on spacing, retrieval,
segmenting and the Dunlosky ratings consistent. Section 03 found its planning-prompt-at-scale finding consistent
(03 #23).

---

## 6 · What this means for our professor (proposals, not decisions)

Every bullet below is **our proposal** and rests on the principles named. The owner decides in Phase 2.

### [tutor]

- **Hints before answers, with a hidden tutor kit.** For every checkpoint, the tutor gets a step-by-step reference
  solution plus the common mistakes (the learner does not see them). Withhold the final answer until there has been an
  attempt. → P15, P16, P17
- **A hint ladder** (a pointing question → a narrower prompt → a worked partial step → a full worked example, then
  "explain it back"). Log bottom-out use. If the learner keeps jumping to the last rung, give a fresh worked example
  instead of more hints. The number of rungs is our design; the evidence sets no threshold. → P2, P4, P15
- **Check, don't ask "did that make sense?".** Before moving on, ask a short unassisted question, and use checkpoint
  results as the progress signal rather than the learner's self-report. → P6, P19
- **Retrieval before re-teaching.** Ask for an open answer (not multiple choice) first, then give corrective,
  elaborated feedback. Keep difficulty where the learner mostly succeeds; if most items are missed, step down to a hint
  or a worked step. → P6, P7, P12
- **Guide early, fade as success grows.** Worked examples → completion problems → independent problems. Fade slowly
  while answers are weak and fast once they are strong. Drop scaffolds that have become redundant. → P1–P4
- **A short "what would you do first?" diagnostic** before each module to set the guidance level. Validated only in
  maths, so test it before trusting it. → P3, 03 #13
- **Make the learner explain.** "Why/how" prompts instead of lecturing in chat. Use dialogue mainly for content a step
  above what the learner knows. → P9, P20
- **Feedback about the task and the process**: what is right, what is missing, why, next step. Never just
  "right/wrong", and no praise of the person. → P12, P13
- **Teach for transfer.** Vary the scenario around the same principle; ask "which design fits this case?"; use
  interleaved *discrimination* practice across modules, never for glossary memorisation; now and then ask the learner
  to group scenarios by principle. → P10, P11, 03 #25
- **Resolve every struggle.** If the learner attempts first, always follow with explicit instruction that uses the
  attempt. After two unhelpful hints in a row, explain directly. Treat errors as material ("where is the error, and
  what does it reveal?"). → P5, P29
- **Predict first, answer soon after.** Open topics with a question the learner wants answered, and do not rely on
  curiosity to carry unrelated side facts. → P28
- **Low-stakes framing.** Retrieval is practice, not judgement; give a cue before the full answer when the learner
  blanks. → P30
- **Warn once about the effort paradox.** Effortful practice will feel worse and works better. → P19
- **Small real choices** (example domain, exercise order, hint now or later), and explain the *why* when asking for
  something. Optional utility-value prompts ("how does this apply to your work?"). → P14, 04 #26
- **Persistence support is ongoing, not a one-off prompt.** Mastery checks get an escape route rather than a hard
  block. (METODOLOGIA §2 already says the lesson test never blocks: owner decision of 2026-12-04.) → P32
- **Say nothing about** growth-mindset "brain is a muscle" lessons, 10,000 hours, andragogy, or exercise and sleep as
  learning boosters. At most, an optional, hedged sleep tip. → §4, 04 #5–#8

### [narrator]

- **Explicit instruction in small steps:** a worked example, then a checkpoint right away; a short review of earlier
  lessons at the start. → P1, P2, P6
- **Show the full worked example, then a faded version** for the learner to complete at the checkpoint. → P2, P4
- **On-screen words are labels** placed next to what they name and appearing when spoken. Signal the structure ("first
  / second"). Use instructor-chosen segment breaks at meaningful boundaries. → P21
- **Cut seductive details** (decorative animation, background music, interesting-but-irrelevant asides); animate only
  to show change or motion. → P21
- **Pre-train key terms** (name plus one-line characteristic) before causal explanations, and print English technical
  terms when they are first spoken. → P22, P23
- **Conversational second person ("você")**, courteous, with concrete hints. → P24
- **A handful of new elements at most** before a consolidation point, counted relative to what earlier lessons taught.
  → P31
- **Segment length about 5–8 min, presented as an engagement heuristic**; natural enthusiasm, not extra speed.
  → P33
- **Voice:** a modern, high-quality TTS voice is acceptable for learning; choose it for trust and calm prosody. This
  is consistent with METODOLOGIA's voice-bank / signed-consent rule. → P27

### [reviewer]

- Judge expected impact with **independent meta-analytic sizes** (about 0.2–0.7), never own-lab medians, "2 sigma" or
  the retracted g = 0.867. → P18, P21
- Check claims about learning **against the myth list in §4**, not against intuition: myth belief is common even
  among trained educators. → 05 #22, #23

**Draft reviewer rubric. DRAFT for the owner: criteria names, evidence and "blocking?" are all proposals.**

| # | Criterion | Rests on | Blocking? (proposal) |
|---|---|---|---|
| R1 | Every new concept has a worked example before the learner must produce it. | P1, P2 | blocking |
| R2 | A fading step (completion problem) comes before a full independent problem. | P4 | advisory (fading is contested: 01 #9) |
| R3 | Each segment has a retrieval checkpoint (open or recall-type where possible) with feedback. | P6, P7 | blocking |
| R4 | Feedback text is elaborated and task-level: no bare "Correto!/Errado", no ability praise ("você é um talento"). | P12, P13 | blocking for bare right/wrong; advisory for praise tone |
| R5 | Each checkpoint ships a tutor kit: reference solution, common mistakes, hint ladder. | P15–P17 | blocking (the tutor depends on it) |
| R6 | Attempt-first moments contain their resolution or consolidation step. | P5, P29 | blocking |
| R7 | Words sit next to the visuals they name and appear when spoken (contiguity). | P21 | advisory |
| R8 | No persistent irrelevant elements; animation only for change or motion (coherence). | P21 | advisory |
| R9 | Structure is signalled; segment breaks are instructor-chosen at meaningful boundaries. | P21 | advisory |
| R10 | Key terms are pre-trained and technical terms printed when first spoken. | P22 | advisory (own-lab evidence only) |
| R11 | Element-interactivity check: too many new interacting ideas in one segment without an anchor in earlier lessons? | P31, 02 #24 | advisory (weak evidence; do **not** score "germane load") |
| R12 | At least one transfer or application question with a changed scenario. | P11 | advisory |
| R13 | Conversational, second-person register. | P24 | advisory |
| R14 | Prerequisites are stated and linked to the concept map; anchored on a whole, realistic task. | P4, 03 #14, #16 | advisory |
| R15 | No neuromyths or unsupported learning claims (the §4 list), and no "avatar/AI makes you learn more" copy. | §4, P18, P25 | blocking (section 05 proposes blocking; the owner decides: 05 Q5) |
| R16 | Modalities are justified by the content, never by "learning styles". | 05 #21 | folded into R15 |
| R17 | Segment length checked as an engagement proxy (≤ about 6 min narration). | P33 | advisory |
| R18 | *(Once the avatar ships)* The avatar is off or minimised during diagram and animation segments; when visible during content it gazes or gestures at the content. | P25, P26 | advisory until the avatar exists |
| R19 | AI disclosure is present at the start of the lesson or chat; avatar video is labelled AI-generated. | 06 #23 | pending `legal-advisor` (06 Q5) |
| R20 | Success claims about the course rest on unassisted, delayed checks, not on in-lesson assisted performance. | P18, P19, 01 #16, #35 | advisory |

### [avatar]

- **The animation owns the screen** whenever a structure or process is being explained. Hide the avatar there, or
  shrink it to a small, still corner element. → P25
- **Show the avatar at social moments**: the opening hook, "why this matters", encouragement after a checkpoint, the
  closing recap. Strategic and constant presence produced equal learning. → P25, 06 #13, #19
- **If it is visible during content, it points**: gaze, gesture or live annotation of the content. → P26
- **Let the learner turn the face off** in videos and chat; 35% of MOOC learners chose no face. A face on an LLM tutor
  is a preference and motivation choice, not a learning one. → P25, 06 #13, #21
- **Disclose at the first interaction** that the professor is an AI, and label avatar video as AI-generated, even if
  the law turns out not to reach us. → 06 #23, #26
- **Never infer emotions** from webcam, face or voice. → 06 #24
- **No resemblance to a real person without signed consent** (the "deep fake" definition), extending METODOLOGIA's
  voice-consent rule to the face. → 06 #23
- **Avoid near-human-but-off realism.** A clearly stylised avatar is one option consistent with the evidence, but the
  evidence on realism is mixed. → P27, 06 #4, #5, #22

---

## 7 · Questions for the owner (Phase 2 input)

Consolidated and deduplicated from every section's open questions (source in brackets). Questions only.

**Persona and avatar**

1. Do you want to see the professor's face while chatting, or only in the videos? [06 Q1]
2. Should the learner be able to turn the avatar off, in videos and in chat? [06 Q2]
3. Which avatar style: stylised 2D, stylised 3D, or photoreal? [06 Q3]
4. Should the avatar appear in every lesson's opening and closing, or only at certain moments (for example, after a
   failed checkpoint)? [06 Q6]
5. Is a high-quality synthetic (TTS) voice acceptable, or do you prefer a human or consented cloned voice? [02 Q5]

**How I'm taught**

6. On conceptual lessons, do you want to try "problem first, explanation after", always explanation first, or the
   expert thinking aloud first and then your attempt? [01 Q2, 03 Q7]
7. Should each lesson open with a "predict first" question even when you have no background yet, or does guessing
   feel frustrating? [04 Q5]
8. Is it acceptable for the professor to occasionally present a deliberately tricky or contradictory scenario, as
   long as it is resolved in the same session? [05 Q4]
9. Do you accept a short diagnostic ("what is the first step?") before each module that adapts the help level, or do
   you prefer a fixed path? [03 Q1]
10. Should you follow the prerequisite map strictly, or jump around with the tutor warning you about missing
    prerequisites? [03 Q2]
11. What is your end goal for the course (job interviews, designing NoctusAI's own systems, general literacy)?
    [03 Q3]
12. How many minutes per session and sessions per week can you realistically give? [03 Q4]
13. How hard should quizzes be? Do you accept frequent "I don't know" moments, with feedback, for better long-term
    retention? [02 Q3]
14. Should mixed (interleaved) review across lessons start early, or only once a module is complete? [02 Q6]
15. How much choice do you want: the example domain (e-commerce vs banking), the order of exercises, whether to see a
    hint right away? [04 Q2]
16. Should the professor ask you to relate content to your own work or goals (utility-value prompts)? How often?
    [04 Q3]
17. Captions on by default or off by default? [02 Q1]

**Feedback and tone**

18. When you are stuck, should the tutor hold back the answer even if you ask for it directly, or give it after one
    honest attempt? How many hints before it simply explains? [01 Q1, 02 Q4, 05 Q1]
19. How should praise and talk about errors sound: strictly about the task, sparse and technical, or warmer with some
    encouragement? Is any praise welcome, or does it feel patronising? [01 Q5, 05 Q2]
20. Should the professor say explicitly "this will feel harder but works better", or just apply the method silently?
    [02 Q2, 05 Q3]
21. Should the tutor tell you when it is reducing help ("now try without the example"), or fade silently? [03 Q5]
22. Are you comfortable with the professor **not** using growth-mindset messaging, given the evidence is contested?
    [05 Q6]
23. Do quizzes and checkpoints feel stressful? Should they be framed as practice with no score shown, or do you want
    scores? [04 Q4]
24. Which reward or streak mechanics do you find motivating, and which feel controlling? [04 Q6]

**Progress and data**

25. Do you accept short unassisted "prove it" questions even when you say you understood? [01 Q4]
26. Should progress be shown to you from in-lesson, help-assisted performance, or only from unassisted later checks?
    [01 Q6]
27. Should a failed checkpoint block the next lesson (mastery gate) or only recommend review? (METODOLOGIA §2
    currently says tests never block.) [01 Q3]
28. Should the tutor show you your own learning curve, plateaus included, or keep it internal? [03 Q6]
29. Do you want periodic confidence self-ratings ("how sure are you?") to train calibration? [02 Q7]
30. Should we run our own A/B test (avatar vs no avatar, on checkpoint scores and completion)? [06 Q7]

**Reviewer output**

31. Should the "no neuromyths" rule (R15) be blocking, so the lesson cannot ship, or advisory? Which other draft
    rubric criteria should block? [05 Q5]

**Legal and disclosure**

32. Is the avatar's face based on any real person (you, an actor)? If so, is there a signed consent form, as for the
    voice? [06 Q4]
33. Will the school be offered to learners in the EU, or ever inside an institution? This decides whether AI Act
    Art. 50, Art. 5(1)(f) and Annex III bind us. Refer to `legal-advisor`. [06 Q5]

**Boundaries**

34. Should the professor give study-habit advice at all (sleep, breaks, phone away)? If yes, how hedged, and is it
    acceptable to say "the evidence is modest"? [04 Q1]
35. Are there topics you would rather keep private when the professor asks you to relate content to your own life or
    work? [04 Q3]

---

## 8 · Gaps: what the research could not establish

| Gap | Ref | Can our pilot measure it? |
|---|---|---|
| No study measured weeks-later retention for an **unsupervised LLM tutor with adults**. | 01 §3 | Partly: delayed, unassisted checks on the owner. One learner gives a signal about this course, not a general effect. |
| No peer-reviewed comparison of an **embodied LLM chat tutor vs a text- or voice-only tutor**. | 06 #21 | Partly: section 06 proposes an avatar on/off A/B on checkpoint scores and completion (06 Q7). This needs more than one learner to mean anything. |
| No validated **threshold for when to give a hint**. | 01 #26 | Yes, descriptively: log hint-ladder depth, bottom-out use and the next unassisted result. |
| Modern **neural voices** are untested; avatar studies bundle voice and avatar. | 06 §3 | Not with one learner in a way that generalises. Owner preference can be recorded. |
| **Avatar size** moderated outcomes, but the direction was not read (full paper not opened). | 06 #9, 06 §4 | Needs the full paper first, then a test. |
| **Uncanny-valley effect on learning** (only the effect on affect is known). | 06 #22 | Owner's reaction can be recorded; a learning effect cannot be measured with n = 1. |
| **Productive failure** for adults, for system design, or with AI tutors. | 05 §3, 01 §3 | An owner-chosen trial on some conceptual lessons, compared on delayed checks. Weak inference at n = 1. |
| The quick **"first-step" diagnostic** is validated only in school maths, by its developers. | 03 #13 | Yes: compare its result with later checkpoint performance for this learner. |
| **Fading pace** and adaptive fading. | 01 #7, 03 #12 | Yes, descriptively: success before and after each fade. |
| **Individual learning curves** (plateaus, dips); the primaries were unreachable. | 03 #5–#7 | Yes: the owner's own curve over time (03 Q6). |
| **Politeness** and **praise** effects with LLM tutors and adults. | 05 §3 | Owner's stated preference plus self-efficacy over time; no learning effect at n = 1. |
| No evidence from **system design** as a domain anywhere in the six sections. | 03 §3, 06 §3 | The whole pilot is the first data point. |
| **AI-tutor gains on broad measures**: LearnLM showed no broad-test benefit. | 01 #35 | Only if we define a broad end-of-module check that differs from the in-lesson items. |
| **EU AI Act territorial scope**, Brazilian law (LGPD, AI bill), and whether the May 2026 omnibus was adopted. | 06 §3, #25 | No. This needs `legal-advisor`. |
| **Unopened primaries:** Mozart cognitive meta-analysis, the direct 10%-brain refutation, germane-load primaries, the 2014 confusion paper, Chase & Simon, Chi 1981. | 05 #26, #27 · 02 #24 · 05 #5 · 03 #24, #25 | No. A follow-up reading pass. |
| How the **scaffolding effect splits between "fading" and "no fading"**. | 01 #9 | Not at n = 1. |

## 10 · Quality notes (label audit, 2026-12-05)

After synthesis, the labels were audited against the brief's rule (`verified` needs ≥ 2
independent sources, ≥ 1 primary). Relabelled in the sections:

- 01 #20, 01 #34, 05 #14: single-study claims, `verified` → `unverified` (the findings stand; the
  label now says one study carries them).
- 04 #9, 04 #21, 06 #21: non-standard statuses normalised (`myth` → "verified as unsupported",
  `theory` → `unverified` with the evidence rows pointed to, `not tested` → `unverified`).
- 06 summary: "5 studies" corrected to the 4 that claim #16 lists. 04 summary: the "3–5 chunks"
  core now says claim #1 is single-group and unverified.
- Kept `verified`: 01 #28 (one large RCT, consistent with independent #29 and #30).

Still labelled differently across sections (the sources do not settle it, so both labels stay):
Kirschner, Sweller & Clark 2006 (01 verified · 05 contested); Sinha & Kapur 2021 (01 contested ·
05 unverified). Read them as **contested**.
