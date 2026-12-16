# Aula 5.6 — Leitura vs escrita (o caso Twitter)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Requisitos e estimativas: decidir com números |
| Duração-alvo | ~9,6 min de narração (≈ 1687 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação |
| Objetivo | Ao final, o aluno decide se o trabalho é feito na leitura ou na escrita, a partir da proporção entre leituras e escritas e da distribuição (os casos extremos). |
| Pré-requisito | Aulas 5.3 a 5.5; a aula 0.4 apresentou o caso como trade-off |
| Fontes (internas, não narradas) | DDIA cap. 1, "Describing load" (Twitter, nov. 2012: ~4,6 mil tweets/s em média, mais de 12 mil no pico; ~300 mil leituras de timeline/s; ~75 seguidores em média → ~345 mil entregas/s; contas com mais de 30 milhões de seguidores; meta de entrega em 5 s; solução híbrida) · S2 K3 · E1, vídeo `E1:V04` [03:00–07:31] (assimetria de leitura e escrita; ⚠ abre dizendo que a maioria dos sistemas reais tem mais escrita, e no mesmo trecho mostra o contrário; a aula ensina "a maioria dos sistemas para usuário é de leitura pesada: meça") · E1, vídeo `E1:V27` [09:32–10:30] (10 leituras para 1 escrita) · E1, vídeo `E1:V17` [04:31–05:30] (100 para 1) · apresentações públicas da engenharia do Twitter (2013: linhas do tempo pré-montadas mantidas só para contas ativas), como fonte do desperdício com inativos · **Checagem de fatos 2026-12-15:** inativos fora da entrega e meta de 5 s: High Scalability, "The Architecture Twitter Uses to Deal with 150M Active Users…", 08/07/2013, resumo da palestra "Timelines at Scale" (T3, resumo de terceiro): https://highscalability.com/the-architecture-twitter-uses-to-deal-with-150m-active-users/ (lido 2026-12-15); o texto cita uma conta com 31 milhões de seguidores como exemplo, sem corte numérico, que segue [não verificado] |
| Aplicação de referência | Twitter/X (o caso clássico do fan-out, real) · encurtador de URL (10:1) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 15 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): o desperdício de entregar para inativos; medir a proporção por tabela, não só pelo sistema; bloco novo "Com a IA"; teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (como medir a proporção no banco e na API; as três contas do fan-out; onde pôr o corte da saída híbrida e como a leitura junta os dois lados; pré-calcular × cache); teste: perguntas 2 e 3 (de memória) trocadas por uma de interpretar (estatísticas por tabela) e uma de decidir (inativos), com ponteiros; o exercício 3 passa a apontar o A1; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a balança da aula 0.4 volta, com os dois pratos "trabalhar na leitura" e "trabalhar na escrita". Agora, em vez de equilibrar sozinha, ela espera: sobre ela, o rótulo "qual lado? → faça a conta".

**NARRAÇÃO:**
No módulo zero, o feed do Twitter apareceu como exemplo de troca: montar o feed na hora da leitura ou na hora da escrita.
Agora você já sabe estimar. Então dá para fazer a pergunta certa: qual dos dois lados, e **com que números** se decide?

### 2. O conceito: carteiro ou correio (≈ 1 min 10 s)

**TELA:** duas cenas lado a lado.
- "trabalhar na leitura": cada pessoa vai até o correio e procura, entre todas as cartas, as de quem ela segue. O cartão "escrita" é baixo; o cartão "leitura" é alto.
- "trabalhar na escrita": o carteiro passa e deixa uma cópia da carta na caixa de cada pessoa. O cartão "escrita" fica alto; o cartão "leitura" fica baixo.
(Padrão: altura do cartão = custo, sem números.)

**NARRAÇÃO:**
Pense em cartas.
Num jeito, cada pessoa vai até o correio e procura, no meio de todas as cartas, as que são para ela. Escrever é barato: a carta só é deixada no correio. Ler é caro: cada leitura é uma busca. Isso é **trabalhar na leitura**.
No outro jeito, o carteiro leva uma cópia da carta até a caixa de cada pessoa. Escrever fica caro, porque uma carta vira muitas entregas. Ler fica barato: é só abrir a própria caixa. Isso é **trabalhar na escrita**, ou pré-calcular.
Quando uma escrita vira muitas entregas, chamamos de **fan-out**.
A regra de decisão começa pela proporção. Se as leituras são muito mais frequentes que as escritas, vale pagar na escrita e deixar a leitura barata. Se as escritas dominam, mantenha a escrita barata. E se as duas são parecidas, comece pelo jeito mais simples, trabalhar na leitura, e meça.
Repare também que a caixa de cada pessoa é um **dado derivado**, como no módulo zero: se ela se perder, dá para refazê-la a partir das postagens originais.

### 3. Exemplo real: as contas do Twitter (≈ 1 min 25 s)

**TELA:** um guardanapo com os números publicados pelo Twitter em 2012:
- "postagens: ~4.600/s (mais de 12.000/s no pico)";
- "leituras da linha do tempo: ~300.000/s";
- "seguidores por pessoa, em média: ~75";
- "4.600 × 75 ≈ 345.000 entregas/s";
- "meta: entregar em até 5 s".
Depois, um tile genérico de "usuário-estrela" (sem rosto, sem nome) com "30.000.000 de seguidores": uma única carta explode em uma nuvem de entregas. Por fim, o desenho híbrido: setas de entrega para a maioria e, para a estrela, uma seta tracejada que só é seguida na hora da leitura.

**NARRAÇÃO:**
Agora os números que o Twitter publicou em dois mil e doze.
Postagens: umas quatro mil e seiscentas por segundo em média. Leituras da linha do tempo: umas **trezentas mil por segundo**. Leitura ganha por umas sessenta e cinco vezes.
Trabalhar na leitura significava trezentas mil buscas caras por segundo, cada uma juntando as postagens de dezenas de contas. O sistema não aguentou.
Trabalhar na escrita: cada pessoa tinha, em média, uns setenta e cinco seguidores. Quatro mil e seiscentas postagens vezes setenta e cinco dão umas **trezentas e quarenta e cinco mil entregas por segundo**. Parece muito, mas cada entrega é barata: acrescentar um item numa lista pronta. E a leitura vira abrir a própria caixa.
Só que a média esconde o extremo. Uma conta com trinta milhões de seguidores transforma uma única postagem em trinta milhões de entregas, e a meta era entregar em poucos segundos.
A saída foi **híbrida**: entrega na escrita para quase todo mundo; as contas gigantes ficam de fora e são juntadas na hora da leitura.
A proporção escolheu o lado. **A distribuição** criou a exceção.

### 4. O que você abre mão (≈ 1 min 10 s)

**TELA:** do lado "trabalhar na escrita", aparecem quatro etiquetas em cor de alerta: "cópias ocupam espaço", "a entrega leva alguns segundos", "duas rotas para manter", "caixas de quem nunca abre". Algumas caixas de correio ficam cinza, com poeira, rótulo "sem acesso há 30 dias" (valor de exemplo). Do lado "trabalhar na leitura", uma só: "cada leitura é lenta".

**NARRAÇÃO:**
Trabalhar na escrita custa espaço, porque a mesma postagem existe em milhões de caixas. Custa tempo de entrega: o seguidor pode ver a postagem alguns segundos depois. E a saída híbrida custa complexidade, com duas rotas para manter.
E existe um desperdício escondido: entregar na caixa de quem nunca abre. Se boa parte dos seguidores não entra há um mês, o trabalho feito para eles foi pago e ninguém leu. Por isso, sistemas assim costumam pular os inativos e montar a caixa deles na hora, se um dia voltarem.
Trabalhar na leitura é mais simples, mas cada leitura fica cara. Não existe o lado grátis.

### 5. Da prática: meça a proporção (≈ 1 min 10 s)

**TELA:** três cartões de proporção: "encurtador de URL: 10 leituras : 1 escrita", "venda de ingressos: 100 : 1", "posição dos motoristas: muita escrita" (o exemplo da aula 5.1). Depois, uma tabela de um mesmo sistema, linha por linha: "produtos: 200 : 1" e "registro de eventos: 0 : 1" (valores de exemplo). Depois, uma janela de conversa genérica: "Escreva uma consulta que conte leituras e escritas por tabela no meu banco, na última semana."

**NARRAÇÃO:**
Um conselho de quem projeta esses sistemas: **não presuma a proporção, meça**.
A maioria dos sistemas usados por pessoas lê muito mais do que escreve. Num encurtador, são umas dez leituras para cada link criado. Num site de ingressos, umas cem: as pessoas olham tudo e compram pouco. Ainda assim, até gente experiente às vezes diz o contrário, de memória.
E existem os sistemas que escrevem mais: sensores, registros de eventos, a posição dos motoristas da aula cinco ponto um.
E meça por parte, não só pelo sistema inteiro. Um sistema que lê muito pode ter uma tabela que só recebe escritas, como um registro de eventos, e ela pede o desenho oposto.
O seu banco provavelmente já guarda estatísticas de leitura e escrita por tabela. Peça à IA que você usa para escrever a consulta, e confira se o número faz sentido.
Essa ideia de pré-calcular para a leitura vira uma escada inteira no módulo treze, com o nome de CQRS.

### 6. Aprofundando (≈ 4 min 35 s)

**TELA:** o carteiro e o correio do §2 encolhem para o canto. Entra o título "Aprofundando" e quatro rótulos: A1, A2, A3, A4.

**NARRAÇÃO:**
Até aqui, o básico: trabalhar na leitura ou na escrita, e a saída híbrida do Twitter. Agora, quatro coisas: como medir a proporção de leitura e escrita, as contas que dizem quanto custa entregar na escrita, onde pôr o corte da saída híbrida, e por que pré-calcular não é o mesmo que cache.

#### A1 — Como medir a proporção leitura : escrita

**TELA:** um terminal do PostgreSQL com a consulta:

```sql
SELECT relname                                AS tabela,
       seq_scan + COALESCE(idx_scan, 0)       AS leituras,
       n_tup_ins + n_tup_upd + n_tup_del      AS linhas_escritas
FROM pg_stat_user_tables
ORDER BY leituras DESC;
```

As colunas acendem quando a narração fala delas: `seq_scan` ("leu a tabela inteira"), `idx_scan` ("achou linhas por um índice", aula 3.4), `n_tup_ins`, `n_tup_upd`, `n_tup_del` ("linhas inseridas, alteradas, apagadas"). Uma nota de canto: "MySQL: `performance_schema.table_io_waits_summary_by_table`, colunas `COUNT_READ` e `COUNT_WRITE`".

**NARRAÇÃO:**
"Meça, não presuma." Mas como? Há dois lugares para olhar.
O primeiro é o banco. Os bancos mais usados guardam contadores por tabela. No PostgreSQL, eles ficam numa visão chamada `pg_stat_user_tables`. Uma visão é uma consulta salva que se lê como uma tabela.
Olhe a consulta na tela. `seq_scan` conta as vezes que o banco leu a tabela inteira. `idx_scan`, as vezes que ele achou linhas por um índice. Somadas, dão quantas vezes a tabela foi lida. E as três colunas de baixo contam as linhas inseridas, alteradas e apagadas.
No MySQL, existe uma tabela equivalente, com uma coluna para leituras e outra para escritas.

**TELA:** três cartões de cuidado:
1. "acumulam desde que foram zerados → salve hoje, rode daqui a uma semana, subtraia";
2. "unidades diferentes: leituras = varreduras (uma pode trazer mil linhas) · escritas = linhas → serve para a ordem de grandeza (10:1 ou 1.000:1)";
3. "o que o cache serve não chega ao banco → a proporção real é maior".
Depois, um log de acesso: linhas com `GET` pintadas de uma cor ("leitura"), com `POST`, `PUT`, `PATCH`, `DELETE` de outra ("escrita"), contadas por rota (método: aula 2.2 §3).

**NARRAÇÃO:**
Três cuidados ao ler o resultado.
Primeiro: os contadores **acumulam** desde a última vez que foram zerados. Para ter "a última semana", salve o resultado hoje, rode de novo daqui a uma semana e subtraia.
Segundo: as unidades **não são iguais**. Leituras contam varreduras, e uma leitura pode trazer mil linhas. Escritas contam linhas. A proporção sai aproximada: serve para a ordem de grandeza, dez para um ou mil para um, não para a casa decimal.
Terceiro: o que o cache serve **não chega ao banco**. Se a vitrine já tem cache, o banco vê poucas leituras dela. A proporção real, pedida pelas pessoas, é maior.
O segundo lugar é a API. O log de acesso tem uma linha por requisição, com o método. Conte as linhas com GET, que leem, e as com POST, PUT, PATCH ou DELETE, que escrevem, por rota. Aqui a unidade é a mesma dos dois lados: uma requisição.

#### A2 — Quanto custa o fan-out: três contas

**TELA:** três contas (valores de exemplo):
1. **Entregas por segundo** = escritas/s × seguidores em média → 200 × 150 = **30.000 entregas/s**
2. **Tempo do caso extremo** = seguidores da maior conta ÷ entregas/s → 3.000.000 ÷ 30.000 = **~100 s** (meta: 5 s ✗); a fila das outras postagens trava atrás
3. **Espaço** = entregas por dia × tamanho de cada item → 30.000 × 86.400 ≈ 2,6 bilhões de itens/dia × 8 bytes (só o identificador) ≈ **21 GB por dia**
Por cima das três, um corte: "não entregue para inativos: 60% inativos → −60% de entregas".

**NARRAÇÃO:**
Entregar na escrita, o que se chama de fan-out, tem custo. Antes de escolher, faça três contas.
Primeira: **entregas por segundo**. São as escritas por segundo vezes os seguidores, em média. Duzentas postagens por segundo, com cento e cinquenta seguidores: trinta mil entregas por segundo.
Segunda: **o tempo do caso extremo**. São os seguidores da maior conta, divididos pelas entregas por segundo que o sistema faz. Se ele faz trinta mil entregas por segundo e a maior conta tem três milhões de seguidores, uma postagem dela leva uns cem segundos para chegar a todos. E trava a fila das outras nesse tempo. Se a meta é cinco segundos, essa conta não cabe na entrega.
Terceira: **espaço**. São as entregas por dia vezes o tamanho de cada item da caixa. Trinta mil por segundo dão uns dois bilhões e seiscentos milhões de itens por dia. Por isso a caixa costuma guardar só o **identificador** da postagem, uns poucos bytes. A oito bytes cada, são uns vinte e um gigabytes por dia, contra muito mais se cada cópia levasse o texto e a foto.
E um ajuste corta as três contas: **não entregue para inativos**. Se sessenta por cento dos seguidores não entram há um mês, as entregas caem sessenta por cento.

#### A3 — Onde pôr o corte, e como a leitura junta os dois lados

**TELA:** a conta 2 do A2, virada: "corte = entregas/s × meta de tempo → 30.000 × 5 s = **~150.000 seguidores**". Etiqueta: "número usado pelo Twitter: não publicado na fonte desta aula [não verificado]". Depois, a leitura da linha do tempo em dois trilhos que se juntam por data: (1) "abre a caixa pronta"; (2) "busca agora as postagens recentes das poucas contas gigantes que a pessoa segue".

**NARRAÇÃO:**
Na saída híbrida, as contas grandes ficam fora da entrega. Duas perguntas práticas.
Onde fica o corte? Use a segunda conta, a do caso extremo. O corte é o número de seguidores a partir do qual a entrega estoura a meta de tempo, ou ocupa a fila demais. Com trinta mil entregas por segundo e meta de cinco segundos, contas acima de uns cento e cinquenta mil seguidores já não cabem. O número exato que o Twitter usava não foi publicado na fonte desta aula. O que importa é que o corte sai da conta, não de um palpite.
E como a leitura fica? Quando alguém abre a linha do tempo, o sistema faz duas coisas e junta o resultado por data. Abre a caixa pronta, com o que foi entregue. E busca, na hora, as postagens recentes das poucas contas gigantes que essa pessoa segue. Como são poucas contas por pessoa, essa busca é pequena. A leitura ficou um pouco mais cara, e muito mais barata que buscar tudo.

#### A4 — Pré-calcular não é o mesmo que cache

**TELA:** duas colunas com setas de tempo:
- **cache** (módulo 6): guarda o resultado **depois** de uma leitura → a primeira leitura paga; o dado pode ficar velho até expirar
- **pré-calcular** (esta aula): monta o resultado **na hora da escrita** → nenhuma leitura paga; cada escrita paga
Embaixo das duas: "dado derivado: dá para refazer a partir das postagens (aula 0.2) · fonte da verdade = a postagem, nunca a caixa".

**NARRAÇÃO:**
Por último, uma confusão comum. Pré-calcular e cache deixam a leitura barata, mas funcionam ao contrário.
O cache, que é o assunto do módulo 6, guarda o resultado **depois** de uma leitura, para a próxima. A primeira leitura paga o preço, e o dado pode ficar velho até expirar.
Pré-calcular monta o resultado **na hora da escrita**, antes de alguém pedir. Nenhuma leitura paga o preço; cada escrita paga.
As duas produzem dado derivado: se a caixa ou o cache se perder, dá para refazer a partir das postagens originais, como você viu na aula 0.2. Por isso a fonte da verdade continua sendo a postagem, nunca a caixa.

### 7. Com a IA (≈ 1 min)

#### IA1 — o básico com a IA

**TELA:** um terminal com o Claude Code aberto (exemplo; qualquer assistente de IA serve). O pedido aparece em texto: "Minha rede social tem 200 postagens por segundo e 20.000 leituras da linha do tempo por segundo. Devo trabalhar na leitura ou na escrita? Justifique pela proporção, e diga o que eu abro mão." A resposta entra, curta (exemplo plausível): "A leitura ganha por 100 para 1: vale pagar na escrita e entregar na caixa de cada seguidor. Você abre mão de espaço, de alguns segundos de atraso na entrega, e de simplicidade." Ao lado, um cartão "confira" com três itens que ganham ✓ um a um: "decidiu pela proporção", "fez a conta (20.000 ÷ 200 = 100)", "disse o que se abre mão".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. No curso, o exemplo é o Claude Code; qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Dê as escritas e as leituras por segundo e pergunte de que lado trabalhar, com o que se abre mão.
Confira com a aula. Ela decidiu pela proporção, cem leituras para cada escrita, e não por gosto. E disse o preço: espaço, atraso na entrega e mais complexidade.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Faça a conta do fan-out duas vezes, com a média de 150 seguidores e com a maior conta, de 3 milhões, a 30.000 entregas por segundo. Diga onde pôr o corte da saída híbrida para uma meta de 5 s. E escreva a consulta que mede a proporção por tabela no PostgreSQL." A resposta (exemplo) entra; três trechos ganham ✗, com a correção ao lado:
- "entregue na escrita para todos os usuários" ✗ "e a conta de 3 milhões? 3.000.000 ÷ 30.000 = 100 s, acima da meta (A2, A3)"
- "sistemas sociais escrevem mais do que leem" ✗ "proporção afirmada de memória; meça (§5, A1)"
- "leituras = n_tup_ins + n_tup_upd" ✗ "essas colunas contam escritas; leituras são seq_scan + idx_scan (A1)"

**NARRAÇÃO:**
Agora, aprofundando. Peça a conta do fan-out duas vezes: com a média e com o caso extremo. A diferença entre as duas é o tamanho do problema. Peça também o corte da saída híbrida e a consulta que mede a proporção.
Na revisão, três erros típicos. Primeiro, entrega na escrita para todo mundo, sem perguntar pelo usuário-estrela: três milhões de seguidores levam cem segundos, e a meta era cinco. Segundo, a proporção afirmada de memória, para qualquer lado. Proporção se mede. Terceiro, a consulta com as colunas trocadas, contando escritas como leituras. Rode a consulta e veja se o número faz sentido.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a proporção entre leitura e escrita diz de que lado colocar o trabalho; a distribuição diz onde estão as exceções.
Na próxima aula: o requisito que quase sempre fica de fora da lista. O custo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um app de grupos de estudo entrega cada mensagem na caixa de cada membro do grupo. A média é de 20 membros, mas o maior grupo tem 50.000. Onde está o fan-out, e o que você faria com o grupo gigante? *(→ §2, §3)*
2. A consulta às estatísticas do seu banco devolve, para a última semana: `produtos`: 2.000.000 leituras e 10.000 linhas escritas; `carrinho`: 300.000 leituras e 250.000 linhas escritas; `eventos_de_clique`: 0 leituras e 4.000.000 linhas escritas. Em qual tabela vale pré-calcular na escrita, e em qual o desenho deve manter a escrita barata? *(→ §5, A1)*
3. Um app de notícias entrega cada manchete na caixa de 2 milhões de assinantes. Você mede que 70% deles não abrem o app há mais de 30 dias. O que você muda, e quanto trabalho de entrega isso corta? *(→ §4, A2)*

<details><summary>Respostas</summary>

1. O fan-out é a mensagem que vira uma entrega por membro (uma escrita, muitas operações). Para quase todos os grupos, entregar na escrita é barato (20 entregas). O grupo de 50.000 é o usuário-estrela: cada mensagem dele vira 50.000 entregas. Solução híbrida: esse grupo fica fora da entrega e é lido na hora em que alguém abre a conversa (§2, §3).
2. `produtos` lê 200 vezes mais do que escreve: vale pré-calcular na escrita (o que a vitrine mostra, pronto). `eventos_de_clique` só recebe escritas: mantenha a escrita barata (só acrescentar) e não pré-calcule nada para ela. `carrinho` fica perto de 1:1: comece pelo simples, trabalhar na leitura, e meça. Lembre que leituras servidas por um cache não chegam ao banco (§5, A1).
3. Pare de entregar para os inativos e monte a caixa deles na hora, se voltarem. Os 2 milhões de entregas por manchete caem para 600 mil, um corte de 70% do trabalho da entrega, que era pago sem ninguém ler (§4, A2).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Para cada sistema, diga se ele lê mais ou escreve mais, e estime a proporção: a vitrine de uma loja online; o registro de batimentos de um relógio inteligente; o placar ao vivo de um jogo de futebol; o app que você escolheu na aula 5.1.
2. Escolha o que lê mais. Qual dado você pré-calcularia na escrita para deixar a leitura barata? Qual seria o "usuário-estrela" (o caso extremo) desse sistema?
3. Se você tem um banco com dados reais, peça à IA que você usa uma consulta às estatísticas do banco que mostre leituras e escritas por tabela (o A1 mostra a consulta e como ler o resultado). Antes de rodar, explique o que a consulta faz. A proporção bateu com o seu palpite?

## Frase-resumo

> **A proporção diz de que lado colocar o trabalho; a distribuição diz onde estão as exceções. Meça a proporção, não presuma.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Trabalhar na leitura | calcular o resultado na hora em que alguém pede |
| Trabalhar na escrita (pré-calcular) | deixar o resultado pronto no momento em que o dado chega |
| Fan-out | uma escrita que vira muitas operações (uma postagem → uma entrega por seguidor) |
| Proporção leitura : escrita | quantas leituras acontecem para cada escrita (10:1, 100:1) |
| Distribuição | como a carga se espalha entre os casos; os extremos (a conta gigante) podem dominar |
| Usuário inativo | quem não acessa há muito tempo; entregar na caixa dele é trabalho que ninguém lê |
| Solução híbrida | usar um jeito para a maioria dos casos e outro para as exceções |
| Estatísticas do banco | contadores que o próprio banco mantém, por tabela, de quantas leituras e escritas recebeu |
| Corte (limiar) | o número de seguidores a partir do qual uma conta sai da entrega na escrita |
