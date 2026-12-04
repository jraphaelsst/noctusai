---
name: escola-producao-aula
description: Use to produce or re-edit a school lesson video — "produzir a aula N.M", "produz as aulas do módulo", "em lote", "re-renderizar a aula", "editar a aula". Same design line every time.
version: 0.1.0
---

> **Scope + triggers:** Use when a lesson of a NoctusAI school course (`escola/cursos/<curso>/`) must become a video, alone or in a batch, or when a produced lesson must be edited/re-rendered after a script or design-line change. Triggers "produzir a aula", "produção da aula", "produz em lote", "produz o módulo N", "re-renderiza", "editar a aula", "aula nova no curso". Codified at N=2 (aulas 0.1 + 0.2 of System Design, 2026-12-04).

# escola-producao-aula — one design line, one kit, every lesson

The procedure lives in `escola/PRODUCAO.md` (pt-BR). The course's visual identity lives in `escola/cursos/<curso>/LINHA-DE-DESIGN.md` + `linha-de-design.json`. This skill is the entry point that makes sure both are read before anything is drawn.

## Workflow
1. **Read the three sources:** `escola/PRODUCAO.md` (flow §2, batch §3, edit-later §4), the course's `LINHA-DE-DESIGN.md` + `linha-de-design.json`, and `escola/METODOLOGIA.md` §6. Values come from the JSON, never from memory or an older lesson's copy.
2. **Kit, not copy:** use the course kit at `_private-studies/<curso>/producao/_kit/` (reads the JSON). The lesson folder holds only `cenas.py` + lesson config + outputs. Need a new sprite? Draw it in the lesson's `cenas.py`, say so in the report; promote to the kit when a second lesson needs it.
3. **New pieces first:** list every recurring concept the lesson(s) draw; any piece not in the JSON registry gets icon + color + `estreia` added (owner-visible change, same commit as the docs) BEFORE rendering.
4. **Voice (consent-gated):** only the voice named in the JSON, exactly ONE TTS call per lesson; numbers spelled out in the narration text. A cloned voice needs a signed term covering the course — never a term made for another use.
5. **Run the 14 steps** of `PRODUCAO.md` §2; every number in the report is measured.
6. **Batch:** guide lesson first → owner reviews its contact sheet → the rest in parallel, one agent per lesson, each writing only its own folder; only the orchestrator touches the kit.
7. **Record:** ficha "Produção (vídeo)" row + the module table, same commit; media stays out of git; copy deliverables to `~/Downloads/aula-N.M-<curso>/`.
8. **Learn:** any new lesson → `PRODUCAO.md` §5 with the lesson it came from; a design change → bump the JSON `versao`, update `LINHA-DE-DESIGN.md` §9 with the lessons now out of line (re-render reuses the narration, no TTS).

## Guardrails
- Captions are word-synced and generated from the FINAL word timings (after speed + trim), verbatim, with the reading-speed ceiling derived from the speech itself — never a fixed cps that forces cutting words. Changing voice speed regenerates captions in the same render; run the sync check (≤ 0.05 s).
- Media and third-party material never enter git (public repo).
- Lessons are dynamic, never slow: voice sped up (pitch kept) and silences trimmed to the JSON caps, never inserted; target 165–185 wpm; no shot static > ~4 s. The interactive pause points are the thinking pauses.
- Animation stays on the stage (above the caption band); burned captions never cover on-screen text.
- Never publish; the owner listens and approves.

## Depth
`escola/PRODUCAO.md` · `escola/cursos/system-design/LINHA-DE-DESIGN.md` · `KB § PATTERNS/media/script-to-media-production.md` · `KB § PATTERNS/media/video-edit-spec.md`
