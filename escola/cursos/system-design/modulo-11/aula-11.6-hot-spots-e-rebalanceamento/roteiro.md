# Aula 11.6 — Hot spots e rebalanceamento

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Dados distribuídos I: replicação e particionamento |
| Duração-alvo | ~4,1 min de narração (≈ 722 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno prevê o que acontece quando uma partição recebe tudo (chave quente, faixa de tempo, usuários novos), escolhe o alívio certo (partição dedicada, sufixo aleatório na chave, cache e réplicas para leitura quente) e compara os jeitos de rebalancear (`% N` que move quase tudo, anel de hashing consistente, número fixo de partições maior que o de máquinas). |
| Pré-requisito | Aulas 6.6 (cache), 11.2 e 11.5 |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `xJllDyCIyws` [15:30–18:01] (partição por ano: o pedaço do ano corrente pega fogo; baixa cardinalidade) e [18:01–20:00] (faixa por id de usuário: os usuários mais novos são os mais ativos) e [28:31–30:31] (mudar de 3 para 5 partições obriga a redistribuir; anel de hashing consistente; não implementar na mão) e [30:31–32:31] (a celebridade e a partição dedicada) · DDIA cap. 6 (*skew* e *hot spots*; sufixo aleatório na chave quente; rebalanceamento: por que não `hash % N`, número fixo de partições, partição dinâmica por faixa, rebalanceamento automático × manual) · Karger et al. (1997), hashing consistente · documentação pública do Cassandra (anel com nós virtuais), do MongoDB (divisão de faixas e balanceador) e do Elasticsearch (número fixo de *shards* primários) · blog público do Instagram (2012): milhares de shards lógicos em poucas máquinas · S1 (de passagem) |
| Aplicação de referência | post de uma celebridade (usuário-estrela genérico) · produto da Black Friday, reais (ver `../../APLICACOES-DE-REFERENCIA.md`). A celebridade é um tile genérico de "usuário-estrela"; nada de pessoa real na tela. |
| Precisão (METODOLOGIA §4) | (1) hashing consistente não é "como todo banco NoSQL faz": bancos no estilo Dynamo usam o anel; outros dividem faixas automaticamente ou usam um número fixo de partições e movem partições inteiras; (2) além da partição dedicada (o conselho da prática), a aula ensina o sufixo aleatório na chave quente, com leitura que junta os pedaços, e a regra de quando usar cada um; (3) a conta de `% 3 → % 5`: só 3 de cada 15 chaves ficam onde estavam (80% se movem). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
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

### 4. Rebalancear: mudar o número de pedaços (≈ 1 min 15 s)

**TELA:** quinze pontos de dado numerados de 0 a 14 distribuídos por `% 3` em três partições. A etiqueta muda para `% 5`: doze dos quinze pontos saltam para outra partição, e um contador mostra "12 de 15 = 80% mudaram de lugar". Depois, um anel (padrão P8): cinco servidores marcados no anel e os pontos de dado em volta; cada ponto anda no sentido do relógio até o primeiro servidor. O ponto "canal 42" cai sempre no mesmo servidor. Um sexto servidor entra no anel e só os pontos do arco vizinho mudam de dono; "canal 42" continua onde estava. Por fim, mil quadradinhos numerados sobre quatro máquinas; uma quinta máquina entra e recebe quadradinhos inteiros, sem que nenhum ponto mude de quadradinho.

**NARRAÇÃO:**
O sistema cresceu, e três pedaços viraram pouco. Você adiciona dois. O que acontece com o hash e o resto da divisão?
Com três pedaços, o resto da divisão por três decidia o destino. Agora é por cinco, e o resto muda para quase todo mundo. A conta: só três de cada quinze chaves ficam onde estavam. **Oitenta por cento dos dados precisam mudar de máquina**, com o sistema no ar.
Existem jeitos melhores.
**O anel de hashing consistente.** Servidores e chaves viram pontos num círculo, e cada chave pertence ao primeiro servidor que aparece seguindo o sentido do relógio. A mesma chave sempre cai no mesmo servidor. Quando entra um servidor novo, ele só pega uma parte das chaves do vizinho. O resto não se mexe.
**Muitos pedaços desde o início.** Você cria mil partições lógicas e coloca centenas em cada máquina. A chave nunca muda de partição; quando entra uma máquina, você move partições inteiras. É o que o Instagram fez, como vimos na primeira aula do módulo.

### 5. O que você abre mão (≈ 30 s)

**TELA:** uma partição sendo copiada para uma máquina nova, com uma barra de progresso e setas de leitura e escrita chegando ao mesmo tempo. Um medidor "rede" e um "latência" sobem.

**NARRAÇÃO:**
Rebalancear sempre custa. Mover dados ocupa rede e disco enquanto o sistema atende os usuários, e a latência sobe durante a mudança.
Por isso a mudança se faz aos poucos, fora do pico, e medindo. E toda técnica de alívio que vimos, do sufixo ao pedaço dedicado, é complexidade a mais no código, que só se paga onde a carga foi medida.

### 6. Da prática (≈ 45 s)

**TELA:** três cartões genéricos, sem logos: "anel" · "faixas que se dividem sozinhas" · "número fixo de partições". Depois, um alarme de "máquina lenta" disparando um rebalanceamento automático, que deixa outra máquina lenta, que dispara outro, com um ✗ e o rótulo "efeito cascata".

**NARRAÇÃO:**
De quem já viveu isso: a celebridade é um problema real, e a partição dedicada é uma resposta pragmática. E implementar o anel na mão é reinventar a roda; os bancos que particionam sozinhos já fazem isso.
Um ajuste de precisão: nem todo banco usa o anel. Uns dividem faixas automaticamente quando elas crescem. Outros usam um número fixo de partições e movem partições inteiras.
E um cuidado: rebalanceamento totalmente automático, disparado por uma máquina que parece lenta, pode piorar tudo em cascata. Muitos times preferem que uma pessoa aprove a mudança.

### 7. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o quadro "arquitetura atual" do módulo inteiro: primária com réplicas tracejadas, partições P0 a P3, e o anel ao lado.

**NARRAÇÃO:**
Resumindo: o comportamento do usuário decide onde a carga cai. Alivie cada tipo de calor com a ferramenta certa, e rebalanceie sem mover quase tudo: anel ou muitos pedaços desde o início.
Isso fecha o módulo. No próximo, a pergunta difícil: com tantas cópias e pedaços, o que significa o dado estar **certo**?

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um app particiona os posts por ano. Qual partição vai sofrer, e por quê?
2. A página de um produto recebe milhões de visitas na Black Friday. Sufixo aleatório na chave é a melhor saída? O que você usaria?
3. Por que trocar `hash % 3` por `hash % 5` é tão caro, e o que o anel de hashing consistente muda nisso?

<details><summary>Respostas</summary>

1. A do ano corrente: quase toda leitura e escrita é do conteúdo novo. É uma chave de baixa cardinalidade e com a carga concentrada no fim da faixa.
2. Não. O calor é de leitura: cache e réplicas resolvem antes. O sufixo serve para escrita quente em poucas chaves, e cobra na leitura (ler todos os pedaços e juntar).
3. Porque o resto da divisão muda para quase todas as chaves (só 3 de cada 15 ficam no lugar), e os dados precisam mudar de máquina. No anel, cada chave vai ao próximo servidor no sentido do relógio; um servidor novo só pega parte das chaves do vizinho.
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
