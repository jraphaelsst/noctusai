# Banco de perguntas — Aula 15.6 — Projeto: venda de ingressos

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte An da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula anterior. Números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**Conceitos**
- o caso testa concorrência extrema → §1
- servir o recurso escasso, não a multidão; sala de espera virtual; controle de admissão → §2
- posição sorteada na abertura (justiça contra proximidade e robôs) → §2
- a sala de espera barata: página estática na CDN, número público "admitindo até N", ficha assinada → §2, A2
- trava com TTL fora do banco; gravar só se ninguém tiver (`NX`); só o dono solta → §3, A3
- a trava é experiência; a garantia é a escrita condicional no banco → §4, A4; aula 12.1 §4
- a corrida prazo × pagamento e o estorno → §4, A4; aula 12.8 §3
- failover do cache pode perder trava; Sentinel × Cluster → §4, A5
- "decisão lê a fonte da verdade; tela lê cópia" (mapa de assentos não é tempo real) → §6

**Números e contas**
- carga da sala de espera = pessoas ÷ intervalo de pergunta (10 M ÷ 20 s = 500 mil req/s) → §2, A1
- ritmo do portão (Little) = compras simultâneas ÷ tempo de uma compra (2.000 ÷ 3 min ≈ 670/min) → §2, A1; aula 5.4 §2
- tempo para esgotar = compradores ÷ ritmo (≈ 75 min; ≈ 37 min com 2 por pessoa) → §2, A1
- custo do prazo = travas abandonadas por minuto × prazo → A1
- `PX 420000` = 7 min → §3, A3

**Como fazer**
- `SET chave valor NX PX ms` e ler `OK` × `(nil)` no `redis-cli`; `PTTL` → A3
- liberar com o script `EVAL` que compara o valor e apaga (devolve 1 ou 0) → A3
- valor da trava = identificador único da reserva → A3
- `UPDATE … WHERE status = 'disponivel'`, ler `UPDATE 1/0`, `UNIQUE (evento_id, assento)` → A4
- estorno com o identificador do pagamento como chave → A4; aula 7.5 §3–§4
- calcular o ritmo do portão e o custo do prazo → A1

**Julgamento**
- não marcar o assento no banco ao tocar (assento preso para sempre) × trava com prazo → §3
- prazo da trava: curto libera assento, longo acomoda quem paga devagar → §5, A1
- não tentar deixar o cache perfeito; o banco é a barreira → §4, A5
- mapa de assentos com dado um pouco velho é aceitável; a venda, não → §6
- dois limites por pessoa lá dentro (ingressos por conta, requisições por usuário) → §2

**Crenças erradas (e o caso que refuta)**
- "o sistema precisa aguentar os 10 milhões" → só 50 mil compram; os demais esperam fora → §2
- "ordem de chegada é mais justa" → favorece quem mora perto do servidor e robôs → §2
- "`GET` e depois `SET` basta" → duas pessoas passam juntas pelo `GET` → §3, §8, Teste 1
- "`DEL` para soltar basta" → apaga a trava de outra pessoa depois que a sua expirou → §3, §8, Teste 2
- "com Redis com réplica, a trava nunca se perde" → replicação assíncrona; failover perde a trava recente → §4, A5
- "Sentinel e Cluster são a mesma coisa" → failover × divisão dos dados → §4, A5
- "o mapa precisa ser tempo real para não vender duplicado" → quem impede a venda dupla é o banco → §6

**Casos reais**
- a abertura de vendas de grandes shows (Sympla e afins): milhões de pessoas para dezenas de milhares de ingressos; sala de espera → §1, §2
- grandes sites de ingresso: o mapa não se atualiza em tempo real (comportamento observável) → §6
- documentação do Redis: `SET … NX PX`, script de liberação conferindo o valor, `WAIT` não dá consistência forte → A3, A5

**Ligações**
- vem de: 5.4 (Little, sala de espera), 6.6 (TTL), 6.7 (CDN), 7.2 (failover), 7.5 (idempotência), 11.3 (replicação assíncrona), 12.1 (barreira no banco), 12.8 (corrida prazo × pagamento e estorno), 15.5 (escrita condicional da reserva)
- vai para: 15.7; o limite de requisições por usuário é aprofundado na 15.8
- confunde-se com: a reserva da 15.5 (estoque contável, reserva no banco) × o assento (item único, trava no cache com prazo)

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar por que o sistema serve o recurso escasso, não a multidão, e como a sala de espera fica barata.
- **O2** calcular a carga da sala de espera, o ritmo do portão, o tempo para esgotar e o custo do prazo da trava.
- **O3** escrever a trava atômica com prazo e a liberação conferindo o dono, e ler as respostas do `redis-cli`.
- **O4** diferenciar a trava (experiência) da barreira do banco (garantia), e Sentinel de Cluster.
- **O5** decidir o que o sistema faz na corrida prazo × pagamento e no failover do cache.
- **O6** criticar um código ou desenho de venda de ingressos (de colega ou de IA).

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**B1 · O1 · explicar · → §2**
Explique por que, na abertura de um show com 40 mil ingressos e 6 milhões de interessados, o sistema não deve tentar atender os 6 milhões.
- *Gabarito:* só 40 mil compras vão acontecer; quase todo o resto sai sem ingresso de qualquer jeito. O sistema precisa vender os 40 mil com calma, então a multidão espera fora (sala de espera) e entra em lotes no ritmo que a venda aguenta.
- *Erro típico:* "porque é caro escalar". O custo é parte, mas o ponto é que atender todo mundo não vende um ingresso a mais; só derruba a venda.

**B2 · O2 · calcular · → §2, A1, A2**
4 milhões de pessoas na sala de espera, cada página perguntando "é a minha vez?" a cada 30 segundos. Quantas requisições por segundo, e para onde elas devem ir?
- *Gabarito:* 4.000.000 ÷ 30 ≈ **133 mil req/s**. Não podem chegar ao servidor: a página é estática na CDN, o "admitindo até N" é um número público em cache, e a posição de cada um está na ficha assinada.
- *Erro típico:* multiplicar em vez de dividir (120 milhões) ou concluir "precisa de 500 servidores de API", em vez de tirar a pergunta do servidor.

**B3 · O2 · calcular · → §2, A1; aula 5.4 §2**
Lá dentro cabem 1.200 compras ao mesmo tempo, cada uma leva 4 minutos, há 30.000 ingressos e cada pessoa compra em média 2. Qual o ritmo do portão e em quanto tempo esgota?
- *Gabarito:* ritmo = 1.200 ÷ 4 = **300 pessoas/min**. Compradores = 30.000 ÷ 2 = 15.000. Tempo = 15.000 ÷ 300 = **50 min**.
- *Erro típico:* usar 30.000 pessoas (esquecendo os 2 por compra) e achar 100 min, ou multiplicar 1.200 × 4 (lei de Little invertida).

**B4 · O2 · decidir · → A1, §5**
800 travas por minuto, 25% delas abandonadas, prazo de 10 minutos. Quantos assentos ficam presos em média, sem pagamento? Vale reduzir o prazo para 5 minutos?
- *Gabarito:* 800 × 0,25 × 10 = **2.000** assentos presos; com 5 min, **1.000**. Reduzir libera assentos mais cedo, mas corta quem paga devagar (Pix, confirmação do banco). Decido olhando quanto tempo leva o pagamento mais lento que quero aceitar: se 95% pagam em 4 min, 5 min serve; se o Pix leva 8, 5 min gera corrida e estorno.
- *Erro típico:* "quanto menor, melhor". Prazo menor que o tempo de pagar transforma venda boa em estorno.

**B5 · O3 · achar · → A3**
No `redis-cli`, você roda `SET assento:C7 reserva-91b2 NX PX 300000` duas vezes seguidas, com valores diferentes na segunda. O que aparece em cada uma, qual o prazo, e que comando mostra quanto falta?
- *Gabarito:* primeira: `OK` (segurou); segunda: `(nil)` (a chave já existe; `NX` recusa). Prazo: 300.000 ms = **5 min**. `PTTL assento:C7` mostra os milissegundos que faltam (`-2` se a chave já sumiu).
- *Erro típico:* esperar um erro na segunda. O `NX` não dá erro: devolve `(nil)`, e o código precisa tratar isso como "assento ocupado".

**B6 · O3 · explicar · → §3, A3**
Por que o valor gravado na trava é um identificador único da reserva, e não só o id do usuário?
- *Gabarito:* é o valor que prova quem é o dono na hora de soltar ou confirmar. A mesma pessoa pode ter duas abas ou uma tentativa antiga ainda em voo; com o id do usuário, a tentativa velha poderia apagar a trava nova da própria pessoa. Com um valor por reserva, só aquela reserva solta aquela trava.
- *Erro típico:* "o id do usuário já é único". É único por pessoa, não por tentativa.

**B7 · O4 · diferenciar · → §4, A4**
Qual a diferença entre o papel da trava no cache e o da escrita condicional no banco? O que acontece se cada um falhar?
- *Gabarito:* a trava é **experiência**: tira o assento do mapa dos outros enquanto alguém paga. Se falhar (expirou, failover), duas pessoas podem ver o assento livre. A escrita condicional é a **garantia**: "vendido, só se disponível". Se ela faltar, vende duplicado. Por isso a trava pode ser imperfeita e o banco não.
- *Erro típico:* "com a trava atômica, o banco não precisa de condição". A trava expira e pode se perder; o banco é a barreira final.

**B8 · O4 · diferenciar · → §4, A5**
Um colega diz que "colocou o Redis em Cluster para ter failover". Qual a diferença entre Sentinel e Cluster? O que ele ganhou de fato?
- *Gabarito:* Sentinel vigia um primário com réplicas e promove uma réplica se ele cair; todos têm todos os dados. Cluster divide os dados entre vários primários, cada um com réplicas, e faz o próprio failover. Ele ganhou divisão dos dados **e** failover; se só queria failover, o Sentinel bastava. Em nenhum dos dois a trava fica imune a perda, porque a réplica é assíncrona.
- *Erro típico:* "Cluster é só o Sentinel com mais máquinas". O que muda é a divisão dos dados entre primários.

**B9 · O5 · decidir · → §4, A5**
Às 10:03, o primário do Redis cai e uma réplica assume. A trava que a Carla criou às 10:03 sumiu, e o Diego seguiu o mesmo assento. Os dois chegam ao pagamento. O que você precisa ter construído para isso não virar venda dupla, e o que cada um vê?
- *Gabarito:* a escrita condicional no banco (e a `UNIQUE (evento_id, assento)`): quem gravar primeiro vende (`UPDATE 1`); o outro recebe `UPDATE 0`, e o sistema estorna o pagamento dele (se já cobrou) e mostra "o assento foi vendido enquanto você pagava". Nada especial no cache: a replicação assíncrona torna essa perda possível, e o desenho aceita isso.
- *Erro típico:* "ligar o `WAIT` em toda trava resolve". Reduz a janela, mas não dá consistência forte; a garantia continua no banco.

**B10 · O5 · interpretar · → §4, A4; aula 12.8 §3**
Log de uma venda:
```
14:00:10  reserva-a1  SET assento:F3 … NX PX 420000 → OK
14:07:10  assento:F3 expira
14:07:40  reserva-b2  SET assento:F3 … NX PX 420000 → OK
14:08:05  reserva-b2  UPDATE assentos … status='disponivel' → UPDATE 1
14:09:30  confirmação do pagamento da reserva-a1
14:09:30  reserva-a1  UPDATE assentos … status='disponivel' → UPDATE 0
14:09:31  pedido da reserva-a1 marcado "pago"
```
O que deu certo, o que deu errado e o que faltou?
- *Gabarito:* deu certo a barreira: a venda de b2 valeu e a escrita de a1 alterou 0 linhas, sem venda dupla. Deu errado a última linha: o pedido a1 foi marcado "pago" sem assento. Faltou o caminho do `UPDATE 0`: estornar o pagamento de a1 (com o id do pagamento como chave, idempotente) e avisar a pessoa.
- *Erro típico:* "o sistema funcionou, porque não vendeu duas vezes". A barreira funcionou; o tratamento do 0 não, e alguém pagou por nada.

**B11 · O6 · refutar · → §2**
"Fila por ordem de chegada é a mais justa: quem clicou primeiro, compra primeiro." Responda.
- *Gabarito:* na abertura, chegar primeiro depende de morar perto do servidor, ter conexão melhor ou usar robô. Sortear a posição de quem já estava esperando na abertura tira essa vantagem: ninguém gosta da fila, mas ela é justa e protege a venda.
- *Erro típico:* aceitar "por ordem de chegada" como sinônimo de justiça, sem olhar quem consegue chegar primeiro.

**B12 · O6 · refutar · → §6**
"O mapa de assentos precisa atualizar em tempo real em todas as telas; senão duas pessoas compram o mesmo assento." Responda com o que os grandes sites fazem.
- *Gabarito:* os grandes sites não atualizam o mapa em tempo real: você toca num assento que parecia livre e recebe "acabou de ser reservado". Empurrar cada mudança para milhões de telas custa caro, e quem impede a venda dupla é o banco. Decisão lê a fonte da verdade; tela lê cópia.
- *Erro típico:* confundir tela velha com venda errada. A tela pode estar atrasada; a venda é decidida no banco.

**B13 · O6 · interpretar · → §8, A3**
A IA entregou:
```python
if redis.get(f"assento:{id}") is None:
    redis.set(f"assento:{id}", usuario_id, ex=420)
...
def soltar(id):
    redis.delete(f"assento:{id}")
```
Aponte os dois defeitos e a correção de cada um.
- *Gabarito:* (1) `get` e depois `set` em dois comandos: duas pessoas passam pelo `get` juntas e as duas "seguram". Correção: um comando só, `SET … NX PX 420000` (ou `nx=True, px=420000`), com um valor único da reserva, e tratar a resposta vazia como ocupado. (2) `delete` sem conferir o dono: se a trava expirou e outra reserva pegou o assento, apaga a trava dela. Correção: o script `EVAL` que só apaga se o valor for o seu.
- *Erro típico:* corrigir só o primeiro e achar que "agora é atômico". A liberação também precisa ser.

**B14 · O4 · diferenciar · → §3; aula 15.5 §3**
Na 15.5, a reserva do estoque é uma escrita condicional no banco. Aqui, o assento é seguro numa trava no cache. Por que a diferença?
- *Gabarito:* no checkout, o estoque é um número (cem unidades iguais) e a reserva é uma escrita curta que vira a venda. No ingresso, cada assento é único, milhões tocam e abandonam assentos, e a trava precisa sumir sozinha no prazo sem um processo varrendo um banco já sob pressão; o cache com TTL faz isso barato. Mas a venda, nos dois casos, é escrita condicional no banco.
- *Erro típico:* "porque o cache é mais rápido". É, mas o motivo de desenho é o prazo automático para o abandono e o volume de toques; a garantia continua no banco.

**B15 · O1 · decidir · → §2, A2**
Na sala de espera, alguém copia a ficha de entrada e manda para dez amigos usarem. O que impede, e o que o portão confere?
- *Gabarito:* a ficha é assinada pelo servidor e leva o identificador da conta e um prazo curto. O portão confere a assinatura (ninguém altera a ficha sem o segredo), confere que a conta logada é a da ficha e que ela não venceu, sem consultar o banco. Ficha de outra conta ou vencida não entra.
- *Erro típico:* "a assinatura impede a cópia". Ela impede **alterar**; o que impede o uso por outros é a ficha estar presa à conta e ter prazo.

**B16 · O6 · interpretar · → §8 (IA2), A1, A3**
A IA escreveu a liberação da trava como `DEL assento:A12` e calculou o ritmo do portão como "1.500 compras simultâneas × 5 min = 7.500 pessoas por minuto". O que há de errado em cada ponto?
- *Gabarito:* Liberação: apagar sem conferir o dono pode levar a trava de outra reserva, se a sua expirou e alguém pegou o assento; use o script que só apaga se o valor for o seu. Ritmo: pela lei de Little, é 1.500 ÷ 5 = 300 pessoas por minuto, não multiplicação.
- *Erro típico:* trocar o `DEL` por `GET` + `DEL` no código, que ainda deixa a janela entre as duas operações.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar).** Narração sem mudança (848 palavras). Precisão: o valor da trava na tela passou de `usuario-7` para `reserva-7f3a` (valor único por reserva, como recomenda a documentação do Redis). Criado o "Para aprofundar": A1 (lei de Little no portão, tempo para esgotar, carga da sala e custo do prazo da trava), A2 (página estática, número público "admitindo até N" em cache e a ficha assinada com HMAC, conta e prazo), A3 (`SET … NX PX`, `OK`/`(nil)`, `PTTL`, o script `EVAL` de liberação), A4 (`UPDATE … WHERE status='disponivel'`, `UNIQUE (evento_id, assento)`, estorno idempotente), A5 (Sentinel × Cluster, replicação assíncrona, `WAIT`). Glossário: lei de Little, valor da trava. Teste mantido, com ponteiros.
- **Lacunas que ficaram:** o "número público admitindo até N" na CDN é desenho nosso, marcado como tal no A2 (fornecedores de sala de espera fazem cada um à sua maneira); o limite de requisições por usuário fica só citado (a 15.8 ensina) e não é cobrado aqui.
- **2026-12-15 (decisão do dono: tudo dentro da aula).** O "Para aprofundar" (leitura fora do vídeo) virou a seção narrada §7 "Aprofundando", com as mesmas partes A1… (TELA + NARRAÇÃO, nada de conteúdo perdido); os ponteiros `→ An` continuam valendo e agora apontam para partes narradas. Sem teto de tempo: narração total 1.861 palavras (≈ 10,6 min), dos quais 1.012 na seção "Aprofundando".
- **2026-12-15 (ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração).** A §8 "Com a IA" passou a IA1 (o básico com a IA: o pedido, a resposta e o que conferir) e IA2 (aprofundando com a IA: partes A1, A3 e outras aplicadas com a IA, com os erros típicos de antes mantidos). Ponteiros `→ §8` continuam valendo. Nova pergunta B16 (interpretar a saída da IA, → §8 IA2). Narração total 1861 → 2042 palavras (270 na seção "Com a IA").
