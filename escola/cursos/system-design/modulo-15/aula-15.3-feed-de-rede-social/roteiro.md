# Aula 15.3 — Projeto: feed de rede social

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~5,1 min de narração (≈ 898 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno lida com leitura pesada e o problema do fan-out: escolhe entre montar o feed na leitura ou na escrita pela proporção leitura/escrita e pela distribuição de seguidores, e usa o caminho híbrido para as contas com milhões de seguidores; confere se as listas cabem na memória e trata a lista como cópia derivada, remontável a partir dos posts. |
| Pré-requisito | Aula 15.1 · 5.6 (leitura × escrita, o caso Twitter) · 6.6 (cache) · 11.5 e 11.6 (partição e hot spots) |
| Fontes (internas, não narradas) | Fonte principal (o especialista só toca no assunto): DDIA cap. 1, "Describing Load" (números públicos do Twitter, 2012: 4,6 mil posts/s em média, mais de 12 mil no pico, 300 mil leituras de timeline/s, média de 75 seguidores, contas com mais de 30 milhões) · palestra pública da equipe do Twitter sobre timelines (2013) · Alex Xu, *System Design Interview* vol. 1, cap. "Design a news feed system" · E1, vídeo `E1:V26` [32:01–34:30] (a celebridade no próprio shard; top-N entre shards com cache) e `E1:V12` [45:00–46:00] (o mesmo problema em tempo real, para milhões de telas; a conta é nossa) · S1 "Describing load" · S2 K3 · revisão 2026-12-05: Alex Xu (cache de feed com ids, hidratação na leitura); conta de memória nossa |
| Aplicação de referência | Twitter/X e Instagram (reais); na tela, posts e perfis genéricos, a celebridade como um tile de "usuário-estrela" (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: §4 ganha a regra do limite do híbrido (tempo de entrega × atraso aceito, +38 palavras; 860 → 898); "Para aprofundar" A1–A4 (as contas do feed com pico e réplicas, o limite do híbrido com conta, o caminho da leitura com comandos do Redis e cursor, remontar as listas no ritmo limitado); glossário +3; teste: pergunta 2 trocada por cenário de decisão, todas com ponteiro |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.
> O trilho de etapas (P15) fica no topo, com a etapa atual acesa.

### 1. Abertura (≈ 20 s)

**TELA:** um celular abre um app de rede social e o feed aparece cheio, quase instantâneo. Linhas finas saem de cada post do feed para dezenas de perfis diferentes, espalhados pela tela.

**NARRAÇÃO:**
Você abre a rede social e o feed aparece em menos de um segundo. Cada post ali veio de uma pessoa diferente, entre centenas que você segue.
Pergunta da aula: **quando** esse feed foi montado? Na hora em que você abriu o app, ou antes?

### 2. O que o caso testa: leitura pesada (≈ 50 s)

**TELA:** estações "o que testa?" e "estimar" acesas. Dois cartões de altura diferente (padrão P10): "publicar: 4,6 mil/s (pico 12 mil)" baixinho; "abrir o feed: 300 mil/s" muito alto. Nota: "números públicos do Twitter, 2012".

**NARRAÇÃO:**
Este caso testa **leitura pesada**. Os números públicos mais conhecidos são do Twitter, de dois mil e doze.
Publicar: em média, quatro mil e seiscentos posts por segundo, passando de doze mil no pico.
Abrir o feed: **trezentas mil leituras por segundo**.
Ou seja, para cada post escrito, o feed é lido dezenas de vezes. Um desenho que faz o trabalho pesado na hora da leitura vai pagar esse trabalho trezentas mil vezes por segundo.
E existe um segundo número que importa tanto quanto esse: **quantos seguidores cada pessoa tem**. Já, já ele aparece.

### 3. Duas formas de montar o feed (≈ 1 min 30 s)

**TELA:** padrão P3, o mesmo molde com duas variantes. Variante 1, "montar na leitura": o **Cliente** pede o feed; o **Servidor (API)** consulta o **Banco de dados**: "posts de quem eu sigo, ordenados por data"; dezenas de setas saem e voltam, o halo de gargalo (P2) acende no banco. Variante 2, "montar na escrita": um autor publica; o **Servidor (API)** grava o post e entrega a um **worker**, que escreve o id do post na lista de feed de cada seguidor, uma caixinha por seguidor na peça **Cache**. Quando o leitor abre o app, é uma leitura só, de uma chave só. Etiqueta: "75 seguidores em média → ~345 mil escritas/s nas listas (valores públicos de 2012)". Por fim, um guardanapo (valores de exemplo): "800 ids × 8 bytes ≈ 6,4 KB por usuário" · "× 200 milhões de usuários ativos ≈ 1,3 TB" · "→ um cluster de cache resolve".

**NARRAÇÃO:**
Primeira forma: **montar na leitura**. Quando você abre o app, o servidor busca os posts de todo mundo que você segue, junta e ordena. Escrever é barato. Ler é caro, e a leitura é justamente o lado que mais acontece.
Segunda forma: **montar na escrita**, o chamado **fan-out na escrita**. Quando alguém publica, um worker copia o identificador do post para a lista de feed de cada seguidor, guardada em cache. Quando você abre o app, o feed já está pronto: é uma leitura de uma chave só.
O trabalho mudou de lado. Com setenta e cinco seguidores em média, cada post vira setenta e cinco escritas pequenas. Nos números de dois mil e doze, umas trezentas e quarenta e cinco mil escritas por segundo nessas listas. Parece muito, mas é escrita pequena, em memória, fora da requisição de quem publicou.
Repare que a lista guarda só os identificadores. O texto e a foto do post ficam numa cópia só, também em cache, e são buscados na hora de mostrar.
E isso cabe na memória? Uma lista de oitocentos identificadores, a oito bytes cada, ocupa uns seis quilobytes e meio. Para duzentos milhões de usuários ativos, perto de **um vírgula três terabyte**. Não cabe numa máquina, mas cabe com folga num cluster de cache. E só para quem usa o app.

### 4. A celebridade quebra a conta (≈ 1 min 5 s)

**TELA:** um tile de usuário-estrela, genérico, com "30 milhões de seguidores". Ele publica um post e o worker começa a escrever: um contador sobe sem parar, "1… 2… 30.000.000". O halo de alerta acende na fila do worker. Depois, o desenho híbrido: as contas comuns continuam no caminho "escrita"; o usuário-estrela vai para um caminho tracejado "leitura". No momento em que o leitor abre o app, o servidor pega a lista pronta e mistura com os posts recentes das poucas estrelas que ele segue. Por último, os posts misturados passam por um funil "ranqueamento" antes de chegar à tela.

**NARRAÇÃO:**
Agora, a distribuição. A média é setenta e cinco, mas algumas contas têm **trinta milhões** de seguidores.
Um post dessa conta vira trinta milhões de escritas. Enquanto o worker trabalha, uma parte dos seguidores vê o post e outra ainda não. E se ela publicar três vezes seguidas, a fila não esvazia.
A saída é o **caminho híbrido**. Contas comuns usam o fan-out na escrita. As poucas contas gigantes ficam de fora: os posts delas são buscados na hora da leitura e misturados com a lista pronta.
Funciona porque cada pessoa segue poucas celebridades. Na leitura, são algumas consultas a mais, não centenas.
E onde fica o limite? Numa conta: seguidores divididos pelo ritmo dos workers dão o tempo de entrega de um post. Quando esse tempo passa do atraso que o produto aceita, a conta sai do fan-out na escrita.
Uma variação comum ajuda a economizar: não montar lista para quem não abre o app há semanas. Quando essa pessoa voltar, o feed é montado na leitura, uma vez.
Uma precisão: hoje, quase nenhum feed grande é só cronológico. O fan-out monta os **candidatos**, e um ranqueamento escolhe a ordem na hora da leitura. O problema do fan-out continua o mesmo.

### 5. O que você abre mão (≈ 50 s)

**TELA:** três cartões: "na escrita: memória e atraso para quem segue muita gente" · "na leitura: cada abertura custa caro" · "híbrido: dois caminhos de código para manter". Depois, um nó da peça **Cache** cai (✗ "listas perdidas", P14); as listas desse nó são remontadas a partir do **Banco de dados**, num ritmo limitado (etiqueta "a lista é cópia; o post é a fonte da verdade"). Um post apagado some do feed na hora de mostrar, porque a lista só tem o id.

**NARRAÇÃO:**
Montar na escrita paga em memória, porque cada post é copiado muitas vezes, e em atraso, porque a entrega leva tempo. Montar na leitura paga em latência a cada abertura.
O híbrido paga em complexidade: dois caminhos de código, que precisam produzir o mesmo feed.
E a pergunta que um sênior faz: e se o cache das listas perder um nó? As listas são **cópia derivada**; a fonte da verdade são os posts no banco. Perdeu, remonte na leitura e grave de novo, mas num ritmo limitado, senão milhões de feeds caem no banco ao mesmo tempo. O mesmo raciocínio cobre o post apagado: como a lista guarda só o identificador, ele é filtrado na hora de mostrar.

### 6. Da prática (≈ 40 s)

**TELA:** um banco com partições P0, P1, P2; uma quarta partição, maior, rotulada com o tile do usuário-estrela. Depois, as três partições respondendo a uma consulta "10 posts mais populares", com o resultado parando num **Cache** com relógio de 5 min.

**NARRAÇÃO:**
Quem já escalou rede social conta que a celebridade também quebra o banco: a conta gigante recebe tanto acesso que pode ganhar uma partição só dela, numa máquina maior.
E consultas que atravessam todas as partições, como os dez posts mais populares do dia, ficam caras. A saída prática é calcular uma vez e guardar em cache por alguns minutos.
A regra que fica: **não decore fan-out na escrita como resposta**. Pergunte a proporção entre leitura e escrita e a distribuição de seguidores. São esses dois números que escolhem o desenho.

### 7. Com a IA (≈ 35 s)

**TELA:** uma janela de chat genérica, sem marca, propõe um desenho de feed. Três pontos ganham marca de falha (P14), um por vez: "copia para os seguidores dentro da requisição de publicar" · "lista guarda o post inteiro" · "página 2 = pular os 20 primeiros". Ao lado, as correções: "worker, fora da requisição" · "lista guarda ids" · "cursor".

**NARRAÇÃO:**
Peça à IA que você usa as contas do fan-out com os seus números e o limite do caminho híbrido. Depois, revise três erros comuns.
Ela costuma fazer a cópia para os seguidores **dentro** da requisição de publicar: quem publica espera milhares de escritas. Ela costuma guardar o post inteiro na lista, e a memória multiplica. E costuma paginar o feed pulando os primeiros itens; com posts novos chegando, a página dois repete ou perde posts. Feed pede **cursor**, como na aula 2.3.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: quando a leitura domina, monte o feed na escrita; quando uma conta tem milhões de seguidores, busque os posts dela na leitura e misture.
Na próxima aula: o mesmo empurrão para milhões de telas, só que em tempo real, num placar ao vivo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Uma rede interna de empresa tem 2 mil pessoas, cada uma segue umas 50, e o feed é aberto poucas vezes por dia. Você monta o feed na escrita ou na leitura? Por quê? (→ §2, §3, §6)
2. Um dos dez nós do cache das listas de feed cai às 20h, no horário de pico. O que se perdeu de verdade, e como você remonta sem derrubar o banco? (→ §5, A4)
3. No caminho híbrido, por que misturar os posts das celebridades na leitura não deixa o feed lento? (→ §4)

<details><summary>Respostas</summary>

1. Na leitura (§2, §3, §6). O fan-out na escrita compensa quando a leitura é muito mais frequente que a escrita e o volume é grande; aqui, juntar os posts de 50 pessoas na hora é barato, e manter listas prontas seria trabalho e memória sem retorno. São os dois números da aula (proporção e distribuição) que decidem.
2. Nada de verdade (§5): as listas são cópia derivada; os posts, a fonte da verdade, estão no banco. Os usuários daquele nó passam a ter o feed montado na leitura e regravado no cache, mas num ritmo limitado (A4), priorizando quem abre o app agora e deixando de fora quem está inativo; sem limite, milhões de remontagens caem no banco ao mesmo tempo.
3. Porque cada pessoa segue poucas celebridades (§4); são poucas consultas a mais na leitura, não centenas.
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha uma rede que você usa. Estime (valores de exemplo): posts por segundo, aberturas de feed por segundo e a média de seguidores. Qual a proporção leitura/escrita?
2. Calcule quantas escritas por segundo o fan-out na escrita geraria. Isso cabe em memória? Quanto ocuparia uma lista de 800 ids por usuário ativo?
3. Defina o limite do caminho híbrido: a partir de quantos seguidores uma conta sai do fan-out na escrita? Justifique com uma conta.
4. Peça à IA que você usa para propor outro limite e compare. Explique, com as suas palavras, qual dos dois você escolheria.

## Frase-resumo

> **Quando a leitura domina, monte o feed na escrita; quando a conta é gigante, busque na leitura e misture.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Feed (timeline) | a lista de posts de quem você segue, em ordem |
| Fan-out | um evento que se espalha para muitos destinos (um post para muitos seguidores) |
| Fan-out na escrita (*push*) | copiar o post para a lista de cada seguidor quando ele é publicado |
| Fan-out na leitura (*pull*) | buscar e juntar os posts de quem você segue quando você abre o feed |
| Caminho híbrido | escrita para contas comuns, leitura para as poucas contas gigantes |
| Distribuição de seguidores | quantos seguidores cada conta tem; a média esconde as contas gigantes |
| Hot spot | uma partição ou chave que recebe muito mais acesso que as outras |
| Cópia derivada | dado calculado a partir da fonte da verdade (a lista de feed); se perder, dá para remontar |
| Ranqueamento | escolher a ordem do feed por relevância, na leitura, a partir dos candidatos |
| Lista de feed | a lista de ids de posts pronta para cada usuário, guardada no cache; é cópia derivada |
| Hidratação | trocar os ids da lista pelos posts completos (texto, foto, autor), buscados em lote na hora de mostrar |
| Limite do híbrido | o número de seguidores a partir do qual uma conta sai do fan-out na escrita e passa a ser buscada na leitura |

## Para aprofundar (leitura, fora do vídeo)

**A1. As contas do feed, com as suas variáveis.** (Valores de exemplo; a aula usou os números públicos do Twitter de 2012.)
- **Escritas nas listas** = posts por segundo × seguidores médios. Faça a conta também no **pico**: no Twitter de 2012, 12 mil posts/s × 75 ≈ 900 mil escritas/s, quase três vezes a média de 345 mil.
- **Memória das listas** = ids por lista × bytes por id × usuários **ativos** × cópias. As cópias contam: um cluster de cache costuma guardar cada dado em pelo menos duas máquinas, para sobreviver à queda de uma.
- **Exemplo:** uma rede com 50 milhões de usuários ativos, 500 posts por segundo (pico 3×) e 200 seguidores médios, listas de 500 ids de 8 bytes. Escritas: 500 × 200 = 100 mil/s na média, 300 mil/s no pico. Memória: 500 × 8 B = 4 KB por lista; × 50 milhões = 200 GB; com 2 cópias, 400 GB.
- **A proporção que decide**: aberturas de feed por segundo ÷ posts por segundo. No Twitter de 2012, 300 mil ÷ 4,6 mil ≈ 65 leituras por post. Quanto maior, mais compensa pagar na escrita (aula 5.6 §3).

**A2. Onde pôr o limite do híbrido, com uma conta.** O fan-out de um post leva **seguidores ÷ ritmo dos workers** segundos. A conta sai do caminho de escrita quando esse tempo passa do atraso que o produto aceita, ou quando um post dela tomaria fatia demais dos workers e atrasaria todo mundo.
- **Exemplo:** os workers fazem 200 mil escritas por segundo, e você aceita que um único autor use no máximo um quarto disso (50 mil/s) por no máximo 10 segundos. Limite: 50.000 × 10 = **500 mil seguidores**. Uma conta com 30 milhões levaria 600 segundos (10 minutos) com essa fatia.
- **O outro lado da balança:** quanto mais baixo o limite, mais contas viram "celebridade", e cada abertura de feed faz mais consultas a mais. Um limite baixo demais transforma o híbrido em fan-out na leitura. O limite certo é o que mantém as duas contas aceitáveis.
- Os limites que as redes grandes usam de verdade não são públicos de forma confiável [não verificado]; o que vale levar é o método.

**A3. O caminho da leitura, passo a passo.** Com a lista guardada num conjunto ordenado do Redis (*sorted set*: cada item tem uma nota, aqui o horário do post em milissegundos):
1. **Gravar (worker):** `ZADD feed:42 1734278400123 p9876` põe o post `p9876` na lista do usuário 42; `ZREMRANGEBYRANK feed:42 0 -801` apaga tudo menos os 800 mais recentes, para a lista não crescer sem fim.
2. **Ler a primeira página:** `ZREVRANGEBYSCORE feed:42 +inf -inf WITHSCORES LIMIT 0 20` traz os 20 mais recentes, com o horário de cada um. (No Redis 6.2 ou mais novo, a forma recomendada é `ZRANGE … BYSCORE REV`; a antiga continua funcionando.)
3. **Hidratar:** buscar os 20 posts de uma vez (`MGET post:p9876 post:p9871 …`), não um por um (é o N+1 da aula 3.5). Post que não volta foi apagado: some da tela.
4. **Misturar as celebridades:** para cada conta gigante que o usuário segue, buscar os posts recentes da lista **dela** (uma por autor, não por seguidor) e intercalar por horário.
5. **Ranquear** os candidatos, se o produto ranqueia.
6. **Devolver o cursor:** o horário do último item. A próxima página pede "mais antigos que este horário": `ZREVRANGEBYSCORE feed:42 (1734278000000 -inf WITHSCORES LIMIT 0 20` (o parêntese quer dizer "estritamente menor"). Post novo que chegar no topo não empurra nada, ao contrário do deslocamento (aula 2.3 §3, §4). Dois posts no mesmo milissegundo podem empatar; por isso o cursor de verdade costuma levar o horário **e** o id.

**A4. Quando o cache das listas perde um nó: remontar no ritmo certo.** As listas são cópia derivada (aula 13.1 §2): dá para remontar todas a partir dos posts. O perigo é a velocidade.
- **Exemplo:** 50 milhões de listas em 10 nós; um nó cai e leva 5 milhões. Se todas fossem remontadas ao mesmo tempo, seriam 5 milhões de consultas "posts de quem eu sigo" caindo no banco de uma vez: a avalanche da aula 6.6 §5.
- **Com ritmo limitado:** remontando 2.000 listas por segundo, 5 milhões levam 2.500 s, uns **42 minutos**. Nesse meio-tempo, quem abre o app recebe o feed montado na leitura (mais lento, mas certo), e essa montagem já regrava a lista.
- **Prioridade:** primeiro quem está com o app aberto; quem não entra há semanas nem precisa de lista (a variação da §4).
