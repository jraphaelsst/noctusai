# Aula 1.1 — Juros simples × compostos

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Juros, inflação e tempo |
| Duração-alvo | ~12,1 min de narração (≈ 2121 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno explica a diferença entre juros simples e compostos, calcula o valor futuro com juro sobre juro (VF = VP × (1 + i)ⁿ, com taxa e prazo na mesma unidade), mostra por que 1% ao mês em 12 meses dá 12,68% e não 12%, estima o tempo para dobrar com a regra do 72, faz a conta numa planilha e reconhece que a mesma força que faz o investimento crescer faz a dívida crescer. |
| Pré-requisito | Aula 0.5 (juros como preço do dinheiro; a conversão mensal → anual em versão curta, 0.5 A2) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §0 (juros compostos: R$ 1.000 a 1% ao mês → R$ 1.010 → R$ 1.020,10; 12 meses = 12,68%) · `05-valuation-e-preco-justo.md` §1 (VP = VF ÷ (1 + r)ⁿ) e §6 item 1 · `08-trilha-do-curso.md` §1 (CFA Investment Foundations: valor do dinheiro no tempo; BCB, *Caderno de Educação Financeira*: juros e valor do dinheiro no tempo) e §5 · ANBIMA C-Pro I v1.2, item 1.7 (via `08` §1) · **CDI mensal de 2026**, BCB/SGS série 4391, https://api.bcb.gov.br/dados/serie/bcdata.sgs.4391/dados?formato=json&dataInicial=01/01/2026&dataFinal=30/11/2026 (lido 2026-12-15): jan 1,16 · fev 1,00 · mar 1,21 · abr 1,09 · mai 1,07 · jun 1,12 · jul 1,22 · ago 1,09 · set 1,08 · out 1,07 · nov 0,97 (% no mês); soma 12,08%, composto 12,77% [conta nossa sobre a série] · CDI 13,65% a.a. em 14/12/2026 (`02` §0) · regra do 72: aproximação matemática, conferida contra a fórmula exata (ln 2 ÷ ln(1 + i)) [análise] · funções de planilha VF/VP (Excel e Google Planilhas em português): conhecimento de uso, sem fonte externa |
| Caso real | O CDI de janeiro a novembro de 2026, mês a mês (BCB/SGS 4391): somando os onze meses dá 12,08%; compondo, como o dinheiro de fato rende, dá 12,77%. A diferença de 0,69 ponto é juro sobre juro, em dado oficial. Exemplo de apoio: R$ 10.000 a 1% ao mês por 10 anos (R$ 22.000 nos simples × R$ 33.003,87 nos compostos). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz o item "juros compostos" do caderno M3 §0 (exemplo dos R$ 1.000 a 1% e os 12,68%), que sai do M3 pela GRADE. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas pilhas de moedas lado a lado, as duas começando com "R$ 10.000". Uma etiqueta comum: "1% ao mês, 10 anos". Um contador de anos corre; a pilha da esquerda cresce em degraus iguais, a da direita cresce cada vez mais rápido. No fim: "R$ 22.000" × "R$ 33.003,87". Pergunta: "mesma taxa, mesmo prazo. Por que a diferença?".

**NARRAÇÃO:**
Duas pessoas aplicam dez mil reais, a um por cento ao mês, por dez anos. Mesma taxa, mesmo prazo. Uma termina com vinte e dois mil reais. A outra, com trinta e três mil.
Ninguém ganhou mais na taxa. A diferença está no jeito de contar os juros. É disso que esta aula trata, e é a conta mais importante do curso inteiro.

### 2. O conceito: juros simples e juros compostos (≈ 1 min 55 s)

**TELA:** uma linha do tempo de três meses com "R$ 1.000 a 1% ao mês". Na faixa de cima, "juros simples": cada mês ganha "+ R$ 10", sempre calculado sobre os R$ 1.000 iniciais. Na faixa de baixo, "juros compostos": mês 1 "+ R$ 10,00" → R$ 1.010,00; mês 2 "+ R$ 10,10" → R$ 1.020,10; mês 3 "+ R$ 10,20" → R$ 1.030,30. Uma seta curva mostra os R$ 10 do mês 1 "entrando" na base do mês 2.

**NARRAÇÃO:**
Lembra da aula de dívidas? Juro é o preço do dinheiro no tempo: quem empresta cobra, quem aplica recebe. A pergunta agora é: os juros de cada mês são calculados sobre o quê?
Nos **juros simples**, sempre sobre o valor inicial. Mil reais a um por cento ao mês rendem dez reais no primeiro mês, dez no segundo, dez no terceiro. Os juros que você já ganhou ficam parados, de lado. Não rendem nada.
Nos **juros compostos**, os juros de cada mês entram na conta do mês seguinte. No primeiro mês, os mil reais rendem dez e viram mil e dez. No segundo mês, o um por cento incide sobre mil e dez, e não sobre mil: rende dez reais e dez centavos, e o saldo vai para mil e vinte reais e dez centavos. No terceiro, rende dez e vinte. É **juro sobre juro**.
Dez centavos parece nada. Mas a diferença cresce todo mês, porque a base cresce todo mês. Em doze meses, os juros simples somam doze por cento. Os compostos somam **doze vírgula sessenta e oito por cento**. Em dez anos, como na abertura, a diferença já é de onze mil reais.

**TELA:** a fórmula montada peça por peça: "VF = VP × (1 + i)ⁿ". Legendas: "VP = valor de hoje (valor presente)", "VF = valor no futuro (valor futuro)", "i = taxa por período", "n = número de períodos". Embaixo, "1.000 × 1,01¹² = 1.126,83".

**NARRAÇÃO:**
A conta dos compostos cabe numa linha. O valor no futuro é igual ao valor de hoje vezes um mais a taxa, elevado ao número de períodos.
O valor de hoje se chama **valor presente**. O valor no fim, **valor futuro**. Para os mil reais, a um por cento, por doze meses: mil vezes um vírgula zero um, elevado a doze. Dá mil, cento e vinte e seis reais e oitenta e três centavos.
Uma regra que não pode falhar: a taxa e o prazo precisam estar **na mesma unidade**. Taxa ao mês, prazo em meses. Taxa ao ano, prazo em anos.
E quase tudo no mundo do dinheiro usa juros compostos: a renda fixa, a poupança, as dívidas do cartão e do cheque especial. Os simples aparecem pouco. Por isso, daqui em diante, quando o curso falar em juros, são compostos.

### 3. Exemplo real: o CDI de 2026, mês a mês (≈ 1 min)

**TELA:** uma tabela de onze meses, "CDI no mês, 2026 (Banco Central, série 4391)": "jan 1,16% · fev 1,00% · mar 1,21% · abr 1,09% · mai 1,07% · jun 1,12% · jul 1,22% · ago 1,09% · set 1,08% · out 1,07% · nov 0,97%". Embaixo, duas contas: "soma: 12,08%" e "compondo: 1,0116 × 1,0100 × … × 1,0097 − 1 = 12,77%". Etiqueta: "diferença: 0,69 ponto = juro sobre juro".

**NARRAÇÃO:**
Agora com dado oficial. O CDI é a taxa de referência da renda fixa no Brasil; o módulo dois explica de onde ele vem. O Banco Central publica quanto ele rendeu em cada mês.
Em 2026, de janeiro a novembro, o CDI rendeu um vírgula dezesseis por cento em janeiro, um por cento em fevereiro, um vírgula vinte e um em março, e assim por diante, até zero vírgula noventa e sete em novembro.
Se você somar os onze meses, dá doze vírgula zero oito por cento. Mas não é isso que um dinheiro aplicado no CDI rendeu. O rendimento de janeiro ficou aplicado e rendeu em fevereiro, e o de fevereiro rendeu em março. A conta certa é multiplicar: um vírgula zero um um seis, vezes um vírgula zero um, vezes cada um dos outros meses, e no fim tirar um. Dá **doze vírgula setenta e sete por cento**.
A diferença, de quase sete décimos de ponto, é o juro sobre juro de um único ano. Em dez mil reais, são uns sessenta e nove reais que a soma simples esconderia.

### 4. O que você abre mão (≈ 25 s)

**TELA:** um relógio de areia ao lado da pilha de moedas que cresce em curva. Rótulo: "o ingrediente é o tempo". Depois, a mesma curva, em vermelho, sobre uma fatura de cartão.

**NARRAÇÃO:**
Os juros compostos cobram duas coisas. A primeira é tempo. A curva começa quase reta: nos primeiros meses, compostos e simples parecem iguais. A força só aparece depois de anos. Quem resgata cedo, ou mexe no dinheiro o tempo todo, não chega à parte boa.
A segunda é que a mesma força trabalha contra você numa dívida. Juro sobre juro é o que faz a fatura do cartão dobrar em poucos meses. A última aula deste módulo faz essa conta.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de comparar duas ofertas, ponha as duas na mesma unidade e no mesmo prazo, e faça a conta do valor final".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: nunca compare duas ofertas pelo número que elas anunciam. Ponha as duas na mesma unidade, no mesmo prazo, e calcule quanto cada uma entrega no fim, em reais. O valor final não engana; o número do anúncio, às vezes, sim.

### 6. Aprofundando (≈ 5 min 55 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta passo a passo", "A2 · o tempo e a taxa", "A3 · a regra do 72", "A4 · fazer a conta numa planilha", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: nos juros simples, os juros saem sempre do valor inicial; nos compostos, os juros entram na base e rendem também. A conta é o valor de hoje vezes um mais a taxa, elevado ao número de períodos. Agora, vamos aprofundar em cinco partes. A conta passo a passo, com as armadilhas. O peso do tempo e o peso da taxa. Um atalho de cabeça, a regra do setenta e dois. Como fazer tudo isso numa planilha. E as crenças erradas.

#### A1 — A conta passo a passo

**TELA:** um quadro com quatro passos numerados: "1. escreva o valor de hoje (VP)"; "2. escreva a taxa como número: 1% = 0,01; 13,65% = 0,1365"; "3. confira a unidade: taxa ao mês ↔ prazo em meses"; "4. VF = VP × (1 + i)ⁿ". Dois exemplos resolvidos: "R$ 5.000 a 1% ao mês por 24 meses: 5.000 × 1,01²⁴ = 6.348,67"; "R$ 5.000 a 13,65% ao ano por 2 anos: 5.000 × 1,1365² = 6.458,16". E a conta dos juros simples, para comparar: "VF = VP × (1 + i × n) → 5.000 × (1 + 0,01 × 24) = 6.200".

**NARRAÇÃO:**
A conta tem quatro passos.
Um: escreva o valor de hoje.
Dois: transforme a taxa em número. Um por cento é zero vírgula zero um. Treze vírgula sessenta e cinco por cento é zero vírgula um três seis cinco. O "um mais a taxa" vira um vírgula zero um, ou um vírgula um três seis cinco.
Três: confira a unidade. Se a taxa é ao mês, o prazo vai em meses. Se é ao ano, em anos. Misturar as duas é o erro mais comum desta conta.
Quatro: eleve e multiplique.
Cinco mil reais a um por cento ao mês por vinte e quatro meses: cinco mil vezes um vírgula zero um elevado a vinte e quatro. Dá seis mil, trezentos e quarenta e oito reais e sessenta e sete centavos.
Cinco mil reais a treze vírgula sessenta e cinco por cento ao ano, que é o CDI de dezembro de 2026, por dois anos: cinco mil vezes um vírgula um três seis cinco ao quadrado. Dá seis mil, quatrocentos e cinquenta e oito e dezesseis. Repare que aqui a taxa é ao ano e o prazo é em anos.
E, para comparar, os juros simples têm a sua própria fórmula: o valor de hoje vezes um mais a taxa vezes o prazo. Cinco mil a um por cento por vinte e quatro meses dá seis mil e duzentos. Nos compostos, cento e quarenta e oito reais a mais.
Dois cuidados. A taxa da conta é a que o dinheiro rende de verdade, depois dos custos. Imposto e taxas mudam o número; o módulo de renda fixa ensina a tirar o imposto. E a taxa é suposta constante; na vida real ela muda, como o CDI mudou mês a mês no exemplo. A fórmula dá o resultado de um cenário, não uma promessa.

#### A2 — O tempo e a taxa

**TELA:** dois gráficos. No primeiro, "R$ 10.000 a 10% ao ano": "20 anos → R$ 67.275"; "30 anos → R$ 174.494". No segundo, "R$ 10.000 por 20 anos": "10% ao ano → R$ 67.275"; "12% ao ano → R$ 96.463". Etiqueta: "2 pontos a mais de taxa = +43% no fim".

**NARRAÇÃO:**
Nos juros compostos, duas coisas decidem o resultado: o tempo e a taxa. E as duas pesam mais do que a intuição diz.
O tempo. Dez mil reais a dez por cento ao ano viram sessenta e sete mil, duzentos e setenta e cinco em vinte anos. Em trinta anos, cento e setenta e quatro mil, quatrocentos e noventa e quatro. Os dez anos a mais quase triplicam o resultado, porque é no fim que a base está maior. Começar cedo vale mais do que começar com muito.
A taxa. Os mesmos dez mil, por vinte anos, a doze por cento em vez de dez, viram noventa e seis mil, quatrocentos e sessenta e três. Dois pontos a mais de taxa deram quarenta e três por cento a mais no fim.
Isso tem um lado que pouca gente percebe: uma diferença pequena de custo, repetida por muitos anos, também vira uma diferença enorme. Uma taxa de administração de um ou dois por cento ao ano parece detalhe. Composta por décadas, não é. O módulo de fundos volta a esse ponto.

#### A3 — A regra do 72

**TELA:** a regra em destaque: "anos para dobrar ≈ 72 ÷ taxa ao ano (em %)". Três linhas: "12% → 72 ÷ 12 = 6 anos (exato: 6,1)"; "13,65% → 72 ÷ 13,65 ≈ 5,3 anos (exato: 5,4)"; "1% ao mês → 72 meses (exato: 69,7)". Rodapé: "atalho de cabeça; para taxas muito altas, erra mais".

**NARRAÇÃO:**
Um atalho para fazer de cabeça: a **regra do setenta e dois**. Divida setenta e dois pela taxa, em por cento, e você tem, aproximadamente, quanto tempo o dinheiro leva para dobrar.
A doze por cento ao ano, setenta e dois dividido por doze dá seis anos. A conta exata dá seis vírgula um. Com o CDI de treze vírgula sessenta e cinco, dá uns cinco anos e quatro meses. E funciona com taxa ao mês também: a um por cento ao mês, setenta e dois meses. A conta exata dá quase setenta.
O atalho serve dos dois lados. Uma dívida a doze por cento ao mês dobra em uns seis meses.
É uma aproximação. Para taxas muito altas ela erra mais, e não substitui a conta. Mas serve para uma checagem rápida: se alguém promete dobrar o seu dinheiro em um ano, está prometendo setenta e dois por cento ao ano. Pergunte de onde vem esse retorno.

#### A4 — Fazer a conta numa planilha

**TELA:** uma planilha aberta. Célula B1 "valor de hoje: 5000"; B2 "taxa ao mês: 1%"; B3 "meses: 24". Em B4, a fórmula digitada: "=B1*(1+B2)^B3" → "6.348,67". Ao lado, a função pronta: "=VF(B2;B3;0;-B1)" → "6.348,67". Depois, uma coluna mês a mês: "mês 0: 5.000; mês 1: =anterior*(1+$B$2)…". Rodapé: "Excel e Google Planilhas em português usam ponto e vírgula; em inglês, a função se chama FV e usa vírgula".

**NARRAÇÃO:**
Você não precisa fazer potência na mão. Qualquer planilha faz.
Abra uma planilha e escreva, numa célula, o valor de hoje; na de baixo, a taxa, com o sinal de porcento; e na outra, o prazo. Na quarta célula, escreva a fórmula: igual, a célula do valor, vezes, abre parênteses, um mais a célula da taxa, fecha parênteses, acento circunflexo, a célula do prazo. O acento circunflexo é o "elevado a".
As planilhas também têm uma função pronta, chamada **VF**, de valor futuro. Ela pede a taxa, o número de períodos, um pagamento por período, que aqui é zero, e o valor de hoje com o sinal de menos. O sinal de menos indica dinheiro que sai do seu bolso hoje. O resultado é o mesmo: seis mil, trezentos e quarenta e oito e sessenta e sete.
E um jeito de ver os juros compostos acontecendo: faça uma coluna com os meses e, em cada linha, o saldo do mês anterior vezes um mais a taxa. Você vê o saldo crescer mês a mês, e os juros de cada mês ficarem um pouco maiores que os do mês anterior.

#### A5 — As crenças erradas

**TELA:** três frases que ganham ✗. "1% ao mês = 12% ao ano" → "12,68%". "Juros compostos são sempre a favor" → uma fatura em vermelho. "A taxa é parecida, tanto faz" → "10% × 12% em 20 anos: R$ 67 mil × R$ 96 mil".

**NARRAÇÃO:**
Três crenças erradas.
"Um por cento ao mês é doze por cento ao ano." Não é. Com juro sobre juro, são doze vírgula sessenta e oito. Multiplicar por doze ignora os juros que rendem juros. A próxima aula ensina a converter qualquer taxa.
"Juros compostos estão sempre a meu favor." Só quando você é quem recebe. Quando você deve, eles trabalham para o credor, com a mesma força. Foi por isso que, na aula de dívidas, oito por cento ao mês viraram quase cento e cinquenta e dois por cento ao ano.
"A taxa é parecida, tanto faz." Num ano, dois pontos de diferença parecem pouco. Em vinte anos, viraram quase trinta mil reais de diferença em dez mil aplicados.

### 7. Com a IA (≈ 1 min 40 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "Explique a diferença entre juros simples e compostos para quem começa do zero, com R$ 1.000 a 1% ao mês por 12 meses. Mostre a conta escrita." Um cartão "a IA devolveu" (exemplo): "Simples: 1.000 × (1 + 0,01 × 12) = R$ 1.120. Compostos: os juros entram na base: 1.000 × 1,01¹² = R$ 1.126,83, ou 12,68% no ano." Um cartão "confira": "valor × (1 + taxa)^períodos ✓"; "taxa ao mês, prazo em meses ✓"; "12,68%, não 12% ✓".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Primeiro, o básico. Peça: "explique a diferença entre juros simples e compostos para quem começa do zero, com mil reais a um por cento ao mês por doze meses, e mostre a conta escrita".
Uma resposta típica: nos simples, mil cento e vinte; nos compostos, mil cento e vinte e seis e oitenta e três, doze vírgula sessenta e oito por cento no ano.
Confira com a seção dois. A fórmula é a da aula: o valor de hoje vezes um mais a taxa, elevado ao número de períodos. A taxa é ao mês, e o prazo, em meses. Desta vez, está certo.
Mas peça sempre a conta escrita, não só o resultado: é na conta que você vê se ela elevou ou multiplicou.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Calcule R$ 5.000 a 1% ao mês por 2 anos; diga em quanto tempo o dinheiro dobra a 12% ao ano, pela regra do 72 e pela conta exata; e escreva a fórmula da planilha." Resposta de exemplo: "5.000 × 1,01² = R$ 5.100,50. Dobra em 6 anos (exato: 6,1). Fórmula: =A1*(1+A2*A3). E 1% ao mês = 12% ao ano." Marcas: "taxa ao mês com prazo em anos ✗ (certo: 1,01²⁴ → R$ 6.348,67)"; "fórmula de juros simples na planilha ✗ (certo: =A1*(1+A2)^A3)"; "1% × 12 ✗ (12,68%)"; "regra do 72 ✓".

**NARRAÇÃO:**
Agora, aprofundando. Aplique as partes A um, A três e A quatro: peça a conta de cinco mil reais a um por cento ao mês por dois anos, o tempo para dobrar a doze por cento ao ano, pela regra do setenta e dois e pela conta exata, e a fórmula da planilha.
Três erros típicos aparecem. Ela mistura as unidades: taxa ao mês com prazo em anos, elevando a dois em vez de a vinte e quatro. O certo é seis mil trezentos e quarenta e oito e sessenta e sete.
Ela usa juros simples sem avisar: escreve na planilha a fórmula que multiplica a taxa pelo prazo, em vez de elevar.
E ela transforma a taxa mensal em anual multiplicando por doze: um por cento ao mês são doze vírgula sessenta e oito ao ano, não doze.
A regra do setenta e dois, seis anos, ela acertou. Refaça na planilha, com o acento circunflexo, antes de usar o número.

### 8. Fechamento (≈ 30 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: nos juros compostos, os juros de cada período entram na base e também rendem. A conta é o valor de hoje vezes um mais a taxa, elevado ao número de períodos, com taxa e prazo na mesma unidade. O tempo e a taxa pesam mais do que parece, a favor de quem aplica e contra quem deve.
Na próxima aula, como transformar uma taxa ao mês numa taxa ao ano, e por que "subiu dois pontos" não é o mesmo que "subiu dois por cento".

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você aplica R$ 3.000 a 0,8% ao mês por 18 meses. Quanto tem no fim com juros compostos, e quanto teria com juros simples? *(→ §2, A1)*
2. Um anúncio promete "dobrar o seu dinheiro em 2 anos". Que taxa ao ano, mais ou menos, isso exige? Compare com o CDI de 13,65% ao ano. *(→ A3)*
3. Você pode começar a aplicar agora ou daqui a 10 anos, com o mesmo valor e a mesma taxa, e vai resgatar na mesma data. O que muda no resultado e por quê? *(→ §4, A2)*

<details><summary>Respostas</summary>

1. Compostos: 3.000 × 1,008¹⁸ ≈ **R$ 3.462,67**. Simples: 3.000 × (1 + 0,008 × 18) = **R$ 3.432,00**. A diferença, uns R$ 31, é juro sobre juro. (§2, A1)
2. Pela regra do 72: 72 ÷ 2 anos ≈ **36% ao ano**, mais de duas vezes e meia o CDI. Um retorno desses sem risco não existe: pergunte de onde ele vem. (A3)
3. Começando agora, o dinheiro fica 10 anos a mais rendendo juro sobre juro, e o crescimento é maior justamente no fim, quando a base é maior. Com 10% ao ano, 20 anos → ×6,7; 30 anos → ×17,4. O tempo é o ingrediente principal. (§4, A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Abra uma planilha e monte as quatro células da A4: valor de hoje, taxa, prazo e a fórmula `=valor*(1+taxa)^prazo`. Confira com a função VF (A4).
2. Use R$ 1.000 e a taxa de 1% ao mês. Faça a coluna mês a mês por 24 meses (A4). Em outra coluna, faça os juros simples (A1). Marque o mês em que a diferença passa de R$ 10 e o valor no mês 24.
3. Refaça com 12 meses e confira os 12,68% (§2).
4. Pela regra do 72, estime em quantos meses os R$ 1.000 dobram a 1% ao mês, e confira na coluna (A3).

Os valores são de exemplo; se usar os seus, eles ficam com você.

## Frase-resumo

> **Nos juros compostos, os juros entram na base e rendem também: VF = VP × (1 + i)ⁿ, com taxa e prazo na mesma unidade. O tempo e a taxa pesam mais do que parece, a favor de quem aplica e contra quem deve.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Juros simples | os juros de cada período são calculados sempre sobre o valor inicial: VF = VP × (1 + i × n) |
| Juros compostos | juro sobre juro: os juros de cada período entram na base do período seguinte: VF = VP × (1 + i)ⁿ |
| Valor presente (VP) | quanto um dinheiro vale hoje, no início da conta |
| Valor futuro (VF) | quanto o dinheiro vale no fim do prazo, depois dos juros |
| Taxa (i) | o juro por período, escrito como número na conta (1% = 0,01) |
| Período (n) | o número de meses, anos ou dias da conta; sempre na mesma unidade da taxa |
| Regra do 72 | atalho: 72 ÷ taxa (em %) ≈ tempo para dobrar, na unidade da taxa |
| CDI | taxa de referência da renda fixa; o módulo 2 explica de onde vem |
| Função VF | função de planilha que calcula o valor futuro: =VF(taxa; períodos; pagamento; −valor de hoje) |
