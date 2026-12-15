# Aula 4.5 — Liquidez na bolsa: o preço da tela não é o preço de saída

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Como o mercado funciona |
| Duração-alvo | ~9,2 min de narração (≈ 1609 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno mede a liquidez de um ativo de bolsa com quatro sinais (volume financeiro, número de negócios, spread e profundidade do livro), calcula o volume médio diário de 20 a 60 pregões e compara com o tamanho da própria venda, sabe que não existe liquidez mínima oficial (o "R$ 1 milhão por dia" é costume sem fonte), explica o que acontece com a liquidez num dia de pânico (leilão, circuit breaker) e refuta "na bolsa vendo na hora pelo preço da tela". |
| Pré-requisito | Aulas 4.3 (cotação, volume, livro e spread, → aula 4.3 A1, A2, A3) e 2.5 (liquidez no tempo e no preço, → aula 2.5 A1); usa a conta de subir o livro (→ aula 4.4 A1) e o risco de liquidez (→ aula 2.6 A3) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §7, itens "Liquidez" ("quanto dinheiro troca de mão naquela cota por dia. Muita liquidez = spread pequeno e fácil sair. Pouca liquidez = spread grande e você pode ter de baixar o preço para vender. Não existe número oficial… O '~R$ 1 milhão por dia' que circula no mercado é só um costume, sem fonte primária") e "Crença errada" ("se está na bolsa, dá para vender na hora pelo preço da tela… Em fundo de pouca liquidez, o preço da tela é o do último negócio"); §5 e §5.1 (IFIX −5,68% em 26/10/2026, 97 fundos, nenhum subiu) · Caderno `M8-ativo-solido.md` §6 ("Volume médio diário = soma do valor negociado (R$) nos últimos N pregões ÷ N"; exemplo de 5 pregões = R$ 2,0 mi/dia; "use 20 a 60 pregões"; "uma régua de bolso [análise]: compare o que você quer vender com o volume do dia"; onde: app da corretora, site da B3, COTAHIST; "não há norma da CVM ou da B3 que fixe liquidez mínima"; crença "fundo grande e líquido = sólido") e banco B6 · Caderno `M7-metricas-de-fii.md` §7 (26–30/10/2026: "volume do MXRF11 3,7× o normal" no primeiro pregão depois do 2º turno; dados B3 COTAHIST) · `02-metodo-de-analise-fii.md` §3 (liquidez ~R$ 1 mi/dia [convenção, não verificado]) e caso MXRF11 (1.617.116 cotistas) · **CVM, *Guia CVM Como funciona a bolsa*, 1ª ed., out/2020**, https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/guias/guia-cvm-como-funciona-a-bolsa.pdf (lido 2026-12-15): risco de liquidez = "a facilidade com que o ativo pode ser negociado a um preço justo"; **leilões** para "evitar variações bruscas", parâmetros de "quantidade, cotação e negociabilidade"; **circuit breaker**: Ibovespa −10% → 30 minutos; −15% → 1 hora; −20% → suspensão "por prazo definido a seu critério"; não acionado na última meia hora; prorrogação de até 30 minutos · **B3, notícia "Circuit breaker", 18/03/2020**, https://www.b3.com.br/pt_br/noticias/circuit-breaker-8AA8D0CC70EC15A20170EE77591A4B81.htm (lido 2026-12-15): estágio I, −10%, "a negociação é interrompida por 30 (trinta) minutos"; estágio II, −15%, "1 (uma) hora" · seis acionamentos em março de 2020 (9, 11, 12 (duas vezes), 16 e 18): Money Times, "Ibovespa cai 10,26% e circuit breaker é acionado pela sexta vez", https://www.moneytimes.com.br/ibovespa-cai-1026-e-circuit-breaker-e-acionado-pela-sexta-vez/ (via busca, 2026-12-15; imprensa, T3) · régua "posição ÷ volume diário": **[análise]** |
| Caso real | Dois dias de pânico. 26/10/2026: o IFIX cai 5,68%, nenhum dos 97 fundos sobe, e o volume do MXRF11 vai a 3,7 vezes o normal (caderno M6 §5 e M7 §7, B3): havia comprador, mas a preço menor; liquidez no tempo, não no preço. Março de 2020: o circuit breaker da B3 é acionado seis vezes em oito pregões, e a bolsa inteira pára por 30 minutos a cada queda de 10% do Ibovespa: houve momentos em que não dava para vender a preço nenhum. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M6 §7 os itens "Liquidez" e a crença errada, e do caderno M8 §6 o volume médio diário, a régua de bolso [análise], o "onde achar" e o B6 do banco. O julgamento "liquidez é a porta de saída, não a qualidade" (C-M8 §6, crença "grande e líquido = sólido", caso MXRF11 −22,4%) fica como menção, com o ensino na aula 8.8 (GRADE). Lacuna L3 mantida: o "R$ 1 mi por dia" continua sem fonte primária, e a aula diz isso. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7; D8 (liquidez mínima) segue com o dono: a aula ensina as opções e não escolhe. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma pessoa com 2.000 cotas de um fundo, tela mostrando "último: R$ 50,00 · patrimônio na tela: R$ 100.000". Ela aperta "vender tudo". O livro aparece: só 120 cotas a R$ 49,80, depois 80 a R$ 49,10, depois nada até R$ 46,00. O número "R$ 100.000" encolhe. Legenda: "vendo na hora pelo preço da tela?".

**NARRAÇÃO:**
A tela diz que as suas duas mil cotas valem cem mil reais. Mas esse número supõe que alguém compre todas, agora, a cinquenta reais. Se o livro tem só duzentas cotas perto desse preço, o valor de saída é outro. Esta aula ensina a medir, antes de comprar, quanto custa sair.

### 2. O conceito: liquidez na bolsa (≈ 1 min 50 s)

**TELA:** um painel com quatro mostradores. "1 · Volume financeiro (R$ por dia)". "2 · Número de negócios por dia". "3 · Spread". "4 · Profundidade do livro". Abaixo, duas colunas. "Muito líquido: volume alto, muitos negócios, spread pequeno, livro fundo → sai rápido, perto do preço". "Pouco líquido: volume baixo, poucos negócios, spread largo, livro raso → para sair rápido, baixa o preço; ou sai aos poucos". Rodapé: "liquidez = vender rápido e a preço justo (aula 2.5)".

**NARRAÇÃO:**
Você já sabe que liquidez tem duas metades: tempo e preço. Na bolsa, ela tem também um termômetro, e você já conhece as peças dele.
O primeiro sinal é o **volume financeiro**: quanto dinheiro troca de mão naquele ativo por dia. O segundo é o **número de negócios**: quantas trocas acontecem. O terceiro é o **spread** da aula três. O quarto é a **profundidade** do livro: quanto existe à compra perto do preço.
Os quatro costumam andar juntos. Um ativo muito líquido tem volume alto, muitos negócios, spread pequeno e livro fundo: você sai rápido e perto do último preço. Um ativo pouco líquido tem o contrário: para sair rápido, você precisa baixar o preço; para não baixar, precisa vender aos poucos, por dias.
Por isso "está na bolsa" não quer dizer "tem liquidez". Quer dizer que existe um lugar para encontrar comprador. Se o comprador vai estar lá, e a que preço, é o que esses quatro sinais respondem.

### 3. Exemplo real: o dia em que todos quiseram vender (≈ 1 min 30 s)

**TELA:** o dia 26/10/2026, primeiro pregão depois do segundo turno. "IFIX: −5,68% · 97 fundos no índice, nenhum subiu". "MXRF11 (caso de estudo, não recomendação): volume 3,7× o normal". Um livro animado: compradores recuando de preço, vendedores aceitando. Legenda: "havia comprador, mas mais barato: liquidez no tempo, não no preço". Rodapé: "B3; cadernos do curso (M6 §5, M7 §7)".

**NARRAÇÃO:**
Um caso deste ano, como estudo.
Em vinte e seis de outubro de 2026, o primeiro pregão depois do segundo turno da eleição, o índice de fundos imobiliários da B3, o IFIX, caiu cinco vírgula sessenta e oito por cento num dia. Nenhum dos noventa e sete fundos do índice subiu.
Um dos fundos mais conhecidos da bolsa, com mais de um milhão e meio de cotistas, teve nesse dia quase quatro vezes o volume normal. Repare no que isso diz. Havia comprador: quem quis vender, vendeu. Mas vendeu mais barato. Muita gente querendo sair ao mesmo tempo empurra o preço para baixo até aparecer quem compre.
É a liquidez no tempo sem a liquidez no preço, a mesma ideia do Tesouro Prefixado no fim de semana da eleição, que você viu no módulo dois. E aquele é um fundo com mais de um milhão e meio de cotistas. Num fundo pouco negociado, o mesmo dia é pior: o livro de compra some, e o vendedor ou aceita um preço muito menor, ou fica com as cotas.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois cartões. "Ativo líquido: mais gente olhando, preço reage rápido a notícias". "Ativo pouco líquido: às vezes com preço mais baixo ou renda maior, mas a saída é cara e lenta".

**NARRAÇÃO:**
Liquidez também tem preço. Ativos muito negociados reagem rápido a qualquer notícia, porque muita gente olha para eles. Ativos pouco negociados às vezes parecem mais baratos ou pagam mais, mas cobram na saída: spread largo, livro raso e venda aos poucos. Quem compra um ativo pouco líquido precisa ter tempo para sair.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de comprar, divida o que você teria de vender pelo volume médio do dia".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de comprar, faça a conta da saída. Divida o valor que você teria de vender pelo volume médio diário do ativo. Se der uma fração grande de um dia, você vai mexer no preço quando sair.

### 6. Aprofundando (≈ 4 min 40 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o volume médio diário", "A2 · comparar com o tamanho da sua venda", "A3 · onde achar os números", "A4 · quando a bolsa pára: leilão e circuit breaker", "A5 · não existe número oficial, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: liquidez na bolsa se mede com volume, negócios, spread e profundidade, e num dia de pânico pode haver comprador só a preço menor. Agora, cinco partes: a conta do volume médio, a comparação com o tamanho da sua venda, onde achar os números, o que acontece quando a bolsa pára, e o que não existe, com as crenças erradas.

#### A1 — O volume médio diário

**TELA:** a fórmula: "volume médio diário = soma do volume (R$) dos últimos N pregões ÷ N". Exemplo do caderno: "5 pregões: R$ 2,1 mi · 1,7 mi · 2,5 mi · 1,9 mi · 1,8 mi → 10,0 ÷ 5 = R$ 2,0 mi por dia". Um alerta: "use 20 a 60 pregões: um dia atípico engana (26/10/2026: 3,7× o normal)". Uma segunda régua: "número médio de negócios por dia: poucos negócios grandes ≠ muitos negócios pequenos".

**NARRAÇÃO:**
A medida mais usada é o **volume médio diário**: some o volume em reais dos últimos N pregões e divida por N.
Um exemplo. Em cinco pregões, um fundo negociou dois milhões e cem mil, um milhão e setecentos mil, dois milhões e meio, um milhão e novecentos mil e um milhão e oitocentos mil. Soma: dez milhões. Dividido por cinco: dois milhões por dia.
Cinco pregões é pouco. Use de vinte a sessenta, para que um dia atípico não engane. O caso da aula mostra por quê: no dia da eleição, o volume foi quase quatro vezes o normal. Quem olhasse só aquele dia acharia o fundo muito mais líquido do que é.
Olhe também o número médio de negócios. Dois milhões em dez negócios grandes é diferente de dois milhões em três mil negócios pequenos: no segundo caso, há muito mais gente do outro lado do livro.

#### A2 — Comparar com o tamanho da sua venda

**TELA:** uma régua "[análise]": "sua venda ÷ volume médio diário". Três casos: "R$ 5 mil num fundo de R$ 2 mi/dia = 0,25% de um dia → não mexe no preço"; "R$ 80 mil num fundo de R$ 400 mil/dia = 20% de um dia → mexe; vender em alguns dias"; "R$ 500 mil num fundo de R$ 300 mil/dia = 1,7 dia inteiro → vai mexer muito; planejar a saída". Ao lado, o livro da abertura, com a conta da aula 4.4: "2.000 cotas a mercado: 120 a 49,80 + 80 a 49,10 + 1.800 a 46,00 → preço médio ≈ R$ 46,35 (−7,3% do último preço)".

**NARRAÇÃO:**
O volume médio só faz sentido comparado com o tamanho da sua venda. A régua, raciocínio nosso, é dividir um pelo outro.
Vender cinco mil reais num fundo que negocia dois milhões por dia é um quarto de um por cento de um dia: você nem aparece. Vender oitenta mil num fundo de quatrocentos mil por dia é um quinto do dia: já mexe no preço, e o melhor é vender em alguns dias, com ordens limitadas. Vender quinhentos mil num fundo de trezentos mil por dia é mais de um dia inteiro de negócios: a saída precisa ser planejada.
E volte ao livro da abertura, com a conta de subir o livro da aula anterior. Vender as duas mil cotas a mercado levaria cento e vinte a quarenta e nove e oitenta, oitenta a quarenta e nove e dez, e o resto a quarenta e seis. O preço médio fica perto de quarenta e seis e trinta e cinco: sete por cento abaixo do número da tela. É esse o valor de saída, não os cem mil.

#### A3 — Onde achar os números

**TELA:** três lugares. "1 · Home broker: volume e negócios do dia; histórico em gráfico (aula 4.3 A1)". "2 · Site da B3: cotações e volume do pregão por ativo". "3 · Arquivo oficial de cotações históricas da B3 (COTAHIST): data, abertura, máxima, mínima, fechamento, número de negócios, quantidade e volume de cada dia". Uma nota: "os dados da B3 são para uso pessoal (termos de uso da B3)".

**NARRAÇÃO:**
Onde achar esses números.
No home broker, a tela de cotação mostra o volume e os negócios do dia, e muitos têm um gráfico com o histórico.
No site da B3, há as cotações e o volume do pregão de cada ativo.
E, para quem quer a série completa, a B3 publica um arquivo oficial de cotações históricas, com uma linha por ativo por dia: abertura, máxima, mínima, fechamento, número de negócios, quantidade e volume. Com vinte a sessenta linhas desse arquivo, a conta do volume médio sai numa planilha. Os termos da B3 permitem esse uso pessoal.

#### A4 — Quando a bolsa pára: leilão e circuit breaker

**TELA:** dois mecanismos. "Leilão de um ativo: quando o preço ou a quantidade de uma ordem foge dos parâmetros, a negociação daquele ativo é suspensa por um prazo e vira leilão". "Circuit breaker: a bolsa inteira pára. Ibovespa −10% → 30 min; depois −15% → 1 hora; depois −20% → a B3 pode suspender por prazo que definir; não é acionado na última meia hora". Um calendário de março de 2020: "9, 11, 12 (duas vezes), 16 e 18: seis acionamentos em oito pregões". Rodapé: "CVM, Guia (2020); B3, 18/03/2020; contagem de março de 2020: imprensa".

**NARRAÇÃO:**
Há momentos em que a liquidez some por regra.
O primeiro é o **leilão** de um ativo. Quando uma ordem ou o preço de um ativo foge muito dos parâmetros da bolsa, a negociação dele é suspensa por um prazo e vira leilão, para que todos vejam e ajustem as ordens. Enquanto dura, você não vende.
O segundo é o **circuit breaker**, que pára a bolsa inteira. Se o Ibovespa, o principal índice de ações, cai dez por cento, tudo pára por trinta minutos. Se, na volta, a queda chega a quinze, pára por uma hora. Se chega a vinte, a bolsa pode suspender os negócios pelo prazo que definir.
Em março de 2020, no começo da pandemia, isso aconteceu seis vezes em oito pregões. Nesses minutos, não havia preço para ninguém. A regra existe para dar tempo de o mercado respirar, mas lembra uma coisa: a porta de saída pode fechar justamente quando todos correm para ela.

#### A5 — Não existe número oficial, e as crenças erradas

**TELA:** um selo riscado: "liquidez mínima oficial: não existe (nenhuma norma da CVM ou da B3)". Ao lado: "'~R$ 1 milhão por dia': costume de mercado, sem fonte primária". Uma caixa: "o seu critério é uma decisão sua; opções: um piso fixo em R$/dia ou a régua relativa ao seu tamanho (A2)". Depois, quatro frases que ganham ✗: "na bolsa vendo na hora pelo preço da tela", "volume alto num dia = ativo líquido", "líquido = sólido", "o patrimônio da tela é o que tenho".

**NARRAÇÃO:**
Uma coisa que não existe: liquidez mínima oficial. Nenhuma norma da CVM ou da B3 fixa um número. O "um milhão de reais por dia" que circula no mercado é costume, sem fonte. Qual critério usar é decisão sua: um piso fixo em reais por dia, ou a régua relativa ao tamanho da sua venda. A aula mostra as duas e não escolhe por você.
E as crenças erradas.
"Na bolsa, vendo na hora pelo preço da tela." Só se houver comprador nesse preço, na quantidade que você quer. A tela mostra o último negócio.
"O volume foi alto hoje, então é líquido." Um dia atípico engana; use a média de vinte a sessenta pregões.
"Se é líquido, é sólido." Liquidez é a porta de saída, não a qualidade do que está dentro. Um fundo pode ser muito negociado e cair muito. O módulo oito volta a isso.
"O patrimônio que a tela mostra é o que eu tenho." É o valor ao último preço. O valor de saída depende do livro.

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: pedir um diagnóstico de liquidez com os quatro sinais. Depois, o aprofundamento: a conta do volume médio com dados de verdade, a régua do tamanho e o que a IA inventa.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Avalie a liquidez deste fundo com estes dados: volume médio de 40 pregões R$ 1,2 mi, 900 negócios/dia, spread 0,3%, livro [cole]. Eu teria R$ 60 mil para vender." A resposta aparece. Marcas: "usou os quatro sinais ✓"; "comparou com os R$ 60 mil ✓"; "'tem liquidez, está acima de R$ 1 mi, que é o mínimo exigido'" ✗. Lista "confira": "1 · usou os quatro sinais?"; "2 · comparou com o tamanho da SUA venda?"; "3 · chamou o R$ 1 mi de regra?".

**NARRAÇÃO:**
Dê os números à IA, não o nome do fundo, e diga quanto você teria para vender.
Confira três pontos. Se ela usou os quatro sinais: volume, negócios, spread e profundidade. Se comparou com o tamanho da sua venda, que é o que interessa. E se ela tratou o "um milhão por dia" como regra ou mínimo exigido. Não é: é costume. Esse erro aparece muito, porque o número circula em muitos textos.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Calcule o volume médio destes 30 pregões [cole a coluna de volume], e diga se algum dia distorce a média." Confira: "soma ÷ 30 ✓; apontou o dia atípico ✓; 'média = volume de hoje' ✗". "2 · Quantos dias eu levaria para vender R$ 300 mil sem passar de 10% do volume diário?" Confira: "300 mil ÷ (10% × volume médio) ✓; resposta sem conta ✗". "3 · Qual a liquidez deste fundo hoje?" (sem dados) Confira: "pediu os dados ou disse que não tem acesso ✓; inventou volume ✗". Rodapé: "IA sem dados do dia inventa números; dê os dados".

**NARRAÇÃO:**
Três pedidos do aprofundamento.
Primeiro, cole a coluna de volume de trinta pregões, tirada do home broker ou do arquivo da B3, e peça a média e se algum dia distorce. Confira a conta e se ela apontou o dia fora da curva.
Segundo, peça quantos dias levaria para vender um valor sem passar de uma fatia do volume diário, por exemplo dez por cento. Isso é a régua da segunda parte, transformada em plano. Confira se a resposta tem a conta.
Terceiro, um teste: pergunte a liquidez de um fundo hoje, sem dar dados. Se ela responder com números, desconfie: um assistente sem acesso aos dados do dia costuma inventar. A resposta certa pede os dados ou diz que não os tem.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: liquidez na bolsa se mede com volume, negócios, spread e profundidade, e se julga contra o tamanho da sua venda. O preço da tela é o último negócio; o preço de saída depende do livro, e num dia de pânico pode cair muito ou nem existir.
Na próxima aula, o que sai do seu bolso a cada compra e venda, e como calcular o preço médio do que você tem.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Em seis pregões, um fundo negociou R$ 900 mil, R$ 1,1 mi, R$ 4,8 mi, R$ 1,0 mi, R$ 800 mil e R$ 1,2 mi. Qual o volume médio? Algum dia distorce? *(→ A1)*
2. Você tem R$ 150 mil num fundo que negocia, em média, R$ 250 mil por dia, e precisa vender tudo. O que espera, e como faria? *(→ A2, §5)*
3. Um amigo diz: "fundo de bolsa tem liquidez diária, então posso pôr minha reserva de emergência nele". Responda com um caso. *(→ §3, A4, A5)*

<details><summary>Respostas</summary>

1. Soma 9,8 mi ÷ 6 ≈ **R$ 1,63 mi/dia**. O dia de R$ 4,8 mi distorce; sem ele, 5,0 ÷ 5 = R$ 1,0 mi/dia. Use 20 a 60 pregões. (A1)
2. É 60% de um dia de volume: vender tudo de uma vez mexe no preço. Vender aos poucos, em vários dias, com ordens limitadas. (A2, §5)
3. Liquidez no tempo não é liquidez no preço: em 26/10/2026 o IFIX caiu 5,68% num dia; em março de 2020, a bolsa parou seis vezes por circuit breaker. A reserva precisa de liquidez no tempo e no preço (aula 2.5). (§3, A4, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Escolha dois fundos imobiliários: um muito negociado e um pouco negociado (pelo volume do dia no home broker). Para cada um, anote o volume e o número de negócios de 20 pregões (gráfico do home broker ou site da B3) e calcule o volume médio diário (A1, A3).
2. Anote o spread e as quantidades das três primeiras linhas de compra de cada um (aula 4.3) (§2).
3. Para uma venda hipotética de R$ 50 mil, calcule a régua "venda ÷ volume médio" em cada fundo e escreva como você sairia de cada um (A2).
4. Escreva, em uma frase, qual critério de liquidez mínima você usaria e por quê (A5). Sem valores seus.

## Frase-resumo

> **O preço da tela é o último negócio, não o de saída. Meça a liquidez com volume, negócios, spread e profundidade, e julgue contra o tamanho da sua venda.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Volume financeiro | quanto dinheiro trocou de mão num ativo num dia |
| Número de negócios | quantas trocas aconteceram no dia |
| Volume médio diário | soma do volume de N pregões dividida por N (use 20 a 60) |
| Profundidade do livro | quanto existe à compra (ou à venda) perto do preço |
| Valor de saída | quanto você receberia vendendo agora, pelo livro, e não pelo último preço |
| Leilão (de um ativo) | suspensão da negociação de um ativo por um prazo, quando preço ou quantidade fogem dos parâmetros |
| Circuit breaker | parada da bolsa inteira quando o Ibovespa cai 10%, 15% ou 20% |
| Ibovespa | o principal índice de ações da B3 |
| IFIX | o índice de fundos imobiliários da B3 |
| Arquivo de cotações históricas (COTAHIST) | o arquivo oficial da B3 com preços, negócios e volume de cada ativo por dia |
