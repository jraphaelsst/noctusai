# Aula 13.5 — Arquitetura orientada a eventos

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Dados derivados: lote, fluxo e eventos |
| Duração-alvo | ~6,0 min de narração (≈ 1.043 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno desacopla serviços com eventos sabendo o custo: modela o evento como fato no passado com nome de intenção e o gatilho de cada serviço pela pré-condição dele (modelar o gatilho, não o produtor); decide o conteúdo do evento (id único, versão do formato, ids em vez de dados pessoais, fatos estáveis necessários); sobe a escada polling → Observer → despachante de eventos → evento gravado na mesma transação → outbox → broker → log só até o degrau que a carga e a organização pedem; sabe que as reações no mesmo processo recebem o evento gravado e só depois do commit; mantém o mapa da coreografia com um id de correlação; e termina todo fluxo com um consumidor idempotente. |
| Pré-requisito | Aulas 12.7 (dual write e outbox), 13.1 e 13.2; ajudam 7.4 (timeouts e cascata) e 7.5 (idempotência) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V21` [06:30–15:30] (cadeia síncrona somando latência; cascata de timeouts; 100 mil pedidos viram meio milhão de chamadas; "escalar na horizontal só adia"), [21:31–27:01] (pedido criado → estoque, notificação, nota fiscal; expedição reage a "nota emitida"; evento no passado; o pedido não conhece os interessados), [31:00–33:00] (broker como amortecedor; cada consumidor no seu ritmo; fila crescendo mostra o gargalo) · ponte `E1:V59` [01:01–03:31] (Observer: em vez de perguntar, quem muda avisa) · `E1:V07` [11:01–13:01], [17:30–22:00] (dual write e outbox, retomados da 12.7) · `E1:V01` [17:30–24:30] (coreografia, só como leitura de apoio) · S3-P2 §2 #5; insights I2-16 a I2-18 · DDIA cap. 11 (eventos, logs, desacoplamento no tempo) · padrões *Transactional Outbox* e *Idempotent Consumer* (microservices.io) · S3 insights I2-16 (cadeia de fatos no passado revela a próxima pergunta) e I2-18 (efeitos colaterais encadeados no controlador) · padrão de arquitetura orientada a eventos da casa (nome de intenção, ids em vez de dados pessoais, versão do formato, entrega depois do commit) · CloudEvents 1.0 (campos mínimos do envelope: id, tipo, origem, hora) · Martin Fowler, "What do you mean by 'Event-Driven'?" (2017: notificação × transferência de estado no evento) · Portal da NF-e, SEFAZ (nota fiscal eletrônica de mercadoria autorizada pela SEFAZ do estado; a NFS-e da prefeitura é só para serviços) |
| Flags de precisão ensinadas | o Observer deixa o código **extensível**, não **escalável**: é síncrono e em memória, o ouvinte lento atrasa quem salvou e o aviso some numa queda · arquitetura orientada a eventos ≠ microsserviços com um broker no centro; um monólito modular gravando eventos na mesma transação já tem a maior parte do ganho · escalar na horizontal não "só adia": o auto-scaling chega atrasado, mas picos conhecidos se escalam antes e/ou se amortecem com fila · eventos criam problemas novos: duplicata (consumidor idempotente), ordem, mensagem envenenada (fila de mensagens mortas), versão do esquema do evento, rastreio entre saltos mais difícil, estoque baixado depois do pedido pode vender o que acabou |
| Aplicação de referência | marketplace: "pedido pago" → estoque, notificação e nota fiscal; "nota emitida" → expedição, real (ver `../../APLICACOES-DE-REFERENCIA.md`; o mapa v2 troca o delivery do mapa de apps por este caso) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) |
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
Por isso, modele o gatilho, não o produtor: a lista de eventos nasce perguntando a cada serviço "o que precisa ter acontecido para você agir?".

### 3. O que vai dentro do evento (≈ 45 s)

**TELA:** lado a lado de estados com dois cartões de evento. À esquerda, com ✗ na cor de alerta: "status alterado · cliente: Ana · ana@exemplo.com · CPF · endereço". À direita, com ✓: "pedido cancelado pelo cliente" e os campos um por linha, "id do evento: e-901", "versão: 2", "quando: 14:02", "pedido: 1042", "cliente: 77", "valor: R$ 180,00" (valores de exemplo). O campo "cliente: 77" ganha uma seta fina até o Banco de dados, com o rótulo "os dados pessoais ficam aqui".

**NARRAÇÃO:**
O nome do evento diz a **intenção**: "pedido cancelado pelo cliente", e não "status alterado" ou "linha atualizada". O nome genérico obriga cada consumidor a adivinhar o que houve.
Dentro dele vai pouco: um identificador único, que o consumidor idempotente usa para reconhecer a repetição; a versão do formato; quando aconteceu; e os identificadores do que mudou. Junte os fatos estáveis de que o consumidor precisa, como o valor pago, para ele não ter que voltar a perguntar.
Dados pessoais, onde der, ficam fora: o evento leva o id do cliente, não o e-mail nem o CPF. Eventos se copiam e duram, e você viu na primeira aula do módulo como é difícil apagar uma cópia.

### 4. A escada dos eventos (≈ 1 min 55 s)

**TELA:** a escada de sete degraus, que acendem de baixo para cima, cada um com uma etiqueta de custo à direita. 1, "perguntar de tempos em tempos (polling)": um relógio e setas repetidas "mudou?". 2, "Observer: avisar em memória": uma caixa de código que chama três ouvintes em sequência. 3, "despachante de eventos": os ouvintes se inscrevem pelo nome do evento. 4, "evento gravado na mesma transação": uma moldura de transação tracejada em tinta em volta de "gravar pedido" e "gravar evento". 5, "outbox": uma seta sai da tabela de eventos para fora da moldura, com um laço "tentar de novo". 6, "broker": a peça Fila no centro da estrela. 7, "log": a variante log da Fila, a fileira de slots numerados. Por fim, os degraus 4 e 5 ficam acesos com a etiqueta "onde a maioria dos sistemas vive bem". No degrau 4, um detalhe: os ouvintes em memória recebem o mesmo cartão de evento que foi gravado, e só depois que a moldura de transação se fecha com um ✓ "commit"; numa variante com ✗, um e-mail sai antes do commit, a transação é desfeita, e o e-mail fica com a etiqueta "pedido que não existe".

**NARRAÇÃO:**
"Usar eventos" não significa instalar um broker no primeiro dia. É uma escada.
No primeiro degrau, quem quer saber **pergunta de tempos em tempos**: "mudou alguma coisa?". É o polling. Simples, mas desperdiça trabalho e chega atrasado.
No segundo, inverte: quem muda **avisa**. É o padrão Observer, dentro do mesmo programa. Ele deixa o código **extensível**: um interessado novo é só mais um ouvinte. Mas não deixa nada mais escalável: o aviso é síncrono, um ouvinte lento atrasa quem salvou, e se o processo cai, o aviso some.
No terceiro, um **despachante de eventos** dá nome aos fatos, e cada ouvinte se inscreve pelo nome. Organiza o código, mas ainda vive na memória.
No quarto, o salto que importa: o evento é **gravado no banco, na mesma transação** que o pedido. Ou os dois existem, ou nenhum. Agora ele sobrevive a uma queda e vira histórico.
E as reações que continuam no mesmo processo recebem **o evento gravado**, com o mesmo nome e o mesmo conteúdo, e só depois do commit. Avisar antes do commit manda o e-mail de um pedido que pode ser desfeito. E, como o ouvinte já recebe o evento gravado, subir de degrau troca só o transporte, não o consumidor.
No quinto, a **outbox**, que você viu no módulo doze: um processo lê os eventos pendentes, pela situação e nunca por "id maior que o último", e os entrega a outros sistemas, tentando de novo até conseguir.
No sexto, o **broker**: uma peça só para distribuir eventos entre processos e times, que também amortece picos.
No sétimo, o **log**, quando os leitores precisam de histórico e replay.
Suba só até onde a sua carga e a sua organização pedem. A maioria dos sistemas vive bem no quarto ou no quinto degrau.

### 5. O que você abre mão (≈ 45 s)

**TELA:** uma lista entra item a item, cada um com um ✗ na cor de alerta: "o mesmo evento duas vezes", "fora de ordem", "evento envenenado → fila de mensagens mortas", "formato do evento muda", "rastrear um pedido fica difícil", "o estoque baixa depois". Embaixo, a faixa fixa do curso: "e quem consome é idempotente".

**NARRAÇÃO:**
Eventos tiram o acoplamento no tempo, mas trazem problemas novos. O mesmo evento pode chegar duas vezes, então quem consome é idempotente, com restrição de unicidade no id do evento. Eventos podem chegar fora de ordem. Um evento malformado trava o consumidor e precisa ir para uma **fila de mensagens mortas**. O formato do evento muda, e os consumidores antigos precisam continuar lendo. Seguir um pedido de ponta a ponta fica mais difícil, não mais fácil.
E o estado atrasa: se o estoque só baixa depois do pagamento, sem uma reserva antes, dá para vender o que acabou.

### 6. Da prática (≈ 1 min 10 s)

**TELA:** Black Friday, "100.000 pedidos" (valores de exemplo). Na versão síncrona, cada pedido vira cinco setas e o contador sobe para "500.000 chamadas internas"; o halo de alerta salta para todas as peças. Na versão com eventos, as mensagens se acumulam na peça Fila e cada consumidor tira no próprio ritmo: "3/s", "1/s", "2/s". A fila de "notificação" cresce mais que as outras e ganha o halo: é ali o gargalo. Depois, uma etiqueta "pico conhecido: escalar antes". Por fim, um mapa da coreografia em três colunas, "evento → quem reage → o que emite": "pedido pago → nota fiscal → nota emitida", "nota emitida → expedição → pedido enviado"; um mesmo id de correlação, "pedido 1042", aparece em cada linha.

**NARRAÇÃO:**
Quem projeta sistemas grandes conta o problema assim: na Black Friday, cem mil pedidos de uma vez viram meio milhão de chamadas internas, porque cada pedido chama cinco serviços. Com eventos, o broker vira amortecedor: as mensagens se acumulam e cada serviço consome no ritmo que aguenta. E olhar qual fila está crescendo mostra onde está o gargalo.
Duas correções nessa história. Escalar na horizontal não é inútil: o auto-scaling chega atrasado, mas um pico conhecido, como a Black Friday, você escala antes. E arquitetura orientada a eventos não é sinônimo de microsserviços com um broker no centro. Um monólito modular que grava eventos na mesma transação já tem a maior parte do ganho.
E um conselho para quando a cadeia cresce. Com quatro ou cinco reações encadeadas, ninguém mais enxerga o fluxo inteiro. Mantenha um **mapa da coreografia**: cada evento, quem reage e o que emite. E ponha em cada evento um id de correlação, para seguir um pedido de ponta a ponta. Escrever a cadeia no passado ajuda: cada fato revela a próxima pergunta.

### 7. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA" com dois pedidos: "liste os eventos do checkout, no passado, com a pré-condição de cada consumidor" e "monte o mapa: evento → quem reage → o que emite". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "grava no banco e publica no broker em sequência, sem outbox? ✗" e "e-mail ou CPF dentro do evento? ✗".

**NARRAÇÃO:**
Com a IA, peça a lista de eventos com a pré-condição de cada consumidor, e o mapa da coreografia. E confira duas coisas no código que ela gerar.
Primeiro, a escrita dupla, ou dual write: gravar no banco e publicar no broker em sequência, sem outbox. É o erro que você viu no módulo doze, e a IA o comete com frequência.
Segundo, o conteúdo: dados pessoais copiados para dentro do evento sem necessidade.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha, com a escada ao fundo e o ponto "pedido pago" percorrendo a estrela.

**NARRAÇÃO:**
Resumindo: um evento é um fato no passado, e cada serviço reage à sua pré-condição. Suba a escada só até onde precisa, e termine todo fluxo com um consumidor idempotente.
Na próxima aula: separar o modelo de escrita do de leitura. A escada do CQRS.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um colega liga a expedição ao evento "pedido pago", "para ganhar tempo". O que pode dar errado, e qual é a regra?
2. O evento "cliente cadastrado" leva nome, e-mail, CPF e endereço, e seis serviços o consomem. Que problema isso cria e como você redesenha o evento?
3. Um ouvinte em memória manda o e-mail "pedido confirmado" assim que o pedido é salvo, ainda dentro da transação. A transação falha logo depois. O que o cliente vê, e como corrigir?

<details><summary>Respostas</summary>

1. A expedição pode separar mercadoria para um pedido cuja nota ainda não saiu (ou foi recusada), e mercadoria não sai sem nota. O gatilho de cada serviço é a pré-condição dele: a expedição reage a "nota emitida".
2. Os dados pessoais passam a existir em seis cópias que duram, e um pedido de exclusão (LGPD) precisa alcançar todas. O evento deve levar o id do cliente; quem precisar do e-mail consulta a fonte. Só fatos estáveis e necessários (como o valor pago) vão no evento.
3. Um e-mail de confirmação de um pedido que não existe. O ouvinte deve receber o evento gravado e reagir só depois do commit; melhor ainda, o evento gravado na mesma transação e entregue pela outbox, tentando de novo até conseguir.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Use o checkout de uma loja (a do seu projeto do curso ou uma inventada).

1. Liste os eventos do fluxo, do pagamento à entrega, com nomes de intenção no passado ("pagamento aprovado", "nota emitida"...). Para um deles, escreva o conteúdo: id do evento, versão, quando, ids, os fatos estáveis que vão junto e os dados pessoais que ficam de fora.
2. Para cada serviço (estoque, notificação, nota fiscal, expedição, recomendação), escreva **a que evento ele reage** e por quê (qual é a pré-condição). Junte tudo no mapa da coreografia: evento → quem reage → o que emite.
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
| Nome de intenção | nome do evento que diz o que aconteceu no negócio ("pedido cancelado pelo cliente"), e não só que um dado mudou |
| Versão do formato | número no evento que diz qual formato ele segue; mudança que quebra ganha versão nova |
| Id de correlação | identificador repetido em todos os eventos de um mesmo fluxo, para segui-lo de ponta a ponta |
| Mapa da coreografia | tabela "evento → quem reage → o que emite", que mostra o fluxo que nenhum serviço enxerga sozinho |
