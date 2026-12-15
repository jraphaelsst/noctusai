# Aula 7.6 — P/VP: preço × patrimônio

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · FII II: métricas e documentos |
| Duração-alvo | ~10,1 min de narração (≈ 1.765 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula o **valor patrimonial por cota (VP/cota)** e o **P/VP** (preço da cota na bolsa ÷ VP/cota); acha o VP oficial no informe mensal e confere a data; explica de onde vem o VP (laudo de avaliação no tijolo, marcação a mercado no papel) e por que ele pode estar velho ou otimista; diz quando um desconto é aviso e quando pode ser oportunidade; explica o achado de que, no papel, o ganho acima da régua vem quase todo do desconto; e critica "P/VP abaixo de 1 é barato". |
| Pré-requisito | Aula 7.1 (os documentos: informe mensal e relatório gerencial); usa a conta da cota (→ aula 5.1 A2), o preço do fundo fechado separado do patrimônio (→ aula 5.4 A4; aula 6.1 A2), juros sobem, preço cai (→ aula 2.4 A1, A4), a marcação a mercado (→ aula 3.6 A1), a emissão abaixo do VP (→ aula 6.8 A4) e a régua (→ aula 3.10 A1) |
| Fontes (internas, não narradas) | Caderno `M7-metricas-de-fii.md` §3 (GRADE: "§3 P/VP → 7.6"): "VP/cota: o patrimônio do fundo dividido pelo número de cotas (MXRF11: R$ 9,16). Está no informe mensal"; "P/VP: preço ÷ VP. Abaixo de 1 = você paga menos do que o patrimônio 'vale no papel'"; crença "P/VP < 1 = barato" ("Pode ser que o mercado não acredite no valor do patrimônio (laudo otimista, crédito ruim)"); "Achado da nossa pesquisa (15/12/2026): nos fundos de papel, quase todo o ganho acima do CDI vem de comprar com desconto. Comprado a P/VP 1,0, um fundo de papel hoje rende mais ou menos o CDI líquido"; O5; banco B6; §6.1 (VP/cota R$ 9,16, média de 12 meses R$ 9,35) · `05-valuation-e-preco-justo.md` §4a (VP/cota = (imóveis pelo laudo + caixa − passivos) ÷ cotas; exemplo hipotético: laudo R$ 1.100 mi, caixa R$ 20 mi, 10 mi de cotas a R$ 100 → VP R$ 112, P/VP 0,89) e §4d (no papel, âncora ~1 porque o VP é marcação; no tijolo, depende da qualidade e da data do laudo, anual, contratado pelo gestor); moldura do laudo a valor justo (Res. CVM 175, Anexo III), https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid_Anexo03.pdf (via `05` §4, lido 15/12/2026) · `10-benchmarks-premio-papel.md` §2 (IFIX P/VP 0,86 e segmento CRI 0,93, fim de nov/2026, cálculo da Pátria no relatório gerencial do HGCR11, Fundos.NET id 1407802; "Medido sobre o VP, o DY desses fundos fica perto do CDI líquido desde 2023 (mediana +0,10 pp em out/2026; CVM informe mensal, campo DY do mês)") e §1 (P/VP de 15 fundos de papel, de 0,65 a 0,99, em 15/12/2026) · `02-metodo-de-analise-fii.md` §3 (P/VP: "VP depende de laudo (tijolo) ou marcação (papel); P/VP baixo pode ser problema real") e §6 (MXRF11: VP/cota R$ 9,1639, PL R$ 5,198 bi) · **Bora Investir (B3)**, "Segurança em FIIs: como analisar além dos números", 03/06/2026 (publicado originalmente no Clube FII), https://borainvestir.b3.com.br/tipos-de-investimentos/renda-variavel/fundos-investimento/seguranca-em-fiis-como-analisar-alem-dos-numeros/ (lido 2026-12-15): a analista "alerta para a armadilha de acreditar em um 'número mágico', como um [dividend yield] elevado ou um [P/VP] descontado"; "nenhum deles sozinho define a segurança" · **Relatório gerencial MXRF11, out/2026**, Fundos.NET id 1399950, https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1399950&cvm=true (lido 2026-12-15): preço de fechamento do mês R$ 8,88 · preço de R$ 8,53 em 15/12/2026: `10` §1 · P/VP do MXRF11 (0,97 em 30/10; 0,93 em 15/12) e "um ponto a mais só pelo desconto": **[análise]**, contas nossas · crença "P/VP < 1 = barato": **[análise]**, sem fonte própria (GRADE L1); a matéria da Bora Investir só alerta contra o "número mágico" · "quando o desconto é oportunidade": **[análise]** · exemplos com fundos inventados: **[exemplo]** |
| Caso real | O MXRF11: valor patrimonial de R$ 9,16 por cota (relatório e informe de outubro de 2026; média de 12 meses de R$ 9,35). A cota fechou outubro a R$ 8,88 (P/VP ≈ 0,97) e estava a R$ 8,53 em 15/12/2026 (P/VP ≈ 0,93). No fim de novembro, o IFIX inteiro negociava a 0,86 do patrimônio, e o segmento de papel a 0,93 (cálculo da Pátria, `10` §2). Casos de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M7 §3 no formato módulo → aulas, com a fórmula do VP e o exemplo de `05` §4a, o achado de `10` §2 e o alerta da Bora Investir (03/06/2026); banco B6 (como P2). A pergunta B21 do caderno (refutar "P/VP 0,70 é barato" com Gramado Parks, high grade × high yield e a tabela de sensibilidade) fica para a aula 7.9, que ensina essas peças; aqui, a P13 refuta a crença só com o que esta aula ensina. O prêmio sobre o CDI líquido é só mencionado (aula 7.7, posterior); a comparação do A4 usa a régua da aula 3.10 por subtração. O cap rate implícito (o P/VP "visto pelo aluguel") é só mencionado (aula 7.11). Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma vitrine com uma nota de R$ 100 dentro de uma caixa, e uma etiqueta de preço: "R$ 90". Uma pergunta: "pechincha?". A caixa gira e mostra uma rachadura: "e se a nota não for de R$ 100?".

**NARRAÇÃO:**
Imagine uma caixa com cem reais dentro, à venda por noventa. Parece pechincha. Mas por que alguém venderia cem reais por noventa? Talvez você saiba de algo que o vendedor não sabe. Ou talvez ele saiba que a nota não vale cem. Esta aula é sobre essa caixa: o preço de uma cota de FII contra o patrimônio que ela representa.

### 2. O conceito: preço na bolsa × patrimônio por cota (≈ 1 min 45 s)

**TELA:** duas réguas paralelas. A de cima: "VP/cota = patrimônio líquido ÷ número de cotas", com um fundo "[exemplo]": "R$ 500 mi ÷ 5 mi de cotas = R$ 100". A de baixo: "preço na bolsa: R$ 90". A conta: "P/VP = 90 ÷ 100 = 0,90 → desconto de 10%". Três faixas: "P/VP < 1: a bolsa paga menos que o patrimônio (desconto)"; "= 1: paga o patrimônio"; "> 1: paga mais (ágio)".

**NARRAÇÃO:**
Duas medidas para a mesma cota.
A primeira é o **valor patrimonial por cota**, o **VP por cota**. Você viu a conta no módulo cinco: o patrimônio líquido do fundo dividido pelo número de cotas. Um fundo com quinhentos milhões de patrimônio e cinco milhões de cotas tem VP de cem reais por cota.
A segunda é o **preço na bolsa**, o que alguém aceita pagar hoje. Como o FII é um fundo fechado, você não resgata a cota pelo patrimônio: vende para outra pessoa, pelo preço que ela pagar. Por isso o preço e o VP andam separados.
O **P/VP** junta os dois: preço dividido pelo VP. Se a cota está a noventa e o VP é cem, o P/VP é zero vírgula nove. Você paga noventa centavos por cada real de patrimônio: um desconto de dez por cento.
Abaixo de um, desconto. Igual a um, você paga o patrimônio. Acima de um, ágio: você paga mais que o patrimônio.
E a pergunta da caixa de cem reais volta: o desconto é uma pechincha ou um aviso? Depende de quanto você confia no número do patrimônio. É isso que o resto da aula ensina.

### 3. Exemplo real: o fundo do curso e o mercado inteiro (≈ 1 min 25 s)

**TELA:** um cartão do MXRF11. "VP/cota: R$ 9,16 (out/2026) · média de 12 meses: R$ 9,35". Duas datas: "30/10/2026: cota R$ 8,88 → P/VP 0,97" e "15/12/2026: cota R$ 8,53 → P/VP 0,93". Embaixo, dois termômetros do fim de novembro de 2026: "IFIX: 0,86" e "fundos de papel (CRI): 0,93". Rodapé: "relatório gerencial MXRF11 out/2026 (Fundos.NET id 1399950); IFIX e segmento CRI: cálculo da Pátria no relatório do HGCR11 (id 1407802), via pesquisa do curso · contas nossas · casos de estudo, não recomendação".

**NARRAÇÃO:**
O fundo que acompanha o curso, o MXRF onze. Em outubro de dois mil e vinte e seis, o VP era de nove reais e dezesseis centavos por cota.
No último dia de outubro, a cota fechou a oito e oitenta e oito. Oito e oitenta e oito divididos por nove e dezesseis: P/VP de zero vírgula noventa e sete. Um desconto de três por cento.
Em quinze de dezembro, a cota estava a oito e cinquenta e três. O P/VP caiu para uns zero vírgula noventa e três. O patrimônio quase não mudou; quem mudou foi o preço.
E o fundo não estava sozinho. No fim de novembro, um cálculo publicado por uma gestora mostrava o IFIX inteiro, o índice dos fundos imobiliários, a zero vírgula oitenta e seis do patrimônio, e os fundos de papel a zero vírgula noventa e três. O mercado todo negociava com desconto.
Repare que o VP também se mexe: a média de doze meses do MXRF onze era nove e trinta e cinco. Por que ele caiu? A parte "Aprofundando" responde.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "P/VP: uma conta rápida, compara fundos parecidos". Do outro: "o VP é um número de outra pessoa (o avaliador, a marcação) e de outra data". Etiqueta: "rápido para filtrar; fraco para decidir sozinho".

**NARRAÇÃO:**
O P/VP é rápido: uma divisão, e você compara fundos parecidos. Em troca, ele depende de um número que você não calculou, feito por outra pessoa e numa outra data: o valor do patrimônio. Serve para filtrar e para fazer perguntas. Não serve, sozinho, para dizer que algo está barato.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "ao ver um P/VP baixo, pergunte primeiro: o VP é de quando, e quem o calculou?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: diante de um desconto grande, antes de pensar em pechincha, faça duas perguntas. O VP é de quando? E quem o calculou? A resposta muda tudo.

### 6. Aprofundando (≈ 5 min 20 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta e onde achar o VP por cota", "A2 · de onde vem o VP: laudo no tijolo, marcação no papel", "A3 · quando o desconto é aviso e quando é oportunidade", "A4 · o achado: no papel, o ganho vem do desconto", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o VP por cota é o patrimônio dividido pelas cotas, o P/VP compara o preço com ele, e o desconto pode ser pechincha ou aviso. Agora, cinco partes: a conta por dentro e onde achar o número oficial, de onde o VP vem, como ler o desconto, um achado da pesquisa do curso sobre os fundos de papel, e as crenças erradas.

#### A1 — A conta e onde achar o VP por cota

**TELA:** a conta do patrimônio por dentro, marcada "[exemplo]" (`05` §4a): "imóveis pelo laudo: R$ 1.100 mi + caixa: R$ 20 mi − dívidas e outras obrigações: R$ 0 = patrimônio R$ 1.120 mi". "÷ 10 mi de cotas = VP R$ 112 por cota". "Cota na bolsa: R$ 100 → P/VP = 100 ÷ 112 ≈ 0,89". Depois, onde achar: "informe mensal estruturado (Fundos.NET): patrimônio líquido · número de cotas · valor patrimonial da cota → o número oficial" e "relatório gerencial, capa: o VP/cota que o gestor repete". Uma etiqueta: "confira as datas: VP do fim do mês × preço de hoje".

**NARRAÇÃO:**
Por dentro, o patrimônio é uma soma. Os imóveis, ou os títulos, pelo valor de avaliação; mais o caixa; menos as dívidas e outras obrigações.
Um exemplo: imóveis avaliados em um bilhão e cem milhões, vinte milhões em caixa e nenhuma dívida. Patrimônio de um bilhão, cento e vinte milhões. Dividido por dez milhões de cotas: VP de cento e doze reais. Se a cota está a cem na bolsa, o P/VP é cem dividido por cento e doze: uns zero vírgula oitenta e nove.
Onde achar o número oficial? No **informe mensal**, o documento padrão da CVM que você conheceu na aula sete um. Ele traz o patrimônio líquido, o número de cotas e o valor patrimonial da cota. O relatório gerencial costuma repetir o VP na capa; é cômodo, mas o oficial é o informe.
Um cuidado com as datas. O VP é do último dia do mês do informe. O preço é o de hoje. Se você divide o preço de dezembro pelo VP de outubro, está comparando dois momentos diferentes. Diga sempre a data de cada um.

#### A2 — De onde vem o VP: laudo no tijolo, marcação no papel

**TELA:** dois caminhos. "Tijolo: o imóvel entra pelo **laudo de avaliação** (valor justo), feito por avaliador contratado, em geral uma vez por ano → o VP fica parado entre um laudo e outro e depende das premissas do avaliador". "Papel: os CRIs entram pela **marcação a mercado** → os juros sobem, o valor dos títulos cai, o VP cai (aula 2.4; aula 3.6)". O caso: "MXRF11: VP médio de 12 meses R$ 9,35 → R$ 9,16 em out/2026, com juros em alta". Uma frase: "o provento não muda com a marcação; o VP muda".

**NARRAÇÃO:**
O VP não é uma medida da natureza. Ele vem de dois jeitos, conforme o fundo.
No **tijolo**, o imóvel entra no patrimônio pelo **laudo de avaliação**: um avaliador contratado estima quanto o imóvel vale, em geral uma vez por ano. Entre um laudo e outro, o VP quase não se mexe. E o laudo depende de premissas do avaliador: quanto de aluguel o imóvel vai render e a que taxa esse aluguel é trazido para hoje.
No **papel**, os títulos entram pela **marcação a mercado**, a mesma regra que você viu no Tesouro, no módulo três: quando os juros sobem, o preço dos títulos que já existem cai. Os CRIs valem menos, e o VP cai.
Foi o que aconteceu com o MXRF onze: a média de doze meses do VP era nove e trinta e cinco, e em outubro estava em nove e dezesseis, num período de juros em alta.
Um detalhe importante: a marcação mexe no VP, não no provento. O provento vem dos juros que os devedores pagam, em dinheiro. A aula de métricas de papel volta a isso.

#### A3 — Quando o desconto é aviso e quando é oportunidade

**TELA:** duas colunas. "Desconto que é aviso": "laudo otimista ou velho (o mercado não acredita no valor do imóvel)" · "crédito ruim (o mercado acha que um devedor não vai pagar)" · "imóvel com vacância longa" · "só este fundo está com desconto; os parecidos, não". "Desconto que pode ser oportunidade [análise]": "o mercado inteiro caiu junto (IFIX 0,86)" · "o desconto veio de juros subindo, e o fundo continua pagando" · "você checou o laudo, o crédito e a renda". Embaixo, o ágio: "P/VP > 1: o mercado paga mais que o patrimônio; uma emissão a esse preço acima do VP favorece quem já é cotista (aula 6.8)".

**NARRAÇÃO:**
Como saber se o desconto é aviso? Pergunte por que o mercado não aceita pagar o patrimônio.
Às vezes, o mercado não acredita no **laudo**: acha que o imóvel vale menos do que o avaliador disse, porque o laudo é otimista ou velho. Às vezes, não acredita no **crédito**: acha que um devedor dos títulos não vai pagar. Às vezes, o imóvel está vazio há muito tempo. E um sinal forte: só aquele fundo está com desconto, enquanto os parecidos não estão.
Quando pode ser oportunidade? Raciocínio nosso, não regra: quando o mercado inteiro caiu junto, como o IFIX a zero vírgula oitenta e seis; quando o desconto veio dos juros subindo e o fundo continua pagando a mesma renda; e, principalmente, quando você conferiu o laudo, o crédito e a renda. As aulas seguintes deste módulo ensinam essas conferências.
E o contrário, o ágio? Um P/VP acima de um quer dizer que o mercado paga mais do que o patrimônio. Você viu na aula seis oito o efeito disso numa emissão: cotas novas vendidas acima do VP favorecem quem já é cotista; abaixo do VP, prejudicam.

#### A4 — O achado: no papel, o ganho vem do desconto

**TELA:** a conta com o MXRF11 [análise]. "Provento: R$ 0,095 × 12 = R$ 1,14 por ano". "Sobre o VP (R$ 9,16): 1,14 ÷ 9,16 ≈ 12,4%". "Sobre o preço de 15/12 (R$ 8,53): 1,14 ÷ 8,53 ≈ 13,4%". "Diferença: ~1 ponto, só pelo desconto". Ao lado, a régua da aula 3.10: "CDI líquido: 11,60%". Um cartão da pesquisa do curso: "15 fundos de papel: medido sobre o VP, o rendimento fica perto do CDI líquido desde 2023 (mediana +0,10 ponto em out/2026; CVM, informe mensal)". A conclusão: "comprado a P/VP 1, um fundo de papel rende mais ou menos o CDI líquido; o extra aparece quando se compra com desconto".

**NARRAÇÃO:**
Agora, um achado da pesquisa do curso, de dezembro de dois mil e vinte e seis, que muda o jeito de ler o P/VP nos fundos de papel.
A conta com o MXRF onze. O provento de nove centavos e meio por mês dá um real e catorze por ano. Sobre o VP, nove e dezesseis, isso é uns doze vírgula quatro por cento. Sobre o preço de dezembro, oito e cinquenta e três, uns treze vírgula quatro. Um ponto a mais, só porque a cota está com desconto. O fundo é o mesmo, a renda é a mesma; o que mudou foi quanto você pagou.
A pesquisa fez a mesma conta com quinze fundos de papel, usando o informe mensal da CVM. Medido sobre o VP, o rendimento desses fundos ficou perto do CDI líquido, a régua da aula três dez, desde dois mil e vinte e três. A diferença mediana em outubro era de um décimo de ponto.
A leitura: comprado a P/VP um, um fundo de papel hoje rende mais ou menos o CDI líquido. O ganho acima da régua aparece quando se compra com desconto. E por isso a pergunta da caixa de cem reais importa tanto no papel: o desconto é o seu ganho extra, desde que os devedores paguem. Quanto de ganho acima da régua pagar pelo risco é a próxima aula.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "P/VP abaixo de 1 é barato." "P/VP 1 é o preço justo." "P/VP acima de 1 é sempre caro." "O VP é o valor real do imóvel." Ao lado da primeira, a frase da Bora Investir (03/06/2026): "a armadilha de acreditar em um 'número mágico'… um P/VP descontado".

**NARRAÇÃO:**
Agora, as crenças erradas.
"P/VP abaixo de um é barato." Pode ser desconfiança justa: o mercado pode não acreditar no laudo ou no crédito. Uma analista ouvida pela Bora Investir, o portal de educação da B3, chamou isso de armadilha do número mágico: nenhum indicador sozinho define a segurança de um fundo.
"P/VP igual a um é o preço justo." No tijolo, depende de o laudo estar certo e atualizado.
"P/VP acima de um é sempre caro." Um fundo pode valer mais que o patrimônio contábil, por exemplo se os contratos de aluguel forem melhores do que o laudo reflete. Pergunte o porquê, como no desconto.
"O VP é o valor real do imóvel." É uma estimativa: um laudo, com premissas, numa data; ou uma marcação que muda com os juros.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: a conta do P/VP. Depois, o aprofundamento: as datas e a leitura do desconto.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Um FII tem patrimônio de R$ [x], [y] cotas e a cota está a R$ [z]. Calcule o VP por cota e o P/VP e diga se é desconto ou ágio." A resposta aparece. Marcas: "VP = patrimônio ÷ cotas ✓"; "P/VP = preço ÷ VP ✓"; "fez VP ÷ preço ✗"; "'P/VP 0,85, está barato, vale comprar' ✗". Lista "confira": "1 · refaça as duas divisões", "2 · a ordem: preço em cima", "3 · nada de 'barato' sem o porquê do desconto".

**NARRAÇÃO:**
Dê à IA o patrimônio, o número de cotas e o preço, e peça o VP por cota e o P/VP. Confira três pontos. Refaça as duas divisões. Veja a ordem: o preço vai em cima; um erro comum é inverter e chegar num número acima de um. E desconfie de qualquer conclusão do tipo "está barato, vale comprar": o curso ensina método, e um P/VP não decide sozinho.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · O VP/cota de um FII de tijolo é R$ 104 pelo informe de setembro, e a cota hoje está a R$ 83. O que eu preciso checar antes de chamar o desconto de oportunidade?" Confira: "data do VP e data do laudo ✓; desconto dos fundos parecidos ✓; vacância e renda ✓; 'P/VP 0,80, compre' ✗". "2 · Um FII de papel tem VP de R$ 98 e paga R$ 1,00 por mês. Calcule o rendimento sobre o VP e sobre um preço de R$ 90." Confira: "12,2% e 13,3% ✓ (A4); diz que a diferença vem do desconto ✓; 'o fundo passou a render mais' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, a leitura do desconto. Descreva um fundo de tijolo com desconto grande e pergunte o que checar antes de chamar de oportunidade. Uma boa resposta fala da data do VP e do laudo, do desconto dos fundos parecidos e da renda. Desconfie de uma ordem de compra.
Segundo, a conta do achado. Dê à IA o VP, o provento e um preço abaixo do VP, e peça o rendimento sobre os dois. Refaça você mesmo. Um erro típico é dizer que o fundo passou a render mais. O fundo rende o mesmo; quem paga menos é que recebe mais por real investido.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: o prêmio sobre o CDI líquido".

**NARRAÇÃO:**
Resumindo: o P/VP compara o preço da cota com o patrimônio que ela representa. O patrimônio vem de um laudo ou de uma marcação, de uma data; por isso um desconto pode ser pechincha ou aviso, e a pergunta é sempre por quê.
Você viu que, no papel, o ganho acima da régua vem do desconto. Na próxima aula, a conta desse ganho: o prêmio sobre o CDI líquido, sempre na mesma conta.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um FII tem patrimônio de R$ 780 milhões e 12 milhões de cotas; a cota está a R$ 52. Calcule o VP por cota e o P/VP e diga se é desconto ou ágio, e de quanto. *(→ §2, A1)*
2. Dois fundos de tijolo têm P/VP de 0,75. No primeiro, todo o segmento está com P/VP perto de 0,78 e o laudo é de dois meses atrás; no segundo, os parecidos estão a 0,95 e o laudo tem 14 meses. Qual desconto parece mais um aviso, e por quê? *(→ A2, A3)*
3. Um fundo de papel paga R$ 0,85 por mês, tem VP de R$ 95 e a cota está a R$ 86. Calcule o rendimento sobre o VP e sobre o preço. De onde vem a diferença? *(→ A4)*

<details><summary>Respostas</summary>

1. VP = 780 ÷ 12 = R$ 65,00; P/VP = 52 ÷ 65 = 0,80 → desconto de 20%. (§2, A1)
2. O segundo: só ele está com desconto (os parecidos estão a 0,95) e o laudo é velho, então o mercado pode não acreditar no valor do imóvel. No primeiro, o desconto é do segmento inteiro, com laudo recente. Nos dois, falta conferir a renda. (A2, A3)
3. Sobre o VP: 10,20 ÷ 95 ≈ 10,7%; sobre o preço: 10,20 ÷ 86 ≈ 11,9%. A diferença (~1,2 ponto) vem só do desconto: o fundo e a renda são os mesmos. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha dois FIIs do mesmo tipo, os dois de tijolo ou os dois de papel (casos de estudo, não recomendação) (aula 6.3 A4).
2. Para cada um, abra o informe mensal mais recente no Fundos.NET e anote o patrimônio líquido, o número de cotas e o valor patrimonial da cota, com a data de referência (A1; aula 7.1 A2).
3. Confira a conta: patrimônio ÷ cotas bate com o VP informado? (A1)
4. Anote o preço de fechamento da cota no último dia do mesmo mês e calcule o P/VP; depois, com o preço de hoje (A1).
5. Se for tijolo, procure no Fundos.NET a data do último laudo de avaliação; se for papel, veja no relatório se a taxa de marcação subiu ou caiu (A2).
6. Escreva, para cada um: "P/VP de [x] em [data]; o desconto (ou ágio) pode vir de…" (A3).

## Frase-resumo

> **O P/VP compara o preço da cota com o patrimônio que ela representa. O patrimônio vem de um laudo ou de uma marcação, de uma data; por isso um desconto pode ser pechincha ou aviso, e a pergunta é sempre por quê.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Valor patrimonial por cota (VP/cota) | patrimônio líquido do fundo ÷ número de cotas |
| P/VP | preço da cota na bolsa ÷ VP/cota |
| Desconto | P/VP abaixo de 1: a bolsa paga menos que o patrimônio |
| Ágio | P/VP acima de 1: a bolsa paga mais que o patrimônio |
| Laudo de avaliação | estimativa do valor de um imóvel feita por avaliador contratado, em geral anual; base do VP no tijolo |
| Marcação a mercado | atualização diária do valor dos títulos pelo preço de hoje; base do VP no papel |
| Patrimônio líquido | ativos (imóveis ou títulos, caixa) menos dívidas e obrigações do fundo |
