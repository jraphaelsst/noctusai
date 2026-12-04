# Grade do curso — System Design do zero ao profissional (v2)

> **v2, 2026-12-04: reavaliada depois do canal do Renato Augusto** (ver
> [`MAPA-DE-NECESSIDADES.md`](MAPA-DE-NECESSIDADES.md) §2–§3). As mudanças G1–G4 e G6–G15 foram
> **aplicadas por recomendação, a pedido do dono ("siga o caminho recomendado; avalio depois")**:
> cada uma está marcada como *aplicada por recomendação (dono avalia)* no histórico do fim
> deste arquivo e pode ser revertida. 105 aulas.
>
> v1, 2026-12-04. Reestruturada depois de extrair as três fontes: DDIA (S1, cap. 1 até
> agora), o vídeo do Renato (S2) e o curso "O Mapa do Arquiteto" (S3: 7 aulas + o board).
> O primeiro aluno é o dono da NoctusAI, que está começando.
> O que mudou desde a v0 está no fim deste arquivo.

## Metodologia da escola (vale para este e para todo curso)

Este é o **primeiro curso da escola digital** e o piloto da metodologia. O que vale para
qualquer curso (formato interativo, formato da aula, teste opcional, documentação técnica
em três camadas, produção e edição) está em [`../../METODOLOGIA.md`](../../METODOLOGIA.md);
o passo a passo para montar um curso está em [`../../PROCEDIMENTO.md`](../../PROCEDIMENTO.md).
Este arquivo guarda só o que é deste curso.

## Ensinado com IA, acompanhável com qualquer IA (decisão do dono, 2026-12-04)

- O curso ensina arquitetura de software e desenvolvimento web **construindo com IA**. As
  aulas mostram o trabalho no **Claude Code**, mas o método é agnóstico de motor: o aluno
  escolhe a IA e acompanha com qualquer uma (`../../METODOLOGIA.md` §0).
- As **aulas práticas** constroem versões "clone" de aplicações grandes e conhecidas
  (Instagram, YouTube, Twitter/X, WhatsApp, Mercado Livre, iFood, Uber e outras), no estilo
  dos vídeos de clone do YouTube, com roteiro, código e visual nossos. Cada tipo de app e
  de arquitetura tem 1 ou mais exemplos.
- A produção de toda aula segue a [`LINHA-DE-DESIGN.md`](LINHA-DE-DESIGN.md) do curso e o padrão de
  [`../../PRODUCAO.md`](../../PRODUCAO.md).
- Todo conteúdo teórico aponta para uma aplicação de referência, real ou simulada e
  verossímil: o mapa completo, aula por aula, está em
  [`APLICACOES-DE-REFERENCIA.md`](APLICACOES-DE-REFERENCIA.md). Por enquanto é só o mapa;
  estudar cada app por dentro e construir os clones vem quando a aula prática for escrita.

## Princípios específicos deste curso

- **Tom de arquiteto:** nada de "hack", nada de promessa. É o raciocínio de um arquiteto, mostrado passo a passo.
- **Decidir com números, não com nomes de tecnologia:** nenhuma ferramenta aparece antes do problema que ela resolve.
- **Exercício aplicado:** sempre que der, o exercício usa um sistema real (um app que o aluno conhece, ou o exemplo do curso).
- **Prova de nível:** cada um dos 3 níveis tem uma prova de nível para quem já trabalha na área pular o nível.

## A camada "Da prática"

As aulas gravadas do S3 trazem, além dos tópicos, muitos conselhos, opiniões e histórias
de quem trabalha com arquitetura. Isso é ouro e entra no curso, reescrito por nós:

- **Banco de insights:** `../../../system-design/01-knowledge/s3-insights-part1.md` (I1-01…I1-111) e
  `../../../system-design/01-knowledge/s3-insights-part2.md` (I2-01…I2-81). Cada insight já diz em que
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

## Projeto-espinha (G14, aplicada por recomendação; dono avalia)

Além dos clones (que continuam como casos), cada aluno tem **um projeto próprio que cresce
com ele**: a 00.1 apresenta, cada módulo fecha com uma capacidade nova nesse projeto, e a
16.2 é o redesenho dele. Quem não tem um projeto usa o padrão: **a loja do aluno**, um app
de pedidos de uma loja pequena (catálogo, carrinho, checkout, pagamento, avisos); é ela que a
00.1 mostra na tela, como "loja (exemplo)". A escada canônica (módulo, aula, o que o projeto
ganha e o número que fecha cada passo) está em
[`APLICACOES-DE-REFERENCIA.md`](APLICACOES-DE-REFERENCIA.md), seção "Fio: o projeto-espinha";
o jeito de usar está em [`PLANO-DE-ARQUITETURA.md`](PLANO-DE-ARQUITETURA.md) §1.3.

## Estrutura: 3 níveis, 16 módulos

```
Nível 1 · FUNDAMENTOS         → quem começa do zero (equivale a "zero → júnior")
Nível 2 · SISTEMAS QUE AGUENTAM → quem já programa (equivale a "júnior → sênior")
Nível 3 · ARQUITETO             → quem projeta (equivale a "sênior → arquiteto")
```

**00 = orientação; 0 = fundamentos** (as pastas `modulo-00` e `modulo-0` são distintas de
propósito: o Módulo 00 vem antes do Nível 1 e é para todos; o Módulo 0 abre o Nível 1).

---

## Módulo 00 — Antes de começar: como estudar este curso (≈ 15 min)

| Aula | Objetivo (ao final, o aluno consegue…) | Fontes |
|---|---|---|
| 00.1 Como este curso funciona | Usar o teste da aula, a prova de nível e o mapa do curso, e escolher o **projeto-espinha** que vai ganhar uma capacidade nova a cada módulo. | ESTUDO (Renato) · S3 insights A |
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
| 1.1 Computador, memória e processador ✅ *roteiro v0 pronto* | Explicar por que memória é rápida e disco é lento, e o que isso muda num sistema. | S3 L03 |
| 1.2 Sistema operacional, processos e threads ✅ *roteiro v0 pronto* | Saber o que é um processo, uma thread, e por que o número de conexões tem limite. | S3 L03 (G5) |
| 1.3 Concorrência vs paralelismo ✅ *roteiro v0 pronto* | Diferenciar as duas coisas e reconhecer onde elas aparecem num servidor. | S3 L04 (G5) |
| 1.4 Cliente e servidor ✅ *roteiro v0 pronto* | Desenhar o caminho de um clique até o banco de dados e de volta. | S3 L03 |
| 1.5 Internet: IP, DNS, TCP e UDP ✅ *roteiro v0 pronto* | Explicar o que acontece entre digitar um endereço e a página chegar. | S3 L03 |
| 1.6 HTTP: ler uma requisição e uma resposta ✅ *roteiro v0 pronto* | Ler uma requisição e uma resposta: método, caminho, cabeçalhos, corpo, código de status e cache HTTP (validade e revalidação). | S3 L03 · RFC 9110, 9111 |
| 1.7 Latência é física ✅ *roteiro v0 pronto* | Entender por que distância e número de idas e voltas custam tempo, e usar as duas saídas: aproximar o dado de quem usa e cortar viagens. | S1 cap. 1 |

### Módulo 2 — APIs: o contrato do sistema
| Aula | Objetivo | Fontes |
|---|---|---|
| 2.1 O que é uma API e por que ela é um contrato ✅ *roteiro v0 pronto* | Ver a API como a fronteira que o resto do sistema promete respeitar. | S3 L03 (G1) |
| 2.2 REST na prática ✅ *roteiro v0 pronto* | Modelar recursos, verbos e status corretos para um caso real. | S3 L03 |
| 2.3 Paginação, filtro e ordenação ✅ *roteiro v0 pronto* | Decidir como devolver listas grandes sem derrubar o servidor: limite em toda lista e paginação por deslocamento (offset) × por cursor, escolhida pelo tipo de tela. | S3 L03 |
| 2.4 Versionamento de API ✅ *roteiro v0 pronto* | Mudar uma API sem quebrar quem já usa: **aditiva primeiro** (acrescentar em vez de mudar); versão nova ao lado da antiga só quando a quebra é inevitável. | S3 L03 · S1 cap. 4 |
| 2.5 REST, gRPC, GraphQL: quando cada um ✅ *roteiro v0 pronto* | Escolher o estilo pelo problema, não pela moda. | S3 L03 |

### Módulo 3 — Dados: o básico que ninguém pode pular
| Aula | Objetivo | Fontes |
|---|---|---|
| 3.1 Onde mora o estado ✅ *roteiro v0 pronto* | Distinguir o que é guardado (banco), o que é calculado (servidor) e o que é temporário (memória, cache). | S1 cap. 1 |
| 3.2 Banco relacional e SQL ✅ *roteiro v0 pronto* | Saber quando tabelas e relações são a escolha certa. | S3 L03 · S1 cap. 2 |
| 3.3 Transações e ACID na vida real ✅ *roteiro v0 pronto* | Explicar o problema que cada letra resolve, e onde a transação acaba (o que fica fora dela). | S3 L03 · S1 cap. 7 |
| 3.4 Índices: como o banco acha as coisas rápido ✅ *roteiro v0 pronto* | Explicar o custo e o benefício de um índice. | S1 cap. 3 |
| 3.5 O problema N+1 ✅ *roteiro v0 pronto* | Reconhecer e corrigir o erro de desempenho mais comum entre app e banco. | S3 L04 |

### Módulo 4 — Segurança básica (todo sistema precisa)
| Aula | Objetivo | Fontes |
|---|---|---|
| 4.1 Autenticação vs autorização ✅ *roteiro v0 pronto* | Separar "quem é você" de "o que você pode fazer", sabendo que a autorização é decidida **no servidor**, a cada pedido (conferir que o recurso é daquele usuário). | S3 L03 (G2) |
| 4.2 HTTPS e TLS ✅ *roteiro v0 pronto* | Explicar o que a criptografia em trânsito protege e o que ela não protege. | S3 L03 |
| 4.3 Senhas, sessões e tokens ✅ *roteiro v0 pronto* | Guardar senha do jeito certo e escolher entre sessão e token. | S3 L03 |
| 4.4 CORS e fronteiras de confiança ✅ *roteiro v0 pronto* | Saber quem pode chamar sua API, e de onde, sabendo que **CORS não protege a API**: é uma regra do navegador para ler respostas de outra origem. | S3 L03 · MDN · Fetch Standard |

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
| 5.5 Estimativas de guardanapo | Estimar requisições por segundo, armazenamento e banda com contas simples, sempre com **fator de pico** e **tráfego de fundo**, e separar estimativa de capacidade (confiável em 10×) de estimativa de prazo. | S3 L05 · S1 cap. 1 · URL, DRIVE, YT, PRAZO (Renato) |
| 5.6 Leitura vs escrita (o caso Twitter) | Decidir se o trabalho é feito na leitura ou na escrita, a partir da proporção e da distribuição. | S1 cap. 1 |
| 5.7 Custo é requisito | Comparar custo de nuvem vs servidor próprio e de elasticidade vs capacidade fixa. | S3 L03, L05 (G3, G16) |

### Módulo 6 — Desempenho
| Aula | Objetivo | Fontes |
|---|---|---|
| 6.1 Throughput e latência | Diferenciar quanto o sistema aguenta de quanto ele demora. | S1 cap. 1 |
| 6.2 Por que a média mente: percentis (p50, p95, p99) | Ler percentis, medir do lado do cliente e nunca tirar média de percentis. | S1 cap. 1 |
| 6.3 Gargalos e saturação | Achar o recurso que satura primeiro. | S1 cap. 1 · S3 L05 |
| 6.4 Escalar vertical vs horizontal | Escalar primeiro na vertical e saber quando a horizontal entra (e por que o banco é o último). | S1 cap. 1 · S3 L05 · LB (Renato) |
| 6.5 Balanceador de carga e serviços sem estado | Distribuir carga e entender por que guardar estado no servidor atrapalha. | S3 L05 |
| 6.6 Cache: o que guardar e como invalidar | Usar cache-aside, write-through e TTL sabendo o risco de dado velho. | S3 L04, L05 (G6) |
| 6.7 CDN | Saber o que vai para a borda e por quê. | S3 L04 (G6) |
| 6.8 Trabalho assíncrono: aceitar agora, processar depois | Tirar trabalho lento da requisição com fila e worker (caso do checkout). | S3 L04 (G7) |
| 6.9 Anti-padrões de desempenho | Reconhecer Busy Database, No Caching, Chatty I/O, Noisy Neighbor, Retry Storm, Improper Instantiation. | S3 L05 + board (G17) |

### Módulo 7 — Confiabilidade e operação
| Aula | Objetivo | Fontes |
|---|---|---|
| 7.1 Falha vs defeito: falhas vão acontecer | Diferenciar falha de hardware, de software e humana, e como cada uma é tratada. | S1 cap. 1 |
| 7.2 Redundância e failover | Manter o sistema de pé quando uma máquina cai, e reconhecer quando a redundância falha junto (modo comum). | S3 L05 · S1 cap. 1 · relatório do Ariane 5 |
| 7.3 Disponibilidade, "noves" e SLAs | Converter 99,9% em minutos de indisponibilidade e escrever um SLO. | S3 L05 · S1 cap. 1 |
| 7.4 Degradação graciosa, retry com backoff e circuit breaker | Fazer o sistema perder uma parte sem perder tudo, sem que as novas tentativas piorem a queda. | S3 L05 + board (G15, G18) |
| 7.5 Idempotência *(movida da 12.3)* | Fazer o botão "pagar" apertado três vezes cobrar uma vez só (chave de idempotência), e fazer quem consome uma fila ou um webhook aguentar a mesma mensagem duas vezes. | S3 L05 · docs do Stripe · RFC 9110 §9.2.2 |
| 7.6 Observabilidade: logs, métricas e tracing | Provar que o sistema está bem e achar onde ele não está. | S3 L05 · S1 cap. 1 (G19) |
| 7.7 Deploy sem parar o sistema | Entregar com containers, CI/CD, rollout gradual e rollback rápido. | S3 L03, L04, L05 (G4, G18) |
| 7.8 Chaos engineering | Quebrar de propósito para confiar na recuperação. | S1 cap. 1 · S3 L05 |

### Módulo 8 — Modelos de dados e armazenamento
| Aula | Objetivo | Fontes |
|---|---|---|
| 8.1 Relacional vs documento | Saber quando um documento inteiro faz mais sentido que várias tabelas. | S1 cap. 2 · S3 L04 |
| 8.2 Chave-valor, wide-column, grafos e busca | Reconhecer o problema que cada tipo de banco resolve, e subir a escada da busca (LIKE → busca do próprio banco → motor de busca como projeção). | S1 cap. 2–3 · S3 L04 (G10) |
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
> balanceador para um sistema de médio porte, justificando cada peça com números (e com
> o consumidor da fila idempotente).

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
| 12.1 Concorrência e race conditions | Reconhecer uma condição de corrida num fluxo real (do Therac-25 a dois compradores e um item) e impedi-la com isolamento + restrição ou escrita atômica. | S1 cap. 7 · THERAC, TICKET (Renato) |
| 12.2 Níveis de isolamento | Escolher o isolamento certo para cada caso. | S1 cap. 7 |
| 12.3 O que dá errado em sistemas distribuídos | Listar rede, relógios e processos que param. | S1 cap. 8 · DUAL (Renato) |
| 12.4 Consistência forte, fraca e eventual | Escolher a consistência **por tipo de dado** (vitrine pode atrasar, saldo não). | S1 cap. 9 · S3 L05 |
| 12.5 CAP e PACELC (do jeito certo) | Usar a versão precisa dos teoremas para justificar uma escolha, classificando configurações, não produtos. | S1 cap. 9 · S3 L05 · BANCO (Renato) |
| 12.6 ACID vs BASE | Saber o que cada modelo promete. | S3 L05 |
| 12.7 Escrever em dois lugares: dual write e outbox *(nova)* | Gravar no banco e avisar outro sistema sem perder nem inventar mensagens: por que o dual write falha e como a outbox resolve (com consumidor idempotente). | DUAL (Renato) · S1 cap. 11 |
| 12.8 Saga: compensar, pivô e reexecutar | Coordenar uma operação que atravessa serviços com passos compensáveis, um pivô e passos reexecutáveis. | S1 cap. 7, 9 · S3 L05 (G15) · SAGA (Renato) |
| 12.9 Consenso (Raft) em linguagem simples | Entender como máquinas concordam sobre um valor. | S1 cap. 9 · Ongaro e Ousterhout (2014) |

### Módulo 13 — Dados derivados: lote, fluxo e eventos
| Aula | Objetivo | Fontes |
|---|---|---|
| 13.1 Dado original vs dado derivado | Separar a fonte da verdade das cópias que servem outros usos. | S2 K9 · S1 cap. 10–12 |
| 13.2 Fila para aliviar carga vs log de eventos | Saber que a mesma ferramenta tem dois propósitos de design diferentes. | S3 L04 (insight I1-83) |
| 13.3 Processamento em lote | Saber quando processar depois, em volume. | S1 cap. 10 |
| 13.4 Processamento de fluxo | Saber quando processar na hora em que acontece. | S1 cap. 11 |
| 13.5 Arquitetura orientada a eventos | Desacoplar serviços com eventos, sabendo o custo. | S3 L05 · S1 cap. 11 |
| 13.6 CQRS: a escada | Separar o modelo de escrita do de leitura no degrau certo: modelos separados → tabelas ou visões de leitura no mesmo banco → loja de leitura alimentada por CDC. | S3 L05 · S1 cap. 11–12 · CQRS (Renato) |
| 13.7 Event sourcing: quando paga | Guardar o histórico como eventos só onde dinheiro, passado ou contenção pagam, sabendo o custo (concorrência otimista, snapshot, evento corretivo). | S3 L05 · S1 cap. 11 · ES (Renato) |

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
| 15.1 O roteiro da entrevista de system design | Seguir as etapas: o que este problema testa? → perguntas → estimativa do que pode machucar → entidades → API → um fluxo por requisito → aprofundar → trade-offs; desenho ingênuo primeiro, depois os problemas e as correções. | S3 L05 (G22) · S2 · YT, DRIVE, URL (Renato) |
| 15.2 Projeto: encurtador de URL | Aplicar o roteiro num caso simples. | S3 L05 |
| 15.3 Projeto: feed de rede social | Lidar com leitura pesada e o problema do "fan-out". | S1 cap. 1 |
| 15.4a Projeto: tempo real por difusão (placar ao vivo) *(nova)* | Empurrar o mesmo estado para milhões de telas: escada polling → long polling → SSE → WebSocket, Pub/Sub e conexões por nó. | PLACAR, SSE (Renato) · MDN (SSE) |
| 15.4b Projeto: chat | Lidar com conversa bidirecional: WebSocket (ou POST + SSE), confirmação de entrega, ordem por conversa e histórico. | S3 L05 · S2 · RFC 6455 |
| 15.5 Projeto: checkout de e-commerce na Black Friday | Combinar capacity planning, fila e idempotência. | S3 L04, L05 |
| 15.6 Projeto: venda de ingressos | Lidar com concorrência extrema. | S2 |
| 15.7 Projeto: plataforma de vídeo (YouTube) | Estimar armazenamento e banda, e separar upload de reprodução (multipart direto ao armazenamento, CDN). **Exercício:** armazenamento de arquivos (multipart e retomada); sincronização como aprofundamento opcional. | S3 L05 · S2 · YT, DRIVE (Renato) |
| 15.8 Projeto: rate limiter | Proteger um serviço de abuso e de picos. | S3 L05 |

### Módulo 16 — Projeto final
| Aula | Objetivo | Fontes |
|---|---|---|
| 16.1 Registro de decisão (ADR) | Escrever uma decisão com contexto, opções, o que se abre mão e a dívida assumida. | S3 (insights) · S1 |
| 16.2 Projeto final | Redesenhar o **projeto-espinha** (ou um sistema real) com perfil de carga, desenho, trade-offs e ADRs. | todas · ESTUDO (Renato) |

> **Prova do Nível 3:** uma entrevista de system design simulada, avaliada com a rubrica
> do módulo 15 (a "Rubrica da entrevista" da 15.1: uma linha por etapa do roteiro, de 0 a 3,
> mais o critério "justificado com um número").

---

## Fora do escopo (apêndices opcionais, não são aulas do núcleo)

Código limpo, SOLID, design patterns, pirâmide de testes. São importantes para a carreira,
mas não são system design. Entram como "leitura recomendada" (S3 G8, G9) e, no máximo, como
pontes de até 1 minuto dentro de uma aula.

### Apêndice: leitura recomendada (G15, aplicada por recomendação; dono avalia)

A ordem segue o caminho de arquiteto (LIVROS, do Renato), com o DDIA como livro-base do
curso inteiro:

1. *The Pragmatic Programmer* (Hunt e Thomas): pragmatismo e ofício.
2. *Fundamentals of Software Architecture* (Richards e Ford): o vocabulário do arquiteto.
3. *Learning Domain-Driven Design* (Khononov): antes do Evans; é o livro do módulo 10.
4. *Software Architecture: The Hard Parts* (Ford, Richards, Sadalage e Dehghani): trade-offs de sistemas distribuídos.
5. *Building Microservices* (Newman): microsserviços, quando e como.
6. *System Design Interview* vol. 1 e 2 (Alex Xu): o formato de entrevista do módulo 15.
7. *Chaos Engineering* (Rosenthal e Jones): confiança na recuperação (7.8).

Opcionais, de código: *Clean Code* e *Clean Architecture* (Martin), *Refactoring* (Fowler),
*Design Patterns* (Gamma et al.). Referência de domínio: *Domain-Driven Design* (Evans).

## Histórico de mudanças

### v1 → v2 (2026-12-04): reavaliação depois do canal do Renato Augusto

Todas as mudanças abaixo foram **aplicadas por recomendação (o dono avalia depois)** e podem
ser revertidas uma a uma; a origem de cada uma está em `MAPA-DE-NECESSIDADES.md` §3.

| # | Mudança | Status |
|---|---|---|
| G1 | 15.4 dividida em 15.4a (difusão: placar ao vivo) e 15.4b (chat) | aplicada por recomendação (dono avalia) |
| G2 | nova 12.7 "Escrever em dois lugares: dual write e outbox", antes da saga | aplicada por recomendação (dono avalia) |
| G3 | 13.6 dividida em 13.6 "CQRS: a escada" e 13.7 "Event sourcing: quando paga" | aplicada por recomendação (dono avalia) |
| G4 | idempotência sai da 12.3 e vira 7.5, logo depois do retry; módulo 7 renumerado | aplicada por recomendação (dono avalia) |
| G5 | dividir 4.3 em senhas × sessões e tokens | **não aplicada**: a 4.3 já tem roteiro v0, e sessões e tokens cabem nas aulas de autenticação que já existem; a escada de ataque entra na 4.3 no passo 6 |
| G6 | 8.2 renomeada "Chave-valor, wide-column, grafos e busca" | aplicada por recomendação (dono avalia) |
| G7 | saga renomeada "Saga: compensar, pivô e reexecutar" (continua 12.8) | aplicada por recomendação (dono avalia) |
| G8 | novo objetivo da 15.1 (passo 0, entidades, laço ingênuo → problemas → correções) | aplicada por recomendação (dono avalia) |
| G9 | novo objetivo da 6.4 (vertical primeiro) | aplicada por recomendação (dono avalia) |
| G10 | novo objetivo da 5.5 (pico, fundo, capacidade × prazo) | aplicada por recomendação (dono avalia) |
| G11 | novo objetivo da 7.2 (modo comum) | aplicada por recomendação (dono avalia) |
| G12 | novo objetivo da 3.3 (onde a transação acaba) | aplicada por recomendação (dono avalia) |
| G13 | exercício da 15.7: armazenamento de arquivos | aplicada por recomendação (dono avalia) |
| G14 | projeto-espinha (00.1, fechamento de cada módulo, 16.2) | aplicada por recomendação (dono avalia) |
| G15 | apêndice "Leitura recomendada" | aplicada por recomendação (dono avalia) |
| — | redação: 1.6 renomeada "HTTP: ler uma requisição e uma resposta"; objetivos de 1.7 (as duas saídas), 2.3 (cursor × offset), 2.4 (aditiva primeiro), 4.1 (autorização no servidor) e 4.4 (CORS não protege a API) alinhados aos roteiros v0 | aplicada por recomendação (dono avalia) |

**Renumeração (v1 → v2).** Módulos 0–6, 8–11, 14 e 16 não mudam.

| v1 | v2 |
|---|---|
| 7.5 Observabilidade · 7.6 Deploy · 7.7 Chaos | 7.6 · 7.7 · 7.8 |
| 12.3 Idempotência | **7.5** |
| 12.4 O que dá errado · 12.5 Consistência · 12.6 CAP/PACELC · 12.7 ACID × BASE | 12.3 · 12.4 · 12.5 · 12.6 |
| — | **12.7** Dual write e outbox (nova) |
| 12.8 Saga · 12.9 Raft | 12.8 · 12.9 (mesmo número) |
| 13.6 Event sourcing e CQRS | **13.6** CQRS · **13.7** Event sourcing |
| 15.4 Chat | **15.4a** Difusão · **15.4b** Chat |

**Contagem:** 102 → **105 aulas** (nível 1: 29 com o módulo 00 · nível 2: 33 · nível 3: 43).

### v2 → v2.1 (2026-12-04): revisão de estrutura do curso

Revisão do arquiteto sobre a estrutura (fios, escadas, projeto-espinha, prova do Nível 3).
As escolhas que eram do dono (O1–O7) foram **aplicadas por recomendação (dono avalia)** e
podem ser revertidas uma a uma; as demais são correções de consistência.

| # | Mudança | Status |
|---|---|---|
| B1 | projeto-espinha com **escada canônica** única em `APLICACOES-DE-REFERENCIA.md` (aula, capacidade, número); o README do Módulo 00 aponta para ela; os Módulos 0 a 3 ganham a linha "Projeto-espinha" e o exercício de fechamento na 0.5, 1.7, 2.5 e 3.5 (sem mudar narração); a 00.3 fecha o passo do Módulo 00 | aplicada |
| B2 / O4 | rubrica da prova do Nível 3 escrita na 15.1 ("Rubrica da entrevista": etapa × 0–3, mais "justificado com um número") | aplicada por recomendação (dono avalia) |
| O1 | a 00.1 mostra "loja (exemplo)" em vez de "agenda de clínica"; o Módulo 16 mantém a rede de clínicas como contraste de propósito | aplicada por recomendação (dono avalia) |
| O2 | a escada da máquina de estados fica na 13.7 | aplicada por recomendação (dono avalia) |
| O3 | o passo do Módulo 12 continua na 12.9, com a frase de entrada "o Raft fica no papel; o projeto pratica o módulo inteiro" | aplicada por recomendação (dono avalia) |
| O5 | na 13.6, a "variante Gateway" vira um Servidor (API) com rótulo "roteador"; o Gateway estreia só na 14.5 | aplicada por recomendação (dono avalia) |
| O6 | sem rebalancear os níveis; minutos por nível registrados em "Números (v2)" | aplicada por recomendação (dono avalia) |
| O7 | duas variantes do Servidor (API) registradas na linha de design v1.5: "Função" (14.1) e "Monólito modular" (9.4) | aplicada por recomendação (dono avalia) |
| S2 / S3 | escadas da saga e dos eventos com a mesma redação no plano e nos READMEs | aplicada |
| S4 / S5 / S8 / N1 / N2 / N3 | redação ("define", "retoma", "retomado da 7.7"), passos do projeto-espinha nos Módulos 13 e 15, exercícios "no papel" em 11, 13 e 14, nota 00 × 0 | aplicada |

### v0 → v1

| Mudança | Motivo |
|---|---|
| 11 → 16 módulos (+ módulo 00), em 3 níveis | O S3 mostrou o caminho real de carreira (zero → júnior → sênior → arquiteto); os níveis deixam o aluno experiente pular blocos inteiros. |
| Módulos novos: APIs (2), Segurança básica (4), Confiabilidade e operação (7), Decompor sistemas (10), Nuvem, custo e segurança de arquitetura (14) | Lacunas G1–G23 que o S3 cobre e a v0 não tinha. |
| Capacity planning (5.4), custo (5.7), anti-padrões (6.9), cache como padrão (6.6), trabalho assíncrono (6.8) | O S3 trata isso como o centro do trabalho do arquiteto de soluções. |
| Monólito modular → microsserviços (9.4) | É a pergunta mais comum na vida real e na entrevista. |
| Bloco "Da prática" em toda aula | Pedido do dono: os conselhos do curso gravado são valor puro. |
| Idempotência (12.3; na v2, 7.5), saga (12.8), CQRS verdadeiro (13.6; na v2, 13.6 e 13.7), CAP do jeito certo (12.6; na v2, 12.5) | Tópicos do S3, com a versão precisa onde o curso simplifica. |
| Banco de problemas maior no módulo 15 | O S3 traz o catálogo de problemas clássicos de entrevista. |
| A aula 0.1 continua igual | Já estava escrita e serve de piloto. |

**Números (v2):** 17 módulos (00 a 16), 105 aulas de 5 a 10 minutos (vídeos de 3,5 a 6
minutos no ritmo dinâmico), ou seja, cerca de 8 a 12 horas de vídeo no total.

Narração por nível (soma das fichas; O6, aplicada por recomendação (dono avalia): sem
rebalancear agora):

- Nível 1 (com o módulo 00): 29 aulas, ~126 min;
- Nível 2: 33 aulas, ~122 min;
- Nível 3: 43 aulas, ~164 min.

Rever depois da primeira turma; candidato: módulo 10 para o Nível 2.
