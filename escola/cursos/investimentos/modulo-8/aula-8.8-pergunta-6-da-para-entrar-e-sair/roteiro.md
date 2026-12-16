# Aula 8.8 — Pergunta 6: dá para entrar e sair?

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · O que é um ativo sólido |
| Duração-alvo | ~7,5 min de narração (≈ 1.315 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno aplica a **pergunta 6** do checklist: explica por que, sem resgate, a saída de um FII depende de comprador na bolsa; mede o **volume médio diário** de 20 a 60 pregões e o compara com o **tamanho da própria posição** (quantos dias de negócio a venda ocupa); lê **tamanho (PL)** e **número de cotistas**, inclusive o papel legal dos 100 cotistas; sabe que a liquidez encolhe justamente na crise; conhece as **opções de liquidez mínima** (não há número oficial); e refuta a crença "fundo grande e líquido = sólido". |
| Pré-requisito | Aula 4.5 (liquidez na bolsa → aula 4.5 A1, A2, A3, A5) e aula 7.1 (documentos → aula 7.1 A2); usa o fundo fechado sem resgate (→ aula 5.4 A4; aula 6.1 A2), a isenção e os 100 cotistas (→ aula 6.9 A1) e as seis perguntas (→ aula 8.1 A2) |
| Fontes (internas, não narradas) | Caderno `M8-ativo-solido.md` §6 (por que importa: sem resgate, spread maior, crise; volume médio diário, ex. R$ 2,1 + 1,7 + 2,5 + 1,9 + 1,8 mi ÷ 5 = R$ 2,0 mi; 20 a 60 pregões; MXRF11 3,7× o normal no dia seguinte ao 2º turno; régua de bolso [análise]; onde: corretora, B3, COTAHIST; cotistas e PL no informe mensal; cotistas e a isenção, Lei 11.033 art. 3º; "não há norma da CVM ou da B3 que fixe liquidez mínima; o ~R$ 1 mi por dia é costume, sem fonte primária"; "liquidez mínima [referência a definir pelo dono]"; crença "grande e líquido = sólido": MXRF11 ~1,6 milhão de cotistas, −22,4% num mês); objetivo 3 (parte) e 6; banco B6, B15; Checagem 5; "Em aberto" item 7 (GRADE: "§6 Pergunta 6 → 8.8"; Lacuna L3) · **B3, Séries Históricas (COTAHIST_A2026)**, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP (lido 2026-12-15), contas nossas **[análise]** (volume financeiro do lote padrão, média aritmética): MXRF11 ≈ R$ 18,0 mi por dia em 20 pregões (16/11 a 14/12/2026), ≈ R$ 23,3 mi em 60 pregões (17/09 a 14/12), ≈ R$ 15,8 mi nos últimos 5; KNCR11 ≈ R$ 25,6 mi (20 pregões); HGLG11 ≈ R$ 15,1 mi; KNUQ11 ≈ R$ 5,7 mi; RECR11 ≈ R$ 2,6 mi (20 pregões), ≈ R$ 3,6 mi (60 pregões) · **CVM, Dados Abertos, informe mensal FII 2026**, https://dados.cvm.gov.br/dados/FII/DOC/INF_MENSAL/DADOS/inf_mensal_fii_2026.zip (lido 2026-12-15): MXRF11 out/2026, 1.617.116 cotistas (1.616.136 pessoas físicas), PL R$ 5.197.799.914,65; set/2026, 1.570.595 cotistas · `10-benchmarks-premio-papel.md` §3 (maior queda mensal desde 2021: MXRF −22,4%, KNCR −7,5%, KNIP −27,2%) · aula 4.5 §3 (26/10/2026: IFIX −5,68%; volume do MXRF11 ~3,7× o normal) · **Correção do caderno:** o volume médio do MXRF11, "a medir" no caderno, foi medido (≈ R$ 18,0 mi por dia em 20 pregões) · régua "dias de negócio" e "fração do volume" **[análise]** · o "R$ 1 mi por dia" **[não verificado: costume sem fonte primária]** · exemplos com fundos inventados: **[exemplo]** |
| Caso real | **Cinco fundos pela pergunta 6, dezembro de 2026** (casos de estudo, não recomendação): volume médio de 20 pregões de R$ 25,6 mi (KNCR11), R$ 18,0 mi (MXRF11), R$ 15,1 mi (HGLG11), R$ 5,7 mi (KNUQ11) e R$ 2,6 mi (RECR11). E o MXRF11 com 1.617.116 cotistas e R$ 5,2 bi de patrimônio, que mesmo assim teve a maior queda mensal de 22,4%: a porta é larga, e isso não diz nada sobre o que tem dentro. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M8 §6 no formato módulo → aulas; a mecânica do volume médio já estava na aula 4.5, então esta aula a **aplica** à solidez (posição × volume, tamanho, cotistas, crise) e fecha a crença que a aula 4.5 deixou para o módulo 8. Banco B6 em variante nova (P3; o B6 original está na aula 4.5), B15 (P12), Checagem 5 (teste 1; P10). **Novo:** volume médio de cinco fundos medido no COTAHIST. **Decisão aplicada por recomendação (dono avalia), GRADE D8:** "liquidez mínima" ((a) piso fixo em R$ por dia; (b) régua relativa à posição; (c) as duas): a aula ensina as opções e não escolhe. Também D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma sala com uma porta. Na primeira cena, a porta é larga e pouca gente está na sala. Na segunda, a sala pega fogo (rótulo "dia de crise") e todos correm para a mesma porta. Uma porta larga escoa; uma porta estreita entope.

**NARRAÇÃO:**
Antes de entrar numa sala, vale olhar a porta. Num dia comum, qualquer porta serve. No dia em que todo mundo quer sair ao mesmo tempo, a largura da porta decide quem sai, e a que preço. A sexta pergunta do checklist é esta: dá para entrar e sair do fundo?

### 2. O conceito: a porta e o tamanho de quem passa (≈ 1 min 45 s)

**TELA:** três medidas. "1 · Volume médio diário: valor negociado em 20 a 60 pregões ÷ nº de pregões (aula 4.5)". "2 · Sua posição ÷ volume médio = quantos dias de negócio a sua venda ocupa". "3 · Tamanho e base: patrimônio líquido e nº de cotistas (informe mensal) · menos de 100 cotistas = provento perde a isenção (aula 6.9)". Um selo: "FII não tem resgate: para sair, alguém precisa comprar sua cota".

**NARRAÇÃO:**
Um fundo imobiliário não tem resgate. Para sair, alguém precisa comprar a sua cota na bolsa. Se há pouco negócio, você vende mais barato do que o último preço, ou demora dias.
A pergunta seis se responde com três medidas.
A primeira, que você aprendeu na aula quatro cinco: o **volume médio diário**, de vinte a sessenta pregões, para não se enganar com um dia fora do comum.
A segunda é o que muda nesta aula: o volume **comparado com a sua posição**. Divida o valor que você teria para vender pelo volume médio. O resultado é quantos dias de negócio a sua venda ocupa. Uma fração pequena de um dia, você nem aparece. Um dia inteiro ou mais, a saída precisa ser planejada.
A terceira é o **tamanho e a base**: o patrimônio e o número de cotistas, no informe mensal. O número de cotistas tem até um papel legal: com menos de cem, o provento perde a isenção, como você viu na aula seis nove.

### 3. Exemplo real: cinco portas de larguras diferentes (≈ 1 min 30 s)

**TELA:** cinco barras horizontais, "volume médio de 20 pregões (16/11 a 14/12/2026)": "KNCR11 R$ 25,6 mi · MXRF11 R$ 18,0 mi · HGLG11 R$ 15,1 mi · KNUQ11 R$ 5,7 mi · RECR11 R$ 2,6 mi". Ao lado, uma posição de R$ 300 mil "[exemplo]" e quanto ela ocupa: "1,2% · 1,7% · 2,0% · 5,3% · 11,5% de um dia". Embaixo: "MXRF11, out/2026: 1.617.116 cotistas · PL R$ 5,2 bi". Rodapé: "B3, COTAHIST 2026; CVM, informe mensal; contas nossas [análise] · casos de estudo, não recomendação".

**NARRAÇÃO:**
Cinco fundos que você já conhece, medidos no arquivo de cotações da B3, nos vinte pregões até catorze de dezembro de 2026.
O fundo de crédito de primeira linha negociava uns vinte e cinco milhões por dia. O fundo do curso, uns dezoito milhões. O de galpões, uns quinze. O de crédito mais arriscado da mesma gestora, perto de seis. E o fundo de papel com desconto grande, uns dois milhões e meio.
Agora, uma posição de trezentos mil reais. No fundo do curso, ela é menos de dois por cento de um dia: você nem aparece. No menor dos cinco, é mais de onze por cento de um dia: já dá para vender, mas com ordens limitadas e paciência.
E o tamanho: o fundo do curso tinha mais de um milhão e seiscentos mil cotistas e cinco vírgula dois bilhões de patrimônio. A base é enorme. Guarde esse número: ele volta no fim da aula.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Fundos muito negociados: saída fácil, preço que reage a qualquer notícia" × "fundos pouco negociados: às vezes mais desconto e mais yield, saída lenta". Etiqueta: "o desconto de um fundo pouco negociado pode ser, em parte, o preço da porta estreita".

**NARRAÇÃO:**
O que você abre mão. Exigir muita liquidez deixa de fora fundos menores, que às vezes pagam mais. Parte desse rendimento a mais pode ser justamente o preço da porta estreita: quem compra aceita sair devagar. Aceitar pouca liquidez é aceitar que, no dia em que precisar, você vai vender aos poucos, ou mais barato.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "meça a porta pelo tamanho que a sua posição vai ter daqui a alguns anos, não pelo de hoje".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: meça a liquidez pelo tamanho que a sua posição vai ter daqui a alguns anos, somando os aportes, e não pelo tamanho de hoje. A porta que basta para dez mil reais pode não bastar para duzentos.

### 6. Aprofundando (≈ 5 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · posição × volume, com contas", "A2 · a liquidez no dia ruim", "A3 · tamanho e cotistas: o que dizem e o que não dizem", "A4 · bom, médio, ruim e as opções", "A5 · a crença 'grande e líquido = sólido'".

**NARRAÇÃO:**
Até aqui, o básico: a porta, o tamanho de quem passa, e a base de cotistas. Agora, cinco partes: as contas de posição contra volume, a liquidez no dia ruim, o que tamanho e cotistas dizem, as opções de liquidez mínima, e a crença que a aula quatro cinco deixou para este módulo.

#### A1 — Posição × volume, com contas

**TELA:** uma conta "[exemplo]": "posição R$ 450 mil · volume médio de 60 pregões R$ 1,5 mi → 450 ÷ 1.500 = 30% de um dia". "Vender no máximo ~10% do volume do dia [análise, régua de bolso] → R$ 150 mil por dia → ~3 pregões". Uma segunda: "mesma posição num fundo de R$ 18 mi por dia → 2,5% de um dia → uma tarde". Lembrete: "volume do dia ≠ volume médio: use 20 a 60 pregões".

**NARRAÇÃO:**
As contas. Uma posição de quatrocentos e cinquenta mil reais num fundo que negocia um milhão e meio por dia, na média de sessenta pregões: trinta por cento de um dia de negócio.
Quanto dá para vender por dia sem empurrar o preço? Não há regra. Uma régua de bolso, raciocínio nosso: não passar de uns dez por cento do volume do dia. Seriam cento e cinquenta mil por dia, três pregões para sair.
A mesma posição num fundo de dezoito milhões por dia é dois e meio por cento de um dia: sai numa tarde.
Repare que a conta é sobre a média, não sobre o volume de um dia. Um pregão fora do comum engana para os dois lados.

#### A2 — A liquidez no dia ruim

**TELA:** o dia 26/10/2026, da aula 4.5: "IFIX −5,68% · nenhum dos 97 fundos do índice subiu · MXRF11: volume ~3,7× o normal". Duas leituras: "havia comprador (liquidez no tempo) ✓" · "mas a preço menor (liquidez no preço) ✗". Um esboço "[análise]": "fundo pouco negociado num dia assim: o livro de compra encolhe; vender = aceitar preço muito menor ou ficar com as cotas".

**NARRAÇÃO:**
A liquidez que importa é a do dia ruim.
Você viu na aula quatro cinco o dia vinte e seis de outubro de 2026: o índice de fundos imobiliários caiu quase seis por cento, nenhum fundo subiu, e o fundo do curso negociou quase quatro vezes o normal. Havia comprador. Mas a preço menor.
Num fundo pouco negociado, o mesmo dia é pior, raciocínio nosso: o livro de compra encolhe, e quem precisa vender aceita um preço muito menor ou fica com as cotas.
Por isso a pergunta seis não é "dá para vender num dia comum?", e sim "dá para vender no dia em que todo mundo quer?". É a mesma ideia da pergunta um: solidez é aguentar o dia ruim.

#### A3 — Tamanho e cotistas: o que dizem e o que não dizem

**TELA:** o informe mensal do MXRF11: "out/2026 · cotistas 1.617.116 (pessoas físicas 1.616.136) · PL R$ 5.197,8 mi · set/2026: 1.570.595 cotistas". Três leituras. "O que diz: base grande → mais compradores e vendedores; a isenção não corre risco pelos 100 cotistas". "O que diz, se crescer: mais gente entrando (não é prova de qualidade)". "O que não diz: nada sobre renda, crédito, imóveis, dívida ou gestão (perguntas 1 a 5)". Um alerta: "fundo com poucos cotistas → conferir no informe; abaixo de 100 → perde a isenção (prazos na aula 6.9)".

**NARRAÇÃO:**
O tamanho e os cotistas, no informe mensal. O fundo do curso tinha, em outubro de 2026, um milhão seiscentos e dezessete mil cotistas, quase todos pessoas físicas, e cinco vírgula dois bilhões de patrimônio. Um mês antes, eram um milhão quinhentos e setenta mil.
O que isso diz: uma base grande quer dizer muita gente comprando e vendendo todo dia; e a isenção, que exige pelo menos cem cotistas, não corre risco por esse lado. Uma base crescendo diz que muita gente está entrando.
O que isso não diz: nada sobre a renda, o crédito, os imóveis, a dívida ou a gestão. Muita gente entrando não prova que alguém leu os documentos.
E, no outro extremo, um fundo pequeno, com poucos cotistas, pede uma conferência a mais: abaixo de cem, o provento perde a isenção.

#### A4 — Bom, médio, ruim e as opções

**TELA:** a régua: "cotistas < 100 → ruim (por lei, perde a isenção)" · "volume médio: não há liquidez mínima oficial da CVM ou da B3 · '~R$ 1 mi por dia' = costume, sem fonte". As opções: "(a) piso fixo em R$ por dia · (b) régua relativa: sua posição ≤ uma fração do volume médio · (c) as duas". Um lembrete: "a régua relativa muda com a sua posição; o piso fixo, não".

**NARRAÇÃO:**
O que é bom, médio e ruim. Há uma linha que vem da lei: menos de cem cotistas é ruim, porque o provento perde a isenção. No volume, não: nenhuma norma da CVM ou da B3 fixa uma liquidez mínima. O "um milhão por dia" que circula no mercado é costume, sem fonte.
Então é escolha de quem investe, e há três caminhos. Um piso fixo em reais por dia, igual para todos os fundos. Uma régua relativa: a sua posição não pode passar de certa fração do volume médio. Ou as duas juntas. A régua relativa cresce com você; o piso fixo, não. A aula mostra as opções e não escolhe por você.

#### A5 — A crença "grande e líquido = sólido"

**TELA:** o MXRF11 com dois números lado a lado: "1.617.116 cotistas · R$ 18 mi por dia" e "maior queda mensal desde 2021: −22,4%". Uma frase grande: "liquidez é a porta de saída, não a qualidade do que está dentro". Depois, outras três frases com ✗: "muita gente tem, então alguém já analisou", "volume alto hoje = fundo líquido", "fundo pouco negociado é ruim".

**NARRAÇÃO:**
A crença que a aula quatro cinco deixou para este módulo: "fundo grande e líquido é sólido".
O fundo do curso tem mais de um milhão e seiscentos mil cotistas e negocia uns dezoito milhões por dia. E já caiu vinte e dois vírgula quatro por cento num único mês, a maior queda mensal dele desde 2021. Tamanho e liquidez respondem só à pergunta seis. **Liquidez é a porta de saída, não a qualidade do que está dentro.**
Mais três. "Muita gente tem, então alguém já analisou": o número de cotistas não lê documento. "Volume alto hoje, fundo líquido": use a média. E "fundo pouco negociado é ruim": é ruim na pergunta seis, e só nela; pode ser bom nas outras cinco, e você decide se aceita a porta estreita.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, as três medidas. Depois, a conta da sua posição.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[anexo: planilha de volumes dos últimos 60 pregões e informe mensal que eu baixei] Calcule o volume médio de 20 e de 60 pregões, e diga o PL e o número de cotistas, com a fonte." Marcas: "média de 20 e de 60 com a fonte ✓"; "'volume diário de R$ X' a partir de um único dia ✗"; "'fundo líquido, portanto seguro' ✗".

**NARRAÇÃO:**
Dê à IA os volumes e o informe, e peça o volume médio de vinte e de sessenta pregões, o patrimônio e os cotistas, com a fonte. Confira se ela fez a média, e não pegou um dia. E desconfie de qualquer "líquido, portanto seguro".

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Minha posição seria de R$ [valor]. Quantos dias de negócio ela ocupa, e quantos pregões eu levaria para vender sem passar de 10% do volume do dia? Mostre a conta." Confira: "posição ÷ volume médio, e posição ÷ (10% × volume) ✓"; "usou o volume de um dia de pico ✗"; "esqueceu que no dia ruim o volume dos fundos pequenos encolhe ✗".

**NARRAÇÃO:**
No aprofundamento, dê o valor da sua posição e peça quantos dias de negócio ela ocupa e quantos pregões levaria para vender sem passar de dez por cento do volume. Refaça a conta: posição dividida pelo volume médio. E lembre a IA de que, no dia ruim, a porta dos fundos pequenos encolhe.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: o checklist inteiro num fundo real".

**NARRAÇÃO:**
Resumindo: a pergunta seis é a largura da porta, medida pela média de negócios e comparada com o tamanho da sua posição, pensando no dia ruim. E a porta larga não diz nada sobre o que tem dentro.
Na próxima aula, as seis perguntas juntas, num fundo real, até onde os documentos deixam.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um fundo tem 900 mil cotistas e negocia R$ 10 mi por dia. Isso responde quais das seis perguntas, e quais não? *(→ §2, A5; aula 8.1 A2)*
2. Sua posição seria de R$ 240 mil num fundo com volume médio de 60 pregões de R$ 800 mil. Quanto de um dia ela ocupa, e quantos pregões leva para vender sem passar de 10% do volume do dia? *(→ A1)*
3. Um fundo pequeno, com 140 cotistas, paga DY 13,5% e passa bem nas perguntas 1 a 5. O que a pergunta 6 diz dele, e o que você precisa decidir? *(→ A3, A4)*

<details><summary>Respostas</summary>

1. Só a **pergunta 6** (entrar e sair), e bem. Não responde a renda (1), concentração (2), qualidade (3), dívida (4) nem gestão (5). (§2, A5; aula 8.1 A2)
2. 240 ÷ 800 = **30% de um dia**; 10% do volume = R$ 80 mil por dia → **3 pregões**. (A1)
3. A pergunta 6 é fraca: base pequena, perto do limite de 100 cotistas (risco para a isenção) e provavelmente pouco volume. Você decide pela sua regra de liquidez mínima (A4) e acompanha os cotistas no informe mensal. (A3, A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Use os FIIs dos exercícios anteriores (casos de estudo, não recomendação).
2. Calcule o volume médio de 20 e de 60 pregões de cada um (aula 4.5 A3).
3. No informe mensal mais recente, anote o PL e o número de cotistas (A3).
4. Escolha um valor de posição futura (por exemplo, quanto você pensa ter em 5 anos) e calcule quanto de um dia ela ocupa em cada fundo, e quantos pregões levaria a 10% do volume (A1).
5. Escreva a nota da pergunta 6 (boa, atenção, fraca) de cada fundo, e qual das três opções de liquidez mínima você usaria (A4).

## Frase-resumo

> **A pergunta 6 é a largura da porta, medida pela média de negócios e comparada com a sua posição, pensando no dia ruim. A porta larga não diz nada sobre o que tem dentro.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Volume médio diário | valor negociado em N pregões ÷ N (use 20 a 60) |
| Dias de negócio da posição | sua posição ÷ volume médio diário |
| Régua de bolso dos 10% | vender até ~10% do volume do dia para não empurrar o preço (raciocínio nosso, não regra) |
| Base de cotistas | número de cotistas no informe mensal; abaixo de 100, o provento perde a isenção |
| Liquidez no tempo × no preço | conseguir vender × conseguir vender sem perder preço |
