# Escola de investimentos + carteiras para alunos — visão e fases

> Projeto pessoal do dono (não é a NoctusAI como controladora; a separação societária é pendência do advogado + contador, `01-veiculo-regulatorio.md` §5). Aberto em 2026-12-15.

## O que o dono quer (palavras dele, resumidas)

- **Fim:** um negócio de investimentos atrelado a uma escola. Os clientes são **só alunos** (formados podem continuar), **selecionados pelo dono**; ninguém "analfabeto de investimentos" na carteira.
- **Várias estratégias** para o cliente escolher: renda/dividendos (mais volátil, paga mais), proteção de patrimônio (estável, talvez dolarizada), outras depois.
- **Primeiro, o dinheiro dele no jogo:** nada é vendido sem ter sido testado e validado com o próprio dinheiro.
- **Carteira 1 (agora):** só **fundos imobiliários**, objetivo **renda mensal isenta de IR** para pessoa física. Ações de empresas vêm depois (pagam em geral trimestralmente).
- **Análise 360°:** métricas, imóveis (onde estão), locatários (quem, recorrência, solidez, risco de saída), vacância, e **as pessoas** por trás (gestão, equipe "da caneta", trajetória, mentalidade).
- **Um agente — o engenheiro de investimentos —**, coach do dono, que consolida todo esse conhecimento e conversa com o dono sobre a carteira, ajudando a decidir (`04-agente-analista.md`).

## Fases (posição do `legal-advisor`, 2026-12-15 — detalhe em `01-veiculo-regulatorio.md`)

| Fase | O quê | Registro CVM |
|---|---|---|
| **1 · Dinheiro próprio** | carteira de FIIs do dono, numa corretora existente; extratos desde o dia 1; **sem divulgar rentabilidade** para vender curso antes do advogado | não precisa |
| **2 · Escola** | ensinar o **método** (critérios, métricas, riscos, exemplos históricos) — nunca "compre X agora" / "copie a minha carteira" | não precisa, se ficar do lado educacional; dono já tira a certificação da fase 3 |
| **3 · Clientes (alunos)** | 1º gestor (Res. CVM 21, carteira administrada por estratégia) · 2º consultor (Res. CVM 19) · 3º analista (Res. CVM 20, carteira-modelo por assinatura) | sim |

**Corretora (CTVM/DTVM) não é o veículo:** autorização BCB + CVM, capital mínimo estimado na casa de R$ 8–17 mi, prazo > 1 ano, e corretora intermedeia ordens de terceiros — não faz curadoria de alunos.

## Documentos deste plano

| Arquivo | Conteúdo | Estado |
|---|---|---|
| `00-visao.md` | este | ✅ |
| `01-veiculo-regulatorio.md` | veículo, linha escola × recomendação, "só alunos", certificações, pendências OAB | ✅ (pesquisa 2026-12-15) |
| `02-metodo-de-analise-fii.md` | o que é bom investimento por estratégia; métricas de FII; isenção; renda mensal; gestão e pessoas; caso MXRF11 | ✅ (pesquisa 2026-12-15) |
| `03-fontes-de-dados.md` | fontes oficiais (CVM, B3, Fundos.NET, BCB) e a arquitetura da nossa base | ✅ (pesquisa 2026-12-15) |
| `04-agente-analista.md` | desenho do **engenheiro de investimentos** (`.claude/agents/engenheiro-de-investimentos.md`) | ✅ v0 |
| `05-valuation-e-preco-justo.md` | valor presente, FCD, modelos de dividendos, Bazin/Graham e limites, valuation de FII tijolo e papel, preço justo por yield exigido (exemplo MXRF11) | ✅ (pesquisa 2026-12-15) |
| `06-tributacao-pf.md` | venda de cotas (DARF, preço médio, prejuízo), giro × sonegação, declaração anual, PF × holding, escola × gestora | ✅ (pesquisa 2026-12-15) |
| `07-tese-de-investimento.md` | o que é tese × política × estratégia × recomendação; pré-mortem, critérios de saída, diário; revisão; tese da carteira; Res. CVM 20; **modelo de uma página** | ✅ (pesquisa 2026-12-15) |
| `08-trilha-do-curso.md` | currículos oficiais comparados; **mapa M0–M17** (proposta a aprovar); M8 ativo sólido; certificações por etapa; princípios de ensino | ⏳ aguarda aprovação do dono |
| `09-analise-fundamentalista.md` | 16 ementas comparadas (CVM/APIMEC, ANBIMA, CFA, USP, UFRGS, Damodaran); núcleo comum; **trilha AF1–AF8** (proposta) | ⏳ aguarda aprovação do dono |
| `10-benchmarks-premio-papel.md` | retrato de 15/12/2026: 16 FIIs de papel, prêmio sobre o CDI líquido, série 2023–2026, faixas por perfil | ✅ (retrato datado) |
| `11-distribuicao-x-resultado.md` | distribuição acima do resultado: regra CVM (semestral e acumulada), como o mercado mede, casos KNIP11 × XPML11, opções de régua | ✅ pesquisa · ⏳ decisão do dono |

**Dados pessoais do dono** (posições, valores, extratos, renda-alvo) **nunca entram no repositório**: ficam em `~/.noctusai/private/investimentos/`.

## Metas e prioridades (dono, 2026-12-15)

- **Marcos de renda mensal:** R$ 100 → 500 → 1.000 → 2.000 → 5.000 → 10.000.
- **Prioridade 1:** a carteira de renda (FIIs). **Prioridade 2:** a didática/escola — o conhecimento estruturado numa trilha temporal (base sólida primeiro), que o engenheiro vai escrevendo em `project-history/investimentos/`.
- **Ambição de longo prazo do dono:** consultoria/recomendação a pessoas (o dono citou CNPI), gerir o dinheiro de clientes e, um dia, uma corretora. Caminho regulatório e certificações: `01-veiculo-regulatorio.md` — atenção: desde 01/12/2026 o **CNPI não vale mais para consultor** (Res. CVM 250/2026); continua o caminho do **analista**. Para consultoria: CGA, CFA III, CFP, C-Pro R/I, CNCI ou EFP; para gestão: CGA (renda fixa, ações, multimercado) ou **CGE (FII, FIDC, FIP, Fiagro)**, ambas depois da CFG; ou CFA III. Trilha sugerida: CPA → C-Pro I; depois CFG → CGE (`08` §4).
