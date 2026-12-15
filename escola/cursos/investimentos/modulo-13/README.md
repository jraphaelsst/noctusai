# Módulo 13 — Câmbio, investir fora e derivativos

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Parte | 4 · Outros ativos e o investidor |
| Objetivo do módulo | Ao final, o aluno entende os instrumentos que as estratégias de proteção e dolarização usam, só pela mecânica: explica o câmbio como preço e o que o move (juros, inflação, risco-país, fluxo), calcula o resultado em reais de um ativo em dólar quando o real sobe ou cai (e converte "o real subiu x%" em variação do dólar); diferencia BDR, ETF internacional na B3 e conta no exterior em custo, risco e imposto (Lei 14.754: 15% ao ano sobre o ganho em reais, câmbio incluído); explica futuro (ajuste diário, margem) e opção (titular, lançador, prêmio, exercício), calcula o resultado no vencimento e diz por que o derivativo transfere risco. **Para que** usar esses instrumentos numa carteira (dolarizar quanto, proteger com opção) é 17.18–17.20: só menção aqui. |
| Pré-requisito | M1 (variação percentual, aula 1.2), M2 (Selic, risco de mercado, volatilidade, risco soberano: aulas 2.2, 2.6, 2.7, 2.8), M4 (B3, custódia, liquidez, custos: aulas 4.1, 4.2, 4.5, 4.6), M5 (ETF, aula 5.6), M7 (o caso de out/2026, aula 7.14) e M11 (especificação, eventos, ETF de ações e imposto: aulas 11.2, 11.6, 11.7, 11.8). Todos os ponteiros `→` vão para essas aulas ou para aulas anteriores do próprio M13 (conferido por script, 0 problemas). **Nenhum ponteiro para M8 (em escrita), M9, M12, M14, M15 ou M17**; módulos futuros (14, 17) aparecem só como menção sem cobrança |
| Aulas | 3 |
| Duração total de narração | ≈ 35,7 min de roteiro (soma das fichas: 1.957 + 2.047 + 2.244 = 6.248 palavras a ~175 palavras/min; sem teto de tempo), mais as pausas de interação |
| Certificação de referência | GRADE: CGA (13.1) · C-Pro I 1.9 (todas); 13.3 comparada item a item com o Programa Detalhado C-Pro I v1.2, item 1.9 |
| Fontes principais | **BCB**: SGS série 1 (PTAX de venda, 2019–2026), Estudo Especial 42/2019 (PTAX), análise do mercado de câmbio do 1º tri de 1999 (Comunicado 6.565, câmbio flutuante) · **Res. CVM 182/2023** (BDR) · **Lei 14.754/2023** (arts. 2º, 3º, 4º, 21, 47) · **Receita, P&R IRPF 2026** (pergs. 474, 476, 640, 641, 706, 707, 709, 724–728) · **Fazenda, P&R Lei 14.754 / IN RFB 2.180** (item 21) · **CVM, "Mercado de Derivativos no Brasil"** (TOP, 2015) · **ANBIMA, PD C-Pro I v1.2**, item 1.9 · **B3**: páginas do WDO, do WIN e de opções sobre ações; COTAHIST de 14/12/2026 e layout. Tudo lido em 2026-12-15; URLs completas nas fichas de cada aula |
| Fio condutor | o **dólar de out–dez/2026** (PTAX de R$ 5,04 a R$ 5,97 e de volta a R$ 5,54, o mesmo período da aula 7.14) abre o módulo e reaparece como pergunta na 13.3 (o importador que quer travar o dólar). O **BOVA11** da aula 11.7 volta como ativo-objeto das opções da 13.3; a **Apple** liga as três portas da 13.2 (AAPL34, IVVB11, a ação direta). A conta "ativo × câmbio" da 13.1 é usada no preço do BDR e no imposto de fora (13.2) e no dólar futuro (13.1 A2 → 13.3 A2). Todos casos de estudo, nunca recomendação |
| Exercício do módulo | (GRADE) calcular o resultado em reais de um ativo em dólar com o real subindo e caindo 20%: é o item 2 do exercício da 13.1, com quatro cenários (dólar ±20%, real valorizando e desvalorizando 20%). Depois: a ficha dos três caminhos para uma empresa de fora (13.2) e o ponto de equilíbrio de uma opção real (13.3) |
| Caso de estudo por aula | 13.1 PTAX 23/10 → 26/10 → 23/11 → 27/11 → 15/12/2026 (5,0377 · 5,5007 · 5,9708 · 5,5430 · 5,7868); 2024 +26,6%; 2025 −11,4% · 13.2 AAPL34 (DRN, R$ 95,77), NVDC34 (R$ 171,9 mi), IVVB11 (CI, R$ 456,64), 615 BDRs no dia (14/12/2026); fim da isenção de R$ 35 mil em 2024 · 13.3 BOVA11 R$ 161,50; BOVAA162 R$ 4,24; BOVAM162 R$ 3,11; BOVAL71 R$ 1,46 (14/12/2026); WDO e WIN |
| Próximo módulo | 14 · Comportamento e vieses (pela GRADE) |
| Status | roteiros v1, rascunho (2026-12-15); fase de conteúdo, sem mídia; aguardando o primeiro aluno |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Perguntas no banco | Status do roteiro | Produção |
|---|---|---|---|---|---|---|
| [13.1](aula-13.1-cambio-o-que-move-o-dolar/roteiro.md) | Câmbio: o que move o dólar | câmbio como preço e flutuante; a conta em reais e a armadilha "real +20% ≠ dólar −20%"; juros e dólar futuro; inflação, risco-país, fluxo; PTAX, spread e IOF | ~11,2 min | 15 | v1 | não produzida |
| [13.2](aula-13.2-investir-fora-pelo-brasil-bdr-e-etf-internacional/roteiro.md) | Investir fora pelo Brasil: BDR e ETF internacional | três caminhos; BDR por dentro (Res. CVM 182) e o preço; ETF internacional segue a regra do ETF de ações (aponta 11.7/11.8); Lei 14.754 com a conta; tabela custo × risco × imposto | ~11,7 min | 16 | v1 | não produzida |
| [13.3](aula-13.3-derivativos-o-basico/roteiro.md) | Derivativos: o básico | termo, futuro, opção, swap; ajuste diário e margem; hedge e transferência de risco; opção no vencimento e equilíbrio; prêmio, intrínseco, tempo, código; imposto geral | ~12,8 min | 16 | v1 | não produzida |

Cada aula tem `roteiro.md`, `banco-de-perguntas.md` (mapa em 7 camadas, objetivos, 15 ou 16 perguntas cobrindo os 7 tipos, conferência nos dois sentidos) e `diario-do-aluno.md`. Todas têm Aprofundando A1–A5 e Com a IA (IA1, IA2).

## Termos que o módulo introduz

Taxa de câmbio · valorização e desvalorização do real · câmbio flutuante · PTAX · spread de câmbio ·
IOF de câmbio · diferencial de juros · dólar futuro · risco-país · CDS · EMBI · fluxo cambial · BDR ·
instituição depositária · lastro · BDR patrocinado e não patrocinado · níveis I, II e III · investidor
qualificado · mercado reconhecido · ETF internacional · proteção cambial do ETF · BDR de ETF · Lei
14.754 · aplicação financeira no exterior · variação cambial sobre o principal · derivativo ·
ativo-objeto · termo · contrato futuro · ajuste diário · margem de garantia · alavancagem · opção de
compra e de venda · titular · lançador · prêmio · preço de exercício · exercício · opção europeia e
americana · valor intrínseco · valor do tempo · dentro e fora do dinheiro · swap · NDF · hedger ·
especulador · arbitrador · soma zero.
A definição de cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D6): todas as aulas têm "Com a IA" (IA1 o básico; IA2 aprofundando, com os erros típicos da IA nesse nível: somar percentuais de câmbio, dar ao BDR a isenção de R$ 20 mil, citar a isenção de R$ 35 mil extinta em 2024, esquecer o valor do ponto do minicontrato).
- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D7): sem fonte de especialista, todo "Da prática" do módulo é marcado [análise].
- 2026-12-15: estratégias ficam só mencionadas: quanto dolarizar (17.19), proteger o patrimônio (17.18), proteção com opção e o custo por ano (17.20), escolher o caminho para fora como composição (módulo 17). O hedge do importador na 13.3 é mecânica do instrumento ("por que transfere risco", GRADE), não estratégia de carteira. Nenhuma aula diz "compre X".
- 2026-12-15: o imposto da venda de cota de ETF de ações **não** é repetido: a 13.2 mostra por que o ETF internacional segue essa regra (Lei 14.754, art. 21) e aponta para as aulas 11.7 e 11.8. O ponteiro da aula 5.6 A2 ("o módulo de investir fora volta a tratar") fica cumprido assim.
- 2026-12-15: todos os preços e cotações vêm de fonte primária (BCB, B3/COTAHIST); as contas (variações, preço do BDR, ajustes, equilíbrio) são nossas e estão refeitas na tela. Taxas de juros e inflação de fora são [exemplo].

## Fatos a conferir antes de gravar

| Fato | Aula | Marca |
|---|---|---|
| Alíquota vigente do IOF de câmbio por operação (Decreto 6.306, art. 15-B; Decreto 12.499/2025, DLG 176/2025, ADC 96) | 13.1 A4, 13.2 | [não verificado]; a aula só diz que existe e varia |
| Cotação para converter a compra de aplicação no exterior: venda (Receita, perg. 474) × compra (Fazenda, item 21) | 13.1 A4, 13.2 A4 | [não verificado: fontes oficiais divergem; IN RFB 2.180, art. 9º, não aberta]; a aula manda conferir a regra do ano |
| BDR sem a isenção de R$ 20 mil (SC Cosit 39/2022) | 13.2 §4, A5 | [não verificado: página oficial não abriu; apoio na perg. 707, que limita a isenção a ações] |
| Significado das letras da especificação "DR…" (DRN, DRE, DR1–DR3) | 13.2 §3, A2, A3 | [não verificado: layout do COTAHIST não define] |
| Tributação de dividendos de BDR e de BDR de ETF; retenção na fonte no país de origem | 13.2 A3, A5 | [não verificado]; a aula manda o contador; não cobrada |
| Valores de margem de garantia da B3; estilo (europeu/americano) das séries do BOVA11 | 13.3 A1, A3 | [não verificado]; não narrados como número |
| Contexto do caso de out–nov/2026 (2º turno, votação fiscal, novo ministro) | 13.1 §3 | vem da aula 7.14 §3 e do caderno M7 §7 (fontes lá) |
| Forças do câmbio e a conta do dólar futuro pela diferença de juros | 13.1 A2, A3 | [análise], livro-texto, sem fonte primária aberta |
| Preços (COTAHIST de 14/12/2026), PTAX até 15/12/2026 | todas | lidos em 2026-12-15; reconferir antes de gravar |
| Selic 13,75% (15/12/2026) | 13.1 A2 | macro de referência do curso |
| Exemplos inventados (juros e inflação de fora, ativo +10%, US$ 2.000 a R$ 5,00, ajustes do WDO, margem de R$ 3.000, lote de 100) | 13.1–13.3 | [exemplo], marcados na tela |

## Lacunas

- Não há conteúdo do caderno destinado ao M13; tudo foi escrito do zero a partir da GRADE e das fontes primárias.
- **Divergência com a GRADE (escopo):** a 13.2 cobre "imposto" sem ensinar a alíquota da venda de cota de ETF de ações (fica nas aulas 11.7/11.8, onde segue [não verificado]) e sem a regra dos dividendos de BDR ([não verificado]). A 13.3 cobre os conceitos do C-Pro I 1.9; as estratégias com opções (1.9.4.5), os modelos de preço (binomial, Black & Scholes) e o NDF só são nomeados; termo e swap só definidos.
- Risco-país é ensinado como conceito (CDS, EMBI), sem número: nenhum valor foi conferido em fonte primária.
- A divergência entre a perg. 474 da Receita e o item 21 da Fazenda sobre a cotação da compra fica para conferir com a IN RFB 2.180 antes de gravar.
- A GRADE (L9) registra que o PD vigente da CGA não foi lido; a 13.1 cobre o que a linha da GRADE pede, sem conferir o PD da CGA.
