# Banco de perguntas — Aula 8.2 — Chave-valor, wide-column, grafos e busca

> Documentação interna. Método: skill `escola-conteudo-e-perguntas`. Ponteiros: `→ §n` = seção n do roteiro; `→ An` = parte An da seção "Aprofundando" (narrada); `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### Conceitos
- Formato da pergunta decide o tipo de banco → §1, §9
- Chave-valor: só "valor desta chave", sem junção nem filtro → §2
- Wide-column: chave de partição, linhas espalhadas e ordenadas, modelar pela consulta → §2
- Wide-column ≠ colunar analítico → §2
- Grafo: pontos, ligações, perguntas sobre caminhos → §2
- Índice invertido (o índice do fim do livro) → §3
- Radical (*stemming*), configuração de idioma → §3
- `tsvector`, GIN, `ts_rank`, `@@` (filtro × ordem) → §3, A1
- `pg_trgm` (trigramas) e `unaccent` → §3, A2
- Motor de busca como projeção; fonte da verdade → §3
- CDC e consumidor idempotente; slot de replicação → §3, §6, A4
- Radical × sinônimo × significado → §6

### Números e contas
- LIKE com curinga no começo: custo proporcional ao tamanho da tabela; GIN quase plano → §3, §6
- Ingressos: milhões de buscas no mesmo minuto → §4
- Loja média: 5.000 produtos, ~2 buscas/s, segundo degrau resolve → §4, teste
- Atraso do motor: gravado agora, achado "daqui a alguns instantes" → §5
- Medir com o volume de daqui a dois anos → §6
- Bytes de log segurados por um slot (`pg_wal_lsn_diff`) → A4

### Como fazer
- Receita do segundo degrau em SQL (função imutável, coluna gerada, pesos, GIN, `websearch_to_tsquery`, `ts_rank`) → §3, A1
- Conferir com `EXPLAIN ANALYZE`: `Bitmap Index Scan` × `Seq Scan`, `Execution Time` → §8, A1
- Índice de trigramas e busca por similaridade → A2
- Pôr o formato no relacional (PK, índice composto, autojunção, `WITH RECURSIVE`) → A3
- Vigiar o slot do CDC (`pg_replication_slots`) e pôr teto (`max_slot_wal_keep_size`) → §6, A4

### Julgamento
- Subir de degrau quando um número pede, não antes → §6
- Ingressos: salto direto ao motor, com CDC → §4, §6
- Grafo e wide-column só quando o relacional não aguenta o formato → A3
- Cada banco novo é mais uma peça para operar → §5
- Atraso de projeção: quase sempre aceitável, mas decidir sabendo → §5

### Crenças erradas (com o caso que refuta)
- "Wide-column é banco colunar" → Cassandra agrupa por partição; colunar guarda coluna por coluna para relatório (§2)
- "O LIKE varre o banco inteiro" → varre a tabela; já é ruim o suficiente (§6)
- "O filtro de busca já ordena por relevância" → `@@` só diz sim/não; ordem com `ts_rank` (§3)
- "Radical acha sinônimo e significado" → três ferramentas diferentes (§6)
- "Precisa de Elasticsearch para ter busca boa" → loja média resolve no segundo degrau (§4, §6)
- "O motor de busca vira a fonte da verdade" → é projeção; o banco continua dono (§3)
- "`unaccent` direto na coluna gerada funciona" → o banco recusa: função não imutável (§8, A1)

### Casos reais
- Sessão no Redis (chave-valor) → §2
- Cassandra, HBase, Bigtable (wide-column); sensores → §2
- "Pessoas que você talvez conheça" (grafo) → §2
- Venda de ingressos na abertura de um show → §4
- Debezium lendo o WAL por slot de replicação → A4

### Ligações
- Vem de: aula 8.1 (`EXPLAIN`, GIN), aula 7.5 (idempotência), aula 6.6 (cache), aula 3.4 (índice)
- Vai para: 8.3 (WAL, como grava no disco), 8.4 (colunar de verdade), 8.5 (escolher pelo formato), módulo 13 (busca)
- Confunde-se com: wide-column × colunar; radical × sinônimo × semântica; `EXPLAIN` × `EXPLAIN ANALYZE`

## Objetivos

Ao final, o aluno consegue:
- **O1** diferenciar chave-valor, wide-column e grafo pelo formato de pergunta que cada um resolve, e dizer quando o relacional ainda basta.
- **O2** explicar por que o LIKE com curinga no começo não escala e como o índice invertido resolve.
- **O3** montar a receita da busca de texto do PostgreSQL em português e conferir com `EXPLAIN ANALYZE` que o índice foi usado.
- **O4** decidir em que degrau da escada da busca ficar, pelos números.
- **O5** explicar o motor de busca como projeção alimentada por CDC, com consumidor idempotente, e o risco do leitor parado.
- **O6** criticar confusões comuns: wide-column × colunar, filtro × relevância, radical × sinônimo × significado.

## Banco de perguntas

**P1 · O2 · explicar · → §3**
Explique, com a imagem do índice do fim do livro, por que a busca de texto do banco acha "corrida" sem ler a tabela inteira, e o LIKE `'%corrida%'` não.
- *Gabarito:* o índice invertido guarda, para cada palavra (reduzida ao radical), a lista das linhas onde ela aparece: o banco vai direto à palavra e pega a lista, como no índice do livro. O LIKE com curinga no começo não sabe onde a palavra começa, então o índice comum não serve e ele lê linha por linha.
- *Erro típico:* "o LIKE é lento porque compara letra por letra". O problema é ler todas as linhas, não a comparação.

**P2 · O2 · calcular · → §3, §6; aula 5.5**
Um catálogo tem 300.000 produtos, com ~1,5 kB de texto cada (nome + descrição). Cada busca com LIKE `'%x%'` lê o texto inteiro. No pico há 25 buscas por segundo. Quantos dados o banco lê por segundo só para buscas? E se o catálogo dobrar?
- *Gabarito:* 300.000 × 1,5 kB = 450 MB por busca. × 25 = ~11 GB/s. Dobrando o catálogo, dobra: ~22 GB/s. O custo do LIKE cresce reto com o tamanho da tabela; o do índice invertido quase não cresce.
- *Erro típico:* calcular só uma busca (450 MB) e achar aceitável. O pico multiplica.

**P3 · O1 · diferenciar · → §2**
Qual a diferença entre um banco wide-column, como o Cassandra, e um banco colunar analítico? Dê o uso típico de cada.
- *Gabarito:* o wide-column agrupa as linhas por chave de partição, espalha entre máquinas e ordena dentro do grupo: escrita massiva lida sempre pela mesma chave (sensores, mensagens). O colunar guarda cada coluna separada no disco, para relatórios que leem poucas colunas de muitas linhas. Nomes parecidos, problemas opostos.
- *Erro típico:* "os dois guardam por coluna". O wide-column guarda linhas agrupadas, não colunas.

**P4 · O6 · diferenciar · → §6**
Um cliente busca "tênis para correr" e o time quer que ache também (a) "tênis de corrida", (b) "calçado esportivo" e (c) "algo para minha maratona". Qual ferramenta resolve cada um?
- *Gabarito:* (a) radical: "correr" e "corrida" se encontram pela raiz (se o radical do idioma juntar as duas; confira). (b) sinônimo: pede um dicionário de sinônimos configurado. (c) significado: busca semântica, o degrau apagado da escada.
- *Erro típico:* "a busca de texto em português resolve os três". O radical só junta formas da mesma palavra.

**P5 · O3 · achar · → A1, §8**
Você criou a busca e quer saber se ela usa o índice e quanto tempo leva de verdade. Que comando roda e o que procura na saída?
- *Gabarito:* `EXPLAIN ANALYZE` antes do `SELECT`. Procura `Bitmap Index Scan on <índice GIN>` (usou) ou `Seq Scan` (não usou), e a linha `Execution Time`, o tempo medido. Com dados de volume parecido com o real.
- *Erro típico:* usar só `EXPLAIN`, que mostra o plano estimado, sem rodar e sem tempo real.

**P6 · O5 · achar · → A4**
O disco do banco principal está enchendo e o time suspeita do CDC. Onde você olha e que número confirma a suspeita?
- *Gabarito:* na visão `pg_replication_slots`, o slot do CDC. A conta `pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)` diz quantos bytes de log ele segura. Se o número cresce sem parar, o leitor parou e o banco está guardando o log por ele.
- *Erro típico:* apagar arquivos de log na mão. Quebra o banco; o certo é religar o leitor ou, em último caso, remover o slot sabendo que o CDC vai recomeçar do zero.

**P7 · O1 · decidir · → §2, A3**
Num app de academia: (a) o token de sessão; (b) os batimentos cardíacos de cada aluno a cada segundo durante o treino, lidos por aluno e horário; (c) "alunos que treinam com seus parceiros de treino". O app tem 3.000 alunos. Qual formato é cada um, e o que você faria hoje?
- *Gabarito:* (a) chave-valor; (b) escrita massiva por chave e horário (formato wide-column); (c) caminho (grafo). Com 3.000 alunos, tudo cabe no relacional: tabela com chave primária para a sessão (ou o Redis, se já existir como cache), tabela com índice em `(aluno_id, horario)` para os batimentos, autojunção da tabela de parcerias para (c). Banco novo só quando um número pedir.
- *Erro típico:* pôr três bancos novos porque "cada formato tem o seu". Cada banco é mais uma peça para operar (§5).

**P8 · O4 · decidir · → §4, §6**
Uma livraria online tem 80.000 títulos e ~5 buscas por segundo. Os clientes reclamam que "Saramago" com erro de digitação ("Saramgo") não acha nada. O time propõe Elasticsearch. O que você faz?
- *Gabarito:* continua no segundo degrau e acrescenta o `pg_trgm` com índice GIN no nome/autor e busca por similaridade, que acha "Saramgo". O volume é pequeno; um motor de busca seria mais um sistema para operar. Antes, mede com dados no tamanho esperado para dois anos.
- *Erro típico:* "erro de digitação exige motor de busca". O `pg_trgm` resolve erro de digitação dentro do banco (A2).

**P9 · O4 · decidir · → §4, §6, §5**
Um marketplace tem 40 milhões de anúncios, 1.500 buscas/s no pico, e quer autocompletar e relevância fina. As buscas já disputam o banco com as vendas. O que você propõe, e o que precisa aceitar?
- *Gabarito:* subir para o terceiro degrau: motor de busca como projeção, alimentado por CDC, com consumidor idempotente. A fonte da verdade fica no banco. Aceita mais um sistema para operar e um atraso entre gravar e achar.
- *Erro típico:* mover os anúncios para o motor e tirar do banco. O motor é cópia derivada, não o dono do dado.

**P10 · O5 · explicar · → §3, A4; aula 7.5**
Por que o worker que leva as mudanças do CDC para o motor de busca precisa ser idempotente? Dê o jeito simples de conseguir isso.
- *Gabarito:* a mesma mudança pode chegar duas vezes (ex.: o worker cai depois de gravar no motor e antes de confirmar a leitura). Gravar o documento usando o id do produto como id do documento faz a segunda gravação só sobrescrever com o mesmo conteúdo.
- *Erro típico:* "o CDC garante que cada mudança chega uma vez". Não garante; o consumidor tem de aguentar a repetição.

**P11 · O6 · refutar · → §3**
Um colega diz: "a busca já usa o índice GIN e o `@@`, então os resultados vêm em ordem de relevância". Responda.
- *Gabarito:* o `@@` só diz se a linha combina; a ordem que sai é qualquer uma. A relevância se pede: `ORDER BY ts_rank(busca, q) DESC`, com pesos por campo para o nome valer mais que a descrição.
- *Erro típico:* aceitar porque "os primeiros pareciam bons" num teste com poucos produtos.

**P12 · O6 · refutar · → §3, §8, A1**
A IA escreveu `GENERATED ALWAYS AS (to_tsvector('portuguese', unaccent(nome))) STORED` e diz que "funciona em qualquer PostgreSQL". O que vai acontecer, e qual a correção?
- *Gabarito:* o banco recusa: coluna gerada só aceita função imutável, e o `unaccent` não é declarado assim. A saída é uma função própria, `IMMUTABLE`, que chama o `unaccent` com o dicionário fixo, e usar essa função na coluna gerada e na pergunta.
- *Erro típico:* trocar a coluna gerada por um gatilho sem entender o motivo; ou tirar o `unaccent` e perder "José = Jose".

**P13 · O3 · interpretar · → §3, A1**
A coluna `busca` foi gerada com `to_tsvector('portuguese', …)`, mas a consulta usa `websearch_to_tsquery('simple', 'corridas')`. Produtos com "corrida" no nome não aparecem. Leia o par e explique.
- *Gabarito:* as configurações dos dois lados são diferentes. No texto guardado, "corrida" virou o radical do português; na pergunta, a configuração `simple` não reduz "corridas" ao radical. Os termos não batem e o resultado perde produtos. Use `portuguese` nos dois lados.
- *Erro típico:* "faltou índice". O índice está lá; os termos é que são diferentes.

**P14 · O3 · interpretar · → A1**
Um `EXPLAIN ANALYZE` da busca mostrou:
`Seq Scan on produtos (actual time=0.02..412.7 rows=38 …)` · `Filter: (to_tsvector('portuguese', nome) @@ …)` · `Execution Time: 413.1 ms`. A tabela tem 900.000 linhas e existe um índice GIN na coluna gerada `busca`. O que está errado?
- *Gabarito:* a consulta não usa a coluna `busca`: ela calcula `to_tsvector(...)` na hora, sobre `nome`, então o índice da coluna gerada não serve e o banco varre as 900.000 linhas (413 ms). Reescreva o filtro como `busca @@ q`. O esperado depois é `Bitmap Index Scan on <índice>` e poucos milissegundos.
- *Erro típico:* "o banco escolheu varrer porque a tabela é pequena". Com 900.000 linhas e 38 resultados, a varredura vem da consulta, não do tamanho.

**P15 · O5 · interpretar · → A4, §6**
Numa consulta à `pg_replication_slots`, o slot `cdc_busca` aparece com `active = false`, e a conta de bytes segurados subiu de 2 GB ontem para 48 GB hoje. O disco tem 60 GB livres. O que estes números dizem e o que você faz agora?
- *Gabarito:* o leitor do CDC parou (slot inativo) e o banco está guardando o log por ele: +46 GB em um dia; no ritmo atual, o disco enche em cerca de um dia. Agora: religar o leitor (o worker). Se não der a tempo, remover o slot conscientemente, sabendo que o CDC terá de recarregar a busca do zero. Para o futuro: alerta no número de bytes e `max_slot_wal_keep_size` como teto.
- *Erro típico:* aumentar o disco e esperar. Só adia: o slot parado segura o log para sempre.

**P16 · O3 · interpretar · → §8, A1**
A IA entregou a busca de produtos e diz que "está pronta". Você roda e vê:
`ALTER TABLE produtos ADD COLUMN busca tsvector GENERATED ALWAYS AS (to_tsvector('portuguese', unaccent(nome))) STORED;` → `ERROR: generation expression is not immutable` · e, na consulta, `WHERE busca @@ to_tsquery('portuguese', $1)`, que falha quando o usuário digita `tênis "corrida"`.
Explique os dois erros e o que você pede no lugar.
- *Gabarito:* (1) a coluna gerada só aceita funções imutáveis (mesmo resultado para a mesma entrada), e o `unaccent` não é declarado assim, porque depende do dicionário configurado: a saída é a função `sem_acento`, que embrulha o `unaccent` com o dicionário fixo e é declarada `IMMUTABLE`. (2) `to_tsquery` espera a sintaxe dela (operadores `&`, `|`, `!`) e quebra com o texto livre do usuário, como aspas: usar `websearch_to_tsquery`, que aceita o texto como o usuário digita. E nos dois lados a mesma configuração (`portuguese`) e a mesma `sem_acento`. Por fim, conferir com `EXPLAIN ANALYZE` que o índice GIN foi usado.
- *Erro típico:* "trocar a coluna gerada por um `unaccent` na consulta". Aí o lado da coluna fica sem tirar acento, os dois lados não batem, e "José" deixa de achar "Jose".

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P3, P7 · O2: P1, P2 · O3: P5, P13, P14, P16 · O4: P8, P9 · O5: P6, P10, P15 · O6: P4, P11, P12.
- **Toda pergunta aponta seção que existe e ensina aquilo:** SQL da receita e leitura do `EXPLAIN ANALYZE` → A1 (criado nesta revisão); trigramas → A2; formatos no relacional → A3; slot, `pg_replication_slots`, `pg_wal_lsn_diff`, `max_slot_wal_keep_size` e o id do documento como idempotência → A4; idempotência como conceito → aula 7.5; conta de ordem de grandeza → aula 5.5.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 2 (P1, P10) · calcular 1 (P2) · achar 2 (P5, P6) · diferenciar 2 (P3, P4) · decidir 3 (P7, P8, P9) · refutar 2 (P11, P12) · interpretar 4 (P13, P14, P15, P16). **Total: 16.**

## Revisão
- 2026-12-15 (revisão 2): mapa do assunto em 7 camadas; objetivos O1–O6; "Para aprofundar" A1 (receita da busca em SQL + `EXPLAIN ANALYZE`), A2 (`pg_trgm` e similaridade), A3 (o mesmo formato no relacional, `WITH RECURSIVE`), A4 (CDC por slot de replicação, leitor parado, teto de log); glossário ganhou `@@`, `EXPLAIN ANALYZE`, função imutável, similaridade por trigramas, slot de replicação, `WITH RECURSIVE`. Precisão corrigida na narração: "a busca volta vazia" → "perde resultados" (998 → 998 palavras; a narração está a 52 palavras do teto e não recebe mais nada). O exercício pedia a receita e o `EXPLAIN ANALYZE` sem o SQL ter sido ensinado: agora aponta para A1. A resposta 1 do teste afirmava "relacional com duas junções" sem a aula ensinar: agora ensinado em A3. Lacunas que ficam: sinônimos (dicionário de sinônimos) e busca semântica são só nomeados, não cobrados além da diferença conceitual (P4).
- 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (§7), com A1–A4 narrados em TELA/NARRAÇÃO (850 palavras, ≈ 4 min 50 s); sem teto de tempo; narração total 1848 palavras (~10,6 min). Ponteiros `→ An` mantidos.
- 2026-12-15: ordem Da prática → Aprofundando → Com a IA; o "Com a IA" virou demonstração (IA1 o básico com a IA, IA2 aprofundando com a IA), com os erros típicos antigos mantidos na IA2. Ponteiros `→ §n` do Com a IA continuam válidos. Pergunta nova: P16 (interpretar o erro do banco e a consulta que a IA escreveu, → §8, A1). Total 16.
