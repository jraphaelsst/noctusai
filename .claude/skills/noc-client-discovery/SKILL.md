---
name: noc-client-discovery
description: Use before building for a client org — "descoberta na operação", "como a equipe trabalha hoje", "client discovery", "testes marcados por quem usa". Scope, validate, deliver.
version: 0.1.0
---

> **Scope + triggers:** Use before building anything for a client organization (a consultoria, studio, clinic). Triggers: "descoberta na operação do cliente", "mapear o processo do cliente", "entender como a equipe trabalha hoje", "onde está o valor", "client discovery", "forward deployed", "FDE", "testes marcados por quem usa", "conjunto rotulado", "o que conta como entregue". Not for platform-internal tooling.

# noc-client-discovery — scope inside the operation, validate with the people who use it

Trial v0 (2026-12-10). Depth, sources and marks: `KB § PATTERNS/product/client-operation-discovery.md`.

## Workflow

0. **Awake check.** The product must be awake. If it is asleep, stop: zero work.
1. **Authorization.** Ask the owner which org, which data and for what purpose. Without a yes, read nothing of the client's.
2. **Phase 1, scope.** From the authorized data, write three files to `~/.noctusai/private/discovery/<org-slug>/`
   (never git):
   - the as-is process map (roles, not names);
   - the ranked value list, each item with evidence;
   - a question script the owner uses with the team.

   Mark every claim 🟢/🟡/🔴. A 🔴 is a question, never a filled value. Prefer a process change over code when it
   solves the pain.
3. **Hand to the owner.** The owner talks to the team. Draft any message for them, and send nothing yourself. Their
   answers become 🟢 "owner said".
4. **Phase 2, labelled set.** Design the set: real cases as ids and codes, expected output, the labeller's role,
   the date. The owner picks the labellers, the size and the agreement target, and approves the exact request text.
   - Deterministic feature: compare the labels with the rule's output, and resolve each disagreement with the owner.
   - LLM agent: the cases go to the eval suite, then use skill `noc-iterate`.
5. **Specify.** Dispatch `product-manager` (stories plus a success-metric target) and `product-architect` (which
   organ or product, seed first if shared). Attach the phase-1 files by path.
6. **Phase 3, smallest slice.** Build through the normal flow (`noc-self-branch` → steward). It is delivered only
   when it is in production, passes the labelled set, and has a `product-analyst` verdict on its target.
7. **Record.** Add a row to § 6 "Applied" of the KB file, with no client data.

## Guardrails

- No agent contacts the client's staff, brokers or customers. Only the owner does, with the exact text approved.
- Client data never goes to git, commit messages or peer messages. Erasure happens only on the person's request.
- Never infer a step of the process you cannot see. It becomes a question.
- One-client code is the failure mode. Generalize through a seam or the seed (replication-to-seed).

## Depth

`KB § PATTERNS/product/client-operation-discovery.md` · `product-management-canon.md` · `product-analysis-canon.md` ·
skill `noc-questionnaire` (interview) · skill `noc-iterate` (LLM evals).
