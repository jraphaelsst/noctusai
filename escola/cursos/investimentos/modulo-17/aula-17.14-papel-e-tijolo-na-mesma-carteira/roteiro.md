# Aula 17.14 — Papel e tijolo na mesma carteira

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras (bloco C · composições por finalidade) |
| Duração-alvo | ~9,9 min de narração (≈ 1.727 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diz o que **papel CDI+, papel IPCA+ e tijolo** fazem pela **renda** e pelo **patrimônio** de uma carteira em cada movimento dos juros (Selic e juro longo real); calcula a renda e o patrimônio de **três proporções** em dois cenários; **escolhe a proporção pela finalidade** (renda alta agora × renda que acompanha a inflação × menos balanço), espalhando o tijolo por segmentos; e explica por que **não apostar no ciclo**: a curva de juros já embute o que o mercado espera, e o ciclo surpreende. |
| Pré-requisito | Aula 17.13 (a renda mês a mês → aula 17.13 A1), aula 7.13 (papel × tijolo no ciclo de juros; o quadro dos cenários → aula 7.13 §3, A1, A2, A3, A4), aula 6.4 (o motor de cada segmento de tijolo → aula 6.4 A1), aula 7.9 (a parte do provento que é inflação → aula 7.9 A1), aula 3.5 (curva de juros e inflação implícita), aula 17.12 (renda nominal × real → aula 17.12 A4), aula 17.9 (tetos → aula 17.9 A2), aula 17.5 (correlação → aula 17.5 A1), aula 17.7 (alocação estratégica × tática → aula 17.7 A4) |
| Fontes (internas, não narradas) | GRADE, linha 17.14 ("dizer o que cada um faz pela renda em cada ciclo de juros e escolher a proporção pela finalidade, sem apostar no ciclo"; C-Pro I 2.6; vem de `02` §9, a escrever, novo) · `02-metodo-de-analise-fii.md` §9 (trazido inteiro): "Não existe prescrição de regulador ou academia para a divisão"; papel ganha com CDI e IPCA altos (em 2025 papel bateu tijolo), riscos de crédito, marcação negativa se juros sobem, renda cai quando a Selic cair (CDI+), PL 6.155 nos papéis novos; tijolo sofre duas vezes com Selic alta (cap rate sobe, valor cai), lajes até ~28% abaixo do VP (coluna B3/Clube FII), ganha quando os juros caem, menos risco de crédito; opiniões de mercado: "50/50 em 2026, inclinando para tijolo com a Selic caindo" (Renova, T4, promocional) e "rebalancear aos poucos e girar CDI → IPCA dentro do papel" (T2v); esqueleto [análise]: papel high grade dividido entre indexadores; tijolo em logística, renda urbana e shopping (WALT longo, bons locatários); teto por fundo e por gestor; reavaliar após a sanção/veto do PL 6.155 — aqui apresentado como **esqueleto de exemplo**, sem dono · `10-benchmarks-premio-papel.md` §1 (curva prefixada de 14–15/12/2026: 2027 13,54% · 2029 13,83% · 2032 14,32% → "mercado não precifica corte relevante do CDI em 2–3 anos" [análise]; Tesouro Transparente, T1) e §3 (CDI −1 ponto → prêmio do CDI+ −~0,15) · dados de 26/10/2026 e 27/11/2026 (KNCR11, KNIP11, HGLG11, KNRI11; IPCA+ 2035) e trajetória da Selic via aula 7.13 §3 · carteira histórica do M17 (`m17/dados.md`): B3 COTAHIST 2025–2026, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP (lido 2026-12-16): correlações mensais fev/2025–nov/2026 KNCR11×HGLG11 −0,21 · KNCR11×KNIP11 +0,50 · HGLG11×XPML11 +0,54; preço no período KNCR11 +2,6% · KNIP11 +4,3% · HGLG11 −3,4% (retorno de preço, sem proventos) **[análise]** · as três proporções, os dois cenários (yields, variações de cota) e o efeito na carteira em 26/10/2026: **[exemplo]** com contas **[análise]** · PL 6.155/2026: aprovado, aguardando sanção até 04/01/2027 (via aula 6.9 A4; texto final [não verificado]) · Da prática: **[análise]** |
| Caso real | 26 de outubro de 2026, com a Selic parada em 13,75%: o juro real do IPCA+ 2035 saltou de 6,76% para 8,02%, e o KNCR11 (papel CDI+) caiu 1,2%, o KNIP11 (papel IPCA+) 6,1%, o HGLG11 e o KNRI11 (tijolo) 5,0% e 5,5% (aula 7.13). Numa conta nossa, três proporções de papel e tijolo teriam caído de 3,0% a 5,1% no dia. E, em 22 meses, o KNCR11 e o HGLG11 andaram em sentidos opostos com frequência (correlação mensal de −0,21). Casos de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (novo na GRADE v1). Promessas cumpridas: aula 7.13 ("como combinar papel e tijolo numa carteira é escolha de composição, assunto do último módulo"; "o que fazer com isso numa carteira: aula 17.14"; o esqueleto de `02` §9) → §2, A1–A4; aula 6.4 ("como juntar segmentos numa carteira é assunto do último módulo") → A3. **Decisões aplicadas por recomendação (dono avalia):** GRADE D6 (Com a IA), D7 (Da prática [análise]), D8 (a proporção é escolha do aluno: a aula mostra as contas e não escolhe), D11. O esqueleto de `02` §9, escrito para uma carteira específica, entra só como exemplo genérico. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas torres de moedas, "papel" e "tijolo", e uma pessoa no meio com uma pergunta: "qual vai ganhar em 2027?". A pergunta é riscada e substituída por outra: "o que cada um faz pela minha renda, e quanto de cada um?".

**NARRAÇÃO:**
Papel ou tijolo? Quase toda conversa sobre fundos imobiliários termina nessa pergunta, e quase sempre na versão errada: "qual vai ganhar no ano que vem?".
Ninguém sabe. A pergunta útil é outra: o que cada um faz pela sua renda quando os juros mudam, e que mistura serve à sua finalidade. É isso que esta aula ensina.

### 2. O conceito: três motores na mesma carteira (≈ 2 min)

**TELA:** três cartões, cada um com duas linhas, "renda" e "cota", retomando a aula 7.13. "**Papel CDI+** · renda: segue a Selic · cota: quase parada". "**Papel IPCA+** · renda: segue a inflação (com ~2 meses de atraso) · cota: balança com o juro longo real". "**Tijolo** · renda: aluguel com reajuste anual, vacância e renegociação · cota: balança com o juro longo real". Embaixo, uma régua de três pontos: "mais CDI+ → mais renda agora, renda que cai com a Selic" · "mais IPCA+ → renda que acompanha a inflação, cota que balança" · "mais tijolo → renda que cresce com o aluguel, menos risco de crédito, cota que balança". Um selo: "a proporção sai da finalidade, não do palpite sobre os juros".

**NARRAÇÃO:**
Na aula sete treze, você viu como cada tipo de fundo reage aos juros. Aqui, o mesmo quadro, olhado como peças de uma carteira.
O **papel atrelado ao CDI** dá renda alta quando a Selic está alta, e a cota quase não se mexe. O preço disso: quando a Selic cai, a renda cai junto.
O **papel atrelado ao IPCA** dá uma renda que acompanha a inflação. O preço: a cota balança com o juro real de longo prazo.
O **tijolo** dá renda de aluguel, que tem reajuste anual e depende de vacância e de renegociação, e tem menos risco de crédito. A cota balança com o juro real, como a do IPCA mais.
Misturar os três é escolher uma combinação desses comportamentos. Mais CDI mais, mais renda agora e mais sensível à Selic. Mais IPCA mais e tijolo, uma renda que acompanha melhor os preços, com uma cota que balança mais.
E a proporção sai da sua finalidade, não de um palpite sobre os juros. Não existe regra de regulador nem da academia para essa divisão; existe a sua finalidade.

### 3. Exemplo real: o dia em que o juro longo saltou (≈ 1 min 40 s)

**TELA:** a tabela de 26/10/2026 (aula 7.13): "IPCA+ 2035: 6,76% → 8,02% · Selic parada em 13,75%". "KNCR11 (papel CDI+) −1,2% · KNIP11 (papel IPCA+) −6,1% · HGLG11 −5,0% e KNRI11 −5,5% (tijolo)". Ao lado, três carteiras "[exemplo]", conta "[análise]" (tijolo = média de HGLG11 e KNRI11): "60% CDI+ · 20% IPCA+ · 20% tijolo → **−3,0%**"; "30% · 30% · 40% → **−4,3%**"; "10% · 30% · 60% → **−5,1%**". Embaixo, 22 meses de correlação mensal (fev/2025–nov/2026): "KNCR11 × HGLG11: **−0,21** · KNCR11 × KNIP11: +0,50 · HGLG11 × XPML11: +0,54". Rodapé: "B3 (COTAHIST), Tesouro Transparente · retorno de preço · casos de estudo, não recomendação".

**NARRAÇÃO:**
O dia vinte e seis de outubro de 2026, que você já viu na aula sete treze. A Selic estava parada. Mas o juro real do Tesouro IPCA mais 2035 saltou mais de um ponto num dia.
O fundo de papel atrelado ao CDI caiu pouco mais de um por cento. O de papel atrelado à inflação, seis. Os dois de tijolo, cinco e cinco e meio.
Agora transforme isso em carteiras. Uma com sessenta por cento de papel CDI mais, vinte de IPCA mais e vinte de tijolo teria caído três por cento no dia. Uma com trinta, trinta e quarenta, pouco mais de quatro. E uma com dez, trinta e sessenta, cinco.
Repare que nenhuma escapou. E repare também no outro lado: em vinte e dois meses, o fundo de papel CDI mais e o de galpões tiveram correlação mensal negativa, de menos zero vírgula vinte e um. Andaram em sentidos opostos com frequência. É isso que torna a mistura útil, como na aula dezessete cinco: os dois não sofrem pelas mesmas razões.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Mais papel CDI+: renda maior agora, cota estável" × "renda que encolhe quando a Selic cai". Outra balança: "mais tijolo e IPCA+: renda que acompanha a inflação" × "cota que balança com o juro real".

**NARRAÇÃO:**
O que você abre mão. Inclinar para o papel atrelado ao CDI dá mais renda agora e uma cota calma, e cobra com uma renda que encolhe quando os juros caem. Inclinar para o tijolo e para o IPCA mais protege melhor a renda da inflação e cobra com uma cota que balança. Não existe mistura sem custo; existe a que combina com o que você quer.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "escreva a proporção como uma frase de finalidade ('renda alta agora, aceitando que ela caia com a Selic') e só depois os números; se a frase muda a cada notícia de juros, é aposta".

**NARRAÇÃO:**
Um teste, raciocínio nosso: escreva a sua proporção primeiro como uma frase de finalidade, e só depois os números. Se a frase muda a cada notícia sobre juros, você não tem uma proporção; tem uma aposta.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o quadro dos ciclos, visto pela carteira", "A2 · a conta de três proporções em dois cenários", "A3 · a proporção pela finalidade", "A4 · não apostar no ciclo", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: três motores, e a mistura sai da finalidade. Agora, cinco partes: o quadro dos ciclos com pesos, as contas de três misturas, como escolher, por que não apostar no ciclo, e as crenças erradas.

#### A1 — O quadro dos ciclos, visto pela carteira

**TELA:** o quadro da aula 7.13 A4, com uma coluna nova, "peso na carteira". Linhas: "papel CDI+ · renda: ↑ com a Selic, ↓ quando ela cai · cota: quase parada". "Papel IPCA+ · renda: segue o IPCA · cota: ↓ quando o juro longo real sobe, ↑ quando cai". "Tijolo · renda: aluguel e vacância; dívida em CDI aperta com a Selic alta (aula 7.12) · cota: ↓ quando o juro longo real sobe, ↑ quando cai". A regra da carteira: "efeito na renda da carteira = soma de (peso × efeito na renda de cada tipo) · efeito no patrimônio = soma de (peso × efeito na cota)". Um rodapé: "Selic e juro longo costumam andar juntos, mas não sempre: 26/10/2026, Selic parada, juro longo +1,26 ponto".

**NARRAÇÃO:**
O quadro da aula sete treze ganha uma coluna: o peso de cada tipo na sua carteira.
E a regra para a carteira é a mesma da aula dezessete quatro, agora para renda e para patrimônio. O efeito na renda da carteira é a soma, tipo por tipo, do peso vezes o que acontece com a renda daquele tipo. O efeito no patrimônio é a soma do peso vezes o que acontece com a cota.
Com isso, qualquer cenário de juros vira uma conta. E um aviso do mesmo quadro: a Selic e o juro de longo prazo costumam andar juntos, mas não sempre. No dia do exemplo, a Selic estava parada e o juro longo subiu mais de um ponto. Por isso a conta separa os dois.

#### A2 — A conta de três proporções em dois cenários

**TELA:** uma tabela "[exemplo], contas [análise]", carteira de R$ 100.000. Premissas: "renda de hoje: papel CDI+ 14% · papel IPCA+ 13% · tijolo 9% ao ano". "Cenário 1 · Selic −3, juro real −1: CDI+ → 11% · IPCA+ 13% · tijolo 9% · cotas: CDI+ 0 · IPCA+ +4% · tijolo +10%". "Cenário 2 · Selic +2, juro real +1: CDI+ → 16% · IPCA+ 13% · tijolo 9% · cotas: CDI+ 0 · IPCA+ −4% · tijolo −10%". Três linhas: "**A · renda agora** (60/20/20): renda R$ 12.800 (R$ 1.067/mês) · C1: renda −14,1%, patrimônio +2,8% · C2: renda +9,4%, patrimônio −2,8%". "**B · equilíbrio** (30/30/40): R$ 11.700 (R$ 975/mês) · C1: −7,7%, +5,2% · C2: +5,1%, −5,2%". "**C · renda real longa** (10/30/60): R$ 10.700 (R$ 892/mês) · C1: −2,8%, +7,2% · C2: +1,9%, −7,2%". Uma seta: "quem tem mais renda hoje é quem mais perde renda quando a Selic cai; quem balança mais o patrimônio é quem menos mexe na renda".

**NARRAÇÃO:**
Três misturas, cem mil reais cada, com premissas de exemplo: o papel CDI mais rende catorze por cento hoje, o IPCA mais treze, o tijolo nove. E dois cenários.
No primeiro, a Selic cai três pontos e o juro real longo cai um. A renda do CDI mais vai a onze; a do IPCA mais e a do tijolo ficam. As cotas: o CDI mais parado, o IPCA mais sobe uns quatro por cento, o tijolo uns dez.
No segundo, o contrário: Selic sobe dois e juro real sobe um.
A mistura A, de renda agora, com sessenta por cento em CDI mais, paga a maior renda hoje: perto de mil e setenta por mês. No cenário de queda de juros, a renda dela cai catorze por cento, e o patrimônio sobe menos de três.
A mistura C, de renda real longa, com sessenta por cento em tijolo, paga a menor renda hoje: perto de oitocentos e noventa. Na queda de juros, a renda quase não muda, e o patrimônio sobe sete.
E no cenário de alta, tudo se inverte.
A lição está na última linha: a mistura que dá mais renda hoje é a que mais perde renda quando a Selic cai; a que mais balança o patrimônio é a que menos mexe na renda. Você não escapa do ciclo; escolhe onde ele bate.
E lembre que os números são de exemplo. Com outras premissas, os percentuais mudam, mas a forma não: quem tem mais papel atrelado ao CDI sente o ciclo na renda; quem tem mais tijolo e IPCA mais sente no patrimônio. Faça a conta com as premissas que você acredita, escritas.

#### A3 — A proporção pela finalidade

**TELA:** três finalidades, cada uma com uma inclinação "[exemplo]". "Renda alta agora, para usar já, aceitando que ela caia com a Selic → inclina para papel CDI+ (tipo A)". "Renda que acompanhe a inflação por muitos anos → inclina para IPCA+ e tijolo (tipo C); lembre que parte do provento do IPCA+ repõe inflação (aula 7.9 A1; aula 17.12 A4)". "Menos balanço do patrimônio → inclina para CDI+ e high grade". Depois, um **esqueleto de exemplo** (`02` §9, [análise], não é recomendação): "1 · papel high grade, dividido entre indexadores (CDI+ e IPCA+)" · "2 · tijolo espalhado por segmentos com motores diferentes — logística, renda urbana, shopping (aula 6.4 A1) —, contratos longos e bons locatários" · "3 · teto por fundo e por gestor (aula 17.9 A2)" · "4 · reavaliar quando a lei do imposto mudar (PL 6.155/2026, aguardando sanção)".

**NARRAÇÃO:**
Como escolher? Pela finalidade.
Se você quer renda alta agora, para usar já, e aceita que ela caia quando a Selic cair, a mistura inclina para o papel atrelado ao CDI.
Se você quer uma renda que acompanhe a inflação por muitos anos, inclina para o IPCA mais e o tijolo. Lembrando, da aula dezessete doze, que parte do provento do IPCA mais só repõe a inflação: para a renda real, isso precisa ser reinvestido.
E se o que pesa é o balanço do patrimônio, inclina para o CDI mais de crédito de boa qualidade.
Um esqueleto de exemplo, que aparece em pesquisas de mercado e organiza a ideia. Primeiro, papel de crédito de boa qualidade, dividido entre os dois indexadores. Segundo, tijolo espalhado por segmentos que têm motores diferentes, como você viu na aula seis quatro: galpões logísticos, renda urbana, shoppings, com contratos longos e bons inquilinos. Terceiro, um teto por fundo e por gestor, da aula dezessete nove. Quarto, uma data para reavaliar tudo quando a lei do imposto mudar, como o projeto que aguarda sanção no fim de 2026.
Não é recomendação. É um jeito de transformar a finalidade em peças.

#### A4 — Não apostar no ciclo

**TELA:** a curva prefixada de 15/12/2026 (`10`): "2027: 13,54% · 2029: 13,83% · 2032: 14,32%" com a leitura "[análise]: o mercado não embute corte relevante do CDI em 2 a 3 anos". Ao lado, a trajetória real da Selic (aula 7.13): "10,50% (mai/2024) → 15,00% (jun/2025) → cortes desde mar/2026 → 13,75% (set/2026)". Um cartão: "26/10/2026: Selic parada, juro longo +1,26 ponto num dia". Duas opiniões de mercado, cada uma com uma etiqueta: "'50/50 em 2026, inclinando para tijolo com a Selic caindo' (gestora, texto promocional) → aposta no ciclo" e "'girar CDI → IPCA dentro do papel, aos poucos' (conteúdo de mercado) → movimento tático (aula 17.7 A4)". Embaixo, a regra: "proporção estratégica escrita pela finalidade · desvio tático só com regra e limite escritos antes · rebalancear de volta".

**NARRAÇÃO:**
E se você souber para onde vão os juros? Duas razões para não montar a carteira em cima disso.
A primeira: o que todo mundo espera já está no preço. A curva de juros prefixados de dezembro de 2026, que você aprendeu a ler no módulo três, pagava treze e meio para 2027, quase catorze para 2029 e catorze e um terço para 2032. Numa leitura nossa, o mercado não embutia nenhum corte grande do CDI nos dois ou três anos seguintes. Para ganhar com a aposta, você precisa acertar algo que o mercado inteiro não está vendo.
A segunda: o ciclo surpreende. A Selic subiu de dez e meio para quinze em um ano, e começou a cair em 2026. E, no dia do exemplo, o juro longo saltou com a Selic parada.
Você vai ouvir opiniões como "metade em cada, inclinando para tijolo porque a Selic vai cair", de uma gestora, num texto de propaganda. Isso é uma aposta no ciclo. Já "trocar aos poucos CDI por IPCA dentro do papel" é um movimento tático, como na aula dezessete sete. Se for fazer algo assim, escreva antes a regra e o limite do desvio, e o caminho de volta à proporção da sua finalidade.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "'Juros vão cair, então tudo em tijolo' ✗ → a curva já embute o esperado; e 26/10/2026 mostrou o juro longo subindo com a Selic parada". "'Papel CDI+ não tem risco de juros' ✗ → a renda cai quando a Selic cai (mistura A: −14% de renda no cenário 1)". "'Tijolo protege a renda da inflação, então protege o patrimônio' ✗ → HGLG11 −5,0% num dia". "'50/50 é neutro' ✗ → 50/50 também é uma aposta: escolha pela finalidade, com a conta".

**NARRAÇÃO:**
Quatro crenças erradas.
"Os juros vão cair, então tudo em tijolo." O esperado já está no preço, e o juro longo pode subir com a Selic parada.
"Papel atrelado ao CDI não tem risco de juros." Tem, na renda: na mistura A, menos catorze por cento quando a Selic cai três pontos.
"O tijolo protege a renda da inflação, então protege o patrimônio." A cota do fundo de galpões caiu cinco por cento num dia.
"Metade em cada é neutro." Metade em cada também é uma escolha, com consequências. Faça a conta com a sua finalidade.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o quadro dos ciclos. Depois, as contas e a escolha.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Para papel CDI+, papel IPCA+ e tijolo, diga o que acontece com a RENDA e com a COTA quando (a) a Selic cai 2 pontos; (b) o juro longo real sobe 1 ponto. Separe renda de cota". Confira: "separou renda de cota ✓"; "disse 'papel não sofre com juros' sem separar CDI+ de IPCA+ ✗"; "misturou Selic e juro longo como se fossem a mesma coisa ✗"; "terminou com 'o melhor agora é tijolo' ✗ (aposta, não método)".

**NARRAÇÃO:**
Peça o quadro, separando renda de cota e Selic de juro longo. Confira três erros: tratar todo papel igual, sem separar CDI mais de IPCA mais; misturar Selic com juro longo; e fechar com um palpite do tipo "o melhor agora é tijolo".
Um teste simples: peça o mesmo quadro duas vezes, uma para a Selic caindo e outra para a Selic subindo. Se as setas de renda do tijolo mudarem junto com a Selic, a IA misturou os motores, e você já sabe onde corrigir.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Carteira de R$ 200.000. Premissas: renda CDI+ 13,5%, IPCA+ 12,5%, tijolo 9,5%. Cenário: Selic −2, juro real −0,5; cotas: IPCA+ +2%, tijolo +5%. Calcule renda e patrimônio para 50/25/25 e 20/30/50. Depois, diga qual serve para 'renda real por 20 anos' e por quê, sem prever juros". Confira: "renda e patrimônio por peso × efeito ✓"; "aplicou a queda da Selic à renda do tijolo ✗"; "usou a curva de hoje como previsão certa ✗"; "esqueceu que parte da renda do IPCA+ é inflação ✗".

**NARRAÇÃO:**
No aprofundamento, peça as contas de duas misturas num cenário e a escolha por uma finalidade. Pegue três erros: aplicar a queda da Selic à renda do tijolo, que é aluguel; tratar a curva de juros como previsão certa; e esquecer que parte da renda do IPCA mais é só inflação devolvida.
Para conferir as contas, refaça uma das misturas à mão: peso vezes renda de cada tipo, somado, antes e depois. Se o seu número e o da IA não baterem, peça a conta linha por linha. E se ela escolher a mistura citando o que os juros vão fazer, peça de novo, só com a finalidade.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: reinvestir, a regra e o efeito acumulado".

**NARRAÇÃO:**
Resumindo: papel CDI mais, papel IPCA mais e tijolo reagem aos juros de jeitos diferentes, na renda e na cota; a mistura escolhe onde o ciclo bate, e a proporção sai da finalidade, não do palpite.
Na próxima aula: o que fazer com o provento que você não gasta. A regra de reinvestir, e o que ela faz em dez anos.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Carteira com 40% papel CDI+, 30% papel IPCA+ e 30% tijolo. Num dia, as cotas fazem −1%, −5% e −4%. Quanto cai a carteira? *(→ A1, §3)*
2. Uma carteira de R$ 100.000 com 50% CDI+ (renda 14%), 20% IPCA+ (13%) e 30% tijolo (9%). A Selic cai 2 pontos e a renda do CDI+ vai a 12%. Quanto muda a renda anual? *(→ A2)*
3. Um amigo diz: "a Selic vai cair, vou pôr tudo em tijolo". Responda com dois argumentos da aula. *(→ A4, A5)*

<details><summary>Respostas</summary>

1. 0,40 × (−1) + 0,30 × (−5) + 0,30 × (−4) = −0,4 − 1,5 − 1,2 = **−3,1%**. (A1, §3)
2. Antes: 7.000 + 2.600 + 2.700 = R$ 12.300. Depois: 6.000 + 2.600 + 2.700 = R$ 11.300 → **−R$ 1.000 por ano (−8,1%)**; só a parte CDI+ mudou. (A2)
3. (a) o esperado já está no preço (curva de juros de dez/2026 sem corte relevante em 2–3 anos); (b) o ciclo surpreende (26/10/2026: juro longo +1,26 com a Selic parada; tijolo −5%); e a proporção deve sair da finalidade, não do palpite. (A4, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo)

1. Escreva a sua finalidade de renda numa frase (A3; §5).
2. Escolha duas proporções de papel CDI+, papel IPCA+ e tijolo e, com as premissas de A2 (ou outras, escritas), calcule renda e patrimônio nos dois cenários.
3. Para o tijolo, liste os segmentos que entrariam e o motor de cada um (aula 6.4 A1).
4. Abra a curva de juros prefixados do dia no Tesouro Direto (módulo 3) e escreva o que ela embute para os próximos 2–3 anos (A4).
5. Conclua: qual proporção serve à sua finalidade, e o que você aceita perder em cada cenário.

## Frase-resumo

> **Papel CDI+, papel IPCA+ e tijolo reagem aos juros de jeitos diferentes, na renda e na cota. A mistura escolhe onde o ciclo vai bater, e a proporção sai da sua finalidade, não do palpite sobre os juros.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Proporção papel × tijolo | a divisão da carteira de renda entre fundos de crédito e fundos de imóveis |
| Efeito na renda da carteira | soma de peso × variação da renda de cada tipo |
| Efeito no patrimônio | soma de peso × variação da cota de cada tipo |
| Aposta no ciclo | mudar a proporção por um palpite sobre os juros |
| Desvio tático | afastamento temporário e limitado da proporção, com regra escrita antes |
| Esqueleto de carteira | a estrutura em peças (tipos, segmentos, tetos), antes dos nomes |
