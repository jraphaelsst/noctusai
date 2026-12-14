# Modelos de projeto NoctusAI: mapa das etapas E0–E12

> **O que é:** os modelos que faltavam na metodologia de especificação de projeto, mais o mapa que diz, para cada etapa, qual modelo usar ou que skill, agente ou documento já a cobre.
> **Origem:** `project-history/plans/modelo-de-negocio/metodologia-especificacao-proposta.md` (§1 etapas, §3 dossiê, §4 lacunas, §5 recomendação). Aprovada pelo owner em 11/12/2026. Está na branch `feat/business-model-v0` até ela entrar no `dev`.
> **Versão:** v0.1, 11/12/2026, depois do primeiro piloto (`project-history/plans/noctus-gestao-propria/dossie.md`).
> **Regra de vida:** são modelos e ainda não há skill. A skill `noc-project-spec` só nasce quando o segundo projeto repetir o caminho (metodologia §5.1). Cada piloto devolve o que faltou na seção "Lições do piloto" do dossiê, e os modelos mudam a partir dela.

---

## 1. Como começar um projeto

1. **Escolha o id:** `<ORG>-P<nn>`, por exemplo `NOC-P01`. O número é sequencial dentro da organização.
2. **Escolha a pasta:**
   - projeto interno da NoctusAI: `project-history/plans/<projeto>/`, no repositório;
   - One e clientes: a pasta privada da organização, em `~/.noctusai/private/`, fora do git. O caminho exato ainda está em aberto (lacuna L9, pergunta Q6 do playbook). Não abra dossiê de cliente antes dessa decisão.
3. **Copie o dossiê:** `cp project-history/templates/projeto/dossie.md <pasta>/dossie.md`. Preencha o cabeçalho e a tabela de etapas.
4. **Marque as etapas que não se aplicam como `pulada`, com o motivo.** Projeto interno (NoctusAI ou One) entra direto em E4; E0–E3 ficam `pulada`. E8 fica `pulada` se E5 não marcou nenhum "difícil".
5. **A cada etapa, copie o modelo dela para a mesma pasta** (por exemplo `E4-abertura.md`), ou abra a skill ou o agente que a cobre. Registre o caminho do artefato na linha da etapa no dossiê.
6. **Só feche uma etapa quando o portão estiver todo marcado.** Então atualize status, data e quem aprovou no dossiê. A etapa seguinte só começa depois disso.
7. **Todo pedido novo do cliente entra pelo `mudanca-de-escopo.md`.** Nunca entra direto no backlog.

**Abertura retroativa (projeto que já começou).** Se já existe spec, auditoria ou código quando o dossiê é aberto: preencha as etapas que já aconteceram com os artefatos reais; marque E4 como `em andamento (retroativa)`; registre as decisões e mudanças passadas com a fonte de cada uma. **Feche E4 antes de E7** (contrato): é o último ponto em que o escopo ainda é barato de mudar.

## 2. O mapa

| # | Etapa | Modelo ou quem já cobre | Responsável | Portão de saída |
|---|---|---|---|---|
| E0 | Entrada e qualificação | playbook §2–3 (`project-history/plans/modelo-de-negocio/playbook-diagnostico-gratuito.md`); card do funil no Core | owner | lead passa nos critérios do playbook §3; decisor confirmou presença |
| E1 | Diagnóstico (a reunião) | `project-history/plans/modelo-de-negocio/roteiro-reuniao-diagnostico.md`; `noctus.transcription.transcribe` | owner | transcrição conferida e mascarada; consentimento registrado; data da proposta marcada |
| E2 | Análise e números | agente `consultor-de-erp` (ficha do achado, fit-gap, linha de base); playbook §4.2 | `consultor-de-erp` | todo número tem fonte; todo 🔴 virou pergunta; a proposta tem dado para preço e prazo |
| E3 | Proposta e fechamento | playbook §5.2 (modelo de proposta) e §6 (preço); agente `implantador` | `implantador` rascunha; owner apresenta | proposta aceita, ou perda com `motivo_perda_codigo` |
| E4 | Abertura do projeto | **`E4-abertura.md`** (este diretório) | tech-lead abre; owner assina | escopo assinado; usuários-chave nomeados; regras de mudança aceitas |
| E5 | Descoberta completa e requisitos | skill `noc-operation-discovery` (passos 1–5); agente `consultor-de-erp` (fases 0–2); agente `product-manager` (spec: jobs, histórias, critérios de aceite, métrica); `KNOWLEDGE-BASE/CONTEXT/PATTERNS/product/product-management-canon.md` | `consultor-de-erp` + `product-manager` | nenhum critério de aceite com 🔴; todo RNF com número; TO-BE confirmado pelo dono do processo; conjunto rotulado aprovado pelo owner |
| E6 | Estrutura, entidades e eventos | agente `product-architect` (tabela de alocação) + **`E6-entidades-estados-eventos.md`** | `product-architect`; `architect` ratifica | toda função tem casa; toda mudança de estado tem evento; a métrica de E5 sai de eventos nomeados |
| E7 | Contrato | skill `noc-contract-first`; `noctus.dev.ac_matrix` | tech-lead | contrato colado nos briefs de back e front; cada critério de aceite aponta para o teste que o prova |
| E8 | Desenho técnico (só se houver "difícil") | `KNOWLEDGE-BASE/CONTEXT/PATTERNS/architect/system-design-process.md` §1 passos 8–13 e §1.2; `system-design-casebook.md` | `architect` | cada RNF difícil aguenta o valor extremo; passe de falhas respondido; custo mensal estimado; ADR |
| E9 | Construção | skills `noc-verify-seed`, `noc-self-branch`, `noc-branch-dispatch`, `noc-organ-consume-check`, `noc-cache-writes`, `noc-wiring-audit`, `ui-ux-rules`; `KNOWLEDGE-BASE/CONTEXT/PATTERNS/frontend/work-screen-standard.md` | engenheiros; tech-lead integra pela fila de merge | fatia em produção; passa no conjunto rotulado da parte que cobre; `noc-wiring-audit` limpo; testes citam os CA |
| E10 | Testes e homologação | **`E10-testes-homologacao.md`**; `consultor-de-erp` fase 4; skill `noc-iterate` para agentes de IA | `consultor-de-erp` prepara; usuários-chave executam; owner colhe o aceite | aceite assinado; nenhum defeito que bloqueia o uso real |
| E11 | Go-live e adoção | **`E11-go-live.md`**; `consultor-de-erp` fases 3b, 5, 6, 7; agente `implantador` (kit de adoção, fase 4 do `noc-operation-discovery`); skill `noc-ship` | owner decide o go; `implantador` (adoção); steward (deploy) | go aprovado pelo owner; primeira semana vigiada; adoção revista toda semana até estabilizar |
| E12 | Medição e melhoria | agente `product-analyst` (veredito); campo `resultado` da ficha do achado; `noctus.dev.decision_log` | `product-analyst` + `consultor-de-erp` | veredito escrito (atingiu, não atingiu, inconclusivo) contra a linha de base de E2 |
| — | Pedido de mudança (E4–E11) | **`mudanca-de-escopo.md`**; agente `legal-advisor` para o aditivo | owner decide; `product-manager` mede o impacto | pedido registrado com trade-off escolhido e assinado |

**Ordem.** E0→E4 é o funil comercial, só com cliente. E5→E8 é a especificação; E6 e E7 podem correr juntas depois de E5. E10 depende do conjunto rotulado de E5. E12 depende da linha de base de E2 (no projeto interno, da linha de base do registro de achados).

## 3. Os arquivos deste diretório

| Arquivo | Para que serve |
|---|---|
| `dossie.md` | a espinha do projeto: em que etapa está, as decisões, as perguntas abertas, as mudanças e o rastreio do requisito até a métrica |
| `E4-abertura.md` | termo de abertura: escopo assinado, linha de base, equipe, calendário, riscos |
| `E6-entidades-estados-eventos.md` | entidades, máquinas de estado, eventos com nome de intenção (EOA) e as métricas que cada evento permite |
| `E10-testes-homologacao.md` | plano de testes por critério de aceite, roteiro de aceite do cliente, termo de aceite |
| `E11-go-live.md` | checklist de go-live: dados, acessos, treino e adoção, volta atrás, vigia da primeira semana |
| `mudanca-de-escopo.md` | pedido de mudança do cliente, com o protocolo de trade-off |

## 4. Regras para quem preenche

- **Adjetivo vira número.** "Rápido", "muitos" e "seguro" só entram com número, data e fonte. Sem número, vira pergunta.
- **Marcas:** 🟢 confirmado (arquivo citado ou "owner disse") · 🟡 proposta ou inferência · 🔴 lacuna.
- **Sem dado de cliente no repositório.** Pessoas aparecem por papel, nunca por nome. Dossiê de cliente fica na pasta privada.
- **Aponte, não copie.** O dossiê guarda o caminho do artefato; o conteúdo fica no artefato.
- **Decisões e mudanças só se acrescentam.** Uma decisão revista ganha uma linha nova que cita a antiga.

## 5. O que ainda falta (destino nomeado)

| Lacuna da metodologia | Situação | Destino |
|---|---|---|
| L3: bloco `volumes` em E2 e tabela RNF em E5 | não feito aqui | acrescentar ao modelo de spec do `product-manager` e à checklist do playbook §4.2 quando `feat/business-model-v0` entrar no `dev`; enquanto isso, o dossiê tem uma tabela RNF provisória no rastreio |
| L6: evento `go_live` no funil do Core | decisão M4 do owner | tech-lead, ao abrir a fatia do funil |
| L8: portões conferidos por ferramenta | não feito, de propósito | só se a ordem das etapas for quebrada de novo; avaliar com `tooling-engineer` |
| L9: caminho da pasta privada | em aberto | pergunta Q6 do playbook |
| L10: `consultor-de-erp` e `implantador` fora do `dev` | estão em `origin/feat/consultor-de-erp-agent` | integrar antes do piloto com a One |
