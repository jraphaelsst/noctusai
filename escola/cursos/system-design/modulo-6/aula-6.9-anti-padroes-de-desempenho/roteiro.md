# Aula 6.9 — Anti-padrões de desempenho

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~10,5 min de narração (≈ 1.843 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação; por bloco: básico, Da prática e fechamento 720 · Aprofundando 850 · Com a IA 273 |
| Objetivo | Ao final, o aluno reconhece seis anti-padrões de desempenho (Busy Database, No Caching, Chatty I/O, Improper Instantiation, Noisy Neighbor, Retry Storm), liga cada um à correção que o módulo ensinou e usa a lista como revisão do próprio projeto; sabe que as novas tentativas se multiplicam numa cadeia (só uma camada tenta de novo) e que toda chamada para fora tem tempo-limite. |
| Pré-requisito | Aulas 6.1 a 6.8 · Aula 3.5 (o problema N+1) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V04` [12:01–13:02] (a consulta monstruosa do painel da diretoria no banco que atende o app) · `E1:V33` [03:30–05:00] (sem cache, o banco repete o mesmo trabalho) · `E1:V11` [17:01–17:30] (o que parecia tempo real era consulta repetida) e [33:31–34:30] (uma conexão nova com o cache para cada usuário) · `E1:V21` [08:30–09:30] (um serviço fora do ar derrubando os outros em cascata) · catálogo de anti-padrões de desempenho do Azure Architecture Center (Busy Database, No Caching, Chatty I/O, Improper Instantiation, Noisy Neighbor, Retry Storm) · S3 L05 + board (G17); insights I2-49, I2-50 · Google SRE book, cap. 22 ("Addressing Cascading Failures": amplificação de novas tentativas entre camadas) e cap. 21 ("Handling Overload": orçamento de tentativas de 10% por cliente) · Google SRE book, cap. 21 ("Handling Overload": orçamento de tentativas por cliente, ~10% das chamadas; usado no A1) · docs do Postgres (`pg_stat_statements`, `pg_stat_activity`) e do Redis (`INFO clients`), usados no A3 · docs da biblioteca `requests` do Python (sem tempo-limite por padrão) · **Checagem de fatos 2026-12-15:** orçamento por cliente "below 10%" e até três tentativas por pedido: Google SRE book, cap. 21 "Handling Overload": https://sre.google/sre-book/handling-overload/ (lido 2026-12-15) |
| Precisão (⚠ do mapa) | a correção do Improper Instantiation é criar uma vez e compartilhar (um cliente ou um pool por processo); compartilhar uma instância é certo desde que ela não guarde estado de um pedido específico |
| Aplicação de referência | o painel administrativo lento de um sistema interno, simulado; um anti-padrão por cena (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Projeto-espinha (G14) | capacidade nova do módulo 6 no projeto do aluno: **orçamento de desempenho** da rota principal (meta em percentil, gargalo medido, uma correção do módulo aplicada e a revisão dos seis anti-padrões) — ver o Exercício |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; são as perguntas P14, P15 e P10 do banco `banco-de-perguntas.md`, que tem 16 perguntas com gabarito |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos e banco de 16 perguntas; correção de precisão na conta das tentativas (§4, TELA e teste: as três camadas que tentam ficam acima do serviço que recebe as 27; "até 3 tentativas" = a primeira e mais duas); Improper Instantiation sem o exagero "cem conexões, até o cache recusar"; Para aprofundar A1 (contar tentativas sem errar; orçamento de tentativas), A2 (tempo-limite em cadeia), A3 (como achar cada anti-padrão), A4 (os outros quatro do catálogo); glossário ganha tentativa × nova tentativa e orçamento de tentativas; ponteiros no teste; narração 798 → 806 palavras · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a tela genérica de um "painel administrativo" de um sistema interno, com o indicador de carregamento girando. Ao lado, seis cartões virados para baixo, numerados de 1 a 6.

**NARRAÇÃO:**
Um painel administrativo de um sistema interno. Ninguém mexeu nele, e ele foi ficando lento, mês a mês.
Quase sempre, a causa é um de poucos erros conhecidos. Eles têm nome: **anti-padrões de desempenho**. Os nomes vêm em inglês, de um catálogo público, e vale conhecê-los assim, porque é como aparecem em revisões e entrevistas.
O catálogo tem dez. Aqui ficam os seis que mais aparecem, um por cena.

### 2. Busy Database e No Caching (≈ 1 min)

**TELA:** cartão 1, "Busy Database": a peça **Banco de dados** com o halo de alerta. Dentro dela, uma consulta enorme se escreve: "faturamento por cidade e categoria · 90 dias · por semana · comparado ao ano anterior" (valores de exemplo). As setas do app, de leitura e de escrita, ficam presas na fila. Correção: a consulta sai do banco do app e vai para uma réplica (Banco tracejado) ou para um resumo calculado antes, num lote. Cartão 2, "No Caching": a mesma consulta "lista de status" repetida mil vezes; correção: a peça **Cache** entra com o anel de TTL.

**NARRAÇÃO:**
Primeiro, o **Busy Database**, o banco ocupado demais. O banco está fazendo trabalho que não é dele. Pode ser regra de negócio escrita dentro dele, ou um relatório pesado. Por exemplo, o faturamento por cidade e categoria dos últimos noventa dias, semana a semana, comparado com o ano anterior, rodando no mesmo banco que atende os pedidos. Essa consulta disputa tudo com o app, e o carrinho de compras fica lento.
A correção: deixar o banco do app fazer o que só ele faz, guardar e buscar. Regra vai para os servidores do app, que escalam fácil. Relatório pesado vai para uma réplica, ou é calculado antes, em lote.
Segundo, o **No Caching**: buscar a mesma coisa no banco mil vezes por minuto. Você já sabe a correção. Cache, com contrato.

### 3. Chatty I/O e Improper Instantiation (≈ 1 min)

**TELA:** cartão 3, "Chatty I/O": o painel lista 50 pedidos (valores de exemplo) e, para cada um, uma setinha separada vai ao banco buscar o cliente: 51 setas. Correção: uma única seta grossa, "uma consulta com todos os clientes". Ao lado, o navegador mandando "tem novidade?" a cada segundo, e a resposta "não" quase sempre. Cartão 4, "Improper Instantiation": cada usuário que chega abre uma conexão nova com a peça **Cache**: 100 usuários, 100 linhas (valores de exemplo). Correção: as 100 linhas viram uma só, compartilhada.

**NARRAÇÃO:**
Terceiro, o **Chatty I/O**, a conversa picada. O painel mostra cinquenta pedidos e, para cada um, faz uma consulta separada para buscar o cliente. São cinquenta e uma idas ao banco. É o problema N mais um, do módulo três. O mesmo vale para a tela que pergunta "tem novidade?" a cada segundo, quando quase nunca tem.
A correção: menos idas, maiores. Uma consulta que traz tudo, ou o servidor avisando quando há novidade.
Quarto, o **Improper Instantiation**: criar de novo, a cada pedido, algo que deveria ser criado uma vez. O caso clássico é abrir uma conexão nova com o banco ou com o cache para cada usuário. Com cem usuários, cem conexões; no pico, milhares, até o cache recusar novas.
A correção: criar uma vez e compartilhar, com um grupo de conexões reaproveitadas. Compartilhar é seguro desde que o objeto não guarde nada de um pedido específico.

### 4. Noisy Neighbor e Retry Storm (≈ 1 min 20 s)

**TELA:** cartão 5, "Noisy Neighbor": vários clientes, cada um com uma cor, dividindo o mesmo Banco. Um deles dispara "exportar 1.000.000 de linhas" (valores de exemplo) e todos os outros ficam lentos. Correção: um limite por cliente e uma **Fila** separada para os trabalhos pesados. Cartão 6, "Retry Storm": um serviço fica lento; cada Cliente tenta de novo na hora, e os pontos se multiplicam até o serviço cair com um ✗. Correção: as novas tentativas se espalham no tempo, com esperas que crescem e uma pitada de acaso, e param depois de um limite. Por fim, uma cadeia: app → serviço A → serviço B → serviço C. O app, A e B fazem "até 3 tentativas" cada (a primeira e mais duas); os contadores sobem "A: 3 → B: 9 → C: 27 chamadas por pedido" (valores de exemplo).

**NARRAÇÃO:**
Quinto, o **Noisy Neighbor**, o vizinho barulhento. Vários clientes dividem o mesmo banco, e um deles exporta um milhão de linhas. Todo mundo fica lento por causa de um só.
A correção: limite por cliente, e trabalho pesado numa fila separada, para não disputar com o resto.
Sexto, o **Retry Storm**, a tempestade de novas tentativas. Um serviço fica lento. Cada cliente que não recebe resposta tenta de novo, imediatamente. A carga dobra, triplica, e o serviço que estava só lento cai de vez.
A correção: tentar de novo com esperas que crescem a cada vez, com um pouco de acaso para os clientes não voltarem todos juntos, e com um limite de tentativas. A aula sete ponto quatro mostra como.
E, como você viu na conta de capacidade da aula cinco ponto quatro, as tentativas se multiplicam em cadeia. Se três camadas, uma chamando a outra, fazem até três tentativas cada, o serviço lá no fundo recebe até vinte e sete chamadas para cada pedido do usuário. Por isso, numa cadeia, só uma camada deve tentar de novo.

### 5. O que você abre mão (≈ 25 s)

**TELA:** os seis cartões virados para cima, em grade. Embaixo de cada um, o preço da correção em tinta: "réplica atrasa", "dado velho", "consulta maior", "estado compartilhado", "limite incomoda", "falha demora a aparecer".

**NARRAÇÃO:**
Cada correção cobra o seu preço: a réplica atrasa, o cache envelhece, o limite incomoda o cliente grande.
Por isso a lista não é para decorar. É para **revisar**: antes de escalar, passe o seu desenho pelos seis e veja se você não está pagando máquina por um erro.

### 6. Da prática (≈ 50 s)

**TELA:** uma cadeia de serviços: Pedido → Estoque → Aviso → Nota fiscal. A Nota fiscal cai com um ✗. O ✗ pula para trás, serviço por serviço, até o Pedido (P14).

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: os anti-padrões andam juntos. Uma cadeia de serviços que se chamam um ao outro e esperam a resposta mostra bem. O sistema da SEFAZ, que autoriza a nota fiscal eletrônica, sai do ar. Quem chamava fica esperando até esgotar o tempo, quem chamava esse também, e a falha anda para trás até derrubar tudo.
E muitas bibliotecas de chamada HTTP vêm, por padrão, sem tempo-limite nenhum: esperam para sempre. Toda chamada para fora precisa de um tempo-limite escrito, e menor que o de quem está esperando por você.
Repare que a fila e o recibo da aula passada cortam essa corrente.

### 7. Aprofundando (≈ 4 min 50 s)

**TELA:** o título "Aprofundando" entra, com quatro cartões numerados: "A1 · contar tentativas numa cadeia", "A2 · tempo-limite em cadeia", "A3 · como achar cada um", "A4 · os outros quatro do catálogo".

**NARRAÇÃO:**
Até aqui, o básico. Agora, as contas e o como fazer.
Como contar tentativas numa cadeia sem errar. Como escolher o tempo-limite de cada camada. Onde olhar para achar cada um dos seis. E os outros quatro nomes do catálogo.

#### A1 — Contar tentativas numa cadeia sem errar

**TELA:** dois cartões com a mesma palavra em destaque. "Até 3 tentativas" = "1 original + 2 novas" → 3. "Tenta de novo até 3 vezes" = "1 original + 3 novas" → 4. Entre os dois, um sinal de "≠".

**NARRAÇÃO:**
Primeiro, a palavra. "Até três tentativas" quer dizer a chamada original e mais duas **novas tentativas**.
"Tenta de novo até três vezes" quer dizer a original e mais três: quatro tentativas.
Leia a configuração com cuidado, porque essa diferença cresce muito numa cadeia.

**TELA:** linhas de vida (P13): app → A → B → C. A fórmula: "chamadas no fundo = tentativas da camada 1 × tentativas da camada 2 × … (uma parcela por camada que tenta)". Os contadores se preenchem (valores de exemplo): "A: até 3", "B: 3 × 3 = 9", "C: 3 × 3 × 3 = 27". Depois, a mesma cadeia com "tenta de novo até 3 vezes": "C: 4 × 4 × 4 = 64", na cor de alerta. O C, que já estava lento, ganha o halo.

**NARRAÇÃO:**
Agora a conta. Numa cadeia em que cada camada chama a de baixo e espera, o serviço lá no fundo pode receber as tentativas de cada camada, multiplicadas umas pelas outras.
Com valores de exemplo: o app chama A, que chama B, que chama C. O app, A e B fazem até três tentativas cada.
A recebe até três chamadas. B, até nove. E C, até vinte e sete, para um único pedido do usuário.
Se a configuração fosse "tenta de novo até três vezes", seriam quatro tentativas por camada, e C receberia até sessenta e quatro.
E o fundo da cadeia é justamente quem está lento.

**TELA:** três regras em cartões. "1 · só uma camada tenta de novo (a mais perto do usuário); as de dentro falham rápido". "2 · esperas que crescem, com acaso, e limite de tentativas (→ aula 7.4)". "3 · orçamento de tentativas": uma barra "chamadas normais de um cliente" e, em cima, uma faixa fina "novas tentativas ≤ ~10%"; quando ela enche, as tentativas param.

**NARRAÇÃO:**
Por isso, três regras.
Uma: **só uma camada tenta de novo**, em geral a mais perto do usuário. As de dentro falham rápido e devolvem o erro.
Duas: **esperas que crescem, com um pouco de acaso**, e um **limite** de tentativas. A aula sete ponto quatro mostra como.
Três: um **orçamento de tentativas**. Além do limite por chamada, um limite para o total. O livro de SRE do Google descreve, por exemplo, deixar as novas tentativas somarem no máximo uns dez por cento das chamadas normais de um cliente. Acima disso, ele para de tentar.
Assim, quando o serviço de baixo vai mal para todo mundo, as tentativas não dobram a carga.

#### A2 — Tempo-limite em cadeia: quem espera menos fica embaixo

**TELA:** um trecho de código Python, primeiro sem e depois com o parâmetro:

```
requests.get(url)              # sem timeout: espera para sempre
requests.get(url, timeout=4)   # desiste em 4 s
```

**NARRAÇÃO:**
Toda chamada para fora precisa de um **tempo-limite** escrito, porque muitas bibliotecas vêm sem nenhum.
A `requests`, do Python, por exemplo, espera para sempre se você não passar o parâmetro `timeout`.

**TELA:** três barras de tempo empilhadas (valores de exemplo): "app: desiste em 10 s", "API → frete: no máximo ~4 s" com ✓. Depois, a versão errada: "API → frete: 15 s", com a parte que passa dos 10 s do app na cor de alerta e o rótulo "trabalho jogado fora: conexão, memória e processo presos". Por fim, uma barra com tentativas: "4 s + espera 1 s + 4 s = 9 s" quase encostando nos "10 s" do app.

**NARRAÇÃO:**
Numa cadeia, o tempo-limite de cada camada tem de ser **menor** que o de quem espera por ela.
Com valores de exemplo: o app desiste depois de dez segundos. A API, que o app chama, precisa responder antes disso. Então ela dá à chamada que faz ao serviço de frete, no máximo, uns quatro segundos.
Se a API desse quinze segundos ao frete, ela continuaria esperando, segurando conexão, memória e processo, por uma resposta que o app já abandonou. É trabalho jogado fora, justo na hora em que o sistema está pior.
E, se a camada também tenta de novo, as tentativas têm de caber dentro do tempo de quem espera. Duas tentativas de quatro segundos, mais uma espera de um segundo entre elas, já são nove segundos. Quase todo o prazo do app.

#### A3 — Como achar cada um: o sintoma e onde olhar

**TELA:** os seis cartões da aula, virados para cima. Cada um se abre, quando a narração chega nele, numa tabela com "o sinal" e "onde olhar":

| Anti-padrão | O sinal | Onde olhar |
|---|---|---|
| Busy Database | processador do banco alto enquanto os servidores do app estão folgados | a lista das consultas que mais tempo somam (no Postgres, a extensão `pg_stat_statements`); procure a consulta enorme ou a função com regra de negócio |
| No Caching | a mesma consulta, com os mesmos parâmetros, entre as mais executadas, buscando um dado que muda pouco | a mesma lista, ordenada pelo número de execuções |
| Chatty I/O | uma tela faz dezenas de consultas, a mesma repetida mudando só o identificador | o log de consultas, uma requisição de cada vez, como na aula 3.5 §5 |
| Improper Instantiation | o número de conexões abertas sobe junto com os usuários; aparecem erros de "limite de conexões" | no Postgres, a visão `pg_stat_activity` (uma linha por conexão); no Redis, o comando `INFO clients`, campo `connected_clients` |
| Noisy Neighbor | todo mundo fica lento ao mesmo tempo que um cliente faz algo grande | uma métrica **por cliente** (consultas, tempo ou linhas por organização); sem ela, o vizinho barulhento é invisível |
| Retry Storm | um serviço recebe mais chamadas do que os usuários fizeram pedidos, com picos logo depois de uma lentidão | a contagem de chamadas recebidas comparada com a de pedidos dos usuários; o mesmo pedido aparecendo várias vezes no log |

**NARRAÇÃO:**
A lista só serve para revisar se você souber onde procurar. Para cada um, o sinal típico e onde olhar.
**Busy Database**: o processador do banco alto, enquanto os servidores do app estão folgados. Olhe a lista das consultas que mais tempo somam. No Postgres, ela vem da extensão `pg_stat_statements`. Procure a consulta enorme, ou a função com regra de negócio.
**No Caching**: a mesma consulta, com os mesmos parâmetros, entre as mais executadas, buscando um dado que muda pouco. É a mesma lista, ordenada pelo número de execuções.
**Chatty I/O**: uma tela faz dezenas de consultas, a mesma repetida, mudando só o identificador. Olhe o log de consultas, uma requisição de cada vez, como na aula três ponto cinco.
**Improper Instantiation**: o número de conexões abertas sobe junto com o número de usuários, e aparecem erros de limite de conexões. No Postgres, a visão `pg_stat_activity` tem uma linha por conexão. No Redis, o comando `INFO clients` mostra o campo `connected_clients`, que conta as conexões.
**Noisy Neighbor**: todo mundo fica lento ao mesmo tempo em que um cliente faz algo grande. Para ver, você precisa de uma métrica **por cliente**: consultas, tempo ou linhas por organização. Sem ela, o vizinho barulhento é invisível.
**Retry Storm**: um serviço recebe mais chamadas do que os usuários fizeram pedidos, com picos logo depois de uma lentidão. Compare a contagem de chamadas recebidas com a de pedidos dos usuários. E procure o mesmo pedido aparecendo várias vezes no log.

#### A4 — Os outros quatro do catálogo

**TELA:** quatro cartões novos entram ao lado dos seis, com o rótulo "Azure Architecture Center: 10 anti-padrões". Um por vez: "Busy Front End → fila e worker (aula 6.8)" · "Extraneous Fetching → pedir só o que a tela mostra: filtro e paginação no banco" · "Monolithic Persistence → usos muito diferentes no mesmo banco" · "Synchronous I/O → processo parado esperando a rede ou o disco".

**NARRAÇÃO:**
O catálogo de anti-padrões de desempenho do Azure Architecture Center tem dez. A aula escolheu seis. Os outros quatro, em uma frase cada, para você reconhecer o nome.
**Busy Front End**: trabalho pesado feito pelos mesmos processos que atendem os pedidos. Eles ficam ocupados e deixam os outros esperando. A correção é a da aula seis ponto oito: fila e worker.
**Extraneous Fetching**: buscar mais dados do que a tela usa. Todas as colunas, todas as linhas, e filtrar no app. A correção: pedir só o que vai mostrar, com filtro e paginação no banco.
**Monolithic Persistence**: guardar no mesmo banco dados com usos muito diferentes, como pedidos, registros de log e arquivos, que disputam o mesmo recurso.
E **Synchronous I/O**: o processo fica parado esperando a rede ou o disco, quando poderia atender outro pedido nesse tempo.

### 8. Com a IA (≈ 1 min 35 s)

**TELA:** o título "Com a IA" entra com dois cartões: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". No canto, um lembrete fixo: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula de novo, desta vez feita com um assistente de IA. Aqui, o Claude Code; serve o que você usa.
A IA executa. Quem julga o que ela devolve é você.

#### IA1 — o básico com a IA

**TELA:** o terminal do Claude Code. O pedido aparece digitado, com o código da rota do painel anexado:

```
> O painel de pedidos está lento e o processador do banco fica em 90%.
> Procure os seis anti-padrões nesta rota. Devo pôr uma máquina maior?
```

A resposta entra (exemplo plausível, resumido):

```
Chatty I/O: a rota busca o cliente de cada pedido numa consulta separada (N+1).
No Caching: a lista de categorias é lida do banco a cada pedido.
Máquina maior: sim, dobre o banco agora; depois revise o código.
Para a chamada ao frete, ponha novas tentativas em cada camada: mais confiável.
```

O cartão "confira" marca: as duas primeiras linhas com ✓; a terceira com ✗ na cor de alerta, "revise antes de comprar máquina (§5)"; a quarta com ✗, "tentativas se multiplicam: só uma camada tenta (§4)".

**NARRAÇÃO:**
Comece pelo básico. Use a lista como revisão: mostre o código da rota e peça que ela procure os seis. Ela é boa nisso.
As duas primeiras linhas estão certas: a conversa picada e a falta de cache.
A terceira inverte a ordem da aula. Antes de escalar, passe o desenho pelos seis, para não pagar máquina por um erro.
E a quarta é uma tempestade esperando para acontecer. Se cada camada tenta de novo, as tentativas se multiplicam na cadeia. Só uma camada deve tentar.

#### IA2 — aprofundando com a IA

**TELA:** um segundo pedido: "> Corrija a rota e escreva a chamada ao serviço de frete." A resposta (trecho):

```
pedidos = Pedido.objects.filter(org_id=org)
for p in pedidos:
    linhas.append((p.id, p.cliente.nome))     # sem consulta aparente

for tentativa in range(5):
    try:
        r = requests.get(URL_FRETE)
        break
    except Exception:
        continue
```

O cartão "confira" acende dois itens, um de cada vez: "consulta dentro do laço, escondida pela biblioteca do banco? ✗ → conte as consultas no log, não no código (A3)"; "chamada sem tempo-limite, com novas tentativas em laço, sem espera? ✗ (A2, A1)". O aluno pede o tempo-limite; a IA devolve `requests.get(URL_FRETE, timeout=15)`, e uma barra mostra "app desiste em 10 s · frete 15 s" com a sobra na cor de alerta: "menor que o de quem espera (A2)".

**NARRAÇÃO:**
Agora, o Aprofundando. Peça a correção e a chamada ao frete. O código que ela mesma escreve costuma trazer dois anti-padrões.
O primeiro é o N mais um escondido. A linha que lê o nome do cliente não tem consulta aparente, mas a biblioteca do banco busca o cliente de cada pedido, um por um. Conte as consultas no log, uma requisição de cada vez, não no código.
O segundo é a chamada para fora sem tempo-limite, com novas tentativas em laço, sem espera e sem limite. A `requests` espera para sempre. E cinco tentativas por camada, numa cadeia de três, viram até cento e vinte e cinco chamadas no fundo.
Peça o tempo-limite, e confira o número. Ela pôs quinze segundos, mas o app desiste em dez. O tempo-limite de cada camada tem de ser menor que o de quem espera por ela.
A IA revisou rápido. Quem conferiu as contas foi você.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o mapa do módulo: vazão, percentis, gargalo, vertical e horizontal, balanceador, cache, CDN, fila, anti-padrões.

**NARRAÇÃO:**
Resumindo: seis nomes, seis correções que você já conhece. Use a lista para revisar antes de comprar máquina.
E assim fecha o módulo de desempenho. No próximo, confiabilidade: o que fazer quando as coisas quebram.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um painel lista 200 clientes e faz uma consulta separada para buscar a cidade de cada um. Qual anti-padrão é esse, e qual é a correção? (→ §3)
2. O app do usuário chama o serviço A, que chama B, que chama C. O app, A e B fazem até 3 tentativas cada (a primeira e mais duas) quando o próximo não responde. C fica lento. Quantas chamadas C pode receber para cada pedido do usuário, e o que você muda? (→ §4, A1)
3. O relatório da diretoria roda no mesmo banco que atende as compras. Qual anti-padrão é esse, e para onde o relatório pode ir? (→ §2)

<details><summary>Respostas</summary>

1. Chatty I/O (o problema N+1): 201 idas ao banco. A correção é uma consulta só, que traz as cidades de todos de uma vez (ver §3).
2. Até 27 (3 × 3 × 3: o app manda até 3 para A, cada uma vira até 3 para B, e cada uma dessas vira até 3 para C): cada tentativa é carga nova em cima de um serviço que já não dá conta, e a cadeia multiplica. Só uma camada deve tentar de novo; as tentativas esperam cada vez mais, com um pouco de acaso, e param depois de um limite. E toda chamada tem um tempo-limite (ver §4, §6 e A1).
3. Busy Database. O relatório vai para uma réplica de leitura ou é calculado antes, em lote, longe do banco que atende o app (ver §2).
</details>

---

## Exercício (≈ 40 min, fora do vídeo) — fecha o módulo no seu projeto

**Projeto-espinha: o seu projeto ganha um orçamento de desempenho.** Use o projeto que você escolheu no começo do curso (ou o clone, se ainda não escolheu).

1. **Meta:** escolha a rota mais importante do projeto e escreva a meta dela no formato da aula 6.2: percentil, lugar de medida e janela.
2. **Medida:** rode o teste de carga (aula 6.1), anote p50, p95, p99 e taxa de erro, e marque o gargalo com a tabela de utilização, saturação e erros (aula 6.3).
3. **Uma correção:** aplique **uma** correção do módulo ao gargalo: máquina maior, cache com contrato, fila com worker idempotente, ou a correção de um anti-padrão. Meça de novo e anote para onde o gargalo foi.
4. **Revisão:** passe o desenho pelos seis anti-padrões. Para cada um, escreva "não tem", "tem, corrigido" ou "tem, fica para depois, porque…".
5. **Com a sua IA:** mostre ao Claude Code, ou à IA que você usa, o código da rota e peça que ela procure os seis anti-padrões. Para cada um que ela apontar, confirme você mesmo no código antes de aceitar, e explique a correção com as suas palavras.
6. Guarde tudo num registro de decisão curto, no projeto: meta, números antes e depois, correção escolhida e o que você aceitou pagar por ela.

## Frase-resumo

> **Seis nomes, seis correções que você já conhece. Antes de comprar máquina, revise o desenho pelos anti-padrões.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Anti-padrão | um erro comum, com nome, que parece razoável e cobra caro depois |
| Busy Database | o banco fazendo trabalho que não é dele (regra de negócio, relatório pesado) |
| No Caching | buscar a mesma coisa de novo e de novo, sem cache |
| Chatty I/O | muitas idas pequenas à rede ou ao banco onde poucas maiores bastariam (inclui o N+1) |
| Improper Instantiation | criar a cada pedido o que deveria ser criado uma vez e compartilhado (conexões, clientes) |
| Grupo de conexões (*pool*) | conexões abertas uma vez e reaproveitadas pelos pedidos |
| Noisy Neighbor | um cliente que consome o recurso compartilhado e deixa os outros lentos |
| Retry Storm | novas tentativas imediatas que multiplicam a carga e derrubam um serviço lento |
| Tempo-limite (*timeout*) | quanto tempo uma chamada espera antes de desistir; sem ele, a espera pode ser infinita |
| Espera crescente com acaso (*backoff* com *jitter*) | esperar cada vez mais entre tentativas, com uma variação aleatória; aprofundado na aula 7.4 |
| Orçamento de desempenho | meta em percentil + medida + gargalo + correção registrada, por rota |
| Tentativa × nova tentativa | "até 3 tentativas" = a primeira chamada e mais duas novas tentativas; "tenta de novo até 3 vezes" = 4 tentativas |
| Orçamento de tentativas (*retry budget*) | limite para as novas tentativas de um cliente, como uma fração das chamadas normais; quando estoura, ele para de tentar |
