# Aula 8.6 — Pergunta 4: a estrutura financeira aguenta?

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · O que é um ativo sólido |
| Duração-alvo | ~8,0 min de narração (≈ 1.393 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno aplica a **pergunta 4** do checklist: acha a dívida do fundo (obrigações por aquisição de imóveis, CRI emitido, operações compromissadas, dívida em SPE) no informe mensal, no relatório e nas **notas explicativas das demonstrações financeiras**; responde às **três perguntas sobre a dívida** (quanto, em % do PL; em quê, o indexador; quando vence); reconhece o **sinal de alerta da combinação** (dívida relevante + indexada ao CDI + vencendo logo + provento já acima do resultado); e sabe que não há limiar de dívida com fonte de mercado. |
| Pré-requisito | Aula 7.12 (a dívida do FII → aula 7.12 A1, A2, A3, A4) e aula 8.2 (pergunta 1 → aula 8.2 §2, A1); usa os documentos e prazos (→ aula 7.1 A2) e a Selic (→ aula 2.2 §2) |
| Fontes (internas, não narradas) | Caderno `M8-ativo-solido.md` "Como olhar as perguntas que a M7 ainda não ensinou" e §4 (obrigações por aquisição; compromissadas; "dívida é risco: se o rendimento cai e a parcela não, o provento é cortado"; onde: demonstrações financeiras e relatório; conta dívida ÷ PL, ex. R$ 90 mi ÷ R$ 600 mi = 15%; três perguntas: quanto, em quê (Selic 13,75%), quando vence; bom/médio/ruim: "não há limiar de mercado com fonte (`02` §4)"; sinal de alerta da combinação); objetivo 3 (parte); banco B5 (b), B12; "Em aberto" item 5 (GRADE: "'Como olhar…' · §4 → 8.6 (o título some: agora a aula ensina)") · Aula 7.12 (fontes ali listadas, lidas 2026-12-15): HGLG11 — obrigações por securitização de R$ 658 mi (set/2026) para R$ 1.157 mi (out/2026); alavancagem de 12,5% sobre os ativos (13,8% com a SPE), ~15% sobre o PL pela conta da aula; ~56% da dívida em IPCA e ~44% em CDI, a ~CDI + 2; R$ 198 mi vencendo em até 12 meses no balanço; XPML11 — R$ 476,9 mi em aquisição e R$ 367,5 mi em securitização, PL R$ 7.096,0 mi (out/2026); MXRF11 — R$ 133,1 mi em obrigações por aquisição, PL R$ 5.197,8 mi, despesa financeira zero no relatório · **CVM, Dados Abertos, informe mensal FII 2026**, https://dados.cvm.gov.br/dados/FII/DOC/INF_MENSAL/DADOS/inf_mensal_fii_2026.zip (arquivo de 12/12/2026, lido 2026-12-15): MXRF11, set/2026 e out/2026, Obrigacoes_Aquisicao_Imoveis R$ 133.069.843,81, Obrigacoes_Securitizacao_Recebiveis 0, Total_Passivo R$ 185,1 mi e R$ 183,9 mi; PL R$ 5.304,8 mi e R$ 5.197,8 mi · contas nossas **[análise]**: XPML11 (476,9 + 367,5) ÷ 7.096,0 ≈ 11,9% do PL; MXRF11 133,1 ÷ 5.197,8 ≈ 2,6% do PL · operação compromissada como dívida típica de fundo de papel: **[não verificado]** (como na aula 7.12 A1) · natureza e custo dos R$ 133,1 mi do MXRF11: **[não verificado]** · faixas e "sinal da combinação": **[análise]** · Selic 13,75% (15/12/2026) · exemplos com fundos inventados: **[exemplo]** |
| Caso real | Três fundos pela pergunta 4 (casos de estudo, não recomendação). **HGLG11**: ~15% do PL em dívida, ~44% dela em CDI, R$ 198 mi vencendo em 12 meses, com vacância baixa e renda que paga a parcela. **XPML11**: ~11,9% do PL em dívida (compra a prazo e CRI emitido) num fundo cuja renda já estava "ruim" na pergunta 1 (aula 8.2). **MXRF11**: ~2,6% do PL em obrigações por aquisição, despesa financeira zero no relatório, natureza a conferir. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve "Como olhar" e o §4 do caderno M8: o título "perguntas que a M7 ainda não ensinou" some, porque a aula 7.12 já ensinou a dívida; esta aula usa a dívida para **julgar** a solidez. Banco B5 (b) (P3) e B12 (teste 3; P12). **Novo:** a dívida do XPML11 em % do PL ao lado da nota "ruim" da pergunta 1, como caso da combinação. **Decisão aplicada por recomendação (dono avalia), GRADE D8:** "dívida máxima" não é escolhida; a aula ensina as três perguntas e o sinal da combinação. Também D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas casas iguais, com o mesmo aluguel de R$ 10 mil por mês, marcadas "[exemplo]". A primeira está quitada. A segunda tem uma parcela de R$ 6 mil por mês. O inquilino sai das duas. A primeira fica com zero de renda; a segunda, com menos seis mil.

**NARRAÇÃO:**
Duas casas com o mesmo aluguel. Uma está quitada; a outra tem uma parcela de seis mil por mês. O inquilino sai das duas. A primeira fica sem renda. A segunda fica devendo. A dívida não muda a renda nos dias bons; muda tudo nos dias ruins. A quarta pergunta do checklist é esta: a estrutura financeira do fundo aguenta?

### 2. O conceito: três perguntas sobre a dívida (≈ 1 min 45 s)

**TELA:** a fila do dinheiro da aula 7.12: "aluguel ou juros que entram → custos → juros e parcelas da dívida → o que sobra vira provento". Depois, três perguntas, cada uma com um ícone. "1 · Quanto? dívida em % do PL = (obrigações por aquisição + CRI emitido + compromissadas + outras) ÷ PL · ex.: R$ 90 mi ÷ R$ 600 mi = 15%". "2 · Em quê? CDI (encarece com a Selic, hoje 13,75%) · IPCA (sobe com a inflação, como o aluguel) · prefixado". "3 · Quando vence? parcelas grandes no curto prazo obrigam a vender ativo, emitir cotas ou cortar provento".

**NARRAÇÃO:**
Revisão da aula sete doze: um fundo pode se endividar comprando imóvel a prazo, emitindo um CRI com lastro nos próprios aluguéis, ou, segundo o nosso caderno, nos fundos de papel, com operações compromissadas. E existe uma fila: a renda paga primeiro os custos, depois a dívida, e só o que sobra vira provento.
A pergunta quatro se responde com três perguntas sobre a dívida.
**Quanto?** A dívida em porcentagem do patrimônio líquido. Um fundo que deve noventa milhões e tem seiscentos de patrimônio deve quinze por cento.
**Em quê?** O indexador. Dívida em CDI encarece quando a Selic sobe, e a Selic estava em treze vírgula setenta e cinco por cento em dezembro de 2026. Dívida em IPCA sobe com a inflação, como os aluguéis.
**Quando vence?** Parcelas grandes no curto prazo obrigam o fundo a fazer alguma coisa: vender um ativo, emitir cotas ou cortar o provento.
Sem dívida é o mais simples. Com dívida, o que importa é se a renda paga as parcelas mesmo num ano ruim.

### 3. Exemplo real: três fundos, três estruturas (≈ 1 min 40 s)

**TELA:** três fichas. "HGLG11 (galpões) · quanto: ~15% do PL (12,5% sobre os ativos) · em quê: ~56% IPCA, ~44% CDI (~CDI + 2) · quando: R$ 198 mi em até 12 meses · renda: vacância baixa". "XPML11 (shoppings) · quanto: (476,9 + 367,5) ÷ 7.096,0 ≈ 11,9% do PL (out/2026) · em quê e quando: a conferir · renda: 'ruim' na pergunta 1 (aula 8.2)". "MXRF11 (papel) · quanto: R$ 133,1 mi em obrigações por aquisição ≈ 2,6% do PL · despesa financeira no relatório: zero · natureza: a conferir". Rodapé: "CVM, informe mensal de out/2026; relatório HGLG11 nov/2026; contas nossas [análise] · casos de estudo, não recomendação".

**NARRAÇÃO:**
Três fundos que você já conhece, agora pela pergunta quatro.
O de galpões devia uns quinze por cento do patrimônio. Perto de metade em CDI, a uns dois pontos acima dele, e uns cento e noventa e oito milhões vencendo em doze meses. Mas a vacância era baixa e a renda pagava as parcelas com folga.
O de shoppings, em outubro de 2026, devia perto de doze por cento do patrimônio, somando compras a prazo e CRIs emitidos. Um número parecido com o primeiro. A diferença está na pergunta um: a renda desse fundo já estava ruim, paga com venda de shoppings.
E o fundo do curso declarava cento e trinta e três milhões em obrigações por compra de imóveis, uns dois e meio por cento do patrimônio, com despesa financeira zero no relatório. Pouco, e de natureza que ainda precisa ser conferida nas demonstrações.
A lição: a mesma porcentagem pesa diferente conforme a renda que vai pagá-la.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Dívida barata, em IPCA, para comprar imóvel que rende mais do que ela custa: renda por cota maior" × "dívida cara, em CDI, curta: o primeiro ano ruim vira corte". Etiqueta: "sem dívida = mais simples; com dívida = mais renda nos bons anos, mais risco nos ruins".

**NARRAÇÃO:**
O que você abre mão. Um fundo sem dívida é mais simples e aguenta melhor o ano ruim. Um fundo com dívida barata, em IPCA, usada para comprar um imóvel que rende mais do que ela custa, pode pagar mais por cota nos anos bons. O preço é o risco nos anos ruins.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "procure a palavra 'vencimento' nas notas explicativas; o ano em que muita dívida vence é o ano a acompanhar".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: nas notas explicativas das demonstrações, procure a palavra "vencimento". O ano em que muita dívida vence é o ano em que o fundo vai precisar de dinheiro. Anote e acompanhe.

### 6. Aprofundando (≈ 5 min 40 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · as contas: quanto e quanto custa", "A2 · as demonstrações financeiras: onde a dívida está escrita", "A3 · o sinal da combinação", "A4 · bom, médio, ruim e o que não tem régua", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: quanto, em quê, quando vence. Agora, cinco partes: as contas com o custo no provento, as demonstrações financeiras por dentro, o sinal de alerta que junta a dívida à renda, as faixas, e as crenças erradas.

#### A1 — As contas: quanto e quanto custa

**TELA:** um fundo "[exemplo]": "PL R$ 480 mi · obrigações por aquisição R$ 72 mi → 72 ÷ 480 = 15%". "Indexador: CDI + 1,5% · CDI 13,65% → juros ≈ 15,15% × 72 = R$ 10,9 mi por ano". "Cotas: 4,8 mi · juros por cota ≈ R$ 2,27 por ano ≈ R$ 0,19 por mês". "Selic +2 pontos → +R$ 1,44 mi por ano ≈ +R$ 0,025 por cota por mês". "Provento: R$ 0,95 por mês → a alta tira ~2,6% do provento". Uma nota: "a mesma conta sobre os ativos dá um número menor: diga qual denominador usou (aula 7.12 A2)".

**NARRAÇÃO:**
As contas, com um fundo de exemplo. Patrimônio de quatrocentos e oitenta milhões, obrigações por compra de imóveis de setenta e dois. Setenta e dois dividido por quatrocentos e oitenta: quinze por cento.
Quanto custa? A dívida está em CDI mais um e meio. Com o CDI a treze vírgula sessenta e cinco, os juros são de uns quinze por cento ao ano: perto de onze milhões. O fundo tem quatro milhões e oitocentas mil cotas: uns dois reais e vinte e sete por cota por ano, uns dezenove centavos por mês, que saem antes do provento.
E se a Selic subir dois pontos? Mais um milhão e quatrocentos mil por ano, uns dois centavos e meio por cota por mês. Contra um provento de noventa e cinco centavos, perto de dois e meio por cento a menos. Pequeno aqui; três vezes maior num fundo com o triplo de dívida.
Lembre o aviso da aula sete doze: dívida sobre o patrimônio e dívida sobre os ativos dão números diferentes. Diga sempre qual usou, e compare fundos na mesma conta.

#### A2 — As demonstrações financeiras: onde a dívida está escrita

**TELA:** o caminho no Fundos.NET: "fundo → categoria 'Demonstrações Financeiras' → a mais recente (anual, auditada; prazo de até 90 dias depois do fim do exercício)". Dentro do PDF, três paradas. "Balanço: passivo circulante (vence em até 12 meses) × não circulante (depois)". "Notas explicativas: cada dívida com credor, taxa, indexador, vencimentos e garantias dadas". "Parecer do auditor: ressalvas ou ênfases". Ao lado, o checklist da dívida: "quanto · em quê · quando · que garantia o fundo deu".

**NARRAÇÃO:**
A aula sete doze mostrou três lugares da dívida: o informe mensal, o relatório e as demonstrações financeiras. Para julgar a pergunta quatro, as **demonstrações** são o lugar mais completo, porque são auditadas e explicam cada linha.
Como achar: no Fundos.NET, na página do fundo, filtre pela categoria de demonstrações financeiras e abra a mais recente. A anual sai em até noventa dias depois do fim do ano do fundo.
Dentro, três paradas. O **balanço**, onde o passivo é dividido entre circulante, o que vence em até doze meses, e não circulante, o que vence depois. A parte circulante é a que precisa de caixa logo. As **notas explicativas**, onde cada dívida aparece com o credor, a taxa, o indexador, o calendário de vencimentos e as garantias que o fundo deu, como os próprios imóveis ou os aluguéis. E o **parecer do auditor**: se ele faz alguma ressalva ou chama a atenção para algum ponto, leia com cuidado.
Quando o informe e o relatório parecem discordar, como no fundo do curso, com obrigação declarada e despesa financeira zero, é nas notas que a dúvida se resolve.

#### A3 — O sinal da combinação

**TELA:** quatro luzes que acendem uma a uma: "dívida relevante (em % do PL)" · "indexada ao CDI" · "vencendo logo (passivo circulante grande)" · "provento já acima do resultado (pergunta 1 em atenção ou ruim)". Quando as quatro acendem: "risco de corte". Embaixo, o exemplo: "o fundo de shoppings: dívida ~12% do PL + renda já paga com vendas".

**NARRAÇÃO:**
A dívida sozinha raramente decide. O sinal de alerta é a **combinação** de quatro coisas: dívida relevante; indexada ao CDI; vencendo logo; e um provento que já está acima do resultado, a pergunta um em atenção ou ruim.
Quando as quatro aparecem juntas, o fundo tem pouca saída: a parcela sobe com os juros, a renda não cobre o provento, e o dinheiro para pagar a dívida tem de vir de algum lugar. Vender um imóvel, emitir cotas abaixo do patrimônio ou cortar o provento.
O fundo de shoppings mostra metade disso: dívida perto de doze por cento do patrimônio num fundo que já pagava com vendas. Sem conferir o indexador e os vencimentos, você não sabe se as outras duas luzes estavam acesas, e é por isso que a pergunta quatro existe.

#### A4 — Bom, médio, ruim e o que não tem régua

**TELA:** a régua sem números: "sem dívida → mais simples · dívida pequena, longa, em IPCA, paga com folga pela renda → atenção leve · dívida relevante, em CDI, curta, com renda apertada → ruim". Uma faixa: "limiar de dívida em % do PL: sem fonte de mercado". As escolhas em aberto: "dívida máxima em % do PL? · indexador aceito? · prazo mínimo?".

**NARRAÇÃO:**
Sem dívida é o mais simples. Dívida pequena, longa e em IPCA, paga com folga pela renda, é atenção leve. Dívida relevante, em CDI, vencendo logo, num fundo de renda apertada, é ruim.
Qual é a dívida máxima? A pesquisa do curso não achou um limiar de mercado com fonte. A dívida máxima em porcentagem do patrimônio, os indexadores aceitos e o prazo mínimo são escolhas de quem investe. A aula ensina as três perguntas e o sinal da combinação, e não escolhe o número.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "Dívida baixa = pergunta 4 aprovada, sem ler mais nada." "Despesa financeira zero = sem dívida." "A mesma porcentagem pesa igual em qualquer fundo." "Se o fundo tem imóveis, sempre pode vender um para pagar." Respostas: "e o indexador, e o vencimento?"; "aula 7.12: obrigação pode não pagar juros no mês"; "depende da renda"; "vender na pressa sai barato, e o imóvel vendido some da renda".

**NARRAÇÃO:**
As crenças erradas.
"Dívida baixa, pergunta aprovada." Confira o indexador e quando vence: pouca dívida vencendo toda no ano que vem também aperta.
"Despesa financeira zero é dívida zero." Você viu na aula sete doze: obrigação declarada no informe pode não aparecer como juro no mês.
"A mesma porcentagem pesa igual em qualquer fundo." Doze por cento num fundo de renda folgada é uma coisa; num fundo que já paga com vendas, é outra.
"Se o fundo tem imóveis, sempre pode vender um." Vender com pressa sai barato, e o imóvel vendido deixa de pagar aluguel. É a renda de amanhã pagando a dívida de hoje.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, as três perguntas da dívida. Depois, as demonstrações e o sinal da combinação.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[anexo: informe mensal e relatório que eu baixei] Quanto este FII deve, em % do PL, em que indexador e quando vence? Cite o documento e a página." Marcas: "somou as linhas certas e dividiu pelo PL ✓"; "'o fundo não tem dívida' porque a despesa financeira é zero ✗"; "indexador 'provavelmente CDI' sem fonte ✗".

**NARRAÇÃO:**
Dê à IA o informe e o relatório e peça as três perguntas da dívida, com o documento e a página. Confira se ela somou as linhas certas e dividiu pelo patrimônio. Os erros típicos: concluir "sem dívida" porque a despesa financeira é zero, e chutar o indexador.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · [anexo: demonstrações financeiras] Liste cada dívida das notas explicativas, com credor, taxa, indexador, vencimentos e garantias, e separe o que vence em 12 meses." Confira: "bateu o total com o passivo do balanço ✓"; "esqueceu a dívida da SPE ✗". "2 · Com a pergunta 1 em 'atenção' e esta dívida, o sinal da combinação acende?" Confira: "checou as quatro luzes, uma a uma ✓"; "'dívida baixa, tudo certo' sem olhar a renda ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, dê as demonstrações e peça a lista das dívidas das notas, separando o que vence em doze meses. Confira se o total bate com o passivo do balanço e se a dívida de uma empresa controlada não ficou de fora.
Segundo, junte a nota da pergunta um e peça o sinal da combinação. A resposta boa confere as quatro luzes, uma a uma.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: pergunta 5, quem decide?".

**NARRAÇÃO:**
Resumindo: a pergunta quatro é quanto o fundo deve, em quê e quando vence, e o alerta acende quando a dívida cara e curta encontra uma renda que já não cobre o provento.
Na próxima aula, a quinta pergunta: quem toma as decisões do fundo, e se dá para confiar.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um fundo tem PL de R$ 900 mi, R$ 90 mi em obrigações por aquisição e R$ 45 mi em CRI emitido. Qual a dívida em % do PL? *(→ §2, A1)*
2. O fundo da pergunta anterior tem 9 mi de cotas e toda a dívida a CDI + 1%. Se a Selic subir 3 pontos, quanto sai a mais de juros por cota por mês? *(→ A1)*
3. Um fundo de tijolo distribui 108% do resultado recorrente há 12 meses, tem 1,5 mês de fôlego, deve 20% do PL em CDI com parcela grande no ano que vem, e a vacância subiu de 8% para 15%. O que você faz? *(→ A3; aula 8.2 §2)*

<details><summary>Respostas</summary>

1. (90 + 45) ÷ 900 = **15%**. (§2, A1)
2. 135 × 3% = R$ 4,05 mi por ano ÷ 9 mi de cotas = R$ 0,45 por cota por ano ≈ **R$ 0,0375 por mês**. (A1)
3. Falha na pergunta 1 (payout > 100%, origem estrutural: vacância) e acende a 4 (dívida em CDI vencendo): é o sinal da combinação. Não aporta; se já tem, revisa a decisão. O corte é provável. (A3; aula 8.2 §2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 30 min, fora do vídeo)

1. Use o FII de tijolo dos exercícios anteriores (caso de estudo, não recomendação): o informe mensal mais recente nos dados abertos da CVM (aula 7.12 A3) e as últimas demonstrações financeiras no Fundos.NET (A2).
2. Calcule a dívida em % do PL e diga o denominador (A1; aula 7.12 A2).
3. Nas notas explicativas, liste cada dívida com indexador e vencimento, e quanto vence em 12 meses (A2).
4. Calcule quanto uma alta de 2 pontos no CDI tira do provento por cota por mês, se houver dívida em CDI (A1).
5. Junte a nota da pergunta 1 que você deu na aula 8.2 e diga quantas luzes do sinal da combinação acendem (A3).

## Frase-resumo

> **A pergunta 4 é quanto o fundo deve, em quê e quando vence. O alerta acende quando a dívida cara e curta encontra uma renda que já não cobre o provento.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Dívida em % do PL | (obrigações por aquisição + CRI emitido + compromissadas + outras) ÷ patrimônio líquido |
| Passivo circulante | o que o fundo deve e vence em até 12 meses |
| Notas explicativas | parte das demonstrações financeiras que detalha cada linha, inclusive cada dívida |
| Parecer do auditor | opinião do auditor independente sobre as demonstrações; ressalvas pedem atenção |
| Sinal da combinação | dívida relevante + CDI + vencendo logo + provento acima do resultado |
