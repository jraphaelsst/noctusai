# Aula 10.3 — Event Storming na prática

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Decompor sistemas: domínio e fronteiras |
| Duração-alvo | ~10,4 min de narração (≈ 1.824 palavras a ~175 palavras/min; a seção "Aprofundando" tem ≈ 787 palavras; a seção "Com a IA" tem ≈ 294 palavras), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno conduz um Event Storming simples: descobre os eventos de domínio no passado, os comandos e quem os dispara, as políticas e os pontos de dúvida, e usa a mudança de linguagem na parede para propor os contextos. |
| Pré-requisito | Aulas 10.1 e 10.2 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V21` [37:01–40:30] (eventos precisam ser modelados; eventos são do domínio; sem conhecer o domínio, não dá para distribuir) · E1, vídeo `E1:V23` [24:01–24:31] (DDD e Event Storming como resposta para modelar) · S3 L05 0:15:30–0:16:00, 0:23:00–0:31:30 (insights I2-15, I2-16, I2-19, I2-21) · Brandolini, *Introducing EventStorming* (Leanpub) · **Checagem de fatos 2026-12-15:** Event Storming apresentado por Brandolini em 2013 (post "Introducing Event Storming", 18/11/2013, citado em https://en.wikipedia.org/wiki/Event_storming, lido 2026-12-15; a página original ziobrando.blogspot.com não abriu) · cores oficiais (evento laranja, comando azul, ator amarelo pequeno, política lilás, sistema rosa largo, ponto de dúvida rosa neon): https://github.com/ddd-crew/eventstorming-glossary-cheat-sheet (lido 2026-12-15) |
| Aplicação de referência | workshop com o fluxo do delivery, simulado (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (14 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): seção "o caminho infeliz, e o que a parede vira" (eventos de falha; cada evento vira uma linha gravada na mesma transação); bloco "Com a IA"; perguntas do teste viraram cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 13 perguntas; partes A1–A4 (conduzir um workshop passo a passo, com preparação, eventos-marco e o depois; as cores do workshop real e o modelo de leitura; da parede à tabela de eventos e à primeira métrica, com tempo de aceite e taxa sem entregador; evento de domínio × técnico, três testes); teste com ponteiros; narração sem mudança (824 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma parede longa e vazia, com uma linha do tempo fina desenhada de ponta a ponta e uma seta no fim. Em volta, tiles genéricos de pessoas: "atendimento", "operações", "financeiro", "dev".

**NARRAÇÃO:**
Na aula passada, a fronteira aparecia onde a palavra mudava de sentido. Mas como você descobre essas palavras num negócio que não conhece?
Você não descobre sozinho, lendo documento. Você junta as pessoas que vivem o negócio numa sala, com uma parede vazia e muitos post-its.

### 2. O conceito: a parede de eventos (≈ 1 min 20 s)

**TELA:** cartões aparecem na parede, cada um com um rótulo de tipo no canto e um ícone pequeno: **evento** (um raio), **comando** (uma seta), **ator** (um tile de pessoa), **política** (uma engrenagem), **sistema externo** (uma caixa contornada), **ponto de dúvida** (um ponto de interrogação, na cor de alerta). A tela usa as cores da linha do curso; uma nota diz: "no workshop real, cada tipo tem a sua cor de post-it".

**NARRAÇÃO:**
Esse workshop chama **Event Storming**, criado pelo Alberto Brandolini. A peça principal é o **evento de domínio**: algo que aconteceu e que importa para o negócio, escrito **no passado**. Pedido feito. Pagamento aprovado. Pedido entregue.
Escrever no passado obriga a pensar em fatos, não em telas.
Depois entram as outras peças. O **comando** é a intenção que causa o evento: fazer pedido. Quem dispara o comando é um **ator**, uma pessoa ou um papel. A **política** é a regra automática que liga um evento ao próximo comando: sempre que o pagamento for aprovado, avise o restaurante. O **sistema externo** é quem está fora do seu controle, como o gateway de pagamento. E o **ponto de dúvida** marca o que ninguém na sala sabe responder.
No workshop real, cada tipo tem uma cor de post-it. Aqui, cada um tem um rótulo e um ícone.

### 3. Exemplo: o delivery na parede (≈ 1 min 20 s)

**TELA:** a linha do tempo se enche da esquerda para a direita: "Pedido feito" → "Pagamento aprovado" → "Pedido aceito pelo restaurante" → "Pedido pronto" → "Entregador designado" → "Pedido coletado" → "Pedido entregue". Acima de "Pedido feito", o comando "Fazer pedido" e o ator "cliente". Entre "Pagamento aprovado" e "Pedido aceito", a política "sempre que o pagamento for aprovado, avisar o restaurante". Um ponto de dúvida acende: "e se o restaurante não aceitar em 5 min? (valor de exemplo)". No fim, linhas verticais contínuas dividem a parede em quatro trechos: **Pedidos**, **Pagamento**, **Cozinha**, **Entrega**.

**NARRAÇÃO:**
Vamos montar o delivery. Primeiro, todo mundo escreve eventos ao mesmo tempo, sem ordem. Depois o grupo ordena na linha do tempo.
Pedido feito. Pagamento aprovado. Pedido aceito pelo restaurante. Pedido pronto. Entregador designado. Pedido coletado. Pedido entregue.
Agora os comandos e atores: o cliente faz o pedido; o restaurante aceita; o entregador confirma a coleta.
Aí aparecem as políticas: sempre que o pagamento for aprovado, avise o restaurante. Sempre que o pedido ficar pronto, procure um entregador.
E surge a pergunta que ninguém tinha feito: e se o restaurante não aceitar em cinco minutos? Isso vira um ponto de dúvida, e provavelmente uma regra nova.
No fim, olhe para a parede e procure onde a linguagem muda. No começo se fala de itens e total. No meio, de preparo. No fim, de coleta e trajeto. **Essas mudanças são os candidatos a contexto.**

### 4. O caminho infeliz, e o que a parede vira (≈ 1 min)

**TELA:** abaixo da linha do tempo feliz, uma segunda faixa se enche de eventos na cor de alerta: "Pagamento recusado", "Pedido recusado pelo restaurante", "Nenhum entregador encontrado", "Pedido cancelado pelo cliente", "Entrega atrasada". Cada um puxa um ponto de dúvida. Depois, os eventos da parede descem para uma tabela genérica "eventos" com três colunas, "o que aconteceu", "quando", "de qual pedido", e cada cartão vira uma linha.

**NARRAÇÃO:**
Agora o erro mais comum de um primeiro workshop: a parede só tem o caminho feliz.
Pergunte, em cada evento: e se não acontecer? Pagamento recusado. Restaurante recusou. Nenhum entregador encontrado. Cliente cancelou. É nesses eventos que moram as regras de verdade: quem devolve o dinheiro, em quanto tempo, quem avisa o cliente. Um time costuma achar ali mais pontos de dúvida do que em todo o caminho feliz.
E repare no que a parede já é. Cada evento de domínio, com o nome que o negócio deu, vira uma linha gravada junto com o dado, na mesma transação. É o histórico que mais tarde responde quanto tempo o restaurante leva para aceitar, ou quantos pedidos ficam sem entregador. Os módulos doze e treze voltam a isso.

### 5. O que você abre mão (≈ 35 s)

**TELA:** um relógio com "3 horas (valor de exemplo)" ao lado de seis tiles de pessoas. Depois, um sistema simples de cadastro, com o rótulo "três telas de formulário", e uma parede inteira para ele, marcada na cor de alerta.

**NARRAÇÃO:**
O custo é o tempo de gente experiente: algumas horas de quem conhece o negócio, mais alguém que conduza a sala.
E o resultado é uma hipótese, não uma planta final. A parede mostra o que o grupo entende hoje.
Para um sistema simples, com meia dúzia de telas de cadastro, o workshop é exagero. Ele paga quando o processo é longo, envolve várias áreas e ninguém sozinho conhece tudo.
E quando ele paga, uma dica de condução: deixe quem vive o negócio escrever os eventos. Quem programa pergunta, ordena e anota as dúvidas.

### 6. Da prática (≈ 1 min)

**TELA:** à esquerda, uma fila com eventos soltos caindo dentro dela sem ordem, na cor de alerta: "salvou", "atualizou", "mudou status". À direita, a parede ordenada com eventos de domínio. Depois, uma parede antiga com um cartão "Concurso" isolado num contexto próprio; o cartão desliza para dentro do contexto "Apostas", com o rótulo "revisão".

**NARRAÇÃO:**
Um alerta que vale ouro: sair disparando eventos numa fila, sem modelar, é pedir dor de cabeça. Evento bom é evento do domínio, com nome do negócio, como pagamento aprovado. Evento ruim é "registro atualizado". É para isso que existem o design orientado a domínio e o Event Storming: modelar antes de publicar.
Uma precisão nossa: o Event Storming não serve só para quem vai usar mensageria. Ele é uma ferramenta de descoberta. No curso, eventos são gravados na mesma transação do dado, e um intermediário de mensagens só entra quando o evento precisa atravessar processos ou times. Isso fica para o módulo treze.
E uma história do mesmo autor: relendo a parede de um sistema de apostas, ele percebeu que "concurso" não era um contexto próprio. Fazia parte das apostas. **O primeiro recorte quase sempre erra. Revisar faz parte do método.**

### 7. Aprofundando (≈ 4 min 30 s)

**TELA:** a parede do delivery recua para o fundo. Na frente, o título **Aprofundando** e quatro marcadores: "A1 · conduzir o workshop", "A2 · as cores e um cartão a mais", "A3 · da parede à tabela e à métrica", "A4 · evento de domínio × técnico".

**NARRAÇÃO:**
Até aqui, o básico: a parede de eventos, o caminho infeliz e o que a parede vira. Agora, vamos aprofundar em quatro partes. Como conduzir um workshop de verdade, as cores do papel e um cartão que ainda não apareceu, como a parede vira uma tabela e uma primeira métrica, e como reescrever um evento técnico.

#### A1 — Conduzir um workshop, passo a passo

**TELA:** o nome "Alberto Brandolini · ~2013" e dois formatos lado a lado: "visão geral · o negócio inteiro" e "modelagem de um processo · um fluxo, com comandos e políticas". Embaixo, a lista do "Antes", com o selo "valores de exemplo": parede de 6 a 8 m com rolo de papel · post-its de várias cores · uma caneta grossa por pessoa · cadeiras longe da parede · remoto: quadro on-line com linha do tempo comprida · 6 a 12 pessoas que **vivem** o negócio (atendimento, operação, financeiro) + algumas de tecnologia + um condutor.

**NARRAÇÃO:**
O Event Storming foi apresentado pelo Alberto Brandolini por volta de 2013. Ele descreve formatos diferentes. A **visão geral** passa pelo negócio inteiro. A **modelagem de um processo** detalha um fluxo, com comandos e políticas. Esta aula mostrou uma mistura dos dois.
Para um primeiro workshop, um roteiro que funciona. Os tempos e quantidades são exemplos.
Antes: uma parede livre de seis a oito metros, com um rolo de papel. Post-its de várias cores. Uma caneta grossa por pessoa, para escrever com letra grande e poucas palavras. E as cadeiras longe da parede, para todo mundo ficar de pé. Se for remoto, um quadro on-line com uma linha do tempo comprida.
Convide quem vive o negócio, como atendimento, operação e financeiro, e algumas pessoas de tecnologia. De seis a doze pessoas, mais um condutor.

**TELA:** os sete passos do "Durante" acendem um a um, cada um com o ponteiro da seção:
1. tempestade de eventos (15 a 30 min), em silêncio, no passado
2. linha do tempo: ordenar, juntar repetidos, discutir os estranhos
3. eventos-marco: "Pagamento aprovado" · "Pedido pronto"
4. comandos, atores, sistemas externos e políticas (§2)
5. caminho infeliz: "e se não acontecer?" (§4)
6. pontos de dúvida: discussão de mais de 2 min vira cartão
7. contextos: linhas onde a linguagem muda (§3)

**NARRAÇÃO:**
Durante, são sete passos.
Um: a tempestade de eventos, de quinze a trinta minutos. Cada um escreve, em silêncio e sem ordem, os eventos que conhece, no passado.
Dois: a linha do tempo. O grupo ordena da esquerda para a direita, junta os repetidos e discute os que ninguém entende.
Três: os **eventos-marco**. São poucos eventos que dividem a história em fases. No delivery, "Pagamento aprovado" e "Pedido pronto". Eles ajudam a ver onde a linguagem muda.
Quatro: comandos, atores, sistemas externos e políticas em volta dos eventos, como na seção dois.
Cinco: o caminho infeliz. Em cada evento, pergunte: e se não acontecer?
Seis: os pontos de dúvida. Toda discussão que não fecha em dois minutos vira um cartão de dúvida, e a conversa segue.
Sete: os contextos. Desenhe as linhas onde a linguagem muda.

**TELA:** o "Depois": uma câmera fotografa a parede · a lista de pontos de dúvida ganha colunas "dono" e "prazo" · um calendário marca "revisão". Ao lado, o condutor com três verbos: "perguntar · ordenar · cortar". Um quarto verbo, "escrever os eventos", aparece riscado.

**NARRAÇÃO:**
Depois: fotografe ou exporte a parede. Passe a lista de pontos de dúvida para alguém responder, com dono e prazo. E marque a revisão, porque a parede é uma hipótese.
E o papel do condutor: perguntar, ordenar e cortar discussões longas. Ele não escreve os eventos de quem vive o negócio.

#### A2 — As cores do workshop real e um cartão a mais

**TELA:** a tabela de cores se monta, cartão por cartão, com post-its de verdade.

| Cartão | Cor | Exemplo |
|---|---|---|
| evento de domínio | laranja | Pedido entregue |
| comando | azul | Aceitar pedido |
| ator | amarelo pequeno | restaurante |
| política | lilás | sempre que o pagamento for aprovado, avise o restaurante |
| sistema externo | rosa grande | gateway de pagamento |
| ponto de dúvida | rosa forte ou vermelho, girado | e se o restaurante não aceitar em 5 min? |
| **modelo de leitura** | verde | lista de pedidos esperando aceite |

**NARRAÇÃO:**
Nesta aula, cada cartão teve um rótulo e um ícone. No papel, a convenção de cores que o Brandolini popularizou é a da tela. Os times variam um pouco.
O evento é laranja. O comando, azul. O ator, um amarelo pequeno. A política, lilás. O sistema externo, um rosa grande. E o ponto de dúvida, rosa forte ou vermelho, colado girado, para chamar atenção.

**TELA:** o cartão verde se destaca entre o ator "restaurante" e o comando "Aceitar pedido": "lista de pedidos esperando aceite". Embaixo, as três regras de nome: evento → passado ("Pedido aceito") · comando → imperativo ("Aceitar pedido") · política → "sempre que…, então…".

**NARRAÇÃO:**
Falta um cartão, o verde: o **modelo de leitura**. É a informação que o ator olha para decidir o comando. O restaurante só aceita o pedido porque vê a lista de pedidos esperando.
Escrever esse cartão revela telas e relatórios que ninguém tinha listado.
E como nomear cada um. Evento, no passado: "Pedido aceito". Comando, no imperativo: "Aceitar pedido". Política, na forma "sempre que isto, então aquilo".

#### A3 — Da parede à tabela de eventos, e à primeira métrica

**TELA:** um pedido muda para "aceito" e, na mesma caixa de transação (aula 3.3 §2), uma linha nova entra na tabela de eventos. Em seguida, a versão errada: as duas gravações em caixas separadas, um raio cai entre elas, e o rótulo "pedido aceito, sem o fato 'Pedido aceito'" fica na cor de alerta.

**NARRAÇÃO:**
Cada evento da parede vira uma linha numa tabela de eventos. E essa linha é gravada na mesma transação que muda o dado, a transação da aula três ponto três.
Por quê? Se o pedido muda para "aceito" e a linha do evento é gravada depois, numa operação separada, uma queda entre as duas deixa o histórico mentindo. O pedido está aceito, e não existe o fato "Pedido aceito".

**TELA:** a tabela mínima, com o selo "valores de exemplo".

| evento | quando | pedido |
|---|---|---|
| Pedido feito | 19:02:10 | 881 |
| Pagamento aprovado | 19:02:14 | 881 |
| Pedido aceito pelo restaurante | 19:06:40 | 881 |
| Pedido pronto | 19:24:00 | 881 |
| Nenhum entregador encontrado | 19:29:00 | 881 |

Embaixo, duas contas:
- tempo de aceite = 19:06:40 − 19:02:14 = **4 min 26 s** (pedido 881) → para o restaurante: mediana e piores casos
- taxa de pedidos sem entregador = 30 ÷ 1.500 = **2%**

**NARRAÇÃO:**
Com a tabela, as perguntas do negócio viram contas.
O tempo de aceite é o "Pedido aceito" menos o "Pagamento aprovado". Para o pedido oitocentos e oitenta e um, dá quatro minutos e vinte e seis segundos. Para o restaurante inteiro, calcule para todos os pedidos e olhe a **mediana**, que é o valor do meio, e os piores casos.
A taxa de pedidos sem entregador é quantos "Nenhum entregador encontrado" dividido por quantos "Pedido pronto", no mesmo período. Trinta sobre mil e quinhentos dá dois por cento.
Repare: sem os eventos do caminho infeliz na parede, essa segunda conta nem existe.

#### A4 — Evento de domínio × evento técnico: como reescrever

**TELA:** três cartões cinza, "Pedido salvo", "Pedido atualizado", "Status alterado", com o rótulo "o que aconteceu com o **registro**". Ao lado, os testes, um por vez: "1. alguém do negócio diria?" · "2. qual mudança, e por quê?" · "3. dá para medir?". "Status alterado" se parte em três cartões laranja: "Pedido aceito" · "Pedido recusado pelo restaurante" · "Pedido cancelado pelo cliente".

**NARRAÇÃO:**
Por fim, a diferença entre dois tipos de evento. Um evento técnico descreve o que aconteceu com o registro: "Pedido salvo", "Pedido atualizado", "Status alterado". Um evento de domínio descreve o que aconteceu no negócio.
Três testes para reescrever.
Primeiro: alguém do negócio diria esta frase? "O pedido foi atualizado", ninguém diz. "O restaurante aceitou o pedido", sim.
Segundo: qual mudança, e por quê? "Status alterado" esconde várias transições. Cada uma vira um evento: "Pedido aceito", "Pedido recusado pelo restaurante", "Pedido cancelado pelo cliente".
Terceiro: dá para medir? O evento de domínio responde uma pergunta do negócio, como as contas da parte anterior. "Pedido atualizado" não responde nenhuma.

### 8. Com a IA (≈ 1 min 40 s)

**TELA:** a parede do delivery recua. Na frente, o título **Com a IA** e dois marcadores: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". Embaixo, um terminal do Claude Code, com dois selos: "exemplo: Claude Code · vale o assistente que você usa" e "respostas da IA: exemplos ilustrativos".

**NARRAÇÃO:**
Por último, a aula de novo, agora com um assistente de IA. O curso mostra o Claude Code; serve o que você usa. Primeiro o básico, depois o aprofundado. A IA executa. Quem julga é você.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto:

> Fluxo do nosso delivery: o cliente faz o pedido e paga, o restaurante aceita e prepara, um entregador busca e entrega. Liste os eventos em ordem, no passado, com os comandos e as políticas, para eu preparar um workshop de Event Storming.

**TELA:** a resposta da IA:

```
eventos:   Pedido feito · Pagamento aprovado · Pedido aceito · Pedido pronto · Pedido entregue
comandos:  Fazer pedido · Aceitar pedido · Marcar como pronto
política:  sempre que o pagamento for aprovado, avise o restaurante
```

Eventos, comandos e política ganham ✓. Um cartão de conferência aparece ao lado: "e se não acontecer? (§4)". A lista ganha, em tinta: "Pagamento recusado" · "Restaurante recusou" · "Nenhum entregador encontrado" · "Cliente cancelou".

**NARRAÇÃO:**
Comece pelo básico: descreva o fluxo em um parágrafo e peça os eventos no passado, os comandos e as políticas. É um bom rascunho para levar ao workshop.
Confira com a seção dois. Eventos no passado, comandos que causam os eventos, uma política com "sempre que". Confere.
Agora a pergunta da seção quatro, em cada evento: e se não acontecer? A lista veio só com o caminho feliz. É o vício mais comum dela. Peça, de forma explícita, os eventos de falha, de prazo vencido e de cancelamento. É neles que moram as regras.
E lembre: a lista dela é rascunho. A parede é de quem vive o negócio.

#### IA2 — aprofundando com a IA

**TELA:** o segundo pedido, com a tabela de eventos de A3 colada embaixo:

> Do nosso código saem estes eventos: PedidoCriado, PedidoAtualizado, StatusAlterado, PedidoEntregue. Reescreva-os como eventos de domínio. Depois, a partir da tabela abaixo, calcule o tempo de aceite do pedido 881 e a taxa de pedidos sem entregador do mês (30 "Nenhum entregador encontrado", 1.500 "Pedido pronto", 2.000 "Pedido feito"). Diga como gravar cada evento.

**TELA:** a resposta:

```
PedidoAtualizado → removido
StatusAlterado   → Pedido aceito · Pedido recusado pelo restaurante · Pedido cancelado pelo cliente
tempo de aceite (881) = 19:06:40 − 19:02:10 = 4 min 30 s
sem entregador = 30 ÷ 2.000 = 1,5%
gravação: salve o pedido e, depois do commit, grave o evento
```

A reescrita de "StatusAlterado" ganha ✓ ("A4"). As três últimas linhas ficam na cor de alerta: "começa no Pagamento aprovado: 4 min 26 s" · "divide pelos Pedido pronto: 2%" · "na mesma transação (A3)".

**NARRAÇÃO:**
No aprofundado, peça o que A3 e A4 ensinaram: reescrever os eventos técnicos e transformar a tabela em métrica.
A reescrita confere. Status alterado se partiu em três fatos do negócio, pelos testes de A4. É a segunda cara do vício dela: a lista com cara de banco de dados.
As contas, não. O tempo de aceite começa no pagamento aprovado, não no pedido feito: quatro minutos e vinte e seis segundos. E a taxa sem entregador divide pelos pedidos prontos, não por todos os pedidos: dois por cento, não um e meio. Uma diferença pequena no número, e grande na decisão.
E a gravação está errada: o evento vai na mesma transação que muda o pedido. Gravado depois, uma queda entre os dois deixa o histórico mentindo, como em A3.
A IA montou o rascunho e as contas em segundos. Você conferiu o que cada número quer dizer.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: escreva o negócio como uma linha do tempo de fatos no passado. Comandos, atores e políticas explicam os fatos, e as mudanças de linguagem mostram os contextos.
Na próxima aula: como esses contextos se relacionam, e como impedir que o modelo de um contamine o outro.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (14 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A parede do seu time tem "Pedido salvo", "Status alterado" e "Pedido entregue". Quais você reescreve, e como? (→ §6, A4)
2. "Sempre que o pedido ficar pronto, procure um entregador." Isso é um comando ou uma política? Quem dispara, e o que acontece se nenhum entregador for encontrado? (→ §2, §3, §4)
3. A parede do checkout tem sete eventos, todos do caminho feliz. Que três eventos você pediria ao grupo, e por que eles valem mais do que mais um evento feliz? (→ §4)

<details><summary>Respostas</summary>

1. "Pedido salvo" e "Status alterado" têm cara de banco de dados e não dizem o que aconteceu no negócio (§6). Viram fatos com nome: "Pedido feito", "Pedido aceito pelo restaurante", "Pedido pronto" (cada transição de status vira um evento, A4). "Pedido entregue" já é um bom evento.
2. É uma política: uma regra automática que reage ao evento "Pedido pronto" e dispara o comando "procurar entregador". Ninguém clica (§2, §3). Se nenhum entregador for encontrado, aparece um evento novo ("Nenhum entregador encontrado") e um ponto de dúvida: quanto tempo esperar, e quem avisa o cliente (§4).
3. Por exemplo: "Pagamento recusado", "Pedido cancelado pelo cliente" e "Estoque insuficiente". Os eventos de falha mostram as regras que ninguém escreveu (estorno, prazo, aviso), e é nelas que os sistemas quebram em produção (§4).
</details>

---

## Exercício (≈ 25 min, fora do vídeo)

Use o seu projeto-espinha (ou a loja do aluno, o padrão do curso).

1. Escolha **um fluxo** que começa com um usuário e termina com um resultado (ex.: da compra à entrega, do agendamento à consulta).
2. Escreva de 8 a 15 eventos no passado, **pelo menos 3 do caminho infeliz** (recusa, cancelamento, prazo vencido), e ordene-os numa linha do tempo (papel, quadro branco ou qualquer ferramenta de quadro).
3. Acrescente pelo menos 3 comandos com seus atores, 2 políticas ("sempre que…, então…") e os pontos de dúvida.
4. Marque onde a linguagem muda e proponha os contextos.
5. Com a sua IA: descreva o fluxo em um parágrafo para o Claude Code, ou a IA que você usa, e peça a lista de eventos no passado. Compare com a sua. O que ela inventou que o seu negócio não faz? O que ela viu e você esqueceu?

## Frase-resumo

> **Escreva o negócio como fatos no passado; onde a linguagem muda, nasce um contexto.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Event Storming | workshop em que quem conhece o negócio monta, numa parede, a linha do tempo dos eventos |
| Evento de domínio | fato do negócio que já aconteceu, escrito no passado (pedido entregue) |
| Comando | intenção que causa um evento (fazer pedido) |
| Ator | pessoa ou papel que dispara um comando |
| Política | regra automática: sempre que um evento acontece, dispara um comando |
| Sistema externo | sistema fora do seu controle que participa do fluxo (gateway de pagamento) |
| Ponto de dúvida (*hotspot*) | pergunta que ninguém na sala sabe responder; vira pesquisa ou regra nova |
| Caminho feliz / caminho infeliz | o fluxo em que tudo dá certo / os desvios: recusa, cancelamento, prazo vencido |
| Modelo de leitura | a informação que o ator olha para decidir um comando (a lista de pedidos esperando aceite) |
| Evento-marco | evento que divide a linha do tempo em fases e ajuda a ver onde a linguagem muda |
