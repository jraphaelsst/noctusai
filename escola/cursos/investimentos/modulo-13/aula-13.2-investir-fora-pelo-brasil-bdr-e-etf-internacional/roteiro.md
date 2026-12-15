# Aula 13.2 — Investir fora pelo Brasil: BDR e ETF internacional

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Câmbio, investir fora e derivativos |
| Duração-alvo | ~11,7 min de narração (≈ 2.047 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diferencia os três caminhos para ter ativos de fora (BDR, ETF internacional negociado na B3 e conta numa corretora no exterior) pelo que se compra de fato, pelo custo, pelo risco e pelo imposto; explica o BDR por dentro (certificado emitido no Brasil com lastro em ação lá fora, níveis I, II e III, patrocinado ou não) e a conta do preço do BDR (ação × câmbio ÷ proporção); sabe que o ETF internacional na B3 é um fundo de índice brasileiro, com a regra de imposto do ETF de ações (aulas 11.7 e 11.8); calcula o imposto de uma aplicação direta no exterior pela Lei 14.754 (15% ao ano na declaração, sobre o ganho em reais, câmbio incluído, sem isenção de pequeno valor); e refuta "BDR é ação americana", "BDR tem a isenção de R$ 20 mil" e "investir lá fora é isento até R$ 35 mil". |
| Pré-requisito | Aula 13.1 (câmbio, a conta em reais e a PTAX, → aula 13.1 §2, A1, A4); aula 11.7 (ETF de ações e a falta da isenção, → aula 11.7 §4, A4, A5); usa a especificação da B3 (→ aula 11.2 A5), o ETF como fundo de índice (→ aula 5.6 A2), os custos da bolsa (→ aula 4.6 A1), o imposto mensal e o day trade (→ aula 11.8 §2, A4), a proteção da custódia (→ aula 4.2 A4), a liquidez (→ aula 4.5) e os eventos corporativos (→ aula 11.6) |
| Fontes (internas, não narradas) | GRADE: "a escrever" (v0 14.4) · C-Pro I 1.9 · **Res. CVM 182/2023 (BDR)**, https://conteudo.cvm.gov.br/cvm_institucional/export/sites/cvm/legislacao/resolucoes/anexos/100/resol182.pdf (lido 2026-12-15): art. 2º, I (BDR: "certificados de depósito emitidos no Brasil com lastro em ações, certificados de depósito de ações ou em valores mobiliários representativos de dívida, emitidos no exterior"); art. 2º, VI (instituição depositária); art. 3º, § 1º (só emissor estrangeiro dá ações como lastro); art. 5º (nível I patrocinado ou não; II e III patrocinados); art. 6º, III (nível I: emissor dispensado de registro na CVM); art. 7º (o que a depositária do não patrocinado divulga); art. 14 (suitability; avisar riscos, inclusive emissor não registrado e padrão contábil diferente); arts. 15–16 (nível I restrito a qualificados, salvo se o mercado principal for uma bolsa com acordo de cooperação com a CVM e "mercado reconhecido" no regulamento da bolsa) · **B3, COTAHIST de 14/12/2026** (arquivo diário, lido 2026-12-15): AAPL34 "APPLE", especificação DRN, fechamento R$ 95,77, R$ 29,7 mi negociados; NVDC34 "NVIDIA CORP", DRN, R$ 15,02, R$ 171,9 mi (o BDR mais negociado do dia); IVVB11 "ISHARE SP500", CI, R$ 456,64, R$ 108,8 mi; BIAU39 "GOLD TRUST", DRE, R$ 99,54; 615 códigos com especificação "DR…" negociados no dia (DRN 449, DRE 158, DR1 5, DR3 2, DR2 1). O significado das letras após "DR" (N = nível I não patrocinado; E = BDR de ETF; 1, 2, 3 = níveis patrocinados) **[não verificado: o layout do COTAHIST não define; inferido dos nomes]** · **Lei 14.754/2023**, https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/lei/l14754.htm (lido 2026-12-15): art. 2º, caput e § 1º (rendimentos do capital aplicado no exterior declarados em separado na DAA, 15% "sobre a parcela anual dos rendimentos", sem dedução); § 3º (variação cambial de depósito não remunerado em conta no exterior não tributada); § 4º (moeda em espécie: até US$ 5.000 de alienação no ano); art. 3º, § 1º, I e II (o que é aplicação financeira no exterior; rendimentos incluem "variação cambial" e "ganhos em negociações no mercado secundário"); art. 4º (dedução do imposto pago no país de origem, com limites, sem levar para outros anos); art. 21, I, "d" e II, "d" (BDRs e cotas de ETFs de ações negociados no exterior contam para os 67% em ações dos FIAs); art. 47 (efeitos desde 1º/01/2024) · **Receita Federal, P&R IRPF 2026** (URL na aula 13.1): perg. 474 (como declarar; o rendimento inclui a variação cambial sobre o principal; perdas compensam), 476 (ordem de compensação de perdas, uma única vez), 640 e 641 ("não há previsão legal de isenção" para aplicações no exterior desde 2024; a isenção de R$ 35 mil valia até 31/12/2023), 706 (15% no mercado à vista em bolsa; 20% day trade; 0,005% na fonte), 707 (isenção de R$ 20 mil "com ações, no mercado à vista") · **Fazenda, P&R Lei 14.754**, item 21 (URL na aula 13.1): ganho em reais pela cotação da compra e da liquidação · BDR sem a isenção de R$ 20 mil: Receita, **Solução de Consulta Cosit nº 39/2022** (DOU de 05/10/2022), http://normas.receita.fazenda.gov.br/sijut2consulta/link.action?idAto=126441 **[não verificado: a página oficial não abriu (aplicação em JavaScript); o teor vem de fonte secundária (Demarest)]**; a aula se apoia na perg. 707, que limita a isenção a ações · tributação de dividendos de BDR e de ETF internacional, retenção na fonte no país de origem (ex.: EUA) e regras de herança lá fora: **[não verificado]**, não narradas como regra (a aula manda o contador) · alíquota do IOF de câmbio por operação: **[não verificado]** (ver aula 13.1, A4) · proporção BDR/ação e preço da ação lá fora: **[exemplo]** · comparação de custos entre os caminhos: **[análise]** (a estrutura; não há tabela oficial de custos) |
| Caso real | Três códigos da B3 em 14/12/2026 (COTAHIST): o BDR da Apple, AAPL34, especificação DRN, a R$ 95,77; o BDR mais negociado do dia, NVDC34, da NVIDIA, com R$ 172 milhões; e o IVVB11, um ETF brasileiro que copia o índice S&P 500, especificação CI, a R$ 456,64, com R$ 109 milhões no dia. Naquele dia, 615 códigos de BDR negociaram na B3. E a regra que mudou em 2024: a Lei 14.754 acabou com a isenção de R$ 35 mil por mês para quem investe direto lá fora. Casos de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: "a escrever"). O imposto da venda de cota de ETF de ações já está nas aulas 11.7 e 11.8 e **não** é repetido: a aula aponta e mostra por que o ETF internacional cai na mesma regra (Lei 14.754, art. 21). A aula 5.6 A2 dizia que "o módulo de investir fora volta a tratar" o imposto do ETF: o ponteiro é cumprido aqui, apontando para 11.7/11.8. Dividendos de BDR ficam [não verificado]. Quanto dolarizar e por qual caminho, como composição de carteira, é 17.19 (só mencionado). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** três portas com o mesmo rótulo, "Apple". Porta 1: "AAPL34, na B3". Porta 2: "IVVB11, na B3 (S&P 500, com a Apple dentro)". Porta 3: "a ação da Apple, numa corretora nos EUA". O balão: "é tudo a mesma coisa?".

**NARRAÇÃO:**
Você quer ter um pedaço de uma empresa americana. Há pelo menos três portas: um código na bolsa brasileira que termina em trinta e quatro, um fundo brasileiro que copia um índice americano, ou uma conta numa corretora lá fora. As três dão acesso à mesma empresa. Mas você compra coisas diferentes, paga custos diferentes, corre riscos diferentes e paga imposto de jeitos diferentes. Esta aula abre as três portas.

### 2. O conceito: três caminhos para o mesmo ativo (≈ 2 min)

**TELA:** uma tabela de três colunas. Linha "o que você compra": "BDR: um certificado emitido no Brasil, com lastro em ações lá fora" · "ETF internacional: cota de um fundo brasileiro que compra ativos lá fora (aula 5.6 A2)" · "conta no exterior: o ativo de lá, direto". Linha "onde": "B3, em reais" · "B3, em reais" · "corretora lá fora, em dólar, depois de mandar dinheiro (câmbio)". Linha "câmbio": "embutido no preço" · "embutido no preço" · "você troca reais por dólares (spread + IOF, aula 13.1 A4)". Linha "imposto": "mensal, como bolsa" · "regra do ETF de ações (aulas 11.7 e 11.8)" · "anual, 15%, na declaração (Lei 14.754)". Embaixo: "nos três, o resultado em reais = ativo × câmbio (aula 13.1 A1)".

**NARRAÇÃO:**
Primeiro caminho: o **BDR**. A sigla, em inglês, quer dizer recibo de depósito brasileiro. É um certificado emitido aqui por uma instituição, que guarda lá fora as ações que servem de lastro. Você compra o certificado na B3, em reais, como compra uma ação.
Segundo caminho: o **ETF internacional**. É um fundo de índice brasileiro, igual aos que você viu na aula cinco ponto seis, só que o índice é de fora. O fundo compra os ativos lá, e você compra a cota aqui, na B3, em reais.
Terceiro caminho: a **conta no exterior**. Você manda dinheiro para uma corretora de fora, trocando reais por dólares, e compra o ativo de lá, direto.
Nos três, o câmbio está presente. Nos dois primeiros, ele vem embutido no preço em reais: se o dólar sobe, o BDR e a cota sobem junto. No terceiro, você mesmo faz a troca, e paga a diferença do banco e o IOF de câmbio.
E o resultado em reais é sempre a conta da aula anterior: o resultado do ativo, vezes o do câmbio.
O que muda de verdade entre eles é o que você tem nas mãos, o custo e o imposto. É o que vem a seguir.

### 3. Exemplo real: AAPL34, NVDC34 e IVVB11 em 14/12/2026 (≈ 1 min 30 s)

**TELA:** três cartões da B3, "caso de estudo", COTAHIST de 14/12/2026. "AAPL34 · APPLE · especificação DRN · fechamento R$ 95,77 · R$ 29,7 mi negociados". "NVDC34 · NVIDIA · DRN · R$ 15,02 · R$ 171,9 mi: o BDR mais negociado do dia". "IVVB11 · ISHARE SP500 · especificação CI (cota de fundo) · R$ 456,64 · R$ 108,8 mi". Um contador: "615 códigos de BDR negociados nesse dia". Rodapé: "B3, COTAHIST · casos de estudo, não recomendação".

**NARRAÇÃO:**
Três códigos da B3, no dia catorze de dezembro de dois mil e vinte e seis.
O AAPL trinta e quatro é o BDR da Apple. Fechou a noventa e cinco reais e setenta e sete. Na especificação da B3, que você aprendeu a ler na aula onze ponto dois, ele não aparece como ação: aparece como "DRN", um tipo de certificado.
O NVDC trinta e quatro, da NVIDIA, foi o BDR mais negociado do dia: cento e setenta e dois milhões de reais.
E o IVVB onze é um ETF brasileiro que copia o S&P quinhentos, o índice das quinhentas maiores empresas americanas, com a Apple dentro. Especificação "CI", cota de fundo, como o BOVA onze. Fechou a quatrocentos e cinquenta e seis e sessenta e quatro, com cento e nove milhões negociados.
Naquele dia, seiscentos e quinze códigos de BDR negociaram na B3. A porta para fora, pelo Brasil, é larga.

### 4. O que você abre mão (≈ 35 s)

**TELA:** três cartões. "BDR: você tem um certificado, não a ação; depende da instituição depositária e da liquidez do código aqui; sem a isenção de R$ 20 mil das ações". "ETF internacional: taxa de administração todo ano (aula 11.7 A4); leva o índice inteiro". "Conta lá fora: câmbio na entrada e na saída; a declaração anual é sua; sem o FGC nem o mecanismo da B3 (aula 4.2 A4) [análise]". Uma etiqueta: "qual caminho e quanto ter fora: estratégia, módulo 17".

**NARRAÇÃO:**
No BDR, você tem um certificado, não a ação; se o programa acabar ou o código tiver pouca negociação aqui, o problema é seu. E ele não tem a isenção de vinte mil reais das ações.
No ETF internacional, você paga taxa de administração todo ano e leva o índice inteiro.
Na conta lá fora, paga câmbio na ida e na volta, e cuida sozinho da declaração. E, raciocínio nosso, as proteções brasileiras que você conheceu no módulo quatro não alcançam uma corretora de outro país.
Qual caminho usar, e quanto ter fora, é estratégia de carteira: módulo dezessete.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "compare o custo total do caminho, não só a corretagem: câmbio, taxa, imposto e o seu tempo".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: quem compara só a corretagem escolhe errado. Some câmbio, taxa do fundo, imposto e o tempo que a declaração vai pedir.

### 6. Aprofundando (≈ 6 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o BDR por dentro", "A2 · o preço do BDR, e o que pode dar errado", "A3 · o ETF internacional", "A4 · investir direto lá fora: a Lei 14.754, com a conta", "A5 · os três lado a lado, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: três caminhos, câmbio em todos, custo e imposto diferentes. Agora, cinco partes: o BDR por dentro, a conta do preço, o ETF internacional, a conta do imposto de quem investe direto lá fora, e as crenças erradas.

#### A1 — O BDR por dentro

**TELA:** um esquema. "Empresa lá fora → ações custodiadas lá fora → instituição depositária no Brasil → emite BDRs → você compra na B3". Três níveis (Res. CVM 182, art. 5º): "Nível I: patrocinado ou não · emissor dispensado de registro na CVM (art. 6º, III)" · "Nível II: patrocinado · emissor registrado na CVM" · "Nível III: patrocinado · registro + oferta pública sem restrição de público". Dois rótulos: "patrocinado = a empresa contratou a depositária" · "não patrocinado = a depositária montou sozinha (só nível I)". Uma regra: "nível I para quem não é investidor qualificado: só se o mercado principal da ação for uma bolsa reconhecida, de país com acordo com a CVM (arts. 15–16)". E: "antes de aceitar a ordem, a corretora verifica seu perfil e avisa: emissor sem registro na CVM, contabilidade de outro país (art. 14)".

**NARRAÇÃO:**
Como nasce um BDR? A empresa tem ações negociadas lá fora. Uma instituição no Brasil, a **depositária**, compra ou recebe essas ações, deixa guardadas lá fora, e emite aqui certificados que as representam. É esse certificado que você compra.
A regra da CVM, a resolução cento e oitenta e dois, divide os BDRs em três níveis. No **nível um**, a empresa de fora não precisa se registrar na CVM. Ele pode ser **patrocinado**, quando a própria empresa contratou a depositária, ou **não patrocinado**, quando a depositária montou o programa sozinha. Os níveis **dois** e **três** são sempre patrocinados, e a empresa se registra na CVM; no três, ela pode até fazer oferta pública aqui para qualquer investidor.
Quase tudo o que você vê na tela da corretora é nível um não patrocinado. Pela regra, o nível um é para investidores qualificados, com uma exceção: o investidor comum pode comprar quando a ação tem como mercado principal uma bolsa reconhecida, de um país que coopera com a CVM. É o caso das grandes bolsas americanas.
E dois cuidados que a própria regra impõe. A corretora tem de verificar se o BDR combina com o seu perfil. E tem de avisar que a empresa pode não ter registro aqui e segue a contabilidade de outro país.

#### A2 — O preço do BDR, e o que pode dar errado

**TELA:** a conta, "[exemplo]": "ação lá fora US$ 200 · 10 BDRs por ação · dólar R$ 5,79 → BDR ≈ 200 × 5,79 ÷ 10 = R$ 115,80". Dois cenários: "ação +10%, dólar igual → BDR ≈ R$ 127,38" · "ação igual, dólar +10% → BDR ≈ R$ 127,38". Um aviso: "no curto prazo, o BDR pode se afastar dessa conta (horários diferentes, pouca negociação aqui); grandes participantes trazem o preço de volta". Lista "o que pode dar errado": "1 · pouca negociação no código (aula 4.5)"; "2 · a proporção muda em desdobramentos (aula 11.6)"; "3 · o programa pode ser encerrado (Res. CVM 182: a depositária avisa)"; "4 · você não vota nem fala com a empresa como acionista direto [análise]". Ao lado, a especificação na B3: "DRN, DRE, DR1, DR2, DR3 (as letras indicam o tipo do programa [não verificado])".

**NARRAÇÃO:**
O preço de um BDR segue uma conta simples: o preço da ação lá fora, vezes o dólar, dividido por quantos BDRs equivalem a uma ação. Exemplo inventado: ação a duzentos dólares, dez BDRs por ação, dólar a cinco e setenta e nove. O BDR vale perto de cento e quinze e oitenta.
Repare que a ação subir dez por cento, ou o dólar subir dez por cento, dá o mesmo efeito no BDR. É a conta da aula anterior, agora dentro de um código da B3.
No dia a dia, o preço pode se afastar um pouco dessa conta, porque as bolsas abrem em horários diferentes e alguns códigos negociam pouco aqui. Participantes grandes compram de um lado e vendem do outro, e trazem o preço de volta.
O que pode dar errado? Um código com pouca negociação, em que você não consegue vender pelo preço justo. A proporção mudar num desdobramento da empresa lá fora, como você viu nos eventos corporativos. E o programa ser encerrado. Além disso, quem tem o certificado não é acionista direto da empresa.
Na B3, a especificação desses códigos começa com "DR", não com "ON" ou "PN".

#### A3 — O ETF internacional

**TELA:** o IVVB11 por dentro, "[análise]": "fundo de índice brasileiro (Res. CVM 175, Anexo V; aula 5.6 A2) → compra ações ou ETFs lá fora → cota na B3, em reais, especificação CI". Um trecho da Lei 14.754, art. 21: "contam como ações, para os 67%: no exterior, ações, ADRs, GDRs e cotas de ETFs de ações negociadas em bolsa lá fora". Conclusão: "ETF de índice de ações de fora = ETF de ações para o imposto → regra da aula 11.7 A5 e da aula 11.8: sem a isenção de R$ 20 mil". Lista "confira antes" (a mesma da aula 11.7 A4): "índice · taxa · volume · dividendos (regulamento)" + "o fundo protege o câmbio? (regulamento)". E um terceiro produto: "BDR de ETF (ex.: BIAU39, especificação DRE): certificado de um ETF de fora; tributação: confira com o contador [não verificado]".

**NARRAÇÃO:**
O ETF internacional negociado na B3 é um fundo de índice brasileiro. Segue as mesmas regras que você viu na aula cinco ponto seis: copia um índice, não cobra performance, negocia na bolsa. A diferença é o que tem dentro: ações ou fundos de índice lá de fora.
E o imposto? A lei de dois mil e vinte e três diz que ações e cotas de ETFs de ações negociadas lá fora contam como ações para o fundo ser de ações. Então um ETF que copia um índice de ações de fora segue a regra do ETF de ações, que você já estudou nas aulas onze ponto sete e onze ponto oito. Não vou repetir: sem a isenção de vinte mil, com a apuração mensal.
Antes de comprar um, a mesma lista da aula onze ponto sete: o índice, a taxa, o volume, o que ele faz com os dividendos. E mais uma pergunta, que o regulamento responde: o fundo protege o câmbio ou não? Um ETF que protege o câmbio rende o índice sem a variação do dólar; um que não protege, rende os dois.
Existe ainda um quarto produto, o BDR de ETF: um certificado de um fundo de índice de fora. A tributação dele, confira com um contador.

#### A4 — Investir direto lá fora: a Lei 14.754, com a conta

**TELA:** a conta, "[exemplo]": "compra: US$ 2.000 × R$ 5,00 = custo R$ 10.000". "venda: US$ 2.200 × R$ 5,50 = R$ 12.100". "ganho em reais: R$ 2.100 = R$ 1.100 (o ativo: US$ 200 × 5,50) + R$ 1.000 (o câmbio sobre o principal: US$ 2.000 × 0,50)". "imposto: 15% × 2.100 = R$ 315, na declaração anual do ano seguinte, em separado (Lei 14.754, art. 2º, § 1º)". Quatro regras ao lado: "1 · sem isenção de pequeno valor desde 2024 (Receita, pergs. 640 e 641; os R$ 35 mil valiam até 2023)"; "2 · o câmbio entra no ganho (art. 3º, II)"; "3 · perdas lá fora compensam ganhos lá fora, no ano e depois, uma vez (perg. 476)"; "4 · imposto pago lá fora pode ser deduzido, com limite e só no mesmo ano (art. 4º)". Duas exceções: "variação cambial de conta corrente não remunerada no exterior: não tributada (art. 2º, § 3º)" · "dólar em espécie: até US$ 5.000 vendidos no ano (art. 2º, § 4º)". Um aviso: "cotação para converter: confira a regra do ano (aula 13.1 A4)".

**NARRAÇÃO:**
Agora, a conta de quem investe direto lá fora. Desde dois mil e vinte e quatro, vale a Lei catorze mil setecentos e cinquenta e quatro.
Exemplo inventado. Você comprou dois mil dólares de um ativo, com o dólar a cinco reais: custo de dez mil reais. Vendeu por dois mil e duzentos dólares, com o dólar a cinco e cinquenta: doze mil e cem reais. Ganho em reais: dois mil e cem.
Repare de onde ele veio. Mil e cem foram do ativo: duzentos dólares a mais, vezes cinco e cinquenta. E mil foram só do câmbio sobre o dinheiro que você levou: dois mil dólares, vezes cinquenta centavos. A lei tributa os dois. O ganho é medido em reais.
O imposto é quinze por cento, sobre o ganho do ano, na declaração anual, num quadro separado: trezentos e quinze reais.
Quatro regras. Primeira: não há isenção de pequeno valor. Até dois mil e vinte e três, quem resgatava até trinta e cinco mil reais no mês ficava isento; a Receita diz com todas as letras que isso acabou. Segunda: o câmbio entra no ganho, como você acabou de ver. Terceira: prejuízo numa aplicação lá fora abate ganho de outra aplicação lá fora, no mesmo ano ou nos seguintes, uma vez só. Quarta: se o país de lá reteve imposto, parte dele pode ser abatida aqui, com limite, e só no mesmo ano.
E duas exceções. O dinheiro parado numa conta corrente lá fora que não rende nada não paga imposto sobre a variação do dólar. E o dólar em espécie, na sua gaveta, fica isento até cinco mil dólares vendidos no ano.
Para converter cada valor em reais, use a cotação que a Receita manda, e confira a regra do ano, como você viu na aula anterior.

#### A5 — Os três lado a lado, e as crenças erradas

**TELA:** a tabela final, "[análise]" na coluna de custo. "BDR · compra: certificado · custo: corretagem e emolumentos (aula 4.6 A1) + spread do código · risco: empresa + câmbio + liquidez aqui + programa · imposto: mensal, 15% comum, 20% day trade (perg. 706), sem isenção". "ETF internacional · compra: cota de fundo brasileiro · custo: o da bolsa + taxa de administração · risco: índice + câmbio (se não protege) · imposto: o do ETF de ações (aulas 11.7, 11.8)". "Conta lá fora · compra: o ativo de lá · custo: spread + IOF de câmbio na ida e na volta + custos da corretora de lá · risco: ativo + câmbio + corretora estrangeira · imposto: 15% ao ano na declaração (Lei 14.754)". Depois, três frases que ganham ✗: "'BDR é ação americana'" → "é certificado emitido aqui, especificação DR… (A1, A2)"; "'BDR tem a isenção de R$ 20 mil'" → "a isenção é de ações (perg. 707)"; "'Investir lá fora é isento até R$ 35 mil por mês'" → "acabou em 2024 (perg. 641)". E uma quarta: "'ETF internacional não tem câmbio, é em reais'" → "o preço em reais carrega o dólar, salvo se o fundo protege (A3)".

**NARRAÇÃO:**
Lado a lado. O BDR: você compra um certificado, paga os custos da bolsa e o spread do código, corre o risco da empresa, do câmbio, da liquidez aqui e do programa, e paga imposto todo mês em que vender com ganho: quinze por cento, ou vinte no day trade, sem isenção.
O ETF internacional: você compra cota de um fundo brasileiro, paga a bolsa e a taxa de administração, corre o risco do índice e do câmbio, se o fundo não protege, e segue a regra do ETF de ações.
A conta lá fora: você compra o ativo de lá, paga câmbio na ida e na volta e os custos da corretora de lá, corre também o risco de uma corretora estrangeira, e paga quinze por cento ao ano, na declaração.
E as crenças erradas.
"BDR é ação americana." É um certificado emitido aqui.
"BDR tem a isenção de vinte mil." A isenção é de ações, no mercado à vista. BDR não é ação. A Receita já respondeu isso a um investidor, numa consulta de dois mil e vinte e dois.
"Investir lá fora é isento até trinta e cinco mil por mês." Era. Acabou em dois mil e vinte e quatro.
"ETF internacional não tem câmbio, porque é em reais." O preço em reais carrega o dólar, a não ser que o fundo proteja o câmbio.
E os dividendos de um BDR? A tributação deles tem regra própria, que esta aula não confirmou numa fonte oficial. Antes de declarar, fale com um contador.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: comparar os três caminhos. Depois, o aprofundamento: o imposto de quem investe lá fora.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Qual a diferença entre comprar o BDR da Apple, um ETF de S&P 500 na B3 e a ação da Apple numa corretora americana?" Marcas: "certificado × cota de fundo × ativo direto ✓"; "'o BDR tem a isenção de R$ 20 mil' ✗"; "'lá fora é isento até R$ 35 mil' ✗ (regra até 2023)". Lista "confira": "1 · o que se compra em cada um"; "2 · câmbio nos três"; "3 · imposto: mensal × regra do ETF × anual de 15%"; "4 · a data da regra: Lei 14.754, desde 2024".

**NARRAÇÃO:**
Peça a comparação e confira quatro coisas: o que você compra em cada caminho, o câmbio nos três, o imposto de cada um e a data da regra. A IA costuma errar justamente o imposto: dar ao BDR a isenção de vinte mil, ou falar dos trinta e cinco mil de isenção lá fora, que valiam até dois mil e vinte e três.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Comprei US$ 5.000 de um ETF lá fora com o dólar a R$ 5,20 e vendi por US$ 4.800 com o dólar a R$ 5,80. Tenho imposto?" Confira: "custo R$ 26.000; venda R$ 27.840; ganho em reais R$ 1.840 → 15% = R$ 276 na declaração ✓"; "'perdeu US$ 200, sem imposto' ✗ (o ganho é em reais)". "2 · Um BDR fica 30% abaixo da conta 'ação × dólar ÷ proporção'. É barato?" Confira: "primeiro confira a proporção (desdobramento?) e a negociação do código ✓"; "'oportunidade de compra' ✗".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, o imposto, com uma pegadinha: o ativo caiu em dólar, mas o dólar subiu. O custo foi vinte e seis mil reais; a venda, vinte e sete mil oitocentos e quarenta. Ganho em reais de mil oitocentos e quarenta, imposto de duzentos e setenta e seis na declaração. Se a IA disser que você perdeu em dólar e não deve nada, corrija: o ganho é medido em reais.
O segundo, o preço do BDR. Uma diferença de trinta por cento quase nunca é barganha. Quase sempre é a proporção que mudou num desdobramento, ou um código que quase não negocia. Se a IA chamar isso de oportunidade, peça a ela que confira a proporção e o volume antes.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: há três portas para fora. O BDR é um certificado emitido aqui, com imposto mensal e sem isenção. O ETF internacional é um fundo brasileiro, com a regra do ETF de ações. A conta lá fora é o ativo direto, com quinze por cento ao ano sobre o ganho em reais, câmbio incluído. Nas três, o câmbio entra na conta.
Na próxima aula: os derivativos, os contratos que transferem risco de um para outro.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma ação lá fora vale US$ 150, cada ação equivale a 20 BDRs e o dólar está a R$ 6,00. Quanto deve valer o BDR, pela conta? *(→ A2)*
2. Num mês, você vendeu R$ 9.000 em BDRs com lucro de R$ 1.200, e nada mais. Tem a isenção de R$ 20 mil? *(→ §4, A5)*
3. Você comprou US$ 1.000 de uma ação numa corretora lá fora com o dólar a R$ 5,40 e vendeu pelos mesmos US$ 1.000 com o dólar a R$ 5,90. Há imposto? *(→ A4)*

<details><summary>Respostas</summary>

1. 150 × 6,00 ÷ 20 = **R$ 45,00**. (A2)
2. **Não**: a isenção de vendas até R$ 20 mil no mês vale para ações no mercado à vista (perg. 707); BDR é certificado. O ganho paga 15% no mês. (§4, A5)
3. **Sim**: o ganho em reais é R$ 5.900 − R$ 5.400 = R$ 500 (só câmbio); 15% = R$ 75, na declaração anual (Lei 14.754). (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Escolha uma empresa de fora (como caso de estudo) e ache, na B3, o código do BDR e a especificação dele; anote o preço e o volume do dia (§3, A2).
2. Ache um ETF brasileiro que copie um índice de fora e anote, no regulamento, o índice, a taxa e se ele protege o câmbio (A3).
3. Faça a ficha dos três caminhos para essa empresa (o que se compra, custo, risco, imposto), como na tabela da A5.
4. Invente uma compra e uma venda de US$ 3.000 numa conta lá fora, com dólar de R$ 5,20 na compra e R$ 4,90 na venda e o ativo subindo 10% em dólar, e calcule o ganho em reais e o imposto (A4).

## Frase-resumo

> **Há três portas para fora: o BDR (certificado emitido aqui, imposto mensal, sem isenção), o ETF internacional (fundo brasileiro, regra do ETF de ações) e a conta lá fora (o ativo direto, 15% ao ano sobre o ganho em reais, câmbio incluído). Nas três, o câmbio entra na conta.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| BDR | certificado emitido no Brasil com lastro em ações (ou dívida) emitidas no exterior |
| Instituição depositária | quem emite o BDR aqui e guarda o lastro lá fora |
| Lastro | o ativo que o certificado representa |
| BDR patrocinado / não patrocinado | a empresa contratou a depositária / a depositária montou o programa sozinha (só nível I) |
| Níveis I, II e III | graus de registro e de oferta do BDR na CVM (Res. CVM 182) |
| Investidor qualificado | categoria da CVM com acesso a produtos restritos; o nível I é para ele, salvo a exceção dos mercados reconhecidos |
| Mercado reconhecido | bolsa estrangeira aceita pela B3 e pela CVM para que o investidor comum compre o BDR nível I |
| ETF internacional | fundo de índice brasileiro que copia um índice de fora |
| Proteção cambial (hedge) no ETF | mecanismo do fundo para tirar o efeito do dólar do resultado |
| Lei 14.754/2023 | lei que tributa em 15% ao ano, na declaração, os rendimentos de aplicações no exterior, desde 2024 |
| Aplicação financeira no exterior | conta remunerada, ações, fundos, títulos e outros ativos fora do país (Lei 14.754, art. 3º) |
| Variação cambial sobre o principal | ganho em reais só porque o dólar subiu desde a compra; tributado lá fora pela Lei 14.754 |
