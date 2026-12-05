# Módulo 8 — Modelos de dados e armazenamento

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 2 · Sistemas que aguentam |
| Objetivo do módulo | Ao final, o aluno escolhe onde e como guardar cada dado: documento ou relacional (com o JSONB no meio), o tipo de banco para cada formato de pergunta, a escada da busca, a família de armazenamento no disco, a separação entre operação e análise e, por fim, o banco pela consistência, pelo acesso e pelos números com pico. |
| Pré-requisito | Módulo 3 (dados: o básico, sobretudo 3.2 e 3.4) · Aula 5.5 (estimativas de guardanapo) |
| Aulas | 5 |
| Duração total de narração | ≈ 18,7 min de roteiro (soma das fichas: 649 + 736 + 635 + 611 + 635 = 3.266 palavras a ~175 palavras/min), mais as pausas de interação |
| Aplicações de referência | perfil do LinkedIn e catálogo com atributos variados (8.1) · sessão, "pessoas que você talvez conheça", busca de produto e venda de ingressos (8.2) · métricas de sensores, simulado (8.3) · iFood e o painel da diretoria (8.4) · armazenamento de arquivos, YouTube e encurtador de URL (8.5) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | DDIA cap. 2 e 3 · documentação do PostgreSQL (JSONB, busca de texto, `pg_trgm`, `unaccent`, B-tree, WAL, réplicas) · wiki do RocksDB · O'Neil et al. (1996) · Abadi (2012, PACELC) · documentação do Cassandra e do MongoDB (níveis de consistência) · vídeos do Renato Augusto (lista abaixo) |
| Fio condutor | a pergunta "que formato tem esta leitura, e quantas vezes por segundo?"; a escada da busca (8.2) volta na 8.5 e no módulo 13 |
| Fios que atravessam módulos | escada da busca (LIKE → FTS do banco → motor como projeção por CDC) · "todo padrão assíncrono termina com quem consome idempotente" (CDC da 8.2) · "decida por números" (8.5) · "relatório lê a cópia, decisão lê a fonte" (8.4) |
| Projeto-espinha | capacidade nova no exercício da 8.5: a decisão de dados registrada com números, e a busca no degrau certo |
| Próximo módulo | 9 · Evolução: mudar sem quebrar |
| Status | roteiros v0 das 5 aulas prontos (2026-12-04); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [8.1](aula-8.1-relacional-vs-documento/roteiro.md) | Relacional vs documento | árvore lida inteira × dado que se liga; esquema na escrita × na leitura; JSONB como meio-termo | ~3,7 min | v0 | não produzida |
| [8.2](aula-8.2-chave-valor-wide-column-grafos-e-busca/roteiro.md) | Chave-valor, wide-column, grafos e busca | o problema de cada tipo; a escada da busca até o motor como projeção por CDC | ~4,2 min | v0 | não produzida |
| [8.3](aula-8.3-como-os-dados-vao-para-o-disco/roteiro.md) | Como os dados vão para o disco | log, árvore B com WAL, árvore LSM com compactação; confirmar medindo | ~3,6 min | v0 | não produzida |
| [8.4](aula-8.4-oltp-vs-analise/roteiro.md) | OLTP vs análise | duas cargas; réplica → armazém colunar; relatório lê a cópia, decisão lê a fonte | ~3,5 min | v0 | não produzida |
| [8.5](aula-8.5-como-escolher-um-banco/roteiro.md) | Como escolher um banco | árvore de quatro perguntas + PACELC da configuração; decidir por números | ~3,6 min | v0 | não produzida |

## Termos que o módulo introduz

banco de documento · um-para-muitos · muitos-para-um · junção (*join*) · localidade ·
esquema na escrita × na leitura · JSONB · índice GIN · chave-valor · wide-column ·
chave de partição · banco de grafo · índice invertido · busca de texto (*full-text search*) ·
radical (*stemming*) · `tsvector` / `ts_rank` · `pg_trgm` / `unaccent` · motor de busca ·
projeção · CDC · idempotente · log · escrita sequencial · WAL · árvore LSM · compactação ·
filtro de Bloom · amplificação de escrita · OLTP · análise (OLAP) · réplica de leitura ·
armazém analítico (*data warehouse*) · ETL · banco colunar · fonte da verdade ·
padrão de acesso · consistência por operação · fator de pico · partição de rede · PACELC ·
consistência ajustável · quórum · metadado · registro de decisão. A definição de cada um
está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: a 8.2 foi renomeada para "Chave-valor, wide-column, grafos e busca" (G6 do mapa v2): "colunas" confundia wide-column com colunar analítico. A aula diz a diferença e a 8.4 mostra o colunar de verdade.
- 2026-12-04: a busca é ensinada como escada (decisão #19 do mapa): LIKE → busca de texto do banco (coluna `tsvector` gerada + GIN + `ts_rank` + `pg_trgm` + `unaccent`) → motor de busca como projeção alimentada por CDC, com consumidor idempotente. A busca semântica fica só nomeada, como degrau apagado. O caso dos ingressos é o degrau de escala.
- 2026-12-04: flags de precisão ensinados: frequência de acesso não é motivo para documento, JSONB é o meio-termo (8.1); Cassandra é wide-column, não colunar; o LIKE varre a tabela, não o banco; o filtro `@@` não ordena, a relevância se pede com `ts_rank`; radical, sinônimo e significado são ferramentas diferentes (8.2); rótulo de CAP/PACELC descreve a configuração, não o produto; "Postgres não serve para distribuído" é opinião, com contraexemplos públicos (8.5).
- 2026-12-04: a 8.3 é lacuna do Renato: o núcleo vem do DDIA cap. 3 e das documentações; o único gancho dele é o WAL lido pelo CDC. O "Da prática" da 8.3 marca a outra frase como experiência nossa.
- 2026-12-04: a 8.5 usa a contradição do especialista como lição (decisão #33 e regra 8 do mapa): ele faz a conta e escolhe Postgres no armazenamento de arquivos, mas escolhe Cassandra por padrão no vídeo e no encurtador. Os números foram refeitos com fator de pico (regra 6): vídeo ≈ 5.800 leituras/s de média, ≈ 17.000 no pico, que cabem em relacional com cache e réplicas; no encurtador, o que justifica particionar é o volume guardado (≈ 365 bilhões de linhas, ≈ 36,5 TB em 10 anos), não a vazão.
- 2026-12-04: a escolha de banco fica depois do padrão de acesso (decisão #6 e #28): árvore de quatro perguntas, com PACELC como eixo da configuração e a pergunta "dá para ajustar a consistência por operação?".
- 2026-12-04: o exercício da 8.5 carrega a capacidade do projeto-espinha deste módulo (G14).

## Peças novas propostas

Nenhuma. O módulo usa só peças registradas e variantes já previstas na linha de design v1.4:
**Banco de dados** (com rótulo quando o tipo importa: "grafo", "armazém analítico",
"Postgres"; o chave-valor aparece como a peça **Cache**, rotulada "chave-valor"), as variantes **réplica** (Banco tracejado) e **partição** (Banco com
P0, P1…), **Cache**, **Busca** (tracejada quando é projeção), **Fila** na variante
**log/tópico**, **worker** (Servidor com engrenagem), **Processamento em lote** e
**Armazenamento de arquivos**.

Elementos de cena que **não** são peças: o caderno e o fichário da 8.3 (tinta e linha), a
escada (P19), os guardanapos de conta da 8.5, a árvore de decisão e as balanças.

## Aplicações de referência

| Aula | Aplicação | Tipo | Como a aula usa |
|---|---|---|---|
| 8.1 | perfil do LinkedIn · catálogo com atributos variados | real | o currículo como árvore (documento) e a empresa como muitos-para-um; notebook × camiseta resolvidos com JSONB |
| 8.2 | sessão de login · "pessoas que você talvez conheça" · busca de produto num marketplace · venda de ingressos | real | um formato de pergunta por tipo de banco; a escada da busca; os ingressos como o degrau de escala |
| 8.3 | métricas de sensores de uma fábrica | sim | cinquenta mil escritas por segundo como motivo para entender árvore B × LSM |
| 8.4 | iFood: pedido × relatório do restaurante × painel da diretoria | real | a consulta de análise que trava a operação; réplica e armazém colunar |
| 8.5 | armazenamento de arquivos (estilo Google Drive) · YouTube · encurtador de URL | real | três casos de entrevista decididos por números |

Nenhuma marca, logo ou tela real é desenhada: os apps aparecem só na narração, e a TELA usa formas genéricas.

## Fontes do Renato

Vídeos usados no módulo (crédito só nas fichas, nunca narrado nem citado):
`UYOr-rpQs1I` (8.2, 8.5) · `3XSijmIZxXU` (8.2, 8.3) · `8Z8JAtEEan0` (8.2, 8.4) · `jzMghF8n26E` (8.1, 8.2) · `FfigYiI2fKc` (8.1, 8.2) · `bhw4-Kq_RPs` (8.5) · `qMPfjCH3qQU` (8.5) · `JBivKeZVex0` (8.5) · `m_anIoKW7Jg` (8.5).
