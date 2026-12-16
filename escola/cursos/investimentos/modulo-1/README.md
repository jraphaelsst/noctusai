# Módulo 1 — Juros, inflação e tempo

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Parte | 1 · A base |
| Objetivo do módulo | Ao final, o aluno faz as contas do dinheiro no tempo: calcula juros compostos (VF = VP × (1 + i)ⁿ) e sabe por que 1% ao mês dá 12,68% ao ano; converte taxas entre períodos (mês, ano, dia útil) e diferencia ponto percentual de variação em %; explica a inflação, quem mede o IPCA e como, e a meta de inflação; calcula a taxa real pela fórmula de Fisher, no mesmo período e líquida de imposto; traz valores futuros a valor presente com o custo de oportunidade como taxa (real com real, nominal com nominal), calcula o aporte de uma meta e o valor presente de parcelas; e aplica tudo contra os juros do cartão (rotativo, parcelamento, teto legal) e na escolha entre à vista e parcelado. |
| Pré-requisito | Módulo 0 (a aula 1.1 parte da 0.5; a 1.6 usa 0.3, 0.4 e 0.5) |
| Aulas | 6 |
| Duração total de narração | ≈ 76,5 min de roteiro (soma das fichas: 2.121 + 2.177 + 2.292 + 2.075 + 2.355 + 2.372 = 13.392 palavras a ~175 palavras/min; sem teto de tempo), mais as pausas de interação |
| Certificação de referência | CFA Investment Foundations (valor do dinheiro no tempo) · ANBIMA C-Pro I v1.2, item 1.7 · ANBIMA CPA v1.2, item 1 (IPCA, política monetária) e 1.3.1 (taxa nominal × real), item 3 (finanças pessoais) · BCB, *Caderno de Educação Financeira* (crédito e dívidas; valor do dinheiro no tempo) |
| Fontes principais | caderno `M3-renda-fixa-e-tesouro.md` §0 (juros compostos, IPCA, ponto percentual), §1 (taxa real, caminho de volta, pausa e P1), §1.1 (custo de oportunidade, R$ 696,88, regra de ouro), §3.1 e §5 (PU do Prefixado 2031 em 23 e 26/10/2026) · `05-valuation-e-preco-justo.md` §1, §6 · `02-metodo-de-analise-fii.md` §0 · `08-trilha-do-curso.md` §1, §2, §5 · BCB/SGS séries 432, 433, 4389, 4391, 195, 13522, 22022, 22023 · IBGE, caderno IPCA-INPC de junho/2026 · Decreto 12.079/2024 · Carta Aberta do BCB de 10/07/2025 (Res. CMN 5.141/2024) · B3 (base de 252 dias úteis) · Lei 14.690/2023, art. 28 · Res. CMN 4.549/2017 consolidada com a Res. CMN 5.112/2023 · BCB, Calculadora do Cidadão (Correção de valores; Aplicação com depósitos regulares) · BCB, Relatório Focus (citado sem números). URLs completas e datas de leitura (2026-12-15) na linha "Fontes" de cada ficha |
| Fio condutor | a mesma conta, juro sobre juro, vista de seis lados, cada aula usando a anterior: como o dinheiro cresce (1.1) → como comparar taxas de períodos diferentes e ler mudanças de taxa (1.2) → o que corrói o dinheiro, a inflação (1.3) → juros contra inflação, o ganho de verdade (1.4) → o tempo ao contrário, trazer o futuro para hoje, e a taxa como custo de oportunidade (1.5) → tudo isso contra você, no crédito caro (1.6). A Bia (inventada, do M0) volta em 1.5 com a meta da aula 0.6, agora com juros |
| Exercício do módulo | rotativo do cartão × reserva aplicada em 12 e 120 meses (exercício da aula 1.6, com a planilha mês a mês da 1.1, a conversão da 1.2, a correção pela inflação da 1.3 e o ganho real da 1.4). Dados do aluno, nunca no repositório |
| Caso de estudo por aula | 1.1 CDI mês a mês de 2026 (soma 12,08% × composto 12,77%) · 1.2 Selic 15% → 13,75%, taxa do Prefixado 2031 12,94% → 15,87%, IPCA 12m 4,26% → 4,82% (em pontos e em %) · 1.3 junho de 1994 (47,43% no mês; 4.922,60% em 12 meses) e o IPCA de junho de 2026 por grupo; meta contínua e a carta aberta de 2025 · 1.4 2021 (CDI 4,44% e poupança 2,99% contra IPCA 10,06%: −5,11% e −6,42% reais) e 2015 · 1.5 o PU do Tesouro Prefixado 2031 como valor presente (R$ 603,15 → R$ 542,58) · 1.6 taxas médias do cartão em out/2026 (rotativo 445,99% a.a., parcelado 194,68% a.a.) e o teto da Lei 14.690/2023. Todos como caso, nunca recomendação |
| Próximo módulo | 2 · Risco × retorno e o sistema financeiro |
| Status | roteiros v1, rascunho (2026-12-15); fase de conteúdo, sem mídia; aguardando o primeiro aluno |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Perguntas no banco | Status do roteiro | Produção |
|---|---|---|---|---|---|---|
| [1.1](aula-1.1-juros-simples-e-compostos/roteiro.md) | Juros simples × compostos | juro sobre juro; VF = VP × (1 + i)ⁿ com taxa e prazo na mesma unidade; 12,68%; tempo e taxa; regra do 72; planilha (VF); crenças | ~12,1 min | 16 | v1 | não produzida |
| [1.2](aula-1.2-taxas-equivalentes-e-ponto-percentual/roteiro.md) | Taxas equivalentes e ponto percentual | conversão entre períodos; proporcional × equivalente; base 252 dias úteis; nominal × efetiva; ponto percentual, ponto-base e variação; a matemática das quedas | ~12,4 min | 16 | v1 | não produzida |
| [1.3](aula-1.3-inflacao-e-ipca/roteiro.md) | Inflação e o IPCA | inflação e poder de compra; como o IPCA é feito (IBGE); acumular; inflação por grupo e pessoal; meta contínua; SGS, IBGE e Calculadora do Cidadão | ~13,1 min | 17 | v1 | não produzida |
| [1.4](aula-1.4-taxa-real/roteiro.md) | Taxa real | Fisher e o caminho de volta; mesmo período; realizada × esperada (Focus); o IR sobre a inflação; casos de 2021 e 2015 | ~11,9 min | 16 | v1 | não produzida |
| [1.5](aula-1.5-valor-presente-e-custo-de-oportunidade/roteiro.md) | Valor presente, valor futuro e custo de oportunidade | descontar; custo de oportunidade (risco, prazo, líquida); regra de ouro real × nominal; aporte com juros e VP de parcelas; VP, PGTO e Calculadora do Cidadão | ~13,5 min | 16 | v1 | não produzida |
| [1.6](aula-1.6-juros-contra-voce-cartao-e-credito/roteiro.md) | Juros contra você: cartão rotativo e crédito | rotativo de um ciclo e parcelamento; taxas médias do BCB; o teto legal em detalhe; dívida × reserva em 1, 12 e 120 meses; à vista × parcelado pela taxa implícita | ~13,6 min | 17 | v1 | não produzida |

## Termos que o módulo introduz

juros simples · juros compostos · juro sobre juro · valor presente (VP) · valor futuro (VF) ·
taxa (i) · período (n) · regra do 72 · função VF · taxas equivalentes · taxa proporcional ·
ponto percentual · ponto-base · variação percentual · dia útil (base 252) · taxa nominal (de
contrato) · taxa efetiva · capitalização · inflação · deflação · poder de compra · IPCA · INPC ·
IGP-M · IBGE · média ponderada · POF · impacto (p.p.) · inflação em 12 meses · meta de inflação
· meta contínua · carta aberta · Calculadora do Cidadão · Plano Real · taxa nominal (antes da
inflação) · taxa real · fórmula de Fisher · juro real negativo · taxa real realizada · taxa real
esperada · Relatório Focus · taxa real líquida · capitalizar · descontar · taxa de desconto ·
custo de oportunidade · regra de ouro (real com real) · série de pagamentos · aporte mensal com
juros · valor presente de parcelas · funções VP e PGTO · total da fatura · pagamento mínimo ·
crédito rotativo · parcelamento da fatura · teto do rotativo · encargos financeiros · valor
original da dívida · compra parcelada sem juros · taxa implícita (função TAXA) · taxa média do
Banco Central. A definição de cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D6): todas as aulas têm "Com a IA" (o que pedir e o que a IA erra no tema).
- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D7): sem fonte de especialista, todo "Da prática" do módulo é marcado [análise].
- 2026-12-15: o caderno M3 §0 (juros compostos, IPCA, ponto percentual), §1 (taxa real) e §1.1 (custo de oportunidade) foi trazido inteiro para 1.1, 1.3, 1.2, 1.4 e 1.5, com números, casos e a pausa/P1 do banco do caderno. Os itens "Selic" e "CDI" do §0 ficam para 2.2 e 2.3 (GRADE); aqui aparecem só como menção ("o módulo 2 explica"). A aplicação da taxa real e do custo de oportunidade à régua (NTN-B do dia, CDI líquido × FII) fica em 3.3 e 3.10, como na GRADE.
- 2026-12-15: a aula 1.5 cumpre a promessa da aula 0.6 A2 ("a conta com juros é do módulo 1"): aporte da meta da Bia com juros (R$ 795 × R$ 1.054 sem juros) e a Calculadora do Cidadão.
- 2026-12-15: a palavra "nominal" tem dois usos no módulo (taxa de contrato antes da capitalização, 1.2 A3; taxa antes de descontar a inflação, 1.4 §2); a 1.4 avisa o aluno de frente.
- 2026-12-15: o teto do rotativo é ensinado pelo texto consolidado da Res. CMN 4.549/2017 (com a 5.112/2023) e pela Lei 14.690/2023, art. 28, lidos nesta data; a aula 0.5, que os cita de memória, pode usar a 1.6 como conferência.
- 2026-12-15: estratégia de carteira não aparece no módulo (GRADE v1). O "à vista × parcelado" (1.6 A4) e o "quitar × reserva" são decisões de finanças pessoais, não composição de carteira.
- 2026-12-15 (**decisão do dono**, METODOLOGIA §3): ordem da aula Da prática → Aprofundando → Com a IA (por último, antes do fechamento); o "Com a IA" vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA, com os erros típicos da IA nesse nível), com um assistente genérico e nunca como recomendação de investimento. Durações recontadas; cada banco ganhou uma pergunta de interpretar a saída da IA (→ §7).

## Fatos a conferir antes de gravar

| Fato | Aula | Marca |
|---|---|---|
| Prazo de 4,15 anos implícito no PU do Prefixado 2031 em 23/10/2026 | 1.5 §3 | [conta nossa], coerente com dias úteis; conferir a contagem exata de dias úteis até 01/01/2031 se a tela mostrar a conta |
| Pagamento mínimo da fatura: definição usada ("menor valor aceito sem atraso") | 1.6 A1 | descrição geral, sem norma citada; conferir se houver regra vigente sobre o mínimo |
| Taxas médias do cartão: dados de out/2026 sujeitos a revisão pelo BCB | 1.6 §2, §3, A2 | reler as séries 22022 e 22023 antes de gravar |
| Exemplos inventados (fatura de R$ 2.000; loja; meta da Bia) e o cenário de CDI constante por 10 anos | 1.5, 1.6 | [análise], marcados na tela |

## Lacunas

- Nenhum caso público datado de promessa de "dobrar o dinheiro" (1.1 A3); golpes ficam para o módulo 15.
- Taxas médias de outras modalidades (cheque especial médio, empréstimo pessoal, consignado) não pesquisadas: a 1.6 compara só cartão rotativo e parcelado; o cheque especial fica com o teto de 8% a.m. da aula 0.5.
- Números do Relatório Focus não usados (só a existência e a periodicidade); a 1.4 A3 trabalha com cenários.
