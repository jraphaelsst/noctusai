# Aula 2.3 — Paginação, filtro e ordenação

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 2 · APIs: o contrato do sistema |
| Duração-alvo | ~5,4 min de narração (≈ 940 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno decide como devolver listas grandes sem derrubar o servidor: põe limite em toda lista, escolhe entre paginação por deslocamento (offset) e por cursor pelo tipo de tela, sabe que o cursor é emitido pelo servidor (nunca o horário do cliente), e faz filtro e ordenação no servidor, só nos campos que o banco consegue atender bem. |
| Pré-requisito | Aulas 2.1 e 2.2 |
| Fontes (internas, não narradas) | S3 L03 (coluna 13: paginação, filtro/ordenação; exemplo do marketplace) · S3 insights I1-41, I1-42 · conhecimento consolidado sobre paginação por deslocamento (OFFSET/LIMIT) vs por chave/cursor (*keyset pagination*): custo de percorrer e descartar linhas, deslocamento de itens com inserções, desempate por chave única · documentação pública de APIs com paginação por cursor (ex.: GitHub, Stripe) · 2º exemplo do "Da prática" (sincronização por horário do cliente), corrigido: E1, vídeo `E1:V15` [38:00–40:00] (o agente local pergunta "o que mudou desde" com o horário do último arquivo). Versão precisa ensinada: relógio do cliente diverge do servidor, horários iguais empatam e uma gravação confirmada depois de um horário já lido fica invisível; o cursor é um número crescente emitido pelo servidor na ordem de confirmação (log de mudanças, com exclusões como lápides), como nos cursores de mudança de APIs públicas de arquivos · guias públicos de paginação de APIs (cursores opacos: documentação de paginação do Stripe e do GitHub) · PostgreSQL: valores de sequência atribuídos na inserção, não na confirmação (documentação de `nextval`), base do alerta "número automático como cursor de mudanças" · caixa de ferramentas #23 (feed de mudanças com cursor do servidor; exclusões como eventos) |
| Aplicação de referência | feed infinito do Instagram (cursor) · lista de produtos do Mercado Livre (páginas numeradas, filtro e ordenação), reais · sincronização de arquivos de um drive na nuvem (simulado, 2º exemplo) (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" mantido e ganha o 2º exemplo, a sincronização por horário do cliente corrigida para um cursor emitido pelo servidor · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): cursor entregue fechado (opaco); a revisão com IA sai do "Da prática" para o bloco novo "Com a IA" (desempate, teto de limite, número automático da tabela confirma fora de ordem, ponte para o módulo 13); teste reescrito com cenários (painel que precisa saltar páginas fica no deslocamento) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** uma busca genérica de marketplace (sem marca): "tênis". O contador de resultados sobe rápido até "48.000 resultados" (valores de exemplo). Uma seta enorme tenta levar todos os itens de uma vez da peça **API** para o **Cliente** e entope no meio do caminho.

**NARRAÇÃO:**
Você busca "tênis" num marketplace como o Mercado Livre. Aparecem dezenas de milhares de resultados.
Agora imagine que a API devolvesse todos de uma vez. O que acontece com o servidor, com a rede e com o seu celular?
E como devolver uma lista grande do jeito certo?

### 2. Nunca devolva a coleção inteira (≈ 50 s)

**TELA:** o caminho de uma lista sem limite, peça por peça: o **Banco de dados** lê tudo, a **API** monta uma resposta gigante, a rede carrega megabytes, o celular trava. Na tela do celular, só vinte itens cabem. Depois, um selo "limite: até 100 por pedido" é colado na API.

**NARRAÇÃO:**
Uma lista sem limite cobra em todo o caminho. O banco lê tudo. O servidor monta uma resposta enorme. A rede carrega megabytes. O celular gasta memória e bateria para montar uma tela onde cabem vinte itens.
E tem um perigo escondido: a coleção cresce. Uma lista que devolvia cem pedidos no lançamento devolve um milhão dois anos depois, com o mesmo código.
Por isso a regra: **toda lista tem limite**. A API devolve uma página por vez, e o servidor define um tamanho máximo, mesmo que o cliente peça mais.
Existem dois jeitos principais de paginar.

### 3. Paginação por deslocamento (≈ 1 min)

**TELA:** uma fila de itens numerados. O pedido "página 3, 20 por página" vira "pule 40, me dê 20". O banco percorre os quarenta primeiros e os joga fora antes de entregar os vinte. Depois, "página 5.000": a pilha de descartados cresce até encher a tela. Por último, um item novo entra no topo e toda a fila escorrega uma posição; um item aparece duas vezes.

**NARRAÇÃO:**
O primeiro é a **paginação por deslocamento**, em inglês *offset*. O cliente pede a página três, com vinte itens por página. O servidor traduz isso para: pule quarenta, me dê vinte.
É simples e permite pular para qualquer página e mostrar "página três de duzentas". É o que você vê numa lista de produtos com números embaixo.
Mas tem dois problemas. Primeiro, o banco não consegue pular de graça: ele precisa percorrer as linhas puladas e descartar. Na página cinco mil, ele percorre cem mil linhas para entregar vinte. Quanto mais fundo, mais lento.
Segundo, se entram itens novos enquanto a pessoa navega, tudo escorrega. Um item aparece duas vezes, ou outro some sem ninguém ver.

### 4. Paginação por cursor (≈ 1 min 15 s)

**TELA:** um feed infinito genérico. A cada rolagem, a resposta traz vinte posts e um marcador "cursor: depois de 14h03 · post 981" (valores de exemplo). O próximo pedido leva o marcador e o banco vai direto ao ponto, guiado por um índice. Posts novos entram no topo sem mexer na parte já carregada. Um botão "ir para a página 50" aparece apagado. Por fim, o marcador se fecha num envelope com o rótulo "cursor: eyJ0Ijo…" e a nota "o cliente guarda e devolve; não abre".

**NARRAÇÃO:**
O segundo é a **paginação por cursor**. Em vez de "pule quarenta", o cliente diz: me dê os próximos vinte depois deste item.
Junto com a página, o servidor devolve um **cursor**, um marcador do último item entregue. Por exemplo, a data e o identificador do último post. No pedido seguinte, o cliente devolve esse marcador.
Com um **índice** nessa ordem, o banco vai direto ao ponto. Índice é uma estrutura que o banco mantém para achar as coisas sem ler tudo, como o índice de um livro. Ele tem aula própria no módulo três. A página um e a página cinco mil custam quase o mesmo. E post novo no topo não empurra nada.
Um detalhe de precisão: a ordem precisa ser única. Se dois posts têm a mesma hora, o identificador desempata. Sem isso, o cursor pula ou repete itens.
E entregue o cursor como um código fechado, que o cliente só guarda e devolve, sem abrir nem montar. Assim você pode mudar o que vai dentro dele sem quebrar o contrato.
O custo: não dá para saltar para a página cinquenta. E é exatamente por isso que serve tão bem a um feed infinito, como o do Instagram, onde você só rola para frente.

### 5. Filtro e ordenação no servidor (≈ 45 s)

**TELA:** um endereço se monta peça por peça: `/produtos?busca=tenis&preco_max=300&ordem=preco` (valores de exemplo). Do lado do **Banco de dados**, cada filtro acende um índice. Um filtro novo, "por cor do cadarço", chega sem índice e o banco fica vermelho.

**NARRAÇÃO:**
Filtrar e ordenar também é trabalho do servidor, não do cliente. Baixar tudo para filtrar no celular é a lista sem limite com outro nome.
A API recebe o filtro e a ordem no próprio pedido, e o banco usa os índices para achar só o que importa.
Mas lembre da aula dois ponto um: a API é um contrato. Cada filtro e cada ordenação que você publica é uma promessa de desempenho. Se o banco não tem como atender aquela combinação rápido, não publique.

### 6. O que você abre mão (≈ 30 s)

**TELA:** o contador "48.000 resultados" troca para "mais de 1.000 resultados". Ao lado, o Cliente faz três pedidos seguidos, cada um levando o cursor do anterior.

**NARRAÇÃO:**
Paginar passa trabalho para o cliente: vários pedidos, guardar o cursor, tratar o fim da lista.
E até o total tem preço. Contar milhões de linhas a cada pedido é caro, por isso muitos sites mostram "mais de mil resultados" em vez do número exato.

### 7. Da prática (≈ 1 min 15 s)

**TELA:** um endpoint "listar pedidos" funciona com dez linhas em teste. Corta para produção: a mesma chamada encontra um milhão de linhas e o servidor fica vermelho. Depois, o mesmo endpoint com o selo "limite" desde o primeiro dia.

**NARRAÇÃO:**
Quem já operou sistemas conhece esta história: o endpoint que lista tudo funciona no teste, com dez registros, e derruba o servidor em produção, quando alguém pede a lista completa.
O conselho: ponha o limite e a paginação desde o primeiro dia, mesmo com a lista pequena. Agora custa quase nada. Depois, é uma mudança no contrato, e todo cliente que esperava a lista inteira quebra.

**TELA:** dois relógios lado a lado: "computador do usuário · 14:32:45" e "servidor · 14:33:10" (valores de exemplo), com os ponteiros discordando. Três cartões de mudança caem entre os horários e um deles some por uma fresta. Depois, o mesmo quadro vira uma fileira de slots numerados, "mudança 1041, 1042, 1043", e um ponteiro do Cliente marca "cursor: 1042". Uma mudança "apagado" ocupa o seu slot como as outras.

**NARRAÇÃO:**
Um segundo caso, de quem desenha sincronização de arquivos, mostra de onde o cursor deve vir. Um app de computador pergunta de tempos em tempos: o que mudou desde tal horário? E manda o horário do último arquivo que ele tem.
Parece um cursor, mas falha de três jeitos. O relógio do computador pode estar adiantado ou atrasado em relação ao servidor. Duas mudanças podem ter o mesmo horário, e uma fica para trás. E uma gravação que começou antes, mas só foi confirmada depois, recebe um horário que o cliente já passou: ninguém nunca a vê.
A correção: o servidor numera cada mudança, na ordem em que é confirmada, inclusive as exclusões, e devolve esse número como cursor. O cliente só repete o que recebeu. **O cursor é emitido pelo servidor, nunca tirado do relógio de quem pede.**

### 8. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "quais destes endpoints devolvem listas sem limite?". Ao lado, um cartão "confira" com três itens que se acendem um de cada vez: "ordem só por data, sem desempate ✗", "limite pedido pelo cliente aceito sem teto (`?limite=100000`) ✗" e "número automático da tabela usado como cursor de mudanças ⚠".

**NARRAÇÃO:**
Com a IA, uma ótima revisão: mostre seus endpoints e pergunte quais devolvem listas sem limite.
No código que ela escrever, confira três pontos. A ordem só pela data, sem o desempate. O limite que o cliente pede aceito sem teto: alguém pede cem mil e o limite deixou de existir.
E, na sincronização, o número automático da tabela usado como cursor. Ele é dado quando a gravação começa, não quando é confirmada, e duas gravações ao mesmo tempo podem confirmar fora de ordem. Isso tem solução, e volta no módulo treze.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: toda lista tem limite. Use deslocamento quando a pessoa precisa saltar páginas, e cursor quando ela só rola para frente. E filtre e ordene no servidor, só onde o banco consegue atender.
Na próxima aula: como mudar uma API sem quebrar quem já usa.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A lista de pedidos do painel de uma loja usa `?pagina=N&tamanho=20` e fica lenta só para quem vai muito fundo. O painel precisa mostrar "página 3 de 40" e permitir saltar. Você troca para cursor? O que mais pode fazer?
2. Um feed ordena por "data de publicação" e usa como cursor só essa data. Às vezes um post some da rolagem. Por quê, e qual é a correção?
3. Um cliente pede `GET /produtos?limite=50000` e a API devolve os 50 mil. O que estava faltando no servidor, e por que esse erro só aparece meses depois do lançamento?

<details><summary>Respostas</summary>

1. Não necessariamente: o painel precisa saltar páginas, e isso é o ponto forte do deslocamento. Dá para manter o deslocamento com um limite de profundidade (por exemplo, só as primeiras 50 páginas), mais filtros para a pessoa chegar perto do que quer (data, status) e índices na ordem usada. Cursor é para quem só rola para frente.
2. Dois posts com a mesma data: o cursor "depois desta data" pula o segundo. A ordem precisa ser única: data e identificador juntos, com o identificador como desempate, e o cursor guarda os dois.
3. Faltava o tamanho máximo de página imposto pelo servidor, mesmo que o cliente peça mais. Com poucos produtos no lançamento, a lista inteira cabia; conforme a coleção cresce, a mesma chamada passa a ler, montar e enviar dezenas de milhares de itens.
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Pense em duas telas de apps que você usa: uma com **páginas numeradas** (por exemplo, a busca de um marketplace) e uma com **rolagem infinita** (por exemplo, um feed).

1. Para cada uma, diga qual paginação a API provavelmente usa, e por quê.
2. Para a tela com páginas, escreva o endereço de um pedido com **um filtro** e **uma ordenação**.
3. Para a tela com rolagem infinita, escreva o que o cursor precisaria guardar para a ordem ser única.

Bônus com IA: peça a uma IA (o Claude Code ou a que você usa) para escrever o pedido ao banco de dados das duas paginações. Confira se a versão com cursor tem um desempate pelo identificador.

## Frase-resumo

> **Toda lista tem limite: deslocamento para saltar páginas, cursor para rolar para frente, filtro e ordem no servidor.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Paginação | devolver uma lista grande em pedaços (páginas), um por pedido |
| Tamanho máximo de página | o limite que o servidor impõe, mesmo que o cliente peça mais |
| Paginação por deslocamento (*offset*) | "pule N, me dê M": simples, permite saltar páginas, fica lenta no fundo |
| Paginação por cursor | "me dê os próximos depois deste item": custo estável, sem saltar páginas |
| Cursor | marcador do último item entregue, que o cliente devolve no próximo pedido |
| Desempate | um campo único (como o identificador) que garante uma ordem sem empates |
| Cursor emitido pelo servidor | número crescente que o servidor dá a cada mudança, na ordem em que ela é confirmada; o cliente só devolve o que recebeu |
| Cursor fechado (opaco) | cursor entregue como um código que o cliente só guarda e devolve; o servidor pode mudar o conteúdo sem quebrar o contrato |
| Filtro e ordenação | escolher e ordenar os itens no servidor, usando os índices do banco |
