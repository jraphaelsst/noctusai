# Aula 11.4 — Multi-líder e sem líder (quórum)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Dados distribuídos I: replicação e particionamento |
| Duração-alvo | ~11,6 min de narração (≈ 2.033 palavras a ~175 palavras/min; a seção "Aprofundando" tem ≈ 939 palavras; a seção "Com a IA" tem ≈ 281 palavras), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno reconhece quando cada modelo aparece: multi-líder (várias regiões, aparelhos que editam sem rede, edição colaborativa) com o custo dos conflitos; sem líder com quórum ajustável (ONE / QUORUM / ALL), sabendo fazer a conta R + W > RF e o que ela **não** garante. |
| Pré-requisito | Aulas 11.2 e 11.3 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V28` [28:00–37:31] (nós num anel, fator de replicação, maioria como RF/2 + 1, nível de consistência escolhido por operação no código, régua entre disponibilidade e consistência; Discord usando um banco wide-column por anos) · DDIA cap. 5 (multi-líder: vários data centers, clientes offline, edição colaborativa, conflitos e resolução; sem líder: quóruns, w + r > n, limites do quórum, *sloppy quorum*, reparo na leitura) · documentação do Apache Cassandra (níveis de consistência ONE, QUORUM, ALL; *lightweight transactions*, escritas condicionais com Paxos) · documentação pública do DynamoDB (leitura eventual × fortemente consistente), do Azure Cosmos DB (níveis de consistência) e do MongoDB (*read concern* e *write concern*) · blog público de engenharia do Discord sobre como guardam mensagens (2017, Cassandra; 2023, migração para ScyllaDB) · DeCandia et al., "Dynamo" (SOSP 2007) · DDIA cap. 5 (reparo na leitura, anti-entropia; CRDT e transformação operacional) · documentação pública do DynamoDB (replicação com líder por partição) · **Checagem de fatos 2026-12-15:** Discord: mensagens no Cassandra desde 2017 e troca para o ScyllaDB (mesma família) concluída em maio de 2022, post de 06/03/2023, https://discord.com/blog/how-discord-stores-trillions-of-messages (lido 2026-12-15) · DynamoDB com líder por partição (Multi-Paxos; só o líder atende escrita e leitura forte): Elhemali et al., USENIX ATC 2022, https://www.usenix.org/system/files/atc22-elhemali.pdf (lido 2026-12-15) |
| Aplicação de referência | editor de documentos que funciona sem rede (estilo Google Docs offline) · banco wide-column guardando as mensagens do Discord, reais (ver `../../APLICACOES-DE-REFERENCIA.md`). Só o que é público; desenhos genéricos. |
| Precisão (METODOLOGIA §4) | (1) exemplo com RF = 3 e QUORUM = 2, o caso mais comum (a fonte usa RF = 10); (2) R + W > RF garante que a leitura cruza com a última escrita confirmada no caso normal, mas **não** dá a garantia forte (linearizabilidade): escritas simultâneas se resolvem por relógio, e escritas que falharam pela metade podem ficar num nó; (3) ajustar a consistência por operação não é raro (DynamoDB, Cosmos DB e MongoDB também deixam). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (15 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): CRDT e transformação operacional nomeados; reparo na leitura e anti-entropia; precisão "artigo do Dynamo (2007) ≠ DynamoDB de hoje (líder por partição)"; Discord: a troca posterior de banco da mesma família; bloco "Com a IA"; pergunta 1 virou cenário · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; partes A1–A4 (a conta do quórum para qualquer fator: maioria, nós fora = RF − W, RF par não aguenta mais quedas, o quórum frouxo; Cassandra na prática: fator por espaço de chaves, `CONSISTENCY`, `LOCAL_QUORUM`, `nodetool repair`, escrita condicional; o último vence com relógios que discordam, com números; a régua no DynamoDB, MongoDB e Cosmos DB e um contador CRDT feito à mão); teste com ponteiros; narração sem mudança (893 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** a primária da aula 11.2, sozinha, recebendo todas as setas de escrita. Um mapa genérico: setas de escrita vindo de muito longe, com um relógio "+ 150 ms" (valores de exemplo). Depois, um notebook dentro de um avião, com o ícone de "sem rede", tentando escrever e recebendo um ✗.

**NARRAÇÃO:**
Até aqui, uma máquina só recebia todas as escritas: a primária. Isso é simples e evita muita dor de cabeça.
Mas pense em dois casos. Usuários em outro continente pagam uma viagem longa em toda escrita. E um notebook dentro de um avião, sem rede, não consegue falar com primária nenhuma.
Para esses casos existem dois outros modelos: **vários líderes**, ou **nenhum líder**.

### 2. Multi-líder e os conflitos (≈ 1 min 15 s)

**TELA:** dois Bancos de dados, "líder A" e "líder B", cada um com o rótulo de uma região, trocando setas entre si. Depois, um documento aberto em dois aparelhos sem rede. No aparelho 1, o título muda para "Relatório final"; no aparelho 2, para "Relatório v2". A rede volta, as duas mudanças se encontram no meio e piscam na cor de alerta com o rótulo "conflito". Três saídas aparecem: "o último vence (um se perde)" · "guardar os dois e perguntar" · "juntar automaticamente".

**NARRAÇÃO:**
No modelo **multi-líder**, mais de uma máquina aceita escritas, e elas trocam as mudanças entre si.
Ele aparece em três lugares. Em sistemas com uma base em cada região, para o usuário escrever perto de casa. Em aplicativos que funcionam sem rede: cada aparelho vira um pequeno líder e sincroniza quando a conexão volta. E em edição colaborativa, quando várias pessoas mexem no mesmo documento ao mesmo tempo.
O preço tem nome: **conflito**. Você muda o título do documento no avião, um colega muda o mesmo título no escritório. Quando os dois sincronizam, qual vale?
Existem três saídas. **O último vence**: simples, mas uma das edições some sem aviso. **Guardar as duas** e deixar a pessoa escolher. Ou juntar as edições automaticamente, com técnicas feitas para isso: a **transformação operacional** e as estruturas chamadas **CRDT**. É o que os editores colaborativos fazem.
A regra prática: **só use multi-líder se você precisa dele.** E, quando der, mande as escritas de cada registro sempre para o mesmo líder, para o conflito nem nascer.

### 3. Sem líder e a conta do quórum (≈ 1 min 25 s)

**TELA:** um anel com seis nós (bolinhas). Uma escrita chega e acende três nós vizinhos, com o rótulo "RF = 3: cada dado mora em 3 nós". Votação: dois nós levantam um ✓ e a escrita é confirmada com "W = 2". Depois, uma leitura consulta dois dos três nós, "R = 2"; um deles tem o valor novo, o outro o velho. A leitura escolhe o mais novo e, de volta, grava o valor novo no nó atrasado, com o rótulo "reparo na leitura". A conta aparece grande: "2 + 2 > 3".

**NARRAÇÃO:**
No modelo **sem líder**, qualquer réplica aceita a escrita. Bancos inspirados no artigo do Dynamo, que a Amazon publicou em 2007, como o Cassandra, funcionam assim. Cuidado com o nome: o DynamoDB, o serviço de nuvem de hoje, usa um líder por partição.
Cada dado mora em algumas máquinas. Esse número é o **fator de replicação**; o mais comum é três.
Quem escreve manda o dado para as três e espera um certo número de confirmações, o **W**. Quem lê consulta um certo número delas, o **R**, e fica com a versão mais nova.
A conta que importa: **se R mais W for maior que o fator de replicação, a leitura sempre encontra pelo menos uma máquina que recebeu a última escrita confirmada.** Com fator três, escrever em duas e ler de duas dá quatro, que é maior que três. É uma votação: dois de três é maioria, e duas maiorias sempre têm alguém em comum.
E a cópia que ficou para trás? Ela se acerta de dois jeitos. No **reparo na leitura**, quem lê nota a versão velha e grava a nova nela. Na **anti-entropia**, um processo de fundo compara as cópias e copia o que falta.

### 4. A régua: ONE, QUORUM, ALL (≈ 1 min)

**TELA:** padrão P18, a régua de consistência, de "disponível" a "consistente", com três marcas: ONE · QUORUM · ALL. O ponto de dado desliza pela régua e, a cada marca, os nós do anel acendem: um nó, dois nós, três nós. Embaixo de cada marca, "aguenta 2 nós fora" · "aguenta 1 nó fora" · "nenhum nó fora". Um cartão de saldo aparece sobre a marca ONE com um ✗ e "nunca aqui".

**NARRAÇÃO:**
Esses bancos deixam você escolher o número **a cada operação**, como uma régua que vai de disponível a consistente.
**ONE**: basta uma máquina responder. É o mais rápido e continua funcionando com duas das três fora do ar, mas pode devolver um valor velho.
**QUORUM**: a maioria, duas de três. Aguenta uma máquina fora e, junto com uma escrita em quórum, faz a conta fechar.
**ALL**: todas. É o mais forte, só que qualquer máquina fora do ar trava a operação.
Por isso a mesma aplicação pode ler o histórico de um chat com ONE e o resto com QUORUM. E pela mesma regra da aula onze ponto dois: um saldo nunca é conferido com ONE.

### 5. O que você abre mão (≈ 45 s)

**TELA:** duas escritas chegam ao mesmo tempo em nós diferentes, cada uma com um relógio de parede ligeiramente diferente; a de relógio "adiantado" vence e a outra some, com o rótulo "último vence, pelo relógio". Depois, uma escrita que conseguiu só um ✓ de três aparece "falhou", mas o nó que recebeu continua com o valor novo, em alerta.

**NARRAÇÃO:**
Agora a versão precisa, que muita explicação pula. O quórum **diminui** muito a chance de ler dado velho, mas não faz o banco se comportar como uma máquina só.
Duas escritas ao mesmo tempo na mesma chave são resolvidas, em geral, pelo relógio: o último vence, e relógios de máquinas diferentes discordam. Uma escrita que falhou no quórum pode ter ficado gravada num dos nós e aparecer depois.
A garantia forte, de que todo mundo vê uma única ordem de escritas, tem nome próprio e fica para o módulo doze. Quando uma regra de negócio depende dela, como saldo ou estoque, use um líder com transação. Alguns bancos sem líder, como o Cassandra, oferecem uma escrita condicional mais cara, que roda um consenso só para aquela operação.

### 6. Da prática (≈ 40 s)

**TELA:** um trecho de código genérico com uma linha destacada: `consistencia = QUORUM`, ao lado de uma escrita. Depois, cartões genéricos (sem logos): "banco sem líder" · "banco de documentos" · "banco gerenciado de nuvem", cada um com a sua própria régua.

**NARRAÇÃO:**
De quem trabalha com isso: poder escolher a consistência na própria linha de código, operação por operação, é uma ferramenta poderosa. O Discord guardou as mensagens dele por anos num banco desse tipo.
Depois, trocou por outro banco da mesma família, mantendo o mesmo modelo de dados.
Dois ajustes. Ajustar consistência não é raridade: vários bancos gerenciados de nuvem e bancos de documentos também deixam escolher. E o exemplo de livro usa fator três, não dez. Aprenda a conta com três, que é o que você vai encontrar.

### 7. Aprofundando (≈ 5 min 20 s)

**TELA:** os nós da aula recuam. Na frente, o título **Aprofundando** e quatro marcadores: "A1 · a conta do quórum", "A2 · no Cassandra", "A3 · o último vence e os relógios", "A4 · a régua em outros bancos e um CRDT".

**NARRAÇÃO:**
Até aqui, o básico: multi-líder e os conflitos, o banco sem líder, a conta do quórum e a régua de níveis. Agora, vamos aprofundar em quatro partes. A conta do quórum para qualquer número de cópias, como se faz no Cassandra, o problema dos relógios, e a mesma régua em outros bancos, com um CRDT feito à mão.

#### A1 — A conta do quórum para qualquer fator de replicação

**TELA:** três fórmulas.
- **Maioria (QUORUM)** = ⌊RF ÷ 2⌋ + 1 → RF 3: **2** · RF 4: **3**
- **nós fora sem travar** → escrita: RF − W · leitura: RF − R
- **a leitura cruza com a escrita** quando R + W > RF

**NARRAÇÃO:**
Três fórmulas cobrem tudo o que a aula pediu. Lembre: **RF**, o fator de replicação, é quantas cópias de cada dado existem.
A maioria, o QUORUM, é a metade do RF, arredondada para baixo, mais um. Com três cópias, dá dois. Com quatro, dá três.
Quantos nós podem estar fora sem travar a escrita? RF menos W, o número de nós que confirmam a escrita. E a leitura aguenta RF menos R, o número de nós que ela consulta.
E a leitura cruza com a escrita quando R mais W é maior que RF.

**TELA:** a tabela para RF = 3, escrevendo e lendo com o mesmo nível.

| Nível | W = R | R + W > 3? | nós fora sem travar |
|---|---|---|---|
| ONE | 1 | 2 > 3? não | 2 |
| QUORUM | 2 | 4 > 3? sim | 1 |
| ALL | 3 | 6 > 3? sim | 0 |

Ao lado, três nós; um grupo de 2 (a escrita) e outro grupo de 2 (a leitura) se sobrepõem em um nó, que acende.

**NARRAÇÃO:**
Na tela, a tabela para três cópias. Com ONE, a soma dá dois, que não passa de três: a leitura pode não ver a escrita, mas o sistema aguenta dois nós fora. Com QUORUM, dá quatro: cruza, e aguenta um fora. Com ALL, cruza, e não aguenta nenhum.
Por que a conta funciona? Se a escrita foi confirmada em W nós, a leitura consulta R nós, e a soma passa do total, os dois grupos não cabem separados. Pelo menos um nó está nos dois. É o mesmo raciocínio de "duas maiorias sempre têm alguém em comum".

**TELA:** RF 3 e RF 4 lado a lado em QUORUM: os dois com "1 nó fora". Um selo: "ímpares (3, 5) são os comuns". Embaixo, o aviso do livro DDIA: "quórum frouxo: a escrita vai para nós temporários → R + W > RF deixa de garantir".

**NARRAÇÃO:**
Repare num efeito do arredondamento. Com RF par, a maioria custa um nó a mais e não aguenta mais quedas. Quatro cópias aguentam um nó fora em QUORUM, igual a três. Por isso os fatores ímpares, três e cinco, são os comuns.
E um aviso do livro *Designing Data-Intensive Applications*. Alguns bancos, quando os nós certos estão fora, aceitam a escrita em outros nós, temporários. É o quórum **frouxo**. Aí a conta deixa de garantir o cruzamento. Leia a documentação do seu banco sobre isso.

#### A2 — No Cassandra, na prática

**TELA:** um terminal do Cassandra (`cqlsh`).
```sql
CREATE KEYSPACE loja WITH replication =
  {'class': 'NetworkTopologyStrategy', 'dc1': 3};
CONSISTENCY QUORUM;
```
Ao lado: "por consulta, no driver (§4, §6)" · "vários data centers: `LOCAL_QUORUM` (maioria só no local) · `EACH_QUORUM` (maioria em cada um)".

**NARRAÇÃO:**
No Cassandra, o fator de replicação se define por **espaço de chaves**, que é o equivalente a um banco. O primeiro comando da tela guarda cada dado em três nós do data center chamado "dc1".
O nível se escolhe por operação. No terminal, o segundo comando vale para os comandos seguintes. Nos programas, o driver deixa escolher a cada consulta.
Com mais de um data center, existem níveis a mais. LOCAL QUORUM pede maioria só no data center local, sem esperar o outro lado do mundo. EACH QUORUM pede maioria em cada um.

**TELA:** dois cartões. "anti-entropia (§3): `nodetool repair` · compara as cópias e copia o que falta · rotina agendada". E a escrita condicional (§5):
```sql
INSERT … IF NOT EXISTS;
UPDATE contas SET saldo = 70 WHERE id = 7 IF saldo = 100;
```
com o rótulo "*lightweight transaction*: consenso só para esta operação · várias idas e voltas · bem mais cara".

**NARRAÇÃO:**
A anti-entropia da seção três, aqui, é um comando de rotina, o nodetool repair. Ele compara as cópias entre os nós e copia o que falta. Roda agendado.
E a escrita condicional da seção cinco usa um IF no fim do comando. Leia o UPDATE da tela: muda o saldo para setenta só se ele ainda for cem.
Para isso, o banco roda um consenso entre os nós só para essa operação. O Cassandra chama de *lightweight transaction*. São várias idas e voltas entre os nós, bem mais caras que uma escrita comum. Use só onde a regra exige.

#### A3 — "O último vence" e os relógios que discordam

**TELA:** dois nós, com o selo "valores de exemplo". O relógio do nó B está 30 ms atrás do de A.
- hora real 10:00:00,100 → cliente 1 grava "estoque = 5" no nó A → carimbo **10:00:00,100**
- hora real 10:00:00,110 → cliente 2 grava "estoque = 4" no nó B → carimbo **10:00:00,080**

As cópias se encontram; "o último vence" pelo carimbo: fica o **5**. O "4", mais novo, some sem erro.

**NARRAÇÃO:**
Na seção dois, você viu a regra "o último vence". Ela depende dos relógios, e relógios discordam.
Um exemplo. O relógio do nó B está trinta milissegundos atrasado em relação ao do nó A.
O cliente um grava "estoque igual a cinco" no nó A, que carimba a hora certa.
Dez milissegundos depois, o cliente dois grava "estoque igual a quatro" no nó B. Mas o relógio de B está atrasado, e o carimbo sai vinte milissegundos antes do primeiro.
Quando as cópias se encontram, vence o carimbo maior. Vence o cinco, que foi gravado primeiro. A escrita mais nova some, sem erro nenhum.
A regra geral: escritas mais próximas entre si do que a diferença entre os relógios podem ser ordenadas errado.

**TELA:** dois clientes leem saldo 100. Um soma 30 e grava 130; o outro soma 50 e grava 150. Fica um só; uma soma some. Rótulo: "os dois Pix ao mesmo tempo (aula 3.3 §3), sem um banco único para travar a linha → escrita condicional (A2) ou líder com transação".

**NARRAÇÃO:**
E o padrão "ler, somar, gravar" piora tudo. Dois clientes leem saldo cem ao mesmo tempo. Um soma trinta e grava cento e trinta. O outro soma cinquenta e grava cento e cinquenta. Um vence, e uma das somas some.
É o problema dos dois Pix ao mesmo tempo, da aula três ponto três, agora sem um banco único para travar a linha. Por isso a aula manda usar a escrita condicional, ou um líder com transação.

#### A4 — A mesma régua em outros bancos, e um CRDT simples

**TELA:** três bancos, cada um com a sua régua (§6):
- **DynamoDB:** leitura eventual por padrão · `ConsistentRead=true` → forte, consome o dobro da capacidade de leitura
- **MongoDB:** `writeConcern` (ex.: `w: "majority"`) · `readConcern` (ex.: `"majority"`)
- **Azure Cosmos DB:** *strong* → *bounded staleness* → *session* → *consistent prefix* → *eventual*

**NARRAÇÃO:**
A ideia de escolher a consistência por operação aparece com outros nomes, em outros bancos.
No DynamoDB, a leitura é eventualmente consistente por padrão. Com uma opção ligada, ela passa a ser fortemente consistente, e consome o dobro da capacidade de leitura.
No MongoDB, a escrita escolhe quantos nós confirmam, por exemplo a maioria. E a leitura escolhe o que aceita ver, também por exemplo a maioria.
No Azure Cosmos DB, há cinco níveis com nome, do mais forte ao mais fraco. Estão na tela.

**TELA:** um celular e um notebook, cada um com um contador por aparelho.
- celular viu {celular: 3, notebook: 1}
- notebook viu {celular: 2, notebook: 4}
- junção = o **maior** de cada aparelho → {celular: 3, notebook: 4} → total **7**, em qualquer ordem
Ao lado: "serve para contadores, listas, texto colaborativo" ✓ · "saldo não pode ficar negativo" ✗ "precisa de alguém que diga não".

**NARRAÇÃO:**
Para fechar, um **CRDT** feito à mão, o tipo de dado que se junta sozinho, da seção dois. Um contador de curtidas que funciona sem rede, em vários aparelhos.
Cada aparelho guarda o seu próprio contador. O total é a soma de todos. Para juntar duas cópias, fica, para cada aparelho, o maior valor visto.
O celular viu três curtidas dele e uma do notebook. O notebook viu duas do celular e quatro dele. Juntando: três do celular, quatro do notebook. Total, sete, em qualquer ordem de sincronização.
Nenhum incremento se perde, e não há conflito para ninguém resolver.
É por isso que CRDTs servem para contadores, listas e texto colaborativo. Mas não servem para "saldo não pode ficar negativo". Essa regra precisa de alguém que diga não.

### 8. Com a IA (≈ 1 min 35 s)

**TELA:** os nós recuam. Na frente, o título **Com a IA** e dois marcadores: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". Embaixo, um terminal do Claude Code, com dois selos: "exemplo: Claude Code · vale o assistente que você usa" e "respostas da IA: exemplos ilustrativos".

**NARRAÇÃO:**
Por último, a aula de novo, agora com um assistente de IA. O curso mostra o Claude Code; serve o que você usa. Primeiro o básico, depois o aprofundado. A IA executa. Quem julga é você.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto:

> Usamos um banco sem líder, com fator de replicação 3. Que nível usar na escrita e na leitura do saldo da carteira? Quantos nós podem cair?

**TELA:** a resposta da IA:

```
escrita QUORUM (2) + leitura QUORUM (2) = 4 > 3 → a leitura sempre encontra a última escrita
com QUORUM, aguenta 1 nó fora
→ o saldo fica consistente, como num banco de uma máquina só
```

As duas primeiras linhas ganham ✓. A terceira fica na cor de alerta, com o cartão "R + W > RF ≠ uma máquina só (§5)".

**NARRAÇÃO:**
Comece pelo básico: peça a régua da seção quatro para o seu fator de replicação. A IA acerta essa conta. Dois mais dois é maior que três; a leitura cruza com a escrita; e um nó pode cair.
O erro aparece na última linha. Ela trata QUORUM como se desse a garantia de uma máquina só. Não dá. Escritas ao mesmo tempo costumam se resolver pelo relógio, e uma delas some. E uma escrita que falhou pode ter ficado num nó. É o que a seção cinco diz que você abre mão.

#### IA2 — aprofundando com a IA

**TELA:** o segundo pedido:

> Agora com fator de replicação 5. Monte a tabela de W e R, com quantos nós podem cair em cada caso. Depois escreva, no Cassandra, a operação "debitar 30 do saldo da carteira 7".

**TELA:** a resposta:

```
RF 5 · maioria = 3 · QUORUM/QUORUM: 3 + 3 = 6 > 5 · escrita e leitura aguentam 2 fora
debitar:
  SELECT saldo FROM carteira WHERE id = 7;          -- 100
  UPDATE carteira SET saldo = 70 WHERE id = 7;
```

A tabela ganha ✓ ("A1"). O par SELECT + UPDATE fica na cor de alerta: dois clientes leem 100 ao mesmo tempo, os dois gravam, e um débito some. Ao lado, a versão corrigida: `UPDATE carteira SET saldo = 70 WHERE id = 7 IF saldo = 100;`, com a etiqueta "escrita condicional (A2) ou um líder com transação".

**NARRAÇÃO:**
No aprofundado, peça o que A1 e A2 ensinaram: a tabela para outro fator de replicação e o comando no banco.
A tabela confere. Maioria de cinco é três; três mais três é maior que cinco; e dois nós podem cair. São as fórmulas de A1.
O comando, não. Ler o saldo, calcular e gravar de volta é o problema dos dois Pix ao mesmo tempo, sem um banco único para travar a linha. Com duas escritas juntas, o último vence e um débito some, como em A3. E repare: a IA escreveu isso logo depois de acertar a conta do quórum. A conta certa não protege a regra.
Regra que não pode perder escrita pede a escrita condicional de A2, com o IF no fim do comando: muda para setenta só se ainda for cem. Ou um líder com transação.
A IA acertou a aritmética. Você reconheceu onde a aritmética não basta.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: multi-líder escreve perto e sem rede, e paga com conflitos. Sem líder, você escolhe a consistência por operação; R mais W maior que o fator de replicação faz a leitura cruzar com a escrita, mas não faz milagre.
Na próxima aula: dividir os dados entre máquinas, o particionamento.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (15 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um app de anotações precisa funcionar no avião e sincronizar entre celular e notebook. Que modelo de replicação é esse, que problema vai aparecer, e que saída você escolheria para o texto das notas? (→ §2)
2. Com fator de replicação 3, escrever com W = 1 e ler com R = 1 garante ler a última escrita? E W = 2 e R = 2? Mostre a conta. (→ §3, A1)
3. Com quórum (R + W > RF), o banco passa a se comportar como uma máquina só? Por quê? (→ §5, A3)

<details><summary>Respostas</summary>

1. Multi-líder: cada aparelho aceita escritas sem rede e sincroniza depois. O problema é o conflito quando os dois aparelhos editam a mesma nota. "O último vence" apagaria uma edição sem aviso; para texto, juntar automaticamente (CRDT ou transformação operacional) ou guardar as duas versões e deixar a pessoa escolher (§2).
2. 1 + 1 = 2, que não é maior que 3: não garante. 2 + 2 = 4 > 3: a leitura cruza com pelo menos um nó que tem a última escrita confirmada (§3, A1).
3. Não. Escritas simultâneas costumam se resolver pelo relógio (o último vence) e uma escrita que falhou pode ter ficado num nó (§5, A3). O quórum reduz a leitura velha, mas não dá a garantia forte; regra de negócio que depende dela usa um líder com transação (ou, em bancos como o Cassandra, uma escrita condicional com consenso, mais cara, A2).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Monte uma tabela para fator de replicação **3** e **5**: para cada combinação de W e R (ONE, QUORUM, ALL), diga se R + W > RF e quantos nós podem estar fora do ar sem travar a escrita e a leitura.
2. Para cada operação, escolha ONE, QUORUM ou ALL e justifique: mostrar o histórico de um chat · registrar uma mensagem enviada · contar visualizações · conferir o saldo antes de pagar (dica: talvez a resposta seja "não use este banco para isso").
3. Opcional, com a IA que você usa: peça uma simulação pequena de três nós que resolvem conflito por "o último vence", com relógios que discordam por alguns milissegundos. Rode duas escritas simultâneas e veja qual some. Explique com suas palavras por que o quórum não evitou a perda.

## Frase-resumo

> **Multi-líder escreve perto e sem rede, e paga com conflitos. Sem líder, a consistência se escolhe por operação: R + W > RF faz a leitura cruzar com a escrita, mas não transforma o banco numa máquina só.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Multi-líder | modelo em que mais de uma máquina aceita escritas e elas trocam as mudanças |
| Conflito de escrita | duas escritas simultâneas no mesmo dado, aceitas por líderes diferentes |
| O último vence (*last write wins*) | resolver conflito ficando com a escrita de horário mais recente e descartando a outra |
| Sem líder (*leaderless*) | modelo em que qualquer réplica aceita escritas e leituras |
| Fator de replicação (RF) | em quantas máquinas cada dado é guardado |
| Quórum | número mínimo de confirmações (W) ou respostas (R); com R + W > RF, leitura e escrita se cruzam |
| Nível de consistência (ONE / QUORUM / ALL) | quantas réplicas precisam responder a uma operação, escolhido a cada operação |
| Linearizabilidade | a garantia forte de que todos veem uma única ordem de escritas, como numa máquina só (módulo 12) |
| CRDT | estrutura de dados feita para que cópias editadas separadamente se juntem sempre no mesmo resultado, sem conflito |
| Transformação operacional | técnica de editores colaborativos que ajusta cada edição às edições concorrentes antes de aplicá-la |
| Reparo na leitura (*read repair*) | quem lê de várias cópias nota a versão velha e grava a nova nela |
| Anti-entropia | processo de fundo que compara as cópias e copia o que falta |
| Escrita condicional | escrita que só acontece se uma condição ainda vale (`IF saldo = 100`); em bancos sem líder, roda um consenso só para aquela operação |
| LOCAL_QUORUM | nível de consistência do Cassandra: maioria das cópias só no data center local |
