# Módulo 12 — Dados distribuídos II: consistência, transações e consenso

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 3 · Arquiteto |
| Objetivo do módulo | Ao final, o aluno reconhece e fecha condições de corrida dentro do banco; sabe o que cada nível de isolamento deixa passar; lista o que dá errado com várias máquinas (rede, relógios, processos); escolhe a consistência por tipo de dado e de leitura; justifica escolhas com o CAP e o PACELC na versão precisa, classificando configurações; sabe o que ACID e BASE prometem; grava e avisa outro sistema sem perder nem inventar mensagens (outbox); coordena um checkout entre serviços com saga (compensável, pivô, reexecutável); e entende como máquinas concordam por maioria (Raft). |
| Pré-requisito | Módulo 3 (3.3 transações) · Módulo 7 (7.4 retry, **7.5 idempotência**) · Módulo 11 (11.2 réplicas, 11.3 síncrona × assíncrona, 11.4 quórum) |
| Aulas | 9 |
| Numeração (GRADE v2, mudanças G2, G4 e G7) | a antiga 12.3 (idempotência) saiu para a **7.5**, e as aulas seguintes subiram uma posição; a aula nova "Escrever em dois lugares: dual write e outbox" entrou como **12.7**, logo antes da saga; a saga virou **12.8 "Saga: compensar, pivô e reexecutar"**; o Raft fica em **12.9**. Final: 12.1 race · 12.2 isolamento · 12.3 o que dá errado · 12.4 consistência · 12.5 CAP/PACELC · 12.6 ACID × BASE · 12.7 dual write e outbox · 12.8 saga · 12.9 Raft |
| Duração total de narração | ≈ 102,7 min de roteiro (soma das fichas: 1983 + 1964 + 2313 + 1691 + 2193 + 1782 + 1971 + 1940 + 2130 = 17.967 palavras a ~175 palavras/min; sem teto por aula, decisão do dono 2026-12-15), mais as pausas de interação; antes do "Com a IA" como demonstração (2026-12-15), ≈ 90,8 min; antes do "Aprofundando" narrado (2026-12-15), ≈ 45,9 min; antes da revisão de conteúdo de 2026-12-05, ≈ 33,1 min |
| Aplicações de referência | Therac-25 e o último ingresso na Sympla (12.1) · carteira e plantão médico (12.2, sim) · sincronização de arquivos e gerador de IDs (12.3) · vitrine × saldo (12.4) · WhatsApp sem rede × banco (12.5) · curtidas × transferência (12.6) · cadastro com boas-vindas e checkout publicando "pedido criado" (12.7) · checkout de e-commerce (12.8) · etcd no Kubernetes (12.9) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | vídeos do especialista (E1) (lista abaixo) · DDIA cap. 5, 7, 8, 9 e 11 · Leveson e Turner (1993) · Berenson et al. (1995) · Gilbert e Lynch (2002) · Abadi (2012) · Garcia-Molina e Salem (1987) · Ongaro e Ousterhout (2014) · docs do Postgres (isolamento, `FOR UPDATE`, `SKIP LOCKED`) · docs do etcd e do Kubernetes |
| Fontes do especialista (E1) | `E1:V22` (Therac-25) · `E1:V17` (venda de ingressos) · `E1:V07` (dual write e outbox) · `E1:V01` (saga, orquestração e coreografia) · `E1:V28` (escolher um banco, CAP, PACELC) · `E1:V03` (event sourcing: o Pix gasto duas vezes) · `E1:V04` (CQRS: consistência eventual) · `E1:V33` (cache-aside: saldo fora do cache) · `E1:V15` (Google Drive: sincronização) · `E1:V27` (encurtador: contador de IDs) · `E1:V26` (sharding: transação entre bancos) · `E1:V05` (carreira e IA: o dual write que a IA escreve) |
| Fio condutor | o checkout da loja: a corrida do último item (12.1–12.2), o que falha quando ele se espalha por máquinas (12.3–12.5), o tudo ou nada que acaba entre bancos (12.6), o aviso que não pode se perder (12.7), a saga com o pagamento como pivô (12.8) e, por baixo de tudo, a maioria que decide quem é o líder (12.9) |
| Fios que atravessam o curso | "todo padrão assíncrono termina com quem consome é idempotente" (12.3, 12.7, 12.8, retomando a 7.5) · escada da saga (transação local (3.3) → outbox (12.7) → saga na requisição com estado gravado → orquestrador durável (12.8); fecha na 15.5) · "decisões leem a fonte da verdade, telas leem cópias" (12.4, retomando a 11.2) · classificar configurações, não produtos (12.5, fechando 8.5 → 11.4) · decidir com números (12.9: consenso próprio só se a carga pedir) |
| Projeto-espinha | a 12.9 fecha o módulo: o projeto do aluno ganha **estoque sem venda dupla, outbox no checkout e saga com o pagamento como pivô**, mais a resposta "preciso de consenso próprio?" no papel e uma frase de decisão com o número de compradores simultâneos testado. O exercício abre com a frase "o Raft fica no papel; o projeto pratica o módulo inteiro". Escada completa em `../APLICACOES-DE-REFERENCIA.md` |
| Próximo módulo | 13 · Dados derivados: lote, fluxo e eventos (a 13.5 usa a outbox da 12.7 sem ensiná-la de novo) |
| Status | roteiros v0 das 9 aulas prontos (2026-12-04); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [12.1](aula-12.1-concorrencia-e-race-conditions/roteiro.md) | Concorrência e race conditions | do Therac-25 ao último ingresso; fechar a janela com escrita atômica (com a condição dentro), restrição ou trava; trava em memória não serve com duas máquinas | ~11,3 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [12.2](aula-12.2-niveis-de-isolamento/roteiro.md) | Níveis de isolamento | read committed, snapshot, serializável; leitura torta, atualização perdida, *write skew*; o laço de nova tentativa com regras | ~11,2 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [12.3](aula-12.3-o-que-da-errado-em-sistemas-distribuidos/roteiro.md) | O que dá errado em sistemas distribuídos | falha parcial; timeout escolhido pelo p99; relógios e cursor; pausas e token de cerca; failover que repete IDs; injetar a falha no teste | ~13,2 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [12.4](aula-12.4-consistencia-forte-fraca-e-eventual/roteiro.md) | Consistência forte, fraca e eventual | escolher por dado e por leitura; decisão é escrita condicional na fonte, tela lê cópia; perder uma cópia nunca quebra a regra | ~9,7 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [12.5](aula-12.5-cap-e-pacelc-do-jeito-certo/roteiro.md) | CAP e PACELC (do jeito certo) | CAP só na partição; PACELC no resto do tempo; letras para configurações, por caminho de leitura; falha aberta × fechada declarada | ~12,5 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [12.6](aula-12.6-acid-vs-base/roteiro.md) | ACID vs BASE | o que cada um promete; D depende da configuração; BASE converge com operações comutativas; o tudo ou nada acaba entre bancos | ~10,2 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [12.7](aula-12.7-dual-write-e-outbox/roteiro.md) | Escrever em dois lugares: dual write e outbox *(nova)* | as duas ordens falham; outbox na mesma transação; relay por situação, não por maior id; lista de revisão da escrita dupla; consumidor idempotente com restrição de unicidade | ~11,3 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [12.8](aula-12.8-saga-compensar-pivo-e-reexecutar/roteiro.md) | Saga: compensar, pivô e reexecutar | compensável, pivô (o mais tarde possível), reexecutável; reserva com prazo × pagamento (estorno automático); saga na requisição × orquestrador durável | ~11,1 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [12.9](aula-12.9-consenso-raft-em-linguagem-simples/roteiro.md) | Consenso (Raft) em linguagem simples | líder por maioria, mandatos, log confirmado pela maioria; a minoria para; tempo de eleição; revisão do etcd como token de cerca | ~12,2 min | v0 | não produzida (fase de conteúdo, sem mídia) |

## Termos que o módulo introduz

concorrência · condição de corrida · ler-checar-escrever · atualização perdida · escrita
atômica · restrição · trava · trava otimista · isolamento · read committed · snapshot ·
serializável · leitura torta · *write skew* · laço de nova tentativa · falha parcial ·
timeout · relógio de parede × monotônico · cursor · pausa de processo · token de cerca ·
consistência forte, fraca e eventual · fonte da verdade · leitura de decisão × de exibição ·
partição de rede · CAP · PACELC · configuração · atomicidade · durabilidade · BASE ·
estado flexível · moldura de transação · escrita dupla (*dual write*) · outbox · relay · pelo menos uma vez ·
`SKIP LOCKED` · captura de mudanças (CDC) · 2PC · saga · compensação · pivô · passo
reexecutável · estado pendente · orquestração × coreografia · orquestrador durável ·
consenso · Raft · cérebro dividido · líder, seguidor, candidato · mandato · maioria · log
replicado · escrita confirmada · etcd · trava em memória do processo · `CHECK` · erro de
serialização · impasse · injeção de falha · escrita condicional · falha aberta × fechada ·
comportamento degradado declarado · operação comutativa · enfileirar na mesma transação ·
reserva com prazo · estorno automático · tempo de espera da eleição · revisão (etcd). Ler as próprias escritas, leituras monotônicas,
linearizabilidade e quórum vêm do módulo 11 e são retomados aqui. A definição de cada um
está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: numeração da GRADE v2 (G2, G4, G7): idempotência sai para a 7.5; dual write e outbox entram como 12.7; a saga vira 12.8 "Saga: compensar, pivô e reexecutar"; Raft em 12.9. As aulas que dependem de idempotência (12.3, 12.7, 12.8) apontam para a 7.5 em vez de ensiná-la.
- 2026-12-04: a 12.1 abre com o Therac-25 (decisão #8 do mapa, "ensinar os dois") e segue no último ingresso. Os números vêm da investigação pública (Leveson e Turner, 1993): **6 acidentes conhecidos, 3 mortes**; o mecanismo é o da investigação (a edição dentro da janela mudava a tela, não o estado da máquina), não a versão invertida do vídeo.
- 2026-12-04: a 12.1 mostra só a camada do banco (barreira final); a reserva com prazo no cache aparece como "Da prática" e volta inteira na 15.6, com `SET NX PX` e a corrida prazo × pagamento corrigidas (decisão #13).
- 2026-12-04: flags de precisão ensinados, um por aula: venda dupla não é o "C" do ACID (12.1); nome do nível ≠ comportamento (12.2); cursor do servidor e IDs que repetem no failover (12.3); consistência das cópias ≠ "C" do ACID, eventual = fraca com convergência (12.4); CAP só na partição, sem "CA", conjectura 2000 × prova 2002, PACELC é quadro, letras por configuração, Spanner é CP (12.5); "C" é da aplicação, BASE é postura (12.6); pelo menos uma vez, ordem por entidade, `SKIP LOCKED`, outbox genérica sem FK, 2PC rejeitado (12.7); compensação é operação nova, falta o "I", dois eixos, 2PC rejeitado, orquestrador durável não é ponto único inerente (12.8).
- 2026-12-04: a 12.5 nunca desenha os três círculos "escolha 2 de 3"; usa a árvore "partição? A ou C : L ou C" sobre uma configuração (padrão P18), com o arco narrativo do especialista (saldo velho → síncrono derruba → CAP → PACELC → curtidas × banco).
- 2026-12-04: 12.8 ensina **os dois + regra** para onde mora o estado da saga: dentro da requisição (estado de cada passo gravado no banco) × orquestrador durável (grava o cursor e retoma). Regra: se a saga pode durar mais que uma requisição, orquestrador durável; nos dois casos, passos e compensações idempotentes.
- 2026-12-04: a 12.7 é dona da mecânica da outbox (PLANO-DE-ARQUITETURA); a 12.8 e a 13.5 só a usam. A nota "se quem consome está no mesmo sistema, a tabela de saída pode ser a fila; broker só quando atravessa processos ou times" segue a decisão 2.6 do mapa e é marcada como nossa.
- 2026-12-04: 12.2 e 12.9 são lacunas do especialista: o núcleo vem do DDIA, de artigos e de docs oficiais, e o "Da prática" é marcado como nosso (e da literatura) na narração.
- 2026-12-04: opiniões marcadas como opinião na narração: "fique no padrão e feche com escrita atômica ou restrição; suba o nível só onde a regra pede" (12.2); "mantenha no mesmo banco o que precisa mudar junto, enquanto der" (12.6); "não implemente consenso" (12.9).
- 2026-12-04: na NARRAÇÃO, nomes com algarismos são escritos como se falam ("Therac-vinte-e-cinco", "aula sete ponto cinco"); TELA e glossário usam a forma oficial.
- 2026-12-04: **O3, passo do projeto-espinha na 12.9** (aplicada por recomendação (dono avalia)): o passo do módulo continua no exercício da 12.9, mesmo sendo a aula do Raft, com a frase de entrada "o Raft fica no papel; o projeto pratica o módulo inteiro". Motivo: é a última aula do módulo, e a regra é um passo por módulo na última aula.
- 2026-12-04: **S2, escada da saga com uma só redação** em todo o curso: "transação local (3.3) → outbox (12.7) → saga na requisição com estado gravado → orquestrador durável (12.8)" (plano, READMEs dos Módulos 12, 15 e 16).
- 2026-12-05: **revisão de conteúdo e enriquecimento das 9 aulas** (aplicada por recomendação, dono avalia): cada aula ganha o bloco **"Com a IA"** (≈ 30–40 s, entre o "Da prática" e o fechamento: o que pedir à IA e os 2–3 erros típicos que o aluno confere), testes reescritos como cenários e, por aula: 12.1 condição dentro da escrita atômica + `CHECK`; 12.2 regras do laço de nova tentativa; 12.3 prazo pelo p99 + injeção de falha; 12.4 decisão como escrita condicional + "se a cópia sumir"; 12.5 PACELC de uma configuração real + falha aberta × fechada; 12.6 D depende da configuração + BASE comutativo; 12.7 relay por situação + lista de revisão do dual write + deduplicação com unicidade; 12.8 pivô o mais tarde possível + reserva com prazo × pagamento; 12.9 tempo de eleição + revisão do etcd como token de cerca. Nenhuma aula passa de ~5,7 min de narração.
- 2026-12-05: ⚠ precisão: a outbox ensina que o relay busca por situação ("pendente"), nunca por "id maior que o último publicado" (perde a linha que confirmou atrasada); a deduplicação do consumidor é restrição de unicidade na transação do efeito, não "confere e depois grava".
- 2026-12-15: **revisão 2, destrinchar antes de perguntar** (skill `escola-conteudo-e-perguntas`; aplicada por recomendação, dono avalia): as 9 aulas ganham `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos O1…On, 14–15 perguntas por aula com os 7 tipos, ponteiro, gabarito comentado e erro típico; 132 no total) e a seção "Para aprofundar" (A1…A6) com o "como fazer" que os exercícios pediam sem ensinar (SQL das travas e SQLSTATE, duas sessões de `psql`, medir atraso de réplica, configuração síncrona do Postgres, outbox em SQL, tabela de passos da saga, `etcdctl`). Testes da aula com ponteiro em cada pergunta; 12.2 e 12.3 trocam uma pergunta de memória por uma de interpretar. Narração sem mudança, exceto a 12.6 (828 → 844 palavras): ⚠ o contador de "mais um" só converge se cada "mais um" for contado uma vez, mesmo com mensagem repetida. Precisão nova em leitura: cursor por sequência perde a transação que confirma atrasada (12.3 A3). Objetivos das aulas na tabela acima sem mudança. Nenhuma pergunta aponta para aula posterior.
- 2026-12-05: **coerência entre aulas** (aplicada por recomendação, dono avalia): 12.1 refere ao Therac da 7.1 e ao teste em paralelo; 12.3 (token de cerca) e 12.9 (abertura e partição) retomam o cérebro dividido prometido na 7.2; 12.7 usa "escrita dupla, ou dual write" como termo principal, igual à 13.5.
- 2026-12-15: **"Para aprofundar" virou a seção narrada "Aprofundando"** (decisão do dono): nada de leitura complementar fora do vídeo; cada aula narra primeiro o básico e depois o aprofundamento (A1…A6, mesmos números, ponteiros do banco válidos), numa seção própria antes do "Da prática". Sem teto de tempo por aula (a aula longa ganha capítulos e checagens). Narração por aula, antes → depois: 12.1 907 → 1752 · 12.2 859 → 1711 · 12.3 852 → 2039 · 12.4 860 → 1444 · 12.5 996 → 1950 · 12.6 844 → 1572 · 12.7 897 → 1797 · 12.8 942 → 1731 · 12.9 880 → 1905 palavras; total 8.037 → 15.901. Produção: nenhuma mídia nesta fase.
- 2026-12-15: **ordem da aula Da prática → Aprofundando → Com a IA, e o "Com a IA" vira demonstração** (decisão do dono; `escola/METODOLOGIA.md` §3): em cada aula, IA1 (o básico com a IA: o pedido na tela, uma resposta plausível e o que conferir) e IA2 (aprofundando com a IA: partes A aplicadas com a IA e os erros típicos dela, os da seção antiga mantidos), com o Claude Code como exemplo de assistente. Nenhuma parte A usava algo que só o "Com a IA" apresentava; a 12.5 A5 passa a retomar a falha aberta e fechada do Da prática (que agora vem antes). Cada banco ganha 1 pergunta de interpretar a saída da IA. Narração por aula, antes → depois: 12.1 1752 → 1983 · 12.2 1711 → 1964 · 12.3 2039 → 2313 · 12.4 1444 → 1691 · 12.5 1950 → 2193 · 12.6 1572 → 1782 · 12.7 1797 → 1971 · 12.8 1731 → 1940 · 12.9 1904 → 2130 palavras; total 15.900 → 17.967.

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
