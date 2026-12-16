# Aula 4.2 — Corretora, custódia e liquidação

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Como o mercado funciona |
| Duração-alvo | ~10,4 min de narração (≈ 1824 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica o papel da corretora (leva a ordem à bolsa), da Central Depositária da B3 e do custodiante (guardam o registro do ativo numa conta em nome do investidor), conta os dias da liquidação (D+2 no mercado à vista de renda variável; D+1 previsto para fevereiro de 2028), diz o que acontece com os ativos e com o dinheiro parado se a corretora quebrar (ativos seguem em seu nome; MRP para o dinheiro e falhas operacionais, até R$ 200 mil por ocorrência) e o que o MRP não cobre, e sabe transferir a custódia. |
| Pré-requisito | Aula 4.1 (o que a B3 faz e o acesso só por corretora, → aula 4.1 A1); usa D+N da aula 2.5 (→ aula 2.5 A1), o FGC da aula 2.8 (→ aula 2.8 A1) e a corretora como ponte, não devedora, da aula 2.1 (→ aula 2.1 A4) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §7, item "Conta numa corretora" ("a corretora é quem leva a sua ordem até a bolsa (B3). As cotas ficam em seu nome numa conta de custódia; a M4 explica custódia e liquidação") · **CVM, *Guia CVM Como funciona a bolsa*, 1ª ed., out/2020**, https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/guias/guia-cvm-como-funciona-a-bolsa.pdf (lido 2026-12-15): "os investidores não participam diretamente da bolsa"; intermediários: corretoras ou distribuidoras; busca de participantes no site da B3; liquidação pela Clearing da B3, "para as ações… dois dias úteis após o dia da negociação, conhecido no mercado como D+2"; ativos escriturais em "conta eletrônica individualizada, aberta em nome do investidor"; "a Central Depositária assume a titularidade fiduciária dos ativos"; relação indireta, por meio do custodiante, "em muitos casos… o próprio intermediário"; "mesmo nos casos em que é decretada a liquidação extrajudicial de uma corretora… todos os ativos do investidor permanecerão em seu nome na Central Depositária"; transferência de custódia para outro custodiante; MRP: hipóteses (inexecução ou infiel execução de ordens; uso inadequado de numerário e valores mobiliários; ativos ilegítimos; intervenção ou liquidação extrajudicial pelo BCB; encerramento das atividades), não cobre oscilação de preço, só negociações em bolsa (não cobre Tesouro Direto, CDB, LCI, LCA, fundos abertos), não é automático, pedido à BSM em até 18 meses, recurso à CVM; limite de R$ 120 mil citado no guia de 2020, **atualizado** abaixo · **CVM, Portal do Investidor, "Liquidação e custódia"**, https://www.gov.br/investidor/pt-br/investir/como-investir/como-funciona-a-bolsa/liquidacao-e-custodia (lido 2026-12-15): D+2 nas ações; Central Depositária da B3; conta individualizada em nome do investidor · **B3, notícia "Liquidação em D+2", 02/03/2018**, https://www.b3.com.br/pt_br/noticias/liquidacao-em-d-2.htm (lido 2026-12-15): redução do ciclo do "mercado à vista de renda variável" de D+3 para D+2 · B3, notícia de 2019 sobre a entrada em vigor (27/05/2019), via busca: https://www.b3.com.br/pt_br/noticias/liquidacao.htm (lida no resumo da busca, 2026-12-15) · **B3, notícia "Liquidação D+1", 05/09/2025**, https://www.b3.com.br/pt_br/noticias/liquidacao-d-1.htm (lido 2026-12-15): projeto para "reduzir o ciclo de liquidação de ações de D+2 para D+1", "prevista para entrar em vigor em fevereiro de 2028" · **B3, notícia "Proposta da BSM e B3 para aumento no limite de ressarcimento do MRP é aprovada pela CVM", 30/08/2023**, https://www.b3.com.br/pt_br/noticias/proposta-da-bsm-e-b3-para-aumento-no-limite-de-ressarcimento-do-mrp-e-aprovada-pela-cvm.htm (lido 2026-12-15): limite "passará de R$ 120 mil para R$ 200 mil" por ocorrência, vigente a partir de janeiro de 2024; cobre "erros ou omissões de participantes" na intermediação e na custódia e, em "intervenção ou decretação de liquidação extrajudicial", os recursos em conta-corrente no participante para operações em bolsa · cota de FII no mercado à vista com o mesmo D+2: **[análise]** (a B3 fala em "mercado à vista de renda variável"; o guia da CVM lista fundos imobiliários entre os ativos de bolsa; nenhuma página lida cita "FII" e "D+2" na mesma frase) · saldo parado na corretora sem FGC: **[análise]** a partir da lista de cobertura do Regulamento do FGC (aula 2.8 A1), que não inclui saldo em conta de corretora |
| Caso real | O ciclo de liquidação da B3: D+3 até maio de 2019, D+2 desde então, D+1 previsto para fevereiro de 2028 (B3). E a regra da CVM para o pior dia: mesmo na liquidação extrajudicial de uma corretora, os ativos continuam em nome do investidor na Central Depositária; o dinheiro parado conta com o MRP, até R$ 200 mil por ocorrência desde 2024. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz o item "Conta numa corretora" do caderno M6 §7 (GRADE: "C-M6 §7 (conta e custódia) · a escrever"). Resolve a lacuna L2 da GRADE na parte do ciclo de liquidação (D+2 conferido; D+1 previsto). Atualiza o limite do MRP do guia da CVM (R$ 120 mil, 2020) para R$ 200 mil (2024). Cumpre o que a aula 2.8 deixou para o módulo 4 (o que acontece com as cotas na corretora). Formato novo do roteiro (dono, 2026-12-15): Da prática antes do Aprofundando; "Com a IA" em IA1 e IA2. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma manchete inventada, marcada "[exemplo]": "Corretora sofre intervenção do Banco Central". Um investidor olha o celular: "e as minhas cotas?". As cotas aparecem num cofre com a etiqueta "em nome de: você · CPF". Legenda: "onde mora o que você comprou?".

**NARRAÇÃO:**
Imagine acordar com a notícia de que a sua corretora sofreu intervenção. A primeira pergunta é: e as minhas cotas? A resposta depende de uma coisa que quase ninguém olha ao abrir a conta: quem guarda o ativo, em nome de quem, e quando ele passou de fato a ser seu. Esta aula responde a isso.

### 2. O conceito: três papéis (≈ 1 min 50 s)

**TELA:** três peças em fila. "CORRETORA · leva a sua ordem até a bolsa; mantém a sua conta financeira". "CUSTÓDIA · a Central Depositária da B3 registra o ativo numa conta individualizada em seu nome (CPF); o custodiante, em geral a própria corretora, faz a ponte". "LIQUIDAÇÃO · a troca de verdade: o ativo vai para o comprador e o dinheiro para o vendedor, D+2 (dois dias úteis depois do negócio)". Rodapé: "CVM, Guia Como funciona a bolsa (2020); Portal do Investidor".

**NARRAÇÃO:**
Por trás de cada compra na bolsa há três papéis.
O primeiro é a **corretora**. Você já sabe que não entra na bolsa sozinho. A corretora, ou uma distribuidora, recebe a sua ordem e a leva ao sistema da B3. Ela também mantém a sua conta financeira, onde fica o dinheiro que você transfere para investir e o que recebe ao vender.
O segundo é a **custódia**: quem guarda o registro de que aquele ativo é seu. Hoje não existe certificado em papel. A ação ou a cota é só um registro eletrônico, numa conta individualizada, aberta no seu nome e no seu CPF, na **Central Depositária** da B3. Você não fala direto com ela: fala com um **custodiante**, que quase sempre é a própria corretora.
O terceiro é a **liquidação**: o momento em que a troca acontece de verdade. Quando a sua ordem fecha, o negócio está feito, mas o ativo e o dinheiro só trocam de mão dois dias úteis depois. O mercado chama isso de **D mais dois**. Você viu a notação D mais N na aula de liquidez: D é o dia do negócio.
Juntando: a corretora leva a ordem, a B3 liquida, e o ativo fica registrado em seu nome, não no nome da corretora.

### 3. Exemplo real: o calendário da liquidação (≈ 1 min 20 s)

**TELA:** um calendário. "Segunda (D): você compra 20 cotas; a ordem fecha às 11h". "Terça (D+1): nada muda na custódia". "Quarta (D+2): o dinheiro sai da sua conta na corretora; as cotas entram na sua conta de custódia". Uma variação: "compra na sexta → D+2 é a terça". Depois, uma régua histórica: "até mai/2019: D+3 · desde 27/05/2019: D+2 · previsto para fev/2028: D+1". Rodapé: "B3, notícias de 02/03/2018 e 05/09/2025".

**NARRAÇÃO:**
Veja o calendário de uma compra.
Na segunda-feira você compra vinte cotas, e a ordem fecha às onze da manhã. Esse é o dia D. O negócio está fechado: o preço não muda mais.
Na quarta-feira, dois dias úteis depois, a liquidação acontece. O dinheiro sai da sua conta na corretora, e as cotas entram na sua conta de custódia. Se a compra for numa sexta, os dois dias úteis caem na terça seguinte. Feriado não conta.
Na venda é o espelho: você vende hoje e o dinheiro fica disponível na corretora dois dias úteis depois.
Esse prazo já foi maior. Até maio de 2019, o mercado à vista de renda variável da B3 liquidava em três dias úteis. Desde então, em dois. E a B3 anunciou, em setembro de 2025, um projeto para passar a um dia útil, previsto para fevereiro de 2028. Quando a regra mudar, a lógica desta aula continua a mesma: muda só o número.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois lados. "Você ganha: o ativo registrado no seu CPF, fora do patrimônio da corretora; uma câmara que garante a troca". "Você abre mão: o dinheiro e o ativo só trocam em D+2; a corretora é escolha sua, e o dinheiro parado nela não tem FGC".

**NARRAÇÃO:**
O desenho protege o ativo: ele fica registrado no seu nome, fora do patrimônio da corretora. Em troca, você aceita duas coisas. A troca não é na hora, leva dois dias úteis. E o dinheiro que você deixa parado na conta da corretora não é um depósito em banco, então não tem a garantia do FGC que você viu no módulo dois. A proteção dele é outra, e é parte do aprofundamento.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "dinheiro parado na corretora é dinheiro esperando ordem; não é reserva".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: não use a conta da corretora como lugar de guardar dinheiro. Transfira quando for investir, e não deixe a reserva de emergência parada ali. Saldo parado não rende e tem uma proteção mais estreita do que um depósito em banco.

### 6. Aprofundando (≈ 5 min 15 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · abrir conta e escolher a corretora", "A2 · a custódia por dentro", "A3 · a liquidação por dentro", "A4 · se a corretora quebrar: o MRP", "A5 · transferir a custódia, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a corretora leva a ordem, a Central Depositária guarda o registro em seu nome, e a troca acontece em dois dias úteis. Agora, cinco partes: abrir conta e escolher a corretora, a custódia e a liquidação por dentro, o que acontece se a corretora quebrar, e como mudar de corretora, com as crenças erradas.

#### A1 — Abrir conta e escolher a corretora

**TELA:** um checklist de abertura: "cadastro com documento e CPF; questionário de perfil (módulo 17)"; "a conta financeira na corretora: o dinheiro entra por transferência de uma conta sua"; "o código de cliente e o cadastro na B3, feito pela corretora". Ao lado, "como conferir a corretora": "1 · B3: busca de participantes autorizados (b3.com.br → participantes)"; "2 · CVM: Cadastro Geral (aula 2.1 A5)"; "3 · Banco Central: instituição autorizada (aula 2.1 A5)". Rodapé: "CVM, Guia Como funciona a bolsa (2020)".

**NARRAÇÃO:**
Para investir na bolsa, o primeiro passo é abrir conta numa corretora ou distribuidora. É um cadastro, com documento e CPF, e um questionário sobre você que o curso discute no último módulo. A corretora então cadastra você na B3, e é daí que nasce a sua conta de custódia.
O dinheiro entra na conta da corretora por transferência de uma conta sua. Guarde essa ideia, porque ela volta na aula de golpes.
E antes de abrir, confira a corretora em três lugares. A B3 tem uma busca de participantes autorizados a operar nos mercados dela. A CVM tem o Cadastro Geral, que você usou na aula do sistema financeiro. E o Banco Central tem a busca de instituições autorizadas. Corretora que não aparece nesses lugares não é corretora.
Custos e serviços variam entre corretoras e entre pacotes da mesma corretora. Os custos têm aula própria neste módulo.

#### A2 — A custódia por dentro

**TELA:** um prédio de três andares. Topo: "Central Depositária da B3 · titularidade fiduciária · controle individual por investidor (beneficiário final)". Meio: "custodiante (em geral, a corretora) · faz os atos perante a depositária". Base: "você · conta individualizada no seu CPF". Setas de "eventos" descendo: "rendimentos, dividendos, desdobramentos chegam pela depositária". Etiqueta: "o ativo não entra no patrimônio da corretora".

**NARRAÇÃO:**
A custódia tem três andares.
No alto está a **Central Depositária** da B3. A CVM explica que ela assume a titularidade fiduciária dos ativos. Em palavras simples: ela guarda o registro em confiança, por conta de cada dono, com controle individual para cada investidor. É ela que repassa os rendimentos de um fundo imobiliário ou os dividendos de uma ação.
No meio está o **custodiante**, autorizado a agir perante a depositária. Em geral é a própria corretora.
Embaixo está você, com a conta no seu CPF.
A consequência mais importante é esta: a cota que você comprou não é da corretora. Ela fica registrada em seu nome. É isso que permite, como você vai ver adiante, conferir as suas posições direto na B3, sem depender só do extrato da corretora.

#### A3 — A liquidação por dentro

**TELA:** uma câmara no centro, rotulada "Clearing da B3", com compradores de um lado e vendedores do outro. Setas: "o comprador entrega o dinheiro à câmara; o vendedor entrega o ativo à câmara; a câmara entrega a cada um o que é seu". Uma nota: "o negócio fecha em D; a entrega é em D+2". Depois, três contrastes: "cota de FII e ação (mercado à vista de bolsa): D+2"; "Tesouro Direto: pedido até 13h em dia útil, D+0 (aula 0.4 A2)"; "fundo aberto: prazo do regulamento, como D+5 (aula 2.5 A1)". Uma etiqueta: "D+2 vale para a cota de FII [análise: a B3 fala em 'mercado à vista de renda variável']".

**NARRAÇÃO:**
Quem faz a troca de verdade é a câmara da B3, a **clearing**. Ela fica no meio: recebe o dinheiro de quem comprou, recebe o ativo de quem vendeu, e entrega a cada um o que é seu. Por isso você não corre o risco de pagar e não receber de um desconhecido do outro lado: a câmara tem uma estrutura de garantias para isso.
O negócio fecha no dia D, com o preço travado. A entrega é em D mais dois. A B3 fala em mercado à vista de renda variável, que é onde se negociam ações e cotas de fundos imobiliários; por isso usamos o mesmo prazo para as cotas.
Compare com o que você já conhece. O Tesouro Direto, pedido até a uma da tarde de um dia útil, cai no mesmo dia. Um fundo aberto pode ter resgate em D mais cinco, conforme o regulamento. Cada mercado tem o seu prazo, e saber o prazo é saber quando o dinheiro está disponível para outra coisa.
Na prática, se você vende cotas numa segunda para pagar uma conta, o dinheiro só está livre na corretora na quarta. E ainda precisa ser transferido para o seu banco.

#### A4 — Se a corretora quebrar: o MRP

**TELA:** dois cofres. Cofre 1: "os ativos · ficam em seu nome na Central Depositária, mesmo na liquidação extrajudicial da corretora · você pede a transferência para outra". Cofre 2: "o dinheiro parado na corretora · não é depósito bancário: sem FGC [análise; aula 2.8 A1] · MRP: até R$ 200 mil por ocorrência (desde 2024; antes, R$ 120 mil)". Uma lista "o MRP cobre": "ordem não executada ou executada errado"; "uso indevido do seu dinheiro ou dos seus ativos"; "intervenção ou liquidação da corretora pelo Banco Central"; "encerramento das atividades". Uma lista "não cobre": "queda de preço"; "Tesouro Direto, CDB, LCI, LCA, fundos abertos"; "operações fora da bolsa". Rodapé: "pedido à BSM, em até 18 meses do fato; não é automático; recurso à CVM".

**NARRAÇÃO:**
Agora, a pergunta da abertura: e se a corretora quebrar?
Os **ativos** estão protegidos pelo desenho da custódia. A CVM escreve com todas as letras: mesmo quando é decretada a liquidação extrajudicial de uma corretora, os ativos do investidor continuam em seu nome na Central Depositária. Você pede a transferência para outra corretora e segue com eles.
O **dinheiro parado** na conta da corretora é outra história. Ele não é um depósito em banco, e o FGC, como você viu, cobre depósitos, poupança e títulos de banco, não saldo em corretora. Para esse dinheiro, e para erros da corretora, existe o **Mecanismo de Ressarcimento de Prejuízos**, o **MRP**, administrado pela BSM, uma empresa ligada à B3. Ele cobre prejuízos de erro ou omissão da corretora: uma ordem que não foi executada ou foi executada errado, o uso indevido do seu dinheiro ou dos seus ativos, e a intervenção ou liquidação da corretora pelo Banco Central. O limite é de duzentos mil reais por ocorrência desde 2024; antes era cento e vinte mil.
E o que o MRP não cobre: queda de preço, que é risco de mercado, seu; e o que não é negociado em bolsa, como Tesouro Direto, CDB, LCI, LCA e fundos abertos. Ele também não é automático: você faz o pedido à BSM em até dezoito meses do fato, e, se for negado, pode recorrer à CVM.

#### A5 — Transferir a custódia, e as crenças erradas

**TELA:** um passo a passo: "1 · abra conta na corretora nova"; "2 · peça a transferência de custódia, pelos procedimentos da corretora que vai receber (pedido de transferência de ativos)"; "3 · confira as posições na nova corretora e na B3 (aula 4.7)". Uma nota: "não precisa vender para mudar de corretora". Depois, quatro frases que ganham ✗: "minhas cotas estão na corretora", "se a corretora quebrar, perco tudo", "o FGC cobre o saldo na corretora", "comprei hoje, já posso dispor do dinheiro da venda amanhã".

**NARRAÇÃO:**
Mudar de corretora não exige vender. Você abre conta na nova e pede a **transferência de custódia**, seguindo os procedimentos que a corretora que vai receber indica e as regras da depositária da B3. As posições passam de um custodiante para o outro, ainda no seu nome. Depois, confira as posições, e a aula sete deste módulo mostra onde.
E as crenças erradas.
"As minhas cotas estão na corretora." Estão registradas no seu nome, na Central Depositária. A corretora é a ponte.
"Se a corretora quebrar, perco tudo." Os ativos seguem seus. O risco maior é o dinheiro parado, que tem o MRP até o limite, mas sem a mesma rapidez de quem não deixa dinheiro parado.
"O FGC cobre o saldo na corretora." Não cobre: saldo em corretora não é depósito bancário.
"Vendi hoje, o dinheiro está livre amanhã." Só em dois dias úteis, na corretora, e depois vem a transferência para o banco.

### 7. Com a IA (≈ 1 min 40 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: usar a IA para montar o calendário de uma operação e conferir. Depois, o aprofundamento: proteção da custódia e do dinheiro parado, onde a IA mais erra.

#### IA1 — o básico com a IA

**TELA:** a pergunta: "Vou vender cotas de um fundo imobiliário na sexta-feira, 18/12/2026, e preciso do dinheiro no meu banco. Quando ele fica disponível? Considere os dias sem pregão da B3." A resposta aparece com um calendário. Marcas: "conta dias úteis, não corridos ✓"; "D+2 = terça, 22/12 ✓ (domingo, 20/12, seria ✗)"; "separou 'livre na corretora' da transferência ao banco ✓". Lista "confira": "1 · ela usou dias úteis?"; "2 · conferiu o calendário de feriados da B3?"; "3 · separou 'na corretora' de 'no meu banco'?".

**NARRAÇÃO:**
Um uso simples: montar o calendário de uma venda. Diga o dia, o ativo e onde você quer o dinheiro, e peça que ela considere os feriados da bolsa.
Confira três pontos. Se ela contou dias úteis, e não dias corridos. Se usou o calendário de feriados da B3, que ela pode não conhecer para o ano certo: peça que ela diga qual calendário usou e confira no site da B3. E se separou o dinheiro livre na corretora, em D mais dois, da transferência para o seu banco, que vem depois.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos, cada um com o "confira" ao lado. "1 · Se minha corretora sofrer liquidação extrajudicial, o que acontece com minhas cotas e com meu saldo?" Confira: "cotas seguem em meu nome na Central Depositária ✓; 'o FGC cobre o saldo' ✗; MRP com limite de R$ 200 mil por ocorrência ✓, 'R$ 120 mil' = número antigo ✗". "2 · O MRP cobre a queda de 30% de uma ação que comprei por indicação da corretora?" Confira: "queda de preço não é coberta ✓; distinguir de ordem executada errado ✓". "3 · Qual o ciclo de liquidação das ações na B3 hoje?" Confira: "D+2 ✓; 'D+1 já vale' ✗ (previsto para fev/2028); 'D+3' ✗ (antigo)". Rodapé: "peça a fonte e a data de cada número".

**NARRAÇÃO:**
Agora, três pedidos do aprofundamento.
Primeiro, pergunte o que acontece com as cotas e com o saldo se a corretora for liquidada. Confira se ela separou as duas coisas: as cotas seguem em seu nome na depositária; o saldo depende do MRP. Dois erros comuns aqui: dizer que o FGC cobre o saldo, e citar o limite antigo do MRP, de cento e vinte mil reais. O limite é de duzentos mil por ocorrência desde 2024.
Segundo, teste o alcance do MRP: uma ação caiu trinta por cento, ele cobre? Não: queda de preço é risco de mercado. Confira se a IA distingue isso de uma ordem que a corretora executou errado, que é coberta.
Terceiro, pergunte o ciclo de liquidação de hoje. A IA pode dizer D mais três, que é antigo, ou D mais um, que é só o previsto para 2028. Peça a fonte e a data. Número de regra de mercado muda: a IA pode estar certa sobre o passado e errada sobre hoje.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a corretora leva a sua ordem; a Central Depositária da B3 registra o ativo no seu CPF; e a troca acontece em dois dias úteis. Se a corretora quebrar, os ativos seguem seus; o dinheiro parado conta com o MRP, até o limite.
Na próxima aula, a tela onde a ordem nasce: o home broker, o livro de ofertas e o spread.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você compra ações numa quinta-feira sem feriado na semana seguinte. Em que dia o dinheiro sai da sua conta na corretora e as ações entram na sua custódia? *(→ §3, A3)*
2. Sua corretora sofre liquidação extrajudicial. Você tem 300 cotas de FII e R$ 18 mil de saldo parado. O que acontece com cada um? *(→ A4)*
3. Você comprou uma ação que caiu 40% e quer acionar o MRP. Ele cobre? Em que caso o MRP cobriria um prejuízo seu nessa ação? *(→ A4)*

<details><summary>Respostas</summary>

1. Na segunda-feira seguinte (D+2 em dias úteis: sexta é D+1, segunda é D+2). (§3, A3)
2. As cotas continuam em seu nome na Central Depositária; você pede a transferência para outra corretora. O saldo não tem FGC; o caminho é o MRP, até R$ 200 mil por ocorrência, com pedido à BSM em até 18 meses. (A4)
3. Não: queda de preço é risco de mercado. Cobriria se o prejuízo viesse de erro ou omissão da corretora, por exemplo uma ordem executada errado ou não executada. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha uma corretora (a sua, se tiver) e confira-a na busca de participantes da B3 e no Cadastro Geral da CVM. Anote em qual categoria ela aparece (A1).
2. No contrato ou na página de ajuda dessa corretora, ache quem é o custodiante dos ativos negociados em bolsa e escreva os três andares da custódia para o seu caso (A2).
3. Monte o calendário de uma venda hipotética numa sexta-feira da semana de um feriado à sua escolha, consultando o calendário de negociação da B3: em que dia o dinheiro fica livre na corretora? (§3, A3)

## Frase-resumo

> **A corretora leva a ordem, a Central Depositária da B3 registra o ativo no seu CPF e a troca acontece em D+2; se a corretora quebrar, os ativos seguem seus e o dinheiro parado conta com o MRP, até o limite.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Corretora / distribuidora | intermediário autorizado que leva a sua ordem à bolsa e mantém a sua conta financeira |
| Custódia | a guarda do registro de que um ativo é seu |
| Central Depositária da B3 | onde fica o registro de cada ativo de bolsa, numa conta individualizada por investidor |
| Custodiante | quem age em seu nome perante a depositária; em geral, a própria corretora |
| Ativo escritural | ativo sem certificado em papel, só registrado em conta |
| Liquidação | a entrega do ativo ao comprador e do dinheiro ao vendedor |
| D+2 | a liquidação acontece dois dias úteis depois do dia do negócio (D) |
| Clearing (câmara) | a parte da B3 que fica no meio da troca e garante a entrega dos dois lados |
| MRP | Mecanismo de Ressarcimento de Prejuízos: cobre erros da corretora e, na liquidação dela, o dinheiro parado; até R$ 200 mil por ocorrência |
| BSM | empresa ligada à B3 que administra o MRP |
| Transferência de custódia | levar os ativos de uma corretora para outra, sem vender |
