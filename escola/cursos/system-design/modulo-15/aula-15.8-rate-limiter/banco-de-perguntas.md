# Banco de perguntas — Aula 15.8 — Projeto: rate limiter

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte An da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula anterior. Números das perguntas são diferentes dos números dos exemplos da aula. Última aula do módulo: o banco pode cobrar qualquer aula anterior.

## Mapa do assunto

**Conceitos**
- para que serve: abuso, erro de quem chama, picos sobre recurso caro → §2
- onde fica (na entrada: gateway ou balanceador) e por chave (usuário, chave de API, IP) → §2; aula 14.5 §2
- janela fixa, janela deslizante (exata e aproximada), balde de fichas → §3, A1
- balde furado (*leaky bucket*) como coisa diferente → A1
- 429 + `Retry-After` + cabeçalhos de limite → §4, A2
- contador compartilhado e atômico → §4, A3
- falhar aberto × falhar fechado, por rota → §4
- limitador de concorrência e descarte de carga (o limitador decide quem é atendido primeiro) → §6
- CGNAT, `X-Forwarded-For` e proxy de confiança, conta-alvo no login → §2, A4

**Números e contas**
- GitHub: 5.000/h autenticado, 60/h sem autenticação → §1
- janela fixa deixa passar até 2× o limite na virada → §3
- janela deslizante aproximada: anterior × fração que ainda cabe + atual (80 × 0,25 + 30 = 50) → §3
- balde: fichas = mín(capacidade, fichas + taxa × Δt); máximo em T = capacidade + taxa × T; `Retry-After` = (1 − fichas) ÷ taxa → A1
- capacidade do próprio limitador: 1 operação no contador por requisição; cache ≈ 100 mil op/s por máquina → §4
- `x-ratelimit-reset` em epoch: segundos até zerar = reset − agora → A2

**Como fazer**
- responder 429 com `Retry-After` (segundos ou data HTTP) → §4, A2
- ler `x-ratelimit-*` com `curl -i`, consultar `/rate_limit`, converter epoch com `date +%s` → A2
- script Lua `INCR` + `EXPIRE` (ou `MULTI`/`EXEC` com `EXPIRE … NX`, Redis 7+) → A3
- ler `X-Forwarded-For` da direita, pulando os próprios proxies → A4
- medir o uso por usuário por minuto no log (média, p99, máximo) e fixar o limite acima do maior uso legítimo → §5, A5; aula 7.6 §3; aula 6.2 §3
- provar: 429 + `Retry-After`; total entre duas instâncias; chamadas em paralelo; queda do Redis → A5
- cliente: esperar o `Retry-After`, com espera crescente e aleatoriedade → §8; aula 7.4 §3

**Julgamento**
- escolher o algoritmo pela rajada que um usuário legítimo faz → §3
- 429 (espere) × 403 (proibido) → §4; aula 1.6 A3
- deixar passar na rota comum, recusar no login, quando o limitador cai → §4
- dividir contadores por chave ou lote local de fichas quando o limitador vira gargalo, aceitando erro pequeno → §4
- todo limite erra para um lado; mede-se, não se chuta → §5

**Crenças erradas (e o caso que refuta)**
- "janela fixa de 100/min garante no máximo 100 em qualquer minuto" → 200 quase juntas na virada → §3
- "contador na memória de cada instância basta" → 3 instâncias, limite × 3 → §4, §8
- "o IP do `X-Forwarded-For` é o IP do cliente" → o cliente escreve o cabeçalho; o robô troca de "IP" a cada chamada → §2, §8, A4
- "limite baixo por IP é seguro" → CGNAT bloqueia um bairro → §2, A4
- "contar por IP resolve o login" → quem testa senhas espalha IPs, mira as mesmas contas → §2, A4
- "403 serve para excesso" → 403 é "proibido", 429 é "espere" (o GitHub usa os dois; a aula recomenda 429) → §4
- "o rate limiter só protege contra ataque" → Stripe: reserva capacidade para o crítico e descarta o resto → §6
- "ao receber 429, tente de novo na hora" → mil clientes juntos viram o próximo pico → §8; aula 7.4 §3
- "`INCR` e depois `EXPIRE` é atômico" → queda no meio deixa chave sem validade → §4, A3

**Casos reais**
- API REST do GitHub: limites, `x-ratelimit-*`, 403 ou 429 → §1, §4, A2
- Stripe, "Scaling your API with rate limiters" (2017): balde de fichas, limitador de concorrência, descarte de carga → §6
- Cloudflare (2017): janela deslizante aproximada com dois contadores → §3 (fonte na ficha)
- OWASP: força bruta e *credential stuffing* → A4

**Ligações**
- vem de: 1.6 (429, 503, `Retry-After`), 6.5 (balanceador, estado fora do servidor), 7.4 (backoff com jitter, anteparo), 12.1 (corrida), 14.5 (gateway), 15.1 (estimar o que machuca; números de bolso), 15.7 (rotas caras como iniciar envio)
- vai para: 16.2 (projeto final, o limitador medido no projeto-espinha)
- confunde-se com: balde de fichas × balde furado; limite de taxa × limite de concorrência; 429 × 503

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar para que serve o limitador, onde ele fica e por que limita por chave.
- **O2** calcular o comportamento de cada algoritmo (pior caso da janela fixa, conta da deslizante aproximada, fichas e espera do balde) e a capacidade do próprio limitador.
- **O3** diferenciar os algoritmos, 429 × 403 × 503, e limite de taxa × limite de concorrência.
- **O4** encontrar e ler os cabeçalhos de limite de uma API real e transformar o `reset` em tempo de espera.
- **O5** decidir a chave, o algoritmo, o número e o comportamento na queda do limitador, por rota.
- **O6** criticar um limitador ou um cliente gerado por IA (memória do processo, IP do cabeçalho, contador não atômico, retry sem espera).
- **O7** medir o uso real e provar o limite com testes (429, total entre instâncias, queda).

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**B1 · O1 · explicar · → §2; aula 14.5 §2**
Explique por que o limitador fica na entrada (gateway ou balanceador) e não dentro do código que consulta o banco.
- *Gabarito:* para recusar **antes** do trabalho caro começar: a requisição recusada na entrada não abre conexão com o banco nem chama o provedor externo. Dentro do código, o servidor já gastou memória, threads e às vezes consultas para, no fim, recusar.
- *Erro típico:* "para ficar mais organizado". O motivo é custo: recusar barato.

**B2 · O2 · calcular · → §3**
Janela fixa de 60 requisições por minuto. Qual o maior número de requisições que um cliente consegue em 2 segundos, e como?
- *Gabarito:* **120**: 60 no último segundo de um minuto e 60 no primeiro segundo do seguinte. Cada janela vê só 60, então todas passam.
- *Erro típico:* "60, porque o limite é 60 por minuto". A janela fixa só olha o contador do período, não os últimos 60 segundos.

**B3 · O2 · calcular · → §3**
Janela deslizante aproximada, limite de 100 por minuto. O minuto anterior teve 120 requisições; o atual tem 45 e já passaram 40% dele. Chega mais uma: aceita ou recusa?
- *Gabarito:* ainda cabem na janela 60% do minuto anterior: 120 × 0,6 + 45 = **117** ≥ 100 → **recusa**.
- *Erro típico:* ponderar pelo que já passou (120 × 0,4 + 45 = 93 → aceita). O peso do anterior é a parte dele que **ainda** cai dentro da janela.

**B4 · O2 · calcular · → A1, §3**
Balde de fichas com capacidade 20 e reposição de 2 fichas por segundo. No instante 0, uma rajada de 20 esvazia o balde. No instante 4 s, chega uma rajada de 15. Quantas passam, qual `Retry-After` as recusadas recebem, e qual o máximo que passa nos primeiros 10 s?
- *Gabarito:* fichas em 4 s = mín(20, 0 + 2 × 4) = **8** → passam 8, recusa 7. `Retry-After` = (1 − 0) ÷ 2 = 0,5 s → **1 s** (arredondado para cima). Máximo em 10 s = 20 + 2 × 10 = **40**.
- *Erro típico:* achar que em 4 s o balde voltou a 20 ("depois da rajada ele recarrega"). A reposição é à taxa, não de uma vez.

**B5 · O2 · calcular · → §4; aula 15.1 §2**
Sua API recebe 180 mil requisições por segundo no pico, e cada uma faz uma operação no contador do limitador. Uma máquina de cache faz ~100 mil operações por segundo e você quer usá-la a no máximo 50%. Quantas máquinas? E se cada instância pegar lotes de 50 fichas por vez?
- *Gabarito:* 180.000 ÷ 50.000 = 3,6 → **4 máquinas**, com os contadores divididos entre elas pela chave (hash do usuário). Com lotes de 50 fichas, as operações caem para 180.000 ÷ 50 = **3.600/s**: uma máquina sobra. O preço é um erro pequeno: cada instância pode usar até 50 fichas que o total ainda não viu.
- *Erro típico:* esquecer que o limitador também é um sistema com capacidade, e pôr "um Redis" sem conta.

**B6 · O3 · diferenciar · → §4; aula 1.6 A3, A5**
Diferencie 429, 403 e 503. Quando sua API usa cada um, e o que o cliente deve fazer?
- *Gabarito:* **429** "requisições demais": esse cliente passou do limite; esperar o `Retry-After` e tentar de novo. **403** "proibido": não tem permissão, e repetir não adianta. **503** "indisponível": o servidor está sem condições, para todo mundo; pode vir com `Retry-After` e repetir com calma. Para excesso, a aula recomenda 429, mesmo o GitHub podendo responder 403.
- *Erro típico:* usar 503 para o cliente que estourou o limite. O 503 diz que o problema é o servidor, e o cliente abusivo não entende que é ele.

**B7 · O3 · diferenciar · → §6, A1**
Uma API gera relatórios que levam 20 s cada. Um cliente faz 3 por minuto, abaixo do limite de taxa de 10 por minuto, mas abre 3 por minuto durante uma hora e os relatórios se acumulam. Que tipo de limite faltou? E qual a diferença entre balde de fichas e balde furado?
- *Gabarito:* faltou o **limitador de concorrência**: limitar quantas requisições do cliente rodam ao mesmo tempo (como o Stripe faz), porque o custo está na duração, não na contagem. Balde de fichas aceita rajadas até a capacidade e recusa o excesso; balde furado põe as requisições numa fila e as solta num ritmo constante, fazendo esperar em vez de recusar.
- *Erro típico:* baixar o limite de taxa para 1 por minuto, punindo os clientes que fazem relatórios curtos.

**B8 · O4 · achar · → A2**
Seu script usa a API do GitHub e começou a receber 403. Onde você olha para saber se é limite, quanto resta e quando volta, e com que comando, sem gastar a cota principal?
- *Gabarito:* nos cabeçalhos `x-ratelimit-*` da resposta: se `x-ratelimit-remaining` é 0, é o limite. `curl -i https://api.github.com/rate_limit` mostra o estado de todas as cotas sem gastar a principal. O momento de voltar está em `x-ratelimit-reset` (epoch UTC); se veio `retry-after`, é um limite secundário, e você espera esse número de segundos.
- *Erro típico:* concluir "o token perdeu permissão" porque veio 403. No GitHub, 403 também pode ser limite; o `remaining` desfaz a dúvida.

**B9 · O4 · interpretar · → A2**
Uma resposta trouxe: `x-ratelimit-limit: 5000` · `x-ratelimit-remaining: 12` · `x-ratelimit-used: 4988` · `x-ratelimit-reset: 1765900800`. O comando `date +%s` mostra `1765899000`. O que esses números dizem, e como o seu script deve se comportar?
- *Gabarito:* restam **12** chamadas de 5.000, e a cota zera em 1765900800 − 1765899000 = **1.800 s = 30 min**. O script deve espaçar as 12 chamadas pelos 30 minutos (uma a cada ~2,5 min) ou pausar até o reset, em vez de gastar as 12 agora e tomar recusa.
- *Erro típico:* ler o `reset` como "segundos até zerar" (1,7 bilhão de segundos) ou como horário local.

**B10 · O5 · decidir · → §2, A4; aula 15.7 §3**
Um app de vídeos (como o da aula 15.7) tem três rotas: busca, aberta sem login; `POST /videos`, que inicia um envio e gera URLs pré-assinadas; e login. Grande parte dos usuários está em rede móvel. Qual a chave de limite de cada rota?
- *Gabarito:* **busca**: por IP, com teto alto (CGNAT põe muitos atrás do mesmo IP), só como defesa grossa contra robô. **`POST /videos`**: por usuário logado, com limite baixo (iniciar envio é caro e gera credenciais), medido pelo uso real. **Login**: por IP **e** por conta-alvo, com limite baixo. Em todas, o IP vem do proxy de confiança.
- *Erro típico:* um limite baixo por IP em tudo, bloqueando um bairro inteiro atrás do mesmo endereço de operadora.

**B11 · O5 · decidir · → §4**
O Redis do limitador caiu às 20h de uma sexta. A API tem: consulta de catálogo, criação de pedido e login. O que cada rota faz enquanto ele está fora, e o que você abre mão em cada uma?
- *Gabarito:* **catálogo**: deixa passar (falha aberta): mantém o produto de pé, abre mão da proteção contra raspagem por um tempo. **Login**: recusa (falha fechada): protege contra teste de senhas, abre mão de deixar usuários entrarem. **Criação de pedido**: decisão de negócio; em geral deixa passar, porque cliente logado e vendas importam, com o risco de abuso limitado pela autenticação. Decidido antes, por rota, e escrito.
- *Erro típico:* uma única regra para tudo ("se cair, recusa tudo"), derrubando o produto inteiro por causa do limitador.

**B12 · O5 · decidir · → §3, §5, A5**
Você mediu uma rota de listagem: média de 8 requisições por usuário por minuto, p99 de 40, maior usuário legítimo com 70 (um painel aberto em várias abas). Que limite e que algoritmo você escolhe?
- *Gabarito:* limite acima do maior uso legítimo, com folga: por exemplo **150 por minuto** (cerca de 2 × 70). Como as abas geram rajadas curtas, **balde de fichas** (ou janela deslizante aproximada), com capacidade que comporte a rajada. Mudaria se o abuso real medido ficasse abaixo de 150.
- *Erro típico:* fixar o limite pela média ("8, com folga, 20"), bloqueando quem usa o painel.

**B13 · O6 · refutar · → §2, A4**
Um colega diz: "o limitador por IP está pronto: eu leio o primeiro valor do `X-Forwarded-For`, que é o IP real do cliente". Responda.
- *Gabarito:* o primeiro valor, à esquerda, é justamente o que o cliente pode escrever: o robô manda um valor diferente a cada chamada e nunca é limitado. Cada proxy acrescenta à direita; lê-se da direita para a esquerda, pulando os próprios proxies, ou usa-se a configuração de proxies de confiança do servidor.
- *Erro típico:* "então ignoro o cabeçalho e uso o IP da conexão". Atrás de um balanceador, esse é o IP do balanceador: todos os clientes viram um só.

**B14 · O6 · interpretar · → §4, §8, A3; aula 12.1 §2**
Código gerado por IA: `contagens = {}` no módulo; em cada requisição, `n = contagens.get(usuario, 0) + 1; contagens[usuario] = n; if n > 100: return 429`. Depois, você pede "agora com Redis" e ela gera `n = redis.incr(chave)` e, na linha seguinte, `redis.expire(chave, 60)`. Aponte os problemas das duas versões.
- *Gabarito:* versão 1: o dicionário vive na memória de **cada** processo (3 instâncias → limite × 3) e nunca zera (falta janela); a leitura e a escrita separadas deixam duas requisições lerem o mesmo valor. Versão 2: compartilhada e com `INCR` atômico, mas o `EXPIRE` em outro comando: se o app cair entre os dois, a chave fica sem validade e o usuário fica bloqueado para sempre; além disso, renova a validade a cada chamada, e a janela nunca vira para quem não para. Correção: script Lua com `EXPIRE` só quando `n == 1` (ou `MULTI`/`EXEC` com `EXPIRE … NX`).
- *Erro típico:* aprovar a versão 2 porque "`INCR` é atômico". A atomicidade tem de cobrir o par `INCR` + `EXPIRE`.

**B15 · O6 · refutar · → §8; aula 7.4 §3**
Um colega escreve o cliente assim: "se der 429, tento de novo imediatamente, até 5 vezes; é só um pico". Por que isso piora, e como fica certo?
- *Gabarito:* mil clientes recusados repetindo ao mesmo tempo viram o próximo pico e mantêm a API no limite. O certo: esperar o `Retry-After` quando vier; senão, espera crescente (por exemplo 1, 2, 4, 8 s) com aleatoriedade, para os clientes não voltarem juntos; e um número máximo de tentativas.
- *Erro típico:* pôr espera fixa de 1 s sem aleatoriedade. Os clientes continuam sincronizados e voltam todos no mesmo segundo.

**B16 · O7 · decidir · → A5**
Você implementou o limitador com limite de 30 por minuto e quer prová-lo antes do deploy. Que testes escreve, e o que cada um confere?
- *Gabarito:* (1) **35 chamadas seguidas**: exatamente 30 aceitas, 5 com 429 e `Retry-After` > 0. (2) **duas instâncias com o mesmo Redis**, alternando as chamadas: o total aceito é 30, não 60. (3) **chamadas em paralelo** (por exemplo, 35 de uma vez): continuam 30 aceitas, o que pega contador não atômico. (4) **Redis derrubado**: a rota comum deixa passar e o login recusa, como decidido.
- *Erro típico:* testar só com uma instância e chamadas em sequência: o contador na memória do processo passa nesse teste e falha em produção.

**B17 · O6 · interpretar · → §8 (IA2), A3, A4**
O limitador da IA, atrás de três instâncias, faz `n = redis.incr(chave)` e, numa segunda chamada, `redis.expire(chave, 60)`; a chave é `request.headers['X-Forwarded-For'].split(',')[0]`. Aponte os dois problemas e a correção.
- *Gabarito:* (1) INCR e EXPIRE separados: se o app cai entre os dois, a chave fica sem validade e o usuário fica bloqueado para sempre; use o script Lua (INCR, e EXPIRE quando o resultado for 1) ou MULTI/EXEC com `EXPIRE … NX`. (2) O primeiro valor do X-Forwarded-For é o que o cliente escreve; leia da direita, pulando os seus proxies, ou use a configuração de proxies de confiança.
- *Erro típico:* achar que o contador no Redis já resolve tudo, sem olhar a atomicidade do prazo nem de onde vem o IP.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar).** Narração sem mudança (895 palavras). Criado o "Para aprofundar": A1 (balde de fichas com duas variáveis, fórmula de reposição, cálculo do `Retry-After`, máximo em T segundos; balde furado), A2 (os dois formatos do `Retry-After`; o rascunho IETF; os cabeçalhos `x-ratelimit-*` do GitHub, `/rate_limit`, `curl -i`, epoch com `date +%s`; `retry-after` nos limites secundários), A3 (script Lua `INCR` + `EXPIRE` e a alternativa `MULTI`/`EXEC` com `EXPIRE … NX`), A4 (CGNAT, `X-Forwarded-For` lido da direita, IPv6 por prefixo, conta-alvo sem bloqueio permanente), A5 (medir no log e provar com quatro testes). Glossário: limitador de concorrência, falhar aberto × fechado, `x-ratelimit-*`. Teste da aula mantido, agora com ponteiros.
- **Precisão corrigida:** o glossário dava `SET NX EX` seguido de `INCR` como alternativa atômica; se a chave expira entre os dois comandos, o `INCR` recria a chave sem validade. Trocado por `INCR` + `EXPIRE … NX` dentro de `MULTI`/`EXEC` (Redis 7+).
- **Lacunas que ficaram:** o rascunho IETF foi conferido em 2026-12-15 (versão 12, campos `RateLimit` e `RateLimit-Policy`, ainda não é RFC); o prefixo IPv6 ideal segue marcado [não verificado], sem guia oficial achado. Os testes do A5 descrevem o que provar, sem código de uma linguagem específica (o exercício pede que a IA escreva e o aluno explique).
- **2026-12-15 (decisão do dono: tudo dentro da aula).** O "Para aprofundar" (leitura fora do vídeo) virou a seção narrada §7 "Aprofundando", com as mesmas partes A1… (TELA + NARRAÇÃO, nada de conteúdo perdido); os ponteiros `→ An` continuam valendo e agora apontam para partes narradas. Sem teto de tempo: narração total 2.168 palavras (≈ 12,4 min), dos quais 1.272 na seção "Aprofundando".
- **2026-12-15 — checagem de fatos:** 5 confirmados (GitHub 60/h e 5.000/h, os cinco `x-ratelimit-*`, 403 ou 429, `retry-after` nos limites secundários; o rascunho IETF segue rascunho), 1 corrigido ("os nomes finais ainda não estão fechados" → os campos propostos `RateLimit` e `RateLimit-Policy`, ainda sem RFC), 1 sem fonte (prefixo IPv6 ideal, mantido marcado).
- **2026-12-15 (ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração).** A §8 "Com a IA" passou a IA1 (o básico com a IA: o pedido, a resposta e o que conferir) e IA2 (aprofundando com a IA: partes A3, A4 e outras aplicadas com a IA, com os erros típicos de antes mantidos). Ponteiros `→ §8` continuam valendo. Nova pergunta B17 (interpretar a saída da IA, → §8 IA2). Narração total 2181 → 2363 palavras (275 na seção "Com a IA").
