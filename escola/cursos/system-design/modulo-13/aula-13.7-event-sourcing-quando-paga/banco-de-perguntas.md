# Banco de perguntas — Aula 13.7 — Event sourcing: quando paga

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- estado como resultado dos fatos (o extrato) → §1
- escada: enum → transições + comparar e trocar → evento por transição → event sourcing → §2
- no degrau 3 a coluna vale; no degrau 4 os eventos são a fonte → §2
- stream por entidade; projeção → §2, §5
- concorrência otimista com versão esperada → §3, A2
- snapshot como cache da aplicação → §3, A3
- evento corretivo; o passado não se reescreve → §3
- versão do formato: leitor tolerante, conversão na leitura → §4, A5
- dado pessoal fora dos eventos; *crypto-shredding* é decisão do jurídico → §4
- log de integração ≠ event store → §5
- reconciliação da projeção → §5, A6
- ES e CQRS independentes → aula 13.6 §7

**2. Números e contas**
- saldo = soma dos lançamentos (0 + 1.000 − 250 − 300 − 150 = 300) → §1
- eventos relidos com snapshot a cada S: snapshot + até S − 1 → A3
- versão esperada: lida + 1 → §3, A2
- estado numa data = eventos até o corte → A4

**3. Como fazer**
- tabela de transições, `UPDATE … WHERE status = …`, ler linhas afetadas → A1; aula 12.1 A2
- evento por transição na mesma transação; índice por entidade e data → A1
- event store em tabela com `PRIMARY KEY (conta_id, versao)`; tratar 23505 como conflito → A2
- consultar o estado numa data (com o fuso no corte) → A4; aula 13.3 A2
- conversão na leitura → A5
- reconciliar com `EXCEPT` nos dois sentidos → A6
- testar a corrida → aula 12.1 A4; aula 7.5 A4

**4. Julgamento**
- ES só onde dinheiro, passado ou contenção pagam → §4
- a maioria para no degrau 3 → §2, §4
- subir ao 4 quando o estado precisa nascer dos fatos, não por "junções" → §5
- decisões leem os eventos com versão esperada, não a projeção → §5
- snapshots descartados quando a regra muda → A3

**5. Crenças erradas (e o que as refuta)**
- "ler os eventos antes de decidir já protege" → refuta: sem versão esperada, os dois Pix passam (§3)
- "snapshot é a verdade / é configuração do banco" → refuta: é cache feito pela aplicação (§3)
- "replay reescreve o passado" → refuta: evento corretivo ou projeção reconstruída (§3)
- "qualquer log é um event store" → refuta: precisa ler por stream e gravar com versão esperada (§5)
- "a tabela de histórico não escala por causa das junções" → refuta: indexada por pedido e data é barata (§5)
- "para corrigir, UPDATE no evento antigo" → refuta: corrige-se com evento novo (§7)
- "event sourcing para ter histórico de qualquer cadastro" → refuta: degrau 3 dá a linha do tempo por menos (§4)
- "versão = max + 1 na hora de gravar" → refuta: o segundo Pix grava sem conflito (A2)

**6. Casos reais**
- extrato bancário: saldo como reflexo dos lançamentos → §1
- "Pix infinito" lendo a projeção → §5
- tarifa considerada indevida um ano depois, devolvida com eventos corretivos → §5
- (caso datado público: nenhum nesta revisão; ver Revisão)

**7. Ligações**
- vem de: 7.5 (idempotência, livro de lançamentos), 12.1 (corrida, escrita condicional, 23505), 13.1 (projeção, dado pessoal nas cópias), 13.2 (log, replay), 13.3 (fuso no corte), 13.5 (evento, versão do formato, fora de ordem), 13.6 (projeção, CQRS independente)
- vai para: 14.4 (inventário de cópias por categoria de dado); projeto-espinha (linha do tempo do pedido)
- confunde-se com: tabela de histórico/auditoria (degrau 3) × event sourcing (degrau 4); log de integração × event store

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar a diferença entre o degrau três (coluna vale, evento ao lado) e o quatro (eventos são a fonte).
- **O2** escrever ou revisar a escrita condicional e o evento por transição na mesma transação.
- **O3** explicar e aplicar a concorrência otimista com versão esperada, inclusive em SQL.
- **O4** calcular o efeito do snapshot e consultar o estado numa data.
- **O5** corrigir o passado sem reescrevê-lo (evento corretivo, projeção reconstruída, conversão na leitura).
- **O6** decidir se uma parte do sistema justifica event sourcing pelo critério dinheiro / passado / contenção.
- **O7** reconciliar uma projeção e criticar código de event sourcing gerado pela IA.

## Banco de perguntas

Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · diferenciar · → §2**
Qual a diferença entre o degrau três e o quatro? Num deles, se a coluna `status` e o último evento discordarem, quem vale?
- *Gabarito:* no degrau três, a coluna é a fonte da verdade e o evento é a linha do tempo gravada ao lado: se discordam, vale a coluna (e há um defeito a investigar). No quatro, os eventos são a fonte e o estado é calculado deles: não existe coluna que vale.
- *Erro típico:* "nos dois, vale o evento mais recente". No degrau três, o evento é registro, não fonte.

**P2 · O2 · interpretar · → A1; aula 12.1 A2**
O `psql` responde `UPDATE 0` para `UPDATE pedidos SET status = 'enviado' WHERE id = 88 AND status = 'pago'`. O que isso significa e o que o código faz com o `INSERT` do evento?
- *Gabarito:* nenhuma linha mudou: o pedido 88 não estava "pago" (outro processo mudou antes, ou ele está noutro status). O código não grava o evento: desfaz a transação e responde que a transição não é possível a partir do status atual.
- *Erro típico:* tratar `UPDATE 0` como sucesso e gravar o evento. A linha do tempo passaria a ter uma transição que não aconteceu.

**P3 · O2 · decidir · → A1, §2**
O código grava o evento "pedido enviado" numa transação e muda o status em outra, logo depois. O que pode dar errado e qual a correção?
- *Gabarito:* se a segunda falhar, o evento diz "enviado" e o status continua "pago": a linha do tempo mente. As duas gravações vão na mesma transação, com o evento condicionado ao `UPDATE` ter mudado uma linha.
- *Erro típico:* "gravar o evento por último resolve". Muda a ordem, mas mantém a janela entre as duas.

**P4 · O3 · explicar · → §3**
Explique por que ler os eventos antes de decidir um saque não basta para impedir dois saques que juntos estouram o saldo.
- *Gabarito:* os dois leem o mesmo saldo ao mesmo tempo e os dois decidem "há saldo". Sem uma condição na gravação, os dois acrescentam o evento. A versão esperada faz a segunda gravação falhar ("a conta já está na versão seguinte"), obrigando a reler e decidir de novo.
- *Erro típico:* "basta ler os eventos mais recentes". Mais recentes no instante da leitura, não da gravação.

**P5 · O3 · interpretar · → A2**
A tabela `eventos_conta` tem `PRIMARY KEY (conta_id, versao)`. Um saque leu a conta 9 até a versão 41 e tenta gravar a versão 42; o banco responde erro `23505`. O que aconteceu e o que a aplicação faz?
- *Gabarito:* outro evento gravou a versão 42 da conta 9 antes: conflito de versão esperada. A aplicação relê os eventos (agora até 42 ou mais), recalcula o saldo e decide de novo: grava 43 se ainda houver saldo, recusa se não.
- *Erro típico:* tratar 23505 como erro de sistema e devolver 500 ao cliente. É o mecanismo funcionando.

**P6 · O3 · refutar · → A2, §7**
A IA escreveu: `INSERT INTO eventos_conta (conta_id, versao, …) SELECT 9, max(versao) + 1, … FROM eventos_conta WHERE conta_id = 9`. "Assim a versão nunca conflita." Responda.
- *Gabarito:* justamente: nunca conflita, então não protege. O segundo saque, que decidiu sobre um saldo velho, calcula a versão na hora de gravar e passa. A versão gravada tem de ser a lida + 1.
- *Erro típico:* aceitar porque "não dá erro". O conflito é o que impede o saque duplo.

**P7 · O4 · calcular · → A3**
Uma conta tem 8.730 eventos e o sistema grava snapshot a cada 1.000. Quantos eventos se leem para calcular o saldo, com e sem snapshot?
- *Gabarito:* sem: 8.730. Com: o snapshot do evento 8.000 e mais 730 eventos.
- *Erro típico:* responder 1.000 (o intervalo). Lê-se só o que vem depois do último snapshot.

**P8 · O4 · decidir · → A3**
A regra de cálculo do saldo mudou (uma tarifa passou a ser contada diferente). O que acontece com os snapshots já gravados?
- *Gabarito:* são descartados: eram cache calculado com a regra antiga. O saldo é recalculado a partir dos eventos, com a regra nova, e novos snapshots são gravados.
- *Erro típico:* manter os snapshots "porque são a foto oficial". Snapshot é cache, nunca verdade.

**P9 · O4 · achar · → A4**
O jurídico pergunta qual era o saldo da conta 123 no fim do dia 31/03/2026. Onde e como você encontra?
- *Gabarito:* nos eventos da conta: soma dos valores dos eventos com `quando` anterior a 01/04/2026 00:00 no fuso de São Paulo (o corte escrito com o fuso).
- *Erro típico:* consultar a coluna/projeção de saldo atual. Ela mostra hoje, não 31/03.

**P10 · O5 · decidir · → §3**
Descobriu-se que, por um ano, uma tarifa de R$ 4,90 foi cobrada de clientes isentos. Como corrigir?
- *Gabarito:* achar cada evento de tarifa indevida (relendo os eventos) e acrescentar, para cada um, um evento corretivo "tarifa estornada +4,90". Nenhum evento antigo muda. O extrato mostra a cobrança e o estorno.
- *Erro típico:* apagar os eventos de tarifa. Some a prova do que aconteceu e o saldo passado deixa de bater.

**P11 · O5 · decidir · → §4, A5**
Os eventos de saque guardaram, até março, o valor em reais (`10.50`); de abril em diante, em centavos (`1050`). Como as projeções leem os dois sem errar?
- *Gabarito:* conversão na leitura: a função que lê os eventos transforma os da versão antiga no formato novo (reais × 100) antes de entregar à projeção. Os eventos guardados não são reescritos.
- *Erro típico:* um `UPDATE` em massa nos eventos antigos. Reescreve o passado.

**P12 · O6 · decidir · → §4**
Para cada caso, event sourcing ou degrau três: (a) carteira de créditos que o cliente usa para pagar; (b) cadastro de endereços do cliente; (c) agenda de salas disputada por dezenas de pessoas, com necessidade de saber quem reservou o quê e em que ordem.
- *Gabarito:* (a) event sourcing: dinheiro. (b) degrau três: um evento por mudança dá o histórico; não há dinheiro nem disputa. (c) candidato a event sourcing: muita gente mexendo na mesma coisa e a ordem importa (contenção).
- *Erro típico:* ES em (b) "para ter histórico". O histórico vem do degrau três por muito menos.

**P13 · O6 · refutar · → §5**
"Precisamos de event sourcing no pedido porque a tabela de histórico não aguenta as junções." Responda.
- *Gabarito:* a tabela do degrau três, só de inserções e indexada por pedido e data, é barata. O motivo para o degrau quatro é o estado precisar nascer dos fatos, não desempenho de junção.
- *Erro típico:* aceitar o argumento de desempenho. Troca um problema de índice por uma mudança de arquitetura.

**P14 · O7 · interpretar · → A6**
Na reconciliação: `nova EXCEPT no_ar` devolve 3 linhas; `no_ar EXCEPT nova` devolve as mesmas 3 contas com saldos diferentes. As duas foram comparadas até a mesma versão. O que isso diz?
- *Gabarito:* as duas projeções discordam no saldo de 3 contas: é defeito, não detalhe (por exemplo, um evento que o consumidor pulou ou uma regra aplicada diferente). Investigar os eventos dessas 3 contas.
- *Erro típico:* atribuir ao atraso da projeção. Comparadas até a mesma versão, atraso não explica.

**P15 · O7 · decidir · → §5**
A tela de Pix lê o saldo da projeção (que atrasa até 2 s) e, se houver saldo, grava o evento. Onde está o furo?
- *Gabarito:* a decisão lê uma cópia atrasada: em 2 s o cliente faz vários Pix sobre o mesmo saldo ("Pix infinito"). A decisão lê os eventos da conta e grava com versão esperada; a projeção serve para mostrar.
- *Erro típico:* "2 s é pouco". É tempo de sobra para repetir o Pix.

**P16 · O1 · refutar · → §5**
"Já temos Kafka com os eventos de conta, então já temos um event store." Responda.
- *Gabarito:* um event store precisa ler os eventos de uma conta específica e gravar com versão esperada. Um log de integração particionado não oferece nenhum dos dois de forma direta: ler uma conta exigiria varrer a partição, e a gravação não confere versão.
- *Erro típico:* tratar "guarda eventos em ordem" como suficiente.

**P17 · O7 · interpretar · → §7, A2, §3**
A IA grava os eventos com `INSERT INTO eventos (conta, versao, …) VALUES (:conta, (SELECT max(versao) + 1 FROM eventos WHERE conta = :conta), …)` e propõe corrigir uma tarifa indevida com `UPDATE eventos SET valor = 0 WHERE id = :id`. O que acontece com dois Pix simultâneos que leram a versão 7? E qual é a correção da tarifa?
- *Gabarito:* os dois Pix gravam, um como versão 8 e o outro como 9, sem conflito, e o segundo decidiu sobre um saldo que já não existia; a versão gravada tem de ser a lida mais um (8), e a chave primária (conta, versão) recusa o segundo, que relê e decide de novo (A2). A tarifa não se corrige editando o passado: acrescenta-se o evento "tarifa estornada" (§3). Revisar o código gerado é o passo da §7.
- *Erro típico:* achar que o `max(versao) + 1` "já é a versão esperada". Ele é calculado na gravação, não a partir do que foi lido.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P16 · O2: P2, P3 · O3: P4, P5, P6 · O4: P7, P8, P9 · O5: P10, P11 · O6: P12, P13 · O7: P14, P15, P17.
- **Toda pergunta aponta seção que existe e ensina aquilo:** SQL dos degraus 2 e 3 em A1 (com 12.1 A2); chave primária e 23505 em A2 (com 12.1 A2); snapshot em A3; estado numa data em A4 (fuso na 13.3 A2); conversão em A5; `EXCEPT` em A6.
- **Exercício:** itens 1 e 2 apontam para A1; o teste do item 6 aponta para 12.1 A4 e 7.5 A4 (aulas anteriores).
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P4) · calcular 1 (P7) · achar 1 (P9) · diferenciar 1 (P1) · decidir 6 (P3, P8, P10, P11, P12, P15) · refutar 3 (P6, P13, P16) · interpretar 4 (P2, P5, P14, P17). **Total: 17.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O7 e 16 perguntas. "Para aprofundar" novo: A1 (degraus dois e três do pedido em SQL), A2 (versão esperada com `PRIMARY KEY (conta_id, versao)` e o erro do `max + 1`), A3 (conta do snapshot), A4 (estado numa data), A5 (conversão na leitura com exemplo), A6 (reconciliação com `EXCEPT` nos dois sentidos). Exercício passa a apontar para A1, 12.1 A4 e 7.5 A4. Glossário: código 23505. Teste com ponteiros. Narração inalterada (920 palavras). Nenhum erro de precisão encontrado.
- **Lacunas que ficaram:** nenhum caso real datado e público de event sourcing em produção (o banco segue como exemplo genérico, por decisão do dono sobre casos sensíveis). O *crypto-shredding* continua só citado, com a decisão no jurídico.
- **2026-12-15 (decisão do dono):** "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2… (os ponteiros `→ An` continuam valendo); sem teto de tempo. Narração: 1759 palavras, 839 delas na seção nova.
- **2026-12-15 (Com a IA vira demonstração):** a ordem passou a ser Da prática → Aprofundando → Com a IA; a §7 "Com a IA" agora tem IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da versão anterior mantidos. P17 acrescentada (interpretar a saída da IA, → §7, A2, §3); total 17. Ponteiros `→ §7` existentes continuam válidos. Dependência corrigida: a A2 citava "o erro clássico, o da seção sete" (o Com a IA, que agora vem depois); a A2 já explica o erro sozinha, e a frase virou "o erro clássico, que aparece muito em código escrito às pressas". Narração: 1.950 palavras (254 no Com a IA, antes 67).
