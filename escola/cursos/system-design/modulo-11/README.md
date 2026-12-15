# Módulo 11 — Dados distribuídos I: replicação e particionamento

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 3 · Arquiteto |
| Objetivo do módulo | Ao final, o aluno sabe quando uma máquina de banco deixa de bastar e sobe a escada antes de distribuir; explica réplicas e o dado atrasado que elas trazem, separando leitura de decisão de leitura de exibição; escolhe entre replicação síncrona e assíncrona por dado; reconhece multi-líder e sem líder, com a conta do quórum e o que ela não garante; escolhe a chave de partição (faixa × hash) e prevê e alivia pontos quentes, rebalanceando sem mover quase tudo. |
| Pré-requisito | Módulo 3 (3.2 chaves, 3.3 transações, 3.4 índices, 3.5 N+1) · Módulo 6 (6.4 escalar na vertical primeiro, 6.6 cache) · Módulo 7 (7.2 redundância e failover) |
| Aulas | 6 (numeração sem mudança: as mudanças G1–G4 e G6–G15 da GRADE não tocam este módulo) |
| Duração total de narração | ≈ 69,0 min de roteiro (soma das fichas: 2.008 + 1.877 + 1.877 + 2.033 + 2.190 + 2.089 = 12.074 palavras a ~175 palavras/min, com as seções "Aprofundando" e "Com a IA" de cada aula), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15); antes da demonstração com a IA (2026-12-15), ≈ 61,2 min (10.703 palavras); antes da mudança de 2026-12-15, ≈ 32,4 min (5.663 palavras) |
| Aplicações de referência | Instagram (de um banco para vários; perfil e réplicas) · banco × contador de curtidas · editor de documentos sem rede e mensagens do Discord · SaaS multi-tenant (sim) · celebridade (usuário-estrela genérico) e Black Friday — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | DDIA cap. 5 (replicação) e cap. 6 (particionamento) · vídeos do especialista (E1) (lista abaixo) · S3 insights I2-48, I2-51, I2-52, I2-54, I2-55 · blogs públicos de engenharia do Instagram (2012) e do Discord · documentação oficial do PostgreSQL, MySQL, Cassandra, DynamoDB, Cosmos DB, MongoDB, Elasticsearch e Citus · Karger et al. (1997) |
| Fontes do especialista (E1) | `E1:V26` (sharding) · `E1:V28` (escolher um banco, CAP, quórum) · `E1:V04` (CQRS: réplica de leitura não é CQRS) · `E1:V32` (do zero a um milhão: réplicas) · `E1:V12` (placar ao vivo: chave de partição no log) · `E1:V27` (encurtador de URL: chave de partição num banco wide-column) |
| Fio condutor | o quadro "arquitetura atual" do banco crescendo um degrau por vez: um banco só (11.1) → primária com réplicas tracejadas (11.2–11.3) → outros modelos de réplica (11.4) → o banco partido em P0, P1, P2 (11.5) → a partição quente e o anel (11.6) |
| Fios que atravessam o curso | escada de escalar (11.1 retoma a 6.4 e termina no sharding); decidir com números (11.1, 11.3, 11.6); "nunca confira saldo numa réplica nem num cache" (11.2, 11.3, 11.4) antecipa o módulo 12; o log particionado da 11.5 prepara o módulo 13 e o placar da 15.4a |
| Projeto-espinha | a 11.6 fecha o módulo: o projeto do aluno ganha a capacidade "ler no lugar certo e saber como se dividiria" (leituras de decisão × exibição, replicação por dado, chave de partição, ponto quente previsto) |
| Próximo módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Status | roteiros v0 das 6 aulas prontos (2026-12-04); revisão de conteúdo e enriquecimento em 2026-12-05 (aplicada por recomendação, dono avalia); aguardando o primeiro aluno |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [11.1](aula-11.1-por-que-distribuir/roteiro.md) | Por que distribuir: quando uma máquina não basta | a escada antes de distribuir (com partição na mesma máquina antes do sharding, e ordens de grandeza); os três sinais (escrita, tamanho, disponibilidade e distância) | ~11,5 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [11.2](aula-11.2-replicas-de-leitura-e-atraso/roteiro.md) | Réplicas de leitura e atraso de replicação | primária e réplicas; atraso; leitura de decisão × exibição; ler as próprias escritas pela posição no log; a armadilha da mesma requisição | ~10,7 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [11.3](aula-11.3-replicacao-sincrona-vs-assincrona/roteiro.md) | Replicação síncrona vs assíncrona | durabilidade × latência; RPO e RTO; síncrona para uma ou um quórum, assíncrona para o resto; gravou × já mostra | ~10,7 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [11.4](aula-11.4-multi-lider-e-quorum/roteiro.md) | Multi-líder e sem líder (quórum) | conflitos (CRDT, transformação operacional); R + W > RF; reparo na leitura e anti-entropia; régua ONE / QUORUM / ALL; o que o quórum não garante | ~11,6 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [11.5](aula-11.5-particionamento-sharding/roteiro.md) | Particionamento (sharding) | chave de partição; faixa × hash (`% N`); consultas entre partições; identificadores sem o contador do banco (UUID v7) | ~12,5 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [11.6](aula-11.6-hot-spots-e-rebalanceamento/roteiro.md) | Hot spots e rebalanceamento | de onde vem o ponto quente; três alívios; o cliente gigante do SaaS; `% N` × anel (com nós virtuais) × partições fixas | ~11,9 min | v0 | não produzida (fase de conteúdo, sem mídia) |

## Termos que o módulo introduz

escala vertical · escala horizontal · replicação · réplica de leitura · partição na mesma
máquina (particionamento de tabela) · particionamento entre máquinas (*sharding*) · shard lógico · ponto único de falha · primária (líder) · réplica
(seguidora) · log de mudanças · atraso de replicação · consistência eventual · leitura de
decisão · leitura de exibição · ler as próprias escritas · leituras monotônicas · posição no log ·
roteamento automático de leitura ·
replicação síncrona · replicação assíncrona · semissíncrona · durabilidade · failover · RPO · RTO ·
zona · multi-líder · conflito de escrita · o último vence · CRDT · transformação operacional · sem líder · fator de
replicação · quórum · reparo na leitura · anti-entropia · nível de consistência (ONE / QUORUM / ALL) · linearizabilidade
(nomeada; aprofundada no módulo 12) · partição · chave de partição · cardinalidade ·
partição por faixa · partição por hash · módulo (`%`) · roteador · consulta entre
partições · multi-tenant · UUID v4 · UUID v7 · hash estável · ponto quente (*hot spot*) · distribuição desigual (*skew*) ·
chave quente · sufixo aleatório · partição dedicada · rebalanceamento · hashing
consistente · nós virtuais · partição lógica · vizinho barulhento · cota (por cliente) ·
chave composta. A definição de cada um está no glossário da aula que o
apresenta.

## Decisões do módulo

- 2026-12-04: numeração do módulo 11 sem mudança. Nenhuma das mudanças G1–G4 e G6–G15 da GRADE (mapa v2, §3) mexe nas aulas 11.1–11.6.
- 2026-12-04: 11.1 adota a escada do especialista (vertical → índices e consultas → cache → réplicas → partição) como esqueleto (decisão 30 do mapa) e completa com os três sinais do DDIA, porque a fonte não dá números. Exemplo real: os shards lógicos do Instagram, contados no blog público deles.
- 2026-12-04: 11.2 ensina a regra que falta na fonte (mapa, "saldo em réplica": alternativa como regra): **leitura de decisão vai à primária, dentro da transação; leitura de exibição pode ir à réplica. Nunca confira saldo numa réplica nem num cache.** A regra volta na 11.3 e na 11.4.
- 2026-12-04: 11.2 usa "primária e réplica" e cita "mestre e escravo" só como nomes antigos que o aluno vai encontrar. Atraso normal: milissegundos a poucos segundos; minutos é sinal de problema.
- 2026-12-04: 11.3 mostra o espantalho "síncrona para todas as réplicas" e ensina a configuração usual: síncrona para uma réplica ou qualquer uma de um grupo (quórum), assíncrona para o resto; escolha por dado e, quando o banco deixa, por transação.
- 2026-12-04: 11.4 usa RF = 3 e QUORUM = 2 (a fonte usa RF = 10). Diz em voz alta que R + W > RF não dá linearizabilidade; o nome aparece só no glossário e a garantia forte fica para o módulo 12. Multi-líder vem do DDIA (a fonte não cobre).
- 2026-12-04: 11.5 fica **neutra entre faixa e hash** (decisão 21 do mapa: manter o nosso). O especialista trata hash como padrão e faixa como rara; a aula registra a divergência no "Da prática" e ensina a regra: escolha pela consulta que mais importa. Partição por tempo é o caso comum de faixa; tenant é a chave natural em SaaS, sem precisar quebrar em microsserviços antes (mapa, divergência 15).
- 2026-12-04: 11.5 mostra o hash com o ponto de dado que sempre cai na mesma partição (padrão P8); a 11.6 repete o P8 no anel de hashing consistente, com o ponto que continua no mesmo servidor quando um servidor novo entra.
- 2026-12-04: 11.6 ensina os dois alívios da chave quente (mapa, "chave quente": os dois): a partição dedicada do especialista **e** o sufixo aleatório do DDIA, mais a regra "leitura quente → cache e réplicas". A celebridade é um tile genérico de usuário-estrela, nunca uma pessoa real.
- 2026-12-04: 11.6 corrige "consistent hashing é como todo NoSQL faz": anel nos bancos estilo Dynamo; faixas que se dividem sozinhas ou número fixo de partições em outros.
- 2026-12-04: a conta `% 3 → % 5` da 11.6 foi refeita: só 3 de cada 15 chaves ficam no lugar (80% se movem).
- 2026-12-05: revisão de conteúdo e enriquecimento das 6 aulas (aplicada por recomendação, dono avalia). Contribuições: 11.1 a escada ganha o degrau **"partição na mesma máquina"** antes do sharding (particionamento declarativo do PostgreSQL/MySQL: a tabela que só cresce) e ordens de grandeza marcadas como valores típicos; 11.2 "ler as próprias escritas" pela **posição no log** (não por tempo) e a armadilha da mesma requisição (criar e buscar cai na réplica); 11.3 **RPO e RTO** nomeados e "gravou no disco × aplicou" (níveis de `synchronous_commit`); 11.4 CRDT e transformação operacional nomeados, reparo na leitura e anti-entropia; 11.5 seção "quem dá o número do pedido?" (contador por pedaço colide; UUID v4 × **UUID v7** × 64 bits com o pedaço dentro; identificador gerado na aplicação); 11.6 **o cliente gigante do SaaS** (vizinho barulhento; pedaço dedicado + chave composta + cota por cliente) e nós virtuais no anel. Perguntas do teste reescritas como cenários de decisão.
- 2026-12-05: ⚠ precisões: 11.4 "artigo do Dynamo (2007)" ≠ DynamoDB de hoje (líder por partição); 11.4 o Discord trocou depois por outro banco da mesma família (2023); 11.5 o `hash()` embutido de várias linguagens (Python, por exemplo) não é estável entre processos, e um roteador precisa de hash estável; 11.1 o termo "partição" passa a distinguir a partição na mesma máquina do sharding (11.5 e 11.6 tratam do sharding).
- 2026-12-05: bloco **"Com a IA"** (≈ 30 s, entre "Da prática" e "Fechamento") nas 6 aulas, aplicado por recomendação (dono avalia). Erros típicos que o aluno precisa pegar: pular para o sharding com números que cabem numa máquina e propor réplicas para problema de escrita (11.1); mandar à réplica a leitura de decisão e a leitura logo depois da escrita (11.2); síncrona exigindo todas as réplicas e "síncrona = réplicas atualizadas" (11.3); QUORUM tratado como garantia de máquina só e ler-somar-gravar o saldo (11.4); hash embutido instável no roteador e contador do banco depois de particionar (11.5); sufixo aleatório em todas as chaves e rebalanceamento automático por CPU (11.6). Na 11.1, o conselho de IA que estava no "Da prática" mudou para esse bloco.
- 2026-12-05: **coerência entre aulas** (aplicada por recomendação, dono avalia): 11.3 refere à 7.8 para RPO e RTO (definidos lá, cronometrando a restauração do backup), em vez de defini-los como novos.
- 2026-12-15: **revisão 2, destrinchar antes de perguntar** (skill `escola-conteudo-e-perguntas`, aplicada por recomendação, dono avalia): cada aula ganhou `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos, 14 a 15 perguntas com gabarito comentado e erro típico, nos 7 tipos) e a seção "Para aprofundar" no roteiro, com o *como fazer* que faltava (11.1: onde olhar os números no PostgreSQL, contas de bolso, partição declarativa e as três armadilhas, Instagram com esquemas; 11.2: medir o atraso no PostgreSQL e MySQL e as armadilhas da primária sem escrita e do `NULL`, ler as próprias escritas por LSN, contas de dívida e de alcance, réplica não é backup; 11.3: `synchronous_standby_names` com `FIRST`/`ANY`, níveis de `synchronous_commit` e `SET LOCAL`, o semissíncrono do MySQL que cai para assíncrono em silêncio, contas de latência e perda, o caso do GitHub de 2012 no DDIA; 11.4: fórmulas do quórum e RF par, Cassandra na prática, o último vence com relógios, DynamoDB/MongoDB/Cosmos DB e um CRDT à mão; 11.5: roteador com hash estável, índice local × global, Citus e MongoDB, contas de identificadores; 11.6: achar o ponto quente, N do sufixo, quanto se move em cada esquema, que banco usa qual esquema e a cota com 429). Testes com ponteiros. Nenhum erro de precisão encontrado no conteúdo existente; objetivos e narração sem mudança.
- 2026-12-15: **"Para aprofundar" virou a seção narrada "Aprofundando"** (decisão do dono): a aula tem o conteúdo inteiro, primeiro o básico, depois o aprofundamento, tudo narrado (TELA + NARRAÇÃO), em partes A1, A2… com os mesmos números (os ponteiros `→ An` do banco continuam válidos). Não existe mais teto de 6 min nem leitura fora do vídeo; aula longa ganha capítulos e checagens. Narração do Aprofundando: 11.1 +804 palavras; 11.2 +699 palavras; 11.3 +808 palavras; 11.4 +939 palavras; 11.5 +921 palavras; 11.6 +875 palavras. Produção de vídeo adiada: fase de conteúdo, sem mídia. Diário do aluno pergunta se a parte "Aprofundando" ficou clara.
- 2026-12-15: **ordem da aula Da prática → Aprofundando → Com a IA; Com a IA vira demonstração** (decisão do dono, METODOLOGIA §3): a seção Com a IA, agora a última antes do fechamento, demonstra a aula com um assistente de IA (o curso mostra o Claude Code) em duas partes: IA1, o básico com a IA (o pedido na tela, a resposta, o que confere e o que não), e IA2, aprofundando com a IA (partes do Aprofundando aplicadas com a IA e os erros típicos dela nesse nível, que o aluno pega na revisão). Os erros típicos antigos continuam. Cada banco ganhou 1 pergunta de interpretar a saída da IA. Dependências corrigidas: 11.6 A1 citava o bloco Com a IA como fonte das métricas (agora a própria A1 motiva as duas medidas pela seção três); 11.5 A1 citava "o erro da seção nove" (agora explica o efeito ali mesmo; a etiqueta "§9" saiu da TELA); referências de numeração velhas em 11.1 A1 ("seção sete" → seis, Da prática) e 11.6 A4 ("seção oito" → sete, Da prática). Narração do módulo: 10.703 → 12.074 palavras.

## Peças novas propostas

Nenhuma. O módulo usa só peças registradas e as variantes da linha de design v1.4:

| Peça ou variante | Onde aparece |
|---|---|
| Banco de dados | todas as aulas; "primária" é um rótulo, não uma peça nova |
| réplica (Banco com contorno tracejado, cinza "derivado") | 11.1, 11.2, 11.3, 11.4 (líderes e nós), 11.6 |
| partição (Banco com fatia e rótulo P0, P1…) | 11.1, 11.5, 11.6 |
| log/tópico (Fila como slots numerados) | 11.5 (o log de eventos particionado) |
| worker (Servidor com engrenagem) | 11.5 (um consumidor por partição) |
| Cache · Cliente · Servidor (API) · Balanceador · Rede | 11.1 (quadro "arquitetura atual"), 11.2, 11.5, 11.6 |

Elementos de cena (não são peças recorrentes, não pedem cor): o cronômetro do atraso
(11.2), as cartas registrada e simples (11.3), o anel de nós e a régua de consistência P18
(11.4), a máquina `hash(chave) % N` (11.5), o anel de hashing consistente e os quadradinhos
das partições lógicas (11.1, 11.6), o tile de usuário-estrela (11.6). Se o anel voltar no
módulo 12 (12.6 usa a régua P18), vale avaliar se ele vira elemento padronizado da linha.

## Aplicações de referência

| Aula | Exemplo prático | Tipo | Como entra |
|---|---|---|---|
| 11.1 | Instagram passando de um banco só para vários | real | só o que o blog público de 2012 conta: PostgreSQL, milhares de shards lógicos em poucas máquinas |
| 11.2 | "postei e não apareceu no meu perfil" | real | só comportamento observável; a correção "ler as próprias escritas" é apresentada como técnica comum, não como o desenho interno do app |
| 11.3 | transferência num banco (síncrona) × curtida (assíncrona) | real | comportamento e configurações públicas dos bancos |
| 11.4 | editor de documentos sem rede (estilo Google Docs offline) · mensagens do Discord num banco wide-column | real | multi-líder como modelo mental do editor; Discord só pelo que o blog público conta |
| 11.5 | mensagens do Discord particionadas por canal + janela de tempo · SaaS multi-tenant (empresa como chave) | real · sim | a chave do Discord vem do blog público de 2017 |
| 11.6 | post de celebridade (usuário-estrela genérico) · produto da Black Friday | real | sem pessoa real nem logo; Black Friday como calor de leitura (cache e réplicas) |
