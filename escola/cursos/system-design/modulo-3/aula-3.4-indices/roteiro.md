# Aula 3.4 — Índices: como o banco acha as coisas rápido

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Dados: o básico que ninguém pode pular |
| Duração-alvo | ~4,8 min de narração (≈ 846 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica o custo e o benefício de um índice: leitura muito mais rápida em troca de escrita mais lenta e espaço, sabe em quais colunas vale criar um, distingue a árvore B do índice invertido e mede o efeito com EXPLAIN ANALYZE. |
| Pré-requisito | Aulas 3.2 e 3.3 |
| Fontes (internas, não narradas) | DDIA cap. 3 (índices como estrutura derivada; custo na escrita; árvores B, profundidade O(log n), poucos níveis mesmo com muitos dados) · S3 L04 (SQL tuning; insight I1-52) · documentação do PostgreSQL (índices criados automaticamente para chave primária e restrição única, não para colunas de chave estrangeira; `EXPLAIN`) · conhecimento de livro-texto: varredura completa, índice único, índice composto · documentação do PostgreSQL (índices GIN, `tsvector`, extensão `pg_trgm` para `LIKE '%x%'`; `EXPLAIN ANALYZE`: "cost" é estimativa do planejador, o tempo real é medido; "Operator Classes and Operator Families": com ordenação diferente de C, `LIKE 'prefixo%'` só usa árvore B criada com `text_pattern_ops` / `varchar_pattern_ops`) · Renato Augusto, YouTube `UYOr-rpQs1I` [08:31–09:30], [18:30–20:00], [26:31–28:30] (EXPLAIN ANALYZE ao vivo; LIKE com varredura ~5 ms; busca por texto sem índice 139 ms; com GIN 0,3 ms) · Renato Augusto, YouTube `8Z8JAtEEan0` [10:01–11:30] (indexar tudo encarece a escrita). Versões precisas ensinadas: a varredura cresce em linha reta (não exponencial); só o `%` inicial derruba a árvore B; "custo" do plano é estimativa; cada índice é uma escrita a mais por insert/update que o toca |
| Aplicação de referência | busca de usuário por @ no Instagram, real (ver `../../APLICACOES-DE-REFERENCIA.md`). Só comportamento observável (o @ é único, o perfil abre rápido); nada sobre o banco interno do app. Da prática: laboratório de busca de produtos (10 mil linhas), simulado. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" trocado pelo laboratório com EXPLAIN ANALYZE (LIKE × busca por texto sem e com GIN); índice invertido e curinga no começo na seção 3; custo na escrita com o cartão de altura (P10). · revisão de precisão (arquiteto), 2026-12-04 |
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

### 2. O conceito: o índice (≈ 1 min 5 s)

**TELA:** um livro aberto no índice remissivo do fim: "transação ... p. 212". Depois, ao lado da tabela usuarios, surge uma estrutura separada: a coluna arroba em ordem alfabética, cada valor com uma seta para a sua linha na tabela. A lista se reorganiza numa árvore de três níveis; a busca desce, nível por nível: "a–m" → "an–ap" → "ana.souza" → a linha. Os ramos descartados ficam cinza a cada passo.

**NARRAÇÃO:**
Sem índice, o banco faz o que se chama de **varredura completa** da tabela: lê linha por linha, da primeira à última, comparando cada uma. Funciona com mil linhas. Com um bilhão, não.
Um **índice** é uma estrutura separada, mantida pelo próprio banco, que guarda os valores de uma coluna **em ordem**, cada um apontando para a linha onde está o resto do dado. É como o índice no fim de um livro: você não lê o livro inteiro para achar a palavra "transação". Vai ao índice, que está em ordem alfabética, e ele diz a página.
O tipo de índice mais comum nos bancos relacionais é a **árvore B**. Ela organiza os valores em níveis, como um índice de índices. A busca começa no topo e, a cada nível, descarta quase tudo o que não interessa. Por isso, mesmo com um bilhão de entradas, a busca desce poucos níveis, normalmente três ou quatro, em vez de ler um bilhão de linhas.
E como os valores estão em ordem, o mesmo índice serve também para intervalos e para o começo de um texto: os pedidos entre segunda e sexta, ou os arrobas que começam com "ana". No PostgreSQL com a ordenação do português, que é a padrão, isso exige criar o índice com uma opção própria para padrões de texto.

### 3. Exemplo real: o arroba no Instagram (≈ 50 s)

**TELA:** o comando aparece:

```sql
CREATE UNIQUE INDEX idx_usuarios_arroba ON usuarios (arroba);
```

Embaixo, a mesma consulta antes e depois: "sem índice: 1.000.000.000 linhas lidas" → "com índice: 4 níveis, 1 linha lida" (valores de exemplo). Uma tentativa de criar outra conta "ana.souza" é barrada com um ✗ e o rótulo "arroba já existe". Depois, duas buscas lado a lado: `'ana%'` desce a árvore (✓, etiqueta pequena "no Postgres pt_BR: índice com `text_pattern_ops`"); `'%souza'` não acha por onde começar (✗, "o curinga no começo"). Por fim, um índice invertido: uma coluna de palavras ("anel", "panela", "pressão"), cada uma com a lista das linhas onde aparece; a busca por "anel" acende duas linhas, e só elas.

**NARRAÇÃO:**
Para abrir um perfil pelo arroba, o índice certo fica na coluna do arroba. E aqui ele faz um segundo trabalho: como cada arroba só pode existir uma vez, o índice é **único**. Se alguém tentar criar uma conta com um arroba que já existe, o banco recusa.
Agora, um detalhe que confunde muita gente. Buscar os arrobas que **começam** com "ana" pode usar a árvore criada com aquela opção, porque o começo do texto é conhecido. O que derruba a árvore é o curinga **no começo**: "termina com souza", ou "contém souza". Sem o começo, a ordem não ajuda, e o banco volta a varrer.
Para achar palavras dentro de um texto existe outro tipo de índice, o **índice invertido**: para cada palavra, a lista das linhas onde ela aparece. É o coração da peça **busca**, que volta no módulo oito.

### 4. O que você abre mão (≈ 35 s)

**TELA:** padrão "altura do cartão como custo" (P10). Dois cartões lado a lado: "leitura" e "escrita". Índices entram na tabela um a um, com os rótulos "cliente", "produto", "data", "status". A cada índice, o cartão "leitura" encolhe um pouco e o cartão "escrita" cresce e ganha um halo na cor de alerta. Um quinto índice aparece com o rótulo "nenhuma consulta usa" e fica cinza.

**NARRAÇÃO:**
Agora o custo. Quando uma consulta fica lenta, a tentação é indexar tudo: cliente, produto, data, status.
Só que cada índice é uma estrutura a mais para manter. Toda vez que uma linha é criada, ou que uma coluna indexada muda, o banco precisa atualizar também aquele índice. **Cada índice é uma escrita a mais.** Numa loja, isso pesa justamente na hora de pôr no carrinho e de comprar, que é a escrita que não pode ficar lenta.
O índice também ocupa espaço, em disco e na memória. E um índice que nenhuma consulta usa é só custo.
Por isso o normal são **poucos índices, bem escolhidos**: nas colunas pelas quais o sistema busca, filtra, ordena ou junta tabelas de verdade.

### 5. Da prática: medir com EXPLAIN (≈ 1 min 10 s)

**TELA:** uma tabela "produtos" com "10.000 linhas" (laboratório, valores medidos num exemplo). Três resultados de `EXPLAIN ANALYZE` empilhados, cada um com a linha do plano e o tempo real destacados: "LIKE '%anel%' · Seq Scan · ~5 ms"; "busca por texto, sem índice · Seq Scan · 139 ms", na cor de alerta; "busca por texto, com índice GIN · Bitmap Index Scan · 0,3 ms". Ao lado de cada plano, a palavra "cost" aparece riscada e "tempo real" acesa. Por fim, uma janela de conversa genérica, sem marca, com a pergunta "o que este plano de execução quer dizer?".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: índice não se cria no palpite. Se mede.
Quase todo banco tem um comando, normalmente chamado **EXPLAIN**, que mostra o plano de execução: se a consulta vai varrer a tabela ou usar um índice. Com a variação **EXPLAIN ANALYZE**, ele roda a consulta de verdade e mostra o tempo.
Num laboratório com dez mil produtos, buscar "anel" com um LIKE de curinga no começo varre a tabela inteira e leva uns cinco milissegundos. Então trocamos pela busca por texto do próprio banco, que entende palavras. E ela fica **mais lenta**: cento e trinta e nove milissegundos. Por quê? Porque sem índice o banco quebra o texto de cada linha em palavras na hora, a cada busca. Cria-se o índice invertido, que no PostgreSQL se chama **GIN**, e a mesma busca cai para três décimos de milissegundo.
Três lições. A ferramenta certa sem o índice pode ser pior que a errada. A varredura cresce em linha reta, com o número de linhas vezes o número de buscas: não é explosiva, mas é o que derruba o banco com a tabela grande e muita gente buscando. E compare o **tempo real**, não o número de "custo" do plano, que é só uma estimativa do banco.
Se o plano parecer grego, cole na IA que você usa e peça uma explicação linha por linha. Depois confira com o que você mediu.

### 6. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: um índice é uma cópia ordenada de uma coluna que leva direto à linha. Ele troca escrita mais lenta e espaço por leitura muito mais rápida. Para palavras dentro do texto, o índice é outro: o invertido. Crie poucos, onde o sistema realmente busca, e meça o tempo real antes e depois.
Na próxima aula: o erro de desempenho mais comum entre a aplicação e o banco, o problema N mais um.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O que o banco faz para achar uma linha quando a coluna buscada não tem índice?
2. Se índice deixa a leitura tão mais rápida, por que não criar um índice em todas as colunas?
3. Um índice na coluna do arroba ajuda a buscar "todos os arrobas que **contêm** souza"? Por quê?

<details><summary>Respostas</summary>

1. Uma varredura completa: lê a tabela linha por linha, comparando cada uma.
2. Porque cada índice precisa ser atualizado em toda escrita na tabela e ocupa espaço; um índice que nenhuma consulta usa é só custo.
3. Não. A árvore B guarda os valores em ordem, e isso só ajuda quando se conhece o começo do texto (no PostgreSQL com ordenação que não seja a C, como a pt_BR padrão, nem isso: o `LIKE 'ana%'` só usa um índice criado com `text_pattern_ops` / `varchar_pattern_ops` ou com a ordenação C); o curinga no começo derruba a árvore. Para palavras dentro do texto, usa-se um índice invertido (no PostgreSQL, GIN; para trechos de texto, a extensão `pg_trgm`), e para busca de verdade, a peça busca (módulo 8).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Meça um índice com a ajuda da IA que você usa (no curso, o Claude Code serve de exemplo).

1. Peça à IA um script que crie, no **SQLite**, uma tabela de usuários com um milhão de linhas de arrobas inventados.
2. Rode `EXPLAIN QUERY PLAN` numa busca por um arroba e anote o que aparece (no SQLite, "SCAN" quer dizer varredura completa). Meça o tempo da busca.
3. Crie um índice único na coluna do arroba. Rode o plano e a busca de novo. Anote o que mudou.
4. Agora meça o contrário: o tempo para inserir cem mil linhas novas **sem** o índice e **com** ele. O que você ganhou e o que você pagou?
5. Peça à IA para explicar o plano de execução linha por linha e confira com o que você mediu.
6. Uma armadilha comum: o PostgreSQL cria índice sozinho para a chave primária e para restrições únicas, mas não para colunas de chave estrangeira. Na tabela de pedidos da aula 3.2, a coluna do restaurante tem índice? Deveria ter? Escreva a consulta que justifica a sua resposta.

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
