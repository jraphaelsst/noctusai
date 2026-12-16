# Banco de perguntas — Aula 8.3 — Como os dados vão para o disco

> Documentação interna. Método: skill `escola-conteudo-e-perguntas`. Ponteiros: `→ §n` = seção n do roteiro; `→ An` = parte An da seção "Aprofundando" (narrada); `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### Conceitos
- Log: arquivo que só cresce; escrita sequencial barata, leitura = varrer → §2
- Todo banco = jeito de escrever + índice para achar → §2
- Árvore B: páginas fixas, níveis, atualização no lugar, divisão de página → §3
- WAL: anotar antes de mexer, para sobreviver à queda → §3
- Amplificação de escrita → §3
- MVCC: PostgreSQL grava versão nova da linha; MySQL guarda versões antigas à parte → §3
- VACUUM, autovacuum, versão morta → §3, A3
- Árvore LSM: memória ordenada → arquivos ordenados imutáveis → compactação → §4
- Filtro de Bloom ("não" certo, "talvez" incerto) → §4, A4
- WAL como fonte do CDC → §6
- Confirmação (*commit*) espera o WAL no disco; escrita em lote → §6, A2

### Números e contas
- 100 bytes mudados → página de 8 KB gravada ≈ 80× → §3
- 50.000 confirmações × 50 lotes de mil → §6
- "Dez vezes mais" com lotes (ordem de grandeza, experiência) → §6
- `n_dead_tup` × `n_live_tup` como razão de inchaço → A3
- `synchronous_commit = off`: perda possível de frações de segundo → A2

### Como fazer
- Descobrir a família do banco na documentação oficial (palavras a procurar) → A1
- Gravar em lote: transação única, `INSERT` de várias linhas, `COPY` / `\copy` → A2
- Medir no `psql` com `\timing` → A2
- Ver versões mortas e a última limpeza em `pg_stat_user_tables` → A3
- Trocar o contador por eventos somados depois, ou acumular e gravar de tempos em tempos → §3

### Julgamento
- Árvore B: leitura previsível, paga na escrita; LSM: escrita rápida, paga na leitura e na compactação → §5
- Não há regra fixa: confirme medindo com a sua carga → §5
- Relacional bem indexado aguenta a maioria; LSM quando um número medido pedir → §6
- Agrupar e cortar índices antes de trocar de banco → §6, §8
- `synchronous_commit = off` só para dado que se aceita perder; nunca dinheiro → A2

### Crenças erradas (com o caso que refuta)
- "Banco engasgou na escrita, então troque de banco" → lotes fazem 50.000 confirmações virarem 50 (§6)
- "Índice só ajuda" → cada índice é mais uma árvore para atualizar em toda escrita (§3, §8)
- "LSM é sempre melhor para escrever, então sempre melhor" → paga na leitura e nos picos da compactação (§5)
- "UPDATE no PostgreSQL muda a linha no lugar" → grava versão nova; as velhas esperam o VACUUM (§3)
- "Rodar VACUUM devolve o disco" → o comum libera para reuso, em geral não encolhe o arquivo (A3)
- "Filtro de Bloom diz onde a chave está" → só diz com certeza onde ela não está (A4)

### Casos reais
- Métricas de fábrica, 50.000 pontos/s (simulado) → §1
- Contador de visualizações incha a tabela → §3, teste
- Cassandra, ScyllaDB, RocksDB na família LSM; InnoDB árvore B+ → §4, A1
- WAL lido por ferramenta de CDC (gancho do E1) → §6

### Ligações
- Vem de: aula 3.4 (índices e árvore B), aula 8.2 (wide-column; CDC e slot de replicação → aula 8.2 A4)
- Vai para: 8.4 (colunar), 8.5 (escolher pelo padrão de acesso), módulo de replicação (o WAL de novo)
- Confunde-se com: LSM × wide-column (a LSM é o motor por trás; wide-column é o modelo de dados); WAL × backup

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar por que o log escreve rápido e lê devagar, e como a árvore B e a LSM resolvem a leitura de jeitos diferentes.
- **O2** calcular a amplificação de escrita de uma mudança pequena e o ganho de agrupar escritas em lotes.
- **O3** diferenciar árvore B de árvore LSM pelo custo de escrita, de leitura e de manutenção (VACUUM × compactação).
- **O4** encontrar a família do próprio banco e os sinais de versões mortas, e medir uma carga com `\timing`.
- **O5** decidir o que fazer antes de trocar de banco quando a escrita engasga (lotes, índices, desenho do contador).
- **O6** criticar afirmações erradas sobre WAL, VACUUM, filtro de Bloom e "o banco X é sempre mais rápido".

## Banco de perguntas

**P1 · O1 · explicar · → §2, §3**
Explique por que o log, sozinho, é ótimo para escrever e péssimo para ler, e o que a árvore B acrescenta para resolver a leitura.
- *Gabarito:* o log só anota no fim: escrita sequencial, barata. Mas não guarda nada organizado, então achar o valor mais recente de uma chave exige ler tudo. A árvore B mantém o dado em páginas ordenadas em poucos níveis: a leitura desce poucos níveis até a página certa. Em troca, cada escrita reescreve páginas no lugar.
- *Erro típico:* "o log é lento para ler porque é grande". É lento porque não tem ordem nem índice; um log pequeno também precisa ser varrido.

**P2 · O1 · explicar · → §3**
Para que serve o WAL, se o banco já grava a página no lugar? Explique com a queda de energia.
- *Gabarito:* se a luz cai no meio da reescrita de uma página, a página pode ficar pela metade. Com o WAL, a mudança foi anotada antes no log; ao voltar, o banco relê o log e termina o trabalho. O WAL é escrito em sequência, então é barato de garantir.
- *Erro típico:* "o WAL é uma cópia de segurança do banco". Ele é o registro das mudanças recentes para recuperar de uma queda, não um backup.

**P3 · O2 · calcular · → §3**
Num banco com páginas de 16 KB, cada atualização muda 64 bytes de uma linha. Qual a amplificação de escrita aproximada? Se a tabela tem 3 índices afetados pela atualização, o que piora?
- *Gabarito:* 16.384 ÷ 64 = 256×. Cada índice afetado é mais uma árvore com páginas para atualizar, então a quantidade de páginas gravadas por atualização sobe (até 4 páginas em vez de 1, nesse caso simplificado).
- *Erro típico:* fazer 64 ÷ 16.384 e achar "0,004×". A amplificação é o que se grava dividido pelo que se mudou.

**P4 · O2 · calcular · → §6, A2**
Uma ingestão faz 12.000 inserções por segundo, cada uma com a própria confirmação. Quantas esperas de disco por segundo isso gera? E em lotes de 500 linhas? E em lotes de 2.000?
- *Gabarito:* 12.000 esperas/s (uma por confirmação). Com 500 por lote: 12.000 ÷ 500 = 24/s. Com 2.000: 6/s. O passo caro (esperar o WAL chegar ao disco) cai na mesma proporção do tamanho do lote.
- *Erro típico:* achar que o lote diminui o volume de dados gravados. O volume é o mesmo; o que cai é o número de esperas.

**P5 · O4 · achar · → A1**
O projeto usa um banco que você não conhece. Como você descobre, na documentação oficial, se ele é da família árvore B ou LSM?
- *Gabarito:* abre o capítulo do motor de armazenamento (*storage engine*) e procura as palavras: "memtable", "SSTable", "compaction" indicam LSM; "pages", "page split", "B-tree" indicam árvore B. Documentação oficial, não blog.
- *Erro típico:* decidir pelo rótulo "NoSQL = LSM". O MongoDB, por exemplo, usa árvore B no motor padrão.

**P6 · O4 · achar · → A3**
A tabela `sessoes_ativas` parece grande demais. Que consulta você roda para ver se é inchaço por versões mortas, e que colunas olha?
- *Gabarito:* `SELECT relname, n_live_tup, n_dead_tup, last_autovacuum FROM pg_stat_user_tables WHERE relname = 'sessoes_ativas';`. Olha a razão `n_dead_tup` ÷ `n_live_tup` e quando o autovacuum passou por último.
- *Erro típico:* contar as linhas com `SELECT count(*)`. Conta só as vivas; as mortas, que ocupam o disco, não aparecem.

**P7 · O3 · diferenciar · → §3, §4, §5**
Diferencie a limpeza do PostgreSQL (VACUUM) da arrumação da árvore LSM (compactação): o que cada uma recolhe e que efeito colateral cada uma tem?
- *Gabarito:* o VACUUM recolhe o espaço das versões velhas das linhas que as atualizações deixaram para trás; se não acompanha, a tabela incha. A compactação junta arquivos imutáveis pequenos em maiores e descarta valores sobrescritos; enquanto roda, disputa o disco com as consultas e pode causar picos de lentidão.
- *Erro típico:* "são a mesma coisa com nomes diferentes". As duas arrumam o que a escrita deixou, mas sobre estruturas diferentes e com custos diferentes.

**P8 · O3 · diferenciar · → §2, §4; aula 8.2 §2**
Qual a diferença entre "árvore LSM" e "banco wide-column"? Um pode existir sem o outro?
- *Gabarito:* a LSM é o jeito de guardar no disco (motor de armazenamento); o wide-column é o modelo de dados (linhas agrupadas por chave de partição). Os bancos wide-column como o Cassandra usam LSM por baixo, mas a LSM também aparece em motores chave-valor como o RocksDB.
- *Erro típico:* "LSM é um tipo de banco NoSQL". É uma estrutura de disco, não um modelo de dados.

**P9 · O5 · decidir · → §6, §8, A2**
Um sistema de telemetria grava 15.000 pontos/s, um `INSERT` + confirmação por ponto, numa tabela com 6 índices, e a CPU do banco está folgada mas a escrita atrasa. O time quer migrar para o Cassandra. Em que ordem você ataca o problema?
- *Gabarito:* (1) agrupa em lotes (transação de centenas ou milhares de linhas, ou `COPY`), porque o gargalo provável é esperar o disco a cada confirmação; (2) corta índices que ninguém consulta, porque cada um é mais uma árvore por escrita; (3) mede de novo com `\timing` e a carga real. Só se, medido depois disso, a escrita ainda não couber, avalia um banco LSM.
- *Erro típico:* migrar primeiro. Troca de banco sem saber se o problema era o banco ou o jeito de gravar.

**P10 · O5 · decidir · → §3, A3**
Um app guarda "curtidas" como um contador numa linha por post, atualizado a cada curtida. Um post viral recebe 3.000 curtidas por segundo. Que problema você espera no PostgreSQL e que desenho propõe?
- *Gabarito:* cada atualização cria uma versão nova da linha; 3.000 por segundo deixam uma pilha de versões mortas que o VACUUM não acompanha (a tabela incha), além da disputa pela mesma linha. Desenho: gravar cada curtida como evento (linha nova) e somar depois, ou acumular em memória e gravar o total de tempos em tempos.
- *Erro típico:* "roda VACUUM com mais frequência". Alivia, mas o desenho continua gerando a pilha.

**P11 · O6 · refutar · → §5, §6**
Um colega diz: "LSM escreve mais rápido, então o nosso próximo banco deve ser LSM, para tudo". Responda.
- *Gabarito:* a LSM escreve rápido e paga na leitura (pode olhar vários arquivos) e nos picos da compactação. Não existe regra fixa: depende do padrão de acesso, do tamanho do dado e do disco. A maioria dos apps é bem atendida por um relacional bem indexado; LSM entra quando um número de escrita, medido com a própria carga, pedir.
- *Erro típico:* aceitar um teste genérico de outra empresa como prova. Testes genéricos enganam.

**P12 · O6 · refutar · → A4, §4**
Alguém explica: "o filtro de Bloom diz em que arquivo a chave está, por isso a leitura na LSM é rápida". O que está errado?
- *Gabarito:* o filtro só diz com certeza onde a chave **não** está. Quando ele diz "talvez", o banco abre o arquivo e confere, e às vezes ela não está lá (falso positivo). O ganho é pular os arquivos em que a chave certamente não está.
- *Erro típico:* trocar a direção da certeza. O "não" é certo; o "sim" é só "talvez".

**P13 · O4 · interpretar · → A3, §3**
Leia a saída:

| relname | n_live_tup | n_dead_tup | last_autovacuum |
|---|---|---|---|
| contadores | 1.200 | 2.400.000 | há 3 dias |
| pedidos | 5.800.000 | 41.000 | há 2 horas |

O que estes números dizem sobre cada tabela?
- *Gabarito:* `contadores` tem 1.200 linhas vivas e 2,4 milhões de versões mortas (2.000 por linha viva), e o autovacuum não passa há 3 dias: é o padrão do contador atualizado sem parar, e a tabela está inchada. `pedidos` tem menos de 1% de mortas e limpeza recente: saudável. Ação na primeira: rever o desenho (eventos ou gravação periódica), não só limpar.
- *Erro típico:* olhar só o tamanho e achar que `pedidos` é o problema por ser maior.

**P14 · O2 · interpretar · → A2, §6**
No `psql` com `\timing`, a carga de 100.000 linhas mediu: "um INSERT por confirmação: Time: 92.400 ms"; "transação única com os mesmos INSERTs: Time: 6.100 ms"; "`\copy` do CSV: Time: 900 ms". Explique cada salto.
- *Gabarito:* de 92,4 s para 6,1 s (~15×): saiu de 100.000 esperas pelo WAL no disco para uma só. De 6,1 s para 0,9 s (~7×): o `COPY` ainda evita o trabalho de interpretar 100.000 comandos separados e as idas e voltas de cada um. O dado gravado é o mesmo nos três.
- *Erro típico:* "o `COPY` grava menos dados". Grava os mesmos; corta esperas e trabalho por comando.

**P15 · O5 · interpretar · → §8, A2**
A ingestão de pedidos e de leituras de sensor está lenta, e você pede ajuda à IA. Ela responde: "Medi com `\timing`: cada `INSERT` leva ~2 ms, e o código confirma linha a linha. Duas mudanças: (1) agrupar em lotes de mil; (2) `ALTER SYSTEM SET synchronous_commit = off;` para o banco não esperar o disco." O que você aceita e o que você recusa?
- *Gabarito:* aceita (1): mil confirmações são mil esperas do WAL no disco; um lote de mil é uma espera só (e o `\copy`, se a carga vier de arquivo, é ainda mais rápido). Recusa (2) como está: `ALTER SYSTEM` desliga a espera no banco inteiro, inclusive nos pedidos; se a máquina cair, transações confirmadas nos últimos instantes podem se perder. Se quiser usar, só nas sessões ou transações das leituras de sensor (`SET synchronous_commit = off` ali), que se aceita perder um pouco; nunca para pedidos e dinheiro.
- *Erro típico:* recusar o `synchronous_commit` dizendo que "corrompe o banco". Não corrompe; o risco é perder as últimas confirmações.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4, P14 · O3: P7, P8 · O4: P5, P6, P13 · O5: P9, P10, P15 · O6: P11, P12.
- **Toda pergunta aponta seção que existe e ensina aquilo:** família do banco → A1; lotes, `COPY`, `\timing` → A2; `pg_stat_user_tables` → A3; "talvez" do Bloom → A4 (todos criados nesta revisão). P14 usa o fluxo único do `COPY` (sem um comando e uma resposta por linha), ensinado em A2.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 2 (P1, P2) · calcular 2 (P3, P4) · achar 2 (P5, P6) · diferenciar 2 (P7, P8) · decidir 2 (P9, P10) · refutar 2 (P11, P12) · interpretar 3 (P13, P14, P15). **Total: 15.**

## Revisão
- 2026-12-15 (revisão 2): mapa do assunto em 7 camadas; objetivos O1–O6; "Para aprofundar" A1 (família de cada banco e palavras a procurar na documentação), A2 (lotes na prática: transação, `INSERT` múltiplo, `COPY`/`\copy`, `\timing`, `synchronous_commit = off` e o que se perde), A3 (`pg_stat_user_tables`, autovacuum, VACUUM não encolhe o arquivo), A4 (filtro de Bloom: "não" certo, "talvez" incerto); glossário ganhou confirmação, `COPY`, versão morta, autovacuum. O exercício pedia "descobrir a família na documentação" e "medir o tempo" sem ensinar onde e como: agora aponta para A1 e A2. Narração sem mudança (922 palavras). Nenhum erro de precisão encontrado no conteúdo existente; a conta "~80×" do §3 é simplificação (o PostgreSQL grava a página no checkpoint, não a cada mudança) e fica como ordem de grandeza. Lacuna que fica: HOT updates e `fillfactor` não são ensinados nem cobrados.
- 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (§7), com A1–A4 narrados em TELA/NARRAÇÃO (595 palavras, ≈ 3 min 25 s); sem teto de tempo; narração total 1517 palavras (~8,7 min). Ponteiros `→ An` mantidos.
- 2026-12-15: ordem Da prática → Aprofundando → Com a IA; o "Com a IA" virou demonstração (IA1 o básico com a IA, IA2 aprofundando com a IA), com os erros típicos antigos mantidos na IA2. Ponteiros `→ §n` do Com a IA continuam válidos. Pergunta nova: P15 (interpretar a proposta da IA para acelerar a ingestão, → §8, A2). Total 15.
