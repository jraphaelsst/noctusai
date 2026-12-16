# Banco de perguntas — Aula 15.4a — Projeto: tempo real por difusão (placar ao vivo)

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte An da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula anterior. Números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**Conceitos**
- difusão: o mesmo estado empurrado para muitas telas → §1, §3
- a escada polling → long polling → SSE → WebSocket, e o que cada degrau faz na rede → §2
- direção da conversa como critério (não velocidade); POST + SSE como desenho válido → §2
- Pub/Sub (publicar e assinar); o sem retenção perde no reconectar ("publicar e esquecer") → §3; aula 13.2 §2
- estado completo (*snapshot*) + número de versão → consumidor idempotente → §3; aula 7.5 §4
- o mapa "partida → conexões" na memória de cada nó; uma assinatura por processo → §3, §6
- campos do SSE (`data:`, `event:`, `id:`, `retry:`, comentário), `EventSource` → A1
- `Last-Event-ID`: o navegador manda, o servidor decide o que reenviar → §4, A2
- abertura do WebSocket (`Upgrade`, `101`, `Sec-WebSocket-Key/Accept`) → §2, A4

**Números e contas**
- conexões por nó (dezenas de milhares, talvez 100 mil) → número de nós → §4
- banda do evento: telas × tamanho ÷ janela × 8 → total e por nó; o Pub/Sub entrega uma cópia por nó → §4
- custo do polling: telas ÷ intervalo = requisições/s → A3
- reconexão em massa: conexões do nó ÷ janela de espalhamento → A3, §5
- limite de 6 conexões por origem no HTTP/1.1 → §4
- tempo de silêncio padrão de 60 s (nginx `proxy_read_timeout`, ALB da AWS) × batimento a cada 15 s → A5

**Como fazer**
- olhar um stream: `curl -N`; Chrome → Network → aba EventStream; conferir `Content-Type` e requisição pendente → A1
- olhar um WebSocket: Network → filtro WS → Messages → A4
- desligar o buffer: `proxy_buffering off;` ou `X-Accel-Buffering: no` → A5, §4
- repassar o `Upgrade` no nginx → A4
- autenticar sem token na URL: cookie seguro, ticket curto de uso único, cliente que manda cabeçalho → §4, §8, A1
- ler o log de acesso e achar o "polling sem querer" (muitas requisições curtas; duração redonda repetida) → §6, A5
- espalhar a reconexão com jitter; servir o estado completo pela CDN com cache de 1 s → §5, A3; aula 7.4 §3; aula 6.7

**Julgamento**
- polling é perfeito para poucos usuários; long polling é legítimo e reserva → §2
- só o servidor fala → SSE; os dois falam o tempo todo → WebSocket; POST + SSE vale → §2
- quando o Pub/Sub sem retenção serve (estado completo) e quando não serve (mensagem única → próxima aula) → §3, §9
- quando o `Last-Event-ID` exige um buffer de eventos no servidor → A2
- conexão aberta custa memória e operação (deploy derruba milhares) → §5

**Crenças erradas (e o caso que refuta)**
- "WebSocket é mais rápido que SSE" → com a conexão aberta, latência parecida; a diferença é direção, binário e infraestrutura → §2
- "long polling não escala" → produtos grandes funcionaram assim por anos, e ele é a reserva → §2
- "Pub/Sub garante entrega" → o sem retenção (Redis) não guarda nada para quem está fora → §3
- "com `Last-Event-ID` nada se perde" → o servidor só reenvia se guardou os eventos → A2
- "funciona na minha máquina, então funciona em produção" → buffer de proxy e corte por silêncio; vira polling sem querer → §4, §6, A5
- "uma assinatura no Pub/Sub por cliente é mais simples" → esgota o Pub/Sub antes do servidor → §6
- "token na URL é prático e seguro com HTTPS" → URL vaza em log, histórico e cabeçalho de referência → §4, Teste

**Casos reais**
- placar ao vivo de uma final de Copa (10 milhões de telas, valores de exemplo) → §1, §4
- status do pedido, posição do entregador como difusão de mão única → §6
- padrões públicos: RFC 6455, WHATWG/MDN (SSE), docs do Redis Pub/Sub e do nginx → §2–§4, A1–A5

**Ligações**
- vem de: 1.6 (HTTP, 101), 6.5 (balanceador), 6.6 (cache), 6.7 (CDN), 7.4 (retry e jitter), 7.5 (consumidor idempotente), 13.2 (fila × log), 15.1 (roteiro, banda com × 8)
- vai para: 15.4b (chat: mensagem única, não tolera perda), extensão opcional do projeto-espinha (status do pedido por SSE)
- confunde-se com: Pub/Sub com retenção (Kafka, Redis Streams) × sem retenção; "push" do celular (notificação do sistema) × SSE

## Objetivos

Ao final, o aluno consegue…
- **O1** diferenciar os quatro degraus e escolher o transporte pela direção da conversa.
- **O2** explicar por que estado completo + versão torna tolerável o Pub/Sub sem retenção, e o que o `Last-Event-ID` faz e não faz.
- **O3** calcular nós de conexão, banda de um evento (total e por nó), custo do polling e ritmo de reconexão.
- **O4** encontrar e ler um stream SSE ou WebSocket com `curl -N` e as ferramentas do navegador.
- **O5** decidir os detalhes de produção: HTTP/2, buffer, batimento, `id:`, autenticação sem token na URL, uma assinatura por processo.
- **O6** criticar crenças comuns sobre tempo real com o caso que as refuta.
- **O7** interpretar um log de acesso e um stream bruto para diagnosticar "polling sem querer" e reconexão.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**B1 · O1 · diferenciar · → §2**
Para cada caso, escolha o degrau e diga por quê: (a) painel interno de 8 pessoas que mostra a fila de tickets; (b) posição do entregador no mapa; (c) editor de texto em que duas pessoas digitam no mesmo documento; (d) chat de atendimento com 2 mensagens por minuto.
- *Gabarito:* (a) **polling**: poucos usuários, simples e suficiente. (b) **SSE**: só o servidor fala. (c) **WebSocket**: os dois lados falam o tempo todo. (d) **POST + SSE** (ou WebSocket): direção nos dois sentidos, mas volume baixo; o envio aproveita o HTTP que já existe.
- *Erro típico:* WebSocket em tudo "por garantia". Paga infraestrutura de mão dupla onde só um lado fala.

**B2 · O1 · explicar · → §2**
Explique por que, com a conexão já aberta, SSE e WebSocket entregam o placar com latência parecida. Então o que os diferencia?
- *Gabarito:* nos dois, o servidor escreve numa conexão já aberta e o dado desce na hora; não há nova requisição. A diferença é **direção** (SSE só servidor → cliente), **tipo de dado** (SSE é texto; WebSocket aceita binário) e o que cada um exige da infraestrutura (WebSocket troca de protocolo e pede proxy que repasse o `Upgrade`).
- *Erro típico:* "WebSocket é mais rápido porque é outro protocolo". A velocidade de entrega numa conexão aberta não muda; muda o que você precisa operar.

**B3 · O2 · explicar · → §3; aula 7.5 §4**
Por que o placar carrega um número de versão, e o que a tela faz com ele?
- *Gabarito:* a tela só aplica um placar com versão **maior** do que a que já tem. Mensagem repetida (mesma versão) ou atrasada (versão menor) é ignorada. É o consumidor idempotente: receber de novo não muda o resultado.
- *Erro típico:* "para ordenar as mensagens no servidor". A versão é usada na ponta, para descartar o velho; a ordem de chegada pode variar.

**B4 · O3 · calcular · → §4**
Um app de apuração de eleição espera 6 milhões de telas abertas no pico. Cada nó segura 40 mil conexões, e você quer 30% de folga (usar no máximo 70% de cada nó). Quantos nós?
- *Gabarito:* 6.000.000 ÷ 40.000 = 150 nós a 100%. Com 70% de uso: 150 ÷ 0,7 ≈ **215 nós**.
- *Erro típico:* multiplicar por 1,3 (150 × 1,3 = 195). Folga de 30% quer dizer usar 70%, então divide por 0,7.

**B5 · O3 · calcular · → §4; aula 15.1 A1**
Na apuração acima, cada atualização tem 2 KB e precisa chegar a 4 milhões de telas em 4 segundos. Com 100 nós, qual a banda total e por nó? Quantas cópias o Pub/Sub entrega?
- *Gabarito:* 4.000.000 × 2 KB = 8 GB; ÷ 4 s = 2 GB/s; × 8 = **16 Gbps** no total; ÷ 100 = **160 Mbps por nó**. O Pub/Sub entrega **100 cópias**, uma por nó; quem multiplica por milhares são os nós.
- *Erro típico:* esquecer o × 8 (dar 2 Gbps) ou achar que o Pub/Sub manda 4 milhões de cópias.

**B6 · O3 · calcular · → A3**
Um painel de cotações com 400 mil telas faz polling a cada 2 segundos. Quantas requisições por segundo? E se virar SSE, com 1 atualização a cada 5 segundos?
- *Gabarito:* polling: 400.000 ÷ 2 = **200 mil requisições/s**, cada uma com cabeçalhos inteiros e a maioria sem novidade. SSE: 400 mil conexões abertas e **400.000 ÷ 5 = 80 mil mensagens/s**, sem novas requisições e sem cabeçalho por mensagem.
- *Erro típico:* achar que SSE "não gasta nada". Ele troca requisições por conexões abertas (memória) e ainda entrega uma mensagem por tela por atualização.

**B7 · O3 · calcular · → §5, A3; aula 7.4 §3**
Um deploy derruba um nó com 70 mil conexões. Sem jitter, todas voltam em 1 segundo. Com jitter espalhado por 35 segundos, qual o ritmo? Que outra leitura acompanha cada reconexão, e de onde ela deve vir?
- *Gabarito:* sem jitter: **70 mil/s**. Com 35 s: 70.000 ÷ 35 = **2.000 reconexões/s**. Cada reconexão lê o placar completo primeiro; como é igual para todos, ele vem de uma URL comum com cache de ~1 s na CDN, não do banco.
- *Erro típico:* só espalhar a reconexão e esquecer a leitura do placar, que continua batendo na mesma chave.

**B8 · O4 · achar · → A1**
O front-end diz que "o SSE não chega". Que comando você roda no terminal e onde olha no navegador? Que duas coisas confere?
- *Gabarito:* `curl -N https://…/stream` (o `-N` desliga o buffer do curl e mostra os eventos chegando). No Chrome: Network → requisição do stream → aba **EventStream**. Confiro o `Content-Type: text/event-stream` e se a requisição fica **pendente** (aberta); se termina em segundos e reaparece, é polling sem querer.
- *Erro típico:* testar com `curl` sem `-N` e concluir que nada chega, quando é o próprio curl segurando a saída.

**B9 · O7 · interpretar · → A1, A2**
O stream bruto mostra:
```
retry: 2000
id: 118
event: placar
data: {"versao":118,"a":0,"b":2}

: ping

id: 119
event: placar
data: {"versao":119,"a":1,"b":2}

```
Quantos eventos o navegador entrega à aplicação? O que é `: ping`? Se a conexão cair logo depois, o que o navegador faz, quando, e com que cabeçalho?
- *Gabarito:* **dois** eventos (`placar` 118 e 119); `: ping` é comentário (batimento), o navegador ignora. Ao cair, espera ~2.000 ms (o `retry:`) e reabre a requisição com `Last-Event-ID: 119`.
- *Erro típico:* contar três eventos (o ping como evento) ou achar que o navegador reenvia o `id` 118.

**B10 · O7 · interpretar · → §6, A5**
No log de acesso da rota `/stream`, a mesma tela aparece assim: `200 60,0 s` · `200 60,0 s` · `200 60,0 s`… durante toda a partida. O stream funciona e a tela atualiza. O que está acontecendo e como corrigir?
- *Gabarito:* é SSE **virando polling sem querer**: alguém no caminho corta a conexão após 60 s de silêncio (o `proxy_read_timeout` padrão do nginx, ou o tempo ocioso do balanceador), e o navegador reconecta. Duração redonda e repetida é tempo limite. Correção: batimento (`: ping`) a cada ~15 s, abaixo do limite; e conferir que o buffer está desligado.
- *Erro típico:* "está tudo bem, a tela atualiza". Funciona, mas multiplica conexões e abre buracos a cada corte.

**B11 · O5 · decidir · → §4, A5**
O stream funciona na sua máquina, mas em produção os eventos chegam de 20 em 20 segundos, em blocos. O que provavelmente é, e o que você muda?
- *Gabarito:* **buffer do proxy**: ele junta a resposta antes de repassar. Desligo na rota do stream (`proxy_buffering off;` no nginx, ou o cabeçalho `X-Accel-Buffering: no` vindo da aplicação).
- *Erro típico:* aumentar os nós de SSE. O atraso não é de capacidade; é de buffer no caminho.

**B12 · O5 · decidir · → A4**
O WebSocket do chat de suporte funciona apontando direto para o servidor, mas atrás do nginx a conexão falha com `400`. O que você procura na configuração?
- *Gabarito:* se o proxy repassa os cabeçalhos da troca de protocolo: `proxy_set_header Upgrade $http_upgrade;` e `proxy_set_header Connection "upgrade";`. Sem eles, o servidor recebe um `GET` comum, não responde `101` e recusa.
- *Erro típico:* trocar a biblioteca de WebSocket do servidor. O servidor está certo; o pedido de troca morreu no proxy.

**B13 · O5 · decidir · → §6**
Cada nó de SSE tem 50 mil conexões e 200 nós estão no ar. Um colega abre uma assinatura no Pub/Sub para cada conexão. Quantas assinaturas são, contra quantas no desenho certo? O que você muda?
- *Gabarito:* 50.000 × 200 = **10 milhões** de assinaturas, contra **200** (uma por processo, com um nó = um processo). Cada processo abre uma conexão com o Pub/Sub e reparte as mensagens pelo seu mapa "partida → conexões".
- *Erro típico:* achar que é só "mais memória no servidor". Quem esgota primeiro é o Pub/Sub.

**B14 · O6 · refutar · → §2**
Um colega diz: "long polling é gambiarra antiga, não escala, nem vale mencionar na entrevista". Responda.
- *Gabarito:* produtos grandes funcionaram com long polling por anos, e ele segue sendo a **reserva** quando SSE ou WebSocket falham (proxy que não deixa a conexão aberta, rede restritiva). Ele custa uma requisição por evento, o que é aceitável quando os eventos são raros.
- *Erro típico:* concordar e listar só SSE e WebSocket. Mencionar o degrau de reserva mostra que você pensa na falha.

**B15 · O6 · refutar · → A2; aula 13.2 §3**
"Coloquei `id:` em todo evento, então ninguém perde nada: o `Last-Event-ID` resolve." Vale para um stream de lances de leilão, em que cada lance é um evento diferente?
- *Gabarito:* não. O navegador só **informa** o último id; o servidor tem de ter guardado os lances recentes (num log com retenção) para reenviar a partir do id seguinte ao informado. Com Pub/Sub sem retenção e sem buffer, o id chega e não há o que reenviar. No placar, isso não importa porque cada mensagem é o estado completo.
- *Erro típico:* tratar o `Last-Event-ID` como garantia de entrega. Ele é só o pedido; a garantia é o armazenamento.

**B16 · O2 · diferenciar · → §3; aula 13.2 §2–§3**
Qual a diferença entre o Pub/Sub do Redis e um log como o Kafka ou o Redis Streams, para quem reconecta? Por que o placar pode usar o primeiro?
- *Gabarito:* o Pub/Sub do Redis entrega a quem assina **agora** e não guarda nada (no máximo uma vez); o log **guarda** as mensagens, e quem volta lê de onde parou. O placar usa o primeiro porque cada mensagem é o estado completo com versão, e quem reconecta lê o placar do cache.
- *Erro típico:* "o Redis é em memória, então perde; o Kafka é em disco, então não perde". A diferença é retenção (guardar para depois), não só onde mora.

**B17 · O7 · interpretar · → §8 (IA2), A1, A5**
Você testou atrás do nginx o servidor SSE que a IA escreveu. No `curl -N`, a resposta termina a cada 60 s, sempre com a mesma duração, e o navegador reconecta. No código, os eventos não têm `id:` e não há nenhuma linha começando com `:`. O que está acontecendo e o que você pede à IA?
- *Gabarito:* Duração redonda e repetida é o tempo de silêncio de alguém no caminho (o nginx corta a leitura ociosa em 60 s por padrão). Falta o batimento: um comentário `: ping` a cada ~15 s. E falta `id:` em cada evento, para o navegador mandar o `Last-Event-ID` ao reconectar.
- *Erro típico:* aumentar o tempo limite do proxy para horas, em vez de pôr o batimento, ou achar que o servidor está caindo.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar).** Narração sem mudança (959 palavras). Criado o "Para aprofundar": A1 (anatomia do stream SSE, `EventSource` sem cabeçalhos, como olhar com `curl -N` e a aba EventStream), A2 (o que o `Last-Event-ID` faz e não faz; `204` encerra a reconexão), A3 (a conta do polling, do SSE e da reconexão em massa), A4 (abertura do WebSocket pela RFC 6455; proxy que repassa `Upgrade`; ver na aba WS), A5 (buffer e tempo de silêncio; batimento; duração redonda no log). Glossário +5. Teste da aula mantido, com ponteiros. Nenhum erro de precisão no conteúdo existente; as contas do roteiro (40 Gbps, ~270 Mbps por nó, ~66 mil reconexões por nó) foram refeitas e conferem.
- **Lacunas que ficaram:** WebSocket sobre HTTP/2 (RFC 8441) não é ensinado (fora do escopo da aula); a capacidade "50 a 100 mil conexões por nó" segue como ordem de grandeza de exemplo, sem medição própria.
- **2026-12-15 (decisão do dono: tudo dentro da aula).** O "Para aprofundar" (leitura fora do vídeo) virou a seção narrada §7 "Aprofundando", com as mesmas partes A1… (TELA + NARRAÇÃO, nada de conteúdo perdido); os ponteiros `→ An` continuam valendo e agora apontam para partes narradas. Sem teto de tempo: narração total 1.937 palavras (≈ 11,1 min), dos quais 977 na seção "Aprofundando".
- **2026-12-15 — checagem de fatos:** 3 confirmados (60 s do ALB, 60 s do `proxy_read_timeout`, `X-Accel-Buffering: no` desliga o buffer), 0 corrigidos, 0 sem fonte.
- **2026-12-15 (ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração).** A §8 "Com a IA" passou a IA1 (o básico com a IA: o pedido, a resposta e o que conferir) e IA2 (aprofundando com a IA: partes A1, A5 e outras aplicadas com a IA, com os erros típicos de antes mantidos). Ponteiros `→ §8` continuam valendo. Nova pergunta B17 (interpretar a saída da IA, → §8 IA2). Narração total 1937 → 2126 palavras (267 na seção "Com a IA").
