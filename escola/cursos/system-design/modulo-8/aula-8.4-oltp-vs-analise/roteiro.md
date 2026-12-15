# Aula 8.4 — OLTP vs análise

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · Modelos de dados e armazenamento |
| Duração-alvo | ~4,8 min de narração (≈ 835 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno separa o banco que opera (OLTP: muitas consultas pequenas) do banco que responde relatórios (análise: poucas consultas que varrem muito), sobe a escada de separação (réplica de leitura → tabela de resumo → armazém colunar alimentado em lote ou por CDC, sabendo que a réplica não isola consultas longas) e sabe que relatório lê cópia e decisão lê a fonte. |
| Pré-requisito | Aula 8.2 (wide-column ≠ colunar) · Aula 8.3 (log e CDC) |
| Fontes (internas, não narradas) | DDIA cap. 3 (OLTP × OLAP; data warehouse; ETL; esquema estrela; armazenamento orientado a colunas e compressão) · documentação do PostgreSQL (réplica de leitura / hot standby) · E1, vídeo `E1:V04` [12:01–13:30] (o painel de BI que trava o banco do e-commerce; réplica de leitura não é CQRS) · documentação do PostgreSQL (hot standby: cancelamento por conflito com a recuperação; `hot_standby_feedback` e inchaço no primário; visões materializadas) · caixa de ferramentas (privada) item 33 (analytics fora do OLTP) |
| Aplicação de referência | iFood: o pedido (operação) × o relatório do restaurante e o painel da diretoria (análise), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (14 perguntas, com gabarito) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (a tabela de resumo em SQL; achar a consulta que pesa com `pg_stat_activity`, `pg_stat_statements` e o `rows=` do EXPLAIN; réplica na prática: atraso, cancelamento e `hot_standby_feedback`; a conta do colunar); corrigido o exercício passo 3, que dizia o contrário da regra ("leria a fonte da verdade para decidir? Se sim, o desenho está errado"); ponteiros no teste; narração sem mudança |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: o painel que parou os pedidos (≈ 30 s)

**TELA:** sexta, 20h. A peça **Banco de dados** do app de delivery recebe pedidos em fila contínua. Uma janela de painel se abre no canto: "faturamento por cidade e categoria · últimos 90 dias · por semana · comparado ao ano anterior". Um cronômetro começa a contar sobre o banco: 5 s, 30 s, 2 min (valores de exemplo). A fila de pedidos para; os pontos de dado se amontoam.

**NARRAÇÃO:**
Sexta-feira, oito da noite, pico do delivery. Alguém da diretoria abre um painel: faturamento por cidade e por categoria, nos últimos noventa dias, semana a semana, comparado ao ano anterior.
A consulta é enorme. Ela ocupa o banco por minutos. E, enquanto isso, os pedidos que chegam ficam esperando.
Ninguém fez nada errado de propósito. O problema é que **duas cargas muito diferentes estão no mesmo banco**.

### 2. O conceito: duas cargas (≈ 1 min)

**TELA:** dois cartões de altura diferente (P10). Cartão "operação (OLTP)": muitas setas finas, cada uma buscando uma linha pela chave: "pedido 81234", "cliente 552"; rótulos "milhares por segundo", "poucas linhas", "milissegundos". Cartão "análise": uma seta grossa varrendo milhões de linhas, mas acendendo só duas colunas ("cidade", "valor"); rótulos "poucas consultas", "milhões de linhas", "segundos ou minutos".

**NARRAÇÃO:**
A carga de **operação** tem um nome técnico: **OLTP**, processamento de transações online. São milhares de consultas pequenas por segundo: crie este pedido, mostre este cliente, atualize este status. Cada uma toca poucas linhas, pela chave, e precisa responder em milissegundos.
A carga de **análise** é o oposto. São poucas consultas, mas cada uma varre milhões de linhas para somar, agrupar e comparar. E, de cada linha, ela quase sempre usa poucas colunas: a cidade, a data, o valor.
No delivery, as duas aparecem lado a lado. O cliente que faz o pedido e acompanha a entrega gera operação. O restaurante que abre o relatório "quanto vendi de cada prato, semana a semana" gera análise. E a diretoria, com o painel da abertura, também.
Um banco feito para a primeira carga sofre com a segunda. E, quando as duas dividem a mesma máquina, quem perde é o cliente esperando o pedido.

### 3. A escada da separação (≈ 2 min)

**TELA:** padrão de escada (P19). Degrau 1: ao lado da peça **Banco de dados**, uma **réplica** (contorno tracejado) recebe as consultas do painel; o primário fica livre. Degrau 2: os dados saem do banco pela peça **Processamento em lote** ("toda noite") ou por uma linha de CDC, e chegam a uma peça **Banco de dados** com o rótulo "armazém analítico". Dentro dele, a mesma tabela aparece guardada em colunas: a coluna "cidade" inteira junta, a coluna "valor" inteira junta, e só essas duas acendem na consulta. Um rótulo: "colunar: lê só as colunas que usa; comprime muito". Entre os dois degraus, um degrau do meio: um **worker** com um relógio "a cada hora" lê os pedidos novos e soma numa tabela pequena "vendas por dia × cidade × categoria"; duas etiquetas comparam: "painel lia: 30 milhões de pedidos" e "painel lê: 90 dias × 50 cidades × 20 categorias = 90.000 linhas" (valores de exemplo).

**NARRAÇÃO:**
A solução é separar, e existe uma escada para isso.
**Primeiro degrau: uma réplica de leitura** só para relatórios. O banco principal copia tudo para outra máquina, e o painel consulta a cópia. É barato e resolve muita coisa. Mas a réplica guarda o dado do mesmo jeito que o banco de operação, linha por linha. A consulta grande continua lenta, só que agora não atrapalha os pedidos.
**Segundo degrau: uma tabela de resumo.** Em vez de somar trinta milhões de pedidos cada vez que alguém abre o painel, um processo soma uma vez por hora e guarda o resultado: vendas por dia, por cidade e por categoria. Noventa dias, cinquenta cidades e vinte categorias são noventa mil linhas. O painel lê o resumo, e a conta grande roda uma vez, não a cada clique. Esse resumo é o que se chama de **agregado pré-calculado**.
**Terceiro degrau: um armazém analítico**, o *data warehouse*. Os dados saem do banco de operação, de hora em hora ou toda noite, num processo chamado **ETL**: extrair, transformar e carregar. Ou chegam quase em tempo real, por CDC, lendo o log do banco.
E o armazém guarda tudo de outro jeito: **por coluna**. Todos os valores da coluna "cidade" ficam juntos, todos os valores de "valor" ficam juntos. A consulta lê só as colunas que usa, e valores parecidos lado a lado se comprimem muito bem. É isso que faz uma soma sobre um bilhão de linhas responder em segundos.
Lembra do cuidado da aula oito ponto dois? Esse aqui é o **colunar** de verdade: BigQuery, Redshift, ClickHouse, Snowflake. O Cassandra, que é wide-column, não é colunar.

### 4. O que você abre mão (≈ 40 s)

**TELA:** o painel da diretoria ganha um relógio pequeno: "dados até ontem, 23h59" (valor de exemplo). Ao lado, uma regra em destaque: "relatório lê a cópia · decisão lê a fonte".

**NARRAÇÃO:**
A troca é o atraso. O relatório passa a mostrar o dado de ontem, ou de alguns minutos atrás. Para a diretoria, quase sempre serve.
Para uma decisão do sistema, não serve. Liberar um pagamento, conferir um estoque, aceitar um pedido: isso lê a fonte da verdade, no banco de operação. **Relatório lê a cópia; decisão lê a fonte.**
E cada degrau é mais uma peça para operar: a réplica, o ETL, o armazém.

### 5. Da prática (≈ 1 min)

**TELA:** o painel da diretoria da abertura, agora ligado à réplica. O banco principal volta a receber pedidos sem fila. Um cartão pequeno: "réplica ≠ CQRS". Depois, uma seta fina volta da réplica para o primário com o rótulo "consulta longa segura a limpeza", e uma pilha cinza de versões velhas cresce no primário.

**NARRAÇÃO:**
Quem trabalha com isso já viu esse filme: o pessoal de negócio pede um painel, a consulta monstruosa roda no banco da aplicação, e a aplicação inteira trava.
O primeiro passo costuma ser o mais barato: uma réplica só para leitura e relatórios. O armazém entra quando o volume e a quantidade de relatórios pedirem.
Mas a réplica não isola tanto quanto parece. No PostgreSQL, uma consulta de meia hora na réplica pode ser cancelada no meio, porque a réplica precisa aplicar as mudanças que chegam. E, se você liga a opção que evita o cancelamento, a réplica passa a segurar a limpeza das versões velhas lá no primário, que incha. Consulta longa e frequente é sinal de resumo ou de armazém, não de réplica maior.
E um detalhe de nome: separar leitura em réplica **não** é o padrão chamado CQRS. O CQRS separa os modelos de leitura e de escrita, e tem uma aula própria mais adiante no curso.

### 6. Com a IA (≈ 30 s)

**TELA:** uma conversa genérica com uma IA. O pedido: "faça o painel de faturamento por cidade dos últimos 90 dias". A resposta mostra uma consulta com várias junções apontada para o banco principal; o destino troca para "tabela de resumo". Uma segunda resposta, "conferir estoque na réplica", ganha um ✗ na cor de alerta e a regra "decisão lê a fonte".

**NARRAÇÃO:**
A IA escreve a consulta de relatório com facilidade, e quase sempre contra o banco principal, porque é a conexão que ela encontra no código. Confira onde a consulta roda e quantas linhas varre: se varre milhões a cada abertura do painel, peça a tabela de resumo. E confira o erro oposto: a IA às vezes manda uma leitura de decisão, como o estoque ou o saldo, para a réplica, para aliviar o principal. Decisão lê a fonte.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: operação faz muitas consultas pequenas; análise faz poucas consultas que varrem muito. Separe as duas, e lembre: relatório lê a cópia, decisão lê a fonte.
Na próxima aula: como escolher um banco.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O painel da diretoria soma 30 milhões de pedidos a cada abertura e é aberto 200 vezes por dia. O time propõe uma réplica maior. Qual degrau mais barato resolve de verdade, quantas linhas o painel passaria a ler (90 dias, 50 cidades, 20 categorias) e que atraso o dado passa a ter? *(→ §3, §5, A1)*
2. Por que um banco colunar responde a "soma de todos os valores por cidade" mais rápido do que um banco que guarda por linha? *(→ §3, A4)*
3. O sistema precisa decidir se ainda há estoque antes de aceitar uma compra. Ele pode ler essa informação do armazém analítico? Por quê? *(→ §4)*

<details><summary>Respostas</summary>

1. A tabela de resumo: um processo soma os pedidos uma vez por hora em "vendas por dia × cidade × categoria", e o painel lê 90 × 50 × 20 = 90.000 linhas em vez de 30 milhões, 200 vezes por dia. O dado passa a ter até uma hora de atraso, o que serve para um painel de diretoria. Uma réplica maior só deixaria a mesma soma enorme rodando 200 vezes por dia, em outra máquina, e consulta longa na réplica ainda pode ser cancelada ou inchar o primário (§3, §5; o SQL do resumo está em A1).
2. Porque ele lê só as colunas usadas (cidade e valor), em vez de linhas inteiras, e valores parecidos guardados juntos se comprimem muito, então há bem menos dado para ler (§3; a conta está em A4).
3. Não. O armazém é uma cópia atrasada. Decisão lê a fonte da verdade, no banco de operação (§4).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. No seu projeto (ou num app que você conhece), liste três consultas de operação e duas de análise.
2. Para cada consulta de análise, diga onde ela deveria rodar hoje: no banco principal, numa réplica ou num armazém. Justifique com um número de exemplo (linhas varridas, frequência).
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para escrever uma consulta de relatório para o seu projeto e para explicar o plano dela com `EXPLAIN`. Antes de aceitar, responda: quantas linhas ela varre (o número `rows=` do plano; veja o item A2 do "Para aprofundar") e onde ela vai rodar? E, se o resultado for usado para alguma decisão do sistema, ele está lendo a fonte da verdade, e não uma cópia? Se uma decisão lê a cópia, o desenho está errado.

## Frase-resumo

> **Operação faz muitas consultas pequenas; análise faz poucas consultas que varrem muito. Separe as duas: relatório lê a cópia, decisão lê a fonte.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| OLTP | processamento de transações online (*online transaction processing*): muitas consultas pequenas, pela chave, em milissegundos |
| Análise (OLAP) | poucas consultas que varrem e agregam muitas linhas para relatórios |
| Réplica de leitura | cópia do banco principal numa outra máquina, usada só para leituras |
| Armazém analítico (*data warehouse*) | banco separado, organizado para relatórios e análises |
| ETL | extrair, transformar e carregar: o processo que leva dados da operação para o armazém |
| Banco colunar | guarda cada coluna junta, para ler só as colunas usadas e comprimir bem (ex.: BigQuery, ClickHouse) |
| Fonte da verdade | o lugar onde mora o dado original, que as decisões consultam |
| Agregado pré-calculado (tabela de resumo, *rollup*) | o resultado de uma soma grande, calculado de tempos em tempos e guardado numa tabela pequena para o painel ler |
| Visão materializada | no PostgreSQL, uma consulta cujo resultado fica guardado como tabela e é recalculado quando você manda (`REFRESH`) |
| `pg_stat_activity` | visão do PostgreSQL com as consultas rodando agora, e há quanto tempo |
| `pg_stat_statements` | extensão do PostgreSQL que soma, por consulta, quantas vezes rodou e quanto tempo gastou no total |
| Atraso da réplica (*replication lag*) | quanto tempo a réplica está atrás do primário |
| Compressão | guardar o dado em menos bytes, aproveitando repetições; no colunar, valores parecidos lado a lado comprimem muito |

## Para aprofundar (leitura, fora do vídeo)

**A1 · A tabela de resumo em SQL.** O jeito mais curto no PostgreSQL é uma **visão materializada**: uma consulta cujo resultado fica guardado.

```sql
CREATE MATERIALIZED VIEW vendas_dia_cidade_categoria AS
SELECT date_trunc('day', criado_em) AS dia, cidade, categoria,
       count(*) AS pedidos, sum(valor) AS faturamento
FROM pedidos
GROUP BY 1, 2, 3;

CREATE UNIQUE INDEX ON vendas_dia_cidade_categoria (dia, cidade, categoria);

-- a cada hora (por um agendador): recalcula sem bloquear quem está lendo
REFRESH MATERIALIZED VIEW CONCURRENTLY vendas_dia_cidade_categoria;
```

O `CONCURRENTLY` deixa o painel continuar lendo durante o recálculo, e exige o índice único. O custo: cada `REFRESH` refaz a soma inteira sobre todos os pedidos. Quando isso ficar pesado, troca-se por uma tabela comum que um worker atualiza só com os pedidos novos desde a última vez (somando com `INSERT … ON CONFLICT … DO UPDATE`). A ideia é a mesma do §3: a conta grande roda uma vez, não a cada clique.

**A2 · Achar a consulta que pesa.** Três lugares, do agora para o histórico:
- **O que está rodando agora:** `SELECT pid, now() - query_start AS duracao, state, query FROM pg_stat_activity WHERE state <> 'idle' ORDER BY duracao DESC;` A consulta do painel da abertura apareceria no topo, com minutos de duração.
- **O que pesou no total:** a extensão `pg_stat_statements` (precisa ser ligada) soma, por consulta, `calls` (quantas vezes rodou), `total_exec_time` (tempo total) e `rows` (linhas devolvidas). Ordene por `total_exec_time`: uma consulta de 3 s chamada 200 vezes por dia pesa mais que uma de 30 s chamada uma vez.
- **Quantas linhas uma consulta varre:** no `EXPLAIN` (aula 8.1, A1), cada etapa mostra `rows=`, a estimativa de linhas. No `EXPLAIN ANALYZE` (aula 8.2, A1), aparece também `actual … rows=`, o número medido. Um `Seq Scan on pedidos … rows=30000000` no plano de um painel é o sinal do §3: hora da tabela de resumo.

**A3 · A réplica na prática: atraso e cancelamento.** Na réplica do PostgreSQL, `SELECT now() - pg_last_xact_replay_timestamp();` mostra o atraso: há quanto tempo foi aplicada a última mudança vinda do primário (se o primário estiver parado, sem mudanças, esse número cresce mesmo sem atraso real). O cancelamento do §5 aparece como o erro `canceling statement due to conflict with recovery`: a réplica precisava aplicar uma mudança que apagava versões que a sua consulta ainda lia, esperou até o limite (`max_standby_streaming_delay`, 30 segundos por padrão) e cancelou a consulta. A opção `hot_standby_feedback = on` evita o cancelamento contando ao primário quais versões a réplica ainda usa; o primário então não limpa essas versões, e incha (o VACUUM da aula 8.3). Por isso a regra do §5: consulta longa e frequente pede resumo ou armazém.

**A4 · A conta do colunar.** Uma tabela de pedidos com 100 milhões de linhas e 25 colunas, ~200 bytes por linha. A consulta "faturamento por cidade" usa 2 colunas.
- Guardando por linha: o banco lê as linhas inteiras, ~100 milhões × 200 B = **~20 GB**.
- Guardando por coluna: lê só "cidade" e "valor". Se as duas somam ~16 bytes por linha: 100 milhões × 16 B = **~1,6 GB**, antes da compressão.
- Compressão: a coluna "cidade" tem poucas cidades diferentes repetidas milhões de vezes; guardada junta, ela comprime muitas vezes (a taxa real depende do dado). O volume lido cai mais ainda.

O ganho vem de duas coisas que se multiplicam: ler menos colunas e comprimir melhor. Por isso o mesmo relatório que leva minutos no banco de operação leva segundos no armazém. O inverso também vale: buscar um pedido inteiro pela chave é ruim no colunar, porque as 25 colunas moram em 25 lugares diferentes.
