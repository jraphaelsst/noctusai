# Aula 3.4 — Índices: como o banco acha as coisas rápido

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Dados: o básico que ninguém pode pular |
| Duração-alvo | ~13,4 min de narração (≈ 2342 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando"), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica o custo e o benefício de um índice: leitura muito mais rápida em troca de escrita mais lenta e espaço, sabe em quais colunas vale criar um, distingue a árvore B do índice invertido e mede o efeito com EXPLAIN ANALYZE. Escolhe a ordem das colunas de um índice composto pela consulta. |
| Pré-requisito | Aulas 3.2 e 3.3 |
| Fontes (internas, não narradas) | DDIA cap. 3 (índices como estrutura derivada; custo na escrita; árvores B, profundidade O(log n), poucos níveis mesmo com muitos dados) · S3 L04 (SQL tuning; insight I1-52) · documentação do PostgreSQL (índices criados automaticamente para chave primária e restrição única, não para colunas de chave estrangeira; `EXPLAIN`) · conhecimento de livro-texto: varredura completa, índice único, índice composto · documentação do PostgreSQL (índices GIN, `tsvector`, extensão `pg_trgm` para `LIKE '%x%'`; `EXPLAIN ANALYZE`: "cost" é estimativa do planejador, o tempo real é medido; "Operator Classes and Operator Families": com ordenação diferente de C, `LIKE 'prefixo%'` só usa árvore B criada com `text_pattern_ops` / `varchar_pattern_ops`) · E1, vídeo `E1:V09` [08:31–09:30], [18:30–20:00], [26:31–28:30] (EXPLAIN ANALYZE ao vivo; LIKE com varredura ~5 ms; busca por texto sem índice 139 ms; com GIN 0,3 ms) · E1, vídeo `E1:V04` [10:01–11:30] (indexar tudo encarece a escrita). Versões precisas ensinadas: a varredura cresce em linha reta (não exponencial); só o `%` inicial derruba a árvore B; "custo" do plano é estimativa; cada índice é uma escrita a mais por insert/update que o toca · documentação do PostgreSQL (índices de várias colunas: só a coluna da esquerda guia a busca; `CREATE INDEX CONCURRENTLY` não bloqueia escritas; o `CREATE INDEX` comum bloqueia) · checagem de fatos 2026-12-15: PostgreSQL 18 (lançado em 2025-09-25): "skip scan" em índices B-tree de várias colunas, https://www.postgresql.org/docs/18/release-18.html e https://www.postgresql.org/docs/18/indexes-multicolumn.html (lido 2026-12-15) · Instagram, "comunidade de um bilhão" em 20/06/2018, https://about.instagram.com/blog/announcements/welcome-to-igtv (lido 2026-12-15) |
| Aplicação de referência | busca de usuário por @ no Instagram, real (ver `../../APLICACOES-DE-REFERENCIA.md`). Só comportamento observável (o @ é único, o perfil abre rápido); nada sobre o banco interno do app. Da prática: laboratório de busca de produtos (10 mil linhas), simulado. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo (16 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" trocado pelo laboratório com EXPLAIN ANALYZE (LIKE × busca por texto sem e com GIN); índice invertido e curinga no começo na seção 3; custo na escrita com o cartão de altura (P10). · revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): índice composto e a ordem das colunas (igualdade primeiro, ordenação depois; lista telefônica); bloco novo "Com a IA" (índice sem medir; criar índice em tabela grande em produção travando as escritas, `CONCURRENTLY`); teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 16 perguntas (`banco-de-perguntas.md`); "Para aprofundar" A1 (ler o plano no SQLite e no PostgreSQL; `.timer on`, `.indexes`, `\d`; estimado × medido; `Rows Removed by Filter`), A2 (contas: níveis da árvore, varredura linear por busca, escritas por índice), A3 (quando o índice não ajuda: seletividade, tabela pequena, função na coluna e índice de expressão, composto sem a primeira coluna e o pulo do PostgreSQL 18, prefixo com ordenação diferente de C), A4 (chave estrangeira sem índice, `pg_stat_user_indexes`, cuidados do `CONCURRENTLY`); correções de precisão: a regra do `text_pattern_ops` vale para qualquer ordenação diferente de C, e a ordenação padrão é a do servidor (A3 e resposta 3 do teste); 2 termos no glossário; ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 6. Aprofundando (≈ 6 min 55 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Quatro cartões: "A1 · ler um plano e medir o tempo", "A2 · as contas do índice", "A3 · quando o índice não ajuda", "A4 · índices que faltam, que sobram, e criar sem parar a loja".

**NARRAÇÃO:**
Até aqui, o básico: o que é um índice, a árvore B, o índice composto, o invertido, e o custo de cada um. Agora, vamos aprofundar em quatro partes. Como ler o plano de uma consulta e medir o tempo. As contas do índice. Os casos em que o índice não ajuda. E os índices que faltam, os que sobram, e como criar um sem parar a loja.

#### A1 — Como ler um plano e medir o tempo

**TELA:** um terminal do SQLite. `.timer on` e, depois de uma consulta, `Run Time: real 0.045 ...`, com o número depois de `real` aceso ("segundos"). `.indexes usuarios` lista os índices. Depois, as duas respostas de `EXPLAIN QUERY PLAN`:

```
QUERY PLAN
`--SCAN usuarios                                              ← varredura completa
QUERY PLAN
`--SEARCH usuarios USING INDEX idx_usuarios_arroba (arroba=?)  ← usou o índice
```

Notas pequenas: "versões antigas: `SCAN TABLE`" e "`USING COVERING INDEX` = o índice já tinha todas as colunas; a tabela nem foi aberta".

**NARRAÇÃO:**
Um índice não se cria no palpite. Se mede. Você viu uma medição de verdade no "Da prática". Aqui, como ler o que o banco responde, nos dois bancos.
No SQLite, o banco do exercício, há três comandos do terminal. "Ponto timer on" faz aparecer o tempo depois de cada consulta. O número depois da palavra "real" é o tempo em segundos. "Ponto indexes", seguido do nome da tabela, lista os índices dela.
E "explain query plan", escrito antes da consulta, mostra o **plano**: o caminho que o banco escolheu. Há duas respostas que importam. "Scan" quer dizer varredura completa. "Search", usando um índice, quer dizer que o índice foi usado. Versões antigas escrevem "scan table", e a ideia é a mesma.
E se aparecer "using covering index", índice que cobre, quer dizer que o índice já tinha todas as colunas pedidas, e a tabela nem foi aberta.

**TELA:** o terminal `psql` do PostgreSQL. `\d pedidos` mostra a tabela com os índices no fim. Depois, a saída de `EXPLAIN ANALYZE`:

```
Seq Scan on pedidos  (cost=0.00..1834.00 rows=52 width=48) (actual time=0.015..11.920 rows=49 loops=1)
  Filter: (cliente_id = 42)
  Rows Removed by Filter: 99951
Execution Time: 11.960 ms
```

Cada parte se acende conforme a narração, com rótulos: "tipo de acesso", "estimativa do planejador (cost não é tempo)", "medido de verdade", "linhas lidas e jogadas fora: índice faltando?", "tempo total". Ao lado, a lista de tipos: "`Seq Scan` = varredura · `Index Scan` / `Bitmap Index Scan` = usou índice · `Index Only Scan` = só o índice bastou".

**NARRAÇÃO:**
No PostgreSQL, "barra d", seguido do nome da tabela, no terminal psql, mostra a tabela com os índices no fim. E o "explain analyze" responde como na tela. Leia da esquerda para a direita.
Primeiro, o **tipo de acesso**. "Seq scan" é varredura. "Index scan" ou "bitmap index scan" quer dizer que usou índice. "Index only scan": só o índice bastou.
O primeiro parêntese é a **estimativa** do planejador, a parte do banco que escolhe o caminho. O "cost" não é tempo. E "rows cinquenta e dois" é o palpite de quantas linhas virão.
O segundo parêntese é o **medido**: o tempo real, em milissegundos, e quarenta e nove linhas de verdade.
Agora, a linha mais reveladora: "rows removed by filter", linhas removidas pelo filtro, noventa e nove mil novecentas e cinquenta e uma. São as linhas lidas e jogadas fora. Essa é a assinatura de um índice faltando.
E, no fim, o tempo de execução. Compare esse número antes e depois de criar o índice.

#### A2 — As contas do índice

**TELA:** uma árvore B que cresce nível por nível, com "500 entradas por página (valor de exemplo; depende do tamanho da chave)": "1 nível: 500 · 2 níveis: 250 mil · 3 níveis: 125 milhões · 4 níveis: 62,5 bilhões". Uma seta mostra "1 bilhão de arrobas → 4 níveis → umas 4 páginas lidas".

**NARRAÇÃO:**
Agora, três contas.
Primeira: **quantos níveis**. Cada página de uma árvore B guarda centenas de entradas. O número depende do tamanho da chave. Use quinhentas como exemplo.
Um nível alcança quinhentas entradas. Dois níveis, quinhentas vezes quinhentas: duzentas e cinquenta mil. Três, cento e vinte e cinco milhões. Quatro, sessenta e dois bilhões e meio.
Por isso um bilhão de arrobas cabe em quatro níveis. A busca lê umas quatro páginas, em vez de um bilhão de linhas.

**TELA:** um gráfico em linha reta: "10 mil linhas: 5 ms · 1 milhão: ~500 ms · 10 milhões: ~5 s". Depois, um contador "20 buscas por segundo × 5 s = 100 s de trabalho a cada segundo", com o banco ficando vermelho. Nota: "ordem de grandeza: cache, disco e paralelismo mudam o número exato".

**NARRAÇÃO:**
Segunda: **a varredura cresce em linha reta**. Se varrer dez mil linhas leva cinco milissegundos, varrer um milhão, que é cem vezes mais, leva por volta de meio segundo. E varrer dez milhões, uns cinco segundos.
E isso é **por busca**. Com vinte buscas por segundo, o banco precisaria de cem segundos de trabalho a cada segundo. É assim que uma tabela que cresce derruba um banco sem nenhum código novo.
É uma conta de ordem de grandeza: cache, disco e paralelismo mudam o número exato.

**TELA:** uma linha nova entra numa tabela com 3 índices: 4 gravações acendem (a linha + 3 entradas). Com 6 índices, 7 gravações. Depois, dois `UPDATE`s. Um muda uma coluna sem índice: "pode sair barato". O outro muda uma coluna indexada: no PostgreSQL, todos os índices da tabela recebem uma entrada nova, não só o da coluna que mudou. Nota: "o mesmo acontece quando a linha nova não cabe na mesma página do disco".

**NARRAÇÃO:**
Terceira: **cada índice é uma escrita a mais**. Uma tabela com três índices faz, a cada linha nova, quatro gravações: a linha, e uma entrada em cada índice. Com seis índices, sete gravações.
E na atualização? Um update que não muda nenhuma coluna indexada pode sair barato. Mas, no PostgreSQL, quando o update muda uma coluna indexada, ou quando a linha nova não cabe na mesma página do disco, ele grava uma entrada nova em **todos** os índices da tabela. Não só no da coluna que mudou.

#### A3 — Quando o índice não ajuda

**TELA:** cinco casos em cartões, um por vez. Cartão 1: a coluna `status` com 3 valores; "entregue" ocupa 90% da tabela (varredura em sequência ✓, o índice fica apagado); "pendente" ocupa 1% (o índice acende ✓). Rótulo: "**seletividade**". Cartão 2: uma tabela com algumas centenas de linhas; varrer e usar o índice empatam.

**NARRAÇÃO:**
Às vezes o índice existe e não ajuda. São cinco casos.
Um: **a condição devolve boa parte da tabela**. Um índice na coluna de status, que tem só três valores, não ajuda a buscar os pedidos entregues quando noventa por cento estão entregues. É mais barato ler a tabela em sequência do que pular de entrada em entrada. O banco percebe isso pela **seletividade**, que é quanto da tabela a condição devolve, e escolhe a varredura de propósito. O mesmo índice pode ajudar a buscar os pendentes, se forem um por cento.
Dois: **a tabela é pequena**. Com algumas centenas de linhas, varrer é tão rápido quanto usar o índice, e o banco pode ignorá-lo.

**TELA:** cartão 3: `WHERE lower(email) = 'ana@exemplo.com'` com um ✗ sobre o índice de `email` ("o índice guarda o e-mail como foi gravado"). Duas saídas: "gravar já em minúsculas (aula 3.2 §3)" e `CREATE INDEX ON clientes (lower(email));` com o rótulo "índice de expressão". Cartão 4: o índice (cliente, data) como lista telefônica; a consulta "pedidos de ontem de todos" sem o cliente; uma nota "PostgreSQL 18: pula pelos valores da 1ª coluna, se forem poucos"; com milhares de clientes, ✗; o índice certo: (data).

**NARRAÇÃO:**
Três: **a consulta aplica uma função na coluna**. Por exemplo, procurar o e-mail convertido para minúsculas. Isso não usa o índice do e-mail, porque o índice guarda o e-mail como foi gravado, não em minúsculas.
Há duas saídas. Gravar o e-mail já na forma canônica, em minúsculas, como na aula 3.2. Ou criar um **índice de expressão**: um índice sobre o e-mail já convertido para minúsculas.
Quatro: **o índice composto sem a primeira coluna**. O índice em cliente e data é guiado pelo cliente. Sem o cliente na consulta, o banco, no máximo, percorre o índice inteiro.
O PostgreSQL dezoito aprendeu a "pular" pelos valores da primeira coluna, quando ela tem poucos valores distintos. Mas, com milhares de clientes, isso não salva a consulta "pedidos de ontem, de todos". Para ela, o índice certo começa pela data.

**TELA:** cartão 5: `LIKE 'ana%'` descendo a árvore, com a etiqueta "ordenação ≠ `C` (pt_BR, en_US…)". O comando `SHOW lc_collate;` responde a ordenação do banco. Depois, `CREATE INDEX ON usuarios (arroba text_pattern_ops);`.

**NARRAÇÃO:**
Cinco: **o começo do texto e a ordenação**. A gente disse que buscar o arroba que começa com "ana" usa a árvore criada com uma opção própria, no PostgreSQL. A versão precisa: isso vale para qualquer ordenação diferente da chamada "C", a mais simples. A do português do Brasil e a do inglês americano, por exemplo.
A ordenação padrão de um banco é a que foi escolhida quando o servidor foi criado. Para conferir, use o comando "show lc collate". E a opção se chama "text pattern ops", padrões de texto.

#### A4 — Índices que faltam, índices que sobram, e criar sem parar a loja

**TELA:** as tabelas `restaurantes` e `pedidos`. Selos automáticos de índice em "chave primária" e "UNIQUE"; a coluna `pedidos.restaurante_id` (chave estrangeira) fica sem selo, com um ponto de exclamação. A tela do restaurante busca "os pedidos do restaurante 9" e varre. Depois, apagar o restaurante 9 faz o banco varrer `pedidos` procurando quem aponta para ele.

**NARRAÇÃO:**
Por fim, os índices que faltam e os que sobram.
**A chave estrangeira sem índice.** O PostgreSQL cria índice sozinho para a chave primária e para as colunas únicas. Mas não para a chave estrangeira.
Se a tela do restaurante busca "os pedidos do restaurante nove", a coluna do restaurante, na tabela de pedidos, precisa de índice.
E há um custo escondido. Apagar um restaurante obriga o banco a procurar os pedidos que apontam para ele. Sem índice, cada apagamento varre a tabela de pedidos inteira.

**TELA:** uma consulta à visão `pg_stat_user_indexes`, com a coluna `idx_scan` acesa. Um índice mostra `idx_scan = 0` após meses. Duas perguntas aparecem antes da lixeira: "algum relatório raro depende dele (o fechamento do mês)?" e "ele é `UNIQUE`? então protege uma regra".

**NARRAÇÃO:**
**O índice que ninguém usa.** No PostgreSQL, uma visão do sistema, chamada "pg stat user indexes", conta quantas vezes cada índice foi usado desde que as estatísticas foram zeradas. Está na coluna "idx scan".
Um índice com zero usos depois de meses de uso normal é candidato a sair. Antes de apagar, confira duas coisas. Se algum relatório raro, como o fechamento do mês, depende dele. E se ele não é único. Nesse caso, ele protege uma regra, mesmo sem ser usado para buscar.

**TELA:** `CREATE INDEX CONCURRENTLY idx_… ON pedidos (…);` constrói o índice enquanto as escritas continuam passando ao lado, com uma barra de progresso mais longa. Três avisos: "não roda dentro de `BEGIN … COMMIT`", "se falhar no meio: índice `INVALID` no `\d`", "inválido não serve para buscar, mas custa nas escritas → apague e rode de novo".

**NARRAÇÃO:**
E **criar sem parar a loja**. "Create index concurrently", criar índice ao mesmo tempo, constrói o índice sem bloquear as escritas. Mas demora mais.
Ele não pode rodar dentro de uma transação. E, se falhar no meio, deixa um índice marcado como inválido. Esse índice não serve para buscar, mas ainda custa nas escritas. Apague e rode de novo.

### 7. Com a IA (≈ 1 min 5 s)

#### IA1 — o básico com a IA

**TELA:** o terminal com o Claude Code, como exemplo de assistente. O pedido, em texto: "A tela 'meus pedidos' ficou lenta. A consulta filtra por cliente e ordena por data. Que índice você criaria? Mostre o plano antes e depois." A resposta, curta: "Crie índices em `cliente_id`, `data`, `status` e `total`." Um cartão "confira" com o item "um índice para cada coluna, sem medir" e um ✗. Depois, a correção pedida: "o plano antes: `Seq Scan`, 11,9 ms · índice composto em (`cliente_id`, `data`) · o plano depois: `Index Scan`, 0,08 ms" (valores de exemplo).

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Aqui, o Claude Code, como exemplo. A IA é ótima para ler um plano de execução e sugerir um índice. Peça um índice para a tela lenta, com o plano antes e depois.
Ela propõe quatro índices, um por coluna, sem ter medido nada. Índice sem medição é palpite, e cada um é uma escrita a mais. Peça o plano antes e depois. E confira a ordem das colunas: o índice composto, com o cliente primeiro e a data depois.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Explique este plano linha por linha", com a saída de `EXPLAIN ANALYZE` colada: `Seq Scan on pedidos ... Rows Removed by Filter: 99951`. Depois: "escreva a migração que cria o índice na tabela de produção". Dois itens ganham ✗ um de cada vez: "'o cost de 1834 quer dizer 1,8 segundo'" e "`CREATE INDEX` comum numa tabela grande, com as escritas travadas", este último com a correção ao lado: "`CREATE INDEX CONCURRENTLY` (PostgreSQL), fora de transação; se falhar, conferir o índice `INVALID`".

**NARRAÇÃO:**
Agora, aprofundando. Cole o plano e peça a explicação linha por linha. Confira com o que você aprendeu na parte um: se ela ler o "cost" como tempo, corrija. O tempo é o medido, no segundo parêntese. E as linhas removidas pelo filtro são a assinatura do índice faltando.
Depois, peça a migração. Aqui mora o erro mais perigoso: criar um índice numa tabela grande, em produção, do jeito comum, pode bloquear as escritas na tabela até ele ficar pronto. A forma que não para a loja é a da parte quatro, com os cuidados dela. Pergunte sempre: isso trava a tabela?

### 8. Fechamento (≈ 25 s)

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
2. Rode `EXPLAIN QUERY PLAN` numa busca por um arroba e anote o que aparece (no SQLite, "SCAN" quer dizer varredura completa). Meça o tempo da busca: no terminal do SQLite, `.timer on` mostra o tempo de cada comando ("Aprofundando", A1).
3. Crie um índice único na coluna do arroba. Rode o plano e a busca de novo. Anote o que mudou.
4. Agora meça o contrário: o tempo para inserir cem mil linhas novas **sem** o índice e **com** ele. O que você ganhou e o que você pagou?
5. Peça à IA para explicar o plano de execução linha por linha e confira com o que você mediu.
6. Uma armadilha comum: o PostgreSQL cria índice sozinho para a chave primária e para restrições únicas, mas não para colunas de chave estrangeira. Na tabela de pedidos da aula 3.2, a coluna do restaurante tem índice ("Aprofundando", A4)? Deveria ter? Escreva a consulta que justifica a sua resposta.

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
