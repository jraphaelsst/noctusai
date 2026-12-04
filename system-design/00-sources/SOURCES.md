# Sources

Raw files live in `private/` (gitignored) and in `../_private-studies/system-design/`.
This index is the tracked record of what we have and how far we got.

| # | Source | Author | Format | Raw file (local only) | Extraction status |
|---|---|---|---|---|---|
| S1 | *Designing Data-Intensive Applications* (DDIA), O'Reilly | Martin Kleppmann | ebook PDF (purchased) | `private/book/Designing-Data-Intensive-Applications.pdf` | ch. 1 done (`../01-knowledge/s1-ddia-ch01-*.md`); rest chapter by chapter |
| S2 | YouTube video "O LIVRO QUE TODO PROGRAMADOR PRECISA LER!" (21:27), https://youtu.be/i98cIh6x_CI | Renato Augusto | auto captions (pt) | `private/youtube/i98cIh6x_CI-*.txt` | done, synthesized in `../01-knowledge/s2-renato-ddia-review.md` |
| S3 | Course "O Mapa do Arquiteto: Um Guia de Carreira Completo" (Hotmart Club, product 5683152; access until 2027-11-02) | Renato Augusto | ~5h of video + a Miro roadmap board | `private/course/` | blocked: see "S3 extraction" below |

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

## S3 extraction — how (and how not)

- Hotmart's player streams **encrypted** HLS and carries a per-viewer ID watermark. We do
  **not** download or decrypt the stream, and we do not pull captions out of it.
- The player does offer pt-BR captions on screen.
- Route: pending the owner's decision (2026-12-04).
