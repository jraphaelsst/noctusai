# Aula 8.3 — Como os dados vão para o disco

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · Modelos de dados e armazenamento |
| Duração-alvo | ~9,5 min de narração (≈ 1665 palavras a ~175 palavras/min), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno entende por que alguns bancos escrevem rápido e outros leem rápido: o log que só cresce, a árvore B que atualiza no lugar (com o WAL) e a árvore LSM que acumula e compacta; e sabe que a escolha se confirma medindo com a própria carga, depois de agrupar as escritas em lotes e conferir a amplificação de escrita e as versões velhas (VACUUM). |
| Pré-requisito | Aula 3.4 (índices e árvore B) · Aula 8.2 (wide-column) |
| Fontes (internas, não narradas) | **Lacuna do especialista (sem material dele no núcleo):** DDIA cap. 3 (log, índice hash, SSTable, LSM, árvore B, WAL, amplificação de escrita, compactação, filtro de Bloom; "meça com a sua carga") · documentação do PostgreSQL (índices B-tree; Write-Ahead Logging; a tabela é um *heap* e cada UPDATE grava uma nova versão da linha, MVCC; *replication slots* retêm WAL enquanto o consumidor de CDC atrasa) · documentação do MySQL/InnoDB (índice clusterizado em árvore B+; *undo log* e MVCC) · wiki do RocksDB (LSM, memtable, compactação) · O'Neil, Cheng, Gawlick e O'Neil, "The Log-Structured Merge-Tree" (1996) · gancho: E1, vídeo `E1:V17` [30:31–31:31] (o WAL lido por ferramenta de CDC sem abrir transação) · documentação do PostgreSQL (tamanho de página de 8 KB, MVCC e VACUUM, commit e WAL em disco) · DDIA cap. 3 (amplificação de escrita) · caixa de ferramentas (privada) item 43 |
| Aplicação de referência | app que grava métricas de sensores (simulado; ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (15 perguntas, com gabarito) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (qual família é o seu banco e onde confirmar; lotes na prática: transação, `INSERT` de várias linhas, `COPY`, `\timing`, `synchronous_commit`; ver as versões velhas em `pg_stat_user_tables`; filtro de Bloom e o "talvez"); ponteiros no teste; exercício aponta para A1 e A2; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: cinquenta mil pontos por segundo (≈ 25 s)

**TELA:** um painel de sensores de uma fábrica (simulado) manda pontos de dado sem parar para a peça **Banco de dados**: "50.000 escritas/s" (valor de exemplo). A peça ganha o halo de alerta (P2). Abaixo do banco, um disco aparece aberto, como um corte.

**NARRAÇÃO:**
Um app de métricas de fábrica grava cinquenta mil pontos por segundo. Temperatura, pressão, vibração. O banco começa a engasgar.
Trocar de máquina ajuda um pouco. Mas a pergunta que resolve é outra: **como esse banco organiza o dado no disco?** Porque é isso que decide se ele escreve rápido ou lê rápido.

### 2. O jeito mais rápido de escrever: o log (≈ 50 s)

**TELA:** um caderno. Cada escrita é uma linha nova anotada no fim: "sensor-42 = 71,3", "sensor-7 = 18,0", "sensor-42 = 71,9". Uma caneta só anda para a frente. Depois, uma busca por "sensor-42" percorre o caderno inteiro, de cima a baixo, com o rótulo "ler = varrer tudo".

**NARRAÇÃO:**
O jeito mais rápido de escrever é anotar sempre no fim, como num caderno. Isso se chama **log**: um arquivo que só cresce. O disco adora, porque escrever em sequência é muito mais barato do que pular de um lugar para outro.
O problema aparece na leitura. Para achar o valor mais recente do sensor quarenta e dois, você teria que ler o caderno inteiro.
Então todo banco junta duas coisas: um jeito de escrever e um **índice** para achar o que foi escrito. A diferença entre os bancos está em como eles mantêm esse índice no disco. Existem duas grandes famílias.

### 3. Família um: a árvore B, que atualiza no lugar (≈ 1 min 25 s)

**TELA:** um fichário com gavetas em três níveis, a árvore B da aula 3.4. Uma escrita nova desce até a ficha certa e reescreve a página inteira daquela gaveta. Antes disso, uma linha é anotada num caderninho separado com o rótulo "WAL: anote antes de mexer". Uma queda de energia apaga a tela por um instante; ao voltar, o banco lê o caderninho e refaz a mudança. Depois, uma conta: "mudança de 100 bytes → página de 8 KB gravada = ~80× (valores típicos)", com o rótulo "amplificação de escrita". Por fim, uma única linha "contador" sendo atualizada sem parar; atrás dela, uma pilha de versões velhas, cinza, cresce até uma vassoura "VACUUM" passar.

**NARRAÇÃO:**
A primeira família é a **árvore B**, a mesma dos índices que você já viu. O dado fica em páginas de tamanho fixo, organizadas em níveis, como um fichário. Cada escrita desce até a página certa e a reescreve **no lugar**.
A leitura é rápida e previsível: poucos níveis até o dado. A escrita custa mais, porque cada inserção vai parar numa página diferente do disco, e às vezes uma página cheia precisa se dividir em duas.
Faça a conta: mudar cem bytes obriga o banco a gravar uma página inteira, de oito kilobytes no PostgreSQL. São umas oitenta vezes mais bytes no disco do que você mudou. Isso tem nome: **amplificação de escrita**. E cada índice da tabela é mais uma árvore para atualizar a cada escrita.
E se a luz cair no meio de uma reescrita? Para isso existe o **WAL**, o log de escrita antecipada. Antes de mexer na página, o banco anota a mudança num log. Se cair, ele relê o log e termina o trabalho.
A maioria dos bancos relacionais está nessa família, com um detalhe. Os índices atualizam páginas no lugar. Mas, no PostgreSQL, a tabela em si é um amontoado de linhas, e cada atualização cria uma nova versão da linha. No MySQL, a tabela é a própria árvore, e as versões antigas ficam num registro à parte.
Essas versões velhas não somem sozinhas: um processo de limpeza, o **VACUUM**, recolhe o espaço depois. Uma única linha atualizada milhares de vezes por segundo, como um contador, deixa uma pilha de versões para trás. Aí vale guardar eventos e somar depois, ou acumular em memória e gravar de tempos em tempos.

### 4. Família dois: a árvore LSM, que acumula e arruma depois (≈ 1 min 10 s)

**TELA:** as escritas caem primeiro numa bandeja em memória, que se mantém ordenada. Quando a bandeja enche, ela vira um arquivo ordenado e imutável no disco: "arquivo 1", depois "arquivo 2", "arquivo 3". Em segundo plano, uma engrenagem junta os arquivos em um maior e descarta os valores velhos: "compactação". Uma leitura por "sensor-42" olha a bandeja e depois os arquivos, do mais novo ao mais antigo; um pequeno filtro na frente de cada arquivo diz "aqui não tem" e pula o arquivo.

**NARRAÇÃO:**
A segunda família é a **árvore LSM**. A ideia é nunca reescrever no lugar.
As escritas entram numa estrutura ordenada em memória, também protegida por um log. Quando ela enche, vai inteira para o disco como um arquivo ordenado, que nunca mais muda. Escrever vira, quase sempre, escrever em sequência. Por isso essa família aguenta volumes enormes de escrita.
O custo vai para a leitura e para a arrumação. Uma leitura pode precisar olhar vários arquivos, do mais novo ao mais antigo. Um **filtro de Bloom** na frente de cada arquivo ajuda: ele diz, com certeza, quando a chave não está ali.
E, em segundo plano, o banco junta arquivos pequenos em maiores e descarta o que foi sobrescrito. Isso se chama **compactação**, e ela disputa o disco com as consultas.
Cassandra, ScyllaDB e RocksDB estão nessa família. É ela que está por trás dos bancos wide-column da aula passada.

### 5. O que você abre mão (≈ 40 s)

**TELA:** uma balança. Prato "árvore B": "leitura previsível", "escrita reescreve páginas". Prato "LSM": "escrita em sequência", "leitura olha vários arquivos", "picos durante a compactação". Embaixo, um cartão: "teste com a SUA carga".

**NARRAÇÃO:**
A troca: a árvore B dá leitura previsível e paga na escrita. A LSM escreve muito rápido e paga na leitura e na compactação, que pode causar picos de lentidão justamente quando a carga está alta.
E não existe regra fixa de que uma é sempre melhor. Depende do seu padrão de acesso, do tamanho do dado e do disco. Testes genéricos enganam. **A escolha se confirma medindo com a sua carga.**

### 6. Da prática (≈ 55 s)

**TELA:** o caderninho do WAL da seção 3 ganha uma segunda seta, que sai dele em direção à peça **Busca**, passando por um worker. O rótulo: "o mesmo log que protege contra a queda alimenta a cópia". Depois, dois caminhões de entrega para o banco: um faz 50.000 viagens com uma linha cada, e um selo "confirma no disco" a cada viagem; o outro faz 50 viagens com mil linhas cada. Um rótulo: "agrupe antes de trocar de banco".

**NARRAÇÃO:**
Um detalhe que quem trabalha com isso usa todo dia: o WAL não serve só para sobreviver à queda. Ele é a lista, em ordem, de tudo o que mudou no banco. É esse log que as ferramentas de CDC leem para alimentar um motor de busca, sem abrir transação e sem disputar o banco. O preço: enquanto o leitor atrasa, o banco guarda o log para ele. Um leitor parado pode encher o disco da principal.
E, pela nossa experiência, para a maioria dos apps um banco relacional bem indexado aguenta. Um banco de família LSM entra quando um número de escrita, medido, pedir.
Antes disso, olhe como você grava. Cinquenta mil inserções por segundo, cada uma com a própria confirmação, obrigam o banco a esperar o disco cinquenta mil vezes. As mesmas linhas, em lotes de mil, são cinquenta confirmações. É comum o mesmo banco aguentar dez vezes mais só com isso.

### 7. Aprofundando (≈ 3 min 25 s)

**TELA:** o título "Aprofundando", com quatro etiquetas: "A1 qual família é o seu banco", "A2 lotes na prática", "A3 ver as versões velhas", "A4 o filtro de Bloom".

**NARRAÇÃO:**
Até aqui, o básico. Agora, como reconhecer a família do seu banco, como escrever em lote e medir, como enxergar as versões velhas e o que o filtro de Bloom garante.

#### A1 — Qual família é o seu banco

**TELA:** a tabela, linha por linha:

| Banco | Família do armazenamento principal |
|---|---|
| PostgreSQL | árvore B nos índices; a tabela é um amontoado de linhas (*heap*) com versões (§3) |
| MySQL (motor InnoDB) | árvore B+: a tabela é a própria árvore, pela chave primária |
| SQLite | árvore B |
| MongoDB (motor WiredTiger, o padrão) | árvore B |
| Cassandra, ScyllaDB, RocksDB, HBase | árvore LSM |

Depois, uma página de documentação genérica, capítulo "storage engine", com duas listas de palavras: "memtable · SSTable · compaction → LSM" e "páginas · page split → árvore B".

**NARRAÇÃO:**
Qual família é o seu banco? Os mais comuns estão na tela.
O PostgreSQL usa árvore B nos índices. A tabela em si é um amontoado de linhas, com versões, como você viu.
O MySQL, com o motor InnoDB, usa uma variação chamada árvore B mais: a tabela é a própria árvore, organizada pela chave primária.
O SQLite usa árvore B. O MongoDB, com o motor padrão, também.
E Cassandra, ScyllaDB, RocksDB e HBase usam árvore LSM.
Para confirmar na documentação oficial do seu banco, procure o capítulo sobre o motor de armazenamento. Se a documentação fala de memtable e de compactação, é LSM. Se fala de páginas e de dividir página, é árvore B.

#### A2 — Lotes na prática, e como medir

**TELA:** três jeitos de agrupar, do mais simples ao mais rápido:
```sql
-- 1. Muitas inserções numa transação só: uma confirmação no fim
BEGIN;
INSERT INTO leituras (sensor_id, horario, valor) VALUES (42, now(), 71.3);
-- … mais 999 inserções …
COMMIT;

-- 2. Um INSERT com várias linhas
INSERT INTO leituras (sensor_id, horario, valor) VALUES
  (42, now(), 71.3), (7, now(), 18.0), (42, now(), 71.9);

-- 3. Carga em massa: COPY (do psql, a variante \copy lê um arquivo do seu computador)
\copy leituras (sensor_id, horario, valor) FROM 'leituras.csv' WITH (FORMAT csv)
```
Ao lado, `\timing` ligado e um `Time: … ms` aparecendo sob cada comando, com o rótulo "compare o total". Depois, mil relógios de "esperar o WAL chegar ao disco" encolhendo para um só. Por fim, uma chave `synchronous_commit = off` com duas etiquetas: "serve: leituras de sensor repetidas a cada segundo" e, na cor de alerta, "nunca para dinheiro: perde frações de segundo se a máquina cair".

**NARRAÇÃO:**
No PostgreSQL, há três jeitos de agrupar escritas, do mais simples ao mais rápido.
Um: muitas inserções numa transação só, com uma confirmação no fim.
Dois: um único comando de inserção com várias linhas.
Três: a carga em massa, o comando COPY. Pelo psql, a variante com barra invertida lê um arquivo do seu computador.
Para medir no psql, ligue o "timing", e cada comando passa a mostrar quanto tempo levou. Compare o tempo total, não o de uma linha.
Por que o lote ajuda tanto? Na confirmação, o PostgreSQL espera o WAL chegar ao disco. Esse é o passo caro. Mil confirmações são mil esperas. Um lote de mil linhas é uma espera só.
O COPY vai além do lote. Em vez de o banco interpretar um comando por linha, e de o programa mandar cada comando e esperar a resposta, as linhas vêm num fluxo só. Por isso ele costuma ser o mais rápido dos três.
E existe ainda uma chave que faz a confirmação não esperar o disco. Ela não corrompe o banco. Mas, se a máquina cair, as transações confirmadas nos últimos instantes, frações de segundo, podem se perder. Serve para dado que você aceita perder um pouco, como leituras de sensor repetidas a cada segundo. Nunca para dinheiro.

#### A3 — Ver as versões velhas no PostgreSQL

**TELA:** a consulta:
```sql
SELECT relname, n_live_tup, n_dead_tup, last_autovacuum
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC
LIMIT 5;
```
Uma saída de exemplo com a tabela "contador" no topo: `n_live_tup` pequeno, `n_dead_tup` muitas vezes maior; as colunas ganham etiquetas "linhas vivas (estimativa)", "versões mortas esperando limpeza", "última limpeza automática". Depois, uma tabela inchada passando pelo VACUUM: o espaço interno fica livre para reuso, mas o arquivo no disco continua do mesmo tamanho. Carimbo final: "a solução duradoura é o desenho (eventos somados depois, ou total gravado de tempos em tempos)".

**NARRAÇÃO:**
Lembra do contador que gera uma versão nova a cada atualização? Dá para ver isso no PostgreSQL.
A consulta da tela lê uma visão de estatísticas e mostra, por tabela, três números. As linhas vivas, numa estimativa. As versões mortas, esperando limpeza. E a última vez que a limpeza automática passou.
Uma tabela pequena com muito mais versões mortas que linhas vivas é o sinal do contador: a limpeza não está acompanhando.
E um detalhe: o VACUUM comum libera o espaço para ser reusado dentro da tabela, mas em geral não devolve o arquivo ao sistema operacional. Por isso uma tabela inchada costuma continuar grande no disco, mesmo depois da limpeza.
A solução duradoura é o desenho, não limpar mais vezes: gravar eventos e somar depois, ou gravar o total de tempos em tempos.

#### A4 — O filtro de Bloom diz "não" com certeza, e "talvez" sem certeza

**TELA:** vários arquivos da árvore LSM, cada um com um pequeno porteiro, "filtro de Bloom". Uma chave chega. Porteiro 1: "com certeza não está" → o arquivo é pulado, sem leitura. Porteiro 2: "talvez esteja" → o arquivo é aberto; às vezes a chave está, às vezes não ("falso positivo"). Uma regra em destaque: "nunca diz 'não' para uma chave que está". Embaixo, duas consequências: "chave que não existe: barata" e "chave que existe: pode olhar mais de um arquivo".

**NARRAÇÃO:**
Por fim, o filtro de Bloom. Ele é um resumo pequeno das chaves de um arquivo. Perguntado por uma chave, ele responde uma de duas coisas: "com certeza não está", ou "talvez esteja".
No "não", o banco pula o arquivo, sem ler.
No "talvez", o banco abre o arquivo e confere. Às vezes, a chave não está lá: é o falso positivo.
O que ele nunca faz é responder "não" para uma chave que está.
Por isso, a leitura de uma chave que não existe fica barata. E a de uma chave que existe ainda pode precisar olhar mais de um arquivo.

### 8. Com a IA (≈ 1 min 15 s)

#### IA1 — o básico com a IA

**TELA:** o terminal de um assistente de IA (o exemplo é o Claude Code; qualquer assistente serve). O pedido: "Tenho 50 mil leituras de sensor por segundo para gravar. Explique o que acontece no disco numa árvore B e numa árvore LSM, e qual das duas serve para o meu caso." A resposta: "Árvore B: atualiza a página no lugar; cada escrita pequena regrava uma página inteira (amplificação de escrita). LSM: acumula em memória e grava em sequência, arrumando depois (compactação), o que favorece escrita e custa na leitura. Para 50 mil por segundo, troque para Cassandra." Ao lado, um cartão "confira": "árvore B × LSM ✓"; "WAL antes de qualquer uma das duas: não citou"; "'troque para Cassandra': qual número, medido? e as escritas estão em lote? ✗". Carimbo no canto: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. O exemplo é o Claude Code, mas vale para qualquer assistente.
O básico: descreva a sua carga de escrita e peça a explicação das duas famílias, e qual serve para o seu caso.
A explicação costuma vir certa: a árvore B reescreve a página no lugar, e a LSM acumula e arruma depois. Confira se ela lembrou do log, que vem antes das duas. E desconfie do salto. "Troque de banco" sem um número medido é palpite. Pergunte primeiro como você grava hoje: uma confirmação por linha, ou em lotes?

#### IA2 — aprofundando com a IA

**TELA:** um novo pedido: "Escreva a ingestão dos pontos dos sensores no PostgreSQL e a tabela com os índices." A resposta mostra um laço com "inserir uma linha · confirmar" dentro; o "confirmar" ganha um halo na cor de alerta e sai do laço; ao lado, as três saídas da A2: "transação com mil inserções", "INSERT com várias linhas", "`\copy`", e o `\timing` mostrando o total de cada uma. Depois, a tabela com sete índices, quatro deles riscados com a etiqueta "ninguém consulta por aqui". Por fim, a sugestão da IA: "para ganhar velocidade, use `synchronous_commit = off` em todo o banco"; "em todo o banco" ganha ✗: "inclusive nos pagamentos?".

**NARRAÇÃO:**
Agora, aprofundando. Peça à IA o script de ingestão e a tabela, e confira os vícios comuns.
A inserção linha a linha, com uma confirmação por linha, quando o caso pede lotes. Peça os três jeitos da parte dois e meça você o tempo total de cada um, com o timing ligado.
Índices demais: a IA tende a indexar tudo o que aparece num filtro, e cada índice é mais uma árvore para atualizar em toda escrita.
E a chave que não espera o disco. A IA às vezes sugere desligar a espera no banco inteiro, para ganhar velocidade. Para leituras de sensor, pode servir. Para dinheiro, nunca.
Se, depois disso, ela ainda propuser trocar de banco, pergunte qual número, medido, justifica a troca.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a árvore B atualiza no lugar e lê de forma previsível; a LSM acumula, escreve rápido e arruma depois. A escolha se confirma com a sua carga.
Na próxima aula: o banco que opera e o banco que responde relatórios.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A ingestão dos sensores grava cada ponto com um INSERT e uma confirmação própria, e o banco engasga em 8.000 escritas por segundo (valores de exemplo). Um colega quer migrar para um banco LSM. O que você testa antes, e por que isso pode resolver? *(→ §6, A2)*
2. Uma tabela de "visualizações" tem uma linha por produto, atualizada a cada visita, e ocupa dez vezes mais disco do que deveria. O que está acontecendo no PostgreSQL, e que desenho evita isso? *(→ §3, A3)*
3. Um banco de família LSM está com picos de lentidão de tempos em tempos, mesmo com carga constante. Qual é um suspeito provável? *(→ §4, §5)*

<details><summary>Respostas</summary>

1. Agrupar as escritas em lotes (por exemplo, mil linhas por confirmação, ou o comando de carga em massa do banco) e conferir os índices: cada confirmação espera o WAL chegar ao disco, e cada índice é mais uma árvore para atualizar. Com lotes, o mesmo banco costuma aguentar muito mais. Só se, medido depois disso, a escrita ainda não couber, a família LSM entra na conversa (§6; como fazer os lotes: A2).
2. Cada atualização cria uma nova versão da linha, e as velhas ficam até o VACUUM recolher; com milhares de atualizações por segundo, a limpeza não acompanha e a tabela incha. Desenho melhor: registrar cada visita como evento (linha nova) e somar depois, ou acumular em memória e gravar o total de tempos em tempos (§3; como ver as versões velhas: A3).
3. A compactação, que junta arquivos em segundo plano e disputa o disco com as consultas (§4, §5).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Descubra a família do banco que o seu projeto usa (árvore B ou LSM). Escreva em uma linha onde achou a resposta: documentação oficial, não blog. A parte A1 do "Aprofundando" diz a família dos bancos mais comuns e o que procurar na documentação.
2. Estime, com valores de exemplo, quantas escritas por segundo o seu projeto faz no pico. Compare com o caso dos cinquenta mil pontos por segundo: você está perto ou longe dessa realidade?
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, um script que insira um milhão de linhas numa tabela de teste do seu banco, uma vez sem índice e outra com dois índices, e meça o tempo. Antes de rodar, preveja qual vai ser mais lento e por quê; depois compare a previsão com o resultado. Para medir o tempo e gravar em lote, use o item A2.

## Frase-resumo

> **A árvore B atualiza no lugar e lê de forma previsível; a LSM acumula, escreve rápido e arruma depois. A escolha se confirma medindo com a sua carga.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Log | arquivo que só cresce: cada escrita é anotada no fim |
| Escrita sequencial | gravar um dado logo depois do outro no disco; bem mais barata que pular de lugar |
| Árvore B (*B-tree*) | páginas de tamanho fixo em poucos níveis, atualizadas no lugar |
| WAL (*write-ahead log*) | log de escrita antecipada: a mudança é anotada antes de mexer na página, para sobreviver a quedas |
| Árvore LSM (*log-structured merge-tree*) | acumula escritas em memória e grava arquivos ordenados e imutáveis, juntados depois |
| Compactação | juntar arquivos pequenos em maiores e descartar valores velhos, em segundo plano |
| Filtro de Bloom | estrutura pequena que diz, com certeza, quando uma chave não está num arquivo |
| Amplificação de escrita | quando uma escrita pequena obriga o banco a gravar muito mais no disco |
| VACUUM | no PostgreSQL, a limpeza que recolhe o espaço das versões velhas das linhas |
| Escrita em lote | gravar muitas linhas numa só confirmação, em vez de uma confirmação por linha |
| Confirmação (*commit*) | o momento em que o banco garante que a transação ficou gravada; no PostgreSQL, espera o WAL chegar ao disco |
| `COPY` | comando do PostgreSQL para carregar muitas linhas de uma vez, de um arquivo ou de um programa |
| Versão morta (*dead tuple*) | versão velha de uma linha, que ninguém mais enxerga e espera o VACUUM |
| autovacuum | o processo do PostgreSQL que roda o VACUUM sozinho, quando as versões mortas passam de um limite |
