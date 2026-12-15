# Aula 11.6 — Hot spots e rebalanceamento

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Dados distribuídos I: replicação e particionamento |
| Duração-alvo | ~11,9 min de narração (≈ 2.089 palavras a ~175 palavras/min; a seção "Aprofundando" tem ≈ 895 palavras; a seção "Com a IA" tem ≈ 304 palavras), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno prevê o que acontece quando uma partição recebe tudo (chave quente, faixa de tempo, usuários novos), escolhe o alívio certo (partição dedicada, sufixo aleatório na chave, cache e réplicas para leitura quente) e compara os jeitos de rebalancear (`% N` que move quase tudo, anel de hashing consistente, número fixo de partições maior que o de máquinas, com nós virtuais no anel); trata o cliente gigante de um SaaS (pedaço dedicado, chave composta, cota por cliente). |
| Pré-requisito | Aulas 6.6 (cache), 11.2 e 11.5 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V26` [15:30–18:01] (partição por ano: o pedaço do ano corrente pega fogo; baixa cardinalidade) e [18:01–20:00] (faixa por id de usuário: os usuários mais novos são os mais ativos) e [28:31–30:31] (mudar de 3 para 5 partições obriga a redistribuir; anel de hashing consistente; não implementar na mão) e [30:31–32:31] (a celebridade e a partição dedicada) · DDIA cap. 6 (*skew* e *hot spots*; sufixo aleatório na chave quente; rebalanceamento: por que não `hash % N`, número fixo de partições, partição dinâmica por faixa, rebalanceamento automático × manual) · Karger et al. (1997), hashing consistente · documentação pública do Cassandra (anel com nós virtuais), do MongoDB (divisão de faixas e balanceador) e do Elasticsearch (número fixo de *shards* primários) · blog público do Instagram (2012): milhares de shards lógicos em poucas máquinas · S1 (de passagem) · DeCandia et al., "Dynamo" (SOSP 2007), nós virtuais · documentação pública do Citus (inquilino grande isolado num pedaço próprio) e guias públicos de arquitetura multi-tenant dos provedores de nuvem (vizinho barulhento, cotas por inquilino) · **Checagem de fatos 2026-12-15:** `num_tokens` padrão de 256 para 16 no Cassandra 4.0: https://issues.apache.org/jira/browse/CASSANDRA-13701 e https://issues.apache.org/jira/browse/CASSANDRA-16979 (lido 2026-12-15) · vBuckets do Couchbase (1.024 com Couchstore no Linux/Windows; Magma 128 ou 1.024, escolhido na criação; 64 no macOS; versão 8.0): https://docs.couchbase.com/server/current/learn/buckets-memory-and-storage/vbuckets.html (lido 2026-12-15) · Contributor Insights do DynamoDB lista as chaves de partição mais acessadas e mais estranguladas: https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/contributorinsights_HowItWorks.html (lido 2026-12-15) |
| Aplicação de referência | post de uma celebridade (usuário-estrela genérico) · produto da Black Friday, reais (ver `../../APLICACOES-DE-REFERENCIA.md`). A celebridade é um tile genérico de "usuário-estrela"; nada de pessoa real na tela. |
| Precisão (METODOLOGIA §4) | (1) hashing consistente não é "como todo banco NoSQL faz": bancos no estilo Dynamo usam o anel; outros dividem faixas automaticamente ou usam um número fixo de partições e movem partições inteiras; (2) além da partição dedicada (o conselho da prática), a aula ensina o sufixo aleatório na chave quente, com leitura que junta os pedaços, e a regra de quando usar cada um; (3) a conta de `% 3 → % 5`: só 3 de cada 15 chaves ficam onde estavam (80% se movem). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (15 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): seção "a celebridade do SaaS: o cliente gigante" (vizinho barulhento; pedaço dedicado + chave composta + cota por cliente); nós virtuais no anel; bloco "Com a IA"; pergunta 1 virou o cenário do cliente gigante · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; partes A1–A4 (achar o ponto quente: carga por pedaço ÷ média e as chaves mais frequentes contadas no terminal; a conta do sufixo: N mínimo e o custo da leitura; quanto se move ao crescer em cada esquema: resto, anel com nós virtuais, partições fixas; que banco usa qual esquema e a cota por cliente com resposta 429); teste com ponteiros; narração sem mudança (968 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: a partição que acende (≈ 30 s)

**TELA:** quatro partições, P0 a P3, com carga parecida (barras baixas). Um tile genérico de "usuário-estrela" entra e cai em P2. Ele publica um post: uma chuva de pontos de dado (curtidas, comentários) despenca sobre P2, que ganha o halo de alerta (padrão P2). As outras três partições ficam quase paradas, com o rótulo "ociosas".

**NARRAÇÃO:**
Você escolheu uma boa chave, espalhou os usuários por hash, e a carga ficou equilibrada. Até que uma celebridade cria uma conta.
Ela publica um post, e milhões de curtidas e comentários chegam na mesma chave, e portanto no mesmo pedaço. Os outros pedaços ficam quase parados, e um deles derrete.
Isso tem nome: **ponto quente**, ou *hot spot*. Uma partição recebendo muito mais do que a parte dela.

### 2. De onde vem o ponto quente (≈ 1 min)

**TELA:** três quadros, um por causa. "Uma chave famosa": o usuário-estrela em P2. "Faixa por tempo": partições "2023", "2024", "2025", e só a de 2025 acesa, porque o feed lê o que é novo. "Faixa por id de usuário": P0 = usuários 0 a 1 milhão, P1 = 1 a 2 milhões, P2 = 2 a 2,5 milhões; P2 tem menos gente, mas é a mais acesa, com o rótulo "os mais novos são os mais ativos" (valores de exemplo).

**NARRAÇÃO:**
Pontos quentes costumam vir de três lugares.
**Uma chave famosa**, como a celebridade, ou um produto em promoção na Black Friday.
**Faixa por tempo.** Se cada ano mora num pedaço, quase todo mundo lê e escreve no pedaço do ano corrente, porque o feed mostra o que é novo. Os anos antigos dormem.
E um caso que só aparece na prática: **faixa por identificador de usuário.** O último pedaço, com os usuários mais recentes, tem menos gente e mesmo assim é o mais carregado. Usuários novos costumam ser os mais ativos; muitos dos antigos já foram embora.
A lição: a quantidade de dados não basta para prever a carga. **O comportamento do usuário decide onde a carga cai.**

### 3. Como aliviar a chave quente (≈ 1 min 10 s)

**TELA:** três saídas, em cartões. "Partição dedicada": o usuário-estrela ganha um cilindro só dele, maior. "Sufixo aleatório": a chave "post-123" vira "post-123#0" … "post-123#9", as curtidas se espalham por dez partições, e na leitura dez setas voltam e se somam num total. "Leitura quente": a página do produto da Black Friday atendida por um Cache e por réplicas tracejadas, sem mexer na partição.

**NARRAÇÃO:**
Há três saídas, e cada uma serve a um caso.
**Partição dedicada.** A celebridade, ou o cliente gigante, ganha um pedaço só dela, numa máquina mais forte. É simples e funciona bem quando você sabe quem são os poucos gigantes.
**Sufixo aleatório na chave.** Em vez de gravar todas as curtidas em "post cento e vinte e três", você grava em "post cento e vinte e três, cerquilha zero" até "cerquilha nove", sorteando o final. As escritas se espalham por dez pedaços. O preço vem na leitura: para saber o total, é preciso ler os dez e somar. Por isso só se usa nas poucas chaves que você sabe que são quentes.
**E se o calor é de leitura,** como a página de um produto na Black Friday, a partição nem é a ferramenta certa. Cache e réplicas resolvem antes.
A regra: **leitura quente, cache e réplicas; escrita quente em poucas chaves, sufixo; um gigante conhecido, pedaço dedicado.**

### 4. A celebridade do SaaS: o cliente gigante (≈ 1 min)

**TELA:** o quadro da aula 11.5: empresas clientes caindo inteiras em P0 a P3 pela chave "empresa_id". Uma empresa nova, desenhada como um tile de prédio bem maior, cai em P1, que acende com o halo de alerta e o rótulo "40% do tráfego (valores de exemplo)". As outras empresas de P1 ficam lentas, com o rótulo "vizinhos barulhentos". Duas saídas aparecem: o prédio grande ganha um cilindro só dele, "pedaço dedicado"; e, para a tabela maior dele, a chave vira "empresa_id + loja_id", espalhando essa tabela por vários pedaços. Um medidor "cota por cliente" aparece na frente do Balanceador.

**NARRAÇÃO:**
Num software vendido para empresas, a celebridade tem outra cara: um **cliente gigante**. A chave por empresa, que a aula passada recomendou, funciona enquanto cada cliente cabe num pedaço. Um dia entra uma rede com milhares de lojas, e um único cliente vira quarenta por cento do tráfego.
O pedaço dele esquenta, e os outros clientes do mesmo pedaço sofrem junto. É o problema do **vizinho barulhento**.
Três respostas, que costumam vir juntas. O gigante ganha um pedaço dedicado. As tabelas enormes dele ganham uma chave composta, empresa mais loja, para se espalharem por vários pedaços. E cada cliente ganha uma **cota**, um limite de requisições, para que nenhum consiga derrubar os vizinhos.

### 5. Rebalancear: mudar o número de pedaços (≈ 1 min 35 s)

**TELA:** quinze pontos de dado numerados de 0 a 14 distribuídos por `% 3` em três partições. A etiqueta muda para `% 5`: doze dos quinze pontos saltam para outra partição, e um contador mostra "12 de 15 = 80% mudaram de lugar". Depois, um anel (padrão P8): cinco servidores marcados no anel e os pontos de dado em volta; cada ponto anda no sentido do relógio até o primeiro servidor. O ponto "canal 42" cai sempre no mesmo servidor. Um sexto servidor entra no anel e só os pontos do arco vizinho mudam de dono; "canal 42" continua onde estava. Em seguida, cada servidor se espalha em várias marcas menores pelo anel, com o rótulo "nós virtuais", e os arcos ficam de tamanho parecido. Por fim, mil quadradinhos numerados sobre quatro máquinas; uma quinta máquina entra e recebe quadradinhos inteiros, sem que nenhum ponto mude de quadradinho.

**NARRAÇÃO:**
O sistema cresceu, e três pedaços viraram pouco. Você adiciona dois. O que acontece com o hash e o resto da divisão?
Com três pedaços, o resto da divisão por três decidia o destino. Agora é por cinco, e o resto muda para quase todo mundo. A conta: só três de cada quinze chaves ficam onde estavam. **Oitenta por cento dos dados precisam mudar de máquina**, com o sistema no ar.
Existem jeitos melhores.
**O anel de hashing consistente.** Servidores e chaves viram pontos num círculo, e cada chave pertence ao primeiro servidor que aparece seguindo o sentido do relógio. A mesma chave sempre cai no mesmo servidor. Quando entra um servidor novo, ele só pega uma parte das chaves do vizinho. O resto não se mexe.
Um detalhe que o desenho simples esconde: com poucos servidores, os arcos do anel saem de tamanhos muito diferentes, e um servidor fica com muito mais chaves. Por isso cada servidor real aparece no anel muitas vezes, como **nós virtuais**. Os arcos ficam parecidos, e um servidor novo pega um pouco de cada vizinho.
**Muitos pedaços desde o início.** Você cria mil partições lógicas e coloca centenas em cada máquina. A chave nunca muda de partição; quando entra uma máquina, você move partições inteiras. É o que o Instagram fez, como vimos na primeira aula do módulo.

### 6. O que você abre mão (≈ 30 s)

**TELA:** uma partição sendo copiada para uma máquina nova, com uma barra de progresso e setas de leitura e escrita chegando ao mesmo tempo. Um medidor "rede" e um "latência" sobem.

**NARRAÇÃO:**
Rebalancear sempre custa. Mover dados ocupa rede e disco enquanto o sistema atende os usuários, e a latência sobe durante a mudança.
Por isso a mudança se faz aos poucos, fora do pico, e medindo. E toda técnica de alívio que vimos, do sufixo ao pedaço dedicado, é complexidade a mais no código, que só se paga onde a carga foi medida.

### 7. Da prática (≈ 45 s)

**TELA:** três cartões genéricos, sem logos: "anel" · "faixas que se dividem sozinhas" · "número fixo de partições". Depois, um alarme de "máquina lenta" disparando um rebalanceamento automático, que deixa outra máquina lenta, que dispara outro, com um ✗ e o rótulo "efeito cascata".

**NARRAÇÃO:**
De quem já viveu isso: a celebridade é um problema real, e a partição dedicada é uma resposta pragmática. E implementar o anel na mão é reinventar a roda; os bancos que particionam sozinhos já fazem isso.
Um ajuste de precisão: nem todo banco usa o anel. Uns dividem faixas automaticamente quando elas crescem. Outros usam um número fixo de partições e movem partições inteiras.
E um cuidado: rebalanceamento totalmente automático, disparado por uma máquina que parece lenta, pode piorar tudo em cascata. Muitos times preferem que uma pessoa aprove a mudança.

### 8. Aprofundando (≈ 5 min 5 s)

**TELA:** a partição que acende, da abertura, recua. Na frente, o título **Aprofundando** e quatro marcadores: "A1 · achar o ponto quente", "A2 · a conta do sufixo", "A3 · quanto se move", "A4 · qual banco usa o quê, e a cota".

**NARRAÇÃO:**
Até aqui, o básico: de onde vem o ponto quente, como aliviar a chave quente, o cliente gigante e o rebalanceamento. Agora, vamos aprofundar em quatro partes. Como achar o ponto quente com duas medidas, a conta do sufixo aleatório, quanto se move em cada esquema ao crescer, e qual banco usa qual esquema, com a cota por cliente.

#### A1 — Achar o ponto quente: duas medidas

**TELA:** quatro pedaços com barras de carga, com o selo "valores de exemplo". A linha "parte justa = 25%" corta as barras; um pedaço chega a 40%. A conta: 40 ÷ 25 = **1,6 vez** a parte dele. Uma faixa de alerta: "acima de 1,5 a 2 vezes, de forma persistente → investigar".

**NARRAÇÃO:**
Antes de escolher entre as saídas da seção três, você precisa de dois números: a carga por pedaço e as chaves que mais aparecem. Veja como obtê-los e lê-los.
A primeira medida é a carga por pedaço, comparada com a média. Some as requisições, ou o uso de processador, de cada pedaço num intervalo, e divida pela média.
Com quatro pedaços, a parte justa de cada um é vinte e cinco por cento. Um pedaço com quarenta por cento está com uma vez e seis décimos a parte dele.
Acima de uma vez e meia a duas vezes, de forma persistente, vale investigar. São valores de exemplo; o limite certo é o que o seu pedaço aguenta.

**TELA:** um terminal:

```bash
cut -d' ' -f5 acesso.log | sort | uniq -c | sort -rn | head
```

Cada comando da linha acende, na ordem, com o rótulo: "pega a 5ª coluna" · "agrupa os iguais" · "conta cada um" · "do maior para o menor" · "os dez primeiros". O resultado mostra uma chave com contagem muito maior que as outras. Nota: "DynamoDB: Contributor Insights lista as chaves mais acessadas".

**NARRAÇÃO:**
A segunda medida são as chaves que mais aparecem. Se o log de acesso tem a chave numa coluna, a contagem sai no terminal. No exemplo, a chave está na quinta coluna, separada por espaços.
Leia a linha da tela da esquerda para a direita. O cut pega a coluna. O sort agrupa os iguais. O uniq com "c" conta cada um. O segundo sort ordena do maior para o menor. E o head mostra os dez primeiros.
Alguns bancos gerenciados mostram isso pronto. No DynamoDB, um recurso chamado Contributor Insights lista as chaves mais acessadas.

**TELA:** dois diagnósticos lado a lado. "Pedaço quente + **uma** chave dominando → chave quente → sufixo, pedaço dedicado ou cache". "Pedaço quente + carga espalhada em muitas chaves → faixa ou distribuição ruim → rever a chave ou dividir o pedaço". Embaixo, a pergunta: "leitura ou escrita? (§3)".

**NARRAÇÃO:**
Agora, leia as duas medidas juntas.
Pedaço quente com uma chave dominando: é uma chave quente. A saída é o sufixo, um pedaço dedicado ou um cache.
Pedaço quente com a carga espalhada entre muitas chaves: o problema é a faixa ou a distribuição. Reveja a chave de partição, ou divida o pedaço.
E sempre a pergunta da seção três: o calor é de leitura ou de escrita?

#### A2 — A conta do sufixo aleatório

**TELA:** a chave quente `campanha-9` se abrindo em `campanha-9#0` … `campanha-9#7`, com o selo "valores de exemplo".
- chave quente: **18.000 escritas/s**
- cada pedaço aguenta, com folga: **5.000/s** para uma chave
- N mínimo = 18.000 ÷ 5.000 = 3,6 → **4** · com margem: **8**
- o preço: N = 8 × 2.000 leituras/s do total = **16.000 leituras/s** nos pedaços → se pesa: total em cache, recalculado a cada poucos segundos

**NARRAÇÃO:**
Na seção três, você viu que o sufixo espalha a escrita de uma chave por N pedaços, e multiplica a leitura por N. Como escolher o N? Com uma conta, com valores de exemplo.
A chave quente recebe dezoito mil escritas por segundo. Cada pedaço aguenta, com folga, cinco mil por segundo para uma chave. Dezoito mil dividido por cinco mil dá três vírgula seis. Arredonde para cima: quatro. Com margem para o pico crescer, oito.
Agora, o preço. Toda leitura do total dessa chave passa a ler N pedaços e somar. Com N igual a oito e duas mil leituras por segundo do total, são dezesseis mil leituras por segundo nos pedaços.
Se essa conta pesa, guarde o total num cache, recalculado a cada poucos segundos.

**TELA:** duas regras: "só as chaves medidas como quentes (lista explícita)" · "sufixo com limite conhecido, `#0` a `#7`; nunca um número sem limite".

**NARRAÇÃO:**
E duas regras práticas. Aplique o sufixo só às chaves medidas como quentes, numa lista explícita.
E escolha o sufixo de um jeito que a leitura saiba quais existem, como de zero a sete. Nunca um número sem limite, porque aí a leitura não sabe onde procurar.

#### A3 — Quanto se move em cada esquema, ao crescer

**TELA:** três esquemas, cada um com uma barra "o que se move".
- **resto da divisão, N → N + 1 pedaços:** fica ~1 em N + 1 · 4 → 5: **movem 80%** · 9 → 10: **90%**
- **anel com nós virtuais, N → N + 1 servidores:** o novo recebe ~1 ÷ (N + 1) · 3 → 4: **~25%** · 9 → 10: **~10%**
- **partições fixas, M → M + 1 máquinas:** 1.000 partições em 4 máquinas (250 cada) → a 5ª fica com 200 (50 de cada) → **20%**, em blocos inteiros

**NARRAÇÃO:**
Agora, quanto se move em cada esquema da seção cinco, quando o sistema cresce.
Com o resto da divisão, indo de N para N mais um pedaços, só fica no lugar cerca de uma chave em cada N mais um. De quatro para cinco pedaços, ficam vinte por cento, e movem oitenta. De nove para dez, movem noventa. Quanto maior o sistema, pior.
No anel com nós virtuais, o servidor novo recebe mais ou menos a parte justa dele, um sobre N mais um das chaves, um pouco de cada vizinho. De três para quatro servidores, movem cerca de vinte e cinco por cento. De nove para dez, cerca de dez. É a conta que o exercício pede para conferir.
Com partições fixas, as chaves nunca mudam de partição. Só partições inteiras mudam de máquina. Com mil partições em quatro máquinas, duzentas e cinquenta em cada, uma quinta máquina fica com duzentas, tiradas cinquenta de cada. Movem vinte por cento dos dados, em blocos inteiros.
O limite desse esquema: o número de partições é a quantidade máxima de máquinas. Por isso, ele precisa nascer grande.

#### A4 — Qual banco usa qual esquema, e a cota por cliente

**TELA:** três colunas, com a nota "exemplos públicos; confira a versão que você usa".
- **anel com nós virtuais:** Cassandra (vários *tokens* por nó; padrão caiu de 256 para 16 na versão 4.0)
- **número fixo de partições:** Elasticsearch (pedaços primários escolhidos na criação; mudar exige recriar ou dividir o índice) · Couchbase (número fixo de *vBuckets* por balde, escolhido na criação: 1.024 no Linux e no Windows; o motor Magma também aceita 128)
- **faixas que se dividem sozinhas:** MongoDB · HBase · DynamoDB

**NARRAÇÃO:**
Para fechar, exemplos públicos do ajuste de precisão da seção sete. Confira sempre a versão que você usa.
O anel com nós virtuais é o do Cassandra. Cada nó tem vários pontos no anel, chamados *tokens*. O número padrão caiu de duzentos e cinquenta e seis para dezesseis na versão quatro.
O número fixo de partições aparece no Elasticsearch, onde o número de pedaços principais de um índice é escolhido na criação, e mudá-lo exige recriar ou dividir o índice. E no Couchbase, com um número fixo de pedaços, escolhido quando se cria o balde: em geral, mil e vinte e quatro.
As faixas que se dividem sozinhas, ao crescer, estão no MongoDB, no HBase e no DynamoDB.

**TELA:** a API conta as requisições do cliente por minuto num contador rápido (cache). O contador passa do limite do plano; a resposta volta **429 · muitas requisições**, com "tente de novo em 30 s". Ao lado, o cliente gigante no pedaço dedicado dele, com um limite maior.

**NARRAÇÃO:**
E a cota por cliente, da seção quatro, na prática. Conte as requisições de cada cliente por janela de tempo, por exemplo por minuto, num contador rápido, como um cache.
Passou do limite do plano dele, a API responde com o código quatrocentos e vinte e nove, "muitas requisições", e informa quando tentar de novo.
O limite vem do contrato e da medida. Um cliente gigante pode ter um limite maior, desde que esteja no pedaço dedicado dele.

### 9. Com a IA (≈ 1 min 45 s)

**TELA:** a partição que acende recua. Na frente, o título **Com a IA** e dois marcadores: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". Embaixo, um terminal do Claude Code, com dois selos: "exemplo: Claude Code · vale o assistente que você usa" e "respostas da IA: exemplos ilustrativos".

**NARRAÇÃO:**
Por último, a aula de novo, agora com um assistente de IA. O curso mostra o Claude Code; serve o que você usa. Primeiro o básico, depois o aprofundado. A IA executa. Quem julga é você.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto:

> Um dos nossos quatro pedaços está muito mais carregado que os outros. O que fazer?

**TELA:** a resposta da IA:

```
1. aplique um sufixo aleatório (#0 a #9) em todas as chaves
2. rebalanceie automaticamente sempre que o processador de um pedaço passar de 80%
```

As duas linhas ficam na cor de alerta. Ao lado, os cartões de conferência: "qual chave está quente? qual número?" · "leitura ou escrita? (§3)" · "uma pessoa aprova a mudança (§7)".

**NARRAÇÃO:**
Comece pelo básico, e repare no pedido: ele não tem número nenhum. A resposta veio mesmo assim, com dois exageros comuns.
O primeiro: sufixo aleatório em todas as chaves. Toda leitura passa a juntar dez pedaços, para resolver um problema que talvez seja de três chaves. E, se o calor for de leitura, a regra da seção três nem manda sufixo: manda cache e réplicas.
O segundo: rebalanceamento automático disparado por uso de processador. É a receita do efeito cascata, da seção sete. Muitos times preferem que uma pessoa aprove a mudança.
A correção começa pelas perguntas: o calor é de leitura ou de escrita? De uma chave, ou de uma faixa? Sem esses números, a IA só pode chutar.

#### IA2 — aprofundando com a IA

**TELA:** o segundo pedido, com os números:

> O pedaço 2 está com 40% da carga; os outros, perto de 20%. A contagem do log mostra a chave campanha-9 dominando, com 18.000 escritas por segundo. Cada pedaço aguenta 5.000 por segundo para uma chave, e o total da campanha é lido 2.000 vezes por segundo. Quantos sufixos? Qual o preço na leitura? E se em vez disso passarmos de 4 para 5 pedaços, com o resto da divisão, quanto se move?

**TELA:** a resposta:

```
diagnóstico: pedaço 2 com 1,6 vez a parte justa (40 ÷ 25) · uma chave dominando → chave quente
sufixos: 18.000 ÷ 5.000 = 3,6 → 3
leitura: sem custo extra
4 → 5 pedaços: movem 20% dos dados
```

O diagnóstico ganha ✓ ("A1"). As outras três linhas ficam na cor de alerta, com a correção: "3,6 → arredonda para **cima**: 4 · com margem, 8 (A2)" · "8 × 2.000 = **16.000 leituras/s** nos pedaços → total em cache (A2)" · "resto da divisão, 4 → 5: movem **80%**; 20% é o das partições fixas (A3)".

**NARRAÇÃO:**
No aprofundado, os números entram, e você pede o que A1, A2 e A3 ensinaram.
O diagnóstico confere: quarenta sobre vinte e cinco, uma vez e seis décimos a parte justa, com uma chave dominando. É chave quente, e o sufixo vale só para ela.
As contas, não. Três vírgula seis sufixos arredonda para cima: com três, cada pedaço receberia seis mil por segundo, acima do que aguenta. Quatro é o mínimo; com margem, oito.
O preço na leitura existe. Com oito sufixos, cada leitura do total junta oito pedaços: dezesseis mil leituras por segundo. Se pesa, o total vai para um cache, recalculado a cada poucos segundos.
E vinte por cento é o número das partições fixas. Com o resto da divisão, de quatro para cinco pedaços, movem oitenta por cento dos dados.
A IA fez as contas em segundos. Três das quatro, quem acertou foi você.

### 10. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o quadro "arquitetura atual" do módulo inteiro: primária com réplicas tracejadas, partições P0 a P3, e o anel ao lado.

**NARRAÇÃO:**
Resumindo: o comportamento do usuário decide onde a carga cai. Alivie cada tipo de calor com a ferramenta certa, e rebalanceie sem mover quase tudo: anel ou muitos pedaços desde o início.
Isso fecha o módulo. No próximo, a pergunta difícil: com tantas cópias e pedaços, o que significa o dado estar **certo**?

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (15 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O seu SaaS particiona por empresa. Um cliente novo, uma rede de lojas, passa a gerar 40% do tráfego, e os outros clientes do mesmo pedaço reclamam de lentidão (valores de exemplo). O que está acontecendo, e o que você faz? (→ §4, A4)
2. A página de um produto recebe milhões de visitas na Black Friday. Sufixo aleatório na chave é a melhor saída? O que você usaria? (→ §3)
3. Por que trocar `hash % 3` por `hash % 5` é tão caro, e o que o anel de hashing consistente muda nisso? (→ §5, A3)

<details><summary>Respostas</summary>

1. Um ponto quente causado por um cliente gigante, com vizinhos barulhentos no mesmo pedaço. Respostas: um pedaço dedicado para o gigante; chave composta (empresa mais loja) nas tabelas enormes dele, para espalhá-las; e uma cota de requisições por cliente, para nenhum derrubar os vizinhos (§4; a cota na prática em A4).
2. Não. O calor é de leitura: cache e réplicas resolvem antes. O sufixo serve para escrita quente em poucas chaves, e cobra na leitura (ler todos os pedaços e juntar) (§3).
3. Porque o resto da divisão muda para quase todas as chaves (só 3 de cada 15 ficam no lugar), e os dados precisam mudar de máquina. No anel, cada chave vai ao próximo servidor no sentido do relógio; um servidor novo só pega parte das chaves do vizinho (§5; as contas de quanto se move em A3).
</details>

---

## Exercício (≈ 25 min, fora do vídeo): fecha o módulo no seu projeto

Este exercício dá ao seu **projeto-espinha** a capacidade nova do módulo 11: **ler no lugar certo e saber como ele se dividiria**. Use o seu projeto, ou o padrão do curso, a loja do aluno (catálogo, carrinho, checkout, pagamento, avisos). É um plano **no papel**: uma loja pequena não ganha réplica nem partição só porque o módulo ensinou; o plano diz o número que as faria entrar.

1. **Leituras no lugar certo (aula 11.2).** Liste as leituras do projeto e marque cada uma como decisão (primária, dentro da transação) ou exibição (pode ir a uma réplica ou cache). Confira: nenhum saldo, estoque ou permissão sendo conferido numa réplica ou num cache.
2. **Replicação (aula 11.3).** Para os dois dados mais importantes, escolha síncrona ou assíncrona e justifique pelo custo de perder × custo de esperar.
3. **Chave de partição (aula 11.5).** Se o projeto precisasse particionar amanhã, qual seria a chave? Liste o que fica junto com ela e as consultas que passariam a perguntar a todos os pedaços.
4. **Ponto quente (esta aula).** Aponte o provável ponto quente (uma loja gigante? um produto em promoção? o mês corrente?) e escolha o alívio pela regra da aula.
5. **Medir em vez de imaginar.** Com a IA que você usa (no curso, o Claude Code serve de exemplo), peça um script que distribua cem mil chaves inventadas por `% 3`, depois por `% 5`, e conte quantas mudaram de lugar. Depois peça a mesma conta com um anel de hashing consistente indo de três para quatro servidores. Antes de rodar, escreva os números que você espera; depois, explique as diferenças.
6. Registre as respostas no documento do seu projeto, numa seção "Módulo 11 — dados distribuídos". Elas voltam no projeto final. Feche com **uma frase de decisão e um número**: quanto atraso de réplica as leituras de exibição toleram (ex.: "a vitrine aceita até ___ s de atraso; estoque e pagamento leem do primário").

## Frase-resumo

> **O comportamento do usuário decide onde a carga cai. Leitura quente, cache e réplicas; escrita quente, sufixo na chave; gigante conhecido, pedaço dedicado. Rebalanceie sem mover quase tudo: anel ou muitos pedaços desde o início.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Ponto quente (*hot spot*) | partição que recebe muito mais carga do que a parte dela |
| Distribuição desigual (*skew*) | carga ou dados espalhados de forma desigual entre as partições |
| Chave quente | uma única chave com tráfego enorme (celebridade, produto em promoção) |
| Sufixo aleatório | acrescentar um final sorteado a uma chave quente para espalhar as escritas; a leitura junta os pedaços |
| Partição dedicada | um pedaço só para um usuário ou cliente gigante conhecido |
| Rebalanceamento | mover dados entre máquinas quando partições ou máquinas mudam |
| Hashing consistente | chaves e servidores num anel; cada chave vai ao próximo servidor no sentido do relógio, e um servidor novo só pega parte das chaves do vizinho |
| Partição lógica | pedaço pequeno e fixo dos dados; várias moram numa máquina e se movem inteiras |
| Nós virtuais | cada servidor aparece várias vezes no anel, para os arcos ficarem de tamanho parecido |
| Vizinho barulhento (*noisy neighbor*) | cliente que, dividindo recursos com outros, consome tanto que os outros ficam lentos |
| Cota (por cliente) | limite de requisições ou de recursos que cada cliente pode usar num período |
| Chave composta | chave de partição formada por mais de uma coluna (empresa + loja) |
| Fator de desequilíbrio | carga de um pedaço dividida pela carga média dos pedaços; 1 é a parte justa |
