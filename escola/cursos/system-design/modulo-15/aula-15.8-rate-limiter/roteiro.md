# Aula 15.8 — Projeto: rate limiter

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~13,5 min de narração (≈ 2.363 palavras a ~175 palavras/min; sem teto de tempo, decisão do dono 2026-12-15), mais as pausas de interação; inclui a seção "Aprofundando" (≈ 1.285 palavras) e a seção "Com a IA" (≈ 275 palavras) |
| Objetivo | Ao final, o aluno protege um serviço de abuso e de picos: escolhe entre janela fixa, janela deslizante e balde de fichas, responde 429 com `Retry-After` e os cabeçalhos de limite, guarda o contador num lugar compartilhado e atômico, escolhe a chave com cuidado (IP atrás de CGNAT, IP do proxy de confiança, conta-alvo no login), decide o que fazer quando o limitador cai e mede o limite no próprio projeto. |
| Pré-requisito | Aula 15.1 · 1.6 (429) · 6.5 (balanceador) · 7.4 (retry com backoff) · 14.5 (gateway) |
| Fontes (internas, não narradas) | Lacuna: o especialista só cita o limite no gateway (`E1:V17` [15:01–16:00]; `E1:V13` [23:30–24:30]); o núcleo vem de fonte substituta: RFC 6585 §4 (429 Too Many Requests) · RFC 9110 §10.2.3 (`Retry-After`) · rascunho IETF "RateLimit header fields for HTTP" (httpapi) · docs da API REST do GitHub, "Rate limits for the REST API" (5.000/h autenticado, 60/h sem autenticação, cabeçalhos `x-ratelimit-*`, resposta 403 ou 429 ao estourar) · blog público do Stripe, "Scaling your API with rate limiters" (2017: balde de fichas, limitador de concorrência, descarte de carga que reserva capacidade para o tráfego crítico) · blog público da Cloudflare sobre limite de taxa em escala (2017: janela deslizante aproximada com dois contadores) · docs do Redis (`INCR`, `EXPIRE`, scripts atômicos) · "Da prática" com fonte pública, marcado como tal · revisão 2026-12-05: OWASP, "Credential Stuffing Prevention" e "Blocking Brute Force Attacks" (limite por conta-alvo); RFC 7239 e docs de proxies sobre `X-Forwarded-For` (só confiar no proxy próprio); CGNAT como fato de rede móvel · checagem de fatos 2026-12-15: rascunho IETF: https://datatracker.ietf.org/doc/draft-ietf-httpapi-ratelimit-headers/ (versão 12, 20/11/2026; Internet-Draft ativo; campos `RateLimit-Policy`, `RateLimit`, `RateLimit-Partition`) · GitHub: https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api (60/h sem autenticação, 5.000/h autenticado, cinco `x-ratelimit-*`, 403 ou 429, `retry-after` nos secundários) · IPv6: sem fonte primária sobre o prefixo ideal; todos lido 2026-12-15 |
| Aplicação de referência | limite da API REST do GitHub (real) e o caso próprio: o limite da API do projeto-espinha, medido (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: partes A1–A5 (balde de fichas por dentro e o cálculo do `Retry-After`; os dois formatos do `Retry-After` e os cabeçalhos `x-ratelimit-*` do GitHub lidos com `curl -i`; o script atômico no Redis; a chave certa com `X-Forwarded-For` lido da direita; medir e provar o limite); glossário: a alternativa `SET NX EX` + `INCR` trocada por `MULTI`/`EXEC` com `EXPIRE … NX` (a anterior ainda podia deixar a chave sem TTL); glossário +3; teste com ponteiros; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · checagem de fatos, 2026-12-15: rascunho IETF nomeado (`RateLimit`, `RateLimit-Policy`, versão 12) na TELA e na narração do A2 · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.
> O trilho de etapas (P15) fica no topo, com a etapa atual acesa.

### 1. Abertura (≈ 25 s)

**TELA:** um terminal genérico faz chamadas a uma API de exemplo. Um contador no canto: "restantes: 5.000 → 4.999 → … → 0". Na chamada seguinte, a resposta `429 Too Many Requests` com `Retry-After: 1800`. Nota: "limites públicos do GitHub: 5.000/h autenticado, 60/h sem login".

**NARRAÇÃO:**
A API pública do GitHub aceita cinco mil chamadas por hora de quem está autenticado, e sessenta de quem não está. Passou disso, ela recusa e diz quando você pode voltar.
Isso é um **rate limiter**, um limitador de taxa. Esta aula projeta um, e no fim você coloca um no seu próprio projeto.

### 2. Para que serve e onde fica (≈ 1 min 10 s)

**TELA:** quadro "arquitetura atual" (P1): **Cliente** → **Gateway** (variante do Servidor, com portão) → **Servidor (API)** → **Banco de dados**. Três ameaças chegam ao gateway, cada uma com uma etiqueta: "robô raspando o catálogo" · "tentativas de senha em massa" · "um cliente com laço infinito". O gateway tem um medidor por chave: "por usuário · por chave de API · por IP". Depois, um único IP com centenas de celulares atrás (etiqueta "CGNAT da operadora"), e um cabeçalho `X-Forwarded-For: 1.2.3.4` escrito pelo próprio cliente, com ✗ "não confie" (P14). No login, um segundo medidor: "por conta-alvo".

**NARRAÇÃO:**
O limitador protege contra três coisas. **Abuso**: um robô raspando o catálogo ou testando senhas. **Erro de quem chama**: um cliente com um laço que dispara sem parar. E **picos** que um recurso caro, como o banco ou um provedor externo, não aguentaria.
Ele fica na entrada, normalmente no gateway ou no balanceador, antes do trabalho caro começar. E limita **por chave**: por usuário, por chave de API, ou por endereço IP quando a pessoa não está autenticada.
Cuidado com o IP. Operadoras de celular põem milhares de clientes atrás do mesmo endereço; um limite baixo por IP bloqueia um bairro inteiro. Pegue o IP que o seu proxy de confiança anotou, nunca um cabeçalho que o próprio cliente pode escrever. E no login, limite também **por conta-alvo**: quem testa senhas espalha as tentativas por muitos IPs, mas mira as mesmas contas.

### 3. Três algoritmos, um mesmo molde (≈ 1 min 25 s)

**TELA:** padrão P3, o mesmo gateway com três variantes. Variante 1, "janela fixa": um contador por minuto; 100 requisições no fim de um minuto e 100 no começo do próximo, coladas, com a etiqueta "200 em poucos segundos". Variante 2, "janela deslizante aproximada": dois contadores, o minuto anterior e o atual; a conta na tela: "anterior × fração que ainda cabe na janela + atual" (exemplo: 80 × 0,25 + 30 = 50). Variante 3, "balde de fichas": um balde com 10 fichas, enchendo à taxa de 1 ficha por segundo; cada requisição tira uma ficha; uma rajada esvazia o balde e as próximas esperam a reposição.

**NARRAÇÃO:**
Primeiro algoritmo: **janela fixa**. Um contador por minuto. Chegou a cem, recusa até o minuto virar. É o mais simples, e tem um defeito: cem requisições no último segundo de um minuto e mais cem no primeiro segundo do seguinte. Duzentas, quase juntas, todas aceitas.
Segundo: **janela deslizante**. A versão exata guarda o horário de cada requisição, e isso custa memória. A versão aproximada guarda só dois contadores, o do minuto anterior e o do atual, e pondera o anterior pela parte dele que ainda cai dentro da janela. Uma conta barata, que elimina quase todo o defeito da borda.
Terceiro: **balde de fichas**. Um balde com, digamos, dez fichas, que se enche a uma ficha por segundo. Cada requisição gasta uma. O balde permite **rajadas** curtas, até o tamanho do balde, e garante a **média** no longo prazo.
A escolha: janela fixa quando basta um teto simples; deslizante quando a borda incomoda; balde de fichas quando você quer aceitar rajadas curtas de clientes legítimos.

### 4. A resposta e o contador compartilhado (≈ 1 min 30 s)

**TELA:** a resposta completa, anotada por partes (P6): `HTTP/1.1 429 Too Many Requests` · `Retry-After: 30` · cabeçalhos de limite (limite, restantes, quando zera). Depois, três instâncias de **Servidor (API)** atrás de um **Balanceador**, cada uma com um contador próprio na memória marcando "100"; o total real chega a "300" (✗ "limite × 3"). O contador sai das instâncias e vai para a peça **Cache**, com uma operação "somar 1 e ler, numa vez só". Por fim, o Cache cai: duas placas aparecem, "rota comum: deixa passar" e "login: recusa". Num canto, um guardanapo (valores típicos): "50 mil req/s = 50 mil operações/s no contador · uma máquina de cache: ~100 mil/s · × 10 → dividir por chave ou lote local de fichas".

**NARRAÇÃO:**
Quando recusar, recuse do jeito certo. O código é o **quatrocentos e vinte e nove**, "requisições demais". O cabeçalho **Retry-After** diz em quantos segundos tentar de novo. E vale informar o limite, quanto resta e quando zera, para o cliente se ajustar antes de bater no teto.
Um detalhe real: o GitHub, ao estourar o limite principal, pode responder quatrocentos e três ou quatrocentos e vinte e nove. Na sua API, use o quatrocentos e vinte e nove: é ele que diz "espere", não "proibido".
Agora, a armadilha da escala. Com três servidores, se cada um conta na própria memória, o limite real vira o triplo. O contador precisa morar num lugar **compartilhado**, como o cache, e ser atualizado numa **operação atômica**: somar e ler de uma vez, senão duas requisições leem o mesmo valor. E somar e dar prazo de validade ao contador também precisam ir juntos, num script só; separados, uma queda no meio deixa um contador que nunca expira.
E se o cache do limitador cair? Decida antes, por rota. Numa rota comum, deixar passar mantém o produto de pé. No login, recusar protege contra quem testa senhas.
E a conta do próprio limitador: cinquenta mil requisições por segundo são cinquenta mil operações no contador; uma máquina de cache faz perto de cem mil. Com dez vezes mais, divida os contadores entre máquinas pela chave, ou deixe cada instância gastar um lote de fichas localmente e acertar a conta de tempos em tempos, aceitando um erro pequeno.

### 5. O que você abre mão (≈ 25 s)

**TELA:** um usuário legítimo genérico, que abriu várias abas, recebe 429 (halo de alerta). Ao lado, a seta de cada requisição ganha um pequeno desvio até o Cache, com a etiqueta "+ uma ida e volta".

**NARRAÇÃO:**
Todo limite erra para algum lado: um pouco alto deixa abuso passar, um pouco baixo bloqueia gente legítima. E consultar o contador compartilhado acrescenta uma ida e volta a cada requisição.
Por isso o limite se **mede**, não se chuta: olhe o uso real antes de fixar o número.

### 6. Da prática (≈ 40 s)

**TELA:** um painel com quatro camadas empilhadas, cada uma com um nome curto: "taxa por usuário" · "requisições simultâneas" · "reserva para o tráfego crítico" · "descarte do que não é crítico". Sob uma sobrecarga, a camada de baixo acende primeiro.

**NARRAÇÃO:**
A equipe do Stripe publicou como protege a própria API, e a lição é que um limitador só não basta.
Eles usam um balde de fichas por usuário e também limitam quantas requisições de cada cliente rodam **ao mesmo tempo**. E, quando a frota inteira está sob pressão, reservam capacidade para o que é crítico, como criar uma cobrança, e descartam primeiro o que pode esperar.
A ideia que fica: o limitador não protege só contra o abuso. Ele decide **quem é atendido primeiro** quando falta capacidade.

### 7. Aprofundando (≈ 7 min 15 s)

**TELA:** o quadro "arquitetura atual" da §4, menor, com cinco lupas: sobre o balde de fichas (A1), sobre a resposta `429` (A2), sobre o contador no **Cache** (A3), sobre o cabeçalho `X-Forwarded-For` (A4) e sobre um painel de log ao lado do gateway (A5).

**NARRAÇÃO:**
Até aqui, o básico: para que serve o limitador, os três algoritmos, a resposta certa e o contador compartilhado. Agora, vamos abrir o balde de fichas por dentro, ler os cabeçalhos de uma API real, escrever o contador atômico e ver como medir e provar o seu limite.

#### A1 — O balde de fichas por dentro, e quanto esperar

**TELA:** o balde da §3, sem relógio. Ao lado, um cartão com só duas coisas guardadas por chave: "fichas · horário da última conta". A fórmula, em destaque:

> fichas agora = mínimo(capacidade, fichas antes + taxa × segundos passados)

Duas saídas: "fichas agora ≥ 1 → aceita e tira uma" · "fichas agora < 1 → recusa · **`Retry-After` = (1 − fichas agora) ÷ taxa**, arredondado para cima". O exemplo, linha a linha (valores de exemplo): "capacidade 10 · taxa 1/s" · "t = 0: rajada de 10 → balde vazio" · "t = 3,5 s: chegam 5 → fichas = mín(10, 0 + 1 × 3,5) = 3,5 → aceita 3 (sobra 0,5), recusa 2" · "`Retry-After` = (1 − 0,5) ÷ 1 = 0,5 → **1 s**". Duas contas úteis: "máximo em T segundos = **capacidade + taxa × T**" · "média no longo prazo = **taxa**". Um cartão menor: "janela fixa: espera até a virada · deslizante aproximada: até a parte ponderada do anterior cair o suficiente". Por fim, um segundo balde, com um furo embaixo e uma fila em cima (*leaky bucket*), pingando num ritmo constante: "alisa a saída · faz esperar em vez de recusar".

**NARRAÇÃO:**
Na aula, o balde de fichas "se enche a uma ficha por segundo". Mas ele não precisa de um relógio enchendo fichas.
Para cada chave, guarde só **duas coisas**: quantas fichas havia, e quando foi a última conta. Quando chega uma requisição, reponha de uma vez o que encheu desde então.
A conta é a da tela: as fichas agora são o menor entre a capacidade e as fichas de antes, mais a taxa vezes os segundos que passaram.
Se houver pelo menos uma ficha, aceite e tire uma. Se não, recuse, e calcule quanto esperar: um menos as fichas que há agora, dividido pela taxa, arredondado para cima. Esse é o valor do Retry-After.
Um exemplo, com valores inventados: capacidade dez, taxa de uma ficha por segundo. Uma rajada de dez no instante zero esvazia o balde. Três segundos e meio depois, chegam mais cinco. O balde repôs três vírgula cinco fichas. Ele aceita três, sobra meia ficha, e recusa duas. A espera é um menos zero vírgula cinco, dividido por um: meio segundo, que arredondado para cima dá **um segundo**.
Duas contas úteis. O máximo que passa em T segundos é a capacidade mais a taxa vezes T: a rajada inteira, mais a reposição. E a média no longo prazo é a própria taxa.
E nos outros algoritmos? Na janela fixa, a espera é o tempo até a janela virar. Na deslizante aproximada, é o tempo até a parte ponderada do contador anterior cair o suficiente.
Não confunda o balde de fichas com o **balde furado**. O balde furado põe as requisições numa fila e as deixa sair num ritmo constante. Ele alisa a saída, mas faz esperar em vez de recusar.

#### A2 — Os cabeçalhos da recusa, e como ler os do GitHub

**TELA:** dois formatos do `Retry-After` lado a lado (RFC 9110 §10.2.3): "`Retry-After: 30`" · "`Retry-After: Wed, 16 Dec 2026 14:00:00 GMT`", com a etiqueta "quem chama entende os dois · vem no `429` (RFC 6585 §4) e também no `503` (aula 1.6, A5)". Um cartão: "limite **antes** de estourar: sem cabeçalho padronizado ainda · rascunho IETF 'RateLimit header fields for HTTP' (versão 12, nov. 2026, ainda não é RFC) com os campos `RateLimit` e `RateLimit-Policy` · cada API usa os seus". Depois, um terminal:

```
$ curl -i https://api.github.com/users/octocat
HTTP/2 200
x-ratelimit-limit: 60
x-ratelimit-remaining: 59
x-ratelimit-used: 1
x-ratelimit-reset: 1734364800
x-ratelimit-resource: core
```

com cada linha etiquetada: "teto da janela · o que resta · o que você gastou · quando zera (epoch: segundos desde 1/1/1970, UTC) · qual cota". Um cartão: "ao estourar: `403` ou `429` com `x-ratelimit-remaining: 0` → voltar no `x-ratelimit-reset` · `retry-after` → limites **secundários** (rajadas, muitas simultâneas)". Por fim: "`https://api.github.com/rate_limit` → estado de todas as cotas, sem gastar a principal" e a conta "`reset − agora` = segundos até zerar · agora em epoch: `date +%s`". Fonte em letra menor: "docs do GitHub, 'Rate limits for the REST API'".

**NARRAÇÃO:**
Agora, os cabeçalhos da recusa.
O **Retry-After** aceita dois formatos: um número de segundos, como trinta, ou uma data completa. Quem chama a API precisa entender os dois. Ele acompanha o quatrocentos e vinte e nove, e também pode vir no quinhentos e três, "indisponível".
E para informar o limite **antes** de estourar? Ainda não há cabeçalho padronizado. Existe um rascunho em discussão na IETF, o grupo que escreve os padrões da internet. Em dezembro de dois mil e vinte e seis, ele propõe os campos RateLimit e RateLimit-Policy, mas ainda não virou padrão. Na prática, cada API usa os seus.
Vamos ler os do GitHub, segundo a documentação dele. Com o comando curl, menos i, você vê os cabeçalhos na saída. Toda resposta traz cinco cabeçalhos que começam com x-ratelimit.
O limit é o teto da janela. O remaining é o que resta. O used é o que você já gastou. O reset é o horário em que a cota zera, escrito em segundos desde primeiro de janeiro de mil novecentos e setenta, em UTC. Esse formato se chama **epoch**. E o resource diz qual cota está sendo contada.
Ao estourar, a resposta é quatrocentos e três ou quatrocentos e vinte e nove, com remaining zero. O momento de voltar é o reset. Já o cabeçalho retry-after aparece nos limites **secundários**, por exemplo quando você faz muitas requisições ao mesmo tempo.
Duas dicas. O endereço rate_limit da API devolve o estado de todas as cotas e não gasta a cota principal. E para transformar o reset numa espera, faça reset menos agora. O comando date com mais por cento s mostra o agora em epoch.

#### A3 — O contador atômico no Redis, em código

**TELA:** o script Lua:

```lua
-- KEYS[1] = "rl:<usuario>:<minuto>"   ARGV[1] = duração da janela em segundos
local n = redis.call('INCR', KEYS[1])
if n == 1 then
  redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return n
```

com as etiquetas: "roda inteiro no Redis, sem interrupção (atômico, aula 12.1 §2)" · "chamada: `EVAL` (ou carrega uma vez e usa `EVALSHA`)" · "**uma** ida e volta por requisição" · "o app compara `n` com o limite". Depois, os dois jeitos errados, com ✗ (P14): "ler → somar no app → gravar: duas requisições leem 99 e as duas passam (aula 12.1)" · "`INCR` e, separado, `EXPIRE`: o app cai no meio → chave sem validade → usuário bloqueado para sempre". Por fim, a alternativa (Redis 7 ou mais novo):

```
MULTI
INCR rl:42:202612161400
EXPIRE rl:42:202612161400 60 NX
EXEC
```

com "`NX` no `EXPIRE` = só põe validade se ainda não houver".

**NARRAÇÃO:**
Na aula, eu disse que o contador precisa de uma operação atômica. **Atômico** quer dizer que ninguém se intromete entre a leitura e a escrita.
No Redis, um jeito de fazer isso é um pequeno script na linguagem Lua, que roda inteiro dentro do Redis, sem ser interrompido.
O script da tela faz três coisas. Soma um no contador da chave, com o comando INCR. Se o resultado for um, quer dizer que o contador acabou de nascer, e ele recebe um prazo de validade, a duração da janela. E devolve o número.
O app chama o script com o comando EVAL, ou carrega o script uma vez e depois chama pelo identificador dele, com EVALSHA. Depois, compara o número com o limite. É **uma** ida e volta ao Redis por requisição.
Esse script evita dois erros.
O primeiro: ler o contador, somar no app e gravar. Duas requisições leem noventa e nove, e as duas passam.
O segundo: mandar o INCR e, num comando separado, o prazo de validade. Se o app cair entre os dois, a chave fica sem validade, e o usuário fica bloqueado para sempre.
No Redis sete ou mais novo, há outra forma correta: mandar o INCR e o EXPIRE com a opção NX, que só põe validade se ainda não houver, juntos num bloco MULTI e EXEC. O Redis executa o bloco sem intromissão.

#### A4 — A chave certa: IP, cabeçalho de proxy e conta-alvo

**TELA:** quatro cartões, um por vez. "**CGNAT**": um IP público com centenas de celulares atrás → "IP com teto **alto**, defesa grossa · limite principal por usuário ou chave de API". "**`X-Forwarded-For`**": a lista `X-Forwarded-For: 6.6.6.6, 203.0.113.9, 10.0.0.5`; o primeiro valor, à esquerda, ganha ✗ "o robô forja" (P14); uma seta lê da **direita para a esquerda**, pula os IPs dos seus proxies (`10.0.0.5`) e para no primeiro que não é seu (`203.0.113.9`) ✓; etiqueta: "use a configuração 'proxies de confiança' do servidor ou balanceador". "**IPv6**": um cliente com um bloco inteiro de endereços; limite por prefixo, "/64 é prática comum [não verificado: em 2026-12-15 não achamos guia oficial sobre o tamanho ideal; /64 aparece como base comum em discussões de operadores e documentação de fornecedor, e há quem use /48]". "**Login**": milhares de IPs mirando as mesmas contas; um medidor "por conta-alvo" (OWASP, "Blocking Brute Force Attacks" e "Credential Stuffing Prevention") → "algumas falhas → espera maior ou verificação extra · nunca bloqueio permanente (o atacante bloquearia a vítima)".

**NARRAÇÃO:**
Agora, a chave do limitador. Quatro cuidados.
Um: o **CGNAT**. Operadoras móveis põem muitos clientes atrás de um mesmo IP público. Um limite baixo por IP bloqueia gente legítima. Então use o IP com teto **alto**, só como defesa grossa, e o limite principal por usuário ou por chave de API, depois do login.
Dois: o cabeçalho **X-Forwarded-For**. Cada proxy no caminho **acrescenta**, à direita, o IP de quem falou com ele. Mas o cliente pode escrever o que quiser à esquerda.
Então leia da **direita para a esquerda**. Pule os IPs dos seus próprios proxies, que você sabe quantos são, e use o primeiro que não é seu. O primeiro valor da lista, à esquerda, é exatamente o que o robô forja.
Muitos servidores e balanceadores fazem isso por configuração, com uma lista de proxies de confiança. Use essa configuração, em vez de ler o cabeçalho à mão.
Três: o **IPv6**. Um mesmo cliente costuma receber um bloco inteiro de endereços. Limitar pelo endereço exato deixa o robô trocar de IP à vontade. Limitar pelo prefixo do bloco é prática comum, mas o tamanho ideal varia de rede para rede.
Quatro: o **login**. Conte também por **conta-alvo**, como recomenda a OWASP, a fundação de segurança de aplicações. Quem testa senhas espalha as tentativas por milhares de IPs, mas mira as mesmas contas.
Depois de algumas falhas numa conta, aumente a espera ou peça uma verificação extra. Mas não bloqueie a conta para sempre. Senão, o atacante bloqueia a vítima de propósito.

#### A5 — Medir antes de limitar, e provar depois

**TELA:** primeiro, "medir": um log de acesso (aula 7.6 §3) vira um histograma de "requisições por usuário por minuto", com três marcas: "média · p99 (aula 6.2) · maior uso legítimo". Uma linha de limite aparece **acima** do maior uso legítimo, "× 2 de folga"; uma segunda linha, bem mais baixa, "login". Depois, "provar", três testes num checklist, cada um acendendo ✓: "**o 429**: `limite + 5` chamadas → exatamente `limite` passam · 5 com `429` · cada uma com `Retry-After` > 0" · "**o total entre instâncias**: 2 instâncias, o mesmo Redis, chamadas alternadas e parte **em paralelo** → total aceito = limite, não o dobro" · "**a queda**: Redis derrubado → rota comum deixa passar · login recusa".

**NARRAÇÃO:**
Por último: na aula, eu disse que o limite se mede, não se chuta. Como?
Medir: do log de acesso, conte as requisições por usuário por minuto e olhe a distribuição. A média, o p99, e o maior valor entre usuários legítimos. O limite fica **acima** do maior uso legítimo, com folga, por exemplo o dobro. E o limite do login fica bem abaixo disso.
E depois de pôr o limite, prove que ele funciona, com três testes.
O primeiro prova o quatrocentos e vinte e nove. Faça o limite mais cinco chamadas seguidas. Confira que exatamente o limite passou, que as cinco restantes vieram com quatrocentos e vinte e nove, e que cada uma trouxe um Retry-After maior que zero.
O segundo prova o total entre instâncias. Suba duas instâncias apontando para o mesmo Redis e alterne as chamadas entre elas. O total aceito tem de ser o limite, não o dobro. E mande parte das chamadas **em paralelo**: é assim que um contador que não é atômico aparece.
O terceiro prova a queda. Derrube o Redis no teste e confira que a rota comum deixa passar e o login recusa, como você decidiu.

### 8. Com a IA (≈ 1 min 35 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code, o exemplo do curso, com a etiqueta "qualquer assistente serve". O pedido, em texto: "Preciso de um rate limiter para a minha API: 100 requisições por minuto por usuário. Onde ele fica, que algoritmo usar e o que responder quando o limite estoura?" A resposta da IA, curta: "no gateway ou no balanceador, antes do trabalho caro · chave: o usuário; sem login, o IP · balde de fichas: aceita rajada, mantém a média · ao estourar: 403 Forbidden". Ao lado, o cartão "confira": "fica na entrada? ✓" · "limita por chave, com cuidado no IP? ✓" · "403? ✗ é 429, com `Retry-After`".

**NARRAÇÃO:**
Agora, a aula inteira feita com uma IA. O exemplo do curso é o Claude Code, mas qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Peça onde o limitador fica, que algoritmo usar e o que responder quando o limite estoura.
Ela devolve: no gateway, antes do trabalho caro; por usuário, e por IP quando não há login; balde de fichas, que aceita rajada e mantém a média. E, ao estourar, quatrocentos e três.
Confira com a aula. O lugar, a chave e o algoritmo estão certos. A resposta não: quatrocentos e três diz "proibido", não "espere". O certo é **quatrocentos e vinte e nove**, com o Retry-After dizendo quanto esperar.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. O pedido: "Agora escreva, em Python com Redis, o limitador atrás de três instâncias, e o cliente que chama a API." A resposta da IA aparece, e quatro trechos ganham marca de falha (P14), um por vez, cada um com a correção ao lado: "contador num dicionário na memória do processo" → "contador compartilhado e atômico no Redis (A3)" · "`INCR` e, num comando separado, `EXPIRE`" → "script Lua, ou `MULTI`/`EXEC` com `EXPIRE … NX` (A3)" · "IP = primeiro valor do `X-Forwarded-For`" → "IP do proxy de confiança, lido da direita (A4)" · "cliente repete na hora, sem espera" → "espera crescente com aleatoriedade, respeitando o `Retry-After`".

**NARRAÇÃO:**
Agora, o aprofundado. Peça o limitador atrás de três instâncias e o cliente que chama a API. Revise com as partes do Aprofundando. Quatro erros típicos aparecem nesse nível.
Ela costuma guardar o contador num dicionário na memória do processo. Passa no teste com uma instância e falha com três.
Quando usa o Redis, ela costuma mandar o INCR e, separado, o prazo de validade. Se o app cair entre os dois, a chave fica sem validade, e o usuário fica bloqueado para sempre. Use o script da parte A3.
Ela costuma ler o IP do primeiro valor do X-Forwarded-For, que o cliente escreve: o robô troca de "IP" a cada chamada. Pela parte A4, leia da direita, ou use a configuração de proxies de confiança.
E, no cliente, costuma repetir na hora quando recebe quatrocentos e vinte e nove. Mil clientes repetindo juntos viram o próximo pico. Respeite o Retry-After, com espera crescente e um pouco de aleatoriedade.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o trilho de etapas completo, com as nove aulas do módulo como pontos acesos embaixo.

**NARRAÇÃO:**
Resumindo: limite por chave, na entrada; escolha o algoritmo pela rajada que você aceita; responda quatrocentos e vinte e nove com Retry-After; e guarde o contador num lugar compartilhado e atômico.
Com isso, você fechou os projetos de ponta a ponta. No próximo módulo, você registra as suas decisões e redesenha o seu próprio sistema.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Uma API de consulta de CEP recebe, de usuários legítimos, rajadas de 20 chamadas quando um formulário abre, e quase nada no resto do minuto. Uma janela fixa de 10 por segundo bloqueia essas pessoas. Que algoritmo você usa, e com que parâmetros? (→ §3, A1)
2. Por que três servidores com contadores na própria memória não respeitam um limite de 100 por minuto? (→ §4, A3)
3. Sua API recusou uma chamada por excesso. Que código e que cabeçalho ela deve devolver, e o que o cliente faz com eles? (→ §4, §8, A2; aula 7.4 §3)

<details><summary>Respostas</summary>

1. (§3, A1) Balde de fichas: um balde de pelo menos 20 fichas aceita a rajada do formulário, e a reposição (por exemplo, 1 ficha por segundo, valores de exemplo) garante a média baixa. A janela fixa olha só a contagem do período e ainda deixa passar o dobro na virada.
2. (§4, A3) Porque cada um conta só o que recebeu: o total pode chegar a 300. O contador precisa ser compartilhado e atualizado de forma atômica.
3. (§4, §8, A2) 429 com `Retry-After` (e, se possível, os cabeçalhos de limite). O cliente espera o tempo indicado, com espera crescente e um pouco de aleatoriedade se recusar de novo.
</details>

---

## Exercício (≈ 40 min, fora do vídeo): a capacidade do módulo no seu projeto-espinha

Este é o fechamento do módulo 15: o seu projeto-espinha (ou a loja do aluno, o projeto padrão) ganha um **limitador de taxa medido**.

1. **Meça antes de limitar.** Durante um dia de uso (ou num teste de carga), registre as requisições por usuário por minuto. Anote a média, o maior valor e o fator de pico.
2. **Escolha a chave e o algoritmo.** Por usuário logado, por IP no login. Janela deslizante aproximada ou balde de fichas? Justifique pela rajada que um usuário legítimo faz.
3. **Fixe o número pelos dados:** um limite acima do maior uso legítimo medido, e um limite bem mais baixo no login.
4. **Implemente com a IA que você usa** (no piloto, o Claude Code): contador compartilhado e atômico, resposta 429 com `Retry-After` e os cabeçalhos de limite. Antes de aceitar o código, explique cada linha e preveja o que acontece com 3 instâncias.
5. **Decida a queda:** o que acontece em cada rota se o contador ficar indisponível? Escreva a decisão em três linhas, com o que você abre mão.
6. **Prove:** um teste que dispara acima do limite e confere 429 e `Retry-After`; e um teste com duas instâncias que confere que o limite vale para o total.

## Frase-resumo

> **Limite por chave na entrada, escolha o algoritmo pela rajada que você aceita, responda 429 com Retry-After e guarde o contador num lugar compartilhado e atômico.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Rate limiter (limitador de taxa) | o que recusa requisições acima de um limite por período |
| Chave do limite | a quem o limite se aplica: usuário, chave de API ou IP |
| Janela fixa | contador por período fixo; deixa passar o dobro na virada |
| Janela deslizante | limite sobre os últimos N segundos; a versão aproximada usa dois contadores |
| Balde de fichas (*token bucket*) | fichas que se repõem a uma taxa; permite rajadas até o tamanho do balde |
| 429 Too Many Requests | o código que diz "requisições demais, espere" |
| `Retry-After` | cabeçalho que diz em quantos segundos tentar de novo |
| Operação atômica | ler e alterar numa vez só, sem que outra requisição se intrometa; no Redis, `INCR` + `EXPIRE` juntos num script Lua (ou, no Redis 7+, `INCR` e `EXPIRE … NX` dentro de `MULTI`/`EXEC`), senão a chave pode ficar sem TTL (A3) |
| Descarte de carga (*load shedding*) | recusar primeiro o que não é crítico quando falta capacidade |
| CGNAT | quando a operadora põe muitos clientes atrás de um mesmo endereço IP público |
| Limite por conta-alvo | no login, contar as tentativas por conta atacada, não só por IP de origem |
| Limitador de concorrência | limita quantas requisições de um cliente rodam **ao mesmo tempo**, não quantas por período |
| Falhar aberto × falhar fechado | se o limitador cai: deixar passar (aberto) ou recusar (fechado); decide-se por rota |
| `x-ratelimit-*` | cabeçalhos de limite da API do GitHub: `limit`, `remaining`, `used`, `reset` (horário em que zera) e `resource` |
