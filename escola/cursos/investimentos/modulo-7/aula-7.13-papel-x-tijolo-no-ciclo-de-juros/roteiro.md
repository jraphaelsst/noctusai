# Aula 7.13 — Papel × tijolo no ciclo de juros

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · FII II: métricas e documentos |
| Duração-alvo | ~11,4 min de narração (≈ 1.999 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica o que acontece com a **renda** e com a **cota** de um FII de papel CDI+, de um de papel IPCA+ e de um de tijolo quando os juros sobem ou caem; separa a Selic (que mexe na renda do CDI+) dos juros longos reais (que mexem no preço das cotas); usa o caso de 26/10/2026 (juro longo saltou com a Selic parada) para mostrar que o CDI+ quase não balança e que o IPCA+ e o tijolo caem juntos; monta o quadro dos cenários; e sabe que misturar papel e tijolo numa carteira é outro assunto (módulo 17). Comportamento do ativo, não estratégia. |
| Pré-requisito | Aulas 7.9 (indexador, aquisição × marcação e duration, → aula 7.9 A1, A4) e 7.11 (cap rate e a comparação com o Tesouro IPCA+, → aula 7.11 A2, A3); usa Selic e Copom (→ aula 2.2 A3), juros sobem, preço cai (→ aula 2.4 A2, A3, A4), os juros movem todo o tijolo (→ aula 6.4 A2), taxa real (→ aula 1.4 A1), real com real (→ aula 3.10 A3), o prêmio que encolhe quando o CDI cai (→ aula 7.7 A3), a dívida em CDI (→ aula 7.12 A4) e o VP por laudo × por marcação (→ aula 7.6 A2) |
| Fontes (internas, não narradas) | GRADE: "7.13 … `02` §9 (era a v0 9.4)". `02-metodo-de-analise-fii.md` §9 ("Papel × tijolo com Selic alta": papel ganha com CDI e IPCA altos; riscos de crédito, marcação negativa se os juros sobem, renda cai quando a Selic cai (CDI+); tijolo "sofre duas vezes com Selic alta (cap rate sobe, valor cai)", ganha quando os juros caem, menos risco de crédito; lajes até ~28% abaixo do VP). O "esqueleto para a carteira do dono" de `02` §9 **não entra** (é composição de carteira e decisão do dono → menção a 17.14) · `10-benchmarks-premio-papel.md` §3 ("a cada 1 pp de queda do CDI, o DY isento cai ~1 pp e o CDI líquido só 0,85 pp → o prêmio encolhe ~0,15 pp. Carteiras IPCA+ ganham marcação se os juros caírem", [análise]) · `05-valuation-e-preco-justo.md` §4a ("Cap ≈ r_real − g_real"; aluguel corrigido por IPCA → cap rate ≈ yield real) · `11-distribuicao-x-resultado.md` §3 (IPCA entra no resultado do KNIP11 com ~2 meses de defasagem, carta do gestor 05/2025, https://www.kinea.com.br/wp-content/uploads/2025/06/KNIP_Carta-do-Gestor_05-2025.pdf) · **BCB, série SGS 432 (meta Selic)**, https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados?formato=json&dataInicial=01/01/2024&dataFinal=15/12/2026 (lido 2026-12-15): 10,50% desde 09/05/2024; altas a 10,75% (19/09/2024), 11,25% (07/11/2024), 12,25% (12/12/2024), 13,25% (30/01/2025), 14,25% (20/03/2025), 14,75% (08/05/2025) e 15,00% (19/06/2025); cortes a 14,75% (19/03/2026), 14,50% (30/04/2026), 14,25% (18/06/2026), 14,00% (06/08/2026) e 13,75% (17/09/2026), meta em 13,75% em 15/12/2026 · **Bora Investir (B3), "FIIs de papel x tijolo: Migrar neste novo ciclo de juros?"**, conteúdo do Clube FII com a analista Lana Santos, publicado 21/04/2026, https://borainvestir.b3.com.br/tipos-de-investimentos/renda-variavel/fundos-investimento/fiis-de-papel-x-tijolo-migrar-neste-novo-ciclo-de-juros/ (lido 2026-12-15): com a queda da Selic, os rendimentos dos fundos atrelados ao CDI "tendem a cair na mesma proporção"; no tijolo, a queda dos juros mexe no valor do patrimônio, os imóveis tendem a se valorizar e as cotas a subir, o que "depende de a economia crescer"; lajes corporativas com desconto de até 28% sobre o valor patrimonial (T2v: colunista, sinal; as sugestões de rebalancear da matéria são estratégia e não entram) · **B3, COTAHIST 2026** (uso pessoal; só números arredondados), via skill `investimentos-cotacao-x-eventos` (dados de 15/12/2026): fechamentos de 23/10 → 26/10/2026: KNCR11 −1,2%, VGIR11 −1,0%, KNIP11 −6,1%, HGLG11 −5,0%, KNRI11 −5,5%; de 26/11 → 27/11/2026: KNCR11 +0,1%, KNIP11 +1,2%, HGLG11 +0,9%, KNRI11 +1,1% · **Tesouro Transparente, PrecoTaxaTesouroDireto** (via a mesma skill): Tesouro IPCA+ 2035 de 6,76% para 8,02% em 26/10/2026 e de 7,73% para 7,22% em 27/11/2026 · perfis dos fundos (KNCR11 high grade CDI; KNIP11 high grade IPCA; VGIR11 100% CDI+): `10` §1, relatórios no Fundos.NET ids 1407672, 1407676, 1390220; HGLG11 e KNRI11 como tijolo: aula 6.3 §3 e aula 6.2 · "a cota segue o juro longo, a renda do CDI+ segue a Selic": **[análise]**, conta nossa a partir de `02` §9, `10` §3 e dos números acima · prazos de repasse (quantos meses a renda do CDI+ leva para acompanhar a Selic): **[não verificado]**, depende de cada CRI · exemplos com fundos inventados: **[exemplo]** |
| Caso real | Dois dias de 2026 em que só os juros longos mexeram e a Selic ficou parada em 13,75%. Em 26/10/2026, o Tesouro IPCA+ 2035 saltou de 6,76% para 8,02%: o KNCR11 (papel CDI+) caiu 1,2%; o KNIP11 (papel IPCA+) caiu 6,1%; HGLG11 e KNRI11 (tijolo) caíram 5,0% e 5,5%. Em 27/11/2026, o IPCA+ 2035 caiu de 7,73% para 7,22%, e os mesmos fundos subiram 0,1%, 1,2%, 0,9% e 1,1%. Ao lado, o ciclo da Selic: 10,50% (mai/2024) → 15,00% (jun/2025) → 13,75% (set/2026). Casos de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Era a aula 9.4 da grade v0 ("papel × tijolo no ciclo"), trazida para o módulo 7 na v1 porque é comportamento do ativo (GRADE, "Numeração antiga → nova"). Conteúdo de `02` §9 e `10` §3, com dois casos reais novos (26/10 e 27/11/2026) tirados da mesma base de preços da aula 7.14 e a série da Selic do BCB. A parte de `02` §9 sobre como dividir a carteira entre papel e tijolo fica só como menção ao módulo 17 (aula 17.14), sem ensino nem cobrança. Decisões aplicadas por recomendação (dono avalia): D2 (aula AF7 dentro do módulo), D6 (Com a IA, IA1 e IA2), D7 ("Da prática" marcado [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um painel de controle com uma única alavanca, "juros". Três lâmpadas ligadas a ela: "papel CDI+", "papel IPCA+", "tijolo". A alavanca sobe; as três lâmpadas piscam de jeitos diferentes. Pergunta: "a mesma alavanca, três reações?".

**NARRAÇÃO:**
Os juros sobem. O que acontece com os seus fundos imobiliários? A resposta curta, "caem", está meio certa. Um fundo de papel atrelado ao CDI quase não se mexe; um de papel atrelado à inflação e um de tijolo caem juntos; e a renda de cada um vai para um lado diferente. Esta aula monta o quadro completo.

### 2. O conceito: duas alavancas, duas perguntas (≈ 2 min)

**TELA:** duas alavancas lado a lado. A primeira, "Selic (curta, decidida pelo Copom) → mexe na **renda** do que é atrelado ao CDI". A segunda, "juro longo real (o Tesouro IPCA+ de prazo longo, decidido pelo mercado todo dia) → mexe no **preço** das cotas". Embaixo, duas perguntas para cada fundo: "1 · a renda sobe ou cai?" e "2 · a cota sobe ou cai?". Uma tabela começa vazia: linhas "papel CDI+", "papel IPCA+", "tijolo"; colunas "renda", "cota".

**NARRAÇÃO:**
Para entender o ciclo, separe duas coisas que a gente costuma chamar só de "juros".
A primeira é a **Selic**, a taxa básica que o Copom decide a cada reunião, como você viu no módulo dois. Ela chega rápido ao CDI. E o CDI é o indexador de parte das dívidas que os fundos de papel compram. Por isso a Selic mexe, principalmente, na **renda** desses fundos.
A segunda são os **juros longos**, em especial o juro real que o Tesouro IPCA+ de prazo longo paga. Esse quem decide é o mercado, todo dia. Ele é a régua com que o investidor compara qualquer renda de longo prazo. Por isso mexe, principalmente, no **preço** das cotas: quando a régua sobe, a mesma renda passa a valer menos, a conta da aula de juros e preço.
Agora, as duas perguntas, para os três tipos de fundo.
**Papel CDI+:** a renda acompanha a Selic, sobe quando ela sobe e cai quando ela cai. A cota quase não balança, como o Tesouro Selic, porque a renda se ajusta sozinha.
**Papel IPCA+:** a renda acompanha a inflação, não a Selic. A cota balança com o juro real longo, porque os créditos dentro dele são marcados a mercado.
**Tijolo:** a renda acompanha os aluguéis, que mudam devagar, com os contratos. A cota balança com o juro real longo, como a do IPCA+.

### 3. Exemplo real: dois dias em que só os juros longos mexeram (≈ 1 min 40 s)

**TELA:** duas tabelas, cada uma com a taxa do Tesouro IPCA+ 2035 no topo. "26/10/2026 · IPCA+ 2035: 6,76% → 8,02% · Selic: 13,75%, parada". Linhas: "KNCR11 (papel CDI+): −1,2%", "KNIP11 (papel IPCA+): −6,1%", "HGLG11 (tijolo, logística): −5,0%", "KNRI11 (tijolo): −5,5%". "27/11/2026 · IPCA+ 2035: 7,73% → 7,22% · Selic: 13,75%, parada". Linhas: "KNCR11: +0,1%", "KNIP11: +1,2%", "HGLG11: +0,9%", "KNRI11: +1,1%". Ao lado, a linha da Selic de 2024 a 2026: "10,50% (mai/2024) → 15,00% (jun/2025) → cortes desde mar/2026 → 13,75% (set/2026)". Rodapé: "fechamento sobre o fechamento anterior · B3 (COTAHIST), Tesouro Transparente, BCB · casos de estudo, não recomendação".

**NARRAÇÃO:**
Dois dias reais de 2026, com a Selic parada em treze vírgula setenta e cinco por cento nos dois.
Vinte e seis de outubro, o primeiro pregão depois do segundo turno, o dia que você já viu nos módulos quatro e seis. O juro real do Tesouro IPCA+ 2035 saltou de seis vírgula setenta e seis para oito vírgula zero dois por cento num dia só. Veja quatro fundos grandes. O KNCR onze, de papel atrelado ao CDI, caiu um vírgula dois por cento. O KNIP onze, de papel atrelado à inflação, caiu seis vírgula um. E dois de tijolo, o HGLG onze e o KNRI onze, caíram cinco e cinco e meio.
Agora, vinte e sete de novembro. O mesmo juro longo caiu meio ponto, de sete vírgula setenta e três para sete vírgula vinte e dois. Os mesmos fundos subiram: o de CDI, praticamente nada; o de inflação e os dois de tijolo, cerca de um por cento.
Nenhum contrato mudou nesses dias, e a Selic também não. Mudou a régua longa. E ela moveu o papel IPCA+ e o tijolo juntos, enquanto o papel CDI+ ficou quase parado. É o quadro da aula, visto num dia de verdade.

### 4. O que você abre mão (≈ 30 s)

**TELA:** três cartões com uma troca cada. "Papel CDI+: cota estável ⇄ renda que cai quando a Selic cai". "Papel IPCA+: renda que protege da inflação ⇄ cota que balança com o juro real". "Tijolo: menos risco de crédito e aluguel corrigido ⇄ cota que balança com o juro real e renda que depende de vacância e renegociação".

**NARRAÇÃO:**
Nenhum dos três escapa do ciclo; cada um troca um risco por outro. O papel CDI+ dá uma cota mais estável e cobra com uma renda que encolhe quando a Selic cai. O papel IPCA+ protege a renda da inflação e cobra com uma cota que balança. O tijolo tem menos risco de crédito e cobra com a mesma cota que balança, mais a vacância.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de comprar, escreva numa linha: 'se os juros longos subirem um ponto, a cota deste fundo…' e 'se a Selic cair dois pontos, a renda deste fundo…'. Se não souber completar, ainda não entendeu o fundo".

**NARRAÇÃO:**
Um teste rápido, raciocínio nosso: para cada fundo, complete duas frases. Se os juros longos subirem um ponto, a cota faz o quê? Se a Selic cair dois pontos, a renda faz o quê? Quem não consegue completar ainda não sabe o que comprou.

### 6. Aprofundando (≈ 5 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · papel CDI+ quando a Selic sobe e cai", "A2 · papel IPCA+: a renda segue a inflação, a cota segue o juro real", "A3 · tijolo: o aluguel, o cap rate e o juro real", "A4 · o quadro dos cenários", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a Selic mexe na renda do CDI+, e o juro longo real mexe nas cotas do IPCA+ e do tijolo. Agora, cinco partes: as contas de cada tipo, o quadro completo e as crenças erradas.

#### A1 — Papel CDI+ quando a Selic sobe e cai

**TELA:** um CRI de exemplo, "[exemplo]": "paga CDI + 2% ao ano". Duas colunas. "Selic sobe: CDI 10,4% → 14,9% · o CRI passa de 12,4% para 16,9% ao ano". "Selic cai: CDI 14,9% → 12,9% · o CRI passa de 16,9% para 14,9%". Embaixo, a conta do prêmio, marcada "[análise]": "CDI cai 1 ponto → rendimento isento do fundo cai ~1 ponto · CDI líquido de 15% de IR cai só 0,85 → o prêmio sobre a régua encolhe ~0,15 ponto". Um cartão: "cota: quase parada, como o Tesouro Selic (aula 2.4)". Outro: "Selic real: 10,50% (mai/2024) → 15,00% (jun/2025) → 13,75% (set/2026)".

**NARRAÇÃO:**
Um crédito imobiliário que paga CDI mais dois por cento ao ano, de exemplo. Com o CDI em dez vírgula quatro, ele rende doze vírgula quatro. Se a Selic sobe e o CDI vai a catorze vírgula nove, ele passa a render dezesseis vírgula nove. O spread de dois pontos fica igual; o CDI faz o resto.
Foi o que aconteceu entre maio de 2024 e junho de 2025, quando o Copom levou a Selic de dez e meio para quinze por cento. E o caminho contrário começou em março de 2026: cortes até treze vírgula setenta e cinco em setembro. Uma matéria do portal de educação da B3, de abril de 2026, resume o efeito: com a Selic caindo, a renda dos fundos atrelados ao CDI tende a cair na mesma proporção.
A renda não muda no mesmo dia em que o Copom decide. Ela chega conforme os juros de cada crédito são pagos, e o prazo depende de cada contrato.
E a cota? Quase parada, pelo motivo do Tesouro Selic, da aula de juros e preço: a renda se ajusta, então ninguém precisa dar desconto no preço. Foi o KNCR onze caindo só um vírgula dois por cento no dia em que o juro longo saltou.
Um detalhe que pega muita gente. Quando o CDI cai um ponto, o rendimento isento do fundo cai cerca de um ponto. Mas a régua, o CDI líquido de imposto, cai só zero vírgula oitenta e cinco, porque quinze por cento da queda era imposto. Conta nossa: o prêmio sobre a régua encolhe uns quinze centésimos de ponto a cada ponto de corte, como a aula do prêmio já mostrou.

#### A2 — Papel IPCA+: a renda segue a inflação, a cota segue o juro real

**TELA:** dois relógios. O primeiro, "renda", com o ponteiro na inflação: "CRI IPCA + 7% · inflação de 5% → ~12% no ano · inflação de 3% → ~10%". Uma etiqueta: "o IPCA entra no resultado com defasagem (KNIP11: ~2 meses)". O segundo, "cota", com o ponteiro no juro real longo: "taxa de marcação sobe 1 ponto · duration de 4 anos → valor dos créditos cai ~4%". Embaixo: "26/10/2026: IPCA+ 2035 +1,26 ponto · KNIP11 −6,1%".

**NARRAÇÃO:**
No papel IPCA+, os dois relógios são diferentes.
A **renda** segue a inflação, não a Selic. Um crédito que paga inflação mais sete rende perto de doze por cento num ano de cinco de inflação, e perto de dez num ano de três. E a inflação chega ao resultado com atraso: num fundo grande desse tipo, o gestor conta cerca de dois meses entre o índice do mês e o resultado. Um IPCA baixo hoje aparece no provento depois.
A **cota** segue o juro real longo. Você viu na aula de métricas de papel que os créditos são marcados a mercado: se a taxa que o mercado pede por eles sobe, o valor deles cai, mais ou menos a duration vezes a alta. Com duration de quatro anos e alta de um ponto, perto de quatro por cento a menos no patrimônio. E a cota acompanha.
Foi o KNIP onze em vinte e seis de outubro: o juro real longo subiu mais de um ponto e a cota caiu seis por cento, enquanto o provento, que vem do que os devedores pagam, não mudou nada.
O lado bom vale ao contrário: se os juros reais caem, a marcação sobe, e quem tem a cota ganha no preço.

#### A3 — Tijolo: o aluguel, o cap rate e o juro real

**TELA:** a conta do cap rate, da aula 7.11, marcada "[exemplo]": "aluguel líquido (NOI) de R$ 8 milhões por ano · o comprador exige cap rate de 8% → vale R$ 100 milhões · exige 9% → vale ~R$ 88,9 milhões (−11%)". Uma seta: "por que o cap rate exigido sobe? porque a régua real subiu: cap rate ≈ juro real exigido − crescimento real do aluguel". Duas colunas: "juros sobem: o valor cai; dívida em CDI pesa mais (aula 7.12)" e "juros caem: o valor sobe; o fundo consegue emitir cotas; depende de a economia crescer". Um cartão: "lajes corporativas com desconto de até 28% sobre o VP (Bora Investir, abr/2026)".

**NARRAÇÃO:**
No tijolo, a renda é o aluguel. Ele muda devagar: reajuste anual pela inflação, revisão de contrato, vacância. A Selic não entra direto nele.
Mas o preço entra no ciclo pelo **cap rate**, da aula sete ponto onze. Um imóvel que gera oito milhões de aluguel líquido por ano vale cem milhões para quem aceita oito por cento. Se o comprador passa a exigir nove, o mesmo imóvel vale perto de oitenta e nove milhões. Onze por cento a menos, com o mesmo inquilino pagando o mesmo aluguel.
Por que o comprador passaria a exigir mais? Porque, como o aluguel é corrigido pela inflação, o cap rate se compara com um juro **real**, o do Tesouro IPCA+. Pela conta da pesquisa do curso, o cap rate fica perto do juro real exigido menos o crescimento real do aluguel. Juro real longo sobe, o cap rate exigido sobe, o valor cai.
Por isso o tijolo pode sofrer duas vezes com juros altos: o valor dos imóveis cai e, se o fundo tem dívida atrelada ao CDI, a parcela aumenta, como na aula de alavancagem.
Na volta, com os juros caindo, a mesma matéria do portal da B3 descreve o outro lado: os imóveis tendem a se valorizar, as cotas a subir e os fundos conseguem emitir cotas novas. Com um aviso: isso depende de a economia crescer, porque é ela que enche os imóveis. Na mesma matéria, lajes corporativas apareciam com descontos de até vinte e oito por cento sobre o patrimônio, sinal de que o mercado ainda duvidava da recuperação.

#### A4 — O quadro dos cenários

**TELA:** a tabela da abertura, agora preenchida. Colunas: "Selic sobe", "Selic cai", "juro longo real sobe", "juro longo real cai". Linhas. "Papel CDI+ · renda: ↑ / ↓ / quase igual / quase igual · cota: quase parada nos quatro". "Papel IPCA+ · renda: segue o IPCA nos quatro · cota: — / — / ↓ / ↑". "Tijolo · renda: segue o aluguel e a vacância nos quatro (dívida em CDI aperta quando a Selic sobe) · cota: — / — / ↓ / ↑". Um rodapé grande: "a Selic e o juro longo costumam andar juntos, mas não sempre: 26/10/2026, Selic parada, juro longo +1,26 ponto". Outro: "o que fazer com isso numa carteira: módulo 17 (aula 17.14)".

**NARRAÇÃO:**
Junte tudo num quadro, com quatro cenários: Selic sobe, Selic cai, juro longo real sobe, juro longo real cai.
**Papel CDI+:** a renda sobe com a Selic e cai com ela; o juro longo quase não muda nada. A cota fica quase parada nos quatro casos.
**Papel IPCA+:** a renda segue a inflação, seja qual for o cenário. A cota cai quando o juro longo real sobe e sobe quando ele cai.
**Tijolo:** a renda segue os aluguéis e a vacância; se houver dívida em CDI, a Selic alta come parte dela. A cota cai quando o juro longo real sobe e sobe quando ele cai.
Por que separar a Selic do juro longo, se eles costumam andar juntos? Porque nem sempre andam. Em vinte e seis de outubro, a Selic estava parada e o juro longo saltou mais de um ponto, por medo fiscal e eleitoral. Quem olhava só a Selic não entendeu nada daquele dia.
Um limite do quadro: ele mostra a força dos juros com o resto parado. Na vida real, crédito ruim, vacância e cortes de provento se somam. E uma fronteira: este quadro é sobre como **um** fundo se comporta. Como combinar papel e tijolo numa carteira é escolha de composição, assunto do último módulo do curso.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗, cada uma com o caso que a desmonta. "'FII de papel não sofre com juros' ✗ → KNIP11 −6,1% em 26/10/2026". "'Selic subiu, todo FII cai' ✗ → a renda do CDI+ sobe; a cota quase não mexe". "'Tijolo protege dos juros, porque imóvel é real' ✗ → HGLG11 −5,0% e KNRI11 −5,5% no mesmo dia". "'Selic caindo é ótimo para todo FII' ✗ → a renda do CDI+ cai; o prêmio encolhe".

**NARRAÇÃO:**
Quatro crenças erradas.
"Fundo de papel não sofre com juros." Depende do indexador. O papel IPCA+ caiu seis por cento num dia de juro longo em alta.
"A Selic subiu, então todo fundo imobiliário cai." A renda do papel CDI+ sobe com ela, e a cota dele quase não se mexe.
"Tijolo protege dos juros, porque imóvel é coisa real." O imóvel protege da inflação, pelo reajuste do aluguel. Dos juros, não: no mesmo dia, os dois fundos de tijolo caíram cinco por cento ou mais.
"Selic caindo é ótimo para todo fundo." Para a cota do IPCA+ e do tijolo, tende a ser. Para a renda do CDI+, é o contrário: ela cai, e o prêmio sobre a régua encolhe.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: pedir o comportamento dos três tipos no ciclo. Depois, o aprofundamento: ler um dia real com ela.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique o que acontece com a renda e com a cota de um FII de papel CDI+, de um de papel IPCA+ e de um de tijolo quando a Selic cai. Separe renda de cota." A resposta aparece. Marcas: "renda do CDI+ cai ✓"; "cota do IPCA+ e do tijolo tende a subir se os juros longos caírem ✓"; "'todos os FIIs sobem com a Selic caindo' ✗"; "'a renda do IPCA+ cai com a Selic' ✗". Lista "confira": "1 · separou renda de cota", "2 · separou Selic de juro longo", "3 · não recomendou comprar nem vender".

**NARRAÇÃO:**
Peça a explicação, separando renda de cota. Confira três pontos. A resposta tem de dizer que a renda do CDI+ cai com a Selic e que a renda do IPCA+ segue a inflação, não a Selic; um erro comum é misturar os dois. Tem de separar a Selic do juro longo. E não pode virar recomendação de comprar este ou aquele tipo: aqui você estuda como o fundo se comporta.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Num dia, o Tesouro IPCA+ longo subiu 0,9 ponto, a Selic não mudou, um FII de papel CDI+ caiu 0,8% e um de tijolo caiu 4,1%. Explique." Confira: "juro longo real, não Selic ✓; o CDI+ quase não balança porque a renda se ajusta ✓; o tijolo cai pelo cap rate exigido ✓; 'o tijolo teve um problema próprio' sem olhar os pares ✗". "2 · O CDI caiu 2 pontos. Quanto encolhe o prêmio de um FII de papel CDI+ sobre o CDI líquido?" Confira: "~2 × 0,15 = ~0,3 ponto ✓; 'o prêmio não muda, os dois caem 2 pontos' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, dê à IA os números de um dia, com a Selic parada e o juro longo em alta, e peça a explicação. A boa resposta aponta o juro longo real, explica por que o CDI+ quase não balança e liga a queda do tijolo ao cap rate exigido. Desconfie se ela inventar um problema próprio do fundo sem comparar com os parecidos.
Segundo, a conta do prêmio. Com um corte de dois pontos no CDI, o prêmio encolhe cerca de três décimos, pela conta da parte A1. O erro típico da IA é dizer que o prêmio fica igual, porque "os dois caem dois pontos". Esquece o imposto da régua.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: por que a cota caiu (as três conferências)".

**NARRAÇÃO:**
Resumindo: a Selic mexe na renda do papel CDI+; o juro longo real mexe na cota do papel IPCA+ e do tijolo. Antes de dizer o que os juros fazem com um fundo, pergunte qual juro e de que tipo é o fundo.
Na próxima aula, a última do módulo, você vai juntar tudo para investigar uma queda de cota de verdade, separando o que é do mercado, do provento e do fundo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. O Copom corta a Selic em 1,5 ponto ao longo de um ano, e os juros longos reais ficam parados. O que tende a acontecer com a renda e com a cota de um FII de papel CDI+? *(→ §2, A1)*
2. Num dia, a Selic não muda, o Tesouro IPCA+ longo sobe 0,7 ponto, o seu fundo de tijolo cai 3,8% e dois fundos de tijolo parecidos caem 3,5% e 4,2%. O fundo piorou? *(→ §3, A3, A4)*
3. Um amigo diz: "vou para tijolo porque imóvel protege dos juros". O que você responde? *(→ A3, A5)*

<details><summary>Respostas</summary>

1. A renda tende a cair perto de 1,5 ponto (o CDI cai e os CRIs pagam CDI + spread), chegando aos poucos, conforme os juros dos créditos são pagos; a cota quase não se mexe, porque a renda se ajusta; e o prêmio sobre o CDI líquido encolhe ~0,2 ponto (1,5 × 0,15). (§2, A1)
2. Não há sinal disso: os parecidos caíram junto e o juro longo real subiu. É o efeito do cap rate exigido, que sobe com a régua real; a renda dos aluguéis não mudou naquele dia. (§3, A3, A4)
3. O imóvel protege da inflação, pelo reajuste do aluguel; dos juros, não: quando o juro real longo sobe, o cap rate exigido sobe e o valor cai. Em 26/10/2026, HGLG11 e KNRI11 caíram 5% ou mais num dia. (A3, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha três fundos do IFIX (caso de estudo, não recomendação): um de papel com a maior parte em CDI+, um de papel com a maior parte em IPCA+ e um de tijolo. Confirme o tipo e o indexador na composição do relatório gerencial (aula 6.12 A2; aula 7.9 A1).
2. Para cada um, complete as duas frases do §5: "se os juros longos reais subirem um ponto, a cota…" e "se a Selic cair dois pontos, a renda…" (A4).
3. No fundo de papel CDI+, calcule quanto o prêmio sobre o CDI líquido encolheria com um corte de dois pontos (A1).
4. Escolha um dia recente em que o Tesouro IPCA+ longo tenha mudado mais de 0,3 ponto (planilha oficial do Tesouro, comparando datas; aula 3.8 A2, A3). Anote o fechamento dos três fundos nesse dia e no anterior, na tela de cotação do home broker (aula 4.3 A1), calcule a variação e diga se ela bate com o quadro (§3, A4).

## Frase-resumo

> **A Selic mexe na renda do papel CDI+; o juro longo real mexe na cota do papel IPCA+ e do tijolo. Antes de dizer o que os juros fazem com um fundo, pergunte: qual juro, e que tipo de fundo?**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Ciclo de juros | período em que o Copom sobe a Selic (alta) ou a corta (queda); em 2024–2026: 10,50% → 15,00% → 13,75% |
| Juro longo real | o juro acima da inflação pedido em prazos longos, ex.: a taxa do Tesouro IPCA+ 2035 |
| Papel CDI+ | FII de papel cujos créditos pagam CDI + spread; a renda segue a Selic, a cota quase não balança |
| Papel IPCA+ | FII de papel cujos créditos pagam inflação + spread; a renda segue a inflação, a cota segue o juro real |
| Cap rate exigido | o rendimento de aluguel que o comprador pede; sobe com o juro real e derruba o valor do imóvel |
| Defasagem do IPCA | o atraso entre o índice do mês e o resultado do fundo (no KNIP11, ~2 meses) |
| Encolhimento do prêmio | quando o CDI cai, o rendimento isento cai mais que o CDI líquido, e o prêmio diminui |
