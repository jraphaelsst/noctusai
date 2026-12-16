# Aula 3.5 — O problema N+1

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Dados: o básico que ninguém pode pular |
| Duração-alvo | ~11,2 min de narração (≈ 1953 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando"), mais as pausas de interação |
| Objetivo | Ao final, o aluno reconhece o problema N+1 (uma consulta para a lista e mais uma por item) e o corrige com JOIN ou busca em lote, garantindo que o número de consultas não cresça com a lista. Sabe que a correção exige lista limitada (paginação) e reconhece o mesmo padrão entre o app e a API. |
| Pré-requisito | Aulas 3.2 e 3.4 · aula 1.7 (latência e idas e voltas) |
| Fontes (internas, não narradas) | S3 L04 (SQL tuning; N+1 corrigido com JOIN e chaves estrangeiras; insights I1-24, I1-28, I1-52, I1-53) · conhecimento de livro-texto e documentação de ORMs: carregamento preguiçoso vs antecipado, busca em lote com `IN`, contagem agregada, teste de número de consultas · "Da prática" com experiência nossa: o canal do especialista (E1) não cobre N+1 (mapa de necessidades v2, §1) · conhecimento de livro-texto: paginação; contador guardado (dado derivado, aula 3.1); N+1 entre cliente e API e em cache (busca em lote) · S3 L03 (insight I1-41: nunca devolver a coleção inteira) |
| Aplicação de referência | tela de feed listando posts com autor e curtidas (clone de Instagram), real (clone) (ver `../../APLICACOES-DE-REFERENCIA.md`). No exercício, o aluno provoca e corrige o problema. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo (15 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): correção só com lista limitada (paginação, I1-41); contagem cara vira contador guardado na mesma transação (liga à 3.1); "Da prática" ganha o N+1 fora do banco (app → API, cache) e a rota em lote; bloco novo "Com a IA" (acesso escondido em laço/serializador; "correção" com cache); teste com cenário de app → API · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas (`banco-de-perguntas.md`); "Para aprofundar" A1 (como ligar o log de consultas em `sqlite3`, SQLAlchemy, Django, Prisma e PostgreSQL), A2 (o teste que conta consultas: `assertNumQueries` e contador à mão), A3 (o nome da correção em cada ORM), A4 (as contas: consultas e espera, API pelo celular, paralelo não resolve, explosão de linhas do JOIN, lista limitada, contador guardado); pergunta 1 do teste trocada por uma de ler o log (antes era só contar); exercício aponta para A1–A3; 1 termo no glossário; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a peça Cliente mostra a tela de feed de um clone de rede social: posts com autor, uma foto desenhada como forma geométrica e "♥ 12 curtidas" (valores de exemplo). Por trás, entre a peça Servidor (API) e a peça Banco de dados, um contador de consultas sobe: 1, 2, 3… até 41.

**NARRAÇÃO:**
Uma tela de feed com vinte posts. Cada post mostra o autor e o número de curtidas. Parece uma tela simples, e o código que a monta também parece simples.
Mas, por trás, essa tela pode estar fazendo **quarenta e uma** consultas ao banco. Com o mesmo resultado, ela poderia fazer uma ou duas.
Esse é o **problema N mais um**.

### 2. O conceito: uma consulta para a lista, mais uma por item (≈ 1 min 10 s)

**TELA:** um pseudocódigo aparece, linha por linha, com a contagem à direita:

```
posts = buscar_posts(limite = 20)          → 1 consulta
para cada post em posts:
    autor    = buscar_autor(post.autor_id)  → +1
    curtidas = contar_curtidas(post.id)     → +1
```

Embaixo, uma linha do tempo: cada consulta é uma seta de ida e volta entre Servidor (API) e Banco de dados, e as setas se enfileiram uma depois da outra. Um contador soma "41 × 2 ms = 82 ms" (valores de exemplo). Depois, o pseudocódigo é trocado por uma linha só, `post.autor.nome`, que se abre como uma tampa e revela as consultas escondidas.

**NARRAÇÃO:**
O padrão é sempre o mesmo. Primeiro, **uma** consulta busca a lista: os vinte posts. Depois, um laço passa por cada item e faz **mais uma** consulta para cada um: o autor deste post, o autor do próximo, e assim por diante. Uma consulta para a lista, mais N para os itens. Daí o nome: **N mais um**.
No nosso feed ainda tem a contagem de curtidas, então são duas consultas por post: uma, mais quarenta.
Por que isso é tão ruim? Cada consulta é uma **ida e volta** pela rede entre a aplicação e o banco, e elas acontecem uma depois da outra. Se cada uma leva dois milissegundos, as quarenta e uma somam mais de oitenta milissegundos só de espera. E o número cresce com a lista: com cem posts na tela, seriam duzentas e uma consultas.
O pior é que o código não denuncia. Muitas vezes o laço nem aparece. Quem programa escreve algo como "post ponto autor ponto nome", e o **ORM**, aquela camada que transforma tabelas em objetos, vai ao banco escondido, uma vez para cada post. Esse comportamento se chama **carregamento preguiçoso**: o dado só é buscado quando alguém o usa.

### 3. Exemplo real: corrigindo o feed (≈ 1 min)

**TELA:** a linha do tempo de quarenta e uma setas se recolhe numa só. Aparece a consulta:

```sql
SELECT posts.id, posts.legenda, usuarios.arroba,
       (SELECT COUNT(*) FROM curtidas
         WHERE curtidas.post_id = posts.id) AS total_curtidas
FROM posts
JOIN usuarios ON usuarios.id = posts.autor_id
ORDER BY posts.criado_em DESC
LIMIT 20;
```

Depois, a alternativa em duas etapas: "1) os 20 posts" e "2) todos os autores de uma vez: `WHERE id IN (…)`". Contador final: "41 → 1" na primeira forma e "41 → 2" na segunda. A coluna `curtidas.post_id` ganha o rótulo "índice".

**NARRAÇÃO:**
A correção é pedir tudo de uma vez.
A forma clássica é o **JOIN**, que você viu na aula de banco relacional: uma única consulta traz os posts já com o arroba do autor. A contagem de curtidas entra na mesma consulta, calculada para cada post pelo próprio banco. Quarenta e uma idas e voltas viram uma. E, para essa contagem ser rápida, a coluna do post na tabela de curtidas precisa de um índice, como na aula anterior.
A outra forma, que os ORMs costumam oferecer pronta, é buscar **em lote**: primeiro os vinte posts e, depois, numa consulta só, todos os autores daqueles vinte posts de uma vez. São duas consultas, não importa se a lista tem vinte ou duzentos itens. Esse recurso costuma se chamar **carregamento antecipado**.
As duas formas resolvem o problema. O que importa é que o número de consultas **para de crescer** com o tamanho da lista.
E repare que a solução é justamente o básico: relações entre tabelas e chave estrangeira. Um problema de desempenho em produção, resolvido com a ferramenta do primeiro dia.

### 4. O que você abre mão (≈ 1 min)

**TELA:** uma balança. Num prato, "uma consulta grande"; no outro, "duas ou três consultas em lote". Depois, um JOIN de um post com cinco comentários: o resultado mostra a legenda do post repetida em cinco linhas, e as repetições ganham um contorno amarelo. Em seguida, a consulta corrigida perde o `LIMIT 20` e o resultado escorre para fora da tela, com o rótulo "1 consulta, 2 milhões de linhas" (valores de exemplo); o `LIMIT` volta, com a etiqueta "página". Por fim, a tabela posts ganha uma coluna "total_curtidas", ligada por uma moldura tracejada "transação" à tabela curtidas: uma curtida nova e o total novo mudam juntos.

**NARRAÇÃO:**
Juntar tudo também tem preço.
Um JOIN entre um post e os comentários dele repete os dados do post em cada linha de comentário. Com várias relações de um para muitos na mesma consulta, o resultado incha, e às vezes duas ou três consultas em lote saem mais leves do que uma consulta gigante.
E carregar antecipadamente o que a tela nem mostra é desperdício do outro lado.
Outro cuidado: a correção só vale com a lista **limitada**. Um JOIN sem limite numa tabela de milhões de linhas troca milhões de consultas por uma consulta que devolve milhões de linhas. A tela mostra vinte; peça vinte, e o resto vem por página.
E quando a contagem fica cara, porque o post tem milhões de curtidas, muitos sistemas guardam o total numa coluna, atualizada na mesma transação de cada curtida. É o dado derivado guardado da aula 3.1: mais rápido para ler, uma escrita a mais para manter.
A regra, então, não é "sempre uma consulta só". É: **o número de consultas não pode crescer com o tamanho da lista.**

### 5. Da prática (≈ 1 min 5 s)

**TELA:** um log de consultas rolando: a mesma linha `SELECT * FROM usuarios WHERE id = ?` repetida dezenas de vezes, só com o identificador mudando. Um marcador amarelo destaca a repetição. Depois, um teste aparece com o rótulo "esta tela faz no máximo 2 consultas" e um sinal verde. Por fim, a mesma assinatura em outro andar: a peça Cliente faz "GET /usuarios/7", "GET /usuarios/9", "GET /usuarios/12"… para a peça Servidor (API), uma por post; as chamadas se recolhem numa só, "GET /usuarios?ids=7,9,12".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: o N mais um é um dos erros que mais derrubam candidatos em entrevista técnica, e um dos que mais aparecem em sistemas reais. É fácil de cometer porque, com poucos dados, ninguém percebe. Ele aparece em produção, quando a lista cresce.
Para pegar o problema cedo, **ligue o log de consultas** no ambiente de desenvolvimento e olhe quantas consultas cada tela faz. A assinatura é inconfundível: a mesma consulta repetida várias vezes, mudando só o identificador.
Melhor ainda: escreva um teste que falha se a tela passar de um número fixo de consultas. Assim, o problema não volta escondido na próxima mudança.
E saiba que o N mais um não é só coisa de banco. O mesmo desenho aparece quando o app pede a lista à API e depois chama a API de novo para cada autor, ou quando um serviço busca no cache item por item. A correção é a mesma: pedir em lote. Uma rota que aceita vários identificadores de uma vez evita dezenas de idas e voltas pela internet, que custam muito mais do que dois milissegundos.

### 6. Aprofundando (≈ 5 min 10 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Quatro cartões: "A1 · ligar o log de consultas", "A2 · o teste que conta consultas", "A3 · o nome da correção no seu ORM", "A4 · as contas do N+1 e da correção".

**NARRAÇÃO:**
Até aqui, o básico: o que é o N mais um, como corrigir com JOIN ou com busca em lote, e o que isso custa. Agora, vamos aprofundar em quatro partes. No "Da prática", o conselho foi: ligue o log de consultas e escreva um teste que conta. Agora, você aprende a fazer as duas coisas. Depois, o nome da correção em cada ORM. E as contas do N mais um e da correção.

#### A1 — Como ligar o log de consultas

**TELA:** uma lista de interruptores, um por ferramenta, cada um acendendo:
- Python com `sqlite3`: `conexao.set_trace_callback(print)` → imprime cada comando SQL da conexão
- SQLAlchemy (Python): `create_engine(url, echo=True)` → imprime cada consulta
- Django (Python): com `DEBUG = True`, a lista `django.db.connection.queries`; o registro `django.db.backends` em nível `DEBUG` imprime cada uma
- Prisma (JavaScript/TypeScript): `new PrismaClient({ log: ['query'] })`
- PostgreSQL, só em desenvolvimento: `log_min_duration_statement = 0` → toda consulta no log do servidor, com o tempo

**NARRAÇÃO:**
O log de consultas é a lista de cada comando que o seu programa manda ao banco. Onde fica o interruptor depende da ferramenta. Na tela, os mais comuns.
No Python, com o módulo do SQLite, uma função da conexão, "set trace callback", recebe cada comando. Passando "print", ela imprime tudo.
No SQLAlchemy, um ORM do Python, basta criar a conexão com "echo igual a true".
No Django, com o modo de depuração ligado, uma lista guarda as consultas feitas. E o registro do banco, ligado no nível de depuração, imprime cada uma.
No Prisma, do mundo JavaScript, você cria o cliente pedindo o log de "query", consulta.
E no próprio PostgreSQL, só no ambiente de desenvolvimento, uma configuração com o valor zero grava toda consulta no log do servidor, com o tempo.
Se a sua ferramenta não está aqui, pergunte à IA: "como vejo, no log, cada consulta SQL que o meu ORM manda?". E confira ligando e olhando, não pela resposta dela.

**TELA:** um log com `... WHERE id = 7`, `... WHERE id = 9`, `... WHERE id = 12`… A repetição ganha um contorno amarelo e um contador: "20 repetições · lista com 20 itens → achou".

**NARRAÇÃO:**
Como ler: abra a tela uma vez e conte. A assinatura do N mais um é a mesma consulta repetida, mudando só o número no fim. Igual a sete, igual a nove, igual a doze. Se a repetição tem o tamanho da lista, achou.

#### A2 — O teste que conta consultas

**TELA:** um teste no Django:

```python
def test_feed_faz_no_maximo_2_consultas(self):
    with self.assertNumQueries(2):
        self.client.get("/feed")
```

Depois, o teste falhando, com a mensagem `22 != 2 : 22 queries executed, 2 expected` em vermelho.

**NARRAÇÃO:**
O teste guarda o número máximo de consultas de uma tela, e falha se alguém ultrapassar. No Django, ele já vem pronto. Dentro de um bloco "assert num queries dois", ou seja, "confira que foram duas consultas", o teste abre o feed.
Se alguém trouxer o N mais um de volta, o teste falha com uma mensagem como a da tela: vinte e duas consultas feitas, duas esperadas.

**TELA:** a versão à mão, sem Django:

```python
consultas = []
conexao.set_trace_callback(consultas.append)   # cada comando entra na lista
montar_feed(conexao)
assert len(consultas) <= 2, f"{len(consultas)} consultas"
```

Dois avisos: "use uma lista com **vários** itens (com 1 item, o N+1 faz 2 consultas e passa)" e "alguns contadores registram `BEGIN`: ajuste o número à primeira contagem honesta".

**NARRAÇÃO:**
Sem o Django, dá para contar à mão, com o mesmo interruptor da parte A1. Você cria uma lista vazia. Pede para a conexão pôr cada comando nessa lista. Monta o feed. E confere que a lista tem no máximo dois comandos.
Dois cuidados. Primeiro: o teste precisa de uma lista com **vários** itens. Com um item só, o N mais um faz duas consultas, e o teste passa. Segundo: alguns contadores também registram comandos como o "begin", que abre a transação. Então ajuste o número à primeira contagem honesta.

#### A3 — O nome da correção no seu ORM

**TELA:** a tabela:

| ORM | Busca com JOIN (relação para um) | Busca em lote, com `IN` (relação para muitos) |
|---|---|---|
| Django | `select_related("autor")` | `prefetch_related("comentarios")` |
| SQLAlchemy | `joinedload(Post.autor)` | `selectinload(Post.comentarios)` |
| Rails (Active Record) | `includes(:autor)` (o Rails escolhe a forma) | `preload(:comentarios)` |

Depois, dois desenhos: um post com **um** autor (o JOIN não repete nada ✓) e um post com **muitos** comentários (o lote evita repetir o post em cada linha ✓).

**NARRAÇÃO:**
Cada ORM tem um nome para "traga os relacionados junto". Na tela, os nomes para procurar.
No Django: "select related" faz a busca com JOIN, e "prefetch related" faz a busca em lote. No SQLAlchemy: "joined load" e "select in load". No Rails: "includes", em que o próprio Rails escolhe a forma, e "preload", em lote.
A regra prática para escolher. Para cada post existe **um** autor: então o JOIN não repete nada, e é a escolha natural. Para cada post existem **muitos** comentários: então o lote evita repetir o post em cada linha. A próxima parte mostra a conta.

#### A4 — As contas do N+1 e da correção

**TELA:** a fórmula: "consultas = 1 + N × (relações buscadas por item)" e "espera ≈ consultas × tempo de cada ida e volta (uma depois da outra, aula 1.7 §3)". O feed: "1 + 20 × 2 = 41 consultas × 2 ms ≈ 82 ms". Ao lado: "em lote: 1 + 1 por relação = 3 consultas, para 20 ou para 200 posts".

**NARRAÇÃO:**
Agora, as contas.
**A conta básica.** O número de consultas é um, mais N vezes o número de relações buscadas por item. E o tempo de espera é, mais ou menos, o número de consultas vezes o tempo de cada ida e volta, porque elas vão uma depois da outra, como na aula 1.7.
No feed, com vinte posts, buscando o autor e as curtidas: um mais vinte vezes dois, quarenta e uma consultas. A dois milissegundos cada, uns oitenta e dois milissegundos.
Com busca em lote: uma consulta para a lista, mais uma por relação. Três consultas, para vinte ou para duzentos posts.

**TELA:** o celular chamando a API: "1 + 30 chamadas × 80 ms = 2.480 ms" contra "rota em lote: 2 × 80 = 160 ms". Depois, as 30 chamadas disparadas em paralelo: a espera de quem usa encurta, mas o contador do servidor mostra "1.000 pessoas → 30.000 chamadas, em vez de 1.000". Rótulo: "problema de **quantidade**".

**NARRAÇÃO:**
**Fora do banco, o número é o mesmo, e o preço é maior.** Pela internet do celular, uma ida e volta custa dezenas de milissegundos. Uma tela que chama a API uma mais trinta vezes, a oitenta milissegundos cada, espera trinta e uma vezes oitenta: quase dois segundos e meio. Com uma rota em lote, duas vezes oitenta: cento e sessenta milissegundos.
**Disparar tudo ao mesmo tempo não resolve.** Mandar as trinta chamadas em paralelo encurta a espera de quem usa. Mas o servidor recebe as mesmas trinta chamadas. Com mil pessoas abrindo o feed, são trinta mil, em vez de mil. O N mais um é um problema de **quantidade**, não só de espera.

**TELA:** um post com 50 comentários e 8 fotos. Num JOIN só: "50 × 8 = 400 linhas", com o post repetido em todas, em amarelo. Em lote: "1 + 50 + 8 = 59 linhas, em 3 consultas".

**NARRAÇÃO:**
**O JOIN que incha.** Juntar várias relações de um para muitos na mesma consulta multiplica as linhas. Um post com cinquenta comentários e oito fotos, num JOIN só, devolve cinquenta vezes oito: quatrocentas linhas, com o post repetido em todas. Em lote: uma linha do post, mais cinquenta comentários, mais oito fotos. Cinquenta e nove linhas, em três consultas.

**TELA:** o `LIMIT 20` com a etiqueta "página" e uma seta para "aula 2.3: deslocamento ou cursor". Depois, a coluna `total_curtidas` ligada à tabela de curtidas por uma moldura "mesma transação (aula 3.3)", com a regra "guarde se é lido muito mais vezes do que muda (aula 3.1, A1)".

**NARRAÇÃO:**
**A lista limitada.** A página pede só o que a tela mostra: o "limit vinte" que você viu. Como paginar uma lista longa sem ficar lento no fim, por deslocamento ou por cursor, está na aula 2.3.
**O contador guardado.** Quando contar custa caro a cada leitura, a conta de guardar ou recalcular é a da aula 3.1. Guarde o total se ele é lido muito mais vezes do que muda. E mude o total na mesma transação da curtida, como na aula 3.3.

### 7. Com a IA (≈ 1 min 5 s)

#### IA1 — o básico com a IA

**TELA:** o terminal com o Claude Code, como exemplo de assistente. O pedido, em texto: "Monte a tela do feed: os 20 posts mais novos, com o nome do autor de cada um. Diga quantas consultas ela faz." A resposta: um código curto, sem nenhum laço visível, e a frase "a tela faz 1 consulta". Um cartão "confira": "`post.autor.nome` dentro do modelo de página" com um ✗. Embaixo, o log de consultas rolando: `SELECT ... FROM posts`, depois `SELECT ... FROM usuarios WHERE id = 7`, `= 9`, `= 12`…, com o contador "21".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Aqui, o Claude Code, como exemplo. A IA escreve código com N mais um com a mesma facilidade que nós, porque o código ingênuo parece limpo. Peça a tela do feed e pergunte quantas consultas ela faz.
Ela diz: uma. E não há laço nenhum no código. Mas o acesso ao autor se esconde no modelo de página, ou na função que transforma o objeto em JSON. Confira no log, não na palavra dela: vinte e uma consultas, a mesma repetida, mudando só o número.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Corrija o N+1 com o nome certo do nosso ORM e escreva o teste que falha se o feed passar de 2 consultas." Duas respostas ganham ✗ uma de cada vez: "um cache na frente da busca do autor" e "o teste monta o feed com 1 post só". Depois, a correção pedida: `select_related("autor")`, o teste com 20 posts e o log com o contador "2" ✓.

**NARRAÇÃO:**
Agora, aprofundando. Peça a correção com o nome do seu ORM, da parte três, e o teste que conta consultas, da parte dois. Dois erros para pegar.
Desconfie de uma correção que põe um cache na frente: o cache esconde o problema até expirar. A correção de verdade é pedir junto, com JOIN, ou em lote.
E olhe a lista que o teste usa. Se o teste monta o feed com um post só, o N mais um faz duas consultas, e o teste passa. Peça vários itens. Depois, rode você o teste e veja o contador no log.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: N mais um é uma consulta para a lista e mais uma para cada item. Corrija com JOIN ou com busca em lote, e garanta que o número de consultas não cresça com a lista.
Com isso, fechamos o módulo de dados. O próximo é segurança básica, que todo sistema precisa.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você abre a tela "meus pedidos", que mostra 50 pedidos, e o log de consultas mostra `SELECT * FROM pedidos ... LIMIT 50` uma vez e, logo depois, `SELECT nome FROM restaurantes WHERE id = ?` cinquenta vezes, mudando só o número. O que está acontecendo, quantas consultas a tela faz, e como você corrige? *(→ §2, §3, §5)*
2. O app de celular pede à API os 30 posts do feed e depois faz uma chamada `GET /usuarios/{id}` para cada autor. Isso é N+1? O que muda no custo, e como você corrige? *(→ §5)*
3. Por que o problema N+1 quase nunca aparece no computador de quem programa, e sim em produção? *(→ §5)*

<details><summary>Respostas</summary>

1. É o problema N+1: 1 consulta para a lista e mais 50, uma por pedido, 51 no total (a assinatura no log é a mesma consulta repetida, mudando só o identificador). Corrige-se trazendo o nome do restaurante num JOIN com os pedidos (1 consulta) ou buscando todos os restaurantes da página de uma vez, com `WHERE id IN (…)` (2 consultas). (§2, §3, §5)
2. É: 1 chamada para a lista e mais 30, uma por autor. E pior que no banco, porque cada ida e volta passa pela internet do celular, que leva dezenas ou centenas de milissegundos. Corrige-se do mesmo jeito: a API já devolve o autor junto com cada post, ou oferece uma rota em lote, como `GET /usuarios?ids=…`. O número de chamadas para de crescer com a lista. (§5)
3. Porque, com poucos dados, poucas consultas a mais não fazem diferença perceptível. Em produção a lista cresce, e o número de idas e voltas cresce junto. (§5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

Provoque e corrija o problema num clone pequeno, com a ajuda da IA que você usa (no curso, o Claude Code serve de exemplo).

1. Peça à IA um app mínimo de feed, com **SQLite** e um ORM da linguagem que você preferir: tabelas de usuários, posts e curtidas, com dados inventados (pelo menos cinquenta posts).
2. Peça a tela do feed escrita do jeito "ingênuo", com um laço que busca o autor e as curtidas de cada post. **Ligue o log de consultas** (como ligar na sua ferramenta: "Aprofundando", A1) e conte quantas consultas a tela faz.
3. Corrija de duas formas: com um JOIN e com carregamento antecipado do ORM. Conte de novo nas duas (os nomes da correção em cada ORM estão no A3).
4. Escreva (ou peça à IA para escrever) um teste que falhe se a tela passar de 3 consultas. Volte o código para a versão ingênua e veja o teste falhar (como escrever esse teste: A2).
5. Anote numa tabela: consultas antes, consultas depois, e o tempo da tela em cada versão.

Se não puder rodar nada: escreva, em pseudocódigo, a tela "meus pedidos" da aula 3.2 com o problema N+1, e depois a versão corrigida com JOIN.

## Exercício: fechamento do módulo no projeto-espinha (≈ 60 min, fora do vídeo)

**Capacidade nova do módulo 3: o modelo de dados.** Use o seu projeto do curso. Se não tem um, use o padrão, a loja do aluno.

1. **O esquema** (aulas 3.1 e 3.2): escreva as tabelas, com chaves primárias e estrangeiras (ex.: clientes, produtos, pedidos, itens do pedido). Diga onde mora cada estado do projeto.
2. **A transação do pedido** (3.3): escreva a transação que cria o pedido e os itens e baixa o estoque. Diga o que acontece se ela falhar no meio e o que fica fora dela.
3. **Os índices** (3.4): para cada consulta importante (página do produto, "meus pedidos"), diga o índice que ela usa e o custo dele na escrita.
4. **Nenhum N+1** (esta aula): escreva a consulta da página do produto e conte as consultas por página. Escreva um teste que falhe se esse número passar de 2 ("Aprofundando", A2).
5. **A decisão com número.** Feche com uma frase: "a página do produto faz ___ consultas (1 ou 2), porque ___".

Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para gerar as migrações do esquema. Antes de aceitar, explique por que cada índice existe.

## Frase-resumo

> **N+1 é uma consulta para a lista e mais uma para cada item. Corrija com JOIN ou busca em lote: o número de consultas não pode crescer com a lista.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Problema N+1 | uma consulta para buscar a lista e mais uma para cada item dela |
| Ida e volta (*round trip*) | o caminho de uma consulta da aplicação até o banco e da resposta de volta |
| Carregamento preguiçoso (*lazy loading*) | o ORM só busca o dado relacionado quando o código o usa, uma vez por item |
| Carregamento antecipado (*eager loading*) | o ORM busca os dados relacionados de toda a lista de uma vez, antes de serem usados |
| Busca em lote | trazer vários itens numa consulta só, por exemplo com `WHERE id IN (…)` |
| Log de consultas | registro de todas as consultas que a aplicação manda ao banco |
| Paginação | devolver uma lista em pedaços (páginas) de tamanho limitado, em vez de inteira |
| Explosão de linhas do JOIN | quando a mesma consulta junta várias relações de um para muitos, o número de linhas é a multiplicação delas (50 comentários × 8 fotos = 400 linhas por post) |
