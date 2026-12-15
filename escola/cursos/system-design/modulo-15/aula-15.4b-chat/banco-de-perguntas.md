# Banco de perguntas — Aula 15.4b — Projeto: chat

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte An da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula anterior. Números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**Conceitos**
- mensagem única × estado completo (o que muda em relação ao placar) → §2; aula 15.4a §3
- transporte: WebSocket ou POST + SSE, pela direção e pelo volume → §2
- os três tiques = três confirmações (gravada no servidor, entregue no aparelho, lida) → §3
- identificador do cliente + servidor idempotente = efeito de uma entrega ("pelo menos uma vez" + idempotência) → §3; aula 7.5 §3
- ordem por conversa com número dado pelo servidor; ordem global é cara e inútil → §4
- histórico como registro; Pub/Sub sem retenção só avisa; **grave antes de avisar** → §4, §8
- cursor por aparelho; reconectar pedindo "depois do N" → §4, A3
- queda do nó de conexão: a garantia é o banco → §4
- presença e roteamento (em que nó está o destinatário) → A4
- cursor de leitura e fan-out de grupo → §5, A5

**Números e contas**
- volume: usuários × mensagens ÷ 86.400 × pico → §2; aula 15.1 §2
- armazenamento: mensagens/dia × bytes × 365 (× cópias) → §2; aula 15.1 A1
- nós de conexão: conectados ÷ conexões por nó → §2; aula 15.4a §4
- escritas de presença: conectados ÷ intervalo do batimento → A4
- grupo: N − 1 entregas por mensagem; cursor de leitura reduz as confirmações → §5, A5

**Como fazer**
- tabela com chave `(conversa_id, seq)` e `UNIQUE (conversa_id, remetente_id, id_cliente)` → A2
- fluxo do envio: procura o id do cliente → numera → insere; corrida resolvida pela unicidade → A2
- numerar: `UPDATE … SET ultima_seq = ultima_seq + 1 … RETURNING` ou id ordenado pelo tempo → A1
- reconectar: `GET /conversas/{id}/mensagens?depois_de=N&limite=…` (cursor, não deslocamento) → A3; aula 2.3 §3–§4

**Julgamento**
- WebSocket para troca rápida ("digitando"); POST + SSE para atendimento de baixo volume → §2
- contador por conversa (sem buracos, linha quente em grupo enorme) × id por tempo (sem coordenação, buracos, ordem tão boa quanto os relógios) → A1
- retenção: "por quanto tempo guardar?" decidido no começo → §5
- presença: dividir, renovar menos, ou atualizar só quando muda → A4

**Crenças erradas (e o caso que refuta)**
- "ordenar pelo horário do aparelho" → relógios discordam por segundos; mensagens trocam de lugar → §4, §8
- "publicar no Pub/Sub e gravar depois" → se o processo cai entre os dois, a mensagem some → §4, §8
- "evitar duplicata comparando o texto" → dois "ok" seguidos são legítimos → §8
- "um `if já existe` no código basta" → dois reenvios no mesmo instante passam os dois; a unicidade no banco decide → A2; aula 7.5 §3
- "um tique só = mensagem perdida" → está gravada; espera o aparelho voltar → §3, Teste
- "ordem global é mais segura" → cara e inútil; a ordem que importa é a da conversa → §4
- "o nó caiu, perdemos as mensagens" → a entrega ao vivo é otimização; a garantia é o banco → §4

**Casos reais**
- WhatsApp: os tiques (central de ajuda pública) → §1, §3
- Discord: chave canal + janela de tempo, ids ordenados pelo tempo, trocas de banco de bilhões a trilhões (blog de engenharia, 2017 e 2023) → §6, A1
- POST + SSE no atendimento da nossa plataforma (experiência nossa) → §6

**Ligações**
- vem de: 15.4a (transportes, Pub/Sub sem retenção), 2.3 (cursor), 7.5 (idempotência), 11.5 (partição, ids sem coordenação), 11.6 (linha quente), 13.2 (fila × log), 15.1 (estimativa), 15.3 (celebridade e fan-out)
- vai para: 15.5 (idempotência no checkout), 15.6 (o banco como barreira)
- confunde-se com: id do cliente (deduplicar) × número de sequência (ordenar); notificação *push* × SSE

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar por que o chat não tolera o que o placar tolerava, e o que cada tique confirma.
- **O2** calcular volume, armazenamento, nós de conexão, escritas de presença e entregas num grupo.
- **O3** diferenciar identificador do cliente × número de sequência, e contador por conversa × id ordenado pelo tempo.
- **O4** escrever a regra de unicidade, o fluxo de envio que não duplica e a chamada de reconexão com cursor.
- **O5** decidir o transporte e a reação a falhas (rede caindo, túnel, nó de conexão caindo, retenção).
- **O6** criticar um desenho de colega ou de IA (ordem pelo relógio, avisar antes de gravar, deduplicar pelo texto, ordem global).
- **O7** interpretar um registro de eventos do servidor e uma tabela de mensagens e cursores.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**B1 · O1 · explicar · → §2; aula 15.4a §3**
O placar aceitava perder uma mensagem. Explique por que o chat não aceita, e que mudança de desenho isso força.
- *Gabarito:* no placar, cada mensagem era o estado completo; a próxima consertava a perdida. No chat, cada mensagem é única: perdida, a conversa fica com um buraco. Por isso a mensagem é **gravada no banco antes de ser avisada**, e quem reconecta busca o que falta pelo número; o Pub/Sub sem retenção só avisa quem está conectado.
- *Erro típico:* "o chat precisa de um Pub/Sub mais rápido". Não é velocidade; é ter um registro de onde recuperar.

**B2 · O1 · explicar · → §3**
Para cada tique, diga o que ele confirma e quem manda a confirmação.
- *Gabarito:* 1 tique: o **servidor** gravou no banco e confirmou ao remetente. 2 tiques: o **aparelho do destinatário** recebeu e confirmou. Azuis: o aparelho do destinatário avisou que a pessoa **leu** (abriu a conversa) até aquele ponto.
- *Erro típico:* achar que o segundo tique vem do servidor ao entregar. Ele vem do aparelho de quem recebe; o servidor ter enviado não prova que chegou.

**B3 · O2 · calcular · → §2; aula 15.1 §2, A1**
Um app tem 120 milhões de usuários ativos por dia, 25 mensagens por pessoa, pico 4×, 150 bytes por mensagem e 3 cópias de cada dado. Calcule mensagens por segundo (média e pico) e o armazenamento de um ano.
- *Gabarito:* 120 M × 25 = 3 bilhões/dia; ÷ 86.400 ≈ **34.700/s**; × 4 ≈ **139 mil/s** no pico. 3 bi × 150 B = 450 GB/dia; × 365 ≈ **164 TB/ano**; × 3 cópias ≈ **493 TB**. Como no exemplo da aula, é o armazenamento que pede dividir os dados entre máquinas (por conversa).
- *Erro típico:* esquecer as cópias, ou concluir pela vazão e esquecer que o volume é o que cresce sem parar.

**B4 · O2 · calcular · → §2, A4; aula 15.1 §2**
No pico, 18 milhões de aparelhos ficam conectados; cada nó segura 60 mil conexões. Quantos nós? Se cada aparelho renova a presença com um batimento a cada 30 segundos, quantas escritas por segundo o registro de presença recebe, e uma máquina de cache em memória dá conta?
- *Gabarito:* 18.000.000 ÷ 60.000 = **300 nós**. Presença: 18.000.000 ÷ 30 = **600 mil escritas/s**, várias vezes os ~100 mil por máquina dos números de bolso. Precisa dividir o registro em partes, renovar com menos frequência ou atualizar só quando o estado muda.
- *Erro típico:* esquecer que o batimento é tráfego de fundo contínuo e dimensionar a presença só pelas mensagens.

**B5 · O2 · calcular · → §5, A5**
Um grupo de 800 pessoas recebe 300 mensagens por hora. Quantas entregas por hora? Se cada mensagem gerasse uma confirmação de "lida" por pessoa, quantas seriam? E com cursor de leitura, se cada pessoa abre o grupo 10 vezes por hora?
- *Gabarito:* entregas: 300 × 799 = **239.700/h** (≈ 67/s). "Lida" por mensagem: também até **239.700/h**. Com cursor de leitura: 800 × 10 = **8.000 confirmações/h**, cada uma cobrindo todas as mensagens até ali.
- *Erro típico:* usar 800 em vez de 799 (o remetente não recebe a própria entrega). O erro é pequeno aqui, mas mostra a conta feita sem pensar no fluxo.

**B6 · O3 · diferenciar · → §3, §4**
Qual a diferença entre o identificador do cliente e o número de sequência? Quem gera cada um, quando, e para quê?
- *Gabarito:* o **identificador do cliente** é gerado pelo app ao tocar em enviar, antes de saber se chegou; serve para **deduplicar** reenvios. O **número de sequência** é dado pelo servidor ao gravar; serve para **ordenar** a conversa e para o reconectar ("tenho até N").
- *Erro típico:* usar um só para os dois. O id do cliente não ordena (vem de aparelhos diferentes), e o número do servidor não existe ainda na hora de reenviar.

**B7 · O3 · diferenciar · → A1; aula 11.5 §6**
Contador por conversa ou id ordenado pelo tempo (Snowflake, UUID v7)? Dê uma vantagem e um custo de cada, e um caso em que você escolheria cada um.
- *Gabarito:* **contador**: números sem buracos (o aparelho percebe falta), mas as gravações da conversa entram em fila numa linha; vira linha quente num grupo enorme e muito ativo. Bom para conversas de pessoas e grupos pequenos. **Id por tempo**: sem coordenação nem linha quente, mas tem buracos e a ordem entre servidores depende dos relógios. Bom para canais gigantes, como os do Discord.
- *Erro típico:* "o id por tempo é sempre melhor porque é moderno". Ele troca a garantia de sequência sem buracos por escala; nem toda conversa precisa dessa troca.

**B8 · O4 · achar · → A2; aula 7.5 §3**
Escreva a regra do banco que impede a mesma mensagem de ser gravada duas vezes e descreva o fluxo do envio. Onde está a garantia, e por que um "se já existe" no código não basta?
- *Gabarito:* `UNIQUE (conversa_id, remetente_id, id_cliente)`. Fluxo, numa transação: procura o `id_cliente`; se existe, devolve o `seq` gravado; se não, numera e insere. A garantia é a **regra de unicidade**: dois reenvios no mesmo instante passam os dois pelo "se", mas só um insere; o outro recebe erro, desfaz e relê o `seq`.
- *Erro típico:* deduplicar pelo texto, ou confiar só no "se já existe" do código. O texto bloqueia dois "ok" legítimos; o "se" deixa passar dois reenvios simultâneos.

**B9 · O4 · achar · → A3; aula 2.3 §3–§4**
O celular tem a conversa 555 até a mensagem 210; a conversa está na 236. Escreva a chamada de reconexão e diga o que a resposta traz. Por que não usar `?pagina=2`?
- *Gabarito:* `GET /conversas/555/mensagens?depois_de=210&limite=100` → mensagens 211 a 236, em ordem, e a indicação de que não há mais. Depois, o aparelho manda "recebi até 236". Com página por deslocamento, mensagens novas chegando durante a leitura fazem a página escorregar: uma aparece duas vezes ou some.
- *Erro típico:* pedir "as últimas 100" sem cursor. Se faltavam 300, o aparelho fica com um buraco.

**B10 · O5 · decidir · → §2**
Escolha o transporte e justifique: (a) chat dentro de um jogo online, com indicador de "digitando" e dezenas de mensagens por minuto por sala; (b) chat de suporte de um banco, com 2 ou 3 mensagens por minuto.
- *Gabarito:* (a) **WebSocket**: troca rápida nos dois sentidos, muitos eventos pequenos. (b) **POST + SSE**: o envio usa o HTTP que já existe (autenticação, balanceador, logs), e só o recebimento fica aberto; menos infraestrutura.
- *Erro típico:* WebSocket nos dois "porque é chat". A regra é direção **e** volume.

**B11 · O5 · decidir · → §4**
O nó de conexão em que 45 mil pessoas estavam conectadas cai no meio da entrega da mensagem 512 de uma conversa. O que acontece com a 512, e o que os aparelhos fazem?
- *Gabarito:* a 512 já está no banco (grava antes de avisar), então nada se perde. Os aparelhos percebem a queda, reconectam em outro nó (com espera espalhada, aula 15.4a §5) e pedem "depois do meu último número"; recebem a 512 lida do banco. A entrega ao vivo era só otimização.
- *Erro típico:* "o Pub/Sub reenvia quando eles voltarem". O sem retenção não guarda nada; quem reenvia é o banco, pelo cursor.

**B12 · O5 · decidir · → §5; aula 15.1 A1**
Com as contas da B3 (≈ 164 TB por ano antes das cópias), o produto pede "guardar tudo para sempre". O que você pergunta e o que muda no desenho conforme a resposta?
- *Gabarito:* pergunto por quanto tempo o histórico precisa ficar **disponível para leitura rápida** e se há exigência legal. Guardar tudo para sempre: o armazenamento cresce sem limite, a partição precisa de uma janela de tempo (como a chave canal + janela do Discord) e o histórico antigo pode ir para um armazenamento mais barato. Guardar 1 ano: o volume se estabiliza e a limpeza é por janela.
- *Erro típico:* aceitar "para sempre" sem conta. A aula pede a pergunta da retenção no começo, porque ela muda a chave de partição.

**B13 · O6 · refutar · → §4**
Um colega propõe: "para nunca errar a ordem, um contador único para o sistema inteiro numera todas as mensagens". Responda.
- *Gabarito:* ordem global é **cara e inútil**: com ~35 mil a 139 mil mensagens por segundo (B3), um contador único vira o gargalo de todo o sistema, e ninguém lê duas conversas diferentes como uma sequência. A ordem que importa é **dentro de cada conversa**.
- *Erro típico:* concordar porque "ordem é importante". É importante onde é lida: na conversa.

**B14 · O6 · refutar · → §8, §4**
Uma IA gerou este envio: (1) publica a mensagem no Pub/Sub; (2) grava no banco; (3) ordena na tela pelo horário do aparelho; (4) evita duplicata ignorando mensagem com o mesmo texto da anterior. Aponte cada erro e a correção.
- *Gabarito:* (1)+(2): se o processo cai entre publicar e gravar, os conectados viram a mensagem e ela **não existe** no banco; grave antes, avise depois. (3) relógios discordam por segundos; ordene pelo **número do servidor**. (4) dois "ok" seguidos são legítimos; deduplique pelo **identificador do cliente** com regra de unicidade.
- *Erro típico:* corrigir só a ordem e achar que publicar antes "é mais rápido". É rápido e perde mensagem.

**B15 · O7 · interpretar · → §3, A2**
O registro do servidor mostra:
```
14:02:01.120  recebido  conversa=9 remetente=4 id_cliente=c-91  "chego já"
14:02:01.135  gravado   conversa=9 seq=88
14:02:01.140  ack enviado seq=88
14:02:06.300  recebido  conversa=9 remetente=4 id_cliente=c-91  "chego já"
```
O que aconteceu entre 01.140 e 06.300? O que o servidor deve responder ao segundo pedido, e quantas mensagens a outra pessoa vê?
- *Gabarito:* o ack foi enviado, mas não chegou ao app (rede caiu); o app, sem confirmação, reenviou com o **mesmo** `id_cliente`. O servidor acha o c-91 já gravado e responde "ok, seq 88" sem gravar de novo. A outra pessoa vê **uma** mensagem.
- *Erro típico:* gravar a seq 89 porque "é outro pedido, cinco segundos depois". O tempo não importa; o identificador diz que é a mesma intenção.

**B16 · O7 · interpretar · → §4, A3**
Mensagens da conversa 31, com o horário marcado pelo aparelho de quem enviou:

| seq | remetente | horário do aparelho |
|---|---|---|
| 70 | Bia | 10:00:05 |
| 71 | Caio | 10:00:02 |
| 72 | Bia | 10:00:09 |

Em que ordem a tela mostra? E se o celular da Bia está com cursor em 70 e o computador dela em 72, o que cada um pede ao reconectar?
- *Gabarito:* ordem **70, 71, 72**, a do servidor; o horário do Caio está 3 s atrasado em relação ao da Bia, e ordenar por ele trocaria 70 e 71. Celular: "depois de 70" → recebe 71 e 72. Computador: "depois de 72" → recebe só o que vier depois.
- *Erro típico:* ordenar pelo horário (71, 70, 72) ou achar que os dois aparelhos da Bia compartilham o mesmo cursor.

**B17 · O6 · interpretar · → §8 (IA2), A2, A3**
O código de envio da IA faz: `PUBLISH` no canal do destinatário; depois `INSERT` da mensagem; e, antes de tudo, "se a última mensagem do remetente tiver o mesmo texto, ignore". A reconexão é `GET /mensagens?pagina=3`. Liste os problemas e a correção de cada um.
- *Gabarito:* (1) Avisar antes de gravar: se o processo cai entre os dois, a mensagem some; grave e depois avise. (2) Deduplicar pelo texto descarta dois "ok" legítimos; quem deduplica é o identificador do cliente com regra de unicidade (conversa, remetente, id do cliente). (3) Página escorrega com mensagens chegando; use o cursor por aparelho ("depois da 41, até 100").
- *Erro típico:* trocar só a ordem PUBLISH/INSERT e manter a deduplicação pelo texto.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar).** Narração sem mudança (882 palavras). Criado o "Para aprofundar": A1 (como numerar: contador por conversa × id ordenado pelo tempo, Snowflake e UUID v7), A2 (a tabela, a regra de unicidade e o fluxo do envio que não duplica), A3 (a API do reconectar com cursor por aparelho; por que não deslocamento), A4 (presença e roteamento, e a conta do batimento), A5 (grupos: N − 1 entregas e o cursor de leitura). Glossário +3. Teste da aula mantido, com ponteiros; a resposta 2 agora cita a regra de unicidade. As contas do roteiro (≈ 23 mil/s, ~70 mil no pico, 200 GB/dia, ~73 TB/ano, 200 nós) foram refeitas e conferem; nenhum erro de precisão encontrado.
- **Lacunas que ficaram:** o formato Snowflake do Discord foi conferido em 2026-12-15 (fontes na ficha); os intervalos de batimento e conexões por nó são valores de exemplo. Criptografia de ponta a ponta não é ensinada (fora do escopo).
- **2026-12-15 (decisão do dono: tudo dentro da aula).** O "Para aprofundar" (leitura fora do vídeo) virou a seção narrada §7 "Aprofundando", com as mesmas partes A1… (TELA + NARRAÇÃO, nada de conteúdo perdido); os ponteiros `→ An` continuam valendo e agora apontam para partes narradas. Sem teto de tempo: narração total 1.793 palavras (≈ 10,2 min), dos quais 910 na seção "Aprofundando".
- **2026-12-15 — checagem de fatos:** 4 confirmados (Snowflake do Twitter usado pelo Discord, 64 bits com horário, máquina e sequência; chave canal + janela de tempo; troca de banco de bilhões a trilhões), 0 corrigidos, 0 sem fonte.
- **2026-12-15 (ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração).** A §8 "Com a IA" passou a IA1 (o básico com a IA: o pedido, a resposta e o que conferir) e IA2 (aprofundando com a IA: partes A2, A3 e outras aplicadas com a IA, com os erros típicos de antes mantidos). Ponteiros `→ §8` continuam valendo. Nova pergunta B17 (interpretar a saída da IA, → §8 IA2). Narração total 1793 → 1982 palavras (274 na seção "Com a IA").
