---
name: edicao-video-audio
description: Use for the sound of a video edit — "normalizar o áudio", "loudness", "LUFS", "música de fundo", "abaixar a música quando eu falo", "SFX", "limpar o áudio".
version: 0.1.0
---

> **Scope + triggers (moved from the frontmatter description, capped by the harness listing budget; see skill-creator):** Use for the sound of a video edit — triggers "normalizar o áudio", "volume", "loudness", "LUFS", "música de fundo", "abaixar a música quando eu falo", "efeito sonoro", "SFX", "áudio baixo", "limpar o áudio". Measures and normalizes loudness (two-pass, social target), ducks a music bed under speech, places SFX on events, and enforces forced-silence beats. Voice-only is the default; music/SFX only when authorized. Part of the Diretor de Edição set.

# edicao-video-audio — measure, normalize, duck, never overdo

## Workflow
1. **Measure first:** `ffmpeg -i in -af ebur128=peak=true -f null -` (or `loudnorm=print_format=json`). Store integrated LUFS, LRA, true peak per job. Per-section readings when music is added.
2. **Default = voice only.** Music and SFX require `restricoes.musica_sfx_autorizados: true` and a source with rights `proprio|licenciado` (the user's or a licensed library). No music "found" on the internet.
3. **Normalize (two-pass `loudnorm`)** to the preset target (profile default: `reel` −14 LUFS integrated / −1.5 dBTP; `curso` (16:9 lesson, spoken word) **−16 LUFS ±1 / ≤ −1 dBTP**, Apple Podcasts audio requirements + AES TD1008; normalize to TP −2 to leave AAC headroom): pass 1 measure, pass 2 with `measured_I/LRA/TP/thresh` and `linear=true`. Apply it LAST, after music/SFX mix. ⚠️ **Mono voice (TTS, phone mic) → stereo: upmix BEFORE both passes** (`pan=stereo|c0=c0|c1=c0`, then measure/normalize). Normalizing mono and duplicating it afterwards reads +3 LU on the stereo master (observed −11.3 instead of −14 LUFS, 2026-11-18). → `KB § PATTERNS/media/script-to-media-production.md` §4
4. **Music bed with ducking:** bed ~10 dB below speech as starting point; `sidechaincompress` keyed by the voice (starting values: threshold ~0.03, ratio ~5, attack ~30 ms, release ~400–500 ms), tune by measurement. The bed starts/ends with a short fade; no bed under a silence beat.
5. **SFX:** one sound per meaningful event (an insert entering, a number landing), aligned by peak to the visual event, not by file start; level relative to speech; no risers before reveals. SFX from a library with rights recorded; never synthesized silently as a fallback.
6. **Forced silence:** `audio.silencio[]` spans turn music/SFX off (emphasis pauses).
7. **Voice cleanup** (noise/click) only as a loudness-matched A/B for the user to choose; never promise studio quality.
8. **Verify on the ENCODED file, not the WAV:** AAC raised true peak by up to 0.7 dB after `loudnorm` (measured −1.5 → −0.8 dBTP, 2026-11-18), so normalize with 1.0 dB of headroom below the TP target and fail the job if the final mp4 is still over. Re-measure the output; report LUFS/peak before→after as `observado`; "não ouvi o mix, ouça uma vez".
9. **Speech pacing for lessons (`curso` profile) — dynamic, not slow (owner, 2026-12-04, reversing the earlier insert-pauses rule):** speed the narration up with pitch preserved (`atempo` 1.10 by default, range 1.05–1.15; scale word times by 1/factor; never a new TTS call just for speed), then TRIM silences at word boundaries down to caps: sentence ≤ 0.30 s · narration line ≤ 0.45 s · after "?" ≤ 0.60 s · section ≤ 0.80 s · before a key sentence ≤ 0.40 s · tail 0.6 s; never below 0.12 s and never insert silence. Cut at the lowest-RMS 10 ms window inside the gap, 10 ms linear ramps; record each trim (`apos` word id, rule, original gap, seconds removed, level at the cut). Target 165–185 wpm effective. Then retime every anchor from the new word times. Optional gentle high-pass ~75–80 Hz. Why: aula 0.1 v2 / 0.2 v1 used minimum pauses (+71 s, 130 wpm) and the owner found them slow and static.

## Guardrails
Lessons get no music bed and no transition SFX by default (Mayer coherence d = 0.86; Moreno & Mayer 2000 retention 11.37 → 7.65 with music). If the owner authorizes music, it goes only on silent section cards, ≥ 14 LU under any speech (Torcoli et al. 2019; WCAG G56).
Voice is never re-encoded through the graphics path: mux the processed voice track onto the visual render once. Cough/noise removal feeds the cut plan rather than being hidden in the mix.

Spec: `audio` in `KB § PATTERNS/media/video-edit-spec.md`.
