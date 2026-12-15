# Aula 11.7 — Índices e ETFs de ações

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Ações |
| Duração-alvo | ~8,0 min de narração (≈ 1.396 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica o que é um índice de ações e lê a metodologia do Ibovespa (o que entra, o que sai, como cada ação pesa, quando a carteira muda, e por que ele é um índice de retorno total); calcula o peso de uma ação numa carteira ponderada por valor de mercado em circulação; explica o ETF de ações como um fundo que copia o índice e é negociado na bolsa; diz o que o ETF não faz (não tem a isenção de R$ 20 mil das ações, não bate o índice); e refuta "o Ibovespa é a média das ações" e "o ETF é uma ação". |
| Pré-requisito | Aula 11.1 (valor de mercado e ações em circulação, → aula 11.1 §3, A3); aula 5.6 (o ETF como fundo que copia um índice, → aula 5.6 A2); usa o IFIX (→ aula 6.11 A3), as ações em circulação do Novo Mercado (→ aula 11.4 A2) e a especificação dos códigos (→ aula 11.2 A5) |
| Fontes (internas, não narradas) | GRADE: "a escrever" (C-Pro I 1.8) · **B3, Metodologia do Índice Bovespa**, https://www.b3.com.br/data/files/9C/15/76/F6/3F6947102255C247AC094EA8/IBOV-Metodologia-pt-br__Novo_.pdf (lido 2026-12-15): objetivo ("indicador do desempenho médio das cotações dos ativos de maior negociabilidade e representatividade"); tipo: "índice de retorno total"; elegíveis: "ações e units exclusivamente de ações de companhias listadas na B3"; inclusão (4.1 a 4.4: 85% do somatório dos índices de negociabilidade nas 3 carteiras anteriores; presença em 95% dos pregões; volume ≥ 0,1% do mercado à vista; não ser penny stock); exclusão (5.1 a 5.4); ponderação pelo "valor de mercado do free float", com limite de duas vezes a participação pelo índice de negociabilidade e de 20% por companhia · **B3, página do Ibovespa**, https://b3.com.br/pt_br/market-data-e-indices/indices/indices-amplos/ibovespa-b3.htm (lido 2026-12-15): criado em 1968; rebalanceamento "quadrimestral (1ª segunda-feira de janeiro, maio e setembro)"; tipo de retorno "Total" · **B3, notícia de 17/11/2026**, https://www.b3.com.br/pt_br/noticias/ibovespa-b3-tera-bdrs-de-empresas-brasileiras-a-partir-de-maio-de-2027-entenda-as-novas-regras.htm (lido 2026-12-15): BDRs de empresas brasileiras entram a partir do rebalanceamento de maio de 2027, com metade do peso, e peso cheio em setembro de 2027; limite conjunto de 10%; primeira mudança de metodologia desde 2013 · **B3, página do BOVA11**, https://borainvestir.b3.com.br/cotacoes/etfs/bova11/ (lido 2026-12-15): "iShares Ibovespa Fundo de Índice" · **B3, COTAHIST 2026** (lido 2026-12-15): BOVA11, especificação "CI", fechamento de R$ 161,50 em 14/12/2026, volume de R$ 729 milhões no dia · **Receita Federal, Perguntas e Respostas IRPF 2026**, perg. 707, https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/dirpf/p-r-irpf-2026-v1-00-2026-04-23.pdf (lido 2026-12-15): a isenção das alienações de até R$ 20.000,00 no mês não se aplica "às negociações de quotas dos fundos de investimento em índice de ações" · Res. CVM 175, Anexo Normativo V (fundo de índice): aula 5.6 A2 · alíquota do ganho na venda de cota de ETF de ações na bolsa: **[não verificado]**, não narrada (a aula diz "tributado, sem a isenção" e manda a 11.8 e o contador) · taxa de administração do BOVA11 e o destino dos dividendos recebidos pelo fundo: **[não verificado: fontes secundárias divergem]**, não narrados · conta de pesos com três empresas e o valor de mercado em circulação da WEG (≈ R$ 69 bi): **[exemplo]** e **[análise]**, aproximação nossa (a B3 usa a própria definição de free float) |
| Caso real | O Ibovespa, o índice mais antigo da B3 (1968), e o BOVA11, um ETF que o copia. O Ibovespa é de retorno total, revisto a cada quatro meses, pesa cada ação pelo valor de mercado das ações em circulação, com teto de 20% por empresa, e vai mudar pela primeira vez desde 2013: a partir de maio de 2027, aceita BDRs de empresas brasileiras. O BOVA11 fechou a R$ 161,50 em 14/12/2026 e negociou R$ 729 milhões no dia; na B3, a especificação dele é "CI", cota de fundo, não ação. Casos de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero. A aula 5.6 apontou a regra de imposto da venda de ETF para o "módulo 13"; pela GRADE, o 13 trata de câmbio, BDR, ETF internacional e derivativos. Aqui fica a parte verificada (ETF de ações sem a isenção de R$ 20 mil); a alíquota fica [não verificado]. Escolher ETF ou ações como estratégia, e rebalancear a carteira, é só mencionado (módulo 17). Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um telejornal inventado: "Ibovespa sobe 1,2% hoje". Um balão: "subiu o quê? de quem?".

**NARRAÇÃO:**
"O Ibovespa subiu um vírgula dois por cento hoje." Você ouve isso todo dia. Mas o que subiu? É a média das ações? Todas pesam igual? E por que existe um fundo que só faz copiar esse número? Esta aula abre o índice por dentro.

### 2. O conceito: o índice é uma carteira com regras (≈ 1 min 40 s)

**TELA:** uma cesta com várias ações, cada uma de um tamanho. Rótulo: "índice = uma carteira teórica, com regras públicas: quem entra, quanto pesa, quando muda". Ao lado, um fundo copiando a cesta: "ETF = um fundo que compra a cesta e vende cotas na bolsa (aula 5.6 A2)". Embaixo: "Ibovespa (ações) · IFIX (fundos imobiliários, aula 6.11 A3)".

**NARRAÇÃO:**
Um **índice** é uma carteira teórica de ações, montada por regras públicas: quais ações entram, quanto cada uma pesa e quando a lista muda. O valor do índice sobe e desce com essa carteira. Ninguém precisa ter as ações para o índice existir; ele é uma conta.
O mais conhecido é o **Ibovespa**, da B3. Você já viu outro, o IFIX, dos fundos imobiliários. A lógica é a mesma.
E existe um jeito de comprar a cesta inteira de uma vez: o **ETF**, o fundo de índice que você viu na aula cinco ponto seis. Ele compra as ações na proporção do índice e vende cotas na bolsa, como se fossem uma ação. Com uma cota, você tem um pedaço de todas as empresas da cesta.

### 3. Exemplo real: Ibovespa e BOVA11 (≈ 1 min 30 s)

**TELA:** um cartão do Ibovespa, "caso de estudo": "criado em 1968 · ações e units de empresas listadas · peso pelo valor de mercado das ações em circulação · teto de 20% por empresa · revisão a cada 4 meses: 1ª segunda-feira de janeiro, maio e setembro · índice de retorno total". Um alerta: "maio de 2027: entram BDRs de empresas brasileiras, metade do peso; peso cheio em setembro; teto conjunto de 10% · primeira mudança de metodologia desde 2013". Ao lado, o BOVA11: "iShares Ibovespa Fundo de Índice · especificação 'CI' · R$ 161,50 em 14/12/2026 · R$ 729 mi negociados no dia". Rodapé: "B3, metodologia e página do Ibovespa; notícia de 17/11/2026; COTAHIST".

**NARRAÇÃO:**
O Ibovespa existe desde mil novecentos e sessenta e oito. Entram ações e units de empresas listadas na B3. Cada uma pesa pelo valor de mercado das suas ações em circulação, e nenhuma empresa pode passar de vinte por cento. A carteira é revista a cada quatro meses: na primeira segunda-feira de janeiro, maio e setembro.
E vem mudança. Em novembro de dois mil e vinte e seis, a B3 anunciou que, a partir de maio de dois mil e vinte e sete, o índice vai aceitar BDRs de empresas brasileiras, com limite conjunto de dez por cento. É a primeira mudança de metodologia desde dois mil e treze.
Do lado do ETF, um exemplo: o BOVA11, que copia o Ibovespa. Em catorze de dezembro, fechou a cento e sessenta e um e cinquenta e negociou setecentos e vinte e nove milhões de reais. Na B3, a especificação dele não é ação: é "CI", cota de fundo.

### 4. O que você abre mão (≈ 30 s)

**TELA:** três trocas. "ETF: leva a média, não escolhe empresa". "Paga uma taxa de administração todo ano, que o índice não paga". "Na venda com lucro: sem a isenção de R$ 20 mil das ações (Receita, perg. 707)".

**NARRAÇÃO:**
Com um ETF, você leva o mercado inteiro, as boas e as más empresas, na proporção do índice. Paga uma taxa de administração todo ano, então o fundo tende a ficar um pouco atrás do índice. E, na venda com lucro, não tem a isenção de vinte mil reais por mês que vale para ações; o detalhe está na próxima aula.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de comprar um ETF, leia o índice que ele copia".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: o ETF é tão bom quanto o índice que ele copia. Antes de comprar um, leia a metodologia do índice: o que entra, quanto pesa, quando muda.

### 6. Aprofundando (≈ 5 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · quem entra e quem sai do Ibovespa", "A2 · como cada ação pesa", "A3 · retorno total: e os dividendos?", "A4 · o ETF por dentro", "A5 · ler o código, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: índice é carteira com regras, ETF é o fundo que a copia. Agora, cinco partes: as regras do Ibovespa, a conta dos pesos, o que é retorno total, o ETF por dentro, e as crenças erradas.

#### A1 — Quem entra e quem sai do Ibovespa

**TELA:** quatro filtros de entrada: "1 · estar entre as mais negociadas, que somam 85% do índice de negociabilidade nas 3 carteiras anteriores"; "2 · negociar em pelo menos 95% dos pregões"; "3 · ter pelo menos 0,1% do volume do mercado à vista"; "4 · não ser 'penny stock' (ação de preço muito baixo)". Depois, a saída: "deixar de cumprir 2 critérios · ficar fora dos 90% mais negociados · virar penny stock · entrar em situação especial". Uma etiqueta: "o critério é negociação, não qualidade".

**NARRAÇÃO:**
Para entrar no Ibovespa, uma ação passa por quatro filtros, olhando os últimos doze meses, as três carteiras anteriores. Tem de estar entre as mais negociadas: as que, somadas, respondem por oitenta e cinco por cento de um indicador de negociabilidade. Tem de negociar em pelo menos noventa e cinco por cento dos pregões. Tem de ter pelo menos zero vírgula um por cento do volume. E não pode ser uma "penny stock", uma ação de preço muito baixo.
Sai quem deixar de cumprir dois critérios, cair muito na negociação, virar penny stock ou entrar numa situação especial, como recuperação judicial.
Repare no que o filtro mede: negociação. Estar no Ibovespa não é selo de qualidade; é sinal de liquidez.

#### A2 — Como cada ação pesa

**TELA:** a conta, marcada "[exemplo]": seis empresas, valor de mercado em circulação em R$ bi: "A 40 · B 20 · C 15 · D 10 · E 10 · F 5 · total 100". "Pesos sem teto: 40% · 20% · 15% · 10% · 10% · 5%". "Teto de 20% por empresa: A cai para 20%; o excedente vai para as outras na proporção; B e C passariam de 20% e também são cortadas; o resto vai para D, E e F". "Pesos finais: 20% · 20% · 20% · 16% · 16% · 8%". Ao lado, a WEG: "valor de mercado ≈ R$ 199 bi × 34,8% em circulação ≈ R$ 69 bi [análise]". Um aviso: "há também um teto pela negociabilidade: até 2 vezes o peso que a ação teria pelo índice de negociabilidade".

**NARRAÇÃO:**
No Ibovespa, cada ação pesa pelo **valor de mercado das ações em circulação**, não pelo valor de mercado total. A parte do controlador não conta, porque não está no mercado.
Faça a conta com seis empresas: quarenta, vinte, quinze, dez, dez e cinco bilhões em circulação, cem no total. Sem teto, os pesos seriam esses mesmos números, em por cento. Mas há um teto de vinte por cento por empresa. A primeira cai para vinte, e o que sobra vai para as outras, na proporção delas. Com isso, a segunda e a terceira passariam de vinte e também são cortadas. No fim: vinte, vinte, vinte, dezesseis, dezesseis e oito.
A WEG, por exemplo, vale uns cento e noventa e nove bilhões na bolsa, mas só trinta e quatro vírgula oito por cento está em circulação: uns sessenta e nove bilhões contam para o peso.
E há um segundo teto, ligado à negociação: uma ação não pode pesar mais que o dobro do que pesaria se o critério fosse só o quanto ela é negociada.
Consequência: o índice sobe um por cento se as empresas grandes sobem, mesmo que a maioria das pequenas caia. Não é uma média simples.

#### A3 — Retorno total: e os dividendos?

**TELA:** dois gráficos de um mesmo índice inventado, "[exemplo]": "só preço: o preço cai na data 'ex' de cada dividendo (aula 11.3 §4)"; "retorno total: o dividendo é tratado como reinvestido no próprio índice → a linha não cai na data 'ex'". Rodapé: "B3: o Ibovespa é um índice de retorno total". Ao lado: "para comparar o seu resultado com o índice, some os proventos que você recebeu".

**NARRAÇÃO:**
Você viu na aula onze ponto três que, na data "ex" de um dividendo, o preço da ação tende a cair. Num índice só de preço, essa queda puxaria o índice para baixo, como se o investidor tivesse perdido dinheiro, quando na verdade recebeu o provento.
O Ibovespa não faz isso. Pela metodologia da B3, ele é um índice de **retorno total**: os proventos são tratados como reinvestidos no próprio índice.
O que isso muda para você? Se quiser comparar a sua carteira com o Ibovespa, some os proventos que recebeu. Comparar só o preço das suas ações com um índice de retorno total faz a sua carteira parecer pior do que foi.

#### A4 — O ETF por dentro

**TELA:** um esquema. "Grandes participantes entregam a cesta de ações e recebem cotas, em lotes · ou devolvem cotas e recebem as ações (aula 5.6 A2)". "Você compra e vende cotas na bolsa, de outro investidor, como uma ação". "Taxa de administração: sai do patrimônio do fundo, todo dia". Um gráfico: "índice × ETF: o ETF fica um pouco atrás (taxa e custos)". Uma lista "confira antes": "1 · qual índice copia"; "2 · taxa"; "3 · volume na bolsa"; "4 · o que faz com os dividendos das ações (regulamento)".

**NARRAÇÃO:**
Por dentro, o ETF funciona assim. Grandes participantes do mercado entregam ao fundo a cesta de ações, em lotes, e recebem cotas novas; ou devolvem cotas e recebem as ações. É isso que mantém o preço da cota perto do valor das ações dentro do fundo.
Você não faz nada disso. Você compra e vende cotas na bolsa, de outro investidor, como faria com uma ação.
O fundo cobra uma taxa de administração, que sai do patrimônio todos os dias. Por isso o ETF tende a ficar um pouco atrás do índice.
Antes de comprar um, confira quatro coisas: o índice que ele copia, a taxa, o volume negociado e o que ele faz com os dividendos das ações que tem. Essa última está no regulamento.

#### A5 — Ler o código, e as crenças erradas

**TELA:** os códigos com a especificação da B3: "BOVA11 · CI (cota de fundo de índice)"; "TAEE11 · UNT (unit, aula 11.2)"; "um FII · CI". Uma tabela: "ação no mercado à vista: isenção até R$ 20 mil de vendas no mês · cota de ETF de ações: sem isenção (Receita, perg. 707)". Depois, três frases que ganham ✗: "o Ibovespa é a média das ações" → "pesa pelo valor em circulação (A2)"; "o ETF é uma ação" → "é cota de fundo, 'CI' (A5)"; "o ETF rende exatamente o índice" → "fica um pouco atrás: taxa e custos (A4)".

**NARRAÇÃO:**
Um ETF de ações costuma terminar em onze, como as units e os fundos imobiliários. Para saber o que o código é, olhe a especificação da B3: o BOVA onze é "CI", cota de fundo.
E isso tem consequência no imposto. A venda de ações tem uma isenção para quem vende até vinte mil reais no mês. A venda de cotas de ETF de ações não tem: a Receita diz isso com todas as letras. O cálculo do imposto é assunto da próxima aula.
E três crenças erradas.
"O Ibovespa é a média das ações." Pesa pelo valor de mercado em circulação.
"O ETF é uma ação." É cota de fundo.
"O ETF rende exatamente o índice." Fica um pouco atrás, por causa da taxa e dos custos.
Montar uma carteira com ETFs e rebalanceá-la é estratégia: fica para o módulo dezessete.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: o que é o Ibovespa e o ETF. Depois, o aprofundamento: os pesos e o imposto.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Como é calculado o Ibovespa e o que é um ETF que o copia?" Marcas: "pesa pelo valor de mercado do free float ✓"; "as 50 maiores empresas, peso igual ✗"; "revisão trimestral ✗ (é a cada 4 meses)". Lista "confira": "1 · peso pelo free float, teto de 20%"; "2 · revisão em janeiro, maio e setembro"; "3 · retorno total"; "4 · BDRs a partir de maio de 2027".

**NARRAÇÃO:**
Faça a pergunta e confira: o peso pelo valor das ações em circulação, com teto de vinte por cento por empresa; a revisão a cada quatro meses, não a cada três; e o retorno total. Se a resposta for anterior a novembro de dois mil e vinte e seis, ela não saberá dos BDRs.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Quatro empresas com valor de mercado em circulação de R$ 50 bi, 25 bi, 15 bi e 10 bi. Calcule os pesos com teto de 20% por empresa." Confira: "4 × 20% = 80%: com só quatro empresas, um teto de 20% não fecha 100%; a IA deveria apontar isso ✓"; "devolveu pesos que somam 100% com alguma acima de 20% ✗". "2 · Vendi R$ 15.000 em cotas de BOVA11 num mês, com lucro. Estou isento?" Confira: "não; a isenção não vale para ETF ✓; 'isento, abaixo de R$ 20 mil' ✗".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, os pesos com teto, e uma armadilha de propósito: com só quatro empresas e teto de vinte por cento, a conta não fecha, porque quatro vezes vinte dá oitenta. A resposta certa é apontar isso. Se a IA devolver pesos que somam cem, com alguma acima de vinte, ela fez a conta sem pensar na regra.
O segundo, o imposto. A isenção de vinte mil não vale para ETF. Se a IA disser que está isento, corrija com a pergunta setecentos e sete da Receita.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: um índice é uma carteira com regras públicas. O Ibovespa escolhe pela negociação, pesa pelo valor em circulação, com teto de vinte por cento, e conta os dividendos como reinvestidos. O ETF copia o índice, é cota de fundo, fica um pouco atrás pela taxa e não tem a isenção de vinte mil.
Na próxima aula, a última do módulo: o imposto das ações para a pessoa física.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma empresa vale R$ 80 bilhões na bolsa e 25% das ações estão em circulação. Que valor conta para o peso dela no Ibovespa? *(→ A2)*
2. Num mês, as 5 maiores empresas do índice subiram 4% e as outras 70 caíram 1%. O índice pode ter subido? *(→ A2)*
3. Você vendeu R$ 12.000 em cotas de um ETF de ações, com lucro, num mês em que não vendeu mais nada. Tem a isenção das ações? *(→ §4, A5)*

<details><summary>Respostas</summary>

1. 80 × 25% = **R$ 20 bilhões** (o valor de mercado das ações em circulação). (A2)
2. **Sim**: o índice pesa pelo valor de mercado em circulação; se as cinco maiores pesam muito, a alta delas pode superar a queda das outras. (A2)
3. **Não**: a isenção de até R$ 20 mil no mês vale para ações no mercado à vista, não para cotas de ETF (Receita, perg. 707). (§4, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Abra a página do Ibovespa na B3 e anote: tipo de retorno, frequência de revisão e as datas da próxima carteira (§3, A1).
2. Na carteira teórica do dia, anote as cinco ações de maior peso e some os pesos (A2).
3. Escolha um ETF de ações (como caso de estudo) e anote o índice que ele copia, a taxa de administração e o volume médio, no regulamento e na B3 (A4).

## Frase-resumo

> **Um índice é uma carteira com regras públicas. O Ibovespa escolhe pela negociação, pesa pelo valor em circulação com teto de 20% e conta os dividendos como reinvestidos. O ETF copia o índice, é cota de fundo, fica um pouco atrás pela taxa e não tem a isenção de R$ 20 mil.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Índice de ações | carteira teórica com regras públicas de entrada, peso e revisão |
| Ibovespa | principal índice de ações da B3, criado em 1968 |
| Índice de negociabilidade | indicador da B3 de quanto uma ação é negociada; base da entrada no Ibovespa |
| Penny stock | ação de preço muito baixo, pela definição da B3; não entra no Ibovespa |
| Valor de mercado em circulação (free float) | preço × ações em circulação; base do peso no Ibovespa |
| Rebalanceamento | revisão periódica da carteira do índice (no Ibovespa, janeiro, maio e setembro) |
| Índice de retorno total | índice que trata os proventos como reinvestidos |
| ETF de ações | fundo de índice negociado na bolsa que copia um índice de ações |
| Especificação "CI" | código da B3 para cotas de fundos, como os ETFs |
| BDR | certificado negociado no Brasil que representa ações; no Ibovespa, só os de empresas brasileiras, a partir de maio de 2027 |
