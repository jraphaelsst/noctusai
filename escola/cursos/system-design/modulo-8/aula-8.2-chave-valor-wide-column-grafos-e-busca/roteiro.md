# Aula 8.2 — Chave-valor, wide-column, grafos e busca

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · Modelos de dados e armazenamento |
| Duração-alvo | ~4,4 min de narração (≈ 773 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno reconhece o problema que cada tipo de banco resolve (chave-valor, wide-column, grafo) e sobe a escada da busca na ordem certa: LIKE → busca de texto do próprio banco (com `pg_trgm` e `unaccent`) → motor de busca como projeção, alimentado por CDC. |
| Pré-requisito | Aula 3.4 (índices) · Aula 8.1 (relacional × documento) |
| Fontes (internas, não narradas) | DDIA cap. 2 (modelos de grafo) e cap. 3 (índice invertido; famílias de colunas do Bigtable/Cassandra × armazenamento colunar analítico) · documentação do PostgreSQL (busca de texto: `tsvector`, `to_tsquery`, `ts_rank`, coluna gerada, índice GIN; extensões `pg_trgm` e `unaccent`) · documentação do Debezium (CDC lendo o WAL) · documentação do PostgreSQL (*replication slots*: o slot lógico retém WAL enquanto o consumidor atrasa; consumidor parado pode encher o disco da principal; `pg_trgm` com GIN indexa `LIKE '%x%'`; stemmer Snowball do português: "correndo"/"correr" → mesmo radical) · Renato Augusto, YouTube `UYOr-rpQs1I` (núcleo da busca; tabela LIKE × FTS em [32:31–34:30]) · Renato Augusto, YouTube `3XSijmIZxXU` [23:01–32:31] (LIKE em escala, índice invertido, motor de busca alimentado por CDC na venda de ingressos) · Renato Augusto, YouTube `8Z8JAtEEan0` [17:00–18:00] (limites do FTS levando ao motor de busca) · Renato Augusto, YouTube `jzMghF8n26E` [32:31–33:30] (projeção para o motor de busca) · Renato Augusto, YouTube `FfigYiI2fKc` [16:30] (chave-valor; o rótulo "colunar" corrigido) |
| Aplicação de referência | sessão de login (chave-valor) · "pessoas que você talvez conheça" (grafo) · busca de produto num marketplace como o Mercado Livre · venda de ingressos de um show grande (o degrau de escala), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
| Produção (vídeo) | não produzida |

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

### 3. A escada da busca (≈ 2 min)

**TELA:** padrão de escada (P19), com quatro degraus. Degrau 1: `LIKE '%tenis%'` com a tabela inteira sendo varrida, linha por linha. Degrau 2: a peça **Banco de dados** com um índice invertido ao lado: "tênis → linhas 1, 4" e "corrida → linhas 1, 7"; a linha 1 acende. Embaixo, os rótulos `tsvector` · `GIN` · `ts_rank` · `pg_trgm` · `unaccent`, e o par "José = Jose". Degrau 3: a peça **Busca**, com contorno tracejado de dado derivado, recebendo o dado do banco por uma linha que passa pelo log do banco, pela peça **Fila** (variante log/tópico) e por um worker. Degrau 4, apagado: "busca por significado (mais adiante no curso)".

**NARRAÇÃO:**
A busca de texto merece uma escada própria, porque quase todo app precisa dela.
**Primeiro degrau: o LIKE.** Procurar "tênis" com um curinga no começo obriga o banco a varrer a tabela inteira, linha por linha. É o curinga no início que impede o uso do índice comum. Pior: não há relevância, e "tênis" com acento não acha "tenis" sem acento.
**Segundo degrau: a busca de texto do próprio banco.** O banco quebra o texto em palavras, reduz cada uma ao radical, para que "correndo" e "correr" se encontrem, e monta um **índice invertido**: para cada palavra, a lista das linhas onde ela aparece. É o índice do fim do livro, aplicado ao seu catálogo.
No PostgreSQL, a receita é uma coluna gerada do tipo tsvector, um índice GIN sobre ela e a ordenação por relevância com a função ts rank. Atenção: o filtro sozinho só diz se a linha combina. A ordem por relevância você pede.
Para nomes, pedaços de palavra e erros de digitação, entra a extensão pg trgm, que, com um índice GIN, também faz o LIKE com curinga no começo usar índice. Para que José e Jose sejam a mesma pessoa, a extensão unaccent.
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

### 6. Da prática (≈ 45 s)

**TELA:** a escada inteira, com uma seta subindo do degrau 1 ao 3 e o rótulo "suba quando um número pedir". Ao lado, três cartões separados: "radical", "sinônimo", "significado".

**NARRAÇÃO:**
Quem trabalha com isso ensina nessa ordem: saia do LIKE para a busca do próprio banco, e só suba para o motor de busca quando os limites aparecerem. No caso dos ingressos, em escala gigante, o salto é direto, e com CDC, que lê o log sem disputar as transações do banco. Só vigie o leitor: se ele parar, o banco guarda o log esperando por ele, e o disco da principal pode encher.
Dois cuidados de precisão. Radical, sinônimo e significado são três ferramentas diferentes: o radical junta "correndo" e "correr"; sinônimo pede um dicionário configurado; e significado é busca semântica.
E o LIKE com curinga varre a tabela, não o banco inteiro. É ruim o suficiente.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: cada tipo de banco responde a um formato de pergunta. E a busca sobe uma escada: LIKE, busca do banco, motor como projeção.
Na próxima aula: como o banco grava no disco, e por que uns escrevem rápido e outros leem rápido.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Associe cada problema a um tipo de banco: (a) sessão de login; (b) "amigos dos meus amigos"; (c) bilhões de leituras de sensores, sempre lidas pelo sensor.
2. Por que `LIKE '%tenis%'` é lento, e o que ele não entrega mesmo quando é rápido?
3. Você adicionou um motor de busca ao app. Onde fica a fonte da verdade, e como o motor recebe as mudanças?

<details><summary>Respostas</summary>

1. (a) chave-valor; (b) grafo; (c) wide-column.
2. O curinga no começo impede o índice comum, então o banco varre a tabela inteira. E, mesmo rápido, ele não ordena por relevância, não entende radical nem ignora acento.
3. A fonte da verdade continua no banco. O motor é uma projeção, alimentada por CDC (captura de mudanças lendo o log do banco), com um consumidor idempotente.
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. No app do seu projeto (ou num app que você conhece), encontre uma pergunta de cada formato: por chave, por caminho, de escrita massiva e de busca de texto. Se algum formato não existir, diga isso: é uma boa notícia.
2. Para a busca de texto, diga em que degrau da escada você está hoje e qual número faria você subir para o próximo (buscas por segundo, tamanho do catálogo, erros de digitação reclamados).
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, a receita da busca de texto no seu banco: a coluna gerada, o índice e a consulta ordenada por relevância, mais `unaccent` para nomes. Antes de aceitar, rode a consulta com `EXPLAIN ANALYZE` e confira se o índice foi usado e se o resultado vem ordenado por relevância.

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
