# Aula 14.3 — Serverless

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 14 · Nuvem, custo e segurança de arquitetura |
| Duração-alvo | ~4,7 min de narração (≈ 828 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe quando funções sob demanda são a peça certa: trabalho curto disparado por evento, carga esporádica ou imprevisível, cola entre serviços; conhece os limites (tempo máximo, início a frio, sem estado, conexões com o banco) e sabe que a função consumidora precisa ser idempotente. |
| Pré-requisito | Aulas 14.1 e 14.2 · Aula 6.8 (fila e worker) · Aula 7.5 (idempotência) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V20` [39:02–40:01] (a função como retorno do conversor de vídeo, que atualiza o status no banco), [47:01–47:30] (função "fácil, barata e rápida" que escala muito) · S3 L05 (lacuna G21) · docs da AWS Lambda (cotas: tempo máximo de 15 min, memória até 10.240 MB, concorrência padrão por região; modelo de preço por requisição e por duração; invocação assíncrona com novas tentativas; aviso de invocação recursiva com gatilho do S3) · docs do Amazon S3 (notificações de evento podem chegar mais de uma vez) · caso Prime Video, ver aula 9.4 · página de preços do AWS Lambda (por requisição e por GB-segundo; reconferir antes da produção) · docs do Lambda (destinos e fila de mensagens mortas para invocações assíncronas) |
| Aplicação de referência | gerar miniatura quando uma foto é enviada, simulado · retorno do conversor de vídeo, real (caso da plataforma de vídeo) (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): fila de eventos que falharam; conta do ponto de empate função × contêiner; bloco novo "Com a IA"; teste 1 vira cenário com números |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** o clone recebe uma foto. Um **Servidor (API)** com uma engrenagem (worker) fica ligado num relógio que gira 24 horas. Um contador mostra "fotos por dia: 300" e "tempo de trabalho real: 300 × 0,5 s = 150 s = 2,5 min" (valores de exemplo). O resto do relógio fica cinza, com o rótulo "pago, parado".

**NARRAÇÃO:**
Toda vez que alguém envia uma foto, o seu clone precisa gerar uma miniatura. Trezentas fotos por dia, meio segundo de trabalho cada.
São poucos minutos de trabalho real por dia. Vale manter um servidor ligado as vinte e quatro horas para isso?

### 2. O conceito: código que acorda com um evento (≈ 1 min 10 s)

**TELA:** uma lâmpada com sensor de presença acende quando um ponto de dado passa e apaga logo depois. Ao lado, quatro gatilhos em cartões: "arquivo enviado", "mensagem na fila", "requisição HTTP", "horário". Cada um acende uma caixa pequena com o rótulo **função**. Um medidor embaixo: "paga por chamada e por milissegundo".

**NARRAÇÃO:**
**Serverless**, ou sem servidor, não quer dizer que não existe servidor. Quer dizer que ele não é problema seu.
Você entrega uma **função**: um pedaço de código que roda quando um **evento** chega. Um arquivo enviado, uma mensagem numa fila, uma requisição HTTP, um horário marcado.
O provedor liga um ambiente, roda a função e, depois de um tempo sem uso, desliga. Se chegam mil eventos juntos, ele roda muitas cópias em paralelo. Se não chega nenhum, não roda nada.
E a cobrança acompanha: você paga **por chamada e pelo tempo de execução**, medido em milissegundos e multiplicado pela memória escolhida. Sem evento, a conta é zero.
É como a lâmpada com sensor de presença: só gasta enquanto tem alguém no corredor.

### 3. Exemplo: miniatura e retorno do conversor (≈ 1 min 25 s)

**TELA:** o **Armazenamento de arquivos** com duas pastas, "originais" e "miniaturas". Uma foto entra em "originais", um raio sai da pasta e acende a **função** "gerar miniatura", que grava em "miniaturas". Um ✗ na cor de alerta mostra o desenho errado: a função gravando na mesma pasta que a dispara, com uma seta circular e o rótulo "laço infinito". Depois, um segundo quadro: um conversor de vídeo externo termina e acende uma função "atualizar status", que grava "pronto" no **Banco de dados**. No fim, um evento falha três vezes e cai numa **Fila** separada com o rótulo "eventos que falharam", em vez de sumir.

**NARRAÇÃO:**
No clone, a foto chega na pasta de originais. O próprio armazenamento emite um evento, a função acorda, gera a miniatura e grava na pasta de miniaturas.
Um cuidado que os provedores alertam: se a função grava na mesma pasta que a dispara, cada miniatura dispara outra função. Vira um laço que só para na conta.
O segundo exemplo vem de uma plataforma de vídeo. O serviço de conversão termina de processar um vídeo e avisa. Uma função pequena acorda, troca o status do vídeo para pronto no banco e guarda o endereço do arquivo final.
Repare no padrão: **trabalho curto, disparado por evento, sem horário certo para acontecer**. É aí que a função brilha.
E mais um detalhe: o aviso do evento pode chegar duas vezes, e o provedor repete a chamada quando a função falha. Então a função precisa ser **idempotente**: gerar a mesma miniatura duas vezes, com o mesmo nome, não pode causar nenhum estrago. Todo padrão assíncrono termina assim.
E o evento que falha em todas as tentativas precisa de um destino: uma fila de eventos que falharam, que alguém olha. Sem ela, ele some sem ninguém saber.

### 4. Os limites (≈ 50 s)

**TELA:** quatro cartões com um ícone cada: um relógio "tempo máximo: 15 min (AWS Lambda)", um floco de gelo "início a frio", uma memória vazia "sem estado entre chamadas", e um **Banco de dados** cercado por dezenas de linhas de conexão, na cor de alerta, "conexões demais".

**NARRAÇÃO:**
A função tem limites que definem onde ela não serve.
Ela tem **tempo máximo**: na AWS, quinze minutos. Trabalho longo, como converter um vídeo inteiro, vai para outra peça.
Ela tem **início a frio**: quando não há um ambiente pronto, a primeira chamada espera ele ligar. Pode ser uma fração de segundo ou alguns segundos.
Ela **não guarda estado** entre chamadas. O que precisa durar vai para o banco, o cache ou o armazenamento.
E cada cópia abre a sua conexão com o banco. Mil cópias podem esgotar as conexões de um Postgres. Para isso existem os intermediários de conexão, que reaproveitam poucas conexões para muitas funções.

### 5. O que você abre mão (≈ 1 min 20 s)

**TELA:** um gráfico de custo mensal com duas linhas. "Função" começa em zero e sobe reta com o volume. "Servidor sempre ligado" começa num patamar e sobe devagar. As linhas se cruzam num ponto marcado "faça a conta aqui" (valores de exemplo). A conta aparece embaixo: "função de 0,5 GB × 200 ms ≈ US$ 1,90 por milhão de chamadas" · "300 fotos/dia ≈ centavos por mês" · "contêiner pequeno sempre ligado ≈ US$ 30/mês" · "empate ≈ 16 milhões de chamadas/mês ≈ 6 por segundo, o tempo todo" (valores de exemplo; confira a tabela atual do provedor).

**NARRAÇÃO:**
A função é barata quando o volume é baixo, irregular ou imprevisível. Com volume **alto e constante**, a conta por chamada passa a conta de um servidor ligado o tempo todo.
Faça a conta com o seu caso. Com preços típicos, uma função com meio gigabyte de memória, que roda duzentos milissegundos, custa perto de dois dólares por milhão de chamadas. As trezentas miniaturas por dia custam centavos por mês. Um contêiner pequeno sempre ligado custa, digamos, trinta dólares por mês. A conta empata perto de dezesseis milhões de chamadas por mês, umas seis por segundo, o tempo todo. Acima disso, de forma constante, o contêiner tende a ganhar.
Foi o que aconteceu com um componente de monitoramento do Prime Video, que vimos na aula nove ponto quatro: um caminho de dados de alto volume, picado em funções, ficou caro, e voltou a ser um processo só.
Além do custo, você abre mão de controle: os gatilhos e o formato dos eventos são do provedor, e depurar um fluxo espalhado em várias funções é mais difícil.

### 6. Da prática (≈ 40 s)

**TELA:** o desenho da plataforma de vídeo com o conversor externo, a função pequena e o banco. A função ganha um ✓ e o rótulo "cola entre serviços". Ao lado, um cartão: "escala muito ≠ barato em qualquer volume".

**NARRAÇÃO:**
No desenho de uma plataforma de vídeo, a função cabe exatamente nesse papel de cola: o conversor termina, a função atualiza o banco, e pronto. Poucas linhas de código, nada para manter ligado.
Ele também resume a função como fácil, barata e capaz de escalar para números enormes. As duas primeiras são verdade em volume baixo e irregular, e a escala tem teto: o provedor limita quantas cópias rodam ao mesmo tempo por conta. **Escalar muito não quer dizer sair barato em qualquer volume.**

### 7. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA": "a função da miniatura + a configuração do gatilho". Ao lado, um cartão "confira", com três itens: "conexão nova com o banco a cada chamada? ✗" · "grava a saída no mesmo lugar que dispara a função? ✗" · "sem destino para os eventos que falham? ✗".

**NARRAÇÃO:**
Com a IA, peça a função e a configuração do gatilho. E confira três erros comuns.
Abrir uma conexão nova com o banco dentro de cada chamada, em vez de reaproveitá-la entre chamadas e passar por um intermediário de conexões.
Gravar a saída no mesmo lugar que dispara a função: o laço da conta infinita.
E não configurar o destino dos eventos que falham em todas as tentativas.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a função é a peça certa para trabalho curto, disparado por evento, com carga irregular. E ela precisa ser idempotente.
Na próxima aula: como proteger a infraestrutura inteira, da rede ao disco.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Uma API recebe cerca de 50 pedidos por segundo, o dia inteiro, todos os dias. Alguém propõe migrar tudo para funções "para economizar". O que você calcula antes de responder, e qual resposta é provável? E em que caso do mesmo sistema a função seria a peça certa?
2. Por que a função que gera miniaturas precisa ser idempotente?
3. Mil cópias de uma função começam a rodar ao mesmo tempo. Que problema isso pode causar no banco, e o que ajuda?

<details><summary>Respostas</summary>

1. O custo por mês nos dois modelos: chamadas × (preço por chamada + memória × duração) contra servidores sempre ligados, com os preços atuais. 50 pedidos por segundo constantes são uns 130 milhões de chamadas por mês, muito acima do ponto de empate do exemplo da aula (~16 milhões): o contêiner tende a sair mais barato. A função é a peça certa para o trabalho curto, por evento e irregular do mesmo sistema: a miniatura quando uma foto chega, o retorno de um serviço externo, uma tarefa diária curta.
2. Porque o evento pode chegar mais de uma vez e o provedor repete a chamada quando ela falha. Processar duas vezes precisa dar o mesmo resultado (a mesma miniatura, com o mesmo nome).
3. Cada cópia abre a sua conexão e o banco esgota o limite de conexões. Um intermediário de conexões, que reaproveita poucas conexões para muitas funções, ajuda; limitar a concorrência da função também.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Use o seu projeto-espinha (ou a loja do aluno).

1. Liste os trabalhos do projeto que são **disparados por evento** (arquivo enviado, pagamento confirmado, horário).
2. Para cada um, decida: função, worker consumindo uma fila, ou dentro da própria API. Justifique pelo volume, pela duração e pela latência que o usuário tolera.
3. Para a função que você escolheu, escreva como ela fica idempotente (qual chave ou nome garante que processar duas vezes não estraga nada).
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, o volume a partir do qual um servidor pequeno sai mais barato que a função, com os preços atuais do provedor. Refaça a conta na calculadora oficial.

## Frase-resumo

> **Função é para trabalho curto, disparado por evento, com carga irregular. E ela precisa ser idempotente.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Serverless | modelo em que o provedor cuida dos servidores e você entrega só o código |
| Função (FaaS) | código que roda quando um evento chega e é cobrado por chamada e por tempo |
| Gatilho | o evento que acorda a função (arquivo enviado, mensagem, requisição, horário) |
| Início a frio (*cold start*) | a espera da primeira chamada enquanto o ambiente da função liga |
| Sem estado | nada fica guardado na função entre uma chamada e outra |
| Concorrência | quantas cópias da função rodam ao mesmo tempo; o provedor limita |
| Intermediário de conexões | serviço que reaproveita poucas conexões com o banco para muitos clientes |
| Idempotente | processar a mesma coisa duas vezes dá o mesmo resultado que processar uma |
| Fila de eventos que falharam (*dead-letter queue*) | destino dos eventos que falharam em todas as tentativas, para alguém analisar, em vez de sumirem |
| Ponto de empate | volume a partir do qual um servidor sempre ligado sai mais barato que a função |
