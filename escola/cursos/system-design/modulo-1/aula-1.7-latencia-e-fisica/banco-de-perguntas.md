# Banco de perguntas — Aula 1.7 — Latência é física

> Documentação interna (procedimento: skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção n do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` ou `→ aula X.Y An` = aula anterior. Nada aqui aponta para aula posterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

### Conceitos
- latência; ida e volta (RTT) → §2
- tempo de resposta = rede + fila + trabalho do servidor; latência é só uma parte → §2
- piso físico: a luz na fibra a ~200.000 km/s (~2/3 de c) → §2, A1
- banda (largura do cano) × latência (comprimento do cano) → §3, A3
- número de idas e voltas: apertos de mão + pedido; consultas em sequência → §3; aula 1.5 A6
- aproximar o dado: cache dentro dos provedores, CDN → §4
- cadeia síncrona; paralelo; depois da resposta → §6, A4
- medir do lado do cliente → §6
- fila virtual e a vantagem física de quem mora perto → §6
- consulta dentro de um laço (N+1), apresentada → §8

### Números e contas
- piso = distância ÷ 200.000 km/s × 2 (SP → Virgínia: 7.600 km → 76 ms; na prática ~120 ms) → §2, A1
- conexão nova segura: ~3 idas e voltas (TCP + TLS 1.3 + HTTP) → §3; aula 1.5 A6
- N consultas em sequência × custo de cada uma → §3, §5
- tempo ≈ idas e voltas × RTT + tamanho ÷ banda; 1 byte = 8 bits → A3
- sequência soma; paralelo = a mais lenta → §6, A4
- tempos do `curl -w` acumulados: etapa = subtração → A2

### Como fazer
- calcular o piso entre duas cidades → A1, Exercício
- medir com `ping` e com `curl -w` e ler os tempos → A2, Exercício
- montar o orçamento de latência de uma página → §8, Exercício (projeto-espinha)

### Julgamento
- aproximar vale muito para o que quase não muda (vídeo); para o que muda o tempo todo (saldo), a conversa é outra → §5
- aproximar custa dinheiro, operação e cópias velhas → §5
- manter juntas as peças que conversam muito → §5
- cortar viagens: só sai junto o que é independente; só vai para depois o que o usuário não precisa ver → §6, A4
- banda maior ajuda arquivo grande, não pedido pequeno → §3, A3
- medir do lado de quem usa → §6

### Crenças erradas
- "servidor mais rápido resolve a lentidão de quem está longe" — refutada por: o piso físico; nenhum código encurta a distância → §1, §2
- "internet de 1 gigabit acaba com a latência" — refutada por: banda é a largura do cano; a distância até a Virgínia não muda → §3, A3
- "latência = tempo de resposta" — refutada por: o tempo de resposta soma rede, fila e trabalho do servidor → §2
- "levar o servidor para perto já basta" — refutada por: servidor em SP com banco na Virgínia, 50 × 120 ms = 6 s → §5
- "chamadas ao mesmo tempo somam" — refutada por: em paralelo vale a mais lenta → §6, §8, A4
- "o servidor sabe quanto o usuário esperou" — refutada por: o servidor não enxerga a espera do caminho → §6
- "o tempo do TLS no `curl` é o número de `time_appconnect`" — refutada por: os tempos são acumulados desde o início → A2

### Casos reais
- Netflix (Open Connect) e YouTube (Google Global Cache): servidores de cache dentro das redes dos provedores, inclusive no Brasil → §4
- marketplace com estoque, aviso e nota fiscal na SEFAZ: 3,3 s em cadeia, ~0,42 s reorganizado (caso de quem trabalha com isso, valores de exemplo) → §6
- abertura de venda de ingressos e filas virtuais que sorteiam a posição de quem chegou antes → §6

### Ligações
- vem da 1.5: as etapas DNS → TCP → TLS → HTTP e quantas idas e voltas cada uma custa → aula 1.5 §4, A6
- vem da 1.6: cache HTTP evita viagens (`max-age`, 304) → aula 1.6 §5
- vem da 1.1: cache = cópia perto de quem usa; a escada de latências → aula 1.1 §3, §7
- vai para o módulo 6 (CDN), o nível 3 (consistência de cópias) e a 3.5 (N+1) — citados, nunca cobrados aqui
- confunde-se com: latência × banda; latência × tempo de resposta; paralelo × concorrente (aula 1.3)

## Objetivos

Ao final, o aluno consegue:

- **O1** explicar a diferença entre latência, tempo de resposta e banda (→ §2, §3, A3).
- **O2** calcular o piso físico da ida e volta entre duas cidades e dizer por que o medido fica acima (→ §2, A1).
- **O3** calcular quanto custam as idas e voltas de uma conexão nova e de consultas em sequência (→ §3, §5; aula 1.5 A6).
- **O4** medir a ida e volta e as etapas de uma requisição com `ping` e `curl`, e ler os tempos (→ A2).
- **O5** decidir quando aproximar o dado de quem usa, dizendo o preço (→ §4, §5).
- **O6** criticar uma mudança que aproxima só metade do sistema (→ §5).
- **O7** decidir como cortar viagens de um fluxo: o que sai junto, o que vai para depois (→ §6, A4).
- **O8** explicar por que medir do lado de quem usa e por que a fila virtual sorteia posições (→ §6).
- **O9** criticar um orçamento de latência feito pela IA (→ §8).

## Banco de perguntas

**P1 · O1 · diferenciar · → §2, §3**
Diferencie latência, tempo de resposta e banda com uma frase cada, usando a imagem do cano.
- *Gabarito:* latência é o tempo para chegar (o comprimento do cano); banda é quanto passa por segundo (a largura do cano); tempo de resposta é tudo o que o usuário espera: rede (latência), fila e trabalho do servidor.
- *Erro típico:* tratar latência e tempo de resposta como sinônimos. A latência da rede é só uma parte do tempo de resposta.

**P2 · O2 · calcular · → §2, A1**
Calcule o piso da ida e volta entre Recife e Lisboa (uns 5.800 km) com a luz na fibra a 200.000 km/s. O que você espera medir na prática, e por quê?
- *Gabarito:* ida = 5.800 ÷ 200.000 = 0,029 s = **29 ms**; ida e volta = **58 ms** de piso. Na prática, mais: o cabo não vai em linha reta, cada roteador soma um pouco, e o caminho pode passar por outro lugar. A regra de bolso (1,5 a 2 vezes o piso) dá algo entre ~90 e ~120 ms [ordem de grandeza].
- *Erro típico:* esquecer o × 2 e dizer 29 ms. A ida e volta é ida + volta.

**P3 · O3 · calcular · → §3; aula 1.5 A6**
Um usuário em Manaus abre pela primeira vez um site com servidor em São Paulo, ida e volta de 50 ms, DNS em cache e TLS 1.3. Quanto tempo passa antes do primeiro byte, sem contar o trabalho do servidor? E se o servidor ainda usasse TLS 1.2? (valores de exemplo)
- *Gabarito:* TLS 1.3: TCP 1 + TLS 1 + HTTP 1 = 3 × 50 = **150 ms**. TLS 1.2: 1 + 2 + 1 = 4 × 50 = **200 ms**.
- *Erro típico:* contar só a ida e volta do pedido (50 ms), esquecendo os apertos de mão da conexão nova.

**P4 · O3 · calcular · → §3**
Uma tela de pedidos faz 1 consulta para a lista e mais 1 para cada um dos 40 pedidos, uma depois da outra, com 3 ms de ida e volta até o banco. Quanto tempo de espera de rede isso soma, e quanto custaria trazer tudo numa consulta? (valores de exemplo)
- *Gabarito:* 41 × 3 = **123 ms**; uma consulta: **3 ms**. É a consulta dentro de um laço (§8).
- *Erro típico:* contar 40 consultas e esquecer a da lista (120 ms). Por isso o nome "N+1".

**P5 · O1 · calcular · → A3**
Uma pessoa com internet de 50 Mb/s, a 140 ms de ida e volta do servidor, baixa (a) uma resposta de API de 25 KB numa conexão já aberta (uma ida e volta) e (b) um vídeo de 500 MB. Estime cada tempo e diga qual depende de banda e qual de latência.
- *Gabarito:* (a) 25 KB = 200.000 bits ÷ 50.000.000 = 4 ms; + 140 ms = **~144 ms**: quase tudo latência. (b) 500 MB = 4.000.000.000 bits ÷ 50.000.000 = **80 s**: quase tudo banda.
- *Erro típico:* esquecer o × 8 (bytes → bits) e achar 10 s para o vídeo. Banda é em bits; arquivo é em bytes.

**P6 · O1 · refutar · → §3, A3**
Um gerente diz: "o app está lento para os clientes de Portugal; vamos pagar um link de 10 Gb/s no data center e resolver". O app faz chamadas pequenas de API. Responda com números da aula.
- *Gabarito:* chamadas pequenas dependem da latência, não da banda. A conta do A3: com respostas de dezenas de KB, a transferência leva poucos milissegundos, e as idas e voltas até o outro lado do oceano levam centenas. Banda maior não encurta o cano. O que resolve é aproximar (servidor ou cache perto de Portugal) ou cortar viagens.
- *Erro típico:* "mais banda sempre ajuda um pouco". Ajuda frações de milissegundo; o problema são as centenas de milissegundos de distância.

**P7 · O4 · interpretar · → A2**
Saída do `curl -w` contra uma API:
```
dns: 0,004
conexao: 0,094
tls: 0,186
primeiro byte: 0,512
total: 0,515
```
Quanto levou cada etapa? Em ordem de grandeza, qual é a ida e volta até o servidor, e quanto o servidor gastou pensando?
- *Gabarito:* DNS 4 ms; TCP = 94 − 4 = **90 ms** (≈ uma ida e volta); TLS = 186 − 94 = **92 ms** (≈ uma ida e volta, TLS 1.3); primeiro byte − tls = 512 − 186 = 326 ms, que é uma ida e volta (~90) + **~236 ms do servidor**. A rede está em ~90 ms; o maior pedaço é o servidor.
- *Erro típico:* ler `tls: 0,186` como "o TLS levou 186 ms". Os tempos são acumulados desde o início; a etapa é a subtração.

**P8 · O4 · achar · → A2**
Você quer saber se um serviço de pagamentos que diz estar "nos EUA" atende você de lá mesmo. Que comando roda, que número olha, e que valor indicaria que há um servidor perto?
- *Gabarito:* `ping` (olhar `time=`) ou o `curl -w` (olhar `conexao − dns`, ≈ uma ida e volta). Com o piso SP → Virgínia de ~76 ms e o real de ~120 ms, uma ida e volta de 10–20 ms indica um servidor (ou cache) no Brasil.
- *Erro típico:* concluir "o servidor caiu" quando o `ping` não responde. Muitos servidores bloqueiam o `ping`; use o `curl`.

**P9 · O5 · decidir · → §4, §5**
Para quais destes dados você levaria cópias para perto do usuário, e para qual não, ou não sem cuidado? (a) fotos de produtos de uma loja; (b) estoque exato de um item na promoção relâmpago; (c) o vídeo de uma aula gravada.
- *Gabarito:* (a) e (c): sim, quase nunca mudam, e a troca é ótima. (b): não sem cuidado: muda a todo instante, e a cópia perto pode estar velha (vender o que já acabou). A conversa sobre cópias que mudam volta no nível 3; aqui basta dizer o preço: cópia pode ficar velha.
- *Erro típico:* "tudo perto do usuário é sempre melhor". Esquece o preço: mais lugares para pagar e operar, e cópias que ficam velhas.

**P10 · O6 · interpretar · → §5**
Depois de mover a API de Virgínia para São Paulo (banco ficou em Virgínia), o painel mostra: tempo de resposta médio da página subiu de 0,5 s para 1,9 s. A página faz 12 consultas em sequência. Explique o gráfico com uma conta e proponha a correção. (ida e volta SP ↔ Virgínia: 120 ms)
- *Gabarito:* as 12 consultas, que eram locais, agora atravessam o oceano: 12 × 120 ms = **1,44 s** a mais, que explica quase toda a subida (0,5 + 1,44 ≈ 1,9). Correção: manter juntas as peças que conversam muito, levando o banco junto (ou trazendo o servidor de volta), e reduzir o número de consultas.
- *Erro típico:* culpar o servidor novo ("a máquina de SP é pior"). A conta das viagens explica a diferença sozinha.

**P11 · O7 · decidir · → §6, A4**
Ao confirmar uma reserva de hotel, o servidor chama em sequência: validar o cartão (600 ms), reservar o quarto, que precisa do cartão validado (300 ms), buscar sugestões de passeios (450 ms) e mandar o e-mail de confirmação (700 ms). Reorganize e diga a nova espera. (valores de exemplo)
- *Gabarito:* hoje: 600 + 300 + 450 + 700 = **2,05 s**. Cartão → quarto continuam em sequência (o quarto depende do cartão): 900 ms. Sugestões saem ao mesmo tempo que esse par (450 < 900). E-mail vai para depois da resposta. Espera: **~0,9 s**.
- *Erro típico:* pôr tudo em paralelo, inclusive cartão e quarto (espera de 600 ms). O quarto não pode ser reservado antes de o cartão ser aprovado.

**P12 · O8 · explicar · → §6**
Explique por que, numa abertura de venda de ingressos, quem mora perto do servidor leva vantagem, e o que a fila virtual faz com isso.
- *Gabarito:* quem mora perto tem a ida e volta mais curta, então o pedido chega antes; é a física escolhendo quem compra. A fila virtual sorteia a posição de quem chegou antes da abertura, para a distância não decidir.
- *Erro típico:* "é porque a internet deles é mais rápida". Não é banda; é a distância até o servidor.

**P13 · O8 · refutar · → §6, §2**
Um colega diz: "nossos registros mostram que a API responde em 80 ms, então a página está rápida para todo mundo". Responda.
- *Gabarito:* o servidor só enxerga o tempo dele (trabalho + fila). Não vê a espera do caminho: DNS, apertos de mão, idas e voltas de quem está longe, os arquivos da página. É preciso medir do lado de quem usa. Um usuário a 150 ms de ida e volta, com conexão nova, espera centenas de milissegundos antes desses 80 ms começarem.
- *Erro típico:* aceitar o número do servidor como o tempo do usuário. Latência e tempo de resposta não são a mesma coisa.

**P14 · O9 · interpretar · → §8, A4; aula 1.5 A6**
A IA montou este orçamento para a página "ver produto", primeira visita, com 100 ms de ida e volta: "pedido HTTP 100 ms + buscar preço (40 ms) + buscar estoque (40 ms) + buscar avaliações (60 ms), as três ao mesmo tempo = 240 ms". Aponte os dois erros e refaça a conta. (valores de exemplo)
- *Gabarito:* (1) esqueceu os apertos de mão da conexão nova: TCP + TLS 1.3 = 2 × 100 = 200 ms. (2) somou chamadas que saem ao mesmo tempo: vale a mais lenta, 60 ms. Conta: 200 + 100 + 60 = **360 ms**.
- *Erro típico:* corrigir só um dos dois. A IA erra os dois com frequência, e eles puxam em direções opostas (um esconde tempo, o outro inventa).

### Cobertura

| Objetivo | Perguntas |
|---|---|
| O1 | P1, P5, P6 |
| O2 | P2 |
| O3 | P3, P4 |
| O4 | P7, P8 |
| O5 | P9 |
| O6 | P10 |
| O7 | P11 |
| O8 | P12, P13 |
| O9 | P14 |

| Tipo | Perguntas |
|---|---|
| explicar | P12 |
| calcular | P2, P3, P4, P5 |
| achar | P8 |
| diferenciar | P1 |
| decidir | P9, P11 |
| refutar | P6, P13 |
| interpretar | P7, P10, P14 |

Teste da aula (no roteiro): a pergunta 1 é a forma da P5/P6, a 2 a da P10, a 3 a da P11.

## Conferência nos dois sentidos

- O exercício pedia um `curl` que mostrasse os tempos, sem ensinar a ler: os tempos do `curl -w` são acumulados, e ler sem subtrair dá o erro da P7. Foi para A2, com o comando pronto. A conta banda × latência da pergunta 1 do teste e das P5/P6 estava só como imagem ("cano"); a conta com bits e bytes foi para A3. A regra "só sai junto o que é independente" (P11) estava implícita em §6; foi para A4.
- As P3 e P14 usam a contagem de idas e voltas por etapa, que está na aula anterior (aula 1.5 A6) e em §3.
- Todo objetivo tem pergunta; todo item do mapa tem seção. Nenhum ponteiro para aula posterior; módulo 6, nível 3 e 3.5 aparecem só como "próximo passo".

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; "Para aprofundar" A1–A4 (a conta do piso; medir com `ping` e `curl -w`; banda e latência numa conta só; sequência × paralelo × depois); glossário ganha piso, `ping` e bit × byte; teste com ponteiros; exercício aponta para A2. Narração sem mudança (947 palavras). Nenhum erro de precisão no conteúdo existente; a conta de "três idas e voltas" do §3 vale para TLS 1.3 com DNS em cache, e a diferença (TLS 1.2, DNS) ficou explícita em A6 da aula 1.5.
- **Lacunas que ficaram:** a regra de bolso "medido ≈ 1,5 a 2 × o piso" está marcada como ordem de grandeza, sem fonte única; o primeiro aluno deve conferir com as próprias medidas. O início lento do TCP (*slow start*) só é citado como simplificação em A3.
- 2026-12-15 ("Aprofundando"): decisão do dono, sem leitura fora do vídeo e sem teto de 6 min. O "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo. Narração 947 → 1.831 palavras (~5,4 → ~10,5 min).
- 2026-12-15 — checagem de fatos: 3 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 (ordem nova e "Com a IA" como demonstração, decisão do dono): a aula segue Da prática → Aprofundando → Com a IA; o §8 "Com a IA" demonstra a aula com uma IA em duas partes, IA1 (o básico) e IA2 (aprofundando), com os erros típicos antigos mantidos no IA2 (ou no IA1, quando são do básico). As perguntas que apontam para §8 continuam valendo. Sem pergunta nova: o banco já tem uma pergunta de interpretar a saída da IA. Narração 1.831 → 1.972 palavras.
