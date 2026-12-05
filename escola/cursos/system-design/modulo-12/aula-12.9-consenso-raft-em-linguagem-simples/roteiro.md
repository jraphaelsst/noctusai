# Aula 12.9 — Consenso (Raft) em linguagem simples

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~5,0 min de narração (≈ 880 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno entende como máquinas concordam sobre um valor: líder eleito por maioria, mandatos numerados, log replicado e confirmado pela maioria, e o lado minoritário de uma partição que para de aceitar escritas. |
| Pré-requisito | Aula 12.3 (pausas, token de cerca) · Aula 12.5 (CAP) · Aula 7.2 (failover) |
| Fontes (internas, não narradas) | **Lacuna do especialista** (E1, vídeo `E1:V28` [39:00–39:31] só cita o Raft e aponta uma animação externa, que não é reproduzida). Núcleo: Ongaro e Ousterhout, *In Search of an Understandable Consensus Algorithm (Extended Version)*, USENIX ATC 2014 (papéis, mandatos, eleição com tempo aleatório, replicação do log, restrição de voto) · Ongaro, tese *Consensus: Bridging Theory and Practice*, 2014, cap. 6 (leituras: ReadIndex e leases) · raft.github.io (referência de estudo) · DDIA cap. 9 (consenso tolerante a falhas; usar um serviço de coordenação pronto em vez de implementar) · docs do etcd (FAQ: por que número ímpar de membros; tolerância a falhas) · docs do Kubernetes, *Operating etcd clusters for Kubernetes* · Ongaro e Ousterhout (2014) §5.6 (*broadcastTime ≪ electionTimeout ≪ MTBF*) · docs do etcd (revisão e *lease*; trava com revisão como token de cerca) |
| Precisão ensinada (⚠) | consenso não é "todos concordam": é a **maioria** que decide, e a maioria de quaisquer duas votações sempre tem uma máquina em comum; o lado minoritário de uma partição para de confirmar escritas (o Raft escolhe consistência, no sentido do CAP), mas um líder antigo pode servir leituras velhas, a menos que as leituras passem por ReadIndex (confirmar com a maioria) ou por leases; o Raft é **um dos** mais usados, não "o mais usado" (Paxos/Multi-Paxos no Spanner e no Chubby; o ZooKeeper usa ZAB); número par de máquinas não aumenta a tolerância (4 tolera 1, como 3); o líder antigo que volta descobre um mandato maior e deixa de ser líder; o "Da prática" desta aula é nosso e da literatura, não do especialista |
| Aplicação de referência | etcd, o armazenamento do estado de um cluster Kubernetes (real) · eleição num cluster de 3 nós (simulada, visual) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): regra do tempo de espera da eleição (≫ ida e volta, ≪ intervalo entre falhas); revisão do etcd como token de cerca; custo da distância; bloco novo "Com a IA"; teste 2 vira cenário · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: dois líderes ao mesmo tempo (≈ 40 s)

**TELA:** três peças **Banco de dados** rotuladas "nó 1", "nó 2", "nó 3", ligadas por linhas de **Rede**. O nó 1 tem uma coroa simples (desenho de linha) e o rótulo "líder". A Rede entre o nó 1 e os outros se rompe. O nó 2 também ganha uma coroa. Duas coroas acesas na cor de alerta; cada uma aceita uma escrita diferente.

**NARRAÇÃO:**
Neste módulo apareceram várias perguntas com a mesma forma. Quem é a réplica principal? Quem é o dono da trava? Qual foi a última escrita?
Para responder, várias máquinas precisam **concordar**, mesmo com a rede falhando e máquinas caindo. Se elas discordarem, aparece o pior caso: **dois líderes** ao mesmo tempo, cada um aceitando escritas diferentes. É o cérebro dividido do failover da aula sete ponto dois, que ficou prometido para este módulo.
Fazer máquinas concordarem sobre um valor se chama **consenso**. Um dos algoritmos mais usados hoje para isso, e o mais fácil de entender, é o **Raft**.

### 2. A eleição: maioria e mandatos (≈ 1 min 30 s)

**TELA:** três nós, cada um com um anel de contagem regressiva (padrão P21) de tamanho diferente, rotulados "150–300 ms" (valores do artigo, de exemplo). O líder manda pulsos "estou aqui" e os anéis reiniciam. O líder some. O anel do nó 2 zera primeiro: ele vira "candidato", mostra "mandato 2", vota em si mesmo e pede votos. O nó 3 responde "voto em você (mandato 2)". Placar "2 de 3: maioria". O nó 2 ganha a coroa. Embaixo, uma régua com três marcas em ordem crescente: "ida e volta na rede: ~1 ms" ≪ "espera do seguidor: 150–300 ms" ≪ "tempo entre falhas: dias" (valores típicos).

**NARRAÇÃO:**
No Raft, cada máquina tem um de três papéis: **líder**, **seguidor** ou **candidato**.
O líder manda um sinal de vida para os seguidores a cada instante. Cada seguidor espera esse sinal por um tempo sorteado, algo entre cento e cinquenta e trezentos milissegundos, por exemplo. Se o sinal não vem, ele conclui que o líder sumiu.
Esse seguidor vira candidato. Ele abre um **mandato novo**, com um número maior que o anterior, vota em si mesmo e pede votos aos outros. Cada máquina vota **uma vez só por mandato**.
Quem junta a **maioria** dos votos vira líder. Com três máquinas, maioria é dois.
E o tempo sorteado serve para quase nunca haver dois candidatos ao mesmo tempo. Se houver empate, ninguém ganha, o tempo acaba de novo e começa outro mandato.
E o tempo de espera não é escolhido ao acaso. Ele precisa ser bem maior que uma ida e volta na rede, senão um atraso comum dispara eleições à toa. E bem menor que o intervalo entre falhas de verdade, senão o grupo fica tempo demais sem líder.

### 3. O log: confirmado quando a maioria guardou (≈ 1 min)

**TELA:** cada nó ganha uma fileira de slots numerados embaixo (padrão P12), igual nos três: "1: x=5 · 2: y=1". Um cliente manda "x=7" ao líder. O líder põe no slot 3 da própria fileira (contorno tracejado, "não confirmado") e envia aos seguidores. O nó 3 guarda; o nó 1 está lento. Placar "2 de 3 guardaram": o slot 3 do líder fica cheio, com ✓ "confirmado", e só então o cliente recebe a resposta.

**NARRAÇÃO:**
Escolher o líder é metade do trabalho. A outra metade é o **log**: a lista numerada de todas as escritas, na ordem.
Toda escrita vai para o líder. Ele acrescenta a escrita no próprio log e envia aos seguidores. Quando **a maioria** guardou, a escrita está **confirmada**. Só então o líder aplica e responde ao cliente. Uma máquina lenta não atrasa ninguém, porque a maioria basta.
E uma regra garante que nada confirmado se perde: uma máquina só vota num candidato cujo log esteja **pelo menos tão atualizado** quanto o dela. Como qualquer maioria de votos encontra pelo menos uma máquina da maioria que guardou a escrita, o novo líder sempre tem tudo o que foi confirmado.

### 4. A partição: a minoria para (≈ 1 min)

**TELA:** cinco nós. A Rede se parte em dois grupos: dois nós de um lado, com o líder antigo ("mandato 3"), e três do outro. Do lado dos três, uma eleição: "mandato 4", nova coroa. O líder antigo tenta confirmar uma escrita e fica em "2 de 5", sem maioria, em alerta. A rede volta: o líder antigo recebe uma mensagem "mandato 4", tira a coroa e vira seguidor; o slot não confirmado dele é apagado. Embaixo, uma tabela: "3 nós: tolera 1 · 4 nós: tolera 1 · 5 nós: tolera 2".

**NARRAÇÃO:**
Agora o teste de verdade: uma partição com cinco máquinas, duas de um lado e três do outro. O líder antigo ficou do lado das duas.
Do lado das três, o tempo acaba, sai uma eleição, e um líder novo assume num mandato maior. As escritas continuam.
Do lado das duas, o líder antigo ainda se acha líder, mas não consegue maioria. **Nada do que ele recebe é confirmado.** Leituras, porém, ele ainda pode servir velhas, a não ser que confira com a maioria antes de responder ou use um prazo de liderança. Quando a rede volta, ele vê o mandato maior, deixa de ser líder e descarta o que não foi confirmado.
Repare na escolha: o lado minoritário **para de aceitar escritas** em vez de aceitar e divergir. É assim que o Raft evita o cérebro dividido. No CAP da aula cinco, o Raft escolhe consistência.
E uma conta prática: três máquinas toleram uma falha. Cinco toleram duas. Quatro toleram só uma, igual a três. Por isso os grupos de consenso têm número ímpar.

### 5. O que você abre mão (≈ 25 s)

**TELA:** a balança. Prato "consenso": "nunca dois líderes, nada confirmado se perde". Prato oposto: "cada escrita espera a maioria · o lado minoritário fica sem escrever · máquinas longe umas das outras deixam tudo mais lento".

**NARRAÇÃO:**
A troca: cada escrita espera a resposta da maioria, então ela custa pelo menos uma ida e volta pela rede. O lado minoritário de uma partição fica sem escrever. E, se as máquinas estiverem longe umas das outras, toda escrita fica lenta.

### 6. Da prática (≈ 1 min)

**TELA:** um cluster genérico de contêineres; no centro, três nós rotulados "etcd" com a fileira de slots. Setas pequenas: "quem é o líder?", "configuração", "estado do cluster". Ao lado, um cartão riscado: "escrever o seu próprio Raft". Depois, uma trava pega no etcd com a etiqueta "revisão 1043", e a peça **Banco de dados** recusando a escrita com "revisão 1041": "token de cerca (aula 12.3)". Por último, dois mapas: "3 nós na mesma região: escrita em poucos ms" e "3 nós em 3 continentes: cada escrita paga ~100 ms ou mais" (valores típicos).

**NARRAÇÃO:**
Este conselho é nosso, e a literatura concorda: **não implemente consenso**. É fácil errar em casos raros que só aparecem em produção.
Use um serviço pronto. O exemplo mais comum é o etcd, que guarda o estado de um cluster Kubernetes com Raft por baixo. Outros bancos usam algo parecido para escolher a réplica principal.
E use consenso para **pouco dado e muito importante**: quem é o líder, a configuração, uma trava com token de cerca. Não para o grosso dos seus dados. Três ou cinco máquinas, perto umas das outras.
Dois detalhes práticos. Uma trava pega num serviço desses vem com um número de revisão que só cresce. Use esse número como o token de cerca da aula três, e a trava passa a proteger de verdade.
E a distância custa. Na mesma região, uma escrita confirmada leva poucos milissegundos. Com as máquinas em continentes diferentes, cada escrita paga a viagem: cem milissegundos ou mais.

### 7. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA": "quantas falhas este desenho tolera, e o que acontece numa partição?". Ao lado, um cartão "confira", com dois itens: "eleição de líder com uma chave com prazo no cache, sem token de cerca? ✗" e "grupo com 2 ou 4 máquinas? ✗ (tolera o mesmo que 1 ou 3)".

**NARRAÇÃO:**
Com a IA, o risco não é ela escrever um Raft. É inventar consenso sem perceber. Dois sinais: uma eleição de líder feita com uma chave com prazo no cache, sem token de cerca; ou um grupo de duas ou quatro máquinas, que tolera tantas falhas quanto um grupo menor.
Peça à IA para dizer quantas falhas o desenho tolera e o que acontece numa partição. Se a resposta não falar em maioria, desconfie.

### 8. Fechamento do módulo (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, as nove aulas do módulo numa linha, com a última acesa.

**NARRAÇÃO:**
Resumindo: no Raft, a maioria elege o líder, a maioria confirma cada escrita, e a minoria para em vez de divergir.
Com isso fechamos o módulo. No próximo, o mesmo dado em várias formas: lote, fluxo e eventos.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Num grupo de três máquinas, quantos votos um candidato precisa para virar líder? E quantas máquinas podem cair sem parar o grupo?
2. Um colega propõe um grupo de consenso com 4 máquinas, "mais seguro que 3". Outro quer espalhar as 3 máquinas por três continentes, "para sobreviver a qualquer desastre". O que você responde a cada um?
3. O líder antigo ficou do lado minoritário de uma partição. O que acontece com as escritas que ele recebe, e o que ele faz quando a rede volta?

<details><summary>Respostas</summary>

1. Dois votos (a maioria de três). Uma máquina pode cair.
2. Ao primeiro: 4 máquinas toleram só 1 falha, como 3, porque a maioria de 4 é 3; e cada escrita espera mais respostas. Melhor 3 ou 5. Ao segundo: a escrita só é confirmada quando a maioria guardou, então cada escrita pagaria uma viagem entre continentes (100 ms ou mais). Só vale se o negócio precisa mesmo sobreviver à perda de uma região inteira e aceita essa latência.
3. Nenhuma é confirmada, porque ele não consegue maioria. Quando a rede volta, ele vê um mandato maior, deixa de ser líder e descarta o que não foi confirmado.
</details>

---

## Exercício (≈ 45 min, fora do vídeo) — o passo do projeto-espinha do módulo 12

**O Raft fica no papel; o projeto pratica o módulo inteiro.**

Este exercício fecha o módulo. O projeto-espinha (ou a loja do aluno) ganha a capacidade do módulo: **estoque sem venda dupla, outbox no checkout e saga com o pagamento como pivô.**

1. **Estoque sem venda dupla (12.1, 12.2).** Troque o "ler, checar e gravar" do estoque por uma escrita atômica (`UPDATE … WHERE estoque >= quantidade`) ou por uma restrição. Escreva o teste com dois pedidos ao mesmo tempo para o último item.
2. **Outbox no checkout (12.7).** O checkout grava o pedido e a linha "pedido criado" na mesma transação. Um relay publica; quem consome é idempotente.
3. **Saga com o pagamento como pivô (12.8).** Desenhe a linha do checkout com compensável, pivô e reexecutável, os estados "reservado" e "aguardando pagamento", e diga onde o estado da saga mora (dentro da requisição ou num orquestrador durável), pela regra da aula.
4. **Consenso (12.9), só no papel.** A sua loja precisa de um grupo de consenso próprio hoje? Responda com a régua do curso: a que carga, medida, isso responde? (Para uma loja pequena, a resposta esperada é "não": o banco gerenciado já resolve a eleição da réplica.)
5. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para implementar os passos 1 e 2. Antes de aceitar, **explique cada decisão que ela tomou** e confira a lista das aulas 12.1 e 12.7.

No diário de arquitetura do projeto, registre **uma frase de decisão com um número**. Exemplo de formato: "o checkout reserva o estoque por 10 minutos porque o pagamento por Pix leva até N minutos para confirmar" (troque N pelo número que você mediu). Anote também o número que fecha o passo: quantos compradores simultâneos o teste do passo 1 aguentou sem venda dupla.

## Frase-resumo

> **No Raft, a maioria elege o líder, a maioria confirma cada escrita, e a minoria para em vez de divergir.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Consenso | várias máquinas concordando sobre um valor, mesmo com falhas de rede e de máquina |
| Raft | algoritmo de consenso por líder eleito, mandatos numerados e log replicado |
| Cérebro dividido (*split brain*) | duas máquinas achando que são líder ao mesmo tempo |
| Líder · seguidor · candidato | os três papéis do Raft: quem recebe as escritas, quem copia, quem pede votos |
| Mandato (*term*) | número que cresce a cada eleição; quem vê um mandato maior deixa de ser líder |
| Maioria (quórum) | mais da metade das máquinas; dois de três, três de cinco |
| Log replicado | lista numerada de escritas, igual em todas as máquinas, na mesma ordem |
| Escrita confirmada (*committed*) | escrita que a maioria já guardou; não se perde mais |
| etcd | armazenamento chave-valor com Raft por baixo; guarda o estado de um cluster Kubernetes |
| Tempo de espera da eleição (*election timeout*) | quanto um seguidor espera o sinal do líder antes de se candidatar; bem maior que uma ida e volta na rede, bem menor que o intervalo entre falhas |
| Revisão | número que cresce a cada mudança no etcd; serve como token de cerca para uma trava |
