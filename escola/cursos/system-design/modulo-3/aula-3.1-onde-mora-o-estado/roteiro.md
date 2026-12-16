# Aula 3.1 — Onde mora o estado

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Dados: o básico que ninguém pode pular |
| Duração-alvo | ~11,5 min de narração (≈ 2008 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando"), mais as pausas de interação |
| Objetivo | Ao final, o aluno distingue, num app real, o que é guardado (banco), o que é calculado (servidor) e o que é temporário (memória, cache), usando a pergunta "se sumir agora, o que se perde?". Sabe também que a tela pode ler uma cópia, mas a decisão lê a fonte. |
| Pré-requisito | Módulo 0 (aula 0.2) · aula 1.4 (cliente e servidor) |
| Fontes (internas, não narradas) | DDIA cap. 1 (pp. 1–3, fig. 1-1: banco, cache e código da aplicação como um sistema de dados) · S3 L04 (cache-aside; insights I1-78, I1-79) · S3 L05 (camada sem estado, `s3-expert-course-part2.md`) · conhecimento de livro-texto: sessão em memória vs armazenamento compartilhado, serviços sem estado, preço registrado no pedido · E1, vídeo `E1:V03` [07:31–08:31] (o saldo como reflexo do extrato: estado derivado) · exemplo genérico nosso (mensagem de chat apagada que sobrevive na notificação, no índice de busca e no backup) · LGPD, Lei 13.709/2018, art. 6º, III (necessidade/minimização). Versão precisa ensinada: o fenômeno é proliferação de cópias derivadas; minimização é coletar só o necessário · E1, caixa de ferramentas (privada): "decisão lê a fonte da verdade; tela lê cópia" (ES [24:30–26:00]) · conhecimento de livro-texto: dado derivado guardado (saldo materializado) atualizado na mesma transação; estado na memória do processo |
| Aplicação de referência | carrinho do Mercado Livre (banco, sessão, cache), real (ver `../../APLICACOES-DE-REFERENCIA.md`). Só comportamento observável pelo usuário; nada sobre a arquitetura interna do app. Extrato bancário (saldo como soma das linhas), genérico. Mensagem de chat apagada que deixa rastro, genérico. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo (15 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): saldo como reflexo do extrato (estado derivado) e "toda cópia tem vida própria" (proliferação de cópias derivadas, minimização) no "Da prática"; saiu o conselho do preço em cache. · exemplo trocado por um genérico (decisão do dono), 2026-12-04: "toda cópia tem vida própria" usa uma mensagem de chat apagada (notificação, índice de busca, backup). · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): dado derivado guardado (saldo) com a fonte clara e na mesma transação; "a tela lê cópia, a decisão lê a fonte"; bloco novo "Com a IA" (estado na memória do processo; decisão lida do cache); teste reescrito com cenários; exercício ganha o passo da decisão · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas (`banco-de-perguntas.md`); "Para aprofundar" A1–A4 (conta de guardar × recalcular e conferência; cache × derivado guardado e validade; como descobrir onde mora um dado; estado no aparelho); 2 termos no glossário; ponteiros no teste; exercício aponta para A3; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** a peça **Cliente** desenhada como um celular, com um carrinho de compras genérico: três produtos e o total "R$ 287,00" (valores de exemplo). O celular sai de cena; entra a peça Cliente desenhada como um notebook, com o mesmo carrinho e os mesmos três produtos. Uma pergunta aparece no topo: "onde estavam os três produtos?".

**NARRAÇÃO:**
Você coloca três produtos no carrinho pelo celular, fecha o app e, à noite, abre o site no computador. Os três produtos estão lá.
Onde eles estavam esse tempo todo? Não só no seu celular, senão o computador não saberia deles.
Essa pergunta tem nome em arquitetura: **onde mora o estado?**

### 2. O conceito: guardado, calculado, temporário (≈ 1 min 15 s)

**TELA:** três colunas. "Guardado", com a peça Banco de dados. "Calculado", com a peça **Servidor (API)** e um cartão de extrato: três linhas (+500, −120, −80) e, embaixo, "saldo = 300" como soma das linhas (valores de exemplo). "Temporário", com a peça Cache e um retângulo cinza com o rótulo "memória". Cada coluna acende quando é narrada. No fim, uma faixa atravessa as três: "se sumir agora, o que se perde?".

**NARRAÇÃO:**
**Estado** é tudo aquilo que o sistema precisa lembrar entre uma ação e outra. E ele mora em três lugares diferentes.
**Primeiro: o que é guardado.** Fica no banco de dados, gravado em disco, e sobrevive a um servidor que reinicia ou cai. É a fonte da verdade: se o banco diz que o carrinho tem três itens, ele tem três itens.
**Segundo: o que é calculado.** É o que o servidor produz na hora, a partir do que está guardado. O total do carrinho, por exemplo: o preço de cada item vezes a quantidade, tudo somado. Não precisa ser guardado, porque dá para calcular de novo a qualquer momento. O saldo da sua conta é outro exemplo: ele é o reflexo das linhas do extrato, a soma de tudo o que entrou e saiu.
**Terceiro: o que é temporário.** Fica na memória do servidor ou num cache. É rápido, mas pode sumir: o servidor reinicia, a memória enche, o cache expira. Por isso, o temporário precisa ser uma cópia, ou algo que dá para refazer.
Para separar os três, use uma pergunta só: **se isso sumir agora, o que se perde?** Se a resposta for "a informação, para sempre", o lugar dela é o banco. Se for "só o tempo de refazer", ela pode ser calculada ou temporária.

### 3. Exemplo real: o carrinho (≈ 1 min 15 s)

**TELA:** três camadas da esquerda para a direita: Cliente (celular), Servidor (API) e Banco de dados, com a peça Cache ao lado do servidor. Etiquetas deslizam, uma por vez, para a sua camada: "itens do carrinho" vai para o Banco de dados; "total e frete" vai para o Servidor (API); "dados de um produto muito visitado" vai para o Cache; "quem está logado" vira um cartão "sessão" dentro da memória do servidor. Depois, um segundo servidor aparece; uma requisição cai nele e o cartão "sessão" não está lá (um ponto de interrogação). Por fim, a etiqueta "total" sai do Servidor (API) e entra no Banco de dados, presa a um cartão "pedido fechado".

**NARRAÇÃO:**
Vamos aplicar isso a um carrinho como o do Mercado Livre.
Os itens do carrinho são **guardados**. Eles aparecem no computador porque estão do lado do servidor, ligados à sua conta, e não só no aparelho.
O total e o frete são **calculados**. O servidor soma os preços e consulta o frete quando você abre o carrinho. Se o preço de um produto mudou desde ontem, o total já vem certo.
Os dados de um produto muito visitado podem ficar num **cache**, que é temporário. Se o cache for apagado, nada se perde: o servidor busca de novo no banco, só que um pouco mais devagar.
A **sessão**, que é a informação de quem está logado, é um caso interessante. Se ela mora só na memória de um servidor e esse servidor reinicia, você é deslogado. E se existem dois servidores, a próxima requisição pode cair no outro, que não conhece você. Por isso, sistemas maiores tiram a sessão da memória do servidor: guardam num lugar compartilhado, ou num token que viaja com cada requisição.
Agora, um detalhe que separa quem entendeu: quando você fecha a compra, o total **deixa de ser calculado e passa a ser guardado**. O pedido registra o preço daquele momento. Se amanhã o preço mudar, o seu pedido não pode mudar junto. Um fato do passado não se recalcula.

### 4. O que você abre mão (≈ 1 min 10 s)

**TELA:** uma balança com três pratos em sequência. "Guardar": seguro, mais lento, duas versões para manter iguais. "Calcular": sempre atual, gasta processamento a cada pedido. "Temporário": rápido, mas pode estar velho ou sumir. Cada prato desce quando o seu preço é narrado. Depois, o cartão de extrato ganha, ao lado, um cartão "saldo guardado"; a moldura tracejada "transação" envolve a linha nova do extrato e o saldo novo, e os dois mudam juntos. Por fim, a tela se divide: à esquerda, "a tela lê" com a peça Cache e o rótulo "restam 3 unidades"; à direita, "a decisão lê" com a peça Banco de dados e o rótulo "pode vender?". Embaixo, a faixa: "perder o cache: mais lento, nunca errado".

**NARRAÇÃO:**
Cada lugar cobra um preço.
Guardar é seguro, mas é o caminho mais lento e ocupa espaço. E se você guarda algo que também dá para calcular, passa a ter duas versões que precisam concordar.
Calcular está sempre atualizado, mas gasta processamento em toda requisição. Com milhões de pessoas abrindo o carrinho, isso pesa.
E o temporário é rápido justamente porque não tem garantia: o cache pode estar mostrando um dado velho, e a memória pode sumir.
Na prática, muitas vezes se guarda também o que dá para calcular. Somar milhões de linhas de extrato a cada abertura do app sai caro, então o saldo fica guardado. Tudo bem, desde que esteja claro quem é a fonte: o extrato. E a linha nova e o saldo novo mudam juntos, na mesma transação, o assunto da aula 3.3.
Daí sai uma regra que vale o módulo inteiro: **a tela pode ler uma cópia; a decisão lê a fonte.** Mostrar "restam três unidades" a partir de um cache, tudo bem. Decidir se ainda dá para vender, só no banco. Perder um cache pode deixar o app mais lento, mas nunca pode deixá-lo errado.
Decidir onde cada dado mora é decidir qual desses preços você aceita.

### 5. Da prática (≈ 55 s)

**TELA:** dois servidores lado a lado, os dois vazios por dentro. Setas de requisição alternam entre eles. A sessão e o carrinho ficam fora, embaixo, no Banco de dados e no Cache compartilhados. Um terceiro servidor entra, um dos antigos sai, e nenhuma requisição se perde. Depois, outra cena: um cartão "mensagem do chat" (a fonte) e, saindo dele, cópias que se espalham: "notificação já entregue", "índice de busca", "backup de ontem à noite". A fonte é apagada e fica tracejada; as cópias continuam acesas, formando um rastro. No fim, um carimbo: "colete só o necessário".

**NARRAÇÃO:**
Dois conselhos de quem trabalha com isso.
O primeiro: **deixe o servidor sem estado**, o que em inglês se chama *stateless*. Tudo o que precisa sobreviver vai para fora dele, para o banco ou para um cache compartilhado. Assim, qualquer servidor atende qualquer requisição, e dá para ligar mais servidores ou desligar um sem que ninguém perceba. Isso volta no módulo de desempenho.
O segundo: **toda cópia tem vida própria**. Pense numa mensagem apagada num chat. Ela sumiu da conversa, mas o texto continua na notificação que já foi entregue no aparelho do outro lado, no índice de busca do servidor e no backup de ontem à noite. Apagar a fonte não apagou as cópias.
Isso tem nome: proliferação de cópias derivadas. Cache, log e arquivo temporário também são cópias. Antes de criar uma, pergunte quem vai apagá-la. E a melhor defesa vem antes: coletar só o dado necessário, o que a LGPD chama de **minimização**.

### 6. Aprofundando (≈ 5 min 5 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Quatro cartões: "A1 · guardar ou recalcular? a conta", "A2 · cache × dado derivado guardado", "A3 · como descobrir onde mora um dado", "A4 · o aparelho também guarda estado".

**NARRAÇÃO:**
Até aqui, o básico: todo dado é guardado, calculado ou temporário, e cada cópia tem um preço. Agora, vamos aprofundar em quatro partes. A conta de guardar ou recalcular. A diferença entre um cache e um dado derivado guardado. Como descobrir onde mora um dado num app real. E o estado que fica no próprio aparelho.

#### A1 — Guardar ou recalcular? Faça a conta

**TELA:** um banco digital (valores de exemplo): "2 milhões de clientes · 3.000 linhas de extrato por cliente · 4 aberturas do app por dia". Duas colunas. "Recalculando sempre: 2.000.000 × 4 × 3.000 = **24 bilhões de linhas** por dia". "Com o saldo guardado: 2.000.000 × 4 = **8 milhões de leituras de uma linha**". Depois, um lançamento entra e grava duas coisas, "linha do extrato" e "saldo novo", dentro de uma moldura "mesma transação (aula 3.3)".

**NARRAÇÃO:**
A gente disse que somar o extrato inteiro a cada abertura do app sai caro. Dá para medir quanto.
Imagine um banco digital com dois milhões de clientes. Cada cliente tem, em média, três mil linhas de extrato, e abre o app quatro vezes por dia.
Recalculando sempre: dois milhões, vezes quatro, vezes três mil. São **vinte e quatro bilhões de linhas** lidas e somadas por dia, só para mostrar o saldo.
Com o saldo guardado: dois milhões vezes quatro. São **oito milhões de leituras de uma linha só**.
O preço do saldo guardado aparece na escrita. Cada lançamento passa a gravar duas coisas, a linha do extrato e o saldo novo. E as duas precisam mudar juntas, na mesma transação. Isso é a aula 3.3.

**TELA:** a regra de decisão: "guarde o dado derivado quando ele é lido muito mais vezes do que muda e recalcular custa caro". Dois contraexemplos: "carrinho com 5 itens: somar 5 números" e "dado que muda o tempo todo" → "calcule na hora". Depois, uma etiqueta "fonte: o extrato" presa à tabela. Por fim, a conferência: soma do extrato × saldo guardado; quando discordam, o selo "vale o extrato", o saldo é refeito, e uma lupa procura "o caminho do código que mudou um sem o outro".

**NARRAÇÃO:**
A regra de decisão: **guarde o dado derivado quando ele é lido muito mais vezes do que muda, e recalcular custa caro.**
Calcule na hora quando a conta é pequena. O total de um carrinho com cinco itens é somar cinco números. Ou quando o dado muda o tempo todo.
E escreva, num lugar que o time leia, **quem é a fonte**. Com isso, dá para fazer uma **conferência**, também chamada de reconciliação. De tempos em tempos, você soma o extrato e compara com o saldo guardado. Se os dois discordarem, vale o extrato. O saldo é refeito a partir dele, e alguém procura o caminho do código que mudou um sem o outro.

#### A2 — Cache e dado derivado guardado: duas cópias, dois contratos

**TELA:** duas cópias lado a lado, "cache" e "dado derivado guardado (saldo na tabela de contas)". A tabela se monta, linha por linha:

| | Cache | Dado derivado guardado (ex.: saldo na tabela de contas) |
|---|---|---|
| Onde mora | na memória (de um serviço de cache ou do próprio servidor) | no banco, em disco |
| Pode sumir? | sim: reinício, memória cheia, validade vencida | não: sobrevive como qualquer dado guardado |
| Pode estar velho? | sim, até a validade acabar | não, se muda na mesma transação que a fonte |
| Como fica em dia | expira, ou alguém o apaga quando a fonte muda | muda junto com a fonte, na mesma transação |
| Pode decidir? | não: só serve para mostrar | pode, porque mora no banco e muda junto com a fonte (a aula 3.3 mostra como) |

**NARRAÇÃO:**
Os dois são cópias de algo que dá para refazer. A diferença está no que cada um promete.
O cache mora na memória, de um serviço de cache ou do próprio servidor. Ele pode sumir: num reinício, com a memória cheia, ou quando a validade vence. E pode estar velho, até a validade acabar. Ele fica em dia expirando, ou quando alguém o apaga porque a fonte mudou. Por isso, o cache não decide nada: só serve para mostrar.
O dado derivado guardado, como o saldo na tabela de contas, mora no banco, em disco. Ele não some: sobrevive como qualquer dado guardado. E não fica velho, se muda na mesma transação que a fonte. Por isso ele pode decidir. A aula 3.3 mostra como.

**TELA:** uma linha do tempo. "9:00:00 cópia feita (validade 60 s)" · "9:00:20 preço muda na fonte" · "9:01:00 cópia vence". O trecho entre 9:00:20 e 9:01:00 fica vermelho: "40 s de preço velho na tela". Depois, a mudança é arrastada para logo depois de 9:00:00, e o trecho vermelho cresce até quase 60 s: "pior caso: a validade inteira". Por fim, um cartão "Steam, 2015 (aula 1.6 §6)": a página de conta de um usuário entregue a outros.

**NARRAÇÃO:**
A **validade** do cache, em inglês *TTL*, de *time to live*, é por quanto tempo ele serve a cópia sem perguntar à fonte. É a mesma ideia da validade do DNS, da aula 1.5.
Atenção a um detalhe: ela conta a partir do momento em que **a cópia foi feita**, não do momento em que a fonte mudou.
Exemplo: validade de sessenta segundos, cópia feita às nove em ponto, e o preço mudou às nove e vinte segundos. A página pode mostrar o preço velho até nove e um minuto. Ou seja, por quarenta segundos depois da mudança. No pior caso, quando a fonte muda logo depois da cópia, o atraso chega à validade inteira. Escolher a validade é escolher quanto atraso você aceita na tela.
E uma cópia também erra de outro jeito: entregando o dado para a pessoa errada. É o caso público da Steam, em 2015, que você viu na aula 1.6. Um cache compartilhado serviu páginas de conta de um usuário para outros.

#### A3 — Como descobrir onde mora um dado

**TELA:** quatro testes, cada um com um ícone. "1. outro aparelho: apareceu → servidor; não apareceu → só no aparelho". "2. sair e entrar (ou janela anônima): o que some era do aparelho ou da sessão". "3. modo avião: o que ainda aparece é cópia no aparelho; o que não completa (pagar, enviar) depende do servidor". "4. o tempo, de um dia para o outro: mudou com a regra (total do carrinho) → calculado; ficou congelado (valor do pedido de ontem) → guardado".

**NARRAÇÃO:**
Agora, um jeito de descobrir onde mora um dado sem ver o código. São quatro testes, num app real.
Um: **outro aparelho**. Entre na mesma conta em outro celular ou navegador. O dado apareceu? Então ele mora do lado do servidor, guardado. Não apareceu? Ele mora só no aparelho, e se perde quando você troca de aparelho.
Dois: **sair e entrar**. Saia da conta e entre de novo, ou abra uma janela anônima. O que some era do aparelho, ou da sessão.
Três: **modo avião**. O que o app ainda mostra sem internet é uma cópia guardada no aparelho. O que não completa, como pagar ou enviar, depende do servidor.
Quatro: **o tempo**. Compare de um dia para o outro. O valor mudou sozinho quando a regra mudou, como o total do carrinho com o preço novo? É calculado. Ficou congelado, como o valor do pedido de ontem? É guardado.

**TELA:** um arquivo do servidor com três linhas no topo acesas: `carrinhos = {}`, `sessoes = {}`, `lista_global = []`, e o rótulo "estado na memória do processo". Um botão "reiniciar o servidor"; depois do reinício, os dicionários aparecem vazios.

**NARRAÇÃO:**
E no código, o seu ou o que a IA escreveu? Procure variáveis no topo de um arquivo do servidor que acumulam dados de usuários: um dicionário de carrinhos, um de sessões, uma lista global. Isso é estado na memória do processo.
A prova é simples: **reinicie o servidor** e repita a ação. O que sumiu morava na memória.

#### A4 — O aparelho também guarda estado, e nunca é a fonte

**TELA:** um celular com três gavetas: "rascunho da mensagem", "preferências", "carrinho de quem não entrou na conta", todas com o rótulo "cópia ou temporário". Uma mão apaga uma gaveta; outra mão edita o preço dentro do carrinho. Uma seta leva ao servidor só "itens e quantidades"; o servidor busca os preços no banco e calcula o total. Um selo: "módulo 4: segurança".

**NARRAÇÃO:**
Por fim, o aparelho. O celular e o navegador também guardam coisas: o rascunho de uma mensagem, as suas preferências, às vezes o carrinho de quem ainda não entrou na conta.
Tudo isso é cópia ou temporário. O usuário pode apagar, pode trocar de aparelho. E pode **alterar** o que está ali.
Por isso, o servidor nunca aceita do aparelho um preço ou um total. Ele recebe os itens e as quantidades, lê os preços do banco e calcula. O módulo quatro volta a esse ponto, com segurança.

### 7. Com a IA (≈ 1 min 15 s)

#### IA1 — o básico com a IA

**TELA:** o terminal com o Claude Code, como exemplo de assistente. O pedido, em texto: "Para a tela do carrinho deste app: o que é guardado, o que é calculado e o que é temporário? Se cada coisa sumir, o que se perde?" A resposta, curta, em três linhas: "Guardado: os itens e as quantidades, no banco. Calculado: o total. Temporário: o cupom digitado e ainda não aplicado." Um cartão "confira": "de onde vem o dado que decide?". Uma quarta linha aparece na resposta: "o estoque mostrado vem do cache" e ganha um ponto de interrogação.

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Aqui, o Claude Code, como exemplo. Peça a classificação de uma tela inteira: o que é guardado, o que é calculado, o que é temporário, e o que se perde se cada coisa sumir.
A resposta bate com a aula: os itens guardados no banco, o total calculado, o cupom ainda não aplicado é temporário. Mas a última linha diz que o estoque vem do cache. Para mostrar, tudo bem. Para vender, não. Pergunte sempre: de onde vem o dado que decide?

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Vale guardar o saldo das contas ou recalcular a cada abertura? 2 milhões de clientes, 3 mil linhas de extrato em média, 4 aberturas por dia. Depois, escreva o serviço do carrinho." A conta devolvida aparece certa: "24 bilhões de linhas por dia × 8 milhões de leituras". No código do carrinho, dois trechos ganham ✗ um de cada vez: `carrinhos = {}` no topo do servidor, com o rótulo "estado na memória do processo" e um ✗ quando um segundo servidor entra em cena; e uma seta "checar estoque" saindo da peça Cache, com ✗, trocada por uma seta saindo do Banco de dados, com ✓.

**NARRAÇÃO:**
Agora, aprofundando. Peça a conta de guardar ou recalcular, com os números da parte um. Confira a multiplicação: aqui ela acertou. E repare se ela lembrou do preço: o saldo e a linha do extrato mudam juntos, na mesma transação.
Depois, peça o código do carrinho e confira dois erros comuns.
O primeiro é guardar estado na memória do próprio processo, como uma variável global com os carrinhos ou as sessões. Funciona no seu computador, com um servidor só, e quebra no próximo reinício ou no dia em que entra o segundo servidor. Você já sabe a prova: reinicie e veja o que sumiu.
O segundo é decidir a partir de uma cópia: checar o estoque ou o saldo no cache antes de vender.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o banco guarda o que não pode se perder, o servidor calcula o que dá para refazer, e a memória e o cache seguram cópias temporárias. E cópia sobrevive ao original. Para decidir, pergunte: se sumir agora, o que se perde?
Na próxima aula: onde mora quase tudo que é guardado, o banco relacional.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O app roda em dois servidores e, de vez em quando, um usuário é deslogado sozinho no meio da compra. Qual é a causa provável, e onde a sessão deveria morar? *(→ §3, §5)*
2. Ana comprou um produto ontem por R$ 50 (valores de exemplo). Hoje ele custa R$ 60, e o relatório de vendas de ontem mostra R$ 60 na compra dela. Que erro de modelagem explica isso? *(→ §3)*
3. A página do produto mostra "restam 3 unidades", lido de um cache. Na hora de fechar a venda, de onde deve vir o número, e o que acontece se o cache for apagado? *(→ §4)*

<details><summary>Respostas</summary>

1. A sessão mora na memória de um servidor só; quando a requisição cai no outro (ou o servidor reinicia), ela não existe. A sessão deveria morar fora do servidor: num banco ou cache compartilhado, ou num token que viaja com a requisição. O servidor fica sem estado. (§3 e §5)
2. O total do pedido está sendo calculado com o preço atual, em vez de guardado. O preço daquele momento é um fato do passado e precisa ser registrado no pedido. (§3)
3. Do banco, que é a fonte da verdade: a tela pode ler uma cópia, a decisão lê a fonte. Se o cache for apagado, a página só fica um pouco mais lenta; a venda continua certa. (§4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 10 min, fora do vídeo)

Escolha um app que você usa todo dia (de música, de banco, de mensagens, ou o mesmo das aulas anteriores).

1. Liste **seis informações** que aparecem numa tela desse app (por exemplo: a playlist, a música tocando agora, o número de seguidores, quem está logado).
2. Classifique cada uma: **guardada**, **calculada** ou **temporária**. Para decidir, responda por escrito: "se sumir agora, o que se perde?". Na dúvida, use os testes do "Aprofundando", A3 (outro aparelho, sair e entrar, modo avião, o tempo).
3. Ache pelo menos uma informação que é calculada enquanto você usa e **passa a ser guardada** num certo momento, como o total do carrinho que vira o total do pedido.
4. Marque a informação que **decide** alguma coisa (o saldo antes de pagar, o estoque antes de vender) e escreva de onde a decisão deveria ler: da fonte ou de uma cópia.
5. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) a mesma classificação para o mesmo app. Onde ela discordar de você, aplique a pergunta "se sumir, o que se perde?" e decida quem está certo, com as suas palavras. Se ela sugerir guardar algo "na memória do servidor", pergunte o que acontece quando houver dois servidores.

## Frase-resumo

> **O banco guarda o que não pode se perder, o servidor calcula o que dá para refazer, o cache segura cópias. Pergunte: se sumir agora, o que se perde?**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Estado | tudo o que o sistema precisa lembrar entre uma ação e outra |
| Fonte da verdade | o lugar cuja versão de um dado vale quando há cópias que discordam |
| Dado calculado | resultado produzido na hora, a partir do que está guardado |
| Sessão | a informação de quem está logado, mantida entre uma requisição e outra |
| Token | um comprovante que o cliente envia em cada requisição, no lugar de uma sessão guardada no servidor |
| Servidor sem estado (*stateless*) | servidor que não guarda nada que precise sobreviver; qualquer um atende qualquer requisição |
| Proliferação de cópias derivadas | cópias de um dado (cache, log, índice de busca, backup) que se espalham e sobrevivem ao original apagado |
| Minimização | coletar e guardar só o dado necessário para a finalidade (LGPD, art. 6º) |
| Cache | cópia temporária e rápida de um dado; perdê-la custa tempo, não informação |
| Dado derivado guardado | dado que dá para calcular, mas que se guarda para não recalcular (ex.: o saldo); a fonte continua sendo a original, e os dois mudam juntos |
| Estado na memória do processo | dado guardado numa variável do próprio servidor; some no reinício e não existe nos outros servidores |
| Validade do cache (TTL) | por quanto tempo o cache pode servir a cópia sem conferir a fonte; é o atraso máximo que você aceitou |
| Conferência (reconciliação) | comparar o dado derivado guardado com a fonte (o saldo com a soma do extrato); quando discordam, vale a fonte |
