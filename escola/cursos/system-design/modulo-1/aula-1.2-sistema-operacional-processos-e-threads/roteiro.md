# Aula 1.2 — Sistema operacional, processos e threads

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~11,1 min de narração (≈ 1.947 palavras a ~175 palavras/min), sem teto, mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe o que é um processo e o que é uma thread, e explica por que o número de conexões que um servidor ou um banco aceita tem limite; e dimensiona um pool pela conta (requisições por segundo × tempo de cada consulta), somando todas as cópias do servidor. |
| Pré-requisito | Aula 1.1 |
| Fontes (internas, não narradas) | S3 L03 (fase 1, tópicos 2 a 4; lacuna G5) · S3 insights I1-18, I1-21 · conhecimento consolidado de sistemas operacionais (processo, thread, escalonador, troca de contexto, descritores de arquivo) · documentação do PostgreSQL (um processo por conexão; `max_connections` padrão 100) · documentação do Linux (`ulimit -n`, limite flexível padrão comum de 1.024) · E1, vídeo `E1:V11` [33:31–35:01] (uma conexão com o Redis por requisição × uma conexão compartilhada pelo processo) · versão precisa: a instância única dona da raiz de composição, sem estado mutável por requisição, é certa; o acesso global é o problema (o vídeo chama de Singleton) · documentação do Redis (multiplexação de clientes) · documentação do PostgreSQL (`max_connections`, padrão 100) e do PgBouncer · lei de Little (L = λ × W) como conta do pool, sem o nome narrado · caixa de ferramentas #5 (instância compartilhada sem estado por requisição) · checagem de fatos 2026-12-15: padrão de arquivos abertos no Linux com systemd: `DefaultLimitNOFILE=` 1024:524288, https://www.freedesktop.org/software/systemd/man/latest/systemd-system.conf.html (lido 2026-12-15) · macOS: limite flexível 256 (`launchctl limit maxfiles`, conferido numa máquina com macOS em 2026-12-15) · PostgreSQL `max_connections` "typically 100", https://www.postgresql.org/docs/current/runtime-config-connection.html (lido 2026-12-15) |
| Aplicação de referência | servidor web local recebendo muitas conexões, simulado; o aluno mede no próprio computador · tela de tempo real que abre uma conexão com o cache por usuário, simulada (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. Banco completo (14 perguntas com gabarito, mapa do assunto e objetivos) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" trocado para "uma conexão por processo, não por cliente", com a regra da instância única; o container foi para a seção 2 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): seção nova "A conta do pool" (requisições × tempo por consulta; cada cópia do servidor traz o seu pool; intermediário de conexões); bloco novo "Com a IA" (conexão aberta por requisição, transação aberta durante chamada externa); teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (a conta do pool com pico, folga e conexões reservadas; onde olhar: `ulimit -n`, monitor, `max_connections`, `pg_stat_activity`; container × máquina virtual e o Docker no Mac/Windows; onde o limite de portas existe de verdade); teste com ponteiros; exercício aponta para A2; narração sem mudança (962 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** um painel de servidor. O indicador "processador" está tranquilo, em 30%. Mesmo assim, uma linha vermelha aparece no registro: "erro: conexões demais". Nota: "valores de exemplo".

**NARRAÇÃO:**
Um sistema roda bem com cem usuários. Começa a promoção, entram mil ao mesmo tempo, e o registro de erros mostra uma mensagem curiosa: "conexões demais".
Mas o processador nem estava no limite. Então quem impôs esse teto?
Para responder, você precisa conhecer quem manda na máquina: o sistema operacional.

### 2. O conceito: sistema operacional, processo e thread (≈ 1 min 10 s)

**TELA:** três camadas empilhadas. Embaixo, **Processador**, **Memória** e **Disco**. No meio, uma faixa larga: "sistema operacional". Em cima, três programas: navegador, servidor, banco. Depois, um programa vira uma caixa "processo" com a sua própria área de memória; dentro dela, três linhas finas, as "threads", usando a mesma área. Por fim, um relógio reparte o processador em fatias entre as threads.

**NARRAÇÃO:**
O **sistema operacional** é a ponte entre o hardware e os programas. Linux, Windows, macOS. Nenhum programa fala direto com o disco ou com a placa de rede: ele pede ao sistema operacional.
Quando você abre um programa, o sistema operacional cria um **processo**: o programa em execução, com uma área de memória só dele. Um processo não enxerga a memória do outro. Se o navegador trava, o editor de texto continua de pé.
Dentro de um processo existem uma ou mais **threads**. Uma thread é uma linha de execução: uma sequência de instruções sendo executada. As threads de um mesmo processo dividem a mesma memória. Isso deixa a conversa entre elas barata, mas também deixa uma atrapalhar a outra.
E quem decide quem usa o processador? O **escalonador**, uma parte do sistema operacional. Ele dá a cada thread uma fatia curta de tempo e troca para a próxima. Essa troca se chama **troca de contexto**, e ela tem custo: o processador guarda o estado de uma thread e carrega o estado de outra.
Aliás, um container, como os do Docker, não é uma máquina virtual: é um processo comum, que o sistema operacional isola para que ele pareça sozinho na máquina.

### 3. Por que as conexões têm limite (≈ 55 s)

**TELA:** conexões chegando a um servidor. Cada uma ocupa uma linha numa lista com teto: "arquivos abertos: limite 1.024 (valores de exemplo)". Em outro quadro, cada conexão ganha uma thread com um bloco de memória; a memória enche e o relógio do escalonador gira cada vez mais rápido. Por fim, a peça **Banco de dados** com cem caixinhas "processo" e um aviso: "máximo: 100 conexões (padrão do PostgreSQL)".

**NARRAÇÃO:**
Agora o erro do começo. Cada conexão aberta custa recursos, mesmo quando está parada.
Primeiro: para o sistema operacional, uma conexão de rede é um arquivo aberto, e cada processo tem um teto de arquivos abertos. Em muitas máquinas Linux, o padrão é mil e vinte e quatro. Dá para aumentar, mas o teto existe.
Segundo: muitos servidores usam uma thread por conexão. Cada thread reserva memória e disputa o processador com as outras. Com milhares delas, a máquina passa a gastar uma fatia cada vez maior do tempo só trocando de contexto.
Terceiro: o banco de dados. O PostgreSQL, por exemplo, cria um processo inteiro para cada conexão. Por isso ele vem configurado, por padrão, para aceitar no máximo cem.
E um mito comum: "o limite é o número de portas". Não é. Todas as conexões chegam na mesma porta do servidor. O que diferencia uma da outra é o endereço e a porta de quem conectou.

### 4. Exemplo real: um servidor no seu computador (≈ 30 s)

**TELA:** um terminal desenhado por nós. Linha 1: "servidor rodando na porta 8000". Um gráfico mostra conexões subindo de 10 para 5.000; junto sobem as curvas "threads" e "memória". Perto do fim, aparecem erros: "conexão recusada" e "arquivos abertos demais". Depois, um **pool de conexões**: dez conexões fixas com o Banco de dados, reaproveitadas por muitas requisições. Nota: "valores de exemplo".

**NARRAÇÃO:**
Dá para ver isso no seu próprio computador: um servidor web pequeno, rodando local, e uma ferramenta que abre conexões contra ele.
Conforme as conexões sobem, o monitor de atividade mostra mais threads, mais memória e, em algum momento, os primeiros erros. Não foi o código que ficou lento. É o custo de manter cada conexão viva.
Por isso servidores sérios usam um **pool de conexões**: um número fixo de conexões com o banco, reaproveitadas por todas as requisições, em vez de abrir uma nova a cada pedido.

### 5. A conta do pool (≈ 45 s)

**TELA:** uma conta em três linhas: "500 requisições/s × 0,01 s por consulta = ~5 conexões ocupadas". Depois o quadro cresce: quatro caixas Servidor (API), cada uma com um pool "20"; as setas convergem na peça **Banco de dados**, que mostra "4 × 20 = 80 de 100". Uma quinta e uma sexta caixa entram e o Banco de dados ganha um halo de alerta: "120 > 100". Nota: "valores de exemplo".

**NARRAÇÃO:**
Quantas conexões o pool precisa ter? Menos do que parece. Multiplique as requisições por segundo pelo tempo que cada uma segura a conexão. Quinhentas requisições por segundo, cada consulta levando dez milissegundos: em média, só umas cinco conexões estão ocupadas ao mesmo tempo.
E aqui está a armadilha clássica: cada cópia do servidor tem o seu próprio pool. Quatro cópias com vinte conexões cada são oitenta. Num pico, o sistema sobe para seis cópias, e o banco recebe cento e vinte pedidos de conexão com um teto de cem. Escalar o servidor derrubou o banco.
Quando isso aperta, entra um **intermediário de conexões** na frente do banco, que reparte poucas conexões reais entre todos. No PostgreSQL, o mais usado é o PgBouncer.

### 6. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Num prato, "processos: isolamento". No outro, "threads: leveza". Embaixo de cada prato, o que se paga: "mais memória, conversa cara" e "um erro derruba todos, dado compartilhado".

**NARRAÇÃO:**
Processo ou thread? Processos isolam: se um cai, os outros seguem. Mas custam mais memória, e fazer dois processos conversarem é mais caro.
Threads são leves e dividem a memória. Só que um erro grave numa thread pode derrubar o processo inteiro, e duas threads mexendo no mesmo dado ao mesmo tempo podem estragar esse dado.
Você troca isolamento por leveza. Não existe a escolha certa para todo caso.

### 7. Da prática (≈ 45 s)

**TELA:** à esquerda, cem pontos (usuários) chegam ao Servidor (API); de cada um sai uma linha nova até a peça **Cache**, que ganha um halo na cor de alerta: "100 usuários = 100 conexões". À direita, o mesmo desenho, mas o Servidor (API) tem uma única linha grossa até o Cache, rotulada "1 conexão do processo, criada na partida"; os cem pontos entram por ela. Embaixo, dois cartões: "uma instância criada na partida e passada a quem usa ✓" e "acesso global + estado de cada requisição guardado nela ✗". Nota: "valores de exemplo".

**NARRAÇÃO:**
Um erro clássico de quem trabalha com isso aparece em telas de tempo real. Cada usuário que abre a página faz o servidor abrir uma conexão nova com o cache. Cem usuários, cem conexões. Num dia de pico, o cache cai antes do servidor.
A correção é inverter a conta: **uma conexão por processo, não uma por cliente**. O processo abre a conexão na partida e todas as requisições passam por ela, ou por um pool pequeno. Ferramentas como o Redis foram feitas para muitos pedidos dividirem a mesma conexão.
Um cuidado de nome: isso é uma instância única, criada na partida e entregue a quem precisa. Ela é certa enquanto não guarda nada de uma requisição específica. O que dá problema é o objeto global, que qualquer parte do código acessa e altera.

### 8. Aprofundando (≈ 4 min 44 s)

**TELA:** a conta da seção 5 volta pequena no canto: "500 requisições/s × 0,01 s = ~5 conexões ocupadas". Uma etiqueta em tinta: "Aprofundando".

**NARRAÇÃO:**
Até aqui, o básico. Agora, quatro partes: a conta do pool por inteiro, onde olhar os números de verdade na sua máquina e no banco, o que é um container perto de uma máquina virtual, e onde o limite de portas existe de verdade.

#### A1 — A conta do pool por inteiro: média, pico e folga

**TELA:** a conta "requisições por segundo × tempo que cada uma segura a conexão" com a etiqueta "= ocupadas EM MÉDIA". Três ajustes entram, um por vez: "1 · use o pico" · "2 · dê folga" · "3 · some as cópias e compare com o teto que sobra".

**NARRAÇÃO:**
A conta que você viu, requisições por segundo vezes o tempo que cada uma segura a conexão, dá quantas conexões estão ocupadas em média. Para dimensionar de verdade, faça três ajustes.

**TELA:** valores de exemplo. Ajuste 1: "média 200/s · promoção 800/s → conta com 800"; uma etiqueta: "tempo de consulta dos dias ruins". Ajuste 2: "800 × 0,01 s = 8 ocupadas → folga 2× (exemplo; ajuste medindo) → pool ≈ 16". Ajuste 3: o Banco de dados com "100 conexões": "3 reservadas ao administrador" → "97 para todos"; quatro Servidores (API) com pool 16 = 64, mais "migrações, painéis, tarefas agendadas: 10" = 74; "74 < 97 ✓ cabe".

**NARRAÇÃO:**
Primeiro: use o pico, não a média. Se a média do dia é duzentas requisições por segundo, mas a promoção chega a oitocentas, a conta é com oitocentas. E use o tempo de consulta dos dias ruins, não o dos bons.
Segundo: dê folga. A conta é uma média, e em alguns instantes chegam mais pedidos juntos. Uma regra prática é deixar o dobro do resultado; é um valor de exemplo, que você ajusta medindo. Oitocentas vezes dez milissegundos dá oito conexões ocupadas, e o pool fica com umas dezesseis.
Terceiro: some todas as cópias e compare com o teto que sobra. O teto do banco não é todo seu. O PostgreSQL reserva algumas conexões para o administrador, por padrão três das cem. E ferramentas de migração, painéis e tarefas agendadas também conectam. Por exemplo: quatro cópias vezes dezesseis dá sessenta e quatro, mais dez para as outras ferramentas, setenta e quatro. Abaixo de noventa e sete: cabe.

**TELA:** um pool cheio: as requisições novas formam uma fila na porta; um relógio "tempo máximo de espera" corre; passou, um ✗ "erro". Uma linha do tempo: "primeiro lentidão → depois erro". Depois, um pool enorme: cem processos do banco disputando quatro núcleos, com o relógio do escalonador girando rápido: "troca de contexto".

**NARRAÇÃO:**
E o que acontece quando o pool está cheio? Em geral, a requisição espera numa fila até uma conexão vagar. Se passar do tempo máximo de espera configurado, recebe erro. Por isso um pool cheio aparece primeiro como lentidão, e depois como erro.
O pool grande demais também atrapalha. No PostgreSQL, cada conexão é um processo, e cem processos disputando poucos núcleos passam a gastar tempo trocando de contexto, como você viu no começo da aula. Mais conexões não aceleram um banco que já está com o processador cheio.

#### A2 — Onde olhar: os números de verdade na sua máquina e no banco

**TELA:** um terminal com `ulimit -n` e duas respostas possíveis: "Linux: 1024 (comum)" · "macOS: 256 (comum)". Etiqueta: "por processo, no terminal atual · em produção, costuma ser aumentado". Ao lado, três monitores de atividade genéricos: "macOS: Monitor de Atividade, coluna Threads" · "Windows: Gerenciador de Tarefas, aba Detalhes" · "Linux: `top` ou `htop`".

**NARRAÇÃO:**
Agora, onde olhar os números de verdade.
O teto de arquivos abertos: no terminal, no Linux e no macOS, o comando ulimit traço n. A resposta é o limite por processo do terminal atual. Em muitos Linux aparece mil e vinte e quatro; no macOS, é comum aparecer duzentos e cinquenta e seis. Um servidor em produção costuma ter esse limite aumentado na configuração do serviço.
As threads e a memória de um programa: no monitor de atividade. No macOS, o Monitor de Atividade, com a coluna de threads. No Windows, o Gerenciador de Tarefas, na aba Detalhes. No Linux, o top ou o htop. Rode o exercício e veja o número de threads do servidor subir com as conexões.

**TELA:** o terminal do banco:
```
SHOW max_connections;          → 100
SELECT count(*) FROM pg_stat_activity;
```
Depois, a coluna `state` com três valores: "`active` · executando" · "`idle` · parada no pool" · "`idle in transaction` · transação aberta, ninguém usando" (este com o halo de alerta).

**NARRAÇÃO:**
No PostgreSQL, conectado ao banco, o comando show max connections mostra o teto de conexões. O padrão é cem.
Para saber quantas conexões estão abertas agora, conte as linhas da visão pg stat activity, como está na tela. Essa mesma visão tem uma coluna de estado. Active quer dizer que a conexão está executando uma consulta. Idle, que está parada no pool. E idle in transaction é uma conexão com uma transação aberta e ninguém usando.
Guarde esse último. A causa mais comum é abrir a transação e, no meio dela, esperar um serviço externo, como o de pagamento. Se ele demora dois segundos, a conexão fica presa esses dois segundos, e o pool esvazia.

#### A3 — Container, máquina virtual e o Docker no seu computador

**TELA:** lado a lado. "Máquina virtual": um computador inteiro desenhado dentro de outro, com o seu próprio sistema operacional completo. "Container": um processo comum sobre o sistema operacional que já está rodando, cercado por uma parede fina que o deixa ver só os seus arquivos, a sua rede e os seus processos. Etiquetas: "sobe em segundos · menos memória".

**NARRAÇÃO:**
Uma **máquina virtual** simula um computador inteiro, com o seu próprio sistema operacional completo, rodando sobre outro.
Um **container**, não. Ele é um processo comum do sistema operacional que já está rodando, isolado para enxergar só os seus arquivos, a sua rede e os seus processos. Por isso um container sobe em segundos e gasta menos memória que uma máquina virtual.

**TELA:** dois cenários. "Servidor Linux": containers direto sobre o Linux. "Mac / Windows": o Docker Desktop cria uma máquina virtual Linux pequena, e os containers rodam dentro dela.

**NARRAÇÃO:**
Um detalhe que confunde: os containers do Docker usam o núcleo do Linux. Num servidor Linux, eles são processos da própria máquina. No Mac e no Windows, o Docker Desktop cria uma máquina virtual Linux pequena e roda os containers dentro dela.
Então, no seu notebook, existe uma máquina virtual no caminho. No servidor Linux, não.

#### A4 — Portas: onde o limite existe de verdade

**TELA:** lado do servidor: muitas conexões chegando na mesma porta, "443". Cada conexão ganha uma etiqueta de quatro números: "endereço de quem conectou · porta de quem conectou · endereço do servidor · porta do servidor".

**NARRAÇÃO:**
Por último, as portas. Do lado do servidor, o mito não vale. Todas as conexões chegam na mesma porta, a quatrocentos e quarenta e três, por exemplo. E cada conexão é identificada por quatro números juntos: o endereço e a porta de quem conectou, e o endereço e a porta do servidor.

**TELA:** lado de quem conecta: um Servidor (API) abrindo conexões para um mesmo Banco de dados. Cada conexão tira uma "porta de origem" de uma faixa: "Linux: 32.768 a 60.999 ≈ 28 mil portas". A faixa se esgota com a etiqueta "mesmo destino". Depois, o pool: poucas conexões reaproveitadas.

**NARRAÇÃO:**
Do lado de quem conecta, existe um limite parecido com o do mito. Cada conexão que sai usa uma **porta de origem**, tirada de uma faixa. No Linux, a faixa padrão vai de trinta e dois mil setecentos e sessenta e oito a sessenta mil novecentos e noventa e nove: umas vinte e oito mil portas.
Um único servidor que abre conexões para o mesmo destino, o mesmo banco ou a mesma API, não consegue ter mais que isso abertas ao mesmo tempo. É mais um motivo para reaproveitar conexões num pool, em vez de abrir uma nova a cada pedido.

### 9. Com a IA (≈ 1 min 25 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (ou a IA que você usa), com o selo "demonstração · a IA executa, você julga". O pedido: "Meu servidor recebe 500 requisições por segundo, e cada consulta segura a conexão por 10 ms. Quantas conexões o pool precisa? Vou rodar 6 cópias; o banco aceita 100." A resposta (exemplo): "500 × 0,010 s = 5 conexões ocupadas em média; um pool de 20 é confortável ✓". Marcas em tinta: "conta de uma cópia ✓" · "e as 6 cópias? 6 × 20 = 120 > 100" com o halo de alerta.

**NARRAÇÃO:**
Agora, a aula feita com uma IA. Aqui, o Claude Code; o pedido é o mesmo na IA que você usa.
O básico: peça a conta do pool, dizendo quantas cópias do servidor vão rodar e qual é o teto do banco.
A conta de uma cópia está certa: quinhentas vezes dez milissegundos, cinco conexões ocupadas, em média. Mas ela parou ali e sugeriu um pool de vinte. É o erro típico: a conta de uma cópia só. Some todas: seis cópias com vinte conexões cada são cento e vinte, para um teto de cem. Escalar o servidor derrubaria o banco. Peça sempre a conta somando todas as cópias.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Escreva o tratamento da rota 'fechar pedido': grava o pedido no banco e cobra no serviço de pagamento." A resposta (exemplo), um trecho de código genérico: "ao receber a requisição: conexao = abrir_conexao(banco) · iniciar transação · gravar pedido · chamar pagamento (≈ 2 s) · confirmar transação". Marcas em tinta: "conexão nova a cada requisição → uma por processo, ou o pool (Da prática)" · "transação aberta esperando o pagamento → aparece como `idle in transaction` (A2)". Embaixo, a conta do A1 refeita: "pico 800/s × 2 s = 1.600 conexões ocupadas · teto 100".

**NARRAÇÃO:**
Agora, aprofundando. Peça o código de uma rota que grava o pedido e cobra no serviço de pagamento.
Ao revisar, procure os dois erros típicos. O primeiro é abrir uma conexão nova dentro do tratamento de cada requisição. É o mesmo erro do cache que você viu no Da prática: a conexão é uma por processo, ou vem do pool.
O segundo é segurar a conexão do banco, com a transação aberta, enquanto espera o pagamento. É o sintoma que você aprendeu a ver no A dois: a conexão aparece como idle in transaction. E faça a conta do A um com esse tempo. No pico de oitocentas requisições por segundo, cada uma segurando a conexão por dois segundos, são mil e seiscentas conexões ocupadas, contra um teto de cem. O certo é chamar o pagamento fora da transação.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o sistema operacional reparte a máquina entre processos e threads, e cada conexão aberta ocupa um pedaço dela. Conexões têm limite porque recursos têm limite.
Na próxima aula: como um servidor atende milhares de pessoas "ao mesmo tempo", e o que "ao mesmo tempo" quer dizer de verdade.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (14 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um gerador de relatórios faz contas pesadas e, de vez em quando, estoura a memória e cai. Você o roda como uma thread dentro do servidor da API ou como um processo separado? Por quê? (→ §2, §6)
2. A API roda em 3 cópias, cada uma com um pool de 30 conexões, e o banco aceita no máximo 100. Na promoção, o sistema sobe automaticamente para 5 cópias. O que acontece, e quais são duas saídas? (valores de exemplo) (→ §5, A1)
3. Verdadeiro ou falso: um servidor não aceita mais de 65 mil conexões porque esse é o número de portas que existem. (→ §3, A4)

<details><summary>Respostas</summary>

1. Processo separado. As threads de um processo dividem a mesma memória: se o relatório derrubar o processo, a API cai junto. Num processo próprio, ele cai sozinho e a API continua atendendo. Paga-se mais memória e uma conversa mais cara entre os dois. (§2, §6)
2. Cinco cópias × 30 = 150 pedidos de conexão contra um teto de 100: as cópias novas recebem erro ao conectar, e escalar piorou o sistema. Saídas: dimensionar o pool pela conta (requisições por segundo × tempo de cada consulta), que quase sempre dá bem menos que 30, e somar todas as cópias no pior caso; ou pôr um intermediário de conexões, como o PgBouncer, na frente do banco. (§5; a conta com pico e folga: A1)
3. Falso. Todas as conexões chegam na mesma porta do servidor; o que distingue cada uma é o endereço e a porta de quem conectou. Os limites reais são arquivos abertos, memória e processador. (§3; onde o limite de portas existe de verdade: A4)
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Veja o limite acontecer no seu computador.

1. Peça à IA que você usa (no piloto, o Claude Code) duas coisas: um servidor web mínimo que atende cada conexão numa thread, e um script que abre N conexões ao mesmo tempo contra ele.
2. Rode com N = 10, 100 e 1.000. Em cada rodada, olhe no monitor de atividade quantas threads e quanta memória o servidor usa.
3. No terminal, rode `ulimit -n`. Qual é o teto de arquivos abertos na sua máquina? (Como ler a resposta: A2.)
4. Escreva **com as suas palavras** por que o servidor começou a sofrer. Depois peça à IA para revisar a sua explicação, não para escrever outra.

Bônus: procure na documentação oficial do PostgreSQL o parâmetro `max_connections`. Qual é o padrão? Com ele, faça a conta do pool para um servidor seu com 2 cópias e confira se a soma cabe (a conta completa, com pico e folga, está em A1).

## Frase-resumo

> **O sistema operacional reparte a máquina entre processos e threads. Cada conexão ocupa um pedaço dela: por isso conexões têm limite.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Sistema operacional | a ponte entre o hardware e os programas (Linux, Windows, macOS) |
| Processo | um programa em execução, com memória própria e isolada |
| Thread | uma linha de execução dentro de um processo; divide a memória com as outras threads dele |
| Escalonador | a parte do sistema operacional que decide quem usa o processador e por quanto tempo |
| Troca de contexto | parar uma thread e carregar outra no processador; tem custo |
| Arquivo aberto (descritor) | o registro que o sistema operacional mantém para cada arquivo ou conexão em uso |
| Pool de conexões | um conjunto fixo de conexões reaproveitadas, em vez de abrir uma nova a cada pedido |
| Container | um processo isolado pelo sistema operacional para parecer sozinho na máquina |
| Intermediário de conexões (*connection pooler*) | um serviço na frente do banco que reparte poucas conexões reais entre muitos clientes; no PostgreSQL, o PgBouncer |
| Instância única | um só objeto (uma conexão, por exemplo) criado na partida e entregue a quem precisa; não guarda dado de nenhuma requisição |
| Folga | a margem acima da conta média, para aguentar picos (A1) |
| Máquina virtual | um computador inteiro simulado, com o seu próprio sistema operacional, rodando sobre outro (A3) |
| Porta de origem | o número de porta que o lado que conecta usa na sua ponta da conexão; vem de uma faixa limitada (A4) |
