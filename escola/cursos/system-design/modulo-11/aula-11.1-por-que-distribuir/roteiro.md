# Aula 11.1 — Por que distribuir: quando uma máquina não basta

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Dados distribuídos I: replicação e particionamento |
| Duração-alvo | ~5,6 min de narração (≈ 984 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe o momento em que uma máquina não basta: sobe a escada antes de distribuir (máquina maior → índices e consultas → cache → réplicas → partição na mesma máquina → sharding), reconhece os três sinais que pedem distribuir (escrita, tamanho, disponibilidade e distância) e sabe qual degrau responde a qual sinal. |
| Pré-requisito | Aulas 3.4 (índices), 3.5 (N+1), 6.4 (escalar na vertical primeiro), 6.6 (cache) e 7.2 (redundância) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V26` [04:02–07:01] (a escada antes de fatiar o banco) e [05:01] (réplica escala leitura) · DDIA cap. 5 (motivos para replicar: distância, disponibilidade, vazão de leitura) e cap. 6 (motivos para particionar: volume e vazão de escrita) · S3 insights I2-48 (o banco é o primeiro a quebrar depois de escalar a aplicação) e I2-51 (sharding é um salto de complexidade) · blog público de engenharia do Instagram, "Sharding & IDs at Instagram" (2012): PostgreSQL, milhares de shards lógicos mapeados em poucas máquinas físicas · catálogos públicos de instâncias dos provedores de nuvem (centenas de núcleos e terabytes de memória numa máquina só) · documentação oficial do PostgreSQL (particionamento declarativo de tabelas) e do MySQL (partitioning) · ordem de grandeza de escritas por segundo num banco relacional: valores típicos de benchmarks públicos (pgbench) em hardware atual, apresentados como faixa, não como promessa |
| Aplicação de referência | Instagram passando de um banco só para vários, real (ver `../../APLICACOES-DE-REFERENCIA.md`). Só o que o blog público deles conta; números com "valores de exemplo" onde não vêm de lá. |
| Precisão (METODOLOGIA §4) | A escada vem da prática (vertical → índices e consultas → cache → réplicas → partição na mesma máquina → sharding; a mesma ordem na TELA, na narração e nas respostas), mas sem números na fonte: a aula completa com os três sinais do livro e diz que réplica escala **leitura** na horizontal, não escrita nem armazenamento. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (14 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): a escada ganhou o degrau "partição na mesma máquina" antes do sharding (particionamento declarativo do PostgreSQL/MySQL) e ordens de grandeza (valores típicos); o conselho de IA saiu do "Da prática" e virou o bloco "Com a IA"; pergunta 2 virou cenário · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (onde olhar os números no PostgreSQL: `pg_stat_statements`, escritas por segundo a partir de `pg_stat_database`, tamanho; contas de bolso: meses até encher, tempo de restaurar, escritas no pico; partição declarativa no PostgreSQL com as três armadilhas; o Instagram com esquemas como pedaços lógicos); teste com ponteiros; narração sem mudança (983 palavras) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** o quadro "arquitetura atual" (padrão P1): Cliente → Balanceador → três Servidores (API) → um único Banco de dados. Pontos de dado correm pela Rede. Os três servidores ficam calmos; o Banco de dados ganha o halo de alerta (padrão P2). Rótulo pequeno embaixo do banco: "todos apontam para mim".

**NARRAÇÃO:**
No módulo seis, você escalou a aplicação: um balanceador na frente e vários servidores atrás. Funcionou. Só que todos esses servidores conversam com o mesmo banco de dados.
Você não tirou a carga do sistema. Você empurrou a carga uma camada para baixo. **Depois de escalar a aplicação, o banco é quase sempre a próxima peça a sofrer.**
Esta aula responde uma pergunta só: quando uma máquina de banco deixa de bastar, e o que fazer antes de chegar lá.

### 2. O conceito: a escada antes de distribuir (≈ 2 min)

**TELA:** padrão P19, a escada. Seis degraus, de baixo para cima: "máquina maior" · "índices e consultas" · "cache" · "réplicas de leitura" · "partição na mesma máquina" · "partição entre máquinas (sharding)". O último degrau fica aceso no topo, com o rótulo "a solução de entrevista". A cada degrau narrado, o quadro "arquitetura atual" do lado ganha uma peça (o chip do Cache; depois duas réplicas, cilindros do banco com contorno tracejado) e o halo do banco diminui um pouco. No degrau "partição na mesma máquina", a tabela "pedidos" dentro do mesmo cilindro se divide em gavetas "jan", "fev", "mar", e a gaveta mais antiga sai inteira com o rótulo "apagar um mês = soltar uma gaveta". No degrau "sharding", o cilindro se divide em P0 e P1, e um cadeado com o rótulo "complexidade" aparece ao lado. Um cartão lateral, "valores típicos": "máquina grande de nuvem: centenas de núcleos, terabytes de memória" · "um banco relacional bem ajustado: milhares de escritas simples por segundo, às vezes dezenas de milhares; alguns terabytes".

**NARRAÇÃO:**
Quem já passou por isso sobe uma escada, um degrau por vez, e só sobe quando o degrau de baixo acabou.
**Primeiro degrau: máquina maior.** Mais processador, mais memória, disco mais rápido. É a escala vertical que você viu no módulo seis. Hoje uma máquina só chega a centenas de núcleos e terabytes de memória, e você não muda uma linha de código. Para ter uma ordem de grandeza: um banco relacional bem ajustado numa máquina dessas costuma aguentar milhares de escritas simples por segundo, às vezes dezenas de milhares, e alguns terabytes de dado. São valores típicos; o seu número vem de medir.
**Segundo degrau: índices e consultas.** Muito banco "lento" está só fazendo varredura completa ou sofrendo de N mais um. Medir o plano de execução e corrigir as piores consultas costuma devolver mais fôlego do que qualquer máquina nova.
**Terceiro degrau: cache.** O que é lido mil vezes e muda pouco não precisa ir ao banco mil vezes.
**Quarto degrau: réplicas de leitura.** Cópias do banco que respondem às leituras. Elas aliviam a leitura, e só a leitura. Toda escrita continua indo para um banco só.
**Quinto degrau: partição na mesma máquina.** Uma tabela enorme, como a de pedidos, vira várias tabelas menores por baixo, uma por mês, no mesmo banco. As consultas do mês atual olham um índice pequeno, e apagar um ano antigo vira soltar partições inteiras, em vez de apagar milhões de linhas. O PostgreSQL e o MySQL fazem isso sem mudar o código que consulta.
**Último degrau: partição entre máquinas, o sharding.** Agora cada pedaço mora numa máquina diferente. É o único degrau que divide também a escrita e o tamanho entre máquinas. E é, de longe, o mais caro de manter.
Repare na ordem: **dos degraus baratos e reversíveis para o caro e difícil de desfazer.**

### 3. Os três sinais de que uma máquina não basta (≈ 1 min 10 s)

**TELA:** três cartões ao lado do Banco de dados, cada um acendendo quando narrado. "Escrita": um medidor de escritas por segundo encostando no limite, mesmo com duas réplicas ao lado (valores de exemplo). "Tamanho": o cilindro enchendo, com um relógio de "restaurar cópia de segurança: 2 dias" (valores de exemplo). "Disponibilidade e distância": um único banco num mapa genérico, com um ✗ sobre ele e um usuário muito longe. Embaixo de cada cartão, a resposta: "sharding" · "partição na mesma máquina, depois sharding" · "réplicas".

**NARRAÇÃO:**
Como saber que você chegou no topo da escada? Três sinais, e cada um pede uma ferramenta.
**Primeiro sinal: a escrita.** A máquina maior que existe já está no limite de escritas por segundo, e as consultas já foram ajustadas. Réplica não ajuda aqui, porque cada réplica precisa aplicar todas as escritas também. Esse sinal pede sharding.
**Segundo sinal: o tamanho.** Os dados não cabem mais com folga numa máquina, ou as operações de rotina ficaram longas demais: restaurar uma cópia de segurança leva dias, criar um índice leva horas. Se o problema é uma tabela que só cresce e quase tudo consulta o período recente, a partição na mesma máquina resolve. Se o total não cabe, aí é sharding.
**Terceiro sinal: disponibilidade e distância.** Uma máquina só é um ponto único de falha, e ela fica longe de parte dos usuários. Esse sinal pede réplicas: cópias em outro lugar, prontas para assumir e para responder perto de quem lê.
**Replicar é copiar o mesmo dado em várias máquinas. Particionar é dividir o dado entre várias máquinas.** Os dois aparecem juntos nos sistemas grandes, mas resolvem problemas diferentes.

### 4. Exemplo real: o Instagram saindo de um banco só (≈ 50 s)

**TELA:** o quadro "arquitetura atual" volta. O único Banco de dados se divide em muitos quadradinhos numerados, os "shards lógicos" (4.000, valores de exemplo), agrupados em poucas máquinas, partições com rótulos P0, P1, P2, P3. Um quadradinho é arrastado de uma máquina para outra, com o rótulo "mover = levar um pedaço inteiro".

**NARRAÇÃO:**
O Instagram contou essa história no blog de engenharia deles. O app começou com um time pequeno e um banco relacional, o PostgreSQL, e foi subindo a escada conforme crescia.
Quando chegou a hora de dividir os dados, eles fizeram um movimento esperto: em vez de cortar o banco em poucos pedaços grandes, cortaram em **milhares de pedaços lógicos**, e colocaram vários desses pedaços em cada máquina física.
Por que isso importa? Porque, quando uma máquina enche, eles não precisam recalcular onde mora cada linha. Basta mudar um pedaço inteiro de lugar. Você vai ver essa ideia de novo na aula onze ponto seis, quando falarmos de rebalancear.

### 5. O que você abre mão (≈ 35 s)

**TELA:** dois cartões no estilo P10, a altura como custo. "Réplicas" é baixo, com a etiqueta "dado atrasado (11.2)". "Sharding" é alto, com três etiquetas: "consulta entre partições", "transação entre máquinas (módulo 12)", "rebalancear (11.6)".

**NARRAÇÃO:**
Cada degrau acima cobra um preço novo.
Réplicas trazem o dado atrasado: a cópia pode estar alguns instantes atrás do original. É o assunto da próxima aula.
O sharding cobra muito mais. Uma consulta que olha todos os pedaços fica lenta, uma transação que atravessa duas máquinas deixa de ser simples, e mudar o número de pedaços dá trabalho de verdade.
Por isso **distribuir é a última ferramenta, não a primeira.**

### 6. Da prática (≈ 40 s)

**TELA:** um painel de métricas genérico, sem marca: "CPU 85%", "escritas/s", "tamanho", "atraso das réplicas" (valores de exemplo). Cada métrica aponta, com uma seta, para um degrau da escada. Ao lado, uma janela de conversa genérica com a pergunta "qual destes números já pede o próximo degrau?".

**NARRAÇÃO:**
Um conselho de quem já passou por isso: o crescimento sempre volta a apertar o banco, e o caminho é subir a escada nessa ordem. Máquina maior, índices e consultas melhores, cache, réplicas. Só quando tudo isso acabou é que se fatia o banco.
Um ajuste de precisão no que se ouve por aí: dizem que réplica "não é escalar na horizontal". Ela é, só que para a leitura. Ela não divide a escrita nem o espaço, e é por isso que a partição existe.
E decida com números. Antes de propor partição, olhe a taxa de escrita, o tamanho, o tempo de restaurar uma cópia e o uso da máquina.

### 7. Com a IA (≈ 30 s)

**TELA:** uma janela de conversa genérica recebe o painel de métricas e responde "use sharding com um banco distribuído", na cor de alerta. O aluno devolve três perguntas em cartões: "qual degrau acabou?", "qual número mostra isso?", "e no pico, com fator de pico?". A resposta é refeita e aponta "criar o índice que falta".

**NARRAÇÃO:**
Cole as métricas na IA que você usa e peça o próximo degrau, com o número que justifica cada passo.
Confira dois vícios. A IA tende a pular para o topo da escada: sharding ou um banco distribuído para números que cabem folgados numa máquina com um índice certo. E ela propõe réplicas para um problema de escrita, que réplica não resolve. Exija o degrau mais baixo que ainda não acabou.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: suba a escada antes de distribuir. Réplicas resolvem leitura, disponibilidade e distância. A partição na mesma máquina doma a tabela que só cresce. O sharding resolve escrita e tamanho, e é o degrau mais caro.
Na próxima aula: as réplicas de leitura e o dado velho que elas trazem.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (14 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O seu banco está no limite de **escritas** por segundo. Adicionar réplicas de leitura resolve? Por quê? (→ §2, §3)
2. A tabela de eventos de um app tem 2 TB e cresce todo mês. Quase toda consulta olha só os últimos 30 dias, e o job que apaga dados com mais de um ano trava o banco toda madrugada. A escrita está em 20% da capacidade (valores de exemplo). Qual degrau você usa, e por que ainda não é sharding? (→ §2, §3, A3)
3. Qual a diferença entre replicar e particionar? (→ §3)

<details><summary>Respostas</summary>

1. Não. Toda escrita continua indo para um banco só, e cada réplica precisa aplicar todas as escritas também (§2, §3). Limite de escrita pede partição (depois de ajustar as consultas e usar a maior máquina razoável).
2. Partição na mesma máquina, por mês: as consultas do período recente olham uma partição pequena, e apagar um mês antigo vira soltar uma partição inteira, sem apagar linha por linha (§2; como fazer no PostgreSQL em A3). Não é sharding porque a escrita está longe do limite e o total ainda cabe numa máquina (§3). A escada: máquina maior → índices e consultas → cache → réplicas → partição na mesma máquina → sharding.
3. Replicar é guardar cópias do mesmo dado em várias máquinas (ajuda leitura, disponibilidade e distância). Particionar é dividir o dado entre máquinas, cada uma com um pedaço (ajuda escrita e tamanho) (§3).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Um app de pedidos tem estes números (valores de exemplo): 3.000 leituras por segundo e 150 escritas por segundo no pico, 400 GB de dados crescendo 20 GB por mês, CPU do banco em 85% no pico, nenhum cache, e o tempo médio da consulta "meus pedidos" é de 900 ms porque não há índice na coluna do cliente.

1. Em qual degrau da escada esse app está? Qual é o **próximo** passo, e por quê?
2. Algum dos três sinais (escrita, tamanho, disponibilidade e distância) já está aceso? Qual número mostra isso?
3. Diga o que precisaria acontecer com esses números para a partição entrar na conversa.
4. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para fazer a mesma análise. Compare as respostas e explique, com suas palavras, cada ponto em que vocês discordaram.

## Frase-resumo

> **Suba a escada antes de distribuir: máquina maior, índices, cache, réplicas e só então partição. Réplica resolve leitura; partição resolve escrita e tamanho.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Escala vertical | deixar uma máquina mais forte (processador, memória, disco) |
| Escala horizontal | adicionar mais máquinas e dividir o trabalho entre elas |
| Replicação | guardar cópias do mesmo dado em várias máquinas |
| Réplica de leitura | cópia do banco que responde a leituras e recebe as escritas do banco principal |
| Partição na mesma máquina (particionamento de tabela) | dividir uma tabela grande em tabelas menores por baixo (por mês, por exemplo), no mesmo banco |
| Particionamento entre máquinas (*sharding*) | dividir os dados entre máquinas, cada uma guardando só um pedaço |
| Shard lógico | pedaço pequeno dos dados que pode morar junto com outros numa máquina e ser movido inteiro |
| Ponto único de falha | peça que, se cair, derruba o sistema inteiro |
| Poda de partição | o banco olhar só as partições que o filtro da consulta pode atingir; só acontece quando a consulta filtra pela coluna da partição |

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional, para depois do vídeo. Também é conteúdo da aula: o banco de perguntas pode apontar para estes itens (A1 a A4).

### A1 · Onde olhar os números do banco (PostgreSQL)

"Decida com números" (§6) pede saber onde eles estão. No PostgreSQL, quatro consultas respondem quase tudo:

- **As piores consultas** (degrau 2): a extensão `pg_stat_statements` guarda, para cada consulta, quantas vezes rodou e quanto tempo gastou no total. `SELECT query, calls, total_exec_time FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 10;` mostra as dez que mais pesam. Para cada uma, o `EXPLAIN ANALYZE` da aula 3.4 §5 diz se falta índice.
- **Escritas por segundo** (sinal 1): a visão `pg_stat_database` tem contadores que só sobem: `tup_inserted`, `tup_updated` e `tup_deleted` (linhas inseridas, alteradas e apagadas). Leia a soma duas vezes, com 60 segundos de intervalo, e divida a diferença por 60: o resultado é **linhas alteradas por segundo** naquele minuto. Faça no pico.
- **Tamanho** (sinal 2): `SELECT pg_size_pretty(pg_database_size(current_database()));` para o banco inteiro e `pg_total_relation_size('pedidos')` para uma tabela com os índices dela.
- **Uso da máquina:** processador, memória e disco vêm do painel do servidor ou do serviço de nuvem, não do banco.

Anote os quatro números com a data. Um número solto diz pouco; a série mostra em quantos meses o degrau acaba (A2).

### A2 · Contas de bolso para saber quanto falta

Três contas, todas com **valores de exemplo**:

- **Meses até encher:** (capacidade − tamanho atual) ÷ crescimento por mês. Disco de 1 TB, 400 GB usados, crescendo 20 GB por mês: (1.000 − 400) ÷ 20 = **30 meses**. Se o crescimento dobra a cada ano, a conta encurta; refaça todo trimestre.
- **Tempo para restaurar uma cópia:** tamanho ÷ velocidade de cópia. 2 TB a 200 MB/s = 2.000.000 MB ÷ 200 = 10.000 s ≈ **2,8 horas**, só para copiar; reaplicar o log das últimas mudanças soma mais tempo. É esse número que o sinal 2 (§3) chama de "operação de rotina longa demais".
- **Escritas por segundo no pico, a partir do dia:** escritas por dia ÷ 86.400 × fator de pico (a conta da aula 0.5 §4). 6 milhões de escritas por dia ÷ 86.400 ≈ 69 por segundo na média; com fator de pico 5, ≈ **350 por segundo**. Compare com o que o seu banco aguenta, medido (A1), não com o valor típico do vídeo.

### A3 · A partição na mesma máquina, no PostgreSQL

O PostgreSQL tem particionamento declarativo desde a versão 10 (2017). A tabela "mãe" não guarda linhas; cada partição guarda uma faixa:

```sql
CREATE TABLE pedidos (
  id          bigint,
  criado_em   timestamptz NOT NULL,
  cliente_id  bigint,
  total_centavos bigint,
  PRIMARY KEY (id, criado_em)            -- a chave precisa incluir a coluna da partição
) PARTITION BY RANGE (criado_em);

CREATE TABLE pedidos_2026_12 PARTITION OF pedidos
  FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');

-- apagar um mês antigo: soltar a partição inteira, em vez de DELETE linha por linha
ALTER TABLE pedidos DETACH PARTITION pedidos_2025_12;
DROP TABLE pedidos_2025_12;
```

Três armadilhas que pegam quem começa:

1. **Chave primária e `UNIQUE` precisam incluir a coluna da partição** (por isso `PRIMARY KEY (id, criado_em)`). Um `UNIQUE` só no e-mail, numa tabela partida por data, não é aceito.
2. **Só filtra partição quem filtra pela coluna** (isso se chama **poda de partição**). `WHERE criado_em >= '2026-12-01'` olha uma partição; `WHERE cliente_id = 42` olha todas. O `EXPLAIN` mostra quais partições a consulta visitou.
3. **A partição do mês que vem precisa existir antes do mês chegar.** Sem ela, a inserção falha. Crie com antecedência (um job mensal) ou use uma extensão que faça isso, como a `pg_partman`.

O código que consulta `pedidos` não muda: ele continua vendo uma tabela só (§2).

### A4 · O Instagram, com um pouco mais de detalhe

Segundo o post público do blog de engenharia do Instagram (2012) sobre como dividiram os dados: eles criaram **alguns milhares de pedaços lógicos**, cada um um **esquema** do PostgreSQL (o agrupamento de tabelas que você viu na aula 10.2), e puseram muitos pedaços em cada servidor físico. Quando um servidor enche, um pedaço inteiro vai para outro servidor, e nenhuma linha precisa ser recalculada. No mesmo post, eles contam como geravam os identificadores sem o contador do banco, com o número do pedaço dentro do id: é o assunto da aula 11.5. A ideia dos pedaços lógicos volta na 11.6, no rebalanceamento.
