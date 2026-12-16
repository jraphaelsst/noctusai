# Aula 1.5 — Valor presente, valor futuro e custo de oportunidade

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Juros, inflação e tempo |
| Duração-alvo | ~13,5 min de narração (≈ 2355 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno traz um valor futuro a valor presente (VP = VF ÷ (1 + i)ⁿ), explica a taxa de desconto como custo de oportunidade ("o que eu ganharia na melhor alternativa de risco e prazo parecidos", de preferência líquida), aplica a regra de ouro (fluxo real com taxa real, nominal com nominal), calcula o aporte mensal de uma meta com juros e o valor presente de uma série de parcelas, e faz essas contas na planilha e na Calculadora do Cidadão. |
| Pré-requisito | Aula 1.4 (taxa real; caminho de volta nominal ↔ real) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §1.1 (custo de oportunidade = o que se deixa de ganhar na melhor alternativa; vira conta de valor presente; R$ 1.000 em poder de compra de hoje em 5 anos a IPCA + 7,49% → R$ 696,88; regra de ouro: real com real, nominal com nominal; glossário "custo de oportunidade") e §3.1 (PU do Prefixado = 1.000 ÷ (1 + taxa)^anos) e §5 (Prefixado 2031: PU de resgate R$ 603,15 a 12,94% em 23/10/2026 e R$ 542,58 a 15,87% em 26/10/2026, Tesouro Transparente) · `05-valuation-e-preco-justo.md` §1 (VP = VF ÷ (1 + r)ⁿ; taxa de desconto = custo de oportunidade; R$ 1.000 em 5 anos a CDI 13,65% → R$ 527,42; regra de ouro) e §6 item 1 (valor do dinheiro no tempo, real × nominal, custo de oportunidade) · aula 0.6 A2 (meta de R$ 50.000 corrigida a R$ 63.269 em 2031; aporte sem juros R$ 1.054; "a conta com juros é do módulo 1") · aula 0.5 §3, A2 (CDI líquido 11,60% a.a. ≈ 0,92% a.m.) · aula 0.4 A3 (tabela do IR) · **BCB, Calculadora do Cidadão, "Aplicação com depósitos regulares"**, https://www3.bcb.gov.br/CALCIDADAO/publico/exibirFormAplicacaoDepositosRegulares.do?method=exibirFormAplicacaoDepositosRegulares (lido 2026-12-15): campos "número de meses", "taxa de juros mensal", "valor do depósito regular" (feito no início de cada mês), "valor obtido ao final"; calcula também o nº de meses, a taxa e o depósito · funções VP, VF, PGTO de planilha (Excel e Google Planilhas em português): conhecimento de uso · prazo de 4,15 anos implícito no PU do Prefixado 2031 em 23/10/2026: [conta nossa], coerente com a contagem em dias úteis (aula 1.2 A2) · aproximação de aplicar a taxa líquida de 11,60% a.a. mês a mês: [análise], o IR é cobrado no resgate |
| Caso real | O preço do Tesouro Prefixado é um valor presente: em 23/10/2026, o Prefixado 2031 pagaria R$ 1.000 no vencimento, a uma taxa de 12,94% ao ano; 1.000 ÷ 1,1294^4,15 ≈ R$ 603, o preço oficial do dia (R$ 603,15). Três dias depois, com a taxa a 15,87%, o mesmo R$ 1.000 futuro valia R$ 542,58 hoje. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M3 o §1.1 (conceito; a aplicação como régua fica em 3.10, como na GRADE). Fecha a promessa da aula 0.6 A2 (aporte da meta com juros). O valor presente das parcelas prepara a aula 1.6. Perpetuidade e preço justo de um FII ficam para os módulos 7 e 12 (só menção). Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas portas. Na da esquerda, "R$ 12.000 hoje". Na da direita, "R$ 14.000 daqui a 2 anos". Um ponto de interrogação. Embaixo, em letras pequenas: "e se fossem R$ 15.000?".

**NARRAÇÃO:**
Você pode receber doze mil reais hoje ou catorze mil daqui a dois anos. Qual escolhe?
Catorze mil é mais dinheiro. Mas não é o mesmo dinheiro: um chega hoje, o outro só daqui a dois anos. Para comparar, é preciso trazer os dois para a mesma data. É o que esta aula ensina.

### 2. O conceito: valor presente e custo de oportunidade (≈ 1 min 25 s)

**TELA:** uma linha do tempo com "hoje" e "daqui a 2 anos". Uma seta para a direita, "capitalizar: VF = VP × (1 + i)ⁿ". Uma seta para a esquerda, "descontar: VP = VF ÷ (1 + i)ⁿ". A conta: "R$ 14.000 ÷ 1,1365² = R$ 10.839". Ao lado, "R$ 12.000 hoje > R$ 10.839": a porta da esquerda se acende.

**NARRAÇÃO:**
Na primeira aula do módulo, você levou um valor de hoje para o futuro: o valor futuro é o valor presente vezes um mais a taxa, elevado ao número de períodos. Isso se chama **capitalizar**.
Agora, o caminho de volta. Se você sabe quanto vai receber no futuro, quanto isso vale hoje? Divida, em vez de multiplicar: o **valor presente** é o valor futuro dividido por um mais a taxa, elevado ao número de períodos. Isso se chama **descontar**, e a taxa usada se chama **taxa de desconto**.
Que taxa usar? A do que você faria com o dinheiro se o tivesse hoje. Se os doze mil estivessem na sua mão, você poderia aplicá-los. Com o CDI de treze vírgula sessenta e cinco por cento ao ano, os catorze mil daqui a dois anos valem, hoje, catorze mil dividido por um vírgula um três seis cinco ao quadrado: dez mil, oitocentos e trinta e nove reais. Menos que os doze mil de hoje. Fique com os doze mil.
Essa taxa tem um nome importante: **custo de oportunidade**. É o que você deixa de ganhar na melhor alternativa que tinha à mão. Escolher os catorze mil daqui a dois anos tem um custo: abrir mão de aplicar os doze mil por dois anos.
Repare na ideia por trás: **um real hoje vale mais que um real amanhã**, porque o real de hoje pode ser aplicado. A taxa de desconto mede quanto mais.

### 3. Exemplo real: o preço do Tesouro Prefixado é um valor presente (≈ 1 min 15 s)

**TELA:** a tela de um título: "Tesouro Prefixado 2031 · paga R$ 1.000 no vencimento". Duas linhas, com os dados oficiais do Tesouro Transparente: "23/10/2026 · taxa 12,94% ao ano · preço R$ 603,15"; "26/10/2026 · taxa 15,87% ao ano · preço R$ 542,58". A conta, por cima: "1.000 ÷ 1,1294^4,15 ≈ 603"; "1.000 ÷ 1,1587^4,15 ≈ 543". Rodapé: "4,15 anos: prazo contado em dias úteis".

**NARRAÇÃO:**
O mercado faz essa conta o tempo todo. O exemplo mais limpo é o Tesouro Prefixado.
O Prefixado é um título do governo que paga um valor fixo, mil reais, numa data marcada. O que você paga hoje por ele é o valor presente desses mil reais, descontados pela taxa do dia.
Em vinte e três de outubro de 2026, o Prefixado com vencimento em 2031 tinha uma taxa de doze vírgula noventa e quatro por cento ao ano, e faltavam pouco mais de quatro anos para o vencimento. Mil reais divididos por um vírgula um dois nove quatro, elevado a quatro vírgula quinze. Dá uns seiscentos e três reais. O preço oficial do dia era seiscentos e três e quinze.
Três dias depois, no fim de semana da eleição, a taxa subiu para quinze vírgula oitenta e sete. Os mesmos mil reais no mesmo dia de 2031, descontados a uma taxa maior, passaram a valer quinhentos e quarenta e dois e cinquenta e oito. Você viu essa queda na aula de objetivos e prazos e o salto da taxa na aula de ponto percentual. Agora você sabe a conta que liga os dois: taxa de desconto maior, valor presente menor. O módulo dois volta a esse ponto, porque ele explica por que o preço de quase todo investimento de renda cai quando os juros sobem.

### 4. O que você abre mão (≈ 30 s)

**TELA:** um controle deslizante de "taxa de desconto" de 8% a 16%. O valor presente de "R$ 14.000 em 2 anos" muda ao mexer: R$ 12.003 a 8%, R$ 10.839 a 13,65%, R$ 10.404 a 16%. Rótulo: "a resposta depende da taxa que você escolhe".

**NARRAÇÃO:**
O valor presente é tão bom quanto a taxa que você escolhe. Com oito por cento, os catorze mil valem uns doze mil hoje, praticamente o mesmo que a outra porta. Com dezesseis, menos de dez mil e quinhentos. Escolher a taxa é um julgamento, e uma taxa errada dá uma resposta errada com cara de precisa.
E o valor presente supõe que o dinheiro futuro vai mesmo chegar. Se houver risco de não chegar, a conta simples não basta: a taxa precisa ser maior. O módulo dois começa por aí.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de comparar duas opções com datas diferentes, escreva: qual a minha alternativa? quanto ela rende, líquida?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de qualquer escolha entre dinheiro agora e dinheiro depois, escreva qual é a sua alternativa de verdade e quanto ela rende líquida. Metade dos erros de valor presente está na escolha da taxa, não na conta.

### 6. Aprofundando (≈ 7 min 35 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta passo a passo", "A2 · que taxa usar: o custo de oportunidade", "A3 · a regra de ouro: real com real", "A4 · séries: o aporte da meta e as parcelas", "A5 · na planilha, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: para comparar valores em datas diferentes, traga todos para a mesma data; o valor presente é o valor futuro dividido por um mais a taxa, elevado ao prazo; e a taxa é o custo de oportunidade. Agora, vamos aprofundar em cinco partes. A conta passo a passo. Como escolher a taxa. A regra de ouro, que junta esta aula com a de taxa real. As séries de pagamentos: o aporte de uma meta e o valor de um parcelamento. E como fazer na planilha, com as crenças erradas.

#### A1 — A conta passo a passo

**TELA:** quatro passos: "1. o valor futuro e a data"; "2. a taxa de desconto, na unidade do prazo"; "3. VP = VF ÷ (1 + i)ⁿ"; "4. compare na mesma data". Exemplo resolvido: "R$ 1.000 daqui a 5 anos, CDI de 13,65% ao ano → 1.000 ÷ 1,1365⁵ = R$ 527,42". Ao lado, a conferência: "527,42 × 1,1365⁵ = 1.000".

**NARRAÇÃO:**
Os passos são parecidos com os do valor futuro.
Um: anote quanto vai receber e quando.
Dois: escolha a taxa de desconto, na mesma unidade do prazo. Prazo em anos, taxa ao ano.
Três: divida o valor futuro por um mais a taxa, elevado ao prazo.
Quatro: compare com o que está na outra mão, na mesma data.
Exemplo: mil reais daqui a cinco anos, com o CDI de treze vírgula sessenta e cinco por cento. Mil dividido por um vírgula um três seis cinco elevado a cinco: quinhentos e vinte e sete reais e quarenta e dois centavos. Ou seja: aplicando quinhentos e vinte e sete e quarenta e dois hoje, nessa taxa, você teria os mil em cinco anos. É isso que "valor presente" quer dizer.
Uma conferência rápida: multiplique o valor presente por um mais a taxa, elevado ao prazo. Tem de voltar ao valor futuro.

#### A2 — Que taxa usar: o custo de oportunidade

**TELA:** uma régua com três perguntas: "a alternativa tem risco parecido?", "tem prazo parecido?", "é líquida de imposto?". Depois, o caso da abertura com "R$ 15.000 em 2 anos": "taxa bruta 13,65% → VP = R$ 11.613 → fica com os R$ 12.000"; "taxa líquida (CDB por 2 anos, IR de 15%: 11,71% ao ano) → VP = R$ 12.020 → empate técnico, a favor dos R$ 15.000".

**NARRAÇÃO:**
A taxa de desconto é o custo de oportunidade: o que você ganharia na **melhor alternativa** comparável. Três perguntas ajudam a escolher.
A alternativa tem risco parecido? Se o dinheiro futuro é quase certo, compare com uma aplicação segura, como o CDI ou o Tesouro. Se ele é incerto, a taxa tem de ser maior.
Tem prazo parecido? Para um dinheiro que chega em dois anos, compare com uma aplicação de dois anos.
É líquida de imposto? A alternativa real é o que sobra para você. Se o dinheiro futuro chega sem imposto, compare com o rendimento **líquido** da alternativa.
Veja como a terceira pergunta muda a resposta. Troque os catorze mil da abertura por quinze mil. Com a taxa bruta, treze vírgula sessenta e cinco, os quinze mil valem hoje onze mil, seiscentos e treze: fique com os doze mil. Mas, se você aplicasse os doze mil num CDB por dois anos, pagaria quinze por cento de imposto sobre o ganho, e teria uns catorze mil, novecentos e setenta e cinco. A taxa líquida equivalente é de onze vírgula setenta e um por cento ao ano. Com ela, os quinze mil valem hoje doze mil e vinte. Agora as duas portas empatam, com uma pequena vantagem para os quinze mil.
Repare: o custo de oportunidade não é "quanto rende o CDI". É o que **você** ganharia, de verdade, na alternativa que realmente tem.
E isso vale para qualquer escolha, não só para contas. Deixar dinheiro parado na conta corrente tem um custo de oportunidade: o rendimento que ele teria numa aplicação segura.

#### A3 — A regra de ouro: real com real, nominal com nominal

**TELA:** dois caminhos que chegam ao mesmo lugar. Caminho real: "R$ 1.000 em poder de compra de hoje, daqui a 5 anos, taxa real 7,49% (Tesouro IPCA+) → 1.000 ÷ 1,0749⁵ = R$ 696,88". Caminho nominal: "os mesmos R$ 1.000 corrigidos pela inflação de 4,82%: 1.000 × 1,0482⁵ = R$ 1.265,38 → taxa nominal 12,67% → 1.265,38 ÷ 1,1267⁵ ≈ R$ 696,9". Um terceiro caminho, riscado: "1.000 ÷ 1,1267⁵ = R$ 550,76 (misturou: valor real com taxa nominal)".

**NARRAÇÃO:**
Agora a aula de taxa real entra no valor presente, com uma regra que não pode ser quebrada: **valor real se desconta com taxa real; valor nominal, com taxa nominal**. Misturar dá um número sem sentido.
Um exemplo. Você quer saber quanto vale hoje um dinheiro que, daqui a cinco anos, vai comprar o que mil reais compram hoje. Esse é um valor **real**: mil reais em poder de compra de hoje. Então use uma taxa real, como a do Tesouro IPCA mais, que em dezembro de 2026 pagava a inflação mais sete vírgula quarenta e nove por cento. Mil dividido por um vírgula zero sete quatro nove elevado a cinco: seiscentos e noventa e seis e oitenta e oito. É o que você precisaria aplicar hoje, nesse título, para ter os mil reais de poder de compra em cinco anos.
O mesmo dá para fazer em valores nominais. Com inflação de quatro vírgula oitenta e dois por cento, os mil reais de poder de compra serão mil, duzentos e sessenta e cinco reais daqui a cinco anos. A taxa nominal equivalente, você calculou na aula passada: doze vírgula sessenta e sete. Mil, duzentos e sessenta e cinco dividido por um vírgula um dois seis sete elevado a cinco: os mesmos seiscentos e noventa e sete, arredondando.
O erro é misturar: dividir os mil reais **reais** pela taxa **nominal**. Dá quinhentos e cinquenta: um número que não quer dizer nada. É o erro mais comum de quem começa a calcular o valor de um investimento, e o curso vai cobrar essa regra quando chegar ao preço justo de um fundo imobiliário.

#### A4 — Séries: o aporte da meta e o valor das parcelas

**TELA:** a meta da Bia, da aula 0.6: "R$ 63.269 em 60 meses". Duas contas. "Sem juros: 63.269 ÷ 60 = R$ 1.054 por mês". "Com juros de 0,92% ao mês (CDI líquido de 11,60% ao ano): aporte = VF × i ÷ ((1 + i)ⁿ − 1) = R$ 795 por mês". A fórmula da série: "VF de aportes iguais = aporte × ((1 + i)ⁿ − 1) ÷ i". Depois, a Calculadora do Cidadão: "Aplicação com depósitos regulares · nº de meses: 60 · taxa mensal: 0,92% · valor obtido ao final: 63.269 → depósito regular ≈ R$ 788 (depósito no início do mês)". Por fim, "valor presente de parcelas = parcela × (1 − (1 + i)⁻ⁿ) ÷ i": "12 parcelas de R$ 1.000, a 0,92% ao mês → R$ 11.313".

**NARRAÇÃO:**
Até agora, um valor só, numa data só. Na vida, o dinheiro vem em séries: um aporte todo mês, uma parcela todo mês.
Na aula de objetivos, a Bia, que é inventada, precisava de sessenta e três mil, duzentos e sessenta e nove reais em sessenta meses. Sem contar o rendimento, eram mil e cinquenta e quatro por mês. Aquela aula prometeu a conta com juros. Aqui está.
Se a Bia aplicar todo mês num investimento que rende o CDI líquido, uns onze vírgula seis por cento ao ano, ou zero vírgula noventa e dois ao mês, cada aporte rende juro sobre juro até a data da meta. O valor futuro de uma série de aportes iguais é o aporte vezes, um mais a taxa elevado ao número de meses, menos um, tudo dividido pela taxa. Fazendo a conta ao contrário, o aporte que leva aos sessenta e três mil é de uns setecentos e noventa e cinco reais por mês. Duzentos e cinquenta e nove a menos que sem juros. É o dinheiro guardado trabalhando.
Uma ressalva: usar a taxa líquida mês a mês é uma aproximação, porque o imposto é cobrado no resgate. Para uma meta, ela serve bem.
Você não precisa da fórmula: a Calculadora do Cidadão do Banco Central tem a opção "Aplicação com depósitos regulares". Você informa o número de meses, a taxa mensal e o valor que quer ao final, e ela calcula o depósito. Ela supõe o depósito no **início** de cada mês, por isso dá um pouco menos, uns setecentos e oitenta e oito: cada depósito rende um mês a mais.
E o caminho de volta, para parcelas: o valor presente de uma série de parcelas iguais. É quanto vale hoje um parcelamento, descontado pela sua taxa. Doze parcelas de mil reais, descontadas a zero vírgula noventa e dois por cento ao mês, valem hoje onze mil, trezentos e treze. Esse número é a chave da próxima aula: é com ele que se decide entre pagar à vista e parcelar.

#### A5 — Na planilha, e as crenças erradas

**TELA:** uma planilha com três funções. "=VP(13,65%;5;0;-1000) → 527,42"; "=PGTO(0,92%;60;0;-63269) → 795"; "=VP(0,92%;12;-1000) → 11.313". Rodapé: "o sinal de menos marca o dinheiro que sai do seu bolso; trocar o sinal só muda o sinal do resultado". Depois, três frases que ganham ✗: "R$ 1.000 daqui a 5 anos = R$ 1.000", "qualquer taxa serve", "dinheiro parado não custa nada".

**NARRAÇÃO:**
As planilhas têm três funções para esta aula, todas com a mesma lógica da função VF da primeira aula.
**VP**, de valor presente: a taxa, o número de períodos, a parcela, que é zero para um valor só, e o valor futuro com o sinal de menos.
**PGTO**, de pagamento: a taxa, o número de períodos, o valor presente, zero, e o valor futuro que você quer. Ela devolve o aporte.
E a mesma **VP** com uma parcela em vez de valor futuro devolve o valor presente de uma série de parcelas.
O sinal de menos é só uma convenção: marca o dinheiro que sai do seu bolso. Se o resultado vier negativo, troque o sinal.
E três crenças erradas.
"Mil reais daqui a cinco anos são mil reais." Não são: valem hoje o que você precisaria aplicar para tê-los, quinhentos e vinte e sete com o CDI de hoje. E, com a inflação, compram menos.
"Qualquer taxa serve para descontar." A taxa tem de ser a da sua melhor alternativa de risco e prazo parecidos, líquida, e real se o valor for real. Uma taxa errada dá uma resposta errada com cara de precisa.
"Dinheiro parado não custa nada." Custa o que ele renderia na alternativa segura. É o custo de oportunidade.

### 7. Com a IA (≈ 1 min 45 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "Prefiro R$ 12.000 hoje ou R$ 14.000 daqui a 2 anos? Use o CDI de 13,65% ao ano e mostre a conta." Um cartão "a IA devolveu" (exemplo): "Trazendo para hoje: 14.000 ÷ 1,1365² ≈ R$ 10.839. É menos que R$ 12.000: fique com os 12 mil." Um cartão "confira": "os dois valores na mesma data ✓"; "dividiu, que é descontar ✓"; "o CDI é a sua melhor alternativa? você decide".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Primeiro, o básico. Peça: "prefiro doze mil reais hoje ou catorze mil daqui a dois anos? Use o CDI de treze vírgula sessenta e cinco por cento ao ano e mostre a conta".
Uma resposta típica traz os catorze mil para hoje: catorze mil dividido por um vírgula um três seis cinco ao quadrado, uns dez mil oitocentos e trinta e nove. Menos que doze mil: fique com os doze.
Confira com a seção dois. Ela levou os dois valores para a mesma data, e dividiu, que é descontar. Certo.
Mas repare na taxa: ela usou o CDI porque você mandou. A taxa certa é o seu custo de oportunidade, o que você ganharia de verdade na sua melhor alternativa. Isso a IA não sabe; quem sabe é você.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Minha alternativa é um CDB a 13,65% bruto. Quanto valem hoje R$ 15.000 daqui a 2 anos? Quanto vale hoje um dinheiro que, em 5 anos, vai comprar o que R$ 1.000 compram hoje? E qual aporte mensal leva a R$ 63.269 em 60 meses, a 0,92% ao mês?" Resposta de exemplo: "15.000 × 1,1365² ≈ R$ 19.375. Os R$ 1.000: 1.000 ÷ 1,1267⁵ ≈ R$ 550. Aporte (PGTO): ≈ R$ 795 por mês." Marcas: "multiplicou em vez de dividir ✗"; "taxa bruta, sem imposto ✗ (líquida 11,71% → ≈ R$ 12.020)"; "valor real com taxa nominal ✗ (real: 1.000 ÷ 1,0749⁵ ≈ R$ 696,88)"; "aporte ✓".

**NARRAÇÃO:**
Agora, aprofundando. Aplique as partes A dois a A quatro: peça quanto valem hoje quinze mil reais daqui a dois anos, se a sua alternativa é um CDB; quanto vale hoje um dinheiro que, em cinco anos, vai comprar o que mil reais compram hoje; e o aporte mensal da meta da Bia.
Os erros típicos aparecem. Ela troca a direção: multiplica os quinze mil por um mais a taxa, em vez de dividir.
Ela usa a taxa bruta da alternativa, sem descontar o imposto. Com a taxa líquida, onze vírgula setenta e um, os quinze mil valem hoje uns doze mil e vinte.
E ela mistura real e nominal: desconta os mil reais "em dinheiro de hoje" com uma taxa que inclui a inflação, e dá quinhentos e cinquenta. Valor real pede taxa real: seiscentos e noventa e seis e oitenta e oito.
O aporte, uns setecentos e noventa e cinco por mês, ela acertou. Pergunte sempre: este valor é real ou nominal? E a taxa?

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: para comparar dinheiro em datas diferentes, traga tudo para hoje. O valor presente é o valor futuro dividido por um mais a taxa, elevado ao prazo, e a taxa é o seu custo de oportunidade: o que a sua melhor alternativa renderia, líquida. Real com real, nominal com nominal.
Na última aula do módulo, essas contas viram defesa: os juros contra você, no cartão de crédito e nos parcelamentos.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma empresa oferece R$ 8.000 hoje ou R$ 10.000 daqui a 3 anos. A sua melhor alternativa segura rende 9% ao ano líquido. Qual escolhe? *(→ §2, A1, A2)*
2. Você quer ter R$ 30.000 daqui a 4 anos e consegue uma aplicação de 0,8% ao mês líquido. Quanto precisa aplicar por mês? E sem juros? *(→ A4)*
3. Um colega calcula o valor de hoje de "R$ 5.000 em poder de compra de hoje, daqui a 10 anos" dividindo por 1,12¹⁰, porque o CDI é 12%. O que está errado? *(→ A3)*

<details><summary>Respostas</summary>

1. VP = 10.000 ÷ 1,09³ ≈ **R$ 7.721,83** < R$ 8.000: fique com os R$ 8.000 hoje. (§2, A1, A2)
2. 48 meses: aporte = 30.000 × 0,008 ÷ (1,008⁴⁸ − 1) ≈ **R$ 515 por mês** (sem juros: 30.000 ÷ 48 = R$ 625). (A4)
3. Misturou valor **real** (poder de compra de hoje) com taxa **nominal** (o CDI inclui inflação). Para um valor real, use uma taxa real (ex.: a do Tesouro IPCA+), ou corrija o valor pela inflação esperada e desconte com a nominal. (A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 30 min, fora do vídeo)

1. Escolha uma meta sua da aula 0.6 (o quê, quanto, quando). Corrija o valor pela inflação até a data (aula 0.6 A2, aula 1.3 A2).
2. Defina a sua alternativa segura e a taxa dela, líquida (A2). Converta para ao mês (aula 1.2 A1).
3. Calcule o aporte mensal com juros, na função PGTO e na Calculadora do Cidadão, "Aplicação com depósitos regulares" (A4, A5). Compare com o aporte sem juros. Cabe na sobra do seu orçamento (aula 0.3)?
4. Confira a regra de ouro: refaça a conta em valores reais, com o valor de hoje e uma taxa real (A3). O aporte de hoje deve dar parecido.

Os seus números ficam com você.

## Frase-resumo

> **Para comparar dinheiro em datas diferentes, traga tudo para hoje: VP = VF ÷ (1 + i)ⁿ. A taxa é o custo de oportunidade, o que a sua melhor alternativa renderia, líquida. Real com real, nominal com nominal.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Capitalizar | levar um valor de hoje para o futuro: VF = VP × (1 + i)ⁿ |
| Descontar | trazer um valor futuro para hoje: VP = VF ÷ (1 + i)ⁿ |
| Valor presente (VP) | quanto vale hoje um dinheiro que só chega no futuro |
| Taxa de desconto | a taxa usada para descontar; deve ser o custo de oportunidade |
| Custo de oportunidade | o que você deixa de ganhar na melhor alternativa comparável (risco e prazo parecidos, líquida) |
| Regra de ouro | valor real com taxa real; valor nominal com taxa nominal |
| Série de pagamentos | valores iguais em datas regulares (aportes, parcelas) |
| Aporte mensal (com juros) | VF × i ÷ ((1 + i)ⁿ − 1) |
| Valor presente de parcelas | parcela × (1 − (1 + i)⁻ⁿ) ÷ i |
| Funções VP, VF, PGTO | funções de planilha para valor presente, valor futuro e pagamento |
| Tesouro Prefixado | título do governo que paga um valor fixo (R$ 1.000) no vencimento; o preço de hoje é o valor presente; módulo 3 |
