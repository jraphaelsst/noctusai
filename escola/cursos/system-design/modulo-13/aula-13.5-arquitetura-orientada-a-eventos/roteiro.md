# Aula 13.5 — Arquitetura orientada a eventos

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Dados derivados: lote, fluxo e eventos |
| Duração-alvo | ~3,9 min de narração (≈ 690 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno desacopla serviços com eventos sabendo o custo: modela o evento como fato no passado e o gatilho de cada serviço pela pré-condição dele; sobe a escada polling → Observer → despachante de eventos → evento gravado na mesma transação → outbox → broker → log só até o degrau que a carga e a organização pedem; e termina todo fluxo com um consumidor idempotente. |
| Pré-requisito | Aulas 12.7 (dual write e outbox), 13.1 e 13.2; ajudam 7.4 (timeouts e cascata) e 7.5 (idempotência) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `8xFBQc1A4B8` [06:30–15:30] (cadeia síncrona somando latência; cascata de timeouts; 100 mil pedidos viram meio milhão de chamadas; "escalar na horizontal só adia"), [21:31–27:01] (pedido criado → estoque, notificação, nota fiscal; expedição reage a "nota emitida"; evento no passado; o pedido não conhece os interessados), [31:00–33:00] (broker como amortecedor; cada consumidor no seu ritmo; fila crescendo mostra o gargalo) · ponte `mv9JxI85Ac8` [01:01–03:31] (Observer: em vez de perguntar, quem muda avisa) · `voeWcHeYzLI` [11:01–13:01], [17:30–22:00] (dual write e outbox, retomados da 12.7) · `wfcEM5GNOaE` [17:30–24:30] (coreografia, só como leitura de apoio) · S3-P2 §2 #5; insights I2-16 a I2-18 · DDIA cap. 11 (eventos, logs, desacoplamento no tempo) · padrões *Transactional Outbox* e *Idempotent Consumer* (microservices.io) · Portal da NF-e, SEFAZ (nota fiscal eletrônica de mercadoria autorizada pela SEFAZ do estado; a NFS-e da prefeitura é só para serviços) |
| Flags de precisão ensinadas | o Observer deixa o código **extensível**, não **escalável**: é síncrono e em memória, o ouvinte lento atrasa quem salvou e o aviso some numa queda · arquitetura orientada a eventos ≠ microsserviços com um broker no centro; um monólito modular gravando eventos na mesma transação já tem a maior parte do ganho · escalar na horizontal não "só adia": o auto-scaling chega atrasado, mas picos conhecidos se escalam antes e/ou se amortecem com fila · eventos criam problemas novos: duplicata (consumidor idempotente), ordem, mensagem envenenada (fila de mensagens mortas), versão do esquema do evento, rastreio entre saltos mais difícil, estoque baixado depois do pedido pode vender o que acabou |
| Aplicação de referência | marketplace: "pedido pago" → estoque, notificação e nota fiscal; "nota emitida" → expedição, real (ver `../../APLICACOES-DE-REFERENCIA.md`; o mapa v2 troca o delivery do mapa de apps por este caso) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 35 s)

**TELA:** a peça Servidor (API) "pedidos" chama em série três outros servidores: "estoque", "notificação" e "nota fiscal". Cada chamada ganha um relógio que soma: 380 ms → 800 ms → 3.300 ms (valores de exemplo). A peça Cliente espera com uma barra girando. Depois, "nota fiscal" fica cinza com um ✗ "timeout", e o ✗ se repete em "pedidos" e no Cliente.

**NARRAÇÃO:**
Um pedido é pago num marketplace. O serviço de pedidos chama o estoque e espera: trezentos e oitenta milissegundos. Chama a notificação: mais quatrocentos e vinte. Chama a emissão da nota fiscal, que depende da autorização da SEFAZ: dois segundos e meio. O cliente esperou mais de três segundos.
E se a SEFAZ cair? A nota dá timeout, o pedido dá erro, e quem chamou o pedido também. Uma falha lá no fim derruba a cadeia inteira.

### 2. O conceito: o evento é um fato (≈ 1 min 10 s)

**TELA:** antes e depois com posições fixas. As mesmas peças nos mesmos lugares: primeiro, "pedidos" ligado a cada serviço por setas (o espaguete); depois, as setas somem e todos se ligam à peça Fila no centro (a estrela). Um ponto de dado com a etiqueta "pedido pago" sai de "pedidos", chega ao centro e vai de raio em raio: "estoque", "notificação", "nota fiscal" acendem. "Expedição" não acende. Ela só acende quando passa um segundo ponto, "nota emitida", que saiu de "nota fiscal".

**NARRAÇÃO:**
Na arquitetura orientada a eventos, o serviço de pedidos para de dar ordens. Ele grava o pedido e anuncia um fato: **"pedido pago"**. Um evento é sempre algo que já aconteceu, por isso o nome vai no passado.
Quem se interessa reage, cada um no seu ritmo: o estoque dá baixa, a notificação avisa o cliente, a nota fiscal é emitida. O pedido não sabe quem está ouvindo. Amanhã entra um serviço de recomendação, e o pedido não muda uma linha.
E o pedido responde ao cliente sem esperar a SEFAZ. Se a nota fiscal estiver fora do ar, o evento espera por ela.
Um detalhe de modelagem que vale ouro: a expedição **não** reage a "pedido pago". Mercadoria não sai sem nota. Ela reage a **"nota emitida"**. O gatilho de cada serviço é a pré-condição dele.

### 3. A escada dos eventos (≈ 1 min 40 s)

**TELA:** a escada de sete degraus, que acendem de baixo para cima, cada um com uma etiqueta de custo à direita. 1, "perguntar de tempos em tempos (polling)": um relógio e setas repetidas "mudou?". 2, "Observer: avisar em memória": uma caixa de código que chama três ouvintes em sequência. 3, "despachante de eventos": os ouvintes se inscrevem pelo nome do evento. 4, "evento gravado na mesma transação": uma moldura de transação tracejada em tinta em volta de "gravar pedido" e "gravar evento". 5, "outbox": uma seta sai da tabela de eventos para fora da moldura, com um laço "tentar de novo". 6, "broker": a peça Fila no centro da estrela. 7, "log": a variante log da Fila, a fileira de slots numerados. Por fim, os degraus 4 e 5 ficam acesos com a etiqueta "onde a maioria dos sistemas vive bem".

**NARRAÇÃO:**
"Usar eventos" não significa instalar um broker no primeiro dia. É uma escada.
No primeiro degrau, quem quer saber **pergunta de tempos em tempos**: "mudou alguma coisa?". É o polling. Simples, mas desperdiça trabalho e chega atrasado.
No segundo, inverte: quem muda **avisa**. É o padrão Observer, dentro do mesmo programa. Ele deixa o código **extensível**: um interessado novo é só mais um ouvinte. Mas não deixa nada mais escalável: o aviso é síncrono, um ouvinte lento atrasa quem salvou, e se o processo cai, o aviso some.
No terceiro, um **despachante de eventos** dá nome aos fatos, e cada ouvinte se inscreve pelo nome. Organiza o código, mas ainda vive na memória.
No quarto, o salto que importa: o evento é **gravado no banco, na mesma transação** que o pedido. Ou os dois existem, ou nenhum. Agora ele sobrevive a uma queda e vira histórico.
No quinto, a **outbox**, que você viu no módulo doze: um processo lê os eventos gravados e os entrega a outros sistemas, tentando de novo até conseguir.
No sexto, o **broker**: uma peça só para distribuir eventos entre processos e times, que também amortece picos.
No sétimo, o **log**, quando os leitores precisam de histórico e replay.
Suba só até onde a sua carga e a sua organização pedem. A maioria dos sistemas vive bem no quarto ou no quinto degrau.

### 4. O que você abre mão (≈ 45 s)

**TELA:** uma lista entra item a item, cada um com um ✗ na cor de alerta: "o mesmo evento duas vezes", "fora de ordem", "evento envenenado → fila de mensagens mortas", "formato do evento muda", "rastrear um pedido fica difícil", "o estoque baixa depois". Embaixo, a faixa fixa do curso: "e quem consome é idempotente".

**NARRAÇÃO:**
Eventos tiram o acoplamento no tempo, mas trazem problemas novos. O mesmo evento pode chegar duas vezes, então quem consome é idempotente. Eventos podem chegar fora de ordem. Um evento malformado trava o consumidor e precisa ir para uma **fila de mensagens mortas**. O formato do evento muda, e os consumidores antigos precisam continuar lendo. Seguir um pedido de ponta a ponta fica mais difícil, não mais fácil.
E o estado atrasa: se o estoque só baixa depois do pagamento, sem uma reserva antes, dá para vender o que acabou.

### 5. Da prática (≈ 50 s)

**TELA:** Black Friday, "100.000 pedidos" (valores de exemplo). Na versão síncrona, cada pedido vira cinco setas e o contador sobe para "500.000 chamadas internas"; o halo de alerta salta para todas as peças. Na versão com eventos, as mensagens se acumulam na peça Fila e cada consumidor tira no próprio ritmo: "3/s", "1/s", "2/s". A fila de "notificação" cresce mais que as outras e ganha o halo: é ali o gargalo. Por fim, uma etiqueta "pico conhecido: escalar antes".

**NARRAÇÃO:**
Quem projeta sistemas grandes conta o problema assim: na Black Friday, cem mil pedidos de uma vez viram meio milhão de chamadas internas, porque cada pedido chama cinco serviços. Com eventos, o broker vira amortecedor: as mensagens se acumulam e cada serviço consome no ritmo que aguenta. E olhar qual fila está crescendo mostra onde está o gargalo.
Duas correções nessa história. Escalar na horizontal não é inútil: o auto-scaling chega atrasado, mas um pico conhecido, como a Black Friday, você escala antes. E arquitetura orientada a eventos não é sinônimo de microsserviços com um broker no centro. Um monólito modular que grava eventos na mesma transação já tem a maior parte do ganho.

### 6. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha, com a escada ao fundo e o ponto "pedido pago" percorrendo a estrela.

**NARRAÇÃO:**
Resumindo: um evento é um fato no passado, e cada serviço reage à sua pré-condição. Suba a escada só até onde precisa, e termine todo fluxo com um consumidor idempotente.
Na próxima aula: separar o modelo de escrita do de leitura. A escada do CQRS.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que a expedição deve reagir a "nota emitida", e não a "pedido pago"?
2. O padrão Observer deixa o sistema mais escalável? Explique.
3. Qual é o ganho de gravar o evento na mesma transação que o pedido, em vez de avisar em memória?

<details><summary>Respostas</summary>

1. Porque mercadoria não sai sem nota fiscal: o gatilho de cada serviço é a pré-condição dele.
2. Não. Ele deixa o código extensível (um interessado novo é só mais um ouvinte), mas é síncrono e em memória: um ouvinte lento atrasa quem salvou, e numa queda o aviso se perde.
3. O evento passa a existir se e só se o pedido existe, sobrevive a uma queda do processo e vira histórico; a outbox pode entregá-lo depois, tentando de novo até conseguir.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Use o checkout de uma loja (a do seu projeto do curso ou uma inventada).

1. Liste os eventos do fluxo, do pagamento à entrega, com nomes no passado ("pagamento aprovado", "nota emitida"...).
2. Para cada serviço (estoque, notificação, nota fiscal, expedição, recomendação), escreva **a que evento ele reage** e por quê (qual é a pré-condição).
3. Em que degrau da escada o seu sistema precisa estar hoje? Justifique com um número (pedidos por minuto, quantos times mexem no código).
4. Escolha um consumidor e escreva como ele vai ser idempotente.
5. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para criticar o seu desenho: "que evento pode chegar duas vezes, fora de ordem ou malformado, e o que acontece?". Explique com as suas palavras cada problema que ela apontar antes de aceitar a correção.

## Frase-resumo

> **Um evento é um fato no passado, e cada serviço reage à sua pré-condição. Suba a escada só até onde precisa, e termine todo fluxo com um consumidor idempotente.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Arquitetura orientada a eventos | serviços que anunciam fatos e reagem a fatos, em vez de darem ordens uns aos outros |
| Evento | registro de algo que já aconteceu, com nome no passado ("pedido pago") |
| Gatilho por pré-condição | cada serviço reage ao fato que torna a sua ação possível |
| Polling | perguntar de tempos em tempos se algo mudou |
| Observer | padrão em que quem muda avisa os interessados, em memória e de forma síncrona |
| Despachante de eventos | componente em memória que entrega cada evento, pelo nome, a quem se inscreveu |
| Outbox | tabela de eventos gravada na mesma transação, de onde um processo entrega a outros sistemas |
| Broker | peça dedicada a receber e distribuir eventos entre processos e times |
| Fila de mensagens mortas | lugar para onde vai o evento que falhou repetidas vezes, para alguém analisar |
| Desacoplamento no tempo | quem publica não precisa que quem consome esteja no ar naquele momento |
