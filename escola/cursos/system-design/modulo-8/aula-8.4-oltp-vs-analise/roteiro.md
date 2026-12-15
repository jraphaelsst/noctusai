# Aula 8.4 — OLTP vs análise

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · Modelos de dados e armazenamento |
| Duração-alvo | ~9,3 min de narração (≈ 1635 palavras a ~175 palavras/min), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno separa o banco que opera (OLTP: muitas consultas pequenas) do banco que responde relatórios (análise: poucas consultas que varrem muito), sobe a escada de separação (réplica de leitura → tabela de resumo → armazém colunar alimentado em lote ou por CDC, sabendo que a réplica não isola consultas longas) e sabe que relatório lê cópia e decisão lê a fonte. |
| Pré-requisito | Aula 8.2 (wide-column ≠ colunar) · Aula 8.3 (log e CDC) |
| Fontes (internas, não narradas) | DDIA cap. 3 (OLTP × OLAP; data warehouse; ETL; esquema estrela; armazenamento orientado a colunas e compressão) · documentação do PostgreSQL (réplica de leitura / hot standby) · E1, vídeo `E1:V04` [12:01–13:30] (o painel de BI que trava o banco do e-commerce; réplica de leitura não é CQRS) · documentação do PostgreSQL (hot standby: cancelamento por conflito com a recuperação; `hot_standby_feedback` e inchaço no primário; visões materializadas) · caixa de ferramentas (privada) item 33 (analytics fora do OLTP) · **Checagem de fatos 2026-12-15:** `max_standby_streaming_delay` "The default is 30 seconds"; `hot_standby_feedback` padrão `off`: https://www.postgresql.org/docs/current/runtime-config-replication.html (lido 2026-12-15) |
| Aplicação de referência | iFood: o pedido (operação) × o relatório do restaurante e o painel da diretoria (análise), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (15 perguntas, com gabarito) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (a tabela de resumo em SQL; achar a consulta que pesa com `pg_stat_activity`, `pg_stat_statements` e o `rows=` do EXPLAIN; réplica na prática: atraso, cancelamento e `hot_standby_feedback`; a conta do colunar); corrigido o exercício passo 3, que dizia o contrário da regra ("leria a fonte da verdade para decidir? Se sim, o desenho está errado"); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 6. Aprofundando (≈ 3 min 45 s)

**TELA:** o título "Aprofundando", com quatro etiquetas: "A1 a tabela de resumo em SQL", "A2 achar a consulta que pesa", "A3 a réplica na prática", "A4 a conta do colunar".

**NARRAÇÃO:**
Até aqui, o básico. Agora, a escada em SQL de verdade: o resumo montado, como achar a consulta que pesa, o que a réplica mostra e por que o colunar é tão mais rápido.

#### A1 — A tabela de resumo em SQL

**TELA:** o código:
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
Os três blocos acendem em ordem, com as etiquetas "a consulta cujo resultado fica guardado", "o índice único (exigido pelo CONCURRENTLY)", "o recálculo, a cada hora". Um painel continua lendo durante o recálculo. Depois, um aviso "cada REFRESH refaz a soma de TODOS os pedidos" e a troca: "tabela comum + worker que soma só os pedidos novos (`INSERT … ON CONFLICT … DO UPDATE`)". Rodapé: "a conta grande roda uma vez, não a cada clique".

**NARRAÇÃO:**
O jeito mais curto de fazer a tabela de resumo no PostgreSQL é uma **visão materializada**: uma consulta cujo resultado fica guardado.
No código da tela, o primeiro bloco cria a visão: por dia, cidade e categoria, quantos pedidos e quanto faturamento.
O segundo cria um índice único sobre dia, cidade e categoria.
O terceiro é o recálculo, que um agendador roda a cada hora. A palavra "concurrently" deixa o painel continuar lendo durante o recálculo. E é ela que exige o índice único do segundo bloco.
O custo: cada recálculo refaz a soma inteira, sobre todos os pedidos. Quando isso ficar pesado, troca-se por uma tabela comum, que um worker atualiza só com os pedidos novos desde a última vez, somando ao que já estava lá.
A ideia é a mesma da escada: a conta grande roda uma vez, não a cada clique.

#### A2 — Achar a consulta que pesa

**TELA:** três lupas, do agora para o histórico. Lupa 1, "rodando agora":
`SELECT pid, now() - query_start AS duracao, state, query FROM pg_stat_activity WHERE state <> 'idle' ORDER BY duracao DESC;`
com a consulta do painel da abertura no topo, "duração: minutos". Lupa 2, "o que pesou no total": a extensão `pg_stat_statements` (precisa ser ligada), com as colunas `calls`, `total_exec_time`, `rows`; a comparação "3 s × 200 por dia" contra "30 s × 1", e a primeira pesando mais. Lupa 3, "quantas linhas varre": um plano de `EXPLAIN` com `rows=` (estimativa, aula 8.1 A1) e um de `EXPLAIN ANALYZE` com `actual … rows=` (medido, aula 8.2 A1); a linha `Seq Scan on pedidos … rows=30000000` acende com o rótulo "hora da tabela de resumo".

**NARRAÇÃO:**
Como achar a consulta que pesa? Há três lugares, do agora para o histórico.
Primeiro, **o que está rodando agora**. A primeira consulta da tela lê uma visão chamada pg stat activity, tira as conexões paradas e ordena pela duração. A consulta do painel da abertura apareceria no topo, com minutos de duração.
Segundo, **o que pesou no total**. A extensão pg stat statements, que precisa ser ligada, soma, por consulta, quantas vezes ela rodou, o tempo total e as linhas devolvidas. Ordene pelo tempo total. Uma consulta de três segundos chamada duzentas vezes por dia pesa mais que uma de trinta segundos chamada uma vez.
Terceiro, **quantas linhas uma consulta varre**. No EXPLAIN, da aula oito ponto um, cada etapa mostra uma estimativa de linhas. No EXPLAIN ANALYZE, da aula oito ponto dois, aparece também o número medido.
Uma leitura da tabela inteira de pedidos, com trinta milhões de linhas, no plano de um painel, é o sinal: hora da tabela de resumo.

#### A3 — A réplica na prática: atraso e cancelamento

**TELA:** uma réplica com um relógio: `SELECT now() - pg_last_xact_replay_timestamp();` → "atraso: há quanto tempo foi aplicada a última mudança". Nota ao lado: "primário parado, sem mudanças → o número cresce sem atraso real". Depois, uma consulta longa lendo versões antigas; uma mudança do primário chega querendo apagá-las; um relógio "espera até `max_standby_streaming_delay` (30 s por padrão)" e o erro `canceling statement due to conflict with recovery`. Por fim, uma chave `hot_standby_feedback = on`: a réplica avisa o primário, o cancelamento some, mas o primário incha ("VACUUM, aula 8.3"). Rodapé: "consulta longa e frequente → resumo ou armazém (§5)".

**NARRAÇÃO:**
Na réplica do PostgreSQL, a consulta da tela mostra o atraso: há quanto tempo foi aplicada a última mudança vinda do primário. Um cuidado de leitura: se o primário estiver parado, sem mudanças, esse número cresce mesmo sem atraso real.
O cancelamento de que se falou no "Da prática" aparece como o erro da tela: "cancelando a consulta por conflito com a recuperação". O que aconteceu? A réplica precisava aplicar uma mudança que apagava versões que a sua consulta ainda lia. Ela esperou até o limite, de trinta segundos por padrão, e cancelou a consulta.
Existe uma opção que evita o cancelamento: a réplica conta ao primário quais versões ainda usa. Aí o primário não limpa essas versões, e incha. É o VACUUM da aula oito ponto três.
Por isso a regra: consulta longa e frequente pede resumo ou armazém, não réplica.

#### A4 — A conta do colunar

**TELA:** uma tabela de pedidos "100 milhões de linhas · 25 colunas · ~200 bytes por linha", e a pergunta "faturamento por cidade" com 2 colunas acesas. Três contas em sequência: "por linha: 100 mi × 200 B ≈ 20 GB lidos"; "por coluna: só cidade e valor, ~16 B por linha → 100 mi × 16 B ≈ 1,6 GB, antes da compressão"; "compressão: poucas cidades repetidas milhões de vezes, guardadas juntas → comprime muitas vezes (a taxa depende do dado)", com a barra encolhendo de novo. Um multiplicador: "menos colunas × compressão". Por fim, o inverso: "buscar um pedido inteiro pela chave", com 25 setas indo a 25 lugares diferentes, na cor de alerta.

**NARRAÇÃO:**
Por fim, a conta do colunar. Imagine uma tabela de pedidos com cem milhões de linhas e vinte e cinco colunas, uns duzentos bytes por linha. A consulta "faturamento por cidade" usa duas colunas.
Guardando por linha, o banco lê as linhas inteiras: cem milhões vezes duzentos bytes, uns vinte gigabytes.
Guardando por coluna, ele lê só cidade e valor. Se as duas somam uns dezesseis bytes por linha, são um vírgula seis gigabyte, antes da compressão.
E tem a compressão. A coluna cidade tem poucas cidades diferentes, repetidas milhões de vezes. Guardada junta, ela comprime muitas vezes; a taxa real depende do dado. O volume lido cai mais ainda.
O ganho vem de duas coisas que se multiplicam: ler menos colunas e comprimir melhor. Por isso o mesmo relatório que leva minutos no banco de operação leva segundos no armazém.
E o inverso também vale. Buscar um pedido inteiro pela chave é ruim no colunar, porque as vinte e cinco colunas moram em vinte e cinco lugares diferentes.

### 7. Com a IA (≈ 1 min 15 s)

#### IA1 — o básico com a IA

**TELA:** o terminal de um assistente de IA (o exemplo é o Claude Code; qualquer assistente serve). O pedido: "Faça o painel de faturamento por cidade dos últimos 90 dias." A resposta mostra uma consulta com várias junções, apontada para a conexão `DATABASE_URL` do app, o banco principal; o destino troca, na mão do aluno, para "réplica ou tabela de resumo". Depois, o pedido "aproveite e alivie o principal", e uma segunda resposta: "mover para a réplica: o relatório de vendas e a conferência de estoque no checkout". A primeira ganha ✓; "conferência de estoque" ganha ✗ na cor de alerta e a regra "relatório lê a cópia · decisão lê a fonte". Carimbo no canto: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. O exemplo é o Claude Code, mas vale para qualquer assistente.
O básico: peça o painel de faturamento. A IA escreve a consulta de relatório com facilidade, e quase sempre contra o banco principal, porque é a conexão que ela encontra no código. Confira onde a consulta roda.
E confira o erro oposto. Peça para aliviar o principal, e ela às vezes manda para a réplica também uma leitura de decisão, como o estoque no checkout ou o saldo. O relatório pode ir. O estoque, não. Relatório lê a cópia; decisão lê a fonte.

#### IA2 — aprofundando com a IA

**TELA:** um novo pedido: "Ache a consulta que mais pesa no banco e faça a tabela de resumo do painel." A resposta mostra a consulta da lupa 1 da A2, `pg_stat_activity`, e a frase "a mais pesada é a do painel, que está rodando há 3 min"; ao lado, a lupa 2, `pg_stat_statements`, ordenada por `total_exec_time`, põe no topo outra consulta, "3 s × 200 por dia", e o carimbo "o que pesa no total". Depois, a visão materializada da A1 escrita pela IA, com `REFRESH MATERIALIZED VIEW CONCURRENTLY` e **sem** o índice único; o banco devolve um erro na cor de alerta, e o `CREATE UNIQUE INDEX` aparece no lugar certo. Por fim, um `EXPLAIN ANALYZE` do painel novo: "`Seq Scan on vendas_dia_cidade_categoria … rows=40000`" com ✓, "varre o resumo, não os 30 milhões".

**NARRAÇÃO:**
Agora, aprofundando. Peça à IA para achar a consulta que pesa, e para montar a tabela de resumo da parte um.
Na busca, confira qual lupa ela usou. O que está rodando agora mostra a consulta mais longa do momento. O que pesa no total é outra pergunta, e quem responde é o pg stat statements, ordenado pelo tempo total. Uma consulta curta, chamada duzentas vezes por dia, pode pesar mais que a do painel.
Na visão materializada, o erro típico é pedir o recálculo "concurrently" sem criar o índice único. O banco recusa.
E confira quantas linhas o painel novo varre, com o EXPLAIN ANALYZE. Ele deve ler o resumo, com milhares de linhas, não os trinta milhões de pedidos a cada abertura.

### 8. Fechamento (≈ 15 s)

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
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para escrever uma consulta de relatório para o seu projeto e para explicar o plano dela com `EXPLAIN`. Antes de aceitar, responda: quantas linhas ela varre (o número `rows=` do plano; veja a parte A2 do "Aprofundando") e onde ela vai rodar? E, se o resultado for usado para alguma decisão do sistema, ele está lendo a fonte da verdade, e não uma cópia? Se uma decisão lê a cópia, o desenho está errado.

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
