# system-design/ — System Design knowledge base, methodologies and course

> **Status:** a working folder, not a product yet (owner, 2026-12-04). It becomes a noc
> product once there is enough context and content. Keep it a plain folder until then.

## Why it exists

The owner is learning **system design** (software and systems architecture, NOT a UI
design system) to build products that scale. This folder carries that learning through
five stages:

1. **Extract** the sources into our own organized knowledge (`01-knowledge/`).
2. **Turn it into methodologies**: principles, checklists, decision patterns and trade-offs (`02-methodologies/`).
3. **Feed NoctusAI's architect agents** with those methodologies (they land as KB patterns owned by the `architect` agent).
4. **Build a course** from beginner to professional. It lives at `../escola/cursos/system-design/`: it is the FIRST course of the NoctusAI digital school and the pilot of its interactive methodology (`../escola/`). The owner is the first student.
5. **Produce and sell it**: narrated, captioned, animated video lessons first; a conversational avatar later.

## Layout

| Folder | What lives there | Language |
|---|---|---|
| `00-sources/` | `SOURCES.md` index (what each source is, where it lives). Raw files go in `00-sources/private/`, **gitignored**. | English |
| `01-knowledge/` | OUR synthesis, one concept or source per file. | English |
| `02-methodologies/` | Principles, checklists, decision trees and trade-off tables, written so an agent can apply them. | English |
| `../escola/cursos/system-design/` | The course: curriculum, lesson scripts, exercises, the student journal (moved out 2026-12-04, when the course became the digital school's pilot). | **pt-BR** (translated to other languages later) |

The knowledge base and methodologies are in English because they feed agents and the
KB. The course is in Brazilian Portuguese first.

## The copyright rule (load-bearing)

This repo is **public**. The raw sources (the purchased DDIA ebook, the transcripts of
the expert's (E1) paid course and of his videos) are copyrighted, so they never get
committed:

- in-repo, local only: `system-design/00-sources/private/` (gitignored)
- mirror: `../_private-studies/system-design/` (outside the repo)

Everything tracked here is **our own synthesis**. The sellable course must be original:
it may cite concepts and recommend the book; it never reproduces the book or the paid
course.
