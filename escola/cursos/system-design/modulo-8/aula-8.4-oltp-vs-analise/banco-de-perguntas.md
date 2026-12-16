# Banco de perguntas — Aula 8.4 — OLTP vs análise

> Documentação interna. Método: skill `escola-conteudo-e-perguntas`. Ponteiros: `→ §n` = seção n do roteiro; `→ An` = parte An da seção "Aprofundando" (narrada); `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### Conceitos
- OLTP: muitas consultas pequenas, pela chave, em milissegundos → §2
- Análise (OLAP): poucas consultas que varrem e agregam milhões de linhas, poucas colunas → §2
- Duas cargas no mesmo banco: quem perde é a operação → §1, §2
- Réplica de leitura → §3
- Tabela de resumo (agregado pré-calculado), visão materializada → §3, A1
- Armazém analítico, ETL, CDC → §3
- Banco colunar e compressão → §3, A4
- Fonte da verdade; "relatório lê a cópia, decisão lê a fonte" → §4
- Réplica ≠ CQRS → §5

### Números e contas
- 30 milhões de pedidos × 200 aberturas/dia → 90 × 50 × 20 = 90.000 linhas → §3, teste
- Atraso do resumo: até o intervalo do recálculo (ex.: 1 hora) → §3, §4
- Linha × coluna: 20 GB × 1,6 GB antes da compressão → A4
- `max_standby_streaming_delay` = 30 s por padrão → A3
- Peso total = tempo × chamadas (`pg_stat_statements`) → A2

### Como fazer
- Criar e atualizar a tabela de resumo (`MATERIALIZED VIEW`, `REFRESH … CONCURRENTLY`, índice único) → A1
- Achar a consulta que pesa: `pg_stat_activity` (agora), `pg_stat_statements` (histórico) → A2
- Ler `rows=` no `EXPLAIN` e `actual rows` no `EXPLAIN ANALYZE` → A2; aula 8.1 A1; aula 8.2 A1
- Medir o atraso da réplica e reconhecer o erro de cancelamento → A3

### Julgamento
- Escada: réplica → resumo → armazém; subir quando volume e quantidade de relatórios pedirem → §3, §5
- Consulta longa e frequente pede resumo ou armazém, não réplica maior → §5, A3
- Atraso serve para relatório, não para decisão → §4
- Cada degrau é mais uma peça para operar → §4
- Resumo por visão materializada até o `REFRESH` pesar; depois, atualização incremental → A1
- Colunar é ruim para buscar uma linha inteira pela chave → A4

### Crenças erradas (com o caso que refuta)
- "Réplica isola qualquer consulta" → cancelamento por conflito ou inchaço no primário com `hot_standby_feedback` (§5, A3)
- "Réplica de leitura é CQRS" → CQRS separa modelos de leitura e escrita (§5)
- "Cassandra é colunar" → é wide-column (§3; aula 8.2 §2)
- "Armazém atualizado por CDC serve para decidir estoque" → é cópia atrasada; decisão lê a fonte (§4)
- "Painel lento resolve com máquina maior" → a soma de 30 milhões roda 200 vezes; o resumo lê 90.000 linhas (§3)

### Casos reais
- O painel de BI que trava o banco do e-commerce/delivery (relato do E1) → §1, §5
- Delivery: cliente (operação), restaurante e diretoria (análise) → §2
- BigQuery, Redshift, ClickHouse, Snowflake como colunares → §3

### Ligações
- Vem de: aula 8.2 (wide-column ≠ colunar; CDC), aula 8.3 (WAL, VACUUM e versões velhas), aula 8.1 (`EXPLAIN`)
- Vai para: 8.5 (escolher banco pelo acesso), módulo com CQRS (aula própria adiante)
- Confunde-se com: réplica × CQRS; colunar × wide-column; visão materializada × visão comum (a comum não guarda o resultado)

## Objetivos

Ao final, o aluno consegue:
- **O1** diferenciar carga de operação de carga de análise pelo número de consultas, de linhas tocadas e de colunas usadas.
- **O2** calcular quantas linhas um painel lê antes e depois de uma tabela de resumo, e quanto um colunar deixa de ler.
- **O3** decidir o degrau certo da escada (réplica, resumo, armazém) para um caso, e onde cada leitura deve rodar.
- **O4** encontrar a consulta que pesa (`pg_stat_activity`, `pg_stat_statements`, `rows=` do plano) e o atraso da réplica.
- **O5** explicar por que a réplica não isola consultas longas no PostgreSQL.
- **O6** criticar desenhos que mandam decisão para a cópia e confusões como réplica = CQRS.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique por que "mostre o pedido 81234" e "faturamento por cidade nos últimos 90 dias" são cargas diferentes, mesmo lendo a mesma tabela.
- *Gabarito:* a primeira toca uma linha pela chave e precisa responder em milissegundos, e acontece milhares de vezes por segundo (OLTP). A segunda varre milhões de linhas para somar e agrupar, usando poucas colunas (cidade, data, valor), e acontece poucas vezes (análise). Um banco organizado para a primeira sofre com a segunda.
- *Erro típico:* "a diferença é que uma é SELECT e a outra também, então são iguais". O que muda é quantas linhas e colunas cada uma toca, e com que frequência.

**P2 · O2 · calcular · → §3, A1**
Um painel soma 45 milhões de vendas e é aberto 120 vezes por dia. Uma tabela de resumo por dia × loja × produto-categoria cobriria 60 dias, 80 lojas e 15 categorias. Quantas linhas o painel lê por abertura antes e depois? E por dia?
- *Gabarito:* antes: 45 milhões por abertura; × 120 = 5,4 bilhões de linhas por dia. Depois: 60 × 80 × 15 = 72.000 por abertura; × 120 ≈ 8,6 milhões por dia, mais a soma grande uma vez a cada recálculo.
- *Erro típico:* esquecer de multiplicar pelas aberturas. O problema do painel é a soma grande repetida a cada clique.

**P3 · O2 · calcular · → A4**
Uma tabela de eventos tem 400 milhões de linhas, 30 colunas, ~150 bytes por linha. A consulta usa 3 colunas que somam ~12 bytes por linha. Quanto um banco por linha lê, e quanto um colunar lê antes da compressão?
- *Gabarito:* por linha: 400 milhões × 150 B = 60 GB. Por coluna: 400 milhões × 12 B = 4,8 GB, ~12× menos, e a compressão reduz ainda mais.
- *Erro típico:* dividir por 30 colunas (60 ÷ 30 × 3 = 6 GB) supondo colunas de tamanho igual. O que conta são os bytes das colunas usadas.

**P4 · O1 · diferenciar · → §3, §5**
Qual a diferença entre uma réplica de leitura e uma tabela de resumo, em termos de quanto trabalho a consulta do painel faz?
- *Gabarito:* a réplica é uma cópia linha por linha do banco: a consulta faz o mesmo trabalho enorme, só que em outra máquina, sem atrapalhar os pedidos. A tabela de resumo guarda o resultado já somado: a consulta lê poucas linhas, e a soma grande roda uma vez por intervalo.
- *Erro típico:* "a réplica deixa a consulta mais rápida". Deixa o primário livre; a consulta continua do mesmo tamanho.

**P5 · O4 · achar · → A2**
Os pedidos ficaram lentos agora, às 20h de sexta. Onde você olha primeiro para ver se uma consulta de relatório está rodando no primário, e o que procura?
- *Gabarito:* em `pg_stat_activity`, filtrando `state <> 'idle'` e ordenando por `now() - query_start`: uma consulta de relatório com minutos de duração no topo é a suspeita. Depois, para o histórico, `pg_stat_statements` por `total_exec_time`.
- *Erro típico:* olhar só a CPU da máquina. Mostra que está cheia, não quem está enchendo.

**P6 · O4 · achar · → A3**
O time diz que "a réplica está atrasada". Como você mede o atraso, e que cuidado tem ao ler o número?
- *Gabarito:* na réplica, `SELECT now() - pg_last_xact_replay_timestamp();`. Cuidado: se o primário não teve mudanças há um tempo, o número cresce sem atraso real, porque mede desde a última mudança aplicada.
- *Erro típico:* rodar a consulta no primário. A função é da réplica.

**P7 · O3 · decidir · → §3, §5**
Uma loja pequena tem 2 relatórios, abertos 5 vezes por dia cada, que varrem 3 milhões de linhas e às vezes deixam o checkout lento. Qual degrau você sobe, e por quê não o armazém?
- *Gabarito:* a réplica de leitura (ou, se a consulta for sempre a mesma soma, uma tabela de resumo). Volume e número de relatórios pequenos não pagam um armazém, que é mais uma peça (ETL, outro sistema) para operar. Sobe-se quando volume e quantidade de relatórios pedirem.
- *Erro típico:* ir direto ao armazém "porque é o certo para análise". É o degrau de cima; os de baixo resolvem com menos custo.

**P8 · O3 · decidir · → §4, §5**
Num app financeiro, três leituras: (a) o extrato do mês que o cliente vê na tela; (b) o saldo usado para aprovar um Pix; (c) o relatório diário de inadimplência para a diretoria. Para cada uma: primário, réplica ou armazém?
- *Gabarito:* (b) primário: é decisão, lê a fonte. (c) armazém ou resumo: análise, atraso de um dia serve. (a) depende de quanto atraso o cliente aceita: a réplica serve se o atraso for de segundos e a tela disser isso, mas, se o cliente vai decidir algo pelo extrato logo após uma transação, o primário evita "minha transferência sumiu".
- *Erro típico:* mandar o saldo para a réplica "para aliviar o primário". Decisão lê a fonte.

**P9 · O5 · explicar · → §5, A3; aula 8.3 §3**
Explique por que uma consulta de 40 minutos na réplica do PostgreSQL pode ser cancelada, e o que acontece se você liga `hot_standby_feedback` para evitar isso.
- *Gabarito:* a réplica precisa aplicar as mudanças do primário; algumas apagam versões de linhas que a consulta longa ainda lê. A réplica espera até um limite (30 s por padrão) e cancela a consulta. Com `hot_standby_feedback`, a réplica avisa o primário quais versões ainda usa, e o primário deixa de limpá-las: as versões velhas se acumulam e o primário incha.
- *Erro típico:* "a réplica é independente, então nada lá afeta o primário". Com o feedback ligado, afeta.

**P10 · O6 · refutar · → §5**
Um colega diz: "já fazemos CQRS, porque os relatórios leem da réplica". Responda.
- *Gabarito:* réplica de leitura é uma cópia do mesmo modelo de dados, só em outra máquina. CQRS separa os modelos de leitura e de escrita (formatos diferentes, feitos para cada lado). Separar a leitura numa réplica não é CQRS; o curso tem aula própria sobre ele.
- *Erro típico:* chamar qualquer separação de leitura de CQRS.

**P11 · O6 · refutar · → §4**
Para "aliviar o banco", alguém propõe que a checagem de limite de crédito leia do armazém, que é atualizado por CDC "quase em tempo real". O que você responde?
- *Gabarito:* o armazém é cópia, e "quase em tempo real" ainda é atrasado: duas compras em sequência podem passar do limite porque a segunda lê o saldo antes de a primeira chegar. Decisão lê a fonte da verdade, no banco de operação. Alívio se busca em outras leituras (relatórios), não na decisão.
- *Erro típico:* "o atraso é de segundos, não faz diferença". Para decisão, uma janela de segundos basta para o erro.

**P12 · O3 · decidir · → A1**
A visão materializada do painel leva 25 minutos para o `REFRESH` e é recalculada a cada hora. A tabela de pedidos cresce todo mês. O que você faz?
- *Gabarito:* troca o recálculo total por atualização incremental: uma tabela comum que um worker atualiza só com os pedidos novos desde a última vez (`INSERT … ON CONFLICT … DO UPDATE`). Os 25 minutos só tendem a crescer, porque cada `REFRESH` refaz a soma sobre todos os pedidos.
- *Erro típico:* recalcular com menos frequência para sempre. Adia; o tempo do `REFRESH` cresce com a tabela.

**P13 · O4 · interpretar · → A2**
Saída do `pg_stat_statements` (ordenada por tempo total):

| consulta | calls | total_exec_time | rows |
|---|---|---|---|
| SELECT … painel faturamento … | 240 | 1.920.000 ms | 3.600 |
| SELECT … FROM pedidos WHERE id = $1 | 2.100.000 | 630.000 ms | 2.100.000 |

Qual consulta merece atenção primeiro, e o que os números sugerem?
- *Gabarito:* a do painel: 240 chamadas somam 1.920 s (~8 s cada), mais que 2,1 milhões de buscas por chave (0,3 ms cada, 630 s no total). Devolve poucas linhas (15 por chamada) mas certamente varre muitas: candidato à tabela de resumo. A busca por chave está saudável: rápida por chamada, pesa pelo volume.
- *Erro típico:* atacar a segunda "porque roda 2 milhões de vezes". Por chamada ela é ótima.

**P14 · O5 · interpretar · → A3**
O relatório mensal, rodando na réplica, falha com: `ERROR: canceling statement due to conflict with recovery`. O que aconteceu e quais são as saídas?
- *Gabarito:* a réplica precisou aplicar uma mudança do primário que removia versões que o relatório ainda lia; esperou o limite e cancelou o relatório. Saídas: mover o relatório para uma tabela de resumo ou para o armazém (a saída que a aula recomenda para consulta longa e frequente); ou ligar `hot_standby_feedback`, sabendo que o primário vai inchar; ou aumentar o limite de espera, sabendo que a réplica fica mais atrasada.
- *Erro típico:* "é um bug, roda de novo". Vai acontecer de novo enquanto a consulta for longa.

**P15 · O4 · interpretar · → §7, A2**
O banco anda pesado o dia todo, e você pede à IA para achar a causa. Ela rodou `SELECT pid, now() - query_start AS duracao, query FROM pg_stat_activity WHERE state <> 'idle' ORDER BY duracao DESC;` às 15h e concluiu: "O culpado é o relatório mensal, que está rodando há 4 minutos. As outras consultas duram menos de 1 segundo." O que falta para aceitar a conclusão?
- *Gabarito:* a consulta mostra só o que está rodando **naquele instante**: responde "o que está longo agora", não "o que pesa no total". Uma consulta de 300 ms chamada 50 mil vezes por dia some nessa foto e pode pesar muito mais que o relatório de 4 minutos que roda uma vez por mês. Falta a segunda lupa: `pg_stat_statements` ordenado por `total_exec_time` (com `calls` e `rows`), e o `EXPLAIN ANALYZE` da candidata para ver quantas linhas ela varre.
- *Erro típico:* aceitar porque "4 minutos é muito". Duração de uma execução não é peso total.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P4 · O2: P2, P3 · O3: P7, P8, P12 · O4: P5, P6, P13, P15 · O5: P9, P14 · O6: P10, P11.
- **Toda pergunta aponta seção que existe e ensina aquilo:** visão materializada e incremental → A1; `pg_stat_activity`/`pg_stat_statements` → A2; atraso, erro de cancelamento, limite de 30 s → A3; conta do colunar → A4 (todos criados nesta revisão); VACUUM → aula 8.3 §3. P14 cita "aumentar o limite de espera, sabendo que a réplica fica mais atrasada": A3 nomeia o limite; o efeito de aumentá-lo decorre de "esperou até o limite". Aceitável como raciocínio.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 2 (P1, P9) · calcular 2 (P2, P3) · achar 2 (P5, P6) · diferenciar 1 (P4) · decidir 3 (P7, P8, P12) · refutar 2 (P10, P11) · interpretar 3 (P13, P14, P15). **Total: 15.**

## Revisão
- 2026-12-15 (revisão 2): mapa do assunto em 7 camadas; objetivos O1–O6; "Para aprofundar" A1 (tabela de resumo como visão materializada e quando trocar por incremental), A2 (achar a consulta que pesa), A3 (atraso da réplica, erro de cancelamento, `max_standby_streaming_delay`, `hot_standby_feedback`), A4 (a conta do colunar e por que o colunar é ruim para busca por chave); glossário ganhou visão materializada, `pg_stat_activity`, `pg_stat_statements`, atraso da réplica, compressão. **Erro de precisão corrigido:** o exercício passo 3 dizia "ela leria a fonte da verdade para tomar alguma decisão? Se sim, o desenho está errado", o contrário da regra da aula (decisão lê a fonte); reescrito. O exercício pedia "quantas linhas varre" sem ensinar a ler o plano: agora aponta para A2. Narração sem mudança (835 palavras). Lacunas que ficam: esquema estrela, ETL × ELT e particionamento de tabela por data não são ensinados nem cobrados.
- 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (§6), com A1–A4 narrados em TELA/NARRAÇÃO (653 palavras, ≈ 3 min 45 s); sem teto de tempo; narração total 1488 palavras (~8,5 min). Ponteiros `→ An` mantidos.
- 2026-12-15 — checagem de fatos: 2 confirmados (`max_standby_streaming_delay` = 30 s; `hot_standby_feedback` desligado por padrão), 0 corrigidos, 0 sem fonte
- 2026-12-15: ordem Da prática → Aprofundando → Com a IA; o "Com a IA" virou demonstração (IA1 o básico com a IA, IA2 aprofundando com a IA), com os erros típicos antigos mantidos na IA2. Ponteiros `→ §n` do Com a IA continuam válidos. Pergunta nova: P15 (interpretar a busca da consulta que pesa feita pela IA, → §7, A2). Total 15.
