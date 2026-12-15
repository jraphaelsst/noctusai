# Aula 8.2 — Chave-valor, wide-column, grafos e busca

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · Modelos de dados e armazenamento |
| Duração-alvo | ~11,5 min de narração (≈ 2013 palavras a ~175 palavras/min), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno reconhece o problema que cada tipo de banco resolve (chave-valor, wide-column, grafo) e sobe a escada da busca na ordem certa: LIKE → busca de texto do próprio banco (com `pg_trgm` e `unaccent`) → motor de busca como projeção, alimentado por CDC; e monta a receita do segundo degrau em português (configuração `portuguese` dos dois lados, pesos por campo, `websearch_to_tsquery`, `unaccent` por função imutável). |
| Pré-requisito | Aula 3.4 (índices) · Aula 8.1 (relacional × documento) |
| Fontes (internas, não narradas) | DDIA cap. 2 (modelos de grafo) e cap. 3 (índice invertido; famílias de colunas do Bigtable/Cassandra × armazenamento colunar analítico) · documentação do PostgreSQL (busca de texto: `tsvector`, `to_tsquery`, `ts_rank`, coluna gerada, índice GIN; extensões `pg_trgm` e `unaccent`) · documentação do Debezium (CDC lendo o WAL) · documentação do PostgreSQL (*replication slots*: o slot lógico retém WAL enquanto o consumidor atrasa; consumidor parado pode encher o disco da principal; `pg_trgm` com GIN indexa `LIKE '%x%'`; stemmer Snowball do português: "correndo"/"correr" → mesmo radical) · E1, vídeo `E1:V09` (núcleo da busca; tabela LIKE × FTS em [32:31–34:30]) · E1, vídeo `E1:V17` [23:01–32:31] (LIKE em escala, índice invertido, motor de busca alimentado por CDC na venda de ingressos) · E1, vídeo `E1:V04` [17:00–18:00] (limites do FTS levando ao motor de busca) · E1, vídeo `E1:V03` [32:31–33:30] (projeção para o motor de busca) · E1, vídeo `E1:V31` [16:30] (chave-valor; o rótulo "colunar" corrigido) · documentação do PostgreSQL (configurações de busca de texto, `setweight`, `websearch_to_tsquery`; colunas geradas exigem expressão imutável; `unaccent` não é imutável) · caixa de ferramentas (privada) item 8 (receita de busca pt-BR) |
| Aplicação de referência | sessão de login (chave-valor) · "pessoas que você talvez conheça" (grafo) · busca de produto num marketplace como o Mercado Livre · venda de ingressos de um show grande (o degrau de escala), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (16 perguntas, com gabarito) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas; "Para aprofundar" A1–A4 (a receita da busca em SQL e a leitura do `EXPLAIN ANALYZE`; `pg_trgm` na prática; o mesmo formato no relacional antes de um banco novo; CDC na prática e o leitor parado); precisão: "a busca volta vazia" → "perde resultados" (configuração diferente nos dois lados nem sempre zera o resultado); ponteiros no teste; narração 998 → 998 palavras · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: quatro perguntas, quatro formas (≈ 20 s)

**TELA:** o desenho de um app de compras com quatro balões saindo dele: "quem está logado?", "guardar bilhões de leituras de sensores", "pessoas que você talvez conheça", "busca: tênis corrida". Cada balão ganha uma cor de destaque, um por vez.

**NARRAÇÃO:**
Um mesmo app faz perguntas muito diferentes ao banco. Quem está logado agora? Onde guardo bilhões de leituras que chegam sem parar? Quem são os amigos dos meus amigos? Quais produtos combinam com "tênis corrida"?
Cada pergunta tem um formato. E, para alguns formatos, existe um tipo de banco feito sob medida.

### 2. Chave-valor, wide-column e grafo (≈ 1 min 40 s)

**TELA:** três quadros lado a lado, com as peças registradas. Quadro 1: a peça **Cache** com o rótulo "chave-valor": uma chave "sessao:8f3a" aponta para um valor "Ana, logada até 10h15" (valores de exemplo). Quadro 2: a peça **Banco de dados** na variante partição, com P0, P1 e P2; dentro de P1, linhas agrupadas pela chave "sensor-42" e ordenadas por horário. Um cartão pequeno ao lado: "wide-column ≠ colunar analítico (aula 8.4)". Quadro 3: a peça **Banco de dados** com o rótulo "grafo": pontos ligados por linhas; um caminho de dois saltos acende de "Ana" até "Bruno", passando por "Carla".

**NARRAÇÃO:**
**Chave-valor** é o mais simples: você entrega uma chave e recebe um valor. Sem junção, sem filtro, sem consulta por outro campo. Em troca, é rapidíssimo. É o lugar natural da sessão de login, do carrinho, do contador. O Redis é o exemplo mais conhecido, e por isso ele aparece tanto como cache.
**Wide-column**, ou banco de colunas largas, é a família do Cassandra, do HBase e do Bigtable. As linhas são agrupadas por uma chave de partição, espalhadas entre muitas máquinas, e ordenadas dentro de cada grupo. Serve para volume enorme de escrita, como leituras de sensores ou mensagens, lidas sempre pela mesma chave. O preço: você modela a tabela pela consulta que vai fazer, e não tem junção.
Um cuidado com o nome: wide-column **não** é banco colunar. O colunar guarda cada coluna separada, para relatórios. Esse é outro bicho, e aparece daqui a duas aulas.
**Grafo** guarda pontos e ligações. Ele brilha quando a pergunta é sobre caminhos: amigos de amigos, quem indicou quem, a rota mais curta. É o tipo de pergunta por trás do "pessoas que você talvez conheça".

### 3. A escada da busca (≈ 2 min 20 s)

**TELA:** padrão de escada (P19), com quatro degraus. Degrau 1: `LIKE '%tenis%'` com a tabela inteira sendo varrida, linha por linha. Degrau 2: a peça **Banco de dados** com um índice invertido ao lado: "tênis → linhas 1, 4" e "corrida → linhas 1, 7"; a linha 1 acende. Embaixo, os rótulos `tsvector` · `GIN` · `ts_rank` · `pg_trgm` · `unaccent`, e o par "José = Jose". Degrau 3: a peça **Busca**, com contorno tracejado de dado derivado, recebendo o dado do banco por uma linha que passa pelo log do banco, pela peça **Fila** (variante log/tópico) e por um worker. Degrau 4, apagado: "busca por significado (mais adiante no curso)". Num balão ao lado do degrau 2, a receita em português, uma linha por vez: "idioma: portuguese (no texto e na pergunta)" · "nome pesa A, descrição pesa B" · "pergunta do usuário: websearch_to_tsquery".

**NARRAÇÃO:**
A busca de texto merece uma escada própria, porque quase todo app precisa dela.
**Primeiro degrau: o LIKE.** Procurar "tênis" com um curinga no começo obriga o banco a varrer a tabela inteira, linha por linha. É o curinga no início que impede o uso do índice comum. Pior: não há relevância, e "tênis" com acento não acha "tenis" sem acento.
**Segundo degrau: a busca de texto do próprio banco.** O banco quebra o texto em palavras, reduz cada uma ao radical, para que "correndo" e "correr" se encontrem, e monta um **índice invertido**: para cada palavra, a lista das linhas onde ela aparece. É o índice do fim do livro, aplicado ao seu catálogo.
No PostgreSQL, a receita é uma coluna gerada do tipo tsvector, um índice GIN sobre ela e a ordenação por relevância com a função ts rank. Atenção: o filtro sozinho só diz se a linha combina. A ordem por relevância você pede.
Para nomes, pedaços de palavra e erros de digitação, entra a extensão pg trgm, que, com um índice GIN, também faz o LIKE com curinga no começo usar índice. Para que José e Jose sejam a mesma pessoa, a extensão unaccent.
Em português, três detalhes fazem a diferença. Use a configuração do idioma, a portuguese, dos dois lados: no texto guardado e na pergunta. Se um lado usa outra configuração, os radicais não batem e a busca perde resultados. Dê peso aos campos: a palavra no nome do produto vale mais que na descrição. E passe o que o usuário digitou por uma função feita para isso, a websearch to tsquery, que aceita aspas e sinal de menos sem quebrar a consulta.
**Terceiro degrau: um motor de busca**, como o Elasticsearch ou o OpenSearch. Ele entra quando os números pedem: muito volume de busca, tolerância a erros, autocompletar, relevância fina. Mas ele entra como **projeção**: uma cópia derivada. A fonte da verdade continua no banco. Uma técnica chamada **CDC**, captura de mudanças, lê o log do banco e manda cada mudança para o índice de busca. E quem consome essas mudanças precisa ser idempotente: a mesma mudança pode chegar duas vezes.

### 4. O degrau de escala: venda de ingressos (≈ 40 s)

**TELA:** um relógio marca "10h00, abertura das vendas" (valor de exemplo). Uma multidão de pontos de dado digita o nome de um artista ao mesmo tempo. O degrau 3 da escada acende, e a peça **Busca** recebe o tráfego, enquanto a peça **Banco de dados** fica livre para as reservas.

**NARRAÇÃO:**
Num site de ingressos, na abertura de um show grande, milhões de pessoas buscam o mesmo nome no mesmo minuto. E digitam errado.
Ali o terceiro degrau se paga: a busca sai do banco que guarda as reservas, e cada um aguenta a sua carga.
Já na loja média, o segundo degrau resolve com sobra.

### 5. O que você abre mão (≈ 30 s)

**TELA:** cada degrau ganha uma etiqueta de custo: degrau 1 "lento e sem relevância"; degrau 2 "mais um índice para manter na escrita"; degrau 3 "mais um sistema para operar" e um relógio pequeno "atraso entre gravar e achar".

**NARRAÇÃO:**
Cada tipo novo de banco é mais uma peça para operar, monitorar e manter em sincronia.
O motor de busca cobra um atraso: o produto gravado agora aparece na busca daqui a alguns instantes. Quase sempre dá para viver com isso. Mas decida sabendo.

### 6. Da prática (≈ 55 s)

**TELA:** a escada inteira, com uma seta subindo do degrau 1 ao 3 e o rótulo "suba quando um número pedir". Ao lado, três cartões separados: "radical", "sinônimo", "significado". Por fim, um gráfico simples "tempo da busca × tamanho do catálogo" com duas linhas: "LIKE" subindo reta e "busca do banco com GIN" quase plana; uma etiqueta: "meça com o seu volume antes de subir de degrau".

**NARRAÇÃO:**
Quem trabalha com isso ensina nessa ordem: saia do LIKE para a busca do próprio banco, e só suba para o motor de busca quando os limites aparecerem. No caso dos ingressos, em escala gigante, o salto é direto, e com CDC, que lê o log sem disputar as transações do banco. Só vigie o leitor: se ele parar, o banco guarda o log esperando por ele, e o disco da principal pode encher.
Dois cuidados de precisão. Radical, sinônimo e significado são três ferramentas diferentes: o radical junta "correndo" e "correr"; sinônimo pede um dicionário configurado; e significado é busca semântica.
E o LIKE com curinga varre a tabela, não o banco inteiro. É ruim o suficiente.
E uma opinião nossa: antes de propor um motor de busca, gere dados de teste no tamanho que você espera para daqui a dois anos e meça a busca do banco com eles. Na maioria dos catálogos de loja, ela responde em poucos milissegundos, e um sistema a menos para operar vale muito.

### 7. Aprofundando (≈ 4 min 50 s)

**TELA:** o título "Aprofundando", com quatro etiquetas: "A1 a receita do segundo degrau", "A2 o pg_trgm", "A3 o mesmo formato no relacional", "A4 o CDC na prática".

**NARRAÇÃO:**
Até aqui, o básico. Agora, a busca montada de verdade no PostgreSQL, o caso do erro de digitação, quando o banco que você já tem dá conta, e como o motor de busca fica em dia sem travar o banco.

#### A1 — A receita do segundo degrau, em SQL

**TELA:** a receita inteira, para `produtos(id, nome, descricao)` no PostgreSQL 12 ou mais novo:
```sql
CREATE EXTENSION IF NOT EXISTS unaccent;

-- 1. O unaccent embrulhado numa função imutável, com o dicionário fixo
CREATE FUNCTION sem_acento(text) RETURNS text
  LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT
  AS $$ SELECT public.unaccent('public.unaccent'::regdictionary, $1) $$;

-- 2. A coluna gerada: nome pesa A, descrição pesa B, idioma portuguese
ALTER TABLE produtos ADD COLUMN busca tsvector GENERATED ALWAYS AS (
  setweight(to_tsvector('portuguese', sem_acento(coalesce(nome, ''))), 'A') ||
  setweight(to_tsvector('portuguese', sem_acento(coalesce(descricao, ''))), 'B')
) STORED;

-- 3. O índice invertido
CREATE INDEX produtos_busca_gin ON produtos USING GIN (busca);

-- 4. A consulta: mesma configuração, texto do usuário por websearch_to_tsquery,
--    filtro com @@ e ordem pedida com ts_rank
SELECT id, nome, ts_rank(busca, q) AS nota
FROM produtos, websearch_to_tsquery('portuguese', sem_acento('tenis corrida')) AS q
WHERE busca @@ q
ORDER BY nota DESC
LIMIT 20;
```
Cada passo acende junto com o problema da §3 que ele resolve: "José = Jose" → `sem_acento`; "radicais batem" → `portuguese` dos dois lados; "nome na frente" → pesos A/B; "filtrar" → `@@`; "ordenar" → `ts_rank`. Depois, a saída de `EXPLAIN ANALYZE` com duas linhas destacadas: "`Bitmap Index Scan on produtos_busca_gin` → usou o índice (`Seq Scan` → não usou)" e "`Execution Time: … ms` → o número a comparar com o seu limite". Um aviso: "EXPLAIN ANALYZE RODA a consulta: nunca num UPDATE/DELETE de produção sem querer". Nota: "tabela pequena: o banco pode preferir varrer (aula 8.1)".

**NARRAÇÃO:**
Vamos montar o segundo degrau da escada, a busca dentro do PostgreSQL, numa tabela de produtos com nome e descrição. A receita tem quatro passos, e cada um resolve um problema que você viu na escada.
Passo um: a função "sem acento". Ela embrulha a extensão unaccent numa função que sempre dá o mesmo resultado para a mesma entrada, o que o banco exige para usá-la numa coluna gerada. Ela resolve "José" igual a "Jose".
Passo dois: uma coluna gerada, chamada "busca". Ela guarda o nome e a descrição já quebrados em radicais, com a configuração de português. E dá peso A para o nome e peso B para a descrição. É isso que põe o nome na frente.
Passo três: o índice invertido, do tipo GIN, sobre essa coluna.
Passo quatro: a consulta. O texto do usuário passa pela mesma configuração de português e pela mesma função sem acento. Os dois lados precisam bater, senão os radicais não se encontram. O operador de arroba dupla filtra, e o ts rank dá a nota que ordena.
Para conferir, ponha EXPLAIN ANALYZE antes da consulta. Diferente do EXPLAIN sozinho, ele **roda** a consulta e mostra o tempo real. Por isso, nunca use num comando que altera ou apaga dados em produção, a menos que você queira que ele aconteça.
Na saída, procure duas coisas. "Bitmap Index Scan", com o nome do índice: o índice foi usado. Se aparecer "Seq Scan", não foi. E "Execution Time": o tempo medido, que é o número a comparar com o seu limite.
Como na aula oito ponto um, teste com volume parecido com o real: em tabela pequena, o banco pode preferir varrer.

#### A2 — O pg_trgm na prática: pedaço de palavra e erro de digitação

**TELA:** a palavra "camiseta" se quebra em pedaços de três letras: "cam", "ami", "mis", "ise"…; "camizeta" se quebra ao lado, e os pedaços em comum se ligam por linhas. Depois:
```sql
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX produtos_nome_trgm ON produtos USING GIN (nome gin_trgm_ops);

-- o LIKE com curinga no começo passa a poder usar índice:
SELECT id FROM produtos WHERE nome ILIKE '%camis%';
-- erro de digitação: o operador % compara por similaridade
SELECT id, nome, similarity(nome, 'camizeta') AS s
FROM produtos WHERE nome % 'camizeta' ORDER BY s DESC;
```
Duas fichas: "serve: nomes de pessoas, códigos, pedaços de palavra" e "não entende idioma: 'correndo' × 'correr' só por acaso".

**NARRAÇÃO:**
A busca por radical não ajuda com erro de digitação nem com pedaço de palavra. Para isso existe o **trigrama**: um pedaço de três letras. "Camiseta" vira "cam", "ami", "mis", "ise", e assim por diante. Dois textos com muitos trigramas em comum são parecidos, mesmo com uma letra trocada.
Na tela, a extensão pg trgm e um índice GIN de trigramas sobre o nome.
Com ele, a busca com curinga no começo, "qualquer coisa, camis, qualquer coisa", passa a poder usar índice.
E o operador de porcentagem compara por similaridade. A consulta acha "camiseta" mesmo quando o usuário digita "camizeta", e ordena pelo quanto cada nome é parecido.
Use para nomes de pessoas, códigos e pedaços de palavra, onde o radical não ajuda. Mas ele não entende idioma: "correndo" e "correr" só ficam parecidos por acaso.

#### A3 — O mesmo formato, ainda no relacional

**TELA:** três perguntas, cada uma com a solução relacional ao lado. "Por chave (sessão, carrinho)": uma tabela com chave primária; nota "Redis ganha: fração de milissegundo, tudo em memória, ou cache de leituras repetidas (aula 6.6)". "Escrita massiva por chave e horário (sensores)": uma tabela com índice em `(sensor_id, horario)`, "aguenta muito até pedir partição". "Caminhos curtos (amigos de amigos)": a tabela de amizades juntada com ela mesma duas vezes; e, para caminho variável, `WITH RECURSIVE` repetindo a junção até não achar mais nada. Embaixo, dois limiares: "grafo dedicado: caminhos longos ou variáveis, consulta frequente — cada salto multiplica as linhas" e "wide-column: a escrita passa do que uma máquina aguenta, e você modela a tabela pela consulta".

**NARRAÇÃO:**
Antes de pôr um banco novo, veja se o formato da pergunta já cabe no banco que você tem.
**Por chave**, como sessão e carrinho: uma tabela com chave primária já responde "o valor desta chave" por índice. O Redis ganha quando a latência precisa ser de fração de milissegundo, com tudo em memória, ou quando o volume de leituras repetidas pede um cache, como na aula seis ponto seis.
**Escrita massiva lida por chave e horário**, como sensores: uma tabela com índice no sensor e no horário aguenta muito, até o volume pedir partição.
**Caminhos curtos**, como amigos de amigos: duas junções da tabela de amizades com ela mesma. Para caminhos de tamanho variável, o SQL tem a consulta recursiva, que repete a junção até não achar mais nada.
Então, quando o banco dedicado se paga? O grafo, quando os caminhos ficam longos ou variáveis e a consulta é frequente: cada salto a mais multiplica as linhas que a junção relacional precisa percorrer. O wide-column, quando a escrita passa do que uma máquina aguenta, e você aceita modelar a tabela pela consulta.

#### A4 — CDC na prática: o leitor e o perigo do leitor parado

**TELA:** o log do banco (o WAL, detalhado na aula 8.3) como uma fita; um marcador "slot de replicação: li até aqui" sobre ela; o banco só apaga a fita atrás de todos os marcadores. Uma ferramenta (o Debezium, como exemplo) lê a fita e publica cada mudança na peça **Fila**; um worker consome e atualiza o motor de busca. Cuidado 1: a mesma mudança chega duas vezes; o worker grava o documento com "id do documento = id do produto" e a segunda gravação só sobrescreve igual; nota "consumidor idempotente, aula 7.5". Cuidado 2: o worker para, o marcador congela e a fita se acumula enchendo um disco. Uma consulta:
`pg_replication_slots` · `pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)` → "bytes de log que o slot segura"; um alerta "quando crescer". Por fim, um teto: "`max_slot_wal_keep_size` (PostgreSQL 13+)": passado o teto, a fita é descartada, o slot fica inválido e o leitor recomeça do zero, mas o disco da principal fica salvo.

**NARRAÇÃO:**
Por fim, o CDC na prática. No PostgreSQL, ele lê o log do banco, o WAL, que a próxima aula detalha, por meio de um **slot de replicação**: um marcador que diz "o leitor já leu até aqui". O banco só apaga o log que todos os slots já leram.
Uma ferramenta comum para isso é o Debezium. Ele publica cada mudança numa fila, de onde um worker atualiza o motor de busca.
Dois cuidados.
Primeiro: **a mesma mudança pode chegar duas vezes**, por exemplo se o worker cai depois de gravar e antes de confirmar. Por isso o consumidor é idempotente, como na aula sete ponto cinco. Ele grava o documento no motor usando o id do produto como id do documento. Assim, gravar de novo só sobrescreve com o mesmo conteúdo.
Segundo: **leitor parado enche o disco**. Se o worker para, o slot não anda, e o banco guarda o log desde aquele ponto. A consulta da tela mostra cada slot e quantos bytes de log ele está segurando. Alerte quando esse número crescer.
E, desde o PostgreSQL treze, existe um teto para isso. Passado o teto, o banco descarta o log e o slot fica inválido. O leitor precisa recomeçar do zero, mas o disco do banco principal fica salvo.

### 8. Com a IA (≈ 1 min 30 s)

#### IA1 — o básico com a IA

**TELA:** o terminal de um assistente de IA (o exemplo é o Claude Code; qualquer assistente serve). O pedido: "Na minha loja tenho: o carrinho de cada sessão, a leitura de 2.000 sensores de temperatura por minuto, 'clientes que compraram isto também compraram' e a busca de produtos (50 mil itens). Que forma de banco serve para cada pergunta?" A resposta, em quatro linhas: "carrinho: chave-valor (Redis)"; "sensores: wide-column (Cassandra)"; "recomendação: grafo (Neo4j)"; "busca: Elasticsearch". Ao lado, um cartão "confira": "a forma de cada pergunta ✓"; "precisa de um banco novo para cada uma? 2.000 por minuto, 50 mil itens: o PostgreSQL que você já tem dá conta? ✗ — a escada, degrau a degrau". Carimbo no canto: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. O exemplo é o Claude Code, mas vale para qualquer assistente.
O básico: liste as perguntas que o seu sistema faz e peça a forma de banco que serve para cada uma.
A IA costuma acertar a forma: chave-valor para o carrinho, wide-column para sensores, grafo para recomendação, motor de busca para a busca. O erro está no salto. Ela põe um banco novo para cada pergunta, sem olhar os números. Dois mil sensores por minuto e cinquenta mil produtos cabem, com folga, no banco que você já tem. Peça a escada: qual degrau o seu volume pede hoje, e que número faria subir.

#### IA2 — aprofundando com a IA

**TELA:** um novo pedido: "Monte a busca de produtos em português, sem acento, com relevância, no PostgreSQL, e o CDC para o motor de busca quando precisar." A resposta mostra uma coluna gerada com `unaccent(...)` dentro; um ✗ na cor de alerta acende com o erro do banco "a função precisa ser imutável", e ao lado aparece a função `sem_acento` da A1. Uma segunda linha, `to_tsquery('portuguese', texto_do_usuario)`, ganha a etiqueta "quebra com aspas" e é trocada por `websearch_to_tsquery`. Um "EXPLAIN ANALYZE" acende, com "índice usado? ✓" e "Execution Time". Depois, o desenho do CDC proposto: "Debezium → fila → worker"; um cartão "e se o worker parar?" fica vazio na resposta, e o aluno escreve: "alerta nos bytes que o slot segura · teto `max_slot_wal_keep_size`".

**NARRAÇÃO:**
Agora, aprofundando. A IA conhece a receita da parte um, mas costuma errar em pontos previsíveis.
Ela põe o unaccent direto na coluna gerada, e o banco recusa, porque a coluna gerada só aceita funções que dão sempre o mesmo resultado, e o unaccent não é declarado assim. A saída comum é a da receita: uma função própria que embrulha o unaccent com o dicionário fixo.
Ela passa o texto do usuário para uma função que quebra com aspas. A da receita, websearch to tsquery, aceita o texto como o usuário digita.
E esquece de conferir o plano. Rode o EXPLAIN ANALYZE, com dados de verdade, e veja o índice sendo usado.
Se pedir o CDC, confira o perigo da parte quatro: o que acontece se o leitor parar. Se a resposta não fala do slot segurando log e enchendo o disco, ela está incompleta.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: cada tipo de banco responde a um formato de pergunta. E a busca sobe uma escada: LIKE, busca do banco, motor como projeção.
Na próxima aula: como o banco grava no disco, e por que uns escrevem rápido e outros leem rápido.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Num app de entregas: (a) o carrinho do usuário, lido e gravado pela chave do usuário; (b) "restaurantes que seus amigos pediram na semana"; (c) a posição de cada entregador a cada 5 s, sempre lida por entregador e período. Qual tipo de banco cada um sugere, e qual deles você manteria no relacional mesmo assim, até um número pedir? *(→ §2, A3)*
2. Na loja, o cliente busca "sao paulo camiseta" e não acha a "Camiseta São Paulo"; quando acha algo, a ordem parece aleatória. A consulta é `LIKE '%sao paulo camiseta%'`. Explique os três problemas e a receita do segundo degrau que resolve cada um. *(→ §3, A1)*
3. A loja tem 5.000 produtos e cerca de 2 buscas por segundo no pico (valores de exemplo). Um colega propõe um motor de busca. O que você responde, e que números fariam você mudar de ideia? Se um dia ele entrar, onde fica a fonte da verdade e como o motor recebe as mudanças? *(→ §3, §4, §6, A4)*

<details><summary>Respostas</summary>

1. (a) chave-valor; (b) grafo; (c) wide-column (escrita massiva, lida pela chave do entregador e ordenada por horário). Na escala de um app pequeno ou médio, o (b) costuma ficar no relacional, com duas junções e um índice: o grafo só se paga quando os caminhos ficam longos ou a consulta, frequente demais (§2, A3).
2. (a) O curinga no começo varre a tabela inteira. (b) Sem acento não acha com acento, e a frase inteira precisa aparecer igual, na mesma ordem. (c) Não há relevância. Receita: coluna tsvector gerada com a configuração portuguese e unaccent (por uma função imutável), índice GIN, a pergunta por websearch_to_tsquery na mesma configuração e ORDER BY ts_rank, com o nome pesando mais que a descrição (§3; o SQL inteiro está em A1).
3. A busca do próprio banco resolve com sobra; meça com o volume esperado antes de subir. Mudaria com números como: centenas de buscas por segundo disputando o banco das vendas, catálogo de milhões de itens, ou necessidade real de tolerância a erro e autocompletar que o pg_trgm não cobre. Se entrar, a fonte da verdade continua no banco; o motor é uma projeção alimentada por CDC, com um consumidor idempotente (§3, §4, §6, A4).
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. No app do seu projeto (ou num app que você conhece), encontre uma pergunta de cada formato: por chave, por caminho, de escrita massiva e de busca de texto. Se algum formato não existir, diga isso: é uma boa notícia.
2. Para a busca de texto, diga em que degrau da escada você está hoje e qual número faria você subir para o próximo (buscas por segundo, tamanho do catálogo, erros de digitação reclamados).
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, a receita da busca de texto no seu banco: a coluna gerada, o índice e a consulta ordenada por relevância, mais `unaccent` para nomes. Antes de aceitar, rode a consulta com `EXPLAIN ANALYZE` e confira se o índice foi usado e se o resultado vem ordenado por relevância. A receita em SQL e como ler a saída do `EXPLAIN ANALYZE` estão na parte A1 do "Aprofundando".

## Frase-resumo

> **Cada tipo de banco responde a um formato de pergunta. A busca sobe uma escada: LIKE, busca do banco, motor de busca como projeção.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Chave-valor | banco que só responde "qual é o valor desta chave?", muito rápido (ex.: Redis) |
| Wide-column (colunas largas) | linhas agrupadas por chave de partição e espalhadas entre máquinas, para escrita massiva (ex.: Cassandra); não é o mesmo que colunar |
| Chave de partição | a parte da chave que decide em que máquina a linha fica |
| Banco de grafo | guarda pontos e ligações; bom para perguntas sobre caminhos |
| Índice invertido | para cada palavra, a lista das linhas onde ela aparece |
| Busca de texto (*full-text search*) | busca por palavras, com radical e relevância, usando índice invertido |
| Radical (*stemming*) | reduzir palavras à mesma raiz ("correndo", "correr") |
| `tsvector` / `ts_rank` | no PostgreSQL, o texto já quebrado em palavras / a nota de relevância usada para ordenar |
| `pg_trgm` / `unaccent` | extensões do PostgreSQL: busca por pedaços de palavra e erros de digitação / ignorar acentos |
| Motor de busca | sistema dedicado a busca (ex.: Elasticsearch, OpenSearch), usado como cópia derivada |
| Projeção | cópia do dado, montada para um tipo de leitura; a fonte da verdade fica em outro lugar |
| CDC (*change data capture*) | captura de mudanças: ler o log do banco e enviar cada mudança para outro sistema |
| Idempotente | que pode receber a mesma mensagem duas vezes sem efeito duplicado |
| Configuração de idioma (`portuguese`) | as regras de radical e de palavras vazias de um idioma, que o texto e a pergunta precisam usar iguais |
| Peso de campo (`setweight`) | marca de importância por campo, para a palavra no nome valer mais que na descrição |
| `websearch_to_tsquery` | função do PostgreSQL que transforma o texto digitado pelo usuário numa pergunta de busca sem quebrar com aspas ou sinais |
| `@@` | operador do PostgreSQL "este texto combina com esta pergunta de busca?"; responde sim ou não, sem ordenar |
| `EXPLAIN ANALYZE` | roda a consulta de verdade e mostra o plano com os tempos medidos |
| Função imutável (`IMMUTABLE`) | função que, para a mesma entrada, devolve sempre a mesma saída; é a única aceita numa coluna gerada |
| Similaridade por trigramas | comparar textos pelos pedaços de três letras que eles têm em comum; acha "camizeta" quando o certo é "camiseta" |
| Slot de replicação | marcador no PostgreSQL que guarda o log até o leitor (réplica ou CDC) confirmar que leu |
| Consulta recursiva (`WITH RECURSIVE`) | consulta SQL que repete uma junção até não achar mais nada; percorre caminhos dentro do relacional |
