# Aula 17.12 — Renda mensal com FII: a renda-alvo

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras (bloco C · composições por finalidade) |
| Duração-alvo | ~9,7 min de narração (≈ 1.706 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula o **patrimônio necessário para uma renda mensal** com um yield suposto (patrimônio = renda mensal × 12 ÷ yield anual, na soma simples) e o caminho de volta (renda = patrimônio × yield ÷ 12); escolhe **que yield supor** (passado × projetado, de tela × recorrente, prêmio sobre o CDI líquido) e por que o conservador é o recorrente; calcula o **efeito de um corte de provento** na renda da carteira conforme o peso do fundo; e separa **renda nominal de renda real**, calculando quanto patrimônio uma renda que mantém o poder de compra pede. |
| Pré-requisito | Aula 17.9 (pesos e tetos → aula 17.9 A1, A3), aula 7.2 (DY, soma simples × composta, passado × projetado → aula 7.2 A2, A4), aula 7.5 (payout de 12 meses e fôlego → aula 7.5 A1, A2), aula 7.3 (DY recorrente → aula 7.3 A2), aula 7.7 (prêmio sobre o CDI líquido e faixas → aula 7.7 A1, A5), aula 7.9 (a parte do provento que é inflação → aula 7.9 A1), aula 6.7 (amortização não é renda → aula 6.7 A5), aula 6.9 (isenção na pessoa física → aula 6.9 A1), aula 1.4 (taxa real → aula 1.4 A1), aula 8.2 (o caso XPML11 → aula 8.2 §3) |
| Fontes (internas, não narradas) | GRADE, linha 17.12 ("calcular o patrimônio necessário para uma renda mensal com um yield suposto, e o efeito de um corte de provento"; C-Pro I 2.6; vem de `00` "marcos, sem dados do dono" e da v0 9.1) · `00-visao.md`, "Metas e prioridades": marcos de renda mensal R$ 100 → 500 → 1.000 → 2.000 → 5.000 → 10.000 (aqui usados como **marcos de exemplo**, sem nenhum dado de quem os escreveu) e "Carteira 1: só fundos imobiliários, objetivo renda mensal isenta de IR para pessoa física" · Caderno `M6-fii-o-que-e.md`, "Decisões do dono que esta aula registrou" (carteira na pessoa física, nada em holding; primeira carteira só de FIIs, renda mensal; GRADE: "é composição → 17.12–17.16"): aqui vira **composição de exemplo** ("começar só com FIIs, para renda mensal isenta na pessoa física"), sem nome de fundo recomendado · `10-benchmarks-premio-papel.md` (CDI líquido de hoje 11,60%; CDI líquido 12m 11,98%; faixas de prêmio; mediana +1,36 pp na série 2023–2026) via aula 7.7 · caso XPML11 (R$ 0,92 por ~29 meses → R$ 0,80 em nov/2026; Seu Dinheiro, 23/11/2026; `11` §4) via aulas 8.2 e 9.5 · MXRF11: DY projetado ≈ 13,4% a R$ 8,53 (15/12/2026) via aula 7.2 A4; ~4,8 pontos do provento são inflação repassada via aula 7.9 A1 · IPCA 12m 4,82% (15/12/2026) · todas as contas (tabelas de marcos, Bia, cortes, renda real, poder de compra em 10 anos): **[análise]**, conta nossa, com yields e pesos **[exemplo]** · Bia: investidora inventada do fio do módulo **[exemplo]** · Da prática: **[análise]** |
| Caso real | O corte do XPML11 em novembro de 2026: de R$ 0,92 para R$ 0,80 por cota, menos 13%, depois de uns 29 meses pagando acima do recorrente (caso de estudo, não recomendação). Numa carteira de renda com cinco fundos de 20% cada, um corte desse tamanho num deles tira 2,6% da renda; num fundo com 60% da carteira, tira 7,8%. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a v0 9.1; GRADE: "`00` (marcos, sem dados do dono) · a escrever"). Promessas cumpridas: caderno C-M6 "Decisões" ("primeira carteira só de FIIs, renda mensal: composição → 17.12–17.16") → §2 (composição de exemplo, pessoa física); `00` (marcos) → §3, A1. **Decisões aplicadas por recomendação (dono avalia):** GRADE D6 (Com a IA), D7 (Da prática [análise]), D8 (o yield a supor e a margem para cortes são do aluno: a aula mostra as opções e não escolhe), D11 (carteira de FII só no fim). Os marcos de `00` entram só como "marcos de exemplo". |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma meta escrita num papel: "receber R$ 1.000 por mês". Ao lado, um ponto de interrogação sobre um cofre: "quanto preciso ter?". Depois, duas alavancas embaixo do cofre: "yield" e "patrimônio".

**NARRAÇÃO:**
"Quero receber mil reais por mês." É a meta mais comum de quem começa com fundos imobiliários. A pergunta que vem junto é: quanto dinheiro eu preciso ter para isso?
A conta é curta. O difícil é escolher o número que vai dentro dela, e saber o que acontece quando um fundo corta o provento. É isso que esta aula ensina.

### 2. O conceito: renda = patrimônio × yield (≈ 1 min 50 s)

**TELA:** duas fórmulas, uma de cada lado. "Ida: **patrimônio = renda mensal × 12 ÷ yield anual**". "Volta: **renda mensal = patrimônio × yield anual ÷ 12**". Um exemplo embaixo, marcado "[exemplo]": "R$ 1.000 por mês × 12 = R$ 12.000 por ano ÷ 12% = **R$ 100.000**". Uma etiqueta: "yield na soma simples (aula 7.2 A2): a renda que você gasta". Um cartão à parte, "uma composição de exemplo": "começar só com fundos imobiliários, para renda mensal isenta, na pessoa física (aula 6.9)". Rodapé: "o yield é suposto, não prometido".

**NARRAÇÃO:**
A renda de uma carteira de fundos imobiliários é o patrimônio vezes o yield, o rendimento do ano dividido pelo preço, que você calculou no módulo sete.
Daí saem duas contas. A de ida: o patrimônio que você precisa é a renda do mês vezes doze, dividida pelo yield do ano. Para mil reais por mês, são doze mil por ano; a doze por cento, cem mil reais.
A de volta: a renda que um patrimônio dá é ele vezes o yield, dividido por doze.
Repare em dois detalhes. Primeiro, o yield aqui é na soma simples, como na aula sete dois: é a renda que você recebe e gasta, sem reinvestir. Segundo, o yield é **suposto**. Ninguém promete que ele vai se repetir.
E uma composição de exemplo, que muita gente usa para começar: uma carteira só de fundos imobiliários, para renda mensal, na pessoa física. Na pessoa física, porque é ali que o rendimento é isento, nas condições da aula seis nove. Ela é só um ponto de partida; as próximas aulas mostram como espalhar, misturar e manter.

### 3. Exemplo real: os marcos, a Bia e um corte de 13% (≈ 1 min 45 s)

**TELA:** uma tabela "marcos de exemplo, yield de 12%, [análise]": "R$ 100 por mês → R$ 10.000 · R$ 500 → R$ 50.000 · R$ 1.000 → R$ 100.000 · R$ 2.000 → R$ 200.000 · R$ 5.000 → R$ 500.000 · R$ 10.000 → R$ 1.000.000". Ao lado, a ficha da Bia, "[exemplo]": "34 anos · reserva pronta · R$ 150.000 em FII · a 12% → R$ 1.500 por mês · a 10% → R$ 1.250". Depois, o caso real: "XPML11 · R$ 0,92 por cota por ~29 meses → R$ 0,80 em nov/2026 · −13%". Rodapé: "Seu Dinheiro, 23/11/2026 (aula 8.2) · caso de estudo, não recomendação".

**NARRAÇÃO:**
Uma escada de marcos de exemplo, todos a doze por cento ao ano. Cem reais por mês pedem dez mil. Quinhentos, cinquenta mil. Mil, cem mil. Dois mil, duzentos mil. Cinco mil, meio milhão. E dez mil reais por mês pedem um milhão.
Repare que a escada é uma reta: dobrar a renda dobra o patrimônio. Não há atalho.
Agora a Bia, a investidora de exemplo deste módulo: trinta e quatro anos, reserva de emergência pronta, cento e cinquenta mil reais para pôr em fundos imobiliários. A doze por cento, ela recebe mil e quinhentos por mês. Se o yield real da carteira for dez, mil duzentos e cinquenta. Dois pontos de yield são duzentos e cinquenta reais por mês.
E o yield não fica parado. Em novembro de 2026, um fundo grande de shoppings, o XPML onze, cortou o provento de noventa e dois para oitenta centavos por cota. Menos treze por cento, depois de uns vinte e nove meses pagando acima do que ganhava de forma recorrente. Quem calculou a renda-alvo com os noventa e dois centavos calculou com um número que não se sustentava.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Supor yield alto: a meta parece perto" × "supor yield conservador: a meta fica longe, mas resiste a cortes".

**NARRAÇÃO:**
O que você abre mão. Supor um yield alto faz a meta parecer perto, e a primeira onda de cortes a empurra para longe. Supor um yield conservador deixa a meta mais distante no papel, mas ela aguenta o que acontecer. A escolha é sua; o custo de cada uma, não.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "calcule a renda-alvo com o yield **recorrente** da carteira, não com o de tela; e escreva ao lado: 'se o yield cair 2 pontos, a renda vira…'".

**NARRAÇÃO:**
Um hábito, raciocínio nosso: faça a conta da renda-alvo com o yield recorrente, o que o fundo ganha de forma repetida, e não com o da tela. E escreva do lado: se o yield cair dois pontos, a minha renda vira quanto?

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta da renda-alvo, marco por marco", "A2 · que yield supor", "A3 · o corte de provento na carteira", "A4 · renda nominal × renda real", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: renda é patrimônio vezes yield. Agora, cinco partes: a tabela completa, a escolha do yield, a conta do corte, a inflação na renda, e as crenças erradas.

#### A1 — A conta da renda-alvo, marco por marco

**TELA:** uma tabela de dupla entrada, "[análise]". Linhas: os marcos de exemplo "R$ 100 · 500 · 1.000 · 2.000 · 5.000 · 10.000 por mês". Colunas: "yield 10% · 12% · 13% · 14%". Valores: "100 → 12.000 · 10.000 · 9.231 · 8.571"; "500 → 60.000 · 50.000 · 46.154 · 42.857"; "1.000 → 120.000 · 100.000 · 92.308 · 85.714"; "2.000 → 240.000 · 200.000 · 184.615 · 171.429"; "5.000 → 600.000 · 500.000 · 461.538 · 428.571"; "10.000 → 1.200.000 · 1.000.000 · 923.077 · 857.143". Embaixo, a volta: "R$ 150.000 × 12% ÷ 12 = R$ 1.500". E a planilha: "=renda*12/yield" e "=patrimonio*yield/12".

**NARRAÇÃO:**
A tabela inteira, com quatro yields: dez, doze, treze e catorze por cento.
Para mil reais por mês: cento e vinte mil a dez por cento; cem mil a doze; perto de noventa e dois mil a treze; perto de oitenta e seis mil a catorze.
Leia a tabela nas duas direções. Para baixo, cada marco multiplica o patrimônio. Para o lado, um yield maior encolhe o patrimônio, mas encolhe pouco: de doze para catorze, o patrimônio de mil reais cai uns catorze mil. É tentador puxar o yield para cima para a meta caber no bolso. A próxima parte diz por que isso costuma sair caro.
Na planilha, duas fórmulas: renda vezes doze dividido pelo yield, para a ida; patrimônio vezes yield dividido por doze, para a volta.

#### A2 — Que yield supor

**TELA:** quatro réguas para o mesmo fundo, do módulo 7. "DY de 12 meses (passado) × DY projetado (último provento × 12) (aula 7.2 A4): no fundo do curso, a R$ 8,53, ≈ 13,9% × ≈ 13,4%". "DY de tela × DY recorrente (aula 7.3 A2): tire o que não se repete". "Payout de 12 meses e fôlego (aula 7.5 A1, A2): se o fundo paga mais do que ganha, o yield vai cair". "Prêmio sobre o CDI líquido (aula 7.7 A1, A5): CDI líquido de hoje 11,60% + prêmio · mediana da série 2023–2026 +1,36 ponto". Embaixo, três yields de exemplo para a carteira, "[exemplo]": "otimista = DY de tela · base = recorrente · prudente = recorrente − 1 a 2 pontos". Um aviso: "só rendimento; amortização é capital de volta (aula 6.7 A5)".

**NARRAÇÃO:**
Que yield pôr na conta? O módulo sete já deu as réguas; aqui elas viram uma escolha.
Primeiro, passado ou projetado. O yield dos últimos doze meses mostra o que foi pago; o projetado, o último provento vezes doze, mostra o ritmo de agora. No fundo do curso, em dezembro de 2026, perto de treze vírgula nove contra treze vírgula quatro: o provento tinha caído.
Segundo, de tela ou recorrente. Tire o que não se repete, como a venda de um imóvel, da aula sete três.
Terceiro, o fôlego. Se o fundo paga mais do que ganha, como você mediu na aula sete cinco, o yield de hoje vai cair.
Quarto, o prêmio. Um fundo de papel costuma render o CDI líquido, hoje onze vírgula seis, mais um prêmio. Na série de 2023 a 2026, o prêmio mediano foi pouco mais de um ponto. Um yield muito acima disso, no papel, costuma ser o mercado cobrando risco, não um presente.
Com isso, três yields para a sua conta: o otimista, que é o de tela; o base, que é o recorrente; e o prudente, o recorrente menos um ou dois pontos. A aula não escolhe por você. Mas faça a conta com os três.
E um aviso que vale sempre: só entra rendimento. Amortização é o seu capital voltando, não renda.

#### A3 — O corte de provento na carteira

**TELA:** a conta do corte, "[análise]". "Corte de 13% (0,92 → 0,80)". Três carteiras da Bia, renda de R$ 1.500. "Cinco fundos de 20%: um corta → 1.500 × (1 − 0,20 × 0,13) ≈ **R$ 1.461** (−2,6%)". "Dois cortam → ≈ R$ 1.422 (−5,2%)". "Um fundo com 60%: ele corta → 1.500 × (1 − 0,60 × 0,13) ≈ **R$ 1.383** (−7,8%)". A regra: "queda da renda da carteira = peso do fundo × tamanho do corte". Depois, a margem, "[exemplo]": "renda-alvo de R$ 1.000 com espaço para 15% de cortes: 12.000 ÷ (12% × 0,85) ≈ R$ 117.647". Ligação: "o teto por fundo (aula 17.9 A3) limita esta conta".

**NARRAÇÃO:**
Quanto um corte tira da sua renda? A regra é: o peso do fundo vezes o tamanho do corte.
A Bia recebe mil e quinhentos por mês. Se ela tem cinco fundos de vinte por cento cada e um deles corta treze por cento, como o fundo de shoppings, a renda da carteira cai vinte por cento de treze, perto de dois vírgula seis por cento. Vai para perto de mil quatrocentos e sessenta.
Se dois cortam, cai o dobro. E se a Bia tivesse sessenta por cento num fundo só e ele cortasse, a renda cairia quase oito por cento.
É a mesma conta do teto por fundo, da aula dezessete nove, agora medida em renda: o teto limita quanto um corte pode tirar do seu mês.
Dá para fazer a meta já com uma margem. Se você quer mil reais por mês mesmo que a carteira sofra quinze por cento de cortes, calcule com o yield multiplicado por zero vírgula oitenta e cinco. A doze por cento, o patrimônio sobe de cem mil para perto de cento e dezoito mil.

#### A4 — Renda nominal × renda real

**TELA:** uma nota de R$ 1.000 encolhendo ano a ano, "IPCA de 4,82% ao ano [exemplo]": "hoje R$ 1.000 · em 5 anos compra o que hoje compram R$ 790 · em 10 anos, R$ 625". Depois, a parte do provento que é inflação (aula 7.9 A1): "fundo de papel IPCA+: de ~13,6%, ~4,8 pontos repõem a inflação". A conta da renda real, "[análise]": "yield nominal 12%, inflação 4,82% → real = 1,12 ÷ 1,0482 − 1 ≈ 6,85% (aula 1.4 A1)". "Para gastar R$ 1.000 por mês **em dinheiro de hoje**, sem empobrecer: 12.000 ÷ 6,85% ≈ **R$ 175.000** (e reinvestir o resto)". Comparação: "renda nominal: R$ 100.000 · renda real: R$ 175.000". Um cartão: "tijolo: o aluguel tem reajuste anual pela inflação; papel CDI+: segue a Selic; nos três, a cota não promete acompanhar a inflação".

**NARRAÇÃO:**
Mil reais hoje não são mil reais daqui a dez anos. Com uma inflação de exemplo de quatro vírgula oito por cento ao ano, em cinco anos eles compram o que hoje compram setecentos e noventa. Em dez, seiscentos e vinte e cinco.
E parte do provento já é inflação. Na aula sete nove você viu: num fundo de papel atrelado ao IPCA, de uns treze e meio por cento ao ano, perto de cinco pontos só repõem o poder de compra. Gastar essa parte é comer o capital aos poucos.
Então existem duas metas diferentes. A **renda nominal**: mil reais por mês, hoje, e o poder de compra vai encolhendo. E a **renda real**: mil reais em dinheiro de hoje, para sempre.
A conta da renda real usa a taxa real da aula um quatro: doze por cento de yield com quatro vírgula oito de inflação dão perto de seis vírgula oitenta e cinco reais. Para gastar mil reais de hoje por mês sem empobrecer, o patrimônio é doze mil dividido por seis vírgula oitenta e cinco por cento: perto de cento e setenta e cinco mil. E a diferença entre o que entra e o que você gasta volta para a carteira, para ela crescer junto com os preços.
Cem mil ou cento e setenta e cinco mil para a "mesma" meta. A diferença é só a palavra "real". Escreva qual das duas é a sua.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "'O fundo paga 14%, então para R$ 1.000 eu preciso de R$ 85.714 para sempre' ✗ → yield de tela; o XPML11 cortou 13%". "'Renda-alvo = patrimônio × DY da lista' ✗ → recorrente, sem amortização, com margem". "'R$ 1.000 hoje é R$ 1.000 daqui a 10 anos' ✗ → R$ 625 com 4,82% ao ano". "'Um fundo que paga bem basta' ✗ → um fundo de 60% que corta 13% tira 7,8% da renda".

**NARRAÇÃO:**
Quatro crenças erradas.
"O fundo paga catorze por cento, então para mil reais eu preciso de oitenta e seis mil, e pronto." Esse é o yield de tela; o de shoppings cortou treze por cento.
"A renda-alvo é o patrimônio vezes o yield da lista." É o recorrente, sem amortização, de preferência com margem.
"Mil reais hoje são mil reais daqui a dez anos." Com quatro vírgula oito de inflação, são seiscentos e vinte e cinco.
"Basta um fundo que paga bem." Um fundo com sessenta por cento da carteira que corta treze por cento tira quase oito da sua renda.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, a tabela da renda-alvo. Depois, a meta real com margem para cortes.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Monte uma tabela: patrimônio necessário para R$ 300, R$ 800 e R$ 3.000 por mês, com yields de 9%, 11% e 13% ao ano, soma simples. Mostre a fórmula". Confira: "patrimônio = renda × 12 ÷ yield ✓"; "dividiu a renda mensal pelo yield anual, sem o × 12 ✗"; "usou yield composto sem avisar ✗"; "sugeriu fundos para chegar lá ✗ (o curso não recomenda)".

**NARRAÇÃO:**
Peça a tabela com renda, yields e a fórmula. Confira três coisas: o vezes doze, que a IA às vezes esquece, dividindo a renda do mês pelo yield do ano; o yield na soma simples; e se ela começou a sugerir fundos. A tabela é sua; a escolha de fundo, também.
Um jeito rápido de conferir: refaça uma linha à mão. Mil reais por mês são doze mil por ano; a doze por cento, cem mil de patrimônio. Se a linha da IA não bater com a sua, a tabela inteira está errada, e você pede para ela refazer mostrando a conta.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Meta: R$ 1.200 por mês em dinheiro de hoje. Yield recorrente suposto 11,5%, inflação suposta 4,5% ao ano. Calcule: (a) o patrimônio para a renda nominal; (b) o patrimônio para a renda real; (c) o mesmo com margem para 15% de cortes; (d) quanto um corte de 10% num fundo com 25% da carteira tira da renda". Confira: "real por divisão: 1,115 ÷ 1,045 − 1 ✓"; "real por subtração (11,5 − 4,5 = 7%) ✗ (aula 1.4)"; "corte aplicado à carteira toda, sem o peso ✗"; "incluiu amortização no yield ✗".

**NARRAÇÃO:**
No aprofundamento, peça a meta nominal, a real, a com margem e o efeito de um corte num fundo. Pegue três erros típicos: a taxa real por subtração, em vez da divisão da aula um quatro; o corte aplicado à carteira inteira, sem o peso do fundo; e amortização somada ao yield como se fosse renda.
E peça que ela diga, para cada número, de onde veio: o yield é do passado ou projetado, recorrente ou de tela? Se a resposta for "de um site", volte às réguas da parte A2 e escolha você o yield da conta.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: a renda mês a mês, o calendário e a suavização".

**NARRAÇÃO:**
Resumindo: o patrimônio é a renda do mês vezes doze, dividida por um yield suposto, e de preferência recorrente; um corte tira da renda o peso do fundo vezes o corte; e renda real pede bem mais patrimônio que renda nominal.
Na próxima aula, a renda mês a mês: quando cada fundo paga e como fazer a renda chegar inteira todo mês.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Quanto patrimônio pede uma renda de R$ 750 por mês com yield de 11,25% ao ano? E que renda R$ 240.000 dão a esse yield? *(→ §2, A1)*
2. Sua carteira paga R$ 2.000 por mês. Um fundo com 30% dela corta o provento em 20%. Quanto a renda cai? *(→ A3)*
3. Você quer R$ 1.000 por mês em dinheiro de hoje, com yield de 11% e inflação de 4% ao ano. Quanto patrimônio, e por que não é R$ 109.091? *(→ A4; aula 1.4 A1)*

<details><summary>Respostas</summary>

1. 750 × 12 = 9.000 ÷ 0,1125 = **R$ 80.000**. Volta: 240.000 × 0,1125 ÷ 12 = **R$ 2.250** por mês. (§2, A1)
2. Queda = peso × corte = 0,30 × 0,20 = 6% → 2.000 × 0,94 = **R$ 1.880** (−R$ 120). (A3)
3. Real = 1,11 ÷ 1,04 − 1 ≈ 6,73% → 12.000 ÷ 0,0673 ≈ **R$ 178.300**. R$ 109.091 (12.000 ÷ 11%) é a meta **nominal**: a renda perde poder de compra com o tempo; para mantê-lo, reinveste-se a diferença. (A4; aula 1.4 A1)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo)

1. Escolha um marco de exemplo (ou o seu, fora do repositório) e monte a tabela de A1 com três yields: otimista, base (recorrente) e prudente (A2).
2. Para uma carteira de exemplo com 4 a 6 fundos, calcule quanto a renda cai se o maior fundo cortar 15% e se dois fundos cortarem 10% (A3).
3. Calcule o patrimônio para a mesma meta em dinheiro de hoje, com a inflação de 12 meses do IPCA (A4; aula 1.4 A1).
4. Escreva numa frase qual meta é a sua, nominal ou real, e com que yield fez a conta.

## Frase-resumo

> **Patrimônio = renda do mês × 12 ÷ yield suposto, de preferência o recorrente. Um corte tira da renda o peso do fundo vezes o corte, e renda em dinheiro de hoje pede bem mais patrimônio do que renda nominal.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Renda-alvo | a renda mensal que a carteira deve pagar; define o patrimônio necessário |
| Yield suposto | o rendimento anual que você assume para a conta; não é promessa |
| Yield otimista, base e prudente | o de tela; o recorrente; o recorrente com 1 a 2 pontos a menos |
| Renda nominal | o valor em reais que entra, sem descontar a inflação |
| Renda real | a renda medida em dinheiro de hoje; para mantê-la, reinveste-se a parte que repõe a inflação |
| Margem para cortes | calcular a meta com o yield reduzido (ex.: × 0,85) para ela resistir a cortes |
| Marcos de renda | degraus de renda mensal usados como metas intermediárias |
