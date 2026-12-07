# 13. Transações, isolamento e concorrência

> **Como ler as referências.** `[n]` aponta para a lista numerada em Fontes. `[lab NN]` aponta para um experimento que rodamos, no arquivo de mesmo número em [`codigo/13/`](codigo/13/). Os experimentos usaram PostgreSQL 16.15 num MacBook com Apple M2 e 8 GB. Onde a frase é opinião nossa, o texto diz.

## 1. O problema em uma frase

Vários programas mexem nos mesmos dados ao mesmo tempo e qualquer um pode cair no meio: **transação** é o acordo que faz um grupo de operações valer por inteiro ou não valer, sem que um programa estrague o trabalho do outro.

O exemplo que vai nos acompanhar é uma imobiliária. Carla é corretora. Ana e Bruno querem visitar um imóvel com ela na segunda, das 10h às 11h. Os dois clicam em "marcar" quase juntos, e o programa faz o que parece certo:

1. pergunta ao banco se Carla está livre;
2. se estiver, grava a visita.

Rodado uma vez de cada vez, nunca falha. Com os dois juntos, Carla fica com duas visitas às 10h, e ninguém vê erro nenhum. Esse é o defeito que o capítulo explica, conserta de seis jeitos e mede.

## 2. História e evolução

| Quando | O que apareceu | O que resolveu | O que criou |
|---|---|---|---|
| anos 1960 | Sabre, o sistema de reservas da American Airlines com a IBM | Em meados da década processava 7.500 reservas por hora; o tempo de cada uma caiu de 90 minutos, em média, para segundos [24] | Muita gente disputando o mesmo assento, ao mesmo tempo |
| 1968 | IMS, da IBM, nascido para controlar as peças do programa Apollo. A primeira mensagem "READY" saiu em 14/08/1968 [25] | Um sistema pronto para guardar e processar dados, vendido a outras empresas | Na fonte que lemos, nada diz como ele tratava concorrência; por isso não afirmamos |
| 1974–1979 | System R, o protótipo relacional da IBM [27] | Mostra SQL, travas e recuperação de falhas num sistema só | Travar "por condição" ficou caro demais, e o projeto abandonou a ideia [27] |
| 1976 | Eswaran, Gray, Lorie e Traiger definem transação e a trava em duas fases [26] | Uma regra demonstrada de "como travar sem estragar" | Quem trava faz os outros esperarem |
| 1978 | Tese de David Reed: guardar versões em vez de sobrescrever [31] | Um leitor pode ler a versão antiga | Alguém precisa limpar as versões velhas |
| 1981 | Gray publica *The Transaction Concept* [28]; Kung e Robinson propõem o controle otimista [29] | As propriedades da ideia, descritas; e um caminho sem travas | No otimista, quem perde refaz o trabalho |
| 1983 | Härder e Reuter criam a sigla ACID [30] | Vocabulário comum | Uma sigla que parece prometer mais do que os bancos entregam por padrão |
| 1992–1995 | O padrão SQL-92 define níveis de isolamento; em 1995, seis autores mostram que a definição é ambígua [32] | A crítica dá nome ao *snapshot isolation* | O mesmo nome de nível significa coisas diferentes em cada banco, até hoje [36] |
| 1999 | PostgreSQL 6.5 adota MVCC no lugar da trava da tabela inteira [23a] | Leitor não espera escritor | Versões mortas acumulam: nasce a dependência do *vacuum* |
| 2001 | PostgreSQL 7.1 ganha o WAL [23b] | Confirmar deixa de exigir gravar todos os dados no disco | |
| 2011 | PostgreSQL 9.1 entrega o nível serializável de verdade, com SSI [23c][33] | Elimina as anomalias sem travar leitores | O programa precisa saber refazer a transação |
| 2012 | Artigo do Spanner, do Google [34] | Transações sobre dados espalhados pelo mundo | A confirmação passa a depender de rede e de relógios (capítulos 16 e 28) |

Três ideias desse caminho merecem uma parada, porque explicam o banco que usamos hoje.

**A trava em duas fases.** O artigo de 1976 prova que não basta travar o que se usa. É preciso uma fase em que a transação só adquire travas e outra em que só solta: depois da primeira solta, não pode pegar mais nenhuma [26]. Se soltar uma trava cedo demais, alguém enxerga o meio do caminho. Curiosamente, o exemplo do próprio artigo é o nosso: num sistema de reservas, nenhum assento pode ser vendido duas vezes [26].

**O fantasma.** O mesmo artigo percebe que travar linhas existentes não protege contra linhas que *ainda não existem* [26]. É exatamente o caso de Ana e Bruno: quando os dois perguntam, não há nenhuma visita às 10h. Não existe linha para travar! A solução proposta foi travar a *condição* ("visitas de Carla às 10h"), a chamada trava de predicado. O System R tentou e desistiu, porque descobrir se duas condições quaisquer se cruzam é difícil e lento [27]. Guarde isso: é por essa razão que o conserto da reserva dupla dá trabalho até hoje.

**Versões em vez de sobrescrita.** Gray, em 1981, já comparava dois caminhos: registrar mudanças num diário e usar travas, ou nunca sobrescrever e guardar versões no tempo [28]. O PostgreSQL acabou misturando os dois: versões para ler, travas para escrever, diário para sobreviver a quedas.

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
- O **I** tem graus, e o padrão do PostgreSQL não é o máximo: é o `READ COMMITTED` [1]. O artigo de 1983 falava em esconder; na prática, os bancos vendem isolamento em níveis porque o completo custa desempenho [32].

O C de ACID também não é o C de CAP. Este fica no capítulo 28.

### 3.2 Durabilidade: o diário, o COMMIT e a queda

Seria lento gravar no disco, a cada confirmação, todas as páginas alteradas. (**Página** é o bloco de tamanho fixo, em geral 8 kB, em que o PostgreSQL guarda linhas e índices [49].) As páginas ficam em pontos espalhados.

A saída é o **WAL** (*write-ahead log*, "registro escrito antes"): um arquivo em que o banco anota cada mudança, uma atrás da outra. A regra que dá o nome: a mudança só pode ir para o arquivo da tabela **depois** que a anotação estiver segura no disco [4].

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

E se a queda pegar uma transação sem `COMMIT`? As linhas dela podem até estar no disco, mas o banco guarda à parte quais transações confirmaram [12]. Linha de transação não confirmada é invisível. Desfazer, no PostgreSQL, não exige apagar nada na hora.

Testamos isso derrubando o servidor com 49.999 linhas inseridas e sem `COMMIT`, depois de uma linha confirmada [lab 06]:

```text
antes da queda, dentro da transação: 50000 linhas
depois da recuperação: [(1, 'confirmada')]
  log: database system was not properly shut down; automatic recovery in progress
  log: redo starts at 0/13798D80
```

Esse teste mata o processo do banco. Ele não simula queda de energia, que é quando os caches de disco mentem.

### 3.3 MVCC: cada linha tem várias versões

**MVCC** (*multiversion concurrency control*) é a técnica de guardar versões para que leitura nunca bloqueie escrita, nem escrita bloqueie leitura [2].

Toda transação que escreve recebe um número sequencial, o **XID** [12]. Cada versão de linha carrega dois deles [10]:

- **`xmin`**: o XID de quem criou a versão;
- **`xmax`**: o XID de quem a apagou ou substituiu (zero se ninguém).

Um `UPDATE` não altera a linha: ele marca a versão antiga com `xmax` e escreve uma nova. Veja uma linha atualizada duas vezes, olhando direto a página [lab 01]:

```text
 lp | lp_flags | t_xmin | t_xmax | t_ctid
----+----------+--------+--------+--------
  1 |        1 |    844 |    845 | (0,2)     <- preço 500, substituída pela 845
  2 |        1 |    845 |    846 | (0,3)     <- preço 510, substituída pela 846
  3 |        1 |    846 |      0 | (0,3)     <- preço 520, a atual
```

`t_ctid` aponta para a próxima versão: é uma corrente. (As anotações à direita são nossas.)

Como um leitor sabe qual ver? Ele tira uma **fotografia** (*snapshot*), que não copia dado nenhum. São só números [11]: o XID mais antigo ainda em andamento, o primeiro XID ainda não usado e a lista dos que estão rodando. Com isso, a regra de visibilidade, simplificada, é:

> Vejo a versão se quem a criou já tinha confirmado quando tirei a foto, **e** quem a apagou não tinha.

Tudo o que vem depois sai de uma única pergunta: **quando a foto é tirada?**

- `READ COMMITTED`: uma foto nova **a cada comando** [1].
- `REPEATABLE READ` e `SERIALIZABLE`: uma foto só, no primeiro comando da transação [1].

### 3.4 A conta do MVCC: vacuum, HOT e a volta do contador

**Vacuum.** Versão que ninguém mais pode ver é lixo. O `VACUUM` a recolhe e libera o espaço para reuso *dentro* da tabela; em geral não devolve ao sistema operacional. Quem devolve é o `VACUUM FULL`, que reescreve a tabela e a tranca inteira [8]. O *autovacuum* faz o `VACUUM` comum sozinho. Medimos uma tabela de 100 mil linhas com ele desligado [lab 01]:

| Momento | Tamanho |
|---|---|
| Recém-criada | 3,5 MB |
| Depois de 5 `UPDATE` em todas as linhas | 21 MB |
| Depois do `VACUUM` | 21 MB (agora com espaço livre dentro) |
| Depois de mais um `UPDATE` geral | 21 MB (reusou o espaço) |
| Depois do `VACUUM FULL` | 3,5 MB |

**Transação esquecida.** Uma transação aberta segura a limpeza, mesmo sem travar nada: o banco não pode recolher versões que ela talvez ainda precise ver [19]. Um `BEGIN` parado por horas engorda o banco inteiro.

**HOT** (*heap-only tuple*). Atualizar uma linha poderia exigir uma entrada nova em cada índice. O PostgreSQL evita isso quando duas condições valem: nenhuma coluna indexada mudou e há espaço na mesma página. Aí a limpeza acontece até durante um `SELECT` comum [9]. No nosso teste, os 2 `UPDATE` foram HOT [lab 01]. Consequência prática: um índice em coluna que muda o tempo todo encarece cada atualização (capítulo 12).

**A volta do contador.** O XID tem 32 bits e dá a volta a cada 4 bilhões. A comparação é circular: para cada número, 2 bilhões contam como passado e 2 bilhões como futuro. Uma linha velha demais passaria, de repente, a ser "do futuro" e sumiria. O vacuum evita isso marcando linhas antigas como **congeladas**, visíveis para sempre [8]. Se ele não der conta, o banco avisa quando faltam 40 milhões e **para de aceitar escritas** quando faltam 3 milhões [8]. Não é teoria: em 20 de julho de 2015, uma segunda-feira, o Sentry passou a maior parte do dia útil americano fora do ar por isso [39].

### 3.5 Os níveis de isolamento e as anomalias

Uma **anomalia** é um resultado que nunca aconteceria se as transações rodassem uma de cada vez. Um nível de isolamento é a lista das anomalias que o banco impede.

| Anomalia | O que é | Na imobiliária |
|---|---|---|
| Leitura suja | Ler o que o outro ainda não confirmou | Ver como cancelada uma visita cujo cancelamento será desfeito |
| Leitura não repetível | Ler a mesma linha duas vezes e achar valores diferentes | O preço muda entre o topo e o rodapé da proposta |
| Fantasma | Repetir uma busca e achar linhas novas | O total de visitas não bate com a lista |
| Leitura torta (*read skew*) | Ler duas coisas ligadas, uma antes e outra depois de uma mudança | Transferência entre contas: o relatório soma um saldo novo com um velho |
| Atualização perdida (*lost update*) | Dois leem, dois calculam, o segundo apaga o primeiro | Dois pagamentos abatidos da mesma conta, e só um conta |
| Escrita torta (*write skew*) | Dois leem o mesmo conjunto e cada um escreve numa linha **diferente** | A regra "sempre um corretor de plantão": Carla e Davi saem juntos, cada um vendo o outro lá |

As três primeiras são as do padrão SQL-92. As outras não estavam lá; foi a crítica de 1995 que as organizou (P4, A5A e A5B no artigo) e mostrou que o texto do padrão deixava passar resultados errados [32].

Rodamos cada uma, com duas conexões intercaladas, nos quatro níveis do PostgreSQL. **SIM** quer dizer que o estrago aconteceu [lab 02]:

| A anomalia aconteceu? | READ UNCOMMITTED | READ COMMITTED (padrão) | REPEATABLE READ | SERIALIZABLE |
|---|---|---|---|---|
| Leitura suja | não | não | não | não |
| Leitura não repetível | SIM | SIM | não | não |
| Fantasma | SIM | SIM | não | não |
| Leitura torta | SIM | SIM | não | não |
| Atualização perdida | SIM | SIM | não (erro 40001) | não (erro 40001) |
| Escrita torta | SIM | SIM | **SIM** | não (erro 40001) |

Três diferenças em relação à tabela do padrão:

1. No PostgreSQL, pedir `READ UNCOMMITTED` dá `READ COMMITTED`. Não há leitura suja [1].
2. O `REPEATABLE READ` impede fantasmas, coisa que o padrão não exige [1]. Por dentro ele é *snapshot isolation*.
3. Por isso a pergunta certa nunca é "que nível é?", e sim "que anomalia me atinge?".

**O detalhe do READ COMMITTED.** Um `UPDATE` que esbarra numa linha em uso espera. Quando o outro confirma, o PostgreSQL **confere de novo o `WHERE` na versão nova** antes de gravar [1]. Isso tem um lado bom e um ruim:

- `UPDATE conta SET saldo = saldo - 100 WHERE id = 1 AND saldo >= 100` é seguro: a conta e a condição usam o valor novo.
- Ler 500 no Python, calcular 400 e gravar `saldo = 400` não é: o 400 foi calculado com um valor velho.

**O detalhe do SERIALIZABLE.** O PostgreSQL usa **SSI** (*serializable snapshot isolation*). Ele roda tudo com fotografias e anota o que cada transação **leu**, com marcas que não bloqueiam ninguém [1]. Depois procura um desenho perigoso: uma transação que leu algo que outra alterou e que, ao mesmo tempo, alterou algo que uma terceira leu. Achou, derruba uma das envolvidas [33]. Nem todo desenho perigoso é um erro real, então existem **falsos positivos**: transações canceladas à toa [33]. O preço do serializável não é esperar; é refazer.

### 3.6 Travas

**De linha.** Todo `UPDATE` e `DELETE` trava as linhas que toca; `SELECT ... FOR UPDATE` trava sem alterar. Trava de linha não atrapalha leitura comum; bloqueia só quem quer escrever ou travar a mesma linha. Vale até o fim da transação [3].

**De tabela.** Todo comando pega uma, quase sempre fraca. Só a mais forte, `ACCESS EXCLUSIVE`, impede um `SELECT`; muitas formas de `ALTER TABLE` a usam [3]. O efeito surpreende [lab 05]:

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

A coluna de versão resolve um caso que trava nenhuma resolve bem: alguém abre um formulário, vai almoçar e salva depois. Não dá para segurar uma transação durante um almoço.

### 3.8 Restrições: a regra mora no banco

Para a reserva dupla não há linha a travar, mas há um **índice** comum a todos. É nele que as restrições se encontram.

- **Única** (`UNIQUE`): dois valores iguais não convivem. Se o outro ainda não confirmou, o segundo espera para saber [lab 03].
- **De exclusão** (`EXCLUDE`): generaliza a única. Duas linhas não podem *todas* dar verdadeiro nas comparações listadas. Com o operador `&&` ("se cruzam") sobre intervalos, proíbe sobreposição; a extensão `btree_gist` permite juntar "mesmo corretor" na regra [15].
- **Escrita condicional**: `UPDATE ... WHERE estado = 'livre'` ou `INSERT ... ON CONFLICT DO NOTHING`. A checagem e a gravação viram um comando só.

É a trava de predicado de 1976 de volta, num formato mais modesto: em vez de qualquer condição, uma que um índice consegue conferir.

## 4. Código

Os trechos abaixo são resumos; o código completo e executável está em [`codigo/13/`](codigo/13/).

### 4.1 A reserva dupla, quebrada

```sql
-- os dois fazem isto, cada um na sua conexão
BEGIN;
SELECT count(*) FROM visita
 WHERE corretor_id = 1 AND status = 'marcada'
   AND inicio < '2027-03-01 11:00' AND fim > '2027-03-01 10:00';   -- 0? então pode
INSERT INTO visita (corretor_id, cliente, inicio, fim) VALUES (1, '...', '...', '...');
COMMIT;
```

```text
=== QUEBRADO 1: checar e gravar, READ COMMITTED                       [lab 03]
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
- **Travar a linha de Carla, mas em `REPEATABLE READ`.** Bruno espera a vez, entra e checa... na foto tirada **antes** da espera. Vê zero visitas e grava [lab 03, quebrado 3]. A documentação avisa: com trava explícita, use `READ COMMITTED`, ou consiga a trava antes da primeira consulta [14]. `SELECT ... FOR UPDATE` já é uma consulta.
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
SELECT id FROM corretor WHERE id = 1 FOR UPDATE;   -- Bruno para aqui até Ana confirmar
SELECT count(*) FROM visita WHERE ...;             -- foto nova: Bruno vê 1
```

**3. Trava consultiva.** Igual, quando não há linha natural: `SELECT pg_advisory_xact_lock(hashtextextended('corretor:1', 0));`

**4. Restrição de exclusão.** A regra vira parte da tabela:

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;
ALTER TABLE visita ADD CONSTRAINT visita_sem_sobreposicao
  EXCLUDE USING gist (corretor_id WITH =, tstzrange(inicio, fim) WITH &&)
  WHERE (status = 'marcada');
```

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

Os consertos 4 e 5 têm uma vantagem de outra natureza: valem também para o programa que ainda não foi escrito, a importação de planilha e a correção manual. Os consertos 1, 2 e 3 dependem de **todo** código lembrar. Basta um caminho sem a trava para o defeito voltar.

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
            cur.execute("ROLLBACK")
            if e.pgcode not in {"40001", "40P01"} or n == tentativas - 1:
                raise
            time.sleep(random.uniform(0, min(0.1, 0.002 * 2 ** n)))
```

Regras embutidas aí:

- Refaz-se **a transação inteira**, inclusive a leitura e a decisão. É por isso que o banco não refaz sozinho: ele não conhece o seu código [13].
- A espera é **sorteada**, para que os dois não batam juntos outra vez (escolha nossa).
- Nada de e-mail, cobrança ou WhatsApp dentro de `fn`: seria repetido a cada tentativa.
- As 50 tentativas servem ao experimento. Numa tela, 3 a 5 e uma mensagem honesta (opinião nossa).

Oito threads tirando R$ 1 da mesma conta, 50 vezes cada. Começa em 1.000; o certo é terminar em 600 [lab 10]:

```text
ler, calcular, gravar    saldo final  938 (ERRADO), 0 tentativas refeitas
serializable + refazer   saldo final  600 (certo), 84 tentativas refeitas
UPDATE relativo          saldo final  600 (certo), 0 tentativas refeitas
coluna de versão         saldo final  600 (certo), 51 tentativas refeitas
```

O primeiro perdeu 338 saques sem um único erro no log. O terceiro é uma linha de SQL: `saldo = saldo - 1`.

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

Para segurar o horário, Ana paga um sinal de R$ 100 num **gateway** (o serviço externo que cobra o cartão). Gray já separava, em 1981, as ações que dá para desfazer das "reais", que uma vez feitas não voltam. O exemplo dele era o caixa eletrônico soltando dinheiro [28]. Cobrar um cartão é desse tipo: `ROLLBACK` não devolve.

O pior caso não é o erro; é o **não sei**. A resposta se perdeu: cobrou ou não?

Simulamos um gateway que cobra e perde a primeira resposta [lab 07]:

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

Quando o passo externo é avisar outro sistema, o desenho ganha nome: caixa de saída (*outbox*). Quando são vários passos com desfazimento, saga. Os dois estão no capítulo 25. Existe também o `PREPARE TRANSACTION`, para confirmar em dois bancos juntos; a própria documentação diz que ele não é para aplicações [21].

### 5.2 O pool de conexões muda as regras

Cada conexão ao PostgreSQL é um processo no servidor [42b]. Por isso quase todo sistema usa um **pool**: poucas conexões reaproveitadas por muitos clientes. Há dois modos principais [40]:

- **Sessão:** a conexão é sua até desconectar. Tudo funciona.
- **Transação:** a conexão é sua só entre `BEGIN` e `COMMIT`. Atende mais gente com menos, mas **a próxima transação pode cair em outra conexão**.

```mermaid
flowchart LR
    A[Cliente A] -->|transação 1| P{Pool modo transação}
    B[Cliente B] -->|transação 1| P
    P --> C1[Conexão 1]
    P --> C2[Conexão 2]
    A -. "transação 2 pode cair na 2" .-> C2
```

Tudo o que mora na **conexão** quebra. Reproduzimos com um pool de brinquedo [lab 08]:

| Recurso | O que aconteceu | Use no lugar |
|---|---|---|
| `SET app.org = 'A'` | Outro cliente leu `'A'`. Se isso decide permissão, é **vazamento entre clientes** | `SET LOCAL`, que morre no `COMMIT` |
| `pg_advisory_lock` (de sessão) | O `unlock` caiu em outra conexão; a trava ficou presa | `pg_advisory_xact_lock` |
| `PREPARE` em SQL, `LISTEN`, tabela temporária que sobrevive à transação | Não testados; a documentação lista como incompatíveis [40] | Conexão direta ou modo sessão |

No Supabase, a porta **5432** é conexão direta ou pool de sessão, e a **6543** é pool de transação [41]. As fontes divergem em dois pontos: o PgBouncer diz que `NOTIFY` funciona no modo transação e que comandos preparados pelo protocolo funcionam se configurados [40]; o Supabase lista `notify` entre o que se perde e diz que o pool compartilhado dele não aceita comandos preparados, só o dedicado [41]. Vale a regra do serviço que você usa.

### 5.3 PostgREST: cada pedido é uma transação

O backend da NoctusAI acessa o banco por HTTP (é o que registra `products/social-wiring/backend/migrations/070_sync_leases.sql`), através do **PostgREST**, um servidor que transforma chamadas HTTP em SQL. A regra dele: **cada requisição é uma transação**, em `READ COMMITTED` por padrão [42a].

```python
livre = db.table("visita").select("id").eq("corretor_id", 1).execute()   # transação 1: acabou
if not livre.data:
    db.table("visita").insert({...}).execute()                            # transação 2
    db.table("visita_evento").insert({...}).execute()                     # transação 3
```
(não executado: exige um servidor PostgREST)

Não existe `BEGIN` que abrace as três linhas. Entre elas cabem outra pessoa, uma queda e um deploy. E não há trava que ajude: ela acaba quando a requisição acaba.

A saída é uma **função no banco**, chamada por `.rpc(...)`. Uma chamada, uma transação, com tudo dentro. O arquivo `09_rpc.sql` tem `marcar_visita`, que junta o que vimos:

```sql
insert into visita_rpc (chave, corretor_id, cliente, inicio, fim) values (...)
on conflict do nothing returning id into v_id;       -- chave repetida OU horário ocupado
if v_id is null then ... return 'repetida' / 'ocupado' / 'chave_reusada'; end if;
insert into visita_evento (visita_id, tipo) values (v_id, 'visita_marcada');   -- mesma transação
```

```text
{"id": 1, "status": "marcada"}       <- primeira vez                  [lab 09]
{"id": 1, "status": "repetida"}      <- a rede falhou e o cliente repetiu
{"status": "ocupado"}                <- Bruno, 10h30
{"status": "chave_reusada"}          <- mesma chave, pedido diferente
visitas = 1, eventos = 1
```

Dois detalhes para revisar em qualquer RPC:

- **Volatilidade.** Numa função `VOLATILE` (o padrão), cada comando interno tira uma foto nova; numa `STABLE`, todos usam a foto de quem chamou [20]. "Travar e depois checar" só funciona na primeira.
- **Erro 40001.** O PostgREST o devolve como HTTP 500 [42c]. Se uma função usa `SERIALIZABLE`, quem chama precisa olhar o código no corpo da resposta, ou tratará "tente de novo" como pane.

## 6. Tecnologias e frameworks comparados

| Banco | Padrão | Como faz | Cuidado |
|---|---|---|---|
| PostgreSQL | `READ COMMITTED` [1] | Versões na própria tabela; serializável por SSI | Vacuum; refazer no 40001 |
| MySQL (InnoDB) | `REPEATABLE READ` [44] | Foto na primeira leitura; leituras com trava também trancam os intervalos entre linhas do índice. No `SERIALIZABLE`, com autocommit desligado, todo `SELECT` vira leitura com trava [44] | O `REPEATABLE READ` **deixou passar** atualização perdida nos testes do Hermitage [36] |
| SQL Server | `READ COMMITTED` com travas: leitor espera escritor. No Azure SQL, o padrão já usa versões [45] | Opções `READ_COMMITTED_SNAPSHOT` e `SNAPSHOT`; serializável com travas de intervalo [45] | O comportamento depende de uma opção do banco |
| Oracle | `READ COMMITTED` [46] | Versões antigas reconstruídas a partir do *undo* [46] | O nível chamado `SERIALIZABLE` é, segundo os testes do Hermitage, *snapshot isolation* [36] |
| MongoDB | Um documento é atômico; transação de vários existe, com custo maior [47] | Modelar para caber num documento | A própria documentação recomenda não usar transação no lugar de um bom modelo [47] |
| SQLite | Serializável [48] | **Um escritor por vez** [48] | Ótimo num aparelho; disputa se muitos escrevem |
| CockroachDB | `SERIALIZABLE` [35] | Versões replicadas entre máquinas | Pode exigir que o cliente refaça [35]; cada escrita passa pela rede |

Aqui as fontes discordam, e vale ver. O manual do MySQL chama o nível de `REPEATABLE READ`, e o do Oracle chama o seu de `SERIALIZABLE`. O Hermitage, um conjunto de testes aberto, rodou as anomalias e classificou o primeiro como mais fraco que o nome e o segundo como *snapshot isolation* [36]. O artigo do SSI diz o mesmo do Oracle [33]. Moral: **confie no teste, não no nome.** O nosso `02_anomalias.py` é esse tipo de teste.

Nos frameworks, uma observação de uso nosso, sem teste neste capítulo: abrir transação automaticamente por requisição é cômodo e esconde duas armadilhas, a chamada externa dentro dela e o nível padrão.

## 7. Otimização e números

### 7.1 Quanto custa confirmar

Mil linhas, uma conexão [lab 06]:

| Configuração | Linhas/s | Por transação |
|---|---|---|
| Padrão do macOS (`open_datasync`), 1 linha por `COMMIT` | 8.656 | 0,12 ms |
| `fsync_writethrough`, 1 linha por `COMMIT` | 363 | 2,75 ms |
| `fsync_writethrough`, 100 linhas por `COMMIT` | 14.124 | 7,08 ms |
| `synchronous_commit = off`, 1 linha por `COMMIT` | 14.308 | 0,07 ms |

- **O primeiro número engana.** No macOS, quem impede o cache de escrita do disco é o `fsync_writethrough` [6]. O padrão é 24 vezes mais rápido porque não espera o mesmo que ele. Todo benchmark feito em notebook merece essa desconfiança.
- **Juntar em lote rende 39 vezes**, sem abrir mão de nada além da granularidade: se uma linha falhar, caem as cem.
- **`synchronous_commit = off`** responde antes de o WAL chegar ao disco. Numa queda, perdem-se as últimas transações, até três vezes o `wal_writer_delay`. É **perda, não corrupção**, e dá para ligar só em algumas transações [5].
- **`fsync = off`** é outra coisa: pode corromper o banco inteiro [5]. Não há caso para ele com dados que importam (opinião nossa).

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
- **As travas dependem de onde está a disputa.** Com 100 corretores, quase de graça. Com um só, os pedidos viram fila, e a conta é de padaria: se cada um segura a trava por uns 8 ms, cabem cerca de 120 por segundo. Mais servidores de aplicação não mudam isso; encurtar a transação muda.
- **O `SERIALIZABLE` pagou em refações:** 1.948 e 1.778 para 1.600 pedidos. Forçar o uso do índice, na esperança de reduzir falsos positivos, quase não mudou (457 e 387 por segundo).
- **A exclusão com `INSERT` comum oscila muito** (147 a 1.486), porque cada impasse custa perto de 1 segundo até ser detectado. Com até 50 tentativas por pedido, uma rodada passou minutos trocando impasses e foi interrompida; a tabela limita essa estratégia a 3 tentativas.
- **A exclusão com `ON CONFLICT` venceu**, com uma ressalva justa: nela a pausa de 5 ms vem *antes* do `INSERT`, quando ainda não há trava. Nas travas, a pausa acontece com a trava na mão. É uma vantagem real do desenho (decide no último instante), mas some se o trabalho precisar vir depois da gravação.

Limites do teste: a máquina estava ocupada com outras tarefas, banco e clientes dividiam os mesmos 8 núcleos e a pausa é artificial. Sem pausa, o ruído era tão grande que descartamos os números. Use as **proporções**, não os valores.

O artigo do SSI chega a um quadro bem mais favorável: no teste parecido com um banco de produção (DBT-2++), o `SERIALIZABLE` custou cerca de 5% com menos de 0,25% de falhas [33]. Não é contradição: lá os conflitos são raros; aqui, metade dos pedidos colide de propósito. A pergunta que decide é **"com que frequência colidem?"**.

### 7.3 Regras que saem daí

1. **Transação curta.** Faça a conta e a chamada de rede antes do `BEGIN` ou depois do `COMMIT`.
2. **Trave o mais estreito possível:** a agenda de uma corretora, não a da imobiliária.
3. **Trave o mais tarde possível,** perto da gravação.
4. **Ponha limites de tempo:** `lock_timeout`, `statement_timeout` e `idle_in_transaction_session_timeout`. No PostgreSQL, os três vêm desligados [19].

## 8. O que dá errado

| Sintoma | Causa | Correção |
|---|---|---|
| "Às vezes duplica", nunca no teste | Checar e gravar em passos separados | Restrição no banco; senão, trava |
| Saldo errado, log limpo | Ler, calcular no programa, gravar | `SET saldo = saldo - x`, ou versão |
| `deadlock detected` de vez em quando | Ordem de travas diferente | Ordenar por id; refazer no 40P01 |
| Site congela durante uma migração | `ALTER TABLE` na fila atrás de uma transação aberta | `lock_timeout` e tentar de novo |
| Tabela pequena ocupa gigabytes | Transação esquecida impede o vacuum | Achar em `pg_stat_activity`; ligar `idle_in_transaction_session_timeout` |
| Cobrança em dobro | Timeout tratado como "não cobrou" | Intenção gravada, chave de idempotência |
| Um cliente vê dado de outro | `SET` de sessão em pool de transação | `SET LOCAL` |
| Erro 500 raro em RPC serializável | 40001 sem nova tentativa | Refazer, ou trocar por restrição |
| Banco recusa escritas | XIDs quase esgotados | Vacuum; monitorar `age(datfrozenxid)` |

Dois casos públicos mostram a escala:

- **ACIDRain (2017).** Pesquisadores de Stanford analisaram 12 sistemas de loja virtual, usados em mais de 2 milhões de sites, e confirmaram 22 ataques: gastar o mesmo vale-presente várias vezes, corromper estoque. O truque era só disparar pedidos juntos. Um dos códigos de exemplo do artigo é o nosso "ler, conferir, gravar", e continua vulnerável com `BEGIN`/`COMMIT` em volta [37]. Corrida não é só azar; é **falha de segurança**.
- **O susto do fsync (2018).** Descobriu-se que, em certas versões do Linux, um erro de gravação podia ser informado uma vez só: repetir o `fsync` respondia "ok" com o dado perdido. O PostgreSQL passou a parar de propósito quando o `fsync` falha [38].

Repare na primeira linha da tabela. Corrida depende de tempo: um simples `print` pode mudar a ordem e esconder o defeito. Por isso o teste precisa **forçar** a intercalação, como faz a classe `Sessao` em `comum.py`.

## 9. Quando usar e quando não usar

Esta é a seção de decisão. Quando uma IA propuser uma solução, ache-a aqui, veja o que ela trocou e peça outra se a sua prioridade for diferente. As colunas de equipe e operação são avaliação nossa; o resto vem das seções anteriores.

### 9.1 As opções

| Opção | Ganha | Abre mão de | Equipe precisa saber | Operação |
|---|---|---|---|---|
| **Nada** (checar e gravar) | Código mínimo | A regra quebra sob disputa, em silêncio | Nada | Corrigir dados na mão |
| **Restrição** (única, exclusão) | Vale para todo caminho, até os futuros | Só regras que cabem num índice; a regra vira migração | Ler 23505 e 23P01 | Falha ao criar se já houver dados errados |
| **Escrita condicional** | Rápida, simples, sem refazer | Só quando a decisão cabe no `WHERE` | Conferir quantas linhas mudaram | Quase nenhuma |
| **Trava de linha / consultiva** | Qualquer regra; ninguém refaz | Fila: a vazão cai com transação longa. Todo código tem de travar | Ordem de travas, `READ COMMITTED` | Vigiar esperas e impasses |
| **Coluna de versão** | Edição longa por pessoas | Quem perde refaz ou vê "mudou, recarregue" | Tratar o conflito na tela | Quase nenhuma |
| **`SERIALIZABLE`** | Qualquer regra, sem pensar em cada corrida | Refazer; desempenho imprevisível sob disputa | Laço de nova tentativa em todo lugar | Medir a taxa de 40001 |
| **`synchronous_commit = off`** | Escrita bem mais rápida | Os últimos instantes, numa queda | O que pode ser perdido | Decidir por transação |

### 9.2 A ordem em que tentamos

```mermaid
flowchart TD
    I[Duas pessoas ao mesmo tempo podem quebrar uma regra?] -->|não| N[READ COMMITTED e pronto]
    I -->|sim| A{A regra é: não pode haver dois, ou não podem se cruzar?}
    A -->|sim| R[Restrição única ou de exclusão]
    A -->|não| B{A decisão cabe no WHERE de um comando?}
    B -->|sim| C[Escrita condicional]
    B -->|não| D{Há uma pessoa pensando no meio?}
    D -->|sim| V[Coluna de versão]
    D -->|não| E{Há uma linha ou chave natural para fazer fila?}
    E -->|sim| T[Trava, em transação curta]
    E -->|não| S[SERIALIZABLE com nova tentativa]
```

Para Ana e Bruno: exclusão. Para o saldo: escrita condicional. Para "sempre um corretor de plantão": trava na linha da equipe, ou `SERIALIZABLE`.

### 9.3 Qual prioridade muda a resposta

| Se o que mais importa é... | Então | Você está aceitando |
|---|---|---|
| **Nunca errar** (dinheiro, contrato, agenda) | Restrição no banco, e trava ou `SERIALIZABLE` para o resto; confirmação síncrona | Mais espera, mais erros a tratar |
| **Velocidade de escrita** (telemetria, cliques) | `synchronous_commit = off` nessas tabelas; lotes | Perder os últimos instantes numa queda |
| **Resposta rápida sob disputa** (venda concorrida) | Escrita condicional ou exclusão, que decidem sem fila longa | Dizer "não" na hora a muita gente |
| **Custo de equipe** (time pequeno) | Restrições e um padrão só | Menos otimização fina |
| **Entregar hoje um protótipo** | Checar e gravar, **com a dívida escrita** | Duplicatas possíveis; serve só se forem baratas de corrigir |
| **Relatório coerente** | `REPEATABLE READ`, somente leitura | Dados do momento em que começou |

Dá para pedir menos confiabilidade, desde que se saiba onde. "Quero desempenho acima de confiabilidade **no registro de cliques**" é um pedido bom. "Deixa o banco mais rápido" não é, porque alguém vai escolher o que sacrificar por você.

**Quando não usar transação longa:** para esperar uma pessoa, uma rede ou um modelo de IA. **Quando não usar `SERIALIZABLE`:** com muita disputa no mesmo ponto, ou se o código não sabe refazer. **Quando não usar trava consultiva:** se uma restrição resolve.

### 9.4 Perguntas para fazer à IA

| Pergunte | Resposta boa | Sinal de alerta |
|---|---|---|
| "O que acontece se dois pedidos chegarem no mesmo milissegundo?" | Nomeia a anomalia e o que a impede | "Está dentro de uma transação" |
| "Quem garante a regra, o banco ou o código?" | Mostra a restrição, ou explica por que não cabe | Um `if` depois de um `select` |
| "Quantas transações tem este fluxo?" | Conta as requisições ao PostgREST | Três `.execute()` chamados de "uma operação" |
| "O que acontece se cair entre a linha X e a Y?" | Diz que estado fica e quem conserta | Silêncio |
| "Há chamada externa com transação aberta? E se der timeout?" | Intenção antes, chave, estado "não sei" | "O `except` faz rollback" |
| "Que erros pedem nova tentativa, e o que se repete nela?" | 40001 e 40P01, a transação inteira | Refaz qualquer erro, ou só o último comando |
| "Isso funciona no nosso pool?" | Distingue sessão de transação | Trava de sessão, `SET` sem `LOCAL` |
| "Mostre um teste com duas conexões que falha sem o conserto." | Teste que intercala de verdade | Teste com banco de mentira |

E três pedidos prontos, quando quiser outra escolha:

- *"Troque o `SERIALIZABLE` por uma restrição de exclusão. Prefiro a regra na tabela a ter de refazer."*
- *"Aqui prefiro velocidade: use `synchronous_commit = off` só nesta transação e escreva o que podemos perder."*
- *"Tire a trava. É edição por pessoas: use coluna de versão e mostre 'mudou, recarregue'."*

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

**A fronteira externa.** `seed/lib/backend/noctusai_lib/domain/commerce/refunds.py` segue o desenho da seção 5.1 no estorno. Uma RPC grava `requested`, a chamada ao gateway acontece fora, e um timeout **não** vira falha: a linha continua `requested`, bloqueia um segundo estorno e espera a conciliação.

**Três pontos para olhar com senso crítico:**

- `products/therapy-platform/backend/app/services/appointment_service.py` checa o horário do terapeuta numa requisição e insere em outra; nas migrações que lemos, `appointments` não tem restrição contra sobreposição. É o nosso "quebrado 1". O produto está adormecido (`deploy/fleet/active-scope.txt`).
- `products/social-wiring/backend/migrations/272_lais_visitas.sql` tem um índice único em (organização, início). Impede dois inícios iguais, mas não 10h e 10h30: é o "quebrado 4".
- Em `121_jobs.sql`, `fail_job` e `complete_job` identificam a tarefa só pelo id, sem conferir quem a detém. Um operário que perdeu o prazo ainda pode devolver à fila uma tarefa que outro assumiu ou terminou. Só `extend_lease` confere o dono.

## 11. Laboratório

**Precisa de:** PostgreSQL 16 no `PATH` (`initdb`, `pg_ctl`, `psql`) e Python com `psycopg2`. O banco é descartável e só aceita conexão local.

```bash
cd escola/estudos/arquitetura/codigo/13
./cluster.sh subir
./cluster.sh psql -X -f 01_versoes.sql
python 02_anomalias.py            # ou: python 02_anomalias.py escrita_torta
python 03_reserva_dupla.py
python 10_otimista.py
```

Para usar outra pasta que não `/tmp/cap13`, defina `CAP13_DIR` (caminho curto) antes de tudo.

**Passo 1. Veja as versões.** No `01_versoes.sql`, ache a corrente `(0,2)`, `(0,3)`. *Esperado:* três versões na página, uma no `SELECT`.

**Passo 2. Preveja antes de rodar.** Cubra a matriz da seção 3.5, escreva os 24 "sim/não" e rode `02_anomalias.py`. *Esperado:* a mesma matriz.

**Passo 3. Quebre com as próprias mãos.** Abra dois terminais com `./cluster.sh psql` e rode, alternando, o "quebrado 1" (as tabelas já existem depois do `03_reserva_dupla.py`). *Esperado:* duas visitas às 10h. Sentir a intercalação vale mais que ler.

**Passo 4. Conserte e tente furar.** Crie a restrição de exclusão (apague as duplicatas antes). Tente: mesmo horário; meia hora depois; 11h em ponto; outro corretor; uma visita cancelada no mesmo horário. *Esperado:* recusa nos dois primeiros e aceita nos três últimos. O de 11h passa porque, por padrão, o intervalo inclui o início e exclui o fim [15].

**Passo 5. Meça.** `python 04_medicao.py` (alguns minutos). Depois mude a pausa de 5 ms para 50 ms no fim do arquivo. *Esperado:* com um corretor só, a vazão das travas despenca, porque cada pedido segura a fila por mais tempo (não medimos esse valor; compare com a conta da seção 7.2).

**Passo 6. Derrube.** `python 06_durabilidade.py queda`. *Esperado:* só a linha confirmada sobra. Os outros roteiros: `05_travas.py`, `07_fronteira.py`, `08_pool.py` e `./cluster.sh psql -X -f 09_rpc.sql`.

**Desafio.** Escreva um `marcar_visita` que também impeça **Ana** de ter duas visitas juntas, com corretores diferentes. *Dica:* uma segunda restrição de exclusão.

Ao terminar: `./cluster.sh apagar`.

## 12. Autoavaliação

Responda antes de abrir.

**1. "Está dentro de uma transação, então não duplica." O que está errado?**
<details><summary>Resposta</summary>Transação dá tudo-ou-nada. Isolamento vem em graus, e no padrão do PostgreSQL duas transações podem ler "livre" juntas e gravar as duas. O que impede é uma restrição, uma trava ou o nível serializável. (3.5, 4.1)</details>

**2. Por que `SELECT ... FOR UPDATE` nas visitas das 10h não resolve o caso de Ana e Bruno?**
<details><summary>Resposta</summary>Porque não existe nenhuma visita às 10h, e `FOR UPDATE` trava as linhas que encontrou. É o fantasma de 1976. Trave algo que exista (a corretora) ou use exclusão. (2, 3.8)</details>

**3. Em `READ COMMITTED`, estes dois comandos rodam juntos com saldo 100. Como termina?**
`UPDATE conta SET saldo = saldo - 80 WHERE id = 1 AND saldo >= 80`
<details><summary>Resposta</summary>Um grava (saldo 20). O outro espera, confere o `WHERE` de novo na versão nova, vê 20 e altera 0 linhas. Saldo final 20, desde que o programa olhe a contagem. (3.5)</details>

**4. O código trava a linha de Carla e checa a agenda. Alguém "melhora" para `REPEATABLE READ` e a duplicata volta. Por quê?**
<details><summary>Resposta</summary>A foto é tirada no primeiro comando, que é o próprio `SELECT ... FOR UPDATE`, antes da espera. Ao destravar, a checagem usa a foto velha. Nível mais alto não é sempre mais seguro. (4.1)</details>

**5. `synchronous_commit = off` pode corromper o banco?**
<details><summary>Resposta</summary>Não: pode perder as últimas transações, e o banco volta coerente. Quem pode corromper é `fsync = off`. (7.1)</details>

**6. O gateway deu timeout. Você marca a cobrança como "falhou"?**
<details><summary>Resposta</summary>Não. Timeout é "não sei". Mantenha "pendente" e repita com a mesma chave, ou consulte o gateway. (5.1)</details>

**7. Uma IA propõe `pg_advisory_lock(42)` e depois `pg_advisory_unlock(42)`, em duas chamadas pela biblioteca do Supabase. O que você responde?**
<details><summary>Resposta</summary>Trava de sessão atrás de pool: as chamadas podem cair em conexões diferentes, e a trava fica presa. Peça uma RPC só com `pg_advisory_xact_lock`. Se o trabalho dura mais que uma requisição, uma linha com prazo. (5.2, 5.3)</details>

**8. Qual a diferença entre receber 23P01 e 40001?**
<details><summary>Resposta</summary>23P01 é resposta: o horário está ocupado, e repetir dá no mesmo. 40001 é "não deu para decidir agora": refazer a transação inteira pode funcionar. (4.3)</details>

**9. Sua tabela tem 10 mil linhas e 5 GB. Primeira suspeita?**
<details><summary>Resposta</summary>Versões mortas que o vacuum não consegue recolher, talvez por uma transação aberta há muito tempo. Veja `pg_stat_activity`. (3.4)</details>

**10. Quando "checar e gravar", sem proteção, é aceitável?**
<details><summary>Resposta</summary>Quando a duplicata é barata e reversível, e alguém decidiu isso por escrito. Um protótipo, sim. Dinheiro e agenda de cliente, não. (9.3)</details>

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
| 21 | PostgreSQL | *PREPARE TRANSACTION* (manual da versão 16): [abrir](https://www.postgresql.org/docs/16/sql-prepare-transaction.html) | Não é para aplicações |
| 22 | PostgreSQL | Código-fonte, `execIndexing.c`, versão 16: [abrir](https://raw.githubusercontent.com/postgres/postgres/REL_16_STABLE/src/backend/executor/execIndexing.c) | Impasse na exclusão; por que `ON CONFLICT` o evita |
| 23a | PostgreSQL | Notas da versão 6.5 (09/06/1999): [abrir](https://www.postgresql.org/docs/release/6.5.0/) | Chegada do MVCC |
| 23b | PostgreSQL | Notas da versão 7.1 (13/04/2001): [abrir](https://www.postgresql.org/docs/release/7.1.0/) | Chegada do WAL |
| 23c | PostgreSQL | Notas da versão 9.1 (12/09/2011): [abrir](https://www.postgresql.org/docs/release/9.1.0/) | Serializável verdadeiro |
| 24 | IBM | *Sabre*: [abrir](https://www.ibm.com/history/sabre) | Números do Sabre |
| 25 | IBM | *Information Management System*: [abrir](https://www.ibm.com/history/information-management-system) | Origem e data do IMS |
| 26 | Eswaran, Gray, Lorie, Traiger | *The Notions of Consistency and Predicate Locks in a Database System*, CACM 19(11), 1976: [abrir](https://jimgray.azurewebsites.net/papers/On%20the%20Notions%20of%20Consistency%20and%20Predicate%20Locks%20in%20a%20Database%20System%20CACM.pdf) | Duas fases, fantasma, trava de predicado |
| 27 | Equipe do System R (IBM) | *A History and Evaluation of System R*, CACM 24(10), 1981: [abrir](https://people.eecs.berkeley.edu/~brewer/cs262/SystemR.pdf) | Fases do projeto; abandono da trava de predicado |
| 28 | Gray | *The Transaction Concept: Virtues and Limitations*, 1981: [abrir](https://jimgray.azurewebsites.net/papers/thetransactionconcept.pdf) | Propriedades, ações reais, versões ou diário |
| 29 | Kung, Robinson | *On Optimistic Methods for Concurrency Control*, ACM TODS 6(2), 1981: [abrir](https://www.eecs.harvard.edu/~htk/publication/1981-tods-kung-robinson.pdf) | Controle otimista |
| 30 | Haerder, Reuter | *Principles of Transaction-Oriented Database Recovery*, Computing Surveys 15(4), 1983: [abrir](https://cs-people.bu.edu/mathan/reading-groups/papers-classics/recovery.pdf) | Definição de ACID |
| 31 | Reed | *Naming and Synchronization in a Decentralized Computer System*, MIT, 1978: [abrir](https://web.mit.edu/saltzer/www/publications/TRs+TMs/CSR/MIT-LCS-TR-205.pdf) | Versões imutáveis |
| 32 | Berenson e outros | *A Critique of ANSI SQL Isolation Levels*, SIGMOD 1995: [abrir](https://arxiv.org/pdf/cs/0701157) | Ambiguidade do padrão; *snapshot isolation*; anomalias P4, A5A e A5B |
| 33 | Ports, Grittner | *Serializable Snapshot Isolation in PostgreSQL*, VLDB 2012: [abrir](https://arxiv.org/pdf/1208.4179) | SSI por dentro e seu custo |
| 34 | Google | *Spanner*, OSDI 2012: [abrir](https://static.googleusercontent.com/media/research.google.com/en//archive/spanner-osdi2012.pdf) | Transações distribuídas globais |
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
