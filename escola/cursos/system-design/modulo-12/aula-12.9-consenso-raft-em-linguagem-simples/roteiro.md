# Aula 12.9 — Consenso (Raft) em linguagem simples

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~12,2 min de narração (≈ 2130 palavras a ~175 palavras/min; sem teto, decisão do dono 2026-12-15), mais as pausas de interação |
| Objetivo | Ao final, o aluno entende como máquinas concordam sobre um valor: líder eleito por maioria, mandatos numerados, log replicado e confirmado pela maioria, e o lado minoritário de uma partição que para de aceitar escritas. |
| Pré-requisito | Aula 12.3 (pausas, token de cerca) · Aula 12.5 (CAP) · Aula 7.2 (failover) |
| Fontes (internas, não narradas) | **Lacuna do especialista** (E1, vídeo `E1:V28` [39:00–39:31] só cita o Raft e aponta uma animação externa, que não é reproduzida). Núcleo: Ongaro e Ousterhout, *In Search of an Understandable Consensus Algorithm (Extended Version)*, USENIX ATC 2014 (papéis, mandatos, eleição com tempo aleatório, replicação do log, restrição de voto) · Ongaro, tese *Consensus: Bridging Theory and Practice*, 2014, cap. 6 (leituras: ReadIndex e leases) · raft.github.io (referência de estudo) · DDIA cap. 9 (consenso tolerante a falhas; usar um serviço de coordenação pronto em vez de implementar) · docs do etcd (FAQ: por que número ímpar de membros; tolerância a falhas) · docs do Kubernetes, *Operating etcd clusters for Kubernetes* · Ongaro e Ousterhout (2014) §5.6 (*broadcastTime ≪ electionTimeout ≪ MTBF*) · docs do etcd (revisão e *lease*; trava com revisão como token de cerca) · **Checagem de fatos 2026-12-15:** etcd: sinal de vida padrão 100 ms, espera da eleição padrão 1.000 ms, "Election timeouts must be at least 10 times the round-trip time": https://etcd.io/docs/v3.5/tuning/ (lido 2026-12-15) · colunas de `etcdctl endpoint status -w table` no 3.5 (endpoint, ID, version, db size, is leader, is learner, raft term, raft index, raft applied index, errors; o 3.6 acrescenta outras): https://raw.githubusercontent.com/etcd-io/etcd/release-3.5/etcdctl/ctlv3/command/printer.go e https://raw.githubusercontent.com/etcd-io/etcd/release-3.6/etcdctl/ctlv3/command/printer.go (lido 2026-12-15) · Raft, espera da eleição sorteada num intervalo como 150–300 ms: https://raft.github.io/raft.pdf (lido 2026-12-15) |
| Precisão ensinada (⚠) | consenso não é "todos concordam": é a **maioria** que decide, e a maioria de quaisquer duas votações sempre tem uma máquina em comum; o lado minoritário de uma partição para de confirmar escritas (o Raft escolhe consistência, no sentido do CAP), mas um líder antigo pode servir leituras velhas, a menos que as leituras passem por ReadIndex (confirmar com a maioria) ou por leases; o Raft é **um dos** mais usados, não "o mais usado" (Paxos/Multi-Paxos no Spanner e no Chubby; o ZooKeeper usa ZAB); número par de máquinas não aumenta a tolerância (4 tolera 1, como 3); o líder antigo que volta descobre um mandato maior e deixa de ser líder; o "Da prática" desta aula é nosso e da literatura, não do especialista |
| Aplicação de referência | etcd, o armazenamento do estado de um cluster Kubernetes (real) · eleição num cluster de 3 nós (simulada, visual) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro. Mapa do assunto, objetivos e banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): regra do tempo de espera da eleição (≫ ida e volta, ≪ intervalo entre falhas); revisão do etcd como token de cerca; custo da distância; bloco novo "Com a IA"; teste 2 vira cenário · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" com A1 (tabela maioria/tolerância; duas maiorias se cruzam), A2 (latência da escrita pela posição das máquinas; disco), A3 (espera da eleição em números: padrões do etcd, tempo sem líder), A4 (ReadIndex, *lease*, `--consistency=l/s`), A5 (ler `etcdctl endpoint status`), A6 (revisão como token de cerca em SQL); glossário + 2 termos; teste 3 ganha a pergunta da leitura; ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 7. Aprofundando (≈ 5 min 50 s)

**TELA:** o título "Aprofundando" e os seis rótulos que vêm a seguir: A1 a conta da maioria · A2 quanto custa uma escrita · A3 a espera da eleição em números · A4 leituras e o líder antigo · A5 olhar um grupo de verdade · A6 a revisão como token de cerca.

**NARRAÇÃO:**
Até aqui, o básico. Agora, as contas e o uso real: a conta da maioria, quanto custa uma escrita, a espera da eleição em números, por que uma leitura pode vir velha, como olhar um grupo de verdade e como usar o número do etcd como token de cerca.

#### A1 — A conta da maioria e por que duas maiorias sempre se encontram

**TELA:** a regra "maioria = metade arredondada para baixo + 1 · tolera = N − maioria" e a tabela, linha por linha:

| N | maioria | tolera |
|---|---|---|
| 1 | 1 | 0 |
| 2 | 2 | 0 |
| 3 | 2 | 1 |
| 4 | 3 | 1 |
| 5 | 3 | 2 |
| 6 | 4 | 2 |
| 7 | 4 | 3 |

As linhas pares (2, 4, 6) acendem ao lado da ímpar anterior: "tolerância igual, mais respostas por escrita". Depois, cinco máquinas com dois círculos de três sobrepostos: "3 + 3 = 6 > 5 → pelo menos **1 em comum**". A máquina em comum leva a escrita para a eleição: "regra de voto: só voto em quem tem o log pelo menos tão atualizado quanto o meu". Rodapé: "mesma ideia de R + W > RF (aula 11.4)".

**NARRAÇÃO:**
Com N máquinas, a **maioria** é a metade arredondada para baixo, mais um. E as falhas toleradas são o que sobra: N menos a maioria.
Com três máquinas, a maioria é dois, e o grupo aguenta uma falha. Com cinco, a maioria é três, e aguenta duas. Com sete, a maioria é quatro, e aguenta três.
Agora repare nos números pares. Com quatro máquinas, a maioria é três, e o grupo aguenta só uma falha, igual a três máquinas. Com seis, aguenta duas, igual a cinco. Passar de ímpar para o par seguinte não aumenta a tolerância. Só aumenta quantas respostas cada escrita espera.
E por que nada confirmado se perde? Duas maiorias do mesmo grupo somam mais que N. Com cinco máquinas, três mais três dá seis, que é mais que cinco. Então elas têm pelo menos **uma máquina em comum**.
A maioria que guardou a escrita e a maioria que elege o próximo líder se cruzam. E, com a regra de voto que você viu, "só voto em quem tem o log pelo menos tão atualizado quanto o meu", o eleito tem a escrita. É a mesma ideia da conta de leituras e escritas que se cruzam, da aula onze ponto quatro.

#### A2 — Quanto custa uma escrita: a conta pela posição das máquinas

**TELA:** "tempo de uma escrita ≈ ida e volta até o seguidor mais rápido que completa a maioria + gravar no disco". Três mapas:
1. "3 máquinas na mesma região (ida e volta ~1 ms) → poucos ms".
2. "líder e 1 seguidor em São Paulo, o 3º nos EUA (~120 ms, valor de exemplo)": a maioria é líder + São Paulo, a escrita segue rápida; depois o seguidor de São Paulo apaga, e cada escrita passa a esperar os EUA (seta longa, em alerta).
3. "3 máquinas em 3 continentes → toda escrita paga ao menos uma viagem longa".
Embaixo, um disco com um relógio: "cada máquina grava no disco antes de responder · etcd pede SSD".

**NARRAÇÃO:**
O líder confirma quando a maioria guardou, contando ele mesmo. Com três máquinas, basta o líder e **o seguidor mais rápido**. Então o tempo de uma escrita é, mais ou menos, a ida e volta até o seguidor mais rápido que completa a maioria, mais o tempo de gravar no disco.
Com as três máquinas na mesma região, a ida e volta é de cerca de um milissegundo, e a escrita leva poucos milissegundos.
Agora, o líder e um seguidor em São Paulo, e o terceiro nos Estados Unidos, com uma ida e volta de, digamos, cento e vinte milissegundos. A maioria é o líder mais o seguidor de São Paulo, então a escrita continua rápida. Mas, se o seguidor de São Paulo cair, cada escrita passa a esperar os Estados Unidos.
E com três máquinas em três continentes, toda escrita paga pelo menos uma viagem longa.
O disco também entra na conta. Cada máquina grava a escrita no disco antes de responder, e um disco lento atrasa tudo. Por isso os guias do etcd pedem disco rápido, de estado sólido.

#### A3 — O tempo de espera da eleição, em números

**TELA:** a régua da §2: "ida e volta ≪ espera da eleição ≪ tempo entre falhas". Dois cartões de valores: "artigo do Raft: 150–300 ms (exemplo)" · "etcd, padrão: sinal de vida a cada **100 ms** · espera da eleição **1.000 ms** (confira a sua versão)". Etiqueta: "recomendação de ajuste do etcd: espera ≥ 10 × a ida e volta".
A conta: "ida e volta 150 ms (regiões diferentes) → espera ≥ 1,5 s" → linha do tempo do líder caindo: "≈ 1 espera (até alguém desconfiar) + 1 rodada de votos ≈ 1,5 a 2 s sem líder · nenhuma escrita confirmada". Por último, uma balança: "curta demais → eleições à toa" · "longa demais → buraco maior a cada falha real".

**NARRAÇÃO:**
A régua da eleição: a ida e volta precisa ser bem menor que a espera da eleição, e a espera bem menor que o tempo entre falhas.
Os valores do artigo do Raft, de cento e cinquenta a trezentos milissegundos, são de exemplo. O etcd vem, de fábrica, com um sinal de vida a cada cem milissegundos e uma espera da eleição de mil milissegundos. Confira na versão que você usa. E a documentação de ajuste do etcd recomenda uma espera de pelo menos dez vezes a ida e volta entre as máquinas.
Uma conta. Com máquinas em regiões diferentes e uma ida e volta de cento e cinquenta milissegundos, a espera fica em um segundo e meio ou mais.
Quanto tempo o grupo fica sem líder quando o líder cai? Mais ou menos uma espera da eleição, até alguém desconfiar, mais uma rodada de votos. Algo como um segundo e meio a dois segundos, nesse exemplo. E, durante esse tempo, nenhuma escrita é confirmada.
Espera curta demais: eleições à toa a cada atraso comum. Espera longa demais: um buraco maior a cada falha real.

#### A4 — Leituras: por que o líder antigo pode responder velho, e as duas saídas

**TELA:** o líder antigo, isolado na partição da §4: um ✗ sobre "confirmar escrita", mas uma seta de "leitura" ainda saindo dele, com um valor velho em alerta. Duas saídas:
1. "ReadIndex": o líder confirma com a maioria que ainda é líder → "custa 1 ida e volta · nunca velha".
2. "*Lease* (prazo de liderança)": o líder responde sozinho até o prazo vencer → "mais rápido · depende de relógios parecidos (aula 12.3)".
Embaixo, o etcd: `etcdctl get chave --consistency=l` ("linearizável, padrão: passa pela maioria → decidir: dono da trava") · `etcdctl get chave --consistency=s` ("serializável: qualquer membro, mais rápido, talvez velho → só exibir", aula 12.4).

**NARRAÇÃO:**
Na partição, o líder antigo, isolado, não confirma escritas. Mas ainda pode responder leituras com o que tem, e o que ele tem pode já estar velho. Duas saídas.
A primeira se chama **ReadIndex**. Antes de responder, o líder confirma com a maioria que ainda é o líder. Custa uma ida e volta, e a resposta nunca é velha.
A segunda é o **prazo de liderança**, em inglês *lease*. O líder responde sozinho enquanto um prazo não vence, supondo que ninguém mais foi eleito nesse prazo. É mais rápido, mas depende de os relógios das máquinas andarem parecido, o problema dos relógios da aula doze ponto três.
No etcd, isso vira uma escolha em cada leitura. A leitura linearizável, que é o padrão, passa pela maioria. A leitura serializável deixa qualquer membro responder com o que tem: mais rápida, e possivelmente velha. Use a primeira para decidir, por exemplo, quem é o dono da trava. E a segunda só para exibir. É a mesma regra da aula doze ponto quatro.

#### A5 — Como olhar um grupo de verdade

**TELA:** o comando `etcdctl endpoint status --cluster -w table` e a saída ilustrativa (colunas do etcd 3.5, encurtadas):

```
ENDPOINT          | IS LEADER | RAFT TERM | RAFT INDEX | RAFT APPLIED INDEX
https://10.0.0.1  | false     | 7         | 48211      | 48211
https://10.0.0.2  | true      | 7         | 48211      | 48211
https://10.0.0.3  | false     | 7         | 48190      | 48190
```

As colunas acendem uma de cada vez, com a leitura: "IS LEADER: **um** `true` só" · "RAFT TERM: o **mesmo** mandato em todas" · "RAFT INDEX: igual ou quase igual (o 3º está só alcançando)". Dois sinais de problema em alerta: "um membro cada vez mais para trás → lento ou isolado" · "mandato subindo a toda hora (7, 8, 9… em minutos) → eleições à toa: espera curta para a rede ou máquinas sobrecarregadas". No fim: `etcdctl endpoint health --cluster` → "saudável?" por membro.

**NARRAÇÃO:**
Como olhar um grupo de verdade? No etcd, um comando mostra uma linha por membro. Na tela está uma saída de exemplo, com três membros.
Leia assim. Primeiro: existe **um** líder só, uma linha marcada como líder. Segundo: o **mesmo mandato** em todas as linhas. Terceiro: a posição no log igual, ou quase igual, em todos.
Um membro com a posição um pouco atrás, como o terceiro, está só alcançando. Um membro que fica cada vez mais para trás está lento ou isolado.
E um mandato que sobe a toda hora, sete, oito, nove, em poucos minutos, quer dizer eleições à toa: a espera da eleição está curta demais para a rede, ou as máquinas estão sobrecarregadas.
Outro comando responde, membro por membro, se ele está saudável.

#### A6 — A revisão do etcd como token de cerca, no banco

**TELA:** o etcd entregando a trava com "revisão 1043". O recurso protegido com uma coluna `ultima_revisao`. O comando:
`UPDATE agenda SET … , ultima_revisao = 1043 WHERE id = 5 AND ultima_revisao <= 1043` → `UPDATE 1`.
Um dono antigo acordando de uma pausa com "revisão 1041" → o mesmo comando com 1041 → `UPDATE 0`, em alerta: "perdeu a vez". Rodapé: "token de cerca (aula 12.3) + escrita condicional (aula 12.1)".

**NARRAÇÃO:**
Por último, juntando com a aula doze ponto três. Lá você viu o token de cerca: cada novo dono recebe um número maior, e o banco recusa escrita com número velho.
Com o etcd, o número vem pronto. A trava devolve a **revisão** em que foi pega, por exemplo, mil e quarenta e três. O recurso protegido guarda a maior revisão que já viu, e só aceita escritas com revisão maior ou igual a ela.
Um dono antigo, que acorda de uma pausa com a revisão mil e quarenta e um, muda zero linhas. É a escrita condicional da aula doze ponto um, com a revisão como condição.

### 8. Com a IA (≈ 1 min 45 s)

**TELA:** o título "Com a IA" e os dois rótulos que vêm a seguir: IA1 o básico com a IA · IA2 aprofundando com a IA. Num canto, a etiqueta "a IA executa, você julga". O assistente aparece como um terminal genérico do Claude Code (exemplo; vale qualquer assistente).

**NARRAÇÃO:**
Agora a aula de novo, com um assistente de IA. O exemplo aqui é o Claude Code, mas vale para qualquer assistente. A IA executa; quem julga é você, com o que acabou de aprender. E ela nem sempre acerta.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto: "Meu grupo de consenso tem 4 máquinas. Quantas falhas ele tolera, e o que acontece numa partição de 2 contra 2?" Embaixo, uma resposta plausível: "maioria = 3 · tolera 1 falha (o mesmo que 3 máquinas)" · "2 × 2: nenhum lado tem maioria → nenhum aceita escritas". Ao lado, o cartão "confira": "fala em maioria? ✓" · "4 tolera o mesmo que 3? ✓ prefira número ímpar" · "'os dois lados continuam escrevendo'? (se aparecer, ✗: cérebro dividido)".

**NARRAÇÃO:**
Primeiro o básico. Descreva o grupo à IA, por exemplo quatro máquinas, e pergunte quantas falhas ele tolera e o que acontece numa partição de dois contra dois.
Uma resposta boa faz a conta da maioria: três de quatro, então tolera uma falha, igual a um grupo de três. E, na partição de dois contra dois, nenhum lado tem maioria, então nenhum aceita escritas.
Confira com a aula. Se a resposta não falar em maioria, desconfie. Se disser que os dois lados continuam escrevendo, é o cérebro dividido que o Raft existe para evitar.

#### IA2 — aprofundando com a IA

**TELA:** novo pedido: "Preciso que só um processo trabalhe nesta fila por vez. Escreva a eleição de líder." O código devolvido, com trechos em alerta: `cache.set("lider", eu, nx=True, px=10000)` renovado a cada 5 s · o líder gravando direto no banco, sem revisão · para saber quem é o dono, `etcdctl get /lider --consistency=s`. Quatro cartões "pegue na revisão": "eleição com chave com prazo no cache, sem token de cerca? ✗ consenso inventado" · "use um serviço pronto e a revisão como token: `… WHERE ultima_revisao <= :rev` (A6)" · "leitura serializável para decidir quem é o dono? ✗ linearizável (A4)" · "espera da eleição e tempo sem líder? (A3)". No canto: `etcdctl endpoint status --cluster -w table` (A5).

**NARRAÇÃO:**
Agora o aprofundando. Peça à IA uma eleição de líder, por exemplo, para que só um processo trabalhe numa fila por vez.
Aqui o risco não é ela escrever um Raft. É inventar consenso sem perceber. O sinal mais comum: uma eleição feita com uma chave com prazo no cache, e o líder gravando direto no banco, sem token de cerca. Um líder que pausa volta e grava junto com o novo.
Peça o caminho da aula: um serviço pronto, como o etcd, e a revisão da trava como token de cerca no banco, da parte A6.
Depois confira a leitura. Para saber quem é o dono da trava, ela usou a leitura linearizável ou a serializável? A parte A4 mostrou: para decidir, a linearizável.
E peça os números: qual é a espera da eleição, e quanto tempo o grupo fica sem líder quando o líder cai, com a conta da parte A3. Para conferir o grupo rodando, use o comando de status da parte A5.

### 9. Fechamento do módulo (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, as nove aulas do módulo numa linha, com a última acesa.

**NARRAÇÃO:**
Resumindo: no Raft, a maioria elege o líder, a maioria confirma cada escrita, e a minoria para em vez de divergir.
Com isso fechamos o módulo. No próximo, o mesmo dado em várias formas: lote, fluxo e eventos.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Num grupo de três máquinas, quantos votos um candidato precisa para virar líder? E quantas máquinas podem cair sem parar o grupo? *(→ §2, §4, A1)*
2. Um colega propõe um grupo de consenso com 4 máquinas, "mais seguro que 3". Outro quer espalhar as 3 máquinas por três continentes, "para sobreviver a qualquer desastre". O que você responde a cada um? *(→ §4, §6, A2)*
3. O líder antigo ficou do lado minoritário de uma partição. O que acontece com as escritas que ele recebe, o que acontece com as leituras, e o que ele faz quando a rede volta? *(→ §4, A4)*

<details><summary>Respostas</summary>

1. Dois votos (a maioria de três). Uma máquina pode cair (§2, §4; a tabela em A1).
2. Ao primeiro: 4 máquinas toleram só 1 falha, como 3, porque a maioria de 4 é 3; e cada escrita espera mais respostas. Melhor 3 ou 5. Ao segundo: a escrita só é confirmada quando a maioria guardou, então cada escrita pagaria uma viagem entre continentes (100 ms ou mais). Só vale se o negócio precisa mesmo sobreviver à perda de uma região inteira e aceita essa latência (§4, §6; a conta em A2).
3. Nenhuma é confirmada, porque ele não consegue maioria. Leituras, ele ainda pode responder com dado velho, a menos que confira com a maioria antes (ReadIndex) ou use um prazo de liderança. Quando a rede volta, ele vê um mandato maior, deixa de ser líder e descarta o que não foi confirmado (§4; leituras em A4).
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
| Leitura linearizável × serializável (etcd) | a primeira confere com a maioria antes de responder e nunca é velha; a segunda é respondida por qualquer membro, mais rápida e pode ser velha |
| ReadIndex · *lease* | duas formas de o líder servir leitura sem risco de ser velha: confirmar com a maioria que ainda é líder (ReadIndex) ou confiar num prazo de liderança (*lease*), que depende dos relógios |
