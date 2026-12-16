# Módulo 17 — Estratégias e composição de carteiras

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Parte | 5 · A carteira (o último módulo do curso) |
| Objetivo do módulo | Ao final, o aluno sabe que composições de carteira existem, para que finalidade serve cada uma (renda, proteção, crescimento), monta e mantém uma por regra e registra a escolha numa política de investimento. Diz o que o perfil do investidor (Res. CVM 30) verifica e como ele limita as composições; monta a carteira em camadas (reserva, metas com data, dinheiro sem data); calcula o retorno ponderado, o risco de dois ativos com correlação, o beta da carteira e o índice de Sharpe; explica a fronteira eficiente e a alocação estratégica × tática; diversifica por classe, segmento, gestor, indexador e devedor e põe pesos e tetos; escolhe o benchmark pela finalidade, na mesma conta; calcula a renda-alvo com FII, monta o calendário de renda, escolhe a proporção papel × tijolo e uma regra de reinvestimento; defende por rubrica uma carteira-modelo sem nomes; compara renda com ações e com FII; protege o patrimônio contra inflação, câmbio e queda (dolarização, put) sabendo o custo de cada proteção; põe a previdência no lugar certo; rebalanceia por calendário ou por faixa com custo e imposto; compara composições num caso novo; escreve a tese da carteira e a política de investimento em 8 campos. **É o único módulo que ensina e cobra estratégia** (decisão do dono, 2026-12-15). |
| Pré-requisito | M0 (0.4, 0.6), M1 (1.1, 1.4), M2 (2.5–2.8), M3 (3.4, 3.6, 3.8–3.10), M6 (6.4, 6.6, 6.9–6.11), M7 (7.2, 7.3, 7.5, 7.7, 7.13), M8 (8.3, 8.5, 8.8, 8.9), M9 (9.1, 9.3–9.5), M11 (11.3, 11.7, 11.8), M12 (12.5, 12.6), M13 (13.1–13.3), M14 (14.1, 14.3, 14.4, 14.6), M15 (15.2), M16 (16.1–16.7). Todos os ponteiros `→` vão para aulas anteriores ou para aulas anteriores do próprio M17 (conferido por script: 0 problemas no M17) |
| Aulas | 25, em quatro blocos: **A · para que serve a carteira** (17.1–17.3) · **B · a matemática da carteira** (17.4–17.11) · **C · composições por finalidade** (17.12–17.21) · **D · manter e registrar** (17.22–17.25) |
| Duração total de narração | ≈ 251,2 min de roteiro (soma das fichas: 43.959 palavras a ~175 palavras/min; sem teto de tempo), mais as pausas de interação |
| Certificação de referência | GRADE: C-Pro I 1.9 (17.1, 17.18, 17.20, 17.23) · C-Pro I 2.6 (17.10, 17.12–17.16) · C-Pro I 4 (17.4–17.7, 17.11, 17.22) · C-Pro I 4.4 (17.3, 17.8, 17.9, 17.16, 17.17, 17.21) · C-Pro I 4.7–4.8 (17.1, 17.2, 17.24, 17.25) · CPA 3 (17.2, 17.3) · CGA (17.19) · CFA IF (17.5, 17.10, 17.11) · AF8 (17.24) · C-Pro I bloco previdência (17.21) |
| Fontes principais | `00` ("Várias estratégias"; marcos de renda, usados só como **marcos de exemplo**), `01` §2, `02` §8–§9, `06` §3, `07` §1, §2, §7, `08` §2, §5, §6, `10` (réguas, faixas, calote de 2023, PL 6.155) · caderno C-M3/C-M6/C-M7/C-M8 nas seções destinadas ao M17 (abaixo) · **Res. CVM 30** consolidada, https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/001/resol030consolid.pdf · **CFA Institute**, *Elements of an Investment Policy Statement for Individual Investors*, mai/2010, https://rpc.cfainstitute.org/-/media/documents/article/position-paper/investment-policy-statement-individual-investors.pdf · **Sharpe**, "The Sharpe Ratio" (1994), https://web.stanford.edu/~wfsharpe/art/sr/sr.htm · **Markowitz**, "Portfolio Selection" (1952), citação via JSTOR http://www.jstor.org/stable/2975974 (texto não aberto) · **B3, COTAHIST** anual 2025 e 2026 e diário de 14/12/2026 (ETFs, FIIs, ações, opções de BOVA11) · **BCB/SGS** séries 4391 (CDI), 433 (IPCA), 1 (PTAX) · InfoMoney 14/08/2025 (payout do Banco do Brasil). Tudo lido em 2026-12-16; URLs completas nas fichas de cada aula |
| Fio condutor | Três investidores **inventados** [exemplo], sem relação com o dono: **Bia** (34 anos, a mesma do módulo 0, agora com a reserva pronta, as metas com data já separadas e R$ 150 mil sem data; finalidade **renda** mensal com FII, marco de exemplo R$ 1.000/mês), **Seu Jorge** (62, aposentado, R$ 900 mil; **proteção**) e **Duda** (26, R$ 1.500 por mês por 30 anos; **crescimento**). Uma **carteira histórica real** de 22 meses (fev/2025–nov/2026: CDI, ETF do Ibovespa BOVA11, ETF do IFIX XFIX11, ETF do S&P 500 IVVB11, dólar PTAX; retorno de preço, conta nossa [análise]) dá números a todo o bloco B e ao D, com as carteiras de referência **C1** (50% CDI · 30% XFIX11 · 20% BOVA11) e **C2** (40 · 25 · 15 · 20% IVVB11). A carteira de Bia vai da renda-alvo (17.12) à carteira-modelo (17.16), à tese da carteira (17.24) e à política (17.25). A 17.23 traz um caso novo (Marta, 50 anos [exemplo]) |
| Exercício do módulo | (GRADE) A política de investimento do aluno, com os 8 campos (17.25 A1, A5), a tese da carteira (17.24) e uma regra de rebalanceamento (17.22). Dados do aluno, **nunca** no repositório |
| Caso de estudo por aula | 17.1 os mesmos 22 meses, cinco resultados (CDI +27,6%, BOVA11 +43,1%, XFIX11 +21,0%, IVVB11 +16,9%, dólar −4,8%) · 17.2 Res. CVM 30 artigo por artigo e a pesquisa da CVM de fev/2025 (aula 14.1) · 17.3 out/2026 por camada (BOVA11 −10,15%; MXRF11 R$ 9,44 → 9,11) · 17.4 C1 em 12 meses (R$ 100 mil → R$ 109.838) · 17.5 BOVA11 × IVVB11 (ρ −0,61) e BOVA11 × XFIX11 (+0,54) · 17.6 cinco FIIs × XFIX11 · 17.7 a fronteira com CDI, XFIX11 e BOVA11 · 17.8 o calote de mar/2023 (Gramado Parks) · 17.9 teto × perda de 66,7% (TGAR11) · 17.10 uma carteira de papel [exemplo] contra cinco benchmarks · 17.11 Sharpe de BOVA11, C1 e C2 · 17.12 corte do XPML11 (R$ 0,92 → 0,80) · 17.13 o aviso e o relatório do MXRF11 de out/2026 · 17.14 26/10/2026 (juro real do IPCA+ 2035 6,76% → 8,02%) · 17.15 reinvestir com cota R$ 8,53 e provento R$ 0,095 · 17.16 carteira-modelo sem nomes, testada em cenários reais · 17.17 Banco do Brasil 2025–2026 (payout 40–45% → 30%) · 17.18 IPCA +8,75% e dólar −4,8% em 22 meses · 17.19 out/2026 × os 22 meses · 17.20 puts de BOVA11 em 14/12/2026 · 17.21 Duda e Seu Jorge com as regras de 16.x · 17.22 C1 rebalanceada por calendário e por faixa · 17.23 Marta [exemplo] · 17.24 a tese da carteira de Bia · 17.25 o IPS do CFA e a política de Bia. Tudo caso de estudo, nunca recomendação |
| Próximo módulo | — (último módulo da GRADE v1) |
| Status | roteiros v1, rascunho (2026-12-16); fase de conteúdo, sem mídia; aguardando o primeiro aluno |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Perguntas no banco | Status do roteiro | Produção |
|---|---|---|---|---|---|---|
| [17.1](aula-17.1-para-que-serve-a-carteira/roteiro.md) | Para que serve a carteira: renda, proteção e crescimento | três finalidades por objetivo, prazo e risco; finalidade × estratégia × composição × política; várias finalidades numa pessoa; medida de sucesso | ~9,9 min | 16 | v1 | não produzida |
| [17.2](aula-17.2-perfil-do-investidor-suitability/roteiro.md) | Perfil do investidor (suitability) | Res. CVM 30; tolerância × capacidade de risco; o perfil limita as composições; desatualizado, alerta, dispensas | ~9,9 min | 16 | v1 | não produzida |
| [17.3](aula-17.3-as-camadas-reserva-renda-fixa-e-renda-variavel/roteiro.md) | As camadas: reserva, renda fixa e renda variável | camadas com números; por que a ordem importa; casar título com data; a meta que se aproxima | ~9,9 min | 16 | v1 | não produzida |
| [17.4](aula-17.4-retorno-de-uma-carteira/roteiro.md) | Retorno de uma carteira | média ponderada; deriva dos pesos; acumular e anualizar; retorno da carteira × do investidor (cotas) | ~9,9 min | 16 | v1 | não produzida |
| [17.5](aula-17.5-correlacao-por-que-diversificar-reduz-risco/roteiro.md) | Correlação: por que diversificar reduz risco | correlação; risco de dois ativos; +1, 0, −1; correlação instável; onde achar | ~10,0 min | 16 | v1 | não produzida |
| [17.6](aula-17.6-risco-sistematico-x-especifico-e-o-capm-de-novo/roteiro.md) | Risco sistemático × específico e o CAPM de novo | piso do risco; beta da carteira; por que o específico não é pago; o risco que fica em FII | ~10,2 min | 16 | v1 | não produzida |
| [17.7](aula-17.7-fronteira-eficiente-e-alocacao-estrategica/roteiro.md) | Fronteira eficiente e alocação estratégica | fronteira com 2 e 3 ativos; menor risco; o perfil escolhe o ponto; estratégica × tática; limites | ~11,4 min | 16 | v1 | não produzida |
| [17.8](aula-17.8-diversificar-de-verdade/roteiro.md) | Diversificar de verdade | cinco dimensões; contar fatores; sobreposição; emissor e garantia; o caso de 2023 | ~9,8 min | 16 | v1 | não produzida |
| [17.9](aula-17.9-pesos-e-tetos/roteiro.md) | Pesos e tetos | peso-alvo em reais; tetos por ativo, gestor, segmento, emissor e high yield; perda máxima; exceção consciente; diluição | ~10,1 min | 16 | v1 | não produzida |
| [17.10](aula-17.10-benchmark-com-o-que-comparar-a-carteira/roteiro.md) | Benchmark: com o que comparar a carteira | benchmark pela finalidade; mesma conta; composto; medir passo a passo | ~10,3 min | 16 | v1 | não produzida |
| [17.11](aula-17.11-retorno-ajustado-ao-risco-o-indice-de-sharpe/roteiro.md) | Retorno ajustado ao risco: o índice de Sharpe | a conta; comparar duas carteiras; o que esconde; outras medidas | ~10,5 min | 16 | v1 | não produzida |
| [17.12](aula-17.12-renda-mensal-com-fii-a-renda-alvo/roteiro.md) | Renda mensal com FII: a renda-alvo | patrimônio necessário; que yield supor; corte de provento; renda nominal × real | ~9,7 min | 16 | v1 | não produzida |
| [17.13](aula-17.13-renda-mensal-com-fii-a-renda-mes-a-mes/roteiro.md) | Renda mensal com FII: a renda mês a mês | calendário; suavização pela reserva do fundo; reserva de renda; misturar fontes | ~9,9 min | 16 | v1 | não produzida |
| [17.14](aula-17.14-papel-e-tijolo-na-mesma-carteira/roteiro.md) | Papel e tijolo na mesma carteira | quadro dos ciclos pela carteira; três proporções em dois cenários; proporção pela finalidade; não apostar no ciclo | ~9,9 min | 16 | v1 | não produzida |
| [17.15](aula-17.15-reinvestir-a-regra-e-o-efeito-acumulado/roteiro.md) | Reinvestir: a regra e o efeito acumulado | regras de reinvestimento; conta de 10 anos; reinvestir abaixo do peso; custo e imposto | ~9,7 min | 16 | v1 | não produzida |
| [17.16](aula-17.16-a-carteira-modelo-didatica-de-renda-com-fii/roteiro.md) | A carteira-modelo didática de renda com FII | montar sem nomes; regras escritas; rubrica; teste em cenários; o que ela não é | ~9,9 min | 16 | v1 | não produzida |
| [17.17](aula-17.17-renda-com-acoes-dividendos-na-carteira/roteiro.md) | Renda com ações: dividendos na carteira | imposto lado a lado; regularidade; crescimento da renda; armadilha do yield alto; para quem serve | ~11,0 min | 16 | v1 | não produzida |
| [17.18](aula-17.18-proteger-o-patrimonio-contra-o-que/roteiro.md) | Proteger o patrimônio: contra o quê | inflação, câmbio e queda; o custo de cada proteção numa tabela | ~10,2 min | 16 | v1 | não produzida |
| [17.19](aula-17.19-dolarizacao-quanto-e-por-que/roteiro.md) | Dolarização: quanto e por quê | conta dos 20% numa queda do real; critérios de quanto; caminho como composição; custo | ~10,0 min | 16 | v1 | não produzida |
| [17.20](aula-17.20-protecao-com-opcao-o-seguro-e-quanto-custa/roteiro.md) | Proteção com opção: o seguro e quanto custa | put no vencimento; custo por ano; strike e prazo como franquia; alternativas | ~9,9 min | 16 | v1 | não produzida |
| [17.21](aula-17.21-previdencia-como-peca-da-carteira/roteiro.md) | Previdência como peça da carteira | quatro perguntas de entrada; camada; limite da dedução; fundo do plano no total; desacumular | ~10,1 min | 16 | v1 | não produzida |
| [17.22](aula-17.22-rebalancear-por-calendario-x-por-faixa/roteiro.md) | Rebalancear por calendário × por faixa | as duas regras executadas na C1; custo e imposto; aportes primeiro; vender o que subiu | ~9,7 min | 16 | v1 | não produzida |
| [17.23](aula-17.23-comparar-composicoes-num-caso-novo/roteiro.md) | Comparar composições num caso novo | quadro de trade-offs; rubrica; cenários; escolher e escrever do que se abre mão | ~9,8 min | 16 | v1 | não produzida |
| [17.24](aula-17.24-a-tese-da-carteira/roteiro.md) | A tese da carteira | papel de cada ativo; fatores; matriz de cenários e lacuna declarada; revisar a tese da carteira | ~9,8 min | 16 | v1 | não produzida |
| [17.25](aula-17.25-a-politica-de-investimento/roteiro.md) | A política de investimento: o documento que registra a estratégia | os 8 campos; a política da Bia; política × estratégia × tese; quando mudar; exercício do módulo | ~9,8 min | 16 | v1 | não produzida |

Cada aula tem `roteiro.md`, `banco-de-perguntas.md` (mapa em 7 camadas, objetivos, 16 perguntas cobrindo os 7 tipos, conferência nos dois sentidos) e `diario-do-aluno.md`. Todas têm Aprofundando A1–A5 e Com a IA (IA1, IA2).

## Termos que o módulo introduz

Carteira · finalidade (renda, proteção, crescimento) · estratégia · composição · estilo · medida
de sucesso · perfil do investidor · adequação (*suitability*) · tolerância e capacidade de risco ·
categoria de produto · alerta de inadequação · investidor qualificado · camada (reserva, metas
com data, dinheiro sem data) · casar o título com a data · data-gatilho · peso · média ponderada ·
deriva dos pesos · anualizar · método das cotas · retorno do investidor · correlação ·
covariância · risco específico e sistemático · piso do risco · beta da carteira · R² · carteira
dominada · fronteira eficiente · carteira de menor risco · alocação estratégica e tática · erro
de estimativa · cinco dimensões da diversificação · fator · sobreposição · exposição total ·
conglomerado (FGC) · peso-alvo e peso atual · teto · perda máxima da carteira · exceção
consciente · diluição por aporte · benchmark · benchmark composto · retorno total · mesma conta ·
alocação × seleção · índice de Sharpe · excesso de retorno · taxa livre de risco · índice de
Sortino e de informação (só reconhecer) · *drawdown* · renda-alvo · yield suposto · renda
nominal e real · calendário de pagamentos · escalonar · suavização · reserva de renda · proporção
papel × tijolo · aposta no ciclo · regra de reinvestimento · efeito acumulado · carteira-modelo
didática · fatia · yield médio ponderado · rubrica · teste em cenários · retenção de 10% sobre
dividendos · armadilha do yield alto · proteção de patrimônio · custo de carregamento · fatia
dolarizada (piso e teto) · ETF com proteção cambial · put de proteção · franquia do seguro ·
custo por ano · collar · trava de baixa · embalagem do plano · quatro perguntas de entrada ·
taxa de empate · desacumulação · rebalancear · regra de calendário e de faixa · giro ·
trade-off · filtro · lacuna declarada · tese da carteira · papel na carteira · satélite ·
critério da carteira · política de investimento (IPS) · restrições · janela de avaliação ·
governança · quarentena de mudança.
A definição de cada um está no glossário da aula que o apresenta.

## Do caderno e das aulas anteriores para este módulo

| Origem | Onde está aqui |
|---|---|
| C-M3 "Decisões do dono" (régua da carteira: CDI líquido para renda e papel; Tesouro IPCA+ para ganho real longo) | 17.10 §2, A1 |
| C-M6 §5.1 (IFIX) e aula 6.11 (o IFIX como régua da carteira) | 17.10 A1, A2 |
| C-M6 "Decisões" ("primeira carteira só de FIIs, renda mensal") | 17.12 §2; 17.16 §2–§3, A1 — como composição de exemplo, sem dado do dono |
| C-M7 §4.1 (DY simples × composto como padrão da carteira e dos benchmarks) | 17.10 A2 (as opções; D8) |
| C-M8 §2 ("o mesmo vale para a sua carteira") | 17.8 §2, A1, A2 |
| C-M8 "Em aberto" 3–4 (high yield com teto de peso) | 17.9 A2 (opções a/b/c; D8) |
| `07` §7 (tese da carteira; fatores; cobertura de cenários; exceção consciente) | 17.8 A2, 17.9 A4, 17.24 inteira |
| v0 9.1, 9.2, 9.3, 9.5, 9.6, 9.8 · 10.2, 10.3, parte de 10.7 · 14.1, 14.2, parte de 14.3, 14.6, 14.7 · 15.1–15.6 | 17.12, 17.13, 17.8, 17.15, 17.10, 17.16 · 17.2, 17.25, 17.24 · 17.1, 17.18, 17.19, 17.20, 17.23 · 17.4, 17.5, 17.7, 17.6, 17.22, 17.11 |

O mapa completo "promessa das aulas anteriores → onde foi cumprida" está na linha "Mudanças" da
ficha de cada aula (ex.: 0.6 A4 → 17.3 A4; 8.5 → 17.9 A2; 9.5 A5 → 17.24 §2, A4; 13.3 → 17.18
A2–A4 e 17.20; 16.1–16.7 → 17.21).

## Decisões do módulo

- 2026-12-16 (**aplicada por recomendação, dono avalia**, GRADE D5): o perfil do investidor (*suitability*) tem aula própria em 17.2, abrindo as composições.
- 2026-12-16 (**aplicada por recomendação, dono avalia**, GRADE D6): todas as aulas têm "Com a IA" (IA1 o básico; IA2 aprofundando, com os erros típicos da IA: recomendar ativo, média simples no lugar da ponderada, comparar bruto com isento, chamar 22 meses de "histórico", tratar perfil como gosto).
- 2026-12-16 (**aplicada por recomendação, dono avalia**, GRADE D7): sem fonte de especialista, todo "Da prática" é [análise].
- 2026-12-16 (**aplicada por recomendação, dono avalia**, GRADE D8): tetos, cortes, yield suposto, proporção papel × tijolo, regra de reinvestimento, faixas de rebalanceamento e rubrica são escolhas do aluno; as aulas ensinam as opções com contas e não escolhem.
- 2026-12-16 (**aplicada por recomendação, dono avalia**, GRADE D11): a carteira de FII fica no fim (17.12–17.16), depois da matemática de carteira.
- 2026-12-16 (**aplicada por recomendação, dono avalia**, Lacuna L13): os **8 campos da política** são: (1) finalidade e prazo · (2) perfil (tolerância e capacidade de risco) · (3) restrições (liquidez, imposto, regras legais, preferências) · (4) composição-alvo · (5) pesos e tetos · (6) benchmark e como medir · (7) regras de manutenção (aporte, reinvestimento, rebalanceamento) · (8) revisão e governança. São a lista da GRADE mais "restrições", tirada do IPS do CFA (2010, §3d); a seleção é [análise].
- 2026-12-16: **método e composições-modelo didáticas, nunca carteira recomendada.** Nenhum ativo real é recomendado; os FIIs, ações e ETFs citados são casos de estudo com data e fonte; a carteira-modelo (17.16) não tem nomes; os investidores do fio são inventados; nenhum dado do dono (os marcos de `00` entram como marcos de exemplo).
- 2026-12-16: a carteira histórica usa **retorno de preço** (sem proventos) e o CDI **bruto**: as aulas dizem isso na tela e usam a diferença para ensinar "a mesma conta" (17.10) e os limites de série curta (17.7, 17.11).
- 2026-12-16: a 17.7 calculou uma fronteira em que o XFIX11 sai zerado; a aula usa isso para mostrar o efeito do retorno de preço, da série curta e de que a finalidade não aparece no gráfico.
- 2026-12-16: a 17.22 mostrou que faixas largas (±5 pontos; 20% relativa) não dispararam em 22 meses e a de ±3 pontos disparou duas vezes: entra como lição, não como recomendação de faixa.

## Fatos a conferir antes de gravar

| Fato | Aula | Marca |
|---|---|---|
| Texto do artigo de Markowitz (1952) | 17.7 | [não verificado: PDFs públicos devolveram 403]; citação e Nobel 1990 conferidos |
| Se o XFIX11 (e os outros ETFs) distribui ou reinveste proventos | 17.1–17.11, 17.22 | [não verificado]; as aulas dizem "retorno de preço da cota" |
| Imposto na venda de ETF de índice de FII (XFIX11) | 17.22 A4 | [não verificado]; a aula não calcula e manda confirmar |
| Fato relevante do Banco do Brasil de ago/2025 (payout 30%) | 17.17 | fonte T3 (InfoMoney, 14/08/2025); primária [não verificado] |
| Origem do índice de Sortino | 17.11 | só nomeado; [não verificado] |
| Texto final do PL 6.155/2026 (imposto de CRI/FII) | 17.14, 17.15 | via aula 6.9 A4; [não verificado] |
| Regra de 2026 para dividendos (Lei 15.270, LC 224; Lacuna L7) | 17.17 | da aula 11.3 A3, com fonte primária; reconferir a vigente |
| Carteira histórica (COTAHIST, SGS) e todas as contas de carteira | 17.1–17.11, 17.18–17.20, 17.22 | [análise]; série curta (22 meses); reconferir com a série atualizada |
| CDI líquido de 12 meses: 11,98% (`10`) × 12,02% / 11,91% (contas da 17.10) | 17.10 | diferença de método registrada na ficha |
| Selic 13,75%, CDI 13,65%, IPCA 12m 4,82% (15/12/2026); IPCA+ 2035 7,49% | várias | reler antes de gravar |
| Opções de BOVA11 de 14/12/2026 (puts de jan/2027 e seguintes) | 17.20 | COTAHIST diário; as de dez/2027 são ilíquidas e estão marcadas |

## Lacunas

- **L13 fechada** por recomendação (os 8 campos acima); **L14** coberta com fonte onde havia: camadas (17.3: Res. CVM 30 e aulas 0.4/0.6/3.10), pesos e tetos (17.9: `07` §7 e C-M8), papel e tijolo (17.14: `02` §9, `10` §3), renda com dividendos (17.17: aula 11.3 e InfoMoney), previdência (17.21: aulas 16.x). O que ficou sem fonte própria está marcado [análise] nas fichas.
- **L1** ("muitos ativos = diversificado") segue sem fonte própria: a 17.8 refuta com o caso real de 2023 e com contas [análise].
- Sem dados públicos de datas de pagamento de vários FIIs (API do Fundos.NET com erro 502): a 17.13 usa fundos A–E [exemplo] e o aviso real do MXRF11.
- A carteira-modelo (17.16) é 100% FII; o exemplo de pesos da 17.9 e a carteira da 17.10 guardam 20% em renda fixa pós-fixada. São exemplos diferentes do mesmo método, não a mesma carteira.
