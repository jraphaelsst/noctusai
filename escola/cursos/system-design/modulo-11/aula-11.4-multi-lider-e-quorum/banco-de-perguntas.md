# Banco de perguntas — Aula 11.4 — Multi-líder e sem líder (quórum)

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("reconhecer quando cada modelo aparece") e com a ficha do módulo 11.

**1. Conceitos**
- multi-líder: onde aparece (regiões, sem rede, edição colaborativa) → §2
- conflito; o último vence; guardar as duas; CRDT; transformação operacional → §2, A4
- mandar as escritas de um registro sempre ao mesmo líder → §2
- sem líder; artigo do Dynamo (2007) × DynamoDB de hoje (líder por partição) → §3
- fator de replicação, W, R, R + W > RF → §3, A1
- reparo na leitura; anti-entropia → §3, A2
- ONE / QUORUM / ALL; LOCAL_QUORUM → §4, A2
- o que o quórum não garante; linearizabilidade (nomeada) → §5
- escrita condicional com consenso → §5, A2
- quórum frouxo → A1

**2. Números e contas**
- maioria = ⌊RF/2⌋ + 1; nós fora sem travar = RF − W (escrita), RF − R (leitura) → A1
- RF par não aguenta mais quedas que o ímpar anterior → A1
- relógios que discordam por s ms ordenam errado escritas mais próximas que s → A3

**3. Como fazer**
- montar a tabela de W, R e tolerância → A1
- Cassandra: fator por espaço de chaves, `CONSISTENCY`, `LOCAL_QUORUM`, `nodetool repair`, `IF` → A2
- DynamoDB `ConsistentRead`, MongoDB `writeConcern`/`readConcern`, níveis do Cosmos DB → A4
- contador CRDT: um contador por aparelho, juntar pelo maior, somar → A4

**4. Julgamento**
- só use multi-líder se precisa → §2
- nível por operação (histórico de chat ONE, resto QUORUM) → §4
- saldo e estoque: líder com transação ou escrita condicional → §5
- fator 3 (não 10) como referência → §6

**5. Crenças erradas (e o que as refuta)**
- "QUORUM = comporta-se como uma máquina só" → refuta: o último vence pelo relógio; escrita falha que ficou num nó (§5, A3)
- "ler, somar e gravar o saldo com QUORUM é seguro" → refuta: duas somas simultâneas, uma some (§8, A3)
- "DynamoDB é sem líder como o artigo do Dynamo" → refuta: líder por partição (§3)
- "ajustar consistência é raro" → refuta: DynamoDB, MongoDB, Cosmos DB também deixam (§6, A4)
- "o último vence é justo porque fica com o mais recente" → refuta: o "mais recente" é o do relógio, que pode estar errado (A3)
- "RF = 4 aguenta mais quedas que RF = 3" → refuta: em QUORUM, os dois aguentam 1 (A1)

**6. Casos reais**
- editor de documentos sem rede (modelo mental) → §2
- Discord: mensagens por anos num banco sem líder, depois outro da mesma família (2023), pelo blog público → §6

**7. Ligações**
- vem de: 11.2 (réplicas, leitura de decisão), 11.3 (síncrona, quórum de réplicas), 3.3 §3 (os dois Pix ao mesmo tempo), 7.2 (falhas)
- vai para: 11.5 e 11.6 (o anel de nós), módulo 12 (linearizabilidade, consenso, relógios)
- confunde-se com: o "quórum" de réplicas síncronas da 11.3 (`ANY n`) × o quórum de leitura e escrita; DynamoDB × artigo do Dynamo

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar onde multi-líder e sem líder aparecem e o preço de cada um.
- **O2** diferenciar as saídas de conflito, e reparo na leitura de anti-entropia.
- **O3** calcular a maioria, a condição R + W > RF e quantos nós podem cair.
- **O4** decidir o nível de consistência por operação e quando sair do quórum para um líder ou escrita condicional.
- **O5** encontrar a configuração equivalente no Cassandra, DynamoDB e MongoDB.
- **O6** criticar propostas (de colegas ou da IA) que tratam quórum como garantia de máquina só.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Formato: **nº · objetivo · tipo · ponteiro**. O teste da aula (no roteiro) tem 3 perguntas próprias, com ponteiros.

**P1 · O1 · explicar · → §1, §2**
Explique por que um app de inspeção de obras, usado em canteiros sem sinal, acaba sendo multi-líder, e que regra prática evita boa parte dos conflitos.
- *Gabarito:* cada tablet precisa aceitar escritas sem falar com nenhuma primária e sincroniza quando a rede volta: cada um vira um pequeno líder. Regra: mandar as escritas de um mesmo registro sempre ao mesmo líder (por exemplo, cada inspeção só é editada pelo tablet do inspetor responsável), para o conflito nem nascer.
- *Erro típico:* "usa uma primária na nuvem e pronto". Sem rede, não há primária alcançável.

**P2 · O2 · diferenciar · → §2**
Para cada caso, escolha a saída de conflito e justifique: (a) a cor de destaque de um quadro, editada em dois aparelhos; (b) o texto de um contrato editado por duas pessoas sem rede; (c) o número de curtidas de uma foto.
- *Gabarito:* (a) o último vence: perder uma das duas cores é aceitável. (b) guardar as duas versões e deixar a pessoa escolher, ou juntar com técnica de texto (CRDT ou transformação operacional): perder um parágrafo de contrato não é aceitável. (c) CRDT de contador: os incrementos se somam sem conflito.
- *Erro típico:* usar "o último vence" em tudo por ser simples. Ele apaga uma edição sem aviso.

**P3 · O3 · calcular · → A1**
Com RF = 5, qual é a maioria? Escrevendo com W = 3 e lendo com R = 2, a leitura cruza com a escrita? Quantos nós podem estar fora sem travar a escrita? E a leitura?
- *Gabarito:* maioria = ⌊5/2⌋ + 1 = **3**. R + W = 5, que **não** é maior que 5: não garante o cruzamento. Escrita aguenta 5 − 3 = **2** nós fora; leitura, 5 − 2 = **3**.
- *Erro típico:* aceitar R + W = RF como suficiente. A condição é maior que, não maior ou igual.

**P4 · O3 · calcular · → A1**
Um time quer passar de RF = 3 para RF = 4 "para aguentar mais quedas" com QUORUM. Ganha alguma queda a mais? E com RF = 5?
- *Gabarito:* RF = 4: maioria = 3, aguenta 4 − 3 = **1** nó fora, igual a RF = 3. Paga mais uma cópia e não ganha tolerância. RF = 5: maioria = 3, aguenta **2**.
- *Erro típico:* achar que cada nó a mais é uma queda a mais. Com fator par, o arredondamento da maioria come o ganho.

**P5 · O2 · diferenciar · → §3, A2**
Qual a diferença entre reparo na leitura e anti-entropia? Que dado fica velho para sempre se só existir o primeiro?
- *Gabarito:* reparo na leitura: quem lê de várias cópias nota a versão velha e grava a nova nela — só acontece com o que é lido. Anti-entropia: um processo de fundo compara as cópias e copia o que falta (no Cassandra, `nodetool repair`). Só com o reparo na leitura, o dado que ninguém lê fica velho numa cópia indefinidamente.
- *Erro típico:* "os dois fazem a mesma coisa". Um depende de alguém ler; o outro roda sozinho.

**P6 · O4 · decidir · → §4, §5**
Num banco sem líder com RF = 3, escolha o nível para: (a) carregar o histórico antigo de uma conversa; (b) registrar uma mensagem enviada, sem perdê-la se um nó cair; (c) reservar a última poltrona de um voo.
- *Gabarito:* (a) ONE: rápido, aguenta dois nós fora, e uma mensagem velha não faz mal. (b) QUORUM na escrita (e QUORUM nas leituras que precisam vê-la). (c) nenhum nível resolve sozinho: duas reservas simultâneas podem passar; precisa de escrita condicional (`IF` vaga livre) ou de um líder com transação.
- *Erro típico:* escolher ALL para (c). ALL torna a leitura forte, mas duas escritas simultâneas continuam se resolvendo pelo relógio.

**P7 · O4 · interpretar · → A3**
O nó A tem o relógio 50 ms adiantado em relação ao nó B. O cliente 1 grava "preço = 90" no nó B; 20 ms depois (hora real), o cliente 2 grava "preço = 85" no nó A. Com "o último vence", qual preço fica? E se o adiantado fosse o B?
- *Gabarito:* o nó A carimba a escrita do cliente 2 com +50 ms; ela já era a mais nova (20 ms depois) e fica ainda mais "nova": fica **85**, o certo. Se o adiantado fosse o B, a escrita do cliente 1 (a mais velha) ganharia 50 ms no carimbo e passaria à frente da outra (que só tinha 20 ms de vantagem): ficaria **90**, a errada.
- *Erro típico:* responder sempre "fica o último gravado". O último pelo carimbo nem sempre é o último de verdade.

**P8 · O5 · achar · → A2**
Num Cassandra com dois data centers, a leitura do app de São Paulo está lenta porque o QUORUM espera nós de Frankfurt. Que nível você procura na documentação, e o que ele muda?
- *Gabarito:* `LOCAL_QUORUM`: exige a maioria das cópias só do data center local, sem esperar a viagem até o outro. A consistência entre os dois data centers fica mais fraca.
- *Erro típico:* trocar para ONE. Resolve a latência, mas abre mão da maioria até no data center local.

**P9 · O5 · achar · → A4**
Como você pede uma leitura fortemente consistente no DynamoDB, e qual o custo dela?
- *Gabarito:* com `ConsistentRead=true` na leitura. Ela consome o dobro da capacidade de leitura de uma leitura eventualmente consistente (o padrão).
- *Erro típico:* "o DynamoDB é sempre eventual, não dá". Dá, por operação, pagando mais.

**P10 · O6 · refutar · → §5, §8, A3**
A IA propõe: "use QUORUM na leitura e na escrita; depois leia o estoque, subtraia 1 e grave. Como R + W > RF, fica consistente". Responda.
- *Gabarito:* R + W > RF faz a leitura cruzar com a última escrita confirmada, mas não serializa duas escritas simultâneas: dois clientes leem 1, os dois gravam 0, e um item é vendido duas vezes. Estoque pede escrita condicional (`UPDATE … IF estoque = 1`) ou um líder com transação.
- *Erro típico:* aceitar porque a conta do quórum está certa. A conta está certa; a conclusão, não.

**P11 · O6 · refutar · → §3**
Um colega diz: "o DynamoDB é sem líder, igual ao artigo do Dynamo de 2007, então vale tudo o que a aula disse sobre quórum". Responda.
- *Gabarito:* o nome engana: o DynamoDB, o serviço de nuvem de hoje, usa um líder por partição. O modelo sem líder com quórum é o do artigo do Dynamo e de bancos inspirados nele, como o Cassandra.
- *Erro típico:* concordar pelo nome. Nome parecido não é desenho igual.

**P12 · O2 · explicar · → A4**
Um contador de "salvos" funciona em celular e tablet sem rede. O celular registrou {celular: 6, tablet: 2}; o tablet registrou {celular: 4, tablet: 5}. Junte as duas cópias e explique por que nenhum incremento se perde.
- *Gabarito:* juntando pelo maior de cada aparelho: {celular: 6, tablet: 5}, total **11**. Cada aparelho só aumenta o próprio contador, então o maior valor de cada um já contém todos os incrementos dele; a ordem da sincronização não importa.
- *Erro típico:* somar tudo (6 + 2 + 4 + 5 = 17). Isso conta os mesmos incrementos duas vezes.

**P13 · O4 · decidir · → A4**
Por que um CRDT serve para o contador de curtidas e não serve para a regra "o saldo nunca fica negativo"?
- *Gabarito:* o CRDT junta cópias sem ninguém recusar nada: todas as operações são aceitas e somadas. A regra do saldo exige que alguém diga **não** a uma operação, enxergando todas as outras; isso pede um líder com transação ou uma escrita condicional.
- *Erro típico:* "o CRDT resolve qualquer conflito". Resolve juntando; não resolve recusando.

**P14 · O1 · interpretar · → §5; aula 7.5**
Com RF = 3 e W = 2, uma escrita recebeu confirmação de um nó só, e o cliente recebeu "falhou". Minutos depois, uma leitura com R = 1 devolve o valor novo. Como isso é possível, e o que o cliente deveria assumir sobre uma escrita "falhou" nesse tipo de banco?
- *Gabarito:* o nó que recebeu gravou o valor e não desfaz; a escrita "falhou" só no quórum. A leitura com R = 1 caiu justamente nele (ou o valor se espalhou por reparo). "Falhou" quer dizer "não sei se ficou", não "não aconteceu": a escrita deve ser idempotente para poder ser repetida com segurança.
- *Erro típico:* "falhou é falhou, o banco desfaz". Bancos sem líder não desfazem a escrita parcial.

**P15 · O6 · interpretar · → §8, A1, A2**
Para o estoque, num banco sem líder com fator de replicação 3, a IA propôs: "escrita ONE e leitura ONE: é rápido e consistente, porque o dado chega a todos os nós em milissegundos". E, para reservar uma unidade: `SELECT qtd FROM produtos WHERE id = 5;` (10) seguido de `UPDATE produtos SET qtd = 9 WHERE id = 5;`. Corrija as duas partes.
- *Gabarito:* ONE + ONE: R + W = 2, que não é maior que 3; a leitura pode não cruzar com a última escrita, e "chega em milissegundos" é o caso comum, não uma garantia (A1). A reserva lê, calcula e grava: duas reservas ao mesmo tempo leem 10, as duas gravam 9 e uma some. Use a escrita condicional: `UPDATE produtos SET qtd = 9 WHERE id = 5 IF qtd = 10;` (A2), ou um líder com transação.
- *Erro típico:* trocar só para QUORUM e achar que a reserva ficou certa. QUORUM não impede duas escritas ao mesmo tempo.

### Conferência nos dois sentidos (2026-12-15)

- Toda pergunta aponta seção existente desta aula (§1–§8, A1–A4) ou a aula 7.5 (anterior); nenhuma aponta aula posterior.
- Objetivos cobertos: O1 (P1, P14), O2 (P2, P5, P12), O3 (P3, P4), O4 (P6, P7, P13), O5 (P8, P9), O6 (P10, P11, P15).
- Tipos: explicar (P1, P12), calcular (P3, P4), achar (P8, P9), diferenciar (P2, P5), decidir (P6, P13), refutar (P10, P11), interpretar (P7, P14, P15).
- Exercício: o passo 1 (tabela para RF 3 e 5) tem as fórmulas em A1, com a linha de RF 3 de exemplo; o passo 3 (simulação do último vence) tem o raciocínio em A3.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 14 perguntas. A aula ganhou as partes A1 (maioria, R + W > RF, nós fora; RF par; quórum frouxo), A2 (Cassandra: fator por espaço de chaves, `CONSISTENCY`, `LOCAL_QUORUM`/`EACH_QUORUM`, `nodetool repair`, escrita condicional com `IF`), A3 (o último vence com relógios que discordam; ler-somar-gravar ligado aos dois Pix da aula 3.3 §3) e A4 (DynamoDB `ConsistentRead`, MongoDB `writeConcern`/`readConcern`, Cosmos DB; um contador CRDT à mão). Glossário: escrita condicional, LOCAL_QUORUM. Teste com ponteiros. Narração sem mudança (893 palavras). Nenhum erro de precisão encontrado no conteúdo existente.
- **2026-12-15 (Aprofundando narrado, decisão do dono):** a antiga leitura "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (TELA + NARRAÇÃO, partes A1, A2… com os mesmos números); sem teto de tempo. Os ponteiros `→ An` continuam válidos; nenhuma pergunta mudou.
- **Lacunas que ficaram:** nenhuma de conteúdo. A P14 apoia-se também na aula 7.5 (idempotência), apontada no ponteiro.
- 2026-12-15 — checagem de fatos: 2 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados) — Discord no Cassandra e depois no ScyllaDB; líder por partição no DynamoDB
- **2026-12-15 (ordem nova; Com a IA como demonstração, decisão do dono):** a seção Com a IA (§8) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os erros típicos antigos continuam nela. Nova pergunta P15 (interpretar a saída da IA no nível aprofundado). Banco com 15 perguntas; os ponteiros antigos para a seção Com a IA continuam válidos.
