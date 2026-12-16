# Aula 6.5 — Balanceador de carga e serviços sem estado

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~10,2 min de narração (≈ 1.788 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação; por bloco: básico, Da prática e fechamento 804 · Aprofundando 708 · Com a IA 276 |
| Objetivo | Ao final, o aluno distribui carga com um balanceador, escolhe o algoritmo pelo tipo de pedido (cinco algoritmos no mesmo molde) e explica por que guardar estado no servidor atrapalha: serviço sem estado é o alvo; afinidade de sessão é ponte para sistema legado, com as falhas conhecidas; com conexões longas, prefere menos conexões, recicla as conexões antigas e manda sinal de vida dentro do tempo ocioso do balanceador; escreve a checagem de saúde sem depender do banco. |
| Pré-requisito | Aula 6.4 · Aula 1.5 (IP, TCP) · Aula 3.1 (onde mora o estado) · Aula 4.3 (sessão e token) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V13` (vídeo inteiro: tipos de balanceador, camadas 4 e 7 [12:30–24:31], os algoritmos na prática [25:00–35:30]) · `E1:V32` [10:01–11:31] (IP público só no balanceador, servidores na rede privada) · `E1:V48` [04:31] · S3 L05; insight I2-46 (montar um balanceador com as próprias mãos) · docs do nginx (módulo upstream: `least_conn`, `ip_hash`, `hash`; `least_time` e `sticky` só no NGINX Plus) · docs do HAProxy (algoritmos `roundrobin`, `leastconn`, `source`) · E1, vídeo `E1:V13` [17:00], [30:31] (`least_conn` e conexões longas) · docs do nginx (`proxy_read_timeout`, padrão 60 s) e dos balanceadores gerenciados de nuvem (tempo ocioso padrão de 60 s) · Google SRE workbook e docs do Kubernetes (checagem de prontidão × de vida; checagem profunda derruba todas as cópias) |
| Precisão (⚠ do mapa) | afinidade de sessão é ponte de legado, não solução: carga desigual, sessão perdida quando o nó cai, nó novo sem tráfego · o balanceador de camada 4 distribui **por conexão**, não por pedido (o navegador reaproveita a conexão) · o próprio balanceador é ponto único de falha (par com IP flutuante, ou serviço gerenciado) · TLS fica acima do TCP, e WebSocket também passa por balanceador de camada 7 |
| Aplicação de referência | qualquer app grande com várias instâncias, real; o clone com três cópias da API atrás de um balanceador (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro para a seção que ensina. Banco completo (16 perguntas com gabarito, mapa do assunto e objetivos) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 16 perguntas; "Para aprofundar" com A1 (tempo para tirar um servidor: intervalo × falhas; checagem passiva do nginx aberto), A2 (ler a configuração do nginx e do HAProxy, que o exercício pede) e A3 (checagem rasa × profunda; vivo × pronto); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** três peças **Servidor (API)** iguais, lado a lado. Pontos de dado chegam do **Cliente** e param na frente delas, com um ponto de interrogação: "para qual?".

**NARRAÇÃO:**
Na aula passada, o servidor virou três. Agora cada pedido que chega precisa de uma resposta para uma pergunta simples: vai para qual dos três?
Quem responde é o balanceador. E a resposta muda conforme o tipo de pedido.

### 2. O que o balanceador faz (≈ 1 min)

**TELA:** a peça **Balanceador** (garfo de setas) entra entre o Cliente e os três Servidores. Uma linha vertical separa "internet" de "rede privada": só o Balanceador fica do lado da internet, com o rótulo "endereço público". Um dos Servidores para de responder; o Balanceador manda um pequeno ponto de "você está aí?" (checagem de saúde), não recebe resposta e risca aquele servidor da lista. Depois, dois rótulos: "camada 7: lê o pedido HTTP" (com setas "/pedidos" e "/pagamentos" indo para grupos diferentes) e "camada 4: só vê conexões".

**NARRAÇÃO:**
O **balanceador de carga** recebe todos os pedidos e distribui entre as cópias.
Ele é o único endereço público. Os servidores ficam numa rede privada, fora do alcance direto da internet.
E ele faz uma **checagem de saúde**: pergunta a cada servidor, de tempos em tempos, se ele está vivo. Quem não responde sai da lista até voltar.
Existem dois tipos principais. O de **camada sete** lê o pedido HTTP: pode mandar o que é de pedidos para um grupo e o que é de pagamento para outro. É o padrão para aplicações web.
O de **camada quatro** não lê o pedido, só vê conexões. Ele é mais leve, mas distribui **por conexão**, não por pedido. Como o navegador reaproveita a mesma conexão para vários pedidos, todos eles podem cair no mesmo servidor.

### 3. Cinco algoritmos, um molde (≈ 1 min 40 s)

**TELA:** padrão "mesmo molde, N variantes" (P3): um Balanceador e três Servidores fixos no quadro; só o caminho dos pontos e o rótulo do algoritmo mudam.
1. "Rodízio": os pontos vão 1, 2, 3, 1, 2, 3.
2. "Rodízio com peso": o Servidor 1, maior, com peso 3, recebe três pontos a cada cinco.
3. "Menos conexões": cada Servidor mostra um contador de pedidos em andamento; o ponto novo vai para o menor contador. No Servidor 2, um ponto grande ("relatório") demora; os próximos desviam dele.
4. "Menor tempo de resposta": cada Servidor mostra um tempo, "150 ms", "250 ms", "600 ms" (valores de exemplo); o mais rápido recebe mais.
5. "Afinidade": pontos coloridos; o ponto azul sempre vai para o Servidor 3, o amarelo sempre para o 1 (P8).

**NARRAÇÃO:**
O balanceador escolhe o servidor com um **algoritmo**. Os cinco mais comuns cabem no mesmo desenho.
Primeiro, o **rodízio**: um para cada, em ordem. É o padrão de quase todo balanceador e funciona bem quando os pedidos custam parecido.
Segundo, o **rodízio com peso**: a máquina maior recebe mais. É o que permite manter o servidor grande da aula passada ao lado de cópias menores.
Terceiro, **menos conexões**: o pedido vai para quem tem menos pedidos em andamento. Quando um servidor pega um relatório demorado, os próximos pedidos desviam dele.
Quarto, **menor tempo de resposta**: vai mais para quem está respondendo mais rápido. Isso protege o servidor que está doente. Nem todo balanceador oferece esse; em alguns, só na versão paga.
Quinto, a **afinidade de sessão**: o mesmo usuário cai sempre no mesmo servidor. A gente volta a ela daqui a pouco, porque ela esconde um problema.
A regra para escolher: pedidos de custo parecido, rodízio. Custo muito desigual, menos conexões, ou tire o trabalho demorado da requisição e coloque numa fila, como na aula seis ponto oito.

### 4. Por que estado no servidor atrapalha (≈ 1 min)

**TELA:** a Ana faz login e cai no Servidor 1, que guarda "sessão da Ana" na própria memória (um cartão dentro do tile). O pedido seguinte cai no Servidor 2, que mostra "quem é você?". Entra a afinidade: o pedido da Ana volta ao Servidor 1. Três ✗ na cor de alerta entram, um por vez: "carga desigual", "Servidor 1 cai: sessão perdida", "servidor novo: sem usuários". Por fim, o cartão "sessão da Ana" sai dos servidores e vai para uma peça **Cache** (ou **Banco de dados**) compartilhada; qualquer Servidor atende a Ana.

**NARRAÇÃO:**
Agora o motivo de a horizontal pedir **serviço sem estado**. Lembra da aula três ponto um: a sessão de login guardada na memória do servidor um. O próximo pedido cai no servidor dois, que não sabe quem você é.
A afinidade de sessão resolve isso amarrando você ao servidor um. Funciona, mas cobra três preços. A carga fica desigual, porque um usuário pesado fica preso numa máquina. Se o servidor um cai, todo mundo amarrado nele perde a sessão. E uma máquina nova demora a receber tráfego, porque os usuários antigos continuam presos às antigas.
Por isso a afinidade é uma **ponte para sistema legado**, para escalar enquanto você muda o código. O alvo é tirar o estado do servidor: a sessão vai para um cache ou para o banco, ou viaja num token assinado, como na aula quatro ponto três.
**Servidor sem estado é servidor trocável**: qualquer cópia atende qualquer pedido, e somar ou tirar cópias vira rotina.

### 5. Conexões longas (≈ 1 min)

**TELA:** os três Servidores atrás do Balanceador, cada um com fios compridos e permanentes até vários Clientes (rótulo "conexões abertas por horas: tempo real, notificações"). O Servidor 3 é trocado por um novo no deploy: os fios dele passam para o 1 e o 2, e o novo Servidor fica sem nenhum fio, apagado. Depois, um relógio sobre o Balanceador: "corta conexão parada após 60 s" (valores de exemplo); um fio sem tráfego há 60 s é cortado com um ✗ (P14) e o nome "corte silencioso". Por fim, um pequeno ponto "estou vivo" passa pelo fio a cada "25 s" e o fio não é mais cortado.

**NARRAÇÃO:**
Tudo isso supõe pedidos curtos. Mas alguns apps mantêm **conexões longas**: o chat, as notificações em tempo real, um painel que atualiza sozinho. A conexão abre uma vez e fica aberta por horas.
Aí o balanceador só decide no momento em que a conexão abre. Depois de um deploy, as conexões do servidor que saiu se reconectam nos que ficaram, e o servidor novo fica vazio, porque ninguém tem motivo para se reconectar. Para conexões longas, prefira **menos conexões** ao rodízio, e faça o servidor encerrar com calma, de tempos em tempos, as conexões muito antigas, para o cliente se reconectar e a carga se espalhar de novo.
E confira o **tempo ocioso** do balanceador: ele corta conexões paradas depois de um tempo, muitas vezes um minuto. Se o seu fluxo fica calado mais que isso, a conexão cai sem aviso. A solução é mandar um sinal de vida em intervalo menor que esse tempo.

### 6. O que você abre mão (≈ 25 s)

**TELA:** o Balanceador ganha o halo de alerta e o rótulo "ponto único de falha". Um segundo Balanceador aparece ao lado, ligado ao primeiro por um endereço compartilhado.

**NARRAÇÃO:**
Duas trocas. Tirar o estado do servidor acrescenta uma ida ao cache ou ao banco em cada pedido.
E o balanceador, que recebe tudo, virou ele mesmo um ponto único de falha. Na prática, usa-se um par com um endereço que passa de um para o outro, ou um balanceador gerenciado pela nuvem.

### 7. Da prática (≈ 30 s)

**TELA:** uma tela de terminal genérica com um arquivo de configuração curto: um bloco "servidores" com três endereços e uma linha "algoritmo: rodízio". A linha muda para "menos conexões" e os pontos no desenho ao lado mudam de caminho.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: monte um balanceador com as próprias mãos uma vez. Um nginx ou um HAProxy na frente de três cópias da sua API, na sua máquina. Recarregue a página, veja os pedidos girando, troque o algoritmo e veja o caminho mudar.
Meia hora disso ensina mais que muitos diagramas.

### 8. Aprofundando (≈ 4 min 5 s)

**TELA:** o título "Aprofundando" entra, com três cartões numerados: "A1 · quanto tempo para tirar um servidor", "A2 · ler a configuração do balanceador", "A3 · checagem rasa × profunda".

**NARRAÇÃO:**
Até aqui, o básico. Agora, os detalhes que decidem se o balanceador ajuda ou atrapalha.
Quanto tempo ele leva para tirar um servidor doente. Como ler a configuração dele. E o que a rota de saúde deve, e não deve, olhar.

#### A1 — Quanto tempo o balanceador leva para tirar um servidor

**TELA:** o **Balanceador** pergunta "vivo?" a um Servidor, num ritmo de relógio. Três ajustes aparecem como mostradores: "intervalo", "falhas seguidas para tirar (`fall`)", "acertos seguidos para devolver (`rise`)". O Servidor 2 cai: três perguntas seguidas voltam com ✗, e só na terceira ele sai da lista. Um cronômetro marca o intervalo entre a queda e a saída.

**NARRAÇÃO:**
A checagem de saúde não tira um servidor na primeira falha. Se tirasse, um tropeço de rede derrubaria cópias saudáveis.
Ela tem três ajustes. O **intervalo**: de quanto em quanto tempo ela pergunta. As **falhas seguidas para tirar**. E os **acertos seguidos para devolver**.
O tempo até o balanceador parar de mandar pedidos para um servidor morto é, mais ou menos, o intervalo vezes o número de falhas seguidas, mais o tempo-limite de cada pergunta.

**TELA:** a configuração padrão do HAProxy: `inter 2s · fall 3 · rise 2`. A conta: "2 s × 3 ≈ 6 s para tirar". Um contador de pedidos perdidos (valores de exemplo): "300/s × 6 s ≈ 1.800 pedidos que falham ou precisam ser tentados de novo".

**NARRAÇÃO:**
No HAProxy, o padrão é perguntar a cada dois segundos, tirar depois de três falhas e devolver depois de dois acertos. Dá uns seis segundos para tirar.
E, nesse tempo, o servidor morto continua recebendo a parte dele dos pedidos. Se ele recebia trezentos por segundo, são uns mil e oitocentos pedidos que falham, ou que precisam ser tentados de novo.

**TELA:** um cartão "nginx de código aberto: checagem **passiva** (a ativa é do NGINX Plus)". O nginx observa pedidos de verdade; um falha, e o servidor fica fora por "10 s" (`max_fails=1`, `fail_timeout=10s`). Depois, um pedido que falha no Servidor 2 é reenviado sozinho ao Servidor 3 (`proxy_next_upstream`). Dois rótulos: "leitura: ótimo" com ✓ e "pagamento tentado duas vezes" com ✗ na cor de alerta.

**NARRAÇÃO:**
O nginx de código aberto não faz checagem ativa. Ela é da versão paga, o NGINX Plus.
Ele faz uma **checagem passiva**: observa os pedidos de verdade. Com o padrão, uma única falha tira o servidor por dez segundos. Depois, ele volta a ser tentado.
Por padrão, o nginx também tenta o próximo servidor quando um pedido falha por erro de conexão ou tempo esgotado. Assim, o usuário muitas vezes nem vê a falha.
Isso é bom para uma leitura. E é perigoso para um pedido que muda algo, como um pagamento tentado duas vezes. O assunto volta na aula de idempotência.

**TELA:** três contêineres da API. Um é parado (`docker stop api2`). Um disparador de pedidos roda sem parar; ao lado, uma coluna "quem atendeu" mostra "api2" sumindo depois de alguns segundos, e um cronômetro marca esse tempo.

**NARRAÇÃO:**
Para medir no exercício: derrube uma cópia, parando o contêiner dela. Dispare pedidos sem parar. E anote quantos segundos passam até nenhum pedido ir mais para ela.

#### A2 — Ler a configuração do balanceador

**TELA:** um nginx na frente de três cópias da API:

```
upstream api {
    least_conn;                  # algoritmo; sem esta linha, é rodízio
    server api1:8000 weight=3;   # peso 3: recebe mais
    server api2:8000;            # peso 1 (o padrão)
    server api3:8000;
}
server {
    listen 80;
    location / {
        proxy_pass http://api;   # manda para o grupo "api"
    }
}
```

Cada parte se acende quando a narração fala dela, com um rótulo: "grupo", "algoritmo", "peso", "para onde vai".

**NARRAÇÃO:**
Na tela, um nginx na frente de três cópias da API. Toda configuração de balanceador tem as mesmas partes.
O **grupo** de servidores: no nginx, o bloco `upstream`, aqui com o nome "api".
O **algoritmo**: uma linha só. Aqui, `least_conn`, menos conexões. Se a linha não existir, é rodízio.
O **peso** de cada servidor. O primeiro tem peso três e recebe mais. Os outros têm o peso padrão, um.
E, embaixo, a linha `proxy_pass` manda os pedidos para o grupo "api".

**TELA:** o mesmo, no HAProxy:

```
backend api
    balance leastconn            # roundrobin é o padrão
    option httpchk GET /saude    # checagem ativa por HTTP
    server a1 api1:8000 check weight 3
    server a2 api2:8000 check
    server a3 api3:8000 check
```

A palavra `check` se acende nas três linhas de servidor.

**NARRAÇÃO:**
O mesmo, no HAProxy. O grupo se chama `backend`. O algoritmo é a linha `balance`; sem ela, também é rodízio. O peso vem no fim da linha do servidor.
E uma palavra a mais: `check`. É ela que liga a checagem ativa naquele servidor. A linha `httpchk` diz qual rota ela pergunta.

**TELA:** uma resposta HTTP com o cabeçalho `X-Servidor: api2` destacado. Ao lado, a linha do nginx: `add_header X-Upstream $upstream_addr;`. Depois, um navegador com uma única conexão aberta ao nginx: pedidos seguidos dentro dela vão para api1, api3, api2, com o rótulo "camada 7: escolhe a cada pedido".

**NARRAÇÃO:**
Para ver qual cópia atendeu cada pedido, faça a API devolver um cabeçalho com o nome da máquina. Ou peça ao próprio nginx para devolver o endereço que ele escolheu, com a linha da tela.
E repare: o nginx com `proxy_pass` é um balanceador de **camada sete**. Ele escolhe o servidor **a cada pedido**, mesmo que o navegador reaproveite a conexão. O efeito de "tudo cai no mesmo servidor", que você viu no começo da aula, é do balanceador de camada quatro.

#### A3 — Checagem rasa × checagem profunda

**TELA:** duas perguntas em dois cartões. "Você está vivo?" → "não → reinicie" · Kubernetes: *liveness probe*. "Você está pronto para receber tráfego?" → "não → saia da lista, sem reiniciar" · Kubernetes: *readiness probe*.

**NARRAÇÃO:**
Existem duas perguntas diferentes que se faz a um servidor. E elas pedem rotas diferentes.
A primeira: "você está vivo?". Ou seja, o processo responde? Se não responde, o certo é reiniciá-lo. No Kubernetes, isso se chama *liveness probe*: falhou, o contêiner é reiniciado.
A segunda: "você está pronto para receber tráfego?". O processo terminou de iniciar e consegue atender? No Kubernetes, é a *readiness probe*: falhou, a cópia sai da lista de quem recebe pedidos, sem reiniciar.

**TELA:** três Servidores, cada um com uma rota de saúde ligada ao **Banco de dados**. O banco fica lento ("10 s", valor de exemplo). As três checagens falham juntas, e o **Balanceador** tira as três de uma vez: a tela inteira fica na cor de alerta, rótulo "problema parcial → queda total". Depois, a versão certa: rota de saúde "rasa", olhando só o próprio processo; o estado do banco vai para um painel e um alerta separados.

**NARRAÇÃO:**
A rota que decide o tráfego deve ser **rasa**: olha só o próprio processo. Ele iniciou, tem memória, não está travado.
Se ela consultar o banco ou um serviço de fora, vira uma checagem **profunda**. E aí, um banco lento por dez segundos faz **todas** as cópias falharem juntas. O balanceador tira todas de uma vez, e um problema parcial vira queda total.
Pior: um processo que reinicia por causa do banco não conserta o banco.
O estado do banco e dos serviços de fora é útil, mas vai para outro lugar: um painel e um alerta, ou uma rota de diagnóstico que nenhum balanceador usa para decidir tráfego.

### 9. Com a IA (≈ 1 min 35 s)

**TELA:** o título "Com a IA" entra com dois cartões: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". No canto, um lembrete fixo: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula de novo, desta vez feita com um assistente de IA. Aqui, o Claude Code; serve o que você usa.
A IA executa. Quem julga o que ela devolve é você.

#### IA1 — o básico com a IA

**TELA:** o terminal do Claude Code. O pedido aparece digitado:

```
> Vou pôr três cópias da minha API atrás de um balanceador. Alguns pedidos são
> relatórios de 30 s, o resto é rápido. Qual algoritmo uso? E o login, que guarda
> a sessão na memória do servidor?
```

A resposta entra (exemplo plausível, resumido):

```
O balanceador recebe os pedidos e distribui entre as cópias, e tira da lista
as que não respondem à checagem de saúde.
Algoritmo: rodízio, o padrão, que divide igualmente.
Login: ative a afinidade de sessão (sticky) e o problema desaparece.
```

O cartão "confira" marca: a primeira linha com ✓; a segunda com ✗ na cor de alerta, "custo desigual → menos conexões ou fila (§3)"; a terceira com ✗, "afinidade é ponte: carga desigual, sessão perdida, servidor novo vazio (§4)".

**NARRAÇÃO:**
Comece pelo básico. Descreva as cópias, o tipo de pedido e o login, e peça o algoritmo.
A primeira parte bate com a aula: distribuir e conferir a saúde.
O rodízio não serve aqui. Com relatórios de trinta segundos misturados a pedidos rápidos, o custo é desigual. A regra da aula é menos conexões, ou tirar o relatório da requisição.
E a afinidade não faz o problema desaparecer. Ela cobra três preços: carga desigual, sessão perdida quando o servidor cai, e o servidor novo sem usuários. É ponte. O alvo é tirar a sessão do servidor.

#### IA2 — aprofundando com a IA

**TELA:** um segundo pedido: "> Escreva a configuração do nginx (código aberto) para as três cópias e a rota de saúde da API." A resposta (trecho):

```
upstream api {
    least_conn;
    server api1:8000;  server api2:8000;  server api3:8000;
}
location / { proxy_pass http://api;  health_check interval=5; }

@app.get("/saude")
def saude():
    db.execute("SELECT 1"); pagamentos.ping()
    return {"ok": True}

sessoes = {}   # sessão do usuário, em memória
```

O cartão "confira" acende três itens, um de cada vez: `least_conn` e `proxy_pass` com ✓ ("A2"); `health_check` com ✗ na cor de alerta, "diretiva do NGINX Plus; o de código aberto só tem checagem passiva (A1)"; a rota `/saude` com ✗, "consulta o banco e o serviço de fora: banco lento → todas as cópias saem (A3)"; `sessoes = {}` com ✗, "estado escondido no servidor (§4)".

**NARRAÇÃO:**
Agora, o Aprofundando. Peça a configuração do nginx e a rota de saúde, e leia cada linha antes de rodar.
O grupo, o algoritmo e o `proxy_pass` estão certos.
A linha `health_check` não existe no nginx de código aberto. É da versão paga. O de código aberto só faz a checagem passiva, e a configuração nem carrega com essa linha.
A rota de saúde é o erro mais comum dela: consulta o banco e o serviço de pagamentos. Parece cuidadoso. Mas, se o banco fica lento por um instante, todas as cópias falham juntas, e o balanceador tira todas de uma vez. A checagem que decide o tráfego olha só o próprio processo.
E procure estado escondido: aqui, um dicionário de sessões em memória. Pode ser também arquivos enviados, ou um contador.
A IA escreveu a configuração em segundos. Quem achou o que derrubaria tudo foi você.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o balanceador distribui, confere a saúde e escolhe pelo algoritmo certo para o tipo de pedido. E a horizontal só funciona de verdade com servidor sem estado.
Na próxima aula: cache.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Sua API tem rotas rápidas e um relatório que demora vários segundos. Por que o rodízio simples pode ir mal, e o que fazer? (→ §3)
2. O app de chat roda em três cópias com conexões longas. Depois de um deploy que trocou a cópia 3, ela ficou quase sem usuários, enquanto as cópias 1 e 2 estão sobrecarregadas. Por que isso acontece, e o que você muda? (→ §5)
3. Você trocou o balanceador para camada 4 e, no navegador, todos os seus pedidos caem no mesmo servidor. Por quê? (→ §2)

<details><summary>Respostas</summary>

1. Porque o rodízio não olha o custo do pedido: os relatórios lentos se acumulam num servidor e os pedidos rápidos que caem ali esperam. Use menos conexões ou tire o relatório da requisição, numa fila com worker (ver §3).
2. Porque o balanceador só decide quando a conexão abre: as conexões da cópia que saiu se reconectaram nas que ficaram, e ninguém tem motivo para se reconectar na nova. Use menos conexões em vez de rodízio e faça o servidor encerrar com calma, de tempos em tempos, as conexões mais antigas, para a carga se espalhar de novo. (É o mesmo efeito que a afinidade de sessão causa: servidor novo sem usuários; ver §5 e §4.)
3. Porque o balanceador de camada 4 distribui por conexão, e o navegador reaproveita a mesma conexão para vários pedidos (ver §2).
</details>

---

## Exercício (≈ 25 min, fora do vídeo)

1. Com a sua IA: peça ao Claude Code, ou à IA que você usa, um arquivo de contêineres que suba três cópias da API do clone e um nginx (ou HAProxy) na frente. Antes de subir, explique você mesmo cada bloco da configuração do balanceador.
2. Faça a API responder qual cópia atendeu. Recarregue a página dez vezes com rodízio, depois com menos conexões. Anote a diferença.
3. Derrube uma cópia. Quanto tempo o balanceador leva para parar de mandar pedidos para ela?
4. Responda em uma linha: o login do clone guarda alguma coisa na memória do servidor? Se sim, para onde esse estado deveria ir?
5. Abra a rota de saúde do clone (ou a que a IA escreveu). Ela consulta o banco? Se o banco ficar lento por dez segundos, o que o balanceador faz com as três cópias?

## Frase-resumo

> **O balanceador distribui, confere a saúde e escolhe pelo algoritmo certo para o tipo de pedido. A horizontal só funciona de verdade com servidor sem estado.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Balanceador de carga | recebe os pedidos num endereço público e distribui entre as cópias na rede privada |
| Checagem de saúde (*health check*) | pergunta periódica a cada servidor; quem não responde sai da lista |
| Camada 7 | balanceador que lê o pedido HTTP e pode rotear por caminho, cabeçalho ou cookie |
| Camada 4 | balanceador que só vê conexões TCP ou UDP; distribui por conexão, não por pedido |
| Rodízio (*round robin*) | um pedido para cada servidor, em ordem |
| Rodízio com peso (*weighted round robin*) | servidores maiores recebem mais pedidos, pela proporção dos pesos |
| Menos conexões (*least connections*) | o pedido vai para quem tem menos pedidos em andamento |
| Menor tempo de resposta (*least time*) | o pedido vai mais para quem está respondendo mais rápido |
| Afinidade de sessão (*sticky session*) | o mesmo usuário sempre no mesmo servidor; ponte para sistema legado |
| Serviço sem estado (*stateless*) | o servidor não guarda nada só dele entre pedidos; qualquer cópia atende qualquer pedido |
| Conexão longa | conexão que fica aberta por minutos ou horas (tempo real, notificações); o balanceador só escolhe o servidor quando ela abre |
| Tempo ocioso (*idle timeout*) | quanto tempo o balanceador mantém uma conexão sem tráfego antes de cortá-la; o sinal de vida precisa vir antes disso |
| Checagem passiva | o balanceador não pergunta: observa os pedidos de verdade e tira o servidor que falhou (nginx aberto; A1) |
| Checagem rasa × profunda | rasa olha só o próprio processo; profunda consulta banco e serviços de fora e pode tirar todas as cópias de uma vez (A3) |
| Vivo × pronto (*liveness* × *readiness*) | "o processo responde?" (falhou: reinicia) × "pode receber tráfego?" (falhou: sai da lista, sem reiniciar) (A3) |
