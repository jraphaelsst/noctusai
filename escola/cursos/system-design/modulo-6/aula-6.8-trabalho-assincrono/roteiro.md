# Aula 6.8 — Trabalho assíncrono: aceitar agora, processar depois

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~5,1 min de narração (≈ 892 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno tira o trabalho lento de dentro da requisição com fila e worker (aceitar com `202`, devolver um recibo, processar depois, avisar ou deixar consultar o estado), usa a fila como amortecedor de pico, sabe quando não usar e fecha o padrão com a regra do curso: quem consome é idempotente; escala os workers pela profundidade da fila (e pela idade da mensagem mais antiga), não pelo processador, separa uma fila por tipo de trabalho e manda para uma fila de falhas a mensagem que falha sempre. |
| Pré-requisito | Aulas 6.1, 6.3 e 6.5 · Aula 1.6 (códigos HTTP) · Aula 2.2 (REST) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V32` [33:00–35:31] (relatório pesado e pagamento tirados da requisição: fila, consumidor em outro servidor, aviso depois) · `E1:V21` [31:00–32:30] (a fila como amortecedor; cada consumidor no próprio ritmo; o escalar automático reage atrasado; a fila que enche mostra onde está o gargalo) · `E1:V20` [33:02] (fila + consumidor para transcodificar vídeo) · ponte `E1:V53` [07:31–08:02] (o Pix só confirma depois, pelo aviso do gateway) · S3 L04 (G7); insights I1-80 a I1-84 · RFC 9110 §15.3.3 (`202 Accepted`) · regra do curso: todo padrão assíncrono termina com "quem consome é idempotente" (mapa §6, regra 3) · E1, vídeo `E1:V21` [32:00–33:00] (profundidade da fila por tipo de job como alarme e sinal de escala) · KEDA e docs de escalar automático por métrica de fila dos provedores de nuvem · docs do RabbitMQ e do SQS (confirmação depois do trabalho; dead-letter queue) |
| Precisão (⚠ do mapa e do curso) | o especialista não fala da entrega "pelo menos uma vez" nem do consumidor idempotente: a aula fecha com essa regra · escalar automático reage com atraso: a fila segura o pico enquanto ele reage · a fila desta aula serve para aliviar carga; a mesma ferramenta serve, depois, para eventos (aula 13.2), com outro propósito |
| Aplicação de referência | o e-mail de confirmação do pedido · o relatório em PDF · o processamento de vídeo no YouTube, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um **Cliente** clica em "Gerar relatório". Um indicador de carregamento gira sem parar. No **Servidor (API)**, a conexão dessa pessoa fica pendurada como um fio esticado; outras conexões chegam e se penduram ao lado, até o servidor ganhar o halo de alerta. Um cartão com a conta: "L = λ · W → 4 pedidos/s × 30 s = 120 conexões presas" (valores de exemplo).

**NARRAÇÃO:**
Alguém pede um relatório que leva trinta segundos para ficar pronto. O indicador de carregamento gira, e a conexão fica pendurada no servidor esse tempo todo.
Agora imagine quatro pedidos de relatório por segundo. Pela Lei de Little, da primeira aula do módulo, quatro por segundo vezes trinta segundos dão cento e vinte conexões presas, ocupando memória e processos que os outros pedidos precisavam.

### 2. Espera ou recibo (≈ 1 min 10 s)

**TELA:** lado a lado de estados (P7). À esquerda, "esperar": o Cliente fica parado na frente do Servidor até o relatório sair. À direita, "recibo": o Servidor coloca uma mensagem "gerar relatório 81" na peça **Fila** e responde na hora "202 · recebido · pedido 81" (valores de exemplo). Um **worker** (a variante do Servidor com engrenagem) tira a mensagem da Fila, trabalha e grava "pronto". O Cliente consulta "pedido 81?" e recebe "pronto, baixe aqui", ou recebe um e-mail.

**NARRAÇÃO:**
A saída é trocar a espera por um **recibo**.
O servidor recebe o pedido, coloca uma mensagem numa **fila** e responde na hora: recebido, este é o número do seu pedido. No HTTP, essa resposta tem um código próprio, o **dois zero dois**, que quer dizer "aceito, mas ainda não terminado".
Em outra máquina, um **worker**, um processo que só faz isso, tira as mensagens da fila, uma por vez, e faz o trabalho pesado. Ninguém está esperando por ele, então ele pode demorar o que precisar.
Quando termina, o resultado é avisado por e-mail ou dentro do app, ou o cliente consulta o estado do pedido pelo número.
Você já viu isso como usuário. Muitas lojas, depois do "pagar", mostram "recebemos o seu pedido, vamos confirmar o pagamento". O e-mail de confirmação também sai assim. E, quando você sobe um vídeo, ele fica "em processamento" enquanto workers convertem o arquivo para vários tamanhos.

### 3. A fila como amortecedor, e o sinal certo para escalar (≈ 1 min 45 s)

**TELA:** um pico de pontos chega de uma vez: "100.000 pedidos em 1 minuto" (valores de exemplo). O Servidor responde a todos com recibos; a Fila cresce como um tanque. Os workers saem do tanque num ritmo constante. Um mostrador "mensagens na fila" sobe e depois desce. Quando sobe demais, mais dois workers entram. Depois, o cartão "fila de e-mails: 12.000 mensagens ÷ 50 por segundo = 4 min de atraso" (valores de exemplo); ao lado, o mostrador de CPU dos workers parado em "5%", com o rótulo "esperando o provedor de e-mail". Por fim, a única Fila se divide em duas: "converter vídeo" (mensagens grandes e lentas) e "e-mail de senha" (mensagens pequenas), cada uma com os seus workers.

**NARRAÇÃO:**
A fila faz mais do que liberar a requisição. Ela é um **amortecedor**.
No pico, os pedidos entram mais depressa do que os workers conseguem processar. Sem fila, essa diferença vira tempo esgotado e erro. Com fila, ela vira mensagens esperando, que os workers consomem no próprio ritmo.
E a fila ainda diz onde está o problema. O número de mensagens esperando, a **profundidade da fila**, é um ótimo sinal de saturação: se ele só cresce, faltam workers. Você escala só os workers daquela fila, e não o sistema inteiro.
Esse é o sinal para escalar, e não o processador. Um worker que envia e-mails passa quase todo o tempo esperando o provedor responder: o processador fica em cinco por cento enquanto a fila cresce. Se o escalar automático olha o processador, ele nunca dispara.
E a Lei de Little traduz a fila em atraso: doze mil mensagens, saindo a cinquenta por segundo, são quatro minutos de espera. Melhor ainda é medir a idade da mensagem mais antiga, que é o atraso que o usuário sente.
Por fim, uma fila por tipo de trabalho. Se a conversão de vídeo, que leva minutos, divide a fila com o e-mail de recuperação de senha, o e-mail espera atrás dos vídeos.
Um cuidado: o escalar automático demora alguns minutos para subir máquinas novas. A fila segura o pico enquanto ele reage.

### 4. Quem consome é idempotente (≈ 1 min)

**TELA:** um worker tira a mensagem "e-mail do pedido 81", envia o e-mail e, antes de confirmar para a Fila, cai com um ✗. A mensagem volta para a Fila; outro worker a pega e envia de novo: o Cliente recebe dois e-mails. Rebobina: agora o worker consulta uma pequena tabela "já processei 81?" antes de agir; na segunda vez, a resposta é "sim" e ele só confirma. Ao lado, a mesma cena com um aviso de pagamento chegando duas vezes do gateway.

**NARRAÇÃO:**
Agora o detalhe que separa um sistema que funciona de um que cobra duas vezes.
Quase toda fila entrega cada mensagem **pelo menos uma vez**. O worker pode fazer o trabalho e cair antes de avisar a fila que terminou. A fila, sem saber, entrega a mesma mensagem de novo.
O mesmo vale para avisos que chegam de fora. A confirmação de um Pix chega do gateway de pagamento depois, e pode chegar repetida.
Por isso a regra do curso: **todo padrão assíncrono termina com "e quem consome é idempotente"**. Idempotente quer dizer que fazer duas vezes dá o mesmo resultado que fazer uma. O jeito mais comum é guardar o identificador de cada mensagem já processada e, se ela voltar, só confirmar. Esse registro entra na mesma transação do efeito; senão, o worker pode cair entre um e outro.
A aula sete ponto cinco aprofunda a idempotência.

### 5. O que você abre mão, e quando não usar (≈ 35 s)

**TELA:** uma balança: "requisição livre, pico amortecido" × "estados novos (pendente, pronto, falhou), mais peças, mensagem repetida". Uma mensagem que falha três vezes sai da Fila principal e vai para uma Fila menor, apagada, com o rótulo "falhas: alguém olha". Embaixo, dois cartões com ✗: "login" e "conferir o estoque antes de mostrar o botão comprar".

**NARRAÇÃO:**
A troca: a requisição fica livre e o pico é amortecido, mas o sistema ganha estados novos, como pendente, pronto e falhou, e o usuário precisa ver cada um. Ganha também peças novas para operar, e mensagens repetidas para tratar. E uma mensagem que falha sempre não pode voltar para sempre: depois de algumas tentativas, ela vai para uma fila de falhas, que alguém olha.
E não use quando a pessoa precisa da resposta para continuar, como no login. Antes de criar uma fila, confira também se o trabalho é lento mesmo, ou se é só uma consulta sem índice.

### 6. Da prática (≈ 30 s)

**TELA:** a mesma peça **Fila** aparece duas vezes: à esquerda com o rótulo "aliviar carga: tarefas" e à direita, apagada, com o rótulo "eventos: módulo 13".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: sempre que uma requisição faz algo demorado que o usuário não precisa esperar, como gerar um relatório, enviar um e-mail ou converter um arquivo, jogue para uma fila.
E perceba o propósito. Aqui, a fila é usada para aliviar carga. A mesma ferramenta, mais adiante, serve para avisar outros sistemas de que algo aconteceu. É outro uso, com outras regras, e o curso trata dele no módulo de dados derivados.

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA" com o pedido: "implemente o worker desta fila, com resposta 202 e rota de estado". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "confirma a mensagem antes de fazer o trabalho? ✗" e "tenta de novo para sempre, sem fila de falhas? ✗".

**NARRAÇÃO:**
Com a IA, peça o worker, a resposta dois zero dois e a rota de estado. Ela monta isso rápido. Confira duas coisas.
Primeiro, a ordem: o worker deve fazer o trabalho e só então confirmar a mensagem. Se confirmar antes e cair no meio, a mensagem some e o trabalho nunca acontece.
Segundo, o limite de tentativas. Sem ele, uma mensagem que sempre falha volta para sempre e ocupa os workers. E peça que o escalar automático olhe a fila, não o processador.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: aceite agora com um recibo, processe depois com fila e worker, use a fila como amortecedor, e faça quem consome aguentar a mesma mensagem duas vezes.
Na próxima aula: os anti-padrões de desempenho, um por cena.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um mesmo grupo de workers atende uma única fila com "converter vídeo" (minutos cada) e "e-mail de recuperação de senha". Usuários reclamam que o e-mail de senha leva vinte minutos para chegar. Por quê, e o que você muda?
2. A fila de e-mails tem 12.000 mensagens, e os workers processam 40 por segundo. O processador deles está em 5%, e o escalar automático, configurado pelo processador, não disparou. Quanto atraso o usuário sente, e qual sinal o escalar automático deveria olhar?
3. O worker enviou o e-mail e caiu antes de confirmar a mensagem. O que acontece, e como o worker deve se proteger?

<details><summary>Respostas</summary>

1. Porque o e-mail espera na mesma fila, atrás das conversões de vídeo. Separe uma fila por tipo de trabalho, cada uma com os seus workers e a sua escala.
2. Cerca de 5 minutos (12.000 ÷ 40 = 300 s), pela Lei de Little. O worker passa o tempo esperando o provedor, então o processador não sobe. O sinal certo é a profundidade da fila, ou a idade da mensagem mais antiga: ela mostra a diferença entre o que entra e o que sai.
3. A fila entrega a mensagem de novo e outro worker envia um segundo e-mail. O worker deve ser idempotente: guardar o identificador das mensagens já processadas e, se a mesma voltar, só confirmar.
</details>

---

## Exercício (≈ 25 min, fora do vídeo)

1. Ache no clone (ou num app seu) uma ação que demora e que o usuário não precisa esperar: um e-mail, um relatório, o processamento de uma imagem.
2. Desenhe o fluxo novo com as peças da aula: Cliente, Servidor (API), Fila, worker. Escreva os estados que o usuário vai ver (pendente, pronto, falhou) e o que a tela mostra em cada um.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para implementar o fluxo com a fila que você escolher, com resposta `202` e uma rota de consulta de estado. Antes de aceitar, prove a idempotência: entregue a mesma mensagem duas vezes ao worker e confira que o efeito acontece uma vez só.
4. Rode o teste de carga contra a rota nova. O que aconteceu com o p95 dela? E com o número de mensagens na fila? Converta esse número em minutos de atraso com a Lei de Little.

## Frase-resumo

> **Aceite agora com um recibo, processe depois com fila e worker. A fila amortece o pico e mostra o gargalo. E quem consome é idempotente.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Trabalho assíncrono | trabalho feito depois da resposta, fora da requisição |
| `202 Accepted` | código HTTP para "aceito, mas ainda não terminado" |
| Fila | onde as mensagens esperam até alguém processar, em geral na ordem em que chegaram |
| Worker (consumidor) | processo que tira mensagens da fila e faz o trabalho pesado |
| Amortecedor | a fila absorvendo o pico para os workers consumirem no próprio ritmo |
| Profundidade da fila | quantas mensagens estão esperando; sinal de saturação dos workers e o sinal certo para escalá-los (melhor que o processador) |
| Idade da mensagem mais antiga | há quanto tempo espera a primeira mensagem da fila; é o atraso que o usuário sente |
| Fila de falhas (*dead-letter queue*) | para onde vai a mensagem que falhou depois de algumas tentativas, para alguém olhar |
| Entrega pelo menos uma vez | a fila garante entregar, mas pode entregar a mesma mensagem mais de uma vez |
| Idempotente | fazer duas vezes dá o mesmo resultado que fazer uma; aprofundado na aula 7.5 |
