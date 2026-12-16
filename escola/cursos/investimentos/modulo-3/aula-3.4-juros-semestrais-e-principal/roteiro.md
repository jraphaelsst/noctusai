# Aula 3.4 — Juros semestrais × Principal

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Renda fixa e Tesouro: a régua |
| Duração-alvo | ~10,6 min de narração (≈ 1.851 palavras a ~175 palavras/min; sem teto: o básico, depois "Aprofundando" e "Com a IA" narrados) |
| Objetivo | Ao final, o aluno diferencia o título que paga tudo no vencimento (Principal) do que paga cupons a cada seis meses (NTN-B e NTN-F); calcula o cupom semestral a partir do cupom anual; explica que o cupom não é a rentabilidade (a taxa da compra é) e por que o título é comprado com deságio quando a taxa supera o cupom; lista o que se abre mão no semestral (IR a cada cupom, custódia descontada do cupom, risco de reinvestimento) e calcula o efeito de cada um num exemplo; decide entre Principal e semestral pelo objetivo (acumular × receber renda); e reconhece o Renda+ e o Educa+ como títulos da família do IPCA+ que pagam em parcelas mensais. |
| Pré-requisito | Aula 3.3 (nomes técnicos e PU → aula 3.3 A1, A2, A3); usa a tabela do IR e o IR no cupom da aula 3.2 (→ aula 3.2 A1, A4), a custódia (→ aula 3.2 A3), juros compostos (→ aula 1.1 A1) e o "juros sobem, preço cai" (→ aula 2.4 §2, A2) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §3.2 (Principal × juros semestrais; cupom de 6% ao ano, ~2,96% por semestre, sobre o valor corrigido; NTN-B 2035 a IPCA + 7,46% em 14/12/2026; crença "o cupom de 6% é o que eu ganho"; deságio; IR adiantado; risco de reinvestimento; renda no caminho e título que balança menos; para quem é [análise]), §3.5 (Renda+ e Educa+, só para reconhecer), §3.1 (NTN-F com cupom de 10%), §2.1 (IR a cada cupom, alíquota pelo tempo desde a compra; primeiro cupom antes de 180 dias paga 22,5%: Bora Investir/B3, 01/07/2025, https://borainvestir.b3.com.br/noticias/o-que-sao-e-como-funcionam-os-titulos-do-td-com-pagamento-de-juros-semestrais/); banco do caderno P9 e P10, adaptados. · Tesouro Transparente, `PrecoTaxaTesouroDireto.csv` (14/12/2026: IPCA+ 2035 a 7,49%; IPCA+ com Juros Semestrais 2035 a 7,46%), baixado para o caderno em 15/12/2026 · Tesouro Nacional, *Dívida Pública: a experiência brasileira*, parte 3, cap. 2 (NTN-F 10% a.a. e NTN-B 6% a.a. pagos semestralmente; NTN-B: juros fixos em percentual sobre o valor nominal atualizado; cupom calculado de forma exponencial; datas de cupom contadas para trás de seis em seis meses a partir do vencimento): https://cdn.tesouro.gov.br/sistemas-internos/apex/producao/sistemas/thot/arquivos/publicacoes/28684_893377/anexos/4710_989001/18-Parte%203_2.pdf (lido 2026-12-15) · B3, Tarifas de Tesouro Direto (custódia abatida de cada cupom; Educa+ e Renda+: 0% para quem leva ao vencimento, isenção até 4 e 6 salários mínimos nos resgates e rendas, 0,10% sobre o excedente): https://b3.com.br/pt_br/produtos-e-servicos/tarifas/tarifas-de-tesouro-direto/ (lido 2026-12-15) · B3, Ofício Circular 138/2023-PRE, 01/08/2023 (Educa+: 16 datas de conversão de 2026 a 2041; 60 rendas mensais a partir de 15 de janeiro do ano escolhido; preço de mercado; carência de 60 dias; mesma tributação): https://www.b3.com.br/data/files/D9/F1/4F/DD/8F1B98109EBF7498DC0D8AA8/OC%20138-2023%20PRE%20Tesouro%20Direto%20-%20Novo%20T%C3%ADtulo%20P%C3%BAblico%20Educa%C3%A7%C3%A3o%20(PT).pdf (lido 2026-12-15) · B3, notícia "td-renda" (Renda+: negociação desde 30/01/2023; 240 prestações mensais, 20 anos, corrigidas mensalmente pela inflação; vencimentos de 15/01/2030 a 15/01/2065): https://www.b3.com.br/pt_br/noticias/td-renda.htm (lido 2026-12-15) · contas de cupom, deságio, IR adiantado e reinvestimento: [conta nossa, simplificada] |
| Caso real | Os dois IPCA+ 2035 na vitrine de 14/12/2026 (planilha oficial): o Principal a IPCA + 7,49% e o com Juros Semestrais a IPCA + 7,46%, mesmo devedor e mesmo vencimento, com cupom de 6% ao ano no semestral. Caso de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, reescrita do caderno C-M3 §3.2 e §3.5 (Renda+ e Educa+ no Aprofundando, como manda a GRADE), mais o detalhe do IR no cupom do §2.1. Formato novo do dono (2026-12-15): §5 Da prática, §6 Aprofundando, §7 Com a IA em IA1/IA2. "Balança menos" é só citado: a duration e o caso Principal × semestral no choque de 26/10/2026 ficam na 3.7. Usar cupons como renda de uma carteira é composição de carteira: só menção (módulo 17). Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a tela de um título: "Tesouro IPCA+ com Juros Semestrais 2035 · taxa: IPCA + 7,46% · cupom: 6% ao ano". Duas bolhas: "ganho 7,46%?" e "ganho 6%?".

**NARRAÇÃO:**
Um título do governo diz duas coisas na mesma tela: taxa de sete vírgula quarenta e seis por cento acima da inflação, e cupom de seis por cento ao ano. Afinal, quanto você ganha? Esta aula responde, e mostra quando vale receber juros no caminho e quando vale receber tudo no fim.

### 2. O conceito: receber no caminho ou só no fim (≈ 1 min 40 s)

**TELA:** duas linhas do tempo até 2035. Em cima, "Principal (Tesouro IPCA+ = NTN-B Principal; Tesouro Prefixado = LTN)": nada no meio, um bloco grande no fim. Embaixo, "Com Juros Semestrais (NTN-B; NTN-F)": pequenos blocos a cada 6 meses, "cupom", e o bloco do principal no fim. Legenda: "NTN-B: cupom de 6% ao ano sobre o valor corrigido pelo IPCA · NTN-F: 10% ao ano".

**NARRAÇÃO:**
Você viu na aula anterior que o Prefixado e o IPCA mais existem em duas versões.
Na versão **Principal**, você recebe tudo de uma vez, no vencimento. Nada é pago no meio do caminho, e o imposto de renda só é cobrado no fim. O Tesouro IPCA mais, a NTN-B Principal, e o Tesouro Prefixado, a LTN, são assim.
Na versão **com juros semestrais**, a cada seis meses cai um pagamento de juros na sua conta, chamado **cupom**. No IPCA mais com juros semestrais, a NTN-B, o cupom é de seis por cento ao ano sobre o valor do título corrigido pela inflação. No Prefixado com juros semestrais, a NTN-F, é de dez por cento ao ano. No vencimento, você recebe o principal, mais o último cupom.
A diferença não é de devedor nem de risco de calote: é o mesmo Tesouro Nacional. É de **quando** o dinheiro volta para você. E isso muda três coisas: quando você paga imposto, o que você faz com o dinheiro que volta antes, e quanto o preço balança.

### 3. Exemplo real: os dois IPCA+ 2035 (≈ 1 min 15 s)

**TELA:** a planilha oficial, 14/12/2026: "Tesouro IPCA+ 2035 (Principal) · IPCA + 7,49%" e "Tesouro IPCA+ com Juros Semestrais 2035 · IPCA + 7,46% · cupom 6% ao ano (~2,96% por semestre)". Uma etiqueta sobre a segunda linha: "o que você ganha: a taxa da compra, 7,46% + IPCA (se reaplicar os cupons à mesma taxa)". Carimbo: "caso de estudo, não recomendação".

**NARRAÇÃO:**
Em catorze de dezembro de 2026, a vitrine tinha os dois IPCA mais com vencimento em 2035. O Principal pagava a inflação mais sete vírgula quarenta e nove por cento ao ano. O de juros semestrais, a inflação mais sete vírgula quarenta e seis. Quase a mesma taxa, mesmo devedor, mesmo ano de vencimento.
No de juros semestrais, uma parte do dinheiro volta a cada seis meses: um cupom de seis por cento ao ano, perto de dois vírgula noventa e seis por cento por semestre, sobre o valor corrigido do título.
E a pergunta da abertura? O que você ganha é a **taxa da compra**: inflação mais sete vírgula quarenta e seis. O cupom de seis por cento é só o **ritmo** em que parte do dinheiro volta para você no caminho. O resto da conta aparece no preço que você pagou, como você vai ver no aprofundando.

### 4. O que você abre mão (≈ 35 s)

**TELA:** uma balança. De um lado, o semestral: "renda no caminho · título que balança menos (aula 3.7)". Do outro: "IR adiantado a cada cupom · custódia descontada do cupom · risco de reinvestimento".

**NARRAÇÃO:**
Receber no caminho tem um preço. Você paga imposto de renda a cada cupom, em vez de uma vez só no fim. A taxa de custódia também é descontada de cada cupom. E você precisa decidir o que fazer com cada cupom: se os juros tiverem caído, você reaplica a uma taxa menor.
Em troca, você tem renda no caminho e um título que balança menos de preço, porque parte do dinheiro já voltou. A aula três ponto sete mede esse balanço.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "acumular → Principal; viver da renda → semestral. Escolher o semestral 'porque paga antes' sem precisar da renda é pagar imposto mais cedo à toa".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: quem está acumulando costuma preferir o Principal, que não adianta imposto nem obriga a reaplicar. O semestral faz sentido para quem vai **usar** a renda. Escolher o semestral só porque "paga antes", sem precisar do dinheiro, é adiantar imposto à toa.

### 6. Aprofundando (≈ 6 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · como o cupom é calculado", "A2 · o cupom não é o seu ganho", "A3 · o que você abre mão: IR, custódia e reinvestimento", "A4 · Renda+ e Educa+", "A5 · para quem é, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o Principal paga tudo no fim; o semestral paga cupons no caminho, e o ganho é a taxa da compra, não o cupom. Agora, cinco partes. A conta do cupom. Por que o cupom não é o seu ganho. O custo do semestral, em números. Os títulos que pagam em parcelas mensais, o Renda mais e o Educa mais. E para quem é cada versão, com as crenças erradas.

#### A1 — Como o cupom é calculado

**TELA:** a fórmula: "cupom semestral = (1 + cupom anual)^(1/2) − 1". "NTN-B: 1,06^0,5 − 1 = 2,9563% por semestre". "NTN-F: 1,10^0,5 − 1 = 4,8809% por semestre". Exemplo marcado "[exemplo]": "NTN-B com valor corrigido de R$ 4.000 → cupom = 4.000 × 2,9563% = R$ 118,25". "NTN-F: valor de face R$ 1.000 → R$ 48,81 por semestre". Rodapé: "datas: de seis em seis meses, contadas para trás a partir do vencimento (Tesouro Nacional)".

**NARRAÇÃO:**
O cupom anual é dividido em dois semestres por juros compostos, não pela metade. Seis por cento ao ano viram um vírgula zero seis elevado a meio, menos um: dois vírgula nove cinco seis três por cento por semestre. É a conta de taxas equivalentes do módulo um. No Prefixado com juros semestrais, os dez por cento ao ano viram quatro vírgula oito oito por cento por semestre.
Sobre que valor? Na NTN-F, sobre os mil reais do título: quarenta e oito reais e oitenta e um centavos a cada seis meses, por título inteiro. Na NTN-B, sobre o valor do título **corrigido pela inflação** desde a data-base, o valor nominal atualizado da aula anterior. Se esse valor estiver em quatro mil reais, o cupom do semestre é de cento e dezoito reais e vinte e cinco centavos. Como o valor corrigido sobe com o IPCA, o cupom em reais também sobe com o tempo.
E as datas? O Tesouro conta de seis em seis meses para trás, a partir do vencimento. Um título que vence num certo dia de maio paga cupons em maio e em novembro de cada ano.

#### A2 — O cupom não é o seu ganho

**TELA:** um exemplo simplificado, marcado "[conta nossa, simplificada: um ano, cupom anual]": "título que paga, daqui a 1 ano, R$ 1.000 + cupom de 6% = R$ 1.060". "Se o mercado exige 7,46%: preço hoje = 1.060 ÷ 1,0746 = R$ 986,41". "Você paga R$ 986,41 e recebe R$ 1.060 → 7,46%". Rótulos: "deságio: pagar menos que o valor corrigido (taxa > cupom)" e "ágio: pagar mais (taxa < cupom)".

**NARRAÇÃO:**
Se o título paga seis por cento de cupom, como você pode ganhar sete vírgula quarenta e seis? Pelo preço.
Uma versão simplificada, de um ano só, para ver a lógica. Um título paga, daqui a um ano, mil reais mais um cupom de seis por cento: mil e sessenta. Se o mercado exige sete vírgula quarenta e seis por cento, ninguém paga mil reais por ele. Paga mil e sessenta dividido por um vírgula zero sete quatro seis: novecentos e oitenta e seis e quarenta e um. É a conta do PU da aula anterior. Quem paga isso e recebe mil e sessenta ganha exatamente sete vírgula quarenta e seis.
Pagar menos que o valor corrigido se chama **deságio**. Acontece quando a taxa da compra é maior que o cupom. O contrário, pagar mais, é **ágio**, e acontece quando a taxa é menor que o cupom. Nos dois casos, o seu ganho é a taxa da compra; o cupom é só a parte que volta antes.
Um detalhe honesto: a taxa da compra só se realiza por inteiro se cada cupom for reaplicado à mesma taxa. É o assunto da próxima parte.

#### A3 — O que você abre mão: IR, custódia e reinvestimento

**TELA:** três quadros. "IR a cada cupom: alíquota pelo tempo desde a compra (aula 3.2); cupom antes de 180 dias → 22,5% (ex.: R$ 118,25 → IR de R$ 26,61)". "Custódia: o valor acumulado até o cupom é abatido dele (B3)". "Reinvestimento [conta nossa, simplificada: cupom anual de 6%, sem IR]: R$ 1.000 por 10 anos, comprados a 6%; cupons reaplicados a 6% → final R$ 1.790,85 (6% ao ano); reaplicados a 4% → R$ 1.720,37 (5,57% ao ano)". Um quarto quadro: "IR no fim × IR no caminho [conta nossa, simplificada]: 12% ao ano por 10 anos, IR de 15%: tudo no fim → 10,81% líquido ao ano; IR a cada ano → 10,20%".

**NARRAÇÃO:**
Três custos, em números.
Primeiro, o **imposto adiantado**. Você viu na aula de rendimento líquido que o imposto de renda é retido a cada cupom, com a alíquota do tempo desde a compra. Se o primeiro cupom cair antes de cento e oitenta dias, paga vinte e dois e meio por cento. Naquele cupom de cento e dezoito reais, vinte e seis reais e sessenta e um centavos ficam com o imposto.
E pagar mais cedo custa, mesmo com a mesma alíquota. Uma conta simplificada: doze por cento ao ano por dez anos, com quinze por cento de imposto. Pagando o imposto só no fim, sobra o equivalente a dez vírgula oitenta e um por cento ao ano. Pagando todo ano, dez vírgula vinte. O dinheiro do imposto que fica com você rende juro sobre juro até o fim.
Segundo, a **custódia**: a taxa da B3 acumulada até cada cupom é abatida dele.
Terceiro, o **risco de reinvestimento**. Outra conta simplificada, sem imposto: mil reais por dez anos, num título comprado a seis por cento com cupom de seis. Se você reaplicar cada cupom a seis, termina com mil setecentos e noventa e um reais: os seis por cento prometidos. Se os juros caírem e você só conseguir reaplicar a quatro, termina com mil setecentos e vinte: cinco vírgula cinquenta e sete por cento ao ano. A taxa da compra só se cumpre inteira se os cupons forem reaplicados a ela.

#### A4 — Renda+ e Educa+

**TELA:** dois cartões, "família do IPCA+, pagam em parcelas mensais". "Tesouro Renda+ (aposentadoria): desde 30/01/2023; depois da data de conversão, 240 parcelas mensais (20 anos), corrigidas pela inflação; vencimentos de 2030 a 2065". "Tesouro Educa+ (estudo): desde 01/08/2023; a partir de 15 de janeiro do ano escolhido (2026 a 2041), 60 parcelas mensais (5 anos); carência de 60 dias; preço de mercado; mesma tributação". Rodapé: "custódia (B3): 0% para quem leva até o vencimento; nos resgates e rendas, isenção até 4 (Educa+) e 6 (Renda+) salários mínimos, 0,10% sobre o excedente".

**NARRAÇÃO:**
O Tesouro tem mais dois títulos da família do IPCA mais, feitos para um objetivo: o **Renda mais** e o **Educa mais**. Só para reconhecer.
Os dois funcionam em duas fases. Na primeira, você acumula: compra quando quiser, e o título rende inflação mais uma taxa. Na segunda, a partir de uma data que você escolhe, a data de conversão, o título devolve o dinheiro em parcelas mensais.
O Renda mais é para a aposentadoria. Começou a ser negociado em trinta de janeiro de 2023 e devolve o dinheiro em duzentas e quarenta parcelas mensais, vinte anos, corrigidas pela inflação.
O Educa mais é para os estudos. Foi lançado em primeiro de agosto de 2023 e, a partir de quinze de janeiro do ano escolhido, paga sessenta parcelas mensais, cinco anos. Ele tem carência de sessenta dias, é vendido e resgatado a preço de mercado e paga o mesmo imposto dos outros títulos.
A taxa de custódia deles é diferente: zero para quem leva até o vencimento, com isenção nas parcelas e nos resgates até um limite em salários mínimos, segundo a B3.
Como são IPCA mais de prazo longo, seguem a mesma lógica: taxa real na compra, e preço que balança se você vender antes.

#### A5 — Para quem é, e as crenças erradas

**TELA:** um quadro de decisão: "quer acumular, sem usar o dinheiro no caminho → Principal (IR só no fim, sem reaplicar)"; "quer renda periódica para usar → semestral (renda no caminho; balança menos)". Uma nota: "montar renda com vários ativos numa carteira: módulo 17 (só menção)". Depois, três frases que ganham ✗: "o cupom de 6% é o que eu ganho", "o semestral é mais seguro", "o Principal não rende nada até o fim".

**NARRAÇÃO:**
Para quem é cada um? Raciocínio nosso: quem quer **acumular**, sem usar o dinheiro no caminho, costuma ficar melhor no Principal, que não adianta imposto nem obriga a reaplicar. Quem quer **renda periódica para usar** tem no semestral um título que paga a cada seis meses. Como combinar renda de vários investimentos é assunto de carteira, que o curso só ensina no último módulo.
Agora, as crenças erradas.
"O cupom de seis por cento é o que eu ganho." Não: o ganho é a taxa da compra. O cupom é o ritmo de devolução; a diferença está no preço pago, com deságio.
"O semestral é mais seguro." O devedor é o mesmo Tesouro. Ele balança menos de preço, mas não tem menos risco de calote.
"O Principal não rende nada até o fim." Rende todo dia: o valor dele cresce, você só não recebe nada antes do vencimento. Se vender antes, recebe o preço do dia.

### 7. Com a IA (≈ 1 min 10 s)

**TELA:** o rótulo "Com a IA" e dois cartões: "IA1 · o básico com a IA", "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, como usar um assistente de IA nesta aula, e o que conferir.

#### IA1 — o básico com a IA

**TELA:** um chat. Pedido: "Qual a diferença entre Tesouro IPCA+ e Tesouro IPCA+ com Juros Semestrais? Para quem é cada um?". Lista "confira": "disse que o ganho é a taxa da compra, não o cupom?", "citou IR a cada cupom?", "disse que o devedor é o mesmo?".

**NARRAÇÃO:**
Peça à IA a diferença entre o IPCA mais e o IPCA mais com juros semestrais. Confira três coisas. Se ela disse que o ganho é a taxa da compra, e não o cupom: muitas respostas tratam o cupom de seis por cento como rentabilidade. Se ela falou do imposto retido a cada cupom. E se ela não chamou o semestral de "mais seguro": o devedor é o mesmo.

#### IA2 — aprofundando com a IA

**TELA:** um chat. Pedido: "Calcule o cupom semestral de uma NTN-B com valor corrigido de R$ 4.300 e cupom de 6% ao ano. Depois, mostre quanto rende ao ano um título de 8 anos comprado a 6%, se os cupons forem reaplicados a 3,5%". Itens que ganham ✗: "dividiu 6% por 2 = 3%", "calculou o cupom sobre R$ 1.000 em vez do valor corrigido", "ignorou o reinvestimento e respondeu 6%".

**NARRAÇÃO:**
No aprofundando, peça as contas. O cupom semestral de uma NTN-B com valor corrigido de quatro mil e trezentos reais. A resposta certa usa dois vírgula nove cinco seis três por cento sobre quatro mil e trezentos: cento e vinte e sete reais e doze centavos. Erros típicos: dividir seis por dois e usar três por cento, ou calcular sobre mil reais, esquecendo a correção pela inflação.
Peça também o efeito do reinvestimento com uma taxa menor. Se a IA responder que o título rende seis por cento de qualquer jeito, ela ignorou o risco de reinvestimento. E confira se ela trata as datas e as parcelas do Renda mais e do Educa mais com fonte e data: são regras que podem mudar, e a IA costuma repetir versões antigas.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o Principal paga tudo no vencimento; o semestral paga cupons no caminho. Nos dois, o que você ganha é a taxa da compra; o cupom é só o ritmo em que o dinheiro volta. O semestral dá renda no caminho e balança menos, e cobra imposto adiantado e o risco de reaplicar a uma taxa menor.
Na próxima aula, a escolha entre Prefixado e IPCA mais: como ler a inflação que o mercado está apostando.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma NTN-F (Prefixado com Juros Semestrais) tem cupom de 10% ao ano. Quanto paga por semestre, por título inteiro? *(→ A1)*
2. Você comprou um IPCA+ com Juros Semestrais a IPCA + 7,2% e o cupom é de 6%. Um colega diz que você só ganha IPCA + 6%. Responda. *(→ §3, A2)*
3. Você quer juntar dinheiro por 20 anos, sem tirar nada no caminho. Principal ou semestral, com a mesma taxa? Por quê? *(→ §5, A3, A5)*

<details><summary>Respostas</summary>

1. 1,10^0,5 − 1 = 4,8809% × R$ 1.000 = **R$ 48,81**. (A1)
2. O ganho é a taxa da compra (IPCA + 7,2%, se reaplicar os cupons à mesma taxa); o cupom de 6% é o ritmo de devolução; você pagou menos que o valor corrigido (deságio), e a diferença aparece no preço. (§3, A2)
3. Principal: não adianta IR a cada cupom (o imposto adiado rende juro sobre juro) e não cria risco de reinvestimento. (§5, A3, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Na tela de compra do Tesouro Direto do seu banco ou corretora (aula 3.3 A5), anote, com a data, a taxa de um Tesouro IPCA+ e de um Tesouro IPCA+ com Juros Semestrais de vencimento igual ou próximo. Escreva em duas linhas o que cada número quer dizer (§3, A2).
2. Numa planilha, repita a conta de A3 com os seus números: R$ 1.000 por 10 anos comprados a 6% com cupom de 6% ao ano, cupons reaplicados a 6%, a 5% e a 3%. Calcule o valor final e a taxa anual de cada caso (A3; a conta de juros compostos é a da aula 1.1 A1).
3. Escreva uma frase: para o seu objetivo (sem valores), Principal ou semestral, e por quê (A5).

## Frase-resumo

> **No Principal o dinheiro volta todo no fim; no semestral, parte volta em cupons a cada seis meses. Nos dois, o ganho é a taxa da compra: o cupom é só o ritmo. O semestral dá renda no caminho e cobra imposto adiantado e risco de reinvestimento.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Principal | versão que paga tudo no vencimento (NTN-B Principal, LTN) |
| Juros semestrais | versão que paga cupons a cada seis meses (NTN-B, NTN-F) |
| Cupom | pagamento periódico de juros; 6% ao ano na NTN-B, 10% na NTN-F |
| Cupom semestral | (1 + cupom anual)^(1/2) − 1: 2,9563% na NTN-B |
| Deságio / ágio | pagar menos / mais que o valor corrigido do título; deságio quando a taxa supera o cupom |
| Risco de reinvestimento | reaplicar cupons ou o dinheiro do vencimento a uma taxa menor |
| IR adiantado | imposto retido a cada cupom, em vez de uma vez no fim |
| Tesouro Renda+ | IPCA+ para aposentadoria: 240 parcelas mensais depois da conversão |
| Tesouro Educa+ | IPCA+ para estudo: 60 parcelas mensais a partir de janeiro do ano escolhido |
| Data de conversão | início das parcelas mensais no Renda+ e no Educa+ |
