# Aula 11.6 — Eventos corporativos

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Ações |
| Duração-alvo | ~7,1 min de narração (≈ 1.250 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica o que acontece com a quantidade de ações, o preço e o preço médio em quatro eventos: desdobramento, grupamento, bonificação e subscrição (aumento de capital com direito de preferência); calcula o preço teórico depois do evento e o novo preço médio (na bonificação, somando o custo atribuído pela empresa); explica a recompra de ações; acha o evento e as datas nas fontes; e refuta "desdobramento deixa a ação barata" e "bonificação é presente". |
| Pré-requisito | Aula 11.1 (número de ações × preço, diluição e recompra, → aula 11.1 A2, A3); aula 4.6 (preço médio com várias compras, → aula 4.6 A3); usa a data-com (→ aula 6.6 §2) e o direito de preferência dos FIIs (→ aula 6.8 A3) |
| Fontes (internas, não narradas) | GRADE: "a escrever" (C-Pro I 1.8) · **Lei 6.404/1976**, https://www.planalto.gov.br/ccivil_03/leis/l6404consol.htm (lido 2026-12-15): art. 12 (o número de ações pode ser alterado "mediante desdobramento ou grupamento"); art. 30, § 1º, "b" (aquisição das próprias ações para permanência em tesouraria ou cancelamento); art. 169 (aumento por capitalização de lucros ou reservas, com distribuição de ações novas "na proporção do número de ações que possuírem"); art. 171 (preferência na subscrição de aumento de capital, na proporção das ações) e § 4º (prazo de decadência não inferior a 30 dias) · **Lei 9.249/1995**, art. 10, § 1º (custo das ações recebidas em bonificação = parcela do lucro ou reserva capitalizado), https://www.planalto.gov.br/ccivil_03/leis/l9249.htm (lido 2026-12-15) · **Receita Federal, Perguntas e Respostas IRPF 2026**, https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/dirpf/p-r-irpf-2026-v1-00-2026-04-23.pdf (lido 2026-12-15): perg. 721 (bonificação: custo = valor do lucro ou reserva capitalizado; IN RFB 1.585/2015, art. 58, §§ 1º e 2º); perg. 722 (desdobramento: as ações novas têm custo zero, o custo total não muda, e o preço médio é o custo total dividido pela nova quantidade) · **Itaú Unibanco, fato relevante de 18/12/2025** (bonificação), via PR Newswire, https://www.prnewswire.com/br/comunicados-para-a-imprensa/itau-unibanco--fato-relevante--bonificacao-em-acoes-302646436.html (lido 2026-12-15): 3 ações novas para cada 100, da mesma classe; posição de fechamento de 23/12/2025; ex-direito a partir de 26/12/2025; crédito em 30/12/2025; custo atribuído R$ 40,00 por ação; capital de R$ 124,06 bi para R$ 136,91 bi, pela capitalização de reservas (aumento de R$ 12.846.837.880,00); frações agrupadas e vendidas em leilão, depois de um prazo para o acionista ajustar a posição · **B3, dados das companhias** (API, lido 2026-12-15): Itaú, bonificação de 3% aprovada em 18/12/2025, última data "com" 23/12/2025; WEG, desdobramento de 27/04/2021 (fator 100%, uma ação nova para cada uma) e bonificação de 30% de 24/04/2018 · **B3, COTAHIST 2025**: ITUB4 R$ 40,26 em 23/12/2025 e R$ 39,10 em 26/12/2025; ITUB3 R$ 36,85 e R$ 36,05 · preço teórico (40,26 ÷ 1,03 = 39,09) e exemplos de carteira: **[exemplo]** e conta nossa · custo atribuído da bonificação de 2018 da WEG: **[não verificado]**, não usado |
| Caso real | A bonificação do Itaú, de dezembro de 2025: 3 ações novas para cada 100, para quem tinha ações no fechamento de 23/12. O capital subiu R$ 12,8 bilhões, transferidos das reservas; o patrimônio da empresa não mudou. No dia 26/12, primeiro dia "ex", a PN abriu o pregão valendo menos: fechou a R$ 39,10, contra R$ 40,26 antes; o preço teórico era R$ 39,09. Para o imposto, a empresa atribuiu R$ 40,00 de custo a cada ação nova. Caso de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero. A apuração do imposto na venda fica na 11.8; aqui só o preço médio. OPA para fechar capital e incorporações não entram (só citadas como "outros eventos"). Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma tela de corretora: "ITUB4 · ontem 1.000 ações · hoje 1.030 ações". E o preço: "ontem R$ 40,26 · hoje R$ 39,10". Um balão: "ganhei 30 ações ou perdi 3%?".

**NARRAÇÃO:**
Você abre a corretora e tem trinta ações a mais. Mas o preço caiu quase três por cento. Ganhou ou perdeu? Nenhum dos dois. Aconteceu um evento corporativo, e o preço se ajustou. Esta aula mostra os principais, e o que cada um faz com as suas contas.

### 2. O conceito: quatro eventos, uma pergunta (≈ 1 min 50 s)

**TELA:** quatro cartões. "DESDOBRAMENTO: cada ação vira várias · preço cai na mesma proporção · nada entra nem sai da empresa". "GRUPAMENTO: várias ações viram uma · o contrário". "BONIFICAÇÃO: ações novas de graça, a partir de lucros ou reservas · o patrimônio da empresa não muda". "SUBSCRIÇÃO: a empresa vende ações novas; o sócio tem preferência · entra dinheiro novo". Embaixo, a pergunta: "entrou dinheiro novo na empresa? se não, o bolo é o mesmo, cortado em mais fatias". Rodapé: "Lei 6.404, arts. 12, 169 e 171".

**NARRAÇÃO:**
Quatro eventos mudam a quantidade de ações que você tem.
O **desdobramento**: cada ação vira duas, ou cinco, ou dez. O preço cai na mesma proporção. Nada entra nem sai da empresa.
O **grupamento**: o contrário. Dez ações viram uma, e o preço sobe dez vezes.
A **bonificação**: a empresa transforma lucros ou reservas em capital e distribui ações novas aos sócios, na proporção do que cada um tem. O patrimônio da empresa não muda; só passa de uma conta para outra.
E a **subscrição**: a empresa vende ações novas para levantar dinheiro, e quem já é sócio tem preferência para comprar.
Uma pergunta separa os quatro: entrou dinheiro novo na empresa? Nos três primeiros, não. É o mesmo bolo, cortado em mais fatias, ou em menos. Só na subscrição o bolo cresce.

### 3. Exemplo real: a bonificação do Itaú (≈ 1 min 35 s)

**TELA:** uma linha do tempo, marcada "caso de estudo". "18/12/2025: fato relevante · 3 ações novas para cada 100, mesma classe". "23/12: último dia 'com' · ITUB4 fecha a R$ 40,26". "26/12: primeiro dia 'ex' · ITUB4 fecha a R$ 39,10 · teórico 40,26 ÷ 1,03 = 39,09". "30/12: ações creditadas". Um quadro ao lado: "capital: R$ 124,06 bi → R$ 136,91 bi (+R$ 12,85 bi, vindos das reservas) · patrimônio total: igual · custo atribuído: R$ 40,00 por ação nova". Rodapé: "Itaú, fato relevante de 18/12/2025; B3".

**NARRAÇÃO:**
Em dezoito de dezembro de dois mil e vinte e cinco, o Itaú anunciou uma bonificação: três ações novas para cada cem, da mesma classe. Recebia quem tivesse ações no fechamento do dia vinte e três.
O capital subiu doze vírgula oito bilhões de reais, que vieram das reservas. O patrimônio da empresa ficou igual: só mudou de conta.
No dia vinte e seis, primeiro dia sem o direito, a preferencial fechou a trinta e nove e dez. Antes, estava a quarenta e vinte e seis. A conta teórica: quarenta e vinte e seis dividido por um vírgula zero três dá trinta e nove e nove. Quase exatamente o preço do mercado.
Quem tinha mil ações a quarenta e vinte e seis, tinha quarenta mil e duzentos e sessenta reais. Ficou com mil e trinta a trinta e nove e nove: o mesmo valor. E a empresa informou um número importante para o imposto: quarenta reais de custo para cada ação nova.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois avisos. "Subscrição: se não comprar, sua fatia diminui (diluição, aula 11.1 A2)". "Bonificação com fração: as sobras são vendidas em leilão, e o dinheiro chega depois".

**NARRAÇÃO:**
Na maioria dos eventos, você não abre mão de nada; o valor fica igual. Dois cuidados. Na subscrição, se você não exercer o direito, sua fatia da empresa diminui. E, numa bonificação, se a sua quantidade não fecha a conta, a fração vira dinheiro, depois de um leilão.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "a cada evento, atualize quantidade e preço médio na sua planilha, no mesmo dia".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: a cada evento, atualize a quantidade e o preço médio no seu controle, no mesmo dia. Corrigir isso anos depois, na hora de vender, dá muito mais trabalho.

### 6. Aprofundando (≈ 5 min 10 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · desdobramento e grupamento", "A2 · bonificação e o preço médio", "A3 · subscrição e o direito de preferência", "A4 · onde ver o evento e as datas", "A5 · recompra, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: quatro eventos, e a pergunta do dinheiro novo. Agora, cinco partes: as contas de cada evento, onde achar as datas, a recompra de ações, e as crenças erradas.

#### A1 — Desdobramento e grupamento

**TELA:** o caso, marcado "[exemplo]": "1.000 ações · preço médio R$ 30,00 · custo total R$ 30.000". "Desdobramento 1 para 2 → 2.000 ações · preço médio R$ 15,00 · custo total R$ 30.000 (as novas têm custo zero; Receita, perg. 722)". "Grupamento 10 para 1 → 100 ações · preço médio R$ 300,00 · custo total R$ 30.000". Ao lado, um caso real: "WEG, abril de 2021: desdobramento, uma ação nova para cada uma (B3)". Uma conta: "1.005 ações num grupamento 10 para 1 → 100 ações + fração de 0,5 → vendida em leilão".

**NARRAÇÃO:**
Com mil ações, a trinta reais de preço médio, seu custo total é trinta mil.
Num desdobramento de um para dois, você passa a ter duas mil ações. O custo total não muda. A Receita diz que as ações novas entram com custo zero, então o preço médio cai para quinze reais.
Num grupamento de dez para um, você fica com cem ações, a trezentos reais de preço médio. De novo, o custo total é o mesmo.
Por que fazer isso? Um desdobramento torna o lote mais barato em reais; um grupamento tira a ação de um preço muito baixo. A WEG, por exemplo, desdobrou suas ações em dois mil e vinte e um: cada uma virou duas.
No grupamento, cuidado com as sobras. Mil e cinco ações, de dez para um, dão cem ações e meia; a meia vai para leilão.

#### A2 — Bonificação e o preço médio

**TELA:** a conta, "[exemplo]" com o custo do Itaú: "1.000 ações · preço médio R$ 30,00 · custo R$ 30.000". "Bonificação 3% → +30 ações · custo atribuído R$ 40,00 cada → +R$ 1.200". "Novo custo total: R$ 31.200 · 1.030 ações · preço médio = 31.200 ÷ 1.030 = R$ 30,29". Ao lado, o erro: "somar as 30 ações com custo zero → 30.000 ÷ 1.030 = R$ 29,13 ✗ (preço médio menor = imposto maior na venda)". Rodapé: "Lei 9.249, art. 10, § 1º · Receita, perg. 721".

**NARRAÇÃO:**
Na bonificação, a conta é diferente da do desdobramento. As ações novas não entram com custo zero. Entram com o **custo atribuído** que a empresa informa, porque vieram de lucros ou reservas.
Volte às mil ações a trinta reais. Com três por cento de bonificação, você recebe trinta ações. Cada uma entra com o custo atribuído; usando o do Itaú, quarenta reais. Trinta vezes quarenta: mil e duzentos reais a mais de custo. O custo total vai para trinta e um mil e duzentos, divididos por mil e trinta ações: preço médio de trinta e vinte e nove.
E repare no erro comum: somar as ações com custo zero. O preço médio cairia para vinte e nove e treze, e você pagaria imposto a mais quando vendesse. O valor certo está no aviso da empresa.

#### A3 — Subscrição e o direito de preferência

**TELA:** um aviso de aumento de capital, "[exemplo]": "1 ação nova para cada 5 · preço de emissão R$ 20,00 · prazo para exercer: pelo menos 30 dias (art. 171, § 4º)". Três caminhos para quem tem 500 ações: "exercer: compra 100 a R$ 20 = R$ 2.000 · mantém a fatia"; "vender o direito na bolsa: recebe o valor do direito"; "não fazer nada: a fatia diminui (diluição)". Uma seta: "a mesma lógica da emissão de cotas dos FIIs (aula 6.8 A3)".

**NARRAÇÃO:**
Na subscrição, a empresa emite ações novas por um preço, e você tem **preferência** para comprar na proporção do que já tem. A lei dá pelo menos trinta dias.
Com quinhentas ações, num aumento de uma para cada cinco a vinte reais, você pode comprar cem ações, por dois mil reais. Três caminhos. Exercer: paga e mantém a sua fatia. Vender o direito na bolsa, se ele tiver valor. Ou não fazer nada: o direito vence, e a sua fatia diminui.
É a mesma lógica da emissão de cotas que você viu nos fundos imobiliários, e as contas de diluição e de valor do direito são as mesmas. E aqui, sim, entra dinheiro novo: o bolo cresce.

#### A4 — Onde ver o evento e as datas

**TELA:** três fontes. "Fato relevante ou aviso aos acionistas: o evento, a proporção, as datas e o custo atribuído (consulta da CVM)". "B3, página da empresa: eventos corporativos, com tipo, fator e última data 'com'". "Nota de corretagem e extrato da corretora: a quantidade e o preço depois do evento (aula 4.7 A2)". As três datas: "último dia 'com' → primeiro dia 'ex' → crédito das ações".

**NARRAÇÃO:**
Todo evento tem um documento original: o fato relevante ou o aviso aos acionistas. Ali estão a proporção, as datas e, na bonificação, o custo atribuído. Você acha na consulta da CVM.
A página da empresa na B3 lista os eventos, com o tipo, o fator e a última data com direito.
E as datas seguem a lógica dos proventos: o último dia "com", o primeiro dia "ex", em que o preço se ajusta, e o crédito das ações novas na sua conta, alguns dias depois. Confira o extrato da corretora quando elas chegarem.

#### A5 — Recompra, e as crenças erradas

**TELA:** um quadro: "RECOMPRA: a empresa compra as próprias ações na bolsa · fica em tesouraria ou cancela (art. 30) · cancelada: menos ações, cada uma vale uma fatia maior · sai dinheiro da empresa". Depois, três frases que ganham ✗: "desdobramento deixa a ação barata" → "o preço cai, a empresa é a mesma (A1)"; "bonificação é presente" → "o valor total fica igual (§3)"; "bonificação entra com custo zero" → "entra com o custo atribuído (A2)".

**NARRAÇÃO:**
Um quinto evento anda no sentido contrário: a **recompra**. A empresa usa o próprio caixa para comprar as próprias ações. Ela pode guardá-las na tesouraria ou cancelá-las. Se cancela, sobram menos ações, e cada uma representa uma fatia maior da empresa, como você viu na aula onze ponto um.
E três crenças erradas.
"Desdobramento deixa a ação barata." O preço cai, mas a empresa e o seu patrimônio são os mesmos.
"Bonificação é presente." O valor total fica igual, como no Itaú.
"Bonificação entra com custo zero." Entra com o custo que a empresa atribuiu.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: a diferença entre os eventos. Depois, o aprofundamento: as contas de preço médio, onde a IA mais escorrega.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique a diferença entre desdobramento, grupamento, bonificação e subscrição de ações." Marcas: "desdobramento muda a quantidade, não o valor ✓"; "bonificação aumenta o patrimônio do acionista ✗"; "subscrição é obrigatória ✗". Lista "confira": "1 · em qual entra dinheiro novo?"; "2 · o valor total muda?"; "3 · o que acontece com o preço médio?".

**NARRAÇÃO:**
Peça a comparação e faça as três perguntas da aula: em qual entra dinheiro novo, se o valor total muda, e o que acontece com o preço médio. Se a IA disser que a bonificação aumenta o seu patrimônio, ou que a subscrição é obrigatória, corrija.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Tenho 400 ações a preço médio de R$ 25,00. A empresa bonificou 10% com custo atribuído de R$ 18,00. Qual meu novo preço médio?" Confira: "custo 10.000 + 40 × 18 = 10.720 ÷ 440 = R$ 24,36 ✓; 10.000 ÷ 440 = R$ 22,73 ✗ (custo zero)". "2 · Tenho 300 ações a R$ 12,00; houve grupamento de 4 para 1. Quantas ações e qual preço médio?" Confira: "75 ações a R$ 48,00 ✓".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, a bonificação. Dez mil de custo, mais quarenta ações a dezoito reais: dez mil setecentos e vinte, divididos por quatrocentas e quarenta, vinte e quatro e trinta e seis. Se a IA chegar a vinte e dois e setenta e três, tratou as ações novas com custo zero.
O segundo, o grupamento. Trezentas ações, de quatro para uma: setenta e cinco, a quarenta e oito reais. O custo total, três mil e seiscentos, não muda.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: desdobramento, grupamento e bonificação cortam o mesmo bolo em outras fatias; o valor total não muda. Só a subscrição traz dinheiro novo. Atualize a quantidade e o preço médio a cada evento, e, na bonificação, use o custo que a empresa informou.
Na próxima aula, como comprar uma cesta de ações de uma vez: os índices e os ETFs.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você tem 600 ações a preço médio de R$ 50,00. A empresa desdobra 1 para 5. Quantas ações você passa a ter, e qual o preço médio? *(→ A1)*
2. Você tem 2.000 ações a preço médio de R$ 10,00. A empresa bonifica 5%, com custo atribuído de R$ 12,00 por ação. Qual o novo preço médio? *(→ A2)*
3. Uma ação fechou a R$ 63,00 no último dia "com" de uma bonificação de 5%. Qual o preço teórico no primeiro dia "ex"? *(→ §3)*

<details><summary>Respostas</summary>

1. **3.000 ações** a **R$ 10,00** (custo total de R$ 30.000, igual). (A1)
2. 20.000 + 100 × 12 = 21.200 ÷ 2.100 = **R$ 10,10**. (A2)
3. 63,00 ÷ 1,05 = **R$ 60,00**. (§3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha uma empresa (como caso de estudo) e, na página dela na B3, liste os eventos corporativos dos últimos dez anos: tipo, fator e data (A4).
2. Para um deles, ache o fato relevante ou o aviso e anote as datas e, se for bonificação, o custo atribuído (A2, A4).
3. Com uma carteira inventada de 1.000 ações a um preço médio à sua escolha, calcule a quantidade e o preço médio depois de cada evento (A1, A2).

## Frase-resumo

> **Desdobramento, grupamento e bonificação cortam o mesmo bolo em outras fatias; só a subscrição traz dinheiro novo. A cada evento, atualize quantidade e preço médio, e, na bonificação, use o custo atribuído pela empresa.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Evento corporativo | ato da empresa que muda a quantidade ou os direitos das ações |
| Desdobramento | cada ação vira várias; o preço cai na mesma proporção; custo das novas = zero |
| Grupamento | várias ações viram uma; o preço sobe na mesma proporção |
| Bonificação | ações novas distribuídas a partir de lucros ou reservas, na proporção de cada sócio |
| Custo atribuído | valor por ação que a empresa informa para as ações bonificadas; entra no preço médio |
| Subscrição | compra de ações novas num aumento de capital |
| Direito de preferência | prioridade do sócio para subscrever, na proporção do que tem; pode ser vendido |
| Fração | sobra que não forma uma ação inteira; vendida em leilão |
| Recompra | compra das próprias ações pela empresa, para tesouraria ou cancelamento |
| Último dia "com" / primeiro dia "ex" | o último pregão com direito ao evento e o primeiro sem ele |
