# Módulo 13 — Dados derivados: lote, fluxo e eventos

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 3 · Arquiteto |
| Objetivo do módulo | Ao final, o aluno separa a fonte da verdade das cópias derivadas e escolhe como alimentá-las: fila ou log, lote ou fluxo, eventos entre serviços; sobe as escadas de eventos, de CQRS e do histórico só até o degrau que a carga medida pede; e termina todo padrão assíncrono com um consumidor idempotente. |
| Pré-requisito | Módulos 6 (trabalho assíncrono, cache), 7 (idempotência, 7.5), 11 (réplicas) e 12 (condições de corrida, 12.1; dual write e outbox, 12.7) |
| Aulas | 7 (a antiga 13.6 "Event sourcing e CQRS" foi dividida em 13.6 e 13.7, mudança G3) |
| Duração total de narração | ≈ 77,6 min de roteiro, sem teto por aula (soma das fichas: 2.024 + 1.933 + 1.782 + 1.765 + 2.250 + 1.871 + 1.950 = 13.575 palavras a ~175 palavras/min, das quais 5.855 nas seções "Aprofundando" e 1.927 nas seções "Com a IA"), mais as pausas de interação; antes do Com a IA como demonstração (2026-12-15), ≈ 69,5 min; antes de 2026-12-15 (só o básico), ≈ 36,1 min |
| Aplicações de referência | pedido de uma loja e pasta sincronizada (13.1) · e-mails de confirmação e placar ao vivo (13.2) · retrospectiva anual de um app de música e fechamento mensal simulado (13.3) · antifraude de cartão e posição do entregador (13.4) · marketplace com "pedido pago" e "nota emitida" (13.5) · página de produto de um marketplace (13.6) · extrato bancário e status do pedido da loja do aluno (13.7) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | E1 (vídeos CQRS, ES, EDA, PLACAR, DUAL e pontes OBSERVER e STATE; ids abaixo) · DDIA cap. 10 (lote), cap. 11 (fluxo, eventos, logs) e cap. 12 (dados derivados) · Dean e Ghemawat (2004, MapReduce) · Akidau et al. (2015, *The Dataflow Model*) · documentação do PostgreSQL, Apache Kafka, RabbitMQ, Apache Spark, Apache Flink e EventStoreDB · S3 L04, L05 e insights I1-83, I1-84, I2-16 a I2-21, I2-58 |
| Fio condutor | **a fonte da verdade e as suas cópias.** A 13.1 dá o teste ("se eu apagar, consigo reconstruir?") e **retoma** a regra da 11.2, "decisões leem a fonte, telas leem cópias"; as aulas seguintes são jeitos de produzir cópias (fila, log, lote, fluxo, eventos, modelo de leitura, projeção de eventos). Três escadas atravessam o módulo: eventos (13.5), CQRS (13.6) e histórico (13.7). |
| Projeto-espinha | capacidade nova do módulo: **a linha do tempo do pedido** (transições guardadas, evento por transição na mesma transação, uma projeção e um consumidor idempotente; relatório em lote opcional), no exercício da 13.7, **no papel**; fecha com uma frase de decisão e os eventos por pedido ou o atraso da projeção. Escada completa em `../APLICACOES-DE-REFERENCIA.md` |
| Próximo módulo | 14 · Nuvem, custo e segurança de arquitetura |
| Status | roteiros v0 das 7 aulas prontos (2026-12-04), com revisão de conteúdo e enriquecimento (2026-12-05); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [13.1](aula-13.1-dado-original-vs-dado-derivado/roteiro.md) | Dado original vs dado derivado | fonte da verdade × cópias; "se eu apagar, consigo reconstruir?"; decisões leem a fonte; CDC (o quê, não o porquê) e projeção; idade da cópia; marca de exclusão | ~11,6 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [13.2](aula-13.2-fila-vs-log-de-eventos/roteiro.md) | Fila para aliviar carga vs log de eventos | fila entrega e apaga; log guarda, ordena por partição e deixa reler; chave de partição; retenção; grupo de consumidores distribui, não deduplica; publicar e esquecer | ~11,0 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [13.3](aula-13.3-processamento-em-lote/roteiro.md) | Processamento em lote | entrada limitada, saída substituída, rodar de novo; mapear, agrupar, reduzir; chave quente; fuso do corte; lote não é fila | ~10,2 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [13.4](aula-13.4-processamento-de-fluxo/roteiro.md) | Processamento de fluxo | entrada sem fim; janelas; hora do evento × hora da chegada; marca d'água e evento atrasado; estado e checkpoint; atraso do consumidor | ~10,1 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [13.5](aula-13.5-arquitetura-orientada-a-eventos/roteiro.md) | Arquitetura orientada a eventos | evento no passado com nome de intenção; modelar o gatilho, não o produtor; conteúdo do evento (id, versão, ids em vez de dados pessoais); escada de sete degraus com a reação em memória recebendo o evento gravado depois do commit; mapa da coreografia; o custo dos eventos | ~12,9 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [13.6](aula-13.6-cqrs-a-escada/roteiro.md) | CQRS: a escada | réplica não é CQRS; modelos separados → tabelas ou visões de leitura → loja de leitura por CDC; o gatilho de cada degrau; feed de mudanças com cursor no banco e marca de exclusão | ~10,7 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [13.7](aula-13.7-event-sourcing-quando-paga/roteiro.md) | Event sourcing: quando paga | enum → transições com comparar e trocar → evento por transição → event sourcing; versão esperada, snapshot, evento corretivo; versão do formato e dado pessoal fora dos eventos; reconciliação da projeção | ~11,1 min | v0 | não produzida (fase de conteúdo, sem mídia) |

## Termos que o módulo introduz

fonte da verdade (sistema de registro) · dado derivado · projeção · CDC · WAL · leitura de
decisão × leitura de exibição · fila · log de eventos · offset · partição · grupo de
consumidores · replay · pelo menos uma vez · consumidor idempotente (retomado da 7.5) ·
tópico · processamento em lote · entrada limitada · vazão · MapReduce · processamento de
fluxo · janela (fixa, deslizante, de sessão) · hora do evento × hora da chegada · estado
e checkpoint · arquitetura orientada a eventos · evento · gatilho por pré-condição ·
polling · Observer · despachante de eventos · outbox (retomado da 12.7) · broker · fila de
mensagens mortas · desacoplamento no tempo · CQRS · comando · consulta · modelo de leitura
· desnormalizar · visão materializada · loja de leitura · consistência eventual · event
sourcing · tabela de transições · comparar e trocar · evento por transição · stream ·
concorrência otimista (versão esperada) · snapshot · evento corretivo · event store ·
replicação lógica · idade da cópia · marca de exclusão (*tombstone*) · chave de partição ·
retenção · publicar e esquecer (Pub/Sub simples) · saída substituída · chave quente · UTC ·
marca d'água · evento atrasado · atraso do consumidor · nome de intenção · versão do formato ·
id de correlação · mapa da coreografia · feed de mudanças · cursor do consumidor · conversão
na leitura (*upcasting*) · reconciliação da projeção. A
definição de cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: a antiga 13.6 "Event sourcing e CQRS (o verdadeiro)" vira duas aulas, **13.6 "CQRS: a escada"** e **13.7 "Event sourcing: quando paga"** (mudança G3 do mapa v2; decisão #3). São independentes e cada uma tem um vídeo-núcleo do especialista.
- 2026-12-04: a 13.6 usa a voz do especialista no "Da prática": ele mesmo avisa que réplica de leitura não é CQRS. A escada é nossa (decisão #25): o desenho dele (dois serviços, dois bancos, gateway por verbo, CDC) aparece como o **último degrau**, não como a definição.
- 2026-12-04: a 13.5 ensina a **escada de sete degraus**: polling → Observer → despachante de eventos → evento gravado na mesma transação → outbox → broker → log (decisão #26, ampliada com polling e despachante). Broker só quando atravessa processos ou times. O Observer é ensinado como **extensível, não escalável**.
- 2026-12-04: **máquina de estados na 13.7, não na 13.6.** A orientação pedia a máquina de estados (enum → tabela de transições + comparar e trocar → um evento por transição) junto da 13.6; ela foi escrita na 13.7, como os três primeiros degraus da escada do histórico (decisão #27 e #46 do mapa: "tabela de histórico → log de transições → event store"). Motivo: na antiga 13.6 combinada, esse conteúdo pertencia à metade de event sourcing; numa aula de CQRS ele entraria sem ligação com o resto. Se o dono preferir na 13.6, o bloco sai inteiro da seção 2 da 13.7. **O2: a escada da máquina de estados fica na 13.7, aplicada por recomendação (dono avalia)** (revisão de estrutura, 2026-12-04).
- 2026-12-04: event sourcing **só onde dinheiro, passado ou contenção pagam** (decisão #27, confirmada na §2.6 do mapa). O especialista apresenta ES sem "quando não usar"; a 13.7 ensina o custo e a regra, e mantém os exemplos dele (extrato, tarifa estornada), que caem dentro do "onde paga". "Contenção" é dita na narração como "muita gente mexendo na mesma coisa".
- 2026-12-04: a 13.3 (lote) é **lacuna** do especialista (nada dele). Núcleo em DDIA cap. 10 e MapReduce; o vídeo do "zero a um milhão" entra só como contraste (relatório tirado da requisição é trabalho por pedido, não lote). O "Da prática" da 13.3 é marcado na narração como **experiência nossa**.
- 2026-12-04: a 13.4 (fluxo) é parcial: do especialista só vem o consumo do log em tempo real (placar); janelas, hora do evento e checkpoints vêm de DDIA cap. 11 e *The Dataflow Model*.
- 2026-12-04: exemplos de casos reais sensíveis removidos; o curso usa exemplos genéricos (decisão do dono).
- 2026-12-04: números de vídeo refeitos. 13.5: 380 + 420 + 2.500 ms = 3,3 s (a narração diz "mais de três segundos"); 100 mil pedidos × 5 chamadas = meio milhão. 13.7: o extrato foi refeito com números que fecham (0 + 1.000 − 250 − 300 − 150 = 300); o vídeo mistura 1.000 e 10.000 no mesmo exemplo.
- 2026-12-04: a regra "todo padrão assíncrono termina com um consumidor idempotente" aparece em 13.2, 13.4 (efeitos externos), 13.5 e 13.7 (exercício).
- 2026-12-04: "comece mensageria pela fila; log quando precisar de histórico e replay" é marcado como **opinião** na narração da 13.2 (decisão confirmada na §2.6 do mapa: RabbitMQ antes de Kafka; o placar vira o contraste fila × log).
- 2026-12-04: nomes técnicos ficam como se falam (MapReduce, Spark, CQRS, CDC, WAL); números sempre por extenso na NARRAÇÃO e em algarismos na TELA.
- 2026-12-04: **O5, sem Gateway antes do Módulo 14** (aplicada por recomendação (dono avalia)): na 13.6, o último degrau do CQRS mostra um **Servidor (API)** com o rótulo "roteador" na frente dos serviços de leitura e de escrita, no lugar da variante Gateway. A variante Gateway estreia só na 14.5.
- 2026-12-04: **N2, passo do projeto-espinha no papel**: o exercício da 13.7 passa a 30–40 min e é um plano no papel (esquema, regras e decisões); o código é opcional. Mesma regra nos Módulos 11 e 14.
- 2026-12-05: **revisão de conteúdo e enriquecimento** (aplicada por recomendação, dono avalia). Cada aula ganhou de 1 a 3 contribuições de profundidade, perguntas do teste reescritas como cenários de decisão e glossário ampliado; as sete aulas ficam entre 4,8 e 5,9 min de narração (teto de ~6 min). Principais: 13.1, o CDC diz o quê e não por quê (intenção pede evento gravado pelo código), idade da cópia e marca de exclusão; 13.2, chave de partição, retenção e "publicar e esquecer" (correção do Pub/Sub usado como fila); 13.3, saída substituída (rodar de novo sem duplicar), chave quente, fuso do corte; 13.4, marca d'água com tolerância medida e atraso do consumidor; 13.5, modelar o gatilho e não o produtor, conteúdo do evento (id, versão, ids em vez de dados pessoais), reação em memória que recebe o evento gravado e só depois do commit, mapa da coreografia com id de correlação; 13.6, gatilho numérico de cada degrau (réplica fora da escada) e feed de mudanças sem CDC (cursor gravado no banco na mesma transação, armadilha do número atribuído na inserção, marca de exclusão); 13.7, versão do formato (leitor tolerante, conversão na leitura), dado pessoal fora dos eventos (o *crypto-shredding* fica com o jurídico) e reconciliação da projeção.
- 2026-12-05: **bloco "Com a IA"** (≈ 30 s, entre "Da prática" e "Fechamento") nas sete aulas (aplicada por recomendação, dono avalia): o que pedir à IA e os dois erros típicos a conferir (13.1 corrigir na cópia, ignorar exclusões; 13.2 confirmar antes de processar, duplicata por hora ou conteúdo; 13.3 inserção que duplica, data em UTC; 13.4 hora da máquina, estado só em memória; 13.5 dual write sem outbox, dado pessoal no evento; 13.6 réplica chamada de CQRS, cursor que pula transações abertas; 13.7 gravação sem versão esperada, UPDATE em evento antigo).
- 2026-12-04: **S3**: a escada de eventos de sete degraus desta lista (polling → Observer → despachante → mesma transação → outbox → broker → log) é a adotada também no `PLANO-DE-ARQUITETURA.md` §2.3.
- 2026-12-05: **coerência entre aulas** (aplicada por recomendação, dono avalia): 13.5 usa "escrita dupla, ou dual write" como a 12.7 e cita o relay por situação ("pendente", nunca "id maior que o último") e a deduplicação com restrição de unicidade; 13.6 cita a tabela de resumo da 8.4 como o degrau dois.
- 2026-12-15: **revisão 2, destrinchar antes de perguntar** (skill `escola-conteudo-e-perguntas`; aplicada por recomendação, dono avalia): as 7 aulas ganham `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos, banco com os 7 tipos de pergunta, gabarito comentado, erro típico e ponteiro) e a seção "Para aprofundar (leitura, fora do vídeo)" no roteiro. Bancos: 13.1 15 · 13.2 15 · 13.3 14 · 13.4 15 · 13.5 16 · 13.6 15 · 13.7 16 perguntas (106 no módulo). Itens novos de leitura: 13.1 A1–A6 (idade da cópia, custo de reconstruir, slot de replicação, arquivo enviado é fonte, caso GitLab 2017, exclusão × backup) · 13.2 A1–A7 (esvaziar fila com chegada, LAG e `rabbitmqctl`, custo da retenção, replay e efeitos externos, mensagem envenenada, mudar partições, caso NYT 2017) · 13.3 A1–A5 (fechamento em SQL com troca na transação, fuso no código e no agendador, tempo do lote e chave quente, *salting*, medir antes do cluster) · 13.4 A1–A5 (atraso medido em percentis, cálculo da marca d'água, estado por janelas, consumidor de janela em pseudocódigo com checkpoint casado ao offset, atraso em segundos) · 13.5 A1–A7 (tempo soma e disponibilidade multiplica, "depois do commit" no código, evento magro × gordo, fora de ordem, versão compatível × que quebra, CloudEvents, id de correlação) · 13.6 A1–A5 (achar a tela pelos números, degrau dois em SQL e `REFRESH CONCURRENTLY`, fan-out da desnormalização, cursor com `pg_snapshot_xmin` ou janela de segurança, ler as próprias escritas) · 13.7 A1–A6 (degraus 2 e 3 em SQL, versão esperada por chave primária, snapshot, estado numa data, conversão na leitura, reconciliação com `EXCEPT`). Os exercícios de 13.3, 13.4, 13.6 e 13.7 passam a apontar para o "como fazer" que pedem. Narração sem mudança nas 7 aulas; objetivos das fichas sem mudança. Precisão: ficha da 13.5 corrigida (CloudEvents 1.0: obrigatórios id, source, type e specversion; `time` é opcional).
- 2026-12-15: **"Para aprofundar" virou a seção narrada "Aprofundando"** (decisão do dono): a aula tem o conteúdo inteiro, primeiro o básico e depois o aprofundamento, tudo narrado; não há mais leitura fora do vídeo nem teto de 6 min. Cada roteiro ganhou a seção "Aprofundando" (partes A1, A2…, os mesmos ponteiros do banco de perguntas), com TELA e NARRAÇÃO; a narração do módulo passou de ≈ 36,1 para ≈ 69,5 min. Nenhuma mídia produzida (fase de conteúdo).
- 2026-12-15: **checagem de fatos com fonte** (método `noc-research`, páginas abertas): GitLab 2017 (13.1), The New York Times 2017 (13.2, inclusive o tópico de uma partição), fim do horário de verão em 2019 (13.3), CloudEvents 1.0 e Fowler 2017 (13.5) confirmados; nenhuma correção; nenhuma pessoa privada citada. URLs nas fichas das aulas.
- 2026-12-15: **ordem da aula Da prática → Aprofundando → Com a IA, e o Com a IA vira demonstração** (decisão do dono, METODOLOGIA §3): em cada aula, o "Com a IA" (antes ≈ 30 s de dicas) passa a ter IA1, o básico feito com a IA, e IA2, o Aprofundando aplicado com a IA, com os erros típicos de antes mantidos em IA2. Narração: 12.161 → 13.575 palavras (Com a IA: 517 → 1.927). Cada banco ganhou 1 pergunta de interpretar a saída da IA. Dependências corrigidas: 13.7 A2 deixou de citar "o erro da seção sete" (o antigo Com a IA); 13.3 (A1, A5) e 13.5 (A1) citavam o Da prática pelo número antigo.

## Peças novas propostas

Nenhuma peça nova. O módulo usa as peças registradas e as variantes da linha de design v1.4:

| Peça ou variante | Onde aparece | Como |
|---|---|---|
| Banco de dados | todas | fonte da verdade em tinta (13.1, 13.6, 13.7) |
| Variante **réplica** (Banco tracejado) | 13.3, 13.6 | job de lote lendo a réplica; réplica de leitura "mesmo modelo, copiado" |
| Fila | 13.2, 13.5 | esteira (fila) e centro da estrela (broker) |
| Variante **log/tópico** (Fila como slots numerados) | 13.2, 13.4, 13.5, 13.6, 13.7 | offsets e ponteiros por leitor (13.2), fluxo sem fim (13.4), último degrau (13.5), CDC (13.6), stream de uma conta (13.7) |
| Variante **worker** (Servidor com engrenagem) | 13.2, 13.3, 13.4, 13.6 | consumidor, mapeador, processador de fluxo |
| Servidor (API) com rótulo "roteador" | 13.6 | servidor na frente que manda leituras e escritas para serviços diferentes (não é a variante Gateway, que estreia na 14.5) |
| Cache · Busca · Processamento em lote · Armazenamento de arquivos · Cliente · Servidor (API) | conforme a aula | papel padrão |

Elementos de cena que **não** são peças (usam cores e padrões já existentes): o **evento**
é o ponto de dado com uma etiqueta de nome (§4.2 do mapa); na 13.5 ele aparece aberto como
**cartão de evento** (papel claro, um campo por linha: id, versão, quando, ids); a **idade da
cópia** (13.1) e o **atraso do consumidor** (13.4) são mostradores pequenos sobre a peça; a
**marca d'água** (13.4) é uma linha vertical tracejada sobre a fileira de slots (P12); os
cartões "peça à IA" e "confira" do bloco "Com a IA" seguem o formato das outras aulas; o **dado derivado** é o
contorno tracejado em cinza; a **transação** é a moldura tracejada em tinta (P20); a
**escada** (P19), o **antes e depois com posições fixas** (P4), o **LOCAL × REMOTO** (P17),
a **fileira de slots numerados** (P12), o **halo de gargalo** (P2) e a **altura do cartão
como custo** (P10) vêm da §4.1 do mapa. A balança da 13.7 e o caminhão da 13.3 já existem
na linha (0.4 e o glifo do Processamento em lote).

## Aplicações de referência

| Aula | Aplicação | Tipo | Como a aula usa |
|---|---|---|---|
| 13.1 | pedido de uma loja online · app de sincronização de arquivos | real | o pedido no banco e as quatro cópias (cache, busca, relatório, tela); a pasta local como cópia derivada da nuvem (LOCAL × REMOTO) |
| 13.2 | e-mails de confirmação de uma loja · placar ao vivo | real | fila para aliviar o checkout; log de lances com replay e gol em dobro evitado pelo consumidor |
| 13.3 | retrospectiva anual de um app de música (Spotify Wrapped) · fechamento mensal de uma loja | real · sim | lote sobre um ano de escutas; consulta agendada na réplica, tabela nova trocada no fim |
| 13.4 | antifraude de cartão · posição do entregador (iFood) | real | janelas e hora do evento; último valor × janela de tempo |
| 13.5 | marketplace: "pedido pago" → estoque, notificação, nota fiscal; "nota emitida" → expedição | real | cadeia síncrona × estrela de eventos; Black Friday como amortecedor |
| 13.6 | página de produto de um marketplace (Mercado Livre) | real | leitura cara com mais de dez tabelas; a escada de CQRS |
| 13.7 | extrato bancário · status do pedido da loja do aluno | real · sim | o saldo como resultado dos lançamentos; a escada do histórico no pedido |

Diferenças em relação a `../APLICACOES-DE-REFERENCIA.md` (o mapa v2 vence): 13.5 usa o
marketplace com nota fiscal em vez do delivery; 13.6 usa a página de produto e a 13.7 fica
com o extrato bancário (antes os dois estavam na 13.6 combinada). Nenhuma marca, logo ou
tela real é desenhada.

## Fontes do especialista (E1)

Vídeos usados no módulo (créditos completos, com timestamps, na ficha de cada aula):
`E1:V04` (CQRS: 13.1, 13.6) · `E1:V03` (ES: 13.1, 13.7) · `E1:V12` (PLACAR:
13.1, 13.2, 13.4, 13.7) · `E1:V21` (EDA: 13.2, 13.5) · `E1:V07` (DUAL: 13.5) ·
`E1:V01` (SAGA: 13.5, leitura de apoio) · `E1:V59` (ponte OBSERVER: 13.5) ·
`E1:V61` (ponte STATE: 13.7) · `E1:V32` (1M: 13.3,
só como contraste).
