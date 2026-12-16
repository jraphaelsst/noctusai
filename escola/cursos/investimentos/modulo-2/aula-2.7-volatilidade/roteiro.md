# Aula 2.7 — Volatilidade: medir o sobe e desce

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 2 · Risco × retorno e o sistema financeiro |
| Duração-alvo | ~10,3 min de narração (≈ 1798 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno calcula a média e o desvio padrão de uma série curta de retornos (à mão e na planilha), interpreta o desvio padrão como a "largura típica" do sobe e desce, transforma a volatilidade mensal em anual pela raiz do tempo, compara a volatilidade de dois investimentos com dados oficiais, e sabe o que a volatilidade não mede (crédito, inflação, o futuro). |
| Pré-requisito | Aula 2.6 (risco de mercado, → aula 2.6 A1); usa a planilha da aula 1.1 (→ aula 1.1 A4) e o compor de retornos (→ aula 1.1 A1) |
| Fontes (internas, não narradas) | GRADE: "base de 12.6 e 17.5" · ANBIMA C-Pro I, item 4 (risco e retorno; citado na GRADE) · **Ibovespa, variação mensal**, BCB/SGS série 7832, https://api.bcb.gov.br/dados/serie/bcdata.sgs.7832/dados?formato=json&dataInicial=01/01/2018&dataFinal=31/12/2019 (lido 2026-12-15): 2018 mês a mês (jan +11,14 … dez −1,81) · **CDI no mês**, BCB/SGS série 4391, https://api.bcb.gov.br/dados/serie/bcdata.sgs.4391/dados?formato=json&dataInicial=01/01/2018&dataFinal=31/12/2018 (lido 2026-12-15): 2018 — 0,58 · 0,46 · 0,53 · 0,52 · 0,52 · 0,52 · 0,54 · 0,57 · 0,47 · 0,54 · 0,49 · 0,49 · contas [conta nossa]: Ibovespa 2018 — média 1,37% ao mês, desvio padrão amostral 6,48 p.p., anualizado ×√12 ≈ 22,4%, ano composto ≈ +15,0%, meses dentro de média ± 1 desvio: 7 de 12, queda de abr a jun (mai × jun) ≈ −15,5%; CDI 2018 — média 0,52% ao mês, desvio 0,04 p.p. (≈ 0,13% ao ano), ano composto ≈ +6,41%; razão dos desvios ≈ 175 · regra "cerca de 2 em cada 3 resultados dentro de média ± 1 desvio" vale para a distribuição normal: aproximação, dita como tal · nomes das funções do Excel em português (MÉDIA, DESVPAD.A, DESVPAD.P, RAIZ): **[não verificado em página oficial nesta data; em outras planilhas os nomes podem mudar]** · caso Master (aula 0.4 §3) como exemplo de risco que a volatilidade não mostra · aula 2.6 A4 (2021, risco de inflação) |
| Caso real | 2018, dados do Banco Central: o Ibovespa rendeu ≈ 15% no ano com desvio padrão de 6,48 pontos ao mês (≈ 22% ao ano); o CDI rendeu ≈ 6,4% com desvio de 0,04 ponto ao mês. A bolsa rendeu mais, e balançou cerca de 175 vezes mais. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, "a escrever" na GRADE (base de 12.6 e 17.5). O Ibovespa de 2018 é o caso porque é a série oficial mensal disponível no SGS (termina em 2019). Volatilidade de carteira, correlação e Sharpe não entram (17.5, 17.11; GRADE v1). Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas estradas que saem do mesmo ponto e chegam ao mesmo destino, "+12% no ano". Uma é reta e plana. A outra é uma montanha-russa, com uma descida de "−15%" no meio. Legenda: "mesmo destino, viagens diferentes".

**NARRAÇÃO:**
Dois investimentos rendem doze por cento no ano. Um chegou lá subindo um pouquinho todo mês. O outro subiu, despencou quinze por cento no meio do caminho e se recuperou no fim. No extrato de dezembro, são iguais. Para quem precisou do dinheiro em junho, são muito diferentes. Esta aula ensina a medir essa diferença com um número: a volatilidade.

### 2. O conceito: média e desvio padrão (≈ 1 min 40 s)

**TELA:** uma série de cinco retornos mensais inventados, marcada "[exemplo]": "+2%, −1%, +3%, 0%, +1%". Uma linha horizontal na média: "média = 1%". De cada barra, uma seta até a linha: "+1, −2, +2, −1, 0". Um rótulo: "desvio padrão ≈ 1,6 ponto: o tamanho típico dessas setas". Ao lado, outra série com a mesma média e setas minúsculas: "+1,1%, +0,9%, +1,0%, +1,1%, +0,9% → desvio ≈ 0,1 ponto".

**NARRAÇÃO:**
Para medir o sobe e desce, olhe os retornos de vários períodos, por exemplo, de cada mês.
Primeiro, a **média**: some e divida pela quantidade. Na série do exemplo, mais dois, menos um, mais três, zero e mais um: a média é um por cento ao mês.
Depois, a pergunta que interessa: quanto cada mês se afasta da média? Uns ficam acima, outros abaixo. O **desvio padrão** é o tamanho típico desse afastamento. Nessa série, cerca de um vírgula seis ponto percentual.
Agora compare com outra série, com a mesma média de um por cento, mas em que todo mês fica entre zero vírgula nove e um vírgula um. O desvio padrão dela é de um décimo de ponto. Mesma média, balanço muito menor.
No mercado, o desvio padrão dos retornos tem um nome: **volatilidade**. Volatilidade alta quer dizer que o investimento balança muito em torno da média; baixa, que anda quase sempre perto dela. Ela é a medida mais usada do risco de mercado, aquele da aula anterior.

### 3. Exemplo real: Ibovespa e CDI em 2018 (≈ 1 min 25 s)

**TELA:** dois gráficos de barras mês a mês, 2018 (Banco Central, séries 7832 e 4391), na mesma escala. Ibovespa: "jan +11,14 · fev +0,52 · mar +0,01 · abr +0,88 · mai −10,87 · jun −5,20 · jul +8,88 · ago −3,21 · set +3,48 · out +10,19 · nov +2,38 · dez −1,81". CDI: doze barrinhas quase iguais, entre 0,46 e 0,58. Placar: "Ibovespa: ano ≈ +15,0% · média 1,37% ao mês · desvio 6,48 pontos"; "CDI: ano ≈ +6,4% · média 0,52% ao mês · desvio 0,04 ponto".

**NARRAÇÃO:**
Um caso com dados do Banco Central: o ano de 2018, mês a mês, para o Ibovespa, o principal índice de ações do país, e para o CDI.
O CDI rendeu, em cada mês, entre zero vírgula quarenta e seis e zero vírgula cinquenta e oito por cento. No ano, cerca de seis vírgula quatro. O desvio padrão mensal foi de quatro centésimos de ponto. Praticamente uma linha reta.
O Ibovespa subiu onze por cento em janeiro, caiu quase onze em maio, mais cinco em junho, subiu quase nove em julho e dez em outubro. No ano, cerca de quinze por cento. O desvio padrão mensal foi de seis vírgula quarenta e oito pontos.
Juntando: a bolsa rendeu mais que o dobro do CDI naquele ano, e balançou cerca de cento e setenta e cinco vezes mais. É o retrato do risco e do retorno andando juntos. Quem tinha a bolsa e precisou vender no fim de junho vendeu depois de duas quedas seguidas. Quem podia esperar, terminou o ano bem.

### 4. O que você abre mão (≈ 35 s)

**TELA:** uma lupa sobre a palavra "volatilidade" com três avisos: "mede o passado"; "mede o sobe e desce de preço, não o calote nem a inflação"; "depende do período escolhido". Um exemplo: "CDB de um banco que quebra: extrato sobe todo dia, volatilidade quase zero, até o dia da liquidação".

**NARRAÇÃO:**
Volatilidade é útil, mas é um número só, e ele esconde coisas.
Ela mede o passado. O próximo ano pode balançar mais ou menos.
Ela mede o sobe e desce do preço, não o risco de crédito. Um CDB de um banco que vai quebrar sobe um pouquinho todo dia no extrato: volatilidade quase zero, até o dia da liquidação. Ela também não mede o risco de inflação.
E ela depende do período que você escolhe. Doze meses calmos dão um número; doze meses de crise dão outro.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "pergunte: se este investimento cair dois desvios padrão no mês em que eu precisar, o meu plano aguenta?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: use a volatilidade como teste de estresse. Pegue a média menos dois desvios padrão e pergunte: se isso acontecer no mês em que eu precisar do dinheiro, meu plano aguenta? Se não, o problema não é o investimento, é o prazo.

### 6. Aprofundando (≈ 6 min 45 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta à mão", "A2 · a conta na planilha", "A3 · ler o número: faixa típica e ano", "A4 · o que a volatilidade não mede", "A5 · onde usar, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a volatilidade é o desvio padrão dos retornos, o tamanho típico do sobe e desce em torno da média, e a bolsa balança muito mais que o CDI. Agora, cinco partes: a conta à mão, a conta na planilha, como ler o número, o que ele não mede, e onde ele vai ser usado, com as crenças erradas.

#### A1 — A conta à mão

**TELA:** a série do exemplo em cinco passos. "1 · média: (2 − 1 + 3 + 0 + 1) ÷ 5 = 1". "2 · desvios: 2−1 = +1; −1−1 = −2; 3−1 = +2; 0−1 = −1; 1−1 = 0". "3 · ao quadrado: 1, 4, 4, 1, 0 → soma 10". "4 · divida por n − 1 = 4: 2,5 (variância)". "5 · raiz: √2,5 ≈ 1,58 ponto". Uma nota: "dividir por n (5) dá 1,41: é o desvio da população; para uma amostra de meses, use n − 1".

**NARRAÇÃO:**
A conta tem cinco passos. Faça comigo com a série do exemplo.
Um: a média. Dois menos um mais três mais zero mais um dá cinco; dividido por cinco meses, um por cento.
Dois: o desvio de cada mês em relação à média. Mais um, menos dois, mais dois, menos um e zero.
Três: eleve cada desvio ao quadrado. Isso tira os sinais, para os de cima e os de baixo não se anularem, e dá mais peso aos afastamentos grandes. Fica um, quatro, quatro, um e zero. Soma: dez.
Quatro: divida pela quantidade de meses menos um. Dez dividido por quatro: dois vírgula cinco. Esse número se chama **variância**.
Cinco: tire a raiz quadrada, para voltar à unidade original, pontos percentuais. A raiz de dois vírgula cinco é um vírgula cinquenta e oito.
Por que dividir por quatro e não por cinco? Porque os seus meses são uma amostra de todos os meses possíveis, e dividir por n menos um corrige um pequeno viés dessa amostra. Se dividir por cinco, dá um vírgula quarenta e um. Para séries longas, a diferença some.

#### A2 — A conta na planilha

**TELA:** uma planilha com os retornos na coluna A (A1 a A12, Ibovespa 2018). Fórmulas: "=MÉDIA(A1:A12) → 1,37"; "=DESVPAD.A(A1:A12) → 6,48"; "=DESVPAD.P(A1:A12) → 6,21"; "=DESVPAD.A(A1:A12)*RAIZ(12) → 22,45". Uma nota: "nomes do Excel em português; em outras planilhas o nome pode mudar". Ao lado, a ligação com a aula 1.1: "ano composto: =PRODUTO(1+A1:A12/100)−1".

**NARRAÇÃO:**
Na planilha, a conta é uma fórmula. Ponha os retornos de cada mês numa coluna, como na planilha da primeira aula do módulo um.
A média sai com a função MÉDIA. O desvio padrão de uma amostra, com a função DESVPAD ponto A, no Excel em português. Existe também a DESVPAD ponto P, que divide por n em vez de n menos um. Use a ponto A.
Com os doze meses do Ibovespa de 2018, a média dá um vírgula trinta e sete e o desvio padrão, seis vírgula quarenta e oito. Em outros programas de planilha, os nomes das funções podem ser diferentes; procure por "desvio padrão" na ajuda.
E não confunda a média com o retorno do ano. O ano se calcula compondo os meses, como você aprendeu: um mais cada retorno, multiplicados, menos um. Para o Ibovespa de 2018, cerca de quinze por cento, não doze vezes a média.

#### A3 — Ler o número: faixa típica e ano

**TELA:** uma faixa horizontal: "média ± 1 desvio = 1,37 − 6,48 a 1,37 + 6,48 = de −5,1% a +7,8% ao mês". Os doze meses de 2018 como pontos: sete dentro da faixa, cinco fora (jan, mai, jun, jul, out). Rótulo: "em teoria (distribuição normal), cerca de 2 em cada 3; em 2018, 7 de 12". Depois, a conversão: "volatilidade anual ≈ mensal × √12 ≈ mensal × 3,46: Ibovespa 6,48 → ≈ 22%; CDI 0,04 → ≈ 0,13%". Rodapé: "a raiz supõe meses independentes: aproximação".

**NARRAÇÃO:**
Como ler o número?
Um jeito prático é a **faixa típica**: a média mais ou menos um desvio padrão. Para o Ibovespa de 2018, de menos cinco vírgula um a mais sete vírgula oito por cento ao mês. Pela teoria estatística, numa distribuição em forma de sino, cerca de dois terços dos resultados caem dentro dessa faixa. Na vida real, os mercados nem sempre seguem o sino, então trate isso como aproximação. Em 2018, sete dos doze meses caíram dentro; cinco ficaram fora, e alguns bem fora.
O segundo cuidado é a unidade de tempo. Um desvio padrão mensal não se compara com um anual. Para passar do mês para o ano, o mercado multiplica pela raiz quadrada de doze, cerca de três vírgula quarenta e seis. Por quê a raiz, e não doze? Porque meses bons e ruins se compensam em parte; o balanço cresce mais devagar que o tempo. É também uma aproximação, que supõe que um mês não depende do outro.
Com ela, o Ibovespa de 2018 teve uma volatilidade de cerca de vinte e dois por cento ao ano. O CDI, de treze centésimos de ponto.

#### A4 — O que a volatilidade não mede

**TELA:** quatro cartões. "Crédito: CDB de banco que vai quebrar tem volatilidade quase zero (aula 2.6)". "Inflação: 2021, CDI estável e perda real de 5% (aula 2.6 A4)". "A pior sequência: em 2018, maio e junho juntos ≈ −15,5%; a volatilidade não diz a ordem dos meses". "O futuro: a de 2018 não é a de 2027".

**NARRAÇÃO:**
Quatro coisas que a volatilidade não mostra.
O risco de crédito. Um CDB rende um pouco todo dia, com volatilidade quase zero, até o dia em que o banco quebra. O caso Master mostrou isso.
O risco de inflação. Em 2021, o CDI foi estável, de baixíssima volatilidade, e perdeu cinco por cento para a inflação.
A pior sequência. O desvio padrão não sabe a ordem dos meses. Em 2018, maio e junho seguidos somaram uma queda de cerca de quinze e meio por cento. Quem precisava do dinheiro em junho sentiu essa queda, não a média. Por isso, além da volatilidade, olhe a maior queda de um período.
E o futuro. A volatilidade é uma fotografia do passado. Ela ajuda a ter uma ideia do tamanho do balanço, mas não promete nada.

#### A5 — Onde usar, e as crenças erradas

**TELA:** duas setas para a frente: "módulo 12: o risco de uma ação no cálculo do retorno exigido (12.6)"; "módulo 17: a volatilidade de uma carteira (17.5)". Onde achar dados para calcular: "SGS do Banco Central: CDI (4391), IPCA (433), Ibovespa até 2019 (7832)"; "histórico de preços de um ativo: módulo 4". Depois, quatro frases que ganham ✗: "volátil = ruim", "baixa volatilidade = seguro", "a média diz tudo", "a volatilidade de ontem é a de amanhã".

**NARRAÇÃO:**
Onde isso vai ser usado no curso? No módulo doze, para medir o risco de uma ação no cálculo do retorno que se exige dela. E no último módulo, para medir o risco de uma carteira inteira. Aqui, basta saber calcular e ler.
Para praticar, use séries oficiais do Banco Central, como o CDI e o IPCA de cada mês. O módulo quatro mostra onde achar o histórico de preços de uma ação ou de uma cota.
As crenças erradas.
"Volátil é ruim." Volátil é balançar muito. Para quem tem prazo longo e não precisa vender no meio, o balanço pode ser o preço de um retorno maior, como a bolsa em 2018. Para a reserva de emergência, é ruim.
"Baixa volatilidade é sinônimo de seguro." O CDB de um banco que vai quebrar e o CDI de 2021 têm volatilidade baixíssima.
"A média diz tudo." Duas séries com a mesma média podem ter balanços muito diferentes, e o ano não é doze vezes a média.
"A volatilidade de ontem é a de amanhã." É uma estimativa, não uma promessa.

### 7. Com a IA (≈ 1 min 40 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "Calcule a média e o desvio padrão destes retornos mensais, com os passos, e diga o que eles querem dizer: +2%, −1%, +3%, 0%, +1%." Um cartão "a IA devolveu" (exemplo): "Média: 1% ao mês. Desvio padrão: 1,58 ponto. Ou seja, o investimento oscila entre −1,58% e +1,58% todo mês." Um cartão "confira": "média e desvio ✓"; "leitura ✗: o desvio é o afastamento típico em torno da média (1%), não em torno de zero, e não é um limite".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Primeiro, o básico. Passe os retornos do exemplo, mais dois, menos um, mais três, zero e mais um, e peça a média, o desvio padrão e o que eles querem dizer, com os passos.
Uma resposta típica acerta as contas: média de um por cento ao mês, desvio de um vírgula cinquenta e oito ponto. Confira com a seção dois: certo.
Mas a leitura sai torta: "o investimento oscila entre menos um vírgula cinquenta e oito e mais um vírgula cinquenta e oito todo mês". O desvio padrão é o tamanho típico do afastamento em torno da média, não em torno de zero, e não é um limite: o mês de mais três passou longe. Peça sempre a interpretação junto com o número.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Com os 12 retornos mensais do Ibovespa de 2018, calcule na planilha o desvio padrão mensal e o anual, e compare o risco com o de um CDB de um banco pequeno, que quase não oscila." Resposta de exemplo: "DESVPAD.P: 6,20 pontos ao mês. Anual: 6,20 × 12 = 74,4%. O CDB tem volatilidade quase zero: risco quase zero." Marcas: "desvio da população sem dizer ✗ (amostra, DESVPAD.A: 6,48)"; "anualizou × 12 ✗ (× √12 ≈ 3,46 → ≈ 22% ao ano)"; "baixa volatilidade = baixo risco ✗ (crédito: caso Master; inflação: 2021)".

**NARRAÇÃO:**
Agora, aprofundando. Aplique as partes A dois a A quatro: com os doze meses do Ibovespa de 2018, peça à IA o desvio padrão mensal e o anual, na planilha, e a comparação com o CDB de um banco pequeno, que quase não oscila.
Três erros típicos. Ela usa o desvio da população sem dizer: a função ponto P, que divide por n, e dá seis vírgula vinte. Para uma amostra, a ponto A: seis vírgula quarenta e oito.
Ela anualiza multiplicando por doze, e chega a setenta e quatro por cento. O certo é a raiz de doze: uns vinte e dois por cento ao ano.
E ela conclui que o CDB, de volatilidade quase zero, tem risco quase zero. A parte A quatro mostrou o que a volatilidade não mede: o risco de crédito, como no caso Master, e o de inflação.
Peça os passos, e refaça um deles na planilha.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a volatilidade é o desvio padrão dos retornos, o tamanho típico do sobe e desce em torno da média. Calcule com n menos um, anualize pela raiz do tempo, e lembre que ela mede o passado e o preço, não o calote nem a inflação.
Na última aula do módulo, a outra metade do risco: quem garante o seu dinheiro quando o devedor falha, o FGC, e por que o Tesouro é o risco mais baixo do país.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Retornos mensais: +3%, −2%, +4%, +1%, −1%. Calcule a média e o desvio padrão amostral. *(→ A1)*
2. Um fundo tem volatilidade mensal de 4 pontos. Qual a volatilidade anual aproximada? E a faixa típica de um mês, se a média é 1%? *(→ A3)*
3. Um CDB de um banco pequeno mostra rendimento sobe-um-pouco-todo-dia, volatilidade quase zero, e paga 140% do CDI. A volatilidade diz que ele é seguro? *(→ §4, A4)*

<details><summary>Respostas</summary>

1. Média: (3 − 2 + 4 + 1 − 1) ÷ 5 = **1%**. Desvios: +2, −3, +3, 0, −2; quadrados 4, 9, 9, 0, 4 = 26; ÷ 4 = 6,5; √6,5 ≈ **2,55 pontos**. (A1)
2. 4 × √12 ≈ **13,9% ao ano**. Faixa típica: 1 ± 4 → **de −3% a +5%** ao mês (cerca de 2 em cada 3 meses, em teoria). (A3)
3. Não: volatilidade mede o sobe e desce do preço, não o risco de crédito; um banco que vai quebrar pode ter volatilidade quase zero até a liquidação. A taxa alta sugere prêmio de risco de crédito (aula 2.6 A2). (§4, A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. No SGS (aula 0.1 A2), copie o CDI de cada mês dos últimos 12 meses (série 4391) e o IPCA de cada mês (série 433). Numa planilha, calcule a média e o desvio padrão amostral de cada série (A2).
2. Anualize os dois desvios (A3). Qual série balança mais?
3. Copie o Ibovespa mensal de 2019 (série 7832, até o último mês disponível) e calcule a média, o desvio, a faixa típica e quantos meses ficaram fora dela (A2, A3).

## Frase-resumo

> **Volatilidade é o desvio padrão dos retornos: o tamanho típico do sobe e desce em torno da média. Calcule com n − 1, anualize por √12 (mensal), e lembre: ela mede o passado e o preço, não o calote nem a inflação.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Retorno do período | quanto o investimento rendeu num mês (ou dia, ou ano), em % |
| Média | soma dos retornos dividida pela quantidade |
| Desvio | quanto um retorno se afasta da média |
| Variância | média dos desvios ao quadrado (dividindo por n − 1 numa amostra) |
| Desvio padrão | raiz da variância; tamanho típico do afastamento da média |
| Volatilidade | o desvio padrão dos retornos de um investimento |
| Faixa típica | média ± 1 desvio padrão; cerca de 2/3 dos resultados, em teoria |
| Anualizar (√12) | passar a volatilidade mensal para anual multiplicando pela raiz de 12 |
| Maior queda (do período) | a pior sequência de perdas, que a volatilidade não mostra |
