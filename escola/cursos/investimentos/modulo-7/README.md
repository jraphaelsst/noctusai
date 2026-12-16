# Módulo 7 — FII II: métricas e documentos

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Parte | 2 · Analisar um FII |
| Objetivo do módulo | Ao final, o aluno olha os números de um FII e diz de onde vem a renda, se ela vai continuar e se o preço paga o risco (GRADE). Acha cada número no relatório gerencial, no informe mensal e trimestral, nas demonstrações financeiras e no aviso; calcula o DY (soma simples e composta) e o DY recorrente; separa resultado de distribuição (caixa × competência, regra dos 95% semestral e acumulada) e mede payout de 12 meses e meses de fôlego; calcula e critica o P/VP; calcula o prêmio sobre o CDI líquido sempre na mesma conta e o preço justo de um FII de papel; lê uma carteira de CRIs (indexador, spread, LTV, maior devedor, aquisição × marcação, duration); calcula vacâncias e inadimplência, NOI, cap rate e preço por m²; acha e mede a dívida do fundo; explica o que o ciclo de juros faz com papel e tijolo; e interpreta uma queda de cota com as três conferências. |
| Pré-requisito | Módulo 1 (taxas equivalentes e pontos-base → aula 1.2; taxa real → aula 1.4; valor presente e custo de oportunidade → aula 1.5), módulo 2 (Selic → aula 2.2; juros sobem, preço cai → aula 2.4), módulo 3 (marcação → aula 3.6; duration → aula 3.7; a régua → aula 3.10) e módulo 6 inteiro (tipos de FII → 6.3, segmentos → 6.4, contratos → 6.5, aviso e regra dos 95% → 6.6, rendimento × amortização → 6.7, imposto → 6.9, IFIX e prêmio → 6.11, documentos no Fundos.NET → 6.12) |
| Aulas | 14 (GRADE D3: mantida com a 7.13 vinda da antiga 9.4) |
| Duração total de narração | ≈ 148,8 min de roteiro (soma das fichas: 1.795 + 1.647 + 1.770 + 1.846 + 1.887 + 1.765 + 1.922 + 1.701 + 1.934 + 1.888 + 2.020 + 2.031 + 1.999 + 1.832 = 26.037 palavras a ~175 palavras/min; sem teto de tempo), mais as pausas de interação |
| Certificação de referência | ANBIMA C-Pro I v1.2, itens 2.6.9–2.6.22 (indicadores de FII, P/VP, vacância, indexadores, high grade × high yield, alavancagem); CGE 1.3 (cap rate) em parte; trilha AF7 (Fundamentos de FII) |
| Fontes principais | Caderno `M7-metricas-de-fii.md` (todo) · `02-metodo-de-analise-fii.md` §2–§6, §9 · `03-fontes-de-dados.md` §2 · `05-valuation-e-preco-justo.md` §3–§4 · `10-benchmarks-premio-papel.md` · `11-distribuicao-x-resultado.md` · **Lei 8.668/1993** (arts. 10 e 12) · **Res. CVM 175** Anexo III (arts. 4º, 36, 40) e Suplementos I, J, K · **OC CVM/SIN/SNC 1/2014**, **OC-Conjunto 3/2024** · **Fundos.NET**: relatórios gerenciais MXRF11 out/2026 (id 1399950) e HGLG11 nov/2026 (id 1407904), aviso MXRF11 (id 1365016) · **CVM Dados Abertos**: informes mensal e trimestral FII 2026 · **B3** COTAHIST 2026 · **Tesouro Transparente** (taxas do Tesouro) · **BCB SGS** 432, 4389, 12, 13522 · Bora Investir (07/07/2026; 27/05/2024; 14/06/2024; 03/06/2026; 21/04/2026) · InfoMoney (Forte Securitizadora/Gramado Parks, 29/03/2023) · Seu Dinheiro (XPML11, 23/11/2026). URLs completas e datas de leitura (2026-12-15) na linha "Fontes" de cada ficha |
| Fio condutor | primeiro os documentos (7.1), depois a renda: quanto paga (7.2), quanto disso se repete (7.3), quanto o fundo de fato ganhou (7.4) e quanto tempo a reserva aguenta (7.5) → depois o preço: contra o patrimônio (7.6), contra a régua (7.7) e o preço justo (7.8) → depois o que há dentro: papel (7.9), tijolo (7.10–7.11) e a dívida (7.12) → por fim, o mundo lá fora: o ciclo de juros (7.13) e uma queda de verdade lida com método (7.14). O MXRF11 atravessa o módulo como caso de estudo (relatório de out/2026, ganho de capital, reserva, P/VP, prêmio, preço justo, carteira de CRIs, queda de out–dez/2026); KNIP11 × XPML11 (régua), HGLG11 (vacância, preço por m², dívida), KNCR11/KNIP11/KNRI11 (ciclo) e Gramado Parks (crédito) onde a aula pede contraste. Todos como caso, nunca recomendação |
| Exercício do módulo | (GRADE, `08` §2) parte 1, na aula 7.3: DY recorrente × DY de tela de 1 FII, comparados com o CDI líquido na mesma conta; parte 2, na aula 7.14: a ficha completa de um FII (o exercício de 7 passos do caderno, ampliado para 10 com dívida, ciclo de juros e a leitura de uma queda), cada passo apontando a aula que o ensina |
| Caso de estudo por aula | 7.1 relatório MXRF11 out/2026 (31 páginas) com informe e aviso · 7.2 R$ 0,095 em três preços e duas contas · 7.3 ganho de capital de R$ 3,7 mi em out/2026 (≈ R$ 0,091 recorrente × 0,095 pago) · 7.4 MXRF11 jul–out/2026: R$ 213,8 mi distribuídos × 207,3 mi de resultado · 7.5 KNIP11 × XPML11 · 7.6 VP R$ 9,16, P/VP 0,97 → 0,93; IFIX 0,86 · 7.7 prêmio +1,8 (simples) × +2,6 (composto); Gramado Parks 2023 · 7.8 tabela de preço justo (R$ 9,83 a 7,81) · 7.9 o MXRF11 em números e a tabela de sensibilidade · 7.10 HGLG11 nov/2026: vacância física 2,9% × financeira 4,2% · 7.11 HGLG11: R$ 3.306/m² e aluguel de R$ 28,9/m² · 7.12 HGLG11: obrigações por securitização de R$ 658 mi para R$ 1.157 mi (out/2026); MXRF11 sem despesa financeira · 7.13 26/10/2026: KNCR11 −1,2%, KNIP11 −6,1%, HGLG11 −5,0%, KNRI11 −5,5% · 7.14 MXRF11 de 23/10 a 14/12/2026, −9,4% contra −12,7% dos pares de papel |
| Próximo módulo | 8 · O que é um ativo sólido |
| Status | roteiros v1, rascunho (2026-12-15); fase de conteúdo, sem mídia; aguardando o primeiro aluno |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Perguntas no banco | Status do roteiro | Produção |
|---|---|---|---|---|---|---|
| [7.1](aula-7.1-os-documentos-do-fii/roteiro.md) | Os documentos do FII: relatório gerencial, informes e aviso | o relatório seção por seção; documentos oficiais e prazos (art. 36); notas de rodapé; yield da capa; leitura de 5 minutos | ~10,3 min | 15 | v1 | não produzida |
| [7.2](aula-7.2-dividend-yield/roteiro.md) | Dividend yield: a conta e por que engana | os 12 proventos; soma simples × composta; DY sobe quando o preço cai; passado × projetado | ~9,4 min | 15 | v1 | não produzida |
| [7.3](aula-7.3-renda-recorrente-x-nao-recorrente/roteiro.md) | Renda recorrente × não recorrente | tipos de renda que não se repetem (venda, multa, RMG); DY de tela × recorrente; versão do gestor × leitura conservadora; exercício do módulo, parte 1 | ~10,1 min | 15 | v1 | não produzida |
| [7.4](aula-7.4-resultado-x-distribuicao-a-regra-dos-95/roteiro.md) | Resultado × distribuição: a regra dos 95% | caixa × competência; semestre e acumulado (OC 3/2024); vedado adiantar; ler o resultado; "pagar mais não é melhor?" | ~10,5 min | 16 | v1 | não produzida |
| [7.5](aula-7.5-a-regua-tempo-reserva-distribuicao/roteiro.md) | A régua tempo × reserva × distribuição | meses de fôlego; payout de 12 meses sobre o recorrente; cíclico × estrutural; as três camadas e as opções de régua | ~10,8 min | 16 | v1 | não produzida |
| [7.6](aula-7.6-p-vp-preco-x-patrimonio/roteiro.md) | P/VP: preço × patrimônio | a conta e onde achar o VP; laudo × marcação; desconto como aviso ou oportunidade; no papel, o ganho vem do desconto | ~10,1 min | 16 | v1 | não produzida |
| [7.7](aula-7.7-o-premio-sobre-o-cdi-liquido/roteiro.md) | O prêmio sobre o CDI líquido | sempre na mesma conta; por que líquido; do que o prêmio é feito; anos para recuperar uma queda; faixas do mercado | ~11,0 min | 16 | v1 | não produzida |
| [7.8](aula-7.8-preco-justo-de-um-fii-de-papel/roteiro.md) | Preço justo de um FII de papel | a conta de trás para a frente; tabela de prêmios; o provento pesa mais; crítica do Bazin | ~9,7 min | 16 | v1 | não produzida |
| [7.9](aula-7.9-metricas-de-papel-a-carteira-de-cris/roteiro.md) | Métricas de papel: a carteira de CRIs | indexador e inflação repassada; spread e bps; LTV, maior devedor, HG × HY; aquisição × marcação, duration; sensibilidade | ~11,1 min | 16 | v1 | não produzida |
| [7.10](aula-7.10-vacancia-fisica-x-financeira-e-inadimplencia/roteiro.md) | Vacância física × financeira e inadimplência | as duas vacâncias; inadimplência e concentração; nota de cálculo; tendência | ~10,8 min | 16 | v1 | não produzida |
| [7.11](aula-7.11-noi-cap-rate-e-preco-por-m2/roteiro.md) | NOI, cap rate e preço por m² | NOI e valor para o mercado; cap implícito × laudo; contra o Tesouro IPCA+; preço por m² e preço justo pelo cap | ~11,5 min | 16 | v1 | não produzida |
| [7.12](aula-7.12-alavancagem-do-fii/roteiro.md) | Alavancagem do FII | obrigações por aquisição, CRI emitido, compromissada; dívida ÷ PL e indexador; onde achar; a parcela antes do provento | ~11,6 min | 16 | v1 | não produzida |
| [7.13](aula-7.13-papel-x-tijolo-no-ciclo-de-juros/roteiro.md) | Papel × tijolo no ciclo de juros | papel CDI+, papel IPCA+ e tijolo quando a Selic e o juro longo sobem ou caem; renda × cota; misturar os dois é módulo 17 | ~11,4 min | 15 | v1 | não produzida |
| [7.14](aula-7.14-caso-por-que-a-cota-caiu/roteiro.md) | Caso: por que a cota caiu | a cesta de comparação; a queda trecho a trecho; as três conferências; exercício do módulo, parte 2 | ~10,5 min | 15 | v1 | não produzida |

## Termos que o módulo introduz

Relatório gerencial · informe mensal · informe trimestral · demonstrações financeiras · nota de
rodapé · yield da capa · dividend yield (DY) · soma simples × conta composta · DY de 12 meses ×
DY projetado · yield on cost · armadilha de yield · renda recorrente × não recorrente · ganho de
capital · renda mínima garantida (RMG) · DY de tela × DY recorrente · leitura conservadora ·
resultado × distribuição · reserva (resultado acumulado não distribuído) · regime de caixa ×
competência · linearizar · meses de fôlego · payout · buraco cíclico × estrutural · defasagem do
IPCA · diluição da reserva · VP/cota · P/VP · ágio e desconto · laudo de avaliação · prêmio ·
gross-up · anos para recuperar · prêmio exigido · rendimento exigido · preço justo · preço-teto
de Bazin · indexador (CDI+, IPCA+) · inflação repassada · spread · ponto-base (bp) · spread de
crédito · LTV · maior devedor · high grade × high yield · duration · P/VP justo · vacância física ×
financeira · aluguel potencial · inadimplência · ABL · NOI · valor para o mercado · cap rate
(implícito, do laudo, exigido) · preço por m² · custo de reposição · alavancagem · obrigações por
aquisição · securitização de recebíveis (CRI emitido) · operação compromissada · despesas
financeiras · ciclo de juros · juro longo real · encolhimento do prêmio · cesta de comparação ·
mediana · macro × mecânico × fundamento. A definição de cada um está no glossário da aula que o
apresenta.

## Decisões do módulo

- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D2): as aulas 7.1–7.13 recebem a unidade AF7 da trilha de Análise Fundamentalista, sem módulo AF próprio.
- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D3): o módulo fica com 14 aulas, tijolo dentro dele (7.10–7.12).
- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D6): todas as aulas têm "Com a IA" (IA1 o básico; IA2 aprofundando).
- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D7): sem fonte de especialista, todo "Da prática" é marcado [análise].
- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D8, proposta "a aula ensina as opções e não escolhe"):
  - **DY simples × composto** (7.2, 7.7): as aulas ensinam as duas contas com a regra "compare na mesma conta e diga qual usou"; os exemplos do módulo usam a **soma simples** (como `05` §4c), com o composto ao lado quando a fonte usa composto (capa do relatório, `10`). O padrão para carteira e benchmarks continua aberto (17.10).
  - **Ganho de capital conta como recorrente?** (7.3 A4, 7.5): as duas contas, sem escolher.
  - **Payout máximo e fôlego mínimo** (7.5 A4): as opções (a)–(e) de `11` §5 e a "proposta da casa, sem base de mercado" (gatilho payout de 12 meses sobre o recorrente > 100%; freio reserva < ~3 meses do déficit), apresentada como proposta, não regra.
  - **Prêmio exigido** (7.7 A5, 7.8): as faixas de `10` §4 (15/12/2026) como retrato; nenhuma escolhida.
  - **Cap rate exigido e dívida máxima** (7.11, 7.12): a aula ensina a conta e não fixa limite.
- 2026-12-15 (**decisão do dono**, formato novo): ordem do roteiro 1 Abertura · 2 conceito · 3 exemplo real · 4 O que você abre mão · 5 Da prática · 6 Aprofundando (A1–A5) · 7 Com a IA (IA1, IA2) · 8 Fechamento.
- 2026-12-15: estratégia de carteira (misturar papel e tijolo, teto por fundo, reinvestir, DY padrão dos benchmarks) aparece só como menção ao módulo 17, sem cobrança. O "esqueleto para a carteira do dono" de `02` §9 não entrou na 7.13 (é estratégia).
- 2026-12-15: nenhum ponteiro `→` para aula posterior; M8, M9 e M17 aparecem só como menção. Verificador de ponteiros (cabeçalhos reais de M0–M7): 0 problemas.

## Do caderno para as aulas (C-M7 → aula)

| Caderno | Aula |
|---|---|
| Objetivo; O1–O12 | O1 → 7.2 · O2 → 7.3 · O3, O4 → 7.4, 7.5 · O5 → 7.6 · O6 → 7.7, 7.8 · O7 → 7.10 · O8 → 7.11 · O9 → 7.12 · O10 → 7.9 · O11 → 7.14 · O12 → 7.1 |
| Pré-requisitos · §0 Revisão rápida | ponteiros na 7.1 (aulas 3.10, 6.3, 6.12) e coluna "Pré-requisito" de cada ficha |
| §1 DY | 7.2 |
| §1.1 Recorrente × não recorrente (Fundo A, RMG, caso de fronteira, caso MXRF11, julgamento do gestor, crença "se pagou é renda") | 7.3 (XPML11 como menção; o caso inteiro na 7.5) |
| §2, §2.1 Resultado × distribuição; "pagar mais não é melhor?" | 7.4 (a pergunta entra como "pergunta de um aluno") |
| §2.2 Régua tempo × reserva × distribuição (KNIP11 × XPML11, três camadas, "em estudo") | 7.5 |
| §3 P/VP e o achado da pesquisa | 7.6 |
| §4 O prêmio (régua, Gramado Parks, anos para recuperar) | 7.7 |
| §4.1 DY simples × composto | 7.2 A2 (a conta) e 7.7 A1 (no prêmio) |
| §4.2 Preço justo de papel, Bazin | 7.8 |
| §5 lista de métricas de tijolo · §5.1 vacâncias · §5.2 inadimplência | 7.10 (WALT e típico × atípico: aula 6.5 e módulo 8) |
| §5.3 Cap rate e preço por m² | 7.11 |
| §5.4 Alavancagem | 7.12 |
| §6, §6.1, §6.2 Métricas de papel, MXRF11 em números, aquisição × marcação, duration, sensibilidade, P/VP justo | 7.9 |
| §7 Caso da queda (tabela, três conferências, o que o caso ensina, fontes) | 7.14 |
| §8 Como ler um relatório gerencial (tabela das 10 seções, tijolo, três detalhes, ordem de 5 minutos) | 7.1 |
| Teste (B18, B24, B20) | teste da 7.5 (B18, B24) e da 7.8 (B20) |
| Exercício (DY recorrente × de tela, 7 passos) | 7.3 (parte 1: passos 1, 3, 4) e 7.14 (parte 2: os 7 passos, ampliados para 10) |
| Checagem 1–9 | C1 → 7.2 P2 · C2 → 7.3 P2 · C3 → 7.5 P5, P9 · C4 → 7.7 P1 · C5 → 7.8 P5 · C6 → 7.10 P2 · C7 → 7.9 P1 · C8 → 7.14 P1 · C9 → 7.1 P1 |
| Decisões do dono (prêmio, régua de fôlego, ganho de capital recorrente?, DY simples × composto) | 7.7/7.8, 7.5, 7.3/7.5, 7.2/7.7 ("Decisões do módulo" acima) |
| Anexo A Mapa do assunto (inclui a comparação com a C-Pro I 2.6.9–2.6.22) | repartido no "Mapa do assunto" de cada banco |
| Anexo B Banco · Conferência · Revisões | repartidos (tabela abaixo); revisões → "Revisão" de cada banco |

**Banco do caderno → aulas (B → P):** B1 → 7.2 P1 · B4 → 7.3 P4 · B11 → 7.3 P6 · B15 → 7.3 P1 · B17 → 7.3 P10 · B23 → 7.3 P11 · B5 → 7.5 P1 · B18 → 7.5 P6 · B22 → 7.5 P11 · B24 → 7.5 P13 · B6 → 7.6 P2 · B7 → 7.7 P3 · B20 → 7.8 P11 · B2 → 7.9 P2 · B3 → 7.9 P8 · B10 → 7.9 P5 · B16 → 7.9 P10 · B21 → 7.9 P14 · B25 → 7.9 P12 · B8 → 7.10 P4 · B14 → 7.10 P8 · B9 → 7.11 P5 · B4b → 7.12 P6 · B13 → 7.12 P9 · B12 → 7.1 P4 · B19 → 7.14 P9 (números novos) · B26 → 7.14 P11. As 27 perguntas do caderno têm destino; as demais (192) são novas.

## Correções de fato em relação ao caderno

| Caderno dizia | Agora | Aula | Fonte |
|---|---|---|---|
| fôlego do MXRF11: "diferença ~R$ 0,001 a 0,002 por mês → 9 a 18 meses" | ≈ 6 meses pela diferença média de jul–out/2026 (R$ 6,54 mi em 4 meses ≈ R$ 0,003 por cota por mês); ≈ 4,5 meses pela leitura recorrente de outubro (0,095 − 0,091) [análise] | 7.5 | relatório MXRF11 out/2026 (id 1399950), colunas do semestre |
| queda do MXRF11 "26/10–14/12: −9,5%" | −9,4% de 23/10 (R$ 9,44) a 14/12 (R$ 8,55); de 26/10 a 14/12, −6,1% (como na aula 6.11) | 7.14 | COTAHIST 2026 |
| frase "Durante o período da garantia…" atribuída ao glossário do Bora Investir | é da matéria de 07/07/2026 | 7.3 | Bora Investir |
| permutas: o gestor diz que "não devem ser enquadrados como esporádicos" | a mesma frase usa "ganhos de capital" como exemplo de não recorrente, enquanto outra página fala em "ganho de capital recorrente": a 7.3 A4 usa a contradição como caso | 7.3 | relatório MXRF11 out/2026 |
| `11`: o comunicado do método de distribuição "precisa sair" | o ofício diz que o comunicado é "considerado adequado"; a aula usa a redação do ofício | 7.4 | OC-Conjunto 3/2024 |
| cap rate comparado só com o IPCA+ bruto (7,49%, ~1,2 ponto) | também com o IPCA+ real líquido (5,68%, ~3,0 pontos); o prêmio verdadeiro fica entre os dois [análise] | 7.11 | Tesouro Transparente; aula 3.10 |
| "o papel bateu o tijolo em 2025" (`02` §9, T4) | fora da aula: sem número conferido | 7.13 | — |
| (novo) | o "dividend yield do mês" do informe mensal é calculado sobre o valor patrimonial, não sobre o preço | 7.1, 7.2 | Res. CVM 175, Supl. I, nota 3 |

## Fatos a conferir antes de gravar

| Fato | Aula | Marca |
|---|---|---|
| Referência do spread de crédito de 213 bps do MXRF11 | 7.9 | [não verificado]: o relatório não diz; perguntar ao RI |
| LCI/LCA a ~85% do CDI | 7.7 | fonte de imprensa (T4) |
| PL 6.155/2026 e o efeito no prêmio; hipótese da queda de dezembro | 7.7, 7.14 | [não verificado]: só o texto sancionado resolve; causa de dezembro indefinida |
| Definição dos campos R$/m² e aluguel médio no glossário do gestor (HGLG11) | 7.11 | [não verificado: glossário não aberto] |
| Custo de reposição por m² | 7.11 | [não verificado] (GRADE L4) |
| Operação compromissada como dívida típica de fundo de papel; natureza dos R$ 133,1 mi em obrigações por aquisição do MXRF11 (despesa financeira zero) | 7.12 | [não verificado] |
| Prazo para a Selic chegar à renda de um CRI CDI+ | 7.13 | [não verificado o prazo] |
| Regra "anos para recuperar ≈ queda ÷ prêmio", faixas de prêmio, Bazin do MXRF11 (R$ 19,00; crescimento implícito de 7,1%), inflação repassada de ~4,8 pontos, P/VP justo com duration, limiares da régua, leitura de 5 minutos | 7.1, 7.5, 7.7, 7.8, 7.9 | [análise], contas e convenções nossas |
| Números de preço, proventos, relatórios e informes | todas | COTAHIST, Fundos.NET, CVM e BCB lidos em 15/12/2026; atualizar se a gravação for muito depois |
| Selic 13,75%, CDI 13,65%, IPCA 12m 4,82%, Tesouro IPCA+ 2035 7,49% | onde citados | reler antes de gravar |

## Lacunas

- GRADE L1: "P/VP < 1 = barato" segue [análise], sem fonte própria (7.6).
- GRADE L4: NOI, cap rate e rent roll sem ementa T1; custo de reposição não pesquisado (7.11).
- GRADE D8: payout, fôlego, prêmio, DY padrão e ganho de capital recorrente seguem abertos; as aulas ensinam as opções.
- "Da prática" do módulo inteiro sem fonte de especialista (GRADE D7).
- Da comparação com a C-Pro I (caderno, Anexo A): 2.6.10 (objetivos e perfil) fica para o módulo 17; 2.6.19 (valorização incluindo proventos, para um fundo) só aparece pelo IFIX de retorno total (aula 6.11).
