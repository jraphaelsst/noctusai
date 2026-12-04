# Grade do curso — System Design do zero ao profissional (rascunho v0)

> Rascunho de 2026-12-04. O primeiro aluno é o dono da NoctusAI, que está começando.
> Muda conforme a gente extrai o livro (S1) e o curso (S3).

## Princípios da grade

- **Aulas curtas:** de 5 a 10 minutos, com um conceito por aula. Se precisar de mais, vira duas aulas.
- **Simples sem ser raso:** a linguagem é de quem começa do zero, mas o termo técnico certo aparece sempre e é explicado na hora.
- **Tom profissional:** nada de "hack", nada de promessa. É o raciocínio de um arquiteto, mostrado passo a passo.
- **Dois públicos, uma trilha:** quem já programa pode pular uma aula fazendo o **teste de entrada** dela (3 perguntas). Se acertar as três, segue em frente.
- **Toda aula tem o mesmo formato:**
  1. Uma pergunta de abertura.
  2. O conceito.
  3. Um exemplo real.
  4. "O que você abre mão" (o trade-off).
  5. Um exercício curto.
  6. Uma frase-resumo.
- **Exercício aplicado:** sempre que der, o exercício usa um sistema real (o aluno escolhe um produto que conhece, ou usa o exemplo do curso).

## Módulos

### Módulo 0 — Como pensar em sistemas
| Aula | Objetivo (ao final, o aluno consegue…) |
|---|---|
| 0.1 O que é system design (e o que não é) | Diferenciar arquitetura de sistemas de design de interface e de "escolher framework". |
| 0.2 Toda aplicação é um sistema de dados | Descrever um app como dados entrando, sendo guardados, consultados e transformados. |
| 0.3 Arquitetura é comportamento | Listar as 4 situações que um arquiteto examina: crescer, falhar, sofrer pressão, evoluir. |
| 0.4 Não existe solução perfeita, existe trade-off | Explicar uma escolha técnica dizendo o que se ganha e o que se perde. |

### Módulo 1 — A base técnica (para quem começa do zero)
| Aula | Objetivo |
|---|---|
| 1.1 Cliente e servidor | Desenhar o caminho de um clique até o banco de dados e de volta. |
| 1.2 HTTP e APIs em 10 minutos | Ler uma requisição e uma resposta; saber o que é um endpoint. |
| 1.3 Onde mora o estado | Distinguir o que é guardado (banco) do que é calculado (servidor) e do que é temporário (memória, cache). |
| 1.4 Banco de dados: o que ele promete | Explicar o que é uma transação e por que ela existe. |
| 1.5 Rede: latência é física | Entender por que distância e número de idas e voltas custam tempo. |

### Módulo 2 — Pensar como arquiteto: requisitos e estimativas
| Aula | Objetivo |
|---|---|
| 2.1 Comece pelas perguntas, não pela tecnologia | Fazer as perguntas certas antes de desenhar qualquer coisa. |
| 2.2 Requisitos funcionais e não funcionais | Separar o que o sistema faz de como ele precisa se comportar. |
| 2.3 "Escalar o quê?": o perfil de carga | Nomear o parâmetro de carga que importa (usuários, requisições por segundo, volume, conexões). |
| 2.4 Estimativas de guardanapo | Estimar requisições por segundo, armazenamento e banda com contas simples. |
| 2.5 Leitura vs escrita | Calcular a proporção leitura/escrita e saber por que ela muda o desenho. |

### Módulo 3 — Medir: desempenho e confiabilidade
| Aula | Objetivo |
|---|---|
| 3.1 Throughput e latência | Diferenciar quanto o sistema aguenta de quanto ele demora. |
| 3.2 Por que a média mente: percentis (p50, p95, p99) | Ler percentis e explicar por que o p99 importa. |
| 3.3 Gargalos | Achar o recurso que satura primeiro. |
| 3.4 Confiabilidade: falhas vão acontecer | Diferenciar falha de hardware, de software e humana, e como cada uma é tratada. |
| 3.5 Manutenibilidade | Explicar por que simplicidade e capacidade de evoluir também são requisitos. |

### Módulo 4 — Dados: modelos e armazenamento
| Aula | Objetivo |
|---|---|
| 4.1 Modelo relacional | Saber quando tabelas e relações são a escolha certa. |
| 4.2 Modelo de documento | Saber quando um documento inteiro faz mais sentido que várias tabelas. |
| 4.3 Grafos e colunas | Reconhecer os problemas que cada um resolve. |
| 4.4 Índices: como o banco acha as coisas rápido | Explicar o custo e o benefício de um índice. |
| 4.5 Como os dados vão para o disco | Entender por que alguns bancos escrevem rápido e outros leem rápido. |
| 4.6 OLTP vs análise | Separar o banco que opera do banco que responde relatórios. |

### Módulo 5 — Evolução: mudar sem quebrar
| Aula | Objetivo |
|---|---|
| 5.1 Formatos de dados (JSON, binários) | Escolher um formato sabendo o custo. |
| 5.2 Compatibilidade para frente e para trás | Mudar um schema sem derrubar quem ainda usa a versão antiga. |
| 5.3 Fluxos de dados entre serviços | Comparar banco compartilhado, API e mensagens. |

### Módulo 6 — Dados distribuídos I: replicação e particionamento
| Aula | Objetivo |
|---|---|
| 6.1 Por que distribuir | Saber o momento em que uma máquina não basta. |
| 6.2 Replicação líder-seguidor | Explicar réplicas de leitura e o atraso de replicação. |
| 6.3 Replicação síncrona vs assíncrona | Escolher entre segurança e velocidade. |
| 6.4 Multi-líder e sem líder (quórum) | Reconhecer quando cada modelo aparece. |
| 6.5 Particionamento (sharding) | Dividir dados entre máquinas e escolher a chave de partição. |
| 6.6 Hot spots e rebalanceamento | Prever o que acontece quando uma partição recebe tudo. |

### Módulo 7 — Dados distribuídos II: transações, consistência e consenso
| Aula | Objetivo |
|---|---|
| 7.1 ACID na vida real | Explicar o problema que cada letra resolve. |
| 7.2 Concorrência e race conditions | Reconhecer uma condição de corrida num fluxo real (ex.: dois compradores, um item). |
| 7.3 Níveis de isolamento | Escolher o isolamento certo para cada caso. |
| 7.4 O que dá errado em sistemas distribuídos | Listar rede, relógios e processos que param. |
| 7.5 Consistência: forte vs eventual | Decidir quando "um pouco desatualizado" é aceitável. |
| 7.6 CAP e PACELC | Usar os teoremas para justificar uma escolha de banco. |
| 7.7 Consenso (Raft) em linguagem simples | Entender como máquinas concordam sobre um valor. |

### Módulo 8 — Dados derivados: lote, fluxo e eventos
| Aula | Objetivo |
|---|---|
| 8.1 Dado original vs dado derivado | Separar a fonte da verdade das cópias que servem outros usos. |
| 8.2 Processamento em lote | Saber quando processar depois, em volume. |
| 8.3 Processamento de fluxo | Saber quando processar na hora em que acontece. |
| 8.4 Filas, logs e pub/sub (Kafka) | Explicar por que um log de eventos desacopla sistemas. |
| 8.5 Arquitetura orientada a eventos e CQRS | Usar eventos e CQRS sabendo o porquê e o custo. |

### Módulo 9 — Projetando sistemas de ponta a ponta
| Aula | Objetivo |
|---|---|
| 9.1 O roteiro de uma entrevista de system design | Seguir as etapas: perguntas → estimativa → desenho → aprofundar → trade-offs. |
| 9.2 Projeto: encurtador de URL | Aplicar o roteiro num caso simples. |
| 9.3 Projeto: feed de rede social | Lidar com leitura pesada e o problema do "fan-out". |
| 9.4 Projeto: chat (WhatsApp) | Lidar com tempo real e entrega garantida. |
| 9.5 Projeto: venda de ingressos (Ticketmaster) | Lidar com concorrência extrema. |

### Módulo 10 — Projeto final
| Aula | Objetivo |
|---|---|
| 10.1 Registro de decisão (ADR) | Escrever uma decisão com contexto, opções e o que se abre mão. |
| 10.2 Projeto final | Redesenhar um sistema real com perfil de carga, desenho, trade-offs e ADRs. |

## Fontes por módulo

| Módulo | DDIA (S1) | Vídeo (S2) | Mapa do Arquiteto (S3) |
|---|---|---|---|
| 0, 2, 3 | cap. 1 | K1–K6 | a definir |
| 1 | pré-requisito (o livro supõe) | — | provável Fase 1 |
| 4 | cap. 2–3 | — | a definir |
| 5 | cap. 4 | — | a definir |
| 6 | cap. 5–6 | — | a definir |
| 7 | cap. 7–9 | K6 | a definir |
| 8 | cap. 10–12 | K9 | a definir |
| 9, 10 | transversal | K4, K7 | provável Fase 3 |
