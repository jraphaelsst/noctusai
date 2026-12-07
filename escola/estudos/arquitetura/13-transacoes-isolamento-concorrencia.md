# 13. Transações, isolamento e concorrência

> **Como ler as referências.** `[n]` aponta para a lista numerada em Fontes. `[lab NN]` aponta para um experimento que rodamos, no arquivo de mesmo número em [`codigo/13/`](codigo/13/). Os experimentos usaram PostgreSQL 16.15 num MacBook com Apple M2 e 8 GB. Onde a frase é opinião nossa, o texto diz.

## 1. O problema em uma frase

Vários programas mexem nos mesmos dados ao mesmo tempo e qualquer um pode cair no meio: **transação** é o acordo que faz um grupo de operações valer por inteiro ou não valer, sem que um programa estrague o trabalho do outro.

O exemplo que vai nos acompanhar é uma imobiliária. Carla é corretora. Ana e Bruno querem visitar um imóvel com ela na segunda, das 10h às 11h. Os dois clicam em "marcar" quase juntos, e o programa faz o que parece certo:

1. pergunta ao banco se Carla está livre;
2. se estiver, grava a visita.

Rodado uma vez de cada vez, nunca falha. Com os dois juntos, Carla fica com duas visitas às 10h, e ninguém vê erro nenhum. Esse é o defeito que o capítulo explica, conserta de seis jeitos e mede.

## 2. História e evolução

Sete palavras antes de começar. A seção 3 mostra como cada uma funciona:

- **Trava** (*lock*): uma reserva temporária. Quem segura a trava de um dado trabalha nele; quem quer mexer no mesmo dado espera.
- **Anomalia**: um resultado errado que só aparece porque duas transações rodaram juntas. A reserva dupla é uma.
- **Fotografia** (*snapshot*): a visão dos dados num instante. Quem lê pela fotografia não vê o que mudou depois.
- **MVCC**: guardar várias versões da mesma linha, para quem lê não esperar quem escreve.
- **Vacuum**: a faxina que recolhe as versões velhas do MVCC.
- **WAL**: um diário no disco em que o banco anota cada mudança antes de aplicá-la, para se refazer depois de uma queda.
- **Índice**: uma estrutura auxiliar que acha linhas sem ler a tabela toda (capítulo 12).

| Quando | O que apareceu | O que resolveu | O que criou |
|---|---|---|---|
| anos 1960 | Sabre, o sistema de reservas da American Airlines com a IBM | 7.500 reservas por hora; cada uma caiu de 90 minutos, em média, para segundos [24] | Muita gente disputando o mesmo assento |
| 1974–1979 | System R, protótipo da IBM [27] | SQL, travas e recuperação de falhas num sistema só | Travar "por condição" saiu caro, e o projeto desistiu [27] |
| 1976 | Artigo sobre transação e trava em duas fases [26] | Uma regra demonstrada de como travar sem estragar | Quem trava faz os outros esperarem |
| 1978 | Tese de David Reed: guardar versões, sem sobrescrever [31] | O leitor pode usar a versão antiga | Alguém precisa limpar |
| 1981 | Kung e Robinson: controle otimista, sem travas [29] | Ninguém espera | Quem perde refaz o trabalho |
| 1983 | Härder e Reuter criam a sigla ACID [30] | Um vocabulário comum | A sigla parece prometer mais do que os bancos entregam por padrão |
| 1992–1995 | O SQL-92 define níveis de isolamento; em 1995, seis autores mostram que a definição é ambígua [32] | A crítica dá nome ao *snapshot isolation*: cada transação lê de uma fotografia só | O mesmo nome de nível ainda muda de sentido entre bancos [36] |
| 1999 | PostgreSQL 6.5 adota MVCC no lugar da trava da tabela inteira [23a] | Leitor não espera escritor | Dependência do vacuum |
| 2001 | PostgreSQL 7.1 ganha o WAL [23b] | Confirmar deixa de exigir gravar todos os dados | |
| 2011 | PostgreSQL 9.1 ganha o nível serializável verdadeiro, com a técnica SSI [23c][33] | Elimina as anomalias sem bloquear leitores | O programa precisa saber refazer a transação |

Um ponto do artigo de 1976 atravessa o capítulo. Ele percebe que travar as linhas existentes não protege contra linhas que *ainda não existem*, os **fantasmas** [26]. É o caso de Ana e Bruno: quando os dois perguntam, não há visita às 10h. Não existe linha para travar! A solução proposta foi travar a *condição* ("visitas de Carla às 10h"). O System R tentou e desistiu, porque descobrir se duas condições quaisquer se cruzam é difícil e lento [27]. Por isso o conserto dá trabalho até hoje.

## 3. Como funciona por dentro

### 3.1 ACID, letra por letra

Uma transação começa com `BEGIN` e termina com `COMMIT` ("confirme tudo") ou `ROLLBACK` ("desfaça tudo"). Um comando solto, sem `BEGIN`, é uma transação de um comando só [12].

| Letra | Promessa | Exemplo da imobiliária | Quem garante |
|---|---|---|---|
| **A**tomicidade | Tudo ou nada [30] | Gravar a visita *e* o registro no histórico: ou os dois, ou nenhum | O banco |
| **C**onsistência | Quem confirma deixa os dados dentro das regras [30] | "Fim depois do início" | Você declara a regra; o banco cobra as que viraram restrição |
| **I**solamento | O que acontece dentro de uma transação fica escondido das que rodam junto [30] | Bruno não vê a visita de Ana pela metade | O banco, **no grau que você escolher** |
| **D**urabilidade | O confirmado sobrevive a falhas [30] | Caiu a luz depois do "marcado!", a visita continua lá | O banco e o disco |

Dois avisos evitam a maioria das confusões:

- O **C** é o mais fraco. O banco só conhece as regras que você escreveu. Se "Carla não pode ter duas visitas juntas" existe só no seu código Python, para o banco a reserva dupla é perfeitamente consistente.
- O **I** tem graus, e o padrão do PostgreSQL não é o máximo: é o `READ COMMITTED` [1]. Os níveis mais fracos existem porque o isolamento completo custa desempenho [32].

### 3.2 Durabilidade: o diário, o COMMIT e a queda

Seria lento gravar no disco, a cada confirmação, todas as páginas alteradas. (**Página** é o bloco de tamanho fixo, em geral 8 kB, em que o PostgreSQL guarda linhas e índices [49].) As páginas ficam em pontos espalhados.

A saída é o **WAL** (*write-ahead log*, "registro escrito antes"): o banco anota as mudanças num lugar só, uma atrás da outra. A regra que dá o nome: a mudança só pode ir para o arquivo da tabela **depois** que a anotação estiver segura no disco [4].

```mermaid
sequenceDiagram
    participant P as Programa
    participant M as Memória do Postgres
    participant W as WAL (disco)
    participant T as Arquivos das tabelas (disco)
    P->>M: INSERT visita
    M->>M: altera a página na memória
    P->>M: COMMIT
    M->>W: grava as anotações e espera o disco (fsync)
    W-->>M: está seguro
    M-->>P: COMMIT ok
    Note over M,T: mais tarde, sem ninguém esperando
    M->>T: checkpoint grava as páginas
```

- **`fsync`** é o pedido ao sistema operacional: "não me responda enquanto isto não estiver no disco de verdade". É necessário porque há vários caches pelo caminho: o do sistema operacional, o da controladora e o do próprio disco [6].
- **Checkpoint** é o momento em que todas as páginas alteradas vão para os arquivos das tabelas. Por padrão, a cada 5 minutos ou quando o WAL chega perto de 1 GB [7].
- **Recuperação** é o que acontece depois de uma queda: o banco acha o último checkpoint e refaz tudo o que o WAL anotou dali em diante [7].

E se a queda pegar uma transação sem `COMMIT`? As linhas dela podem até estar no disco, mas o banco guarda à parte quais transações confirmaram [12]. Linha de transação não confirmada é invisível.

Testamos isso derrubando o servidor com 49.999 linhas inseridas e sem `COMMIT`, depois de uma linha confirmada [lab 06, saída resumida]:

```text
antes da queda, dentro da transação: 50000 linhas
depois da recuperação: [(1, 'confirmada')]
  log: database system was not properly shut down; automatic recovery in progress
  log: redo starts at 0/13798D80
```

Esse teste mata o processo do banco; não simula queda de energia.

### 3.3 MVCC: cada linha tem várias versões

O PostgreSQL não altera uma linha no lugar. Um `UPDATE` deixa a versão antiga onde está e escreve uma nova. Assim, leitura não bloqueia escrita, nem escrita bloqueia leitura [2].

**Passo 1: cada versão sabe quem a criou e quem a aposentou.** Toda transação que escreve recebe um número sequencial, o **XID** [12]. Cada versão guarda dois [10]:

- **`xmin`**: o XID de quem a criou;
- **`xmax`**: o XID de quem a apagou ou substituiu. Zero quer dizer que ninguém tentou; diferente de zero, que alguém tentou, mesmo que ainda não tenha confirmado ou tenha desistido [10].

Esta linha foi atualizada duas vezes. Olhamos direto a página [lab 01, saída resumida, anotações nossas]:

```text
 posição | t_xmin | t_xmax | próxima versão
---------+--------+--------+----------------
    1    |    844 |    845 | (0,2)     <- preço 500, substituída pela 845
    2    |    845 |    846 | (0,3)     <- preço 510, substituída pela 846
    3    |    846 |      0 | (0,3)     <- preço 520, a atual
```

**Passo 2: o leitor tira uma fotografia.** Ela não copia dados. Só anota quais transações estavam em andamento naquele instante [11].

**Passo 3: o leitor compara.** Simplificando:

> Vejo a versão se quem a criou já tinha confirmado quando tirei a foto, e quem a aposentou não tinha. Minhas próprias gravações eu sempre vejo.

Por exemplo: se a transação 846 ainda não confirmou quando Ana tira a foto, Ana vê 510. Se já confirmou, vê 520. Bruno, com uma foto de outro instante, pode ver outro preço. Os dois estão certos.

**Tudo o que vem depois sai de uma pergunta: quando a foto é tirada?** No `READ COMMITTED`, uma nova a cada comando. No `REPEATABLE READ` e no `SERIALIZABLE`, uma só, no primeiro comando da transação [1].

### 3.4 A conta do MVCC: o vacuum

Versão que ninguém mais pode ver é lixo. O `VACUUM` a recolhe e libera o espaço para reuso *dentro* da tabela; quem devolve o espaço ao sistema é o `VACUUM FULL`, que tranca a tabela enquanto a reescreve [8]. O *autovacuum* roda o comum sozinho. Numa tabela de 100 mil linhas, com ele desligado, cinco `UPDATE` gerais levaram de 3,5 MB a 21 MB; o `VACUUM` manteve 21 MB, com espaço livre dentro; o `VACUUM FULL` voltou a 3,5 MB [lab 01].

**Transação esquecida.** O vacuum só recolhe uma versão se nenhuma transação aberta puder precisar dela. Mas nem todo `BEGIN` parado atrapalha. Deixamos uma transação aberta, atualizamos 1.000 linhas de *outra* tabela e rodamos o vacuum [lab 11]:

| Transação deixada aberta | Versões velhas recolhidas |
|---|---|
| `BEGIN` e mais nada | 1.000 |
| `READ COMMITTED`, só leu | 1.000 |
| `READ COMMITTED`, **gravou** | 0 |
| `REPEATABLE READ`, leu | 0 |

Faz sentido: em `READ COMMITTED`, a foto do comando que terminou já foi descartada. Segura a limpeza quem ainda guarda uma foto ou quem já recebeu um XID e não terminou.

> **Para saber que existe.** *HOT* é um atalho que evita mexer nos índices quando o `UPDATE` não muda coluna indexada (índices do tipo BRIN não contam) e há espaço na mesma página [9]; volta no capítulo 12. E o XID tem 32 bits, então um dia dá a volta: se o vacuum não marcar a tempo as linhas antigas como "visíveis para sempre", o banco **para de aceitar escritas** para não perder dados [8]. O Sentry passou a maior parte de um dia útil fora do ar por isso, em 2015 [39].

### 3.5 Os níveis de isolamento e as anomalias

Um **nível de isolamento** é a lista das anomalias que o banco impede. Primeiro, as anomalias:

| Anomalia | O que é | Na imobiliária |
|---|---|---|
| Leitura suja | Ler o que o outro ainda não confirmou | Ver como cancelada uma visita cujo cancelamento será desfeito |
| Leitura não repetível | Ler a mesma linha duas vezes e achar valores diferentes | O preço muda entre o topo e o rodapé da proposta |
| Fantasma | Repetir uma busca e achar linhas novas | O total de visitas não bate com a lista |
| Leitura torta (*read skew*) | Ler duas coisas ligadas, uma antes e outra depois de uma mudança | O relatório soma um saldo novo com um velho |
| Atualização perdida (*lost update*) | Dois leem, dois calculam, o segundo apaga o primeiro | Dois pagamentos abatidos da mesma conta, e só um conta |
| Escrita torta (*write skew*) | Dois leem o mesmo conjunto e cada um escreve numa linha **diferente** | "Sempre um corretor de plantão": Carla e Davi saem juntos, cada um vendo o outro lá |

As três primeiras são do SQL-92; as outras foram nomeadas na crítica de 1995 [32]. A reserva dupla é uma escrita torta: Ana e Bruno leem "nenhuma visita" e cada um grava a sua.

Agora, os níveis. Rodamos cada anomalia com duas conexões intercaladas. **SIM** quer dizer que o estrago aconteceu [lab 02]:

| A anomalia aconteceu? | READ COMMITTED (padrão) | REPEATABLE READ | SERIALIZABLE |
|---|---|---|---|
| Leitura suja | não | não | não |
| Leitura não repetível | SIM | não | não |
| Fantasma | SIM | não | não |
| Leitura torta | SIM | não | não |
| Atualização perdida | SIM | não (erro 40001) | não (erro 40001) |
| Escrita torta | SIM | **SIM** | não (erro 40001) |

Existe um quarto nome, `READ UNCOMMITTED`, que no PostgreSQL se comporta como `READ COMMITTED` [1].

**`READ COMMITTED`, de perto.** Um `UPDATE` que esbarra numa linha em uso espera. Quando o outro confirma, o PostgreSQL **confere de novo o `WHERE` na versão nova** antes de gravar [1]. Daí um lado bom e um ruim:

- `UPDATE conta SET saldo = saldo - 100 WHERE id = 1 AND saldo >= 100` é seguro: usa o valor novo.
- Ler 500 no Python, calcular 400 e gravar `saldo = 400` não é: o 400 saiu de um valor velho.

**`REPEATABLE READ`, de perto.** É o *snapshot isolation*: uma foto só. Se a linha que você vai gravar mudou depois da foto, o banco recusa com o erro 40001 [1]. Na escrita torta cada um grava a *sua* linha, então nada é recusado.

**`SERIALIZABLE`, de perto.** Também usa a foto, e soma uma vigilância chamada **SSI** (*serializable snapshot isolation*). O banco anota o que cada transação **leu**, com marcas que não bloqueiam ninguém [1]. Em versão simplificada: Ana leu a agenda que Bruno mudou, e Bruno leu a agenda que Ana mudou. Nenhuma ordem, "Ana depois Bruno" ou o contrário, daria esse resultado; então um dos dois é cancelado. O banco procura um sinal mais barato que a prova completa, e às vezes cancela à toa: são os **falsos positivos** [33]. O preço do serializável não é esperar; é refazer.

### 3.6 Travas

**De linha.** Todo `UPDATE` e `DELETE` trava as linhas que toca, até o fim da transação. Leitura comum não é atrapalhada [3]. Para travar sem alterar há duas formas principais:

- `SELECT ... FOR UPDATE`, a mais forte. Ela bloqueia até quem só quer **apontar** para a linha. Se Ana trava a corretora Carla assim, qualquer `INSERT` de visita de Carla espera, porque a chave estrangeira (a regra "a corretora da visita tem de existir") precisa garantir que Carla não suma [lab 12].
- `SELECT ... FOR NO KEY UPDATE`, mais leve. Faz fila entre quem pede a mesma trava, mas deixa passar esses `INSERT` [3][lab 12]. É a que usamos.

**De tabela.** Todo comando pega uma, quase sempre fraca. Só a mais forte, `ACCESS EXCLUSIVE`, impede um `SELECT`; muitas formas de `ALTER TABLE` a usam [3]. O efeito surpreende [lab 05, saída resumida]:

```text
A | SELECT count(*) FROM conta            (numa transação que ficou aberta)
B | ALTER TABLE conta ADD COLUMN obs text ... ESPERANDO
C | SELECT count(*) FROM conta            ... ESPERANDO
quem espera quem: B espera A; C espera B
```

C só queria ler, e A também. Mas C entrou na fila **atrás** de B. Uma migração rápida, presa por uma leitura esquecida, congela a tabela. Na migração, use `SET lock_timeout`, que desiste depois de um tempo [19].

**Consultivas** (*advisory*). Uma trava com o número que você inventar: "ninguém mexe na agenda 42". O banco não sabe o que ela protege; só funciona se todo programa a pedir. Há a de **sessão** (vale até soltar ou desconectar) e a de **transação** (solta sozinha no fim) [3].

**`SKIP LOCKED`.** Faz a busca pular as linhas travadas. A documentação avisa que isso dá uma visão incompleta e indica o uso em filas com vários consumidores [17].

**Impasse** (*deadlock*). A segura a linha 1 e quer a 2; B segura a 2 e quer a 1. Nenhum anda. O PostgreSQL espera `deadlock_timeout` (1 segundo, por padrão) antes de procurar o ciclo [18], e derruba um dos dois, sem prometer qual [3]. A melhor defesa é todo mundo travar na mesma ordem, por exemplo sempre do menor id para o maior [3].

### 3.7 Otimista e pessimista

- **Pessimista:** "vai dar conflito". Trava antes, os outros esperam.
- **Otimista:** "não deve dar". Trabalha sem travar e confere no fim; quem perdeu refaz [29].

O `SERIALIZABLE` do PostgreSQL está do lado otimista. A versão caseira é a **coluna de versão**: lê `versao = 7` e grava com `... SET versao = 8 WHERE id = 1 AND versao = 7`. Se alterou 0 linhas, alguém passou na frente.

Ela serve quando alguém abre um formulário, vai almoçar e salva depois. Não dá para segurar uma transação durante um almoço.

### 3.8 Restrições: a regra mora no banco

Para a reserva dupla não há linha a travar, mas há um índice por onde todos passam. É nele que as restrições se encontram.

- **Única** (`UNIQUE`): dois valores iguais não convivem. Se o outro ainda não confirmou, o segundo espera para saber [lab 03].
- **De exclusão** (`EXCLUDE`): generaliza a única. Você lista comparações, e duas linhas não podem dar verdadeiro em *todas*. "Mesmo corretor" e "horários que se cruzam", por exemplo [15].
- **Escrita condicional**: `UPDATE ... WHERE estado = 'livre'` ou `INSERT ... ON CONFLICT DO NOTHING` ("se bater numa restrição, não faça nada"). A checagem e a gravação viram um comando só.

## 4. Código

Os trechos abaixo são resumos; o código completo e executável está em [`codigo/13/`](codigo/13/).

### 4.1 A reserva dupla, quebrada

```sql
-- os dois fazem isto, cada um na sua conexão (Bruno troca o nome)
BEGIN;
SELECT count(*) FROM visita
 WHERE corretor_id = 1 AND status = 'marcada'
   AND inicio < '2027-03-01 11:00' AND fim > '2027-03-01 10:00';   -- 0? então pode
INSERT INTO visita (corretor_id, cliente, inicio, fim)
VALUES (1, 'Ana', '2027-03-01 10:00', '2027-03-01 11:00');
COMMIT;
```

```text
=== QUEBRADO 1: checar e gravar, READ COMMITTED        [lab 03, saída resumida]
  Ana   | SELECT ...  -> [(0,)]
  Bruno | SELECT ...  -> [(0,)]
  Ana   | INSERT ...  -> INSERT 0 1
  Bruno | INSERT ...  -> INSERT 0 1
  Ana   | COMMIT      -> COMMIT
  Bruno | COMMIT      -> COMMIT
  NO BANCO: [('Ana', '10:00:00', '11:00:00'), ('Bruno', '10:00:00', '11:00:00')]
```

**A transação estava lá, e não adiantou.** `BEGIN`/`COMMIT` dá atomicidade; não faz ninguém esperar. Três consertos que parecem bons também falharam:

- **Subir para `REPEATABLE READ`.** Cada um olha a sua foto e grava a sua linha. É escrita torta [lab 03, quebrado 2].
- **Travar a linha de Carla, mas em `REPEATABLE READ`.** Bruno espera a vez, entra e checa... na foto tirada **antes** da espera. Vê zero visitas e grava [lab 03, quebrado 3]. A documentação avisa: com trava explícita, use `READ COMMITTED`, ou consiga a trava antes da primeira consulta [14]. `SELECT ... FOR NO KEY UPDATE` já é uma consulta.
- **Índice único em (corretor, início).** Bruno pede 10h30 em vez de 10h, e as visitas se cruzam [lab 03, quebrado 4].

### 4.2 Seis consertos

**1. `SERIALIZABLE`.** O mesmo código, com `BEGIN ISOLATION LEVEL SERIALIZABLE`:

```text
  Bruno | COMMIT -> ERRO 40001: could not serialize access due to read/write dependencies...
```

O erro veio no `COMMIT`, depois de tudo parecer certo. É preciso refazer (seção 4.3).

**2. Travar uma linha que existe.** Não há visita para travar, mas há Carla:

```sql
BEGIN;                                             -- READ COMMITTED, de propósito
SELECT id FROM corretor WHERE id = 1 FOR NO KEY UPDATE;   -- Bruno para aqui até Ana confirmar
SELECT count(*) FROM visita                               -- foto nova: Bruno vê 1 e desiste
 WHERE corretor_id = 1 AND status = 'marcada'
   AND inicio < '2027-03-01 11:00' AND fim > '2027-03-01 10:00';
```

**3. Trava consultiva.** Igual, quando não há linha natural: `SELECT pg_advisory_xact_lock(hashtextextended('corretor:1', 0));`. A trava pede um número; `hashtextextended` transforma o texto num.

**4. Restrição de exclusão.** A regra vira parte da tabela:

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;
ALTER TABLE visita ADD CONSTRAINT visita_sem_sobreposicao
  EXCLUDE USING gist (corretor_id WITH =, tstzrange(inicio, fim) WITH &&)
  WHERE (status = 'marcada');
```

Traduzindo: entre visitas marcadas, duas não podem ter o mesmo corretor (`=`) **e** horários que se cruzam (`&&`). `tstzrange(inicio, fim)` junta os dois horários num intervalo. `gist` é um tipo de índice que sabe procurar cruzamentos, e a extensão `btree_gist` o ensina a comparar também o corretor [15].

Saída resumida [lab 03]:

```text
  Ana   | INSERT ... 10:00–11:00 -> INSERT 0 1
  Bruno | INSERT ... 10:30–11:30 -> ... ESPERANDO
  Ana   | COMMIT                 -> COMMIT
  Bruno |   (destravou) -> ERRO 23P01: conflicting key value violates exclusion constraint
```

Na prática, grave com `INSERT ... ON CONFLICT DO NOTHING`, que também vale para exclusão [16], e olhe se inseriu 1 linha ou 0. Não é só estética: dois `INSERT` comuns simultâneos podem se enxergar, esperar um pelo outro e cair em impasse. O código-fonte do PostgreSQL descreve isso e diz que o `ON CONFLICT` foi desenhado para evitá-lo: quem tem o XID maior recua [22]. Na seção 7.2 você verá o estrago.

**5. Índice único**, se os horários são fixos (só 10h, 11h, 12h). Mais simples, erro `23505`.

**6. Escrita condicional**, se as vagas já existem como linhas:

```sql
UPDATE vaga SET cliente = 'Bruno'
 WHERE corretor_id = 1 AND inicio = '2027-03-01 10:00' AND cliente IS NULL;
-- UPDATE 1 = consegui; UPDATE 0 = alguém chegou antes
```

Os consertos 4 e 5 valem para todo caminho, até o programa que ainda não foi escrito. Os consertos 1, 2 e 3 dependem de **todo** código lembrar.

### 4.3 Refazer do jeito certo

Todo erro do PostgreSQL traz um código de cinco caracteres, o **SQLSTATE**. Nunca decida pelo texto da mensagem, que varia [13].

| Código | O que houve | O que fazer |
|---|---|---|
| `40001` | Falha de serialização | Refazer a transação [13] |
| `40P01` | Impasse | Em geral, refazer [13] |
| `23505` / `23P01` | Única / exclusão violada | Em geral é resposta de negócio: "horário ocupado". Refazer só quando o valor foi gerado pelo programa [13] |

```python
def em_transacao(conn, fn, nivel="SERIALIZABLE", tentativas=50):
    for n in range(tentativas):
        cur = conn.cursor()
        try:
            cur.execute("BEGIN ISOLATION LEVEL " + nivel)
            r = fn(cur)
            cur.execute("COMMIT")             # o erro 40001 também pode aparecer AQUI
            return r, n
        except psycopg2.Error as e:
            if conn.closed:                   # a conexão caiu: um ROLLBACK agora esconderia o erro de verdade
                raise
            cur.execute("ROLLBACK")
            if e.pgcode not in {"40001", "40P01"} or n == tentativas - 1:
                raise
            time.sleep(random.uniform(0, min(0.1, 0.002 * 2 ** n)))
```

Regras embutidas aí:

- Refaz-se **a transação inteira**, inclusive a leitura e a decisão. É por isso que o banco não refaz sozinho: ele não conhece o seu código [13].
- A espera é **sorteada**, para que os dois não batam juntos outra vez (escolha nossa).
- Nada de e-mail, cobrança ou WhatsApp dentro de `fn`: seria repetido a cada tentativa.
- Se a conexão cai **durante o `COMMIT`**, você não sabe se ele valeu. É o "não sei" da seção 5.1.
- As 50 tentativas servem ao experimento. Numa tela, 3 a 5 e uma mensagem honesta (opinião nossa).

Oito threads tirando R$ 1 da mesma conta, 50 vezes cada. Começa em 1.000; o certo é terminar em 600 [lab 10]:

```text
ler, calcular, gravar    saldo final  932 (ERRADO), 0 tentativas refeitas
serializable + refazer   saldo final  600 (certo), 43 tentativas refeitas
UPDATE relativo          saldo final  600 (certo), 0 tentativas refeitas
coluna de versão         saldo final  600 (certo), 98 tentativas refeitas
```

O primeiro perdeu 332 saques sem um único erro no log. O terceiro é uma linha de SQL: `saldo = saldo - 1`.

### 4.4 Fila de tarefas

```sql
UPDATE tarefa SET estado = 'fazendo'
 WHERE id = (SELECT id FROM tarefa WHERE estado = 'pendente'
              ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED)
RETURNING id;
```

Dois operários rodando juntos pegaram as tarefas 1 e 2, sem esperar. O que fez `ROLLBACK` devolveu a sua automaticamente [lab 05].

## 5. Arquitetura

### 5.1 A transação acaba na borda do banco

Para segurar o horário, Ana paga um sinal de R$ 100 num **gateway** (o serviço externo que cobra o cartão). Em 1981, Gray chamou de "reais" as ações que não dá para desfazer, como o caixa eletrônico soltar dinheiro [28]. Cobrar um cartão é parecido: `ROLLBACK` não devolve.

O pior caso não é o erro; é o **não sei**. A resposta se perdeu: cobrou ou não?

Simulamos um gateway que cobra e perde a primeira resposta [lab 07, saída resumida]:

```text
dentro da transação, sem chave:   tentativa 1 falhou; no banco: []
dentro da transação, sem chave:   tentativa 2 ok -> cliente pagou 2x

intenção + chave de idempotência: tentativa 1 falhou; no banco: [('pendente',)]
intenção + chave de idempotência: tentativa 2 ok -> cliente pagou 1x
```

O desenho que funcionou tem duas transações curtas e a chamada **entre** elas:

```mermaid
sequenceDiagram
    participant A as Nossa API
    participant B as Banco
    participant G as Gateway
    A->>B: transação 1: grava sinal "pendente" com uma chave
    B-->>A: COMMIT
    A->>G: cobrar R$ 100 (Idempotency-Key: a chave)
    G--xA: a resposta se perde
    Note over A,B: nada se perdeu: a linha "pendente" prova a intenção
    A->>G: cobrar R$ 100 (MESMA chave)
    G-->>A: já cobrei, aqui está o resultado
    A->>B: transação 2: "pago", só se ainda estiver "pendente"
    B-->>A: COMMIT
```

- **Idempotência** é poder repetir sem repetir o efeito. A **chave de idempotência** é um identificador da operação que vai igual em toda tentativa. A Stripe, por exemplo, devolve a resposta guardada quando a chave se repete, e recusa se os dados mudaram. Na API v1, as chaves podem ser descartadas depois de 24 horas [43]: refazer dois dias depois já não é seguro.
- **A chave nasce e é gravada antes da chamada.** Gerada na hora da chamada, cada tentativa teria a sua.
- **Quem não oferece chave** exige consulta: antes de repetir, pergunte "existe cobrança da visita 7?".
- Chamada externa com transação aberta segura travas e conexão pelo tempo da rede. É a pior combinação.

Avisar outro sistema de forma confiável pede a caixa de saída (*outbox*); vários passos com desfazimento, a saga. As duas estão no capítulo 25.

### 5.2 O pool de conexões muda as regras

Uma **conexão** é a linha aberta entre o programa e o banco. Cada uma custa um processo no servidor [42b], então quase todo sistema usa um **pool**: poucas conexões, emprestadas a muitos clientes. A diferença está em quando você devolve [40]:

- **Modo sessão:** você fica com ela até desligar. Tudo funciona.
- **Modo transação:** você a devolve a cada `COMMIT`. Atende mais gente, mas **a sua próxima transação pode cair em outra conexão**.

```mermaid
flowchart LR
    A[Cliente A] -->|1ª transação| C1[Conexão 1]
    A -->|2ª transação| C2[Conexão 2]
    B[Cliente B] -->|depois de A| C1
```

Pense num guarda-volumes em que o armário muda a cada visita: o que você deixou na **conexão** fica para o próximo. Reproduzimos o modo transação com um pool de brinquedo [lab 08]:

| O que se deixa na conexão | O que aconteceu | Use no lugar |
|---|---|---|
| Uma configuração: `SET app.org = 'A'` | Outro cliente leu `'A'`. Se isso decide permissão, é **vazamento entre clientes** | `SET LOCAL`, que morre no `COMMIT` |
| Uma trava consultiva de sessão | O pedido de soltar caiu em outra conexão; a trava ficou presa | `pg_advisory_xact_lock` |

A documentação lista outros que não testamos, todos incompatíveis com o **modo transação** [40]: tabelas temporárias que sobrevivem ao `COMMIT`; `LISTEN` (ficar ouvindo avisos que outra conexão manda com `NOTIFY`); e `PREPARE` (o **comando preparado**, um SQL que o banco analisa uma vez e reusa). Nesses casos, use conexão direta ou modo sessão.

No Supabase, a porta **5432** é conexão direta ou modo sessão, e a **6543** é modo transação [41].

### 5.3 PostgREST: cada pedido é uma transação

Os componentes de base da NoctusAI falam com o banco por um cliente PostgREST (por exemplo, `seed/lib/backend/noctusai_lib/domain/event_store/port.py`). O **PostgREST** é um servidor que transforma chamadas HTTP em SQL. A regra dele: **cada requisição é uma transação**, em `READ COMMITTED` por padrão [42a].

```python
# não executado: exige um servidor PostgREST
livre = db.table("visita").select("id").eq("corretor_id", 1).execute()   # transação 1: acabou
if not livre.data:
    db.table("visita").insert(visita).execute()                           # transação 2
    db.table("visita_evento").insert(evento).execute()                    # transação 3
```

Não existe `BEGIN` que abrace as três. Entre elas cabem outra pessoa, uma queda e um deploy. E trava não ajuda: acaba com a requisição.

A saída é uma **RPC** (*remote procedure call*): uma função guardada no banco, chamada por `.rpc(...)`. Uma chamada, uma transação, com tudo dentro. O arquivo `09_rpc.sql` traz `marcar_visita`:

```sql
-- trecho; completo em 09_rpc.sql
insert into visita_rpc (chave, corretor_id, cliente, inicio, fim)
values (p_chave, p_corretor, p_cliente, p_ini, p_fim)
on conflict do nothing returning id into v_id;       -- chave repetida OU horário ocupado
```

Resultado de quatro chamadas [lab 09, saída resumida]:

```text
{"id": 1, "status": "marcada"}       <- primeira vez
{"id": 1, "status": "repetida"}      <- a rede falhou e o cliente repetiu
{"status": "ocupado"}                <- Bruno, 10h30
{"status": "chave_reusada"}          <- mesma chave, pedido diferente
```

Três detalhes para revisar em qualquer RPC:

- **Permissão.** Função nova no PostgreSQL nasce executável por **qualquer um** (`PUBLIC`) [50]. No Supabase, isso inclui o papel do visitante sem login, `anon` [51]. Feche e abra só para quem precisa; tire de `public` e também de `anon` e `authenticated` (quem fez login) [51]:

  ```sql
  -- testado só o "from public"; os papéis do Supabase não existem no laboratório [lab 09]
  revoke execute on function marcar_visita(text, int, text, timestamptz, timestamptz) from public, anon, authenticated;
  grant execute on function marcar_visita(text, int, text, timestamptz, timestamptz) to service_role;
  ```

- **Volatilidade.** Numa função `VOLATILE` (o padrão), cada comando interno tira uma foto nova; numa `STABLE`, todos usam a foto de quem chamou [20]. "Travar e depois checar" só funciona na primeira.
- **Erro 40001.** O PostgREST o devolve como HTTP 500 [42c]. Quem chama precisa olhar o código no corpo da resposta, ou tratará "tente de novo" como pane.

## 6. Tecnologias e frameworks comparados

| Banco | Nível padrão | Como faz | Cuidado |
|---|---|---|---|
| PostgreSQL | `READ COMMITTED` [1] | Versões na própria tabela | Vacuum |
| MySQL (InnoDB) | `REPEATABLE READ` [44] | Foto na primeira leitura; leituras com trava também trancam os intervalos entre linhas do índice [44] | Deixou passar atualização perdida nos testes do Hermitage [36] |
| SQL Server | `READ COMMITTED` [45] | Com travas: leitor espera escritor. No Azure SQL, o padrão já usa versões [45] | O comportamento muda com uma opção do banco, `READ_COMMITTED_SNAPSHOT` |
| Oracle | `READ COMMITTED` [46] | Guarda à parte os dados para reconstruir a versão antiga (o *undo*) [46] | O `SERIALIZABLE` dele é, nos testes, *snapshot isolation* [33][36] |
| MongoDB | Um documento é atômico [47] | Transação entre vários existe, com custo maior | A documentação pede bom modelo antes de transação [47] |
| SQLite | Serializável [48] | **Um escritor por vez** [48] | Disputa, se muitos escrevem |
| CockroachDB | `SERIALIZABLE` [35] | Versões replicadas entre máquinas | Pode exigir que o cliente refaça [35] |

Moral da tabela: **confie no teste, não no nome.** O Hermitage, um conjunto de testes aberto, achou níveis de mesmo nome com comportamentos diferentes [36]. O nosso `02_anomalias.py` é um teste desse tipo.

## 7. Otimização e números

### 7.1 Quanto custa confirmar

Mil linhas, uma conexão, no macOS [lab 06, `python 06_durabilidade.py custo`]:

| Configuração | Linhas/s | Por transação |
|---|---|---|
| Padrão do macOS (`open_datasync`), 1 linha por `COMMIT` | 5.575 | 0,18 ms |
| `fsync_writethrough`, 1 linha por `COMMIT` | 386 | 2,59 ms |
| `fsync_writethrough`, 100 linhas por `COMMIT` | 23.740 | 4,21 ms |
| `synchronous_commit = off`, 1 linha por `COMMIT` | 29.294 | 0,03 ms |

Uma rodada só; noutra, os valores variaram até cerca de duas vezes.

- **O primeiro número engana.** No macOS, só o `fsync_writethrough` impede o cache de escrita do disco [6]. O padrão foi 14 vezes mais rápido porque não espera a mesma coisa. Em outro sistema o script pula essa linha.
- **Juntar em lote rendeu 61 vezes.** O preço: se uma linha falhar, caem as cem.
- **`synchronous_commit = off`** responde antes de o WAL chegar ao disco. Numa queda, perdem-se as últimas transações, até três vezes o `wal_writer_delay`. É **perda, não corrupção** [5].
- **`fsync = off`** é outra coisa: pode corromper o banco inteiro [5]. Não há caso para ele com dados que importam (opinião nossa).

**`synchronous_commit` vale por transação ou sessão, nunca por tabela.** O que conta é o valor na hora do `COMMIT` [52]. Pelo PostgREST, onde você não escreve o `COMMIT`, ponha dentro da RPC: `perform set_config('synchronous_commit', 'off', true);`. O `true` faz valer até o fim da transação. Cuidado com o atalho que parece certo: declarar a função com `SET synchronous_commit = off` **não adianta**, porque a configuração volta ao normal quando a função termina, antes do `COMMIT` [50][lab 09].

### 7.2 Os consertos sob disputa

1.600 pedidos, 16 processos, mediana de 3 rodadas. Cada pedido tem um **gêmeo** que disputa o mesmo horário, e há 5 ms de trabalho simulado dentro da transação. É um cenário cruel de propósito [lab 04].

| Estratégia | 100 corretores: pedidos/s [mín–máx] | p95 | 1 corretor: pedidos/s [mín–máx] | p95 | Visitas duplas |
|---|---|---|---|---|---|
| Quebrada (`READ COMMITTED`) | 1.939 [1.759–1.955] | 12 ms | 1.936 [1.791–2.013] | 13 ms | **496 e 449** |
| Quebrada (`REPEATABLE READ`) | 1.948 [1.598–1.991] | 9 ms | 2.016 [2.007–2.090] | 9 ms | **481 e 442** |
| `SERIALIZABLE` + refazer | 450 [450–459] | 144 ms | 357 [300–385] | 204 ms | 0 |
| Trava de linha | 1.694 [1.519–1.817] | 16 ms | 117 [110–129] | 187 ms | 0 |
| Trava consultiva | 1.633 [1.618–2.004] | 16 ms | 119 [117–122] | 178 ms | 0 |
| Exclusão, `INSERT` comum | 932 [874–1.549] | 17 ms | 944 [147–1.486] | 15 ms | 0 |
| Exclusão, `ON CONFLICT DO NOTHING` | 1.820 [1.803–1.861] | 14 ms | 1.980 [1.832–1.982] | 10 ms | 0 |

(**p95** é o tempo que 95% dos pedidos não ultrapassam. "Visitas duplas" conta pares sobrepostos: 100 corretores e 1 corretor.)

Como ler:

- **A versão quebrada é rápida.** Velocidade não denuncia o defeito; só a contagem de duplas denuncia.
- **As travas dependem de onde está a disputa.** Com 100 corretores, quase de graça. Com um só, viram fila: se cada pedido segura a trava por uns 8 ms, cabem cerca de 120 por segundo. Mais servidores não mudam isso; encurtar a transação muda.
- **O `SERIALIZABLE` pagou em refações** (1.948 e 1.778 para 1.600 pedidos), mas com um corretor só **foi três vezes mais rápido que as travas**. Nossa explicação: ele deixa todos trabalharem juntos durante os 5 ms e descarta quem colidiu; a trava obriga a esperar os 5 ms dos outros. Desperdiçar trabalho saiu mais barato que ficar parado. Com transação quase instantânea a conta pode se inverter; não medimos.
- **A exclusão com `INSERT` comum oscila muito** (147 a 1.486), porque cada impasse custa perto de 1 segundo até ser detectado.
- **A exclusão com `ON CONFLICT` venceu**, com uma ressalva: nela a pausa vem *antes* do `INSERT`, sem trava na mão. É uma vantagem real (decide no último instante), mas some se o trabalho precisar vir depois da gravação.

Limites: a máquina estava ocupada, banco e clientes dividiam 8 núcleos e a pausa é artificial. A exclusão com `INSERT` comum teve só 3 tentativas por pedido, contra 50 das outras, porque com 50 a rodada não terminava. A mediana de pedidos que desistiram foi zero em todas. Use as **proporções**, não os valores.

O artigo do SSI mostra um quadro mais favorável: no DBT-2++, com os dados em memória, o `SERIALIZABLE` ficou 5% mais lento que o *snapshot isolation* (não que o `READ COMMITTED`), e menos de 0,25% das transações falharam [33]. Lá os conflitos são raros; aqui, cada pedido tem um gêmeo que colide. **A pergunta que decide é: com que frequência colidem?** A seção 9 parte dela.

### 7.3 Regras que saem daí

1. **Transação curta.** Faça a conta e a chamada de rede antes do `BEGIN` ou depois do `COMMIT`.
2. **Trave pouco e tarde:** a agenda de uma corretora, não a da imobiliária, e perto da gravação.
3. **Ponha limites de tempo:** `lock_timeout`, `statement_timeout` e `idle_in_transaction_session_timeout`. No PostgreSQL, os três vêm desligados [19].

## 8. O que dá errado

| Sintoma | Causa | Correção |
|---|---|---|
| "Às vezes duplica", nunca no teste | Checar e gravar em passos separados | Restrição no banco; senão, trava (4.2) |
| Saldo errado, log limpo | Ler, calcular no programa, gravar | `SET saldo = saldo - x`, ou versão (4.3) |
| `deadlock detected` de vez em quando | Ordem de travas diferente | Ordenar por id; refazer no 40P01 (3.6) |
| Site congela durante uma migração | `ALTER TABLE` na fila atrás de uma transação aberta | `lock_timeout` e tentar de novo (3.6) |
| Tabela pequena ocupa gigabytes | Transação que gravou, ou em `REPEATABLE READ`, esquecida aberta | Achar com `13_conferir.sql`; ligar `idle_in_transaction_session_timeout` (3.4) |
| Cobrança em dobro | Timeout tratado como "não cobrou" | Intenção gravada e chave (5.1) |

Dois casos públicos mostram a escala:

- **ACIDRain (2017).** Pesquisadores de Stanford analisaram 12 sistemas de loja virtual, usados em mais de 2 milhões de sites, e confirmaram 22 ataques: gastar o mesmo vale-presente várias vezes, corromper estoque. O truque era só disparar pedidos juntos. O nosso "ler, conferir, gravar" está entre os exemplos, e continua vulnerável com `BEGIN`/`COMMIT` em volta [37]. Corrida não é só azar; é **falha de segurança**.
- **O susto do fsync (2018).** Descobriu-se que, no Linux, um erro de gravação podia se perder, ou ser informado uma vez só: repetir o `fsync` podia responder "ok" com o dado perdido. O PostgreSQL passou a parar de propósito quando o `fsync` falha [38].

Corrida depende de tempo, e qualquer atraso pode escondê-la. Por isso o teste precisa **forçar** a intercalação, como faz a classe `Sessao` em `comum.py`.

## 9. Como decidir

Quando uma IA propuser uma solução, ache-a aqui, veja o que ela trocou e peça outra se a sua prioridade for diferente. As colunas de custo e equipe são avaliação nossa; o resto vem das seções anteriores.

### 9.1 As opções

| Opção | Ganha | Perde | Custo | Equipe e operação |
|---|---|---|---|---|
| **Nada** (checar e gravar) | Código mínimo | Quebra sob disputa, em silêncio | Zero hoje; depois, corrigir dados e acalmar clientes | Nada a saber; difícil de descobrir |
| **Restrição** | Vale para todo caminho, até os futuros | Só regras que cabem num índice | Uma migração; um índice a mais em cada gravação | Tratar 23505 e 23P01; limpar dados errados antes de criar |
| **Escrita condicional** | Rápida, sem refazer | Só quando a decisão cabe no `WHERE` | Quase zero | Conferir quantas linhas mudaram |
| **Trava** | Qualquer regra; ninguém refaz | Fila; todo código tem de pedir | Baixo; alto se a transação for longa | Ordem de travas; vigiar esperas |
| **Coluna de versão** | Edição longa por pessoas | Quem perde recarrega a tela | Uma coluna e uma tela de conflito | Pouca |
| **`SERIALIZABLE`** | Qualquer regra, sem pensar em cada corrida | Trabalho refeito sob disputa | Um laço de nova tentativa em todo chamador; mais processador | Medir a taxa de 40001 |
| **`synchronous_commit = off`** | Escrita muito mais rápida | Os últimos instantes, numa queda | Uma linha; pode evitar um servidor maior | Saber o que pode sumir |

### 9.2 Primeira pergunta: com que frequência colidem?

Colidir é duas transações mexerem **no mesmo ponto** (a mesma agenda) **ao mesmo tempo**.

| Colisões | Exemplo | O que pesa | Boas escolhas |
|---|---|---|---|
| Raras | Cada cliente mexe no seu cadastro | Quase nada: até o `SERIALIZABLE` custa pouco (5% em memória, no artigo [33]) | A mais simples de manter |
| Muitas, espalhadas | 100 corretores, cada um com a sua agenda | O tamanho da trava | Restrição; trava por corretor (1.694/s, contra 1.939 sem proteção) |
| Muitas, no mesmo ponto | Um lançamento disputado | Quanto tempo a transação segura o ponto | Restrição ou escrita condicional (a exclusão fez 1.980/s). Se não couberem, encurte a transação e meça: `SERIALIZABLE` fez 357/s e as travas, 118 |

Para estimar, divida a duração da transação pelo intervalo médio entre pedidos no mesmo ponto. Um pedido por minuto e transação de 10 ms dão cerca de 1 colisão em 6.000. A conta supõe pedidos independentes; um anúncio que leva todos a clicar juntos a invalida. **Raro não quer dizer aceitável:** frequência escolhe o conserto mais barato, não se conserta ou não.

### 9.3 A ordem em que tentamos

```mermaid
flowchart TD
    I[Duas pessoas ao mesmo tempo podem quebrar uma regra?] -->|não| N[READ COMMITTED e pronto]
    I -->|sim| A{A regra é: não pode haver dois, ou não podem se cruzar?}
    A -->|sim| R[Restrição única ou de exclusão]
    A -->|não| B{A decisão cabe no WHERE de um comando?}
    B -->|sim| C[Escrita condicional]
    B -->|não| D{Há uma pessoa pensando no meio?}
    D -->|sim| V[Coluna de versão]
    D -->|não| E{Todos os chamadores sabem refazer no 40001?}
    E -->|não| T[Trava, em transação curta]
    E -->|sim| S[SERIALIZABLE, ou trava: meça as duas]
```

Para Ana e Bruno: exclusão. Para o saldo: escrita condicional. Para o plantão: trava na linha da equipe, ou `SERIALIZABLE`. Entre as duas últimas, preferimos a trava por ser mais previsível e não exigir laço em cada chamador. **É gosto nosso, não resultado do teste**, que favoreceu o `SERIALIZABLE` no ponto disputado.

### 9.4 Qual prioridade muda a resposta

| Se o que mais importa é... | Então | Você está aceitando |
|---|---|---|
| **Nunca errar** (dinheiro, agenda) | Restrição; trava ou `SERIALIZABLE` para o resto; confirmação síncrona | Mais espera, mais erros a tratar |
| **Velocidade de escrita** (cliques, telemetria) | `synchronous_commit = off` **nas transações que gravam só isso**; lotes | Perder os últimos instantes numa queda |
| **Resposta rápida sob disputa** | Escrita condicional ou exclusão | Dizer "não" na hora a muita gente |
| **Custo baixo, time pequeno** | Restrições e um padrão só | Menos ajuste fino |
| **Protótipo hoje** | Checar e gravar, **com a dívida escrita** | Duplicatas, se forem baratas de corrigir |

"Quero desempenho acima de confiabilidade **no registro de cliques**" é um bom pedido. "Deixa o banco mais rápido" não é: alguém vai escolher o que sacrificar por você.

### 9.5 Perguntas para fazer à IA

| Pergunte | Resposta boa | Sinal de alerta |
|---|---|---|
| "E se dois pedidos chegarem no mesmo milissegundo?" | Nomeia a anomalia e o que a impede | "Está dentro de uma transação" |
| "Quem garante a regra, o banco ou o código?" | Mostra a restrição, ou explica por que não cabe | Um `if` depois de um `select` |
| "Quantas transações tem este fluxo?" | Conta as requisições ao PostgREST | Três `.execute()` chamados de "uma operação" |
| "E se a chamada externa der timeout?" | Intenção antes, chave, estado "não sei" | "O `except` faz rollback" |
| "Quem pode executar esta função?" | Mostra o `revoke` e o `grant` | "Ninguém sabe o nome dela" |
| "Mostre um teste com duas conexões que falha sem o conserto." | Teste que intercala de verdade | Teste com banco de mentira |

### 9.6 Confira você mesmo

Não é preciso acreditar. O arquivo `13_conferir.sql` faz quatro perguntas ao banco, só de leitura. São estas; num banco seu, troque `visita` pela tabela.

```sql
-- 1) "Criei a restrição." Aparece na lista?
SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid = 'visita'::regclass;
-- 2) "Não há transação presa." Alguma aberta há minutos, com xid ou xmin preenchido?
SELECT pid, state, now() - xact_start AS aberta_ha, backend_xid, backend_xmin
  FROM pg_stat_activity WHERE xact_start IS NOT NULL ORDER BY xact_start;
-- 3) "Não dá impasse." O número cresceu desde ontem?
SELECT deadlocks FROM pg_stat_database WHERE datname = current_database();
-- 4) "Está lento por outro motivo." Alguém espera por alguém, agora?
SELECT pid, pg_blocking_pids(pid), query FROM pg_stat_activity WHERE cardinality(pg_blocking_pids(pid)) > 0;
```

A primeira não mostra índices únicos criados sem restrição; a do arquivo mostra.

### 9.7 Um exemplo inteiro

**A IA propõe:** "Para evitar reserva dupla, consulto a agenda e só insiro se estiver livre. Está tudo numa transação."

**Você pergunta:** "E se Ana e Bruno clicarem no mesmo milissegundo? Quem garante, o banco ou o código?"

**Resposta fraca:** "A transação garante. E é muito raro acontecer."

Por que é fraca: a transação dá tudo-ou-nada, e o "quebrado 1" duplicou dentro de uma. "Raro" não é proteção. E, se o acesso é por PostgREST, a consulta e a inserção nem estão na mesma transação.

**Você pede:** "Ponha a regra no banco: restrição de exclusão por corretor e horário, só para visitas marcadas. Grave com `ON CONFLICT DO NOTHING` e mostre 'horário ocupado' quando inserir zero. Quero um teste com duas conexões que falhe sem a restrição."

**Você confere:** roda o comando 1 da seção 9.6 e procura uma linha com `EXCLUDE USING gist`. Se não está lá, não foi feito.

## 10. Na NoctusAI

Tudo abaixo foi aberto no repositório. É leitura de código; não consultamos o banco de produção.

**O evento na mesma transação.** A regra da casa é registrar cada mudança de estado como um evento imutável, junto com a mudança (`KNOWLEDGE-BASE/CONTEXT/PATTERNS/architect/event-oriented-architecture.md`). Como o acesso é por PostgREST, isso vira RPC. O gerador `seed/lib/backend/noctusai_lib/domain/transition_log/sql.py` cria uma função que:

1. trava a linha com `FOR UPDATE`;
2. confere se o pedido é repetido, **depois** da trava;
3. compara o estado esperado com o atual (escrita condicional) e recusa com `stale_state`;
4. grava o estado e o evento.

É trava, idempotência, escrita condicional e atomicidade numa função só.

**Otimista, com refazer.** `seed/lib/backend/noctusai_lib/domain/event_store/sql.py` recebe a versão esperada e responde `conflict` se outra gravação passou na frente. O laço em `event_store/execute.py` recarrega e **decide de novo**, em vez de regravar a decisão velha.

**A foto usada de propósito.** O mesmo `event_store/sql.py` só entrega eventos de transações já encerradas, comparando com `pg_snapshot_xmin`. Sem isso, uma transação que pegou um número cedo e confirmou tarde seria pulada por quem lê em ordem.

**Trava consultiva de transação.** `products/core/backend/migrations/093_credit_wallets.sql` (`credit_apply_entry`) serializa os lançamentos da carteira de cada organização; índices únicos impedem cobrar duas vezes o mesmo uso. `114_spend_reservations.sql` faz igual para o teto de gasto, que é uma escrita torta clássica: todos leem a soma, cada um insere a sua linha.

**Fila com `SKIP LOCKED`.** `products/social-wiring/backend/migrations/121_jobs.sql` (`claim_next_job`) e a caixa de saída em `seed/lib/backend/noctusai_lib/domain/outbox/sql.py`. Ambas usam **prazo** (*lease*): a trava dura só a chamada, então a linha guarda até quando a tarefa é de quem pegou.

**A fronteira externa.** A mesma caixa de saída cuida de gravações em sistemas que não são nossos. A intenção é gravada primeiro, com uma chave que impede enfileirar duas vezes; um trabalho separado faz a chamada depois, fora dessa transação, com novas tentativas (`seed/lib/backend/noctusai_lib/domain/outbox/__init__.py`).

## 11. Laboratório

**Precisa de:** PostgreSQL 16 com as extensões padrão, com `initdb`, `pg_ctl` e `psql` no `PATH` (no macOS, o pacote `postgresql@16` do Homebrew; confira com `pg_ctl --version`), e Python 3. O banco é descartável e só aceita conexão local.

```bash
cd escola/estudos/arquitetura/codigo/13
python3 -m venv /tmp/cap13-venv
source /tmp/cap13-venv/bin/activate
pip install psycopg2-binary          # a biblioteca que liga o Python ao PostgreSQL
./cluster.sh subir
```

Os arquivos do banco ficam em `/tmp/cap13`; para mudar, defina `CAP13_DIR` (caminho curto). Em cada terminal novo, repita o `cd` e o `source`.

**Passo 1. Veja as versões.** `./cluster.sh psql -X -f 01_versoes.sql`. *Esperado:* três versões na página, uma no `SELECT`.

**Passo 2. Preveja antes de rodar.** Cubra a matriz da seção 3.5, escreva os 18 "sim/não" e rode `python 02_anomalias.py`. *Esperado:* a mesma matriz (o script mostra também o `READ UNCOMMITTED`).

**Passo 3. Quebre com as próprias mãos.** Rode `python 03_reserva_dupla.py`, que deixa as tabelas prontas e vazias. Abra dois terminais com `./cluster.sh psql`. No primeiro, você é Ana; pare antes do `INSERT`:

```sql
BEGIN;
SELECT count(*) FROM visita WHERE corretor_id = 1 AND status = 'marcada'
   AND inicio < '2027-03-01 11:00' AND fim > '2027-03-01 10:00';
INSERT INTO visita (corretor_id, cliente, inicio, fim) VALUES (1, 'Ana', '2027-03-01 10:00', '2027-03-01 11:00');
COMMIT;
```

No segundo, você é Bruno: o mesmo texto, com `'Bruno'`. Rode o `BEGIN` e o `SELECT` nos dois (ambos dão 0); só então o `INSERT` e o `COMMIT` em cada um. *Esperado:* `SELECT cliente, inicio FROM visita;` mostra os dois.

**Passo 4. Conserte e tente furar.**

```sql
DELETE FROM visita;
ALTER TABLE visita ADD CONSTRAINT visita_sem_sobreposicao
  EXCLUDE USING gist (corretor_id WITH =, tstzrange(inicio, fim) WITH &&) WHERE (status = 'marcada');
INSERT INTO corretor VALUES (2, 'Davi');
INSERT INTO visita (corretor_id, cliente, inicio, fim) VALUES (1, 'Ana', '2027-03-01 10:00', '2027-03-01 11:00');
-- 1: mesmo horário
INSERT INTO visita (corretor_id, cliente, inicio, fim) VALUES (1, 'Bruno', '2027-03-01 10:00', '2027-03-01 11:00');
-- 2: meia hora depois
INSERT INTO visita (corretor_id, cliente, inicio, fim) VALUES (1, 'Bruno', '2027-03-01 10:30', '2027-03-01 11:30');
-- 3: 11h em ponto
INSERT INTO visita (corretor_id, cliente, inicio, fim) VALUES (1, 'Bruno', '2027-03-01 11:00', '2027-03-01 12:00');
-- 4: outro corretor
INSERT INTO visita (corretor_id, cliente, inicio, fim) VALUES (2, 'Bruno', '2027-03-01 10:00', '2027-03-01 11:00');
-- 5: visita cancelada
INSERT INTO visita (corretor_id, cliente, inicio, fim, status) VALUES (1, 'Eva', '2027-03-01 10:00', '2027-03-01 11:00', 'cancelada');
```

*Esperado:* erro em 1 e 2; `INSERT 0 1` em 3, 4 e 5. O das 11h passa porque, por padrão, o intervalo inclui o início e exclui o fim [15].

**Passo 5. Confira como dono.** `./cluster.sh psql -X -f 13_conferir.sql`. *Esperado:* a primeira lista traz `visita_sem_sobreposicao`.

**Passo 6. Derrube.** `python 06_durabilidade.py queda`. *Esperado:* só a linha confirmada sobra. Depois, `python 06_durabilidade.py custo` mede a seção 7.1 na sua máquina.

**Passo 7. Explore.** Cada um ilustra uma seção: `python 05_travas.py` (3.6), `07_fronteira.py` (5.1), `08_pool.py` (5.2), `10_otimista.py` (4.3), `11_vacuum_aberta.py` (3.4), `12_chave_estrangeira.py` (3.6) e `./cluster.sh psql -X -f 09_rpc.sql` (5.3). A medição da seção 7.2, `python 04_medicao.py`, leva minutos e abre 16 processos: feche o resto antes, ou comece com `python 04_medicao.py 400 4 1`.

**Desafio.** Impeça também que **Ana** tenha duas visitas juntas, com corretores diferentes. *Dica:* uma segunda restrição de exclusão.

Ao terminar: `./cluster.sh apagar` e `rm -r /tmp/cap13-venv`.

## 12. Autoavaliação

Responda antes de abrir.

**1. "Está dentro de uma transação, então não duplica." O que está errado?**
<details><summary>Resposta</summary>Transação dá tudo-ou-nada. Isolamento vem em graus, e no padrão do PostgreSQL duas transações podem ler "livre" juntas e gravar as duas. O que impede é uma restrição, uma trava ou o nível serializável. (3.5, 4.1)</details>

**2. Por que `SELECT ... FOR UPDATE` nas visitas das 10h não resolve o caso de Ana e Bruno?**
<details><summary>Resposta</summary>Porque não existe nenhuma visita às 10h, e `FOR UPDATE` trava as linhas que encontrou. É o fantasma de 1976. Trave algo que exista (a corretora) ou use exclusão. (2, 3.8)</details>

**3. Em `READ COMMITTED`, duas conexões rodam este mesmo comando juntas, com saldo 100. Como termina?**
`UPDATE conta SET saldo = saldo - 80 WHERE id = 1 AND saldo >= 80`
<details><summary>Resposta</summary>Um grava (saldo 20). O outro espera, confere o `WHERE` de novo na versão nova, vê 20 e altera 0 linhas. Saldo final 20, desde que o programa olhe a contagem. (3.5)</details>

**4. O código trava a linha de Carla e checa a agenda. Alguém "melhora" para `REPEATABLE READ` e a duplicata volta. Por quê?**
<details><summary>Resposta</summary>A foto é tirada no primeiro comando, que é o próprio pedido da trava, antes da espera. Ao destravar, a checagem usa a foto velha. Nível mais alto não é sempre mais seguro. (4.1)</details>

**5. `synchronous_commit = off` pode corromper o banco?**
<details><summary>Resposta</summary>Não: pode perder as últimas transações, e o banco volta coerente. Quem pode corromper é `fsync = off`. (7.1)</details>

**6. O gateway deu timeout. Você marca a cobrança como "falhou"?**
<details><summary>Resposta</summary>Não. Timeout é "não sei". Mantenha "pendente" e repita com a mesma chave, ou consulte o gateway. (5.1)</details>

**7. Uma IA propõe `pg_advisory_lock(42)` e depois `pg_advisory_unlock(42)`, em duas chamadas pela biblioteca do Supabase. O que você responde?**
<details><summary>Resposta</summary>Trava de sessão atrás de pool: as chamadas podem cair em conexões diferentes, e a trava fica presa. Peça uma RPC só com `pg_advisory_xact_lock`. Se o trabalho dura mais que uma requisição, uma linha com prazo. (5.2, 5.3)</details>

**8. Qual a diferença entre receber 23P01 e 40001?**
<details><summary>Resposta</summary>23P01 é resposta: o horário está ocupado, e repetir dá no mesmo. 40001 é "não deu para decidir agora": refazer a transação inteira pode funcionar. (4.3)</details>

**9. Sua tabela tem 10 mil linhas e 5 GB. Primeira suspeita?**
<details><summary>Resposta</summary>Versões mortas que o vacuum não consegue recolher, talvez por uma transação aberta há muito tempo que gravou algo ou usa `REPEATABLE READ`. Um `BEGIN` ocioso, sozinho, não causa isso. Veja `backend_xid` e `backend_xmin` em `pg_stat_activity`. (3.4)</details>

**10. Quando "checar e gravar", sem proteção, é aceitável?**
<details><summary>Resposta</summary>Quando a duplicata é barata e reversível, e alguém decidiu isso por escrito. Um protótipo, sim. Dinheiro e agenda de cliente, não. (9.4)</details>

## 13. Ligação com o curso

Aulas da versão 1 (`escola/cursos/system-design/`) que este capítulo aprofunda:

| Aula | O que o capítulo acrescenta |
|---|---|
| 3.3 Transações e ACID na vida real | O mecanismo: WAL, recuperação, MVCC |
| 12.1 Concorrência e race conditions | Seis consertos para a mesma corrida, medidos |
| 12.2 Níveis de isolamento | A matriz executada; o caso em que subir o nível piora |
| 12.6 ACID vs BASE | O que cada letra garante de fato |
| 7.5 Idempotência | A fronteira entre a transação e o gateway |
| 15.6 Projeto: venda de ingressos | Números de disputa no mesmo recurso |

Continuam em outro lugar: índices (capítulo 12), replicação (16), outbox e saga (25; aulas 12.7 e 12.8), CAP e consenso (28).

## 14. Fontes

Todas consultadas em 07/12/2026. Os artigos longos foram lidos nos trechos que sustentam o texto, não de ponta a ponta.

| Nº | Autor ou organização | Título e endereço | O que sustenta |
|---|---|---|---|
| 1 | PostgreSQL | *Transaction Isolation* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/transaction-iso.html) | Níveis, fotos, reavaliação do `WHERE`, SSI |
| 2 | PostgreSQL | *Concurrency Control: Introduction* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/mvcc-intro.html) | MVCC: leitura e escrita não se bloqueiam |
| 3 | PostgreSQL | *Explicit Locking* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/explicit-locking.html) | Travas, impasse, travas consultivas |
| 4 | PostgreSQL | *Write-Ahead Logging* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/wal-intro.html) | Regra do WAL |
| 5 | PostgreSQL | *Asynchronous Commit* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/wal-async-commit.html) | Perda sem corrupção; `fsync = off` |
| 6 | PostgreSQL | *Reliability* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/wal-reliability.html) | Caches de disco; macOS e `fsync_writethrough` |
| 7 | PostgreSQL | *WAL Configuration* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/wal-configuration.html) | Checkpoint e recuperação |
| 8 | PostgreSQL | *Routine Vacuuming* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/routine-vacuuming.html) | Vacuum, congelamento, volta do XID |
| 9 | PostgreSQL | *Heap-Only Tuples* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/storage-hot.html) | Condições do HOT |
| 10 | PostgreSQL | *System Columns* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/ddl-system-columns.html) | `xmin` e `xmax` |
| 11 | PostgreSQL | *System Information Functions* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/functions-info.html) | Conteúdo de um snapshot |
| 12 | PostgreSQL | *Transactions and Identifiers* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/transaction-id.html) | XID, comando solto, registro de confirmação |
| 13 | PostgreSQL | *Serialization Failure Handling* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/mvcc-serialization-failure-handling.html) | O que refazer e como |
| 14 | PostgreSQL | *Data Consistency Checks at the Application Level* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/applevel-consistency.html) | Trava explícita e `REPEATABLE READ` |
| 15 | PostgreSQL | *Range Types* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/rangetypes.html) | Exclusão por intervalo; complementado por [CREATE TABLE](https://www.postgresql.org/docs/16/sql-createtable.html) |
| 16 | PostgreSQL | *INSERT* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/sql-insert.html) | `ON CONFLICT` em única e exclusão |
| 17 | PostgreSQL | *SELECT* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/sql-select.html) | `SKIP LOCKED` |
| 18 | PostgreSQL | *Lock Management* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/runtime-config-locks.html) | `deadlock_timeout` |
| 19 | PostgreSQL | *Client Connection Defaults* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/runtime-config-client.html) | Limites de tempo; transação aberta e vacuum |
| 20 | PostgreSQL | *Function Volatility Categories* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/xfunc-volatility.html) | Fotos dentro de funções |
| 22 | PostgreSQL | Código-fonte, `execIndexing.c`, versão 16: [abrir](https://raw.githubusercontent.com/postgres/postgres/REL_16_STABLE/src/backend/executor/execIndexing.c) | Impasse na exclusão; por que `ON CONFLICT` o evita |
| 23a | PostgreSQL | Notas da versão 6.5 (09/06/1999): [abrir](https://www.postgresql.org/docs/release/6.5.0/) | Chegada do MVCC |
| 23b | PostgreSQL | Notas da versão 7.1 (13/04/2001): [abrir](https://www.postgresql.org/docs/release/7.1.0/) | Chegada do WAL |
| 23c | PostgreSQL | Notas da versão 9.1 (12/09/2011): [abrir](https://www.postgresql.org/docs/release/9.1.0/) | Serializável verdadeiro |
| 24 | IBM | *Sabre*: [abrir](https://www.ibm.com/history/sabre) | Números do Sabre |
| 26 | Eswaran, Gray, Lorie, Traiger | *The Notions of Consistency and Predicate Locks in a Database System*, CACM 19(11), 1976: [abrir](https://jimgray.azurewebsites.net/papers/On%20the%20Notions%20of%20Consistency%20and%20Predicate%20Locks%20in%20a%20Database%20System%20CACM.pdf) | Duas fases, fantasma, trava de predicado |
| 27 | Equipe do System R (IBM) | *A History and Evaluation of System R*, CACM 24(10), 1981: [abrir](https://people.eecs.berkeley.edu/~brewer/cs262/SystemR.pdf) | Fases do projeto; abandono da trava de predicado |
| 28 | Gray | *The Transaction Concept: Virtues and Limitations*, 1981: [abrir](https://jimgray.azurewebsites.net/papers/thetransactionconcept.pdf) | Propriedades, ações reais, versões ou diário |
| 29 | Kung, Robinson | *On Optimistic Methods for Concurrency Control*, ACM TODS 6(2), 1981: [abrir](https://www.eecs.harvard.edu/~htk/publication/1981-tods-kung-robinson.pdf) | Controle otimista |
| 30 | Haerder, Reuter | *Principles of Transaction-Oriented Database Recovery*, Computing Surveys 15(4), 1983: [abrir](https://cs-people.bu.edu/mathan/reading-groups/papers-classics/recovery.pdf) | Definição de ACID |
| 31 | Reed | *Naming and Synchronization in a Decentralized Computer System*, MIT, 1978: [abrir](https://web.mit.edu/saltzer/www/publications/TRs+TMs/CSR/MIT-LCS-TR-205.pdf) | Versões imutáveis |
| 32 | Berenson e outros | *A Critique of ANSI SQL Isolation Levels*, SIGMOD 1995: [abrir](https://arxiv.org/pdf/cs/0701157) | Ambiguidade do padrão; *snapshot isolation*; anomalias P4, A5A e A5B |
| 33 | Ports, Grittner | *Serializable Snapshot Isolation in PostgreSQL*, VLDB 2012: [abrir](https://arxiv.org/pdf/1208.4179) | SSI por dentro e seu custo |
| 35 | Cockroach Labs | *Transaction Layer*: [abrir](https://www.cockroachlabs.com/docs/stable/architecture/transaction-layer) | Padrão, replicação e nova tentativa |
| 36 | Kleppmann e colaboradores | *Hermitage*: [abrir](https://github.com/ept/hermitage) | Testes de isolamento entre bancos (lemos o README) |
| 37 | Warszawski, Bailis | *ACIDRain*, SIGMOD 2017: [abrir](http://www.bailis.org/papers/acidrain-sigmod2017.pdf) | Ataques de concorrência (lemos o resumo e a introdução) |
| 38 | Wiki do PostgreSQL | *Fsync Errors*: [abrir](https://wiki.postgresql.org/wiki/Fsync_Errors) | O caso de 2018 |
| 39 | Sentry | *Transaction ID Wraparound in Postgres*, 23/07/2015: [abrir](https://blog.sentry.io/transaction-id-wraparound-in-postgres/) | Queda por XID |
| 40 | PgBouncer | *Features*: [abrir](https://www.pgbouncer.org/features.html) | Modos de pool e o que cada um quebra |
| 41 | Supabase | *Connect to your database*: [abrir](https://supabase.com/docs/guides/database/connecting-to-postgres) | Portas, modos e limites |
| 42a | PostgREST | *Transactions* (fonte da documentação): [abrir](https://raw.githubusercontent.com/PostgREST/postgrest/main/docs/references/transactions.rst) | Uma requisição, uma transação |
| 42b | PostgREST | *Connection Pool* (idem): [abrir](https://raw.githubusercontent.com/PostgREST/postgrest/main/docs/references/connection_pool.rst) | Uma conexão, um processo |
| 42c | PostgREST | *Errors* (idem): [abrir](https://raw.githubusercontent.com/PostgREST/postgrest/main/docs/references/errors.rst) | Erros 40xxx viram HTTP 500 |
| 43 | Stripe | *Idempotent requests*: [abrir](https://docs.stripe.com/api/idempotent_requests) | Chave de idempotência |
| 44 | MySQL | *InnoDB Transaction Isolation Levels*, 8.4: [abrir](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html) | Níveis do InnoDB |
| 45 | Microsoft | *SET TRANSACTION ISOLATION LEVEL*: [abrir](https://learn.microsoft.com/en-us/sql/t-sql/statements/set-transaction-isolation-level-transact-sql) | Níveis do SQL Server |
| 46 | Oracle | *Data Concurrency and Consistency*, 19c: [abrir](https://docs.oracle.com/en/database/oracle/oracle-database/19/cncpt/data-concurrency-and-consistency.html) | Níveis e *undo* |
| 47 | MongoDB | *Transactions*: [abrir](https://www.mongodb.com/docs/manual/core/transactions/) | Atomicidade por documento; custo |
| 48 | SQLite | *Isolation In SQLite*: [abrir](https://www.sqlite.org/isolation.html) | Um escritor por vez |
| 49 | PostgreSQL | *Database Page Layout* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/storage-page-layout.html) | Páginas |
| 50 | PostgreSQL | *CREATE FUNCTION* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/sql-createfunction.html) | Execução por `PUBLIC`; cláusula `SET` |
| 51 | Supabase | *Database Functions*: [abrir](https://supabase.com/docs/guides/database/functions) | Permissões de função no Supabase |
| 52 | PostgreSQL | *Write Ahead Log: Settings* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/runtime-config-wal.html) | `synchronous_commit` por transação |
