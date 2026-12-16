# Trilha do curso — do zero à carteira (e a ordem em que o engenheiro aprende)

> Pesquisa de 2026-12-15; fontes lidas nessa data. **Proposta para o dono aprovar.** O mesmo mapa serve três coisas: a ordem em que **o dono** estuda, a ordem em que **o engenheiro de investimentos** ganha conhecimento (um módulo concluído = uma camada nova dele), e o **cronograma da escola** (aluno parte de conhecimento zero).

## 1 · Como os currículos oficiais ordenam

| Fonte | Ordem |
|---|---|
| **BCB**, Caderno de Educação Financeira (2ª ed. rev. 2026, T1) https://www.bcb.gov.br/content/cidadaniafinanceira/documentos_cidadania/Cuidando_do_seu_dinheiro_Gestao_de_Financas_Pessoais/caderno_cidadania_financeira.pdf | relação com o dinheiro → orçamento → crédito e dívidas (juros, valor do dinheiro no tempo) → consumo planejado → poupança e investimento (liquidez, risco, rentabilidade) → riscos, seguros, aposentadoria |
| **G20/OCDE INFE**, competências de adultos (2016) https://www.g20.utoronto.ca/2016/Core-Competencies-Framework-Adults.pdf | dinheiro e transações → planejar e gerir → risco e retorno → panorama (regulação, direitos, **golpes**, impostos); três dimensões: conhecimento, comportamento, confiança |
| **ANBIMA CPA** (PD v1.2, 2026) https://anbima.com.br/data/files/6A/52/6F/A1/BED73910B07B2739B82BA2A8/Programa-Detalhado-CPA-ANBIMA.pdf | sistema financeiro e política econômica (Selic, Copom, CDI, IPCA) → produtos (Tesouro, CDB, LCI/LCA, **FII**) → finanças pessoais e suitability → inovação |
| **ANBIMA C-Pro I** (PD v1.2, 2026) https://www.anbima.com.br/data/files/9B/82/78/94/12793910A5947839EA2BA2A8/Programa-Detalhado-C-Pro-I.pdf | produtos 40% (fundos, renda fixa com precificação/duration, ações com LPA, P/L, WACC) → alternativos 15% (**FII: tijolo, papel, FoF, IFIX, P/VP, vacância, inquilinos, alavancagem, high yield × high grade**) → previdência 25% → risco e carteiras 20% (Markowitz, CAPM, alocação, rebalanceamento) |
| **CFA Investment Foundations** (2026) https://www.cfainstitute.org/sites/default/files/docs/programs/investment-foundations-certificate/investment-foundations-certificate-curriculum.pdf | indústria e ética → mercados e ordens → valor do dinheiro no tempo → instrumentos (dívida, ações, derivativos, alternativos) → economia e demonstrações → investidor, risco, desempenho |
| **CFA Level I** (outline 2027) https://www.cfainstitute.org/sites/default/files/2027levelitopicoutline_online.pdf | quant → economia → finanças corporativas → demonstrações → ações → renda fixa → derivativos → alternativos → carteira (vieses) → ética |

**Cadeia de pré-requisitos** [análise]: dinheiro e orçamento → juros compostos, inflação, taxa real → dívida e reserva → liquidez, risco, rentabilidade → **renda fixa/Tesouro (a régua)** → como o mercado funciona → fundos → **FII** → contabilidade → ações → valuation → carteira → comportamento. Regulação, golpe e imposto entram em pequenas doses em cada etapa. Damodaran exige contabilidade e estatística **antes** de valuation (syllabus: https://pages.stern.nyu.edu/~adamodar/pdfiles/eqnotes/eqsyllspr25.pdf).

## 2 · Mapa de módulos proposto (M0–M17)

| Mód. | Tema | O aluno sai sabendo… | Pré-req. | Exercício | Checagem | Cobre |
|---|---|---|---|---|---|---|
| **M0** | Dinheiro e você | distinguir necessidade × desejo; montar orçamento; calcular reserva de emergência; priorizar dívidas | — | orçamento real de 1 mês + meta de reserva | planilha + quiz (≥ 80%) | CPA 3; BCB M1–M3 |
| **M1** | Juros, inflação e tempo | calcular juros compostos, taxa real, equivalência; VP × VF | M0 | cartão rotativo × reserva aplicada em 12 e 120 meses | 5 problemas novos sem o exemplo à vista | CFA IF; C-Pro I 1.7 |
| **M2** | Risco × retorno e o sistema financeiro | explicar Selic, Copom, CDI, FGC; juros × preço de ativos; tipos de risco | M1 | ler a ata do Copom e prever efeito no CDB e no Tesouro | pergunta "por quê?" com rubrica | CPA 1 |
| **M3** | Renda fixa e Tesouro — **a régua** | comparar Selic, Prefixado, IPCA+; marcação a mercado; rendimento líquido | M1–M2 | achar a taxa real da NTN-B do dia (dado oficial) e usá-la como custo de oportunidade | prever o preço do título em 3 cenários | CPA 2; C-Pro I 1.7 |
| **M4** | Como o mercado funciona | B3, corretora, custódia, liquidação; ordem a mercado × limitada; ler extrato | M2 | simular ordem limitada; conferir na área do investidor B3 | checklist + caso de golpe | C-Pro I 1.12; OCDE D |
| **M5** | Fundos: a estrutura | cota, administrador, gestor, taxas, assembleia; ler regulamento | M4 | achar regulamento e informe de um fundo real | mapa "quem faz o quê" | CPA 2; C-Pro I 1.1–1.2 |
| **M6** | FII I — o que é | classificar tijolo/papel/FoF/híbrido; origem da renda; tributação; **por que é renda variável** | M5, M3 | classificar 10 FIIs reais | refutar por escrito "FII é renda fixa" | C-Pro I 2.6 |
| **M7** | FII II — métricas e fontes | DY, P/VP, vacância física × financeira, alavancagem; recorrente × não recorrente; ler relatório gerencial | M6 | DY "real" (recorrente) × DY "de tela" de 1 FII | exemplo resolvido → gêmeo → novo | C-Pro I 2.6.9–2.6.22 |
| **M8** | **O que é um ativo sólido** | diferenciar solidez × yield alto; aplicar checklist de qualidade | M7 | comparar um FII "DY 14%" com um "DY 9%" pelo checklist | tese de 1 página: "sólido porque…, o risco é…" | C-Pro I 2.6 |
| **M9** | Carteira de renda com FII | renda-alvo; diversificar por segmento, gestor e indexador; reinvestimento; benchmark | M3, M7, M8 | carteira-modelo didática com pesos e regra de reinvestimento | rubrica (sem nomes recomendados) | C-Pro I 2.6, 4.4 |
| **M10** | Política de investimento e tese | redigir política própria; formular tese com critérios de saída | M9 | escrever a própria política (`07`) | política com 8 campos | C-Pro I 4.7–4.8 |
| **M11** | Contabilidade para investidor | ler DRE, balanço, fluxo de caixa; achar receita, lucro, dívida, caixa | M1 | extrair 5 números do ITR/DFP | caso com demonstrações reais | CFA IF 4; L1 FSA |
| **M12** | Ações | ON/PN/units, dividendos × JCP, governança (Novo Mercado), índices | M4, M11 | comparar política de proventos de 2 empresas | quiz + explicação | C-Pro I 1.8 |
| **M13** | Valuation básico | LPA, P/L, VP; DCF simples e Gordon; múltiplos com ressalvas | M11–M12, M1 | DCF de 3 cenários de uma empresa real | planilha com premissas justificadas | C-Pro I 1.8.13; Damodaran |
| **M14** | Estratégias | renda × proteção (hedge, opção como seguro) × dolarização (BDR, ETF, câmbio) | M9, M12 | efeito de 20% dolarizado numa queda do real | trade-offs num caso novo | C-Pro I 1.9; CGA |
| **M15** | Construção e rebalanceamento | retorno e risco de 2–3 ativos; rebalancear por calendário × por faixa | M9, M14 | rebalancear carteira histórica com dados reais | executar a regra sem consulta | C-Pro I 4 |
| **M16** | Comportamento e vieses | reconhecer ancoragem, aversão à perda, excesso de confiança, manada nas próprias decisões | M9 (reforço em todos) | **diário de decisões de 30 dias** | 5 vinhetas | CFA L1 |
| **M17** | Regulação, ética e golpes | analista × consultor × assessor; reconhecer golpe; onde denunciar | M4 (introduzido cedo) | checar registro de um "influencer" na CVM | caso de golpe | CPA 1.4; C-Pro I 1.6 |

**Decisão do dono (2026-12-15):** o curso tem uma **trilha de Análise Fundamentalista** própria (números e fundamentos — inclui hoje M7, M8, M11, M13) e, separado, um **módulo de Análise Técnica** (gráficos). **Prioridade agora: fundamentos.** A técnica fica para depois (ponteiro: certificação CNPI-T da APIMEC). Ementas de referência de análise fundamentalista em pesquisa → vira `09-analise-fundamentalista.md` e reordena este mapa.

**Modo de trabalho (dono, 2026-12-15):** **carteira primeiro; o curso é construído em paralelo** — cada conversa sobre a carteira alimenta na hora a aula do módulo correspondente em `escola/cursos/investimentos/modulo-<n>/`.

**Aulas escritas:** o caderno (M3 · M6 · M7 · M8) foi absorvido pelo curso em módulo → aulas em 2026-12-15 (`escola/cursos/investimentos/`, grade em `GRADE.md`); o original está arquivado em `project-history/investimentos/arquivo/caderno-2026-12-15/`.

**Onde estamos:** o que estudamos hoje com o MXRF11 já é material de **M6–M8** e da tese (**M10**) — o dono pulou para a prática por causa da carteira. Os módulos anteriores (M0–M5) precisam ser cobertos para a escola e para o engenheiro ter a base completa.

## 3 · M8 — "o que é um ativo sólido" (material de partida)

- **FII — o que a ANBIMA (C-Pro I 2.6) manda olhar:** governança, transparência e gestão · vacância, inquilinos, contratos · qualidade e localização dos imóveis · tamanho do patrimônio · diversificação · indexadores · alavancagem · taxas · high yield × high grade × middle risk · liquidez diária.
- **Armadilha do DY alto** (Capital Aberto, 11/06/2026, T3/T4: https://capitalaberto.com.br/canais/fiis-e-a-armadilha-do-dividend-yield-quando-o-rendimento-esconde-a-deterioracao/): o DY sobe sozinho quando o preço cai por risco percebido; distribuição alta pode vir de venda de ativo, ganho extraordinário ou amortização (devolução de capital). Olhar **FFO yield**, vacância e inadimplência, devedor e garantias.
- **Checklist didático para FII** [análise, base para a definição do dono]: (1) a renda é recorrente (FFO ≥ distribuição)? (2) risco de inquilino/devedor concentrado? (3) contratos longos/típicos? garantias fortes? (4) vacância em tendência? (5) alavancagem cabe no caixa? (6) gestor com histórico e alinhamento? taxas razoáveis? (7) o ativo seria alugável/recuperável num cenário ruim? (8) o prêmio sobre o Tesouro IPCA+ é prêmio ou sinal de problema?
- **Empresa (para M13):** retorno sobre o capital acima do custo (ROIC > WACC, sustentado) · dívida compatível com o caixa · lucro que vira caixa · governança e tag along · vantagem competitiva durável (intangíveis, custo de troca, efeito de rede, custo, escala — metodologia Morningstar, T3 comercial, sinal) · dividendo coberto pelo lucro recorrente.

## 4 · Certificações por etapa (correção importante)

Edital ANBIMA dez/2026 (T1): https://www.anbima.com.br/data/files/98/96/A6/10/9C24C910CF6A83C9F82BA2A8/Edital-dos-Exames-de-Certificacao-Profissional-Anbima.pdf

| Etapa | Certificação |
|---|---|
| M0–M6 | **CPA** — pré-requisito da C-Pro I e da C-Pro R |
| M3, M5–M9, M12–M15, M17 | **C-Pro I** (exige a CPA antes). Falta na escola um módulo de **previdência** (PGBL/VGBL, 25% da prova) |
| M1, M11, M13, M15 | **CFG** → depois **CGA** (gestão de renda fixa, ações, multimercado, carteiras) **ou CGE** (gestão de **FII**, FIDC, FIP, Fiagro) |
| Base internacional | CFA Investment Foundations; CFA Level I |

🔴 **A CGA não é a certificação de gestão de FII** — para gerir FII é **CFG → CGE**. Para o caminho de consultor (Res. CVM 250/2026, `01` §3), C-Pro I continua a opção ligada a "carteiras recomendadas". Trilha que encaixa no que o dono quer fazer primeiro: **CPA → C-Pro I**; para gerir dinheiro de FII depois: **CFG → CGE**.

## 5 · Princípios de ensino para quem parte do zero

1. **Passos pequenos, um conceito por vez**: exemplo resolvido → prática guiada → checagem → prática independente; mirar **~80% de acerto** (Rosenshine, *American Educator* 2012, T3: https://www.aft.org/sites/default/files/Rosenshine.pdf).
2. **Espaçar o estudo, alternar exemplo resolvido e exercício, ligar o abstrato ao dado real, quiz de recuperação, perguntas "por quê?"** — as duas últimas com evidência forte (IES/WWC 2007, T2: https://ies.ed.gov/ncee/wwc/PracticeGuide/1).
3. **Ensinar perto da decisão** ("momento de uso"): o efeito depende de intensidade e de proximidade da decisão (Kaiser & Menkhoff 2017, meta-análise de 126 estudos, T2: https://econpapers.repec.org/RePEc:oup:wbecrv:v:31:y:2017:i:3:p:611-630.).
4. **O efeito decai** — desprezível após ~20 meses sem reforço → revisão espaçada e ensino na hora (Fernandes, Lynch & Netemeyer 2014, T2: https://pubsonline.informs.org/doi/fpi/10.1287/mnsc.2013.1849).
5. **Três dimensões da OCDE:** conhecimento, comportamento e confiança — não só conteúdo.
6. **Atacar as crenças erradas de frente**, com refutação e caso real: "DY alto = bom" · "FII é renda fixa" · "Tesouro não perde" (marcação a mercado) · [análise, falta fonte própria] "P/VP < 1 = barato" · "muitos ativos = diversificado" · "rendimento isento = sem imposto nenhum" · "rentabilidade passada garante a futura" · "poupança é o porto seguro".

7. **Só se cobra o que foi ensinado** (decisão do dono, 2026-12-15; regra geral em `escola/METODOLOGIA.md` §2). Toda pergunta de checagem, exercício ou prova leva o ponteiro da seção que a ensina (`→ §2`, `→ M6 §6`), inclusive o **como fazer** (achar o documento, fazer a conta). As colunas "Exercício" e "Checagem" da tabela acima são planos: cada uma só vale depois que o conteúdo correspondente estiver escrito no caderno.

## 6 · Linha regulatória da escola

Ensina **método** (critério, cálculo, leitura de documento, montar a própria política); **nunca** "compre X" (Ofício-Circular CVM/SIN 13/2020, `01`). Ativo real só como **caso de estudo**; carteira-modelo do M9 sem nomes recomendados; o engenheiro segue a mesma regra com terceiros.

## 7 · Em aberto

1. PD vigente da CGA (último aberto é de 2022; o edital 2026 diz CFG obrigatória) — confirmar em anbimaedu.com.br.
2. Módulo extra de previdência (M18) se o dono for prestar C-Pro I.
3. B3 Educação: catálogo sem trilha ordenada; horário de pregão e ciclo de liquidação não verificados.
4. ENEF/AEF-Brasil não consultados; Livro TOP de Análise (CVM/APIMEC) com sumário não extraído.
5. Crenças erradas marcadas [análise] precisam de fonte antes de virar aula.
