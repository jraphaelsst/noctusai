# Banco de perguntas — Aula 13.5 — Arquitetura orientada a eventos

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- evento como fato no passado; quem publica não conhece quem ouve → §2
- desacoplamento no tempo → §2, §5
- gatilho por pré-condição; "modele o gatilho, não o produtor" → §2
- nome de intenção × "status alterado" → §3
- conteúdo: id, versão, quando, ids, fatos estáveis; dados pessoais fora → §3, A3
- escada: polling → Observer → despachante → mesma transação → outbox → broker → log → §4
- Observer: extensível, não escalável → §4
- reação em memória recebe o evento gravado, só depois do commit → §4, A2
- custos: duplicata, ordem, mensagem envenenada / fila de mensagens mortas, versão, rastreio, estado atrasado → §5
- mapa da coreografia e id de correlação → §6, A7
- evento de notificação × com o estado → A3
- envelope CloudEvents → A6

**2. Números e contas**
- latência em série soma (380 + 420 + 2.500 ms) → §1, A1
- disponibilidade em série multiplica → A1 (vem da 7.3)
- pedidos × chamadas internas (100 mil × 5) → §6, A1
- tempo para cada fila esvaziar → A1 (conta da 13.2 A1)

**3. Como fazer**
- listar eventos perguntando a pré-condição de cada serviço; montar o mapa → §2, §6
- gravar evento na mesma transação; outbox e consumidor com unicidade → §4; aula 12.7 A1, A2
- reagir só depois do commit (`transaction.on_commit`, `after_commit`) → A2
- defender-se de fora de ordem (sequência por entidade, estado que só avança) → A4
- versionar o formato; leitor tolerante → A5
- seguir um pedido pelo id de correlação → A7; aula 7.6 A2
- achar o gargalo pela fila que cresce → §6; aula 6.8 §3

**4. Julgamento**
- subir só até o degrau que carga e organização pedem; a maioria vive no 4 ou 5 → §4
- broker quando atravessa processos ou times → §4
- EDA ≠ microsserviços com broker; monólito modular com eventos já ganha → §6
- escalar antes num pico conhecido → §6
- efeito que não pode se perder sobe para a outbox → A2
- quanto colocar no evento: ids + fatos estáveis → §3, A3

**5. Crenças erradas (e o que as refuta)**
- "Observer resolve escala" → refuta: síncrono, em memória, some na queda (§4)
- "eventos = instalar Kafka no dia um" → refuta: a escada; degrau 4/5 (§4)
- "escalar na horizontal só adia" → refuta: pico conhecido se escala antes (§6)
- "EDA exige microsserviços" → refuta: monólito modular com eventos na transação (§6)
- "com eventos fica mais fácil rastrear" → refuta: fica mais difícil; precisa de id de correlação (§5, §6)
- "a expedição pode reagir a 'pedido pago'" → refuta: mercadoria não sai sem nota (§2)
- "evento só com ids é sempre melhor" → refuta: recria a dependência e lê dado que já mudou (A3)
- "o `time` é obrigatório no CloudEvents" → refuta: os obrigatórios são id, source, type, specversion (A6)

**6. Casos reais**
- marketplace: pedido pago → estoque, notificação, nota; nota emitida → expedição; SEFAZ → §1, §2
- Black Friday: 100 mil pedidos × 5 chamadas → §6
- Fowler (2017), estilos de evento → A3

**7. Ligações**
- vem de: 7.3 (disponibilidade em série), 7.4 (timeout e cascata), 7.5 (idempotência), 7.6 (trace, id viajando na mensagem), 12.7 (dual write, outbox), 13.1 (dados pessoais em cópias; CDC × evento), 13.2 (fila, log, chave de partição)
- vai para: 13.6 (CQRS), 13.7 (máquina de estados, versão em eventos guardados para sempre), 14.3 (funções disparadas por evento), 14.5 (comunicação entre serviços)
- confunde-se com: comando ("emitir nota") × evento ("nota emitida"); CDC (o quê) × evento (por quê, 13.1)

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o evento como fato e o que o desacoplamento no tempo resolve.
- **O2** decidir o gatilho de cada serviço pela pré-condição e montar o mapa da coreografia.
- **O3** decidir o nome e o conteúdo de um evento (intenção, id, versão, ids, fatos estáveis, dados pessoais fora).
- **O4** escolher o degrau da escada que o sistema precisa, justificando com números.
- **O5** calcular o efeito de uma cadeia síncrona (tempo, disponibilidade, volume no pico).
- **O6** diferenciar mudança de formato compatível de uma que quebra, e tratar duplicata e evento fora de ordem.
- **O7** criticar código de eventos (dual write sem outbox, dado pessoal no evento, reação antes do commit).

## Banco de perguntas

Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · explicar · → §2**
Explique por que o nome de um evento vai no passado ("pagamento aprovado") e o que isso muda na relação entre quem publica e quem ouve.
- *Gabarito:* o evento registra algo que já aconteceu; não é uma ordem. Quem publica não precisa saber quem ouve nem esperar ninguém; um interessado novo entra sem mudar o publicador.
- *Erro típico:* tratar "emitir nota" como evento. Isso é comando: alguém mandando outro fazer.

**P2 · O2 · decidir · → §2**
Numa plataforma de cursos: "matrícula paga", "acesso liberado", "certificado emitido", "aula concluída". A que evento reage o serviço que envia o certificado por e-mail? E o que libera o acesso às aulas?
- *Gabarito:* o envio do certificado reage a "certificado emitido" (a pré-condição é o certificado existir). A liberação do acesso reage a "matrícula paga".
- *Erro típico:* ligar o e-mail do certificado a "aula concluída" (a última). O certificado pode não ter sido emitido ainda.

**P3 · O2 · interpretar · → §6**
Mapa da coreografia: "pedido pago → estoque → estoque reservado"; "estoque reservado → nota fiscal → nota emitida"; "nota emitida → expedição → pedido enviado"; "pedido pago → notificação → —". Um cliente reclama que recebeu o e-mail "pedido confirmado" e o pedido nunca saiu. Por onde você começa a investigar, e com quê?
- *Gabarito:* o e-mail sai de "pedido pago"; o envio depende de três passos depois. Filtra todos os eventos e logs pelo id de correlação do pedido e vê onde a cadeia parou (sem "estoque reservado"? sem "nota emitida"?).
- *Erro típico:* olhar o serviço de notificação. Ele fez o que devia; o problema está mais adiante na cadeia.

**P4 · O3 · decidir · → §3**
Um colega propõe o evento `pedido_atualizado` com o campo `status`. Por que não, e o que você propõe?
- *Gabarito:* o nome genérico obriga cada consumidor a adivinhar o que houve (pagou? cancelou? por quê?). Eventos com nome de intenção: "pedido pago", "pedido cancelado pelo cliente", "pedido cancelado por fraude".
- *Erro típico:* aceitar porque "um evento só é mais simples". Simples para quem publica, caro para todos que consomem.

**P5 · O3 · decidir · → §3, A3**
O evento "assinatura renovada" vai para cinco serviços. Quais destes campos você põe: id do evento, versão, quando, id da assinatura, id do cliente, valor cobrado, e-mail do cliente, endereço do cliente?
- *Gabarito:* id do evento, versão, quando, id da assinatura, id do cliente e valor cobrado (fato estável daquela renovação). E-mail e endereço ficam de fora: dados pessoais que mudam e se copiariam em cinco lugares; quem precisar consulta a fonte.
- *Erro típico:* tirar também o valor "para deixar o evento magro". O valor daquela cobrança é estável; consultá-lo depois pode trazer outro valor.

**P6 · O3 · refutar · → A3**
"Evento bom leva só ids: assim nada se copia." Responda.
- *Gabarito:* cada consumidor vai consultar a origem para saber o resto: se ela estiver fora, ninguém processa, e a dependência que o evento queria tirar volta. E o dado consultado pode já ter mudado. A regra é ids + fatos estáveis necessários.
- *Erro típico:* concordar sem pensar na consulta de volta.

**P7 · O4 · decidir · → §4**
Um monólito com um time de 4 pessoas, 30 pedidos por minuto, precisa avisar o estoque e mandar e-mail quando um pedido é pago, e não pode perder nenhum dos dois. Em que degrau ele deve estar?
- *Gabarito:* degrau 4 (evento gravado na mesma transação) com entrega pela outbox (5) para o que não pode se perder. Broker e log não se justificam: um processo, um time, carga baixa.
- *Erro típico:* "Kafka, porque é orientado a eventos". O degrau é ditado pela carga e pela organização.

**P8 · O4 · diferenciar · → §4**
Qual a diferença entre o degrau 2 (Observer) e o 4 (evento na mesma transação)? Dê uma falha que o 4 resolve e o 2 não.
- *Gabarito:* o Observer avisa em memória, na hora; o 4 grava o evento no banco junto com a mudança. Se o processo cai depois de salvar o pedido, o aviso do Observer some; o evento gravado sobrevive e vira histórico.
- *Erro típico:* "o 4 é mais rápido". Não é sobre velocidade, é sobre sobreviver à queda e ser atômico com a mudança.

**P9 · O5 · calcular · → A1**
O checkout chama em série: antifraude (150 ms, 99,9%), pagamento (600 ms, 99,5%) e fidelidade (900 ms, 99%). Quanto o cliente espera, e qual a disponibilidade do checkout? O que muda se a fidelidade reagir a um evento?
- *Gabarito:* 150 + 600 + 900 = 1.650 ms; 0,999 × 0,995 × 0,99 ≈ 98,4%. Com fidelidade por evento: 750 ms e 0,999 × 0,995 ≈ 99,4%; a fidelidade fora do ar só atrasa os pontos.
- *Erro típico:* tomar a disponibilidade da pior (99%). Em série, é o produto, sempre pior que a pior.

**P10 · O5 · calcular · → §6, A1**
Numa promoção chegam 40 mil pedidos em 10 minutos, e cada pedido, na versão síncrona, faz 6 chamadas internas. Quantas chamadas internas, e quantas por segundo, em média?
- *Gabarito:* 40.000 × 6 = 240 mil chamadas; em 600 s, 400 por segundo, todas no pico. Com eventos, as reações viram mensagens que cada fila consome no seu ritmo.
- *Erro típico:* esquecer de multiplicar pelas chamadas e dimensionar para 67 pedidos por segundo.

**P11 · O6 · diferenciar · → A5**
Classifique como compatível ou que quebra: (a) acrescentar o campo opcional `cupom`; (b) mudar `valor` de reais para centavos; (c) renomear `cliente_id` para `id_cliente`.
- *Gabarito:* (a) compatível, se os consumidores forem leitores tolerantes. (b) quebra: mesmo nome, outro significado, e é a mais perigosa porque nada dá erro. (c) quebra: consumidores antigos não acham o campo. (b) e (c) pedem versão nova.
- *Erro típico:* achar (b) compatível "porque o tipo continua número". O significado mudou.

**P12 · O6 · decidir · → A4**
O consumidor de "status do pedido" já aplicou "pedido enviado" (sequência 4). Chega, atrasado, "pedido pago" (sequência 2). O que ele faz?
- *Gabarito:* ignora: a sequência 2 é menor que a última aplicada (4), e o estado não volta. Sem essa defesa, o pedido voltaria a "pago" na tela.
- *Erro típico:* aplicar porque "todo evento deve ser processado". Processar não é aplicar cegamente: o estado só avança.

**P13 · O6 · refutar · → §5; aula 12.7 A2**
"O broker garante a entrega, então o consumidor de estoque pode só dar baixa a cada evento recebido." Responda.
- *Gabarito:* a entrega é pelo menos uma vez: o mesmo evento pode chegar duas vezes e a baixa sair em dobro. O consumidor grava o id do evento com restrição de unicidade, na mesma transação da baixa.
- *Erro típico:* confundir "garante a entrega" com "entrega uma vez só".

**P14 · O7 · interpretar · → §8; aula 12.7 §2**
Código gerado pela IA:
```
salvar_pedido(pedido)      # commit no banco
broker.publicar("pedido pago", pedido)
```
Qual o defeito e a correção?
- *Gabarito:* escrita dupla (dual write): se o processo cai entre as duas linhas, o pedido existe e o evento nunca sai. Correção: gravar o evento na mesma transação (tabela de eventos/outbox) e deixar o relay publicar.
- *Erro típico:* inverter a ordem (publicar e depois salvar). Troca um problema pelo outro: evento de pedido que não existe.

**P15 · O7 · interpretar · → §4, A2**
Num serviço Django, o e-mail "pedido confirmado" é enviado dentro do bloco `with transaction.atomic():`, logo depois de `pedido.save()`. O que pode dar errado e qual a correção mínima?
- *Gabarito:* se algo depois do `save()` falhar, a transação é desfeita e o e-mail já saiu: confirmação de pedido que não existe. Correção mínima: `transaction.on_commit(lambda: enviar_email(evento))`, entregando o evento gravado; se o e-mail não pode se perder, outbox.
- *Erro típico:* mover o envio para antes do `save()`. Piora: o e-mail sai mesmo se o pedido nunca for gravado.

**P16 · O1 · achar · → A6**
Um parceiro pede que seus eventos sigam o CloudEvents 1.0. Que atributos o envelope precisa ter obrigatoriamente, e onde vai o conteúdo do pedido?
- *Gabarito:* `id`, `source`, `type` e `specversion` ("1.0"); `time` é opcional (recomendado). O conteúdo do negócio vai em `data`, com a sua própria versão do formato.
- *Erro típico:* pôr `time` como obrigatório ou confundir `specversion` com a versão do seu formato.

**P17 · O7 · interpretar · → §8, §3, A2**
Trecho gerado pela IA, dentro de uma transação: `db.save(pedido)`; `broker.publish({"tipo": "pedido_pago", "email": cliente.email})`; `enviar_email(cliente)`; e só então `commit`. Aponte os três problemas e a correção de cada um.
- *Gabarito:* (1) gravar no banco e publicar no broker em sequência é escrita dupla: um dos dois pode acontecer sem o outro; o evento vai para a outbox, na mesma transação (módulo 12; §8). (2) o e-mail dentro do evento é dado pessoal copiado sem necessidade; o evento leva o id do cliente (§3). (3) o e-mail sai antes do commit: se a transação for desfeita, o cliente foi avisado de um pedido que não existe; a reação vai no gancho de "ao confirmar", recebendo o evento gravado (A2).
- *Erro típico:* corrigir só a ordem das linhas e manter o `publish` direto. Mudar a ordem troca qual falha acontece, não remove a escrita dupla.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P16 · O2: P2, P3 · O3: P4, P5, P6 · O4: P7, P8 · O5: P9, P10 · O6: P11, P12, P13 · O7: P14, P15, P17.
- **Toda pergunta aponta seção que existe e ensina aquilo:** conta em série e volume em A1 (com a 7.3); `transaction.on_commit` em A2; magro × gordo em A3; sequência por entidade em A4; compatível × quebra em A5; CloudEvents em A6; dual write e consumidor com unicidade na 12.7 (anterior).
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P1) · calcular 2 (P9, P10) · achar 1 (P16) · diferenciar 2 (P8, P11) · decidir 5 (P2, P4, P5, P7, P12) · refutar 2 (P6, P13) · interpretar 4 (P3, P14, P15, P17). **Total: 17.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O7 e 16 perguntas. "Para aprofundar" novo: A1 (tempo soma, disponibilidade multiplica, volume do pico), A2 ("depois do commit" no código e o limite da reação em memória), A3 (evento de notificação × com o estado), A4 (evento fora de ordem), A5 (versão compatível × que quebra; leitor tolerante), A6 (envelope CloudEvents), A7 (id de correlação). Glossário: leitor tolerante, número de sequência por entidade, notificação × estado. Teste com ponteiros. Narração inalterada (1.043 palavras, já no teto). **Erro de precisão corrigido** na ficha (fontes): o CloudEvents 1.0 tem como obrigatórios id, source, type e specversion; `time` é opcional (a ficha dizia "id, tipo, origem, hora").
- **Lacunas que ficaram:** nenhum caso real datado de empresa que migrou de cadeia síncrona para eventos (o marketplace segue como exemplo genérico, por decisão do dono).
- **2026-12-15 (decisão do dono):** "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2… (os ponteiros `→ An` continuam valendo); sem teto de tempo. Narração: 2.050 palavras, 1.007 delas na seção nova.
- **2026-12-15 — checagem de fatos:** 3 confirmados (os quatro atributos obrigatórios do CloudEvents 1.0, `time` opcional, os dois estilos de Fowler em 2017), 0 corrigidos, 0 sem fonte.
- **2026-12-15 (Com a IA vira demonstração):** a ordem passou a ser Da prática → Aprofundando → Com a IA; a §8 "Com a IA" agora tem IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da versão anterior mantidos. P17 acrescentada (interpretar a saída da IA, → §8, §3, A2); total 17. Ponteiros `→ §8` existentes continuam válidos. Referências de seção corrigidas à ordem nova (Da prática é a §6): a conta da Black Friday na A1 (TELA e narração) dizia "seção sete". Narração: 2.250 palavras (274 no Com a IA, antes 74).
