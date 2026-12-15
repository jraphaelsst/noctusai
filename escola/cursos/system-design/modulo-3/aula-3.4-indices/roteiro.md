# Aula 3.4 — Índices: como o banco acha as coisas rápido

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Dados: o básico que ninguém pode pular |
| Duração-alvo | ~5,9 min de narração (≈ 1033 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica o custo e o benefício de um índice: leitura muito mais rápida em troca de escrita mais lenta e espaço, sabe em quais colunas vale criar um, distingue a árvore B do índice invertido e mede o efeito com EXPLAIN ANALYZE. Escolhe a ordem das colunas de um índice composto pela consulta. |
| Pré-requisito | Aulas 3.2 e 3.3 |
| Fontes (internas, não narradas) | DDIA cap. 3 (índices como estrutura derivada; custo na escrita; árvores B, profundidade O(log n), poucos níveis mesmo com muitos dados) · S3 L04 (SQL tuning; insight I1-52) · documentação do PostgreSQL (índices criados automaticamente para chave primária e restrição única, não para colunas de chave estrangeira; `EXPLAIN`) · conhecimento de livro-texto: varredura completa, índice único, índice composto · documentação do PostgreSQL (índices GIN, `tsvector`, extensão `pg_trgm` para `LIKE '%x%'`; `EXPLAIN ANALYZE`: "cost" é estimativa do planejador, o tempo real é medido; "Operator Classes and Operator Families": com ordenação diferente de C, `LIKE 'prefixo%'` só usa árvore B criada com `text_pattern_ops` / `varchar_pattern_ops`) · E1, vídeo `E1:V09` [08:31–09:30], [18:30–20:00], [26:31–28:30] (EXPLAIN ANALYZE ao vivo; LIKE com varredura ~5 ms; busca por texto sem índice 139 ms; com GIN 0,3 ms) · E1, vídeo `E1:V04` [10:01–11:30] (indexar tudo encarece a escrita). Versões precisas ensinadas: a varredura cresce em linha reta (não exponencial); só o `%` inicial derruba a árvore B; "custo" do plano é estimativa; cada índice é uma escrita a mais por insert/update que o toca · documentação do PostgreSQL (índices de várias colunas: só a coluna da esquerda guia a busca; `CREATE INDEX CONCURRENTLY` não bloqueia escritas; o `CREATE INDEX` comum bloqueia) |
| Aplicação de referência | busca de usuário por @ no Instagram, real (ver `../../APLICACOES-DE-REFERENCIA.md`). Só comportamento observável (o @ é único, o perfil abre rápido); nada sobre o banco interno do app. Da prática: laboratório de busca de produtos (10 mil linhas), simulado. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo (16 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" trocado pelo laboratório com EXPLAIN ANALYZE (LIKE × busca por texto sem e com GIN); índice invertido e curinga no começo na seção 3; custo na escrita com o cartão de altura (P10). · revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): índice composto e a ordem das colunas (igualdade primeiro, ordenação depois; lista telefônica); bloco novo "Com a IA" (índice sem medir; criar índice em tabela grande em produção travando as escritas, `CONCURRENTLY`); teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 16 perguntas (`banco-de-perguntas.md`); "Para aprofundar" A1 (ler o plano no SQLite e no PostgreSQL; `.timer on`, `.indexes`, `\d`; estimado × medido; `Rows Removed by Filter`), A2 (contas: níveis da árvore, varredura linear por busca, escritas por índice), A3 (quando o índice não ajuda: seletividade, tabela pequena, função na coluna e índice de expressão, composto sem a primeira coluna e o pulo do PostgreSQL 18, prefixo com ordenação diferente de C), A4 (chave estrangeira sem índice, `pg_stat_user_indexes`, cuidados do `CONCURRENTLY`); correções de precisão: a regra do `text_pattern_ops` vale para qualquer ordenação diferente de C, e a ordenação padrão é a do servidor (A3 e resposta 3 do teste); 2 termos no glossário; ponteiros no teste; narração sem mudança |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma barra de endereço com "/ana.souza" (exemplo inventado) e o perfil abrindo na hora. Atrás, a tabela usuarios na peça Banco de dados: as linhas passam rápido, uma por uma, com um contador "linhas lidas" que sobe sem parar em direção a "1.000.000.000" (valores de exemplo).

**NARRAÇÃO:**
Você abre um perfil no Instagram pelo arroba e ele aparece num instante. Só que existem mais de um bilhão de contas.
Se o banco tivesse que olhar conta por conta até achar a certa, cada busca levaria muito tempo e ocuparia a máquina inteira.
Ele não olha conta por conta. Ele usa um **índice**.

### 2. O conceito: o índice (≈ 1 min 15 s)

**TELA:** um livro aberto no índice remissivo do fim: "transação ... p. 212". Depois, ao lado da tabela usuarios, surge uma estrutura separada: a coluna arroba em ordem alfabética, cada valor com uma seta para a sua linha na tabela. A lista se reorganiza numa árvore de três níveis; a busca desce, nível por nível: "a–m" → "an–ap" → "ana.souza" → a linha. Os ramos descartados ficam cinza a cada passo.

**NARRAÇÃO:**
Sem índice, o banco faz o que se chama de **varredura completa** da tabela: lê linha por linha, da primeira à última, comparando cada uma. Funciona com mil linhas. Com um bilhão, não.
Um **índice** é uma estrutura separada, mantida pelo próprio banco, que guarda os valores de uma coluna **em ordem**, cada um apontando para a linha onde está o resto do dado. É como o índice no fim de um livro: você não lê o livro inteiro para achar a palavra "transação". Vai ao índice, que está em ordem alfabética, e ele diz a página.
O tipo de índice mais comum nos bancos relacionais é a **árvore B**. Ela organiza os valores em níveis, como um índice de índices. A busca começa no topo e, a cada nível, descarta quase tudo o que não interessa. Por isso, mesmo com um bilhão de entradas, a busca desce poucos níveis, normalmente três ou quatro, em vez de ler um bilhão de linhas.
E como os valores estão em ordem, o mesmo índice serve também para intervalos e para o começo de um texto: os pedidos entre segunda e sexta, ou os arrobas que começam com "ana". No PostgreSQL com a ordenação do português, que é a padrão, isso exige criar o índice com uma opção própria para padrões de texto.

### 3. Exemplo real: o arroba no Instagram (≈ 1 min 25 s)

**TELA:** o comando aparece:

```sql
CREATE UNIQUE INDEX idx_usuarios_arroba ON usuarios (arroba);
```

Embaixo, a mesma consulta antes e depois: "sem índice: 1.000.000.000 linhas lidas" → "com índice: 4 níveis, 1 linha lida" (valores de exemplo). Uma tentativa de criar outra conta "ana.souza" é barrada com um ✗ e o rótulo "arroba já existe". Depois, duas buscas lado a lado: `'ana%'` desce a árvore (✓, etiqueta pequena "no Postgres pt_BR: índice com `text_pattern_ops`"); `'%souza'` não acha por onde começar (✗, "o curinga no começo"). Depois, um índice de duas colunas na tabela pedidos:

```sql
CREATE INDEX idx_pedidos_cliente_data ON pedidos (cliente_id, criado_em);
```

O índice aparece como uma lista ordenada primeiro por cliente e, dentro de cada cliente, por data, como uma lista telefônica por sobrenome e depois por nome. Três consultas passam por ele: "pedidos do cliente 42, mais recentes primeiro" (✓), "pedidos do cliente 42" (✓) e "pedidos de ontem, de todos os clientes" (✗, "a primeira coluna não foi dada"). Por fim, um índice invertido: uma coluna de palavras ("anel", "panela", "pressão"), cada uma com a lista das linhas onde aparece; a busca por "anel" acende duas linhas, e só elas.

**NARRAÇÃO:**
Para abrir um perfil pelo arroba, o índice certo fica na coluna do arroba. E aqui ele faz um segundo trabalho: como cada arroba só pode existir uma vez, o índice é **único**. Se alguém tentar criar uma conta com um arroba que já existe, o banco recusa.
Agora, um detalhe que confunde muita gente. Buscar os arrobas que **começam** com "ana" pode usar a árvore criada com aquela opção, porque o começo do texto é conhecido. O que derruba a árvore é o curinga **no começo**: "termina com souza", ou "contém souza". Sem o começo, a ordem não ajuda, e o banco volta a varrer.
A mesma lógica vale para um índice de **duas colunas**, o índice composto. Na tela "meus pedidos", a pergunta é "os pedidos do cliente quarenta e dois, dos mais recentes para os mais antigos". Um índice em cliente e data, nessa ordem, responde direto, já ordenado. Ele é como uma lista telefônica: em ordem de sobrenome e, dentro do sobrenome, de nome. Serve para quem sabe o sobrenome. Não serve para achar todo mundo chamado Ana. Por isso, a ordem das colunas segue a pergunta: primeiro a que é filtrada por igualdade, depois a que ordena ou filtra por intervalo.
Para achar palavras dentro de um texto existe outro tipo de índice, o **índice invertido**: para cada palavra, a lista das linhas onde ela aparece. É o coração da peça **busca**, que volta no módulo oito.

### 4. O que você abre mão (≈ 40 s)

**TELA:** padrão "altura do cartão como custo" (P10). Dois cartões lado a lado: "leitura" e "escrita". Índices entram na tabela um a um, com os rótulos "cliente", "produto", "data", "status". A cada índice, o cartão "leitura" encolhe um pouco e o cartão "escrita" cresce e ganha um halo na cor de alerta. Um quinto índice aparece com o rótulo "nenhuma consulta usa" e fica cinza.

**NARRAÇÃO:**
Agora o custo. Quando uma consulta fica lenta, a tentação é indexar tudo: cliente, produto, data, status.
Só que cada índice é uma estrutura a mais para manter. Toda vez que uma linha é criada, ou que uma coluna indexada muda, o banco precisa atualizar também aquele índice. **Cada índice é uma escrita a mais.** Numa loja, isso pesa justamente na hora de pôr no carrinho e de comprar, que é a escrita que não pode ficar lenta.
O índice também ocupa espaço, em disco e na memória. E um índice que nenhuma consulta usa é só custo.
Por isso o normal são **poucos índices, bem escolhidos**: nas colunas pelas quais o sistema busca, filtra, ordena ou junta tabelas de verdade.

### 5. Da prática: medir com EXPLAIN (≈ 1 min 20 s)

**TELA:** uma tabela "produtos" com "10.000 linhas" (laboratório, valores medidos num exemplo). Três resultados de `EXPLAIN ANALYZE` empilhados, cada um com a linha do plano e o tempo real destacados: "LIKE '%anel%' · Seq Scan · ~5 ms"; "busca por texto, sem índice · Seq Scan · 139 ms", na cor de alerta; "busca por texto, com índice GIN · Bitmap Index Scan · 0,3 ms". Ao lado de cada plano, a palavra "cost" aparece riscada e "tempo real" acesa. Por fim, uma janela de conversa genérica, sem marca, com a pergunta "o que este plano de execução quer dizer?".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: índice não se cria no palpite. Se mede.
Quase todo banco tem um comando, normalmente chamado **EXPLAIN**, que mostra o plano de execução: se a consulta vai varrer a tabela ou usar um índice. Com a variação **EXPLAIN ANALYZE**, ele roda a consulta de verdade e mostra o tempo.
Num laboratório com dez mil produtos, buscar "anel" com um LIKE de curinga no começo varre a tabela inteira e leva uns cinco milissegundos. Então trocamos pela busca por texto do próprio banco, que entende palavras. E ela fica **mais lenta**: cento e trinta e nove milissegundos. Por quê? Porque sem índice o banco quebra o texto de cada linha em palavras na hora, a cada busca. Cria-se o índice invertido, que no PostgreSQL se chama **GIN**, e a mesma busca cai para três décimos de milissegundo.
Três lições. A ferramenta certa sem o índice pode ser pior que a errada. A varredura cresce em linha reta, com o número de linhas vezes o número de buscas: não é explosiva, mas é o que derruba o banco com a tabela grande e muita gente buscando. E compare o **tempo real**, não o número de "custo" do plano, que é só uma estimativa do banco.
Se o plano parecer grego, cole na IA que você usa e peça uma explicação linha por linha. Depois confira com o que você mediu.

### 6. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA" com dois pedidos: "que índice esta consulta usa? mostre o plano" e "explique este plano linha por linha". Ao lado, um cartão "confira" com dois itens que ganham ✗ um de cada vez: "um índice para cada coluna, sem medir" e "criar índice numa tabela grande em produção, com as escritas travadas", este último com a correção ao lado: "`CREATE INDEX CONCURRENTLY` (PostgreSQL)".

**NARRAÇÃO:**
A IA é ótima para ler um plano de execução e sugerir um índice. Confira duas coisas.
A primeira: se ela propõe índice em várias colunas sem ter medido nada, peça o plano antes e depois. Índice sem medição é palpite.
A segunda é mais perigosa: criar um índice numa tabela grande, em produção, do jeito comum, pode bloquear as escritas na tabela até ele ficar pronto. No PostgreSQL, existe a forma que constrói o índice sem parar as escritas. Pergunte sempre: isso trava a tabela?

### 7. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: um índice é uma cópia ordenada de uma coluna que leva direto à linha. Ele troca escrita mais lenta e espaço por leitura muito mais rápida. Para palavras dentro do texto, o índice é outro: o invertido. Crie poucos, onde o sistema realmente busca, e meça o tempo real antes e depois.
Na próxima aula: o erro de desempenho mais comum entre a aplicação e o banco, o problema N mais um.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A tela "meus pedidos" ficou lenta quando a tabela passou de dez mil para cinco milhões de linhas (valores de exemplo). A consulta filtra por cliente e ordena por data. O que você faz antes de criar qualquer índice, e qual índice testaria, com as colunas em que ordem? *(→ §3, §5)*
2. Um colega cria um índice em cada uma das doze colunas da tabela de pedidos, "por garantia". O que piora, e em que momento do dia da loja isso dói mais? *(→ §4)*
3. Um índice na coluna do arroba ajuda a buscar "todos os arrobas que **contêm** souza"? Por quê? *(→ §3)*

<details><summary>Respostas</summary>

1. Medir: rodar `EXPLAIN ANALYZE` e ver se há varredura completa e quanto tempo leva. O índice a testar é composto, em (cliente, data), nessa ordem: a igualdade primeiro, a ordenação depois. Ele acha o cliente e já entrega as linhas ordenadas. Depois, medir de novo. (§3, §5)
2. Cada índice é uma escrita a mais em todo insert e em todo update que toque a coluna, e ocupa espaço em disco e na memória. Dói mais nos picos de compra, quando a escrita não pode ficar lenta. Os índices que nenhuma consulta usa são só custo. (§4)
3. Não. A árvore B guarda os valores em ordem, e isso só ajuda quando se conhece o começo do texto (no PostgreSQL com ordenação que não seja a C, como a pt_BR ou a en_US, nem isso: o `LIKE 'ana%'` só usa um índice criado com `text_pattern_ops` / `varchar_pattern_ops` ou com a ordenação C); o curinga no começo derruba a árvore. Para palavras dentro do texto, usa-se um índice invertido (no PostgreSQL, GIN; para trechos de texto, a extensão `pg_trgm`), e para busca de verdade, a peça busca (módulo 8). (§3; A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

Meça um índice com a ajuda da IA que você usa (no curso, o Claude Code serve de exemplo).

1. Peça à IA um script que crie, no **SQLite**, uma tabela de usuários com um milhão de linhas de arrobas inventados.
2. Rode `EXPLAIN QUERY PLAN` numa busca por um arroba e anote o que aparece (no SQLite, "SCAN" quer dizer varredura completa). Meça o tempo da busca: no terminal do SQLite, `.timer on` mostra o tempo de cada comando ("Para aprofundar", A1).
3. Crie um índice único na coluna do arroba. Rode o plano e a busca de novo. Anote o que mudou.
4. Agora meça o contrário: o tempo para inserir cem mil linhas novas **sem** o índice e **com** ele. O que você ganhou e o que você pagou?
5. Peça à IA para explicar o plano de execução linha por linha e confira com o que você mediu.
6. Uma armadilha comum: o PostgreSQL cria índice sozinho para a chave primária e para restrições únicas, mas não para colunas de chave estrangeira. Na tabela de pedidos da aula 3.2, a coluna do restaurante tem índice ("Para aprofundar", A4)? Deveria ter? Escreva a consulta que justifica a sua resposta.

Se não puder rodar nada: na tabela de pedidos da aula 3.2, liste as colunas que você indexaria e, para cada uma, a consulta que justifica o índice.

## Frase-resumo

> **Um índice leva direto à linha: troca escrita mais lenta e espaço por leitura muito mais rápida. Crie poucos, onde o sistema busca, e meça o tempo real.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Índice | estrutura separada, mantida pelo banco, com os valores de uma coluna em ordem apontando para as linhas |
| Varredura completa (*full table scan*) | ler a tabela inteira, linha por linha, para achar o que se procura |
| Árvore B (*B-tree*) | o tipo de índice mais comum: valores ordenados em poucos níveis, como um índice de índices |
| Índice único | índice que também impede dois valores iguais na coluna |
| Plano de execução | o caminho que o banco escolheu para responder uma consulta (varrer ou usar índice) |
| EXPLAIN / EXPLAIN ANALYZE | o comando que mostra o plano de execução; com ANALYZE, roda a consulta e mostra o tempo real |
| Índice invertido | para cada palavra, a lista das linhas onde ela aparece; base da busca por texto (no PostgreSQL, GIN) |
| `pg_trgm` | extensão do PostgreSQL que indexa pedaços de três letras e acelera buscas "contém" (`%x%`) |
| Custo do plano | estimativa do banco para escolher o plano; não é tempo medido |
| Índice composto | índice de várias colunas, ordenado pela primeira e, dentro dela, pela seguinte; só ajuda consultas que usam a primeira coluna |
| Criação concorrente de índice | no PostgreSQL, `CREATE INDEX CONCURRENTLY`: constrói o índice sem bloquear as escritas na tabela (mais lento para ficar pronto) |
| Seletividade | que fração da tabela uma condição devolve; o índice ajuda quando ela devolve poucas linhas |
| Índice de expressão | índice sobre o resultado de uma função (ex.: `lower(email)`), para consultas que buscam por essa função |

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional, para quem quer ir além do vídeo. Também é conteúdo da aula: o banco de perguntas pode apontar para cá.

### A1 · Como ler um plano e medir o tempo

**No SQLite** (o banco do exercício), três comandos do terminal:
- `.timer on`: depois de cada consulta, aparece `Run Time: real 0.045 ...`. O número depois de `real` é o tempo em segundos.
- `.indexes usuarios`: lista os índices da tabela.
- `EXPLAIN QUERY PLAN` antes da consulta mostra o plano. As duas respostas que importam:
```
QUERY PLAN
`--SCAN usuarios                                              ← varredura completa
QUERY PLAN
`--SEARCH usuarios USING INDEX idx_usuarios_arroba (arroba=?)  ← usou o índice
```
(Versões antigas escrevem `SCAN TABLE`; a ideia é a mesma.) `USING COVERING INDEX` quer dizer que o índice já tinha todas as colunas pedidas e a tabela nem foi aberta.

**No PostgreSQL**, `\d pedidos` no terminal `psql` mostra a tabela com os índices no fim. E o `EXPLAIN ANALYZE` responde assim:
```
Seq Scan on pedidos  (cost=0.00..1834.00 rows=52 width=48) (actual time=0.015..11.920 rows=49 loops=1)
  Filter: (cliente_id = 42)
  Rows Removed by Filter: 99951
Execution Time: 11.960 ms
```
Leia da esquerda para a direita: o **tipo de acesso** (`Seq Scan` = varredura; `Index Scan` ou `Bitmap Index Scan` = usou índice; `Index Only Scan` = só o índice bastou); o primeiro parêntese é a **estimativa** do planejador (`cost` não é tempo, e `rows=52` é o palpite de quantas linhas virão); o segundo parêntese é o **medido** (`actual time` em milissegundos, `rows=49` de verdade). `Rows Removed by Filter: 99951` conta as linhas lidas e jogadas fora: é a assinatura de um índice faltando. Compare `Execution Time` antes e depois.

### A2 · As contas do índice

- **Quantos níveis.** Cada página de uma árvore B guarda centenas de entradas (o número depende do tamanho da chave; use 500 como valor de exemplo). Um nível alcança 500 entradas; dois, 500 × 500 = 250 mil; três, 125 milhões; quatro, 62,5 bilhões. Por isso um bilhão de arrobas cabe em quatro níveis: a busca lê umas quatro páginas, em vez de um bilhão de linhas.
- **A varredura cresce em linha reta.** Se varrer 10 mil linhas leva 5 ms, varrer 1 milhão (100 vezes mais) leva por volta de 500 ms, e varrer 10 milhões, uns 5 s. E isso é **por busca**: com 20 buscas por segundo, o banco precisaria de 100 segundos de trabalho a cada segundo. É assim que uma tabela que cresce derruba um banco sem nenhum código novo. (Conta de ordem de grandeza: cache, disco e paralelismo mudam o número exato.)
- **Cada índice é uma escrita a mais.** Uma tabela com 3 índices faz, a cada linha nova, 4 gravações: a linha e uma entrada em cada índice. Com 6 índices, 7 gravações. Um `UPDATE` que não muda nenhuma coluna indexada pode sair barato. No PostgreSQL, quando muda uma coluna indexada (ou a linha nova não cabe na mesma página do disco), ele grava uma entrada nova em **todos** os índices da tabela, não só no da coluna que mudou.

### A3 · Quando o índice não ajuda

- **A condição devolve boa parte da tabela.** Um índice na coluna `status`, que tem só 3 valores, não ajuda a buscar `status = 'entregue'` quando 90% dos pedidos estão entregues: é mais barato ler a tabela em sequência do que pular de entrada em entrada. O banco percebe isso pela **seletividade** e escolhe a varredura de propósito. O mesmo índice pode ajudar a buscar `status = 'pendente'`, se os pendentes forem 1%.
- **A tabela é pequena.** Com algumas centenas de linhas, varrer é tão rápido quanto usar o índice, e o banco pode ignorá-lo.
- **A consulta aplica uma função na coluna.** `WHERE lower(email) = 'ana@exemplo.com'` não usa o índice de `email`, porque o índice guarda o e-mail como foi gravado, não em minúsculas. Duas saídas: gravar o e-mail já na forma canônica, em minúsculas (aula 3.2 §3), ou criar um **índice de expressão**: `CREATE INDEX ON clientes (lower(email));`.
- **O composto sem a primeira coluna.** O índice (cliente, data) é guiado pelo cliente. Sem o cliente na consulta, o banco no máximo percorre o índice inteiro. O PostgreSQL 18 aprendeu a "pular" pelos valores da primeira coluna quando ela tem poucos valores distintos; com milhares de clientes, isso não salva a consulta "pedidos de ontem de todos". Para ela, o índice certo começa pela data.
- **Prefixo e ordenação.** O vídeo disse que o `LIKE 'ana%'` usa a árvore criada com uma opção própria no PostgreSQL. A versão precisa: isso vale para qualquer ordenação diferente da `C` (a `pt_BR` e a `en_US`, por exemplo). A ordenação padrão de um banco é a que foi escolhida quando o servidor foi criado; confira com `SHOW lc_collate;`. A opção é `text_pattern_ops`: `CREATE INDEX ON usuarios (arroba text_pattern_ops);`.

### A4 · Índices que faltam, índices que sobram, e criar sem parar a loja

- **A chave estrangeira sem índice.** O PostgreSQL cria índice sozinho para a chave primária e para `UNIQUE`, não para a chave estrangeira. Se a tela do restaurante busca "os pedidos do restaurante 9", a coluna `pedidos.restaurante_id` precisa de índice. E há um custo escondido: apagar um restaurante obriga o banco a procurar pedidos que apontam para ele; sem índice, cada apagamento varre `pedidos`.
- **O índice que ninguém usa.** No PostgreSQL, a visão `pg_stat_user_indexes` conta, na coluna `idx_scan`, quantas vezes cada índice foi usado desde que as estatísticas foram zeradas. Um índice com `idx_scan = 0` depois de meses de uso normal é candidato a sair. Antes de apagar, confira se algum relatório raro (o fechamento do mês) depende dele, e se ele não é `UNIQUE` (aí ele protege uma regra, mesmo sem ser usado para buscar).
- **`CREATE INDEX CONCURRENTLY`.** Constrói o índice sem bloquear as escritas, mas demora mais. Não pode rodar dentro de uma transação (`BEGIN … COMMIT`). Se falhar no meio, deixa um índice marcado como inválido (`INVALID` no `\d`), que não serve para buscar mas ainda custa nas escritas: apague-o e rode de novo.
