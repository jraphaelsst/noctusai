# Aula 11.4 — Multi-líder e sem líder (quórum)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Dados distribuídos I: replicação e particionamento |
| Duração-alvo | ~5,1 min de narração (≈ 894 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno reconhece quando cada modelo aparece: multi-líder (várias regiões, aparelhos que editam sem rede, edição colaborativa) com o custo dos conflitos; sem líder com quórum ajustável (ONE / QUORUM / ALL), sabendo fazer a conta R + W > RF e o que ela **não** garante. |
| Pré-requisito | Aulas 11.2 e 11.3 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V28` [28:00–37:31] (nós num anel, fator de replicação, maioria como RF/2 + 1, nível de consistência escolhido por operação no código, régua entre disponibilidade e consistência; Discord usando um banco wide-column por anos) · DDIA cap. 5 (multi-líder: vários data centers, clientes offline, edição colaborativa, conflitos e resolução; sem líder: quóruns, w + r > n, limites do quórum, *sloppy quorum*, reparo na leitura) · documentação do Apache Cassandra (níveis de consistência ONE, QUORUM, ALL; *lightweight transactions*, escritas condicionais com Paxos) · documentação pública do DynamoDB (leitura eventual × fortemente consistente), do Azure Cosmos DB (níveis de consistência) e do MongoDB (*read concern* e *write concern*) · blog público de engenharia do Discord sobre como guardam mensagens (2017, Cassandra; 2023, migração para ScyllaDB) · DeCandia et al., "Dynamo" (SOSP 2007) · DDIA cap. 5 (reparo na leitura, anti-entropia; CRDT e transformação operacional) · documentação pública do DynamoDB (replicação com líder por partição) |
| Aplicação de referência | editor de documentos que funciona sem rede (estilo Google Docs offline) · banco wide-column guardando as mensagens do Discord, reais (ver `../../APLICACOES-DE-REFERENCIA.md`). Só o que é público; desenhos genéricos. |
| Precisão (METODOLOGIA §4) | (1) exemplo com RF = 3 e QUORUM = 2, o caso mais comum (a fonte usa RF = 10); (2) R + W > RF garante que a leitura cruza com a última escrita confirmada no caso normal, mas **não** dá a garantia forte (linearizabilidade): escritas simultâneas se resolvem por relógio, e escritas que falharam pela metade podem ficar num nó; (3) ajustar a consistência por operação não é raro (DynamoDB, Cosmos DB e MongoDB também deixam). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (14 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): CRDT e transformação operacional nomeados; reparo na leitura e anti-entropia; precisão "artigo do Dynamo (2007) ≠ DynamoDB de hoje (líder por partição)"; Discord: a troca posterior de banco da mesma família; bloco "Com a IA"; pergunta 1 virou cenário · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (a conta do quórum para qualquer fator: maioria, nós fora = RF − W, RF par não aguenta mais quedas, o quórum frouxo; Cassandra na prática: fator por espaço de chaves, `CONSISTENCY`, `LOCAL_QUORUM`, `nodetool repair`, escrita condicional; o último vence com relógios que discordam, com números; a régua no DynamoDB, MongoDB e Cosmos DB e um contador CRDT feito à mão); teste com ponteiros; narração sem mudança (893 palavras) |
| Produção (vídeo) | não produzida |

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

### 7. Com a IA (≈ 30 s)

**TELA:** uma janela de conversa genérica sugere "use QUORUM e o saldo fica consistente" e, em outro trecho, "leia o saldo, some, grave o novo saldo", os dois na cor de alerta. Ao lado, o cartão "R + W > RF ≠ uma máquina só" e o cartão "escrita condicional ou um líder com transação".

**NARRAÇÃO:**
Peça à IA a tabela de W e R para o seu fator de replicação, com quantos nós podem cair em cada caso. Ela acerta essa conta.
O erro aparece no passo seguinte. Ela trata QUORUM como se desse a garantia de uma máquina só, e propõe ler o saldo, somar e gravar de volta. Com duas escritas ao mesmo tempo, o último vence e uma some. Regra que não pode perder escrita pede escrita condicional ou um líder com transação.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: multi-líder escreve perto e sem rede, e paga com conflitos. Sem líder, você escolhe a consistência por operação; R mais W maior que o fator de replicação faz a leitura cruzar com a escrita, mas não faz milagre.
Na próxima aula: dividir os dados entre máquinas, o particionamento.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (14 perguntas, com gabarito): `banco-de-perguntas.md`.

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

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional, para depois do vídeo. Também é conteúdo da aula: o banco de perguntas pode apontar para estes itens (A1 a A4).

### A1 · A conta do quórum para qualquer fator de replicação

Três fórmulas cobrem tudo o que a aula pediu:

- **Maioria (QUORUM)** = metade do fator de replicação, arredondada para baixo, mais um. Com RF = 3: 1 + 1 = **2**. Com RF = 4: 2 + 1 = **3**.
- **Quantos nós podem estar fora sem travar a escrita** = RF − W. **E a leitura** = RF − R.
- **A leitura cruza com a escrita** quando R + W > RF.

Exemplo com RF = 3, escrevendo e lendo com o mesmo nível:

| Nível | W = R | R + W > 3? | nós fora sem travar |
|---|---|---|---|
| ONE | 1 | 2 > 3? não | 2 |
| QUORUM | 2 | 4 > 3? sim | 1 |
| ALL | 3 | 6 > 3? sim | 0 |

Por que a conta funciona: se a escrita foi confirmada em W nós e a leitura consulta R nós, e R + W é maior que o total, os dois grupos não cabem separados entre os RF nós: pelo menos um nó está nos dois. É o mesmo raciocínio de "duas maiorias sempre têm alguém em comum".

Repare num efeito do arredondamento: com RF par, a maioria custa um nó a mais e não aguenta mais quedas. RF = 4 aguenta 1 nó fora em QUORUM, igual a RF = 3. Por isso os fatores ímpares (3, 5) são os comuns.

Um aviso do livro DDIA: alguns bancos, quando os nós "certos" estão fora, aceitam a escrita em outros nós temporários (o quórum "frouxo"). Aí a conta R + W > RF deixa de garantir o cruzamento. Leia a documentação do seu banco sobre isso.

### A2 · No Cassandra, na prática

- **Fator de replicação** se define por espaço de chaves (o equivalente a um banco): `CREATE KEYSPACE loja WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};` guarda cada dado em 3 nós do data center `dc1`.
- **Nível por operação:** no terminal do Cassandra (`cqlsh`), `CONSISTENCY QUORUM;` vale para os comandos seguintes; nos programas, o driver deixa escolher a cada consulta (§4, §6).
- **Com mais de um data center**, existem níveis a mais: `LOCAL_QUORUM` (maioria só no data center local, sem esperar o outro lado do mundo) e `EACH_QUORUM` (maioria em cada um).
- **Anti-entropia** (§3): o comando `nodetool repair` compara as cópias entre os nós e copia o que falta. Roda como rotina agendada.
- **Escrita condicional** (§5): `INSERT … IF NOT EXISTS` ou `UPDATE contas SET saldo = 70 WHERE id = 7 IF saldo = 100;`. O banco roda um consenso só para essa operação (o Cassandra chama de *lightweight transaction*), com várias idas e voltas entre os nós: bem mais cara que uma escrita comum. Use só onde a regra exige.

### A3 · "O último vence" e os relógios que discordam

Exemplo (valores de exemplo): o relógio do nó B está 30 ms atrasado em relação ao do nó A.

- às 10:00:00,100 (hora real), o cliente 1 grava "estoque = 5" no nó A, que carimba **10:00:00,100**;
- às 10:00:00,110 (hora real, 10 ms depois), o cliente 2 grava "estoque = 4" no nó B, que carimba **10:00:00,080** (o relógio dele está 30 ms atrás).

Quando as cópias se encontram, "o último vence" pelo carimbo: vence o "5", que foi gravado **primeiro**. A escrita mais nova some sem erro nenhum. A regra geral: escritas mais próximas entre si do que a diferença entre os relógios podem ser ordenadas errado.

E o padrão "ler, somar, gravar" piora: dois clientes leem saldo 100 ao mesmo tempo, um soma 30 e grava 130, o outro soma 50 e grava 150. Um vence, e uma das somas some: é o problema dos dois Pix ao mesmo tempo da aula 3.3 §3, agora sem um banco único para travar a linha. Por isso a aula manda escrita condicional (A2) ou um líder com transação.

### A4 · A mesma régua em outros bancos, e um CRDT simples

A ideia de escolher a consistência por operação aparece com outros nomes (§6):

- **DynamoDB:** a leitura é eventualmente consistente por padrão; com `ConsistentRead=true`, ela é fortemente consistente e consome o dobro da capacidade de leitura.
- **MongoDB:** a escrita escolhe quantos nós confirmam (`writeConcern`, por exemplo `w: "majority"`) e a leitura escolhe o que aceita ver (`readConcern`, por exemplo `"majority"`).
- **Azure Cosmos DB:** cinco níveis nomeados, do mais forte ao mais fraco: *strong*, *bounded staleness*, *session*, *consistent prefix* e *eventual*.

**Um CRDT na mão (§2):** um contador de curtidas que funciona sem rede em vários aparelhos. Cada aparelho guarda **o seu próprio** contador. O total é a soma de todos. Para juntar duas cópias, fica, para cada aparelho, o **maior** valor visto. Exemplo: o celular viu {celular: 3, notebook: 1}; o notebook viu {celular: 2, notebook: 4}. Juntando: {celular: 3, notebook: 4}, total 7, em qualquer ordem de sincronização. Nenhum incremento se perde e não há conflito para ninguém resolver. É por isso que CRDTs servem para contadores, listas e texto colaborativo, mas não para "saldo não pode ficar negativo": essa regra precisa de alguém que diga não.
