# Company counsel canon — NoctusAI's in-house legal agent (jurídico interno): company, B2B contracts, IP, regulated professions, AI, labor, calendar

> **Owner:** agent `legal-advisor` (advisor, read-only), in its **jurídico interno** scope (owner decision 2026-12-10: NoctusAI's own lawyer is an agent, no human hire, same as the `accountant`). **Consumers:** the owner (founder), the tech-lead, `accountant` (RACI §8.1), `consultor-de-erp` (what NoctusAI may sell and say, §5.5), `agents-security` (AI liability toward the client's customers, §6.4).
> **Status:** sourced research canon, 2026-12-10 (74 URLs; tiers [norma] · [órgão oficial] · [publicação profissional] · open). Sibling docs: `KB § PATTERNS/legal/legal-advisor-canon.md` (method, tiers, the lawyer boundary) · `contracts-br.md` · `lgpd-privacy-program.md` · `consumer-ecommerce.md`.
> 🔴 **Name rule (Lei 8.906/94 art. 3):** the title "advogado" belongs to OAB members. The agent is **"agente jurídico interno"**, never "advogado", on any surface. It advises the founder only, never clients or third parties (§9).
> **Not legal advice.** Every decision with legal effect goes to the **pendências que exigem advogado (OAB)** list (§9; live copy `project-history/juridico/pendencias-oab.md`). §11 lists what is still unverified — never cite those items as fact.


> Research report, written 2026-12-10. **Every URL was accessed on 2026-12-10** unless marked otherwise.
> Tiers: **[norma]** statute/regulation, primary text (Planalto, LC, DOU) · **[órgão oficial]** a government body or self-regulator (INPI, ANPD, CFOAB, DREI, CGU, Câmara, COFECI, CGI.br) · **[publicação profissional]** Migalhas, Conjur, law firms, professional press · **open** = unverified or no reliable source. Blog-level sources are labelled **open**, even when they are cited.
> This is research for designing an agent. It is **not legal advice**. Every rule below that ends in a decision belongs to a licensed lawyer (OAB). See §11 and §12.

## 0 · What is already covered (do not duplicate)

The existing agent `legal-advisor` (`.claude/agents/legal-advisor.md`) owns four documents:
- `legal-advisor-canon.md`: tiers, norm hierarchy, research method, and when the lawyer or encarregado must decide
- `contracts-br.md`: formation, qualifying PF and PJ parties, real-estate promessa, e-signature levels (Lei 14.063 art. 4), witnesses and título executivo, clause-library principles, the generator's limits
- `lgpd-privacy-program.md`: roles, legal bases, ROPA, RIPD, data-subject rights, art. 20, transfers, encarregado, incidents, retention, DPA clauses with NoctusAI as operator (§13)
- `consumer-ecommerce.md`: CDC, Decreto 7.962, withdrawal, abusive clauses, advertising and offer, terms and privacy, WhatsApp opt-in

**The gaps this report fills:** NoctusAI as a *company*. That means corporate structure, its own B2B commercial contracts (MSA, SaaS, SLA, consulting SOW, IP in deliverables, liability caps, arbitration and forum, collections), IP (INPI marks and software, AI output, open source, domains), regulated-profession exposure (CRA, CRECI, OAB, CRC), AI regulation and liability, labor and hiring, anticorruption, the boundary with the accountant, the boundary with the OAB, and a legal calendar.

A prior note (the business-consultant canon (`PATTERNS/product/business-consultant-canon.md` §7, F18, landing with the consultor-de-erp branch)) already flagged the Lei 4.769/65 (CRA) risk. §5.1 below confirms and extends it.

---

## 1 · Role definition: what an in-house general counsel does at an early-stage company

**What the role is.** At a one-founder company, the "jurídico interno" is a **risk manager and document owner**, not a litigator. It keeps four standing artifacts:
1. **Contract register.** Every signed contract with its parties, value, term, renewal or reajuste date, notice period, cap, forum, signature evidence and owner.
2. **Legal calendar.** Every dated obligation (§10).
3. **Risk register.** Each risk gets likelihood × impact, the rule it touches, the mitigation, and a "precisa de advogado?" flag.
4. **Pendências que exigem advogado (OAB).** The escalation queue (§9).
Basis: synthesis of general-counsel practice described in startup legal guides ([publicação profissional] Sebrae/PR "Fast Track: Arcabouço Jurídico Brasileiro para Startups", 2024, https://api.pr.sebrae.com.br/storage/comunidade/anexos/23070/PUB_%20Fast%20Track%20-%20Arcabou%C3%A7o%20Jur%C3%ADdico%20Brasileiro%20para%20Startups%20e%20Empresas%20de%20Tecnologia%20-%2020082024.pdf ; Migalhas, "Abertura de startups: como evitar os erros mais comuns", https://www.migalhas.com.br/depeso/425908/abertura-de-startups-como-evitar-os-erros-mais-comuns). The four-artifact shape is a house synthesis (**open**).

**Routines the agent can run:**
| Cadence | Routine |
|---|---|
| Per deal | Intake → pick the template (MSA + Order Form + DPA, or Proposta/SOW) → fill a deviations table (every change from the template, with its risk) → lawyer review if any red deviation → signature → add to the register |
| Weekly | Read the INPI RPI for oppositions and conflicting filings on "Noctus" and product names ([norma] Lei 9.279/96 art. 158: 60-day opposition window, https://www.planalto.gov.br/ccivil_03/leis/l9279.htm) · check the contract register for notices due in the next 30 days |
| Monthly | Report: new contracts, deviations accepted, open pendências OAB, register changes, regulatory watch (PL 2.338, OAB on AI, STF Tema 1389, ANPD) · SLA credits owed or claimed |
| Quarterly | Check the contrato social object and CNAEs against what is actually sold (§2.3, §5) · check marketing copy for AI claims and regulated words (§6.3) · check open-source licenses (§4.4) |
| Yearly | The legal calendar in §10 |

**What it delivers month by month in year 1 (proposed, open):**
- **M0–M1:** pick the company type, draft the contrato social and CNAEs (with the accountant and a lawyer), Redesim, file "Noctus" at INPI, domains.
- **M1–M2:** contract kit: MSA, SaaS terms, SLA, Order Form, DPA (reusing `lgpd-privacy-program.md §13`), NDA, consulting proposal/SOW template, and a public-facing "o que não fazemos" text (§5).
- **M2–M3:** set up the registers. Do an open-source scan. Do a marketing-claims review.
- **M3+:** monthly cadence. Before the first hire: hiring templates. Before the first investor: cap table and instrument choice.

---

## 2 · Corporate / societário

### 2.1 Choosing the company type
- **MEI is not available.** Software development, licensing and IT consulting are not on the MEI occupations list (CGSN Res. 140/2018 Anexo XI). The list is a closed list: anything not on it is barred. ([órgão oficial] gov.br "Atividades permitidas MEI", https://www.gov.br/empresas-e-negocios/pt-br/empreendedor/quero-ser-mei/atividades-permitidas/e ; secondary confirmation: UNICAMP DGA, https://dga.unicamp.br/arquivo/fiscal-e-tributario/04-atividades-nao-permitidas-mei). Re-verify Anexo XI on the Receita/CGSN site before relying on this. **Rule: never propose MEI for NoctusAI.**
- **SLU (sociedade limitada unipessoal)** is the natural vehicle for one founder: limited liability, no second partner, no minimum capital. Lei 13.874/2019 created it (CC art. 1.052 §§1–2). Lei 14.195/2021 art. 41 turned every EIRELI into an SLU, and the DREI told the Juntas to stop registering new EIRELIs. ([norma] Lei 14.195/2021, https://www2.camara.leg.br/legin/fed/lei/2021/lei-14195-26-agosto-2021-791684-normaatualizada-pl.html ; [órgão oficial] DREI Ofício Circular 4856/2022, https://www.gov.br/empresas-e-negocios/pt-br/drei/legislacao/arquivos/oficios-circulares-drei/2022/SEI_30141120_Oficio_Circular_4856.pdf ; [publicação profissional] Migalhas, https://www.migalhas.com.br/depeso/351326/o-fim-da-eireli-e-a-sociedade-limitada-unipessoal)
- **LTDA with partners** comes when a co-founder joins. The SLU becomes pluripessoal through an alteração contratual.
- **S/A** usually comes with a priced round. Investors often ask for the switch from Ltda. to S/A ([publicação profissional] Folha Vitória, https://www.folhavitoria.com.br/justica/modelacao-juridica-das-startups/). LC 182/2021 also amended Lei 6.404 to simplify small closely held S/As. **Open:** check the exact thresholds in the current text of Lei 6.404 art. 294.
- **Visto de advogado:** an ME or EPP's contrato social does **not** need an OAB visa ([norma] LC 123/2006 art. 9 §2, which waives EOAB art. 1 §2, https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm). **Rule:** a lawyer's review is still recommended for the object clause (§2.3) and the administration clauses.

### 2.2 Contrato social clauses the agent should check
Checklist (synthesis, **open** as to best practice; the legal bases are [norma] CC arts. 997, 1.052–1.087):
- **Object:** write it per activity, avoid "consultoria em administração/gestão" wording (§5.1), and match it to the CNAEs.
- **Capital and how it is paid in.**
- **Administration:** who is administrador and what powers they have.
- **Exercício social.**
- **Deliberations:** an electronic or digital meeting is allowed.
- **Transfer of quotas:** restrictions and right of first refusal (CC 1.057).
- **Exclusion of a partner for just cause:** if this is not in the contrato social, exclusion needs a lawsuit. If it is in the contract (CC art. 1.085), it takes a majority of the capital, a specially convened meeting and a right of defence. ([publicação profissional] Migalhas, vesting em Ltda., https://www.migalhas.com.br/depeso/461000/o-vesting-nas-sociedades-limitadas-regime-e-clausulas-essenciais)
- **Profit distribution.**
- **Succession on death.**
- **Forum or arbitration.**

### 2.3 CNAE choice and the regulated-profession link
- Common SaaS and consulting set (**open**/[publicação profissional]; confirm the notes in the IBGE CONCLA file, https://cnae.ibge.gov.br/images/concla/documentacao/CNAE20_Subclasses_NotasExplicativas.pdf):
  - 6203-1/00: licensing of non-customizable software
  - 6202-3/00: customizable software
  - 6201-5/01: software made to order
  - 6311-9/00: application service providers and hosting, often used for SaaS
  - 6204-0/00: IT consulting
  - 8599-6/04: professional training
  - **7020-4/00: business management consulting.** This is the CRA trigger. Avoid it as the main activity (see §5.1).
  Sources: [publicação profissional] Contabeis CNAE 6311-9/00, https://www.contabeis.com.br/ferramentas/simples-nacional/6311900 ; Agilize, https://agilize.com.br/artigos/lista-cnaes-desenvolvimento-software.
- **Rule:** CNAE and object are a **joint legal + accountant decision**. The accountant owns the Simples annex and Fator R. Legal owns the professional-council exposure and the object wording.
- **Rule:** a professional council looks at the company's **atividade básica**, not only the CNAE ([norma] Lei 6.839/1980 art. 1; [órgão oficial] STJ Jurisprudência em Teses ed. 136, https://scon.stj.jus.br/SCON/GetPDFSelecaoJT?selecao_edicao=136). A safe CNAE with a "consultoria de gestão" website is still exposed.

### 2.4 Junta Comercial / Redesim flow
- The flow is: viability check (name + address, municipality) → DBE at the Receita → the act signed digitally at the state Junta → CNPJ + NIRE → municipal registration and alvará → state registration only if needed (not for services) → e-CNPJ certificate. ([órgão oficial] gov.br Redesim; route detail **open**, it varies by state.)
- **Rule:** file every alteração within **30 days of signature** so its effects run back to that date. A late filing only binds third parties from the Junta's decision. ([norma] Lei 8.934/1994 art. 36, https://www.planalto.gov.br/ccivil_03/leis/l8934compilado.htm ; [órgão oficial] DREI, https://www.gov.br/mdic/pt-br/assuntos/drei/legislacao/arquivos/oficios-circulares-drei/2020/interpretacao-do-art-40-inciso-vi-da-instrucao-normativa-drei-no-81-de-2020-data-do-efeito-do-ato.pdf). A late-registered partner exit can leave the partner liable for later debts ([publicação profissional] STJ 4ª Turma, reported in Conjur, https://www.conjur.com.br/2023-out-04/transformacao-societaria-efeitos-conclusao-registro).

### 2.5 Acordo de quotistas and vesting (when a second founder or key person arrives)
- Vesting has no statute in Brazil. It is a contract: a quota option or promise, with cliff, schedule, good and bad leaver, and buy-back price. Market practice is 4 years with a 1-year cliff. ([publicação profissional] Migalhas, https://www.migalhas.com.br/depeso/461000/o-vesting-nas-sociedades-limitadas-regime-e-clausulas-essenciais ; Freitas Ferraz on Startups.com.br, https://startups.com.br/coluna/contratos-de-vesting-o-que-voce-precisa-saber-antes-de-usa-lo-na-sua-startup/)
- **Rule:** reflect the key acordo clauses (transfer restrictions, exclusion, buy-back) in the contrato social. An acordo alone may not bind the company. (same Migalhas)
- **Rule:** a bad-leaver price at nominal value when the company is worth much more is a litigation risk (**open**; one blog cites annulments without naming precedents).
- **Rule:** vesting granted to someone who works for the company may be re-characterized as pay (labor and social-security risk). The lawyer and the accountant decide the structure (**open**; [publicação profissional] Jus.com.br, https://jus.com.br/artigos/117069/).

### 2.6 Marco Legal das Startups (LC 182/2021) and the investment instruments
- **Who counts as a startup:** gross revenue ≤ R$ 16 million in the prior year, ≤ 10 years of CNPJ, and an innovative business model declared in the act or through Inova Simples. ([norma] LC 182/2021 art. 4, https://www.planalto.gov.br/ccivil_03/leis/lcp/Lcp182.htm)
- **Instruments that do not make the investor a partner:**
  - quota subscription or purchase options
  - convertible debentures
  - convertible mútuo
  - SCP
  - investimento-anjo
  - others
  The investor is not a partner, has no management rights or vote, and is not liable for the company's debts, including in recuperação judicial, except for fraud, dolo or simulation. (LC 182 arts. 5 and 8, same URL)
- **Investimento-anjo (LC 123 art. 61-A):**
  - the money does not join the capital
  - the contract runs at most 7 years
  - remuneration is paid for at most 7 years
  - redemption is allowed only after **2 years**
  - the investor has no management and no liability
  ([norma] https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm)
- **Inova Simples (LC 123 art. 65-A):** a fast open-and-close regime for innovative initiatives. Experimental sales are allowed only **up to the MEI revenue limit** (§10). Closing is automatic by self-declaration on Redesim (§11). (same URL). **Rule:** this fits a test before revenue, **not** NoctusAI's B2B SaaS plus consulting at commercial scale. Flag it as an option, never the default.
- **Rule: cap table from day 1.** Keep a register of every instrument that may convert: holder, amount, valuation cap or discount, conversion trigger, MFN. Before signing any convertible, model the dilution. Investment documents are always on the OAB pending list. (**open**, synthesis; ABStartups Guia Marco Legal, https://abstartups.com.br/wp-content/uploads/2021/08/Guia-Marco-Legal-Startups.pdf [publicação profissional])

---

## 3 · B2B contracts for a SaaS + consulting company

**Recommended architecture (house synthesis, open):**
- **MSA (Contrato-Quadro):** general terms, IP, confidentiality, liability, LGPD pointer, forum.
- **Order Form / Proposta Comercial:** modules, price, term, reajuste index, implantation fee.
- **SOW of Diagnóstico/Implantação:** scope, deliverables, acceptance, assumptions, what is out of scope.
- **SLA annex:** uptime, support hours, credits as the sole remedy.
- **DPA annex** with NoctusAI as operador. Reuse `lgpd-privacy-program.md §13`.
- **AUP and AI annex:** what the agents may do, human oversight, the client's duties toward its own customers.
- **NDA** for discovery before the contract.

Rules:
1. **Paritário by default, but prove it.** Civil and business contracts are presumed paritário and symmetric, and the parties' allocation of risk is respected ([norma] CC art. 421-A, Lei 13.874/2019, https://www.planalto.gov.br/ccivil_03/leis/l10406compilada.htm). If NoctusAI uses a click-through or adhesion form with small imobiliárias, the presumption weakens. **Keep negotiation evidence**: redlines, emails, options offered. ([publicação profissional] Conjur, https://www.conjur.com.br/2021-set-23/oliveira-autonomia-privada-riscos-contratos-paritarios//?print=1)
2. **CDC risk in B2B.** A very small imobiliária or an individual corretor can be treated as a consumer if vulnerable (mitigated finalism; **open**, the lawyer decides per client). In that case abusive-clause rules apply. Route to `consumer-ecommerce.md`.
3. **Limitation of liability.**
   - Cap at the fees paid in the last 12 months.
   - Exclude lucros cessantes and indirect losses.
   - Carve out from the cap: dolo, fraud, breach of confidentiality and LGPD, IP indemnity.
   Majority doctrine voids a cap for dolo or "culpa grave". A cap that covers culpa grave survives better if the contract is B2B, paritário, and defines culpa grave objectively. ([publicação profissional] Migalhas on software contracts, https://www.migalhas.com.br/depeso/427638/clausulas-de-limitacao-de-responsabilidade-nos-contratos-de-software ; Conjur, https://www.conjur.com.br/?p=857617). **Open:** no STJ leading case was found on capping culpa grave.
4. **Multa and penalty.** A judge must reduce a manifestly excessive penalty, or one where the obligation was partly performed ([norma] CC art. 413). Keep the rescission fine proportional, for example the remaining months × a percentage, capped.
5. **🔴 IP in deliverables: the default favours the CLIENT.** Under [norma] Lei 9.609/98 art. 4, *"salvo estipulação em contrário"*, software built during a service contract belongs exclusively to the **contratante de serviços** when the work was the purpose of the contract (https://www.planalto.gov.br/ccivil_03/leis/l9609.htm).
   **Rule:** the MSA must say expressly:
   - (a) the platform, its code, agents, prompts, templates, workflows and improvements are and stay NoctusAI's
   - (b) client-specific configurations are a non-exclusive use license for the term, unless a SOW sells a specific item outright
   - (c) client data and the client's content stay the client's
   - (d) NoctusAI may reuse know-how and **anonymized** learnings (cross-check with LGPD)
   This is the single most important commercial clause for a platform company.
6. **License, not sale.** Lei 9.609 art. 9: software use is governed by a license contract. SaaS terms must say "licença de uso / cessão de acesso" and never "venda" (same URL).
7. **Confidentiality / NDA.** Mutual, with a 2–5 year survival, and trade secrets for as long as they stay secret. Industrial-property crimes cover disclosure of confidential information by employees and contractors ([norma] Lei 9.279 art. 195 XI–XII). (Survival term: **open**, market practice.)
8. **Consulting proposal and scope.** The deliverable is a **diagnóstico de processos e tecnologia** plus an implantation plan. It is an *obrigação de meio*, with explicit assumptions and no guaranteed business outcome. Change requests must be written. Acceptance by a deadline, with silence meaning acceptance. Wording must avoid the regulated-profession triggers in §5.
9. **Rescisão.**
   - termination for convenience with 30–60 days notice after a minimum term
   - termination for cause with a cure period
   - data export window then deletion, matching the DPA and retention
   - the fees and SLA credits that survive
   (**open**, market practice)
10. **Foro.**
    - It must be written, refer to a specific deal, and be **connected to a party's domicile or the place of performance**.
    - Suing in an unconnected forum is an abusive practice that the court declines on its own motion.
    ([norma] CPC art. 63 §§1, 5 as amended by Lei 14.879/2024, https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2015/lei/l13105.htm). **Rule:** choose NoctusAI's seat or the client's, never a "neutral" city.
11. **Arbitration.**
    - The clause must be written ([norma] Lei 9.307/96 art. 4 §1).
    - In **adhesion contracts** it only works if the adherent starts the arbitration or expressly agrees *"em documento anexo ou em negrito, com a assinatura ou visto especialmente para essa cláusula"* (§2, https://www.planalto.gov.br/ccivil_03/leis/l9307.htm).
    - Arbitration costs usually exceed the value of a small SaaS ticket. **Rule:** use the courts (foro) for small clients. Use arbitration only for large negotiated contracts, after a lawyer's decision.
12. **E-signature between companies.**
    - A non-ICP signature is valid *"desde que admitido pelas partes como válido ou aceito pela pessoa a quem for oposto"* ([norma] MP 2.200-2/2001 art. 10 §2, https://www.planalto.gov.br/ccivil_03/mpv/antigas_2001/2200-2.htm). The advanced level is defined in Lei 14.063/2020 art. 4 II (https://www.planalto.gov.br/ccivil_03/_ato2019-2022/2020/lei/l14063.htm).
    - **Rule:** the MSA must contain the clause in which the parties accept electronic signature. The levels detail lives in `contracts-br.md §5`, so do not duplicate it.
13. **Título executivo, collections and protest.**
    - A private document signed by the debtor and two witnesses is a título executivo ([norma] CPC art. 784 III).
    - For electronic documents, **any legal e-signature is accepted and witnesses are waived when a signature provider certifies integrity**. This is art. 784 §4, added by Lei 14.620/2023 and in force since 14/07/2023. ([publicação profissional] Conjur, https://www.conjur.com.br/2023-jul-25/ribeiroe-dagostin-inclusao-artigo-784-cpc//?print=1 ; Migalhas, https://www.migalhas.com.br/quentes/390105/lei-sancionada-dispensa-testemunhas-em-titulos-executivos-eletronicos). **Open:** which providers qualify; see `contracts-br.md §6`.
    - Recurring SaaS fees can also be collected by **duplicata de prestação de serviços** ([norma] Lei 5.474/68 art. 20) and protested at a notary ([norma] Lei 9.492/97 art. 1).
    - **Rule:** escalate in this order: dunning → suspension of service (with prior notice, if the contract allows it) → protest → judicial collection. Protest and lawsuits are filed through a lawyer or notary; this is an OAB pending item when it goes to court.
14. **Dunning and suspension.** Write suspension for non-payment into the contract with N days' notice. For a CDC-protected client, suspension of an essential service needs extra care (**open**).

---

## 4 · Intellectual property

### 4.1 Trademarks (INPI)
- Ownership of a mark comes **only from registration** ([norma] Lei 9.279/96 art. 129; https://www.planalto.gov.br/ccivil_03/leis/l9279.htm). A business name registered at the Junta is not a trademark.
- Barred: reproducing or imitating someone else's registered mark for related goods or services (art. 124 XIX). **Rule:** search the INPI database before using "Noctus" or any product name.
- **Classes for NoctusAI** (Nice; house proposal, **open** as to specification wording):
  - 9: downloadable software and apps
  - 42: SaaS, software development, AI as a service
  - 35: business management consulting, CRM services, advertising
  - optionally 41: training
  - optionally 45: only if the legal module is branded (risky, §5.3)
  Use INPI's pre-approved specifications where possible.
- **Fees:** new INPI table, Dec 2025: about **R$ 880 per class** with a pre-approved specification, about R$ 440 discounted. Discount rules for ME/EPP under Portaria INPI 10/2025 need confirmation. ([órgão oficial] INPI table, https://www.gov.br/inpi/pt-br/servicos/custos-e-pagamento/NovaTabeladeRetribuiesINPI_MARCAS_Final_20_dez_25.pdf ; Portaria INPI 10/2025, https://www.gov.br/inpi/pt-br/central-de-conteudo/legislacao/arquivos/documentos/2025pr-10.pdf). The PDF text came out scrambled, so **re-verify the values**.
- **Term:**
  - 10 years from grant, renewable for equal periods
  - renewal must be filed in the **last year** of the term
  - or in the following 6 months with an extra fee
  (art. 133 §§1–2)
- **Use it or lose it:** anyone with a legitimate interest can ask to cancel a mark that was not used within 5 years of grant, or whose use stopped for more than 5 consecutive years (art. 143). **Rule:** keep dated proof of use per class: invoices, screenshots, contracts.
- **Rule:** file before any public launch of a name. The RPI must be watched weekly for oppositions (60 days, art. 158).

### 4.2 Software (Lei 9.609/98)
- Copyright-style protection for **50 years**. Protection **does not depend on registration** (art. 2 §§2–3). Registration at INPI is optional (art. 3) but is useful proof of authorship and date. ([norma] https://www.planalto.gov.br/ccivil_03/leis/l9609.htm)
- **INPI e-RPC:**
  - one-time fee, with no maintenance fee
  - no ME discount for software services
  - filing needs an **ICP-Brasil certificate**
  - the code is submitted as a hash, so there is no disclosure
  ([órgão oficial] INPI guia completo, https://www.gov.br/inpi/pt-br/servicos/programas-de-computador/guia-completo-de-programa-de-computador ; gov.br service, https://www.gov.br/pt-br/servicos/solicitar-o-registro-de-programa-de-computador)
  **Rule:** register core versions of the platform yearly or at major releases (house cadence, **open**).
- **Employees and contractors:** by default, software built in the job or service belongs to the employer or contratante (art. 4). Software unrelated to the job and built without company resources belongs to the worker (§2). Interns are covered too (§3). **Rule:** every contract with someone who touches code, prompts or content still carries an explicit IP assignment plus a moral-rights and image clause, because the default does not cover non-software works (copy, design, training material) and is open to dispute.

### 4.3 AI-generated output
- Brazilian law makes only a **natural person** an author ([norma] Lei 9.610/98 art. 11, https://www.planalto.gov.br/ccivil_03/leis/l9610.htm). INPI material states the same reading ([órgão oficial] INPI, https://www.gov.br/inpi/pt-br/servicos/programas-de-computador/Direitosautoraiseobrasgeradas.pdf). Doctrine mostly concludes that purely autonomous AI output is unprotected. Protection needs human contribution that is legally relevant. ([publicação profissional] Migalhas, https://www.migalhas.com.br/depeso/444201/reflexoes-sobre-direito-autoral-e-o-uso-de-inteligencia-artificial ; Conjur 2026, https://www.conjur.com.br/2026-abr-03/inteligencia-artificial-nao-pode-ser-titular-de-direitos-autorais//?print=1). No court decision was found (**open**).
- **Rules:**
  - (a) Do not promise clients "exclusive copyright" over AI-generated deliverables. Promise a contractual assignment of *whatever rights exist* plus a license.
  - (b) Protect NoctusAI's assets by **contract and trade secret**: prompts, workflows, eval sets. Copyright alone may not cover them.
  - (c) Keep human-authorship evidence (commits, edits) for key assets.
  - (d) Infringement still applies when AI output reproduces a third party's work (same Conjur 2026 music piece, https://www.conjur.com.br/2026-mar-22/musica-criada-por-inteligencia-artificial-autoria-e-responsabilidade//?print=1).

### 4.4 Open-source compliance
- Brazil has no specific statute. OSS licenses work as use licenses and contracts under Lei 9.609 art. 9 and Lei 9.610. (**open**, doctrine)
- **Rules:**
  - Keep an SBOM with the license of every dependency.
  - Permissive licenses (MIT/BSD/Apache-2.0) are OK if notices are kept.
  - **AGPL** in anything offered over a network as SaaS needs a lawyer's decision.
  - GPL in distributed components (desktop or mobile apps, on-prem delivery) needs a lawyer's decision.
  - Model weights and datasets have their own licenses (for example "non-commercial"). Check them before using in a paid product.
  The `security` agent already wants an SBOM (supply chain), so reuse that one.

### 4.5 Domain names
- .br domains need a Brazilian CPF or CNPJ. The **holder is the owner**. Changing holder needs a documented process. An expired domain is frozen with a renewal window. ([órgão oficial] CGI.br Res. 2008/008, https://cgi.br/resolucoes/documento/2008/CGI.br_Resolucao_2008_008.pdf ; the exact grace periods are **open**, check registro.br.)
- **Rule:** register the main domains in the **company CNPJ** once it exists, not the founder's CPF, and transfer the existing ones. Also register the obvious variants. Put renewal on the calendar with auto-renew on.

---

## 5 · Regulated professions and licensing risk: what NoctusAI may and may not say or sell

### 5.1 Administração / CRA (Lei 4.769/65)
- The administrator's field includes *"pesquisas, estudos, análise, interpretação, planejamento, implantação, coordenação e controle dos trabalhos nos campos da administração"* (art. 2). Practice is restricted to bachelors in Administration (art. 3). **Companies** that perform these activities *"serão obrigatoriamente registrados"* at the CRA (art. 15). Fines and sanctions are in art. 16. ([norma] https://www.planalto.gov.br/ccivil_03/leis/l4769.htm)
- The registration test is the company's **atividade básica** or the nature of the services it sells to third parties ([norma] Lei 6.839/80 art. 1; [órgão oficial] STJ Teses ed. 136).
- Case law on management consulting is **split**:
  - a TRF3 decision kept the registration requirement for a gestão consultancy
  - other decisions say non-technical management consulting and training are not exclusive to administrators
  ([publicação profissional] Conjur, https://www.conjur.com.br/2019-ago-28/conselho-exigir-inscricao-empresa-atividade-basica ; Migalhas PDF, https://www.migalhas.com.br/arquivos/2024/3/951E09BAB9FEA7_NaoobrigatoriedadeinscricaoCRA.pdf ; https://contaja.com.br/lp/cnae-registro-cra/ = **open**)
  CRA-RJ publicizes wins against gestão companies ([órgão oficial] https://cra-rj.adm.br/jornal-diario-do-rio-sentenca-confirma-obrigacao-de-registro-no-cra-rj-para-empresa-que-administra-restaurantes).
- **Rules for NoctusAI:**
  - (a) The **atividade básica is technology**: SaaS, implantation, operating the platform. Write the object and the main CNAE that way.
  - (b) Sell the diagnosis as **"diagnóstico de processos e tecnologia para implantação da plataforma"**, tied to the software. Do not sell it as standalone "consultoria em administração/gestão empresarial".
  - (c) Do not list CNAE 7020-4/00 as the main activity. Even as a secondary activity, it is a signal.
  - (d) If NoctusAI ever sells standalone management consulting at scale, the options are a lawyer's decision: register at the CRA with an administrator as responsável técnico, or accept the risk with written reasons.
  This is **pendência OAB #1**.

### 5.2 Corretagem / CRECI (Lei 6.530/78)
- Brokering the purchase, sale, exchange and rental of real estate is the corretor's job (art. 3). A company may do it only if registered at the CRECI with a registered corretor as managing partner (arts. 3 sole paragraph and 6 §1). ([norma] https://www.planalto.gov.br/ccivil_03/leis/l6530.htm)
- Practicing the profession without registration is, today, a *contravenção penal* (exercício ilegal da profissão). A bill to make it a crime exists (PL 3614/2015; **open**).
- COFECI tried to regulate digital transaction platforms (Res. COFECI 1.551/2025, the "PITD"). A federal court suspended it as beyond COFECI's powers. ([órgão oficial] https://intranet.cofeci.gov.br/arquivos/legislacao/resolucao_1551_2025.pdf ; [publicação profissional] Migalhas, https://www.migalhas.com.br/quentes/442418/token-juiz-suspende-resolucao-sobre-transacoes-imobiliarias-digitais). Check its current status (**open**).
- **Rules:**
  - (a) NoctusAI is a **software and operations provider to** imobiliárias and corretores. It is never a party to the deal and never earns a commission or success fee tied to a sale or rental.
  - (b) WhatsApp agents act **in the name of and under the CRECI of the client**. They identify the imobiliária and its CRECI. Negotiating price or terms, closing, and "assessoria imobiliária" stay with the human corretor. The agent qualifies leads, schedules visits and answers listing facts.
  - (c) Pricing must never be a percentage of VGV, sales or commissions without a lawyer's opinion. That would look like sharing in corretagem.
  - (d) Do not call NoctusAI "imobiliária digital" or "corretor virtual" in marketing.

### 5.3 Advocacia / OAB (Lei 8.906/94)
- **Exclusive to lawyers:** court postulation and *"atividades de consultoria, assessoria e direção jurídicas"* (art. 1). The practice **and the title "advogado"** are exclusive to OAB members (art. 3). Exclusive acts done by non-members are **void** (art. 4). Advertising law practice together with another activity is forbidden (art. 1 §3). A law firm cannot be a business company, and the Junta cannot register a company whose purposes include advocacia (art. 16 and §3). Infractions include "angariar ou captar causas" (art. 34 IV). ([norma] https://www.planalto.gov.br/ccivil_03/leis/l8906.htm)
- **2026 enforcement trend:**
  - **17 Aug 2026:** the CFOAB Pleno unanimously approved lawsuits against AI companies that perform exclusive acts, including AI firms that broker between clients and lawyers. It named "análise do caso, definição de estratégia jurídica" as exclusive. ([órgão oficial] CFOAB, https://www.oab.org.br/noticia/64465/oab-defende-advocacia-contra-empresas-de-ia-que-praticarem-atos-exclusivos-da-classe)
  - **Nov 2026:** CFOAB **Resolução 16/2026** set the parameters for TACs with legal-AI companies: keep exclusive acts with lawyers, human oversight, secrecy and data protection, transparency. It targets improper captação, commercialization of the profession, and advertising that suggests AI replaces lawyers. A TAC is not OAB approval. ([órgão oficial] https://www.oab.org.br/noticia/64819/oab-estabelece-regras-para-proteger-a-advocacia-no-uso-de-inteligencia-artificial ; [publicação profissional] Migalhas, https://migalhas.com.br/quentes/466579/oab-edita-regras-para-tacs-com-empresas-que-comercializam-ia-juridica)
  - Also: OAB-SP brought a public civil action against a legaltech that drafts court filings. A state section got a court to suspend a platform that answered legal queries with AI. (same sources)
  - **Open:** the full text of Res. 16/2026, and a future CFOAB provimento on AI (announced, not found).
- **Rules for NoctusAI's own internal legal agent:**
  - (a) It is an **internal tool of the founder**, who manages his own company's affairs. It is not a service to third parties.
  - (b) **Never call it "advogado"** in any document, UI or external material, because the title is exclusive under art. 3. Use "agente jurídico interno" or "assistente jurídico".
  - (c) It never signs, never files, and never sends a legal opinion to a third party as legal advice.
  - (d) Every decision with legal effect goes to the pending-OAB list (§9).
- **Rules for the client-facing "legal module" (contract generator, clause library):**
  - (a) Sell it as **software for document automation used by the client's own lawyer or under the client's responsibility**. The house rule "the generator drafts, the lawyer approves" already exists (`contracts-br.md §8`). Make it a **contractual and UI requirement**: the client names the reviewing lawyer.
  - (b) No case-by-case legal advice to the client's customers through AI agents. No "consulte nosso advogado IA".
  - (c) No marketplace that refers clients to lawyers for a fee (captação, art. 34 III–IV).
  - (d) Never advertise that AI replaces a lawyer.
  - (e) If the module grows, get a lawyer's opinion on whether a TAC under Res. 16/2026 is advisable.
  This is **pendência OAB #2**.

### 5.4 Contabilidade / CRC (DL 9.295/46)
- **Exclusive to registered accountants:**
  - organizing and running accounting services
  - preparing balance sheets and financial statements
  - audits, expert reports and review of balance sheets (alínea c being exclusive to graduated contadores, art. 26)
  Anyone who advertises themselves as an accounting professional must be registered (art. 20). ([norma] DL 9.295/46 arts. 12, 15, 20, 25, 26, https://www.planalto.gov.br/ccivil_03/decreto-lei/del9295.htm)
- **Rules:**
  - (a) The finance/DRE module is **management information software** ("DRE gerencial"). It is not "contabilidade" and not "balanço". NoctusAI does not keep clients' books, does not sign statements, and does not file obligations unless a CRC-registered accountant is the responsible party.
  - (b) Marketing must not say "contador IA" or "faz sua contabilidade". Say "gestão financeira / DRE gerencial; integra com seu contador".
  - (c) NoctusAI's own AI accountant agent follows the same boundary. The existing `accountant` agent already keeps a "pendências que exigem CRC" list.

### 5.5 What NoctusAI may and may not say: a quick table (house synthesis from §5.1–5.4)
| Say | Never say |
|---|---|
| "plataforma de tecnologia + implantação + operação com agentes de IA" | "consultoria em administração/gestão empresarial" (as a standalone product) |
| "diagnóstico de processos para implantar a plataforma" | "imobiliária digital", "corretor virtual", "% sobre vendas" |
| "automação de documentos revisados pelo seu advogado" | "advogado IA", "assessoria/consultoria jurídica", "dispensa advogado" |
| "gestão financeira / DRE gerencial, integra com seu contador" | "contador IA", "fazemos sua contabilidade", "balanço" |

---

## 6 · AI regulation

### 6.1 PL 2.338/2023 (Marco Legal da IA), status on 2026-12-10
- The Senate approved it in Dec 2024. In the Câmara it is **"Aguardando Parecer do Relator na Comissão Especial"**, in priority regime. Recent entries (Oct–Nov 2026) are only bills being attached. **It is not law.** ([órgão oficial] Câmara ficha, https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao=2487262)
- Reported: several scheduled votes were missed since Nov 2025. The rapporteur pushed the vote past the Oct 2026 elections. The government wants a vote by December. ([publicação profissional]/**open** LCF monitor, https://monitor.lcfconsulting.com.br/proposicoes/pl-2338-2023/ ; https://radiocorredor.com.br/posts/marco-legal-da-ia-pl-2338-camara)
- **Rules:**
  - (a) Do not cite PL 2.338 obligations as binding.
  - (b) Design toward its risk-based shape anyway: an inventory of AI systems, a preliminary risk assessment, transparency to people who interact with AI, human oversight. These are cheap now and likely required later.
  - (c) Monthly watch item.

### 6.2 ANPD and AI
- ANPD runs a regulatory sandbox on AI and data protection, with a 20-month program. AI is on its regulatory agenda. ([órgão oficial] ANPD sandbox, https://www.gov.br/anpd/pt-br/assuntos/projetos-acoes-iniciativas/sandbox/por-que-inteligencia-artificial ; CD 01/2025 votos, https://www.gov.br/anpd/pt-br/assuntos/deliberacoes-do-conselho-diretor-1/circuitos-deliberativos-ano-2025/cd-01-2025-votos.pdf)
- Today the binding layer is **LGPD**: art. 20 (review of automated decisions), RIPD, legal bases. That is already owned by `lgpd-privacy-program.md` §§5, 7. **Rule:** route there and do not duplicate. **Open:** the 2025–2026 agenda items.

### 6.3 Advertising and AI claims
- **CDC art. 37** forbids misleading or abusive advertising, including by omission of essential data. Under art. 38 the advertiser carries the burden of proving that claims are true. ([norma] Lei 8.078/90, https://www.planalto.gov.br/ccivil_03/leis/l8078compilado.htm). This applies when the audience includes consumers. Between companies, unfair-competition and civil rules apply (**open**).
- **CONAR:** the 2026 update of the influencer advertising guide has an AI section. CBAP and the guide apply fully whatever the technology, and using AI does not reduce responsibility. CONAR has judged deepfake and AI-misleading cases. ([publicação profissional] Migalhas, https://www.migalhas.com.br/depeso/456124/guia-conar-2026-o-que-todo-influenciador-precisa-saber-agora ; Propmark, https://propmark.com.br/digital/conar-atualiza-guia-de-publicidade-com-influenciadores-e-inclui-regras-sobre-ia/). **Open:** the exact text and date on conar.org.br.
- **Rules:**
  - (a) Every quantitative claim ("reduz 40% do tempo", "atende 24h sem erro") needs a dated evidence file before publication.
  - (b) No claim that the AI "never errs" or "replaces" a regulated professional.
  - (c) Disclose AI-generated people, voices and testimonials.
  - (d) Case studies need the client's written authorization.

### 6.4 Liability for AI agents acting toward the client's customers
- Toward the end customer (a lead or tenant of the imobiliária), the **imobiliária is the supplier**. Its liability for service defects is strict (CDC art. 14). It answers for its agents and representatives (art. 34). Where a component is built into a service, the component's maker and the one who built it in can be jointly liable (art. 25 §2). Doctrine applies these rules to third-party AI. ([norma] CDC ; [publicação profissional] Migalhas on AI hallucinations, https://www.migalhas.com.br/depeso/459409/responsabilidade-civil-pelas-alucinacoes-da-inteligencia-artificial ; Conjur 2025, https://www.conjur.com.br/2025-ago-21/responsabilidade-solidaria-e-irrestrita-na-cadeia-de-consumo-e-os-riscos-a-inovacao//?print=1). No specific chatbot precedent was found (**open**).
- **Practical result:** NoctusAI can be sued **directly and jointly** by the client's customers. The MSA cap only works between NoctusAI and the client; it does not bind the end customer.
- **Rules:**
  - (a) The MSA allocates duties. The client approves the agent's knowledge base, scripts and limits, and NoctusAI operates them. NoctusAI has a right of recourse (*regresso*) for content the client supplied.
  - (b) Agents disclose that they are AI. There is a handoff to a human, and STOP/opt-out (already in the `agents-security` floor).
  - (c) Agents make no binding promises on price, availability or contract terms. Everything is "sujeito a confirmação do corretor".
  - (d) Keep logs of conversations for evidence, within the LGPD retention rules.
  - (e) Get professional liability insurance (E&O / cyber) once there is revenue. Lawyer plus broker decision, **open**.

---

## 7 · Labor and hiring

- **Employee (CLT)** = a natural person giving non-occasional services under subordination and for a salary ([norma] CLT art. 3, https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm). A genuine autônomo, even exclusive and continuous, is not an employee (art. 442-B, Reforma 2017).
- **Pejotização:**
  - The STF **Tema 1389** (ARE 1.532.603, rapporteur Gilmar Mendes) will decide three questions: whether the labor courts can hear fraud claims about civil or commercial service contracts, who has the burden of proof, and whether hiring through a PJ is lawful.
  - The **merits are still undecided** as of late 2026. Cases were suspended in April 2025, and trial and appeal courts were released in June 2026.
  ([publicação profissional]/**open** https://www.jusbrasil.com.br/artigos/pejotizacao-e-o-tema-1389-do-stf-gilmar-mendes-retoma-os-processos-sem-fixar-a-tese-o-que-muda-e-o-que-ainda-esta-em-aberto/6444124266 ; CNI Conexão Trabalho, https://conexaotrabalho.portaldaindustria.com.br/noticias/detalhe/trabalhista/-geral/tema-1389-ministro-do-stf-suspende-execucao-baseada-em-decisao-sobre-pejotizacao/). Verify on portal.stf.jus.br.
- **Rules:**
  - (a) A PJ contractor must really be autonomous: deliverables, no fixed hours, no boss, own tools, freedom to work for others, invoices tied to deliveries. If someone works daily, gets orders and has no autonomy, hire them under CLT.
  - (b) Every contractor contract carries:
    - IP assignment, covering software, which also has the Lei 9.609 art. 4 default, and non-software works, plus a waiver of exercising moral rights where the law allows
    - confidentiality
    - an LGPD operator or sub-operator clause
    - a non-solicit clause; non-competes need a lawyer
  - (c) Re-check the PJ policy as soon as Tema 1389 is decided.
- **Estágio:**
  - the intern must be enrolled in school, sign a three-party commitment term with the school, and do work compatible with the course
  - at most 6h/day and 30h/week for higher-education students
  - at most 2 years with the same company
  - the stipend is mandatory for non-mandatory internships
  - accident insurance is required
  ([norma] Lei 11.788/2008 arts. 3, 9–12, https://www.planalto.gov.br/ccivil_03/_ato2007-2010/2008/lei/l11788.htm; article numbers from my knowledge, **verify**). An internship that fails these requirements becomes an employment relationship.
- **Founders:** pro-labore versus profit distribution is accountant territory.

---

## 8 · Tax–legal boundary with the accountant; anticorruption basics

### 8.1 Who owns what (proposed RACI, open)
| Topic | Legal (agente jurídico) | Accountant (`accountant`) | Licensed human |
|---|---|---|---|
| Company type, contrato social, alterações | **Owns** | Consulted (tax effect) | Lawyer (review) |
| CNAE choice | Co-owns (council exposure, object wording) | Co-owns (Simples annex, Fator R, ISS) | Contador at registration |
| Tax regime, DAS, NFS-e, ISS, IBS/CBS transition | Informed | **Owns** | CRC |
| Contract price clauses, reajuste, tax gross-up, withholding clauses | **Owns** wording | Consulted (retentions, NFS-e) | — |
| Pro-labore vs dividends, vesting tax and social security | Consulted | **Owns** | CRC + lawyer |
| Investment instruments (mútuo conversível, anjo) | **Owns** | Consulted (accounting, IOF/IR) | Lawyer |
| Collections, protest, tax disputes | **Owns** (strategy) | Consulted | Lawyer (court) |
| Certidões negativas | Uses them (tenders, contracts) | **Owns** (regularity) | — |

### 8.2 Anticorruption (Lei 12.846/2013) basics
- **Strict liability**, civil and administrative, of the company for harmful acts against the public administration, Brazilian or foreign, done in its interest or for its benefit (art. 1–2). Administrative fines run from **0.1% to 20% of gross revenue** (art. 6). ([norma] https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2013/lei/l12846.htm; figures from my knowledge, **verify**.)
- Regulation: Decreto 11.129/2022. An integrity program is weighed **in proportion to size, including ME/EPP status** (art. 57 §1). CGU/SMPE Portaria 2.279/2015 governs evaluation for ME/EPP. ([norma] https://www.planalto.gov.br/ccivil_03/_ato2019-2022/2022/decreto/D11129.htm ; [órgão oficial] CGU normativos, https://www.gov.br/cgu/pt-br/assuntos/integridade-privada/materiaisdeorientacao/normativos). Whether Decreto 12.304/2024 changed this is **open**.
- **Rules for a one-person company:**
  - (a) a 1-page integrity policy: no gifts or payments to public agents, hospitality limits, a register of interactions with public bodies
  - (b) clauses in contracts with partners and resellers covering 12.846 compliance and the right to terminate
  - (c) before selling to the public sector or using intermediaries or despachantes, a lawyer's review
  - (d) the Sebrae–CGU "Integridade para Pequenos Negócios" material as the template (**open**, not fetched)

---

## 9 · Hard boundary: what only a lawyer (OAB) can do, and the ethics of an AI "company lawyer"

**Only a registered lawyer can** ([norma] Lei 8.906 arts. 1, 3, 4):
- file and sign petitions
- represent the company in court, with exceptions such as some small-claims situations, which the lawyer confirms (**open**)
- give *consultoria, assessoria e direção jurídicas* as a professional service
- use the title "advogado"
Acts done by non-members in these areas are void (art. 4). On top of this, house policy reserves the final legal opinion on any matter with material risk to a lawyer.

**Ethical and legal limits of an AI agent acting as "the company's lawyer":**
1. **Name:** never "advogado". Use "agente jurídico interno". (art. 3)
2. **Audience:** internal only, to the founder. Never advice to clients, leads or third parties. (art. 1 II; CFOAB Aug 2026)
3. **Output:** research, drafts, checklists, risk flags, registers. Never a signed opinion, never a filing, never a "parecer" sent outward.
4. **Confidentiality:** the agent's material is not covered by attorney-client privilege, because there is no lawyer. Keep sensitive dispute strategy with the outside lawyer (**open**, ask a lawyer).
5. **Transparency:** every answer carries a source tier and "vale para: data/norma". It never states a confident conclusion on contested points (§5.1, §6.4).
6. **No captação:** it never recommends or refers to specific lawyers for a fee.

**Pendências que exigem advogado (OAB): the list shape.** One row per item:
`id · tema · por que exige OAB (norma) · risco se não resolver · prazo/gatilho · status (aberta/com advogado/resolvida) · decisão + data + advogado (nome/OAB nº)`.
Open items for NoctusAI now (proposed):
1. Wording of the object and CNAEs, and the CRA exposure decision (§5.1).
2. Positioning of the legal module and whether a TAC under Res. 16/2026 is advisable (§5.3).
3. Final MSA, SaaS terms, SLA, DPA and liability cap (§3) before the first paid client.
4. Pricing structures near corretagem (§5.2) before any success-fee model.
5. PJ contractor policy and template (§7) before the first contractor.
6. Any investment instrument or vesting (§2.5–2.6).
7. Arbitration versus forum per client tier (§3.11).
8. Any court or administrative proceeding, protest, extrajudicial notice, or reply to a CRA, CRECI, OAB, CRC, ANPD or Procon notice.
9. AGPL or GPL dependencies (§4.4).
10. Insurance (E&O/cyber) coverage reading (§6.4).

---

## 10 · Legal calendar for a new small Brazilian company (NoctusAI)

| When | Obligation | Basis / tier |
|---|---|---|
| Within 30 days of signing any alteração | File at the Junta so effects run back to signature | [norma] Lei 8.934 art. 36 |
| By 30 April (calendar fiscal year) | Annual partners' meeting approving accounts, **if ≥2 partners**. For an SLU, record a written decision of the sole partner. | [norma] CC art. 1.078; SLU application **open** ([publicação profissional] Migalhas, https://www.migalhas.com.br/depeso/363514/reunioes-ou-assembleias-anuais-de-socios-das-sociedades-limitadas) |
| Yearly (Q1) | Check the object and CNAEs against what is sold. Check the administrators' powers and powers of attorney (procurações) that expire | house (open) |
| Weekly | INPI RPI watch, 60-day opposition window | [norma] LPI art. 158 |
| After a trademark grant decision | Pay the grant fee or meet requirements by the deadline. **Check how the 2025 fee table handles this** | **open** (INPI table) |
| Year 9–10 of each mark | Renewal in the last year (+6 months grace with surcharge) | [norma] LPI art. 133 |
| Every 5 years | Proof-of-use file per class (to defend against cancellation) | [norma] LPI art. 143 |
| Major releases / yearly | Software registration at INPI (optional) | [órgão oficial] INPI |
| Per domain expiry | Renew .br and other domains (auto-renew) | [órgão oficial] CGI.br |
| Per e-CNPJ expiry (1–3 years) | Renew the ICP-Brasil certificate. It is needed for INPI software filings and Junta acts | [órgão oficial] INPI |
| Yearly | LGPD: ROPA review, RIPD for AI processing, DPA inventory, encarregado review | owned by `lgpd-privacy-program.md` |
| Per contract anniversary | Reajuste (index), renewal or notice windows, SLA report | contract register |
| Monthly | Regulatory watch: PL 2.338, OAB on AI (Res. 16/2026 and any provimento), STF Tema 1389, ANPD agenda, COFECI | §6, §7 |
| Yearly | Integrity policy re-acknowledgment | §8.2 |
| Contract year 2 of any anjo contract | Redemption window opens | [norma] LC 123 art. 61-A §7 |
| Municipal (varies) | Alvará / licença de funcionamento renewal, TFE | **open** (municipality) |
| Accountant-owned (informed only) | DAS monthly, DEFIS, eSocial/DCTFWeb, certidões (CND) | `accountant` agent |

---

## 11 · Unverified / ask a lawyer

1. Whether management-consulting-type diagnosis sold together with SaaS triggers CRA registration for NoctusAI, given the split case law (TRF3 both ways; no STJ leading case found).
2. The full text of **CFOAB Res. 16/2026**, and whether a future CFOAB provimento on AI changes the limits for a client-facing legal module.
3. The current status of the **COFECI Res. 1.551/2025** suspension, and any COFECI position on AI agents serving imobiliárias.
4. **PL 2.338/2023:** whether the Câmara vote happens in Dec 2026, and the final text.
5. **STF Tema 1389:** merits outcome and the resulting PJ policy.
6. Whether a cap on liability covering **culpa grave** holds in B2B SaaS. No STJ precedent was found.
7. Which **signature providers** satisfy CPC art. 784 §4 "integridade conferida por provedor de assinatura".
8. When a small imobiliária or individual corretor client is a **consumer** under the CDC (mitigated finalism) for NoctusAI's contracts.
9. **INPI 2025 fees:** exact values, ME/EPP discount, and whether the grant fee still exists. The PDF text was scrambled.
10. Whether the **CC art. 1.078** annual meeting applies to an SLU.
11. The exact current **Lei 6.404 art. 294** thresholds for a small S/A after LC 182.
12. The **Lei 12.846 art. 6** fine range and **Lei 11.788** article numbers, cited from knowledge. Re-read on Planalto.
13. **CGSN Anexo XI** (MEI list): confirm on the official source.
14. Copyright status of AI-assisted deliverables. There is no case law, and doctrine leans toward no protection without human authorship.
15. **AGPL/GPL** exposure of the current dependency tree.
16. Privilege and confidentiality of the agent's internal legal analyses if there is litigation.
17. **Joint liability** of NoctusAI toward the client's customers for agent errors (CDC arts. 14, 25 §2, 34). No specific chatbot precedent was found.

---

## 12 · Proposed agent shape

**Recommendation:** do **not** create a second legal agent. **Extend `legal-advisor`** with a "jurídico interno / general counsel" scope and **three new KB docs**. One domain should have one owner, under the house DRY and agent-context rules. Alternatively, if the owner wants a distinct persona ("advogado próprio"), create `general-counsel` with `owns_kb` on the three new docs and composes-with `legal-advisor` and `accountant`. Either way, the persona name must **not** contain "advogado" in any user-facing surface (EOAB art. 3).

New KB docs, under `KB § PATTERNS/legal/`:
- `company-legal-ops.md`: role, registers, cadence, calendar, the OAB pending list, the accountant RACI (§§1, 8.1, 9, 10)
- `corporate-ip-br.md`: company type, contrato social, CNAE, Junta, vesting, LC 182, trademarks, software, AI output, OSS, domains (§§2, 4)
- `regulated-professions-ai.md`: CRA, CRECI, OAB, CRC boundaries, the say/never-say table, PL 2.338, CONAR, AI liability, labor, anticorruption (§§5, 6, 7, 8.2)
- extend `contracts-br.md` with a new **§ B2B SaaS + consulting kit** (§3). Keep e-signature and título executivo where they already are.

**Agent rules (one line each → home doc):**
1. You are the company's internal legal agent, never "advogado". You advise the founder only, never clients or third parties. → `regulated-professions-ai.md` (OAB)
2. Keep four artifacts current: the contract register, the legal calendar, the risk register, and the pendências OAB list. → `company-legal-ops.md`
3. Every decision with legal effect goes onto the pendências OAB list with its basis, risk and trigger. → `company-legal-ops.md`
4. Never propose MEI. One founder = SLU. Revisit the type when a partner or investor arrives. → `corporate-ip-br.md`
5. CNAE and object are a joint call with the accountant. Never make 7020-4/00 the main activity, and write the object as technology. → `corporate-ip-br.md` · `regulated-professions-ai.md`
6. File every alteração at the Junta within 30 days of signature. → `corporate-ip-br.md`
7. Keep a cap table and instrument register from day 1. Every investment instrument needs a lawyer. → `corporate-ip-br.md`
8. Contract kit = MSA + Order Form + SOW + SLA + DPA + AI annex. Every change from the template goes in a deviations table. → `contracts-br.md` (new §)
9. The IP clause is mandatory: platform and configurations stay NoctusAI's, the client gets a license (the Lei 9.609 art. 4 default favours the client). → `contracts-br.md` (new §) · `corporate-ip-br.md`
10. Liability cap = 12 months of fees, carving out dolo, confidentiality, LGPD and IP. Never present a culpa-grave cap as safe. → `contracts-br.md`
11. Forum must be connected to a party or the place of performance (CPC 63). Arbitration in adhesion contracts only with the bold-type or separate-signature form, and only for large contracts. → `contracts-br.md`
12. Collections go dunning → suspension → protest → lawsuit, and keep títulos executivos valid. → `contracts-br.md`
13. File the INPI mark before any public name launch (classes 9/42/35). Watch the RPI weekly. Keep proof of use. → `corporate-ip-br.md`
14. Do not promise copyright in AI output. Protect prompts and workflows by contract and trade secret. → `corporate-ip-br.md`
15. SBOM with licenses. AGPL/GPL goes to the lawyer. Model licenses are checked before paid use. → `corporate-ip-br.md` (composes with `security`)
16. Domains in the company CNPJ, with auto-renew. → `corporate-ip-br.md`
17. Sell the diagnosis as part of tech implantation, never standalone "consultoria em administração" (CRA). → `regulated-professions-ai.md`
18. Never take a share of a real-estate deal. Agents act under the client's CRECI, and a human corretor negotiates. → `regulated-professions-ai.md`
19. The legal module is document automation reviewed by the client's lawyer. No AI legal advice to the public, no lawyer referrals. → `regulated-professions-ai.md`
20. The finance module is "DRE gerencial", never "contabilidade" or "balanço". The accountant signs. → `regulated-professions-ai.md`
21. Check every marketing claim against the say/never-say table and an evidence file (CDC 37/38, CONAR). → `regulated-professions-ai.md` · `consumer-ecommerce.md`
22. PL 2.338 is not law. Design toward its shape and watch it monthly. → `regulated-professions-ai.md`
23. NoctusAI may be jointly liable to the client's customers. AI disclosure, human handoff, no binding promises, logs, a right of recourse in the MSA. → `regulated-professions-ai.md` (composes with `agents-security`)
24. A PJ contractor must be genuinely autonomous. Every contractor contract carries IP, confidentiality and LGPD terms. Re-check after STF Tema 1389. → `regulated-professions-ai.md`
25. Integrity policy plus anticorruption clauses, and a lawyer before any public-sector deal. → `regulated-professions-ai.md`
26. Tax questions route to `accountant` per the RACI. Legal owns the wording, the accountant owns the regime. → `company-legal-ops.md`
27. Run the monthly regulatory watch: PL 2.338, CFOAB AI, STF 1389, ANPD, COFECI. → `company-legal-ops.md`
28. Keep inherited `legal-advisor` rules: tier every claim, primary text first, date-watch, never copy personal data. → `legal-advisor-canon.md`

---

### Source count
74 distinct URLs cited: ~21 [norma] (Planalto/Câmara legin), ~19 [órgão oficial] (CFOAB, INPI, ANPD, DREI, CGU, COFECI, CGI.br, STJ, IBGE, gov.br, Câmara ficha), the rest [publicação profissional]/open (Migalhas, Conjur, Sebrae, ABStartups, law-firm and accounting blogs).
