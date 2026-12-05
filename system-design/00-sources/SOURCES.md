# Sources

Raw files live in `private/` (gitignored) and in `../_private-studies/system-design/`.
This index is the tracked record of what we have and how far we got.

| # | Source | Author | Format | Raw file (local only) | Extraction status |
|---|---|---|---|---|---|
| S1 | *Designing Data-Intensive Applications* (DDIA), O'Reilly | Martin Kleppmann | ebook PDF (purchased) | `private/book/Designing-Data-Intensive-Applications.pdf` | ch. 1 done (`../01-knowledge/s1-ddia-ch01-*.md`); rest chapter by chapter |
| S2 | YouTube video "O LIVRO QUE TODO PROGRAMADOR PRECISA LER!" (21:27), https://youtu.be/i98cIh6x_CI | Renato Augusto | auto captions (pt) | `private/youtube/i98cIh6x_CI-*.txt` | done, synthesized in `../01-knowledge/s2-renato-ddia-review.md` |
| S3 | Course "O Mapa do Arquiteto: Um Guia de Carreira Completo" (Hotmart Club, product 5683152; access until 2027-11-02) | Renato Augusto | ~5h of video + a Miro roadmap board | `private/course/` | **done 2026-12-04**: 7 lessons (captions + visual notebooks) + board export. Synthesis: `../01-knowledge/s3-*.md` |

## S1 — which edition

Our PDF is the **1st edition, "Sixth Early Release" (2016-07-11)**: a pre-final build
(the final 1st edition shipped in March 2017). It matches the structure the video
describes (12 chapters, 3 parts). A 2nd edition co-written with Chris Riccomini exists;
when we hit a topic the field has moved on from (e.g. cloud-native storage), check it
there before teaching it.

## S3 — course contents (as listed on Hotmart, 2026-12-04)

| Lesson | Length |
|---|---|
| Boas vindas! | 04:10 |
| Comece Por Aqui (Não pule essa aula!) | 17:19 |
| Fase 1 – Do Zero ao Júnior: Construindo sua Base como Desenvolvedor | 1:18:11 |
| Fase 2 – De Júnior a Sênior: Dominando a Engenharia de Software e se Consolidando na Carreira | 1:07:07 |
| Fase 3 – De Sênior a Arquiteto de Software: O Salto Estratégico para o Nível Mais Alto da Carreira | 2:11:35 |
| Considerações finais | 01:28 |
| Não consegue duplicar o board? | 05:17 |
| Roadmap Completo – Edição liberada (text: link to a password-protected Miro board, to be duplicated into the student's own Miro space) | text |

The lessons appear to walk through the Miro roadmap (the thumbnails show the board), so
the board is the course's central artifact.

## S3 extraction — how it was done (2026-12-04)

- **Transcripts:** the pt-BR captions Hotmart serves to the player as plain-text WebVTT,
  read in the owner's logged-in session. The encrypted video stream was **never**
  downloaded or decrypted.
- **Visuals:** a frame is kept only when the screen content changes (10 s sampling,
  webcam corner ignored) and paired with the transcript at that moment, giving one HTML
  notebook per lesson (≈ 800 frames, 72 MB in total).
- **Board:** the owner's read-only visitor view of the Miro board, exported as JSON
  (862 items: cards, connectors, resource links) plus a generated outline.
- All of it lives in `private/course/` and `../_private-studies/system-design/course/`,
  never in git. The owner took the decision and the platform-terms risk (2026-12-04).

| File (private) | What |
|---|---|
| `mapa-arquiteto-0N-*.txt` | transcript, 30 s timestamp blocks |
| `mapa-arquiteto-0N-*.vtt` | raw captions |
| `mapa-arquiteto-0N-*.html` | visual notebook: key frames + transcript |
| `mapa-arquiteto-miro-board.json` | board export |
| `mapa-arquiteto-board-outline.md` | readable board outline with resolved links |

| Tracked synthesis (ours) | What |
|---|---|
| `../01-knowledge/s3-mapa-do-arquiteto-part1.md` | how the roadmap works + phases 1–2, mapping and gaps G1–G10 |
| `../01-knowledge/s3-mapa-do-arquiteto-part2.md` | phase 3 (software and solutions architect), gaps G11–G23, where the lesson is imprecise |
| `../01-knowledge/s3-insights-part1.md` / `-part2.md` | the insights bank: 192 pieces of practical advice in our words, each routed to a module |
