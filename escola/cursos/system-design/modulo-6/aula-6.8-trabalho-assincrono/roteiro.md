# Aula 6.8 — Trabalho assíncrono: aceitar agora, processar depois

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~3,7 min de narração (≈ 644 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno tira o trabalho lento de dentro da requisição com fila e worker (aceitar com `202`, devolver um recibo, processar depois, avisar ou deixar consultar o estado), usa a fila como amortecedor de pico, sabe quando não usar e fecha o padrão com a regra do curso: quem consome é idempotente. |
| Pré-requisito | Aulas 6.1, 6.3 e 6.5 · Aula 1.6 (códigos HTTP) · Aula 2.2 (REST) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `9g7twJrXqoY` [33:00–35:31] (relatório pesado e pagamento tirados da requisição: fila, consumidor em outro servidor, aviso depois) · `8xFBQc1A4B8` [31:00–32:30] (a fila como amortecedor; cada consumidor no próprio ritmo; o escalar automático reage atrasado; a fila que enche mostra onde está o gargalo) · `JBivKeZVex0` [33:02] (fila + consumidor para transcodificar vídeo) · ponte `jHbI9ej5O1Y` [07:31–08:02] (o Pix só confirma depois, pelo aviso do gateway) · S3 L04 (G7); insights I1-80 a I1-84 · RFC 9110 §15.3.3 (`202 Accepted`) · regra do curso: todo padrão assíncrono termina com "quem consome é idempotente" (mapa §6, regra 3) |
| Precisão (⚠ do mapa e do curso) | o Renato não fala da entrega "pelo menos uma vez" nem do consumidor idempotente: a aula fecha com essa regra · escalar automático reage com atraso: a fila segura o pico enquanto ele reage · a fila desta aula serve para aliviar carga; a mesma ferramenta serve, depois, para eventos (aula 13.2), com outro propósito |
| Aplicação de referência | o e-mail de confirmação do pedido · o relatório em PDF · o processamento de vídeo no YouTube, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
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

### 3. A fila como amortecedor (≈ 1 min)

**TELA:** um pico de pontos chega de uma vez: "100.000 pedidos em 1 minuto" (valores de exemplo). O Servidor responde a todos com recibos; a Fila cresce como um tanque. Os workers saem do tanque num ritmo constante. Um mostrador "mensagens na fila" sobe e depois desce. Quando sobe demais, mais dois workers entram.

**NARRAÇÃO:**
A fila faz mais do que liberar a requisição. Ela é um **amortecedor**.
No pico, os pedidos entram mais depressa do que os workers conseguem processar. Sem fila, essa diferença vira tempo esgotado e erro. Com fila, ela vira mensagens esperando, que os workers consomem no próprio ritmo.
E a fila ainda diz onde está o problema. O número de mensagens esperando é um ótimo sinal de saturação: se ele só cresce, faltam workers. Você escala só os workers daquela fila, e não o sistema inteiro.
Um cuidado: o escalar automático demora alguns minutos para subir máquinas novas. A fila segura o pico enquanto ele reage.

### 4. Quem consome é idempotente (≈ 1 min)

**TELA:** um worker tira a mensagem "e-mail do pedido 81", envia o e-mail e, antes de confirmar para a Fila, cai com um ✗. A mensagem volta para a Fila; outro worker a pega e envia de novo: o Cliente recebe dois e-mails. Rebobina: agora o worker consulta uma pequena tabela "já processei 81?" antes de agir; na segunda vez, a resposta é "sim" e ele só confirma. Ao lado, a mesma cena com um aviso de pagamento chegando duas vezes do gateway.

**NARRAÇÃO:**
Agora o detalhe que separa um sistema que funciona de um que cobra duas vezes.
Quase toda fila entrega cada mensagem **pelo menos uma vez**. O worker pode fazer o trabalho e cair antes de avisar a fila que terminou. A fila, sem saber, entrega a mesma mensagem de novo.
O mesmo vale para avisos que chegam de fora. A confirmação de um Pix chega do gateway de pagamento depois, e pode chegar repetida.
Por isso a regra do curso: **todo padrão assíncrono termina com "e quem consome é idempotente"**. Idempotente quer dizer que fazer duas vezes dá o mesmo resultado que fazer uma. O jeito mais comum é guardar o identificador de cada mensagem já processada e, se ela voltar, só confirmar.
A aula sete ponto cinco aprofunda a idempotência.

### 5. O que você abre mão, e quando não usar (≈ 35 s)

**TELA:** uma balança: "requisição livre, pico amortecido" × "estados novos (pendente, pronto, falhou), mais peças, mensagem repetida". Embaixo, dois cartões com ✗: "login" e "conferir o estoque antes de mostrar o botão comprar".

**NARRAÇÃO:**
A troca: a requisição fica livre e o pico é amortecido, mas o sistema ganha estados novos, como pendente, pronto e falhou, e o usuário precisa ver cada um. Ganha também peças novas para operar, e mensagens repetidas para tratar.
E não use quando a pessoa precisa da resposta para continuar, como no login. Antes de criar uma fila, confira também se o trabalho é lento mesmo, ou se é só uma consulta sem índice.

### 6. Da prática (≈ 30 s)

**TELA:** a mesma peça **Fila** aparece duas vezes: à esquerda com o rótulo "aliviar carga: tarefas" e à direita, apagada, com o rótulo "eventos: módulo 13".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: sempre que uma requisição faz algo demorado que o usuário não precisa esperar, como gerar um relatório, enviar um e-mail ou converter um arquivo, jogue para uma fila.
E perceba o propósito. Aqui, a fila é usada para aliviar carga. A mesma ferramenta, mais adiante, serve para avisar outros sistemas de que algo aconteceu. É outro uso, com outras regras, e o curso trata dele no módulo de dados derivados.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: aceite agora com um recibo, processe depois com fila e worker, use a fila como amortecedor, e faça quem consome aguentar a mesma mensagem duas vezes.
Na próxima aula: os anti-padrões de desempenho, um por cena.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O que a resposta `202` diz ao cliente, e o que ele faz depois para saber o resultado?
2. Por que o número de mensagens esperando na fila é um bom sinal de saturação?
3. O worker enviou o e-mail e caiu antes de confirmar a mensagem. O que acontece, e como o worker deve se proteger?

<details><summary>Respostas</summary>

1. Que o pedido foi aceito, mas ainda não terminou. Depois, o cliente consulta o estado pelo número do pedido, ou recebe um aviso (e-mail, notificação no app).
2. Porque ele mostra a diferença entre o que entra e o que os workers conseguem processar: se só cresce, faltam workers naquela fila.
3. A fila entrega a mensagem de novo e outro worker envia um segundo e-mail. O worker deve ser idempotente: guardar o identificador das mensagens já processadas e, se a mesma voltar, só confirmar.
</details>

---

## Exercício (≈ 25 min, fora do vídeo)

1. Ache no clone (ou num app seu) uma ação que demora e que o usuário não precisa esperar: um e-mail, um relatório, o processamento de uma imagem.
2. Desenhe o fluxo novo com as peças da aula: Cliente, Servidor (API), Fila, worker. Escreva os estados que o usuário vai ver (pendente, pronto, falhou) e o que a tela mostra em cada um.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para implementar o fluxo com a fila que você escolher, com resposta `202` e uma rota de consulta de estado. Antes de aceitar, prove a idempotência: entregue a mesma mensagem duas vezes ao worker e confira que o efeito acontece uma vez só.
4. Rode o teste de carga contra a rota nova. O que aconteceu com o p95 dela? E com o número de mensagens na fila?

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
| Profundidade da fila | quantas mensagens estão esperando; sinal de saturação dos workers |
| Entrega pelo menos uma vez | a fila garante entregar, mas pode entregar a mesma mensagem mais de uma vez |
| Idempotente | fazer duas vezes dá o mesmo resultado que fazer uma; aprofundado na aula 7.5 |
