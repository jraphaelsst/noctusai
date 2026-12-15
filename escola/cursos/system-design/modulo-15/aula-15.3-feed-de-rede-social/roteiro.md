# Aula 15.3 — Projeto: feed de rede social

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~11,5 min de narração (≈ 2.005 palavras a ~175 palavras/min; sem teto de tempo, decisão do dono 2026-12-15), mais as pausas de interação; inclui a seção "Aprofundando" (≈ 901 palavras) e a seção "Com a IA" (≈ 288 palavras) |
| Objetivo | Ao final, o aluno lida com leitura pesada e o problema do fan-out: escolhe entre montar o feed na leitura ou na escrita pela proporção leitura/escrita e pela distribuição de seguidores, e usa o caminho híbrido para as contas com milhões de seguidores; confere se as listas cabem na memória e trata a lista como cópia derivada, remontável a partir dos posts. |
| Pré-requisito | Aula 15.1 · 5.6 (leitura × escrita, o caso Twitter) · 6.6 (cache) · 11.5 e 11.6 (partição e hot spots) |
| Fontes (internas, não narradas) | Fonte principal (o especialista só toca no assunto): DDIA cap. 1, "Describing Load" (números públicos do Twitter, 2012: 4,6 mil posts/s em média, mais de 12 mil no pico, 300 mil leituras de timeline/s, média de 75 seguidores, contas com mais de 30 milhões) · palestra pública da equipe do Twitter sobre timelines (2013) · Alex Xu, *System Design Interview* vol. 1, cap. "Design a news feed system" · E1, vídeo `E1:V26` [32:01–34:30] (a celebridade no próprio shard; top-N entre shards com cache) e `E1:V12` [45:00–46:00] (o mesmo problema em tempo real, para milhões de telas; a conta é nossa) · S1 "Describing load" · S2 K3 · revisão 2026-12-05: Alex Xu (cache de feed com ids, hidratação na leitura); conta de memória nossa · checagem de fatos 2026-12-15: limite do híbrido sem fonte: resumo público da palestra (High Scalability, 8/7/2013, https://highscalability.com/the-architecture-twitter-uses-to-deal-with-150m-active-users/) confirma o desenho híbrido e os 300 mil pedidos/s de leitura, sem número de corte, lido 2026-12-15 |
| Aplicação de referência | Twitter/X e Instagram (reais); na tela, posts e perfis genéricos, a celebridade como um tile de "usuário-estrela" (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: §4 ganha a regra do limite do híbrido (tempo de entrega × atraso aceito, +38 palavras; 860 → 898); partes A1–A4 (as contas do feed com pico e réplicas, o limite do híbrido com conta, o caminho da leitura com comandos do Redis e cursor, remontar as listas no ritmo limitado); glossário +3; teste: pergunta 2 trocada por cenário de decisão, todas com ponteiro · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 7. Aprofundando (≈ 5 min 10 s)

**TELA:** o desenho híbrido da §4, menor, com quatro lupas: sobre o guardanapo das contas (A1), sobre a fronteira "escrita × leitura" (A2), sobre a seta "abrir o feed" (A3) e sobre o nó de cache que cai (A4).

**NARRAÇÃO:**
Até aqui, o básico: as duas formas de montar o feed, a celebridade e o híbrido. Agora, vamos fazer as contas com as suas próprias variáveis e abrir o caminho da leitura comando a comando.

#### A1 — As contas do feed, com as suas variáveis

**TELA:** um guardanapo com três fórmulas, uma por vez: "**escritas nas listas** = posts/s × seguidores médios" · "**memória** = ids por lista × bytes por id × usuários **ativos** × cópias" · "**proporção** = aberturas de feed/s ÷ posts/s". Na primeira, o pico do Twitter de 2012: "12 mil posts/s × 75 ≈ 900 mil escritas/s (média: 345 mil)". Na segunda, duas máquinas de cache com o mesmo dado: "cópias ≥ 2". Depois, o exemplo (valores de exemplo): "50 milhões de usuários ativos · 500 posts/s (pico 3×) · 200 seguidores médios · listas de 500 ids de 8 B" → "escritas: 500 × 200 = 100 mil/s · pico 300 mil/s" · "memória: 500 × 8 B = 4 KB por lista × 50 milhões = 200 GB · × 2 cópias = **400 GB**". Por fim, a proporção do Twitter: "300 mil ÷ 4,6 mil ≈ 65 leituras por post → quanto maior, mais compensa pagar na escrita (aula 5.6 §3)".

**NARRAÇÃO:**
Na aula, usamos os números públicos do Twitter de dois mil e doze. Agora, as fórmulas, para você usar com os seus.
Escritas nas listas: posts por segundo, vezes seguidores médios. E faça a conta também no **pico**. No Twitter de dois mil e doze, doze mil posts por segundo vezes setenta e cinco dá umas novecentas mil escritas por segundo. Quase três vezes a média de trezentos e quarenta e cinco mil.
Memória das listas: identificadores por lista, vezes bytes por identificador, vezes usuários **ativos**, vezes cópias. As cópias contam. Um cluster de cache costuma guardar cada dado em pelo menos duas máquinas, para sobreviver à queda de uma.
Um exemplo, com valores inventados. Uma rede com cinquenta milhões de usuários ativos, quinhentos posts por segundo, pico de três vezes, duzentos seguidores em média, e listas de quinhentos identificadores de oito bytes.
Escritas: quinhentos vezes duzentos, cem mil por segundo na média, trezentos mil no pico.
Memória: quinhentos vezes oito bytes, quatro quilobytes por lista. Vezes cinquenta milhões, duzentos gigabytes. Com duas cópias, quatrocentos.
E a proporção que decide: aberturas de feed por segundo, divididas por posts por segundo. No Twitter de dois mil e doze, trezentos mil dividido por quatro mil e seiscentos: umas sessenta e cinco leituras por post. Quanto maior esse número, mais compensa pagar o trabalho na escrita.

#### A2 — Onde pôr o limite do híbrido, com uma conta

**TELA:** uma fórmula: "tempo de fan-out de um post = seguidores ÷ ritmo dos workers". Uma barra dos workers: "200 mil escritas/s", com um quarto pintado: "um autor no máximo = 50 mil/s, por no máximo 10 s". A conta: "50.000 × 10 = **500 mil seguidores** = limite". Ao lado, o tile do usuário-estrela: "30 milhões ÷ 50 mil/s = 600 s = 10 min ✗". Depois, uma balança: de um lado "limite alto → posts atrasados e workers tomados"; do outro "limite baixo → muitas 'celebridades' → cada abertura faz mais consultas → vira fan-out na leitura". Embaixo, uma etiqueta: "limites reais das redes grandes: sem fonte pública confiável → leve o método" [não verificado: buscados em 2026-12-15 no resumo da palestra de 2013 da equipe do Twitter e em textos de engenharia; nenhum número oficial de corte achado].

**NARRAÇÃO:**
Na aula, eu disse que o limite do híbrido sai de uma conta. Ela é esta: o fan-out de um post leva **seguidores divididos pelo ritmo dos workers**, em segundos.
Uma conta sai do caminho de escrita quando esse tempo passa do atraso que o produto aceita. Ou quando um post dela tomaria uma fatia grande demais dos workers e atrasaria todo mundo.
Um exemplo. Os workers fazem duzentas mil escritas por segundo. Você aceita que um único autor use no máximo um quarto disso, cinquenta mil por segundo, por no máximo dez segundos. O limite é cinquenta mil vezes dez: **quinhentos mil seguidores**.
Uma conta com trinta milhões levaria seiscentos segundos com essa fatia. Dez minutos para um post chegar a todos. Por isso ela vai para o caminho da leitura.
Agora, o outro lado da balança. Quanto mais baixo o limite, mais contas viram "celebridade". E cada abertura de feed faz mais consultas a mais. Um limite baixo demais transforma o híbrido em fan-out na leitura.
O limite certo é o que mantém as duas contas aceitáveis.
Uma ressalva: os limites que as redes grandes usam de verdade não são públicos de forma confiável. O que vale levar é o método.

#### A3 — O caminho da leitura, passo a passo

**TELA:** a lista do usuário 42 desenhada como uma régua de horários, cada item com uma nota (o horário em milissegundos) e um id. Etiqueta: "Redis · conjunto ordenado (*sorted set*)". Os seis passos acendem um por vez, cada um com o seu comando num terminal:

```
1  ZADD feed:42 1734278400123 p9876
   ZREMRANGEBYRANK feed:42 0 -801
2  ZREVRANGEBYSCORE feed:42 +inf -inf WITHSCORES LIMIT 0 20
3  MGET post:p9876 post:p9871 …
4  (lista de cada celebridade seguida → intercalar por horário)
5  (ranquear os candidatos)
6  ZREVRANGEBYSCORE feed:42 (1734278000000 -inf WITHSCORES LIMIT 0 20
```

No passo 2, uma nota: "Redis 6.2 ou mais novo: forma recomendada `ZRANGE … BYSCORE REV`; a antiga continua funcionando". No passo 3, um post que não volta some da tela, e uma etiqueta riscada: "buscar um por um = N+1 (aula 3.5)". No passo 6, o parêntese ganha um balão: "estritamente menor". Por último, dois posts com o mesmo milissegundo empatam, e o cursor ganha dois campos: "horário + id" (aula 2.3 §3, §4).

**NARRAÇÃO:**
Agora, o que acontece quando você abre o feed, passo a passo. A lista fica num **conjunto ordenado** do Redis: cada item tem uma nota, que aqui é o horário do post em milissegundos.
Passo um, gravar. É o que o worker faz. O comando ZADD põe o post na lista do usuário quarenta e dois, com o horário como nota. Logo depois, o ZREMRANGEBYRANK apaga tudo menos os oitocentos mais recentes, para a lista não crescer sem fim.
Passo dois, ler a primeira página. O ZREVRANGEBYSCORE traz os vinte mais recentes, do maior horário para o menor, com o horário de cada um. No Redis seis ponto dois ou mais novo, a forma recomendada é o ZRANGE com as opções BYSCORE e REV. A antiga continua funcionando.
Passo três, **hidratar**: trocar os identificadores pelos posts completos. Busque os vinte de uma vez, com um MGET, e não um por um, que é o problema N mais um. Se um post não voltar, ele foi apagado, e some da tela.
Passo quatro, misturar as celebridades. Para cada conta gigante que a pessoa segue, busque os posts recentes da lista **dela**, uma lista por autor e não por seguidor, e intercale por horário.
Passo cinco, ranquear os candidatos, se o produto ranqueia.
Passo seis, devolver o **cursor**: o horário do último item. A próxima página pede os mais antigos que esse horário. Repare no parêntese antes do número no comando: ele quer dizer "estritamente menor". Post novo que chega no topo não empurra nada, ao contrário de pular os primeiros itens.
Um detalhe: dois posts no mesmo milissegundo podem empatar. Por isso, o cursor de verdade costuma levar o horário **e** o identificador.

#### A4 — Quando o cache das listas perde um nó: remontar no ritmo certo

**TELA:** dez nós de **Cache**, com "50 milhões de listas"; um nó cai e leva "5 milhões". Primeiro, o jeito errado: 5 milhões de setas "posts de quem eu sigo" caem juntas no **Banco de dados**, e o halo de alerta acende (avalanche, aula 6.6 §5). Depois, o jeito certo: uma torneira rotulada "2.000 listas/s"; a conta "5.000.000 ÷ 2.000 = 2.500 s ≈ **42 min**". Ao lado, um leitor abre o app no meio da remontagem e recebe o feed montado na leitura ("mais lento, mas certo"), que já regrava a lista. Por fim, uma fila de prioridade: "1º app aberto agora · … · quem não entra há semanas: sem lista".

**NARRAÇÃO:**
Por último, o que fazer quando o cache das listas perde um nó. As listas são cópia derivada: dá para remontar todas a partir dos posts. O perigo é a velocidade.
Um exemplo. Cinquenta milhões de listas em dez nós. Um nó cai e leva cinco milhões. Se todas fossem remontadas ao mesmo tempo, seriam cinco milhões de consultas "posts de quem eu sigo" caindo no banco de uma vez. É a avalanche que você já viu na aula de cache.
Com ritmo limitado, por exemplo duas mil listas por segundo, cinco milhões levam dois mil e quinhentos segundos, uns **quarenta e dois minutos**.
E nesse meio-tempo? Quem abre o app recebe o feed montado na leitura. É mais lento, mas certo. E essa montagem já regrava a lista daquela pessoa.
A prioridade também conta: primeiro quem está com o app aberto. Quem não entra há semanas nem precisa de lista, como você viu na variação da celebridade.

### 8. Com a IA (≈ 1 min 40 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code, o exemplo do curso, com a etiqueta "qualquer assistente serve". O pedido, em texto: "Projete o feed de uma rede social: 50 milhões de usuários ativos, 500 posts/s, 200 seguidores em média, e algumas contas com 30 milhões de seguidores. Fan-out na escrita ou na leitura? Justifique com contas." A resposta da IA, curta: "escritas nas listas: 500 × 200 = 100 mil/s → fan-out na escrita para a maioria · uma conta com 30 milhões = 30 milhões de escritas por post → essas contas ficam no caminho da leitura (híbrido)". Ao lado, o cartão "confira": "a conta do fan-out está certa? ✓" · "o híbrido veio pelo motivo certo, a celebridade? ✓" · "e a proporção leitura/escrita? ✗ faltou: peça".

**NARRAÇÃO:**
Agora, a aula inteira feita com uma IA. O exemplo do curso é o Claude Code, mas qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Passe os números da rede e peça a escolha entre fan-out na escrita e na leitura, com as contas.
Ela devolve: quinhentos posts por segundo vezes duzentos seguidores, cem mil escritas por segundo nas listas, então fan-out na escrita para a maioria. E as contas gigantes ficam no caminho da leitura: o híbrido.
Confira com a aula. A conta do fan-out está certa, e o híbrido veio pelo motivo certo, a celebridade. Mas falta o número que o conselho da prática manda perguntar: a **proporção entre leitura e escrita**. É ela que diz se compensa pagar o trabalho na escrita. Peça esse número antes de aceitar a resposta.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. O pedido: "Agora calcule a memória das listas (500 ids de 8 bytes por lista), o limite do híbrido com workers de 200 mil escritas/s, e escreva o caminho da leitura com Redis, com paginação." A resposta da IA aparece. Uma linha ganha ✓: "limite: 50 mil/s × 10 s = 500 mil seguidores". Quatro trechos ganham marca de falha (P14), um por vez, cada um com a correção ao lado: "memória: 500 × 8 B × 50 milhões = 200 GB" → "× cópias: com 2, 400 GB (A1)" · "o post é copiado para os seguidores dentro da requisição de publicar" → "worker, fora da requisição" · "a lista guarda o post inteiro" → "a lista guarda ids; hidrata com `MGET` (A3)" · "página 2 = pular os 20 primeiros" → "cursor: horário + id, com `(` = estritamente menor (A3)".

**NARRAÇÃO:**
Agora, o aprofundado. Peça a memória das listas, o limite do híbrido e o caminho da leitura com Redis. Revise com as partes do Aprofundando.
O limite do híbrido ela acertou: cinquenta mil por segundo, por dez segundos, quinhentos mil seguidores. Agora, quatro erros típicos.
Na memória, ela esquece as **cópias**. Duzentos gigabytes viram quatrocentos com duas cópias, como na parte A1.
Ela costuma fazer a cópia para os seguidores **dentro** da requisição de publicar: quem publica espera milhares de escritas. Isso é trabalho de worker.
Ela costuma guardar o post inteiro na lista, e a memória multiplica. A lista guarda identificadores, e a hidratação busca os posts de uma vez.
E costuma paginar o feed pulando os primeiros itens. Com posts novos chegando, a página dois repete ou perde posts. Feed pede **cursor**, o horário e o identificador do último item, como na parte A3 e na aula 2.3.

### 9. Fechamento (≈ 15 s)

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
