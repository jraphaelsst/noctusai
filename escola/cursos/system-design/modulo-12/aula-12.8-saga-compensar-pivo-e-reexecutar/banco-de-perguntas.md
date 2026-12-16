# Banco de perguntas — Aula 12.8 — Saga: compensar, pivô e reexecutar

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("coordenar uma operação que atravessa serviços com passos compensáveis, um pivô o mais tarde possível e passos reexecutáveis, desenhando a corrida entre o prazo da reserva e o pagamento") e com a decisão "os dois + regra" da ficha.

**1. Conceitos**
- saga: sequência de transações locais com compensações → §1
- compensar ≠ desfazer: operação nova, visível, idempotente → §2
- a saga não tem o "I"; estado pendente explícito → §2, A5
- compensável, pivô, reexecutável; fila manual → §3
- reserva com prazo; confirmação condicional; estorno automático → §3, A3
- orquestração × coreografia; síncrono × assíncrono (dois eixos) → §4, A4
- saga na requisição com estado gravado × orquestrador durável → §4, A1
- 2PC e o bloqueio dos participantes em dúvida → §5

**2. Números e contas**
- soma das esperas com espera crescente (dobro da última − primeira) → A2 · aula 7.4 §3
- prazo da reserva × tempo até o pagamento; cauda (p99) → §3, A3
- prazo para considerar uma saga presa → A1

**3. Como fazer**
- tabela de passos (`saga_passos`), gravar antes e depois de cada chamada → A1
- rotina que encontra sagas presas e as retoma → A1
- chave de idempotência = id do pedido na chamada ao pagamento → §8 · aula 7.5 §3
- confirmação condicional "vendido se a reserva ainda for deste pedido" → §3 · aula 12.1 §4
- máquina de estados com escrita condicional → A5
- classificar os passos de um fluxo e posicionar o pivô → §3, exercício

**4. Julgamento**
- falha de negócio antes do pivô; depois, só passos que cedo ou tarde dão certo → §3
- pivô o mais tarde possível → §3
- compensar melhor: "tentar outro cartão" em vez de cancelar → §2
- regra: cabe numa requisição → código com estado gravado; pode durar mais → orquestrador durável → §4
- coreografia com poucos passos; orquestração com compensações (opinião) → A4
- erro permanente vai direto para a fila manual; transitório gasta tentativas → A2

**5. Crenças erradas (e o que as refuta)**
- "se algo falhar, desfaz tudo" → depois do pivô não se desfaz → §3, §6
- "compensar é apagar a linha" → é operação nova (estorno) → §2, §8
- "nota fiscal falhou → cancela a venda" → reexecuta, fila manual → §3, §8
- "orquestração é síncrona" → dois eixos → §4
- "o orquestrador é ponto único de falha" → motores duráveis gravam e retomam → §4, A4
- "com orquestrador durável não preciso de idempotência" → o passo pode rodar duas vezes → §4
- "a reserva com prazo resolve a corrida" → o Pix pode chegar no minuto 11 → §3
- "2PC é o jeito certo" → participantes em dúvida seguram as travas → §5
- "a compensação sempre dá certo" → ela também é reexecutável → A1

**6. Casos reais**
- checkout de e-commerce (genérico): pedido → estoque → pagamento → nota → aviso → §1, §3
- NF-e autorizada pela SEFAZ do estado (Portal da NF-e) → §3
- pergunta de entrevista "e se a nota falhar?" → §6
- Temporal e AWS Step Functions como exemplos de orquestrador durável → A4

**7. Ligações**
- vem de: 12.6 (o tudo ou nada acaba entre bancos), 12.7 (outbox entre passos), 7.4 (retry e espera crescente), 7.5 (idempotência), 12.1 (escrita condicional), 12.3 (processo que cai; p99) → §1, §3, §4, A2, A3
- vai para: 12.9 (o exercício do projeto-espinha pratica a saga) → §9; 15.5 fecha a escada da saga (ficha do módulo)
- confunde-se com: 2PC; rollback; orquestração × síncrono → §4, §5

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar por que a transação não atravessa serviços e por que compensar não é desfazer;
- **O2** classificar os passos de um fluxo em compensável, pivô e reexecutável, e pôr o pivô o mais tarde possível;
- **O3** decidir o que acontece quando o pagamento chega depois do prazo da reserva;
- **O4** diferenciar orquestração × coreografia e síncrono × assíncrono;
- **O5** decidir onde mora o estado da saga e justificar a idempotência de passos e compensações;
- **O6** calcular o tempo das tentativas até a fila manual e interpretar a tabela de passos;
- **O7** criticar "desfaz tudo", "compensa apagando" e o 2PC.

## Banco de perguntas

Tipos cobertos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**P1 · O1 · explicar · → §1, §2**
Uma plataforma de cursos vende uma matrícula: cria a matrícula (serviço A, banco A), debita os créditos do aluno (serviço B, banco B) e libera a aula (serviço C). O débito falhou. Explique por que não existe um "rollback" que desfaça a matrícula, e o que a saga faz no lugar.
- *Gabarito:* a matrícula já confirmou no banco A; cada serviço tem o próprio banco, e nenhuma transação atravessa os dois. A saga roda uma **compensação**: uma operação nova e registrada no serviço A ("matrícula cancelada" ou "aguardando pagamento"), não um apagar.
- *Erro típico:* "basta deletar a linha da matrícula". Apagar some com o histórico e pode atropelar quem já leu o estado do meio.

**P2 · O1 · diferenciar · → §2**
Qual a diferença entre desfazer (rollback) e compensar? Dê um exemplo de compensação num pagamento.
- *Gabarito:* o rollback acontece dentro de uma transação que ainda não confirmou: é como se nada tivesse acontecido, e ninguém viu. A compensação acontece depois que o passo confirmou: é uma operação nova, visível, com registro próprio. No pagamento, a compensação é o **estorno**, que aparece no extrato do cliente ao lado da cobrança.
- *Erro típico:* tratar o estorno como "cancelar a cobrança como se ela não tivesse existido". O cliente viu a cobrança; o estorno é outro lançamento.

**P3 · O2 · achar · → §3**
Uma agência vende pacotes: (1) cria a reserva do pacote; (2) bloqueia o assento no voo; (3) cobra o cartão; (4) emite o voucher em PDF; (5) manda o voucher por e-mail. Marque compensável, pivô e reexecutável, e diga qual a compensação de cada compensável.
- *Gabarito:* compensáveis: (1) cancelar a reserva (estado "cancelada"), (2) liberar o assento. Pivô: (3) a cobrança aprovada. Reexecutáveis: (4) e (5), tentados até dar certo ou ir para a fila manual.
- *Erro típico:* pôr o e-mail como compensável ("cancela se o e-mail falhar"). Depois do pagamento, uma falha de e-mail não justifica desfazer a venda.

**P4 · O2 · decidir · → §3**
No checkout de uma loja, a validação do CEP de entrega (que pode recusar endereços fora da área atendida) roda **depois** do pagamento. O que está errado, e como você reordena?
- *Gabarito:* a validação de CEP pode falhar por motivo de **negócio**, e está depois do pivô: o cliente pagaria por algo que a loja não pode entregar, e o resultado seria estorno e reclamação. Tudo o que pode recusar por regra de negócio vem **antes** do pivô: validar o CEP, reservar o estoque, e só então cobrar. Pôr o pivô o mais tarde possível reduz os casos manuais.
- *Erro típico:* "não tem problema, é só estornar se o CEP falhar". Funciona, mas transforma uma regra previsível em compensação depois do dinheiro, que é exatamente o que o desenho deveria evitar.

**P5 · O3 · decidir · → §3, A3**
A reserva de um ingresso dura 15 minutos. O Pix do cliente confirma no minuto 17; o lugar já foi vendido a outra pessoa, e não há outro lugar no mesmo setor. Descreva o que o sistema faz, passo a passo, e uma medida para esse caso ficar mais raro.
- *Gabarito:* (1) a confirmação é condicional, "vendido se a reserva ainda for deste pedido", e muda 0 linhas; (2) o sistema segue o caminho escrito: tenta outro lugar equivalente; (3) sem lugar, estorna automaticamente e avisa o cliente. Medida: alinhar os prazos, criando a cobrança com validade que termine antes da reserva, e escolher a reserva pela cauda medida do tempo até o pagamento. O caminho do estorno continua necessário.
- *Erro típico:* "vende assim mesmo, porque o cliente pagou". Isso é venda dupla do mesmo lugar.

**P6 · O3 · refutar · → §3**
Um colega diz: "com a reserva de 10 minutos no estoque, a corrida acabou: ninguém compra um item reservado". Responda.
- *Gabarito:* a reserva fecha a corrida **entre compradores** durante o prazo, mas abre outra: a do prazo contra o pagamento. Se o Pix confirma depois do prazo, o item pode já ter voltado ao estoque e sido vendido. O pivô aconteceu e o passo anterior foi desfeito pelo relógio. Por isso a confirmação também é condicional e existe um caminho escrito (outra unidade ou estorno).
- *Erro típico:* aumentar o prazo para 1 hora "para nunca acontecer". Prende estoque de quem desistiu e o caso continua possível.

**P7 · O4 · diferenciar · → §4**
"Orquestração é quando os serviços se chamam de forma síncrona; coreografia é quando usam fila." Está certo? Corrija com os dois eixos.
- *Gabarito:* não. São dois eixos: **quem guarda o fluxo** (um orquestrador × cada serviço reage ao evento do anterior) e **se a conversa espera resposta** (síncrona × assíncrona). Um orquestrador pode mandar comandos por fila (orquestração assíncrona); e uma coreografia poderia ser feita com chamadas diretas.
- *Erro típico:* tratar "orquestração" e "síncrono" como sinônimos e rejeitar orquestração "porque não queremos acoplamento síncrono".

**P8 · O4 · decidir · → A4**
Dois fluxos: (a) depois do pedido pago, o e-mail de confirmação e a atualização do painel de vendas; (b) o checkout com cinco passos, três compensações e uma reserva com prazo. Orquestração ou coreografia para cada um? Justifique.
- *Gabarito:* (a) coreografia: poucos reagentes independentes, sem compensação; cada um ouve "pedido pago" e faz a sua parte. (b) orquestração: com várias compensações em ordem, o fluxo precisa estar escrito num lugar só, onde se vê em que passo cada pedido está.
- *Erro típico:* escolher coreografia para tudo "porque desacopla". Com compensações, o fluxo espalhado pelas reações fica difícil de seguir e de corrigir.

**P9 · O5 · decidir · → §4**
Dois casos: (a) o checkout com cartão, que responde em 2 segundos e o cliente espera na tela; (b) o checkout com boleto, que pode levar até 3 dias para compensar. Onde mora o estado da saga em cada um?
- *Gabarito:* (a) cabe numa requisição: o próprio código orquestra, mas grava no banco o estado de cada passo, para que uma queda deixe um "pendente" visível que uma rotina resolve. (b) dura muito mais que uma requisição: orquestrador durável, que grava onde parou e retoma quando o boleto compensar. Nos dois, passos e compensações idempotentes.
- *Erro típico:* manter a saga do boleto "na memória do processo esperando o webhook". Qualquer deploy ou queda perde onde ela estava.

**P10 · O5 · refutar · → §4**
"Usamos um orquestrador durável, que grava cada passo concluído. Então não precisamos de idempotência nos serviços." Responda.
- *Gabarito:* o orquestrador grava **depois** que o passo volta. Se ele chamou o pagamento e caiu antes de anotar, ao retomar ele chama de novo. Sem idempotência (chave = id do pedido), o cliente é cobrado duas vezes. O mesmo vale para as compensações.
- *Erro típico:* achar que "durável" quer dizer "cada passo roda exatamente uma vez". Durável quer dizer que retoma; retomar pode repetir.

**P11 · O6 · calcular · → A2 · aula 7.4 §3**
O passo "emitir a nota" tenta de novo com espera crescente, começando em 30 segundos e dobrando, por 6 tentativas, e depois vai para a fila manual. Quanto tempo passa, somando as esperas, até a fila manual? Se o negócio aceita no máximo 1 hora sem nota, quantas tentativas cabem?
- *Gabarito:* esperas 0,5 + 1 + 2 + 4 + 8 + 16 = **31,5 minutos** (dobro da última menos a primeira: 2 × 16 − 0,5). Com 7 tentativas, somaria 63,5 min (passa de 1 hora); então **6 tentativas** é o máximo que cabe.
- *Erro típico:* multiplicar 30 s × 6 = 3 minutos, esquecendo que cada espera dobra.

**P12 · O6 · interpretar · → A1**
A consulta na tabela de passos às 15:00 devolve:
```
pedido_id | passo            | situacao     | tentativas | atualizado_em
     901  | cobrar           | em_andamento |     1      | 14:12
     902  | emitir_nota      | falhou       |     4      | 14:58
     903  | reservar_estoque | compensado   |     1      | 14:40
     904  | emitir_nota      | manual       |     8      | 11:30
```
O que cada linha diz, e qual exige cuidado especial antes de agir?
- *Gabarito:* 901: presa em "cobrar" há 48 minutos: o processo provavelmente caiu depois de chamar o pagamento; a rotina deve retomar repetindo a cobrança **com a mesma chave de idempotência** (ou consultar o provedor), nunca cobrar com chave nova. 902: depois do pivô, em tentativas; segue no laço. 903: compensação feita (pagamento recusado antes); nada a fazer. 904: esgotou as tentativas, está na fila manual desde 11:30: precisa de uma pessoa. A 901 exige o cuidado especial.
- *Erro típico:* marcar a 901 como "falhou" e compensar (liberar o estoque) sem saber se a cobrança passou. Pode ter cobrado e liberado o item.

**P13 · O7 · refutar · → §3, §6**
Em entrevista, o candidato diz: "se qualquer passo do checkout falhar, a saga desfaz todos os anteriores". O que falta nessa resposta?
- *Gabarito:* falta o pivô. Antes do pagamento aprovado, os passos falhos levam a compensações. Depois dele, não se desfaz: os passos (nota, aviso) são reexecutados até dar certo ou ir para a fila manual. Depois que o dinheiro entrou, a pergunta muda de "como desfazer" para "como garantir que o resto aconteça".
- *Erro típico:* acrescentar só "e as compensações são idempotentes". Certo, mas não responde à falha depois do pivô.

**P14 · O7 · interpretar · → §2, §8, A5**
Na revisão de código da IA, a compensação do estoque é:
```sql
DELETE FROM reservas WHERE pedido_id = 731;
```
O que está errado, e o que você pede no lugar?
- *Gabarito:* apaga o passado: some o registro de que houve reserva, e não fica operação nova visível. Pedir uma passagem de estado registrada: `UPDATE reservas SET situacao = 'liberada', liberada_em = now() WHERE pedido_id = 731 AND situacao = 'reservada'` (a condição a torna idempotente: a segunda tentativa muda 0 linhas), e o item volta ao estoque pela escrita atômica.
- *Erro típico:* aceitar porque "o efeito final é o mesmo, o item volta". O efeito no estoque é igual, mas perde o rastro e não é idempotente se o estoque for somado de novo a cada repetição.

**P15 · O7 · decidir · → §5**
Um arquiteto propõe usar transação distribuída em duas fases (2PC) entre os bancos de pedido, estoque e pagamento "para ter ACID de verdade". Que risco você aponta?
- *Gabarito:* o bloqueio: se o coordenador cai no meio, os participantes ficam em dúvida e seguram as travas até ele voltar; pedido, estoque e pagamento ficam presos uns aos outros. Por isso a saga é a escolha comum: não trava ninguém, em troca do estado do meio visível e das compensações escritas.
- *Erro típico:* rejeitar o 2PC "porque não existe". Ele existe; é rejeitado pelo custo.

**P16 · O7 · interpretar · → §8, §3, A2**
Você pediu à IA o passo da nota fiscal e a compensação do estoque. Ela devolveu:
```
def compensar_estoque(pedido):
    db.execute("DELETE FROM reservas WHERE pedido_id = %s", (pedido,))

def emitir_nota(pedido):
    for _ in range(3):
        try:
            sefaz.emitir(pedido); return
        except Exception:
            sleep(60)
    cancelar_venda(pedido)
```
Aponte o que contraria a aula.
- *Gabarito:* (1) a compensação apaga a linha: compensar é registrar uma operação nova (a devolução, com estado), e de forma idempotente; (2) a nota vem **depois** do pivô: cancelar a venda paga está errado; esgotadas as tentativas, o passo vai para a fila manual; (3) a espera é fixa e qualquer erro é repetido: a espera deve crescer (a conta do A2 contra a pergunta de negócio), e um dado inválido na nota vai direto para a fila manual, sem gastar tentativas.
- *Erro típico:* só aumentar de 3 para 10 tentativas. Continua cancelando uma venda paga no fim, e continua repetindo um erro que nunca vai passar.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa feito; narração sem mudança (936 palavras pela contagem das linhas NARRAÇÃO; a ficha diz ≈ 942, diferença de método de contagem). Lacunas fechadas na leitura: A1 (a tabela de passos e a rotina das sagas presas: o "grave o estado" e o "rotina resolve depois" do §4 não tinham o como fazer; compensação que falha), A2 (a conta das tentativas até a fila manual), A3 (alinhar prazos e medir a cauda; prepara a frase de decisão do exercício da 12.9), A4 (quando orquestração e quando coreografia: o §4 definia, mas não dava o julgamento; exemplos de orquestrador durável), A5 (estados do meio como máquina de estados). Glossário + 2 termos. Teste da aula mantido, com ponteiros. Nenhum erro de precisão encontrado no conteúdo existente.
- **Lacunas que ficaram:** A3: o campo de expiração e a regra geral foram conferidos no manual do Banco Central (fonte na ficha); segue [não verificado] o comportamento de cada provedor específico diante de um pagamento que chegue depois da expiração. A4 é opinião (marcada). O exemplo "boleto leva até 3 dias" em P9 é dado do enunciado, não fato ensinado.
- **2026-12-15 (Aprofundando narrado):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro (§7, ≈ 4 min 35 s), em partes A1, A2… com os mesmos números; os ponteiros `→ An` continuam valendo. Decisão do dono: tudo narrado na aula, sem teto de tempo.
- 2026-12-15 — checagem de fatos: 1 confirmados, 0 corrigidos, 1 sem fonte (mantidos marcados) — expiração da cobrança Pix (padrão 24 h; resposta a critério do PSP recebedor); o comportamento por provedor segue marcado
- **2026-12-15 (Com a IA como demonstração):** a ordem da aula passou a ser Da prática → Aprofundando → Com a IA; o Com a IA (§8) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da seção antiga mantidos em IA2. Os ponteiros `→ §8` continuam valendo. Nova P16 (interpretar a saída da IA, → §8).
