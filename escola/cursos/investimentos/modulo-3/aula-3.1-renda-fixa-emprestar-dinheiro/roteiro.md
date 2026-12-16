# Aula 3.1 — Renda fixa: emprestar dinheiro

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Renda fixa e Tesouro: a régua |
| Duração-alvo | ~10,6 min de narração (≈ 1.851 palavras a ~175 palavras/min; sem teto: o básico, depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno explica que comprar renda fixa é emprestar dinheiro; identifica, numa oferta real, o emissor (quem deve), o vencimento (até quando), o indexador e a taxa (como paga: pré, pós ou híbrido), se paga juros no caminho ou só no fim, a liquidez e a garantia; diz o que cada forma de pagar trava e o que deixa aberto; e situa um produto no mapa da renda fixa (público, bancário, de empresas). |
| Pré-requisito | Aulas 2.3 (pós, pré e híbrido, → aula 2.3 A3; % do CDI, → aula 2.3 A2) e 2.6 (risco de crédito, → aula 2.6 A2); usa a leitura da oferta da aula 2.5 (→ aula 2.5 A4), o FGC da aula 2.8 (→ aula 2.8 A1) e o emissor × aplicativo da aula 2.1 (→ aula 2.1 A5) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md`, "Objetivo da aula" (a régua: quanto o dinheiro rende sem risco de bolsa), §3 (abertura: "comprar um título é emprestar dinheiro ao governo"; taxas de 14/12/2026 do Tesouro Transparente, `PrecoTaxaTesouroDireto.csv`: Tesouro Selic 2031 Selic + 0,11%, Prefixado 2031 14,19%, IPCA+ 2035 IPCA + 7,49%), §3.1 (o Prefixado paga R$ 1.000 no vencimento; NTN-B e LFT pagam R$ 1.000 corrigidos), §7 (abertura: "o Tesouro empresta ao governo; na renda fixa privada, você empresta a um banco"), "Fora desta aula, de propósito" (poupança, debêntures, CRA, CRI, rating) · Tesouro Nacional, *Dívida Pública: a experiência brasileira*, parte 3, cap. 2 (https://cdn.tesouro.gov.br/sistemas-internos/apex/producao/sistemas/thot/arquivos/publicacoes/28684_893377/anexos/4710_989001/18-Parte%203_2.pdf, lido 2026-12-15: LTN paga R$ 1.000,00 no vencimento; NTN-B e LFT pagam R$ 1.000,00 corrigidos desde a data-base; NTN-F e NTN-B pagam cupons semestrais) · B3, Tesouro Direto, Informações técnicas (https://www.b3.com.br/pt_br/produtos-e-servicos/tesouro-direto/informacoes-tecnicas.htm, lido 2026-12-15: "garante a recompra dos títulos, diariamente") · Lei 11.033/2004, art. 3º, II e IV (LCI e LCA isentas para PF: https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/L11033.htm, lido 2026-12-15) · ANBIMA, Programa Detalhado CPA v1.2, item 2.1.1.1 (títulos públicos e privados) e C-Pro I v1.2, item 1.7 (links no caderno, "Mapa do assunto") · CDB do exemplo: inventado, marcado [exemplo] |
| Caso real | A lista do Tesouro Direto de 14/12/2026 (Tesouro Transparente), lida como três contratos de empréstimo ao governo: Selic 2031 (Selic + 0,11%), Prefixado 2031 (14,19% ao ano), IPCA+ 2035 (IPCA + 7,49% ao ano), ao lado de um CDB inventado [exemplo] de um banco médio |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão; "a escrever" na GRADE + caderno C-M3 "Objetivo". Abre o módulo com o fio da régua. Os títulos do Tesouro só são apresentados como contratos; os nomes técnicos e o PU ficam na 3.3, o imposto na 3.2, CDB/LCI/LCA na 3.9. Formato com Da prática em §5, Aprofundando em §6 e Com a IA em §7 (IA1, IA2), mudança do dono de 2026-12-15. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** uma régua de madeira deitada sobre a tela. Em cima, a pergunta: "quanto o seu dinheiro rende sem correr risco de bolsa?". Embaixo, um fundo imobiliário, uma ação e um CDB de taxa alta tentando passar por cima da régua. Legenda: "módulo 3: a régua".

**NARRAÇÃO:**
Todo investimento promete alguma coisa. Para saber se a promessa é boa, você precisa de uma régua: quanto o seu dinheiro rende sem correr risco de bolsa. Este módulo inteiro constrói essa régua, e ela vai servir para julgar qualquer coisa, inclusive um fundo imobiliário. E a régua mora na renda fixa. Então a primeira pergunta é simples: o que é, de verdade, comprar renda fixa?

### 2. O conceito: renda fixa é emprestar dinheiro (≈ 1 min 40 s)

**TELA:** uma pessoa entrega uma nota a um prédio com a placa "emissor". O prédio devolve um papel: "contrato". No papel, três linhas acendem uma a uma: "quem deve: o emissor"; "até quando: o vencimento"; "como paga: o indexador e a taxa". Embaixo: "renda fixa = você é o credor".

**NARRAÇÃO:**
Quando você compra um investimento de renda fixa, você está **emprestando dinheiro**. Quem pega o dinheiro emprestado se chama **emissor**: ele emite um papel, um **título**, que diz quanto vai devolver e quando. Você passa a ser o **credor**.
Quem pode ser o emissor? O governo federal, quando você compra um título do Tesouro Direto. Um banco, quando você compra um CDB. E também empresas, como você vai ver.
Todo título responde a três perguntas, e elas são o esqueleto desta aula.
Primeira: **quem deve?** É o emissor. Ele decide o risco de crédito, a chance de não pagar, que você viu na aula de tipos de risco.
Segunda: **até quando?** É o **vencimento**, a data em que o emissor devolve o dinheiro. É dele que vem o prazo do título.
Terceira: **como paga?** É o **indexador** e a **taxa**. O indexador é a referência que corrige o dinheiro: a Selic, o CDI, a inflação, ou nenhuma. A taxa é o número combinado em cima dele. Na aula do CDI você viu as três formas: pós-fixado, prefixado e híbrido.
Repare no nome. "Renda fixa" não quer dizer que o preço é fixo, nem que o rendimento é sempre o mesmo. Quer dizer que a **regra** de pagamento está fixada no contrato desde o primeiro dia. Você sabe como vai ser pago. Não sabe, sempre, quanto.

### 3. Exemplo real: a lista do Tesouro de 14/12/2026 (≈ 1 min 30 s)

**TELA:** uma tabela com dados do Tesouro Transparente, 14/12/2026, com três colunas novas preenchidas por cima: "quem deve", "até quando", "como paga". "Tesouro Selic 2031: governo federal · 2031 · pós-fixado: Selic + 0,11% ao ano". "Tesouro Prefixado 2031: governo federal · 01/01/2031 · prefixado: 14,19% ao ano; paga R$ 1.000 no vencimento". "Tesouro IPCA+ 2035: governo federal · 2035 · híbrido: IPCA + 7,49% ao ano". Uma quarta linha, marcada "[exemplo]": "CDB Banco Gama: Banco Gama S.A. · 2028 · pós-fixado: 100% do CDI · liquidez diária · FGC".

**NARRAÇÃO:**
Veja três títulos reais, com as taxas que o Tesouro Direto oferecia a quem comprava em catorze de dezembro de 2026.
O **Tesouro Selic 2031**. Quem deve: o governo federal. Até quando: 2031. Como paga: a Selic de cada dia, mais zero vírgula onze ponto ao ano. É pós-fixado.
O **Tesouro Prefixado 2031**. Mesmo devedor, vencimento no primeiro dia de 2031. Como paga: catorze vírgula dezenove por cento ao ano, travados na compra. No vencimento, ele devolve mil reais por título. Você já fez a conta do preço desse título na aula de valor presente.
O **Tesouro IPCA mais 2035**. Mesmo devedor, vencimento em 2035. Como paga: a inflação medida pelo IPCA, mais sete vírgula quarenta e nove por cento ao ano. É híbrido.
E, para comparar, um CDB inventado, de um banco médio, o Banco Gama. Quem deve: o Banco Gama, não o governo. Até quando: 2028. Como paga: cem por cento do CDI.
Repare no que muda e no que fica. Os três primeiros têm o mesmo devedor, e mudam no prazo e no jeito de pagar. O CDB muda o devedor. São esses três eixos que você vai comparar pelo resto do módulo.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois pratos de uma balança. Num, "renda fixa: você é credor · a regra está no contrato · o máximo que você ganha é o combinado". No outro, "renda variável: você é sócio · sem contrato de pagamento · sem teto, e sem piso". Rodapé: "a renda variável começa no próximo módulo".

**NARRAÇÃO:**
Ser credor tem uma troca. Você sabe a regra do pagamento, e isso dá previsibilidade. Em troca, o máximo que você recebe é o combinado: se o emissor tiver um ano excelente, você não ganha nada a mais. Quem quer participar do sucesso vira sócio, em ações e cotas de fundos, e aceita não ter contrato nenhum de pagamento. Isso fica para depois. E lembre: a regra no contrato só vale se o devedor puder cumprir. O risco de crédito não some porque o nome é renda fixa.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes da taxa, leia o nome do emissor".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de olhar a taxa de qualquer oferta de renda fixa, leia o nome de quem deve. A taxa diz quanto você vai receber se tudo der certo. O emissor diz qual é a chance de dar certo.

### 6. Aprofundando (≈ 6 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · as peças de um título", "A2 · pré, pós e híbrido: o que cada um trava", "A3 · o mapa da renda fixa", "A4 · ler uma oferta: a ficha do título", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: renda fixa é um empréstimo, e todo título diz quem deve, até quando e como paga. Agora, cinco partes. As peças completas de um título. O que cada forma de pagar trava e o que deixa aberto. O mapa da renda fixa. Como ler uma oferta de verdade numa ficha. E as crenças erradas.

#### A1 — As peças de um título

**TELA:** um título desmontado em sete peças, cada uma com um ícone: "1 · emissor (quem deve)", "2 · valor de face (quanto devolve: ex. R$ 1.000 no Prefixado)", "3 · vencimento (quando)", "4 · indexador (Selic, CDI, IPCA ou nenhum)", "5 · taxa (o número combinado)", "6 · fluxo (juros no caminho ou tudo no fim)", "7 · liquidez e garantia (quando dá para sair; quem cobre se o emissor falhar)".

**NARRAÇÃO:**
As três perguntas do básico se abrem em sete peças.
Um: o **emissor**, quem deve.
Dois: o **valor de face**, quanto o emissor devolve por título no vencimento. No Tesouro Prefixado, são mil reais por título. No Tesouro Selic e no IPCA mais, são mil reais **corrigidos** pela Selic ou pela inflação desde uma data-base antiga. A aula três ponto três mostra a conta.
Três: o **vencimento**.
Quatro: o **indexador**: Selic, CDI, IPCA, ou nenhum, no prefixado.
Cinco: a **taxa**, o número combinado: "cem por cento do CDI", "catorze vírgula dezenove ao ano", "IPCA mais sete vírgula quarenta e nove".
Seis: o **fluxo**, quando o dinheiro volta. Ou tudo de uma vez no vencimento, ou com juros pagos no meio do caminho, a cada seis meses, que se chamam **cupons**. A aula três ponto quatro trata disso.
Sete: a **liquidez** e a **garantia**. Liquidez: dá para sair antes do vencimento, e a que preço? O Tesouro recompra os títulos todos os dias, a preço de mercado. Muitos CDBs só devolvem no vencimento. Garantia: quem cobre se o emissor não pagar? Para o CDB, o FGC, até o limite. Para o Tesouro, o próprio governo, como você viu na aula do FGC.
Com essas sete peças, dois títulos quaisquer podem ser comparados linha a linha.

#### A2 — Pré, pós e híbrido: o que cada um trava

**TELA:** três cadeados. "Prefixado: trava o valor em reais no vencimento · deixa aberto: quanto isso vai comprar (inflação) e o preço no caminho". "Pós-fixado (% do CDI, Selic + x): trava só a relação com o índice · deixa aberto: quanto vai render (depende dos juros futuros)". "Híbrido (IPCA + x): trava o ganho acima da inflação · deixa aberto: o valor em reais". Exemplo numérico embaixo, com R$ 10.000 por 1 ano: "prefixado 14%: R$ 11.400, com qualquer inflação"; "100% do CDI: R$ 11.365 se o CDI ficar em 13,65%; menos se cair"; "IPCA + 7%: com IPCA de 4%, R$ 10.000 × 1,04 × 1,07 = R$ 11.128; com IPCA de 8%, R$ 11.556".

**NARRAÇÃO:**
Você já sabe que existem três formas de pagar juros. A pergunta agora é: o que cada uma **trava**, e o que deixa **aberto**?
O **prefixado** trava o valor em reais. Dez mil reais a catorze por cento por um ano viram onze mil e quatrocentos, venha a inflação que vier. O que fica aberto é quanto esses onze mil e quatrocentos vão comprar. Se a inflação disparar, o ganho real encolhe.
O **pós-fixado** trava só a relação com o índice. "Cem por cento do CDI" diz que você ganha o que o CDI der. Se ficar em treze vírgula sessenta e cinco, os dez mil viram onze mil trezentos e sessenta e cinco. Se o Copom cortar os juros, você ganha menos. O que fica aberto é o próprio rendimento.
O **híbrido**, inflação mais uma taxa, trava o ganho **acima** da inflação. Com IPCA mais sete, se a inflação for quatro por cento, os dez mil viram dez mil vezes um vírgula zero quatro vezes um vírgula zero sete: onze mil cento e vinte e oito. Se a inflação for oito, onze mil quinhentos e cinquenta e seis. O valor em reais fica aberto; o poder de compra, travado. É a conta do caminho de volta da aula de taxa real.
Nenhum é melhor em geral. Cada um protege contra um risco diferente: o prefixado, contra os juros caírem; o pós, contra os juros subirem; o híbrido, contra a inflação. A aula três ponto cinco ensina a comparar prefixado e híbrido pela aposta que o mercado faz.

#### A3 — O mapa da renda fixa

**TELA:** um mapa com três regiões. "Público: títulos do Tesouro Nacional (Tesouro Selic, Prefixado, IPCA+) · devedor: governo federal · aulas 3.3 a 3.8". "Bancário: CDB, LCI, LCA, e a poupança · devedor: um banco · garantia: FGC até o limite · aula 3.9". "Empresas: debêntures, CRI, CRA · devedor: uma empresa ou a dívida que ela cedeu · sem FGC · fora deste módulo". Uma etiqueta sobre a poupança: "vista nas aulas 0.4 e 2.5".

**NARRAÇÃO:**
A renda fixa tem três grandes regiões, separadas por quem deve.
A região **pública**: os títulos do Tesouro Nacional, vendidos à pessoa física pelo Tesouro Direto. O devedor é o governo federal. O resto do módulo passa a maior parte do tempo aqui, porque é daqui que sai a régua.
A região **bancária**: o CDB, a LCI e a LCA, e também a poupança, que você já conhece. O devedor é um banco. A LCI e a LCA são letras que o banco usa para financiar o setor imobiliário e o agronegócio, e, para a pessoa física, são isentas de imposto de renda por lei. Esses produtos têm a garantia do FGC, até o limite. A aula três ponto nove é sobre eles.
E a região das **empresas**: as debêntures, que são dívidas de empresas, e os CRI e CRA, que são dívidas ligadas a imóveis e ao agronegócio. Aqui não há FGC. Elas não são foco deste módulo; os CRI voltam quando o curso chegar aos fundos imobiliários que investem neles.
Um mapa assim responde à primeira pergunta de qualquer oferta: em que região estou, e quem me deve?

#### A4 — Ler uma oferta: a ficha do título

**TELA:** a tela de uma oferta de CDB inventada, marcada "[exemplo]": "CDB Banco Delta · 112% do CDI · vencimento 10/12/2029 · liquidez no vencimento · IR regressivo · FGC". Ao lado, a ficha de sete linhas sendo preenchida: "emissor: Banco Delta S.A."; "valor de face: aplicado + rendimento"; "vencimento: 10/12/2029 (3 anos)"; "indexador: CDI"; "taxa: 112%"; "fluxo: tudo no fim"; "liquidez e garantia: só no vencimento; FGC até R$ 250 mil por CPF por conglomerado". Embaixo, de onde vem cada dado: "Tesouro: site do Tesouro Direto, menu de títulos, e o app da corretora · CDB: a tela da oferta no app do banco ou da corretora".

**NARRAÇÃO:**
Na aula do triângulo, você leu uma oferta em três linhas: liquidez, risco e rentabilidade. Agora, a ficha completa, com as sete peças.
Abra a oferta no aplicativo do banco ou da corretora. Para um título do Tesouro, o site do Tesouro Direto também mostra a lista, na parte de títulos.
Na oferta inventada da tela: emissor, Banco Delta. Valor de face: o que você aplicar, mais o rendimento. Vencimento: dezembro de 2029, três anos. Indexador: o CDI. Taxa: cento e doze por cento. Fluxo: tudo no fim. Liquidez: só no vencimento. Garantia: FGC, até o limite.
Dois cuidados ao preencher. Primeiro: o emissor é o nome que aparece como emissor na oferta, não o nome do aplicativo. Bancos e corretoras vendem títulos de outros bancos. Segundo: se um campo não está na tela, ele não está garantido. Uma oferta sem vencimento ou sem liquidez escrita não está pronta para ser comparada.
Com a ficha pronta, você compara ofertas peça por peça, e não pela taxa sozinha.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗: "renda fixa tem rendimento fixo", "renda fixa não tem risco", "renda fixa é tudo igual, muda só a taxa", "quem me deve é o aplicativo onde eu comprei". Ao lado de cada uma, a resposta curta.

**NARRAÇÃO:**
Quatro crenças erradas.
"Renda fixa tem rendimento fixo." Só no prefixado, e só em reais. No pós-fixado, o rendimento muda com os juros; no híbrido, com a inflação. E o preço de qualquer título muda no caminho, como você viu na aula de juros e preço.
"Renda fixa não tem risco." Tem: o de o emissor não pagar, o de o preço cair se você vender antes, o da inflação comer o ganho. Ela costuma ter menos risco que a bolsa, não risco zero.
"Renda fixa é tudo igual, muda só a taxa." Mudam o devedor, o prazo, o indexador, o fluxo, a liquidez e a garantia. Duas ofertas de cento e dez por cento do CDI podem ser muito diferentes.
"Quem me deve é o aplicativo onde eu comprei." Quem deve é o emissor. O aplicativo só vendeu.

### 7. Com a IA (≈ 50 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "Vou te colar a tela de uma oferta de renda fixa. Diga: quem é o emissor, qual o vencimento, qual o indexador e a taxa, e se é pré, pós ou híbrido. Não recomende nada." Um cartão "confira": "o emissor que ela disse é o nome escrito como emissor na oferta?"; "ela classificou IPCA + x como híbrido?".

**NARRAÇÃO:**
Uma demonstração. Cole na IA o texto da tela de uma oferta e peça as três respostas do básico: quem deve, até quando, como paga, e se é pré, pós ou híbrido. Peça também que ela não recomende nada. Depois confira duas coisas: se o emissor que ela apontou é o que está escrito como emissor, e não o nome do aplicativo; e se ela chamou "IPCA mais" de híbrido.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Monte a ficha de sete linhas (emissor, valor de face, vencimento, indexador, taxa, fluxo, liquidez e garantia) para estas duas ofertas e diga, para cada uma, o que ela trava e o que deixa aberto." Três erros que ganham ✗: "inventou a liquidez, que não estava na tela", "disse que o Tesouro tem FGC", "disse que o prefixado protege da inflação".

**NARRAÇÃO:**
Agora peça a ficha completa de duas ofertas, com o que cada uma trava e deixa aberto. Três erros comuns para pegar. A IA preenche um campo que não estava na tela, como a liquidez, e escreve como se fosse dado. Ela diz que o Tesouro tem garantia do FGC; não tem, a garantia é do próprio governo. E ela diz que o prefixado protege da inflação; ele trava os reais, não o poder de compra.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: renda fixa é emprestar dinheiro. Todo título diz quem deve, até quando e como paga, e se abre em sete peças que você lê na oferta antes de olhar a taxa. Pré, pós e híbrido travam coisas diferentes.
Na próxima aula, a pergunta que separa a promessa do que chega ao seu bolso: quanto sobra depois do imposto e das taxas.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma oferta diz: "LCA Banco Sigma · IPCA + 6,2% · vencimento 2029 · liquidez no vencimento". Quem deve, até quando, como paga, e é pré, pós ou híbrido? *(→ §2, A1)*
2. Você aplica R$ 20.000 por um ano e quer saber hoje, em reais, quanto terá no fim, não importa o que aconteça com os juros e a inflação. Que forma de pagar faz isso, e o que ela deixa aberto? *(→ A2)*
3. Você comprou, pelo aplicativo do seu banco grande, um CDB de um banco pequeno. O banco pequeno quebra. Quem era seu devedor, e o que protege você? *(→ A4, A5; aula 2.8 A1)*

<details><summary>Respostas</summary>

1. Deve o Banco Sigma (emissor); até 2029 (vencimento); paga a inflação (IPCA) mais 6,2% ao ano: **híbrido**. (§2, A1)
2. O **prefixado**: trava o valor em reais no vencimento. Deixa aberto quanto esse dinheiro vai comprar (a inflação) e o preço no caminho, se vender antes. (A2)
3. O devedor era o **banco pequeno**, o emissor; o banco grande só vendeu. Protege você o FGC, até o limite (aula 2.8). (A4, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Abra o aplicativo do seu banco ou corretora (ou o site do Tesouro Direto, na lista de títulos) e escolha três ofertas: um título do Tesouro, um CDB e uma LCI ou LCA (A4).
2. Preencha a ficha de sete linhas de cada uma (A1, A4). Campo que não aparece na tela fica "não informado".
3. Para cada uma, escreva uma linha: em que região do mapa está (A3) e o que a forma de pagar trava e deixa aberto (A2).

Os dados da sua conta não entram no diário: anote só as ofertas públicas.

## Frase-resumo

> **Renda fixa é emprestar dinheiro: todo título diz quem deve, até quando e como paga. Leia o emissor antes da taxa; pré, pós e híbrido travam coisas diferentes.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Renda fixa | investimento em que você empresta dinheiro e a regra de pagamento está no contrato |
| Emissor | quem pega o dinheiro emprestado e deve devolvê-lo (governo, banco, empresa) |
| Título | o papel que registra o empréstimo: quanto, quando e como o emissor paga |
| Credor | quem emprestou; você, quando compra renda fixa |
| Vencimento | a data em que o emissor devolve o dinheiro |
| Valor de face | quanto o título devolve no vencimento (ex.: R$ 1.000 no Prefixado) |
| Indexador | a referência que corrige o dinheiro: Selic, CDI, IPCA ou nenhuma |
| Taxa | o número combinado sobre o indexador (ex.: 112% do CDI; IPCA + 7,49%) |
| Cupom | juros pagos no meio do caminho, a cada seis meses (aula 3.4) |
| Tesouro Direto | programa do governo para vender títulos públicos à pessoa física |
| CDB, LCI, LCA | títulos emitidos por bancos (aula 3.9) |
| Debênture, CRI, CRA | títulos de empresas ou de dívidas cedidas; sem FGC |
