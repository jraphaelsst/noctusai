---
name: noc-operation-discovery
description: Use before changing how a team works (client, One, ours) — "descoberta na operação", "como a equipe trabalha hoje", "testes marcados por quem usa", "convencer a equipe".
version: 0.2.0
---

> **Scope + triggers:** Use before building or changing anything that alters how people work: a client
> organization, One (the owner's consultoria), or NoctusAI's own internal operations. Triggers: "descoberta na
> operação", "mapear o processo", "entender como a equipe trabalha hoje", "onde está o valor", "melhorar nossas
> operações internas", "operação da One", "client discovery", "forward deployed", "FDE", "testes marcados por quem
> usa", "conjunto rotulado", "o que conta como entregue", "convencer a equipe", "implantação", "adoção", "resistência
> à mudança".

# noc-operation-discovery — scope inside the operation, validate with the people who use it, carry the adoption

Trial v0 (2026-12-10). Depth, sources and marks: `KB § PATTERNS/product/operation-discovery.md`.

## Workflow

0. **Which operation, and whether it is awake.** Client, One or internal (KB § 2). If the product is asleep, stop:
   zero work.
1. **Authorization.** For a client or One, ask the owner which data and for what purpose. Without a yes, read nothing.
   For an internal operation, the repo, ledgers and telemetry are open.
2. **Phase 1, scope.** Write three files:
   - the as-is process map (roles, not names);
   - the ranked value list, each item with evidence;
   - a question script for the owner.

   They go to `~/.noctusai/private/discovery/<org-slug>/` for a client or One, never git. Mark every claim
   🟢/🟡/🔴. A 🔴 is a question, never a filled value. Prefer a process change over code when it solves the pain.
3. **Hand to the owner.** The owner talks to the team. Draft any message for them, and send nothing yourself.
4. **Phase 2, labelled set.** Real cases as ids and codes, the expected output, the labeller's role, the date. Include
   cases the rule did NOT show. The owner picks the labellers, the size and the target, and approves the request text.
   - Deterministic feature: compare with the rule and resolve each disagreement with the owner.
   - LLM agent: the cases become eval cases, then use skill `noc-iterate`.
5. **Specify.** Dispatch `product-manager` (stories plus a metric target) and `product-architect` (which organ or
   product, seed first if shared). Attach the phase-1 files by path.
6. **Phase 3, smallest slice.** Normal flow (`noc-self-branch` → steward). It is delivered only when it is in
   production, passes the set, and has a `product-analyst` verdict.
7. **Phase 4, adoption kit** (KB § 4, phase 4), written next to the phase-1 files:
   - the people map (ADKAR blocker per role);
   - a Rogers-attribute check, where complexity goes back to the build;
   - honest talking points;
   - a rollout plan with an early win and training material;
   - adoption metrics from usage data.

   The owner leads every conversation. Review adoption data with the owner weekly until it holds.
8. **Record.** Add a row to KB § 7 "Applied", with no client, One or personal data.

## Guardrails

- No agent contacts staff, brokers or customers. Only the owner does, with the exact text approved.
- Client and One data never go to git, commit messages or peer messages. Erasure happens only on the person's request.
- Never infer a step of the process or a person's stance. Either one becomes a question.
- Persuasion stays honest: no pressure tactics, and no claims the data does not support.
- One-off code is the failure mode. Generalize through a seam or the seed.

## Depth

`KB § PATTERNS/product/operation-discovery.md` · `product-management-canon.md` · `product-analysis-canon.md` ·
skill `noc-questionnaire` (interview) · skill `noc-iterate` (LLM evals).
