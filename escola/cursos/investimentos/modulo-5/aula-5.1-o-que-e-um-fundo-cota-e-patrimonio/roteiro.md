# Aula 5.1 — O que é um fundo: cota e patrimônio

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Fundos: a estrutura |
| Duração-alvo | ~9,4 min de narração (≈ 1.652 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica o fundo de investimento como um condomínio (uma "vaquinha" organizada, com regras, em que o dinheiro de todos é aplicado junto), diz o que é a cota (uma fração do patrimônio) e o patrimônio líquido (o que o fundo tem menos o que deve), calcula o valor da cota (PL ÷ número de cotas), quantas cotas uma aplicação compra, a fatia do cotista e a parte dele numa distribuição, explica por que a cota sobe e desce todo dia, sabe que o dinheiro do fundo não é do banco nem do gestor e que cota de fundo não tem FGC, e refuta "cota barata é fundo barato". |
| Pré-requisito | Aula 3.1 (renda fixa como empréstimo; a carteira de muitos fundos é feita desses títulos, → aula 3.1 §2); usa a marcação a mercado (→ aula 3.6 §2) e o que o FGC não cobre (→ aula 2.8 A1) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §0 ("Fundo é uma 'vaquinha' organizada…"; "Cota é o seu pedaço da vaquinha. Quem tem 1% das cotas é dono de 1% de tudo o que o fundo tem e recebe 1% do que ele distribui"; conta: fundo com 1.000.000 de cotas, você com 2.000 → 0,2%; distribui R$ 800.000 no mês, R$ 0,80 por cota → R$ 1.600) e banco Q4 (GRADE: "§0 O que é um fundo → 5.1, 5.2 (versão completa)") · **Res. CVM 175, texto consolidado (até a Res. CVM 247/26)**, https://conteudo.cvm.gov.br/cvm_institucional/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid.pdf (lido 2026-12-15): preâmbulo (fundamento nos arts. 1.368-C a 1.368-F do Código Civil); art. 4º ("comunhão de recursos, constituído sob a forma de condomínio de natureza especial, destinado à aplicação em ativos financeiros, bens e direitos"); art. 5º (classes de cotas com "patrimônio segregado"; § 2º "cada patrimônio segregado responde somente por obrigações referentes à respectiva classe"; § 3º classe única; § 5º subclasses diferenciadas só por público-alvo, prazos e taxas); art. 14 (cotas "escriturais, nominativas e correspondem a frações do patrimônio da classe"; § 1º "o valor da cota resulta da divisão do valor do patrimônio líquido da respectiva classe pelo número de cotas"); art. 18 (responsabilidade do cotista limitada ao valor subscrito, se o regulamento prever; se não, responde por patrimônio líquido negativo); art. 19 (na emissão de classe aberta, "valor da cota do dia ou do dia seguinte"); art. 59 (fundos não garantidos pelo administrador, gestor, seguro ou FGC; lido para a aula 2.1); art. 140 (vigência em 2 de outubro de 2023) · **CVM, Dados Abertos, Informe Mensal FII 2026**, https://dados.cvm.gov.br/dados/FII/DOC/INF_MENSAL/DADOS/inf_mensal_fii_2026.zip (arquivo de 12/12/2026, lido 2026-12-15): MXRF11 (Maxi Renda FII, CNPJ 97.521.225/0001-25), referência outubro de 2026, versão 2: patrimônio líquido R$ 5.197.799.914,65; cotas emitidas 567.206.273; valor patrimonial da cota R$ 9,163862; 1.617.116 cotistas (1.616.136 pessoas físicas) · conta "PL ÷ cotas = R$ 9,1639": nossa, confere com o informe · exemplos de aplicação e resgate em fundo aberto: **[exemplo]**, números inventados |
| Caso real | O MXRF11 no informe mensal de outubro de 2026, enviado à CVM: patrimônio líquido de R$ 5,198 bilhões dividido por 567,2 milhões de cotas dá R$ 9,16 por cota, exatamente o valor patrimonial que o próprio informe declara; 1,6 milhão de cotistas dividem esse patrimônio. Fundo citado como caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M6 o §0 inteiro na versão completa (definição, cota, fatia, conta do provento; gestor, administrador, assembleia e regulamento só citados aqui, ensinados em 5.2 e 5.5) e a pergunta Q4 do banco. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um galpão enorme, uma carteira de títulos do Tesouro, um prédio de escritórios. Na frente de cada um, uma moeda de R$ 100. Pergunta: "dá para ser dono de um pedaço disso com R$ 100?".

**NARRAÇÃO:**
Com cem reais você não compra um galpão, nem uma carteira com cinquenta títulos diferentes, nem paga um profissional para cuidar disso o dia inteiro. Mas um milhão de pessoas com cem reais cada uma compram. Essa é a ideia do fundo de investimento. Esta aula mostra o que você tem de fato na mão quando entra num: uma cota.

### 2. O conceito: o fundo, a cota e o patrimônio (≈ 1 min 50 s)

**TELA:** uma "vaquinha": muitas setas de dinheiro entrando num cofre com o rótulo "fundo". Do cofre saem setas para "títulos", "ações", "imóveis". Depois o cofre é cortado em fatias iguais, cada uma com o rótulo "cota". Fórmula grande: "valor da cota = patrimônio líquido ÷ número de cotas". Rodapé: "Res. CVM 175, arts. 4º e 14".

**NARRAÇÃO:**
Um **fundo de investimento** é uma vaquinha organizada. Muitas pessoas juntam dinheiro, e esse dinheiro é aplicado junto, por profissionais, seguindo regras escritas. A regra da CVM, a Resolução cento e setenta e cinco, define o fundo como uma comunhão de recursos, na forma de um **condomínio**. É como um condomínio de prédio: ninguém é dono de um apartamento específico; todos são donos juntos.
A sua parte nesse condomínio se chama **cota**. A cota é uma fração do fundo. Quem tem um por cento das cotas é dono de um por cento de tudo o que o fundo tem.
E o que o fundo tem? Somando tudo o que ele possui, títulos, ações, imóveis, dinheiro em caixa, e tirando o que ele deve, como taxas a pagar, sobra o **patrimônio líquido**, que o mercado chama de PL.
Daí vem a conta mais importante da aula. O **valor da cota** é o patrimônio líquido dividido pelo número de cotas. Se o fundo vale um milhão de reais e tem quinhentas mil cotas, cada cota vale dois reais.
Quem entra compra cotas por esse valor. Quem sai, conforme o tipo de fundo, recebe por esse valor ou vende a cota para outra pessoa. E, como o que o fundo tem muda de preço todo dia, o valor da cota também muda todo dia.

### 3. Exemplo real: um fundo de cinco bilhões, em cotas (≈ 1 min 20 s)

**TELA:** o informe mensal de um fundo imobiliário, outubro de 2026, com três campos destacados: "patrimônio líquido: R$ 5.197.799.914,65", "cotas emitidas: 567.206.273", "valor patrimonial da cota: R$ 9,163862". Embaixo, a conta animada: "5.197.799.914,65 ÷ 567.206.273 = 9,1639 ✓". Ao lado: "total de cotistas: 1.617.116". Rodapé: "CVM, Dados Abertos, informe mensal do MXRF11, out/2026 · caso de estudo, não recomendação".

**NARRAÇÃO:**
Todo fundo manda à CVM, todo mês, um informe com os números principais. Olhe o de um fundo imobiliário grande, o MXRF onze, em outubro de 2026.
Patrimônio líquido: cinco bilhões, cento e noventa e sete milhões de reais. Cotas emitidas: quinhentos e sessenta e sete milhões. Divida um pelo outro: nove reais e dezesseis centavos por cota. É exatamente o **valor patrimonial da cota** que o próprio informe declara.
E quem divide esse patrimônio? Um milhão, seiscentos e dezessete mil cotistas, quase todos pessoas físicas. Cada um tem uma fração do mesmo bolo, do tamanho das cotas que comprou.
A conta que você acabou de fazer é a mesma para qualquer fundo: de renda fixa, de ações ou imobiliário.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "acesso a uma carteira grande e diversificada", "gestão profissional", "pouco dinheiro para entrar". Do outro: "você não escolhe cada ativo", "paga taxas (aula 5.3)", "o valor da cota oscila", "sem FGC (aula 2.8)".

**NARRAÇÃO:**
Com o fundo, você ganha acesso a uma carteira grande, com pouco dinheiro, e alguém cuidando dela. Em troca, você não escolhe cada ativo, paga por esse cuidado, e aceita que o valor da cota oscile com o que o fundo tem. E cota de fundo não tem a garantia do FGC, como você viu no módulo dois.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de olhar quanto o fundo rendeu, pergunte: o que tem dentro dele?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de olhar quanto um fundo rendeu, pergunte o que tem dentro dele. A cota é só o espelho da carteira. Quem entende a carteira entende a cota.

### 6. Aprofundando (≈ 5 min 10 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o condomínio por dentro", "A2 · a conta da cota, passo a passo", "A3 · a sua fatia e o que chega até você", "A4 · por que a cota sobe e desce", "A5 · de quem é o dinheiro, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o fundo é um condomínio, a cota é uma fração dele, e o valor da cota é o patrimônio líquido dividido pelo número de cotas. Agora, cinco partes: o condomínio por dentro, a conta da cota com aplicação e resgate, a sua fatia, por que a cota se mexe, e de quem é o dinheiro, com as crenças erradas.

#### A1 — O condomínio por dentro

**TELA:** um prédio com três andares. Placa na porta: "Fundo de Investimento". Cada andar é uma "classe", com cofre próprio e um cadeado: "patrimônio segregado". Dentro de uma classe, duas portas: "subclasse A: taxa 1,0%" e "subclasse B: taxa 0,5%, aplicação mínima maior". Rodapé: "Res. CVM 175, art. 5º · vigente desde 02/10/2023".

**NARRAÇÃO:**
O fundo não é uma empresa. Não tem dono controlador nem lucro próprio. É um **condomínio de natureza especial**, previsto no Código Civil e regulado pela CVM. A regra atual, a Resolução cento e setenta e cinco, vale desde outubro de 2023.
Ela trouxe uma novidade: um fundo pode ter várias **classes** de cotas. Cada classe tem a sua própria carteira e o seu próprio cofre, que a regra chama de **patrimônio segregado**: as dívidas de uma classe só podem ser cobradas do cofre dela, nunca do cofre da classe vizinha. A maioria dos fundos tem uma classe só.
Dentro de uma classe ainda pode haver **subclasses**, que só podem ser diferentes em três coisas: o público que pode entrar, os prazos de aplicação e resgate, e as taxas. A carteira é a mesma.
Uma consequência prática: quando você procura um fundo, às vezes encontra o fundo e a classe com registros separados. A aula de onde achar um fundo volta a isso.

#### A2 — A conta da cota, passo a passo

**TELA:** um fundo inventado, marcado "[exemplo]". "Ativos: R$ 51.300.000 (títulos R$ 49.000.000 + caixa R$ 2.300.000)". "Obrigações: R$ 300.000 (taxas e despesas a pagar)". "PL = 51.300.000 − 300.000 = R$ 51.000.000". "Cotas: 20.000.000 → cota = R$ 2,55". Depois: "você aplica R$ 1.020 → 1.020 ÷ 2,55 = 400 cotas". "Um ano depois, cota a R$ 2,80 → 400 × 2,80 = R$ 1.120 · rentabilidade da cota: 2,80 ÷ 2,55 − 1 = 9,8%".

**NARRAÇÃO:**
Agora a conta completa, num fundo inventado.
Primeiro, o patrimônio líquido. O fundo tem quarenta e nove milhões em títulos e dois milhões e trezentos mil em caixa: cinquenta e um milhões e trezentos mil em **ativos**. Deve trezentos mil em taxas e despesas a pagar. O PL é a diferença: cinquenta e um milhões.
Com vinte milhões de cotas, cada cota vale dois reais e cinquenta e cinco centavos.
Segundo, a aplicação. Num fundo em que você aplica direto no fundo, o seu dinheiro vira cotas pelo valor da cota do dia, ou do dia seguinte, conforme o regulamento. Mil e vinte reais divididos por dois e cinquenta e cinco: quatrocentas cotas. Repare: o fundo emitiu cotas novas para você, e o patrimônio cresceu junto. O valor de cada cota não mudou por causa da sua entrada.
Terceiro, o resultado. Um ano depois, a cota está em dois e oitenta. As suas quatrocentas cotas valem mil cento e vinte reais. A **rentabilidade** é a variação da cota: dois e oitenta dividido por dois e cinquenta e cinco, menos um, nove vírgula oito por cento. É assim que todo fundo informa quanto rendeu: pela cota, já descontadas as despesas do fundo.

#### A3 — A sua fatia e o que chega até você

**TELA:** a conta do caderno. "Fundo: 1.000.000 de cotas · você: 2.000 cotas → fatia = 2.000 ÷ 1.000.000 = 0,2%". "O fundo distribui R$ 800.000 no mês → R$ 0,80 por cota". "Você recebe: 2.000 × R$ 0,80 = R$ 1.600 (ou 0,2% × R$ 800.000 = R$ 1.600)". Uma etiqueta: "por cota × suas cotas = total do fundo × sua fatia". Rodapé: "nem todo fundo distribui: muitos reinvestem tudo na cota".

**NARRAÇÃO:**
A sua **fatia** é o número de cotas que você tem dividido pelo total de cotas do fundo. Um fundo com um milhão de cotas, e você com duas mil: zero vírgula dois por cento.
Alguns fundos, como os imobiliários, **distribuem** parte do que ganham aos cotistas. A distribuição é anunciada em reais por cota. Se o fundo distribui oitocentos mil reais no mês, são oitenta centavos por cota, e você recebe duas mil vezes oitenta centavos: mil e seiscentos reais. Dá o mesmo que a sua fatia vezes o total distribuído.
Cuidado com a mistura: o valor **por cota** se multiplica pelas suas cotas; a **fatia** se multiplica pelo total do fundo. Multiplicar a fatia pelo valor por cota dá um número sem sentido.
E nem todo fundo distribui. A maioria dos fundos de renda fixa e de ações reinveste tudo, e o seu ganho aparece só na cota.

#### A4 — Por que a cota sobe e desce

**TELA:** um gráfico do valor da cota, dia a dia, com pequenas ondas. Três setas explicando: "↑ juros e dividendos que a carteira recebe", "↕ preço dos ativos no mercado (marcação a mercado, aula 3.6)", "↓ taxas e despesas descontadas todo dia". Uma nota: "aplicações e resgates mudam o PL e o número de cotas juntos: não mexem no valor da cota".

**NARRAÇÃO:**
O valor da cota muda todo dia por três motivos.
Sobe com o que a carteira rende: os juros dos títulos, os dividendos das ações, os aluguéis.
Sobe ou desce com o preço dos ativos. O fundo avalia o que tem pelo preço do dia, a mesma **marcação a mercado** que você viu no Tesouro. Se os juros sobem e os títulos caem de preço, a cota cai, mesmo que nenhum título tenha dado calote.
E desce um pouco, todo dia, com as taxas e despesas do fundo, que saem do patrimônio.
O que **não** mexe no valor da cota é a entrada e a saída de cotistas: quando alguém aplica, entram dinheiro e cotas na mesma proporção; quando alguém resgata, saem os dois.

#### A5 — De quem é o dinheiro, e as crenças erradas

**TELA:** o cofre do fundo separado do prédio do "banco" e do escritório do "gestor" por uma parede grossa. Etiquetas: "o patrimônio é do condomínio, não do banco nem do gestor", "responsabilidade limitada: 'RL' no nome (art. 18)", "sem FGC (aula 2.8)". Depois, três frases que ganham ✗: "cota barata = fundo barato", "o fundo é do banco que vende", "fundo é renda fixa".

**NARRAÇÃO:**
De quem é o dinheiro? Do condomínio, ou seja, dos cotistas. O banco que vende o fundo e a empresa que o administra prestam serviço a ele; o patrimônio não é deles. Raciocínio nosso, a partir da regra: é essa separação que protege você se um desses prestadores tiver problemas.
Outra proteção: o regulamento pode limitar a responsabilidade do cotista ao que ele investiu. Quando limita, o nome do fundo traz "responsabilidade limitada", como no fundo do exemplo real. Quando não limita, se o patrimônio ficar negativo, os cotistas podem ter de cobrir a diferença.
Agora, as crenças erradas.
"Cota barata é fundo barato." Não. Um fundo com cota de um real e outro com cota de mil reais podem ter a mesma carteira; muda só em quantas fatias o bolo foi cortado. Comprar mais cotas baratas não é comprar mais fundo.
"O fundo é do banco que me vendeu." O banco distribui; o dinheiro é dos cotistas, e o banco não garante nada. O FGC também não.
"Fundo é renda fixa." Fundo é só a embalagem. O que manda é o que tem dentro: pode ser títulos públicos, ações ou imóveis.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: entender o fundo e conferir o valor da cota. Depois, o aprofundamento: a conta de aplicação, da fatia e da distribuição.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique, para quem nunca investiu, o que é um fundo de investimento, o que é a cota e como se calcula o valor da cota. Depois, confira: PL de R$ 5.197.799.914,65 e 567.206.273 cotas. Quanto vale a cota?" A resposta aparece. Marcas: "condomínio, fração do patrimônio ✓"; "valor da cota = PL ÷ cotas ✓"; "9,16 ✓"; "'o fundo é garantido pelo banco' ✗". Lista "confira": "1 · a definição fala de condomínio e cota?"; "2 · refaça a divisão na calculadora"; "3 · apareceu alguma garantia que não existe?".

**NARRAÇÃO:**
Peça à IA a explicação para iniciante e dê a ela os números do informe do exemplo real.
Confira três pontos. A definição fala de condomínio, cota e patrimônio? A divisão bate com a sua calculadora, nove e dezesseis? E a resposta inventou alguma garantia? Assistentes de IA às vezes dizem que o fundo é "garantido" pelo banco ou pelo FGC. Não é.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Um fundo tem ativos de R$ 80 milhões e deve R$ 1,2 milhão; tem 31,52 milhões de cotas. Qual o valor da cota? Quantas cotas compro com R$ 5.000?" Confira: "PL = ativos − obrigações ✓; usou os ativos sem descontar ✗". "2 · Tenho 3.000 cotas de um fundo com 6.000.000 de cotas, que distribui R$ 0,72 por cota. Quanto recebo e qual a minha fatia?" Confira: "R$ 2.160 e 0,05% ✓; fatia × valor por cota ✗". "3 · Por que a cota do meu fundo caiu se nenhum título deu calote?" Confira: "marcação a mercado e despesas ✓; 'erro do sistema' ✗".

**NARRAÇÃO:**
Três pedidos do aprofundamento, com números novos.
Primeiro, o valor da cota a partir de ativos e obrigações, e quantas cotas cabem numa aplicação. Confira se a IA tirou as obrigações antes de dividir; é comum ela usar o total de ativos como se fosse o patrimônio líquido.
Segundo, a fatia e a distribuição. O erro típico é multiplicar a fatia pelo valor por cota. Refaça: valor por cota vezes as suas cotas.
Terceiro, pergunte por que a cota caiu sem calote. A resposta certa passa pela marcação a mercado e pelas despesas. Se ela falar em erro ou em "o fundo perdeu dinheiro de alguém", desconfie.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: um fundo é um condomínio em que o dinheiro de todos é aplicado junto; a cota é a sua fração, e vale o patrimônio líquido dividido pelo número de cotas. Ela sobe e desce com a carteira, e o dinheiro é dos cotistas, sem garantia do banco nem do FGC.
Na próxima aula, quem cuida desse condomínio: administrador, gestor, custodiante, auditor e você, o cotista.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um fundo tem R$ 36.400.000 em ativos, deve R$ 400.000 e tem 12.000.000 de cotas. Quanto vale a cota, e quantas cotas você compra com R$ 2.400? *(→ §2, A2)*
2. O fundo A tem cota de R$ 1,10 e o fundo B, de R$ 1.100. Um amigo diz que A é "mais barato, dá para comprar mais". O que você responde? *(→ A5)*
3. A cota do seu fundo de renda fixa caiu 0,4% num dia em que nenhum título da carteira deu calote. O que pode ter acontecido? *(→ A4)*

<details><summary>Respostas</summary>

1. PL = 36.400.000 − 400.000 = 36.000.000; cota = 36.000.000 ÷ 12.000.000 = **R$ 3,00**; R$ 2.400 ÷ 3,00 = **800 cotas**. (§2, A2)
2. O valor da cota só diz em quantas fatias o patrimônio foi dividido; mais cotas baratas não são "mais fundo". O que importa é a carteira, os custos e o risco. (A5)
3. Marcação a mercado: os juros subiram e os títulos caíram de preço; além das despesas do dia. A queda não é calote. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

1. Pegue os três números do exemplo real (PL, cotas, valor da cota) e refaça a divisão. Ela bate? (§3)
2. Monte o fundo inventado da parte A2 numa planilha: ativos, obrigações, PL, cotas, valor da cota; lance uma aplicação de R$ 3.570 e diga quantas cotas ela compra. Depois mude a cota para R$ 2,70 e calcule quanto vale a sua posição e a rentabilidade (A2).
3. Escreva, em duas linhas, de quem é o dinheiro do fundo e por que ele não tem FGC (A5).

## Frase-resumo

> **Um fundo é um condomínio em que o dinheiro de todos é aplicado junto; a cota é a sua fração e vale o patrimônio líquido dividido pelo número de cotas, subindo e descendo com a carteira, sem garantia do banco nem do FGC.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Fundo de investimento | condomínio em que o dinheiro de muitas pessoas é aplicado junto, por profissionais, sob regras da CVM |
| Condomínio de natureza especial | a forma jurídica do fundo: todos são donos juntos, sem dono controlador |
| Cota | fração do patrimônio do fundo (ou da classe) |
| Cotista | quem tem cotas |
| Patrimônio líquido (PL) | tudo o que o fundo tem menos o que ele deve |
| Valor da cota | PL ÷ número de cotas |
| Classe de cotas | parte do fundo com carteira e cofre próprios (patrimônio segregado) |
| Subclasse | divisão de uma classe que só muda público, prazos ou taxas |
| Patrimônio segregado | o cofre de cada classe responde só pelas dívidas dela |
| Responsabilidade limitada | o cotista não responde além do que investiu (está no nome do fundo) |
| Rentabilidade da cota | variação do valor da cota no período |
| Distribuição | parte do resultado paga em dinheiro aos cotistas, em R$ por cota |
| Fatia | suas cotas ÷ total de cotas |
