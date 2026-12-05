# Sources

Raw files live in `private/` (gitignored) and in `../_private-studies/system-design/`.
This index is the tracked record of what we have and how far we got.

| # | Source | Author | Format | Raw file (local only) | Extraction status |
|---|---|---|---|---|---|
| S1 | *Designing Data-Intensive Applications* (DDIA), O'Reilly | Martin Kleppmann | ebook PDF (purchased) | `private/book/Designing-Data-Intensive-Applications.pdf` | ch. 1 done (`../01-knowledge/s1-ddia-ch01-*.md`); rest chapter by chapter |
| S2 | the expert's (E1) video reviewing DDIA (21:27), vídeo E1:DDIA | E1 | auto captions (pt) | `private/youtube/` | done, synthesized in `../01-knowledge/s2-expert-ddia-review.md` |
| S3 | the expert's (E1) paid career-roadmap course (~5h of video + a roadmap board; access until 2027-11-02) | E1 | video lessons + board | `private/course/` | **done 2026-12-04**: 7 lessons (captions + visual notebooks) + board export. Synthesis: `../01-knowledge/s3-*.md` |

## S1 — which edition

Our PDF is the **1st edition, "Sixth Early Release" (2016-07-11)**: a pre-final build
(the final 1st edition shipped in March 2017). It matches the structure the video
describes (12 chapters, 3 parts). A 2nd edition co-written with Chris Riccomini exists;
when we hit a topic the field has moved on from (e.g. cloud-native storage), check it
there before teaching it.

## S3 — contents and extraction

The course's lesson list, the platform, and how the material was extracted are kept in the
private key (`_private-studies/`, outside git), together with the E1 identity and the
video-alias table. The extraction never downloaded or decrypted the video stream; the owner
took the decision (2026-12-04).

| Tracked synthesis (ours) | What |
|---|---|
| `../01-knowledge/s3-expert-course-part1.md` | how the roadmap works + phases 1–2, mapping and gaps G1–G10 |
| `../01-knowledge/s3-expert-course-part2.md` | phase 3 (software and solutions architect), gaps G11–G23, where the lesson is imprecise |
| `../01-knowledge/s3-insights-part1.md` / `-part2.md` | the insights bank: 192 pieces of practical advice in our words, each routed to a module |
