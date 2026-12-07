# Aula 15.8 — Projeto: rate limiter

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~5,1 min de narração (≈ 896 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno protege um serviço de abuso e de picos: escolhe entre janela fixa, janela deslizante e balde de fichas, responde 429 com `Retry-After` e os cabeçalhos de limite, guarda o contador num lugar compartilhado e atômico, escolhe a chave com cuidado (IP atrás de CGNAT, IP do proxy de confiança, conta-alvo no login), decide o que fazer quando o limitador cai e mede o limite no próprio projeto. |
| Pré-requisito | Aula 15.1 · 1.6 (429) · 6.5 (balanceador) · 7.4 (retry com backoff) · 14.5 (gateway) |
| Fontes (internas, não narradas) | Lacuna: o especialista só cita o limite no gateway (`E1:V17` [15:01–16:00]; `E1:V13` [23:30–24:30]); o núcleo vem de fonte substituta: RFC 6585 §4 (429 Too Many Requests) · RFC 9110 §10.2.3 (`Retry-After`) · rascunho IETF "RateLimit header fields for HTTP" (httpapi) · docs da API REST do GitHub, "Rate limits for the REST API" (5.000/h autenticado, 60/h sem autenticação, cabeçalhos `x-ratelimit-*`, resposta 403 ou 429 ao estourar) · blog público do Stripe, "Scaling your API with rate limiters" (2017: balde de fichas, limitador de concorrência, descarte de carga que reserva capacidade para o tráfego crítico) · blog público da Cloudflare sobre limite de taxa em escala (2017: janela deslizante aproximada com dois contadores) · docs do Redis (`INCR`, `EXPIRE`, scripts atômicos) · "Da prática" com fonte pública, marcado como tal · revisão 2026-12-05: OWASP, "Credential Stuffing Prevention" e "Blocking Brute Force Attacks" (limite por conta-alvo); RFC 7239 e docs de proxies sobre `X-Forwarded-For` (só confiar no proxy próprio); CGNAT como fato de rede móvel |
| Aplicação de referência | limite da API REST do GitHub (real) e o caso próprio: o limite da API do projeto-espinha, medido (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) |
| Produção (vídeo) | não produzida |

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

### 7. Com a IA (≈ 35 s)

**TELA:** uma janela de chat genérica, sem marca, devolve um limitador. Três pontos ganham marca de falha (P14), um por vez: "contador num dicionário na memória do processo" · "IP lido do `X-Forwarded-For`" · "cliente repete na hora, sem espera". Ao lado, as correções: "contador compartilhado e atômico" · "IP do proxy de confiança" · "espera crescente com aleatoriedade, respeitando o `Retry-After`".

**NARRAÇÃO:**
Peça à IA que você usa o limitador e o cliente que chama a API, e revise três pontos.
Ela costuma guardar o contador num dicionário na memória do processo. Passa no teste com uma instância e falha com três.
Ela costuma ler o IP de um cabeçalho que o cliente escreve: o robô troca de "IP" a cada chamada.
E, no cliente, costuma repetir na hora quando recebe quatrocentos e vinte e nove. Mil clientes repetindo juntos viram o próximo pico. Respeite o Retry-After, com espera crescente e um pouco de aleatoriedade.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o trilho de etapas completo, com as nove aulas do módulo como pontos acesos embaixo.

**NARRAÇÃO:**
Resumindo: limite por chave, na entrada; escolha o algoritmo pela rajada que você aceita; responda quatrocentos e vinte e nove com Retry-After; e guarde o contador num lugar compartilhado e atômico.
Com isso, você fechou os projetos de ponta a ponta. No próximo módulo, você registra as suas decisões e redesenha o seu próprio sistema.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Uma API de consulta de CEP recebe, de usuários legítimos, rajadas de 20 chamadas quando um formulário abre, e quase nada no resto do minuto. Uma janela fixa de 10 por segundo bloqueia essas pessoas. Que algoritmo você usa, e com que parâmetros?
2. Por que três servidores com contadores na própria memória não respeitam um limite de 100 por minuto?
3. Sua API recusou uma chamada por excesso. Que código e que cabeçalho ela deve devolver, e o que o cliente faz com eles?

<details><summary>Respostas</summary>

1. Balde de fichas: um balde de pelo menos 20 fichas aceita a rajada do formulário, e a reposição (por exemplo, 1 ficha por segundo, valores de exemplo) garante a média baixa. A janela fixa olha só a contagem do período e ainda deixa passar o dobro na virada.
2. Porque cada um conta só o que recebeu: o total pode chegar a 300. O contador precisa ser compartilhado e atualizado de forma atômica.
3. 429 com `Retry-After` (e, se possível, os cabeçalhos de limite). O cliente espera o tempo indicado, com espera crescente e um pouco de aleatoriedade se recusar de novo.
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
| Operação atômica | ler e alterar numa vez só, sem que outra requisição se intrometa; no Redis, `INCR` + `EXPIRE` juntos num script Lua (ou `SET NX EX` e depois `INCR`), senão a chave pode ficar sem TTL |
| Descarte de carga (*load shedding*) | recusar primeiro o que não é crítico quando falta capacidade |
| CGNAT | quando a operadora põe muitos clientes atrás de um mesmo endereço IP público |
| Limite por conta-alvo | no login, contar as tentativas por conta atacada, não só por IP de origem |
