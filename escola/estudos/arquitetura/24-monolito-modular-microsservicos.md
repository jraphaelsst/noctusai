# 24. Do monólito ao modular e aos microsserviços

> **Como ler as referências.** `[n]` é uma página que foi aberta e está na seção Fontes. `[E1]` a `[E8]` são experimentos que rodamos; o código está em [`codigo/24/`](codigo/24/) e a lista está no fim, em Experimentos. Onde aparece **Nossa leitura**, é julgamento nosso, não fato. Uma referência no fim do parágrafo ou da linha de tabela vale para ele todo.

## 1. O problema em uma frase

**Um programa que cresce fica difícil de mudar, e é preciso decidir onde cortá-lo: só no código, que é barato e reversível, ou também na rede, que é caro e difícil de desfazer.**

Quatro palavras que o capítulo inteiro usa:

- **Processo:** um programa rodando, com a própria memória. Duas funções no mesmo processo conversam direto.
- **Deploy** (publicação): colocar uma versão nova no ar.
- **Monólito:** um sistema com uma única unidade de deploy. Muda uma linha, publica tudo. A palavra não diz se o código é bagunçado ou limpo [54].
- **Serviço:** uma parte do sistema que roda em processo próprio e conversa com as outras pela rede. **Microsserviços** é o estilo em que o sistema inteiro é um conjunto de serviços pequenos, organizados por assunto do negócio e publicados de forma independente [11].

O fio do capítulo é uma loja com três operações: ver um produto, comprar e cancelar. Ela começa num arquivo só e chega a dois programas na rede. Ela se comporta igual em todas as etapas, nos seis casos testados. No fim, a versão distribuída quebra de um jeito que a anterior não podia quebrar, e consertamos.

## 2. História e evolução

Duas perguntas se repetem há mais de cinquenta anos: **onde cortar** o programa e **se o corte deve passar pela rede**. Os subtítulos formam a linha do tempo.

### 1964–1974: aprender a cortar

Em 1964, o IBM System/360 permitiu que o software de uma máquina rodasse nas outras da linha; antes, trocar de máquina era jogar fora os programas [4]. O programa passou a durar, e a precisar ser mudado.

Em 1968, Edsger Dijkstra mostrou que saltos livres (`go to`) cortam a ligação entre o texto do programa e o que acontece quando ele roda. Condição, repetição e procedimento a preservam [3].

Faltava um critério para agrupar. Em 1972, **David Parnas** pegou um programa pequeno, um gerador de índice, e o dividiu de dois jeitos [1]:

- **Pelo fluxograma:** um módulo por passo (ler, deslocar, ordenar, imprimir). É o jeito intuitivo. Os módulos compartilham o formato dos dados na memória.
- **Por decisão escondida:** cada módulo guarda uma decisão que pode mudar, e ninguém de fora a conhece.

Depois perguntou: e se mudar o jeito de guardar as linhas na memória? Na primeira divisão, **todos os módulos mudam**. Na segunda, **um** [1]. Ele conclui que começar pelo fluxograma é quase sempre errado, e propõe começar por uma lista das decisões difíceis ou prováveis de mudar: cada módulo esconde uma. Isso se chama **ocultação de informação** (*information hiding*).

**Nossa leitura:** guarde essa ideia. Muito serviço mal cortado hoje é um corte pelo fluxograma, com rede no meio.

### 1968: Conway e o organograma

Em abril de 1968, Melvin Conway publicou uma tese: uma organização que projeta um sistema produz um desenho que copia a estrutura de comunicação dela mesma [2]. (Sobre quem chamou isso de "lei de Conway", as fontes divergem: Brooks, segundo Conway [2]; Mealy, segundo a IEEE [6].)

A consequência prática aparece décadas depois, com um nome: **manobra inversa de Conway**, que é dividir os times primeiro para que o software saia dividido do mesmo jeito [47].

### Anos 90: a rede entra em cena

**Cliente-servidor** é o arranjo em que o programa do usuário pede dados a um servidor. Um documento interno da Amazon, de 1998, descreve a dor: as aplicações acessavam o banco direto, e mudar uma tabela obrigava a mudar programas. A proposta era pôr uma interface no meio [5].

**Três camadas** (ou *n-tier*) separa apresentação, regra e dados. Pôr cada parte em uma máquina ajuda a escalar e custa latência [51].

Os **objetos distribuídos**, como o padrão CORBA [8], prometiam **transparência**: o código chamaria um objeto sem saber se ele estava na mesma memória ou em outra máquina [10].

Em 1994, quatro engenheiros explicaram por que isso não se sustenta [9]. A chamada remota difere da local em quatro pontos: latência, acesso à memória, concorrência e **falha parcial**. O último é o que importa: numa rede, uma parte pode quebrar e a outra seguir viva, **sem ninguém que saiba dizer o que aconteceu**. A queda do cabo é indistinguível da queda da máquina do outro lado. Entre funções na mesma memória, dizem os autores, essa dúvida não existe. Martin Fowler resumiu o conselho na "primeira lei dos objetos distribuídos": não distribua seus objetos [10].

### 1997: o nome da bagunça

Brian Foote e Joseph Yoder descreveram e popularizaram a **big ball of mud** (grande bola de lama); o nome, contam eles, foi sugerido por Brian Marick [7]. É o sistema de estrutura casual, guiado mais pela pressa que pelo projeto [7]. As forças que levam até lá: falta tempo, arquitetura custa agora e paga depois, e código descartável que funciona acaba ficando.

### Anos 2000: SOA, barramentos e as primeiras empresas de serviços

**SOA** quer dizer arquitetura orientada a serviços. Segundo Lewis e Fowler, o rótulo cobria coisas demais, e na maioria das vezes significava integrar monólitos com um **ESB** (barramento corporativo): um programa no meio que roteia mensagens e até aplica regras de negócio, escondendo ali a complexidade [11].

Dois casos de quem foi para serviços por necessidade:

- **Amazon:** o manifesto de 1998 iniciou a saída do monólito para serviços [5][17].
- **Netflix:** depois de uma corrupção de banco em 2008, migrou para a nuvem e foi de um monólito a centenas de microsserviços. Levou cerca de **sete anos** [12].

### 2014–2015: o nome e o contra-ataque

O artigo *Microservices*, de James Lewis e Martin Fowler, é de março de 2014; o termo circulava desde 2011 [11]. Uma das características que ele lista é o oposto do ESB: **pontas inteligentes e canos burros**. A lógica fica nos serviços; a rede só transporta.

Um ano depois, Fowler publicou *Monolith First*: quase todo caso de sucesso que ele conhecia começou como monólito e foi dividido; os que nasceram distribuídos costumavam se complicar. Ele mesmo avisa que a evidência é limitada e anedótica [13].

**As fontes discordam, e vale ouvir as duas.** Stefan Tilkov respondeu que, se o objetivo é microsserviços, começar pelo monólito costuma ser errado: as partes ficam tão grudadas que dividir depois é dificílimo. Mas ele concede dois pontos: é preciso conhecer muito bem o domínio antes, e quem consegue construir um monólito bem estruturado provavelmente nem precisa de microsserviços [14].

### 2018–2023: as voltas, sem lenda

Essas histórias costumam ser recontadas como "empresa X abandonou os microsserviços". O que os textos originais dizem:

| Caso | O que de fato mudou | Por quê | O que perderam (dito por eles) |
|---|---|---|---|
| **Segment**, 2018 [15] | só a parte que envia dados a destinos externos: mais de 140 serviços viraram um | bibliotecas comuns divergiam entre serviços; a carga de operação crescia a cada destino novo | um erro num destino pode derrubar todos; o cache em memória rende menos |
| **Istio**, 2020 [16] | o *plano de controle*: o Istio é uma **malha de serviços** (cuida da comunicação entre programas), e essa é a parte que a configura. Vários programas viraram um | a divisão seguia os times que desenvolviam o Istio, mas, na grande maioria das instalações, uma equipe só operava tudo; e tudo saía na mesma versão | o texto só cita ganhos |
| **Prime Video**, 2023 [17] | uma ferramenta de monitoramento de transmissões; as transmissões ao vivo continuaram distribuídas | a análise do time apontou para isso | não conseguimos abrir o post original, então não repetimos os números dele |

E o caso de quem **não saiu**: a **Shopify**, cujo monólito já passou pelas mãos de mais de mil pessoas. Em 2016 os problemas passaram dos benefícios. Ela avaliou microsserviços e preferiu dividir por dentro: um **monólito modular** [18].

**Nossa leitura.** Na Segment e no Istio, a independência que pagaria a rede não apareceu. São dois casos, não uma lei: o próprio texto do Istio elogia microsserviços quando há times separados, ou quando publicar e escalar à parte vale mais que o custo de coordenar [16].

## 3. Como funciona por dentro

### 3.1 As etapas, o sintoma e o preço

```mermaid
flowchart LR
  I["0 · Ideia<br/>papel, planilha"] -->|"alguém usa<br/>toda semana"| S["1 · Script<br/>um arquivo"]
  S -->|"medo de mexer"| O["2 · Organizado<br/>pastas por tipo"]
  O -->|"mudar A<br/>quebra B"| M["3 · Monólito modular<br/>fronteiras vigiadas"]
  M -->|"um trabalho pesado<br/>atrapalha o resto"| C["Modular + outro processo<br/>(opção C, seção 9)"]
  M -->|"uma parte precisa ser<br/>independente, com número"| V["4 · Um serviço extraído"]
  C -->|"ainda não basta"| V
  V -->|"muitos times<br/>se esperando"| D["Microsserviços"]
  V -.->|"a independência<br/>não veio"| M
  D -.->|"idem"| M
```

No código, a "etapa 5" é a 4 corrigida; não chegamos a construir microsserviços. A tabela é **nossa leitura** dos casos acima:

| Etapa | Sintoma que pede a próxima | O que a próxima resolve | O preço dela |
|---|---|---|---|
| 0. Ideia | o mesmo trabalho manual toda semana | testar se alguém quer | escrever código que talvez vá para o lixo |
| 1. Script | duas pessoas mexem, ou você tem medo de mexer | achar onde cada coisa mora | mais arquivos, mais cerimônia |
| 2. Organizado | a mudança num assunto quebra outro | limitar o alcance da mudança | decidir fronteiras e vigiá-las |
| 3. Modular | um módulo precisa escalar, falhar ou publicar sozinho, **e há número provando** | independência real daquela parte | rede, dois bancos, dois deploys |
| 4. Um serviço extraído | muitos times travados num deploy só | times independentes | uma plataforma de operação inteira |

Pular etapas tem um custo específico: **mover uma fronteira dentro de um processo é refatorar; mover entre serviços é um projeto**, porque comportamento é mais difícil de deslocar quando atravessa processos [11]. Por isso vale errar o corte enquanto errar é barato.

### 3.2 Coesão, acoplamento e conascência

**Coesão** é o quanto as coisas dentro de um módulo pertencem umas às outras [21]. **Acoplamento** é o quanto um módulo depende dos outros. As duas ideias são de Larry Constantine, publicadas em 1968 e retomadas em 1974 [6]. O objetivo: coesão alta, acoplamento baixo. Um teste prático: *quando o negócio pede uma mudança, quantas pastas eu abro?*

Só "acoplado" é vago. **Conascência** (*connascence*) dá graus. O termo foi usado por Meilir Page-Jones em 1992: duas partes são conascentes quando precisam **concordar** em algo [20]. Na loja, cujo código aparece na seção 4:

| Elas precisam concordar em… | Nome | Na loja (etapa 1) | Como enfraquecer |
|---|---|---|---|
| um nome | de nome | `total_centavos` no JSON | é a forma mais fraca; aceite |
| o significado de um valor | de significado | `st = 1` quer dizer confirmado | usar o texto `'confirmado'` |
| uma ordem | de posição | `r[3]` é a quantidade | acessar pelo nome da coluna |
| a ordem de execução | de execução | gravar "pendente" antes de chamar o estoque (etapa 5) | pôr os dois passos atrás de uma função, `criar` |
| o tempo | de tempo | o prazo do cliente e a demora do servidor (etapa 4) | tornar a repetição inofensiva |

Três medidas dizem se preocupa [20]: **força** (o quanto é difícil achar e refatorar), **grau** (quantos concordam) e **localidade** (estão perto ou longe no código). A regra que sai daí: **conascência forte só entre vizinhos**. Dentro da mesma função, `r[3]` é feio. Entre dois serviços, um valor mágico é uma bomba. Extrair um serviço pega conascências que eram locais e as deixa distantes: por isso o capítulo insiste em arrumar antes de separar.

### 3.3 O que é, de verdade, a fronteira de um módulo

Pasta não é fronteira. **Nossa leitura** das fontes: fronteira são três promessas.

1. **Interface pública.** Existe uma lista curta do que os outros podem usar. O resto é gaveta fechada. É a ocultação de Parnas [1].
2. **Dono do dado.** Cada tabela tem um módulo dono. Os outros pedem; não leem nem escrevem direto. Quando vários programas usam o mesmo banco, o banco vira o ponto de acoplamento, e um acoplamento profundo [52].
3. **Direção.** As dependências apontam para um lado só. Se A usa B e B usa A, são um módulo só com dois nomes.

```mermaid
flowchart TB
  app["app (HTTP)"] --> ped
  app --> cat
  app --> est
  subgraph ped["módulo pedidos"]
    pp["porta: criar, ver, cancelar"] --- pi["_interno + tabela pedidos_pedidos"]
  end
  subgraph cat["módulo catálogo"]
    cp["porta: produto"] --- ci["_interno + tabela catalogo_produtos"]
  end
  subgraph est["módulo estoque"]
    ep["porta: reservar, devolver, disponivel"] --- ei["_interno + tabela estoque_saldos"]
  end
  ped --> cat
  ped --> est
```

Promessa sem vigia não dura. O próprio Fowler admite que nada impede um monólito bem dividido em teoria, mas que na prática parece fácil demais furar as divisas [47]. É o argumento mais forte **a favor** de serviços: eles tornam a fronteira difícil de furar [14][48]. A resposta do monólito modular é um vigia automático, na seção 4.3.

### 3.4 O que muda quando a chamada passa pela rede

`estoque.reservar("cafe", 1)` parece igual nos dois mundos. Por dentro:

```mermaid
sequenceDiagram
  participant P as pedidos
  participant E as estoque
  Note over P,E: Entre módulos, mesmo processo: 2 resultados
  P->>E: reservar()
  E-->>P: deu certo, ou deu erro
  Note over P,E: Pela rede: 3 resultados possíveis
  P->>E: PUT /reservas (viagem de ida)
  Note over E: grava no banco
  E--xP: a resposta se perde
  Note over P: prazo esgotado: gravou ou não gravou?
```

O terceiro resultado é o **"não sei"**. (Ele já existe entre o navegador e a loja, em todas as etapas: se a resposta se perde e o comprador clica de novo, saem dois pedidos. Extrair um serviço põe o mesmo problema **dentro** do sistema.) A AWS escreve isso sem rodeio: um prazo estourado ou uma falha não significa que o efeito não aconteceu [31]. Tudo o que a distribuição acrescenta nasce daí ou da distância:

| Acréscimo | No monólito | Com serviços |
|---|---|---|
| **Falha parcial** | não existe entre módulos [9] | o outro pode cair sozinho, ou só parecer que caiu |
| **Latência** | fração de µs, para uma função mínima [E5] | centenas de µs na mesma máquina [E5]; mais entre máquinas |
| **Dado dividido** | uma transação cobre tudo | transação distribuída é difícil; aceita-se **consistência eventual** (os dados batem depois de um tempo) e compensa-se o erro [11] |
| **Versões** | tudo sobe junto | a versão velha e a nova convivem; o **contrato** (o formato combinado entre elas) precisa aceitar as duas [36] |
| **Deploy** | um | um por serviço, automatizado [46] |
| **Observabilidade** (enxergar por fora o que se passa dentro) | um log | rastreio distribuído, que segue o pedido entre serviços [53] |
| **Custo** | um processo | mais processos, mais bancos, mais **plantão** (alguém acionado quando cai) [15] |
| **Time** | qualquer estrutura serve | rende mais quando serviços correspondem a times diferentes, ou quando publicar e escalar à parte compensa [16] |

**Transação** é um grupo de gravações que vale inteiro ou não vale (capítulo 13). Perder isso é o preço menos visível, e é o que vamos quebrar na seção 4.

## 4. Código

Tudo roda com Python 3.13 e SQLite, que já vem no Python. As partes de banco usam um Postgres 16 descartável. Instruções no Laboratório.

### 4.1 Etapa 1: o script

[`etapa1_script/app.py`](codigo/24/etapa1_script/app.py): 70 linhas, um arquivo. A compra (**sku** é o código do produto):

```python
@app.post("/pedidos", status_code=201)
def novo(d: dict):
    c = sqlite3.connect(db)
    try:
        r = c.execute("select * from produtos where sku = ?", (d["sku"],)).fetchone()
        if not r:
            raise HTTPException(404)
        t = r[2] * d["qtd"]
        if d["qtd"] >= 3:
            t = t * 90 // 100  # desconto que o Beto pediu
        ...
```

Não despreze. Ele funciona, cabe na cabeça e prova se alguém quer a loja. O defeito é o alcance de cada mudança: `r[2]` é o preço porque a coluna é a terceira (conascência de posição), a regra do desconto mora dentro da rota HTTP, e `st = 1` só faz sentido para quem escreveu.

### 4.2 Etapa 2: organizado por tipo

Quatro arquivos: `app.py` (HTTP), `servicos.py` (regras), `repositorio.py` (SQL), `banco.py` (transação). Agora se acha tudo, e a regra do desconto pode ser testada sem subir servidor.

Mas olhe o corte com os olhos de Parnas: foi feito **por tipo de código**, não por assunto. Para acrescentar "reserva com prazo" ao estoque, você abre os quatro arquivos. E o estoque é uma coluna da tabela `produtos`, que qualquer função lê. Camadas técnicas têm o seu lugar (capítulo 23); elas só não são fronteiras de negócio.

### 4.3 Etapa 3: monólito modular, com vigia

O corte agora é por assunto: `catalogo`, `estoque`, `pedidos`. Cada um tem uma porta (`__init__.py`) e uma gaveta (`_interno.py`):

```python
"""Módulo estoque. Interface pública: o que está em __all__. Dono da tabela estoque_saldos."""
from ._interno import devolver, disponivel, preparar, reservar

__all__ = ["devolver", "disponivel", "preparar", "reservar"]
```

O módulo de pedidos usa as portas dos outros:

```python
def criar(cliente, sku, qtd):
    id = uuid.uuid4().hex
    with transacao() as con:
        total = _total(catalogo.produto(con, sku)["preco_centavos"], qtd)
        estoque.reservar(con, sku, qtd)
        con.execute("INSERT INTO pedidos_pedidos VALUES (?, ?, ?, ?, ?, 'confirmado')", (id, cliente, sku, qtd, total))
    return {"id": id, "total_centavos": total, "status": "confirmado"}
```

Repare no `con` passado adiante: é a conexão com o banco. Ela faz a reserva e o pedido caírem **na mesma transação**. É confortável, e é a primeira coisa que a rede vai tirar.

**O vigia.** O **import-linter** é uma ferramenta que lê os `import` do projeto e reprova os proibidos [22]. O arquivo [`.importlinter`](codigo/24/etapa3_modular/.importlinter) declara dois contratos (aqui, regras que a ferramenta confere):

```ini
[importlinter:contract:direcao]
name = Direção: app usa pedidos, pedidos usa catálogo e estoque, nunca ao contrário
type = layers
layers =
    loja.app
    loja.pedidos
    loja.catalogo | loja.estoque
    loja.banco
    loja.erros

[importlinter:contract:porta]
name = Porta da frente: ninguém importa o _interno de outro módulo
type = private_modules
```

`layers` é uma pilha: quem está em cima pode importar quem está embaixo. O `|` põe dois no mesmo andar, sem se verem. `private_modules` proíbe importar, de fora, um módulo cujo nome começa com `_` [22].

Agora furamos de três jeitos, numa cópia, com [`provar_fronteira.sh`](codigo/24/provar_fronteira.sh) [E2]:

```text
== 1. pedidos importa a gaveta do estoque
Direção: app usa pedidos, pedidos usa catálogo e estoque, nunca ao contrário KEPT
Porta da frente: ninguém importa o _interno de outro módulo BROKEN
Contracts: 1 kept, 1 broken.
- loja.pedidos._interno -> loja.estoque._interno (l.51)

== 2. estoque passa a usar pedidos (ciclo)
Direção: app usa pedidos, pedidos usa catálogo e estoque, nunca ao contrário BROKEN
Porta da frente: ninguém importa o _interno de outro módulo KEPT
Contracts: 1 kept, 1 broken.
- loja.estoque._interno -> loja.pedidos (l.21)

== 3. pedidos lê a TABELA do estoque por SQL
Direção: app usa pedidos, pedidos usa catálogo e estoque, nunca ao contrário KEPT
Porta da frente: ninguém importa o _interno de outro módulo KEPT
Contracts: 2 kept, 0 broken.
```

**O terceiro furo passou.** O vigia lê `import`, e um `SELECT` é só texto. Quem guarda o dado é o banco: um **schema** (uma pasta de tabelas) e um usuário por módulo. No Postgres, por padrão, um usuário não acessa objetos de schemas que não são dele [26]. O roteiro [`banco/fronteira.sh`](codigo/24/banco/fronteira.sh) monta isso e publica uma função como porta [E3]:

```text
pedidos tenta ler a tabela do estoque:
ERROR:  permission denied for table saldos
pedidos usa a porta pública:
 reservar 
----------
 t
```

**E a transação única?** Um usuário por módulo não a impede, desde que haja **uma conexão só**: quem começa a operação (`pedidos`) abre a conexão com o próprio usuário, grava o pedido e chama a função `estoque.reservar` ali mesmo. A função entra na transação de quem chamou: se o pedido falha, a reserva se desfaz junto. O roteiro ganhou essa prova, *ainda não executada*. O preço: a porta do módulo vira função SQL.

A função é `SECURITY DEFINER`: roda com os direitos do dono, não de quem chama. Por isso fixa o `search_path`, como a documentação manda, para ninguém trocar o que ela enxerga [27].

### 4.4 Etapa 4: o estoque vira um serviço (do jeito ingênuo)

O estoque vira outro programa, com outro banco. Na loja, o módulo `estoque` vira um **cliente**: as mesmas funções, que agora falam HTTP. Como a fronteira já existia, a mudança no módulo de pedidos foi de **duas linhas**:

```diff
-        estoque.reservar(con, sku, qtd)
+        estoque.reservar(sku, qtd)
...
-        estoque.devolver(con, p["sku"], p["qtd"])
+        estoque.devolver(p["sku"], p["qtd"])
```

Sumiu o `con`. Duas linhas, e a transação única deixou de existir. O cliente tem prazo de meio segundo e tenta duas vezes:

```python
def _chamar(metodo, rota, corpo=None, tentativas=2):
    for _ in range(tentativas):
        try:
            r = http.request(metodo, rota, json=corpo)
        except httpx.TransportError:  # prazo estourado, conexão recusada: NÃO SABEMOS o que houve lá
            continue
        if r.status_code == 409:
            raise Conflito("sem estoque")
        if r.status_code < 500:
            return r.raise_for_status().json()
    raise Indisponivel("estoque não respondeu")
```

Parece código responsável: tem prazo e nova tentativa.

### 4.5 Os mesmos testes, cinco vezes

> **Atenção.** As saídas abaixo, e as das seções 4.6, 4.7 e 5.2, são de execuções completas, mas anteriores à revisão do código. Falta rodar de novo. O que nunca rodou está marcado *não executado*.

[`testes/test_comportamento.py`](codigo/24/testes/test_comportamento.py) só conhece a API HTTP. Ele sobe cada etapa de verdade e roda os mesmos seis testes, 6 × 5 = 30 [E1]:

```text
30 passed in 22.51s
```

**Tudo verde, inclusive a etapa 4, que está quebrada.** Os testes exercitam a rede funcionando. O defeito mora na rede falhando.

### 4.6 A falha que só existe na versão distribuída

[`falha/provocar.py`](codigo/24/falha/provocar.py) causa quatro acidentes. O café começa com 5 unidades e cada acidente tenta comprar 1. Saldo correto: **4** se a compra valeu, **5** se não valeu [E4].

```text
ETAPA 3   (saldo inicial do café: 5; cada acidente compra 1)
  A. banco de pedidos recusa a gravação          HTTP 500  pedido=-           saldo do café=5
  B, C, D não existem aqui: não há rede entre pedidos e estoque

ETAPA 4   (saldo inicial do café: 5; cada acidente compra 1)
  A. banco de pedidos recusa a gravação          HTTP 500  pedido=-           saldo do café=4
  B. 1 resposta perdida, 2ª tentativa responde   HTTP 201  pedido=confirmado  saldo do café=3
  C. 2 respostas perdidas, o cliente desiste     HTTP 503  pedido=-           saldo do café=3
  D. serviço de estoque fora do ar: comprar      HTTP 503  pedido=-           saldo do café=None
  D. serviço fora do ar: ver pedido antigo       HTTP 200  pedido=confirmado  saldo do café=None
```

Um por um:

- **A: a transação sumiu.** O pedido foi recusado pelo banco da loja. Na etapa 3, a reserva foi desfeita junto. Na 4, a reserva já tinha sido gravada em outro banco: **um café evaporou**.
- **B: a nova tentativa cobrou duas vezes.** O serviço gravou, a resposta atrasou, o cliente repetiu. O pedido de 1 baixou **2**, e o comprador viu "confirmado". É o pior caso: **nada pareceu dar errado**.
- **C: sumiram dois cafés e não há pedido.** O cliente desistiu sem saber que as duas tentativas tinham valido.
- **D: o lado bom.** Com o estoque fora do ar não se compra, mas ver pedidos antigos e a vitrine continua funcionando. Isolar falhas é um benefício real, e só existe porque o código trata a ausência (`"disponivel": None`). **Mas D é o caso mais gentil:** a conexão é recusada na hora, com um comprador só. Se o serviço ficar **lento**, a história muda (acidente E, seção 4.8).

```mermaid
sequenceDiagram
  participant L as loja (etapa 4)
  participant E as serviço de estoque
  L->>E: POST /reservas (1 café)
  Note over E: saldo 5 para 4, gravado
  Note over L: meio segundo: desisti de esperar
  L->>E: POST /reservas (1 café), de novo
  Note over E: saldo 4 para 3, gravado
  E-->>L: ok
  Note over L: pedido de 1 café, confirmado
```

### 4.7 Etapa 5: a correção

Duas ideias.

**Ideia 1: idempotência.** Uma operação é **idempotente** quando repetir tem o mesmo efeito de fazer uma vez só. Em HTTP, `PUT` e `DELETE` são definidos assim, e `POST` não [33]. Para a AWS, uma operação com efeito não é segura de repetir sem idempotência [31]. O jeito comum é a **chave de idempotência**: quem chama manda um identificador único, e quem recebe reconhece a repetição e devolve a resposta guardada, como faz a Stripe [32]. Aqui a chave é o id do pedido:

```python
def _reservar_uma_vez(pedido_id, i):
    with conectar() as con:
        con.execute("BEGIN IMMEDIATE")  # um por vez: duas tentativas iguais não passam juntas
        antes = con.execute("SELECT sku, qtd, situacao FROM reservas WHERE pedido_id = ?", (pedido_id,)).fetchone()
        if antes:
            if antes[:2] != (i.sku, i.qtd):
                raise HTTPException(422, "mesma chave, conteúdo diferente")
            return antes[2]  # já decidi este pedido: repito a resposta, sem repetir o efeito
        ...
```

**Ideia 2: anotar a intenção antes de sair pela rede.** A etapa 4 só gravava o pedido no fim; se algo falhasse no meio, não sobrava rastro. Agora:

```python
def criar(cliente, sku, qtd):
    id = uuid.uuid4().hex
    with transacao() as con:  # 1. anota a intenção ANTES de sair pela rede
        total = _total(catalogo.produto(con, sku)["preco_centavos"], qtd)
        con.execute("INSERT INTO pedidos_pedidos VALUES (?, ?, ?, ?, ?, 'pendente')", (id, cliente, sku, qtd, total))
    _tentar_confirmar(id, sku, qtd)
    ...


def _tentar_confirmar(id, sku, qtd):
    try:
        estoque.reservar(id, sku, qtd)  # 2. o id do pedido é a chave: repetir é seguro
    except Conflito:
        _passar(id, "pendente", "recusado")
    except Indisponivel:
        pass  # não sabemos se reservou: o pedido FICA pendente, e reconciliar() pergunta de novo
    else:
        _passar(id, "pendente", "confirmado")  # 3. anota o resultado
```

O "não sei" ganhou nome, `pendente`, e alguém responsável: `reconciliar()`, que em produção um agendador chamaria. O resultado [E4]:

```text
ETAPA 5   (saldo inicial do café: 5; cada acidente compra 1)
  A. banco de pedidos recusa a gravação          HTTP 500  pedido=-           saldo do café=5
  B. 1 resposta perdida, 2ª tentativa responde   HTTP 201  pedido=confirmado  saldo do café=4
  C. 2 respostas perdidas, o cliente desiste     HTTP 202  pedido=pendente    saldo do café=4
     ...reconciliar: {'retomados': 1}
       C, depois de reconciliar                  HTTP 200  pedido=confirmado  saldo do café=4
  D. serviço de estoque fora do ar: comprar      HTTP 202  pedido=pendente    saldo do café=None
  D. serviço fora do ar: ver pedido antigo       HTTP 200  pedido=confirmado  saldo do café=None
```

Nestes quatro acidentes, os saldos ficaram certos. Um cuidado ao ler o A: na etapa 5 o pedido é recusado **antes** de qualquer chamada de rede. Ele mostra o ganho de anotar primeiro, mas não testa uma queda depois da reserva; isso é o acidente F. E veja o que custou: um status novo que o comprador enxerga, uma tabela nova, uma tarefa de reconciliação, e a resposta `202`, "aceitei, ainda não sei". **A rede não deixou a loja manter a mesma promessa; mudou o produto.** Isso é conversa com o dono do negócio, não detalhe técnico.

O que a etapa 5 **não** tem: autenticação entre os programas, agendador, limite de tentativas na reconciliação, alerta para pedido parado em `pendente`, e uma chave enviada **pelo comprador**: repetir o `POST /pedidos` ainda cria dois pedidos. As formas gerais dessa solução (saga, outbox) estão no capítulo 25.

### 4.8 Três acidentes mais duros

[`falha/provocar_mais.py`](codigo/24/falha/provocar_mais.py) compara as etapas 4 e 5. O que aconteceu:

| Acidente | Etapa 4 | Etapa 5 |
|---|---|---|
| **E. Estoque lento, seis compradores** | a loja trava, até para ver pedido antigo | ver pedido continua rápido; compras ficam pendentes |
| **F. A loja morre depois de reservar** | café reservado, nenhum pedido | pedido `pendente`; reconciliar confirma, sem baixar de novo |
| **G. Cancelar, duas respostas perdidas** | devolve dois cafés, e o pedido segue `confirmado` | fica `cancelando`; reconciliar conclui, devolvendo um |

Saída de 7/12/2026, uma execução, com o Mac ocupado (os tempos variam):

```text
ETAPA 4   (saldo inicial do café: 5)
  E. estoque lento, 6 compradores: ver um pedido antigo levou 2.85 s (HTTP 200)
     respostas aos compradores: [503, 503, 503, 503, 503, 503]
  F. a loja morre depois de reservar 1           pedidos=[]  saldo do café=4
  G. cancelar, 2 respostas perdidas (HTTP 503)   pedidos=['confirmado']  saldo do café=6

ETAPA 5   (saldo inicial do café: 5)
  E. estoque lento, 6 compradores: ver um pedido antigo levou 0.01 s (HTTP 200)
     respostas aos compradores: [202, 202, 202, 202, 202, 202]
  F. a loja morre depois de reservar 1           pedidos=['pendente']  saldo do café=4
       ...depois de reconciliar                  pedidos=['confirmado']  saldo do café=4
  G. cancelar, 2 respostas perdidas (HTTP 200)   pedidos=['cancelando']  saldo do café=5
       ...depois de reconciliar                  pedidos=['cancelado']  saldo do café=5
```

No F da etapa 4, some um café sem pedido nenhum. No G, o saldo começa em 5, a compra o leva a 4 e o cancelamento repetido o leva a 6: um café que não existe.

O E vem de uma linha fora do lugar. A etapa 4 chama a rede **dentro** da transação:

```python
    with transacao() as con:             # BEGIN IMMEDIATE: trava o banco da loja
        total = ...
        estoque.reservar(sku, qtd)       # até 1 segundo esperando a rede, com a trava na mão
        con.execute("INSERT ...")
```

No nosso código, até as leituras pedem essa trava. A lentidão do vizinho vira lentidão da loja inteira. A etapa 5 fecha a transação **antes** de chamar. Regra: **nunca espere a rede segurando uma trava**.

## 5. Arquitetura

### 5.1 Migrar aos poucos: quatro padrões

**Figueira estranguladora** (*strangler fig*): crescer o novo em volta do velho até o velho poder sair. Fowler tirou o nome de uma planta que viu na Austrália em 2001 [34]. Passo a passo:

1. Ponha uma **fachada** (um roteador) na frente do sistema antigo. Nada muda ainda.
2. Construa uma fatia no sistema novo.
3. Na fachada, desvie só aquela rota.
4. Repita. O sistema antigo encolhe.
5. Quando não chegar mais nada ao antigo, desligue-o e, se quiser, tire a fachada [34].

```mermaid
flowchart LR
  C[cliente] --> F{fachada}
  F -->|"/produtos, /pedidos"| V[sistema antigo]
  F -->|"/estoque"| N[serviço novo]
```

**Ramo por abstração** (*branch by abstraction*): a mesma ideia **dentro** do código, quando não há rota para desviar [35].

1. Crie uma abstração na frente da peça a trocar. Na loja, as funções `reservar/devolver/disponivel`.
2. Leve todos os usuários para ela.
3. Faça a implementação nova atrás da mesma abstração.
4. Troque aos poucos; o sistema compila e roda o tempo todo.
5. Apague a antiga.

Foi o caminho da etapa 3 para a 4, com uma lição: a abstração "vazou" (o `con` precisou sair). Uma boa interface interna nem sempre é uma boa interface de rede [11].

**Execução paralela** (*parallel run*): rodar o velho e o novo com o mesmo pedido, **responder com o velho** e comparar. O GitHub publicou a biblioteca Scientist para isso: devolve sempre o resultado do código original, e registra tempo e diferenças do candidato [37]. Serve para leituras. Para **escrita**, rodar os dois repete o efeito: a biblioteca sugere gravar nos dois sistemas e conferir na leitura [37]. **Isso conflita com a seção 5.2**, que pede uma só cópia gravável [38]. Nossa escolha, ao separar bancos: execução paralela só para leitura. Duas gravações sem transação comum repetem o acidente A.

**Expandir e contrair** (*expand-contract*, ou *parallel change*): mudar um contrato sem quebrar quem usa [36]. Exemplo: renomear `preco` para `preco_centavos`.

1. **Expandir:** o serviço passa a devolver os dois campos.
2. **Migrar:** cada consumidor passa a ler o novo.
3. **Contrair:** remover o antigo quando ninguém mais o lê.

O risco é parar no meio. Sem o passo 3, dá para terminar pior do que começou [36].

### 5.2 Dividir um banco, passo a passo

Na loja, separar o código mexeu em poucas linhas. O difícil é o dado. Dois princípios:

- **Uma cópia só aceita escrita em cada momento.** Duas cópias graváveis geram conflitos difíceis de resolver [38].
- **O dado tem que ir junto.** Separar só o programa e deixar o dado no monólito não dá independência [39].

A ferramenta é a **captura de mudanças** (*change data capture*, CDC): em vez de a aplicação gravar em dois bancos, algo lê o diário de transações do banco antigo e reproduz no novo. O Postgres tem isso embutido (replicação lógica) [40]; o Debezium faz a mesma leitura e publica num sistema de mensagens [41].

```mermaid
flowchart TB
  A["1 · Cortar chaves estrangeiras e JOINs<br/>entre as duas partes"] --> B["2 · Criar a tabela vazia no banco novo"]
  B --> C["3 · Ligar a captura de mudanças"]
  C --> D["4 · Conferir: antigo = novo?"]
  D -->|não| C
  D -->|sim| E["5 · Virar: fechar a escrita no antigo,<br/>esperar a cópia, abrir no novo"]
  E --> F["6 · Dias depois: apagar o antigo"]
```

Praful Todkar detalha nove passos, com uma diferença importante: **primeiro** sobe o serviço novo ainda ligado às tabelas do monólito, leva todos os clientes para ele, e **só depois** troca o banco [38]. É mais seguro, porque muda uma coisa por vez. O nosso roteiro mostra só a segunda metade, a do dado; num sistema real, faça a primeira antes. O [`banco/dividir.sh`](codigo/24/banco/dividir.sh) executa os seis passos, entre dois bancos Postgres [E7]:

```text
[3. ligar a captura de mudanças (antigo -> novo)]
posição criada: mudanca
  antigo: cafe=5 caneca=10
  novo:   cafe=5 caneca=10

[4. a loja continua vendendo no banco antigo; a cópia acompanha]
  antigo: cafe=3 caneca=10
  novo:   cafe=3 caneca=10
  conferência: iguais

[5. a virada: fechar a escrita no antigo, esperar a cópia, abrir no novo]
  conferência: iguais
NOTICE:  dropped replication slot "mudanca" on publisher
  alguém esquecido ainda escreve no antigo:
ERROR:  permission denied for table saldos
  antigo: cafe=3 caneca=10
  novo:   cafe=2 caneca=10
```

**Não é "sem parar".** Entre o `REVOKE` no antigo e o `GRANT` no novo, ninguém grava estoque: as compras falham ou esperam. A janela dura o que a cópia levar para alcançar. Escolha um horário calmo, ou aceite pedidos como `pendente`.

**A volta, e o ponto sem volta:**

| Momento | Como voltar |
|---|---|
| até a conferência do passo 5 | `GRANT` de novo no antigo, que ainda tem tudo |
| novo aberto, **antes** da primeira gravação | fechar o novo e reabrir o antigo |
| **depois da primeira gravação no novo: ponto sem volta do nosso roteiro** | só copiando as gravações novas para trás |
| depois de apagar a tabela antiga | restaurar e reaplicar tudo o que mudou |

O padrão da Microsoft adia esse ponto: mantém a tabela antiga e a sincronização vivas por um tempo, e só apaga no fim [34]. Para dado que vale dinheiro, faça isso.

Três detalhes da virada:

- **Fechar a escrita é um `REVOKE`, não um aviso.** O programa esquecido leva um erro, em vez de gravar no lugar errado em silêncio.
- **Esperar quem já estava escrevendo.** O roteiro trava a tabela por um instante em modo `SHARE`, que conflita com gravações em andamento [40].
- **Conferir precisa poder parar.** A primeira versão do roteiro imprimia "iguais" quando batia e **seguia em frente quando não batia**. A atual cancela a virada e reabre o antigo; `dividir.sh sabotar` força esse caso (*não executado*).

E se a tabela tem id automático: na replicação lógica do Postgres 16 o contador não vem junto; acerte-o antes [40].

O passo 1 é onde dói. Um `JOIN` entre os dois lados vira duas consultas; uma chave estrangeira vira uma regra que ninguém mais garante. Se esse passo parecer impossível, a fronteira está no lugar errado.

### 5.3 As peças que aparecem quando há muitos serviços

Cada peça responde a uma pergunta. Sem a pergunta, não traga a peça.

- **Gateway de API:** uma porta só para quem está fora. Custa uma peça e um salto de rede a mais [42].
- **BFF** (*backend for frontend*): um servidor por tipo de tela, mantido pelo time da tela [43].
- **Descoberta de serviços:** um registro que sabe onde está cada cópia, quando os endereços mudam [42].
- **Malha de serviços:** criptografia e métricas numa camada de infraestrutura, sem mudar o código [44].
- **Disjuntor** (*circuit breaker*): depois de muitas falhas, recusa na hora em vez de esperar [45].

## 6. Tecnologias e frameworks comparados

### Vigias de fronteira

| Ferramenta | Linguagem | O que vê | O que não vê | Dívida antiga |
|---|---|---|---|---|
| **import-linter** [22] | Python | imports entre módulos: camadas, proibidos, privados, ciclos | SQL [E2] | `ignore_imports` lista exceções |
| **Packwerk** [23] | Ruby | referências a constantes de pacotes não declarados | código carregado por outros meios, inicializadores, rotas [19] | `package_todo.yml`, que só deve diminuir |
| **schemas e `GRANT`** [26] | Postgres | quem lê e escreve cada tabela | chamadas de função entre módulos | conceder o acesso antigo e retirar aos poucos (nossa leitura) |

Em Java, Spring Modulith [24] e ArchUnit [25] fazem papel parecido; não os testamos.

A coluna da dívida é a que permite adotar num sistema já bagunçado: congele o que existe, proíba o novo, reduza com o tempo.

**A lição da Shopify.** Em 2019 ela defendia impor fronteiras por domínio [18]. Em 2024, publicou uma retrospectiva dura: a checagem de "privacidade" distraiu do que importava, o grafo de dependências, e foi removida; e um pacote podia ter zero violações e ainda falhar ao rodar [19]. **Use o vigia para impedir piora, não como placar.**

### Formas de guardar o dado

| Forma | Ganha | Perde |
|---|---|---|
| banco compartilhado, todos leem tudo [28] | transação simples, um banco para operar | mudança de tabela exige combinar com todos; uma trava de um atrasa outro |
| tabelas privadas por módulo [28] | dono claro, custo quase zero | só disciplina segura |
| schema e usuário por módulo [28] | o banco impõe a fronteira [E3]; a transação única continua possível (4.3) | `JOIN` entre módulos precisa de permissão ou de uma porta |
| servidor de banco por serviço [28] | independência total | sem transação nem `JOIN` entre eles; mais bancos para operar |

## 7. Otimização e números

### 7.1 O preço de uma chamada

Medido com [`medir/chamada.py`](codigo/24/medir/chamada.py) [E5]:

```text
chamada de função (inclui o laço)              média    0.077 µs
HTTP, conexão reaproveitada                    p50     494.58 µs   p99    7725.92 µs
HTTP, um httpx.Client novo por chamada         p50    5628.12 µs   p99   29085.42 µs

rede ÷ função = 6,434 vezes

100 saldos, 100 chamadas em fila               p50   39798.08 µs   p99  365869.17 µs
100 saldos, 1 chamada em lote                  p50    1107.29 µs   p99    7095.75 µs
```

*Máquina: Apple M2, macOS 27.2.1, Python 3.13.13, FastAPI 0.165.2, httpx 0.29.0. A máquina estava ocupada com outros trabalhos. Mostramos a mais rápida de três rodadas; nas outras duas a razão foi de 7 mil e 9 mil vezes. Use a ordem de grandeza, não o número. (1 µs é um milionésimo de segundo; o programa escreve os milhares com vírgula.)* **p50** é o tempo que metade das chamadas não passa; **p95** e **p99**, o que 95% e 99% não passam.

**Limites desta medição.** Ela exagera de três jeitos: (a) compara a consulta a um dicionário, a função mais barata que existe, com HTTP, FastAPI e JSON juntos; numa função que consulta o banco, a razão cai muito; (b) só a linha "conexão reaproveitada" tem 2.000 amostras; nas de 100 amostras, o "p99" é, na prática, o pior caso; (c) "Client novo" soma o custo de montar o cliente ao de abrir a conexão, e não separamos os dois.

Três leituras:

1. **A rede custa milhares de vezes uma função mínima, e isso sem sair da máquina.** Aqui não há cabo: só o trabalho de montar, enviar, interpretar e responder HTTP. Em 1994, o artigo sobre objetos distribuídos falava em quatro a cinco ordens de grandeza [9].
2. **Uma chamada em lote bate cem chamadas em fila por larga margem.** É o problema **N+1** (muitas consultas pequenas no lugar de uma), agora entre serviços. Converter chamadas de memória em chamadas de rede, uma a uma, gera comunicação tagarela e lenta; a interface remota precisa ser mais grossa [10][11].
3. **Reaproveite a conexão.** Um cliente HTTP novo a cada chamada saiu mais caro, com a ressalva (c). A documentação do httpx diz o mesmo: o `Client` reaproveita a conexão, e as chamadas avulsas, não [50].

### 7.2 A conta da disponibilidade

Se a compra precisa de N serviços no ar ao mesmo tempo, as disponibilidades **se multiplicam** [30]. De [`medir/cauda.py`](codigo/24/medir/cauda.py) [E6]:

```text
Disponibilidade de uma compra que precisa de N serviços, todos no ar (99,9% cada):
  N=1   99.9000%   fora do ar ≈     43 min por mês de 30 dias
  N=2   99.8001%   fora do ar ≈     86 min por mês de 30 dias
  N=5   99.5010%   fora do ar ≈    216 min por mês de 30 dias
  N=10  99.0045%   fora do ar ≈    430 min por mês de 30 dias
  N=30  97.0431%   fora do ar ≈   1277 min por mês de 30 dias
```

**Não leve ao pé da letra.** A própria AWS, que publica a fórmula, avisa que o resultado é só uma ordem de grandeza, porque os números de cada peça são estimativas. O que a conta ensina com segurança: **menos dependências, menos chance de falha** [30]. E o remédio: transformar dependência **dura** (sem ela, não funciono) em **mole** (sem ela, funciono pior). Foi o que fizemos na vitrine que mostra o produto sem o saldo.

### 7.3 A cauda da latência

A **cauda** são as poucas respostas lentas. O exemplo clássico de Dean e Barroso: um servidor responde em 10 ms, mas 1% das vezes leva 1 segundo. Sozinho, incomoda 1 em 100 pedidos. Se o pedido depende de 100 deles em paralelo, **63%** passam de 1 segundo [29]. Nossa simulação, com menos serviços (a última coluna conta 1 segundo **ou mais**) [E6]:

```text
Simulação: 100.000 compras, cada serviço responde em 10 ms (99%) ou 1.000 ms (1%):
  N=1   em fila      p50   10 ms   p95   10 ms   acima de 1 s:  1.0%
  N=1   em paralelo  p50   10 ms   p95   10 ms   acima de 1 s:  1.0%
  N=5   em fila      p50   50 ms   p95   50 ms   acima de 1 s:  5.0%
  N=5   em paralelo  p50   10 ms   p95   10 ms   acima de 1 s:  5.0%
  N=10  em fila      p50  100 ms   p95 1090 ms   acima de 1 s:  9.5%
  N=10  em paralelo  p50   10 ms   p95 1000 ms   acima de 1 s:  9.7%
```

Paralelizar melhora o caso comum (100 → 10 ms) e **não melhora a cauda**: basta um lento para todos esperarem.

### 7.4 A nova tentativa que derruba

Se cinco camadas tentam três vezes cada, a última recebe 3⁵ = **243** vezes a carga, justamente quando está sofrendo [31]. Por isso: tente de novo **em uma camada só**, com intervalos crescentes e um pouco de sorteio no tempo (*jitter*), para que os clientes não voltem todos juntos [31].

E o prazo, de onde vem? A prática da Amazon é escolher quantos falsos alarmes se aceita, por exemplo 0,1%, e usar o percentil correspondente de quem é chamado, no caso o p99,9 [31]. O nosso meio segundo foi escolhido para o laboratório.

## 8. O que dá errado

| Falha | Sintoma | Causa | Correção |
|---|---|---|---|
| **Monólito distribuído** | para publicar um serviço, é preciso publicar outros dois | separou o programa sem separar o dado ou o contrato; um sinal típico é vários serviços no mesmo banco [49] | juntar de volta, ou dividir o dado (5.2) e usar expandir-contrair |
| **Efeito duplicado** | estoque ou cobrança em dobro, sem nenhum erro no log | nova tentativa sem idempotência [E4, B] | chave de idempotência |
| **Efeito órfão** | reserva sem pedido | a transação única morreu na extração [E4, A e C] | anotar a intenção antes; reconciliar |
| **Vizinho lento trava tudo** | um serviço lento, e até telas que não o usam param | chamada de rede dentro da transação (4.8) | fechar a transação antes; prazo curto |
| **Serviço tagarela** | tela lenta, muitas chamadas pequenas | interface de memória transplantada para a rede [11] | chamada em lote; talvez juntar os dois módulos |
| **Tempestade de tentativas** | uma lentidão pequena vira queda geral | várias camadas repetindo [31] | tentar em uma camada; disjuntor |
| **Fronteira só no papel** | "são módulos", mas A importa B e B importa A | sem vigia automático [E8] | congelar, proibir o novo, reduzir |
| **Furo pelo banco** | o vigia está verde e a mudança ainda quebra o vizinho | SQL na tabela dos outros [E2, 3] | schema e usuário por módulo [E3] |
| **Biblioteca comum que amarra** | melhorar a biblioteca exige testar dezenas de serviços | independência só aparente [15] | versão única num repositório só; ou juntar os serviços |
| **Migração parada no meio** | o velho e o novo no ar para sempre | ninguém fez o último passo [36][39] | o passo "apagar" tem data e dono desde o início |

O monólito distribuído merece um teste de três perguntas. **Nossa leitura:** um "não" já é sinal.

1. Consigo publicar este serviço **hoje, sozinho**, sem avisar ninguém?
2. Só ele escreve nas suas tabelas?
3. Se ele cair, os outros continuam fazendo alguma coisa útil?

## 9. Como decidir

### 9.1 As opções

Células sem referência são **nossa leitura** das seções anteriores.

| | Ganha | Abre mão de | Confiabilidade do dado | Desempenho | Custo e operação | Time precisa saber |
|---|---|---|---|---|---|---|
| **A. Monólito simples** (etapas 1–2) | velocidade para descobrir se alguém quer | limite ao alcance das mudanças | **alta**: uma transação | **alto**: sem rede | o menor | o básico |
| **B. Monólito modular** (etapa 3) | mudanças contidas; fronteira barata de corrigir | um pouco de velocidade; tudo ainda publica e cai junto | **alta**: uma transação | **alto** | igual ao A | desenhar módulos, manter o vigia |
| **C. Modular + processo separado** (mesmo código, outro processo para o trabalho pesado) | o pesado não trava o leve | resposta na hora para aquele trabalho | alta, se a tarefa for retomável | bom: protege quem atende | um processo a mais | filas e tarefas (cap. 25) |
| **D. Um serviço extraído** (etapas 4–5) | aquela parte escala, falha e publica sozinha | a transação entre as partes | **menor sem trabalho extra**: exige idempotência e reconciliação | pior por chamada [E5]; melhor se a parte precisava de máquina própria | dois deploys, dois bancos, monitoramento | falha parcial |
| **E. Microsserviços** | muitos times trabalhando sem se esperar | simplicidade | eventual [11] | a cauda cresce com a cadeia [E6] | o maior: exige provisionar rápido, monitorar e publicar rápido [46] | operação madura |

Sobre a letra E, Fowler: há um **prêmio** de custo e risco que só compensa em sistema complexo [47].

Um argumento **errado** a favor de D e E: "no monólito não dá para escalar". Dá, rodando várias cópias dele atrás de um balanceador [11]. E para dar mais máquina só ao trabalho pesado existe a opção C, sem separar código nem banco.

### 9.2 Qual prioridade muda a resposta

| Se a sua prioridade é… | Vá para | E aceite |
|---|---|---|
| descobrir se o produto presta | A | reescrever depois |
| **dado sempre certo** (dinheiro, estoque) | B | tudo publica junto |
| **resposta rápida**, mesmo que a confirmação venha depois | C: grava o pedido e um segundo processo confirma | um estado "pendente" visível, e às vezes um "desculpe, acabou" |
| um trabalho pesado não derrubar o resto | C; depois D | um processo a mais |
| isolar risco (arquivo não confiável, segredo) | D | contrato e rede |
| vários times publicando sem se esperar | D, depois E | plataforma e plantão |
| **menor custo mensal** | A ou B | menos isolamento |

**Trocar confiabilidade por desempenho, na loja.** A mesma compra pode ser feita de três jeitos:

| Jeito | O comprador sente | Risco |
|---|---|---|
| Reservar e gravar numa transação (B, etapa 3) | a resposta é definitiva | compras disputam o mesmo banco; no pico, formam fila |
| Aceitar e confirmar depois (C; a etapa 5, que é D, faz isso só quando o estoque não responde) | resposta imediata, "pendente" | às vezes será preciso cancelar |
| Responder com um saldo guardado em cache | muito rápido | pode vender o que não tem |

Nenhum é o certo. Para um curso digital, que não acaba, o segundo é ótimo. Para o último ingresso de um show, o primeiro.

### 9.3 Perguntas para fazer quando uma IA propuser uma arquitetura

**Se ela propuser microsserviços ou um serviço novo:**

1. Qual número, medido hoje, o monólito modular não consegue atender?
2. Quais gravações que hoje estão numa transação só deixarão de estar? O que acontece se a segunda falhar?
3. O que o usuário vê quando a resposta não chega? Mostre o código do "não sei".
4. Toda escrita remota tem chave de idempotência? Qual é?
5. Quais tabelas vão junto? Quem mais as lê?
6. Posso publicar esse serviço sozinho?
7. Quanto custa por mês, e quem acorda se cair?
8. Como desfaço isso em um dia?

**Se ela propuser monólito:**

1. Quais são os módulos, e qual a porta de cada um?
2. O que, automaticamente, reprova um furo na fronteira?
3. Qual número nos faria extrair um serviço?

**Para pedir outra coisa, sabendo o que está trocando:**

- *"Prefiro rapidez à confirmação imediata: aceite o pedido como pendente e confirme depois. Mostre a tela do pendente e o que acontece se for recusado."*
- *"Prefiro confiabilidade: mantenha numa transação só, mesmo que tudo publique junto."*
- *"Prefiro custo baixo: um processo só. Diga qual sinal me faria mudar de ideia."*
- *"Quero isolar esse trabalho, mas sem rede no meio da compra: outro processo, mesmo código, tarefa em fila."*

### 9.4 Um caso inteiro: "a IA propôs um serviço de estoque"

*Os números são inventados para o exercício.*

**A situação.** Uma pessoa cuida da loja: 400 pedidos por dia, um processo, um banco. Às 14h, uma importação da planilha do fornecedor roda por 10 minutos e o site fica lento. A IA propõe: *"Extraia o estoque para um microsserviço com banco próprio. Assim ele escala de forma independente e as falhas ficam isoladas."*

**Passo 1: pedir evidência.**

| Pergunta | Resposta ruim | Resposta boa |
|---|---|---|
| Qual é o p95 da compra? | "fica lento às vezes" | "180 ms no dia; 2.400 ms durante a importação; a meta é 500" |
| O que consome nesses 10 minutos? | "o estoque" | "a CPU do processo vai a 100%; consultas esperando trava: zero" |
| Quantas publicações o estoque esperou? | "microsserviços publicam à parte" | "12 no mês, 3 mexeram em estoque, nenhuma esperou" |
| Quantas quedas vieram do estoque? | "isolar é boa prática" | "uma em 90 dias: a importação esgotou a memória" |

As respostas ruins descrevem microsserviços em geral. As boas descrevem **esta loja**, e mudam o problema: não é o estoque, é **a importação**.

**Passo 2: comparar.**

| Opção | O que muda | Resolve os 2.400 ms? | Custo a mais |
|---|---|---|---|
| **B.** Ficar, e importar em lotes de madrugada | uma tarefa agendada | sim, se puder ser de madrugada | zero de servidor; cerca de 1 dia de trabalho |
| **C.** Importação em outro processo | mesmo código, mesmo banco | sim: a CPU é outra | 1 processo (memória dele na conta mensal); 2 a 3 dias |
| **D.** Serviço de estoque | rede no meio de **toda** compra | sim, mas porque tira a importação do processo, o que C já faz | 1 processo, 1 banco, 1 deploy, alertas; semanas; e para sempre o "não sei" |

Para ter reais, pergunte o preço de um processo e de um banco na sua hospedagem e multiplique.

**Passo 3: escolher.** O fornecedor só manda a planilha às 14h, o que elimina B. **Escolha: C.** D pagaria com a transação da compra por um ganho que C já dá.

**Passo 4: escrever o que viraria a decisão.**

- A espera era por **trava no banco**, não CPU: C não ajuda, porque o banco é o mesmo. Volte a B, com lotes pequenos.
- Outro time assume o estoque, ou um segundo sistema (loja física) precisa dele: D ganha motivo.
- Depois de C, o p95 às 14h continua acima de 500 ms por um mês: reabra a conversa.

**Passo 5: o pedido que contraria a IA.**

> *"Não vamos extrair o estoque. Os dados mostram CPU da importação, sem espera por trava, e nenhuma publicação travada. Mova só a importação para outro processo, com o mesmo código e o mesmo banco, retomável se cair. A compra continua numa transação só: prefiro o dado certo a escalar à parte. Meça o p95 da compra às 14h antes e depois; a meta é 500 ms. Se não atingir, mostre o que está consumindo antes de propor serviço."*

### 9.5 Gatilhos para extrair, e para voltar

Os limites numéricos são **proposta nossa**, para começar a conversa. Calibre com o seu caso.

**Antes de tudo, dois pré-requisitos.** A fronteira já existe no código (porta única, dona das tabelas, vigia verde). E há o básico de operação: criar um servidor em horas, detectar erro, publicar e desfazer rápido [46].

| Extraia quando… | Sinal medido |
|---|---|
| o recurso é diferente | a parte usa CPU ou memória a ponto de piorar o tempo de resposta (p95) das outras |
| o risco é diferente | ela processa entrada não confiável, ou derrubou o resto 2 vezes em 3 meses |
| o ritmo é diferente | ela quer publicar todo dia e espera o resto em metade das vezes |
| o time é diferente | outro time é dono dela de ponta a ponta |

Comece por algo simples e pouco acoplado, para aprender a operar com risco baixo [39].

| Volte para dentro quando… | Sinal |
|---|---|
| a independência não veio | em 3 de 4 publicações, os dois sobem juntos |
| a rede virou o gargalo | mais de metade do tempo da tela é chamada entre os dois |
| o time é o mesmo | uma equipe opera os dois, sempre na mesma versão (como na maioria das instalações do Istio [16]) |

## 10. Na NoctusAI

**Onde estamos, sem enfeite: monólitos modulares publicados em contêineres separados, sobre um banco compartilhado.** O nosso próprio documento de arquitetura usa quase essas palavras (`KNOWLEDGE-BASE/CONTEXT/PATTERNS/architect/architecture-craft-canon.md`, §9). Não são microsserviços. O que conferimos no código em 7/12/2026:

**Código compartilhado.** Os produtos Python instalam a mesma biblioteca e o mesmo framework (`-e seed/lib/backend` e `-e seed/framework/backend` em `products/agents/backend/requirements.txt`). Ganho: consertar uma vez conserta em todos. Preço: é a "biblioteca comum que amarra" da Segment [15], pago de outro jeito, com um repositório só e uma versão só. A Segment também fez isso, e foi além: juntou tudo num serviço só [15]. Nós não.

**Deploy separado.** Cada produto tem o seu contêiner em `deploy/fleet/docker-compose.prod.yml`. Se o programa de um cai, os outros ficam. Mas a independência é parcial: máquina e banco são comuns, e se um deles cai, caem todos.

**Banco compartilhado.** Os produtos dividem o mesmo Postgres, e cada produto usa o seu schema; a separação entre eles é tema do capítulo 40.

**Um produto grande está entre as etapas 2 e 3.** O `social-wiring` tem 29 pastas em `app/modules/`. Rodamos o nosso contador [E8]:

```text
módulos: 29   imports entre módulos: 203   pares ligados: 37
imports que entram num submódulo do outro: 115
pares que dependem um do outro nos dois sentidos: 9
```

Nove pares se importam mutuamente: pelo critério da seção 3.3, são um módulo só com dois nomes. Exemplo: o texto no topo de `certidoes/matriz_custom_rows.py` diz que a dependência com `card_hub` tem um sentido só, mas `certidoes/service.py`, linha 82, o importa. A regra estava escrita; ninguém a vigiava. O documento de arquitetura já registra essa pendência (§9, "open gap").

**Onde extraímos bem.** Dois exemplos seguem a seção 9, e estão no mesmo `docker-compose.prod.yml`:

- **`social-wiring-criacao` é a opção C:** a mesma imagem (o pacote pronto do programa), outro processo, para que gerar vídeo não deixe o atendimento lento. Se morrer, a tarefa é retomada.
- **`transcriber` é a opção D:** um serviço separado por risco e recurso. É o caso fácil: recebe um áudio e devolve texto, sem guardar dado, então não havia transação a perder. Processa arquivos não confiáveis, não recebe credenciais além do próprio token, fica numa rede sem saída e tem limites de CPU e memória.

**Onde já somos distribuídos.** O `agents` chama o `social-wiring` por HTTP em `products/agents/backend/app/clients/social_wiring.py`. O arquivo trata bem a falha nas leituras: prazo de 8 segundos e, em qualquer erro, uma resposta "indisponível", sem derrubar a conversa. Um ponto a observar: ele cria um cliente HTTP novo a cada chamada, o caso caro da seção 7.1.

**O que faríamos primeiro (nossa leitura).** Nada de serviço novo. Ligar o import-linter no `social-wiring` com as violações atuais listadas como exceção e proibir as novas. É o passo mais barato do capítulo.

## 11. Laboratório

**Preparar.** É preciso Python 3.13 (testamos com 3.13.13); os passos 5 e 6 pedem Postgres 16 no PATH.

```bash
cd escola/estudos/arquitetura/codigo/24
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**1. Os mesmos testes em cinco etapas.**

```bash
pytest -q testes
```

*Esperado:* `30 passed`. Dentro do nosso repositório, pelo agente, um guarda desvia o `pytest` para uma fila; no seu terminal ele roda direto.

**2. Leia a evolução como diferença.**

```bash
diff -ru etapa3_modular/loja etapa4_servico/loja
diff -ru etapa4_servico etapa5_corrigido
```

*Procure:* onde sumiu o `con`? Quanto mudou em `pedidos`? *Resposta:* da 3 para a 4, só as duas chamadas ao estoque (4.4). Da 4 para a 5, `criar` e `cancelar` foram reescritas: lidar com o "não sei" custou mais que extrair.

**3. Fure a fronteira.**

```bash
./provar_fronteira.sh
```

*Esperado:* os furos 1 e 2 dão `BROKEN`; o 3 passa. Por quê? *Resposta:* a ferramenta lê `import`, e um `SELECT` é só texto.

**4. Provoque os acidentes.** Antes de rodar, escreva que saldo espera em cada linha.

```bash
python falha/provocar.py
```

*Esperado:* a saída das seções 4.6 e 4.7. Depois rode `python falha/provocar_mais.py` e compare com a tabela da 4.8 (*não executado por nós*).

*Desafio:* em `etapa5_corrigido/servico_estoque/app.py`, apague o `SELECT` que preenche `antes` e todo o bloco `if antes:`. Rode de novo. **O que obtivemos:** o saldo continua certo (4), porque a chave primária de `reservas` recusa a segunda gravação e desfaz a baixa junto. Mas o pedido fica `pendente` para sempre, até depois de reconciliar. A restrição do banco protegeu o dado; só o código devolve a resposta certa. Desfaça a mudança.

**5. O banco como guarda.**

```bash
bash banco/fronteira.sh
```

*Esperado:* `permission denied for table saldos`, e depois a porta pública funcionando. O Postgres é temporário, não abre porta de rede e se apaga no fim.

**6. Divida um banco.**

```bash
bash banco/dividir.sh
```

*Esperado:* a saída da seção 5.2. *Pergunta:* o que aconteceria se o `REVOKE` viesse **depois** do `GRANT` no banco novo? *Resposta:* por um instante os dois bancos aceitariam escrita, e o que entrasse no antigo depois da cópia se perderia. Rode também `bash banco/dividir.sh sabotar`: a virada deve ser cancelada (*não executado por nós*).

**7. Meça.**

```bash
python medir/chamada.py
python medir/cauda.py
python medir/acoplamento.py etapa3_modular/loja loja
```

*Esperado:* números diferentes dos nossos na primeira, com a rede milhares de vezes mais cara; na segunda, os números das seções 7.2 a 7.4 e uma tabela a mais. Na terceira, leia a última linha: quantos pares dependem um do outro nos dois sentidos? Depois aponte o `acoplamento.py` para um projeto seu.

## 12. Autoavaliação

Responda antes de abrir.

<details><summary>1. Dividi o sistema em serviços "receber pedido", "validar", "cobrar", "enviar". O que Parnas diria?</summary>

Que foi um corte pelo fluxograma: cada passo virou um módulo. Uma mudança no formato do pedido atravessa os quatro. Ele sugeriria cortar por decisão que pode mudar: quem sabe como se cobra, quem sabe como se guarda o estoque.
</details>

<details><summary>2. Por que os testes da etapa 4 passaram, se ela está errada?</summary>

Eles verificam o comportamento com a rede funcionando. O defeito está no terceiro resultado, "não sei", que nenhum teste provocava. Em sistema distribuído, é preciso testar a falha de propósito.
</details>

<details><summary>3. O import-linter está verde. Posso extrair o módulo com segurança?</summary>

Ainda não. Ele não vê SQL. Confira se alguém lê ou grava as tabelas do módulo, se há chave estrangeira ou JOIN cruzando, e quais transações envolvem os dois lados.
</details>

<details><summary>4. "A Segment abandonou os microsserviços." Corrija a frase.</summary>

A Segment juntou num serviço os mais de 140 que enviavam dados a destinos externos. Foi uma parte do sistema, e ela registrou o que perdeu: isolamento de falhas e eficiência do cache.
</details>

<details><summary>5. A IA propõe um serviço de notificações com banco próprio. Você está sozinho no projeto. O que pergunta?</summary>

Que número o módulo interno não atende? Se o medo é o envio lento travar a tela, a opção C resolve: outro processo, mesmo código, tarefa em fila. Banco próprio só se houver motivo de risco, recurso ou time.
</details>

<details><summary>6. Por que gravar o pedido como "pendente" antes de chamar o estoque?</summary>

Para sobrar rastro se o programa morrer no meio, e para já existir a chave (o id) que torna a repetição segura. Sem isso, ninguém sabe que há algo a reconciliar.
</details>

## 13. Ligação com o curso

| Aula da versão 1 | O que este capítulo aprofunda |
|---|---|
| **9.4** Monólito, monólito modular, microsserviços | é o capítulo inteiro: a aula dá o mapa; aqui há código, medição e a falha |
| **14.5** Microsserviços na prática | seção 5.3 (gateway, descoberta) e a lista de custos |
| **0.5** KISS e YAGNI | seções 3.1 e 9: cada etapa só com sintoma |
| **7.3** Disponibilidade e noves | a conta da seção 7.2, com a ressalva da própria AWS |
| **7.4** Retry e circuit breaker · **7.5** Idempotência | a falha e a correção (4.6 e 4.7) |

Também: 2.4 e 9.2 (compatibilidade, 5.1), 6.2 (percentis, 7.3), 9.3 (legados, 5.1), 12.3 (falha parcial, 3.4).

Capítulos vizinhos: 13 (transações), 22 (DDD: achar as fronteiras), 23 (camadas), 25 (eventos, saga, outbox), 28 (sistemas distribuídos), 29 (resiliência), 30 (Kubernetes).

## 14. Fontes

### Experimentos

Rodados em 7/12/2026 num Apple M2, macOS 27.2.1, Python 3.13.13, PostgreSQL 16.15, com as versões de `requirements.txt`. Exceção: o E1 rodou numa máquina Linux do GitHub, com as bibliotecas do ambiente de testes do repositório.

| | Experimento | Arquivo |
|---|---|---|
| E1 | os mesmos testes nas cinco etapas | `codigo/24/testes/test_comportamento.py` |
| E2 | três furos na fronteira | `codigo/24/provar_fronteira.sh` |
| E3 | schema e usuário por módulo | `codigo/24/banco/fronteira.sh` |
| E4 | quatro acidentes (os outros três, em `provocar_mais.py`, não foram executados) | `codigo/24/falha/provocar.py` |
| E5 | custo da chamada | `codigo/24/medir/chamada.py` |
| E6 | disponibilidade, cauda e tentativas | `codigo/24/medir/cauda.py` |
| E7 | divisão do banco | `codigo/24/banco/dividir.sh` |
| E8 | imports entre módulos do `social-wiring` | `codigo/24/medir/acoplamento.py` |

### Páginas consultadas

Todas em 7/12/2026.

| | Autor, título, data | Sustenta |
|---|---|---|
| 1 | David L. Parnas, [On the Criteria To Be Used in Decomposing Systems into Modules](https://wstomv.win.tue.nl/edu/2ip30/references/criteria_for_modularization.pdf), CACM, dez. 1972 | ocultação de informação; as duas divisões |
| 2 | Melvin Conway, [How Do Committees Invent?](https://www.melconway.com/Home/Committees_Paper.html), 1968, e [Conway's Law](https://www.melconway.com/Home/Conways_Law.html) | a tese, a recusa, o nome |
| 3 | Edsger Dijkstra, [EWD215](https://www.cs.utexas.edu/~EWD/transcriptions/EWD02xx/EWD215.html), 1968 | o argumento contra o `go to` |
| 4 | IBM, [The IBM System/360](https://www.ibm.com/history/system-360) | 1964; compatibilidade entre máquinas |
| 5 | Werner Vogels, [Amazon's Distributed Computing Manifesto](https://www.allthingsdistributed.com/2022/11/amazon-1998-distributed-computing-manifesto.html), 2022 (documento de 1998) | o problema do acesso direto ao banco |
| 6 | IEEE Computer Society, [Larry L. Constantine](https://history.computer.org/pioneers/constantine.html) | origem de coesão e acoplamento; Mealy e o nome da lei |
| 7 | Brian Foote e Joseph Yoder, [Big Ball of Mud](http://www.laputan.org/mud/mud.html), 1997 | definição e forças |
| 8 | OMG, [CORBA FAQ](https://www.omg.org/corba/faq.htm) | o que é o CORBA; OMG em 1989 |
| 9 | Waldo, Wyant, Wollrath e Kendall, [A Note on Distributed Computing](https://dthain.github.io/distsys-fa21/papers/Waldo1997_Chapter_ANoteOnDistributedComputing.pdf), 1994 | as quatro diferenças; falha parcial |
| 10 | Martin Fowler, [Microservices and the First Law of Distributed Objects](https://martinfowler.com/articles/distributed-objects-microservices.html), 2014 | primeira lei; interface grossa |
| 11 | James Lewis e Martin Fowler, [Microservices](https://martinfowler.com/articles/microservices.html), 2014 | definição, origem do termo, SOA e ESB, dados, escala do monólito |
| 12 | Netflix, [Completing the Netflix Cloud Migration](https://about.netflix.com/en/news/completing-the-netflix-cloud-migration), 2016 | causa, duração |
| 13 | Martin Fowler, [Monolith First](https://martinfowler.com/bliki/MonolithFirst.html), 2015 | começar pelo monólito, e as ressalvas |
| 14 | Stefan Tilkov, [Don't start with a monolith](https://martinfowler.com/articles/dont-start-monolith.html), 2015 | a posição contrária |
| 15 | Alexandra Noonan (Segment), [Goodbye Microservices](https://www.twilio.com/en-us/blog/developers/best-practices/goodbye-microservices), 2018 | o que juntaram, por quê, o que perderam |
| 16 | Craig Box (Istio), [Introducing istiod](https://istio.io/latest/blog/2020/istiod/), 2020 | a volta do plano de controle |
| 17 | Werner Vogels, [Monoliths are not dinosaurs](https://www.allthingsdistributed.com/2023/05/monoliths-are-not-dinosaurs.html), 2023 | Prime Video; evolução da Amazon |
| 18 | Kirsten Westeinde (Shopify), [Deconstructing the Monolith](https://shopify.engineering/deconstructing-monolith-designing-software-maximizes-developer-productivity), 2019 | monólito modular |
| 19 | Gannon McGibbon e Chris Salzberg (Shopify), [A Packwerk Retrospective](https://shopify.engineering/a-packwerk-retrospective), 2024 | o que não funcionou |
| 20 | [connascence.io](https://connascence.io/) e [About](https://connascence.io/pages/about.html) | tipos, medidas, origem em 1992 |
| 21 | Wikipedia, [Cohesion](https://en.wikipedia.org/wiki/Cohesion_(computer_science)) | definição de coesão |
| 22 | import-linter, [Contract types](https://import-linter.readthedocs.io/en/stable/contract_types/) | contratos, módulos privados, exceções |
| 23 | Shopify, [Packwerk: usage](https://github.com/Shopify/packwerk/blob/main/USAGE.md) | o que verifica; lista de pendências |
| 24 | Spring Modulith, [Fundamentals](https://docs.spring.io/spring-modulith/reference/fundamentals.html) e [Verification](https://docs.spring.io/spring-modulith/reference/verification.html) | regras e módulos abertos |
| 25 | ArchUnit, [User Guide](https://www.archunit.org/userguide/html/000_Index.html) | análise do código compilado; congelar |
| 26 | PostgreSQL 16, [Schemas](https://www.postgresql.org/docs/16/ddl-schemas.html) e [Privileges](https://www.postgresql.org/docs/16/ddl-priv.html) | acesso entre schemas |
| 27 | PostgreSQL 16, [CREATE FUNCTION](https://www.postgresql.org/docs/16/sql-createfunction.html) | `SECURITY DEFINER` |
| 28 | Chris Richardson, [Database per service](https://microservices.io/patterns/data/database-per-service.html) e [Shared database](https://microservices.io/patterns/data/shared-database.html) | as formas de guardar o dado |
| 29 | Jeffrey Dean e Luiz Barroso, [The Tail at Scale](https://www.barroso.org/publications/TheTailAtScale.pdf), CACM, 2013 | o exemplo dos 63% |
| 30 | AWS, [Availability with dependencies](https://docs.aws.amazon.com/whitepapers/latest/availability-and-beyond-improving-resilience/availability-with-dependencies.html) | a multiplicação e a ressalva |
| 31 | AWS, [Timeouts, retries, and backoff with jitter](https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter) | "não sei", 243 vezes, prazo pelo percentil |
| 32 | Stripe, [Idempotent requests](https://docs.stripe.com/api/idempotent_requests) | chave de idempotência |
| 33 | IETF, [RFC 9110, §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) | métodos idempotentes |
| 34 | Martin Fowler, [Strangler Fig](https://martinfowler.com/bliki/StranglerFigApplication.html), 2024; Microsoft, [Strangler Fig pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/strangler-fig) | origem; passos e cuidados |
| 35 | Martin Fowler, [Branch By Abstraction](https://martinfowler.com/bliki/BranchByAbstraction.html), 2014 | passos |
| 36 | Danilo Sato, [Parallel Change](https://martinfowler.com/bliki/ParallelChange.html), 2014 | expandir, migrar, contrair |
| 37 | GitHub, [Scientist (README)](https://github.com/github/scientist) | execução paralela e o cuidado com escrita |
| 38 | Praful Todkar, [How to extract a data-rich service from a monolith](https://martinfowler.com/articles/extract-data-rich-service.html), 2018 | passos; uma só cópia gravável |
| 39 | Zhamak Dehghani, [How to break a Monolith into Microservices](https://martinfowler.com/articles/break-monolith-into-microservices.html), 2018 | começar simples; levar o dado; terminar cada passo |
| 40 | PostgreSQL 16, [Logical Replication](https://www.postgresql.org/docs/16/logical-replication.html), [Restrictions](https://www.postgresql.org/docs/16/logical-replication-restrictions.html) e [Explicit Locking](https://www.postgresql.org/docs/16/explicit-locking.html) | cópia de mudanças; sequências; travas |
| 41 | Debezium, [Architecture](https://debezium.io/documentation/reference/stable/architecture.html) | captura de mudanças |
| 42 | Chris Richardson, [API gateway](https://microservices.io/patterns/apigateway.html) e [Client-side discovery](https://microservices.io/patterns/client-side-discovery.html) | gateway e descoberta |
| 43 | Sam Newman, [Backends For Frontends](https://samnewman.io/patterns/architectural/bff/) | BFF |
| 44 | Istio, [The Istio service mesh](https://istio.io/latest/about/service-mesh/) | malha de serviços |
| 45 | Martin Fowler, [Circuit Breaker](https://martinfowler.com/bliki/CircuitBreaker.html) | disjuntor |
| 46 | Martin Fowler, [Microservice Prerequisites](https://martinfowler.com/bliki/MicroservicePrerequisites.html), 2014 | o básico de operação |
| 47 | Martin Fowler, [Microservice Premium](https://martinfowler.com/bliki/MicroservicePremium.html), 2015 | o prêmio; manobra inversa de Conway |
| 48 | Martin Fowler, [Microservice Trade-Offs](https://martinfowler.com/articles/microservice-trade-offs.html), 2015 | fronteiras fortes |
| 49 | Tom Nolle (TechTarget), [The distributed monolith](https://www.techtarget.com/searchapparchitecture/tip/The-distributed-monolith-What-it-is-and-how-to-escape-it), 2021 | sinais do monólito distribuído |
| 50 | HTTPX, [Clients](https://www.python-httpx.org/advanced/clients/) | reaproveitar conexões |
| 51 | Microsoft, [N-tier architecture style](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/n-tier) | camadas físicas |
| 52 | Martin Fowler, [Integration Database](https://martinfowler.com/bliki/IntegrationDatabase.html), 2004 | o banco como ponto de acoplamento |
| 53 | Microsoft, [Microservices architecture style](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/microservices) | rastreio distribuído |
| 54 | Kamil Grzybek, [Modular Monolith: A Primer](https://www.kamilgrzybek.com/blog/posts/modular-monolith-primer) | monólito é uma unidade de deploy, modular ou não |
