# Banco de perguntas — Aula 1.2 — Sistema operacional, processos e threads

> Documentação do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção n do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

### Conceitos
- Sistema operacional: a ponte entre hardware e programas → §2
- Processo: programa em execução com memória própria e isolada → §2
- Thread: linha de execução que divide a memória do processo → §2
- Escalonador e troca de contexto (com custo) → §2
- Container = processo isolado, não máquina virtual (e o Docker no Mac/Windows roda numa máquina virtual Linux) → §2, A3
- Conexão de rede = arquivo aberto (descritor) → §3
- Pool de conexões; intermediário de conexões (PgBouncer) → §4, §5
- Instância única criada na partida × objeto global com estado por requisição → §7

### Números e contas
- Teto de arquivos abertos: comum 1.024 no Linux (256 no macOS) → §3, A2
- PostgreSQL: um processo por conexão, `max_connections` padrão 100, 3 reservadas ao administrador → §3, A1
- Conexões ocupadas = requisições por segundo × tempo que cada uma segura a conexão → §5
- Pico, folga e soma das cópias contra o teto que sobra → §5, A1
- Faixa de portas de origem no Linux: ~28 mil (32.768–60.999) → A4

### Como fazer
- `ulimit -n` e como ler a resposta → A2, Exercício
- Ver threads e memória de um programa no monitor de atividade / `top` → A2, Exercício
- `SHOW max_connections;` e `SELECT count(*) FROM pg_stat_activity;`, coluna `state` (`idle in transaction`) → A2
- Dimensionar o pool: pico × tempo, folga, somar cópias → §5, A1

### Julgamento
- Processo (isolamento) × thread (leveza): o que cai junto com o quê → §6
- Uma conexão por processo, não por cliente; pool pequeno → §7
- Pool cheio = fila e depois erro; pool grande demais também atrapalha (processos disputando núcleos) → A1
- Intermediário de conexões quando a soma das cópias aperta → §5
- Nunca segurar a transação aberta enquanto espera um serviço externo → §9, A2

### Crenças erradas
- "O limite de conexões é o número de portas" — refutada por: todas as conexões chegam na mesma porta do servidor; os limites reais são arquivos abertos, memória e processador → §3 (a versão verdadeira, do lado de quem conecta → A4)
- "Processador em 30% = servidor folgado" — refutada por: o erro "conexões demais" da abertura → §1, §3
- "Escalar o servidor sempre ajuda" — refutada por: 6 cópias × 20 = 120 > 100 → §5
- "Pool maior é sempre mais rápido" — refutada por: cada conexão do PostgreSQL é um processo disputando os núcleos → A1
- "Uma conexão por requisição é mais seguro" — refutada por: 100 usuários = 100 conexões, o cache cai antes do servidor → §7
- "Container é uma máquina virtual leve" — refutada por: é um processo isolado do mesmo sistema → §2, A3
- "Instância única (singleton) é sempre errado" — refutada por: a instância criada na partida sem estado por requisição é certa; o problema é o objeto global que todos alteram → §7

### Casos reais
- PostgreSQL: um processo por conexão, padrão de 100 conexões (documentação oficial) → §3
- Redis: feito para muitos pedidos dividirem a mesma conexão → §7
- PgBouncer como intermediário de conexões do PostgreSQL → §5

### Ligações
- Vem de: memória (cada thread reserva memória) → aula 1.1 §2
- Vai para: concorrência e paralelismo (1.3), cliente e servidor (1.4), conexões TCP e portas (1.5)
- Confunde-se com: processo × thread × container × máquina virtual → §2, A3; limite do servidor × limite de quem conecta → §3, A4

## Objetivos

Ao final, o aluno consegue:

- **O1** explicar o que fazem o sistema operacional, o processo, a thread e o escalonador, e por que a troca de contexto custa;
- **O2** diferenciar processo e thread e decidir qual usar pelo que pode cair junto;
- **O3** explicar por que conexões têm limite e refutar o mito das portas;
- **O4** calcular o tamanho de um pool (pico × tempo, folga) e conferir a soma de todas as cópias contra o teto do banco;
- **O5** encontrar os limites e as conexões reais (`ulimit -n`, monitor, `max_connections`, `pg_stat_activity`) e interpretar o que vê;
- **O6** decidir entre conexão por cliente, por processo, pool e intermediário, e criticar código que segura conexões;
- **O7** diferenciar container e máquina virtual.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique por que um servidor com 5.000 threads ativas pode ficar lento mesmo sem nenhuma consulta pesada.
- *Gabarito:* o escalonador reparte o processador em fatias e troca de thread o tempo todo; cada troca de contexto guarda o estado de uma e carrega o de outra. Com milhares de threads, uma fatia cada vez maior do tempo vai para as trocas, e cada thread ainda reserva memória.
- *Erro típico:* "mais threads = mais trabalho em paralelo = mais rápido". O número de núcleos não cresce com as threads.

**P2 · O2 · diferenciar · → §2, §6**
Qual a diferença entre um processo e uma thread no que acontece quando há um erro grave? Dê um exemplo de cada.
- *Gabarito:* processos têm memória isolada: o navegador trava e o editor continua. Threads dividem a memória do processo: um erro grave numa thread pode derrubar o processo inteiro, com as outras threads dele.
- *Erro típico:* "uma thread que cai só derruba ela mesma". Divide a memória, divide o destino.

**P3 · O2 · decidir · → §6**
Um serviço converte vídeos enviados pelos usuários usando uma biblioteca antiga que às vezes trava o programa. Você roda a conversão como thread do servidor da API ou em processos separados? O que você paga pela escolha?
- *Gabarito:* processos separados: quando a biblioteca travar, cai só aquele processo e a API continua atendendo. Paga-se mais memória e uma conversa mais cara entre a API e os conversores.
- *Erro típico:* "thread, porque é mais leve". A leveza não compensa derrubar a API a cada vídeo problemático.

**P4 · O3 · explicar · → §3**
Cite os três motivos pelos quais um servidor não aceita conexões infinitas, mesmo com o processador folgado.
- *Gabarito:* (1) cada conexão é um arquivo aberto, e o processo tem um teto de arquivos abertos; (2) servidores com uma thread por conexão gastam memória e trocas de contexto por conexão; (3) o banco tem o seu próprio teto (o PostgreSQL cria um processo por conexão, padrão de 100).
- *Erro típico:* "porque acabam as portas". As conexões chegam todas na mesma porta do servidor.

**P5 · O3 · refutar · → §3, A4**
Um colega diz: "nosso servidor nunca vai passar de 65 mil conexões, é o número de portas". Responda, e diga onde existe um limite parecido de verdade.
- *Gabarito:* no servidor, todas as conexões chegam na mesma porta; cada uma é identificada por endereço e porta de quem conectou, mais endereço e porta do servidor. O limite parecido existe do lado de quem conecta: um servidor que abre conexões para o mesmo destino tem só as portas de origem da faixa (~28 mil no Linux).
- *Erro típico:* concordar com o colega, ou negar que exista qualquer limite de portas. Os dois lados têm regras diferentes.

**P6 · O4 · calcular · → §5**
Uma API recebe 300 requisições por segundo, e cada uma segura a conexão com o banco por 20 ms. Quantas conexões estão ocupadas, em média?
- *Gabarito:* 300 × 0,02 s = 6 conexões ocupadas ao mesmo tempo, em média.
- *Erro típico:* responder 300 ("uma por requisição") ou esquecer de converter milissegundos em segundos (300 × 20 = 6.000).

**P7 · O4 · calcular · → §5, A1**
No pico de promoção, a API inteira recebe 1.200 requisições por segundo, divididas igualmente entre 5 cópias, e a consulta piora para 25 ms. Usando a regra prática de folga de 2×, qual o pool de cada cópia? Somando 12 conexões usadas por outras ferramentas, cabe num PostgreSQL com o padrão de `max_connections`?
- *Gabarito:* cada cópia recebe 1.200 ÷ 5 = 240 por segundo → 240 × 0,025 s = 6 ocupadas → com folga, pool de 12. Soma: 5 × 12 = 60, mais 12 das ferramentas = 72, abaixo de 97 (100 − 3 reservadas ao administrador): cabe.
- *Erro típico:* aplicar a carga total a cada cópia (pool de 60 em cada, 300 no total) e concluir que precisa de um banco maior. A carga se divide entre as cópias; os pools se somam.

**P8 · O4 · decidir · → §5, A1**
O banco aceita 100 conexões. A API roda em 8 cópias com pool de 15 cada, e as conexões estão estourando no pico. A conta pelo pico dá 4 conexões ocupadas por cópia. Quais são as duas saídas, e qual você tenta primeiro?
- *Gabarito:* 8 × 15 = 120 > 97. Primeiro: reduzir o pool pela conta (4 com folga ≈ 8; 8 × 8 = 64, cabe), que não custa nada. Se o número de cópias continuar crescendo, pôr um intermediário de conexões (PgBouncer) na frente do banco.
- *Erro típico:* "aumentar o `max_connections` para 200". Mais processos no banco disputando os mesmos núcleos; o pool estava grande demais, não o banco pequeno.

**P9 · O5 · achar · → A2**
Em que lugar (comando ou tela) você encontra: (a) o teto de arquivos abertos do terminal; (b) quantas threads o seu servidor está usando; (c) o teto de conexões do PostgreSQL; (d) quantas conexões estão abertas agora no PostgreSQL?
- *Gabarito:* (a) `ulimit -n`; (b) monitor de atividade, coluna Threads (ou `top`/`htop` no Linux; Gerenciador de Tarefas no Windows); (c) `SHOW max_connections;`; (d) `SELECT count(*) FROM pg_stat_activity;`.
- *Erro típico:* procurar o teto de conexões do banco no `ulimit -n`. Um é do sistema operacional, por processo; o outro é configuração do banco.

**P10 · O5 · interpretar · → A2, §9**
Você consulta `pg_stat_activity` no pico e vê: 92 conexões, das quais 9 `active`, 23 `idle` e 60 `idle in transaction`. O que esses números dizem, e onde você procura o problema no código?
- *Gabarito:* o banco está quase no teto, mas só 9 conexões trabalham. As 60 `idle in transaction` estão com transação aberta e ninguém usando: sintoma de código que abre a transação e fica esperando algo fora do banco (um serviço externo, como pagamento) antes de fechar. Procure transações que envolvem chamadas externas.
- *Erro típico:* "o banco está sobrecarregado, precisa de mais conexões". Ele está ocioso; as conexões estão presas.

**P11 · O6 · decidir · → §7**
Um painel de tempo real abre uma conexão nova com o cache para cada usuário que entra na página. Em dia de pico, o cache cai. Qual a correção, e por que ela não é "aumentar o cache"?
- *Gabarito:* inverter a conta: uma conexão por processo (aberta na partida) ou um pool pequeno, com todos os pedidos passando por ela. O cache aguenta muitos pedidos numa conexão; o que o derruba é o número de conexões, que crescia com os usuários.
- *Erro típico:* "cache maior". O problema é a quantidade de conexões, não a memória do cache.

**P12 · O6 · refutar · → §7**
Um colega diz: "instância única é um anti-padrão, então vamos abrir uma conexão nova em cada requisição, que é mais seguro". Responda.
- *Gabarito:* a instância única criada na partida e entregue a quem precisa é certa enquanto não guarda nada de uma requisição específica. O problema é o objeto global que qualquer parte do código acessa e altera. Conexão por requisição é o erro do cache que cai no pico.
- *Erro típico:* concordar porque "singleton é ruim". O nome confunde duas coisas diferentes.

**P13 · O6 · interpretar · → §9**
A IA gerou este fluxo de checkout: `abrir transação` → `reservar estoque` → `chamar o serviço de pagamento (até 3 s)` → `gravar pedido` → `fechar transação`. Com 50 checkouts por segundo no pico, quantas conexões ficam presas só esperando o pagamento? Qual a correção?
- *Gabarito:* 50 × 3 s = 150 conexões presas, acima do teto de 100. Correção: não segurar a transação durante a chamada externa: reservar e gravar em transações curtas, chamar o pagamento fora delas.
- *Erro típico:* "aumentar o tempo máximo de espera do pool". Só esconde o esgotamento; a conta continua 150.

**P14 · O7 · diferenciar · → §2, A3**
Qual a diferença entre um container e uma máquina virtual? Por que, no seu Mac, existe uma máquina virtual no caminho quando você usa o Docker?
- *Gabarito:* a máquina virtual simula um computador inteiro, com sistema operacional próprio; o container é um processo do sistema que já roda, isolado. Os containers do Docker usam o núcleo do Linux; no Mac (e no Windows), o Docker Desktop cria uma máquina virtual Linux e roda os containers dentro dela. Num servidor Linux, não há essa máquina virtual.
- *Erro típico:* "container é uma máquina virtual mais leve". Não simula um computador; compartilha o sistema operacional.

### Cobertura

| Objetivo | Perguntas |
|---|---|
| O1 | P1 |
| O2 | P2, P3 |
| O3 | P4, P5 |
| O4 | P6, P7, P8 |
| O5 | P9, P10 |
| O6 | P11, P12, P13 |
| O7 | P14 |

| Tipo | Perguntas |
|---|---|
| explicar | P1, P4 |
| calcular | P6, P7 |
| achar | P9 |
| diferenciar | P2, P14 |
| decidir | P3, P8, P11 |
| refutar | P5, P12 |
| interpretar | P10, P13 |

Teste da aula (no roteiro): Teste 1 ≈ P3 (decidir), Teste 2 ≈ P8 (decidir), Teste 3 ≈ P5 (refutar), mantidos e com ponteiros.

## Conferência nos dois sentidos

- P9 e P10 só existem porque A2 ensina onde olhar e como ler `state`; P7 e P8 dependem da folga e das conexões reservadas (A1); P5 e P14 de A4 e A3.
- Todo objetivo tem pergunta; todo item do mapa tem seção.
- Ponteiros para outras aulas: só aula 1.1 (anterior).

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa do assunto, 7 objetivos e 14 perguntas. Lacunas viraram leitura: A1 (média × pico × folga; 3 conexões reservadas; pool cheio vira fila; pool grande demais atrapalha), A2 (onde olhar: `ulimit -n`, monitor, `SHOW max_connections`, `pg_stat_activity` e `idle in transaction`), A3 (container × máquina virtual; Docker Desktop roda uma máquina virtual Linux), A4 (o limite de portas existe do lado de quem conecta). Narração sem mudança (962 palavras). Exercício aponta para A1 e A2.
- **Precisão:** a frase "um container não é uma máquina virtual" (§2) está certa para Linux; no Mac/Windows do aluno existe uma máquina virtual no caminho — agora explicado em A3, sem mexer na narração.
- **Lacunas que ficaram:** a regra de folga de 2× é prática, marcada como valor de exemplo (ajustar medindo). O valor 256 do `ulimit -n` no macOS é o comum, mas varia com a versão e a configuração.
- 2026-12-15 ("Aprofundando"): decisão do dono, sem leitura fora do vídeo e sem teto de 6 min. O "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo. Narração 962 → 1.776 palavras (~5,5 → ~10,1 min).
- 2026-12-15 — checagem de fatos: 3 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 (ordem nova e "Com a IA" como demonstração, decisão do dono): a aula segue Da prática → Aprofundando → Com a IA; o §9 "Com a IA" demonstra a aula com uma IA em duas partes, IA1 (o básico) e IA2 (aprofundando), com os erros típicos antigos mantidos no IA2 (ou no IA1, quando são do básico). As perguntas que apontam para §9 continuam valendo. Sem pergunta nova: o banco já tem uma pergunta de interpretar a saída da IA. Narração 1.776 → 1.947 palavras.
