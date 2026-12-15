# Aula 6.8 — Trabalho assíncrono: aceitar agora, processar depois

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~12,2 min de narração (≈ 2.137 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação; por bloco: básico, Da prática e fechamento 813 · Aprofundando 1.013 · Com a IA 311 |
| Objetivo | Ao final, o aluno tira o trabalho lento de dentro da requisição com fila e worker (aceitar com `202`, devolver um recibo, processar depois, avisar ou deixar consultar o estado), usa a fila como amortecedor de pico, sabe quando não usar e fecha o padrão com a regra do curso: quem consome é idempotente; escala os workers pela profundidade da fila (e pela idade da mensagem mais antiga), não pelo processador, separa uma fila por tipo de trabalho e manda para uma fila de falhas a mensagem que falha sempre. |
| Pré-requisito | Aulas 6.1, 6.3 e 6.5 · Aula 1.6 (códigos HTTP) · Aula 2.2 (REST) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V32` [33:00–35:31] (relatório pesado e pagamento tirados da requisição: fila, consumidor em outro servidor, aviso depois) · `E1:V21` [31:00–32:30] (a fila como amortecedor; cada consumidor no próprio ritmo; o escalar automático reage atrasado; a fila que enche mostra onde está o gargalo) · `E1:V20` [33:02] (fila + consumidor para transcodificar vídeo) · ponte `E1:V53` [07:31–08:02] (o Pix só confirma depois, pelo aviso do gateway) · S3 L04 (G7); insights I1-80 a I1-84 · RFC 9110 §15.3.3 (`202 Accepted`) · regra do curso: todo padrão assíncrono termina com "quem consome é idempotente" (mapa §6, regra 3) · E1, vídeo `E1:V21` [32:00–33:00] (profundidade da fila por tipo de job como alarme e sinal de escala) · KEDA e docs de escalar automático por métrica de fila dos provedores de nuvem · docs do RabbitMQ e do SQS (confirmação depois do trabalho; dead-letter queue) · **Checagem de fatos 2026-12-15:** Amazon SQS, prazo de invisibilidade padrão de 30 s (máximo 12 h): https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html (lido 2026-12-15); Stripe, cabeçalho `Idempotency-Key`, repetição devolve a resposta salva: https://docs.stripe.com/api/idempotent_requests (lido 2026-12-15) |
| Precisão (⚠ do mapa e do curso) | o especialista não fala da entrega "pelo menos uma vez" nem do consumidor idempotente: a aula fecha com essa regra · escalar automático reage com atraso: a fila segura o pico enquanto ele reage · a fila desta aula serve para aliviar carga; a mesma ferramenta serve, depois, para eventos (aula 13.2), com outro propósito |
| Aplicação de referência | o e-mail de confirmação do pedido · o relatório em PDF · o processamento de vídeo no YouTube, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; são as perguntas P10, P14 e P15 do banco `banco-de-perguntas.md`, que tem 16 perguntas com gabarito |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos e banco de 16 perguntas; correção de precisão no §4 (o registro na mesma transação só vale quando o efeito é no banco; e-mail e cobrança vão para o A2); Para aprofundar A1 (confirmação e prazo de invisibilidade), A2 (idempotência com efeito fora do banco), A3 (recibo, rota de estado e aviso), A4 (contas da fila e onde olhar), A5 (como provar a idempotência); glossário ganha confirmação, prazo de invisibilidade e chave de idempotência; ponteiros no teste; narração 892 → 897 palavras · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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
Por isso a regra do curso: **todo padrão assíncrono termina com "e quem consome é idempotente"**. Idempotente quer dizer que fazer duas vezes dá o mesmo resultado que fazer uma. O jeito mais comum é guardar o identificador de cada mensagem já processada e, se ela voltar, só confirmar. Quando o efeito é gravar no banco, esse registro entra na mesma transação; senão, o worker pode cair entre um e outro.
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

### 7. Aprofundando (≈ 5 min 50 s)

**TELA:** o título "Aprofundando" entra, com cinco cartões numerados: "A1 · confirmação e prazo de invisibilidade", "A2 · idempotência com efeito fora do banco", "A3 · o recibo por dentro", "A4 · as contas da fila", "A5 · provar a idempotência".

**NARRAÇÃO:**
Até aqui, o básico. Agora, o funcionamento por dentro e o como fazer.
Por que a mesma mensagem chega duas vezes. Como ser idempotente quando o efeito está fora do seu banco. O recibo por dentro. As contas da fila. E como provar que o worker é idempotente.

#### A1 — Por que a mesma mensagem chega duas vezes: confirmação e prazo de invisibilidade

**TELA:** um worker tira a mensagem "e-mail do pedido 81" da **Fila**. A mensagem não some: fica na fila, apagada, esperando um sinal. O worker termina e manda "terminei (*ack*)"; só então a mensagem é apagada de vez. Rótulo: "confirmação".

**NARRAÇÃO:**
Quando um worker tira uma mensagem da fila, a fila ainda não a apaga. Ela espera a **confirmação**, em inglês *ack*: o aviso de "terminei". Só então apaga.
Se a confirmação não chega, a fila entrega a mensagem de novo. E isso acontece de dois jeitos.

**TELA:** dois casos lado a lado. À esquerda, "RabbitMQ: o worker cai": a conexão dele se rompe sem confirmar, e a mensagem volta para outro worker. À direita, "Amazon SQS: o worker demora": a mensagem fica escondida por um relógio "prazo de invisibilidade: 30 s (padrão)"; o trabalho leva "45 s" (valor de exemplo); aos 30 s a mensagem reaparece e um segundo worker a pega, **enquanto o primeiro ainda trabalha**. Os dois enviam o e-mail.

**NARRAÇÃO:**
O primeiro: o worker cai. Em filas como o RabbitMQ, se a conexão do worker fecha sem confirmar, a mensagem volta para a fila e vai para outro worker.
O segundo: o worker demora demais. Em filas como o Amazon SQS, a mensagem entregue fica escondida dos outros workers por um **prazo de invisibilidade**. O padrão é de trinta segundos.
Se o worker não confirma nesse prazo, a mensagem reaparece, e outro worker a pega, **mesmo que o primeiro continue trabalhando**.
Um trabalho que leva quarenta e cinco segundos, com um prazo de trinta, é feito duas vezes. Sem nenhuma queda.

**TELA:** duas regras em cartões. "Confirme depois do trabalho" (confirmar antes: "no máximo uma vez" → a mensagem some se o worker cair). "Prazo de invisibilidade > trabalho mais demorado, com folga" + "e, mesmo assim, idempotente".

**NARRAÇÃO:**
Daí saem duas regras.
Confirme depois do trabalho. Confirmar antes troca "pelo menos uma vez" por "no máximo uma vez": se o worker cair no meio, a mensagem some, e o trabalho nunca acontece.
E o prazo de invisibilidade tem de ser maior que o trabalho mais demorado, com folga. Mesmo assim, o worker precisa ser idempotente, porque ele ainda pode cair.

#### A2 — Idempotência quando o efeito está fora do banco

**TELA:** à esquerda, "efeito no seu banco": uma transação com duas linhas, "gravar o resultado" e "gravar o identificador da mensagem", envolvidas numa só moldura: "ou os dois, ou nenhum" ✓. À direita, "efeito lá fora": o worker envia um e-mail a um provedor externo e, só depois, grava "enviado" no banco. Entre os dois, um intervalo na cor de alerta: "e se cair aqui?".

**NARRAÇÃO:**
Na aula, o worker guarda o identificador da mensagem na **mesma transação** do efeito. Isso funciona quando o efeito é gravar no seu banco: ou os dois ficam gravados, ou nenhum.
Mas enviar um e-mail, ou cobrar um cartão, acontece em **outro** sistema. E uma transação do seu banco não desfaz um e-mail enviado.
Há sempre um instante entre "o efeito aconteceu lá fora" e "eu anotei aqui". E o worker pode cair bem nele.

**TELA:** um pedido de cobrança com o cabeçalho `Idempotency-Key: pedido-81-cobranca`. Ele chega duas vezes ao gateway (exemplo: Stripe); a segunda volta com o mesmo resultado da primeira e nenhuma cobrança nova. Ao lado, riscado na cor de alerta: `Idempotency-Key: <gerado na hora>`.

**NARRAÇÃO:**
A primeira saída: se o serviço externo aceita uma **chave de idempotência**, use.
Vários gateways de pagamento aceitam um identificador único junto com o pedido. A Stripe, por exemplo, pelo cabeçalho `Idempotency-Key`. Se o mesmo identificador chega duas vezes, a segunda cobrança não acontece, e o serviço devolve o resultado da primeira.
Use um identificador estável, como "pedido oitenta e um, cobrança". Nunca um gerado na hora: esse muda a cada tentativa, e não protege nada.

**TELA:** um registro com dois estados: "enviando" (antes) e "enviado" (depois). O worker cai entre os dois: um ponto de interrogação. Dois caminhos: "e-mail de confirmação → reenvie (repetido raro é aceitável)" e "cobrança → pare; vai para a fila de falhas, alguém confere".

**NARRAÇÃO:**
A segunda saída, se o serviço não aceita a chave: escolha de que lado errar.
Anote "enviando" antes, e "enviado" depois. Se o worker cair no meio, você não sabe se o efeito aconteceu.
Para um e-mail de confirmação, um repetido raro é aceitável: reenvie.
Para uma cobrança, não é: pare, e deixe a mensagem para alguém conferir, na fila de falhas.
A aula sete ponto cinco aprofunda a idempotência.

#### A3 — O recibo, por dentro: `202`, rota de estado e aviso

**TELA:** uma troca de pedidos e respostas, linha a linha:

```
POST /relatorios            →  202 Accepted
                               Location: /relatorios/81
GET  /relatorios/81         →  200 {"estado": "pendente"}
GET  /relatorios/81         →  200 {"estado": "pronto", "arquivo": "/relatorios/81.pdf"}
```

Depois, uma linha do tempo de estados com datas: "pendente → processando → pronto", e um ramo "falhou (motivo)".

**NARRAÇÃO:**
A resposta dois zero dois deve dizer ao cliente onde acompanhar o pedido. O jeito comum é devolver, no corpo ou no cabeçalho `Location`, o endereço de uma **rota de estado**.
Na tela: o pedido de relatório volta com dois zero dois e o endereço "relatórios barra oitenta e um". O cliente pergunta nesse endereço e recebe "pendente". Pergunta de novo e recebe "pronto", com o link do arquivo.
O pedido passa por estados com nome. **Pendente**: está na fila. **Processando**: um worker pegou. **Pronto**. E **falhou**, com um motivo que o usuário entende.
Cada estado é uma linha gravada no banco, com data. Assim, dá para medir quanto tempo cada pedido ficou em cada um.

**TELA:** dois jeitos de saber que terminou. "Consulta de tempos em tempos": a tela pergunta a cada poucos segundos (relatório, upload). "Aviso": um e-mail, uma notificação no app, ou o **Servidor (API)** chamando um endereço do sistema do cliente.

**NARRAÇÃO:**
E como o cliente fica sabendo que terminou? De dois jeitos.
Consultando de tempos em tempos: a tela pergunta a cada poucos segundos. É simples, e serve para relatório e para upload.
Ou recebendo um aviso: por e-mail, por notificação no app, ou por uma chamada do seu servidor a um endereço do cliente, para sistemas que se integram com o seu.

#### A4 — As contas da fila

**TELA:** três contas em cartões, uma por vez (valores de exemplo):
1. "atraso ≈ mensagens na fila ÷ saída por segundo" → "9.000 ÷ 30/s = 300 s = 5 min".
2. "crescimento = entrada − saída" → "70/s − 50/s = +20/s = +1.200/min"; a fila cresce como um tanque e o atraso sobe junto.
3. "workers = entrada/s × segundos por mensagem" → "20/s × 0,5 s = 10 ocupados; com folga, 13 ou 14".

**NARRAÇÃO:**
Três contas resolvem quase tudo. Todas saem da Lei de Little, da aula seis ponto um.
A primeira é o atraso de quem acabou de entrar: as mensagens na fila divididas pelas mensagens processadas por segundo. Nove mil mensagens saindo a trinta por segundo são trezentos segundos. Cinco minutos.
A segunda: a fila cresce quando entra mais do que sai. O crescimento por segundo é a entrada menos a saída. Entram setenta por segundo e saem cinquenta: a fila cresce vinte por segundo, mil e duzentas por minuto. Enquanto isso durar, o atraso só aumenta. E a primeira conta vira só uma estimativa do momento.
A terceira é quantos workers você precisa: as mensagens que entram por segundo, vezes os segundos de trabalho de cada uma, porque cada worker faz uma por vez. Vinte mensagens por segundo, de meio segundo cada, ocupam dez workers o tempo todo. Com folga, treze ou quatorze.

**TELA:** dois painéis. "Amazon SQS": `ApproximateNumberOfMessagesVisible` (profundidade) e `ApproximateAgeOfOldestMessage` (idade). "RabbitMQ, tela de administração": por fila, "*ready*" (prontas) e "*unacked*" (entregues sem confirmação).

**NARRAÇÃO:**
E onde olhar? Toda fila mostra a profundidade. Quase todas mostram também a idade da mensagem mais antiga.
No Amazon SQS, por exemplo, são as duas métricas da tela: o número aproximado de mensagens visíveis, e a idade aproximada da mais antiga.
No RabbitMQ, a tela de administração mostra, por fila, as mensagens prontas e as entregues sem confirmação.
Se a sua fila é outra, procure esses dois números no painel dela.

#### A5 — Como provar que o worker é idempotente

**TELA:** um teste em quatro passos que se marcam um a um: "1 · publicar a **mesma** mensagem duas vezes (mesmo identificador)" · "2 · o worker processa as duas" · "3 · contar o efeito: linhas gravadas, e-mails no **provedor falso**, cobranças no gateway de teste" · "4 · passa se o efeito = 1 e a segunda só foi confirmada". Depois, a versão "cai no meio": um erro forçado entre o efeito e a confirmação, a mensagem volta, e o contador do efeito continua em 1.

**NARRAÇÃO:**
O exercício pede a prova. O jeito mais simples tem quatro passos.
Um: publique a **mesma** mensagem duas vezes na fila, com o mesmo identificador. No código do teste, é chamar a função de publicar duas vezes, com o mesmo conteúdo.
Dois: deixe o worker processar as duas.
Três: conte o efeito. Quantas linhas foram gravadas. Quantos e-mails o **provedor falso** recebeu: no teste, o envio de e-mail é trocado por um falso, que só conta. E quantas cobranças o gateway de teste registrou.
Quatro: o teste passa se o efeito aconteceu **uma** vez, e a segunda mensagem foi só confirmada.
Faça também a versão "cai no meio". Faça o worker gerar um erro depois do efeito e antes da confirmação. Deixe a mensagem voltar. E confira que o efeito não se repetiu.

### 8. Com a IA (≈ 1 min 45 s)

**TELA:** o título "Com a IA" entra com dois cartões: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". No canto, um lembrete fixo: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula de novo, desta vez feita com um assistente de IA. Aqui, o Claude Code; serve o que você usa.
A IA executa. Quem julga o que ela devolve é você.

#### IA1 — o básico com a IA

**TELA:** o terminal do Claude Code. O pedido aparece digitado:

```
> O botão "gerar relatório" leva 40 s e às vezes dá tempo esgotado.
> O login leva 2 s. Como resolvo com trabalho assíncrono?
```

A resposta entra (exemplo plausível, resumido):

```
Relatório: ponha uma mensagem na fila e responda 202 com o número do pedido;
um worker gera o arquivo e o cliente consulta o estado.
Login: use a mesma fila, para a tela responder na hora.
Escale os workers pelo uso de processador.
A fila entrega cada mensagem exatamente uma vez.
```

O cartão "confira" marca: as duas primeiras linhas com ✓; "login na fila" com ✗ na cor de alerta, "a pessoa precisa da resposta para continuar (§5)"; "processador" com ✗, "profundidade da fila e idade da mais antiga (§3)"; "exatamente uma vez" com ✗, "pelo menos uma vez → quem consome é idempotente (§4)".

**NARRAÇÃO:**
Comece pelo básico. Descreva o relatório lento e o login, e pergunte como resolver.
O recibo do relatório está certo: fila, dois zero dois, worker e consulta do estado.
O login não vai para a fila. A pessoa precisa da resposta para continuar. Antes, confira se os dois segundos não são só uma consulta sem índice.
Escalar pelo processador é o sinal errado. Um worker que espera o provedor fica em cinco por cento enquanto a fila cresce. O sinal é a profundidade da fila.
E a última frase é a mais perigosa. Quase toda fila entrega **pelo menos** uma vez. Quem consome precisa ser idempotente.

#### IA2 — aprofundando com a IA

**TELA:** um segundo pedido: "> Implemente o worker do relatório no SQS, com resposta 202, rota de estado e a cobrança do plano no gateway." A resposta (trecho):

```
fila = sqs.create_queue(QueueName="relatorios")          # prazo padrão: 30 s

def worker(msg):
    sqs.delete_message(msg)                               # confirma
    gerar_relatorio(msg.pedido_id)                        # leva ~45 s
    gateway.cobrar(valor, idempotency_key=str(uuid4()))
    # em caso de erro: tenta de novo, sem limite
```

O cartão "confira" acende quatro itens, um de cada vez: "confirma antes do trabalho? ✗ → no máximo uma vez, a mensagem some (A1)"; "prazo de 30 s para trabalho de 45 s? ✗ → feito duas vezes, sem queda (A1)"; "chave gerada na hora? ✗ → `pedido-81-cobranca` (A2)"; "tenta para sempre? ✗ → limite de tentativas e fila de falhas (§5)".

**NARRAÇÃO:**
Agora, o Aprofundando. Peça o worker, a resposta dois zero dois, a rota de estado e a cobrança. Ela monta isso rápido. Confira quatro coisas.
A ordem. O worker deve fazer o trabalho e só então confirmar a mensagem. Se confirmar antes e cair no meio, a mensagem some e o trabalho nunca acontece.
O prazo. A fila foi criada com o prazo de invisibilidade padrão, trinta segundos, e o relatório leva quarenta e cinco. Ele é feito duas vezes, sem nenhuma queda.
A chave da cobrança. Gerada na hora, ela muda a cada tentativa e não protege nada. Use uma estável, como "pedido oitenta e um, cobrança".
E o limite de tentativas. Sem ele, uma mensagem que sempre falha volta para sempre e ocupa os workers. Depois de algumas, ela vai para a fila de falhas.
Por fim, peça o teste que prova a idempotência: a mesma mensagem duas vezes, e o efeito uma vez só.
A IA montou o worker em segundos. Quem achou a cobrança em dobro foi você.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: aceite agora com um recibo, processe depois com fila e worker, use a fila como amortecedor, e faça quem consome aguentar a mesma mensagem duas vezes.
Na próxima aula: os anti-padrões de desempenho, um por cena.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um mesmo grupo de workers atende uma única fila com "converter vídeo" (minutos cada) e "e-mail de recuperação de senha". Usuários reclamam que o e-mail de senha leva vinte minutos para chegar. Por quê, e o que você muda? (→ §3)
2. A fila de e-mails tem 12.000 mensagens, e os workers processam 40 por segundo. O processador deles está em 5%, e o escalar automático, configurado pelo processador, não disparou. Quanto atraso o usuário sente, e qual sinal o escalar automático deveria olhar? (→ §3, A4)
3. O worker enviou o e-mail e caiu antes de confirmar a mensagem. O que acontece, e como o worker deve se proteger? (→ §4, A2)

<details><summary>Respostas</summary>

1. Porque o e-mail espera na mesma fila, atrás das conversões de vídeo. Separe uma fila por tipo de trabalho, cada uma com os seus workers e a sua escala (ver §3).
2. Cerca de 5 minutos (12.000 ÷ 40 = 300 s), pela Lei de Little. O worker passa o tempo esperando o provedor, então o processador não sobe. O sinal certo é a profundidade da fila, ou a idade da mensagem mais antiga: ela mostra a diferença entre o que entra e o que sai (ver §3 e A4).
3. A fila entrega a mensagem de novo e outro worker envia um segundo e-mail. O worker deve ser idempotente: guardar o identificador das mensagens já processadas e, se a mesma voltar, só confirmar (ver §4). Como o efeito é um e-mail, fora do banco, o registro não entra numa transação com o envio: se o provedor aceita uma chave de idempotência, use; senão, um e-mail repetido raro é o lado aceitável do erro (ver A2).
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
| Confirmação (*ack*) | o aviso do worker à fila de que terminou; só depois dele a fila apaga a mensagem |
| Prazo de invisibilidade (*visibility timeout*) | tempo em que a mensagem entregue fica escondida dos outros workers; se a confirmação não chega nesse prazo, ela volta para a fila |
| Chave de idempotência | identificador único que o worker manda junto com um pedido a um serviço externo, para que o serviço reconheça e ignore a repetição |
