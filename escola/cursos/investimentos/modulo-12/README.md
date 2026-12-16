# Módulo 12 — Valuation básico

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Parte | 3 · Empresas (AF) |
| Objetivo do módulo | Ao final, o aluno estima o valor de uma empresa por múltiplos e por fluxo de caixa, com premissas justificadas: diferencia preço e valor intrínseco e as abordagens absoluta, relativa e patrimonial; liga juros, inflação e câmbio à receita, à margem e à taxa de desconto, e mapeia um setor (cinco forças, PESTLE); julga se o ROIC acima do custo de capital se sustenta e de onde vem o fosso; calcula P/L, P/VP (e o P/VP justificado dos bancos) e EV/EBITDA sem cair nas armadilhas; calcula Gordon e critica Bazin e Graham; monta a taxa de desconto com dado brasileiro (régua + beta × prêmio; WACC); projeta FCFF com reinvestimento, valor terminal, sensibilidade e DCF reverso; combina três cenários com probabilidades e margem de segurança; e escreve a tese de uma empresa em que cada número cita o arquivo da CVM. |
| Pré-requisito | M1 (1.2, 1.3, 1.4, 1.5), M2 (2.2, 2.4, 2.7), M3 (3.10, a régua), M7 (7.6 P/VP de FII; 7.8 preço justo e Bazin), M9 (9.1–9.6, tese, cenários, Res. CVM 20), M10 (10.3–10.9, demonstrações e indicadores), M11 (11.1, 11.3, 11.5, 11.7). Todos os ponteiros `→` vão para aulas anteriores (conferido por script: 0 problemas). **Nenhum ponteiro para M13 ou depois**; módulos 13 e 17 aparecem só como menção, sem cobrança |
| Aulas | 9 |
| Duração total de narração | ≈ 95,3 min de roteiro (soma das fichas: 1.909 + 1.763 + 1.637 + 1.820 + 1.892 + 2.134 + 1.991 + 1.783 + 1.757 = 16.686 palavras a ~175 palavras/min; sem teto de tempo), mais as pausas de interação |
| Certificação de referência | GRADE: TOP 4 e 4.2 (12.1–12.3) · C-Pro I 1.8.13 (12.1, 12.4, 12.5) · CFG 2 e 6.6 (12.2, 12.6, 12.7) · CNPI (12.3, 12.7) · CFA (12.8) · Res. CVM 20 (12.9) · trilha AF1 (12.2), AF4 (12.3), AF6 (12.4–12.8), AF8 (12.9) de `09-analise-fundamentalista.md` |
| Fontes principais | `05-valuation-e-preco-justo.md` §1–§3, §5–§7 · `09` AF1, AF4, AF6, AF8 · `07` §3, §4, §8, §9 · **CVM Dados Abertos**: DFP 2021, 2022, 2023 e 2025 e ITR 2026 (WEG, CD_CVM 005410; Itaú Unibanco, 019348; Brava Energia), https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ · **B3 COTAHIST** 2025–2026 (WEGE3, ITUB3, ITUB4, BRAV3, BOVA11) · **release 4T25 da WEG** (25/02/2026) · **Damodaran**, prêmio de risco por país (jul/2026) e "What is the riskfree rate?" · **CFA Institute**, leituras de DDM e FCF (2026) · **Livro TOP CVM/APIMEC** (2ª ed., 2025), cap. 4 · **Porter**, HBR jan/2008 · **Morningstar**, Equity Research Methodology (out/2020) · **Buffett**, cartas de 1992 e 2008 · **Res. CVM 20/2021** (via aula 9.6). Tudo lido em 2026-12-15; URLs completas nas fichas de cada aula |
| Fio condutor | a **WEG**, fio de M10 e M11, é avaliada do começo ao fim: preço × patrimônio × lucro (12.1), receita no exterior e câmbio (12.2), ROIC de 32–42% em 2021–2025 (12.3), P/L 31, P/VP 11, EV/EBITDA 22 (12.4), g implícito ≈ g sustentável ≈ 13% e Bazin/Graham (12.5), beta 0,41 e ke 13,7–18% (12.6), DCF de R$ 17,06 por ação e DCF reverso (12.7), três cenários e o que o preço de R$ 47,40 compra (12.8), e a tese de uma página com cada número endereçado (12.9). O **Itaú** traz o P/VP dos bancos (12.4) e a **Brava**, o EV/EBITDA com dívida (12.4). Todos casos de estudo; preço justo é exercício de método, nunca recomendação |
| Exercício do módulo | (`08` §2) o DCF de 3 cenários de uma empresa real, como caso de estudo: taxa (12.6), DCF com sensibilidade e reverso (12.7), três cenários, valor esperado e margem (12.8), múltiplos como segundo método (12.4) e a tese de uma página com endereços (12.9) |
| Caso de estudo por aula | 12.1 WEG (≈ R$ 199 bi; PL dos controladores R$ 17,4 bi; sem crescimento a 15% ≈ R$ 42,5 bi; ≈ 79% do preço é aposta) · 12.2 WEG (externo ≈ 60% da receita de 2025; dólar médio 5,84 → 5,39 no 4T) · 12.3 WEG (ROIC 32,3% → 38,5%; ROIC da empresa 32,5%) · 12.4 WEG, Itaú (P/L 9,9; P/VP 2,18 × justificado 1,73) e Brava (EV/EBITDA 3,4) · 12.5 WEG (provento R$ 0,91; Gordon R$ 9,56; g implícito 12,8%; Bazin R$ 15,17; Graham R$ 11,91) · 12.6 WEG (rf 10,68%; ERP 7,30%; β 0,41; ke 13,7–18%; caso base 15%) · 12.7 WEG (R$ 17,06/ação; 69% no valor terminal; reverso ≈ 27% a.a. por 10 anos) · 12.8 WEG (12,07 · 17,06 · 28,70; valor esperado 18,72; preço máximo 13,11; 47,40 ≈ 12% × 18% por 10 anos) · 12.9 tese da WEG com endereços |
| Próximo módulo | 13 · Câmbio, investir fora e derivativos (pela GRADE) |
| Status | roteiros v1, rascunho (2026-12-15); fase de conteúdo, sem mídia; aguardando o primeiro aluno |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Perguntas no banco | Status do roteiro | Produção |
|---|---|---|---|---|---|---|
| [12.1](aula-12.1-valor-x-preco/roteiro.md) | Valor × preço | preço × valor intrínseco; perpetuidade; três abordagens; PL, liquidação, soma das partes; o que o preço embute | ~10,9 min | 15 | v1 | não produzida |
| [12.2](aula-12.2-economia-e-setor-top-down/roteiro.md) | Economia e setor (top-down) | Selic na dívida, na demanda e na taxa; inflação e câmbio na receita e na margem; cinco forças; PESTLE; onde achar | ~10,1 min | 16 | v1 | não produzida |
| [12.3](aula-12.3-vantagem-competitiva/roteiro.md) | Vantagem competitiva | ROIC × custo de capital; série de ROIC; fontes do fosso; pares, ciclo e definição; crescer que destrói valor | ~9,4 min | 16 | v1 | não produzida |
| [12.4](aula-12.4-multiplos-pl-pvp-ev-ebitda/roteiro.md) | Múltiplos: P/L, P/VP, EV/EBITDA e suas ressalvas | lucro certo e datas; P/VP justificado dos bancos; EV; pares e história; múltiplo como DCF resumido | ~10,4 min | 16 | v1 | não produzida |
| [12.5](aula-12.5-modelos-de-dividendos-gordon-bazin-graham/roteiro.md) | Modelos de dividendos: Gordon, Bazin e Graham | Gordon; g implícito × sustentável; quando explode; Bazin e Graham criticados | ~10,8 min | 16 | v1 | não produzida |
| [12.6](aula-12.6-custo-de-capital-capm-beta-wacc/roteiro.md) | Custo de capital: CAPM, beta e WACC | CAPM; taxa livre em reais da régua; beta (conta e limites); prêmio do Brasil; WACC | ~12,2 min | 16 | v1 | não produzida |
| [12.7](aula-12.7-fluxo-de-caixa-descontado/roteiro.md) | Fluxo de caixa descontado | FCFF × FCFE; NOPAT e reinvestimento; valor terminal; da firma à ação; sensibilidade e DCF reverso | ~11,4 min | 16 | v1 | não produzida |
| [12.8](aula-12.8-cenarios-ponderados-e-margem-de-seguranca/roteiro.md) | Cenários ponderados e margem de segurança | três narrativas; valor esperado; margem e preço máximo; que cenário o preço compra; atualizar | ~10,2 min | 15 | v1 | não produzida |
| [12.9](aula-12.9-a-tese-e-o-relatorio-de-uma-empresa/roteiro.md) | A tese e o relatório de uma empresa | tese de uma página versão empresa; endereço de cada número; fato/interpretação/projeção/opinião; critérios de saída; relatório de terceiros | ~10,0 min | 16 | v1 | não produzida |

Cada aula tem `roteiro.md`, `banco-de-perguntas.md` (mapa em 7 camadas, objetivos, 15 ou 16 perguntas cobrindo os 7 tipos, conferência nos dois sentidos) e `diario-do-aluno.md`. Todas têm Aprofundando A1–A5 e Com a IA (IA1, IA2).

## Termos que o módulo introduz

Preço · valor intrínseco · valuation · perpetuidade · abordagem absoluta, relativa e patrimonial ·
valor de liquidação · soma das partes · PL dos controladores · o que o preço embute · análise
top-down e bottom-up · canais dos juros · câmbio e receita externa · cinco forças de Porter ·
PESTLE · mapa do setor · spread ROIC − custo de capital · fosso (vantagem competitiva) e suas
fontes (intangíveis, custo de troca, efeito de rede, vantagem de custo, escala eficiente) ·
valor criado · múltiplo · P/L · lucro por ação de 12 meses · P/VP · P/VP justificado · EV (valor
da firma) · EV/EBITDA · pares · modelo de Gordon · crescimento implícito · crescimento
sustentável (retenção × ROE) · modelo de dois estágios · preço-teto de Bazin · número de Graham ·
custo de capital · CAPM · taxa livre de risco · default spread · prêmio de risco de mercado e
risco-país · beta · correlação · beta ajustado · WACC · custo da dívida após imposto · FCFF ·
FCFE · NOPAT · reinvestimento · valor terminal · sensibilidade · DCF reverso · cenário ·
narrativa · valor esperado · assimetria · margem de segurança · preço máximo · tese de uma
empresa · motores de valor · endereço de um número · conta derivada · fato, interpretação,
projeção e opinião · critério de saída · iniciação de cobertura.
A definição de cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D2): a trilha de análise fundamentalista (AF1, AF4, AF6, AF8) fica dentro do módulo, como propõe a GRADE.
- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D6): todas as aulas têm "Com a IA" (IA1 o básico; IA2 aprofundando, com os erros típicos da IA nesse nível: multiplicar pela taxa, esquecer o reinvestimento, contar o risco-país duas vezes, usar o PL consolidado, número sem endereço).
- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D7): sem fonte de especialista, todo "Da prática" do módulo é marcado [análise].
- 2026-12-15: **preço justo é exercício de método** com dados públicos datados. Os valores da WEG (R$ 17,06 no DCF base; 12,07 a 28,70 nos cenários) ficam abaixo do preço de R$ 47,40; a aula 12.8 A4 ensina a ler isso como "que história o preço compra" e a desconfiar primeiro das próprias premissas (taxa), nunca como "está cara, venda". Nenhuma aula diz "compre X".
- 2026-12-15: **caso base de 15%** para a taxa de desconto em todo o módulo (12.1–12.3 o usam como referência; 12.6 o calcula: entre 13,7% com o beta medido e 18,0% com beta 1), sempre testado em 13% e 17%.
- 2026-12-15: estratégias (investir "em valor", renda com dividendos, composição de carteira, tese da carteira, política de investimento) são só mencionadas, com ponteiro para o módulo 17, sem cobrança.
- 2026-12-15: todos os números de empresa vêm de fonte primária (CVM, B3, release da própria empresa); todas as contas (múltiplos, beta, ROIC, DCF, cenários) são nossas, marcadas [análise] e refeitas na tela. O DCF está num script reprodutível (rascunho fora do repositório).
- 2026-12-15: a correlação (que a GRADE só ensina em 17.5) é explicada na hora na 12.6 A3, porque o beta depende dela; nada além da conta é cobrado.

## Fatos a conferir antes de gravar

| Fato | Aula | Marca |
|---|---|---|
| Alíquota nominal de IRPJ + CSLL = 34% (herdada da 10.3) | 12.6 A5 | [não verificado] |
| Ajuste de Blume (β ajustado = ⅔ β + ⅓) | 12.6 A3 | [não verificado: Blume (1975) não aberto] |
| Número de Graham: 22,5 = 15 × 1,5, cap. 14 de *O Investidor Inteligente*; fórmula derivada, não escrita por Graham | 12.5 A5 | só Wikipedia (T4); capítulo e redação [não verificado] |
| Redação literal de Graham sobre margem de segurança (cap. 20) | 12.8 | [não verificado], não citada; citada só a carta de 1992 de Buffett, conferida |
| Crescimento nominal da economia "7% a 8%" | 12.5 | [análise], ordem de grandeza |
| Lista das seis palavras do PESTLE | 12.2 A4 | [análise] (a sigla vem do currículo CFA 2027 em `09`) |
| Inflação americana de 2,5% e kd da WEG = CDI + 1% | 12.6 | [exemplo], premissas da conta |
| Beta, correlação e volatilidades da WEGE3 × BOVA11 (2025–2026) | 12.6 | [análise], conta nossa com o COTAHIST; reconferir com a série atualizada |
| Taxa do caso base (15%), cenários, pesos, margem, tabela taxa × crescimento | 12.1–12.9 | [análise], premissas didáticas, não projeção da empresa nem de analista |
| Mercado externo de 2025 e ROIC da empresa (32,5%) | 12.2, 12.3, 12.9 | do release da WEG, fora das demonstrações auditadas |
| Damodaran jul/2026 (ERP 4,20%, CRP 3,10%, spread 1,99%, rf US$ 4,23%) | 12.6 | lido via `05`; reconferir a planilha na atualização de jan/2027 |
| Preços e números da CVM (DFP 2025, ITR 3T26, COTAHIST até 14/12/2026) | todas | lidos em 2026-12-15; reconferir se houver reapresentação ou novo ITR |
| Selic 13,75%, CDI 13,65%, IPCA 12m 4,82% (15/12/2026) | 12.2, 12.6 | reler antes de gravar |
| Exemplos inventados (máquina de R$ 10, Loja, Exporta, Expande, Siderúrgica, empresas A–F) | várias | [exemplo], marcados na tela |

## Lacunas

- Não há conteúdo do caderno destinado ao M12; tudo foi escrito a partir da GRADE, de `05`, `07`, `09` e das fontes primárias.
- A comparação com pares setoriais (12.3, 12.4) ficou como método e exercício: a WEG não tem par direto na B3, e o módulo não traz tabela setorial; o contraste é feito com Itaú e Brava, de propósito "não comparáveis".
- Lucro residual / EVA, soma das partes detalhada e valuation de bancos além do P/VP justificado (`05` §5) ficaram só mencionados.
- Programa vigente do CNPI (Lacuna L9 da GRADE) não foi consultado; o módulo segue o programa de 2015 e o Livro TOP 2025.
- Ponteiros de 12.4–12.7 para 12.1–12.5 foram escritos pelos títulos do plano e conferidos por script depois de todas as aulas prontas (0 problemas).
