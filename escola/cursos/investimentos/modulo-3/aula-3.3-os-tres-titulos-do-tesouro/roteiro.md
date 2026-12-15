# Aula 3.3 — Os três títulos do Tesouro Direto

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Renda fixa e Tesouro: a régua |
| Duração-alvo | ~11,2 min de narração (≈ 1.962 palavras a ~175 palavras/min; sem teto: o básico, depois "Aprofundando" e "Com a IA" narrados) |
| Objetivo | Ao final, o aluno diferencia Tesouro Selic, Tesouro Prefixado e Tesouro IPCA+ pelo modo de render e pelo uso; dá o nome técnico de cada um (LFT, LTN, NTN-B Principal, e reconhece NTN-F e NTN-B com cupom); explica o que é o PU, calcula o PU aproximado de um Prefixado pela fórmula do valor presente e explica, por ela, por que taxa maior dá preço menor; explica por que o PU do Selic e do IPCA+ é bem maior que o do Prefixado sem que isso signifique "mais caro"; converte a taxa do IPCA+ em taxa nominal; e sabe que dá para comprar frações de 0,01 título, sem valor mínimo em reais. |
| Pré-requisito | Aulas 3.2 (rendimento líquido; custódia → aula 3.2 A3) e 1.4 (taxa real e o caminho de volta → aula 1.4 A1); usa o valor presente e o PU do Prefixado 2031 da aula 1.5 (→ aula 1.5 §3, A1), os 252 dias úteis da aula 1.2 (→ aula 1.2 A2), pós × pré × híbrido da aula 2.3 (→ aula 2.3 A3), o pós-fixado que quase não balança (→ aula 2.4 A3), a reserva no Tesouro Selic (→ aula 0.4 A2) e o FGC × Tesouro (→ aula 2.8 A1, A4) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §3 (tabela dos três títulos com taxas de 14/12/2026: Selic 2031 Selic + 0,11%, Prefixado 2031 14,19%, IPCA+ 2035 IPCA + 7,49%; para que serve cada um; custódia e quem garante) e §3.1 (nomes técnicos; PU; fração; fórmula do PU; R$ 584 × R$ 586,91 oficial; taxa no denominador; NTN-B e LFT pagam R$ 1.000 corrigidos; PU do Selic ~R$ 20 mil e do IPCA+ 2035 ~R$ 2,6 mil); banco do caderno P7, P8, P14, P18, pausa do §3 (PU) e Checagem 5, adaptados. · Tesouro Transparente, `PrecoTaxaTesouroDireto.csv` (data-base 14/12/2026; PU de compra: Selic 2031 R$ 20.417,59; Prefixado 2031 R$ 586,91; IPCA+ 2035 R$ 2.619,41), baixado para o caderno em 15/12/2026: https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/PrecoTaxaTesouroDireto.csv · Tesouro Nacional, *Dívida Pública: a experiência brasileira*, parte 3, cap. 2 (LTN paga R$ 1.000,00 "independentemente da data de emissão ou de resgate"; NTN-F cupom 10% a.a.; NTN-B cupom 6% a.a. sobre o valor nominal atualizado pelo IPCA desde a data-base; LFT R$ 1.000 corrigidos pela Selic; prazo em dias úteis/252): https://cdn.tesouro.gov.br/sistemas-internos/apex/producao/sistemas/thot/arquivos/publicacoes/28684_893377/anexos/4710_989001/18-Parte%203_2.pdf (lido 2026-12-15) · B3, Informações técnicas do Tesouro Direto ("garante a recompra dos títulos, diariamente"; resgate em dia útil 9h30–18h ao preço vigente): https://www.b3.com.br/pt_br/produtos-e-servicos/tesouro-direto/informacoes-tecnicas.htm (lido 2026-12-15; a página ainda diz "aplicações iniciais a partir de R$30", desatualizada) · B3, Ofício Circular 133/2024-PRE, 08/10/2024 (múltiplos de 0,01 título; fim do mínimo de R$ 30 a partir de 18/11/2024): https://b3.com.br/data/files/B4/B3/4B/C0/E3D629106EEC8429AC094EA8/OC%20133-2024%20PRE%20Novidades%20no%20Tesouro%20Direto%20alteracoes%20nos%20limites%20de%20investimento%20e%20Gift%20Card%20B3%20(PT).pdf (lido 2026-12-15) · B3, Tarifas de Tesouro Direto (custódia 0,2% a.a.; Selic isento até R$ 10 mil, acima só sobre o excedente): https://b3.com.br/pt_br/produtos-e-servicos/tarifas/tarifas-de-tesouro-direto/ (lido 2026-12-15) · contas de PU, frações e prazo implícito em dias úteis: [conta nossa] |
| Caso real | A vitrine do Tesouro Direto em 14/12/2026 (planilha oficial): Selic 2031 a Selic + 0,11% e PU de R$ 20.417,59; Prefixado 2031 a 14,19% e PU de R$ 586,91; IPCA+ 2035 a IPCA + 7,49% e PU de R$ 2.619,41. A conta do Prefixado reproduz o PU oficial. Caso de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, reescrita do caderno C-M3 §3 e §3.1 no formato de aula (GRADE v1, linha 3.3). Formato novo do dono (2026-12-15): §5 Da prática, §6 Aprofundando, §7 Com a IA em IA1/IA2. O que o caderno explicava "na hora" (Selic, IPCA, valor presente, taxa real, FGC) agora aponta para M1 e M2. Juros semestrais ficam na 3.4, inflação implícita na 3.5, marcação a mercado na 3.6, taxa de compra × resgate e ágio/deságio na 3.7, a planilha na 3.8. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a vitrine do Tesouro Direto com três linhas e só os preços visíveis: "R$ 586,91", "R$ 2.619,41", "R$ 20.417,59". Um ponto de interrogação: "qual é o mais caro?". Data no canto: "14/12/2026".

**NARRAÇÃO:**
Três títulos do governo, no mesmo dia. Um custa quinhentos e oitenta e sete reais. Outro, dois mil e seiscentos. O terceiro, vinte mil. Qual é o mais caro? Nenhum. Os três preços medem coisas diferentes, e, ao fim desta aula, você vai saber ler cada um, e para que serve cada título.

### 2. O conceito: três jeitos de emprestar ao governo (≈ 1 min 40 s)

**TELA:** três cartões lado a lado. "Tesouro Selic · rende a Selic de cada dia + um pequeno prêmio · pós-fixado". "Tesouro Prefixado · taxa fixa combinada na compra · paga R$ 1.000 no vencimento · prefixado". "Tesouro IPCA+ · inflação + taxa real fixa · híbrido". Embaixo, um rótulo comum: "devedor: Tesouro Nacional · programa Tesouro Direto".

**NARRAÇÃO:**
O **Tesouro Direto** é o programa do governo federal para vender títulos públicos à pessoa física. Comprar um título é emprestar dinheiro ao governo: você entrega o dinheiro hoje e ele devolve com juros numa data marcada, o **vencimento**.
São três famílias, e você já conhece as três formas de pagar juros da aula sobre o CDI.
O **Tesouro Selic** é o pós-fixado: rende a Selic de cada dia, mais um pequeno prêmio. Você não sabe quanto vai ter no fim, mas sabe que vai acompanhar os juros do país.
O **Tesouro Prefixado** é o prefixado: a taxa é combinada na compra, e no vencimento ele paga mil reais por título. Você sabe hoje, ao centavo, quanto vai receber.
O **Tesouro IPCA mais** é o híbrido: paga a inflação medida pelo IPCA mais uma taxa real fixa. Você não sabe quanto vai ter em reais, mas sabe quanto vai ganhar **acima da inflação**.
O preço que aparece na tela se chama **PU**, preço unitário: é o preço de **um** título inteiro naquele dia. E o PU de cada família é calculado de um jeito, por isso os números da abertura não se comparam entre si.

### 3. Exemplo real: a vitrine de 14 de dezembro de 2026 (≈ 1 min 20 s)

**TELA:** a tabela da planilha oficial do Tesouro Transparente, 14/12/2026, taxa e PU de compra: "Tesouro Selic 2031 · Selic + 0,11% · R$ 20.417,59 · para: reserva de emergência; quase não oscila"; "Tesouro Prefixado 2031 · 14,19% ao ano · R$ 586,91 · para: saber hoje quanto terá no vencimento"; "Tesouro IPCA+ 2035 · IPCA + 7,49% · R$ 2.619,41 · para: proteger o poder de compra no longo prazo; a régua do ganho real". Rodapé: "taxa de compra; quem vende antes recebe a taxa de resgate (aula 3.7)". Carimbo: "caso de estudo, não recomendação".

**NARRAÇÃO:**
Veja os três na planilha oficial do Tesouro, no dia catorze de dezembro de 2026, com a Selic em treze vírgula setenta e cinco.
O Tesouro Selic com vencimento em 2031 pagava a Selic mais zero vírgula onze ponto ao ano. Ele quase não oscila de preço, como você viu na eleição de 2026, e por isso é o título da reserva de emergência.
O Tesouro Prefixado 2031 pagava catorze vírgula dezenove por cento ao ano. Quem comprou nesse dia e levar até 2031 sabe exatamente quanto vai receber.
E o Tesouro IPCA mais 2035 pagava a inflação mais sete vírgula quarenta e nove por cento ao ano. Quem levar até o vencimento ganha a inflação do período e mais sete e meio por cento ao ano, aconteça o que acontecer com os preços. É esse título que o curso vai usar como **régua do ganho real**.
Essas taxas são as de **compra**: o que você recebe se comprar hoje e levar até o fim. Quem vende antes recebe outra taxa, um pouco diferente; a aula três ponto sete mostra a diferença.
E quem garante os três é o próprio Tesouro Nacional, não o FGC, como você viu na última aula do módulo dois.

### 4. O que você abre mão (≈ 30 s)

**TELA:** três balanças. "Selic: não oscila ↔ não trava taxa; se a Selic cair, o rendimento cai". "Prefixado: sabe o valor final ↔ perde se a inflação disparar; oscila se vender antes". "IPCA+: protege da inflação ↔ não sabe o valor em reais; oscila muito se vender antes".

**NARRAÇÃO:**
Cada título compra uma certeza e paga com outra coisa.
O Selic dá sossego de preço, mas não trava nada: se os juros caírem, seu rendimento cai junto.
O Prefixado trava o valor final, mas não protege da inflação: se os preços dispararem, os mil reais compram menos.
O IPCA mais protege o poder de compra, mas você não sabe o valor em reais, e os de prazo longo balançam muito se você vender antes do vencimento. Nenhum dos três tem tudo.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de olhar a taxa, pergunte: quando vou precisar deste dinheiro? A data escolhe a família; a taxa vem depois".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: quem usa bem o Tesouro escolhe primeiro a família pela data em que vai precisar do dinheiro, e só depois compara taxas. Escolher pela maior taxa da vitrine é o erro mais comum.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · os nomes técnicos", "A2 · o PU e a conta do Prefixado", "A3 · Selic e IPCA+: mil reais corrigidos", "A4 · para que serve cada um", "A5 · como comprar, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: três famílias, três formas de render, e o PU como preço de um título. Agora, cinco partes. Os nomes que o mercado usa. A conta do PU do Prefixado. Por que o PU do Selic e do IPCA mais é tão alto. Para que serve cada título, com a conta do IPCA mais em taxa nominal. E como comprar, com as crenças erradas.

#### A1 — Os nomes técnicos

**TELA:** uma tabela de cinco linhas. "Tesouro Selic → LFT · não paga juros no caminho". "Tesouro Prefixado → LTN · não paga". "Tesouro Prefixado com Juros Semestrais → NTN-F · paga 10% ao ano em cupons semestrais". "Tesouro IPCA+ → NTN-B Principal · não paga". "Tesouro IPCA+ com Juros Semestrais → NTN-B · paga 6% ao ano sobre o valor corrigido pelo IPCA, em cupons semestrais". Fonte no rodapé: "Tesouro Nacional; B3".

**NARRAÇÃO:**
Cada título tem dois nomes. O comercial, que aparece no site, e o técnico, que aparece nas notícias, nos relatórios de fundos e nas provas de certificação.
O Tesouro Selic é a **LFT**, letra financeira do Tesouro. O Prefixado é a **LTN**, letra do Tesouro Nacional. O IPCA mais é a **NTN-B Principal**, nota do Tesouro Nacional série B, só com o principal.
E há duas versões com juros no meio do caminho. O Prefixado com Juros Semestrais é a **NTN-F**, que paga dez por cento ao ano em parcelas a cada seis meses. O IPCA mais com Juros Semestrais é a **NTN-B**, sem o "Principal", que paga seis por cento ao ano sobre o valor corrigido pela inflação, também a cada seis meses. Essas parcelas se chamam **cupons**; a próxima aula é toda sobre elas.
Uma armadilha de nome: NTN-B e NTN-B Principal são títulos diferentes. Quando uma notícia diz "a taxa da NTN-B", em geral fala da taxa real dessa família, com ou sem cupom.

#### A2 — O PU e a conta do Prefixado

**TELA:** a fórmula grande: "PU ≈ 1.000 ÷ (1 + taxa)^anos até o vencimento". Exemplo: "Prefixado 2031, 14/12/2026, taxa 14,19%, ~4,05 anos de calendário → 1.000 ÷ 1,1419^4,05 ≈ R$ 584"; "PU oficial: R$ 586,91"; "em dias úteis ÷ 252, o prazo dá ~4,02 anos → 1.000 ÷ 1,1419^4,02 ≈ R$ 586,9". Depois, a taxa destacada no denominador: "taxa ↑ → divide por mais → PU ↓".

**NARRAÇÃO:**
O Prefixado é o título mais simples de calcular, porque paga exatamente mil reais no vencimento, não importa quando você comprou. O PU de hoje é esses mil reais trazidos a valor presente pela taxa do dia, a conta da aula de valor presente: mil, dividido por um mais a taxa, elevado ao número de anos até o vencimento.
Em catorze de dezembro de 2026, o Prefixado 2031, que vence no primeiro dia de 2031, pagava catorze vírgula dezenove por cento, e faltavam uns quatro anos e meio mês. Mil dividido por um vírgula um quatro um nove elevado a quatro vírgula zero cinco dá uns quinhentos e oitenta e quatro reais. O PU oficial era quinhentos e oitenta e seis e noventa e um.
De onde vêm os três reais de diferença? Do calendário. O Tesouro não conta anos de calendário: conta **dias úteis** e divide por duzentos e cinquenta e dois, como você viu na aula de taxas equivalentes. Contado assim, o prazo dá uns quatro vírgula zero dois anos, e a conta bate com o PU oficial. Para uma estimativa, anos de calendário bastam; para o centavo, use dias úteis.
E repare onde a taxa está: no **denominador**. Taxa maior, divide por um número maior, PU menor. É a regra "juros sobem, preço cai" do módulo dois, escrita numa linha. Não depende de pânico nem de notícia: é matemática.

#### A3 — Selic e IPCA+: mil reais corrigidos

**TELA:** dois cofres. "LFT (Tesouro Selic): paga R$ 1.000 corrigidos pela Selic desde a data-base". "NTN-B Principal (Tesouro IPCA+): paga R$ 1.000 corrigidos pelo IPCA desde a data-base". Uma seta "valor nominal atualizado (VNA): cresce todo dia". Os PUs de 14/12/2026: "Selic 2031 ≈ R$ 20,4 mil: os R$ 1.000 já cresceram ~20 vezes"; "IPCA+ 2035 ≈ R$ 2,6 mil: o valor corrigido, descontado por ~8 anos a 7,49%". Uma etiqueta: "PU alto ≠ caro".

**NARRAÇÃO:**
E por que o Tesouro Selic custa vinte mil reais e o Prefixado, menos de seiscentos?
Porque o Selic e o IPCA mais também pagam mil reais no vencimento, mas mil reais **corrigidos**: pela Selic, no caso do Tesouro Selic; pelo IPCA, no caso do IPCA mais. A correção começa numa data fixa do passado, a **data-base** do título, e o valor corrigido do dia se chama **valor nominal atualizado**. Ele cresce todo dia.
No Tesouro Selic, os mil reais já foram corrigidos por muitos anos de Selic e viraram uns vinte mil. Como a taxa dele é quase a própria Selic, o PU fica perto desse valor corrigido.
No IPCA mais 2035, os mil reais corrigidos pela inflação valem hoje alguns milhares de reais; como o pagamento só vem daqui a uns oito anos, o PU é esse valor trazido a valor presente pela taxa real, e fica em dois mil e seiscentos.
Conclusão: o PU de famílias diferentes não diz qual é mais caro. O que diz quanto você ganha é a **taxa**. Para comparar títulos, compare taxas, nunca PUs.

#### A4 — Para que serve cada um

**TELA:** três trilhas. "Tesouro Selic → dinheiro que pode ser preciso a qualquer momento (reserva: aula 0.4)". "Prefixado → objetivo com data e valor certos; aposta que a inflação não vai disparar". "IPCA+ → objetivo longo em poder de compra; a régua do ganho real". Depois, a conta: "IPCA + 7,49% com IPCA de 4,82% → (1,0749 × 1,0482) − 1 = 12,67% nominal (aula 1.4 A1)" ao lado de "Prefixado 2031: 14,19%". Rodapé: "comparar Prefixado × IPCA+ do mesmo prazo: aula 3.5".

**NARRAÇÃO:**
Cada título tem um uso natural.
O Tesouro Selic serve para o dinheiro que pode ser preciso a qualquer momento, como a reserva de emergência, porque o preço quase não oscila: ele acompanha a Selic de cada dia, como o barco preso à boia do módulo dois.
O Prefixado serve para quem quer saber hoje quanto terá numa data. Mas ele embute uma aposta: se a inflação disparar, o valor combinado compra menos.
O IPCA mais serve para objetivos longos medidos em poder de compra, como a aposentadoria, e é a régua do ganho real do curso.
Uma conta para comparar o IPCA mais com o Prefixado: transforme a taxa real em nominal, com o caminho de volta da aula de taxa real. Sete vírgula quarenta e nove de taxa real, com a inflação de doze meses de quatro vírgula oitenta e dois, dá doze vírgula sessenta e sete por cento nominal. O Prefixado 2031 pagava catorze vírgula dezenove. Mas atenção: essa comparação usa a inflação **passada**, e os vencimentos são diferentes, 2031 e 2035. A comparação certa, com o mesmo vencimento e a inflação que o próprio mercado embute nas taxas, é a aula três ponto cinco.

#### A5 — Como comprar, e as crenças erradas

**TELA:** um passo a passo: "1. conta num banco ou corretora habilitados ao Tesouro Direto"; "2. escolha o título (família + vencimento)"; "3. digite o valor: a compra é em múltiplos de 0,01 título, sem mínimo em reais desde 18/11/2024 (B3, OC 133/2024)"; exemplos: "Prefixado 2031 → 0,01 × R$ 586,91 = R$ 5,87"; "Selic 2031 → 0,01 × R$ 20.417,59 = R$ 204,18". Um aviso: "a página de informações técnicas da B3 ainda diz 'a partir de R$ 30': vale o ofício, mais novo". Depois, quatro frases que ganham ✗: "PU maior = título melhor", "preciso de muito dinheiro", "o FGC garante o Tesouro", "a taxa da tela não vale para minha fração".

**NARRAÇÃO:**
Para comprar, você precisa de uma conta num banco ou numa corretora habilitados ao Tesouro Direto. Escolhe a família, escolhe o vencimento e digita quanto quer aplicar.
Não precisa comprar um título inteiro. A compra é em múltiplos de um centésimo de título, e, desde dezoito de novembro de 2024, não existe mais valor mínimo em reais, segundo um ofício da B3. Um centésimo do Prefixado 2031 custava cinco reais e oitenta e sete centavos. Do Selic, duzentos e quatro reais. Um detalhe que ensina a conferir datas: a página de informações técnicas da própria B3 ainda dizia "a partir de trinta reais" em dezembro de 2026. Vale o documento mais novo.
Os custos você viu na aula anterior: a taxa de custódia da B3, de zero vírgula vinte por cento ao ano, da qual o Tesouro Selic é isento até dez mil reais, e o imposto de renda pela tabela.
Agora, as crenças erradas.
"PU maior é título melhor." O PU mede coisas diferentes em cada família. Compare taxas.
"Preciso de muito dinheiro." Não há mínimo em reais; a fração mínima custa poucos reais.
"O FGC garante o Tesouro." Quem garante é o próprio Tesouro Nacional; o FGC cobre depósitos e letras de banco.
"A taxa da tela não vale para a minha fração." Vale: a taxa e o PU publicados são de um título inteiro, e a sua fração rende a mesma taxa.

### 7. Com a IA (≈ 1 min 10 s)

**TELA:** o rótulo "Com a IA" e dois cartões: "IA1 · o básico com a IA", "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, como usar um assistente de IA nesta aula, e o que conferir no que ele devolve.

#### IA1 — o básico com a IA

**TELA:** um chat. Pedido: "Explique a diferença entre Tesouro Selic, Prefixado e IPCA+ para quem nunca investiu, com o uso de cada um". Ao lado, a lista "confira": "disse que o devedor é o Tesouro Nacional, não o FGC?", "disse que o Selic quase não oscila e que os outros oscilam se vender antes?", "usou taxas com data?".

**NARRAÇÃO:**
Peça à IA uma explicação dos três títulos, com o uso de cada um. Ela costuma explicar bem. Confira três pontos. Se ela disse quem garante: é o Tesouro, não o FGC. Se ela disse que Prefixado e IPCA mais oscilam de preço quando vendidos antes do vencimento: muitas respostas dizem "renda fixa segura" e param aí. E se as taxas citadas têm data: a IA costuma usar números da memória, velhos.

#### IA2 — aprofundando com a IA

**TELA:** um chat. Pedido: "Um Tesouro Prefixado vence em 3 anos e paga 12,3% ao ano. Calcule o PU aproximado e mostre a conta. Depois, explique por que o PU do Tesouro Selic é de ~R$ 20 mil". Três itens que ganham ✗ quando aparecem: "calculou 1.000 × 1,123³ (multiplicou em vez de dividir)", "disse que o Selic custa R$ 20 mil 'porque é mais valorizado'", "trocou NTN-B Principal por NTN-B com cupom".

**NARRAÇÃO:**
No aprofundando, use a IA como calculadora que mostra a conta, e confira com o que você aprendeu. Peça o PU de um Prefixado de três anos a doze vírgula três por cento. A resposta certa é mil dividido por um vírgula um dois três ao cubo, uns setecentos e seis reais. O erro clássico é multiplicar em vez de dividir: a IA entrega o valor futuro de mil reais, não o preço de hoje.
Peça também por que o PU do Tesouro Selic é tão alto. Se a resposta disser que ele é "mais valorizado" ou "mais caro", está errada: são mil reais corrigidos pela Selic desde a data-base.
E confira os nomes técnicos. A IA troca com frequência a NTN-B Principal, sem cupom, pela NTN-B com cupom. Na dúvida, pergunte: "esse título paga juros no meio do caminho?".

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o Tesouro Direto vende três famílias de títulos do governo. O Selic acompanha os juros e quase não oscila; o Prefixado trava um valor em reais; o IPCA mais trava um ganho acima da inflação. O PU é o preço de um título inteiro e, no Prefixado, é o valor presente de mil reais; para comparar títulos, compare taxas, não PUs.
Na próxima aula, as versões que pagam juros no meio do caminho: receber cupons ou receber tudo no fim.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você vai juntar dinheiro para uma viagem daqui a 2 anos e quer saber hoje exatamente quanto terá. Ao mesmo tempo, guarda a reserva de emergência. Que família do Tesouro serve para cada um, e por quê? *(→ §2, §3, A4)*
2. Um Tesouro Prefixado vence em 2 anos e paga 10% ao ano. Qual o PU aproximado? E se a taxa subir para 12%? *(→ A2)*
3. Um amigo diz: "o Tesouro Selic custa R$ 20 mil e o Prefixado R$ 590; o Selic deve ser muito melhor". Responda. *(→ A3, A5)*

<details><summary>Respostas</summary>

1. Viagem: Prefixado com vencimento perto da data (sabe o valor final, se levar até o fim). Reserva: Tesouro Selic (acompanha a Selic e quase não oscila; pode ser preciso a qualquer hora). (§2, §3, A4)
2. 1.000 ÷ 1,10² ≈ **R$ 826,45**; a 12%: 1.000 ÷ 1,12² ≈ **R$ 797,19**. Taxa maior, PU menor. (A2)
3. O PU não diz qual é melhor: o Selic paga R$ 1.000 corrigidos pela Selic desde a data-base (por isso vale ~R$ 20 mil); o Prefixado paga R$ 1.000 sem correção, trazidos a valor presente. Compare as taxas e o uso de cada um. (A3, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Na tela de compra do Tesouro Direto do seu banco ou corretora (A5), anote, para um título de cada família: nome comercial, nome técnico (A1), vencimento, taxa de compra e PU, com a data. (§2, A1)
2. Para o Prefixado que você anotou, calcule o PU aproximado com a fórmula de A2, usando anos de calendário até o vencimento. Compare com o PU publicado e diga, em uma linha, de onde vem a diferença (A2).
3. Calcule quanto custa a menor fração (0,01) de cada título anotado (A5) e converta a taxa do IPCA+ em taxa nominal com a inflação de 12 meses (A4; a inflação, você acha como na aula 1.3 A5).

## Frase-resumo

> **O Tesouro Selic acompanha os juros e quase não oscila; o Prefixado trava um valor em reais; o IPCA+ trava um ganho acima da inflação. O PU é o preço de um título inteiro: compare taxas, não PUs.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Tesouro Direto | programa do governo para vender títulos públicos à pessoa física |
| Vencimento | data em que o título paga o combinado e acaba |
| Tesouro Selic (LFT) | título pós-fixado: rende a Selic do dia mais um pequeno prêmio |
| Tesouro Prefixado (LTN) | título com taxa fixa; paga R$ 1.000 no vencimento |
| Tesouro IPCA+ (NTN-B Principal) | título híbrido: IPCA + taxa real fixa, tudo pago no vencimento |
| NTN-F · NTN-B | Prefixado e IPCA+ com juros semestrais (cupons de 10% e 6% ao ano) |
| PU (preço unitário) | preço de um título inteiro naquele dia |
| Data-base | data fixa a partir da qual os R$ 1.000 da LFT e da NTN-B são corrigidos |
| Valor nominal atualizado | os R$ 1.000 corrigidos até hoje pela Selic ou pelo IPCA |
| Fração mínima | 0,01 título; sem mínimo em reais desde 18/11/2024 |
| Cupom | pagamento periódico de juros de um título (aula 3.4) |
