# Mapa de necessidades — o que cada aula precisa, antes de avaliar o canal do especialista

> v0, 2026-12-04. Pedido do dono: antes de avaliar o canal do YouTube do especialista
> (Renato Augusto) e escrever o resto do curso, mapear **o que o curso inteiro precisa,
> aula por aula**. A avaliação do canal vai conferir quais necessidades ele cobre. Livros e
> documentação oficial preenchem só o que ele não cobre (`../../METODOLOGIA.md` §4, ordem
> das fontes).
>
> Base: [`GRADE.md`](GRADE.md) v1 (102 aulas, módulos 00 a 16),
> [`APLICACOES-DE-REFERENCIA.md`](APLICACOES-DE-REFERENCIA.md) e as fontes já extraídas em
> `../../../system-design/01-knowledge/`. Texto nosso; nada é citação.

## Como ler

- **Conceito:** o núcleo técnico que a aula precisa ensinar, com precisão.
- **Da prática:** o que só quem viveu conta. Escrito como **perguntas para procurar** nos
  vídeos do especialista (histórias, conselhos, números reais, erros comuns, mercado e carreira).
- **Visual:** a metáfora ou o diagrama de que a tela precisa (referência para as nossas
  telas, nunca cópia).
- **Exemplo real:** a aplicação de referência e o que dela a aula usa.
- **Já temos:** o que as fontes extraídas já cobrem. Abreviações:
  - **S1 "seção"** = síntese do DDIA cap. 1 (`s1-ddia-ch01-…`), pelo título da seção;
  - **S2 K1–K9** = ideias do vídeo de revisão do DDIA (`s2-renato-ddia-review.md`);
  - **S3-P1 §2 #n / §3 #n** = tópico n da fase 1 / fase 2 do "Mapa do Arquiteto" (`s3-mapa-do-arquiteto-part1.md`);
  - **S3-P2 §n** = seção da aula 05 (`s3-mapa-do-arquiteto-part2.md`);
  - **I1-xx / I2-xx** = insights dos bancos `s3-insights-part1.md` e `s3-insights-part2.md`;
  - **Gn** = lacuna G1–G23 apontada pelo S3.
  - Uma célula que **começa com `—`** conta como **sem cobertura**, mesmo que o tema seja
    apenas nomeado em alguma fonte (a observação entre parênteses diz onde).
- **Prioridade:** quanto a aula **depende da experiência do especialista** (e não de
  conhecimento de livro-texto). **alta** = sem história real e julgamento de mercado a aula
  fica rasa; **média** = o livro dá o núcleo e a prática enriquece; **baixa** = livro e
  documentação bastam.
- Atenção: a coluna "Where it goes" dos bancos de insights usa a numeração antiga (v0) dos
  módulos. Aqui tudo já foi traduzido para a numeração da GRADE v1.

---

## Módulo 00 — Antes de começar

| Aula | Conceito (o núcleo técnico) | Da prática (o que só quem viveu conta) | Visual (o que a tela precisa mostrar) | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 00.1 Como este curso funciona | 3 níveis; teste opcional da aula; prova de nível para pular blocos; o mapa como referência de longa duração; estudo pontual × estudo da coluna inteira. | Como ele recomenda usar um roteiro denso sem se afogar? Quanto tempo por semana ele acha realista? Quem já trabalha ganha relendo o básico? | O curso como um mapa de metrô: 3 linhas (níveis), estações (módulos), atalho da prova de nível. | a própria escola (como o app da escola é construído) | I1-02, I1-13, I1-16, I2-79 | baixa |
| 00.2 Como estudar sem travar | Não estudar em linha reta até dominar; seguir e voltar; aprender fazendo; documentação oficial para ferramentas; IA como tutor; inglês não é barreira. | Como ele estudou quando travou? Que erro de estudo ele mais vê em mentorados? Como usar IA sem parar de aprender? Como foi passar na certificação em 14 dias? Como lidar com frustração e cansaço? | Curva de aprendizado com "pula e volta"; ciclo fazer → quebrar → consertar. | o aluno usando a IA (Claude Code ou outra) como tutor | I1-01 a I1-10, I1-15, I1-92, I2-79, I2-80 | alta |
| 00.3 Os papéis | Dev × arquiteto de software (design de baixo nível, requisitos funcionais) × arquiteto de soluções (design de alto nível, requisitos não funcionais) × corporativo; a sobreposição; o "squad de arquitetura". | Como é o dia a dia de cada papel? Empresas brasileiras têm o cargo? Quem faz o papel quando não tem? Demanda e faixa de mercado? Como foi a transição dele de dev para arquiteto? | Dois mapas lado a lado: um módulo por dentro (baixo nível) e caixas e setas entre serviços (alto nível); a entrega do mapa de um papel ao outro. | e-commerce (catálogo, carrinho, desconto, pedido) | S3-P2 §1; I2-01 a I2-07, I2-77; G23 | alta |

## Módulo 0 — Como pensar em sistemas

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 0.1 O que é system design | As cinco peças (banco, cache, busca, fila, lote) combinadas para cumprir requisitos; não é design de tela nem escolha de framework; as três perguntas (falha, cresce, muda). | Que decisão de arquitetura ruim ele já viu custar caro? Quando copiar a arquitetura de uma big tech deu errado num cliente? O que ele pergunta primeiro ao chegar num sistema novo? | As cinco peças montando o app de delivery; a tela bonita na frente, o sistema atrás. | iFood | S1 "The frame"; S2 K1, K4, K8; S3-P2 §3 (fechamento); I2-38 | média |
| 0.2 Toda aplicação é um sistema de dados | O ciclo do dado (entra, é guardado, consultado, transformado, sai); dado original × derivado. | Em que projeto ele viu que o problema era o fluxo de dados e não o código? Relatório (dado derivado) que derrubou a parte transacional? | O dado como um rio: fonte e afluentes derivados (contorno tracejado). | iFood · Instagram (foto entra, vira feed) | S1 "The frame"; S2 K1, K9; I2-30 | média |
| 0.3 Arquitetura é comportamento | As quatro situações: crescer, falhar, sofrer pressão, evoluir. | Qual pico real ele enfrentou (Black Friday, campanha)? Em que momento o arquiteto entra (dinheiro, gateway)? Um sistema que ninguém conseguia mudar? | O mesmo desenho sob quatro situações (lupa, raio, pressão, relógio). | iFood no almoço de domingo · Pix fora do ar | S1 "The three concerns"; S2 K2; I2-06, I2-62 | média |
| 0.4 Trade-off | Toda escolha tem ganho e custo; não existe "melhor tecnologia"; todo padrão pede um "baseado em quê?". | Uma escolha dele que trocou uma dor por outra? O que ele pergunta quando alguém propõe microsserviços ou CQRS? Como ele defende um trade-off para gestor ou cliente? | A balança do curso; feed pré-calculado na escrita × montado na leitura. | Twitter (fan-out) · WhatsApp | S1 "Scalability" (Twitter); S2 K6, K7, K8; I2-47, I2-58 | alta |
| 0.5 KISS e YAGNI | Over-engineering; projetar para a carga real; atalho consciente e registrado; monólito antes de serviços. | O caso mais exagerado de over-engineering que ele viu? Projeto que morreu de complexidade antes de ter usuários? Como convencer um time a não começar com microsserviços? O "sistema de padaria" com DDD? | O portão instalado antes do muro; clínica pequena com 12 serviços × 1 app bem dividido. | agenda de clínica pequena (sim) | S1 "Maintainability" (simplicidade); I1-56, I1-62, I1-63, I1-64, I2-10, I2-31, I2-38 | alta |

## Módulo 1 — Como o computador e a rede funcionam

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 1.1 Computador, memória e processador | CPU, memória volátil e rápida, disco persistente e lento; ordens de grandeza; a consequência: o cache. | Onde ele viu a falta dessa base levar a uma decisão errada? Sistema que ficou rápido só por mover algo para a memória? | Escada de latências (ns → ms) em escala humana; prateleira ao lado × armazém longe. | buscador do Google (memória) · script lendo CSV grande (sim) | S3-P1 §2 #1–3; I1-17, I1-20, I1-25 | baixa |
| 1.2 SO, processos e threads | Processo, thread, escalonador, troca de contexto; por que conexões têm limite; pool de conexões. | Um incidente de "conexões demais" que ele viveu? Como dimensionar um pool na prática? Por que containers dependem disso? | O SO como porteiro dividindo a CPU; processos como apartamentos, threads como moradores; fila no pool. | servidor web local (sim) · limite de conexões do Postgres | S3-P1 §2 #2–4; I1-18, I1-21; G5 | média |
| 1.3 Concorrência vs paralelismo | Organizar várias tarefas × executar ao mesmo tempo; I/O × CPU; laço de eventos; condição de corrida (apresentação). | Que stack ele usa para muita concorrência e por quê? Um bug de concorrência real? | Um cozinheiro alternando panelas × vários cozinheiros. | WhatsApp (milhões de conexões por servidor) | S3-P1 §3 #8c; I1-22; G5 | média |
| 1.4 Cliente e servidor | Papéis, não máquinas; o servidor não confia no cliente; atualização otimista; o caminho de um clique. | O framework escondendo a rede: um caso que ele viu? Validação só no front que virou falha? | O caminho da curtida em 5 passos. | "curtir" no Instagram | S3-P1 §2 #11; I1-26, I1-33 | média |
| 1.5 IP, DNS, TCP e UDP | Endereço, pacote, roteador, DNS, portas, aperto de mão, TCP × UDP, QUIC. | Como ele avalia a resposta para "o que acontece depois do Enter"? Um incidente de DNS que ele viu? | Envelope com endereço (IP), lista telefônica (DNS), ligação com confirmação (TCP) × megafone (UDP). | abrir youtube.com · chamada de vídeo (UDP) | S3-P1 §2 #11; I1-30, I1-31, I1-33, I1-45 | baixa |
| 1.6 HTTP em 10 minutos | Métodos, seguro e idempotente, status, cabeçalhos, cache HTTP, sem estado. | GET × POST na entrevista dele? Erros que ele vê (200 com erro no corpo, status errado)? Cache HTTP que serviu dado errado? | Requisição e resposta como formulário com campos; faixas de status. | API de uma plataforma de vídeos | S3-P1 §2 #11, #13; I1-32, I1-39, I1-110 | média |
| 1.7 Latência é física | Velocidade da luz na fibra, ida e volta, banda ≠ latência, contar viagens, CDN. | Tela lenta que era viagem e não cálculo? Servidor nos EUA atendendo usuário no Brasil: o custo real? Região de nuvem São Paulo × Virgínia: preço × latência? | Mapa São Paulo → Virgínia com o pulso de luz; contador de idas e voltas. | Netflix/YouTube servindo do Brasil (cache no provedor) | S1 "Describing performance"; I1-20 | média |

## Módulo 2 — APIs: o contrato do sistema

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 2.1 API como contrato | Fronteira; pedido, entrada, resposta, erros; dentro muda, fronteira não; comportamento visível vira contrato (lei de Hyrum). | Integração com parceiro que quebrou por mudança "inofensiva"? Como ele documenta contratos? O que aprendeu integrando gateways de pagamento brasileiros? | Porta na parede com o documento do contrato; "escrito" × "usado de verdade". | Stripe / Mercado Pago | S3-P1 §2 #13; I1-30; G1 | média |
| 2.2 REST na prática | Recursos com substantivos, método pelo efeito, status que orienta o cliente; REST × RESTful; HATEOAS. | Erros de modelagem REST que ele mais vê em revisão? Ele usa HATEOAS de verdade? | Substantivos × verbos; faixas de status 2xx/4xx/5xx. | API do clone de Twitter | S3-P1 §2 #13; I1-39, I1-40, I1-110, I1-111 | média |
| 2.3 Paginação, filtro e ordenação | Toda lista tem limite; deslocamento × cursor; filtro e ordem no servidor; desempate. | Endpoint que listava tudo e caiu em produção? Quando o deslocamento fica lento? O caso do marketplace com milhões de itens? | Lista infinita cortada em páginas; o marcador (cursor). | feed do Instagram · lista do Mercado Livre | S3-P1 §2 #13; I1-41, I1-42 | média |
| 2.4 Versionamento de API | Compatível × incompatível; acrescentar em vez de mudar; v1 e v2 lado a lado; descontinuar medindo o uso. | Quanto tempo ele mantém uma versão velha viva? Como avisa os clientes? Versão nova que quebrou app de celular antigo? | v1 e v2 lado a lado, clientes migrando aos poucos. | Stripe (versão por data) | S3-P1 §2 #13; I1-43 | média |
| 2.5 REST, gRPC, GraphQL | Escolher pelo problema medido; over/under-fetching; gRPC entre serviços; esquema tipado. | Onde ele usou gRPC ou GraphQL de verdade, e se arrependeu? O que cai em entrevista sênior? | Três jeitos de pedir num restaurante (cardápio fixo, monte o seu, pedido interno da cozinha). | GitHub (REST + GraphQL) · serviços internos | S3-P1 §2 #13; I1-44 | média |

## Módulo 3 — Dados: o básico que ninguém pode pular

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 3.1 Onde mora o estado | Guardado × calculado × temporário; fonte da verdade; servidor sem estado. | Sessão em memória que quebrou o login ao escalar? Preço velho vindo do cache na hora de pagar? | Três caixas (banco, servidor, memória) com a pergunta "se sumir agora, o que se perde?". | carrinho do Mercado Livre | S1 "The frame"; S3-P2 §3 #2 (camada sem estado); I1-78, I1-79 | média |
| 3.2 Banco relacional e SQL | Tabelas, chaves, cardinalidade, JOIN, SQL declarativo, migração de esquema. | Sintomas de quem só conhece o ORM? Esquema mal modelado que custou caro? Escrever SQL à mão ainda vale? | Tabelas ligadas por chaves; um para muitos. | pedidos do iFood | S3-P1 §2 #9; I1-26, I1-28, I1-46, I1-47, I1-49 | média |
| 3.3 Transações e ACID | Commit e rollback; o problema que cada letra resolve; transação curta. | Dinheiro sumido ou duplicado por falta de transação? Transação esperando um gateway externo? Como ele pergunta ACID em entrevista? | A caixa "transação" com os quatro cartões; dois saques ao mesmo tempo. | Pix (contas no mesmo banco) | S3-P1 §2 #9; I1-23, I1-48; S3-P2 §8 | média |
| 3.4 Índices | Varredura × índice; árvore B; leitura rápida em troca de escrita e espaço; EXPLAIN; chave estrangeira sem índice. | Consulta lenta que um índice resolveu, e índice que piorou a escrita? Como ele investiga consulta lenta em produção? | Índice remissivo de um livro; a árvore B com poucos níveis. | busca por @ no Instagram | S3-P1 §3 #8d; I1-52 | média |
| 3.5 O problema N+1 | Reconhecer pelo log; corrigir com JOIN ou busca em lote; o número de consultas não cresce com a lista. | Um N+1 em produção que ele achou? Como ele cobra isso em entrevista? | O log de consultas crescendo junto com a lista. | feed do clone de Instagram | S3-P1 §3 #8d (há diagrama no banco de imagens); I1-24, I1-53 | média |

## Módulo 4 — Segurança básica

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 4.1 Autenticação vs autorização | "Quem é você" × "o que pode fazer"; 401 × 403; autorização no servidor a cada pedido; BOLA; papéis. | Vazamento por checar só o login, um caso que ele viu? Permissões em sistema com vários clientes (empresas)? | Crachá (quem é) × chave da sala (o que pode). | Google Drive | S3-P1 §2 #12; I1-36; G2 | média |
| 4.2 HTTPS e TLS | Sigilo, integridade, identidade do servidor; o que não protege (metadados, honestidade do site); HSTS; onde o TLS termina. | Sistema em produção sem HTTPS que ele encontrou? Certificado expirado derrubando serviço? | Envelope lacrado × cartão-postal. | app de banco no Wi-Fi público | S3-P1 §2 #12; I1-34 | baixa |
| 4.3 Senhas, sessões e tokens | Hash lento com sal (Argon2id); sessão × token pelo custo de revogar; OAuth/OpenID Connect. | Base de senhas em MD5 que ele encontrou? JWT que não dava para revogar? Quando vale o login social? | Moedor (hash) com sal; pulseira de evento (token) × lista na portaria (sessão). | "Entrar com Google" · login do clone | S3-P1 §2 #12; I1-35 | média |
| 4.4 CORS e fronteiras de confiança | Origem; política de mesma origem; preflight; o CORS protege o usuário, não a API; fronteira de confiança. | O "conserto" errado de CORS que ele mais vê (liberar tudo)? Como ele responde a pergunta de entrevista? | O porteiro do navegador conferindo a lista de origens. | front do clone chamando a API em outro domínio | S3-P1 §2 #12; I1-37, I1-111, I2-69 | média |

---

## Módulo 5 — Requisitos e estimativas

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 5.1 Comece pelas perguntas | Perguntar antes de desenhar: usuários, leituras e escritas, volume, latência aceitável; respostas viram requisitos. | Que perguntas ele faz no primeiro dia com um cliente? Projeto que deu errado por não perguntar? O anti-padrão de desenhar caixinhas logo de cara na entrevista? | Lista de perguntas antes do quadro em branco. | Uber | S2 K4; I2-71, I2-74; G22 | alta |
| 5.2 Requisitos funcionais e não funcionais | O que faz × como se comporta (disponibilidade, latência, escala, segurança). | Como transformar "tem que ser rápido" em número com o cliente? Requisito não funcional esquecido que custou caro? | Duas colunas; a funcional vai para o baixo nível, a não funcional para o alto nível. | Uber (o que faz × quão rápido acha o motorista) | S1 "Requirements vocabulary"; S3-P2 §1; I2-01 | média |
| 5.3 "Escalar o quê?" | Parâmetros de carga: usuários, RPS, volume, conexões; cada um pede técnica diferente. | Sistema que escalou a coisa errada? Qual métrica de carga ele olha primeiro? | Painel com quatro mostradores. | Twitter (leituras) · WhatsApp (conexões) · YouTube (banda) | S1 "Describing load"; S2 K3 | média |
| 5.4 Capacity planning | RPS, concorrência, utilização, saturação, taxa de erro, quantas instâncias o pico pede, margem. | Um planejamento de Black Friday real: números, margem, o que falhou? Chute × cálculo, uma história? Como ele mede utilização em produção? | Copo enchendo (utilização → saturação); a conta de instâncias passo a passo. | checkout na Black Friday | S3-P2 §3 #1 (exemplos de conta); I2-41, I2-42, I2-43, I2-44 | alta |
| 5.5 Estimativas de guardanapo | RPS, armazenamento e banda com contas simples; potências de 10; números que todo programador deveria saber. | Ele faz conta de guardanapo no trabalho ou só em entrevista? Estimativa que errou por ordem de grandeza? Como o entrevistador avalia a conta? | Guardanapo com a conta; tabela de ordens de grandeza. | armazenamento que o YouTube recebe por dia | S3-P2 §4 (YouTube: usuários, sessão, tamanho de arquivo), §3 #4 (tabela de latências); I2-74 | alta |
| 5.6 Leitura vs escrita | Trabalho na escrita (fan-out) × na leitura; proporção e distribuição; celebridades. | Um sistema dele com leitura muito maior que escrita e como resolveu? O caso híbrido das celebridades? | Carteiro entregando em cada caixa (escrita) × cada um buscando no correio (leitura). | Twitter | S1 "Describing load" (Twitter); S2 K3 | média |
| 5.7 Custo é requisito | Nuvem × servidor próprio; elasticidade × capacidade fixa; custo entra no desenho. | Conta de nuvem que explodiu? Quando servidor próprio saiu mais barato? Como ele apresenta custo ao cliente? | Duas curvas de custo: degraus (fixa) × acompanhando a demanda (elástica). | startup pequena (sim) | S3-P1 §3 #9; I1-90, I2-45; G3, G16 | alta |

## Módulo 6 — Desempenho

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 6.1 Throughput e latência | Quanto aguenta × quanto demora; vazão sem taxa de erro não diz nada. | Vazão bonita com metade das requisições falhando? Qual métrica ele cobra num objetivo de serviço? | Estrada: faixas (vazão) × velocidade (latência). | Pix | S1 "Describing performance"; S2 K5; I2-43 | baixa |
| 6.2 Percentis | p50, p95, p99; a cauda; medir do lado do cliente; nunca tirar média de percentis. | Cliente reclamando com a média boa? O p99 que importava porque eram os maiores clientes? | Histograma com cauda longa e marcas p50/p95/p99. | abertura do app do iFood | S1 "Describing performance"; S2 K5 | média |
| 6.3 Gargalos e saturação | O recurso que satura primeiro; o gargalo muda de lugar quando você resolve um. | Como ele achou o gargalo num incidente? Escalou a aplicação e o banco caiu? | Ampulheta; o gargalo pulando para a camada de baixo. | clone sob teste de carga | S3-P2 §3 #1, #2; I2-44, I2-48 | alta |
| 6.4 Vertical vs horizontal | Máquina maior × mais máquinas; por que o banco é o último a escalar. | Quando a máquina maior foi a decisão certa? Custo de horizontalizar cedo demais? | Prédio crescendo para cima × vários prédios. | Instagram nos primeiros anos | S1 "Coping with load"; S3-P2 §3 #2; I2-48 | média |
| 6.5 Balanceador e sem estado | Distribuição, verificação de saúde, sessão "grudada", estado fora do servidor. | Sessão presa num servidor que quebrou o login? O que se aprende montando um balanceador com nginx? Quando ele aceita sessão grudada? | Recepcionista distribuindo clientes; servidores vazios por dentro. | qualquer app com várias instâncias | S3-P2 §3 #2; I2-46 | média |
| 6.6 Cache | Cache-aside, write-through, TTL, invalidação, dado velho, avalanche de cache (*stampede*), o que não vai para o cache. | Quando ele viu cache dar errado em produção (dado velho, avalanche, cache usado como banco)? O que ele nunca põe em cache? Como usa Redis no dia a dia? | Sem cache × cache-aside; relógio do TTL; a avalanche quando a chave expira. | perfil de celebridade no Instagram · página de produto | S3-P1 §3 #8 (há diagrama no banco de imagens); I1-20, I1-78, I1-79 | alta |
| 6.7 CDN | O que vai para a borda; cache na borda; invalidação. | Ganho real de CDN que ele mediu? CDN servindo versão velha depois do deploy? | Mapa com pontos de borda perto dos usuários. | Netflix / YouTube | S3-P1 §3 #8e; I1-85 | baixa |
| 6.8 Trabalho assíncrono | Aceitar agora, processar depois; fila, worker, 202; nova tentativa; fila de mensagens mortas. | Checkout síncrono que travou? Fila que encheu e ninguém viu? RabbitMQ × SQS × Kafka na vida real? | Síncrono (usuário esperando a roda girar) × assíncrono (recibo + worker em outra máquina). | e-mail de confirmação · processamento de vídeo | S3-P1 §3 #8b (há diagrama); I1-80, I1-81, I1-82, I1-84, I2-18 | alta |
| 6.9 Anti-padrões de desempenho | Busy Database, No Caching, Chatty I/O, Noisy Neighbor, Retry Storm, Improper Instantiation, Monolithic Persistence. | Lógica em stored procedure que travou o banco? Cliente barulhento num SaaS? Qual anti-padrão ele mais encontra em consultoria? | Uma cena por anti-padrão no mesmo painel administrativo. | painel administrativo lento (sim) | S3-P2 §3 #2 (lista do board); I2-49, I2-50; G17 | alta |

## Módulo 7 — Confiabilidade e operação

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 7.1 Falha vs defeito | Defeito de um componente × falha do sistema; hardware, software, humano; tolerância a defeitos. | O pior incidente que ele viveu, e a causa (humana?)? Como ele conduz um pós-incidente? | Três tipos de raio; defeito local contido × falha que se espalha. | quedas públicas (WhatsApp, AWS) | S1 "Reliability" | média |
| 7.2 Redundância e failover | Peças sobressalentes, réplica promovida a primária, redundância geográfica. | Failover que não funcionou na hora? Quando ele recomenda (ou não) várias regiões, pelo custo? | Dois data centers; um pega fogo e o outro assume. | banco com réplica no clone | S3-P2 §3 #4; I2-63, I2-65 | alta |
| 7.3 Disponibilidade e SLA | Converter % em minutos; SLI, SLO, SLA; orçamento de erro. | SLA em contrato com multa: como se negocia? Quantos noves são realistas para uma empresa média? | Tabela de noves com o relógio de indisponibilidade por dia, semana, ano. | página de status de um serviço de nuvem | S3-P2 §3 #4 (números lidos), §8 (correção de seis noves); I2-61, I2-62 | média |
| 7.4 Degradação, retry, circuit breaker | Degradação graciosa; timeout; retry com backoff e *jitter*; disjuntor; tempestade de retries. | Uma tempestade de retries que derrubou tudo? Disjuntor na vida real? Como um marketplace grande perde um bloco sem perder o site? | Disjuntor de casa; um bloco apagado e o resto da página acesa. | Netflix (recomendação some, vídeo continua) | S3-P2 §3 #2 (Retry Storm), #4 (disjuntor e retry no board); I2-66; G15, G18 | alta |
| 7.5 Observabilidade | Logs, métricas, tracing; alertas; provar que o plano de capacidade funcionou. | Incidente achado (ou perdido) por falta de tracing? Que ferramentas ele usa? Alerta demais que ninguém olha? | Painel de métricas; um trace como linha do tempo atravessando serviços. | logs e métricas do clone | S3-P2 §3 #4; I2-43, I2-68; G19 | alta |
| 7.6 Deploy sem parar | Containers, CI/CD, rolling, blue-green, canário, feature flag, rollback, migração de banco compatível. | Um deploy que derrubou produção? Migração de banco durante o deploy? Como começar CI/CD do zero? | Trocar o pneu com o carro andando; o canário. | lançamento gradual de recurso em app grande | S3-P1 §2 #15, §3 #10; I1-21, I1-87, I1-88, I1-93, I2-64; G4 | alta |
| 7.7 Chaos engineering | Quebrar de propósito, em ambiente controlado; dias de jogo. | Empresas brasileiras fazem isso? Ele já fez? Por onde começar pequeno? | O macaco desligando servidores ao acaso. | Netflix (Chaos Monkey) | S1 "Reliability"; I2-67 | média |

## Módulo 8 — Modelos de dados e armazenamento

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 8.1 Relacional vs documento | Localidade do documento, joins, esquema na escrita × na leitura, descompasso objeto–tabela. | MongoDB escolhido por moda, e o arrependimento? Quando o documento foi a escolha certa? | O currículo como uma ficha única × espalhado em tabelas. | perfil do LinkedIn | I1-50, I2-36; S2 (mapa do livro) | média |
| 8.2 Chave-valor, colunas, grafos e busca | O problema que cada tipo resolve; índice invertido. | Redis como sessão? A dor de operar um motor de busca? Grafo em produção, ele já usou? | Quatro gavetas diferentes para quatro tipos de pergunta. | sessão · "pessoas que você talvez conheça" · busca do Mercado Livre | S3-P1 §3 #1; I1-50, I1-51; G10 | média |
| 8.3 Como os dados vão para o disco | Log só de acréscimo, árvore B × LSM, amplificação de escrita. | Quando o motor de armazenamento pesou na escolha de um banco? | Caderno que só acrescenta × fichário sempre ordenado. | app que grava métricas muito rápido (sim) | — (S2 só nomeia o tema) | baixa |
| 8.4 OLTP vs análise | Banco que opera × banco que responde relatórios; armazenamento colunar; ETL. | Relatório rodando no banco de produção e derrubando o sistema? Quando ele separa o analítico? | Caixa registradora × contador no escritório. | iFood: pedido × relatório do restaurante | S2 K9 (de passagem) | média |
| 8.5 Como escolher um banco | Pela consistência e pelo padrão de acesso, não por "relacional ou não"; persistência poliglota; o que o time conhece. | A resposta errada que reprova na entrevista? Quais critérios ele usa? Postgres para quase tudo? | Árvore de decisão a partir da pergunta do acesso. | três apps do catálogo, um banco para cada | S3-P2 §6 (M4); I2-33, I2-36, I2-56 | alta |

## Módulo 9 — Evolução

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 9.1 Manutenibilidade | Operabilidade, simplicidade, evolutividade como requisitos. | Sistema que ninguém queria tocar: como chegou lá? Código escrito para gente ler? | Quadro de luz com fios soltos × organizado e etiquetado. | sistema interno de empresa (sim) | S1 "Maintainability"; I1-55, I1-57 | média |
| 9.2 Formatos e compatibilidade | JSON, Protobuf, Avro; compatibilidade para trás e para frente; evolução de esquema. | App antigo no celular quebrado pela API nova? Migração de esquema em produção sem parar? | Duas versões do dado convivendo; o leitor que ignora campo novo. | app antigo falando com a API nova | I1-38, I1-43 (só no nível de API) | média |
| 9.3 Dívida técnica e legado | Dívida como decisão registrada; causas; refatoração; estrangular o legado aos poucos. | Histórias da carreira passada em legado? Dívida que nunca foi paga e virou bug? Como convencer o negócio a pagar dívida? | Juros compostos; a figueira estranguladora envolvendo o sistema velho. | sistema bancário antigo com app novo | S3-P1 §3 #7; I1-55, I1-71, I1-72, I1-73, I1-76; G9 | alta |
| 9.4 Monólito, modular, microsserviços | Por que começar pelo monólito modular; quando e como extrair um serviço; custo operacional. | Os casos por trás do conselho "microsserviços, não caia nessa"? Empresa que voltou ao monólito? Corte sem DDD que deu errado? | Uma caixa → caixa com divisórias → caixas separadas ligadas por rede. | Shopify (modular) × Netflix (microsserviços) | S3-P2 §2 #3, #4; I2-31 a I2-35; G14 | alta |

---

## Módulo 10 — Domínio e fronteiras

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 10.1 Domínio e subdomínios | Principal, de suporte, genérico; o principal é onde está o dinheiro e as regras. | Como ele achou o domínio principal num cliente? O caso do banco (crédito no centro)? | Mapa de ilhas de tamanhos diferentes. | iFood: pedido, pagamento, cadastro | S3-P2 §2 #1; I2-10, I2-11, I2-12 | alta |
| 10.2 Bounded contexts e linguagem ubíqua | A mesma palavra com sentidos diferentes marca uma fronteira. | O caso da palavra "limite" no banco? A reunião em que a ambiguidade apareceu? | A palavra "pedido" em três salas, com três significados. | "pedido" para cliente, restaurante, entregador | S3-P2 §2 #1; I2-13; G11 | alta |
| 10.3 Event Storming | Eventos no passado, comandos, atores, políticas, modelos de leitura; agrupar em contextos. | O quadro do sistema de apostas e o erro que ele achou relendo? Como conduzir o workshop: quem chamar, quanto tempo? | Parede de post-its coloridos virando contextos. | workshop do fluxo do delivery (sim) | S3-P2 §2 #1a; I2-15, I2-16, I2-19, I2-21; G12 | alta |
| 10.4 Context map e anticorrupção | Cliente–fornecedor, conformista, camada anticorrupção. | Integração com gateway sem camada anticorrupção que contaminou o domínio? | Um tradutor na fronteira entre dois países. | integração com gateway de pagamento | S3-P2 §2 #1; I2-14, I2-20 | alta |
| 10.5 Arquitetura limpa e hexagonal | Dependências apontam para dentro; portas e adaptadores; trocar banco e framework. | Ele já trocou banco ou framework graças a isso? Entidades anêmicas que viu? Quando é exagero? | Hexágono com adaptadores plugáveis; o núcleo não vê o banco. | clone com banco trocável | S3-P2 §2 #1b, #2; I2-24 a I2-29; G13 | média |

## Módulo 11 — Replicação e particionamento

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 11.1 Por que distribuir | Escala, disponibilidade, latência; e o custo que vem junto. | O momento em que um banco só não bastou num projeto dele? Até onde se vai com um Postgres bem cuidado? | Uma máquina saturada que vira várias. | Instagram saindo de um banco só | S2 (parte II do livro); I2-48, I2-51 | alta |
| 11.2 Réplicas e atraso | Primária e réplicas; atraso; "ler o que acabou de escrever". | O bug "postei e sumiu"? Separar leitura e escrita no framework: o que deu errado? | Primária e réplicas com um relógio de atraso. | "postei e não apareceu no meu perfil" | S3-P2 §3 #2, §8; I2-52, I2-54 | média |
| 11.3 Síncrona vs assíncrona | Durabilidade × latência; semissíncrona. | Dado perdido num failover assíncrono? | Carta registrada × carta simples. | banco (síncrona) × curtidas (assíncrona) | S3-P2 §8; I2-55 | baixa |
| 11.4 Multi-líder e quórum | Conflitos de escrita, "último vence", quórum (escrita + leitura > réplicas). | Ele já operou Cassandra ou parecido? | Dois escritórios editando a mesma planilha; votação por maioria. | Google Docs offline · Cassandra no Discord | — (S2 só nomeia quórum) | baixa |
| 11.5 Sharding | Chave de partição; por faixa × por hash; consultas que cruzam partições. | Quando ele recomendou ou evitou sharding? Uma chave escolhida errado? | Arquivo dividido por letra; anel de hash. | mensagens do Discord por canal | S3-P2 §3 #2 (só nomeado); I2-51 | média |
| 11.6 Hot spots e rebalanceamento | Chave quente; rebalancear; hash consistente. | Produto da Black Friday derrubando uma partição? | Um caixa com fila enorme e os outros vazios. | post de celebridade · produto da Black Friday | S1 "Describing load" (celebridades, de passagem) | média |

## Módulo 12 — Consistência, transações e consenso

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 12.1 Race conditions | Ler-modificar-escrever; atualização perdida; venda dupla; travas e operações atômicas. | Dois compradores e o último ingresso: um bug real? Estoque negativo em e-commerce? | Duas mãos pegando o último ingresso. | Sympla | — (I1-22 só dá a base de threads) | alta |
| 12.2 Níveis de isolamento | Read committed, snapshot, serializable; a anomalia que cada um deixa passar. | Qual isolamento ele usa por padrão e quando sobe? | Escada de níveis com as anomalias bloqueadas a cada degrau. | saldo da carteira (sim) | — | média |
| 12.3 Idempotência | Chave de idempotência; nova tentativa segura; deduplicação; entrega "pelo menos uma vez". | Cobrança duplicada real? Como gateways brasileiros tratam? Fila que entregou duas vezes? | Botão "pagar" apertado três vezes, uma cobrança; carimbo "já processado". | Stripe (chave de idempotência) | S3-P2 §3 #3; I2-59 | alta |
| 12.4 O que dá errado em sistemas distribuídos | Rede que perde, atrasa e duplica; relógios descompassados; processos que pausam. | Bug de relógio ou fuso entre servidores? Timeout em que não se sabia se a operação tinha acontecido? | Mensagem perdida, atrasada, duplicada; relógios fora de compasso. | relógios diferentes entre servidores (sim) | — | média |
| 12.5 Consistência forte, fraca, eventual | Escolher por tipo de dado. | Como ele classifica os dados de um projeto (vitrine × saldo)? | Dois painéis: vitrine atrasada e tudo bem; saldo travado até confirmar. | vitrine × saldo | S3-P2 §3 #3; I2-52, I2-53, I2-55, I2-60 | alta |
| 12.6 CAP e PACELC | A versão precisa: na partição, consistência ou disponibilidade; fora dela, latência × consistência; C de CAP ≠ C de ACID. | Como ele cobra CAP em entrevista? O erro do "escolha dois de três" que ele vê? | Rede partida: o nó escolhe responder velho ou recusar; o ramo "senão" do PACELC. | WhatsApp sem rede · banco sem rede | S3-P2 §3 #3, §8; I2-57 | média |
| 12.7 ACID vs BASE | O que cada modelo promete. | Um caso em que BASE foi a escolha certa, não "a pior"? | Balança entre as duas promessas. | curtidas × transferência | S3-P2 §3 #3; I1-23, I2-60 | baixa |
| 12.8 Transações distribuídas e saga | Commit em duas fases; saga orquestrada × coreografada; compensação; outbox. | Uma saga que ele implementou e as compensações que doeram? O total com frete, desconto e impostos que não cabe numa transação? | Viagem: voo + hotel + carro, com o "desfazer" de cada passo. | pedido de viagem | S3-P2 §2 #4 (só nomeada); I2-05 (motivação) | alta |
| 12.9 Consenso (Raft) | Líder, mandato, log replicado, maioria. | Onde o aluno encontra consenso no dia a dia (etcd, Kubernetes)? | Simulação de eleição num cluster de 3 nós. | cluster de 3 nós (sim) | — (S2 só nomeia Raft) | baixa |

## Módulo 13 — Dados derivados: lote, fluxo e eventos

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 13.1 Original vs derivado | Fonte da verdade; cópias para outros usos; reconstruir o derivado. | Dado derivado tratado como fonte, e o problema que deu? | O rio com a fonte e os reservatórios. | pedido × índice de busca e relatório | S2 K9 | média |
| 13.2 Fila vs log de eventos | Consumir e apagar × guardar e reler; ordem; vários consumidores. | RabbitMQ × Kafka: quando cada um? Kafka usado como fila de tarefas, e o arrependimento? | Esteira que esvazia × livro-razão que só cresce. | fila de e-mails × histórico do pedido | I1-83, I1-84 | alta |
| 13.3 Processamento em lote | Processar depois, em volume; reprocessar; jobs agendados. | Job noturno que passou do horário? | Caminhão que leva tudo de uma vez. | "Retrospectiva" anual do Spotify | — (S2 só nomeia) | baixa |
| 13.4 Processamento de fluxo | Eventos na hora; janelas de tempo; captura de mudanças (CDC). | Antifraude ou rastreamento em tempo real que ele viu de perto? | Esteira contínua com janelas. | fraude no cartão · posição do entregador | — (S2 só nomeia) | média |
| 13.5 Arquitetura orientada a eventos | Publicar e assinar; broker; desacoplar; o custo (depurar, ordem, consistência eventual). | Evento publicado sem ninguém saber quem consome? Eventos que viraram espaguete? | Alto-falante com assinantes que reagem cada um a seu tempo. | "pedido criado" avisando cozinha, entregador, cliente | S3-P2 §2 #5; I2-16, I2-17, I2-18, I2-37 | alta |
| 13.6 Event sourcing e CQRS | Eventos como fonte; projeções; modelos de escrita e leitura separados; CQRS ≠ réplica de leitura. | Quando ele usou event sourcing e quanto custou? O CQRS confundido com réplica que ele vê? | Extrato bancário: o saldo é a soma dos eventos. | extrato bancário | S3-P2 §2 #5, §8; I2-21, I2-58 | alta |

## Módulo 14 — Nuvem, custo e segurança de arquitetura

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 14.1 Mapa da nuvem | Computação, banco gerenciado, armazenamento de objetos, fila; equivalências entre provedores. | A certificação vale a pena? Serviço gerenciado × instalar você mesmo: o que ele escolhe? | As caixas do desenho virando ícones genéricos de serviço. | o desenho do clone traduzido em serviços | S3-P1 §3 #9; S3-P2 §4; I1-90, I1-91, I1-92; G3 | alta |
| 14.2 Elasticidade e auto-scaling | Mínimo, pico e margem; métrica que dispara; tempo de aquecimento. | Auto-scaling que não escalou a tempo? Como ele escolhe os números de mínimo e pico? | Sanfona de servidores abrindo e fechando sobre a curva de demanda. | e-commerce na Black Friday | S3-P2 §3 #2; I2-45; G16 | alta |
| 14.3 Serverless | Funções sob demanda; partida a frio; limites; custo por chamada. | Onde serverless deu certo, e onde a conta assustou? | Luz com sensor de presença. | gerar miniatura de foto enviada (sim) | S3-P2 §2 #6; G21 | média |
| 14.4 Segurança de infraestrutura | Rede privada, WAF, DDoS, injeção de SQL, criptografia em repouso, segredos, menor privilégio. | Incidente de segurança que ele acompanhou? Banco exposto na internet? | Castelo com muralhas em camadas. | ataque DDoS conhecido | S3-P2 §3 #5; I2-69; G20 | alta |
| 14.5 Microsserviços na prática | Gateway, descoberta, HTTP × mensageria, time por serviço. | Os custos que ninguém conta? Quantos serviços para quantas pessoas no time? | Portaria (gateway) e lista telefônica (descoberta). | Uber / Netflix | S3-P2 §2 #4; I2-34, I2-35, I2-37, I2-39, I2-40; G15 | alta |

## Módulo 15 — Projetando sistemas de ponta a ponta

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 15.1 Roteiro da entrevista | Perguntas → estimativa → API → desenho → aprofundar → trade-offs; a rubrica. | O que ele avalia quando entrevista? Os erros mais comuns de candidatos? Como ele treina? | Trilha de seis etapas com relógio. | qualquer app do catálogo | S2 K4; S3-P2 §4; I1-111, I2-73 a I2-77; G22 | alta |
| 15.2 Encurtador de URL | Geração de IDs (contador, base62, hash), leitura pesada, cache, redirecionamento 301 × 302. | Como ele resolveria, ou viu resolverem numa entrevista? | Fluxo de encurtar e de redirecionar. | Bitly | — (S3-P2 §4 só lista o problema) | média |
| 15.3 Feed de rede social | Fan-out na escrita × na leitura; híbrido; ranking; cache da linha do tempo. | Um feed que ele construiu ou revisou? | O fan-out com a exceção das celebridades. | Twitter/X · Instagram | S1 "Describing load" (Twitter); S2 K3 | alta |
| 15.4 Chat | Conexões abertas (WebSocket), entrega garantida, ordem, presença, offline, grupos. | Sistema de tempo real que ele fez ou viu? Conexões abertas atrás do balanceador? | Conexões abertas; os tiques de entrega e leitura. | WhatsApp · Discord | — (S3-P2 §4 só lista o problema) | alta |
| 15.5 Checkout na Black Friday | Capacity planning + fila + idempotência + estoque + pagamento. | Uma Black Friday que ele viveu por dentro? | Fila de entrada; pagamento assíncrono. | Mercado Livre · Amazon | S3-P2 §3 #1; I1-81, I2-42, I2-59, I2-66 | alta |
| 15.6 Venda de ingressos | Concorrência extrema; reserva com expiração; sala de espera; robôs. | Venda de show que caiu (fato público)? Como ele seguraria o pico? | Sala de espera virtual; carrinho com cronômetro. | Ticketmaster · Sympla | — (S3-P2 §4 só lista "reserva de hotel") | alta |
| 15.7 Plataforma de vídeo | Upload × reprodução; transcodificação; armazenamento e banda; CDN. | A resolução do YouTube como entrevista, com os números? | Duas esteiras: a de entrada (upload) e a de saída (reprodução). | YouTube | S3-P2 §4 (caso trabalhado); I2-74 | alta |
| 15.8 Rate limiter | Balde de fichas, janela fixa e deslizante; limite distribuído; 429; limite por chave. | Rate limit que salvou o sistema, ou que faltou? | Balde de fichas reabastecendo. | limite da API do GitHub | — (S3-P2 §4 e o board só nomeiam) | média |

## Módulo 16 — Projeto final

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 16.1 Registro de decisão (ADR) | Contexto, opções, decisão, o que se abre mão, a dívida assumida. | Ele registra decisões? Em que formato? Uma decisão sem registro que ninguém entendia depois? | A ficha de ADR preenchida. | uma decisão do projeto final (sim) | S2 (candidato 3: registro de trade-off); I1-72, I2-03, I2-71 | média |
| 16.2 Projeto final | Perfil de carga, desenho, trade-offs e ADRs de um sistema real. | Como ele revisa um desenho de arquitetura? O que é um portfólio de arquiteto? | O desenho final em camadas, montado peça por peça. | um app do catálogo à escolha do aluno | I1-104, I2-03, I2-71, I2-76 | alta |

---

## 1 · Resumo das lacunas

**102 aulas mapeadas. 12 sem cobertura nenhuma** (célula "Já temos" começando com `—`),
por prioridade:

| # | Aula | Prioridade | Observação |
|---|---|---|---|
| 1 | 15.4 Projeto: chat | alta | só o nome do problema na lista do S3 |
| 2 | 15.6 Projeto: venda de ingressos | alta | só "reserva de hotel" na lista do S3 |
| 3 | 12.1 Race conditions | alta | só a base de threads (I1-22) |
| 4 | 12.4 O que dá errado em sistemas distribuídos | média | DDIA cap. 8 ainda não extraído |
| 5 | 13.4 Processamento de fluxo | média | DDIA cap. 11 ainda não extraído |
| 6 | 15.8 Projeto: rate limiter | média | só nomeado no S3 e no board |
| 7 | 15.2 Projeto: encurtador de URL | média | só nomeado no S3 |
| 8 | 12.2 Níveis de isolamento | média | DDIA cap. 7 ainda não extraído |
| 9 | 8.3 Como os dados vão para o disco | baixa | DDIA cap. 3 ainda não extraído |
| 10 | 11.4 Multi-líder e quórum | baixa | DDIA cap. 5 ainda não extraído |
| 11 | 13.3 Processamento em lote | baixa | DDIA cap. 10 ainda não extraído |
| 12 | 12.9 Consenso (Raft) | baixa | DDIA cap. 9 ainda não extraído |

**Cobertura fina em aula de prioridade alta** (um insight só, ou o tema apenas nomeado,
sem história real). Estas são as que mais dependem do canal:

| Aula | O que já temos | O que falta |
|---|---|---|
| 12.8 Saga | nome + a motivação (I2-05) | um caso real de compensação |
| 12.3 Idempotência | uma linha (I2-59) | cobrança duplicada real; filas que entregam duas vezes |
| 7.4 Degradação, retry, circuit breaker | nomes no board + I2-66 | tempestade de retries vivida; disjuntor em produção |
| 7.5 Observabilidade | I2-68 (uma linha) | incidente achado por tracing; ferramentas |
| 6.6 Cache | cache-aside e "cuidado com o que guarda" | cache dando errado em produção; Redis no dia a dia |
| 14.4 Segurança de infraestrutura | lista de temas (I2-69) | incidentes; configuração mínima recomendada |
| 15.3 Feed | só o DDIA (Twitter) | a visão de quem construiu um feed |
| 13.2 Fila vs log | I1-83, I1-84 | RabbitMQ × Kafka na vida real |
| 14.2 Auto-scaling | I2-45 (os números 2/5/7) | auto-scaling que falhou; como escolher a métrica |
| 7.2 Redundância e failover | I2-63, I2-65 | failover que não funcionou; custo de multi-região |
| 11.1 Por que distribuir | I2-48 | até onde um banco só vai; o momento da virada |
| 5.5 Estimativas de guardanapo | o caso do YouTube | estimativa errada; uso no trabalho real |

Fora das lacunas acima, a parte de **livro-texto** (DDIA cap. 2 a 12) ainda não foi
extraída: só existe a síntese do cap. 1. Os módulos 8, 11, 12 e 13 vão precisar dela de
qualquer jeito para o núcleo técnico, mesmo onde o especialista cobrir a prática.

## 2 · Termos de busca no canal do especialista (pt-BR)

Procurar no título, na descrição e nas legendas. Entre colchetes, variantes em inglês que
ele provavelmente fala.

| Módulo | Termos |
|---|---|
| 00 Antes de começar | como estudar programação · roadmap · trilha de estudos · carreira dev · júnior pleno sênior · arquiteto de software · arquiteto de soluções · diferença entre arquiteto · certificação AWS · cloud practitioner · como estudar com IA · inglês para programador · burnout |
| 0 Como pensar em sistemas | system design · arquitetura de software · o que é arquitetura · trade-off · over-engineering · KISS · YAGNI · DRY · complexidade · "não copie as big techs" · Designing Data-Intensive Applications · livro de arquitetura |
| 1 Computador e rede | como o computador funciona · memória RAM · processo e thread · sistema operacional · concorrência e paralelismo · como a internet funciona · DNS · TCP UDP · HTTP · o que acontece quando digito a URL · latência |
| 2 APIs | API REST · RESTful · HATEOAS · status code · GET vs POST · paginação · versionamento de API · gRPC · GraphQL · contrato de API · integração com gateway |
| 3 Dados básicos | banco de dados relacional · SQL · ACID · transação · commit rollback · índice · otimização de consultas · N+1 · ORM · modelagem de dados |
| 4 Segurança básica | autenticação e autorização · JWT · sessão · cookie · OAuth · hash de senha · Argon2 · MD5 · HTTPS · CORS · segurança em APIs |
| 5 Requisitos e estimativas | requisitos não funcionais · requisitos funcionais · capacity planning · planejamento de capacidade · estimativa · back-of-the-envelope · RPS · Black Friday · custo de nuvem · cloud vs on-premise |
| 6 Desempenho | performance · escalabilidade · escala vertical e horizontal · load balancer · balanceador · nginx · stateless · cache · cache-aside · Redis · CDN · fila · processamento assíncrono · RabbitMQ · worker · anti-patterns de performance · gargalo [bottleneck] |
| 7 Confiabilidade | alta disponibilidade · SLA · noves · failover · redundância · resiliência · circuit breaker · retry · degradação graciosa · observabilidade · monitoramento · tracing · logs · deploy · zero downtime · CI/CD · Docker · GitHub Actions · chaos engineering · incidente · post-mortem |
| 8 Modelos de dados | NoSQL · MongoDB · tipos de banco · banco de grafos · Elasticsearch · busca · chave-valor · qual banco escolher · Postgres · data warehouse · OLTP OLAP |
| 9 Evolução | dívida técnica · legado · refatoração · código limpo · monólito · monólito modular · microsserviços · "microsserviços, não caia nessa" · migração de monólito · strangler · Monolith First · schema · migração de banco |
| 10 Domínio | DDD · Domain-Driven Design · domínio e subdomínio · core domain · bounded context · linguagem ubíqua · Event Storming · context map · camada anticorrupção · arquitetura limpa · clean architecture · hexagonal · ports and adapters · entidade anêmica |
| 11 Replicação e particionamento | replicação de banco · réplica de leitura · read replica · sharding · particionamento · consistência eventual · escalar banco de dados |
| 12 Consistência e transações | consistência · teorema CAP · ACID vs BASE · idempotência · condição de corrida · race condition · concorrência no banco · lock · nível de isolamento · saga · transação distribuída · two-phase commit · outbox · consenso |
| 13 Dados derivados | arquitetura orientada a eventos · event-driven · mensageria · Kafka · RabbitMQ vs Kafka · pub/sub · event sourcing · CQRS · streaming · processamento em lote · batch · ETL |
| 14 Nuvem e segurança de arquitetura | AWS · Azure · GCP · Solutions Architect · auto scaling · elasticidade · serverless · Lambda · API gateway · service discovery · WAF · DDoS · VPC · rede privada · criptografia · segurança na nuvem |
| 15 Projetos ponta a ponta | entrevista de system design · entrevista arquiteto · design do YouTube · encurtador de URL · chat · WhatsApp · feed · rate limiter · sistema de pagamento · reserva · ingressos · ByteByteGo · System Design Interview · mock interview |
| 16 Projeto final | ADR · registro de decisão · documentação de arquitetura · C4 · diagrama de arquitetura · revisão de arquitetura · portfólio |

## 3 · O que as aulas já escritas (módulos 0 a 4) ganhariam com material do especialista

As aulas dos módulos 0 a 4 foram escritas com os bancos de insights (S3) para o "Da
prática" e com livros, RFCs, OWASP e MDN para o núcleo técnico. Os módulos 1 a 4 têm o
núcleo quase todo de fonte primária; o S3 cobre ali só "o que estudar", não como ele
aplica. Onde o "Da prática" atual é nosso (conhecimento de mercado ou livro), e não do
especialista, está marcado com ⚑.

| Aula | Como está hoje | O que ganharia |
|---|---|---|
| 0.1 | conselho "não copie as big techs" (I2-38) | um caso concreto em que copiar deu errado |
| 0.2 | a virada tabela → negócio (I2-30) | um projeto em que o fluxo de dados era o problema |
| 0.3 | "o arquiteto entra quando há dinheiro" (I2-06) | um pico real vivido; um sistema que não conseguia evoluir |
| 0.4 | "estude para resolver problemas" (I2-58) | uma decisão dele que trocou uma dor por outra, com o custo dito |
| 0.5 | "não comece com microsserviços" (I2-31) | a história de over-engineering que ele conta (vídeo de microsserviços) |
| 1.1 | "quem entende memória deduz" (I1-20) | um caso de ganho por mover dado para a memória |
| 1.2 | "poucos entendem o SO" (I1-18); limites de conexão de documentação | incidente real de conexões esgotadas; como ele dimensiona pool |
| 1.3 | "concorrência é fácil com base" (I1-22) | um bug de concorrência real; a stack que ele usa |
| 1.4 | "frameworks escondem a rede" (I1-26) | caso de validação só no front que virou falha |
| 1.5 | "o que acontece depois do Enter" (I1-33) | como ele avalia essa resposta numa entrevista; corrigir a opinião sobre HTTP/3 (I1-45) com a fala dele, se houver |
| 1.6 | GET × POST na entrevista dele (I1-110) | erros de status que ele vê em APIs reais |
| 1.7 | ⚑ "conte as idas e voltas" (nosso, apoiado em I1-20) | caso de lentidão por distância; escolha de região de nuvem no Brasil |
| 2.1 | ⚑ contrato antes do código e lei de Hyrum (nossos) | uma integração quebrada por mudança "inofensiva"; experiência com gateways brasileiros |
| 2.2 | REST "pela metade" e HATEOAS (I1-40) | se ele usa HATEOAS de fato; erros comuns de modelagem |
| 2.3 | ⚑ "lista tudo e cai em produção" (história genérica nossa, ligada a I1-41) | o caso real dele, com números |
| 2.4 | ⚑ "versione desde o primeiro dia" (nosso; I1-43 só diz "versione") | quanto tempo ele mantém versões; como avisa os clientes |
| 2.5 | gRPC e GraphQL para quem tem experiência (I1-44) | onde ele usou de verdade e o resultado |
| 3.1 | sem estado + cuidado com cache (S3-P2, I1-79) | sessão em memória quebrando ao escalar; preço velho do cache |
| 3.2 | não pule relações e cardinalidade (I1-47) | sintomas reais de quem só conhece ORM (I1-28) |
| 3.3 | ACID na entrevista (I1-48) + ⚑ transação curta (nosso) | dinheiro duplicado ou perdido por transação errada |
| 3.4 | ⚑ medir com EXPLAIN (nosso, ligado a I1-52) | como ele investiga consulta lenta em produção; índice que piorou a escrita |
| 3.5 | N+1 derruba candidatos (I1-53) | um N+1 achado em produção; o diagrama dele como referência visual |
| 4.1 | ⚑ "o erro é checar só o login" (nosso, OWASP) | um vazamento por autorização quebrada que ele viu |
| 4.2 | ⚑ "não há motivo para não ter HTTPS" (nosso) | sistema sem HTTPS ou certificado expirado em produção |
| 4.3 | Argon2id, nunca MD5 (I1-35) | uma base em MD5 encontrada; o problema real de revogar JWT |
| 4.4 | CORS como pergunta clássica (I1-37) | o conserto errado que ele mais vê; como ele responde na entrevista |

Resumo: o módulo 0 já tem o especialista no "Da prática" de todas as aulas e ganharia
**histórias** (casos concretos). Os módulos 1 a 4 têm o especialista só como "o que cai
em entrevista"; sete blocos "Da prática" (1.7, 2.1, 2.3, 2.4, 3.4, 4.1, 4.2) e metade do bloco da
3.3 são nossos e são os primeiros candidatos a trocar por material dele, se o canal cobrir.
