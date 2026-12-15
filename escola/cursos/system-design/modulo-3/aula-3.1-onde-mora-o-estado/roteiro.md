# Aula 3.1 — Onde mora o estado

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Dados: o básico que ninguém pode pular |
| Duração-alvo | ~5,8 min de narração (≈ 1016 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno distingue, num app real, o que é guardado (banco), o que é calculado (servidor) e o que é temporário (memória, cache), usando a pergunta "se sumir agora, o que se perde?". Sabe também que a tela pode ler uma cópia, mas a decisão lê a fonte. |
| Pré-requisito | Módulo 0 (aula 0.2) · aula 1.4 (cliente e servidor) |
| Fontes (internas, não narradas) | DDIA cap. 1 (pp. 1–3, fig. 1-1: banco, cache e código da aplicação como um sistema de dados) · S3 L04 (cache-aside; insights I1-78, I1-79) · S3 L05 (camada sem estado, `s3-expert-course-part2.md`) · conhecimento de livro-texto: sessão em memória vs armazenamento compartilhado, serviços sem estado, preço registrado no pedido · E1, vídeo `E1:V03` [07:31–08:31] (o saldo como reflexo do extrato: estado derivado) · exemplo genérico nosso (mensagem de chat apagada que sobrevive na notificação, no índice de busca e no backup) · LGPD, Lei 13.709/2018, art. 6º, III (necessidade/minimização). Versão precisa ensinada: o fenômeno é proliferação de cópias derivadas; minimização é coletar só o necessário · E1, caixa de ferramentas (privada): "decisão lê a fonte da verdade; tela lê cópia" (ES [24:30–26:00]) · conhecimento de livro-texto: dado derivado guardado (saldo materializado) atualizado na mesma transação; estado na memória do processo |
| Aplicação de referência | carrinho do Mercado Livre (banco, sessão, cache), real (ver `../../APLICACOES-DE-REFERENCIA.md`). Só comportamento observável pelo usuário; nada sobre a arquitetura interna do app. Extrato bancário (saldo como soma das linhas), genérico. Mensagem de chat apagada que deixa rastro, genérico. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo (15 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): saldo como reflexo do extrato (estado derivado) e "toda cópia tem vida própria" (proliferação de cópias derivadas, minimização) no "Da prática"; saiu o conselho do preço em cache. · exemplo trocado por um genérico (decisão do dono), 2026-12-04: "toda cópia tem vida própria" usa uma mensagem de chat apagada (notificação, índice de busca, backup). · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): dado derivado guardado (saldo) com a fonte clara e na mesma transação; "a tela lê cópia, a decisão lê a fonte"; bloco novo "Com a IA" (estado na memória do processo; decisão lida do cache); teste reescrito com cenários; exercício ganha o passo da decisão · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas (`banco-de-perguntas.md`); "Para aprofundar" A1–A4 (conta de guardar × recalcular e conferência; cache × derivado guardado e validade; como descobrir onde mora um dado; estado no aparelho); 2 termos no glossário; ponteiros no teste; exercício aponta para A3; narração sem mudança |
| Produção (vídeo) | não produzida |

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

### 6. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA" com o pedido "para esta tela: o que é guardado, calculado e temporário? se sumir, o que se perde?". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: um trecho de código genérico `carrinhos = {}` no topo do servidor, com o rótulo "estado na memória do processo" e um ✗ quando um segundo servidor entra em cena; e uma seta "checar estoque" saindo da peça Cache, com ✗, trocada por uma seta saindo do Banco de dados, com ✓.

**NARRAÇÃO:**
Com a IA, peça a classificação de uma tela inteira: o que é guardado, o que é calculado, o que é temporário, e o que se perde se cada coisa sumir. Depois confira dois erros comuns.
O primeiro é guardar estado na memória do próprio processo, como uma variável global com os carrinhos ou as sessões. Funciona no seu computador, com um servidor só, e quebra no próximo reinício ou no dia em que entra o segundo servidor.
O segundo é decidir a partir de uma cópia: checar o estoque ou o saldo no cache antes de vender. Pergunte sempre: de onde vem o dado que decide?

### 7. Fechamento (≈ 15 s)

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
2. Classifique cada uma: **guardada**, **calculada** ou **temporária**. Para decidir, responda por escrito: "se sumir agora, o que se perde?". Na dúvida, use os testes do "Para aprofundar", A3 (outro aparelho, sair e entrar, modo avião, o tempo).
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

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional, para quem quer ir além do vídeo. Também é conteúdo da aula: o banco de perguntas pode apontar para cá.

### A1 · Guardar ou recalcular? Faça a conta

O vídeo disse que somar o extrato inteiro a cada abertura do app "sai caro". Dá para medir quanto. Imagine um banco digital com 2 milhões de clientes (valores de exemplo). Cada cliente tem, em média, 3.000 linhas de extrato e abre o app 4 vezes por dia.
- **Recalculando sempre:** 2.000.000 × 4 × 3.000 = **24 bilhões de linhas** lidas e somadas por dia, só para mostrar o saldo.
- **Com o saldo guardado:** 2.000.000 × 4 = **8 milhões de leituras de uma linha só**.
O preço do saldo guardado aparece na escrita: cada lançamento passa a gravar duas coisas, a linha do extrato e o saldo novo, e as duas precisam mudar juntas, na mesma transação (aula 3.3).
A regra de decisão: **guarde o dado derivado quando ele é lido muito mais vezes do que muda e recalcular custa caro.** Calcule na hora quando a conta é pequena (o total de um carrinho com 5 itens é somar 5 números) ou quando o dado muda o tempo todo. E escreva, em algum lugar que o time leia, **quem é a fonte**. Com isso, dá para fazer uma **conferência** (também chamada de reconciliação): de tempos em tempos, somar o extrato e comparar com o saldo guardado. Se os dois discordarem, vale o extrato, o saldo é refeito a partir dele, e alguém procura o caminho do código que mudou um sem o outro.

### A2 · Cache e dado derivado guardado: duas cópias, dois contratos

Os dois são cópias de algo que dá para refazer. A diferença está no que cada um promete:

| | Cache | Dado derivado guardado (ex.: saldo na tabela de contas) |
|---|---|---|
| Onde mora | na memória (de um serviço de cache ou do próprio servidor) | no banco, em disco |
| Pode sumir? | sim: reinício, memória cheia, validade vencida | não: sobrevive como qualquer dado guardado |
| Pode estar velho? | sim, até a validade acabar | não, se muda na mesma transação que a fonte |
| Como fica em dia | expira, ou alguém o apaga quando a fonte muda | muda junto com a fonte, na mesma transação |
| Pode decidir? | não: só serve para mostrar | pode, porque mora no banco e muda junto com a fonte (a aula 3.3 mostra como) |

A **validade** do cache (em inglês, *TTL*, *time to live*; a mesma ideia da validade do DNS, aula 1.5) é por quanto tempo ele serve a cópia sem perguntar à fonte. Ela conta a partir do momento em que **a cópia foi feita**, não do momento em que a fonte mudou. Exemplo: validade de 60 s, cópia feita às 9:00:00, preço mudou às 9:00:20. A página pode mostrar o preço velho até 9:01:00, ou seja, por 40 s depois da mudança. No pior caso (a fonte muda logo depois da cópia), o atraso chega à validade inteira. Escolher a validade é escolher quanto atraso você aceita na tela.
Cópia também erra de outro jeito: entregando o dado para a pessoa errada. É o caso público da Steam, em 2015, visto na aula 1.6 §6: um cache compartilhado serviu páginas de conta de um usuário para outros.

### A3 · Como descobrir onde mora um dado

Sem ver o código, use quatro testes num app real:
1. **Outro aparelho:** entre na mesma conta em outro celular ou navegador. O dado apareceu? Então ele mora do lado do servidor (guardado). Não apareceu? Ele mora só no aparelho, e se perde quando você troca de aparelho.
2. **Sair e entrar:** saia da conta e entre de novo, ou abra uma janela anônima. O que some era do aparelho ou da sessão.
3. **Modo avião:** o que o app ainda mostra sem internet é uma cópia guardada no aparelho; o que não completa (pagar, enviar) depende do servidor.
4. **O tempo:** compare de um dia para o outro. Mudou sozinho quando a regra mudou (o total do carrinho com o preço novo)? É calculado. Ficou congelado (o valor do pedido de ontem)? É guardado.
No código (o seu ou o que a IA escreveu), procure variáveis no topo de um arquivo do servidor que acumulam dados de usuários: `carrinhos = {}`, `sessoes = {}`, uma lista global. Isso é estado na memória do processo. A prova é simples: **reinicie o servidor** e repita a ação. O que sumiu morava na memória.

### A4 · O aparelho também guarda estado, e nunca é a fonte

O celular e o navegador guardam coisas: o rascunho de uma mensagem, suas preferências, às vezes o carrinho de quem ainda não entrou na conta. Tudo isso é cópia ou temporário: o usuário pode apagar, trocar de aparelho, e pode **alterar** o que está ali. Por isso o servidor nunca aceita do aparelho um preço ou um total: ele recebe os itens e as quantidades, lê os preços do banco e calcula. O módulo 4 volta a esse ponto, com segurança.
