# Aula 15.4b — Projeto: chat

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~11,3 min de narração (≈ 1.982 palavras a ~175 palavras/min; sem teto de tempo, decisão do dono 2026-12-15), mais as pausas de interação; inclui a seção "Aprofundando" (≈ 910 palavras) e a seção "Com a IA" (≈ 274 palavras) |
| Objetivo | Ao final, o aluno projeta uma conversa bidirecional: escolhe WebSocket (ou POST + SSE), explica cada confirmação de entrega, garante a ordem dentro de cada conversa com um número dado pelo servidor e recupera o histórico ao reconectar, sem perder nem duplicar mensagem, inclusive quando o nó de conexão cai; estima mensagens por segundo e armazenamento. |
| Pré-requisito | Aula 15.4a · 2.3 (cursor do servidor) · 7.5 (idempotência) · 11.5 (particionamento) · 13.2 (fila × log) |
| Fontes (internas, não narradas) | Lacuna parcial: o especialista cobre só a difusão (ver 15.4a); o núcleo do chat vem de fonte substituta: RFC 6455 (WebSocket) · MDN (SSE, `Last-Event-ID`) · blog público de engenharia do Discord, "How Discord Stores Billions of Messages" (2017: partição por canal e janela de tempo, ids ordenados pelo tempo) e "How Discord Stores Trillions of Messages" (2023: troca de banco com o volume) · Alex Xu, *System Design Interview* vol. 1, cap. "Design a chat system" (servidores com estado, serviço de presença, id de mensagem ordenável, sincronização entre aparelhos) · central de ajuda pública do WhatsApp (significado dos tiques) · mapa v2, decisão #1 e flag "Pub/Sub perde mensagem no reconectar" · "Da prática" marcado como experiência nossa (POST + SSE na nossa plataforma) e do blog do Discord · revisão 2026-12-05: conta de volume nossa (valores de exemplo); Alex Xu (sincronização entre aparelhos) · checagem de fatos 2026-12-15: Snowflake no Discord: https://docs.discord.com/developers/reference ("Discord utilizes Twitter's snowflake format"; 64 bits: 42 de horário em ms, 5 de worker, 5 de processo, 12 de sequência) · https://discord.com/blog/how-discord-stores-billions-of-messages (13/1/2017; chave `((channel_id, bucket), message_id)`) · https://discord.com/blog/how-discord-stores-trillions-of-messages (6/3/2023; MongoDB → Cassandra → ScyllaDB; bilhões em 2017, trilhões em 2022); todos lido 2026-12-15 |
| Aplicação de referência | WhatsApp (os tiques) e Discord (o histórico), reais; na tela, balões e tiques genéricos (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: partes A1–A5 (contador por conversa × id ordenado pelo tempo; tabela com regra de unicidade e o fluxo do envio que não duplica; API do reconectar com cursor por aparelho; presença e roteamento, com a conta do batimento; grupos e o cursor de leitura); glossário +3; teste com ponteiros; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.
> O trilho de etapas (P15) fica no topo, com a etapa atual acesa.

### 1. Abertura (≈ 20 s)

**TELA:** um balão de mensagem "chego em 10 min" sai de um celular. Embaixo dele aparece um tique cinza; depois, dois tiques cinza; depois, os dois ficam azuis. Cada tique pisca quando aparece.

**NARRAÇÃO:**
Você manda "chego em dez minutos". Aparece um tique. Depois, dois. Depois, os dois ficam azuis.
Cada tique é uma confirmação diferente, de um lugar diferente do sistema. Entender os três é entender o chat.

### 2. O que muda em relação ao placar (≈ 1 min 15 s)

**TELA:** lado a lado (P7): à esquerda, o placar da 15.4a com "estado completo · perder uma: tudo bem"; à direita, uma conversa com "cada mensagem é única · perder uma: inaceitável". Depois, um guardanapo (valores de exemplo): "50 milhões de usuários ativos/dia × 40 mensagens = 2 bilhões/dia ≈ 23 mil/s · pico × 3 ≈ 70 mil/s" · "× 100 bytes ≈ 200 GB/dia ≈ 73 TB/ano" (halo de alerta nesta linha) · "10 milhões conectados ÷ 50 mil por nó = 200 nós". Depois, linhas de vida (P13) com duas variantes (P3): "WebSocket: envia e recebe pela mesma conexão" e "POST para enviar + SSE para receber".

**NARRAÇÃO:**
No placar, cada mensagem trazia o estado completo. Perder uma não fazia diferença.
No chat, **cada mensagem é única**. Se uma se perde, a conversa fica com um buraco. E agora os dois lados falam.
Antes do desenho, a conta (valores de exemplo). Cinquenta milhões de pessoas por dia, quarenta mensagens cada: dois bilhões de mensagens por dia, umas **vinte e três mil por segundo**, e perto de setenta mil no pico. Com cem bytes por mensagem, duzentos gigabytes por dia, mais de **setenta terabytes por ano**. Como no encurtador, quem pede dividir os dados entre máquinas é o armazenamento. E dez milhões de pessoas conectadas ao mesmo tempo pedem uns duzentos nós de conexão.
Para o transporte, duas opções corretas. **WebSocket**, uma conexão de mão dupla que serve para enviar e receber. Ou **POST comum para enviar e SSE para receber**: o envio aproveita toda a infraestrutura de HTTP que você já tem, e só o recebimento fica numa conexão aberta.
A regra da aula anterior continua: escolha pela direção e pelo volume. Um chat com indicador de "digitando" e muita troca rápida pende para WebSocket. Um chat de atendimento, com poucas mensagens por minuto, vive muito bem com POST e SSE.

### 3. Os três tiques são três confirmações (≈ 1 min 20 s)

**TELA:** linhas de vida com três verticais: **Cliente** de quem envia, **Servidor (API)**, **Cliente** de quem recebe; e o **Banco de dados** ao lado do servidor. A mensagem sai com uma etiqueta "id do cliente: c-7f3". O servidor grava no banco, devolve "ok, nº 42" e o primeiro tique acende. O servidor entrega ao outro aparelho; o aparelho devolve "recebi o 42", e o segundo tique acende. A pessoa abre a conversa; o aparelho manda "li até o 42", e os tiques ficam azuis. Depois, o mesmo envio com a rede caindo: a confirmação não volta (✗ "timeout", P14), o cliente reenvia "c-7f3", o servidor reconhece o id e responde "já tenho, é o 42", sem gravar de novo.

**NARRAÇÃO:**
Quando você toca em enviar, o app gera um **identificador** para a mensagem e manda para o servidor.
O servidor **grava no banco primeiro** e só então confirma. Esse é o primeiro tique: a mensagem está segura no servidor, mesmo que o destinatário esteja offline.
Depois, o servidor entrega ao aparelho de quem recebe, e esse aparelho confirma. Segundo tique: **entregue no aparelho**.
Quando a pessoa abre a conversa, o aparelho dela avisa até onde leu. Tiques azuis: **lida**.
Agora, o caso difícil. A rede cai no meio do envio e a confirmação não volta. O app não sabe se a mensagem chegou, então reenvia. Sem cuidado, a mensagem apareceria duas vezes.
É aqui que entra aquele identificador. O servidor vê que já gravou essa mensagem e devolve a mesma confirmação, sem gravar de novo. Reenviar até confirmar, mais **um servidor idempotente**: o efeito é de uma entrega só.

### 4. Ordem por conversa e histórico (≈ 1 min 35 s)

**TELA:** dois relógios de celular discordando por 3 segundos; duas mensagens trocam de lugar na tela (✗ "ordem errada"). Depois, a conversa ganha uma fileira de slots numerados (P12): 40, 41, 42, 43, cada mensagem num slot, com o número dado pelo servidor. O **Banco de dados** aparece com partições (P0, P1, P2) e a etiqueta "chave: conversa + número". Por fim, um celular volta de um túnel, diz "tenho até o 41" e recebe 42 e 43 lidos do banco, não do Pub/Sub. Ao lado, o mesmo usuário com celular e computador, cada um com a sua etiqueta: "celular: até 43" · "computador: até 40". Por último, um nó de conexão cai (✗ "nó caiu", P14); a mensagem 44 já está no banco, e os aparelhos reconectam em outro nó e pedem o que falta.

**NARRAÇÃO:**
Agora, a ordem. Os relógios dos celulares discordam, às vezes por segundos. Se a ordem viesse do horário de cada aparelho, as mensagens trocariam de lugar.
Então **quem numera é o servidor**: cada conversa tem uma sequência própria, quarenta, quarenta e um, quarenta e dois. Repare: a ordem precisa valer **dentro de cada conversa**, não no sistema inteiro. Ordem global seria cara e inútil.
O histórico fica guardado por conversa e número. Abrir uma conversa é ler as últimas mensagens de uma chave só, e dá para dividir os dados entre máquinas por conversa.
E o reconectar: o celular sai de um túnel e diz "tenho até a quarenta e um". O servidor manda o que falta **lendo do banco**, que é o log da conversa. Um Pub/Sub sem retenção, como o do Redis, serve para avisar quem está conectado agora. Ele não é o registro. Por isso, no chat, a mensagem se grava primeiro e se avisa depois.
Quem está totalmente offline recebe uma notificação no celular, e a mensagem espera no banco.
E o mesmo vale para cada aparelho: o celular e o computador da mesma pessoa guardam, cada um, até onde já receberam.
Agora, o cenário que um sênior levanta: o servidor onde o destinatário estava conectado cai no meio da entrega. Nada se perde, porque a mensagem já está no banco. Os aparelhos reconectam em outro nó e pedem o que falta. A entrega ao vivo é uma otimização; **a garantia é o banco**.

### 5. O que você abre mão (≈ 25 s)

**TELA:** um grupo com 2 pessoas (fan-out pequeno) e um grupo com 100 mil pessoas, com o halo de alerta. Ao lado, o disco crescendo com a etiqueta "guardar tudo, para sempre?".

**NARRAÇÃO:**
Guardar tudo custa armazenamento, e a pergunta "por quanto tempo?" precisa de resposta no começo.
E grupos grandes trazem de volta o problema da celebridade: uma mensagem num grupo de cem mil pessoas é um fan-out de cem mil entregas.

### 6. Da prática (≈ 40 s)

**TELA:** linha do tempo de uma plataforma de chat: "milhões de mensagens" → "bilhões" → "trilhões", com o banco sendo trocado em dois pontos. Embaixo, a chave da partição: "canal + janela de tempo".

**NARRAÇÃO:**
A equipe do Discord publicou como guarda as mensagens. A chave junta o canal com uma janela de tempo, para que nenhuma partição cresça sem limite. Os identificadores são ordenados pelo tempo. E, conforme o volume foi de bilhões para trilhões, eles trocaram de banco mais de uma vez.
A lição: o desenho de dados, conversa mais número, sobreviveu às trocas. O banco mudou.
E da nossa experiência: um atendimento por chat com POST para enviar e SSE para receber atende muito bem, com bem menos infraestrutura que WebSocket.

### 7. Aprofundando (≈ 5 min 10 s)

**TELA:** o desenho do chat da §4, menor, com cinco lupas: sobre os slots numerados (A1), sobre o **Banco de dados** (A2), sobre o celular que volta do túnel (A3), sobre o **Pub/Sub** entre o servidor e o nó de conexão (A4) e sobre o grupo de 100 mil pessoas (A5).

**NARRAÇÃO:**
Até aqui, o básico: os três tiques, a ordem por conversa e o banco como garantia. Agora, vamos ver como cada uma dessas peças é feita: o número, a tabela, a API do reconectar, a presença e os grupos.

#### A1 — Como o servidor dá o número da conversa: dois caminhos

**TELA:** dois trilhos paralelos (P3). Trilho de cima, "contador por conversa": a linha da conversa com a coluna `ultima_seq = 41`; na mesma transação da mensagem, o comando

```sql
UPDATE conversas SET ultima_seq = ultima_seq + 1
WHERE id = $1 RETURNING ultima_seq;
```

devolve `42`. Etiquetas: "✓ números seguidos, sem buraco (40, 41, 42) · 'tenho até 41' é exato" · "✗ gravações da conversa em fila na mesma linha". Num grupo enorme e ativo, a linha ganha o halo de alerta: "linha quente (aula 11.6 §2)". Trilho de baixo, "id ordenado pelo tempo": um id de 64 bits se abre em três faixas, "horário em ms · número da máquina · sequência local" (Snowflake, criado no Twitter, usado pelo Discord), e ao lado "UUID versão 7 (aula 11.5 §6)". Etiquetas: "✓ sem linha quente, qualquer servidor gera" · "✗ números com buraco · ordem entre servidores = tão boa quanto os relógios · mesmo milissegundo em máquinas diferentes → qualquer ordem". Embaixo dos dois trilhos: "reconectar = 'me mande tudo depois de X' · só o contador deixa o aparelho perceber um buraco".

**NARRAÇÃO:**
Na aula, eu disse: quem numera é o servidor. Há dois jeitos comuns de fazer isso, com custos diferentes.
O primeiro é um **contador por conversa**. A conversa tem uma coluna com o último número usado. Na mesma transação que grava a mensagem, o servidor soma um nessa coluna e pega o número devolvido.
O que ganha: números seguidos, sem buracos, quarenta, quarenta e um, quarenta e dois. E o "tenho até o quarenta e um" é exato.
O que paga: dentro de uma conversa, as gravações entram em fila na mesma linha. Numa conversa de duas pessoas, isso não pesa. Num grupo enorme e muito ativo, a linha do contador vira uma **linha quente**, disputada por todo mundo.
O segundo jeito é um **identificador ordenado pelo tempo**, gerado sem coordenação. Um exemplo é o Snowflake, formato criado no Twitter e usado pelo Discord: sessenta e quatro bits, com o horário em milissegundos, o número da máquina e uma sequência local. Outro é o UUID versão sete.
O que ganha: nenhuma linha quente. Qualquer servidor gera o seu.
O que paga: os números têm buracos. E a ordem entre servidores diferentes é tão boa quanto os relógios deles. Duas mensagens no mesmo milissegundo, em máquinas diferentes, podem sair em qualquer ordem.
Nos dois casos, o reconectar funciona igual: "me mande tudo depois do número X". O que muda é se o aparelho consegue perceber um buraco. Com o contador, consegue.

#### A2 — A tabela de mensagens e a gravação que não duplica

**TELA:** a tabela (Postgres, valores de exemplo):

```sql
CREATE TABLE mensagens (
  conversa_id  bigint NOT NULL,
  seq          bigint NOT NULL,      -- número dado pelo servidor
  remetente_id bigint NOT NULL,
  id_cliente   uuid   NOT NULL,      -- gerado pelo app ao tocar em enviar
  texto        text   NOT NULL,
  criada_em    timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (conversa_id, seq),
  UNIQUE (conversa_id, remetente_id, id_cliente)
);
```

As duas últimas linhas acendem, uma de cada vez. Na primeira, as mensagens de uma conversa se alinham em ordem, e o "abrir a conversa" lê o fim da faixa. Depois, o fluxo do envio numa transação, em três passos: "1. `id_cliente` já existe para este remetente nesta conversa? → devolve o `seq` gravado (reenvio) e para" · "2. não existe → pega o próximo número (A1) e insere" · "3. dois reenvios iguais no mesmo instante → os dois passam pelo passo 1 → a regra `UNIQUE` deixa só um inserir → o outro recebe erro de unicidade, desfaz e relê o `seq`". Etiqueta final: "passo 1 = atalho · garantia = `UNIQUE` no banco (aula 7.5 §3)".

**NARRAÇÃO:**
Agora, a tabela. A tela mostra uma forma dela no Postgres, com valores de exemplo.
Olhe as duas últimas linhas. A **chave primária** é a conversa mais o número. Ela deixa as mensagens de uma conversa juntas e em ordem. Abrir a conversa é ler o fim de uma faixa.
A segunda é uma **regra de unicidade**: conversa, remetente e o identificador que o app gerou ao tocar em enviar. O banco recusa uma segunda linha com essa mesma combinação.
O fluxo do envio, numa transação, tem três passos.
Um: procure esse identificador do cliente, daquele remetente, naquela conversa. Se já existe, é um reenvio: devolva o número que está lá e pare.
Dois: se não existe, pegue o próximo número e insira.
Três, o caso raro: dois reenvios iguais chegam no mesmo instante. Os dois passam pelo passo um, porque nenhum achou nada. Mas a regra de unicidade deixa só um inserir. O outro recebe um erro de unicidade, desfaz a transação e relê o número gravado.
Repare: o passo um é só um atalho. A garantia é a regra de unicidade no banco, como na chave de idempotência que você já viu.

#### A3 — A API do reconectar

**TELA:** uma requisição:

```
GET /conversas/123/mensagens?depois_de=41&limite=100
```

A resposta traz "42, 43, …" em ordem e um campo "há mais: sim"; o app pede de novo com `depois_de` igual ao último que recebeu (cursor, aula 2.3 §4). Depois, dois aparelhos do mesmo usuário, cada um com a sua etiqueta, "celular: até 43" e "computador: até 40", e cada um pede do seu ponto. Em seguida, o aparelho manda "recebi até 47" e o segundo tique acende em todas as mensagens até a 47 de uma vez. Por fim, uma variante riscada (P14): "`?pagina=3`" com mensagens novas chegando e a página "escorregando" (aula 2.3 §3).

**NARRAÇÃO:**
Como o app pede o que falta? Uma forma simples usa um **cursor**.
O app pede as mensagens da conversa cento e vinte e três, depois da quarenta e um, até cem de cada vez. O servidor devolve a quarenta e dois, a quarenta e três, e assim por diante, em ordem, e um campo dizendo se há mais. Se houver, o app pede de novo, a partir do último que recebeu.
Cada **aparelho** guarda o seu próprio "até onde recebi", por conversa. O celular está na quarenta e três; o computador, na quarenta. Cada um pede do seu ponto.
E ao receber, o aparelho manda "recebi até a quarenta e sete". Isso é o segundo tique de todas elas de uma vez.
Por que não paginar por número de página? Porque, enquanto o app baixa, chegam mensagens novas e a página escorrega: aparecem repetidas, ou somem.

#### A4 — Presença e roteamento: em que nó está o destinatário?

**TELA:** o servidor que gravou a mensagem olha para 200 nós de conexão: "em qual está o usuário 77?". Dois jeitos aparecem lado a lado. À esquerda, "canal por usuário no Pub/Sub": o aparelho do usuário 77 conecta no nó 12; o nó assina o canal "usuário 77"; quem grava publica nesse canal. Variante: ninguém assina → a mensagem fica só no banco → sai uma notificação *push*. À direita, "registro de presença": uma chave "usuário 77 → nó 12" num armazenamento em memória, com um relógio de TTL, renovada a cada batimento; o nó 12 cai e as chaves expiram sozinhas. Depois, um guardanapo (valores de exemplo): "escritas no registro = conectados ÷ intervalo do batimento · 10 milhões ÷ 30 s ≈ **333 mil escritas/s** > ~100 mil por máquina de cache (aula 15.1 §2)". Três saídas acendem: "dividir em partes · renovar menos · gravar só quando muda".

**NARRAÇÃO:**
Para entregar ao vivo, o servidor que gravou a mensagem precisa saber em que nó de conexão o destinatário está. Há dois jeitos comuns.
O primeiro é um **canal por usuário** no Pub/Sub. Quando o aparelho conecta num nó, esse nó assina o canal daquele usuário. Quem grava a mensagem publica nesse canal. Se ninguém assina, a mensagem fica só no banco, e sai uma notificação no celular.
O segundo é um **registro de presença**: uma chave dizendo "usuário setenta e sete está no nó doze", num armazenamento em memória, com prazo de validade. O aparelho renova esse prazo a cada batimento. Se o nó cai, as chaves expiram sozinhas.
E a conta que pesa é a do batimento. Conectados divididos pelo intervalo dá o número de escritas por segundo no registro. Com dez milhões conectados e batimento a cada trinta segundos, valores de exemplo, são umas **trezentas e trinta e três mil escritas por segundo**. Mais do que uma máquina de cache em memória faz.
Por isso, a presença costuma ser dividida em partes, renovada com menos frequência, ou atualizada só quando muda.

#### A5 — Grupos: entregas e tiques

**TELA:** um grupo de N pessoas; uma mensagem entra e se abre em N − 1 setas de entrega, e volta com até N − 1 confirmações "entregue". Depois, a confirmação de "lida" por mensagem é riscada (P14) e substituída por uma fileira de cursores, um por pessoa: "Ana: leu até 47" · "Bruno: até 45" · …, com a etiqueta "uma confirmação cobre tudo até ali". Por fim, um grupo enorme com o tile do usuário-estrela ao lado (aula 15.3 §4): a entrega sai por um **worker**, fora da requisição de envio, e a tela "informações da mensagem" calcula "lida por todos" só quando alguém a abre.

**NARRAÇÃO:**
Por último, os grupos. Num grupo de N pessoas, uma mensagem vira **N menos uma entregas**, e até N menos uma confirmações de entregue.
Por isso, o "lida" não se guarda por mensagem. Ele se guarda como um **cursor de leitura**, um número por pessoa: "a Ana leu até a quarenta e sete". Uma confirmação só cobre todas as mensagens até ali.
E um grupo muito grande volta a ser o problema da celebridade, do feed. A entrega se faz por um worker, fora da requisição de envio. E o "lida por todos" pode ser calculado só quando alguém abre a tela de informações daquela mensagem.

### 8. Com a IA (≈ 1 min 35 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code, o exemplo do curso, com a etiqueta "qualquer assistente serve". O pedido, em texto: "Num chat, explique o que cada um dos três tiques confirma, quem dá a ordem das mensagens e o que acontece quando a rede cai no meio do envio." A resposta da IA, curta: "1º tique: o servidor gravou · 2º: chegou ao aparelho de quem recebe · azul: a pessoa leu · ordem: número dado pelo servidor, por conversa · rede caiu: o app reenvia com o mesmo identificador, e o servidor responde 'já tenho'". Ao lado, o cartão "confira": "o primeiro tique é 'gravado no banco', não 'enviado'? ✓" · "a ordem vale por conversa, não no sistema inteiro? ✓" · "o reenvio usa o mesmo identificador? ✓".

**NARRAÇÃO:**
Agora, a aula inteira feita com uma IA. O exemplo do curso é o Claude Code, mas qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Peça o que cada tique confirma, quem dá a ordem e o que acontece quando a rede cai no meio do envio.
Ela devolve: o primeiro tique, o servidor gravou; o segundo, chegou ao aparelho; o azul, a pessoa leu. A ordem é um número do servidor, por conversa. E, se a rede cai, o app reenvia com o mesmo identificador.
Confira com a aula, ponto por ponto. O primeiro tique quer dizer **gravado no banco**, não só "saiu do celular". A ordem vale dentro de cada conversa, não no sistema inteiro. E o reenvio só é seguro porque o servidor reconhece o identificador.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. O pedido: "Agora escreva, com Postgres e Pub/Sub, o envio de mensagem que não duplica nas tentativas, e a chamada de reconexão de um aparelho." A resposta da IA aparece, e quatro trechos ganham marca de falha (P14), um por vez, cada um com a correção ao lado: "ordem = horário do aparelho" → "número do servidor, por conversa (A1)" · "publica no Pub/Sub e grava depois" → "grava, depois avisa" · "evita duplicata comparando o texto" → "identificador do cliente com regra de unicidade (A2)" · "`GET /conversas/123/mensagens?pagina=3`" → "cursor por aparelho: depois da 41, até 100 (A3)".

**NARRAÇÃO:**
Agora, o aprofundado. Peça o envio que não duplica e a chamada de reconexão. Revise com as partes do Aprofundando. Quatro erros típicos aparecem nesse nível.
Ela costuma ordenar pelo **horário do aparelho**. Troque pelo número dado pelo servidor, por conversa, um dos dois caminhos da parte A1.
Ela costuma avisar pelo Pub/Sub e só depois gravar. Se o processo cair entre as duas coisas, a mensagem some. Grave antes de avisar.
Ela costuma evitar duplicata comparando o texto. Duas mensagens "ok" seguidas são legítimas. Quem deduplica é o identificador do cliente, com uma regra de unicidade no banco, como na parte A2.
E, na reconexão, ela costuma paginar por número de página. Enquanto o app baixa, chegam mensagens novas, e a página escorrega. Peça o cursor da parte A3: cada aparelho pede a partir do seu "até onde recebi".

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: grave antes de avisar, numere no servidor por conversa, reenvie com o mesmo identificador e recupere o que falta pelo número.
Na próxima aula: o checkout de uma loja na Black Friday.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Alguém reclama: "a minha mensagem ficou uma hora com um tique só". Onde ela está, e o que acontece quando o destinatário voltar? (→ §3, §4)
2. A confirmação de envio não voltou e o app reenviou. Como o servidor evita a mensagem duplicada? (→ §3, A2)
3. Por que o chat não pode depender só de Pub/Sub para entregar mensagens, como o placar fazia? (→ §4; aula 15.4a §3)

<details><summary>Respostas</summary>

1. (§3, §4) Um tique quer dizer gravada no servidor, ainda não entregue no aparelho de quem recebe (que está sem rede ou desligado). Ela não se perdeu: quando o aparelho reconectar, ele diz até onde tem, recebe o que falta lido do banco, e o segundo tique aparece.
2. (§3, A2) Cada mensagem leva um identificador gerado pelo app. O servidor vê que já gravou aquele identificador e devolve a mesma confirmação, sem gravar de novo; quem garante isso, mesmo com dois reenvios no mesmo instante, é a regra de unicidade no banco.
3. (§4; aula 15.4a §3) Porque um Pub/Sub sem retenção, como o do Redis, não guarda mensagem: quem estava desconectado perde. (Kafka, Redis Streams e Google Cloud Pub/Sub guardam, mas mesmo assim o registro da conversa fica no banco.) No chat cada mensagem é única, então ela é gravada no banco primeiro, e quem reconecta busca o que falta pelo número.
</details>

---

## Exercício (≈ 25 min, fora do vídeo)

1. Desenhe o fluxo de uma mensagem num grupo de 5 pessoas, com os três tiques. Onde a mensagem é gravada? Quem numera?
2. Escreva a tabela de mensagens: chave de partição, chave de ordenação e as colunas. Inclua o identificador gerado pelo app e diga onde está a regra que impede gravar duas vezes.
3. Simule o túnel: o aparelho tem até a mensagem 41 e a conversa está na 47. Escreva a requisição de reconexão e a resposta.
4. Peça à IA que você usa para escolher entre WebSocket e POST + SSE para um chat de atendimento com 3 mensagens por minuto. Ela pode concordar ou não; explique a sua escolha com a regra da direção e do volume.

## Frase-resumo

> **No chat, grave antes de avisar, numere por conversa no servidor e reenvie com o mesmo identificador: nada se perde, nada se duplica.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Confirmação (*ack*) | aviso de que uma etapa terminou: gravada, entregue, lida |
| Identificador do cliente | id que o app gera para a mensagem; permite reenviar sem duplicar |
| Pelo menos uma vez | reenviar até confirmar; pode chegar repetido, por isso o servidor é idempotente |
| Número de sequência | posição da mensagem na conversa, dada pelo servidor |
| Ordem por conversa | garantir a ordem dentro de cada conversa, não no sistema inteiro |
| Histórico | o registro das mensagens no banco, de onde o reconectar recupera o que falta |
| Presença | saber quem está conectado agora, e em qual servidor |
| Notificação *push* | aviso do sistema do celular para quem está offline |
| Cursor por aparelho | até que número cada aparelho do usuário já recebeu; cada um retoma do seu |
| Regra de unicidade | restrição do banco que recusa uma segunda linha com a mesma chave (aqui, conversa + remetente + identificador do cliente); é ela que impede a duplicata, não um "se" no código |
| Cursor de leitura | "li até o número N": um número por pessoa e por conversa, que confirma de uma vez todas as mensagens até N |
| Id ordenado pelo tempo | identificador que começa pelo horário (como o Snowflake ou o UUID versão 7), gerado sem coordenação entre servidores |
