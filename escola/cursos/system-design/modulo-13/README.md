# Módulo 13 — Dados derivados: lote, fluxo e eventos

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 3 · Arquiteto |
| Objetivo do módulo | Ao final, o aluno separa a fonte da verdade das cópias derivadas e escolhe como alimentá-las: fila ou log, lote ou fluxo, eventos entre serviços; sobe as escadas de eventos, de CQRS e do histórico só até o degrau que a carga medida pede; e termina todo padrão assíncrono com um consumidor idempotente. |
| Pré-requisito | Módulos 6 (trabalho assíncrono, cache), 7 (idempotência, 7.5), 11 (réplicas) e 12 (condições de corrida, 12.1; dual write e outbox, 12.7) |
| Aulas | 7 (a antiga 13.6 "Event sourcing e CQRS" foi dividida em 13.6 e 13.7, mudança G3) |
| Duração total de narração | ≈ 26,2 min de roteiro (soma das fichas: 613 + 621 + 622 + 621 + 690 + 686 + 734 = 4.587 palavras a ~175 palavras/min), mais as pausas de interação |
| Aplicações de referência | pedido de uma loja e pasta sincronizada (13.1) · e-mails de confirmação e placar ao vivo (13.2) · retrospectiva anual de um app de música e fechamento mensal simulado (13.3) · antifraude de cartão e posição do entregador (13.4) · marketplace com "pedido pago" e "nota emitida" (13.5) · página de produto de um marketplace (13.6) · extrato bancário e status do pedido da loja do aluno (13.7) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | Renato Augusto (vídeos CQRS, ES, EDA, PLACAR, DUAL e pontes OBSERVER e STATE; ids abaixo) · DDIA cap. 10 (lote), cap. 11 (fluxo, eventos, logs) e cap. 12 (dados derivados) · Dean e Ghemawat (2004, MapReduce) · Akidau et al. (2015, *The Dataflow Model*) · documentação do PostgreSQL, Apache Kafka, RabbitMQ, Apache Spark, Apache Flink e EventStoreDB · S3 L04, L05 e insights I1-83, I1-84, I2-16 a I2-21, I2-58 |
| Fio condutor | **a fonte da verdade e as suas cópias.** A 13.1 dá o teste ("se eu apagar, consigo reconstruir?") e **retoma** a regra da 11.2, "decisões leem a fonte, telas leem cópias"; as aulas seguintes são jeitos de produzir cópias (fila, log, lote, fluxo, eventos, modelo de leitura, projeção de eventos). Três escadas atravessam o módulo: eventos (13.5), CQRS (13.6) e histórico (13.7). |
| Projeto-espinha | capacidade nova do módulo: **a linha do tempo do pedido** (transições guardadas, evento por transição na mesma transação, uma projeção e um consumidor idempotente; relatório em lote opcional), no exercício da 13.7, **no papel**; fecha com uma frase de decisão e os eventos por pedido ou o atraso da projeção. Escada completa em `../APLICACOES-DE-REFERENCIA.md` |
| Próximo módulo | 14 · Nuvem, custo e segurança de arquitetura |
| Status | roteiros v0 das 7 aulas prontos (2026-12-04); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [13.1](aula-13.1-dado-original-vs-dado-derivado/roteiro.md) | Dado original vs dado derivado | fonte da verdade × cópias; "se eu apagar, consigo reconstruir?"; decisões leem a fonte; CDC e projeção | ~3,5 min | v0 | não produzida |
| [13.2](aula-13.2-fila-vs-log-de-eventos/roteiro.md) | Fila para aliviar carga vs log de eventos | fila entrega e apaga; log guarda, ordena por partição e deixa reler; grupo de consumidores distribui, não deduplica | ~3,5 min | v0 | não produzida |
| [13.3](aula-13.3-processamento-em-lote/roteiro.md) | Processamento em lote | entrada limitada, saída nova, rodar de novo; mapear, agrupar, reduzir; lote não é fila | ~3,6 min | v0 | não produzida |
| [13.4](aula-13.4-processamento-de-fluxo/roteiro.md) | Processamento de fluxo | entrada sem fim; janelas; hora do evento × hora da chegada; estado e checkpoint | ~3,5 min | v0 | não produzida |
| [13.5](aula-13.5-arquitetura-orientada-a-eventos/roteiro.md) | Arquitetura orientada a eventos | evento no passado; gatilho pela pré-condição; escada de sete degraus; o custo dos eventos | ~3,9 min | v0 | não produzida |
| [13.6](aula-13.6-cqrs-a-escada/roteiro.md) | CQRS: a escada | réplica não é CQRS; modelos separados → tabelas ou visões de leitura → loja de leitura por CDC | ~3,9 min | v0 | não produzida |
| [13.7](aula-13.7-event-sourcing-quando-paga/roteiro.md) | Event sourcing: quando paga | enum → transições com comparar e trocar → evento por transição → event sourcing; versão esperada, snapshot, evento corretivo | ~4,2 min | v0 | não produzida |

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
concorrência otimista (versão esperada) · snapshot · evento corretivo · event store. A
definição de cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: a antiga 13.6 "Event sourcing e CQRS (o verdadeiro)" vira duas aulas, **13.6 "CQRS: a escada"** e **13.7 "Event sourcing: quando paga"** (mudança G3 do mapa v2; decisão #3). São independentes e cada uma tem um vídeo-núcleo do Renato.
- 2026-12-04: a 13.6 usa a voz do Renato no "Da prática": ele mesmo avisa que réplica de leitura não é CQRS. A escada é nossa (decisão #25): o desenho dele (dois serviços, dois bancos, gateway por verbo, CDC) aparece como o **último degrau**, não como a definição.
- 2026-12-04: a 13.5 ensina a **escada de sete degraus**: polling → Observer → despachante de eventos → evento gravado na mesma transação → outbox → broker → log (decisão #26, ampliada com polling e despachante). Broker só quando atravessa processos ou times. O Observer é ensinado como **extensível, não escalável**.
- 2026-12-04: **máquina de estados na 13.7, não na 13.6.** A orientação pedia a máquina de estados (enum → tabela de transições + comparar e trocar → um evento por transição) junto da 13.6; ela foi escrita na 13.7, como os três primeiros degraus da escada do histórico (decisão #27 e #46 do mapa: "tabela de histórico → log de transições → event store"). Motivo: na antiga 13.6 combinada, esse conteúdo pertencia à metade de event sourcing; numa aula de CQRS ele entraria sem ligação com o resto. Se o dono preferir na 13.6, o bloco sai inteiro da seção 2 da 13.7. **O2: a escada da máquina de estados fica na 13.7, aplicada por recomendação (dono avalia)** (revisão de estrutura, 2026-12-04).
- 2026-12-04: event sourcing **só onde dinheiro, passado ou contenção pagam** (decisão #27, confirmada na §2.6 do mapa). O Renato apresenta ES sem "quando não usar"; a 13.7 ensina o custo e a regra, e mantém os exemplos dele (extrato, tarifa estornada), que caem dentro do "onde paga". "Contenção" é dita na narração como "muita gente mexendo na mesma coisa".
- 2026-12-04: a 13.3 (lote) é **lacuna** do Renato (nada dele). Núcleo em DDIA cap. 10 e MapReduce; o vídeo do "zero a um milhão" entra só como contraste (relatório tirado da requisição é trabalho por pedido, não lote). O "Da prática" da 13.3 é marcado na narração como **experiência nossa**.
- 2026-12-04: a 13.4 (fluxo) é parcial: do Renato só vem o consumo do log em tempo real (placar); janelas, hora do evento e checkpoints vêm de DDIA cap. 11 e *The Dataflow Model*.
- 2026-12-04: exemplos de casos reais sensíveis removidos; o curso usa exemplos genéricos (decisão do dono).
- 2026-12-04: números de vídeo refeitos. 13.5: 380 + 420 + 2.500 ms = 3,3 s (a narração diz "mais de três segundos"); 100 mil pedidos × 5 chamadas = meio milhão. 13.7: o extrato foi refeito com números que fecham (0 + 1.000 − 250 − 300 − 150 = 300); o vídeo mistura 1.000 e 10.000 no mesmo exemplo.
- 2026-12-04: a regra "todo padrão assíncrono termina com um consumidor idempotente" aparece em 13.2, 13.4 (efeitos externos), 13.5 e 13.7 (exercício).
- 2026-12-04: "comece mensageria pela fila; log quando precisar de histórico e replay" é marcado como **opinião** na narração da 13.2 (decisão confirmada na §2.6 do mapa: RabbitMQ antes de Kafka; o placar vira o contraste fila × log).
- 2026-12-04: nomes técnicos ficam como se falam (MapReduce, Spark, CQRS, CDC, WAL); números sempre por extenso na NARRAÇÃO e em algarismos na TELA.
- 2026-12-04: **O5, sem Gateway antes do Módulo 14** (aplicada por recomendação (dono avalia)): na 13.6, o último degrau do CQRS mostra um **Servidor (API)** com o rótulo "roteador" na frente dos serviços de leitura e de escrita, no lugar da variante Gateway. A variante Gateway estreia só na 14.5.
- 2026-12-04: **N2, passo do projeto-espinha no papel**: o exercício da 13.7 passa a 30–40 min e é um plano no papel (esquema, regras e decisões); o código é opcional. Mesma regra nos Módulos 11 e 14.
- 2026-12-04: **S3**: a escada de eventos de sete degraus desta lista (polling → Observer → despachante → mesma transação → outbox → broker → log) é a adotada também no `PLANO-DE-ARQUITETURA.md` §2.3.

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
é o ponto de dado com uma etiqueta de nome (§4.2 do mapa); o **dado derivado** é o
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

## Fontes do Renato

Vídeos usados no módulo (créditos completos, com timestamps, na ficha de cada aula):
`8Z8JAtEEan0` (CQRS: 13.1, 13.6) · `jzMghF8n26E` (ES: 13.1, 13.7) · `GwK9hxNS7l4` (PLACAR:
13.1, 13.2, 13.4, 13.7) · `8xFBQc1A4B8` (EDA: 13.2, 13.5) · `voeWcHeYzLI` (DUAL: 13.5) ·
`wfcEM5GNOaE` (SAGA: 13.5, leitura de apoio) · `mv9JxI85Ac8` (ponte OBSERVER: 13.5) ·
`OrCgWzpNszk` (ponte STATE: 13.7) · `9g7twJrXqoY` (1M: 13.3,
só como contraste).
