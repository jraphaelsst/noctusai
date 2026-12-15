# Aula 12.3 — O que dá errado em sistemas distribuídos

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~4,9 min de narração (≈ 852 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno lista o que dá errado quando o sistema vira várias máquinas (rede que perde ou atrasa, relógios que discordam, processos que pausam ou morrem) e diz, para cada um, a defesa de projeto. |
| Pré-requisito | Aula 12.1 · Aula 11.3 (replicação síncrona × assíncrona) · Aula 7.4 (retry e timeout) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V07` [07:00–13:01] (o processo que morre entre gravar e publicar), [15:00] (a inconsistência que não aparece no código) · E1, vídeo `E1:V15` [38:30–40:00] (sincronização pelo horário do arquivo) · E1, vídeo `E1:V27` [41:30–43:00] (contador de IDs num cache replicado) · DDIA cap. 8 (falha parcial, rede não confiável, relógio de parede × monotônico, pausas de processo, token de cerca) · Release It! (Nygard), cap. sobre timeouts e respostas lentas |
| Precisão ensinada (⚠) | sincronizar pelo horário do cliente perde alterações: o cursor vem do servidor e só cresce; um contador num cache com réplica assíncrona pode **reemitir** IDs depois de um failover (sequência durável, blocos de IDs ou IDs estilo Snowflake) |
| Aplicação de referência | sincronização de arquivos de um drive (real; desenho genérico) · gerador de IDs de um encurtador de URL (real; desenho genérico) · relógios de servidores diferentes (simulado) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro. Mapa do assunto, objetivos e banco completo (15 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): como escolher o prazo (p99 com folga; lento dói mais que caído); terceira pergunta de revisão ("e se rodar duas vezes?") e injeção de falha no teste; bloco novo "Com a IA"; teste 3 vira cenário · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" com A1 (lento × caído pela Lei de Little; prazo pelo p99), A2 (relógio de parede × monotônico no código), A3 (cursor de sincronização e a transação que confirma atrasada), A4 (token de cerca em SQL), A5 (sequência durável, blocos, Snowflake, UUID), A6 (injeção de falha: morrer, atrasar, `kill -STOP`); glossário + 3 termos; teste 2 vira interpretar; ponteiros no teste; narração sem mudança |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: a falha pela metade (≈ 30 s)

**TELA:** à esquerda, uma peça **Servidor (API)** sozinha, que alterna entre "funciona" e "parou" (dois estados, padrão P7). À direita, quatro peças ligadas por linhas de **Rede**: duas acesas, uma apagada, uma com um ponto de interrogação.

**NARRAÇÃO:**
Num computador só, as coisas costumam funcionar ou parar. Quando ele trava, você percebe.
Quando o sistema vira várias máquinas conversando pela rede, aparece um tipo novo de problema: a **falha parcial**. Uma parte funciona, outra não, e você não sabe qual.
São três fontes de problema: a rede, os relógios e os processos. Vamos ver uma de cada vez.

### 2. A rede: silêncio não diz nada (≈ 1 min 35 s)

**TELA:** linhas de vida (padrão P13): **Servidor (API)** à esquerda, um "serviço de pagamento" (caixa cinza) à direita. Um pedido sai e não volta resposta. Quatro quadros, um por possibilidade: "o pedido se perdeu" · "o serviço caiu" · "o serviço fez e a resposta se perdeu" · "o serviço está lento". Os quatro parecem iguais do lado esquerdo: um relógio contando até "timeout". Depois, uma régua de tempo de resposta do serviço com o marcador "p99 = 800 ms" e, logo à direita, "prazo = 1,2 s" (valores de exemplo); à esquerda da régua, "curto demais: desiste do que ia dar certo"; à direita, "longo demais: servidores presos esperando".

**NARRAÇÃO:**
Você manda um pedido para outro serviço e não chega resposta. O que aconteceu?
Quatro possibilidades. O pedido se perdeu no caminho. O serviço caiu. O serviço **fez o trabalho** e a resposta se perdeu. Ou o serviço só está lento.
Do seu lado, as quatro parecem iguais: silêncio. A única ferramenta é o **timeout**, um prazo para desistir de esperar. Mas o timeout não diz o que aconteceu do outro lado. Se o pagamento foi feito e a resposta se perdeu, tentar de novo cobra duas vezes. É por isso que a idempotência, da aula sete ponto cinco, não é opcional.
E como escolher o prazo? Pelo tempo que o serviço leva nos piores casos normais, o p noventa e nove da aula seis ponto dois, com uma folga. Curto demais, você desiste de pedidos que iam dar certo e repete trabalho. Longo demais, um serviço lento prende os seus servidores esperando. Por isso um serviço lento costuma doer mais que um caído: o caído pelo menos responde erro rápido.
E existe o caso parecido dentro do seu próprio código: o processo **morre entre dois efeitos**. Gravou no banco, morreu antes de avisar o outro sistema. O primeiro efeito aconteceu, o segundo não. Esse problema ganha uma aula inteira daqui a pouco.

### 3. Os relógios: cada máquina tem o seu (≈ 1 min)

**TELA:** três relógios de parede genéricos, cada um com um horário um pouco diferente: "14:32:45", "14:32:47", "14:32:41" (valores de exemplo). Depois, um cliente de sincronização pergunta ao servidor "o que mudou depois de 14:32:45?", usando o horário do próprio aparelho, que está adiantado. Um arquivo criado "14:32:43" pelo relógio do servidor fica de fora, em alerta. No quadro seguinte, o horário vira um número que só cresce: "cursor 1041 → 1042 → 1043".

**NARRAÇÃO:**
Cada máquina tem o próprio relógio, e eles **discordam**. Um adianta, outro atrasa. Um serviço de rede corrige, mas a correção pode até fazer o relógio voltar para trás.
Um caso que aparece em projetos de sincronização de arquivos: o aplicativo pergunta ao servidor "o que mudou depois da minha última sincronização?", usando o horário do aparelho. Se o relógio do aparelho estiver adiantado, os arquivos criados nesse intervalo **nunca chegam**, e ninguém vê erro nenhum.
A defesa: não use o horário de uma máquina para ordenar o que aconteceu em outra. Use um **cursor** que o servidor entrega e que só cresce, como um número de versão. E, para medir duração, use o relógio monotônico, que nunca volta.

### 4. Os processos: pausam e morrem (≈ 1 min 10 s)

**TELA:** uma peça **Servidor (API)** com o rótulo "dono da trava até 10:00:10". Um ícone de pausa cobre a peça por "15 s" (valor de exemplo). Enquanto isso, outra peça Servidor assume a trava. A primeira volta, ainda achando que é dona, e grava: ✗ em alerta. No quadro seguinte: cada dono recebe um número crescente, "token 33" e "token 34", e a peça **Banco de dados** recusa a escrita com o token 33.
Depois, um segundo exemplo: a peça **Cache** com o rótulo "contador de IDs: 1001", e a sua réplica tracejada em "1000". A peça principal cai, a réplica assume e entrega "1001" de novo, em alerta.

**NARRAÇÃO:**
Um processo pode **pausar** sem aviso: a máquina virtual congelou, o coletor de lixo parou tudo. Por alguns segundos ele não faz nada, e depois volta como se nada tivesse acontecido.
Imagine que ele era o dono de uma trava com prazo. Durante a pausa, o prazo venceu e outro processo assumiu. Ele volta e grava, achando que ainda é o dono. A defesa tem nome: **token de cerca**. Cada novo dono recebe um número maior, e o banco recusa escrita com número velho. É também o jeito de tirar de cena o principal antigo no cérebro dividido da aula sete ponto dois.
E um processo pode **morrer** no meio de uma troca. Exemplo real de projeto de encurtador de URL: um contador num cache gera os identificadores. Para não ter ponto único de falha, ele ganha uma réplica. Só que a réplica copia **depois**. O principal entrega o número mil e um e cai antes de copiar. A réplica assume, ainda no mil, e entrega mil e um de novo. Dois links com o mesmo código.
A defesa: uma sequência durável no banco, blocos de números reservados por servidor, ou identificadores que já nascem únicos por máquina.

### 5. O que você abre mão (≈ 20 s)

**TELA:** a balança. Prato "projetar para a falha": "mais código, mais testes, mais raciocínio". Prato "ignorar": "incidentes raros e difíceis de reproduzir".

**NARRAÇÃO:**
A troca: projetar para essas falhas custa código, teste e raciocínio. Ignorá-las custa incidentes raros, difíceis de reproduzir e quase sempre caros.

### 6. Da prática (≈ 50 s)

**TELA:** um bloco de código genérico, limpo, com o selo "parece certo". Ao lado, um gráfico de produção com pontos soltos na cor de alerta: "dado no banco, mensagem não enviada". Depois, três perguntas presas à margem de cada linha do código: "e se morrer aqui?" · "e se a resposta não voltar?" · "e se rodar duas vezes?". Por último, um teste com um raio entre duas linhas: "mata o processo aqui, de propósito".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: esse tipo de erro **não aparece lendo o código**. O código parece certo, o teste passa, e em produção surgem dados que não batem, de vez em quando, sem padrão.
Por isso, a revisão faz sempre as mesmas perguntas, linha por linha: **e se o processo morrer aqui? E se a resposta não voltar? E se isto rodar duas vezes?** Quem faz essas perguntas antes de ir para produção economiza noites de investigação depois.
E não confie só na leitura: provoque a falha no teste. Derrube o processo de propósito entre os dois efeitos, ou faça a dependência demorar mais que o prazo, e veja em que estado o sistema fica.

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "marque cada linha em que uma falha parcial deixa o sistema pela metade". Ao lado, um cartão "confira", com três itens: "ordena ou sincroniza pelo horário de outra máquina? ✗" · "trava com prazo no cache, sem token de cerca? ✗" · "repete a chamada de pagamento depois do timeout, sem chave de idempotência? ✗".

**NARRAÇÃO:**
Com a IA, peça para ela marcar cada linha em que uma falha parcial deixaria o sistema pela metade. E confira três erros que assistentes cometem com frequência neste tema.
Usar o horário de uma máquina para ordenar o que aconteceu em outra, como sincronizar por "alterado depois do horário do aparelho".
Criar uma trava com prazo num cache e confiar nela sem token de cerca.
E, quando a chamada estoura o prazo, repetir o pagamento sem chave de idempotência.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a rede pode perder ou atrasar, os relógios discordam e os processos pausam ou morrem. Projete cada passo perguntando o que acontece se ele falhar pela metade.
Na próxima aula: consistência. Quando um dado pode chegar atrasado, e quando não pode.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você chamou o serviço de pagamento e estourou o timeout. Dá para saber se a cobrança foi feita? O que isso exige de quem tenta de novo? *(→ §2; aula 7.5)*
2. O app de sincronização pergunta ao servidor `mudancas?depois=09:15:00`, usando o relógio do celular, que está 4 minutos adiantado em relação ao servidor. No servidor, a tabela tem arquivos criados às 09:11:30, 09:12:10 e 09:16:00 (horário do servidor), depois da última sincronização real. Quais chegam ao celular, quais somem, e o que você troca no desenho? *(→ §3, A3)*
3. Um worker pega uma trava de 30 segundos no cache para processar um pagamento. O coletor de lixo pausa o processo por 40 segundos; outro worker assume a trava. O primeiro volta e grava. O que pode dar errado, e qual é a defesa? *(→ §4, A4)*

<details><summary>Respostas</summary>

1. Não. O pedido pode ter se perdido, o serviço pode ter caído, ou ter feito a cobrança e a resposta ter se perdido. Por isso a nova tentativa precisa ser idempotente (aula 7.5): repetir não pode cobrar de novo (§2).
2. Os 09:15:00 do celular correspondem a 09:11:00 no servidor. Chega só o de 09:16:00; os de 09:11:30 e 09:12:10 ficam fora da pergunta e **nunca chegam**, sem erro nenhum. A troca: um cursor entregue pelo servidor, que só cresce, e o horário do aparelho fora de qualquer conta (§3; como funciona o cursor, A3).
3. O primeiro worker ainda se acha dono e grava por cima do trabalho do segundo: dois donos ao mesmo tempo. A defesa é o token de cerca: cada dono novo recebe um número maior, e o banco recusa escrita com número velho. A trava com prazo, sozinha, não basta, porque o processo não percebe que pausou (§4; o comando com o token, A4).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Pegue um fluxo do projeto-espinha (ou da loja do aluno) que fala com outro sistema: pagamento, e-mail, nota fiscal. Desenhe os passos numa linha e marque, em cada um, **"e se o processo morrer aqui?"** e **"e se a resposta não voltar?"**.
2. Procure no seu código um lugar que ordena ou filtra por horário vindo de outra máquina (do aparelho, de outro serviço). Troque por um cursor do servidor, no papel.
3. Com a sua IA: cole um trecho do seu código no Claude Code, ou na IA que você usa, e peça para ela apontar cada linha em que uma falha parcial deixaria o sistema pela metade. Confira cada apontamento: ele é real ou a IA inventou um risco que não existe?

## Frase-resumo

> **A rede perde ou atrasa, os relógios discordam, os processos pausam ou morrem. Projete cada passo perguntando o que acontece se ele falhar pela metade.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Falha parcial | uma parte do sistema funciona e outra não, sem que você saiba qual |
| Timeout | prazo para desistir de esperar uma resposta; não diz o que aconteceu do outro lado; escolhido a partir do p99 da dependência, com folga |
| Injeção de falha | provocar de propósito, num teste, a queda de um processo ou o atraso de uma dependência, para ver em que estado o sistema fica |
| Relógio de parede | o horário do dia de uma máquina; pode adiantar, atrasar e até voltar |
| Relógio monotônico | contador que só anda para frente; serve para medir duração, não para dizer a hora |
| Cursor | marcador entregue pelo servidor, que só cresce, para pedir "o que mudou depois daqui" |
| Pausa de processo | o processo congela por segundos (máquina virtual, coletor de lixo) e volta sem saber |
| Token de cerca (*fencing token*) | número crescente dado a cada dono de uma trava; o armazenamento recusa números velhos |
| Failover | uma réplica assume quando a principal cai; com cópia assíncrona, o que não foi copiado se perde |
| Sequência durável | contador guardado no banco com gravação em disco; pode pular números depois de uma queda, mas nunca repete |
| Bloco de IDs | faixa de números (ex.: 1.000) que um servidor reserva de uma vez numa sequência durável e distribui da memória |
| ID estilo Snowflake | identificador de 64 bits montado com o horário em milissegundos, o número da máquina e um contador local |

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional. Não entra no vídeo, mas é conteúdo da aula: o banco de perguntas pode apontar para estes itens.

**A1 · Por que o lento dói mais que o caído: a conta.**
A Lei de Little, da aula 6.1, diz: pedidos em andamento = pedidos por segundo × tempo de cada um. Use-a para ver o que um serviço lento faz com os seus servidores.
- Normal: 300 pedidos por segundo chamam o serviço de frete, que responde em 0,1 s. Em andamento: 300 × 0,1 = **30** pedidos esperando.
- Lento: o frete passa a demorar até o seu prazo de 20 s. Em andamento: 300 × 20 = **6.000**. Se os seus servidores têm, juntos, 400 linhas de execução, acabou: nem os pedidos que não usam frete são atendidos.
- Caído: o frete recusa a conexão em 0,005 s. Em andamento: 300 × 0,005 = **1,5**. O caído responde rápido; o lento prende.

Daí a regra do prazo: **p99 da dependência, com folga**. Se o p99 do frete é 400 ms, um prazo perto de 1 s segura quase todos os pedidos bons e limita o estrago: no pior caso, 300 × 1 = 300 em andamento. A folga é escolha sua, não um número mágico.

**A2 · Relógio de parede × relógio monotônico, no código.**
- **Relógio de parede** dá a hora do dia: `time.time()` em Python, `Date.now()` em JavaScript. Ele é corrigido pelo serviço de horário da rede (o NTP) e pode **pular**, inclusive para trás.
- **Relógio monotônico** só anda para frente e não tem relação com a hora do dia: `time.monotonic()` em Python, `performance.now()` em JavaScript.

Para medir quanto algo demorou (um timeout, uma latência, o prazo de uma trava), use o monotônico. Exemplo do defeito: você marca o início com o relógio de parede às 14:00:05,000; o NTP corrige o relógio 2 s para trás; ao terminar, a hora é 14:00:03,300. A duração calculada é −1,7 s, e um timeout baseado nisso nunca dispara.
Para dizer **quando** algo aconteceu a um humano, use o relógio de parede, sabendo que máquinas diferentes discordam. Para **ordenar** o que aconteceu em máquinas diferentes, nenhum dos dois: use um número dado por um lugar só (o cursor, A3).

**A3 · Como funciona um cursor de sincronização.**
O cliente pergunta `GET /mudancas?depois=1041`. O servidor responde as mudanças posteriores e um cursor novo: `{"mudancas": […], "cursor": 1043}`. O cliente guarda `1043` e pergunta a partir dele da próxima vez. Quem numera é sempre o servidor, e o horário do aparelho não entra em nenhuma conta.
Uma armadilha para quem implementa: se o número vem de uma sequência reservada **no começo** da transação, uma transação que pegou o 1042 e demorou para confirmar pode aparecer **depois** de o servidor já ter entregue o cursor 1043, e esse cliente nunca a vê. Um servidor de sincronização bem feito só entrega o cursor até o ponto em que todas as transações anteriores já terminaram. Os detalhes dependem do banco; a mesma armadilha volta numa aula mais adiante deste módulo, na publicação de mensagens.

**A4 · O token de cerca, em forma de código.**
Quem entrega a trava entrega também um número que nunca se repete (por exemplo, de uma sequência durável no banco). O dono atual grava assim:
`UPDATE pagamentos SET status = 'processado', ultimo_token = 34 WHERE id = 9 AND ultimo_token < 34;`
O processo que pausou volta com o token 33 e tenta o mesmo comando com 33: a condição `ultimo_token < 33` é falsa, a resposta é `UPDATE 0`, e ele sabe que perdeu a vez e para. Repare que é a escrita atômica da aula 12.1 com outra condição.
Duas consequências: uma trava com prazo num cache comum **não** entrega token sozinha; e o número precisa vir de algo que não repete depois de uma queda, senão o problema do contador (A5) volta.

**A5 · Três jeitos de gerar IDs que não repetem.**
- **Sequência durável** (`GENERATED ALWAYS AS IDENTITY` ou `bigserial` no Postgres): o banco grava o contador em disco. Depois de uma queda, pode **pular** alguns números; nunca **repete**. Custo: toda criação passa pelo banco.
- **Blocos de IDs:** cada servidor reserva uma faixa numa só gravação (`UPDATE blocos SET proximo = proximo + 1000 RETURNING proximo;`) e distribui da memória. Se o servidor morre, o resto do bloco vira buraco, nunca repetição. Com blocos de 1.000 e 5.000 links por segundo, são só 5 idas ao banco por segundo.
- **Estilo Snowflake** (Twitter, 2010): 64 bits = 41 bits de milissegundos + 10 bits de número da máquina + 12 bits de contador. Dá até 1.024 máquinas e 4.096 IDs por milissegundo em cada uma, sem perguntar a ninguém, e os 41 bits duram cerca de 69 anos. Dois cuidados: cada máquina precisa de um número único, e o gerador depende do relógio de parede **não voltar** (A2); se voltar, ele precisa esperar ou recusar, senão repete.
- Alternativa sem ordem: o UUID aleatório (versão 4) tem 122 bits sorteados; a chance de colisão é desprezível na prática, mas os IDs não saem em ordem e são longos para um link curto.

**A6 · Como provocar a falha no teste (injeção de falha).**
- **Morrer entre dois efeitos:** um ponto de falha no código que só existe no ambiente de teste (por exemplo, ativado por uma variável de ambiente) e encerra o processo logo depois de gravar no banco e antes de avisar o outro sistema. Depois, confira o estado: o pedido está no banco e o aviso não saiu? Então o sistema ficou pela metade.
- **Resposta que não volta ou demora:** troque a dependência por uma versão falsa que dorme mais que o prazo, ou ponha entre o app e ela um proxy que atrasa ou corta as respostas (o Toxiproxy é um exemplo). Confira: o app desistiu no prazo? Repetiu sem chave de idempotência? Respondeu algo honesto ao usuário?
- **Pausa de processo:** no Linux e no macOS, `kill -STOP <pid>` congela um processo e `kill -CONT <pid>` solta. Congele o dono de uma trava por mais tempo que o prazo dela e veja se o banco recusa a escrita dele quando ele volta (A4).
