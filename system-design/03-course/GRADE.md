# Grade do curso — System Design do zero ao profissional (v1)

> v1, 2026-12-04. Reestruturada depois de extrair as três fontes: DDIA (S1, cap. 1 até
> agora), o vídeo do Renato (S2) e o curso "O Mapa do Arquiteto" (S3: 7 aulas + o board).
> O primeiro aluno é o dono da NoctusAI, que está começando.
> O que mudou desde a v0 está no fim deste arquivo.

## Formato de entrega (decisão do dono, 2026-12-04)

O curso vai ser **telas interativas dentro do produto**, não vídeos estáticos iguais aos
de todo mundo. Narração, animação e legenda continuam, mas a aula conversa com o aluno:

- pausas de checagem ("está fazendo sentido até aqui?", "alguma dúvida?");
- o tutor responde a dúvida e volta para a aula, ou segue em frente se estiver tudo bem;
- quizzes, checkboxes e exercícios com retorno ao longo da aula.

**Ordem de trabalho:** primeiro os roteiros (conteúdo e forma, a partir das aulas 0.1–0.5
validadas pelo dono), depois os mockups das telas para validar a interação, depois o
produto. Os blocos **TELA** dos roteiros já são a base de cada tela.

## Princípios da grade

- **Aulas curtas:** de 5 a 10 minutos, com um conceito por aula. Se precisar de mais, vira duas aulas.
- **Simples sem ser raso:** a linguagem é de quem começa do zero, mas o termo técnico certo aparece sempre e é explicado na hora.
- **Tom profissional:** nada de "hack", nada de promessa. É o raciocínio de um arquiteto, mostrado passo a passo.
- **Dois públicos, uma trilha:** cada aula termina com um **teste da aula** de 3 perguntas, **opcional**: serve só para consolidar e para o aluno se autoavaliar, se quiser. Responder ou acertar nunca é obrigatório e não bloqueia o avanço (decisão do dono, 2026-12-04: sem teste para pular aula no início; por enquanto, nenhum teste barra ninguém). Quem já trabalha na área pula pela **prova de nível**, que existe em cada nível.
- **Decidir com números, não com nomes de tecnologia:** nenhuma ferramenta aparece antes do problema que ela resolve.
- **Toda aula tem o mesmo formato:**
  1. Uma pergunta de abertura.
  2. O conceito.
  3. Um exemplo real.
  4. "O que você abre mão" (o trade-off).
  5. **"Da prática"**: um conselho de quem já viveu aquilo (ver abaixo).
  6. O teste da aula: 3 perguntas opcionais, no final, para autoavaliação.
  7. Um exercício curto.
  8. Uma frase-resumo.
- **Exercício aplicado:** sempre que der, o exercício usa um sistema real (um app que o aluno conhece, ou o exemplo do curso).

## A camada "Da prática"

As aulas gravadas do S3 trazem, além dos tópicos, muitos conselhos, opiniões e histórias
de quem trabalha com arquitetura. Isso é ouro e entra no curso, reescrito por nós:

- **Banco de insights:** `../01-knowledge/s3-insights-part1.md` (I1-01…I1-111) e
  `../01-knowledge/s3-insights-part2.md` (I2-01…I2-81). Cada insight já diz em que
  módulo/aula ele entra.
- **Na aula:** um bloco de 30 a 60 segundos, em **nossas palavras**, que responde "o que
  quem já fez isso sabe e o livro não conta". Nunca é uma citação do curso.
- **Opinião é marcada como opinião.** Onde a fonte simplifica demais, ensinamos a versão
  precisa e dizemos por quê. Exemplos:
  - CQRS não é "separar leitura e escrita em réplicas".
  - O CAP não é "escolha 2 de 3".
  - 86,4 ms/dia de indisponibilidade são seis noves, não cinco.
- **Os visuais servem de referência, nunca de cópia.** Os cadernos visuais privados
  mostram como o Renato explica com diagramas. A gente desenha os nossos.

## Documentação técnica do curso (interna, não exibida ao aluno)

Decisão do dono (2026-12-04): **todo o curso é documentado e especificado**, em três
camadas. Nada disso aparece para o aluno; é a documentação técnica do curso.

| Camada | Onde fica | O que tem |
|---|---|---|
| Curso | este arquivo (`GRADE.md`) | formato, princípios, níveis, todos os módulos e aulas com objetivo e fontes |
| Módulo | `modulo-N/README.md` | ficha técnica do módulo (nível, objetivo, pré-requisito, duração, fontes, fio condutor, status) + tabela das aulas + termos introduzidos + decisões |
| Aula | topo de cada `roteiro.md`, seção "Ficha técnica" | módulo, duração-alvo, objetivo, pré-requisito, fontes, teste da aula, status do roteiro, produção (vídeo) |

Regras:
- A ficha do módulo nasce junto com o primeiro roteiro do módulo. Antes disso, a seção do
  módulo neste arquivo é a especificação dele.
- Toda mudança numa aula atualiza a ficha da aula, a tabela do módulo e, se mudar
  objetivo ou status, a linha da aula neste arquivo, no mesmo commit.
- A produção de cada aula (versão do vídeo, duração medida, voz, loudness, capítulos)
  fica registrada na linha "Produção (vídeo)" da ficha; os arquivos de mídia ficam fora
  do git.

## Estrutura: 3 níveis, 16 módulos

```
Nível 1 · FUNDAMENTOS         → quem começa do zero (equivale a "zero → júnior")
Nível 2 · SISTEMAS QUE AGUENTAM → quem já programa (equivale a "júnior → sênior")
Nível 3 · ARQUITETO             → quem projeta (equivale a "sênior → arquiteto")
```

---

## Módulo 00 — Antes de começar: como estudar este curso (≈ 15 min)

| Aula | Objetivo (ao final, o aluno consegue…) | Fontes |
|---|---|---|
| 00.1 Como este curso funciona | Usar o teste da aula, a prova de nível e o mapa do curso. | — |
| 00.2 Como estudar sem travar | Seguir em frente quando trava, voltar depois, aprender fazendo, usar documentação oficial e IA como tutor. | S3 insights A (método de estudo) |
| 00.3 Os papéis: dev, arquiteto de software, arquiteto de soluções | Saber o que cada papel decide: design de baixo nível vs alto nível, requisitos funcionais vs não funcionais. | S3 L05 (G23) |

---

# NÍVEL 1 · FUNDAMENTOS

### Módulo 0 — Como pensar em sistemas
| Aula | Objetivo | Fontes |
|---|---|---|
| 0.1 O que é system design (e o que não é) ✅ *roteiro v0 pronto* | Diferenciar arquitetura de sistemas de design de interface e de "escolher framework". | S1 cap. 1 · S2 |
| 0.2 Toda aplicação é um sistema de dados ✅ *roteiro v0 pronto* | Descrever um app como dados entrando, sendo guardados, consultados e transformados. | S1 cap. 1 · S2 K1 |
| 0.3 Arquitetura é comportamento ✅ *roteiro v0 pronto* | Listar as 4 situações que um arquiteto examina: crescer, falhar, sofrer pressão, evoluir. | S1 cap. 1 · S2 K2 |
| 0.4 Não existe solução perfeita, existe trade-off ✅ *roteiro v0 pronto* | Explicar uma escolha técnica dizendo o que se ganha e o que se perde. | S2 K6 · S3 L05 |
| 0.5 Não construa o que você não precisa (KISS, YAGNI) ✅ *roteiro v0 pronto* | Reconhecer over-engineering e projetar para a carga real, não para uma imaginada. | S3 L04 · S1 cap. 1 (p. 16) |

### Módulo 1 — Como o computador e a rede funcionam
| Aula | Objetivo | Fontes |
|---|---|---|
| 1.1 Computador, memória e processador | Explicar por que memória é rápida e disco é lento, e o que isso muda num sistema. | S3 L03 |
| 1.2 Sistema operacional, processos e threads | Saber o que é um processo, uma thread, e por que o número de conexões tem limite. | S3 L03 (G5) |
| 1.3 Concorrência vs paralelismo | Diferenciar as duas coisas e reconhecer onde elas aparecem num servidor. | S3 L04 (G5) |
| 1.4 Cliente e servidor | Desenhar o caminho de um clique até o banco de dados e de volta. | S3 L03 |
| 1.5 Internet: IP, DNS, TCP e UDP | Explicar o que acontece entre digitar um endereço e a página chegar. | S3 L03 |
| 1.6 HTTP em 10 minutos | Ler uma requisição e uma resposta: métodos, status, cabeçalhos, cache HTTP. | S3 L03 |
| 1.7 Latência é física | Entender por que distância e número de idas e voltas custam tempo. | S1 cap. 1 |

### Módulo 2 — APIs: o contrato do sistema
| Aula | Objetivo | Fontes |
|---|---|---|
| 2.1 O que é uma API e por que ela é um contrato | Ver a API como a fronteira que o resto do sistema promete respeitar. | S3 L03 (G1) |
| 2.2 REST na prática | Modelar recursos, verbos e status corretos para um caso real. | S3 L03 |
| 2.3 Paginação, filtro e ordenação | Decidir como devolver listas grandes sem derrubar o servidor. | S3 L03 |
| 2.4 Versionamento de API | Mudar uma API sem quebrar quem já usa. | S3 L03 · S1 cap. 4 |
| 2.5 REST, gRPC, GraphQL: quando cada um | Escolher o estilo pelo problema, não pela moda. | S3 L03 |

### Módulo 3 — Dados: o básico que ninguém pode pular
| Aula | Objetivo | Fontes |
|---|---|---|
| 3.1 Onde mora o estado | Distinguir o que é guardado (banco), o que é calculado (servidor) e o que é temporário (memória, cache). | S1 cap. 1 |
| 3.2 Banco relacional e SQL | Saber quando tabelas e relações são a escolha certa. | S3 L03 · S1 cap. 2 |
| 3.3 Transações e ACID na vida real | Explicar o problema que cada letra resolve. | S3 L03 · S1 cap. 7 |
| 3.4 Índices: como o banco acha as coisas rápido | Explicar o custo e o benefício de um índice. | S1 cap. 3 |
| 3.5 O problema N+1 | Reconhecer e corrigir o erro de desempenho mais comum entre app e banco. | S3 L04 |

### Módulo 4 — Segurança básica (todo sistema precisa)
| Aula | Objetivo | Fontes |
|---|---|---|
| 4.1 Autenticação vs autorização | Separar "quem é você" de "o que você pode fazer". | S3 L03 (G2) |
| 4.2 HTTPS e TLS | Explicar o que a criptografia em trânsito protege e o que ela não protege. | S3 L03 |
| 4.3 Senhas, sessões e tokens | Guardar senha do jeito certo e escolher entre sessão e token. | S3 L03 |
| 4.4 CORS e fronteiras de confiança | Saber quem pode chamar sua API, e de onde. | S3 L03 |

> **Prova do Nível 1:** desenhar a arquitetura atual de um app conhecido (cliente, API,
> banco), com o caminho de uma requisição e onde mora cada dado.

---

# NÍVEL 2 · SISTEMAS QUE AGUENTAM

### Módulo 5 — Requisitos e estimativas: decidir com números
| Aula | Objetivo | Fontes |
|---|---|---|
| 5.1 Comece pelas perguntas, não pela tecnologia | Fazer as perguntas certas antes de desenhar qualquer coisa. | S2 K4 · S3 L05 (G22) |
| 5.2 Requisitos funcionais e não funcionais | Separar o que o sistema faz de como ele precisa se comportar. | S1 cap. 1 · S3 L05 |
| 5.3 "Escalar o quê?": o perfil de carga | Nomear o parâmetro de carga que importa (usuários, requisições por segundo, volume, conexões). | S1 cap. 1 · S2 K3 |
| 5.4 Capacity planning | Calcular RPS, concorrência, utilização, saturação e quantas instâncias o pico pede. | S3 L05 |
| 5.5 Estimativas de guardanapo | Estimar requisições por segundo, armazenamento e banda com contas simples e os "números que todo programador deveria saber". | S3 L05 · S1 cap. 1 |
| 5.6 Leitura vs escrita (o caso Twitter) | Decidir se o trabalho é feito na leitura ou na escrita, a partir da proporção e da distribuição. | S1 cap. 1 |
| 5.7 Custo é requisito | Comparar custo de nuvem vs servidor próprio e de elasticidade vs capacidade fixa. | S3 L03, L05 (G3, G16) |

### Módulo 6 — Desempenho
| Aula | Objetivo | Fontes |
|---|---|---|
| 6.1 Throughput e latência | Diferenciar quanto o sistema aguenta de quanto ele demora. | S1 cap. 1 |
| 6.2 Por que a média mente: percentis (p50, p95, p99) | Ler percentis, medir do lado do cliente e nunca tirar média de percentis. | S1 cap. 1 |
| 6.3 Gargalos e saturação | Achar o recurso que satura primeiro. | S1 cap. 1 · S3 L05 |
| 6.4 Escalar vertical vs horizontal | Escolher entre máquina maior e mais máquinas, e saber por que o banco é o último a escalar. | S1 cap. 1 · S3 L05 |
| 6.5 Balanceador de carga e serviços sem estado | Distribuir carga e entender por que guardar estado no servidor atrapalha. | S3 L05 |
| 6.6 Cache: o que guardar e como invalidar | Usar cache-aside, write-through e TTL sabendo o risco de dado velho. | S3 L04, L05 (G6) |
| 6.7 CDN | Saber o que vai para a borda e por quê. | S3 L04 (G6) |
| 6.8 Trabalho assíncrono: aceitar agora, processar depois | Tirar trabalho lento da requisição com fila e worker (caso do checkout). | S3 L04 (G7) |
| 6.9 Anti-padrões de desempenho | Reconhecer Busy Database, No Caching, Chatty I/O, Noisy Neighbor, Retry Storm, Improper Instantiation. | S3 L05 + board (G17) |

### Módulo 7 — Confiabilidade e operação
| Aula | Objetivo | Fontes |
|---|---|---|
| 7.1 Falha vs defeito: falhas vão acontecer | Diferenciar falha de hardware, de software e humana, e como cada uma é tratada. | S1 cap. 1 |
| 7.2 Redundância e failover | Manter o sistema de pé quando uma máquina cai. | S3 L05 · S1 cap. 1 |
| 7.3 Disponibilidade, "noves" e SLAs | Converter 99,9% em minutos de indisponibilidade e escrever um SLO. | S3 L05 · S1 cap. 1 |
| 7.4 Degradação graciosa, retry com backoff e circuit breaker | Fazer o sistema perder uma parte sem perder tudo, sem que as novas tentativas piorem a queda. | S3 L05 + board (G15, G18) |
| 7.5 Observabilidade: logs, métricas e tracing | Provar que o sistema está bem e achar onde ele não está. | S3 L05 · S1 cap. 1 (G19) |
| 7.6 Deploy sem parar o sistema | Entregar com containers, CI/CD, rollout gradual e rollback rápido. | S3 L03, L04, L05 (G4, G18) |
| 7.7 Chaos engineering | Quebrar de propósito para confiar na recuperação. | S1 cap. 1 · S3 L05 |

### Módulo 8 — Modelos de dados e armazenamento
| Aula | Objetivo | Fontes |
|---|---|---|
| 8.1 Relacional vs documento | Saber quando um documento inteiro faz mais sentido que várias tabelas. | S1 cap. 2 · S3 L04 |
| 8.2 Chave-valor, colunas, grafos e busca | Reconhecer o problema que cada tipo de banco resolve. | S1 cap. 2–3 · S3 L04 (G10) |
| 8.3 Como os dados vão para o disco | Entender por que alguns bancos escrevem rápido e outros leem rápido. | S1 cap. 3 |
| 8.4 OLTP vs análise | Separar o banco que opera do banco que responde relatórios. | S1 cap. 3 |
| 8.5 Como escolher um banco | Responder "qual banco?" pela consistência e pelo acesso de que você precisa, não por "relacional ou não". | S3 L05 |

### Módulo 9 — Evolução: mudar sem quebrar
| Aula | Objetivo | Fontes |
|---|---|---|
| 9.1 Manutenibilidade: operar, simplificar, evoluir | Explicar por que simplicidade e capacidade de evoluir também são requisitos. | S1 cap. 1 |
| 9.2 Formatos de dados e compatibilidade | Mudar um schema sem derrubar quem ainda usa a versão antiga. | S1 cap. 4 |
| 9.3 Dívida técnica e sistemas legados | Tratar dívida como decisão registrada, não como acidente. | S3 L04 (G9) |
| 9.4 Monólito, monólito modular, microsserviços | Saber por que começar pelo monólito modular, e quando (e como) extrair um serviço. | S3 L05 (G14) |

> **Prova do Nível 2:** perfil de carga + estimativa + desenho com cache, fila e
> balanceador para um sistema de médio porte, justificando cada peça com números.

---

# NÍVEL 3 · ARQUITETO

### Módulo 10 — Decompor sistemas: domínio e fronteiras
| Aula | Objetivo | Fontes |
|---|---|---|
| 10.1 Domínio e subdomínios (core, suporte, genérico) | Achar o que é o coração do negócio. | S3 L05 (G11) |
| 10.2 Bounded contexts e linguagem ubíqua | Usar a mesma palavra com sentidos diferentes como sinal de fronteira. | S3 L05 (G11) |
| 10.3 Event Storming na prática | Descobrir eventos, comandos e contextos num workshop. | S3 L05 (G12) |
| 10.4 Context map e camada anticorrupção | Ligar contextos sem contaminar um com o modelo do outro. | S3 L05 (G11) |
| 10.5 Arquitetura limpa e hexagonal (visão de arquiteto) | Saber por que o núcleo não depende do banco nem do framework. | S3 L05 (G13), apêndice opcional |

### Módulo 11 — Dados distribuídos I: replicação e particionamento
| Aula | Objetivo | Fontes |
|---|---|---|
| 11.1 Por que distribuir | Saber o momento em que uma máquina não basta. | S1 cap. 5 |
| 11.2 Réplicas de leitura e atraso de replicação | Explicar réplicas e o dado "velho" que elas causam. | S1 cap. 5 · S3 L05 |
| 11.3 Replicação síncrona vs assíncrona | Escolher entre segurança e velocidade. | S1 cap. 5 |
| 11.4 Multi-líder e sem líder (quórum) | Reconhecer quando cada modelo aparece. | S1 cap. 5 |
| 11.5 Particionamento (sharding) | Dividir dados entre máquinas e escolher a chave de partição. | S1 cap. 6 |
| 11.6 Hot spots e rebalanceamento | Prever o que acontece quando uma partição recebe tudo. | S1 cap. 6 |

### Módulo 12 — Dados distribuídos II: consistência, transações e consenso
| Aula | Objetivo | Fontes |
|---|---|---|
| 12.1 Concorrência e race conditions | Reconhecer uma condição de corrida num fluxo real (dois compradores, um item). | S1 cap. 7 |
| 12.2 Níveis de isolamento | Escolher o isolamento certo para cada caso. | S1 cap. 7 |
| 12.3 Idempotência | Fazer o botão "pagar" apertado três vezes cobrar uma vez só. | S3 L05 |
| 12.4 O que dá errado em sistemas distribuídos | Listar rede, relógios e processos que param. | S1 cap. 8 |
| 12.5 Consistência forte, fraca e eventual | Escolher a consistência **por tipo de dado** (vitrine pode atrasar, saldo não). | S1 cap. 9 · S3 L05 |
| 12.6 CAP e PACELC (do jeito certo) | Usar a versão precisa dos teoremas para justificar uma escolha. | S1 cap. 9 · S3 L05 |
| 12.7 ACID vs BASE | Saber o que cada modelo promete. | S3 L05 |
| 12.8 Transações distribuídas e saga | Coordenar uma operação que atravessa serviços. | S1 cap. 7, 9 · S3 L05 (G15) |
| 12.9 Consenso (Raft) em linguagem simples | Entender como máquinas concordam sobre um valor. | S1 cap. 9 |

### Módulo 13 — Dados derivados: lote, fluxo e eventos
| Aula | Objetivo | Fontes |
|---|---|---|
| 13.1 Dado original vs dado derivado | Separar a fonte da verdade das cópias que servem outros usos. | S2 K9 · S1 cap. 10–12 |
| 13.2 Fila para aliviar carga vs log de eventos | Saber que a mesma ferramenta tem dois propósitos de design diferentes. | S3 L04 (insight I1-83) |
| 13.3 Processamento em lote | Saber quando processar depois, em volume. | S1 cap. 10 |
| 13.4 Processamento de fluxo | Saber quando processar na hora em que acontece. | S1 cap. 11 |
| 13.5 Arquitetura orientada a eventos | Desacoplar serviços com eventos, sabendo o custo. | S3 L05 · S1 cap. 11 |
| 13.6 Event sourcing e CQRS (o verdadeiro) | Guardar o histórico como eventos e separar modelos de escrita e leitura. | S3 L05 · S1 cap. 11–12 |

### Módulo 14 — Nuvem, custo e segurança de arquitetura
| Aula | Objetivo | Fontes |
|---|---|---|
| 14.1 O mapa dos serviços de nuvem | Traduzir caixinhas do desenho em serviços reais (computação, banco, fila, armazenamento). | S3 L03, L05 (G3) |
| 14.2 Elasticidade e auto-scaling | Pagar pelo pico só enquanto ele dura. | S3 L05 (G16) |
| 14.3 Serverless | Saber quando funções sob demanda são a peça certa. | S3 L05 (G21) |
| 14.4 Segurança de infraestrutura | Usar rede privada, WAF, proteção contra DDoS e criptografia em repouso. | S3 L05 (G20) |
| 14.5 Microsserviços na prática: gateway, descoberta, comunicação | Montar as peças que todo desenho de microsserviços tem. | S3 L05 (G15) |

### Módulo 15 — Projetando sistemas de ponta a ponta
| Aula | Objetivo | Fontes |
|---|---|---|
| 15.1 O roteiro da entrevista de system design | Seguir as etapas: perguntas → estimativa → API → desenho → aprofundar → trade-offs. | S3 L05 (G22) · S2 |
| 15.2 Projeto: encurtador de URL | Aplicar o roteiro num caso simples. | S3 L05 |
| 15.3 Projeto: feed de rede social | Lidar com leitura pesada e o problema do "fan-out". | S1 cap. 1 |
| 15.4 Projeto: chat | Lidar com tempo real e entrega garantida. | S3 L05 · S2 |
| 15.5 Projeto: checkout de e-commerce na Black Friday | Combinar capacity planning, fila e idempotência. | S3 L04, L05 |
| 15.6 Projeto: venda de ingressos | Lidar com concorrência extrema. | S2 |
| 15.7 Projeto: plataforma de vídeo (YouTube) | Estimar armazenamento e banda, e separar upload de reprodução. | S3 L05 · S2 |
| 15.8 Projeto: rate limiter | Proteger um serviço de abuso e de picos. | S3 L05 |

### Módulo 16 — Projeto final
| Aula | Objetivo | Fontes |
|---|---|---|
| 16.1 Registro de decisão (ADR) | Escrever uma decisão com contexto, opções, o que se abre mão e a dívida assumida. | S3 (insights) · S1 |
| 16.2 Projeto final | Redesenhar um sistema real com perfil de carga, desenho, trade-offs e ADRs. | todas |

> **Prova do Nível 3:** uma entrevista de system design simulada, avaliada com a rubrica
> do módulo 15.

---

## Fora do escopo (apêndices opcionais, não são aulas do núcleo)

Código limpo, SOLID, design patterns, pirâmide de testes. São importantes para a carreira,
mas não são system design. Entram como "leitura recomendada" (S3 G8, G9).

## O que mudou da v0 para a v1

| Mudança | Motivo |
|---|---|
| 11 → 16 módulos (+ módulo 00), em 3 níveis | O S3 mostrou o caminho real de carreira (zero → júnior → sênior → arquiteto); os níveis deixam o aluno experiente pular blocos inteiros. |
| Módulos novos: APIs (2), Segurança básica (4), Confiabilidade e operação (7), Decompor sistemas (10), Nuvem, custo e segurança de arquitetura (14) | Lacunas G1–G23 que o S3 cobre e a v0 não tinha. |
| Capacity planning (5.4), custo (5.7), anti-padrões (6.9), cache como padrão (6.6), trabalho assíncrono (6.8) | O S3 trata isso como o centro do trabalho do arquiteto de soluções. |
| Monólito modular → microsserviços (9.4) | É a pergunta mais comum na vida real e na entrevista. |
| Bloco "Da prática" em toda aula | Pedido do dono: os conselhos do curso gravado são valor puro. |
| Idempotência (12.3), saga (12.8), CQRS verdadeiro (13.6), CAP do jeito certo (12.6) | Tópicos do S3, com a versão precisa onde o curso simplifica. |
| Banco de problemas maior no módulo 15 | O S3 traz o catálogo de problemas clássicos de entrevista. |
| A aula 0.1 continua igual | Já estava escrita e serve de piloto. |

**Números:** 17 módulos (00 a 16), cerca de 100 aulas de 5 a 10 minutos, ou seja, 10 a
15 horas de vídeo no total.
