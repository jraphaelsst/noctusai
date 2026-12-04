# Aula 15.3 — Projeto: feed de rede social

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~3,5 min de narração (≈ 621 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno lida com leitura pesada e o problema do fan-out: escolhe entre montar o feed na leitura ou na escrita pela proporção leitura/escrita e pela distribuição de seguidores, e usa o caminho híbrido para as contas com milhões de seguidores. |
| Pré-requisito | Aula 15.1 · 5.6 (leitura × escrita, o caso Twitter) · 6.6 (cache) · 11.5 e 11.6 (partição e hot spots) |
| Fontes (internas, não narradas) | Fonte principal (o Renato só toca no assunto): DDIA cap. 1, "Describing Load" (números públicos do Twitter, 2012: 4,6 mil posts/s em média, mais de 12 mil no pico, 300 mil leituras de timeline/s, média de 75 seguidores, contas com mais de 30 milhões) · palestra pública da equipe do Twitter sobre timelines (2013) · Alex Xu, *System Design Interview* vol. 1, cap. "Design a news feed system" · Renato Augusto, YouTube `xJllDyCIyws` [32:01–34:30] (a celebridade no próprio shard; top-N entre shards com cache) e `GwK9hxNS7l4` [45:00–46:00] (o mesmo problema em tempo real, para milhões de telas; a conta é nossa) · S1 "Describing load" · S2 K3 |
| Aplicação de referência | Twitter/X e Instagram (reais); na tela, posts e perfis genéricos, a celebridade como um tile de "usuário-estrela" (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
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

### 3. Duas formas de montar o feed (≈ 1 min 15 s)

**TELA:** padrão P3, o mesmo molde com duas variantes. Variante 1, "montar na leitura": o **Cliente** pede o feed; o **Servidor (API)** consulta o **Banco de dados**: "posts de quem eu sigo, ordenados por data"; dezenas de setas saem e voltam, o halo de gargalo (P2) acende no banco. Variante 2, "montar na escrita": um autor publica; o **Servidor (API)** grava o post e entrega a um **worker**, que escreve o id do post na lista de feed de cada seguidor, uma caixinha por seguidor na peça **Cache**. Quando o leitor abre o app, é uma leitura só, de uma chave só. Etiqueta: "75 seguidores em média → ~345 mil escritas/s nas listas (valores públicos de 2012)".

**NARRAÇÃO:**
Primeira forma: **montar na leitura**. Quando você abre o app, o servidor busca os posts de todo mundo que você segue, junta e ordena. Escrever é barato. Ler é caro, e a leitura é justamente o lado que mais acontece.
Segunda forma: **montar na escrita**, o chamado **fan-out na escrita**. Quando alguém publica, um worker copia o identificador do post para a lista de feed de cada seguidor, guardada em cache. Quando você abre o app, o feed já está pronto: é uma leitura de uma chave só.
O trabalho mudou de lado. Com setenta e cinco seguidores em média, cada post vira setenta e cinco escritas pequenas. Nos números de dois mil e doze, umas trezentas e quarenta e cinco mil escritas por segundo nessas listas. Parece muito, mas é escrita pequena, em memória, fora da requisição de quem publicou.
Repare que a lista guarda só os identificadores. O texto e a foto do post ficam numa cópia só, também em cache, e são buscados na hora de mostrar.

### 4. A celebridade quebra a conta (≈ 55 s)

**TELA:** um tile de usuário-estrela, genérico, com "30 milhões de seguidores". Ele publica um post e o worker começa a escrever: um contador sobe sem parar, "1… 2… 30.000.000". O halo de alerta acende na fila do worker. Depois, o desenho híbrido: as contas comuns continuam no caminho "escrita"; o usuário-estrela vai para um caminho tracejado "leitura". No momento em que o leitor abre o app, o servidor pega a lista pronta e mistura com os posts recentes das poucas estrelas que ele segue.

**NARRAÇÃO:**
Agora, a distribuição. A média é setenta e cinco, mas algumas contas têm **trinta milhões** de seguidores.
Um post dessa conta vira trinta milhões de escritas. Enquanto o worker trabalha, uma parte dos seguidores vê o post e outra ainda não. E se ela publicar três vezes seguidas, a fila não esvazia.
A saída é o **caminho híbrido**. Contas comuns usam o fan-out na escrita. As poucas contas gigantes ficam de fora: os posts delas são buscados na hora da leitura e misturados com a lista pronta.
Funciona porque cada pessoa segue poucas celebridades. Na leitura, são algumas consultas a mais, não centenas.
Uma variação comum ajuda a economizar: não montar lista para quem não abre o app há semanas. Quando essa pessoa voltar, o feed é montado na leitura, uma vez.

### 5. O que você abre mão (≈ 25 s)

**TELA:** três cartões: "na escrita: memória e atraso para quem segue muita gente" · "na leitura: cada abertura custa caro" · "híbrido: dois caminhos de código para manter".

**NARRAÇÃO:**
Montar na escrita paga em memória, porque cada post é copiado muitas vezes, e em atraso, porque a entrega leva tempo. Montar na leitura paga em latência a cada abertura.
O híbrido paga em complexidade: dois caminhos de código, que precisam produzir o mesmo feed.

### 6. Da prática (≈ 40 s)

**TELA:** um banco com partições P0, P1, P2; uma quarta partição, maior, rotulada com o tile do usuário-estrela. Depois, as três partições respondendo a uma consulta "10 posts mais populares", com o resultado parando num **Cache** com relógio de 5 min.

**NARRAÇÃO:**
Quem já escalou rede social conta que a celebridade também quebra o banco: a conta gigante recebe tanto acesso que pode ganhar uma partição só dela, numa máquina maior.
E consultas que atravessam todas as partições, como os dez posts mais populares do dia, ficam caras. A saída prática é calcular uma vez e guardar em cache por alguns minutos.
A regra que fica: **não decore fan-out na escrita como resposta**. Pergunte a proporção entre leitura e escrita e a distribuição de seguidores. São esses dois números que escolhem o desenho.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: quando a leitura domina, monte o feed na escrita; quando uma conta tem milhões de seguidores, busque os posts dela na leitura e misture.
Na próxima aula: o mesmo empurrão para milhões de telas, só que em tempo real, num placar ao vivo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O que é fan-out na escrita, e por que ele combina com leitura pesada?
2. Por que o fan-out na escrita sofre com uma conta de 30 milhões de seguidores?
3. No caminho híbrido, por que misturar os posts das celebridades na leitura não deixa o feed lento?

<details><summary>Respostas</summary>

1. Copiar o identificador de cada post novo para a lista de feed de cada seguidor no momento da publicação. Combina porque o trabalho é feito uma vez na escrita, e cada uma das muitas leituras vira a leitura de uma chave pronta.
2. Porque um post vira 30 milhões de escritas: a entrega atrasa, a fila do worker cresce e os seguidores veem o post em momentos diferentes.
3. Porque cada pessoa segue poucas celebridades; são poucas consultas a mais na leitura, não centenas.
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
