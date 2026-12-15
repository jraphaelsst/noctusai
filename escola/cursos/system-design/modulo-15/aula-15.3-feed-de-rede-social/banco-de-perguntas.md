# Banco de perguntas — Aula 15.3 — Projeto: feed de rede social

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte An da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula anterior. Números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**Conceitos**
- o caso testa leitura pesada → §2
- fan-out; montar na leitura (*pull*) × montar na escrita (*push*) → §3
- a lista guarda ids; o post fica numa cópia só (hidratação) → §3, A3
- distribuição de seguidores: a média esconde as contas gigantes → §2, §4
- caminho híbrido; não montar lista para inativos → §4
- ranqueamento: o fan-out monta candidatos → §4
- a lista é cópia derivada; o post é a fonte da verdade → §5; aula 13.1 §2

**Números e contas**
- Twitter 2012: 4,6 mil posts/s (pico > 12 mil), 300 mil leituras/s, 75 seguidores médios, contas com 30 milhões → §2, §3, §4; aula 5.6 §3
- escritas nas listas = posts/s × seguidores médios (345 mil/s; ~900 mil no pico) → §3, A1
- memória = ids × 8 B × usuários ativos × cópias (≈ 1,3 TB no exemplo) → §3, A1
- proporção leituras ÷ posts (~65 no Twitter de 2012) → A1
- limite do híbrido = fatia do ritmo dos workers × atraso aceito → §4, A2
- tempo de remontar as listas de um nó em ritmo limitado → A4

**Como fazer**
- montar a lista num *sorted set* do Redis: `ZADD`, cortar com `ZREMRANGEBYRANK`, ler com `ZREVRANGEBYSCORE … LIMIT` → A3
- hidratar em lote (`MGET`), filtrar o que não voltou (post apagado) → §5, A3
- paginar por cursor (horário do último item, "estritamente menor") → §8, A3; aula 2.3 §4
- remontar no ritmo limitado, priorizando quem está ativo → §5, A4

**Julgamento**
- os dois números que escolhem o desenho: proporção leitura/escrita e distribuição de seguidores → §6
- volume pequeno ou leitura rara → montar na leitura → Teste 1, §3
- onde pôr o limite do híbrido, e o custo de pô-lo baixo demais → A2
- fan-out fora da requisição de publicar (worker) → §3, §8; aula 6.8 §2
- celebridade também no banco: partição própria; top-N entre partições em cache → §6; aula 11.6

**Crenças erradas (e o caso que refuta)**
- "fan-out na escrita é a resposta do feed" → rede interna de 2 mil pessoas; e a conta de 30 milhões → §4, §6, Teste 1
- "a média de 75 seguidores diz o custo de um post" → contas de 30 milhões → §4
- "a lista deve guardar o post inteiro" → a memória multiplica; post apagado/editado fica velho → §3, §5, §8
- "paginar pulando os primeiros itens" → página 2 repete ou perde posts → §8; aula 2.3
- "copiar para os seguidores dentro da requisição de publicar" → quem publica espera milhares de escritas → §8
- "perdeu o cache, perdeu o feed" → cópia derivada, remontável → §5, A4
- "feed é cronológico" → ranqueamento sobre candidatos → §4

**Casos reais**
- Twitter, números públicos de 2012 (via DDIA, cap. 1) → §2, §3
- celebridade em partição própria; top-N em cache (relato de quem escalou rede social, E1) → §6

**Ligações**
- vem de: 15.1 (roteiro), 5.6 (leitura × escrita, Twitter), 6.6 (cache e avalanche), 6.8 (worker), 2.3 (cursor), 3.5 (N+1), 11.5/11.6 (partição e hot spot), 13.1 (cópia derivada)
- vai para: 15.4a (o mesmo empurrão para milhões de telas, em tempo real)
- confunde-se com: *push* do feed (lista pronta) × notificação *push* no celular; hot spot de leitura × fila de fan-out

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar por que o feed testa leitura pesada e o que a proporção leitura/escrita decide.
- **O2** calcular as escritas do fan-out (média e pico), a proporção leitura/escrita e a memória das listas.
- **O3** diferenciar fan-out na escrita e na leitura e decidir entre eles num caso novo.
- **O4** explicar o caminho híbrido e calcular o seu limite.
- **O5** tratar a lista como cópia derivada: remontar no ritmo certo e lidar com post apagado.
- **O6** encontrar e ler as peças do caminho da leitura (ids, hidratação em lote, cursor) e criticar um desenho de IA.

## Banco de perguntas

**B1 · O1 · explicar · → §2, §3**
Explique por que, num caso com 300 mil aberturas de feed por segundo e 4,6 mil posts por segundo, montar o feed na leitura é a escolha cara.
- *Gabarito:* montar na leitura faz o trabalho pesado (buscar os posts de centenas de pessoas, juntar e ordenar) a cada abertura, ou seja, 300 mil vezes por segundo. Montar na escrita paga uma vez por post (dezenas de escritas pequenas, em memória, fora da requisição) e deixa a leitura com uma chave só. Como a leitura acontece dezenas de vezes mais, compensa mudar o trabalho de lado.
- *Erro típico:* "na leitura é caro porque o banco é lento". O problema é a **quantidade** de vezes que o trabalho se repete, não a velocidade de uma consulta.

**B2 · O2 · calcular · → §3, A1**
Uma rede tem 2.000 posts por segundo (pico de 5.000), 150 seguidores médios e 120 mil aberturas de feed por segundo. Calcule as escritas nas listas na média e no pico, e a proporção leitura/escrita.
- *Gabarito:* média 2.000 × 150 = **300 mil escritas/s**; pico 5.000 × 150 = **750 mil/s**. Proporção: 120.000 ÷ 2.000 = **60 leituras por post**. A leitura domina: fan-out na escrita faz sentido, com os workers dimensionados para o pico.
- *Erro típico:* multiplicar as aberturas pelos seguidores (120 mil × 150). O fan-out multiplica os **posts**, não as leituras.

**B3 · O2 · calcular · → §3, A1**
80 milhões de usuários ativos, listas de 600 ids de 8 bytes, 3 cópias de cada dado no cluster. Quanta memória? E se a lista guardasse o post inteiro, com 1 KB cada?
- *Gabarito:* 600 × 8 B = 4,8 KB por lista; × 80 M = 384 GB; × 3 ≈ **1,15 TB**. Com o post inteiro: 600 × 1 KB = 600 KB por lista; × 80 M = 48 TB; × 3 = **144 TB**, umas 125 vezes mais. É por isso que a lista guarda ids, e o post fica numa cópia só.
- *Erro típico:* esquecer as cópias, ou contar todos os usuários cadastrados em vez dos ativos.

**B4 · O4 · calcular · → §4, A2**
Os workers de fan-out fazem 300 mil escritas por segundo. Você aceita que um autor use até 20% disso por no máximo 5 segundos. Qual o limite do híbrido? Quanto levaria o fan-out de uma conta de 12 milhões com essa fatia?
- *Gabarito:* fatia = 300.000 × 0,2 = 60 mil escritas/s; limite = 60.000 × 5 = **300 mil seguidores**. Conta de 12 milhões: 12.000.000 ÷ 60.000 = **200 s** (mais de 3 minutos) → fica de fora do fan-out e é buscada na leitura.
- *Erro típico:* usar o ritmo inteiro dos workers (300 mil × 5 = 1,5 milhão), esquecendo que os posts de todo mundo dividem os mesmos workers.

**B5 · O3 · diferenciar · → §3, §5**
Diferencie fan-out na escrita e fan-out na leitura: quando cada um faz o trabalho, e com o que cada um paga.
- *Gabarito:* na escrita (*push*): o trabalho acontece quando alguém publica (copiar o id para a lista de cada seguidor); paga em memória e em atraso de entrega. Na leitura (*pull*): o trabalho acontece quando alguém abre o feed (buscar, juntar, ordenar); paga em latência e carga a cada abertura.
- *Erro típico:* confundir *push* do feed com notificação *push* no celular. São coisas diferentes: aqui, "push" é empurrar o id para listas no cache.

**B6 · O3 · decidir · → §3, §4, §6**
Um app de notícias tem 40 veículos que publicam, e 10 milhões de leitores que seguem quase todos os 40. Fan-out na escrita, na leitura ou híbrido?
- *Gabarito:* aqui **todo** autor é "celebridade" (cerca de 10 milhões de seguidores cada) e cada leitor segue poucos autores (40). Fan-out na escrita seria 10 milhões de escritas por notícia. Monta-se **na leitura**: guarda-se em cache a lista de posts recentes de cada veículo (40 listas, não 10 milhões) e o feed de cada leitor mistura as listas dos veículos que ele segue. É o caminho da celebridade aplicado a todos.
- *Erro típico:* "leitura domina, então fan-out na escrita". A proporção sozinha não decide; a distribuição de seguidores, aqui extrema, inverte a escolha.

**B7 · O4 · explicar · → §4**
Explique por que buscar os posts das celebridades na hora da leitura não deixa o feed lento, e o que o caminho híbrido custa.
- *Gabarito:* cada pessoa segue poucas celebridades, então são algumas consultas a mais por abertura (às listas dos próprios autores), não centenas. O custo é complexidade: dois caminhos de código que precisam produzir o mesmo feed (§5).
- *Erro típico:* "não fica lento porque está em cache". Ajuda, mas o motivo de fundo é o **número** pequeno de celebridades por leitor.

**B8 · O1 · refutar · → §6; Teste 1**
Um colega diz: "feed se resolve com fan-out na escrita; é a resposta de entrevista". Refute com dois casos.
- *Gabarito:* (1) a rede interna de 2 mil pessoas, que abrem o feed poucas vezes por dia: juntar 50 autores na hora é barato, listas prontas seriam trabalho sem retorno; (2) a conta de 30 milhões: um post vira 30 milhões de escritas. Quem escolhe são dois números: a proporção leitura/escrita e a distribuição de seguidores.
- *Erro típico:* refutar só com a celebridade e concluir "fan-out na leitura é melhor". A resposta é: depende dos dois números.

**B9 · O5 · refutar · → §3, §5, §8**
A IA sugere: "guarde o post inteiro na lista de feed, assim a leitura é uma só, sem buscar nada". Por que não?
- *Gabarito:* a memória multiplica pelo número de seguidores (cada post copiado inteiro em milhares de listas; ver a conta de 48 TB contra 384 GB da B3). E o post copiado fica velho: editado ou apagado, as milhares de cópias continuam lá. Guardando o id, o post apagado é filtrado na hora de mostrar.
- *Erro típico:* "é só invalidar as cópias quando o post muda". São milhares a milhões de cópias por post; invalidar é outro fan-out inteiro.

**B10 · O3 · interpretar · → §2, §3, §6; A1**
Métricas de uma rede de nicho:

| posts/s | aberturas de feed/s | seguidores médios | maior conta |
|---|---|---|---|
| 300 | 1.200 | 40 | 9 mil |

O que essa tabela diz sobre o desenho do feed?
- *Gabarito:* proporção 1.200 ÷ 300 = **4** leituras por post: a leitura não domina muito. Volume pequeno (fan-out seria 300 × 40 = 12 mil escritas/s) e nenhuma conta gigante. Nada pede listas prontas: montar **na leitura**, com índice em (autor, data), é o desenho mais simples, e serve. O híbrido não tem razão de existir sem celebridades.
- *Erro típico:* "12 mil escritas/s é pouco, então fan-out na escrita". Ser barato não basta; com proporção 4, a lista pronta quase não economiza nada e acrescenta peças.

**B11 · O6 · interpretar · → A3**
A primeira página do feed do usuário 7 voltou assim (Redis, `WITHSCORES`, 3 itens para caber aqui):
```
1) "p5521"  2) "1734301200450"
3) "p5519"  4) "1734301188002"
5) "p5502"  6) "1734300950999"
```
Qual o cursor da próxima página, e que comando a busca?
- *Gabarito:* o cursor é o horário do último item, **1734300950999**. Comando: `ZREVRANGEBYSCORE feed:7 (1734300950999 -inf WITHSCORES LIMIT 0 20` (o parêntese exclui o próprio `p5502`). Se chegarem posts novos no topo, a página 2 não muda.
- *Erro típico:* usar `LIMIT 3 20` (deslocamento). É o erro da aula 2.3: post novo empurra a lista e a página 2 repete itens.

**B12 · O5 · achar · → §5, A3**
No caminho da leitura, como você descobre que um post da lista foi apagado, e o que faz com ele?
- *Gabarito:* na hidratação: `MGET post:…` traz os posts em lote, e o apagado volta **vazio** (`nil`) na posição dele. Ele é filtrado e não aparece; a lista não precisa ser corrigida na hora (pode ser limpa depois).
- *Erro típico:* "apagar o id de todas as listas na hora em que o post é apagado". É um fan-out inteiro só para apagar, e desnecessário, porque a hidratação já filtra.

**B13 · O5 · decidir · → §5, A4; aula 6.6 §5**
120 milhões de listas em 8 nós de cache; um nó cai. Você remonta a 5.000 listas por segundo. Quanto tempo leva, e o que os usuários daquele nó veem enquanto isso? Por que não remontar tudo de uma vez?
- *Gabarito:* 120 M ÷ 8 = 15 milhões de listas; 15.000.000 ÷ 5.000 = 3.000 s = **50 minutos**. Enquanto isso, quem abre o app recebe o feed montado na leitura (mais lento, mas certo), e essa montagem regrava a lista; prioridade para quem está ativo, e inativos ficam sem lista. Tudo de uma vez seriam 15 milhões de consultas pesadas no banco ao mesmo tempo: a avalanche.
- *Erro típico:* "os feeds daquele nó se perderam". A lista é cópia derivada; os posts estão no banco.

**B14 · O6 · decidir · → §3, §8; aula 6.8 §2**
A IA propôs: no `POST /posts`, gravar o post e, na mesma requisição, um laço que escreve o id na lista de cada seguidor; só depois responder 201. O que você muda e por quê?
- *Gabarito:* o laço sai da requisição: gravo o post, ponho um evento "post publicado" na fila e respondo 201; um **worker** faz o fan-out. Dentro da requisição, quem publica espera milhares (ou milhões) de escritas, e uma falha no meio deixa o fan-out pela metade sem ninguém para continuar.
- *Erro típico:* "trocar o laço por escritas em paralelo". Fica mais rápido, mas continua dentro da requisição e continua sem retomada.

**B15 · O5 · diferenciar · → §5; aula 13.1 §2**
No feed, qual é o dado original e qual é a cópia derivada? O que muda na hora de uma falha?
- *Gabarito:* original (fonte da verdade): os posts e as relações de quem segue quem, no banco. Derivada: as listas de feed no cache, calculadas a partir deles. Perder a derivada é perder trabalho (remonta-se); perder a original é perder dado. Por isso a lista pode morar só em memória, e o post não.
- *Erro típico:* "a lista é a fonte, porque é o que o usuário vê". O que o usuário vê é calculado; a verdade está nos posts.

**B16 · O4 · explicar · → §6; aula 11.6 §2, §3**
Além da fila de fan-out, onde mais a celebridade quebra o desenho, e qual a saída prática que a aula conta?
- *Gabarito:* no banco: a conta gigante recebe tanto acesso que a partição dela vira ponto quente; a saída é dar a ela uma partição própria, numa máquina maior. E as consultas que atravessam todas as partições (como os 10 posts mais populares do dia) ficam caras: calcula-se uma vez e guarda-se em cache por alguns minutos.
- *Erro típico:* "aumentar o número de partições resolve". A chave da celebridade continua numa partição só; mais partições não dividem uma chave quente.

**B17 · O6 · interpretar · → §8 (IA2), A1, A3**
A IA respondeu: "memória das listas: 800 ids × 8 B × 20 milhões de ativos = 128 GB; paginação: `?offset=20&limit=20`". O cluster de cache guarda cada dado em duas máquinas. O que você corrige nos dois pontos?
- *Gabarito:* Memória: faltaram as cópias, 128 GB × 2 = 256 GB. Paginação: pular itens faz a página 2 repetir ou perder posts quando chegam posts novos; o certo é o cursor (horário + id do último item, "estritamente menor").
- *Erro típico:* achar que o offset só é lento; o problema principal é o resultado errado com a lista mudando.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar).** Narração 860 → 898 palavras: a §4 ganhou a regra de onde pôr o limite do híbrido (o exercício 3 pedia "justifique com uma conta" e a aula não ensinava a conta). "Para aprofundar" A1–A4: as contas do feed com pico, cópias e proporção; o limite do híbrido com exemplo e o custo de pô-lo baixo demais; o caminho da leitura com comandos do Redis (`ZADD`, `ZREMRANGEBYRANK`, `ZREVRANGEBYSCORE`, `MGET`) e o cursor; remontar as listas de um nó no ritmo limitado. Glossário +3 (lista de feed, hidratação, limite do híbrido). Teste: a pergunta 2 (memória) virou cenário de decisão (nó do cache que cai); todas com ponteiro.
- **Precisão:** nenhum erro no conteúdo existente; conferidos 4,6 mil × 75 ≈ 345 mil e 800 × 8 B × 200 M ≈ 1,3 TB.
- **Lacunas que ficaram:** os limites reais do híbrido nas redes grandes não têm fonte pública confiável (marcado [não verificado] no A2; nova busca em 2026-12-15 sem número oficial); a "palestra de 2013" segue só como fonte interna, sem número novo extraído dela.
- **2026-12-15 (decisão do dono: tudo dentro da aula).** O "Para aprofundar" (leitura fora do vídeo) virou a seção narrada §7 "Aprofundando", com as mesmas partes A1… (TELA + NARRAÇÃO, nada de conteúdo perdido); os ponteiros `→ An` continuam valendo e agora apontam para partes narradas. Sem teto de tempo: narração total 1.800 palavras (≈ 10,3 min), dos quais 901 na seção "Aprofundando".
- **2026-12-15 — checagem de fatos:** 0 confirmados novos (os números de 2012 seguem com a fonte DDIA cap. 1), 0 corrigidos, 1 sem fonte (o limite real do híbrido; mantido [não verificado] com o que se tentou).
- **2026-12-15 (ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração).** A §8 "Com a IA" passou a IA1 (o básico com a IA: o pedido, a resposta e o que conferir) e IA2 (aprofundando com a IA: partes A1, A3 e outras aplicadas com a IA, com os erros típicos de antes mantidos). Ponteiros `→ §8` continuam valendo. Nova pergunta B17 (interpretar a saída da IA, → §8 IA2). Narração total 1800 → 2005 palavras (288 na seção "Com a IA").
