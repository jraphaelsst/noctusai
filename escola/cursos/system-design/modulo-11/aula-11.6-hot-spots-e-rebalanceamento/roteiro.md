# Aula 11.6 — Hot spots e rebalanceamento

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Dados distribuídos I: replicação e particionamento |
| Duração-alvo | ~5,5 min de narração (≈ 969 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno prevê o que acontece quando uma partição recebe tudo (chave quente, faixa de tempo, usuários novos), escolhe o alívio certo (partição dedicada, sufixo aleatório na chave, cache e réplicas para leitura quente) e compara os jeitos de rebalancear (`% N` que move quase tudo, anel de hashing consistente, número fixo de partições maior que o de máquinas, com nós virtuais no anel); trata o cliente gigante de um SaaS (pedaço dedicado, chave composta, cota por cliente). |
| Pré-requisito | Aulas 6.6 (cache), 11.2 e 11.5 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V26` [15:30–18:01] (partição por ano: o pedaço do ano corrente pega fogo; baixa cardinalidade) e [18:01–20:00] (faixa por id de usuário: os usuários mais novos são os mais ativos) e [28:31–30:31] (mudar de 3 para 5 partições obriga a redistribuir; anel de hashing consistente; não implementar na mão) e [30:31–32:31] (a celebridade e a partição dedicada) · DDIA cap. 6 (*skew* e *hot spots*; sufixo aleatório na chave quente; rebalanceamento: por que não `hash % N`, número fixo de partições, partição dinâmica por faixa, rebalanceamento automático × manual) · Karger et al. (1997), hashing consistente · documentação pública do Cassandra (anel com nós virtuais), do MongoDB (divisão de faixas e balanceador) e do Elasticsearch (número fixo de *shards* primários) · blog público do Instagram (2012): milhares de shards lógicos em poucas máquinas · S1 (de passagem) · DeCandia et al., "Dynamo" (SOSP 2007), nós virtuais · documentação pública do Citus (inquilino grande isolado num pedaço próprio) e guias públicos de arquitetura multi-tenant dos provedores de nuvem (vizinho barulhento, cotas por inquilino) |
| Aplicação de referência | post de uma celebridade (usuário-estrela genérico) · produto da Black Friday, reais (ver `../../APLICACOES-DE-REFERENCIA.md`). A celebridade é um tile genérico de "usuário-estrela"; nada de pessoa real na tela. |
| Precisão (METODOLOGIA §4) | (1) hashing consistente não é "como todo banco NoSQL faz": bancos no estilo Dynamo usam o anel; outros dividem faixas automaticamente ou usam um número fixo de partições e movem partições inteiras; (2) além da partição dedicada (o conselho da prática), a aula ensina o sufixo aleatório na chave quente, com leitura que junta os pedaços, e a regra de quando usar cada um; (3) a conta de `% 3 → % 5`: só 3 de cada 15 chaves ficam onde estavam (80% se movem). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (14 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): seção "a celebridade do SaaS: o cliente gigante" (vizinho barulhento; pedaço dedicado + chave composta + cota por cliente); nós virtuais no anel; bloco "Com a IA"; pergunta 1 virou o cenário do cliente gigante · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (achar o ponto quente: carga por pedaço ÷ média e as chaves mais frequentes contadas no terminal; a conta do sufixo: N mínimo e o custo da leitura; quanto se move ao crescer em cada esquema: resto, anel com nós virtuais, partições fixas; que banco usa qual esquema e a cota por cliente com resposta 429); teste com ponteiros; narração sem mudança (968 palavras) |
| Produção (vídeo) | não produzida |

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

### 8. Com a IA (≈ 30 s)

**TELA:** uma janela de conversa genérica propõe "aplicar sufixo aleatório em todas as chaves" e "rebalancear automaticamente quando a CPU passar de 80%", os dois na cor de alerta. Ao lado, os cartões de conferência: "qual chave está quente? qual número?" e "uma pessoa aprova a mudança".

**NARRAÇÃO:**
Dê à IA as métricas por pedaço e por chave, e peça o diagnóstico: o calor é de leitura ou de escrita, de uma chave ou de uma faixa?
Dois exageros comuns. Ela aplica o sufixo aleatório em todas as chaves, e toda leitura passa a juntar dez pedaços, para resolver um problema de três chaves. E ela propõe rebalanceamento automático disparado por uso de processador, a receita do efeito cascata. Alívio só onde a medida mostrou o calor.

### 9. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o quadro "arquitetura atual" do módulo inteiro: primária com réplicas tracejadas, partições P0 a P3, e o anel ao lado.

**NARRAÇÃO:**
Resumindo: o comportamento do usuário decide onde a carga cai. Alivie cada tipo de calor com a ferramenta certa, e rebalanceie sem mover quase tudo: anel ou muitos pedaços desde o início.
Isso fecha o módulo. No próximo, a pergunta difícil: com tantas cópias e pedaços, o que significa o dado estar **certo**?

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (14 perguntas, com gabarito): `banco-de-perguntas.md`.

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

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional, para depois do vídeo. Também é conteúdo da aula: o banco de perguntas pode apontar para estes itens (A1 a A4).

### A1 · Achar o ponto quente: duas medidas

O "Com a IA" (§8) pede métricas por pedaço e por chave. Como obtê-las e lê-las:

**1. Carga por pedaço, comparada com a média.** Some as requisições (ou o uso de processador) de cada pedaço num intervalo e divida pela média. Com quatro pedaços, a parte justa de cada um é 25%. Um pedaço com 40% está com **40 ÷ 25 = 1,6 vez** a parte dele. Acima de 1,5 a 2 vezes, de forma persistente, vale investigar (valores de exemplo; o limite certo é o que o seu pedaço aguenta).

**2. As chaves que mais aparecem.** Se o log de acesso tem a chave numa coluna, a contagem sai no terminal. Com a chave na quinta coluna, separada por espaços:

```bash
cut -d' ' -f5 acesso.log | sort | uniq -c | sort -rn | head
```

`cut` pega a coluna, `sort` agrupa os iguais, `uniq -c` conta cada um, `sort -rn` ordena do maior para o menor, `head` mostra os dez primeiros. Alguns bancos gerenciados mostram isso prontos (no DynamoDB, o recurso Contributor Insights lista as chaves mais acessadas).

**Como ler as duas juntas:** pedaço quente com **uma** chave dominando = chave quente (sufixo, pedaço dedicado ou cache). Pedaço quente com carga espalhada entre muitas chaves = faixa ou distribuição ruim (rever a chave de partição ou dividir o pedaço). E sempre a pergunta: o calor é de **leitura** ou de **escrita** (§3)?

### A2 · A conta do sufixo aleatório

O sufixo espalha a escrita de uma chave por N pedaços e multiplica a leitura por N (§3). Como escolher N (valores de exemplo):

- a chave quente recebe **18.000 escritas por segundo**;
- cada pedaço aguenta, com folga, **5.000 por segundo** para uma chave;
- N mínimo = 18.000 ÷ 5.000 = 3,6 → **4**; com margem para o pico crescer, 8.

O preço: toda leitura do total dessa chave passa a ler N pedaços e somar. Com N = 8 e 2.000 leituras por segundo do total, são 16.000 leituras por segundo nos pedaços. Se essa conta pesa, guarde o total num cache, recalculado a cada poucos segundos.

Duas regras práticas: aplique só às chaves medidas como quentes (uma lista explícita), e escolha o sufixo de um jeito que a leitura saiba quais existem (`#0` a `#7`), nunca um número sem limite.

### A3 · Quanto se move em cada esquema, ao crescer

- **Resto da divisão, de N para N + 1 pedaços:** só fica no lugar cerca de 1 chave em cada N + 1. De 4 para 5, ficam 20% e **movem 80%**; de 9 para 10, movem 90%. Quanto maior o sistema, pior.
- **Anel com nós virtuais, de N para N + 1 servidores:** o servidor novo recebe mais ou menos a parte justa dele, 1 ÷ (N + 1) das chaves, um pouco de cada vizinho. De 3 para 4 servidores, movem **cerca de 25%**; de 9 para 10, cerca de 10%. É a conta que o exercício pede para conferir.
- **Partições fixas, de M para M + 1 máquinas:** as chaves nunca mudam de partição; só partições inteiras mudam de máquina. Com 1.000 partições em 4 máquinas (250 em cada), uma quinta máquina fica com 200, tiradas 50 de cada: movem **200 de 1.000 = 20%** dos dados, em blocos inteiros. O limite do esquema: o número de partições é a quantidade máxima de máquinas, então ele precisa nascer grande.

### A4 · Qual banco usa qual esquema, e a cota por cliente

Exemplos públicos do "ajuste de precisão" de §7 (confira a versão que você usa):

- **anel com nós virtuais:** o Cassandra (cada nó tem vários *tokens* no anel; o número padrão caiu de 256 para 16 na versão 4.0);
- **número fixo de partições:** o Elasticsearch (o número de pedaços primários de um índice é escolhido na criação; mudá-lo exige recriar ou dividir o índice) e o Couchbase (1.024 pedaços fixos, chamados *vBuckets*);
- **faixas que se dividem sozinhas:** o MongoDB e o HBase (pedaços de faixa que se partem ao crescer) e o DynamoDB (divide partições automaticamente).

**A cota por cliente (§4), na prática:** conte as requisições de cada cliente por janela de tempo (por exemplo, por minuto) num contador rápido, como um cache. Passou do limite do plano dele, a API responde **429** ("muitas requisições") e informa quando tentar de novo. O limite vem do contrato e da medida: um cliente gigante pode ter um limite maior, desde que esteja no pedaço dedicado dele.
