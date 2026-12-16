# Banco de perguntas — Aula 6.8 — Trabalho assíncrono: aceitar agora, processar depois

> Documentação interna (não exibida ao aluno). Feito com a skill `escola-conteudo-e-perguntas` (revisão 2, 2026-12-15). Ponteiros: `→ §n` = seção "### n." do roteiro; `→ An` = parte "#### An" da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula ANTERIOR (nunca posterior). Números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- trabalho lento dentro da requisição prende conexão, memória e processo → §1
- recibo: `202 Accepted`, número do pedido, processar depois → §2
- fila, worker (consumidor) → §2
- rota de estado e estados com nome (pendente, processando, pronto, falhou); aviso × consulta → §2, A3
- fila como amortecedor de pico → §3
- profundidade da fila e idade da mensagem mais antiga → §3
- uma fila por tipo de trabalho → §3
- escalar automático reage com atraso; a fila segura o pico → §3
- entrega pelo menos uma vez → §4
- confirmação (*ack*) e prazo de invisibilidade → A1
- consumidor idempotente; registro do identificador → §4
- idempotência com efeito fora do banco; chave de idempotência → A2
- fila de falhas → §5
- fila para aliviar carga × fila para eventos (Módulo 13) → §6

**2. Números e contas**
- conexões presas = pedidos por segundo × segundos de espera (Lei de Little) → §1 (Little: aula 6.1 §3)
- atraso ≈ mensagens na fila ÷ saída por segundo → §3, A4
- crescimento da fila = entrada − saída → A4
- workers necessários = entrada por segundo × segundos por mensagem → A4

**3. Como fazer**
- devolver `202` com o endereço da rota de estado (`Location`) → A3
- onde ver profundidade e idade (ex.: métricas do SQS, tela do RabbitMQ) → A4
- configurar o escalar automático pela fila, não pelo processador → §3, §8
- ordem: trabalho, depois confirmação; limite de tentativas e fila de falhas → §8, §5, A1
- prazo de invisibilidade maior que o trabalho mais demorado → A1
- provar a idempotência (mesma mensagem duas vezes; versão "cai no meio") → A5
- teste de carga e p95 da rota nova (exercício, passo 4) → aula 6.1 §3 e exercício; aula 6.2 §3

**4. Julgamento**
- usar fila quando o usuário não precisa da resposta para continuar; não usar no login → §5
- antes da fila, conferir se o lento não é só falta de índice → §5 (índices: aula 3.4)
- o sinal de escala é a fila, não o processador (worker que espera o provedor) → §3
- com efeito fora do banco, escolher de que lado errar (e-mail repetido aceitável; cobrança não) → A2
- o preço: estados novos para o usuário ver, peças novas, mensagens repetidas → §5

**5. Crenças erradas**
- "a fila nunca entrega a mesma mensagem duas vezes" — entrega pelo menos uma vez; o worker cai antes de confirmar → §4, A1
- "processador baixo nos workers quer dizer que sobram workers" — o worker de e-mail espera o provedor a 5% de CPU enquanto a fila cresce → §3
- "confirmar logo ao receber é mais seguro" — se cair no meio, a mensagem some → §8, A1
- "o escalar automático absorve o pico sozinho" — ele leva minutos; quem segura o pico é a fila → §3
- "gravar o identificador na mesma transação resolve qualquer efeito" — um e-mail enviado não volta com o rollback → A2
- "fila resolve qualquer lentidão" — às vezes é só uma consulta sem índice → §5
- "sem queda não há duplicata" — trabalho mais longo que o prazo de invisibilidade é entregue de novo → A1

**6. Casos reais**
- comportamento público de produtos: "recebemos o seu pedido, vamos confirmar o pagamento"; vídeo "em processamento" depois do upload; e-mail de confirmação → §2
- o aviso de pagamento (Pix) chega do gateway depois e pode chegar repetido → §4
- comportamento documentado: prazo de invisibilidade padrão de 30 s no Amazon SQS; RabbitMQ devolve à fila a mensagem não confirmada quando a conexão fecha; `Idempotency-Key` da Stripe → A1, A2

**7. Ligações**
- vem de: aula 6.1 §3 (Lei de Little), aula 6.3 (saturação), aula 6.5 (escalar cópias), aula 1.6 §3 (códigos de status), aula 2.2 (REST), aula 3.4 (índices)
- vai para: 6.9 (a fila corta a cascata de falhas), 7.4 (tentativas), 7.5 (idempotência), 13.2 (fila para eventos) — só nomear
- confunde-se com: escalar automático (complementa, não substitui a fila); fila de tarefas × fila de eventos; `202` × `201`

**Lacunas encontradas e o que foi feito:**
- **erro de precisão:** o §4 dizia que o registro da mensagem "entra na mesma transação do efeito", mas o exemplo da cena é um e-mail, que não entra numa transação do banco → narração corrigida ("quando o efeito é gravar no banco") e A2;
- o mecanismo da entrega repetida (confirmação, prazo de invisibilidade) não estava explicado → A1;
- a rota de estado e o `Location` do `202` só eram citados → A3;
- as contas de crescimento da fila e de quantos workers, e onde ver a profundidade e a idade, não existiam → A4;
- o exercício pede "prove a idempotência" sem ensinar como → A5.

## Objetivos

Ao final, o aluno consegue…
- **O1** · explicar por que um trabalho lento dentro da requisição prejudica os outros pedidos e como o recibo resolve;
- **O2** · calcular conexões presas, atraso da fila, crescimento da fila e quantos workers são necessários;
- **O3** · decidir quando tirar um trabalho da requisição e quando não (login, consulta sem índice);
- **O4** · encontrar e usar o sinal certo para escalar os workers (profundidade e idade, não o processador);
- **O5** · diferenciar os papéis de fila por tipo de trabalho, fila de falhas e limite de tentativas;
- **O6** · explicar a entrega "pelo menos uma vez" e tornar o worker idempotente, inclusive quando o efeito é fora do banco;
- **O7** · criticar um worker (escrito pela IA ou não) pela ordem da confirmação e pelo limite de tentativas.

## Banco de perguntas

**P1 · O1 · explicar · → §1, §2**
Explique com suas palavras por que um relatório de 30 segundos gerado dentro da requisição pode deixar lenta a tela de **outro** usuário, que só quer ver a lista de produtos. E o que muda com o recibo?
- *Gabarito:* cada relatório prende uma conexão, memória e um processo do servidor durante todo o tempo; com vários pedidos, esses recursos acabam e a lista de produtos espera a vez. Com o recibo, o servidor só coloca a mensagem na fila e responde `202` na hora: o recurso é liberado em milissegundos, e o trabalho pesado vai para um worker, em outra máquina.
- *Erro típico:* "a outra tela fica lenta porque o relatório usa muito processador". Pode até usar, mas o efeito da aula é a ocupação: a conexão presa esperando, mesmo sem processador.

**P2 · O2 · calcular · → §1; aula 6.1 §3**
Uma rota de exportação demora 45 segundos e recebe 6 pedidos por segundo no horário de pico. O servidor tem um grupo de 100 conexões com o banco, e cada exportação segura uma conexão o tempo todo. Quantas conexões ficariam presas, e o que acontece?
- *Gabarito:* 6 × 45 = **270** exportações em andamento, cada uma segurando uma conexão. O grupo tem 100: as exportações sozinhas já pedem quase o triplo, e o resto do app fica sem conexão. É o caso de tirar a exportação da requisição.
- *Erro típico:* esquecer que a conta é vazão × tempo e responder "6 conexões, uma por pedido por segundo".

**P3 · O2 · calcular · → A4**
Numa promoção, entram 90 mensagens por segundo na fila de e-mails e os workers processam 60 por segundo. A promoção dura 15 minutos. Quantas mensagens se acumulam? Depois que a entrada cai para 20 por segundo, quanto tempo a fila leva para esvaziar?
- *Gabarito:* cresce 90 − 60 = 30 por segundo; em 900 s, **27.000** mensagens. Depois, sai 60 e entra 20: a fila diminui 40 por segundo → 27.000 ÷ 40 = 675 s, **cerca de 11 minutos**.
- *Erro típico:* dividir 27.000 por 60 (só a saída) e achar 7,5 minutos. Enquanto a fila esvazia, continua entrando mensagem.

**P4 · O2 · calcular · → A4**
Chegam 12 pedidos de relatório por minuto, e cada relatório leva 40 segundos de trabalho de um worker. Quantos workers ficam ocupados o tempo todo, no mínimo?
- *Gabarito:* 12 por minuto = 0,2 por segundo; 0,2 × 40 = **8 workers** ocupados o tempo todo. Com folga para variação, uns 10 ou 11.
- *Erro típico:* misturar unidades (12 × 40 = 480 workers). A entrada precisa estar na mesma unidade de tempo do trabalho.

**P5 · O4 · achar · → A4, §3**
O seu chefe pergunta se os workers de e-mail estão dando conta. Que dois números você procura no painel da fila, e o que cada um responde?
- *Gabarito:* a **profundidade** (mensagens esperando: se só cresce, faltam workers) e a **idade da mensagem mais antiga** (o atraso que o usuário sente). No SQS, `ApproximateNumberOfMessagesVisible` e `ApproximateAgeOfOldestMessage`; no RabbitMQ, as mensagens prontas (*ready*) na tela da fila.
- *Erro típico:* olhar o processador dos workers. Um worker que espera o provedor fica com o processador baixo enquanto a fila cresce.

**P6 · O6 · diferenciar · → §8, A1**
Qual a diferença entre o worker que confirma a mensagem **ao receber** e o que confirma **depois do trabalho**? O que cada um arrisca quando cai no meio?
- *Gabarito:* confirmar ao receber dá "no máximo uma vez": se cair no meio, a fila já apagou a mensagem, e o trabalho nunca acontece (perda silenciosa). Confirmar depois dá "pelo menos uma vez": se cair, a mensagem volta e o trabalho pode ser feito duas vezes, por isso o worker precisa ser idempotente.
- *Erro típico:* "confirmar logo evita duplicata, então é mais seguro". Troca a duplicata, que dá para tratar, pela perda, que ninguém vê.

**P7 · O3 · decidir · → §5, §2**
Para cada ação, diga se vai para uma fila com recibo ou fica dentro da requisição, e por quê: (a) entrar na conta com e-mail e senha; (b) gerar o extrato anual em PDF; (c) redimensionar a foto de perfil para três tamanhos; (d) conferir se há estoque antes de mostrar o botão "comprar".
- *Gabarito:* (a) requisição: a pessoa precisa da resposta para continuar. (b) fila: é lento e a pessoa pode receber depois. (c) fila: o usuário não precisa esperar a conversão; a tela mostra a foto original até a nova ficar pronta. (d) requisição: a tela depende da resposta para mostrar o botão.
- *Erro típico:* mandar o login para a fila "porque assim o servidor fica livre". Quem precisa da resposta para seguir não pode receber um recibo.

**P8 · O3 · decidir · → §5; aula 3.4**
A busca de produtos leva 8 segundos. Um colega propõe: "vamos jogar a busca para uma fila e avisar o usuário quando terminar". O que você confere antes, e por quê?
- *Gabarito:* primeiro, se o trabalho é lento mesmo ou é só uma consulta sem índice (aula 3.4): uma busca não deveria levar 8 segundos. Além disso, o usuário precisa do resultado para continuar, então a busca é justamente o caso em que a fila não serve.
- *Erro típico:* aceitar a fila. Ela esconde um problema de consulta e piora a experiência: ninguém quer receber um e-mail com o resultado da busca.

**P9 · O6 · decidir · → A2, §4**
Um worker cobra o cartão do cliente pelo gateway de pagamento e depois grava "pago" no banco. Ele pode cair entre a cobrança e a gravação. Como você evita cobrar duas vezes quando a mensagem voltar?
- *Gabarito:* a cobrança acontece no gateway, fora do banco, então gravar o identificador "na mesma transação" não cobre o efeito. Mande ao gateway uma **chave de idempotência** estável (ex.: "pedido 81 · cobrança"), se ele aceitar: na segunda vez, o gateway reconhece e devolve o resultado da primeira. Se não aceitar, não cobre de novo às cegas: mande a mensagem para conferência (fila de falhas).
- *Erro típico:* "guardo o id da mensagem antes de cobrar". Se cair depois de guardar e antes de cobrar, o cliente nunca é cobrado; se guardar depois, volta o problema da cobrança dupla. O instante entre os dois sistemas não some.

**P10 · O5 · decidir · → §3** *(teste da aula, pergunta 1)*
Um mesmo grupo de workers atende uma única fila com "converter vídeo" (minutos cada) e "e-mail de recuperação de senha". Usuários reclamam que o e-mail de senha leva vinte minutos para chegar. Por quê, e o que você muda?
- *Gabarito:* o e-mail espera na mesma fila, atrás das conversões de vídeo. Separe uma fila por tipo de trabalho, cada uma com os seus workers e a sua escala.
- *Erro típico:* "pôr mais workers". Ajuda um pouco, mas o e-mail continua atrás de vídeos de minutos; o problema é a mistura, não a quantidade.

**P11 · O6 · refutar · → §4, A1**
Um colega diz: "A nossa fila é confiável. Ela nunca entrega a mesma mensagem duas vezes, então não precisamos de idempotência." Responda com um cenário concreto.
- *Gabarito:* a fila garante entregar **pelo menos uma vez**. Se o worker envia o e-mail e cai antes de confirmar, a fila entrega de novo e sai um segundo e-mail. E, em filas com prazo de invisibilidade, um trabalho que demora mais que o prazo é entregue a outro worker mesmo sem queda. O mesmo vale para o aviso de pagamento do gateway, que pode chegar repetido.
- *Erro típico:* "então vamos confirmar logo ao receber". Isso troca a duplicata pela perda.

**P12 · O4 · refutar · → §3**
Um colega olha o painel e diz: "Os workers de notificação estão com 4% de processador. Sobra worker; dá para desligar metade." A fila deles tem 30 mil mensagens e cresce. O que ele não está vendo?
- *Gabarito:* o worker de notificação passa o tempo esperando o provedor responder, então o processador fica baixo mesmo com os workers no limite. O sinal de saturação aqui é a fila crescendo (profundidade e idade). Desligar metade dobraria o atraso. O escalar automático tem de olhar a fila.
- *Erro típico:* tratar processador baixo como ociosidade. Esperar a rede não gasta processador.

**P13 · O7 · interpretar · → §8, §5, A1**
O log de um worker escrito pela IA mostra:

```
10:02:01 msg 512 recebida · confirmada
10:02:01 msg 512 chamando provedor de e-mail...
10:02:31 msg 512 ERRO tempo esgotado
10:02:32 msg 513 recebida
10:02:32 msg 513 ERRO destinatário inválido · tentativa 1 · devolvida à fila
10:02:33 msg 513 ERRO destinatário inválido · tentativa 2 · devolvida à fila
...
10:09:40 msg 513 ERRO destinatário inválido · tentativa 412 · devolvida à fila
```

Que dois problemas o log mostra, e o que você pede para corrigir?
- *Gabarito:* (1) a msg 512 foi confirmada **antes** do trabalho: o envio falhou, mas a fila já apagou a mensagem, e o e-mail nunca será enviado. Corrigir: confirmar só depois do trabalho. (2) a msg 513 falha sempre (destinatário inválido nunca vai dar certo) e volta para sempre, ocupando um worker. Corrigir: limite de tentativas e, depois dele, a fila de falhas, que alguém olha.
- *Erro típico:* ver só o problema da 513 ("o laço infinito") e achar que a 512 "só deu tempo esgotado". A 512 é o problema pior: sumiu sem deixar rastro.

**P14 · O4 · calcular · → §3, A4** *(teste da aula, pergunta 2)*
A fila de e-mails tem 12.000 mensagens, e os workers processam 40 por segundo. O processador deles está em 5%, e o escalar automático, configurado pelo processador, não disparou. Quanto atraso o usuário sente, e qual sinal o escalar automático deveria olhar?
- *Gabarito:* cerca de 5 minutos (12.000 ÷ 40 = 300 s). O worker passa o tempo esperando o provedor, então o processador não sobe. O sinal certo é a profundidade da fila, ou a idade da mensagem mais antiga.
- *Erro típico:* dividir pelo número de workers ou multiplicar (12.000 × 40). A conta é mensagens na fila ÷ saída por segundo.

**P15 · O6 · explicar · → §4, A2** *(teste da aula, pergunta 3)*
O worker enviou o e-mail e caiu antes de confirmar a mensagem. O que acontece, e como o worker deve se proteger?
- *Gabarito:* a fila entrega a mensagem de novo e outro worker pode enviar um segundo e-mail. O worker deve ser idempotente: guardar o identificador das mensagens já processadas e, se a mesma voltar, só confirmar. Como o efeito é fora do banco, o registro não entra numa transação com o envio: se o provedor aceita chave de idempotência, use; senão, um e-mail repetido raro é o lado aceitável do erro.
- *Erro típico:* "a mensagem se perde". Ela só se perde se foi confirmada antes do trabalho; aqui, sem confirmação, ela volta.

**P16 · O6 · interpretar · → A1**
Uma fila do Amazon SQS usa o prazo de invisibilidade padrão. O log mostra:

```
14:00:00 worker A recebe msg 77 (gerar PDF)
14:00:30 worker B recebe msg 77 (gerar PDF)
14:00:44 worker A termina msg 77 · confirma
14:01:14 worker B termina msg 77 · confirma
```

Nenhum worker caiu. Por que a mensagem foi processada duas vezes, e o que você ajusta?
- *Gabarito:* o prazo de invisibilidade padrão é de 30 s; o PDF leva cerca de 44 s. Às 14:00:30, sem confirmação, a mensagem reapareceu e o worker B a pegou. Ajuste: prazo de invisibilidade maior que o trabalho mais demorado, com folga; e o worker continua idempotente, porque ele ainda pode cair.
- *Erro típico:* "a fila está com defeito" ou "o worker B leu errado". É o comportamento documentado: sem confirmação no prazo, a fila entrega de novo.

**P17 · O7 · interpretar · → §8, A1, A2**
A IA escreveu um worker no SQS com prazo de invisibilidade padrão (30 s): ele apaga (confirma) a mensagem, depois gera a nota, que leva ~50 s, e cobra no gateway com `idempotency_key=str(uuid4())`; em caso de erro, tenta de novo sem limite. Liste os quatro problemas.
- *Gabarito:* (1) confirma antes do trabalho: vira "no máximo uma vez", e se o worker cair no meio a mensagem some; (2) prazo de 30 s para um trabalho de 50 s: a mensagem reaparece e outro worker faz de novo, sem nenhuma queda; o prazo tem de ser maior que o trabalho mais demorado, com folga; (3) a chave de idempotência gerada na hora muda a cada tentativa e não protege: use uma estável, como `pedido-81-cobranca`; (4) sem limite de tentativas: depois de algumas, a mensagem vai para a fila de falhas.
- *Erro típico:* achar que a fila garante entrega única e que a chave "qualquer, desde que única" basta.

### Conferência nos dois sentidos
- Objetivo → perguntas: O1: P1 · O2: P2, P3, P4 · O3: P7, P8 · O4: P5, P12, P14 · O5: P10, P13 · O6: P6, P9, P11, P15, P16 · O7: P13, P17.
- Tipo → perguntas: explicar P1, P15 · calcular P2, P3, P4, P14 · achar P5 · diferenciar P6 · decidir P7, P8, P9, P10 · refutar P11, P12 · interpretar P13, P16, P17 · **Total: 17**.
- Ponteiros externos: aula 6.1 §3 (Lei de Little e grupo de conexões), aula 3.4 (índices). Todos para aulas anteriores; seções conferidas. A idempotência é cobrada só no que esta aula ensina (§4, A1, A2); nada aponta para a 7.5.
- "Como fazer": rota de estado e `Location` → A3; onde ver profundidade e idade → A4; ordem da confirmação e prazo de invisibilidade → A1, §8; prova da idempotência (exercício, passo 3) → A5; teste de carga e p95 (exercício, passo 4) → aulas 6.1 e 6.2.
- Teste da aula = P10, P14, P15 (mantidas do roteiro; a resposta 3 ganhou a ressalva do efeito fora do banco).
- Releitura como aluno: P16 exige o prazo padrão de 30 s do SQS e o mecanismo, ensinados em A1; P9 exige a chave de idempotência, ensinada em A2.

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas. **Correção de precisão** no §4: "esse registro entra na mesma transação do efeito" passou a "quando o efeito é gravar no banco, esse registro entra na mesma transação" (o exemplo da cena é um e-mail, que não volta com rollback); narração 892 → 897 palavras. Roteiro ganhou "Para aprofundar" A1–A5 (confirmação e prazo de invisibilidade; idempotência com efeito fora do banco e chave de idempotência; recibo, rota de estado e aviso; contas da fila e onde ver profundidade e idade; como provar a idempotência). Glossário ganha confirmação, prazo de invisibilidade e chave de idempotência. Teste mantido, com ponteiros; resposta 3 completada.
- Lacunas que ficaram: o tempo-limite padrão de confirmação do RabbitMQ (consumidor que segura a mensagem sem confirmar por muito tempo) não foi citado por falta de fonte conferida nesta revisão; destino: aula 7.5, quando ela for revisada.
- 2026-12-15 ("Aprofundando"): "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (sem teto de tempo, decisão do dono); os itens A1… viraram partes `#### An` com TELA e NARRAÇÃO, sem perder conteúdo; os ponteiros `→ An` continuam valendo. Narração da aula: 1.916 palavras (Aprofundando: 1.019).
- 2026-12-15 — checagem de fatos: 2 confirmados (SQS 30 s; `Idempotency-Key` da Stripe), 0 corrigidos, 0 sem fonte
- 2026-12-15 (Com a IA como demonstração): a seção §8 (Com a IA) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos antigos mantidos; os ponteiros para §8 continuam valendo; +1 pergunta de interpretar a saída da IA (P17, → §8).
