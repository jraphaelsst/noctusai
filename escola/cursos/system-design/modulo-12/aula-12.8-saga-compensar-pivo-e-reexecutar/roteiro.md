# Aula 12.8 — Saga: compensar, pivô e reexecutar

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~11,1 min de narração (≈ 1940 palavras a ~175 palavras/min; sem teto, decisão do dono 2026-12-15), mais as pausas de interação |
| Objetivo | Ao final, o aluno coordena uma operação que atravessa serviços com passos compensáveis, um pivô (o mais tarde possível) e passos reexecutáveis; desenha a corrida entre o prazo da reserva e o pagamento; e escolhe entre a saga dentro da requisição e o orquestrador durável pela regra: quem sobrevive a uma requisição grava o cursor e tem passos idempotentes. |
| Pré-requisito | Aula 12.6 (o tudo ou nada acaba entre bancos) · Aula 12.7 (outbox) · Aula 7.4 (retry) · Aula 7.5 (idempotência) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V01` [04:01–07:31] (o checkout dividido; a ação compensatória), [05:30–06:31] (cancelar × "pagamento pendente"), [12:30–15:30] (compensável, pivô, reexecutável no checkout), [16:00–17:00] (o orquestrador grava onde parou), [17:30–27:30] (coreografia; orquestração × coreografia) · E1, vídeo `E1:V26` [34:30–37:02] (a transferência entre dois bancos) · Garcia-Molina e Salem, *Sagas*, 1987 · DDIA cap. 7 e 9 (2PC e os seus custos: participantes em dúvida seguram travas enquanto o coordenador está fora) · Portal da NF-e, SEFAZ (a NF-e de mercadoria é autorizada pela SEFAZ do estado; a NFS-e, da prefeitura, é só para serviços) · Richardson, *Microservices Patterns*, cap. 4 (tipos de transação na saga; contramedidas para a falta de isolamento) · E1, vídeo `E1:V17` [34:31–42:00] (reserva com prazo; a corrida prazo × pagamento corrigida por nós) · caixa de ferramentas do estudo privado, itens "saga: pivô o mais tarde possível" e "holds e reservas" (síntese nossa) · **Checagem de fatos 2026-12-15:** Pix, expiração da cobrança imediata (padrão 86.400 s) e resposta para cobrança expirada a critério do PSP recebedor (§2.7.3): https://www.bcb.gov.br/content/estabilidadefinanceira/pix/Regulamento_Pix/II_ManualdePadroesparaIniciacaodoPix.pdf (lido 2026-12-15) |
| Precisão ensinada (⚠) | compensar não é desfazer: é uma operação nova e visível (estorno, devolução), e ela também precisa ser idempotente; a saga não tem o "I": outros enxergam o estado do meio, e a contramedida é um estado "pendente" explícito; orquestração × coreografia e síncrono × assíncrono são **dois eixos** diferentes; a transação distribuída existe (2PC) e é a alternativa rejeitada, por travar e acoplar; o orquestrador não é ponto único de falha inerente: motores duráveis gravam o estado e retomam |
| Decisão "os dois + regra" | **saga dentro da requisição** (o handler orquestra e grava o estado de cada passo no banco) × **orquestrador durável** (motor que grava o cursor e retoma depois de uma queda). Regra: se a saga pode durar mais que uma requisição (espera um Pix, tenta por horas, precisa sobreviver a uma queda), use o orquestrador durável; se ela cabe numa requisição, orquestre no código, mas grave o estado de cada passo. Nos dois casos, passos e compensações idempotentes |
| Aplicação de referência | checkout de e-commerce: pedido → estoque → pagamento (pivô) → nota fiscal → aviso (real; desenho genérico); a viagem voo + hotel + carro fica como visual opcional — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro. Mapa do assunto, objetivos e banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): pivô o mais tarde possível; reserva com prazo × pagamento que chega depois (confirmação condicional, outra unidade ou estorno automático); bloco novo "Com a IA"; teste 2 vira cenário; exercício ganha o caminho prazo × pagamento · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" com A1 (tabela de passos, rotina das sagas presas, compensação reexecutável), A2 (conta das tentativas com espera crescente até a fila manual), A3 (alinhar prazo da cobrança e da reserva; medir a cauda), A4 (orquestração × coreografia: quando cada uma; orquestradores duráveis), A5 (estados do meio como máquina de estados com escrita condicional); glossário + 2 termos; ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: o checkout que quebrou no meio (≈ 40 s)

**TELA:** cinco peças **Servidor (API)** em linha, cada uma com a sua peça **Banco de dados** embaixo: "pedido", "estoque", "pagamento", "nota fiscal", "aviso". O ponto de dado anda: pedido ✓, estoque ✓ ("console reservado"), pagamento ✗ (padrão P14, rótulo "cartão recusado"). Os dois ✓ anteriores ficam acesos, sem moldura comum.

**NARRAÇÃO:**
Na aula seis, o checkout foi dividido em serviços, cada um com o próprio banco. Agora veja o que acontece.
O pedido foi criado. O estoque reservou o último console. O pagamento foi **recusado**.
Num banco só, a transação desfaria tudo. Aqui, o pedido e o estoque já confirmaram, cada um no seu banco. Não existe "desfazer" que atravesse os dois.
O padrão para isso é a **saga**: uma sequência de transações locais, em que cada passo que pode precisar voltar atrás tem uma **compensação**.

### 2. Compensar não é desfazer (≈ 1 min)

**TELA:** a seta de volta, tracejada, sai do pagamento ✗ e passa por "estoque: devolver 1" e "pedido: pagamento pendente". Ao lado, um segundo cliente olha o mesmo console e vê "esgotado" durante a janela, com uma etiqueta "ele viu o estado do meio". Um cartão: "estoque: disponível → **reservado** → vendido".

**NARRAÇÃO:**
Compensar **não é apagar**. É uma operação nova, que fica registrada: devolver o item ao estoque, estornar uma cobrança, cancelar uma reserva.
E, enquanto a saga anda, o resto do mundo enxerga o meio do caminho. Durante aquele minuto, outro cliente viu o console como esgotado. A saga **não tem o "I" do ACID**.
A defesa é tornar o meio do caminho explícito. O estoque não vai direto para "vendido": vai para "**reservado**". O pedido fica "**aguardando pagamento**". Assim, quem olha sabe que aquilo ainda pode mudar.
E dá para compensar melhor: em vez de cancelar o pedido porque o cartão foi recusado, deixe-o pendente e ofereça "tentar outro cartão".

### 3. O pivô: o ponto sem volta (≈ 2 min)

**TELA:** linha com o ponto de não retorno (padrão P11): cinco tiles T1 a T5. T1 "pedido" e T2 "estoque" com a etiqueta "compensável" e uma seta tracejada de desfazer à esquerda. T3 "pagamento" aceso no meio com a etiqueta "pivô". T4 "nota fiscal" e T5 "aviso" com a etiqueta "reexecutável" e um laço de retry à direita, terminando numa caixa "fila manual". O sistema de nota fiscal cai: o laço gira, a nota sai na terceira tentativa.
Depois, um zoom no T2: a reserva ganha um anel de contagem regressiva (padrão P21) "10 min" (valor de exemplo). O anel zera, o item volta a "disponível" e é vendido a outro cliente. No minuto 11, o T3 acende: "Pix confirmado". A confirmação da venda vira um comando condicional, "vendido **se** a reserva ainda for deste pedido", que responde "0 linhas". Dali sai um caminho desenhado: "reservar outra unidade" → se não houver, "estorno automático + aviso ao cliente".

**NARRAÇÃO:**
Agora a ideia que separa quem conhece saga de quem só ouviu falar: nem todo passo pode voltar atrás.
Os passos **antes do pivô** são **compensáveis**: pedido e estoque. Se algo der errado, compense e encerre.
O **pivô** é o ponto sem volta. No checkout, é o **pagamento aprovado**. Passou dele, a venda vai acontecer.
Os passos **depois do pivô** são **reexecutáveis**: emitir a nota fiscal, avisar o cliente. Imagine que o sistema da SEFAZ, que autoriza a nota fiscal eletrônica, caiu. Você vai cancelar uma venda paga por causa disso? Não. Você **tenta de novo**, com espera crescente. Se mesmo assim não der, o passo vai para uma **fila manual**, e uma pessoa resolve.
Daí sai uma regra de desenho: tudo o que pode falhar por motivo de negócio, como falta de estoque ou cartão recusado, vem **antes** do pivô. Depois dele, só passos que, cedo ou tarde, dão certo. E ponha o pivô o mais tarde possível: quanto mais coisa for checada antes dele, menos casos sobram para resolver à mão.
Um último caso, que aparece em toda loja com Pix: a reserva do estoque tem **prazo**. Se o cliente some, o item volta a ficar disponível em, digamos, dez minutos. E se o Pix confirmar no minuto onze, quando o item já foi vendido para outra pessoa? O pivô aconteceu, mas o passo anterior foi desfeito pelo relógio.
Por isso, confirmar a venda também é uma escrita condicional: "vendido, **se** a reserva ainda for deste pedido". Se nenhuma linha mudar, o sistema segue um caminho escrito de antemão: tenta reservar outra unidade e, se não houver, estorna o pagamento automaticamente e avisa o cliente. A corrida entre o prazo e o pagamento não é um caso raro. É um caso que você precisa desenhar.

### 4. Quem coordena e onde mora o estado (≈ 1 min 20 s)

**TELA:** primeiro, dois eixos cruzados: horizontal "quem guarda o fluxo: um orquestrador × cada serviço reage a eventos (coreografia)"; vertical "síncrono × assíncrono". Depois, uma escada de três degraus (padrão P19): "1. uma transação (sistema único)" · "2. saga dentro da requisição, estado gravado a cada passo" · "3. orquestrador durável, grava o cursor e retoma". O orquestrador do degrau 3 é uma peça **Servidor** com engrenagem e a sua própria peça Banco de dados; ele cai depois do pagamento, volta, lê "parei em T3 ✓" e segue para T4.

**NARRAÇÃO:**
Quem conduz a saga? Existem duas formas. Na **orquestração**, um coordenador diz a cada serviço o que fazer. Na **coreografia**, não há coordenador: cada serviço reage ao evento do anterior.
Cuidado com um erro comum: orquestração não quer dizer síncrona. O orquestrador também pode mandar comandos por fila. São dois eixos diferentes: **quem guarda o fluxo**, e **se a conversa espera resposta ou não**.
E onde mora o estado da saga? Aqui ensinamos os dois caminhos, com uma regra.
Se a saga **cabe numa requisição**, o próprio código pode orquestrar. Mas grave no banco o estado de cada passo, para que uma queda deixe um "pendente" visível, que uma rotina resolve depois.
Se a saga **pode durar mais que uma requisição**, porque espera a confirmação de um Pix, tenta por horas ou precisa sobreviver a uma queda, use um **orquestrador durável**: ele grava onde parou e, quando volta, continua dali.
Nos dois casos, um passo pode rodar **duas vezes**: o processo chamou o pagamento e caiu antes de anotar. Por isso **cada passo e cada compensação são idempotentes**.

### 5. O que você abre mão (≈ 25 s)

**TELA:** a balança. Prato "saga": "sem travar ninguém, serviços independentes". Prato oposto: "estado do meio visível, compensações para escrever, rastrear o fluxo é difícil". No canto, um cartão riscado: "transação distribuída (2PC): trava e acopla".

**NARRAÇÃO:**
A troca: a saga não trava ninguém e deixa cada serviço independente. Em troca, o estado do meio fica visível, você escreve cada compensação e acompanhar o fluxo fica mais difícil.
A alternativa existe, a transação distribuída em duas fases. Ela é rejeitada quase sempre por causa do bloqueio: se o coordenador cai no meio, os participantes ficam em dúvida e seguram as travas até ele voltar.

### 6. Da prática (≈ 40 s)

**TELA:** a linha T1 a T5 volta, menor, com o pivô aceso. Um balão de entrevista: "e se a nota fiscal falhar?". A resposta se monta embaixo: "não cancela: tenta de novo → fila manual".

**NARRAÇÃO:**
Um conselho de quem trabalha com e-commerce: em entrevista, quase todo mundo diz "se algo falhar, desfaz tudo". Pouca gente fala do pivô. Mencione os três tipos de passo e diga onde está o seu pivô. É isso que mostra experiência.
E na vida real: depois que o dinheiro entrou, o problema muda de natureza. Não é mais "como desfazer". É **como garantir que o resto aconteça**, nem que seja com uma pessoa terminando o trabalho à mão.

### 7. Aprofundando (≈ 4 min 35 s)

**TELA:** o título "Aprofundando" e os cinco rótulos que vêm a seguir: A1 a tabela de passos · A2 a conta das tentativas · A3 o prazo da reserva e o do pagamento · A4 orquestração ou coreografia · A5 a máquina de estados.

**NARRAÇÃO:**
Até aqui, o básico. Agora, como a saga fica de pé no código: a tabela que guarda os passos, a conta das tentativas, os dois prazos que precisam conversar, quando usar orquestração ou coreografia e os estados do meio escritos como regra.

#### A1 — A tabela de passos: o estado da saga gravado no banco

**TELA:** o código da tabela:

```sql
CREATE TABLE saga_passos (
  pedido_id     bigint NOT NULL,
  passo         text   NOT NULL,   -- 'reservar_estoque', 'cobrar', 'emitir_nota', 'avisar'
  situacao      text   NOT NULL,   -- 'pendente', 'em_andamento', 'feito', 'falhou', 'compensado', 'manual'
  tentativas    int    NOT NULL DEFAULT 0,
  proxima_em    timestamptz,       -- quando tentar de novo
  atualizado_em timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (pedido_id, passo)
);
```

Depois, um passo em linha do tempo: "grava 'em_andamento'" → "chama o serviço" → "grava 'feito' ou 'falhou'". Uma rotina com um relógio varre a tabela: `SELECT … WHERE situacao = 'em_andamento' AND atualizado_em < now() - interval '5 minutes'` → "repete o passo (seguro porque é idempotente: id do pedido como chave, aula 7.5)". Por último, uma compensação "devolver o item" falhando (estoque fora) e voltando ao anel de tentativas, com espera crescente, até "fila manual": "uma compensação nunca desiste".

**NARRAÇÃO:**
"Grave o estado de cada passo" vira, na prática, uma tabela. Cada linha é um passo de um pedido: reservar o estoque, cobrar, emitir a nota, avisar. E guarda a situação do passo, quantas tentativas já foram, quando tentar de novo e quando foi a última mudança.
Antes de chamar um serviço, o código grava "em andamento". Quando a resposta volta, grava "feito" ou "falhou".
Uma **rotina** roda de tempos em tempos e procura as sagas presas: passos em andamento há mais de cinco minutos, por exemplo. Para cada um, ela repete o passo. E isso só é seguro porque o passo é idempotente: a chamada ao pagamento leva o id do pedido como chave, como na aula sete ponto cinco.
E a compensação também pode falhar. Por exemplo, o serviço de estoque está fora na hora de devolver o item. Ela é tratada como um passo **reexecutável**: tenta de novo, com espera crescente, e, no limite, vai para a fila manual. Uma compensação nunca desiste.

#### A2 — A conta das tentativas antes da fila manual

**TELA:** uma régua de esperas que dobram: "1 · 2 · 4 · 8 · 16 · 32 · 64 · 128 min" e a soma: "255 min ≈ 4 h 15 min até a fila manual". Atalho em destaque: "soma de uma sequência que dobra = 2 × a última − a primeira → 2 × 128 − 1 = 255". Depois, a pergunta de negócio: "quanto tempo a venda pode ficar sem nota antes de uma pessoa olhar?" → "uma manhã: 8 tentativas a partir de 1 min servem" · "10 minutos: não". Por último, dois tipos de erro depois do pivô: "SEFAZ fora do ar → tentar de novo" · "dado da nota inválido → direto para a fila manual".

**NARRAÇÃO:**
Com espera crescente, cada espera é o dobro da anterior. Começando em um minuto e tentando oito vezes, as esperas são: um, dois, quatro, oito, dezesseis, trinta e dois, sessenta e quatro e cento e vinte e oito minutos. A soma dá duzentos e cinquenta e cinco minutos, mais ou menos quatro horas e quinze, até o passo cair na fila manual.
Um atalho para a conta: a soma de uma sequência que dobra é sempre o dobro da última espera, menos a primeira. Duas vezes cento e vinte e oito, menos um: duzentos e cinquenta e cinco.
Escolha esses números pela pergunta de negócio: quanto tempo a venda pode ficar sem nota antes de uma pessoa olhar? Se a resposta é "uma manhã", oito tentativas a partir de um minuto servem. Se é "dez minutos", não servem.
E, depois do pivô, o "tente de novo" é para a dependência que caiu, como a SEFAZ fora do ar. Um erro que nunca vai passar sozinho, como um dado inválido na nota, não deve gastar as tentativas: ele vai direto para a fila manual.

#### A3 — O prazo da reserva e o prazo do pagamento

**TELA:** duas barras de tempo empilhadas: "reserva: 10 min" e "pagamento pode chegar até…" passando do fim da reserva, com a área de sobra na cor de alerta: "a corrida do §3". Duas medidas:
1. "alinhar os prazos": a cobrança Pix com um campo de expiração terminando **antes** do fim da reserva, com folga. Etiqueta: "pagou depois mesmo assim (atraso, outro meio) → o caminho do estorno continua valendo".
2. "medir": um histograma de "cobrança criada → pagamento confirmado", com a cauda marcada "p99 (aula 12.3)" → "prazo da reserva escolhido pelo número medido = a frase de decisão do exercício da 12.9".
Rodapé: "nenhuma medida dispensa o caminho escrito do estorno".

> Nota interna: conferido no Manual de Padrões para Iniciação do Pix do Banco Central (v2.10.0): `calendario.expiracao` é o limite, em segundos desde a criação, para a cobrança poder ser paga (padrão 86.400 s, 24 h); para cobrança expirada, o PSP recebedor responde a critério dele (ex.: HTTP 410 ou 404). [não verificado: o comportamento de cada provedor específico diante de um pagamento que chegue depois da expiração; não foi consultado provedor a provedor]

**NARRAÇÃO:**
A corrida que você viu no pivô acontece porque o prazo da reserva, dez minutos no exemplo, é menor que o tempo em que o pagamento ainda pode chegar. Duas medidas reduzem essa corrida, e nenhuma dispensa o caminho escrito do estorno.
A primeira: alinhar os prazos. A cobrança por Pix pode ser criada com validade: ela tem um campo de expiração. Faça a validade da cobrança terminar **antes** do fim da reserva, com folga. Se um pagamento ainda assim chegar depois, por atraso na confirmação ou por outro meio de pagamento, o caminho do estorno continua valendo.
A segunda: medir. Registre o tempo entre "cobrança criada" e "pagamento confirmado" e olhe a cauda, o p noventa e nove. Escolher o prazo da reserva por esse número medido é a frase de decisão que o exercício de fechamento do módulo, na aula doze ponto nove, vai pedir.

#### A4 — Orquestração ou coreografia: quando cada uma

**TELA:** dois desenhos lado a lado.
- "Coreografia": o pedido publica "pedido pago"; logística e e-mail reagem sozinhos. Com poucos passos, limpo. Com muitos passos e compensações, as setas viram um emaranhado: "o fluxo não está escrito em lugar nenhum".
- "Orquestração": um orquestrador no centro com o fluxo escrito em ordem e um painel "pedido 512: passo 'emitir_nota'"; as compensações listadas em ordem inversa.
Regra prática em destaque: "com compensações → prefira um orquestrador" (rótulo "opinião nossa, apoiada na literatura").
Embaixo: "orquestradores duráveis: ex. Temporal, AWS Step Functions (exemplos, não recomendação)" → "gravam cada passo concluído e retomam depois de uma queda" → "estado gravado = não é ponto único de falha por natureza".

**NARRAÇÃO:**
Orquestração ou coreografia? Isto é opinião nossa, apoiada na literatura.
A **coreografia** funciona bem com poucos passos e times independentes. O pedido publica "pedido pago", e a logística e o e-mail reagem sozinhos. Ela fica difícil de seguir quando há muitos passos e compensações, porque o fluxo não está escrito em lugar nenhum: está espalhado pelas reações.
A **orquestração** põe o fluxo num lugar só, onde dá para ver em que passo está o pedido quinhentos e doze e escrever as compensações em ordem.
Uma regra prática: com compensações, prefira um orquestrador.
E existem orquestradores duráveis prontos. O Temporal e o AWS Step Functions são exemplos conhecidos, citados aqui como exemplo, não como recomendação. Eles gravam cada passo concluído e, depois de uma queda, retomam do ponto em que pararam. Por isso o orquestrador não é, por natureza, um ponto único de falha: o estado dele está gravado.

#### A5 — Os estados do meio, escritos como máquina de estados

**TELA:** um diagrama de estados do pedido: `aguardando_pagamento → pago → faturado → entregue`, com duas saídas: `aguardando_pagamento → cancelado` ("compensação antes do pivô") e `pago → estornado` ("o caminho do §3"). Uma seta tracejada `cancelado → pago` com um ✗: "passagem fora da lista = defeito". Embaixo, a escrita condicional: `UPDATE pedidos SET situacao = 'pago' WHERE id = … AND situacao = 'aguardando_pagamento'` → `UPDATE 0` para o pedido cancelado. Por último, uma segunda tentativa de cancelar → `UPDATE 0`: "compensação idempotente".

**NARRAÇÃO:**
Por último, os estados do meio. Escreva os estados permitidos e as passagens permitidas, e recuse todas as outras.
No pedido: aguardando pagamento, pago, faturado, entregue. Com duas saídas: de aguardando pagamento para cancelado, que é a compensação antes do pivô, e de pago para estornado, que é o caminho do pagamento que chega tarde.
Uma passagem que não está na lista, como de cancelado para pago, é um defeito. E o banco pode recusá-la com uma escrita condicional, igual à da aula doze ponto um: marque como pago **só se** ainda estiver aguardando pagamento.
Isso também deixa a compensação idempotente. A segunda tentativa de cancelar muda zero linhas.

### 8. Com a IA (≈ 1 min 40 s)

**TELA:** o título "Com a IA" e os dois rótulos que vêm a seguir: IA1 o básico com a IA · IA2 aprofundando com a IA. Num canto, a etiqueta "a IA executa, você julga". O assistente aparece como um terminal genérico do Claude Code (exemplo; vale qualquer assistente).

**NARRAÇÃO:**
Agora a aula de novo, com um assistente de IA. O exemplo aqui é o Claude Code, mas vale para qualquer assistente. A IA executa; quem julga é você, com o que acabou de aprender. E ela nem sempre acerta.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto: "Desenhe a saga do checkout: pedido, estoque, pagamento, nota fiscal, aviso. O que fazer se cada passo falhar?" Embaixo, uma resposta plausível em tabela: "pedido → compensar: cancelar" · "estoque → compensar: devolver o item" · "pagamento → pivô" · "nota fiscal → tentar de novo; no limite, fila manual" · "aviso → tentar de novo". Ao lado, o cartão "confira": "pivô marcado? ✓" · "'se algo falhar, desfaz tudo'? (se aparecer, ✗)" · "compensar = operação nova, como o estorno, não apagar? confira".

**NARRAÇÃO:**
Primeiro o básico. Peça à IA a saga do checkout, com os cinco passos, e o que fazer se cada um falhar.
Uma resposta boa diz onde está o pivô, o pagamento aprovado; compensa os passos antes dele; e, depois dele, tenta de novo e, no limite, manda para a fila manual.
Confira com a aula. Se a resposta disser "se algo falhar, desfaz tudo", ela não conhece o pivô: é o erro de entrevista do Da prática. E confira como ela compensa: compensar é registrar uma operação nova, como o estorno, não apagar a linha.

#### IA2 — aprofundando com a IA

**TELA:** novo pedido: "Implemente com a tabela de passos, a rotina que destrava sagas presas e as tentativas da nota fiscal." O código devolvido, com trechos em alerta: `DELETE FROM reservas WHERE pedido_id = …` como compensação · `gateway.cobrar(valor)` sem chave · `except Exception: sleep(60)` três vezes e depois `cancelar_venda(pedido)`. Cinco cartões "pegue na revisão": "compensação que apaga? ✗" · "pagamento sem chave de idempotência? ✗ id do pedido (A1)" · "nota falhou → cancela a venda? ✗ tenta de novo, fila manual (§3)" · "espera fixa, qualquer erro? ✗ espera que dobra, conta do A2; dado inválido vai direto para a fila manual" · "Pix depois do prazo da reserva? caminho do estorno (A3)".

**NARRAÇÃO:**
Agora o aprofundando. Peça a implementação com a tabela de passos da parte A1, a rotina que destrava as sagas presas e as tentativas da nota fiscal.
Erros típicos.
A compensação que **apaga** a linha, em vez de registrar uma operação nova, como o estorno.
A chamada ao pagamento sem chave de idempotência. Use o id do pedido como chave, para que a rotina que repete o passo não cobre duas vezes.
A reação "cancela tudo" quando a nota fiscal falha. Depois do pivô, a resposta é tentar de novo, não desfazer.
E as tentativas: confira se a espera cresce, e faça a conta da parte A2 contra a pergunta de negócio. Confira também se um dado inválido na nota vai direto para a fila manual, em vez de gastar as tentativas.
Por último, pergunte: e se o Pix confirmar depois do prazo da reserva? Se a resposta não tiver o caminho escrito do estorno, falta o caso da parte A3.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: compense antes do pivô, reexecute depois dele, grave o estado de cada passo e faça todos idempotentes.
Na próxima aula: como várias máquinas concordam sobre um valor. O consenso, com o Raft.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. No checkout pedido → estoque → pagamento → nota fiscal → aviso, qual é o pivô, quais passos são compensáveis e quais são reexecutáveis? *(→ §3)*
2. A reserva do estoque vale 10 minutos. O Pix do cliente confirma no minuto 11, e o último item já foi vendido para outra pessoa. O que o sistema faz, e onde isso precisa estar desenhado? *(→ §3, A3)*
3. Por que cada passo e cada compensação precisam ser idempotentes, mesmo com um orquestrador que grava onde parou? *(→ §4, A1)*

<details><summary>Respostas</summary>

1. Pivô: o pagamento aprovado. Compensáveis: pedido e estoque (antes do pivô). Reexecutáveis: nota fiscal e aviso (depois do pivô) (§3).
2. A confirmação da venda é uma escrita condicional ("vendido, se a reserva ainda for deste pedido") e muda zero linhas. O sistema segue o caminho escrito de antemão: tenta reservar outra unidade; se não houver, estorna o pagamento automaticamente e avisa o cliente. Esse caminho precisa estar no desenho da saga antes de ir para produção, porque a corrida entre o prazo e o pagamento acontece todo dia. (E, se fosse a nota fiscal falhando depois do pivô, a saga não cancelaria: tentaria de novo e, no limite, iria para a fila manual.) (§3; prazos em A3)
3. Porque o processo pode executar um passo e cair antes de anotar que executou. Ao voltar, ele repete o passo; se o passo não for idempotente, cobra ou devolve duas vezes (§4; a rotina que retoma as sagas presas em A1).
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. Desenhe o checkout do projeto-espinha (ou da loja do aluno) como uma linha de passos. Marque **compensável**, **pivô** e **reexecutável**. Para cada compensável, escreva a compensação (uma operação nova, não "apagar").
2. Escreva os estados intermediários que o mundo vai enxergar: "aguardando pagamento", "reservado". Onde hoje o seu sistema vai direto ao estado final? Escreva também o prazo da reserva e o caminho para o pagamento que chega depois do prazo (escrita condicional, outra unidade ou estorno automático).
3. Aplique a regra: a sua saga cabe numa requisição ou pode durar mais? Escreva, em duas linhas, onde o estado dela vai morar.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para implementar a saga. Antes de aceitar, confira: o pagamento é o pivô? Existe passo que pode falhar por regra de negócio **depois** dele? Cada passo é idempotente?

## Frase-resumo

> **Compense antes do pivô, reexecute depois dele. Grave o estado de cada passo e faça todos idempotentes.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Saga | sequência de transações locais em que cada passo compensável tem uma operação de compensação |
| Compensação | operação nova que anula o efeito de um passo (devolver ao estoque, estornar); não apaga o passado |
| Passo compensável | passo antes do pivô, que pode ser compensado se algo der errado |
| Pivô | o ponto sem volta da saga; no checkout, o pagamento aprovado |
| Passo reexecutável | passo depois do pivô, que é tentado de novo até dar certo ou ir para a fila manual |
| Estado pendente | estado intermediário explícito ("reservado", "aguardando pagamento") que avisa que algo ainda pode mudar |
| Reserva com prazo | estado "reservado" que expira sozinho; obriga a desenhar o caso do pagamento que chega depois do prazo |
| Estorno automático | caminho escrito de antemão que devolve o pagamento quando a venda não pode mais ser cumprida |
| Orquestração | um coordenador diz a cada serviço o que fazer |
| Coreografia | não há coordenador; cada serviço reage ao evento do anterior |
| Orquestrador durável | coordenador que grava onde parou e retoma depois de uma queda |
| Transação distribuída (2PC) | confirmação em duas fases entre vários bancos; trava todos enquanto espera |
| Fila manual | lista de passos que esgotaram as tentativas automáticas e esperam uma pessoa; precisa de dono e de alarme |
| Saga presa | saga cujo estado ficou "em andamento" além do prazo esperado, em geral porque o processo caiu no meio; uma rotina a encontra e a retoma |
