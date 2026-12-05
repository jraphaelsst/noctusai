# Módulo 12 — Dados distribuídos II: consistência, transações e consenso

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 3 · Arquiteto |
| Objetivo do módulo | Ao final, o aluno reconhece e fecha condições de corrida dentro do banco; sabe o que cada nível de isolamento deixa passar; lista o que dá errado com várias máquinas (rede, relógios, processos); escolhe a consistência por tipo de dado e de leitura; justifica escolhas com o CAP e o PACELC na versão precisa, classificando configurações; sabe o que ACID e BASE prometem; grava e avisa outro sistema sem perder nem inventar mensagens (outbox); coordena um checkout entre serviços com saga (compensável, pivô, reexecutável); e entende como máquinas concordam por maioria (Raft). |
| Pré-requisito | Módulo 3 (3.3 transações) · Módulo 7 (7.4 retry, **7.5 idempotência**) · Módulo 11 (11.2 réplicas, 11.3 síncrona × assíncrona, 11.4 quórum) |
| Aulas | 9 |
| Numeração (GRADE v2, mudanças G2, G4 e G7) | a antiga 12.3 (idempotência) saiu para a **7.5**, e as aulas seguintes subiram uma posição; a aula nova "Escrever em dois lugares: dual write e outbox" entrou como **12.7**, logo antes da saga; a saga virou **12.8 "Saga: compensar, pivô e reexecutar"**; o Raft fica em **12.9**. Final: 12.1 race · 12.2 isolamento · 12.3 o que dá errado · 12.4 consistência · 12.5 CAP/PACELC · 12.6 ACID × BASE · 12.7 dual write e outbox · 12.8 saga · 12.9 Raft |
| Duração total de narração | ≈ 33,1 min de roteiro (soma das fichas: 659 + 628 + 642 + 624 + 654 + 615 + 641 + 686 + 648 = 5.797 palavras a ~175 palavras/min), mais as pausas de interação |
| Aplicações de referência | Therac-25 e o último ingresso na Sympla (12.1) · carteira e plantão médico (12.2, sim) · sincronização de arquivos e gerador de IDs (12.3) · vitrine × saldo (12.4) · WhatsApp sem rede × banco (12.5) · curtidas × transferência (12.6) · cadastro com boas-vindas e checkout publicando "pedido criado" (12.7) · checkout de e-commerce (12.8) · etcd no Kubernetes (12.9) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | vídeos do Renato Augusto (lista abaixo) · DDIA cap. 5, 7, 8, 9 e 11 · Leveson e Turner (1993) · Berenson et al. (1995) · Gilbert e Lynch (2002) · Abadi (2012) · Garcia-Molina e Salem (1987) · Ongaro e Ousterhout (2014) · docs do Postgres (isolamento, `FOR UPDATE`, `SKIP LOCKED`) · docs do etcd e do Kubernetes |
| Fontes do Renato | `4WCYIdJxTQw` (Therac-25) · `3XSijmIZxXU` (venda de ingressos) · `voeWcHeYzLI` (dual write e outbox) · `wfcEM5GNOaE` (saga, orquestração e coreografia) · `bhw4-Kq_RPs` (escolher um banco, CAP, PACELC) · `jzMghF8n26E` (event sourcing: o Pix gasto duas vezes) · `8Z8JAtEEan0` (CQRS: consistência eventual) · `vRO0UfvsbDw` (cache-aside: saldo fora do cache) · `qMPfjCH3qQU` (Google Drive: sincronização) · `m_anIoKW7Jg` (encurtador: contador de IDs) · `xJllDyCIyws` (sharding: transação entre bancos) · `Y4Tu8Sl0iK0` (carreira e IA: o dual write que a IA escreve) |
| Fio condutor | o checkout da loja: a corrida do último item (12.1–12.2), o que falha quando ele se espalha por máquinas (12.3–12.5), o tudo ou nada que acaba entre bancos (12.6), o aviso que não pode se perder (12.7), a saga com o pagamento como pivô (12.8) e, por baixo de tudo, a maioria que decide quem é o líder (12.9) |
| Fios que atravessam o curso | "todo padrão assíncrono termina com quem consome é idempotente" (12.3, 12.7, 12.8, retomando a 7.5) · escada da saga (transação local (3.3) → outbox (12.7) → saga na requisição com estado gravado → orquestrador durável (12.8); fecha na 15.5) · "decisões leem a fonte da verdade, telas leem cópias" (12.4, retomando a 11.2) · classificar configurações, não produtos (12.5, fechando 8.5 → 11.4) · decidir com números (12.9: consenso próprio só se a carga pedir) |
| Projeto-espinha | a 12.9 fecha o módulo: o projeto do aluno ganha **estoque sem venda dupla, outbox no checkout e saga com o pagamento como pivô**, mais a resposta "preciso de consenso próprio?" no papel e uma frase de decisão com o número de compradores simultâneos testado. O exercício abre com a frase "o Raft fica no papel; o projeto pratica o módulo inteiro". Escada completa em `../APLICACOES-DE-REFERENCIA.md` |
| Próximo módulo | 13 · Dados derivados: lote, fluxo e eventos (a 13.5 usa a outbox da 12.7 sem ensiná-la de novo) |
| Status | roteiros v0 das 9 aulas prontos (2026-12-04); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [12.1](aula-12.1-concorrencia-e-race-conditions/roteiro.md) | Concorrência e race conditions | do Therac-25 ao último ingresso; fechar a janela com escrita atômica, restrição ou trava | ~3,8 min | v0 | não produzida |
| [12.2](aula-12.2-niveis-de-isolamento/roteiro.md) | Níveis de isolamento | read committed, snapshot, serializável; leitura torta, atualização perdida, *write skew* | ~3,6 min | v0 | não produzida |
| [12.3](aula-12.3-o-que-da-errado-em-sistemas-distribuidos/roteiro.md) | O que dá errado em sistemas distribuídos | falha parcial; timeout; relógios e cursor; pausas e token de cerca; failover que repete IDs | ~3,7 min | v0 | não produzida |
| [12.4](aula-12.4-consistencia-forte-fraca-e-eventual/roteiro.md) | Consistência forte, fraca e eventual | escolher por dado e por leitura; decisão lê a fonte, tela lê cópia | ~3,6 min | v0 | não produzida |
| [12.5](aula-12.5-cap-e-pacelc-do-jeito-certo/roteiro.md) | CAP e PACELC (do jeito certo) | CAP só na partição; PACELC no resto do tempo; letras para configurações | ~3,7 min | v0 | não produzida |
| [12.6](aula-12.6-acid-vs-base/roteiro.md) | ACID vs BASE | o que cada um promete; escolher por operação; o tudo ou nada acaba entre bancos | ~3,5 min | v0 | não produzida |
| [12.7](aula-12.7-dual-write-e-outbox/roteiro.md) | Escrever em dois lugares: dual write e outbox *(nova)* | as duas ordens falham; outbox na mesma transação; pelo menos uma vez + consumidor idempotente | ~3,7 min | v0 | não produzida |
| [12.8](aula-12.8-saga-compensar-pivo-e-reexecutar/roteiro.md) | Saga: compensar, pivô e reexecutar | compensável, pivô, reexecutável; estado pendente; saga na requisição × orquestrador durável | ~3,9 min | v0 | não produzida |
| [12.9](aula-12.9-consenso-raft-em-linguagem-simples/roteiro.md) | Consenso (Raft) em linguagem simples | líder por maioria, mandatos, log confirmado pela maioria; a minoria para | ~3,7 min | v0 | não produzida |

## Termos que o módulo introduz

concorrência · condição de corrida · ler-checar-escrever · atualização perdida · escrita
atômica · restrição · trava · trava otimista · isolamento · read committed · snapshot ·
serializável · leitura torta · *write skew* · laço de nova tentativa · falha parcial ·
timeout · relógio de parede × monotônico · cursor · pausa de processo · token de cerca ·
consistência forte, fraca e eventual · fonte da verdade · leitura de decisão × de exibição ·
partição de rede · CAP · PACELC · configuração · atomicidade · durabilidade · BASE ·
estado flexível · moldura de transação · dual write · outbox · relay · pelo menos uma vez ·
`SKIP LOCKED` · captura de mudanças (CDC) · 2PC · saga · compensação · pivô · passo
reexecutável · estado pendente · orquestração × coreografia · orquestrador durável ·
consenso · Raft · cérebro dividido · líder, seguidor, candidato · mandato · maioria · log
replicado · escrita confirmada · etcd. Ler as próprias escritas, leituras monotônicas,
linearizabilidade e quórum vêm do módulo 11 e são retomados aqui. A definição de cada um
está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: numeração da GRADE v2 (G2, G4, G7): idempotência sai para a 7.5; dual write e outbox entram como 12.7; a saga vira 12.8 "Saga: compensar, pivô e reexecutar"; Raft em 12.9. As aulas que dependem de idempotência (12.3, 12.7, 12.8) apontam para a 7.5 em vez de ensiná-la.
- 2026-12-04: a 12.1 abre com o Therac-25 (decisão #8 do mapa, "ensinar os dois") e segue no último ingresso. Os números vêm da investigação pública (Leveson e Turner, 1993): **6 acidentes conhecidos, 3 mortes**; o mecanismo é o da investigação (a edição dentro da janela mudava a tela, não o estado da máquina), não a versão invertida do vídeo.
- 2026-12-04: a 12.1 mostra só a camada do banco (barreira final); a reserva com prazo no cache aparece como "Da prática" e volta inteira na 15.6, com `SET NX PX` e a corrida prazo × pagamento corrigidas (decisão #13).
- 2026-12-04: flags de precisão ensinados, um por aula: venda dupla não é o "C" do ACID (12.1); nome do nível ≠ comportamento (12.2); cursor do servidor e IDs que repetem no failover (12.3); consistência das cópias ≠ "C" do ACID, eventual = fraca com convergência (12.4); CAP só na partição, sem "CA", conjectura 2000 × prova 2002, PACELC é quadro, letras por configuração, Spanner é CP (12.5); "C" é da aplicação, BASE é postura (12.6); pelo menos uma vez, ordem por entidade, `SKIP LOCKED`, outbox genérica sem FK, 2PC rejeitado (12.7); compensação é operação nova, falta o "I", dois eixos, 2PC rejeitado, orquestrador durável não é ponto único inerente (12.8).
- 2026-12-04: a 12.5 nunca desenha os três círculos "escolha 2 de 3"; usa a árvore "partição? A ou C : L ou C" sobre uma configuração (padrão P18), com o arco narrativo do Renato (saldo velho → síncrono derruba → CAP → PACELC → curtidas × banco).
- 2026-12-04: 12.8 ensina **os dois + regra** para onde mora o estado da saga: dentro da requisição (estado de cada passo gravado no banco) × orquestrador durável (grava o cursor e retoma). Regra: se a saga pode durar mais que uma requisição, orquestrador durável; nos dois casos, passos e compensações idempotentes.
- 2026-12-04: a 12.7 é dona da mecânica da outbox (PLANO-DE-ARQUITETURA); a 12.8 e a 13.5 só a usam. A nota "se quem consome está no mesmo sistema, a tabela de saída pode ser a fila; broker só quando atravessa processos ou times" segue a decisão 2.6 do mapa e é marcada como nossa.
- 2026-12-04: 12.2 e 12.9 são lacunas do Renato: o núcleo vem do DDIA, de artigos e de docs oficiais, e o "Da prática" é marcado como nosso (e da literatura) na narração.
- 2026-12-04: opiniões marcadas como opinião na narração: "fique no padrão e feche com escrita atômica ou restrição; suba o nível só onde a regra pede" (12.2); "mantenha no mesmo banco o que precisa mudar junto, enquanto der" (12.6); "não implemente consenso" (12.9).
- 2026-12-04: na NARRAÇÃO, nomes com algarismos são escritos como se falam ("Therac-vinte-e-cinco", "aula sete ponto cinco"); TELA e glossário usam a forma oficial.
- 2026-12-04: **O3, passo do projeto-espinha na 12.9** (aplicada por recomendação (dono avalia)): o passo do módulo continua no exercício da 12.9, mesmo sendo a aula do Raft, com a frase de entrada "o Raft fica no papel; o projeto pratica o módulo inteiro". Motivo: é a última aula do módulo, e a regra é um passo por módulo na última aula.
- 2026-12-04: **S2, escada da saga com uma só redação** em todo o curso: "transação local (3.3) → outbox (12.7) → saga na requisição com estado gravado → orquestrador durável (12.8)" (plano, READMEs dos Módulos 12, 15 e 16).

## Peças novas propostas

Nenhuma. O módulo usa só peças registradas ou já propostas e as variantes da linha v1.4:
**Banco de dados**, **Cache**, **Busca**, **Fila**, **Cliente**, **Servidor (API)**, **Rede**
(linha), a variante **réplica** (Banco tracejado, 12.3–12.5), a variante **worker** (Servidor
com engrenagem: o relay da 12.7 e o orquestrador da 12.8) e o **log** como fileira de slots
numerados (padrão P12, no log do Raft da 12.9).

Elementos de cena que **não** são peças (usam só tinta, cinza e a cor de alerta):
- **console de máquina hospitalar** (12.1): desenho em linha, sem marca;
- **mapa de assentos** (12.1) e **escala de plantão** (12.2): tabelas simples;
- **relógios de parede** (12.3): ícones em linha;
- **serviço externo** (pagamento, nota fiscal, serviço de terceiros): caixa cinza com rótulo, como o provedor de identidade do módulo 4;
- **coroa do líder** (12.9): desenho de linha sobre a peça Banco de dados; se o consenso voltar em outros módulos, avaliar um selo padrão de "líder" na linha de design;
- **moldura de transação** (12.6–12.8): retângulo tracejado em tinta (padrão P20).

## Aplicações de referência

| Aula | Aplicação | Tipo | Como a aula usa |
|---|---|---|---|
| 12.1 | Therac-25 · último ingresso na Sympla (ou Ticketmaster) | real | a corrida que só aparece com operador rápido; dois compradores, um assento; o banco como barreira final |
| 12.2 | carteira com duas contas · escala de plantão médico | simulada | leitura torta e atualização perdida; o *write skew* que passa pelo snapshot |
| 12.3 | sincronização de arquivos · gerador de IDs de encurtador · relógios de servidores | real · simulada | o relógio do aparelho que perde alterações; o contador que repete IDs no failover |
| 12.4 | vitrine de loja virtual × saldo de conta | real | o Pix gasto duas vezes; exibição × decisão |
| 12.5 | WhatsApp sem rede · app do banco sem rede | real | disponibilidade × consistência vistas no próprio celular |
| 12.6 | contador de curtidas × transferência entre contas | real | BASE serve × ACID necessário, no mesmo sistema |
| 12.7 | cadastro com e-mail de boas-vindas · checkout publicando "pedido criado" | real (genérico) | as duas ordens do dual write; a outbox na mesma transação |
| 12.8 | checkout de e-commerce (pedido, estoque, pagamento, nota fiscal, aviso) | real (genérico) | compensável, pivô e reexecutável; a viagem voo + hotel + carro fica como visual opcional |
| 12.9 | etcd no Kubernetes · cluster de 3 nós | real · simulada | eleição por maioria; log confirmado; partição 2 × 3 |

Nenhuma marca ou tela real é desenhada; os apps são citados só na narração.
