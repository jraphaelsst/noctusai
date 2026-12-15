# Aula 15.4b — Projeto: chat

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~5,0 min de narração (≈ 883 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno projeta uma conversa bidirecional: escolhe WebSocket (ou POST + SSE), explica cada confirmação de entrega, garante a ordem dentro de cada conversa com um número dado pelo servidor e recupera o histórico ao reconectar, sem perder nem duplicar mensagem, inclusive quando o nó de conexão cai; estima mensagens por segundo e armazenamento. |
| Pré-requisito | Aula 15.4a · 2.3 (cursor do servidor) · 7.5 (idempotência) · 11.5 (particionamento) · 13.2 (fila × log) |
| Fontes (internas, não narradas) | Lacuna parcial: o especialista cobre só a difusão (ver 15.4a); o núcleo do chat vem de fonte substituta: RFC 6455 (WebSocket) · MDN (SSE, `Last-Event-ID`) · blog público de engenharia do Discord, "How Discord Stores Billions of Messages" (2017: partição por canal e janela de tempo, ids ordenados pelo tempo) e "How Discord Stores Trillions of Messages" (2023: troca de banco com o volume) · Alex Xu, *System Design Interview* vol. 1, cap. "Design a chat system" (servidores com estado, serviço de presença, id de mensagem ordenável, sincronização entre aparelhos) · central de ajuda pública do WhatsApp (significado dos tiques) · mapa v2, decisão #1 e flag "Pub/Sub perde mensagem no reconectar" · "Da prática" marcado como experiência nossa (POST + SSE na nossa plataforma) e do blog do Discord · revisão 2026-12-05: conta de volume nossa (valores de exemplo); Alex Xu (sincronização entre aparelhos) |
| Aplicação de referência | WhatsApp (os tiques) e Discord (o histórico), reais; na tela, balões e tiques genéricos (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" A1–A5 (contador por conversa × id ordenado pelo tempo; tabela com regra de unicidade e o fluxo do envio que não duplica; API do reconectar com cursor por aparelho; presença e roteamento, com a conta do batimento; grupos e o cursor de leitura); glossário +3; teste com ponteiros; narração sem mudança |
| Produção (vídeo) | não produzida |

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

### 7. Com a IA (≈ 35 s)

**TELA:** uma janela de chat genérica, sem marca, devolve o código de envio. Três pontos ganham marca de falha (P14), um por vez: "ordem = horário do aparelho" · "publica no Pub/Sub e grava depois" · "evita duplicata comparando o texto". Ao lado, as correções: "número do servidor, por conversa" · "grava, depois avisa" · "identificador do cliente com regra de unicidade".

**NARRAÇÃO:**
Peça à IA que você usa o fluxo de envio e o de reconexão, e revise três pontos.
Ela costuma ordenar pelo **horário do aparelho**. Troque pelo número dado pelo servidor, por conversa.
Ela costuma avisar pelo Pub/Sub e só depois gravar. Se o processo cair entre as duas coisas, a mensagem some. Grave antes de avisar.
E ela costuma evitar duplicata comparando o texto. Duas mensagens "ok" seguidas são legítimas. Quem deduplica é o identificador do cliente, com uma regra de unicidade no banco.

### 8. Fechamento (≈ 15 s)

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

## Para aprofundar (leitura, fora do vídeo)

**A1. Como o servidor dá o número da conversa: dois caminhos.** A narração disse "quem numera é o servidor". Há dois jeitos comuns, com custos diferentes:
- **contador por conversa.** A conversa tem uma coluna `ultima_seq`. Na mesma transação que grava a mensagem, o servidor faz `UPDATE conversas SET ultima_seq = ultima_seq + 1 WHERE id = $1 RETURNING ultima_seq` e usa o número devolvido. Ganha: números seguidos, sem buracos (40, 41, 42), e o "tenho até 41" é exato. Paga: dentro de uma conversa, as gravações entram em fila na mesma linha. Numa conversa de duas pessoas isso não pesa; num grupo enorme e muito ativo, a linha do contador vira uma **linha quente** (aula 11.6 §2).
- **id ordenado pelo tempo**, gerado sem coordenação: o Snowflake (formato criado no Twitter e usado pelo Discord: 64 bits com o horário em milissegundos, o número da máquina e uma sequência local) ou o UUID versão 7 (aula 11.5 §6). Ganha: nenhuma linha quente, qualquer servidor gera. Paga: os números têm buracos, e a ordem entre servidores diferentes é tão boa quanto os relógios deles; duas mensagens no mesmo milissegundo, em máquinas diferentes, podem sair em qualquer ordem.
Nos dois casos, o reconectar funciona igual: "me mande tudo **depois** do número X". O que muda é se o aparelho consegue perceber um buraco (com o contador, sim).

**A2. A tabela de mensagens e a gravação que não duplica.** Uma forma da tabela (Postgres, valores de exemplo):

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

A chave `(conversa_id, seq)` deixa as mensagens de uma conversa juntas e em ordem: abrir a conversa é ler o fim de uma faixa. O fluxo do envio, numa transação:
1. procura `id_cliente` daquele remetente naquela conversa; se já existe, devolve o `seq` que está lá (é um reenvio) e para;
2. se não existe, pega o próximo número (A1) e insere;
3. se dois reenvios iguais chegarem no mesmo instante, os dois passam pelo passo 1, mas a **regra de unicidade** deixa só um inserir; o outro recebe erro de unicidade, desfaz a transação e relê o `seq` gravado.
O passo 1 é atalho; a garantia é a regra de unicidade no banco, como na chave de idempotência da aula 7.5 §3.

**A3. A API do reconectar.** Uma forma simples, com cursor (aula 2.3 §4):
- `GET /conversas/123/mensagens?depois_de=41&limite=100` → devolve as mensagens 42, 43, … em ordem, e um campo dizendo se há mais (se houver, o app pede de novo com `depois_de` igual ao último que recebeu);
- cada **aparelho** guarda o seu próprio "até onde recebi" por conversa (o celular em 43, o computador em 40), e cada um pede do seu ponto;
- ao receber, o aparelho manda "recebi até 47": é o segundo tique de todas elas de uma vez.
Paginação por deslocamento (`?pagina=3`) aqui falha: enquanto o app baixa, chegam mensagens novas e a página "escorrega" (aula 2.3 §3).

**A4. Presença e roteamento: em que nó está o destinatário?** Para entregar ao vivo, o servidor que gravou precisa saber em que nó de conexão o destinatário está. Dois jeitos comuns:
- **canal por usuário no Pub/Sub**: quando o aparelho conecta num nó, o nó assina o canal "usuário 77"; quem grava a mensagem publica nesse canal. Se ninguém assina, a mensagem fica só no banco e sai uma notificação *push*;
- **registro de presença**: uma chave "usuário 77 → nó 12" num armazenamento em memória, com prazo de validade (TTL), renovada a cada batimento. Se o nó cai, as chaves expiram sozinhas.
A conta que pesa é a do batimento: **conectados ÷ intervalo** é o número de escritas por segundo no registro. Com 10 milhões conectados e batimento a cada 30 s (valores de exemplo), são ~333 mil escritas por segundo, mais do que uma máquina de cache em memória faz (aula 15.1 §2). Por isso a presença costuma ser dividida em partes, renovada com menos frequência, ou atualizada só quando muda.

**A5. Grupos: entregas e tiques.** Num grupo de N pessoas, uma mensagem vira **N − 1 entregas** e até N − 1 confirmações de "entregue". Por isso:
- o "lida" não se guarda por mensagem, e sim como **cursor de leitura** por pessoa: "Ana leu até o 47". Uma confirmação cobre todas as mensagens até ali;
- grupo muito grande volta a ser o problema da celebridade (aula 15.3 §4): a entrega se faz por um worker, fora da requisição de envio, e o "lida por todos" pode ser calculado só quando alguém abre a tela de informações da mensagem.
