# Aula 4.1 — A bolsa: mercado primário × secundário

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Como o mercado funciona |
| Duração-alvo | ~10,9 min de narração (≈ 1905 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica o que a B3 faz (ambiente de negociação, liquidação, depósito dos ativos), diferencia comprar de quem emite (mercado primário, numa oferta pública) de comprar de outro investidor (mercado secundário, na bolsa), diz para onde vai o dinheiro em cada caso, reconhece que o preço do secundário nasce do encontro de compradores e vendedores, diferencia bolsa de balcão e situa o Tesouro Direto nesse mapa. |
| Pré-requisito | Aula 2.1 (a B3 e as corretoras no mapa do sistema, → aula 2.1 A4; a CVM e os valores mobiliários, → aula 2.1 A3); usa juros sobem, preço cai (→ aula 2.4 §2) e o Tesouro Direto da aula de reserva (→ aula 0.4 A2) |
| Fontes (internas, não narradas) | **CVM, *Guia CVM do Investidor — Como funciona a bolsa*, 1ª ed., out/2020**, https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/guias/guia-cvm-como-funciona-a-bolsa.pdf (lido 2026-12-15): a bolsa "funciona como um mercado secundário, um 'ponto de encontro' de investidores interessados em comprar ou vender esses ativos"; pregão viva-voz extinto "a partir de 2005 na Bovespa e de 2009 na BM&F"; ambientes de bolsa administrados por entidades autorizadas pela CVM, "até a data de edição desta publicação, apenas uma instituição, a B3"; sistema PUMA; "os investidores não participam diretamente da bolsa"; liquidação pela Clearing da B3; Central Depositária da B3 · **CVM, Portal do Investidor, "Como funciona a bolsa"**, https://www.gov.br/investidor/pt-br/investir/como-investir/como-funciona-a-bolsa (lido 2026-12-15): "dois momentos" para negociar: a oferta pública e o mercado secundário · **CVM, Portal do Investidor, "Ofertas públicas de distribuição"**, https://www.gov.br/investidor/pt-br/investir/como-investir/ofertas-publicas-de-distribuicao (lido 2026-12-15): oferta pública = "processo de colocação, junto ao público" · **CVM, notícia "CVM edita norma sobre ofertas públicas", 13/07/2022**, https://www.gov.br/cvm/pt-br/assuntos/noticias/2022/cvm-edita-norma-sobre-ofertas-publicas (lido 2026-12-15): Res. CVM 160 "substitui as Instruções CVM 400 e 476", regra geral para ofertas "de distribuição primária ou secundária"; vigor em 2/1/2023; prospecto mais sucinto; **lâmina** "de caráter introdutório e padronizado" · **B3, notícia "Cotas do FII SIG Cap começam a ser negociadas na B3", 26/10/2022**, https://www.b3.com.br/pt_br/noticias/cotas-do-fii-sig-cap-comecam-a-ser-negociadas-na-b3.htm (lido 2026-12-15; já citada no caderno M6 §7): SIGR11, 389.395 cotas admitidas, R$ 100,00 por cota na oferta, 338.080 livres na hora, 51.315 liberadas após 90 dias, lote-padrão de uma cota, cotação "R$ por unidade", fundo que aplica principalmente em CRI; 389.395 × R$ 100 ≈ R$ 38,9 milhões **[conta nossa]** · aula 2.1 A3 e A4 · aula 0.4 A2 (Tesouro Direto: o Tesouro recompra; D+0 até 13h) · código terminado em 11 como costume dos FIIs e de outros ativos: **[análise]**, sem norma lida |
| Caso real | O SIGR11 (caso de estudo, não recomendação): na oferta, cotas a R$ 100,00 vendidas pelo próprio fundo, cerca de R$ 38,9 milhões que entraram no caixa dele; a partir de 26/10/2022, as mesmas cotas trocam de mão na B3 entre investidores, a preço livre, e o fundo não recebe mais nada dessas trocas. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, "a escrever" na GRADE (C-Pro I 1.12, CFA IF). Emissão de cotas de FII e direito de preferência ficam para a aula 6.8 (só mencionados); preço × valor da empresa, para o módulo 12. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um celular com o aplicativo de uma corretora. Um dedo toca em "comprar 10 cotas". Uma seta com R$ sai do celular e pára diante de duas portas: "o fundo?" e "outra pessoa?". Legenda: "para onde vai o seu dinheiro?".

**NARRAÇÃO:**
Você compra dez cotas de um fundo imobiliário pelo aplicativo. Pergunta simples: o seu dinheiro foi para o fundo? Na maioria das vezes, não. Foi para outra pessoa, que vendeu as cotas dela para você. Entender quando o dinheiro vai para quem emitiu e quando vai para outro investidor é o primeiro passo para entender a bolsa.

### 2. O conceito: dois mercados (≈ 1 min 45 s)

**TELA:** duas cenas lado a lado. À esquerda, "MERCADO PRIMÁRIO · você compra de quem emite": uma empresa ou um fundo com uma placa "oferta pública"; as setas de R$ entram no caixa do emissor; as cotas novas saem dele. À direita, "MERCADO SECUNDÁRIO · você compra de outro investidor": duas pessoas, uma vendendo e outra comprando, e no meio um balcão com o rótulo "B3 · o ponto de encontro". O emissor fica de fora, olhando. Rodapé: "CVM, Guia Como funciona a bolsa (2020)".

**NARRAÇÃO:**
Um ativo, como uma ação ou uma cota de fundo, é negociado em dois momentos, e a CVM descreve assim.
O primeiro é o **mercado primário**. É quando quem emite o ativo, uma empresa ou um fundo, vende ativos **novos** ao público para levantar dinheiro. Isso se chama **oferta pública**. Nela, o seu dinheiro vai para o caixa de quem emitiu. É assim que uma empresa capta para crescer e um fundo imobiliário capta para comprar imóveis.
O segundo é o **mercado secundário**. Depois da oferta, os ativos passam a ser negociados entre investidores, e quem já tem vende para quem quer comprar. O lugar onde esse encontro acontece é a **bolsa**. No Brasil, é a **B3**, que você conheceu no mapa do sistema financeiro. Aqui, o dinheiro vai do comprador para o vendedor. A empresa ou o fundo não recebe nada.
E o preço? No primário, quem emite propõe o preço da oferta. No secundário, o preço nasce do encontro entre quem quer comprar e quem quer vender, a cada negócio. Se mais gente quer comprar, o preço sobe; se mais gente quer vender, cai.
Quase tudo o que você vai fazer no aplicativo da corretora acontece no secundário. Por isso, quando uma cota sobe ou cai na tela, quem ganha ou perde é o investidor, não o fundo.

### 3. Exemplo real: um fundo imobiliário nos dois mercados (≈ 1 min 20 s)

**TELA:** uma linha do tempo com o SIGR11, marcado "caso de estudo, não recomendação". Primeiro trecho, "oferta pública": "cotas vendidas pelo próprio fundo a R$ 100,00"; "389.395 cotas"; "≈ R$ 38,9 milhões para o caixa do fundo [conta nossa]". Depois, um marco: "26/10/2022 · começa a negociação na B3 · lote-padrão: 1 cota · cotação em R$ por cota". Segundo trecho, "bolsa": setas de R$ entre investidores; o preço oscila acima e abaixo de R$ 100; o fundo, de lado, com o rótulo "não recebe nada". Um detalhe: "51.315 cotas só liberadas após 90 dias". Rodapé: "B3, notícia de 26/10/2022".

**NARRAÇÃO:**
Um caso público, como estudo, nunca como recomendação.
Em 2022, um fundo imobiliário chamado SIG Capital Recebíveis Pulverizados, código SIGR onze, fez uma oferta pública. Cada cota custava cem reais, e foram trezentas e oitenta e nove mil cotas. Isso dá cerca de trinta e oito milhões e novecentos mil reais, que entraram no caixa do fundo para ele investir. Esse foi o mercado primário.
Em vinte e seis de outubro de 2022, a B3 anunciou que as cotas começavam a ser negociadas na bolsa, uma cota de cada vez, com preço em reais por cota. A partir daí, quem comprou na oferta pode vender a quem não comprou. O preço deixa de ser os cem reais da oferta e passa a ser o que comprador e vendedor aceitarem naquele dia. E o fundo não recebe nada dessas trocas: o caixa dele continua sendo o que captou na oferta.
Um detalhe do mesmo aviso: parte das cotas, cinquenta e uma mil, só podia ser vendida depois de noventa dias. Até no secundário pode haver regra de espera.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois pratos de balança. "Primário: preço definido pela oferta · mas espera, regras de reserva e às vezes trava de venda". "Secundário: entra e sai em qualquer pregão · mas o preço é o do dia, e pode estar abaixo do que você pagou".

**NARRAÇÃO:**
No primário, você compra pelo preço da oferta, mas precisa esperar o prazo dela e, às vezes, fica com o ativo travado por um tempo. No secundário, você compra e vende em qualquer dia de negociação, mas o preço é o do dia. A bolsa dá a porta de saída; não dá o preço que você gostaria. É a liquidez no tempo e no preço que você viu no módulo dois, agora com nome de mercado.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de comprar, pergunte: estou comprando de quem emite ou de outro investidor? e a que preço?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de qualquer compra, pergunte se você está comprando de quem emite ou de outro investidor. Numa oferta, leia a lâmina. Na bolsa, lembre que o preço é o que alguém aceitou pagar hoje, nada além disso.

### 6. Aprofundando (≈ 5 min 20 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o que a B3 faz", "A2 · o mercado primário por dentro", "A3 · o mercado secundário por dentro", "A4 · bolsa, balcão e o Tesouro Direto", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: no primário você compra de quem emite e o dinheiro vai para ele; no secundário você compra de outro investidor, na bolsa, e o preço nasce do encontro. Agora, cinco partes: o que a B3 faz de verdade, como é uma oferta pública, como funciona o secundário, a diferença entre bolsa e balcão, com o Tesouro Direto nesse mapa, e as crenças erradas.

#### A1 — O que a B3 faz

**TELA:** a B3 em três blocos encadeados. "1 · negociação: o sistema eletrônico onde as ordens se encontram (desde 2005 em ações; sem pregão de viva-voz)"; "2 · liquidação: entrega o ativo ao comprador e o dinheiro ao vendedor (aula 4.2)"; "3 · depósito: a Central Depositária guarda o registro de quem é dono de quê (aula 4.2)". Ao lado, outros serviços que você já viu: "apura o CDI (aula 2.3)", "registra o Tesouro Direto (aula 2.1 A4)". Um cadeado: "você não entra na bolsa sozinho: entra por uma corretora". Rodapé: "CVM, Guia Como funciona a bolsa (2020)".

**NARRAÇÃO:**
A B3 faz três coisas em sequência, e as três aparecem neste módulo.
A primeira é a **negociação**. É um sistema eletrônico onde as ordens de compra e de venda de todas as corretoras se encontram. Até os anos dois mil, havia pregão de viva-voz, com operadores gritando no salão; a CVM registra que ele acabou em 2005 no mercado de ações. Hoje é tudo eletrônico.
A segunda é a **liquidação**: depois que um negócio fecha, a B3 garante que o ativo chegue ao comprador e o dinheiro, ao vendedor. A terceira é o **depósito**: um registro central de quem é dono de cada ação e de cada cota. Essas duas são a próxima aula.
Um detalhe importante: você não entra na bolsa sozinho. Só participantes autorizados, como corretoras e distribuidoras, enviam ordens ao sistema da bolsa. Você fala com a corretora, e a corretora fala com a bolsa.
E, quando a CVM publicou o guia dela, em 2020, a B3 era a única instituição autorizada a administrar uma bolsa no Brasil. Por isso, neste curso, "a bolsa" e "a B3" são a mesma coisa.

#### A2 — O mercado primário por dentro

**TELA:** um funil de oferta pública: "quem emite decide captar" → "registro ou rito na CVM (Res. CVM 160, em vigor desde 02/01/2023)" → "documentos: lâmina (resumo padronizado) e prospecto (o documento completo)" → "período de reserva" → "as cotas ou ações novas são entregues" → "começa a negociação na bolsa". Três exemplos: "IPO: a primeira oferta de ações de uma empresa"; "oferta de uma empresa que já tem ações na bolsa"; "emissão de cotas de um fundo imobiliário (módulo 6)".

**NARRAÇÃO:**
Uma oferta pública segue uma regra da CVM, hoje a Resolução cento e sessenta, que vale desde janeiro de 2023 e substituiu as normas antigas.
O caminho é este. Quem emite decide captar dinheiro. A oferta passa pela CVM, que registra ou acompanha, conforme o tipo. Saem dois documentos. A **lâmina**, criada por essa norma, é um resumo padronizado, para o investidor comparar ofertas rápido. O **prospecto** é o documento completo, com o emissor, o uso do dinheiro e os riscos. Há um período de reserva, em que você diz quanto quer, as cotas ou ações novas são entregues, e só então começa a negociação na bolsa.
Três formas comuns. O **IPO**, a primeira oferta de ações de uma empresa. A oferta de uma empresa que já está na bolsa e quer mais dinheiro. E a emissão de cotas novas de um fundo imobiliário, que tem regras próprias para quem já é cotista e ganha aula no módulo seis.
Repare: a CVM registrar a oferta não quer dizer que ela seja boa. Quer dizer que os documentos exigidos existem. Você já viu essa ideia: regulado não é garantido.

#### A3 — O mercado secundário por dentro

**TELA:** dois investidores, Ana e Beto, marcados "[exemplo]". Ana tem 10 cotas compradas a R$ 100; Beto quer comprar. O negócio sai a R$ 92. Setas: "R$ 920 de Beto para Ana"; "10 cotas de Ana para Beto"; o fundo, fora da cena, com o rótulo "caixa do fundo: igual". Depois, o código de negociação: "SIGR11 · 4 letras + número"; uma nota "muitos fundos imobiliários terminam em 11, mas outros ativos também; o código sozinho não diz o tipo [análise]". Um gráfico pequeno de preço com setas "mais compradores → sobe", "mais vendedores → cai".

**NARRAÇÃO:**
No secundário, cada negócio tem um comprador e um vendedor, e o ativo só muda de dono.
Um exemplo inventado. A Ana comprou dez cotas a cem reais na oferta. Meses depois, ela vende ao Beto, que paga noventa e dois por cota. A Ana recebe novecentos e vinte reais e realiza uma perda de oitenta. O Beto vira cotista. E o fundo? O caixa dele não muda nada, nem um centavo.
É por isso que o preço no secundário diz o que **os investidores** acham que o ativo vale naquele dia, e não o que o fundo recebeu. Esse preço reage a muita coisa. Você já viu uma delas no módulo dois: quando os juros sobem, o preço de quem paga uma renda cai, porque a alternativa ficou melhor.
Cada ativo tem um **código de negociação**, quatro letras e um número. Muitos fundos imobiliários terminam em onze, como o do exemplo, mas outros ativos também usam esse número. O código identifica o ativo; o tipo, você confirma no documento dele.

#### A4 — Bolsa, balcão e o Tesouro Direto

**TELA:** três trilhas. "BOLSA: ordens de todos num livro único; preço público a cada negócio (ações, cotas de FII, ETFs)". "BALCÃO: a negociação é entre a instituição e você, ou entre duas partes; a B3 pode registrar, mas não há um livro único (CDB, LCI, LCA, debêntures)". "TESOURO DIRETO: você compra do Tesouro e vende de volta ao Tesouro, que recompra todo dia útil; a B3 registra e guarda (aula 0.4 A2)".

**NARRAÇÃO:**
Nem tudo o que você compra pelo aplicativo da corretora passa pela bolsa.
Na **bolsa**, as ordens de todos os investidores se encontram num único lugar, e o preço de cada negócio é público. É o caso das ações e das cotas de fundos imobiliários.
No **mercado de balcão**, a negociação é entre a instituição e você, ou entre duas partes, sem esse encontro geral. Um CDB, por exemplo: você compra do banco emissor, e na maioria das vezes devolve para ele mesmo. A B3 pode registrar o título, mas não há um livro de ofertas aberto a todos.
E o **Tesouro Direto** tem um desenho próprio. Você compra do Tesouro e, quando quer sair, vende de volta ao próprio Tesouro, que recompra em todo dia útil. É por isso que, na aula de reserva, o resgate do Tesouro Selic caía no mesmo dia. A B3 registra e guarda os títulos, mas o comprador e o vendedor do outro lado são sempre o Tesouro.
Guardar essa diferença evita uma confusão: a regra de preço, de horário e de custo da bolsa não é a mesma do Tesouro nem do CDB.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗: "quando a ação sobe, a empresa ganha dinheiro"; "comprei na bolsa, então o fundo recebeu meu dinheiro"; "o preço da oferta é o preço justo para sempre"; "registrado na CVM = oferta boa". Ao lado da primeira, a cena da Ana e do Beto.

**NARRAÇÃO:**
Quatro crenças erradas.
"Quando a ação sobe, a empresa ganha dinheiro." Não diretamente. No secundário, o dinheiro passa de um investidor para outro. A empresa só recebe quando faz uma oferta. Um preço alto pode ajudar numa oferta futura, mas a alta em si não entra no caixa dela.
"Comprei na bolsa, então o fundo recebeu o meu dinheiro." Recebeu quem vendeu para você.
"O preço da oferta é o preço justo." É o preço daquele momento. No dia seguinte, o mercado pode pagar mais ou menos, como no exemplo da Ana.
"Se a CVM registrou a oferta, ela é boa." O registro diz que os documentos existem e foram entregues. Julgar se o investimento é bom é com você, e é para isso que o curso existe.

### 7. Com a IA (≈ 1 min 55 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas no topo: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, a mesma aula com um assistente de IA ao lado. Primeiro o básico: o que pedir e o que conferir na resposta. Depois, as partes do aprofundamento, feitas com a IA, e os erros que ela comete nesse nível.

#### IA1 — o básico com a IA

**TELA:** a pergunta digitada: "Comprei 10 cotas do SIGR11 hoje pelo app da corretora. Isso foi mercado primário ou secundário? Para quem foi o meu dinheiro?". A resposta aparece, e três trechos ganham marca-texto: "secundário" ✓, "o dinheiro foi para o investidor que vendeu" ✓, e um trecho "o fundo usa esse dinheiro para comprar mais ativos" ✗. Ao lado, a lista "confira": "1 · ela disse de quem você comprou?"; "2 · disse para onde foi o dinheiro?"; "3 · misturou primário com secundário em algum trecho?".

**NARRAÇÃO:**
Comece descrevendo a operação com as suas palavras, e peça duas coisas: em que mercado ela aconteceu e para onde foi o dinheiro.
Na resposta, confira três pontos. Se ela disse de quem você comprou. Se disse para onde foi o dinheiro. E se, em algum trecho, ela misturou os dois mercados. Esse é o erro mais comum: a resposta acerta que foi secundário e, duas linhas depois, diz que o fundo vai usar o seu dinheiro para comprar ativos. Não vai. Quem recebeu foi quem vendeu. Se a resposta se contradiz, mostre a contradição e peça para refazer.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos em sequência, cada um com o "confira" ao lado. "1 · Explique o caminho de uma oferta pública e cite a norma da CVM em vigor." Confira: "Res. CVM 160, em vigor desde 02/01/2023 ✓; se citar a Instrução 400 como atual ✗". "2 · Classifique em bolsa, balcão ou Tesouro Direto: cota de FII, CDB, LCA, Tesouro IPCA+, ação." Confira: "CDB e LCA no balcão ✓; 'CDB é negociado na bolsa' ✗; Tesouro: compra e venda com o próprio Tesouro ✓". "3 · Uma ação subiu 20% no mês. Quanto disso entrou no caixa da empresa?" Confira: "nada, se não houve oferta ✓; 'a empresa ficou mais rica com a alta' ✗". Rodapé: "peça sempre a norma com número e data, e confira na fonte".

**NARRAÇÃO:**
Agora, o aprofundamento com a IA, em três pedidos.
Primeiro, peça o caminho de uma oferta pública e a norma que vale hoje. A resposta certa cita a Resolução cento e sessenta, em vigor desde janeiro de 2023, a lâmina e o prospecto. Muitas IAs ainda citam a Instrução quatrocentos como atual. Ela foi substituída. Peça o número e a data e confira no site da CVM.
Segundo, dê uma lista de investimentos e peça para separar em bolsa, balcão e Tesouro Direto. Confira se o CDB e a LCA foram para o balcão, e se o Tesouro aparece como compra e venda com o próprio Tesouro. Se ela disser que o CDB é negociado na bolsa, corrija.
Terceiro, um teste da ideia central: uma ação subiu vinte por cento no mês; quanto disso entrou no caixa da empresa? A resposta certa é nada, se não houve oferta. Se a IA disser que a empresa ficou mais rica com a alta, ela confundiu preço no secundário com dinheiro no caixa.
Em resumo: a IA organiza bem o assunto, mas quem confere o mercado, o dinheiro e a norma é você.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: no mercado primário, você compra de quem emite, numa oferta pública, e o dinheiro vai para ele. No secundário, a bolsa, você compra de outro investidor, o dinheiro vai para quem vendeu, e o preço nasce do encontro dos dois.
Na próxima aula, o caminho por trás de cada negócio: a corretora que leva a sua ordem, quem guarda o ativo em seu nome e quando o dinheiro e o ativo trocam de mão.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma empresa faz um IPO a R$ 25 por ação; três meses depois, a ação está a R$ 31 na bolsa. Quanto a empresa recebeu por ação, e quem ficou com os R$ 6 de diferença? *(→ §2, A3)*
2. Você quer aplicar num CDB, em cotas de um fundo imobiliário e no Tesouro IPCA+. Para cada um, diga de quem você compra e para quem vende quando quiser sair. *(→ A4)*
3. Um amigo diz: "vou entrar na oferta desse fundo porque está registrada na CVM, então é segura". O que você responde? *(→ A2, A5)*

<details><summary>Respostas</summary>

1. A empresa recebeu R$ 25 por ação (primário). Os R$ 6 ficaram com quem vendeu no secundário (ou continuam como ganho de quem ainda tem a ação); a empresa não recebe nada da alta. (§2, A3)
2. CDB: compra do banco emissor e, em geral, devolve ao próprio banco (balcão). Cotas de FII: compra de outro investidor e vende a outro investidor, na bolsa. Tesouro: compra do Tesouro e vende de volta ao Tesouro, que recompra todo dia útil. (A4)
3. Registro na CVM quer dizer que os documentos exigidos existem, não que a oferta é boa; leia a lâmina e o prospecto e julgue o risco. (A2, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

1. No aplicativo da sua corretora (ou no site da B3), escolha dois ativos: um que você compraria na bolsa e um de renda fixa. Para cada um, escreva se é bolsa ou balcão e de quem você compraria (A4).
2. Procure uma notícia de oferta pública recente (de ações ou de cotas de fundo) e anote: quem emitiu, o preço da oferta e para que o dinheiro vai ser usado, segundo a lâmina ou o anúncio (A2).
3. Se o ativo da notícia já negocia na bolsa, compare o preço de hoje com o da oferta e escreva quem ganhou ou perdeu com a diferença (A3).

## Frase-resumo

> **No primário você compra de quem emite e o dinheiro vai para ele; no secundário, a bolsa, você compra de outro investidor e o preço nasce do encontro dos dois.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Bolsa (B3) | o ambiente onde as ordens de compra e venda de todos os investidores se encontram; também liquida os negócios e guarda o registro dos ativos |
| Mercado primário | venda de ativos novos por quem emite, numa oferta pública; o dinheiro vai para o emissor |
| Mercado secundário | negociação entre investidores depois da oferta; o dinheiro vai para quem vendeu |
| Oferta pública | o processo de vender ativos ao público, seguindo a Res. CVM 160 |
| IPO | a primeira oferta pública de ações de uma empresa |
| Lâmina da oferta | resumo padronizado da oferta, para comparar ofertas rápido |
| Prospecto | o documento completo da oferta: emissor, uso do dinheiro, riscos |
| Código de negociação | quatro letras e um número que identificam o ativo na bolsa |
| Mercado de balcão | negociação entre a instituição e o cliente, ou entre duas partes, sem livro único |
