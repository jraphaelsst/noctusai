# Aula 10.3 — Event Storming na prática

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Decompor sistemas: domínio e fronteiras |
| Duração-alvo | ~4,7 min de narração (≈ 828 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno conduz um Event Storming simples: descobre os eventos de domínio no passado, os comandos e quem os dispara, as políticas e os pontos de dúvida, e usa a mudança de linguagem na parede para propor os contextos. |
| Pré-requisito | Aulas 10.1 e 10.2 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V21` [37:01–40:30] (eventos precisam ser modelados; eventos são do domínio; sem conhecer o domínio, não dá para distribuir) · E1, vídeo `E1:V23` [24:01–24:31] (DDD e Event Storming como resposta para modelar) · S3 L05 0:15:30–0:16:00, 0:23:00–0:31:30 (insights I2-15, I2-16, I2-19, I2-21) · Brandolini, *Introducing EventStorming* (Leanpub) |
| Aplicação de referência | workshop com o fluxo do delivery, simulado (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): seção "o caminho infeliz, e o que a parede vira" (eventos de falha; cada evento vira uma linha gravada na mesma transação); bloco "Com a IA"; perguntas do teste viraram cenários |
| Produção (vídeo) | não produzida |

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

### 7. Com a IA (≈ 30 s)

**TELA:** uma janela de conversa genérica devolve uma lista de eventos: "PedidoCriado", "PedidoAtualizado", "StatusAlterado", "PedidoEntregue". Os dois do meio ficam na cor de alerta. Um cartão de conferência aparece ao lado: "alguém do negócio diria esta frase?" e "e se não acontecer?". A lista ganha "Pagamento recusado" e "Nenhum entregador encontrado".

**NARRAÇÃO:**
A IA ajuda a preparar o workshop: descreva o fluxo e peça os eventos no passado, os comandos e as políticas.
Confira dois vícios. A lista vem com cara de banco de dados: pedido criado, pedido atualizado, status alterado. Troque cada um pelo fato do negócio. E vem só com o caminho feliz. Peça, de forma explícita, os eventos de falha, de prazo vencido e de cancelamento. E lembre: a lista dela é rascunho, a parede é de quem vive o negócio.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: escreva o negócio como uma linha do tempo de fatos no passado. Comandos, atores e políticas explicam os fatos, e as mudanças de linguagem mostram os contextos.
Na próxima aula: como esses contextos se relacionam, e como impedir que o modelo de um contamine o outro.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A parede do seu time tem "Pedido salvo", "Status alterado" e "Pedido entregue". Quais você reescreve, e como?
2. "Sempre que o pedido ficar pronto, procure um entregador." Isso é um comando ou uma política? Quem dispara, e o que acontece se nenhum entregador for encontrado?
3. A parede do checkout tem sete eventos, todos do caminho feliz. Que três eventos você pediria ao grupo, e por que eles valem mais do que mais um evento feliz?

<details><summary>Respostas</summary>

1. "Pedido salvo" e "Status alterado" têm cara de banco de dados e não dizem o que aconteceu no negócio. Viram fatos com nome: "Pedido feito", "Pedido aceito pelo restaurante", "Pedido pronto". "Pedido entregue" já é um bom evento.
2. É uma política: uma regra automática que reage ao evento "Pedido pronto" e dispara o comando "procurar entregador". Ninguém clica. Se nenhum entregador for encontrado, aparece um evento novo ("Nenhum entregador encontrado") e um ponto de dúvida: quanto tempo esperar, e quem avisa o cliente.
3. Por exemplo: "Pagamento recusado", "Pedido cancelado pelo cliente" e "Estoque insuficiente". Os eventos de falha mostram as regras que ninguém escreveu (estorno, prazo, aviso), e é nelas que os sistemas quebram em produção.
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
