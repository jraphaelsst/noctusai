# Aula 3.5 — Prefixado ou IPCA+: inflação implícita e curva de juros

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Renda fixa e Tesouro: a régua |
| Duração-alvo | ~11,4 min de narração (≈ 2002 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno calcula a inflação implícita entre um Prefixado e um IPCA+ de mesmo vencimento, diz em que cenário de inflação cada um rende mais, explica que escolher o Prefixado é apostar contra a inflação implícita e que o IPCA+ não aposta, recusa a comparação entre vencimentos diferentes, e lê a curva de juros (prazo diferente, taxa diferente) para comparar com o título de prazo parecido com o seu. |
| Pré-requisito | Aulas 3.3 (os três títulos, → aula 3.3 §2, A4) e 1.4 (taxa real e o caminho de volta, → aula 1.4 A1; real esperado e Focus, → aula 1.4 A3); usa pós × pré × híbrido da aula 2.3 (→ aula 2.3 A3), a meta de inflação da aula 1.3 (→ aula 1.3 A4) e o IR que come a inflação da aula 1.4 (→ aula 1.4 A4) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §3.3 (inflação implícita; Prefixado 2029 13,83% × IPCA+ 2029 IPCA + 7,14% em 14/12/2026 → 6,24%; julgamento "o Prefixado aposta, o IPCA+ não aposta"; só vencimentos iguais) e §3.4 (curva: Prefixado 2027 13,54%, 2029 13,83%, 2032 14,32% em 14/12/2026; "compare com o título de prazo parecido"), pausa do §3 (inflação implícita 12,5% × 6,5%), banco P11 e T2. Taxas: Tesouro Transparente, `PrecoTaxaTesouroDireto.csv`, data-base 14/12/2026, taxa de compra (baixado para o caderno em 15/12/2026; link no caderno §6.1). Prefixado 2031 14,19% e IPCA+ 2035 7,49% (caderno §3). IPCA 12 meses até nov/2026 4,82% (BCB/SGS 13522). Meta de inflação 3% ± 1,5 (aula 1.3 A4: Res. CMN 5.141/2024, Decreto 12.079/2024). Contas de cenário, conta depois do IR e leitura da curva: [conta nossa] e [análise]. Ementa: C-Pro I v1.2 item 1.7 (estrutura temporal das taxas de juros), link no Mapa do assunto do caderno. |
| Caso real | Tesouro Direto em 14/12/2026: Prefixado 2029 a 13,83% × IPCA+ 2029 a IPCA + 7,14% → inflação implícita de 6,24% ao ano; e a curva prefixada do mesmo dia: 13,54% (2027), 13,83% (2029), 14,32% (2032). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão no formato módulo → aulas; reescrita do caderno C-M3 §3.3 e §3.4, com a pausa do §3 (parte da inflação implícita), P11 e T2 adaptadas para o banco. Formato do dono de 2026-12-15: §5 Da prática, §6 Aprofundando, §7 Com a IA em IA1/IA2. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois cartões lado a lado, com a data 14/12/2026: "Tesouro Prefixado 2029: 13,83% ao ano" e "Tesouro IPCA+ 2029: IPCA + 7,14% ao ano". Uma mão hesita entre os dois. Pergunta no alto: "qual paga mais?".

**NARRAÇÃO:**
Dois títulos do governo, vencendo no mesmo ano. Um paga treze vírgula oitenta e três por cento ao ano. O outro paga a inflação mais sete vírgula catorze. Qual paga mais? A resposta honesta é: depende da inflação até lá. E existe um número que diz exatamente a partir de que inflação um ganha do outro. Esta aula ensina a calcular esse número e a ler a aposta que está por trás dele.

### 2. O conceito: a inflação que empata os dois (≈ 1 min 40 s)

**TELA:** uma balança. No prato da esquerda, "Prefixado: 13,83%, travado". No da direita, "IPCA+: 7,14% + a inflação que vier". Um cursor "inflação" desliza: em 4%, a balança pende para o Prefixado; em 8%, para o IPCA+. Num ponto, ela fica reta: "6,24% = inflação implícita". Embaixo: "inflação implícita = (1 + prefixado) ÷ (1 + real do IPCA+) − 1".

**NARRAÇÃO:**
Você já conhece os dois títulos da aula três ponto três. O **Prefixado** trava uma taxa em reais: você sabe hoje quanto vai receber. O **IPCA mais** trava uma taxa **real**: você recebe a inflação que vier, mais a taxa combinada.
Então o resultado do IPCA mais depende da inflação, e o do Prefixado não. Para alguma inflação, os dois rendem exatamente o mesmo. Essa inflação tem nome: **inflação implícita**. É a inflação que está "escondida" na diferença entre as duas taxas.
A conta é o caminho de volta da taxa real, que você aprendeu na aula um ponto quatro, só que agora procurando a inflação. Um mais a taxa do Prefixado, dividido por um mais a taxa real do IPCA mais, menos um.
Se a inflação ficar **abaixo** da implícita, o Prefixado rende mais, porque a inflação não alcançou a vantagem que ele travou. Se ficar **acima**, o IPCA mais rende mais, porque ele carrega a inflação inteira.
E repare na diferença de natureza. Escolher o Prefixado é apostar que a inflação vai ser menor que a implícita. O IPCA mais não aposta: ele garante o ganho real, seja qual for a inflação. É por isso que o curso usa o IPCA mais como régua do ganho real.

### 3. Exemplo real: 2029, em 14 de dezembro de 2026 (≈ 1 min 20 s)

**TELA:** os dados do Tesouro Transparente, taxa de compra de 14/12/2026: "Prefixado 2029: 13,83%"; "IPCA+ 2029: IPCA + 7,14%". A conta em três passos: "1,1383 ÷ 1,0714 = 1,0624"; "− 1"; "= 6,24% ao ano". Depois, uma régua de inflação com três marcas: "meta: 3%" · "últimos 12 meses: 4,82%" · "implícita: 6,24%".

**NARRAÇÃO:**
Os números de catorze de dezembro de 2026, da planilha oficial do Tesouro. O Prefixado 2029 pagava treze vírgula oitenta e três por cento ao ano. O IPCA mais 2029, a inflação mais sete vírgula catorze.
A conta: um vírgula um três oito três, dividido por um vírgula zero sete um quatro. Dá um vírgula zero seis dois quatro. Tirando um: seis vírgula vinte e quatro por cento ao ano.
Leia assim: se a inflação, em média, até 2029, ficar abaixo de seis vírgula vinte e quatro por cento ao ano, o Prefixado ganha. Se ficar acima, o IPCA mais ganha.
Agora ponha esse número ao lado de outros dois que você já conhece. A meta de inflação do país é de três por cento, da aula um ponto três. A inflação dos últimos doze meses foi de quatro vírgula oitenta e dois. A implícita, seis vírgula vinte e quatro, está acima das duas. Ou seja: para o IPCA mais ganhar, a inflação teria de subir bastante em relação ao que vimos no último ano. Isso não diz qual vai ganhar. Diz qual é a aposta que cada escolha está fazendo.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois caminhos. "Prefixado: sabe hoje o valor em reais · abre mão da proteção contra inflação alta". "IPCA+: protege o poder de compra · abre mão de saber hoje o valor em reais e de ganhar se a inflação for baixa". Rodapé: "nos dois, o preço oscila antes do vencimento (aula 3.6)".

**NARRAÇÃO:**
Cada escolha abre mão de algo. Com o Prefixado, você sabe hoje quantos reais vai ter, mas, se a inflação disparar, esses reais compram menos do que você esperava. Com o IPCA mais, você protege o poder de compra, mas não sabe hoje o valor em reais, e, se a inflação vier baixa, o Prefixado teria rendido mais. Nenhum dos dois é melhor sempre. A pergunta é qual risco você prefere carregar.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de escolher entre Prefixado e IPCA+, escreva a sua inflação esperada e compare com a implícita. Se você não tem opinião, isso também é uma resposta".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de escolher, escreva num papel qual inflação você espera até o vencimento, e ponha ao lado da implícita. Se você não tem nenhuma opinião sobre a inflação, isso também é uma resposta: o IPCA mais é o que não exige opinião.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta da inflação implícita", "A2 · ler a aposta", "A3 · só com o mesmo vencimento", "A4 · a curva de juros", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a inflação implícita é a que empata um Prefixado e um IPCA mais de mesmo vencimento, e escolher entre eles é escolher se aposta ou não contra ela. Agora, cinco partes. A conta, nos dois sentidos. Como ler a aposta, com cenários. Por que só vale com o mesmo vencimento. A curva de juros. E as crenças erradas.

#### A1 — A conta da inflação implícita

**TELA:** três fórmulas, uma embaixo da outra, com as setas mostrando que são a mesma relação: "nominal = (1 + real) × (1 + inflação) − 1 (aula 1.4)"; "inflação implícita = (1 + prefixado) ÷ (1 + real) − 1"; "prefixado que empata = (1 + real) × (1 + inflação esperada) − 1". Exemplo: "IPCA + 7,14% com inflação de 6,24% → 1,0714 × 1,0624 − 1 = 13,83%: igual ao Prefixado". Um quadro ao lado: "subtrair (13,83 − 7,14 = 6,69%) exagera, como na aula 1.4".

**NARRAÇÃO:**
As três contas são a mesma relação, olhada de lados diferentes.
Da aula um ponto quatro: a taxa nominal é um mais a real, vezes um mais a inflação, menos um.
Se você conhece a nominal do Prefixado e a real do IPCA mais, isola a inflação: um mais a prefixada, dividido por um mais a real, menos um. É a inflação implícita.
E dá para conferir no sentido contrário. Pegue o IPCA mais sete vírgula catorze e ponha a inflação de seis vírgula vinte e quatro: um vírgula zero sete um quatro vezes um vírgula zero seis dois quatro, menos um. Dá treze vírgula oitenta e três. Exatamente o Prefixado. É isso que quer dizer empatar.
Essa terceira conta serve para outra pergunta útil: se eu espero uma certa inflação, que taxa um Prefixado precisa pagar para valer a pena? Com a real de sete vírgula catorze e uma inflação esperada de quatro vírgula oitenta e dois, o Prefixado precisaria pagar pelo menos doze vírgula trinta. Ele paga treze vírgula oitenta e três. Na sua expectativa, ele ganha.
E o atalho de subtrair, treze vírgula oitenta e três menos sete vírgula catorze, daria seis vírgula sessenta e nove. Exagera, pelo mesmo motivo da aula de taxa real. Use a divisão.

#### A2 — Ler a aposta

**TELA:** uma tabela de cenários para 2029, [conta nossa], rendimento por ano antes do IR: "inflação 3% (meta): IPCA+ 10,35% × Prefixado 13,83%"; "4,82% (últimos 12 meses): 12,30% × 13,83%"; "6,24% (implícita): 13,83% × 13,83%"; "7%: 14,64% × 13,83%". Depois, um cartão "[análise]": "implícita = inflação esperada pelo mercado + um prêmio pela incerteza". Rodapé: "expectativa do mercado: Relatório Focus (aula 1.4 A3)".

**NARRAÇÃO:**
Agora, transforme a implícita em cenários. Para cada inflação possível, calcule quanto o IPCA mais 2029 renderia por ano, com a conta do caminho de volta, e compare com os treze vírgula oitenta e três travados do Prefixado.
Com a inflação na meta, três por cento, o IPCA mais renderia dez vírgula trinta e cinco. Com a inflação dos últimos doze meses, quatro vírgula oitenta e dois, doze vírgula trinta. Nos seis vírgula vinte e quatro da implícita, empata. Com sete por cento, catorze vírgula sessenta e quatro: aí o IPCA mais passa na frente.
De onde vem a implícita? Ela não é a previsão de ninguém em particular. É o preço que o mercado fecha, comprando e vendendo os dois títulos. Em geral, ela junta duas coisas: a inflação que o mercado espera, e um prêmio que quem vende proteção contra a inflação cobra pela incerteza. Isso é análise nossa, e tem uma consequência prática: a implícita costuma ficar um pouco acima da inflação esperada. Então, se o Prefixado "ganha" quando a inflação fica na expectativa, parte desse ganho é só o pagamento por você ter carregado o risco de inflação.
Para comparar com o que os economistas esperam, você já conhece a fonte: o Relatório Focus, do Banco Central, da aula um ponto quatro.
Um detalhe sobre imposto. Os dois títulos pagam imposto de renda pela mesma tabela, sobre o ganho em reais, inclusive a parte que só repôs a inflação, como você viu na aula um ponto quatro. Por isso, na mesma data e com o mesmo prazo, a comparação antes do imposto já aponta o vencedor certo: o ponto de empate quase não muda depois do IR. Análise nossa, com a conta feita para 2029.

#### A3 — Só com o mesmo vencimento

**TELA:** um par riscado: "Prefixado 2031 (14,19%) × IPCA+ 2035 (IPCA + 7,49%) → 1,1419 ÷ 1,0749 − 1 = 6,23%". Um carimbo "o número parece certo, mas mistura prazos". Ao lado, o par certo: "Prefixado 2029 × IPCA+ 2029 → 6,24%". Rodapé: "vencimentos iguais ou bem próximos".

**NARRAÇÃO:**
A inflação implícita só faz sentido entre títulos de **mesmo vencimento**, ou bem próximos. Por quê? Porque a conta diz qual inflação média, de hoje até aquela data, empata os dois. Se um vence em 2031 e o outro em 2035, não existe uma data em comum.
Um exemplo do mesmo dia. O Prefixado 2031 pagava catorze vírgula dezenove; o IPCA mais 2035, sete vírgula quarenta e nove. Faça a conta: um vírgula um quatro um nove dividido por um vírgula zero sete quatro nove, menos um. Dá seis vírgula vinte e três. Parece razoável, quase igual ao de 2029. Mas não quer dizer nada: é a taxa de quatro anos contra a de oito. É o perigo dessa conta: ela sempre devolve um número com cara de certo.
A regra é a mesma que vai voltar no fim do módulo: compare prazo com prazo.

#### A4 — A curva de juros

**TELA:** um gráfico com o prazo no eixo de baixo e a taxa no eixo do lado, com três pontos do Prefixado em 14/12/2026: "2027: 13,54%", "2029: 13,83%", "2032: 14,32%", ligados por uma linha que sobe. Rótulo: "curva de juros (estrutura a termo)". Embaixo, três miniaturas, marcadas "[análise]": "positiva: longa > curta", "plana", "invertida: longa < curta". Um cartão: "CDI hoje 13,65% × Prefixado 2027 13,54%".

**NARRAÇÃO:**
Agora olhe só para os Prefixados, em vencimentos diferentes, no mesmo dia. Em catorze de dezembro de 2026: treze vírgula cinquenta e quatro para 2027, treze vírgula oitenta e três para 2029, catorze vírgula trinta e dois para 2032.
Essa sequência, uma taxa para cada prazo, se chama **curva de juros**, ou estrutura a termo. Num gráfico, o prazo vai embaixo e a taxa no lado. Naquele dia, a linha subia.
Quando a taxa longa é maior que a curta, o mercado está cobrando mais para emprestar por mais tempo: há mais inflação e mais incerteza, inclusive sobre as contas do governo, no caminho. É a forma mais comum, chamada de curva positiva. A curva também pode ficar plana, ou invertida, com a taxa longa abaixo da curta, quando o mercado espera juros caindo à frente. Essas leituras são análise nossa; o ponto é saber que a forma muda e diz alguma coisa.
A curva também responde a uma pergunta da aula dois ponto três: como comparar um prefixado com um pós-fixado? O CDI de hoje era de treze vírgula sessenta e cinco. O Prefixado de 2027, com cerca de um ano, pagava treze vírgula cinquenta e quatro. Um pouco menos. Leitura nossa: o mercado esperava que o CDI médio do próximo ano ficasse um pouco abaixo do de hoje. Se você acha que ele vai cair mais do que isso, o prefixado curto rende mais; se acha que vai ficar ou subir, o pós ganha.
E a consequência prática para a régua: ao julgar um investimento, compare com o título de prazo parecido com o seu. Uma meta para 2027 se mede contra a taxa de 2027, não contra a de 2032.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗: "o Prefixado paga mais, porque 13,83 é maior que 7,14", "o IPCA+ é sempre melhor, porque protege", "a inflação implícita é a previsão do mercado", "o título mais longo paga mais, então é melhor". Ao lado de cada uma, a resposta curta.

**NARRAÇÃO:**
Quatro crenças erradas.
"O Prefixado paga mais, porque treze vírgula oitenta e três é maior que sete vírgula catorze." É comparar uma taxa nominal com uma real. O IPCA mais ainda soma a inflação. A comparação certa passa pela implícita.
"O IPCA mais é sempre melhor, porque protege." Protege, e cobra por isso: se a inflação vier abaixo da implícita, o Prefixado rende mais. Proteção não é retorno maior.
"A inflação implícita é a previsão do mercado." É um preço, que junta expectativa e um prêmio pela incerteza. Para a expectativa, olhe o Focus.
"O título mais longo paga mais, então é melhor." Paga mais porque prende o seu dinheiro por mais tempo e oscila mais no caminho, como você viu na aula dois ponto quatro. A taxa maior é pagamento por isso, não presente.

### 7. Com a IA (≈ 1 min 15 s)

**TELA:** a tela de um assistente de IA qualquer, com o pedido digitado e a resposta ao lado; à direita, uma lista "confira" que vai sendo marcada.

**NARRAÇÃO:**
Agora, a mesma aula com um assistente de IA. Ele faz a conta rápido; o seu trabalho é conferir.

#### IA1 — o básico com a IA

**TELA:** pedido: "O Tesouro Prefixado 2029 paga 13,83% ao ano e o Tesouro IPCA+ 2029 paga IPCA + 7,14%. Qual a inflação implícita? Mostre a conta e diga em que cenário cada um rende mais". Lista "confira": "usou divisão, não subtração? (6,24%, não 6,69%)", "os dois títulos vencem no mesmo ano?", "disse que o IPCA+ não aposta na inflação?".

**NARRAÇÃO:**
Peça a conta com os números do dia e peça para mostrar o passo a passo. Na resposta, confira três coisas. A IA dividiu, ou subtraiu? Seis vírgula vinte e quatro é a divisão; seis vírgula sessenta e nove é o atalho errado. Os dois títulos têm o mesmo vencimento? E ela disse em que cenário cada um ganha, com a inflação acima ou abaixo da implícita? Se a resposta disser só "o Prefixado paga mais", ela comparou taxa nominal com taxa real.

#### IA2 — aprofundando com a IA

**TELA:** pedido: "Monte uma tabela com quanto o IPCA+ 2029 renderia por ano com inflação de 3%, 4,82%, 6,24% e 7%, e compare com o Prefixado 2029 a 13,83%. Depois, com as taxas do Prefixado de 2027, 2029 e 2032 de hoje, descreva a curva". Três itens que ganham ✗: "usou taxas velhas da memória, sem data", "calculou a implícita com vencimentos diferentes", "chamou a implícita de previsão do mercado".

**NARRAÇÃO:**
No nível do aprofundando, peça os cenários e a curva. A IA monta a tabela em segundos. Três erros típicos para pegar.
Primeiro: ela usa taxas da memória, de outra data, sem avisar. Dê os números do dia, ou exija a fonte e a data.
Segundo: se você pedir a implícita "do Prefixado contra o IPCA mais", ela pode juntar vencimentos diferentes e devolver um número com cara de certo, como o seis vírgula vinte e três do par 2031 contra 2035.
Terceiro: ela costuma chamar a implícita de "a previsão de inflação do mercado". Corrija: é um preço, com um prêmio dentro. A previsão está no Focus.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a inflação implícita é a que empata um Prefixado e um IPCA mais de mesmo vencimento. Abaixo dela, o Prefixado ganha; acima, o IPCA mais. Escolher o Prefixado é apostar contra ela; o IPCA mais não aposta. E cada prazo tem a sua taxa: compare sempre com o prazo parecido com o seu.
Na próxima aula, o outro lado de travar uma taxa: o preço do título muda todo dia, e o Tesouro também cai.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um Prefixado de 4 anos paga 12,5% e o IPCA+ do mesmo vencimento paga IPCA + 6,5%. Você acha que a inflação vai ficar em 4% ao ano. Qual rende mais na sua aposta, e qual é o risco dela? *(→ §2, A1, A2)* (do caderno, T2)
2. Um colega calcula a inflação implícita entre um Prefixado 2028 e um IPCA+ 2040 e diz: "deu 5,9%, então o mercado espera 5,9% de inflação". Aponte os dois erros. *(→ A3, A2)*
3. Você tem uma meta com data em 2027. A curva prefixada do dia paga 12,1% em 2027 e 13,0% em 2033. Contra qual taxa você mede um investimento para essa meta, e por quê? *(→ A4)*

<details><summary>Respostas</summary>

1. Implícita: 1,125 ÷ 1,065 − 1 = **5,63%**. Com 4% de inflação, o **Prefixado** rende mais (o IPCA+ daria 1,065 × 1,04 − 1 = 10,76%). O risco: a inflação passar de 5,63% ao ano; aí o IPCA+ teria sido melhor, e ele não depende da aposta. (§2, A1, A2)
2. Os vencimentos são diferentes (2028 × 2040): a conta não tem uma data em comum e não quer dizer nada (A3). E a implícita não é a previsão do mercado: é um preço que junta expectativa e prêmio pela incerteza; a previsão está no Focus (A2).
3. Contra a de **2027** (12,1%): cada prazo tem a sua taxa; a de 2033 é maior porque paga por mais tempo preso e mais oscilação, e não é a alternativa real de quem precisa do dinheiro em 2027. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

Use só os números desta aula (Tesouro Transparente, 14/12/2026). A aula 3.8 ensina a achar as taxas do dia por conta própria.

1. Refaça a inflação implícita de 2029 (Prefixado 13,83% × IPCA+ 7,14%) pela divisão e pela subtração, e anote a diferença (A1).
2. Escolha três inflações possíveis até 2029 (uma abaixo da meta, uma igual à dos últimos 12 meses, uma acima da implícita) e calcule, para cada uma, quanto o IPCA+ 2029 renderia por ano. Monte a tabela contra os 13,83% do Prefixado (A2).
3. Desenhe a curva prefixada com os três pontos (2027, 2029, 2032) e escreva em uma linha que forma ela tem (A4).
4. Em duas linhas: para uma meta com data em 2029, que aposta você estaria fazendo ao escolher o Prefixado, e o que estaria pagando ao escolher o IPCA+? (§2, §4)

## Frase-resumo

> **A inflação implícita é a que empata um Prefixado e um IPCA+ de mesmo vencimento: abaixo dela o Prefixado ganha, acima o IPCA+ ganha. O Prefixado aposta contra ela; o IPCA+ não aposta. Cada prazo tem a sua taxa: compare com o prazo parecido com o seu.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Inflação implícita | a inflação média por ano que faz um Prefixado e um IPCA+ de mesmo vencimento renderem o mesmo |
| Ponto de empate | o valor de uma variável (aqui, a inflação) em que duas escolhas dão o mesmo resultado |
| Prêmio pela incerteza da inflação | o que o mercado cobra a mais por carregar o risco de a inflação surpreender; fica dentro da implícita [análise] |
| Curva de juros (estrutura a termo) | a sequência de taxas de um mesmo tipo de título para cada prazo, num mesmo dia |
| Curva positiva · plana · invertida | taxa longa maior que a curta · parecida · menor que a curta |
| Vencimento | a data em que o título paga o valor final; só se comparam taxas de vencimentos iguais ou próximos |
