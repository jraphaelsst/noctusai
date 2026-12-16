# Banco de perguntas — Aula 3.5 — O problema N+1

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- N+1: uma consulta para a lista, mais uma por item → §2
- ida e volta, em sequência → §2; aula 1.7 §3
- ORM e carregamento preguiçoso (o acesso escondido) → §2, §7
- correção com JOIN → §3; aula 3.2 §2
- busca em lote (`IN`) e carregamento antecipado → §3, A3
- índice na coluna da contagem → §3; aula 3.4
- lista limitada (paginação) → §4; aula 2.3
- contador guardado (dado derivado) → §4; aula 3.1 §4
- a regra: o número de consultas não cresce com a lista → §4
- N+1 entre app e API e no cache; rota em lote → §5
- log de consultas; teste de contagem → §5, A1, A2
- explosão de linhas do JOIN → §4, A4

**2. Números e contas**
- consultas = 1 + N × relações; espera ≈ consultas × ida e volta → §2, A4
- 41 × 2 ms; 201 consultas com 100 posts → §2
- app → API: 31 × 80 ms × 2 × 80 ms → A4
- paralelo: mesma quantidade × usuários → A4
- linhas de um JOIN com duas relações 1:N = produto → A4

**3. Como fazer**
- ligar o log de consultas (`sqlite3`, SQLAlchemy, Django, Prisma, PostgreSQL) → A1
- reconhecer a assinatura no log → §5, A1
- escrever o JOIN com contagem e `LIMIT` → §3
- achar o nome da correção no ORM (`select_related`, `prefetch_related`, `joinedload`, `selectinload`, `includes`, `preload`) → A3
- escrever o teste de contagem (`assertNumQueries`, contador com `set_trace_callback`) → A2

**4. Julgamento**
- JOIN × lote (relação para um × para muitos; explosão de linhas) → §4, A3, A4
- carregar antecipado só o que a tela mostra → §4
- contador guardado quando contar fica caro → §4; aula 3.1 A1
- cache não é correção → §7

**5. Crenças erradas (e o caso que refuta)**
- "o código não tem laço, então não tem N+1" → `post.autor.nome` num modelo de página ou serializador (§2, §7)
- "uma consulta só é sempre o melhor" → o JOIN que incha; o JOIN sem limite (§4, A4)
- "N+1 é coisa do banco" → app → API, cache item por item (§5)
- "funcionou no meu computador" → poucos dados escondem (§5)
- "um cache resolve" → esconde até expirar (§7)
- "disparar as consultas em paralelo resolve" → a quantidade continua a mesma (A4)

**6. Casos reais**
- feed de um clone de rede social (laboratório do exercício) → §1, exercício
- *lacuna que fica:* nenhum caso público datado de queda por N+1; o conteúdo segue com laboratório e experiência nossa

**7. Ligações**
- vem de: aula 1.7 (idas e voltas), aula 2.3 (paginação), aula 2.5 A2 (N+1 no GraphQL), aula 3.1 (dado derivado guardado), aula 3.2 (JOIN, chave estrangeira), aula 3.3 (contador na mesma transação), aula 3.4 (índice)
- vai para: módulo 4 (o próximo), módulo de desempenho e de cache
- confunde-se com: JOIN × carregamento antecipado (os dois corrigem; o lote faz 2 consultas); lentidão por N+1 × lentidão por índice faltando (o log mostra a diferença: muitas consultas rápidas × uma consulta lenta)

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o que é o N+1 e por que ele custa (§2)
- **O2** calcular quantas consultas e quanta espera uma tela faz, antes e depois da correção (§2, A4)
- **O3** encontrar o N+1 ligando e lendo o log de consultas (§5, A1)
- **O4** corrigir com JOIN ou busca em lote, e achar o nome da correção no ORM (§3, A3)
- **O5** decidir entre JOIN, lote, lista limitada e contador guardado (§4, A4)
- **O6** reconhecer o N+1 fora do banco: app → API e cache (§5)
- **O7** proteger a tela com um teste que conta consultas (§5, A2)
- **O8** criticar o código e a "correção" que a IA propõe (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
O modelo da página "meus pedidos" tem só esta linha dentro da lista: `{{ pedido.restaurante.nome }}`. Explique por que essa linha pode gerar uma consulta por pedido, sem nenhum laço explícito no código do servidor.
- *Gabarito:* a lista do modelo é o laço. Com carregamento preguiçoso, o ORM só busca o restaurante quando alguém usa `pedido.restaurante`, e faz isso uma vez para cada pedido: 1 consulta para a lista e mais 1 por item.
- *Erro típico:* "o ORM já trouxe tudo na primeira consulta". Só traz se você pedir (carregamento antecipado ou JOIN).

**P2 · O2 · calcular · → §2, §3, A4**
Uma tela mostra 25 entregas, e cada uma exibe o nome do cliente e o do entregador, buscados um por um. Cada consulta leva 3 ms. Quantas consultas e quanta espera, antes e depois de buscar clientes e entregadores em lote?
- *Gabarito:* antes: 1 + 25 × 2 = **51 consultas** × 3 ms ≈ **153 ms**. Depois: 1 (entregas) + 1 (clientes `IN`) + 1 (entregadores `IN`) = **3 consultas** ≈ **9 ms**, e continuam 3 com 250 entregas.
- *Erro típico:* contar 26 (esquecer que são duas relações por item).

**P3 · O2, O6 · calcular · → A4, §5**
Um app de celular busca a lista de 40 produtos e depois chama a API uma vez por produto para pegar o preço com desconto. Cada ida e volta pela rede do celular leva 70 ms, em sequência. Quanto a tela espera? E com uma rota que aceita todos os identificadores de uma vez?
- *Gabarito:* (1 + 40) × 70 = **2.870 ms**. Com a rota em lote: 2 × 70 = **140 ms**.
- *Erro típico:* fazer 40 × 70 = 2.800 ms e esquecer a chamada da lista. A diferença é pequena aqui, mas mostra se a pessoa entendeu o "+1".

**P4 · O3 · interpretar · → §5, A1**
O log de consultas, ao abrir a tela de um restaurante, mostra:
```
SELECT * FROM pratos WHERE restaurante_id = 9 LIMIT 30
SELECT * FROM categorias WHERE id = 3
SELECT * FROM categorias WHERE id = 5
SELECT * FROM categorias WHERE id = 3
SELECT * FROM categorias WHERE id = 8
... (mais 26 linhas iguais, mudando só o número)
```
O que está acontecendo, quantas consultas a tela faz, e qual é a correção?
- *Gabarito:* N+1: a lista de 30 pratos e mais uma consulta de categoria por prato, **31 consultas** (repare que a categoria 3 é buscada mais de uma vez). Correção: trazer a categoria num JOIN com os pratos, ou buscar todas as categorias da página de uma vez com `WHERE id IN (…)`.
- *Erro típico:* "a tabela de categorias precisa de índice". Cada consulta já é rápida; o problema é a quantidade.

**P5 · O3 · achar · → A1**
Você quer ver cada consulta que o seu app manda ao banco. Onde liga isso se o app usa (a) Python com `sqlite3` puro, (b) SQLAlchemy, (c) Django? E direto num PostgreSQL de desenvolvimento?
- *Gabarito:* (a) `conexao.set_trace_callback(print)`; (b) `create_engine(url, echo=True)`; (c) com `DEBUG = True`, `django.db.connection.queries`, ou o registro `django.db.backends` em nível `DEBUG`. No PostgreSQL: `log_min_duration_statement = 0`, só em desenvolvimento.
- *Erro típico:* perguntar à IA "quantas consultas faz?" e aceitar a resposta. A contagem se vê no log.

**P6 · O4 · diferenciar · → §3, A3**
Diferencie a correção com JOIN da correção por busca em lote: quantas consultas cada uma faz, e quando cada uma é a escolha natural?
- *Gabarito:* JOIN: 1 consulta que já traz os dados relacionados junto de cada linha; natural para relação "para um" (cada post tem um autor), porque não repete nada. Lote: 1 consulta para a lista e 1 por relação, com `WHERE id IN (…)`; natural para relação "para muitos" (comentários), porque não repete o post em cada linha. As duas param de crescer com a lista.
- *Erro típico:* "o lote ainda é N+1, porque faz mais de uma consulta". O número é fixo (2 ou 3), não cresce com N.

**P7 · O4 · achar · → A3**
No Django, a lista de posts mostra o autor (cada post tem um) e as tags (cada post tem várias). Que dois recursos você procura na documentação, e qual vai em cada relação?
- *Gabarito:* `select_related("autor")` para o autor (JOIN, relação para um) e `prefetch_related("tags")` para as tags (busca em lote com `IN`, relação para muitos).
- *Erro típico:* usar `select_related` para as tags. Ele é para relação "para um"; para muitos, o lote é que evita repetir o post.

**P8 · O5 · decidir · → A4, §4**
A página de um imóvel mostra 40 fotos, 12 comentários e 6 corretores. Um colega propõe uma consulta só, com JOIN das três relações. Quantas linhas ela devolve, e o que você propõe?
- *Gabarito:* 40 × 12 × 6 = **2.880 linhas**, com os dados do imóvel repetidos em todas. Em lote: 1 (imóvel) + 40 + 12 + 6 = **59 linhas** em 4 consultas. O lote é melhor aqui: o número de consultas é fixo e o resultado não incha.
- *Erro típico:* somar em vez de multiplicar (58 linhas) e concluir que o JOIN único é ótimo.

**P9 · O5 · refutar · → §4; aula 2.3**
"Corrigi o N+1: agora um JOIN traz todos os posts com os autores, numa consulta só. Pronto." O que falta?
- *Gabarito:* o limite. Sem `LIMIT`, numa tabela com milhões de posts, a consulta única devolve milhões de linhas: troca milhões de consultas por uma consulta gigante. A tela mostra 20; peça 20 e pagine o resto (aula 2.3).
- *Erro típico:* "uma consulta é sempre rápida". O tamanho do resultado também custa.

**P10 · O5 · decidir · → §4; aula 3.1 A1**
O perfil mostra "seguidores", calculado com `COUNT(*)` a cada abertura. Em perfis com milhões de seguidores, a página ficou lenta, mesmo com índice. O que você propõe, e qual o custo?
- *Gabarito:* guardar o total numa coluna (dado derivado guardado), atualizada na mesma transação de cada seguir ou deixar de seguir. A leitura vira uma linha; o custo é uma escrita a mais por seguidor novo, e a obrigação de manter as duas versões iguais (a conferência pega divergências).
- *Erro típico:* "cache com o total". Fica velho até expirar e não resolve a conta cara na hora de refazer.

**P11 · O6 · refutar · → §5**
"N+1 é problema de ORM. Nosso app só fala com a API, nunca com o banco, então não temos." Responda.
- *Gabarito:* o desenho é o mesmo em qualquer andar: o app pede a lista e depois chama a API uma vez por item. E sai mais caro, porque cada chamada passa pela internet (dezenas de milissegundos, não 2 ms). Corrige-se igual: a API devolve os relacionados junto, ou oferece uma rota em lote (`?ids=7,9,12`).
- *Erro típico:* tratar o N+1 como detalhe de banco de dados. É um padrão de idas e voltas.

**P12 · O8 · refutar · → §7, §5**
A IA "resolveu" o N+1 da tela de feed pondo um cache na frente da busca de autor. O tempo caiu. Por que isso não é a correção?
- *Gabarito:* o cache esconde o problema até expirar: no primeiro acesso, ou depois da validade, as N consultas voltam. E buscar no cache item por item ainda é N+1, só que contra o cache. A correção de verdade é pedir em lote.
- *Erro típico:* "se ficou rápido, está resolvido". Medir num momento com o cache cheio não mostra o pior caso.

**P13 · O7 · interpretar · → A2**
O teste da tela de feed (20 posts) falhou na integração com: `AssertionError: 22 != 2 : 22 queries executed, 2 expected`. O que essa mensagem diz, e o que provavelmente mudou no código?
- *Gabarito:* a tela devia fazer 2 consultas e fez 22, ou seja, 20 a mais, uma por post. Alguém voltou a acessar uma relação item a item (por exemplo, um campo novo do autor ou um `post.algo` no serializador) sem carregamento antecipado. O teste fez o trabalho dele: pegou o N+1 antes da produção.
- *Erro típico:* "aumentar o número do teste para 22". Aí o teste para de proteger a tela.

**P14 · O8 · interpretar · → §7, §2**
A IA entregou:
```python
def para_json(post):
    return {"legenda": post.legenda, "autor": post.autor.arroba,
            "curtidas": post.curtidas.count()}

def feed():
    posts = Post.objects.order_by("-criado_em")[:20]
    return [para_json(p) for p in posts]
```
Quantas consultas esse código faz por página, onde o problema se esconde, e o que você pede à IA?
- *Gabarito:* 1 (posts) + 20 (autor) + 20 (contagem de curtidas) = **41**. O problema mora na função que transforma o objeto em JSON, chamada para cada post. Peça: o autor por JOIN ou carregamento antecipado, a contagem na mesma consulta (ou em lote), e um teste que limite o número de consultas.
- *Erro típico:* olhar só a função `feed()`, que faz uma consulta, e concluir que está tudo bem.

**P15 · O1, O2 · refutar · → A4**
"Para acabar com o N+1, basta disparar as 40 consultas em paralelo, em vez de uma depois da outra." Responda.
- *Gabarito:* em paralelo, a espera de quem usa encurta, mas o banco ou a API recebe as mesmas 40 consultas. Com 1.000 pessoas abrindo a tela, são 40.000 em vez de 1.000 ou 2.000. O N+1 é um problema de quantidade; a correção diminui o número, pedindo em lote.
- *Erro típico:* medir só o tempo de uma pessoa e concluir que resolveu.

**P16 · O8 · interpretar · → §7, A2, A3**
A IA entregou a "correção" do feed e mostrou a prova: "teste `test_feed_faz_no_maximo_2_consultas` passou; o feed foi montado com 1 post; agora o autor vem do cache, com validade de 5 minutos". O que essa prova prova, e o que você pede?
- *Gabarito:* quase nada. Com 1 post, o N+1 faz 2 consultas (1 + 1) e passa num teste de "no máximo 2"; a lista precisa de vários itens (por exemplo, 20). E o cache não corrige: esconde o problema até expirar, e no primeiro acesso depois disso as consultas repetidas voltam. Peça a correção com JOIN ou lote, pelo nome do ORM (no Django, `select_related("autor")`), e o teste com 20 posts.
- *Erro típico:* aceitar o "teste passou". O teste só vale com a lista que o N+1 faria crescer.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P15 · O2: P2, P3, P15 · O3: P4, P5 · O4: P6, P7 · O5: P8, P9, P10 · O6: P3, P11 · O7: P13 · O8: P12, P14, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** onde ligar o log, em A1; o `assertNumQueries` e a mensagem dele, em A2; `select_related` × `prefetch_related`, em A3; a multiplicação de linhas, a conta da API e o paralelo, em A4; paginação na aula 2.3 e contador guardado na aula 3.1 A1, as duas anteriores.
- **Todo item do mapa tem seção:** sim; fica a lacuna de caso real datado.
- **Contagem por tipo:** explicar 1 · calcular 2 · achar 2 · diferenciar 1 · decidir 2 · refutar 4 · interpretar 4. **Total: 16.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O8; banco de 15 perguntas. O roteiro ganhou "Para aprofundar" A1 (como ligar o log de consultas), A2 (o teste que conta consultas), A3 (o nome da correção em cada ORM) e A4 (as contas: consultas e espera, API pelo celular, paralelo não resolve, explosão de linhas, lista limitada, contador guardado). O exercício e o fechamento do projeto-espinha pediam "ligue o log" e "escreva um teste que falhe acima de N consultas" sem ensinar como; agora apontam para A1 e A2. Teste da aula: a pergunta 1 (só contar 51 consultas) virou uma de ler o log e corrigir; 2 e 3 mantidas; todas com ponteiros. Narração sem mudança (943 palavras). Nenhum erro de precisão encontrado no conteúdo existente.
- **Lacunas que ficaram:** nenhum caso público datado de incidente por N+1. A frase do "Da prática" sobre entrevistas técnicas ("um dos erros que mais derrubam candidatos") é experiência nossa, não medida.
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§7) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A2 e A3); a abertura do Aprofundando dizia que o log de consultas e o teste que conta viriam no "Da prática", "logo a seguir": agora o §5 vem antes e a ponte diz "o conselho foi"; os ponteiros §7 continuam valendo; nova P16 (interpretar a saída da IA, → §7, A2, A3).
