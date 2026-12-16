# Aula 12.8 — Cenários ponderados e margem de segurança

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Valuation básico |
| Duração-alvo | ~10,2 min de narração (≈ 1.783 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno troca o valor único por **três cenários** (pessimista, base, otimista), cada um com uma narrativa e os números que ela implica (crescimento, duração, retorno sobre o capital); testa cada narrativa com "possível, plausível, provável"; atribui probabilidades e calcula o **valor esperado**; aplica uma **margem de segurança** para chegar a um preço máximo; descobre **que cenário o preço de hoje compra** (com a tabela taxa × crescimento); atualiza pesos quando chega fato novo; e refuta "o valor esperado é o cenário mais provável" e "se o meu valor está longe do preço, o mercado está errado". |
| Pré-requisito | Aula 12.7 (DCF da WEG, sensibilidade e DCF reverso, → aula 12.7 A2, A3, A5); aula 12.6 (taxa do caso base e o caminho em dólar, → aula 12.6 A4, A5); aula 12.3 (ROIC × custo de capital, → aula 12.3 A1); aula 12.1 (o que o preço embute, → aula 12.1 A4); aula 9.2 (possível, plausível, provável; dois métodos e margem; cenários, → aula 9.2 A1, A3, A4); aula 9.4 (pré-mortem, → aula 9.4 A1); aula 9.5 (vereditos, → aula 9.5 A3) |
| Fontes (internas, não narradas) | GRADE: `09` AF6 (cenários ponderados por probabilidade; CFA 2027 "probability-weighted scenarios") · `07` §4 (Damodaran, *Narrative and Numbers*: possível, plausível, provável; ligar narrativa a motores de valor), https://pages.stern.nyu.edu/~adamodar/pdfiles/country/narrative&numbersshort2023.pdf (via `07`, lido 2026-12-15) · `05` §1 (margem de segurança de Graham; ex. valor 50, margem 30% → 35) · **Buffett, carta de 1992**: "we insist on a margin of safety in our purchase price… the cornerstone of investment success", https://www.berkshirehathaway.com/letters/1992.html (frase conferida na página, lido 2026-12-15) · Graham, *O Investidor Inteligente*, cap. 20 (margem de segurança; redação literal **[não verificado]**, não citada) · **o modelo de DCF da aula 12.7** (script `dcf.py`: NOPAT 2025 R$ 6,65 bi; reinvestimento = crescimento ÷ ROIC; ROIC 38%; perpetuidade a 5%; caixa líquido R$ 2,70 bi; não controladores R$ 1,14 bi; 4,197 bi de ações) · crescimento da receita da WEG 2020–2025 ≈ 18,5% a.a. (DFP 2021 e 2025, CVM, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/, lido 2026-12-15) · lucro dos 12 meses até set/2026 R$ 6,27 bi (ITR 2026, CVM) · release 4T25 da WEG (solar e câmbio pesaram), https://api.mziq.com/mzfilemanager/v2/d/50c1bd3e-8ac6-42d9-884f-b9d69f690602/e93d71d4-7174-addd-7179-527d63dc51ce?origin=2 (lido 2026-12-15) · os três cenários, as probabilidades, o valor esperado, a margem e a tabela taxa × crescimento: **[análise]**, premissas didáticas nossas, não projeção da empresa nem de analista |
| Caso real | A WEG, com o DCF da aula 12.7 a 15% ao ano. Pessimista (crescer 3% por 5 anos e perder o fosso): R$ 12,07 por ação. Base (10% por 5 anos, ROIC mantido): R$ 17,06. Otimista (18% por 10 anos, o ritmo de 2020–2025): R$ 28,70. Pesos 25/50/25: valor esperado R$ 18,72; com margem de 30%, preço máximo R$ 13,11. A ação a R$ 47,40 (14/12/2026) só cabe num cenário com taxa de 12% e 18% de crescimento por 10 anos (R$ 46,39). Exercício de método, não preço-alvo nem recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita a partir de `09` AF6, `07` §4 e `05` §1 (GRADE). Não há seção do caderno destinada a esta aula. Usa o DCF da 12.7 sem refazer a mecânica. Estratégias de "investimento em valor" e de compra escalonada são só mencionadas (módulo 17). Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** o DCF da aula 12.7 terminando num número grande: "R$ 17,06 por ação". O número treme e se abre numa faixa: "R$ 12 … R$ 29". Um balão: "qual desses é o valor?".

**NARRAÇÃO:**
Na aula passada, o DCF da WEG deu dezessete reais e seis centavos por ação. Parece uma resposta. Mas esse número saiu de uma única história sobre o futuro. E se a história for outra? Esta aula troca o número único por três histórias, e mostra o que fazer com elas.

### 2. O conceito: três cenários, um valor esperado e uma margem (≈ 55 s)

**TELA:** três colunas. "PESSIMISTA · narrativa → números → valor". "BASE · narrativa → números → valor". "OTIMISTA · narrativa → números → valor". Embaixo, a conta: "valor esperado = Σ probabilidade × valor do cenário". Depois, uma régua: "preço máximo = valor × (1 − margem de segurança)". Rodapé: "Buffett, carta de 1992: a margem de segurança é 'the cornerstone of investment success'".

**NARRAÇÃO:**
Um **cenário** é uma história coerente sobre o futuro da empresa, com os números que essa história implica: quanto ela cresce, por quanto tempo, e quanto ganha sobre o capital que investe.
Você monta três. O **pessimista**: o que acontece se as coisas derem errado de um jeito realista. O **base**: o que você acha mais provável. O **otimista**: o que acontece se der certo, sem fantasia. Cada um passa pelo DCF e dá um valor.
Depois, você atribui uma probabilidade a cada cenário, somando cem por cento, e calcula o **valor esperado**: cada valor vezes a sua probabilidade, somados.
Por fim, a **margem de segurança**, a ideia de Benjamin Graham que Warren Buffett chamou de pedra fundamental do investimento: você só aceita pagar bem abaixo do valor que estimou, para que um erro seu não vire prejuízo. O preço máximo é o valor vezes um menos a margem.
Três cenários não eliminam a incerteza. Eles mostram o tamanho dela.

### 3. Exemplo real: a WEG em três histórias (≈ 1 min 10 s)

**TELA:** a ficha "caso de estudo · WEG · DCF a 15% (aula 12.7) · [análise]". Três linhas: "Pessimista (25%): solar e câmbio seguem pesando, cresce 3% ao ano por 5 anos, concorrência leva o retorno ao custo do capital → R$ 12,07". "Base (50%): 10% ao ano por 5 anos, ROIC de 38% mantido → R$ 17,06". "Otimista (25%): repete 2020–2025, 18% ao ano por 10 anos, ROIC mantido → R$ 28,70". A conta: "0,25 × 12,07 + 0,50 × 17,06 + 0,25 × 28,70 = R$ 18,72". "Margem de 30% → preço máximo 18,72 × 0,70 = R$ 13,11". E, à parte, o preço: "R$ 47,40 em 14/12/2026". Rodapé: "exercício de método; não é preço-alvo nem recomendação".

**NARRAÇÃO:**
A WEG, com o modelo da aula doze ponto sete e a taxa de quinze por cento do caso base.
No cenário pessimista, os problemas que a própria empresa apontou no fim de dois mil e vinte e cinco, energia solar fraca e real forte, continuam; ela cresce três por cento ao ano por cinco anos, e a concorrência acaba levando o retorno dela para perto do custo do capital. Doze reais e sete por ação.
No base, cresce dez por cento ao ano por cinco anos e mantém o retorno alto. Dezessete e seis.
No otimista, repete o que fez de dois mil e vinte a dois mil e vinte e cinco: dezoito por cento ao ano, agora por dez anos. Vinte e oito e setenta.
Com pesos de vinte e cinco, cinquenta e vinte e cinco por cento, o valor esperado é dezoito e setenta e dois. Com margem de trinta por cento, o preço máximo seria treze e onze.
E a ação estava a quarenta e sete e quarenta. Nenhum dos três cenários chega perto. Antes de concluir qualquer coisa, a parte A4 vai perguntar: que história o mercado está contando, que nós não contamos?

### 4. O que você abre mão (≈ 20 s)

**TELA:** uma balança. De um lado: "a incerteza à vista, uma regra de preço". Do outro: "probabilidades subjetivas", "três modelos em vez de um", "a margem pode fazer você nunca comprar".

**NARRAÇÃO:**
As probabilidades são suas, não vêm de lugar nenhum; dois analistas sérios dão pesos diferentes. Você faz três avaliações em vez de uma. E a margem de segurança tem um custo real: numa empresa que o mercado sempre paga caro, ela pode deixar você de fora para sempre. É uma troca consciente: menos chances, menos erros grandes.

### 5. Da prática (≈ 10 s)

**TELA:** um cartão "[análise]": "escreva o pessimista primeiro, e com o mesmo cuidado do otimista".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: escreva o cenário pessimista primeiro, com o mesmo cuidado que você daria ao otimista. Quem começa pelo sonho costuma escrever um pessimista que é só o sonho com um desconto.

### 6. Aprofundando (≈ 5 min 45 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · três cenários, três narrativas", "A2 · probabilidades e valor esperado", "A3 · a margem de segurança", "A4 · que cenário o preço de hoje compra", "A5 · atualizar os cenários, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: três histórias, três valores, um valor esperado e uma margem. Agora, cinco partes: como escrever cada narrativa e transformá-la em números, como pôr as probabilidades, a margem de segurança em detalhe, a pergunta mais útil da aula, que cenário o preço compra, e como atualizar tudo quando chega um fato novo.

#### A1 — Três cenários, três narrativas

**TELA:** uma tabela "narrativa → alavanca do modelo (aula 12.7) → número". "Pessimista: 'solar e câmbio seguem fracos; concorrentes alcançam' → crescimento 3% por 5 anos; ROIC na perpetuidade = custo do capital (15%) → R$ 12,07". "Base: 'cresce com a economia global e a eletrificação, sem acelerar' → 10% por 5 anos; ROIC 38% → R$ 17,06". "Otimista: 'repete a década' → 18% por 10 anos (receita 2020–2025: ≈ 18,5% a.a.); ROIC 38% → R$ 28,70". Ao lado, o teste de cada narrativa: "possível? plausível? provável? (aula 9.2 A1)". Um alerta: "cenário ≠ base ± 10% em todas as linhas".

**NARRAÇÃO:**
Cada cenário começa por uma frase, não por um número. Depois você pergunta: que alavancas do modelo essa frase mexe?
No modelo da aula doze ponto sete há três alavancas principais: quanto a empresa cresce, por quanto tempo, e quanto ela ganha sobre o capital que reinveste.
O pessimista diz: "solar e câmbio seguem fracos, e os concorrentes alcançam". Isso mexe no crescimento, três por cento por cinco anos, e no fosso: na perpetuidade, o retorno cai até o custo do capital, como na aula doze ponto três, e crescer deixa de criar valor.
O base diz: "cresce com a economia e com a eletrificação, sem acelerar". Dez por cento por cinco anos, retorno mantido.
O otimista diz: "repete a década". De dois mil e vinte a dois mil e vinte e cinco, a receita cresceu uns dezoito e meio por cento ao ano, nos arquivos da CVM. Dezoito por cento por dez anos.
Agora, o teste da aula nove ponto dois. É possível? Plausível? Provável? O otimista é possível e plausível, porque aconteceu. Provável por mais dez anos, numa empresa que já fatura quarenta bilhões, é outra conversa.
E um cuidado: cenário não é o base com dez por cento a mais e a menos em todas as linhas. Isso é sensibilidade. Cenário é uma história diferente, e cada história mexe em alavancas diferentes.

#### A2 — Probabilidades e valor esperado

**TELA:** a conta com três jogos de pesos. "25/50/25 → R$ 18,72". "20/50/30 → R$ 19,55". "10/30/60 → R$ 23,54". Um gráfico de barras com os três valores (12,07 · 17,06 · 28,70) e uma linha pontilhada no valor esperado, que cai **entre** as barras. Um cartão: "o valor esperado não é um cenário; olhe a faixa e a assimetria".

**NARRAÇÃO:**
Com os pesos de vinte e cinco, cinquenta e vinte e cinco, o valor esperado é dezoito e setenta e dois. Se você acha o otimista um pouco mais provável, trinta por cento, e o pessimista vinte: dezenove e cinquenta e cinco. Mesmo pondo sessenta por cento no otimista, vinte e três e cinquenta e quatro.
Repare em duas coisas.
Primeiro, o valor esperado não é nenhum dos cenários. É uma média: nenhum futuro vai dar exatamente dezoito e setenta e dois. Por isso ele não substitui olhar a faixa inteira, de doze a vinte e nove.
Segundo, a faixa é assimétrica. O otimista fica onze reais acima do base; o pessimista, cinco abaixo. Quando o lado bom é maior que o lado ruim, o valor esperado fica acima do base, e é bom saber disso antes de escolher os pesos, não depois.
Os pesos são julgamento. Escreva por que escolheu cada um, para poder conferir depois se o seu julgamento era bom.

#### A3 — A margem de segurança

**TELA:** uma régua de preço. "Valor esperado R$ 18,72". Três marcas abaixo: "margem 20% → R$ 14,98" · "margem 30% → R$ 13,11" · "pessimista R$ 12,07". Ao lado: "preço máximo = valor × (1 − margem)" e "margem que você exige = tamanho do erro que você aceita". Uma nota: "quanto mais incerto o negócio, maior a margem; FII de papel na aula 9.2 A3".

**NARRAÇÃO:**
A margem de segurança transforma o valor num preço máximo. Valor esperado de dezoito e setenta e dois, margem de vinte por cento: catorze e noventa e oito. Margem de trinta: treze e onze.
Que margem usar? Não há número oficial; é uma escolha sua, e deve crescer com a incerteza. Um negócio previsível, com contratos longos, pede menos. Uma empresa cuja faixa de cenários vai de doze a vinte e nove pede mais.
Um teste simples: compare o preço máximo com o cenário pessimista. Aqui, com trinta por cento, o preço máximo de treze e onze fica perto do pessimista, doze e sete. Quer dizer: se o pior cenário acontecer, você perde pouco. É exatamente o que a margem deve fazer.
Na aula nove ponto dois, você fez a mesma conta para um fundo imobiliário. A ideia é a mesma; o que muda é o tamanho da faixa.

#### A4 — Que cenário o preço de hoje compra

**TELA:** uma tabela "valor por ação × taxa × crescimento por 10 anos (ROIC 38%, perpetuidade 5%) [análise]". Linhas: "11%: 33,48 · 43,43 · 56,61 · 73,95"; "12%: 28,20 · 36,05 · **46,39** · 59,92"; "13%: 24,27 · 30,60 · 38,88 · **49,65**"; "15%: 18,85 · 23,15 · 28,70 · 35,83". Colunas: "crescimento 10% · 14% · 18% · 22%". O preço "R$ 47,40" acende as duas células em negrito. Embaixo, duas perguntas: "a taxa de 15% é a certa para a WEG? (aula 12.6 A4: caminho em dólar ≈ 14,1%)" · "18% por mais 10 anos é provável? (A1)".

**NARRAÇÃO:**
Quando o preço fica muito longe de todos os seus cenários, a primeira suspeita deve cair sobre as suas premissas, não sobre o mercado.
A ferramenta é o DCF reverso da aula doze ponto sete, organizado numa tabela: taxa nas linhas, crescimento por dez anos nas colunas. Onde está o preço de quarenta e sete e quarenta?
Ele aparece em dois lugares. Com taxa de doze por cento e crescimento de dezoito por cento ao ano por dez anos: quarenta e seis e trinta e nove. Ou com treze por cento e vinte e dois de crescimento: quarenta e nove e sessenta e cinco.
Agora, a história por trás dessa célula. O mercado parece usar uma taxa menor que a nossa, o que faz algum sentido para uma empresa que vende sessenta por cento fora do Brasil e oscila menos que a bolsa, como na aula doze ponto seis. E parece acreditar que a WEG repete a última década por mais uma.
Esse é o resultado honesto do exercício: com a nossa taxa, o preço não cabe em nenhum cenário; com uma taxa menor, cabe no otimista. A pergunta da tese deixa de ser "está cara?" e vira: "eu acredito em doze por cento e em mais dez anos de dezoito?" É uma pergunta que se pode estudar.

#### A5 — Atualizar os cenários, e as crenças erradas

**TELA:** um registro datado. "15/12/2026 · fato novo: ITR do 3º tri; lucro de 12 meses R$ 6,27 bi, abaixo dos R$ 6,38 bi de 2025 · efeito: mais peso no pessimista (25 → 30%), menos no otimista (25 → 20%) · novo valor esperado: R$ 17,89 · cenários originais mantidos, revisão registrada (aula 9.5 A3)". Embaixo, três frases que ganham ✗. "O valor esperado é o cenário mais provável" → "é uma média (A2)". "Margem de segurança é pessimismo" → "é seguro contra o seu erro (A3)". "Se o meu valor está longe do preço, o mercado está errado" → "primeiro, confira as suas premissas (A4)".

**NARRAÇÃO:**
Cenários envelhecem. Quando chega um fato novo, você não apaga o modelo: muda os pesos e registra o porquê.
Exemplo. O ITR do terceiro trimestre de dois mil e vinte e seis mostrou o lucro dos últimos doze meses em seis vírgula dois sete bilhões, abaixo dos seis vírgula três oito de dois mil e vinte e cinco. Isso não quebra o cenário base, mas deixa o pessimista um pouco mais provável. Pesos de trinta, cinquenta e vinte: valor esperado de dezessete e oitenta e nove. Os cenários originais ficam como estavam, e a revisão entra no registro, como na aula nove ponto cinco. O pré-mortem da aula nove ponto quatro é uma boa fonte do cenário pessimista: ele já lista o que pode dar errado.
Três crenças erradas.
"O valor esperado é o cenário mais provável." Não: é uma média que pode não corresponder a nenhum futuro.
"Margem de segurança é pessimismo." Não: é um seguro contra o seu próprio erro, que existe mesmo quando a empresa é ótima.
"Se o meu valor está longe do preço, o mercado está errado." Talvez. Mas primeiro confira as suas premissas, a taxa acima de todas. O mercado pode estar errado; você também.

### 7. Com a IA (≈ 1 min 10 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: montar três cenários e o valor esperado. Depois, o aprofundamento: a margem e o cenário que o preço compra.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Tenho três valores para uma ação: R$ 20 (pessimista), R$ 30 (base) e R$ 45 (otimista), com probabilidades de 20%, 50% e 30%. Calcule o valor esperado e o preço máximo com margem de 25%. Descreva que narrativa cada cenário precisaria ter." Marcas: "0,2 × 20 + 0,5 × 30 + 0,3 × 45 = R$ 32,50 ✓" · "32,50 × 0,75 = R$ 24,38 ✓" · "narrativas que só mudam o número ±% ✗". Lista "confira": "1 · probabilidades somam 100%?" · "2 · cada cenário mexe em alavancas diferentes?" · "3 · chamou o valor esperado de 'preço-alvo' ou 'recomendação'? ✗".

**NARRAÇÃO:**
Peça o valor esperado e o preço máximo de três valores dados, e uma narrativa para cada cenário.
Confira a conta: trinta e dois e cinquenta de valor esperado, vinte e quatro e trinta e oito de preço máximo. E confira as narrativas: se o pessimista for só "tudo dez por cento pior", a IA fez sensibilidade, não cenário. Peça uma história diferente, que mexa em alavancas diferentes.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos, com "confira". "1 · Com o modelo da aula 12.7 numa planilha, monte a tabela de valor por ação para taxas de 11% a 15% e crescimento de 10% a 22% por 10 anos, e diga em que células cai o preço de R$ 47,40." Confira: "valores sobem com crescimento e caem com a taxa ✓; 12% × 18% ≈ 46 ✓; reinvestimento esquecido (FCFF = NOPAT) ✗; perpetuidade com crescimento maior que a taxa ✗". "2 · Chegou um fato novo: o lucro de 12 meses caiu. Atualize os pesos 25/50/25." Confira: "mudou os pesos e explicou ✓; apagou os cenários originais ✗; trocou a narrativa para manter o mesmo valor ✗".

**NARRAÇÃO:**
Dois pedidos.
O primeiro é a tabela da parte A4. Peça a IA para montar a planilha e diga as premissas. Os erros típicos: esquecer o reinvestimento, tratando todo o lucro operacional como caixa livre, o que infla todos os valores; e aceitar uma perpetuidade com crescimento maior que a taxa, que dá um número absurdo. Confira uma célula à mão, com o modelo da aula doze ponto sete.
O segundo é a atualização da parte A5. O erro típico é mais sutil: a IA reescreve os cenários para que o valor esperado continue o mesmo, ou apaga o registro anterior. Exija os cenários originais intactos, os pesos novos e a razão escrita.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: troque o valor único por três histórias com números, pese-as, aplique uma margem de segurança, e pergunte que história o preço de hoje está comprando. Quando o preço não cabe em nenhum cenário, comece desconfiando de você.
Na próxima aula, tudo isso vira um documento: a tese e o relatório de uma empresa, com cada número apontando para o arquivo da CVM.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Seus cenários para uma empresa dão R$ 40, R$ 55 e R$ 90, com pesos de 30%, 50% e 20%. Calcule o valor esperado e o preço máximo com margem de 25%. A ação está a R$ 48: ela passa pela sua regra? *(→ §2, A2, A3)*
2. Um colega escreve: "pessimista = base − 15%; otimista = base + 15%". O que falta para isso ser uma análise de cenários? *(→ A1)*
3. O preço de uma ação está acima do seu cenário otimista. O que você investiga antes de concluir que o mercado está errado? *(→ A4)*

<details><summary>Respostas</summary>

1. 0,3 × 40 + 0,5 × 55 + 0,2 × 90 = 12 + 27,5 + 18 = **R$ 57,50**; preço máximo 57,50 × 0,75 ≈ **R$ 43,13**. A R$ 48, **não passa**: está abaixo do valor esperado, mas sem a margem que você exigiu. (§2, A2, A3)
2. Falta a **narrativa**: cada cenário é uma história diferente que mexe em alavancas diferentes (crescimento, duração, retorno sobre o capital); ±15% em tudo é sensibilidade. (A1)
3. As próprias premissas: a taxa (um ponto a menos muda muito o valor), a duração do crescimento e o retorno sobre o capital. Faça a tabela taxa × crescimento e veja que história o preço exige; depois julgue se ela é provável. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 30 min, fora do vídeo)

O exercício do módulo (`08` §2): o DCF de 3 cenários de uma empresa real, como caso de estudo.
1. Com o DCF que você montou na aula 12.7 (→ aula 12.7 A2, A3, A4), escreva uma frase de narrativa para o pessimista, o base e o otimista e diga que alavancas cada uma mexe (A1).
2. Calcule o valor por ação de cada cenário, escolha os pesos, escreva por que, e calcule o valor esperado (A2).
3. Escolha uma margem de segurança, justifique pela largura da faixa e calcule o preço máximo (A3).
4. Monte a tabela taxa × crescimento e marque onde cai o preço do dia. Escreva, em duas frases, que história o preço compra e se você acha essa história provável (A4).

## Frase-resumo

> **Um valor só esconde a incerteza; três cenários com narrativa a mostram. Pese-os, exija margem de segurança e pergunte que história o preço de hoje está comprando, desconfiando primeiro das suas premissas.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Cenário | uma história coerente sobre o futuro da empresa, com os números que ela implica |
| Narrativa | a frase que resume a história de um cenário, antes dos números |
| Alavanca do modelo | a premissa que a narrativa mexe: crescimento, duração, retorno sobre o capital, taxa |
| Valor esperado | a soma dos valores dos cenários, cada um vezes a sua probabilidade |
| Assimetria | quando o lado bom e o lado ruim ficam a distâncias diferentes do cenário base |
| Margem de segurança | o desconto que você exige sobre o valor estimado, como seguro contra o próprio erro |
| Preço máximo | valor × (1 − margem de segurança) |
| Sensibilidade | mexer uma premissa de cada vez, para cima e para baixo; não é cenário |
| Cenário que o preço compra | a combinação de premissas que faz o valor igualar o preço de hoje |
