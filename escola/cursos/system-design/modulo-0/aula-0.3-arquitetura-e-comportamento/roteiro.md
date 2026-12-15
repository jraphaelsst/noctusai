# Aula 0.3 — Arquitetura é comportamento

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 0 · Como pensar em sistemas |
| Duração-alvo | ~4,6 min de narração (≈ 808 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno avalia um sistema pelas 4 situações em que o comportamento dele importa (crescer, falhar, sofrer pressão, evoluir) e sabe onde vale gastar esforço de arquitetura. |
| Pré-requisito | Aulas 0.1 e 0.2 |
| Fontes (internas, não narradas) | DDIA cap. 1 (pp. 4–8, 16) · Release It! (Nygard), timeouts e degradação · DDIA cap. 5 (atraso de replicação) · S2 K2 · S3 insight I2-06 · E1, vídeo `E1:V32` [07:00–33:45] (escalar passo a passo: máquina maior, balanceador, réplicas, cache, tarefa pesada para a fila; cada passo move o gargalo) |
| Aplicação de referência | iFood no almoço de domingo · Pix fora do ar, reais · "arquitetura atual" de um app genérico crescendo passo a passo (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. São as perguntas P4, P7 e P11 do banco (`banco-de-perguntas.md`, 13 perguntas com gabarito), cada uma com o ponteiro da seção que a responde |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): nova seção "cada passo move o gargalo" (quadro que cresce + halo de gargalo, padrões P1 e P2), com o Balanceador; ritmo de 175 palavras/min · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): degradação graciosa e timeout (lento é pior que cair) no exemplo; precisão na escada de crescimento (a máquina maior dura mais do que parece; cópias de leitura não aliviam gravações e podem atrasar); nova seção 7 "Com a IA" (esquece o "fica lenta"; propõe a solução grande sem medir o gargalo); teste reescrito em cenários; glossário ganha degradação graciosa, timeout e cópia de leitura; marcadores de tempo recontados · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O8 e banco de 13 perguntas em `banco-de-perguntas.md`; narração sem mudança (808 palavras); nova seção "Para aprofundar" (A1 a conta do lento; A2 os três planos B, que o exercício pedia sem a aula ensinar; A3 onde olhar para achar o gargalo; A4 o caso do S3 em 2017); teste com ponteiros; glossário ganha "plano B", "escalar na vertical" e "escalar na horizontal" |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** um painel de sistema todo verde, com o rótulo "terça-feira, 15h". Depois o relógio corre até "sexta, 20h, Black Friday" e os indicadores começam a ficar amarelos.

**NARRAÇÃO:**
Numa terça-feira à tarde, quase todo sistema funciona.
O teste de verdade vem em outro dia: no pico de acessos, quando um servidor cai, quando o time precisa mudar uma regra às pressas.
Arquitetura não é como o sistema parece no desenho. **Arquitetura é como o sistema se comporta.**

### 2. O conceito: as quatro situações (≈ 55 s)

**TELA:** quatro cartões aparecem em volta do sistema: Cresce · Falha · Sofre pressão · Evolui. Cada um acende quando é narrado.

**NARRAÇÃO:**
Um arquiteto olha para quatro situações.
**Quando ele cresce.** Dez vezes mais usuários, dez vezes mais dados. A arquitetura que serve mil pessoas quase nunca serve um milhão do mesmo jeito.
**Quando ele falha.** Um disco queima, um serviço de terceiros fica lento, alguém sobe uma configuração errada. E aqui vai um detalhe importante: um pedaço com defeito não precisa derrubar o sistema inteiro. Bons sistemas são feitos para que um defeito numa peça não vire uma falha para o usuário.
**Quando ele sofre pressão.** Não é crescer devagar, é o pico: a Black Friday, a abertura das vendas de um show, um post que viralizou. A carga vem toda de uma vez.
**Quando ele evolui.** Daqui a dois anos, outras pessoas vão mexer nesse sistema, com regras novas que ninguém imaginou. Ele vai aceitar a mudança ou vai virar uma bomba-relógio?
Repare que nenhuma dessas perguntas é sobre tecnologia. São perguntas sobre comportamento. A tecnologia vem depois, como resposta.

### 3. Exemplo real: um app de delivery na sexta à noite (≈ 50 s)

**TELA:** o diagrama do app de delivery da aula 0.1 reaparece. Os quatro cartões vão sendo aplicados a ele, um por vez. No cartão "Falha", a seta para o serviço de frete ganha um relógio que gira devagar e o rótulo "lento"; um anel de contagem regressiva em volta dele esvazia ("timeout"), e o pedido segue com a etiqueta "frete padrão".

**NARRAÇÃO:**
Volta para o app de delivery.
**Cresce:** a empresa abre em cinquenta cidades novas. O banco de dados que guardava todos os pedidos numa máquina só começa a sofrer.
**Falha:** o serviço que calcula o frete cai. O app inteiro para, ou ele continua aceitando pedidos com um frete padrão e avisa o cliente? Continuar útil sem uma parte tem nome: **degradação graciosa**.
E cuidado com um caso pior que cair: ficar lento. Um serviço lento prende todo mundo que espera por ele. Por isso, toda chamada a outro serviço precisa de um tempo máximo de espera, o **timeout**.
**Pressão:** sexta, oito da noite, jogo de futebol. Os pedidos triplicam em quinze minutos.
**Evolui:** o governo muda a regra de impostos. Quantos lugares do código precisam mudar?
O mesmo sistema, quatro provas diferentes. Um bom arquiteto pensa nas quatro antes que elas aconteçam.

### 4. Crescer na prática: cada passo move o gargalo (≈ 1 min 20 s)

**TELA:** um quadro único com o título "arquitetura atual" (as peças nunca mudam de lugar; entra uma peça nova por passo). Começa com Cliente → Servidor (API) → Banco de dados. O Servidor (API) ganha o halo de alerta. Passo 1: o Servidor (API) fica maior, com a etiqueta "máquina maior"; aparecem duas notas: "tem teto" e "se cair, cai tudo". Passo 2: entram o Balanceador e mais duas cópias do Servidor (API); o halo pula para o Banco de dados. Passo 3: entram duas réplicas do banco (Banco de dados tracejado, "só leitura") e a peça Cache; o halo pula para um cartão "relatório pesado dentro da requisição". Passo 4: entra a Fila e um worker; o halo some. Embaixo, uma linha escrita à mão: "cada passo resolve um gargalo e revela o próximo".

**NARRAÇÃO:**
Crescer tem um padrão que vale a pena conhecer cedo: **cada passo move o gargalo**.
Comece pelo desenho mais simples: um servidor e um banco de dados. Quando o servidor satura, o primeiro passo costuma ser uma máquina maior. Não subestime esse passo: é o mais simples, muitas vezes o mais barato, e dura mais do que parece. Mas tem teto. E, se essa máquina cair, cai tudo.
O passo seguinte é pôr várias cópias do servidor atrás de um **balanceador**, que reparte os pedidos entre elas. O servidor deixou de ser o problema. Só que o banco, que antes sobrava, agora recebe o tráfego de todas as cópias. O gargalo mudou de lugar.
Aí entram cópias do banco só para leitura e um cache na frente dele. As cópias aliviam as leituras; as gravações continuam indo todas para o banco principal, e a cópia pode atrasar um pouco, como os dados derivados da aula passada. O banco respira, e aparece o próximo: aquele relatório pesado que roda dentro da requisição e prende o usuário esperando. Ele vai para uma fila, e alguém processa depois.
Nenhum passo é a resposta final. Cada um resolve um gargalo e revela o seguinte. Por isso o desenho muda com a carga, e você só dá o próximo passo quando mede que precisa dele. Você vai ver cada um desses passos com calma no módulo seis.

### 5. O que você abre mão (≈ 20 s)

**TELA:** uma balança: de um lado "preparar para tudo", do outro "tempo e dinheiro". A balança pende para o lado do custo.

**NARRAÇÃO:**
Agora o lado honesto: preparar um sistema para tudo custa caro. Tempo, dinheiro, complexidade.
Você não precisa que a tela de "sobre nós" aguente um milhão de acessos por segundo.
Então a pergunta certa não é "como deixo tudo perfeito?". É "**em quais situações, e em quais partes, o comportamento importa mais?**".

### 6. Da prática (≈ 20 s)

**TELA:** o diagrama do app com quase tudo em cinza. Só o pagamento e a integração com o banco ficam em destaque.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: as funcionalidades simples ficam com quem programa. O arquiteto entra quando a coisa envolve dinheiro, gateway de pagamento ou integração crítica com outro sistema.
É ali que um erro custa caro, e é ali que vale gastar tempo pensando em falha, pico e evolução.
Saber onde **não** gastar esforço também é arquitetura.

### 7. Com a IA (≈ 25 s)

**TELA:** o tile neutro "IA" lista as dependências do app: "frete", "pagamento", "mapa", cada uma com só uma coluna preenchida, "cai". O aluno acrescenta a segunda coluna, "fica lenta", e ela se enche de pontos de interrogação. Ao lado, uma proposta da IA, "microsserviços + mais servidores", ganha a etiqueta "qual gargalo foi medido?".

**NARRAÇÃO:**
Peça à IA para listar as dependências do seu sistema e dizer, para cada uma, o que acontece quando ela cai e quando ela fica lenta.
Dois erros comuns. Ela costuma responder só o "cai" e esquecer o "fica lenta", que pede timeout. E, para crescer, ela tende a propor a solução grande de uma vez, como dividir em serviços ou multiplicar servidores, sem perguntar qual peça é o gargalo medido. Volte à pergunta da aula: qual peça satura primeiro?

### 8. Fechamento (≈ 10 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: um sistema se prova quando cresce, falha, sofre pressão e evolui. Julgue pelo comportamento e gaste esforço onde o erro custa caro.
Na próxima aula: por que nunca existe a solução perfeita.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O serviço de frete não caiu: passou a responder em dez segundos. Por que isso pode ser pior do que cair, e o que o app precisa ter para continuar aceitando pedidos? *(→ §3; A1)*
2. Você pôs três cópias do servidor atrás de um balanceador, e o site continua lento nos horários de pico. Onde está, provavelmente, o novo gargalo, e por quê? *(→ §4)*
3. Você tem uma semana de trabalho de arquitetura para um app de delivery e precisa dividir entre a tela "sobre nós", a busca e o pagamento. Onde vai a maior parte, e por quê? *(→ §5; §6)*

<details><summary>Respostas</summary>

1. Um serviço lento prende cada pedido que espera por ele, e a espera se acumula até travar o app inteiro. O app precisa de um timeout na chamada e de uma degradação graciosa (por exemplo, seguir com um frete padrão e avisar o cliente). (§3; A1)
2. No banco de dados: agora ele recebe o tráfego das três cópias do servidor. Cada passo move o gargalo; o próximo passo (cópias de leitura, cache) só vem depois de medir. (§4)
3. No pagamento: envolve dinheiro, integração com terceiros e consequências sérias se der errado. A tela "sobre nós" quase não precisa de nada. (§5; §6)
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Use o mesmo app que você escolheu na aula 0.1 (ou o da aula 0.2).

1. Para cada uma das 4 situações (cresce, falha, pressão, evolui), escreva **uma** coisa que poderia dar errado nesse app.
2. Qual dessas 4 situações você acha que esse app mais enfrenta na vida real? Por quê?
3. Aponte **a parte do app** onde um erro custaria mais caro. É ali que um arquiteto gastaria mais tempo.
4. Desenhe o app com um servidor e um banco. Se o número de usuários dobrar todo mês, qual peça vira o gargalo primeiro? E depois que você resolver essa, qual vem em seguida?
5. **Com a IA:** peça à IA que você usa a lista das dependências externas desse app, com o que acontece quando cada uma cai e quando fica lenta. Confira se toda linha tem um timeout e um plano B (degradar, esperar ou parar). Onde faltar, escreva você o plano B antes de perguntar de novo.

## Frase-resumo

> **Um sistema se prova quando cresce, falha, sofre pressão e evolui. Gaste esforço onde o erro custa caro.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Comportamento | como o sistema reage às situações reais, não como ele aparece no desenho |
| Defeito (*fault*) | uma peça do sistema saindo do esperado |
| Falha (*failure*) | o sistema inteiro deixando de atender o usuário |
| Pico | carga que chega toda de uma vez, em pouco tempo |
| Gateway de pagamento | serviço de terceiros que processa pagamentos |
| Gargalo | a peça que satura primeiro e limita o sistema inteiro |
| Balanceador | peça que reparte os pedidos entre várias cópias de um servidor (módulo 6) |
| Degradação graciosa | continuar útil, com menos recursos, quando uma parte do sistema falha |
| Timeout | tempo máximo de espera por uma resposta; passou dele, desiste e segue um plano B (módulo 7) |
| Cópia de leitura (réplica) | cópia do banco que atende leituras; as gravações continuam no banco principal, e ela pode atrasar (módulos 6 e 11) |
| Plano B | o que o sistema faz quando uma dependência cai ou fica lenta: degradar, esperar ou parar |
| Escalar na vertical | crescer trocando a máquina por uma maior (módulo 6) |
| Escalar na horizontal | crescer pondo mais cópias da máquina, atrás de um balanceador (módulo 6) |

## Para aprofundar (leitura, fora do vídeo)

> Leitura curta, para quem quiser ir além do vídeo. Também é conteúdo da aula: algumas
> perguntas do teste apontam para estes itens.

### A1 · A conta do lento: por que esperar derruba

Um servidor atende um número limitado de pedidos **ao mesmo tempo** (a aula 1.2 explica por
quê). A conta de quantos pedidos por segundo ele aguenta é simples:

> **pedidos por segundo ≈ pedidos ao mesmo tempo ÷ tempo de cada pedido**

Exemplo (valores de exemplo): o servidor atende 100 pedidos ao mesmo tempo.

- Normal, cada pedido leva 0,2 s: 100 ÷ 0,2 = **500 pedidos por segundo**.
- O serviço de frete fica lento e cada pedido passa a esperar 10 s por ele: 100 ÷ 10 =
  **10 pedidos por segundo**.
- Na sexta à noite chegam 60 pedidos por segundo. Cinquenta por segundo ficam sem lugar, a
  espera cresce e o app trava. Nada caiu: só ficou lento.
- Com um **timeout** de 1 s na chamada ao frete (e frete padrão quando ele estoura), cada
  pedido fica preso no máximo cerca de 1,2 s: 100 ÷ 1,2 ≈ **83 pedidos por segundo**. Os 60
  passam.

Por isso, lento pode ser pior que cair: quando o serviço cai, muitas vezes a resposta "não deu"
vem rápido e o pedido segue o plano B; quando fica lento, cada pedido fica preso esperando. (Às
vezes, uma máquina que cai também deixa o pedido esperando sem resposta: mais um motivo para o
timeout.) O timeout
transforma o lento em "não deu" rápido. Ele fica um pouco acima do tempo normal da chamada,
nunca em "esperar para sempre". O Módulo 7 aprofunda (novas tentativas, disjuntor).

### A2 · Os três planos B: degradar, esperar, parar

Quando uma dependência cai ou estoura o timeout, o sistema tem três saídas:

| Plano B | O que faz | Quando usar | Exemplo |
|---|---|---|---|
| **Degradar** | segue sem a parte, com algo mais simples | a parte melhora a experiência, mas não é essencial | frete padrão; mostrar o endereço em texto quando o mapa não carrega |
| **Esperar** | guarda a tarefa e faz depois | a tarefa pode acontecer mais tarde sem prejuízo | a notificação espera na fila (aula 0.1) |
| **Parar** | recusa a ação, com aviso claro | seguir sem a parte é pior do que não fazer | não confirmar o pedido se a cobrança não respondeu |

A pergunta que decide: **o que é pior para quem usa e para o negócio: seguir sem a parte,
fazer depois ou não fazer?** No pagamento, confirmar um pedido sem cobrança é pior do que
pedir para tentar de novo.

### A3 · Onde olhar para achar o gargalo

O gargalo é a peça que chega ao limite primeiro. O sinal tem duas partes:

1. **Uma peça perto do limite enquanto as outras sobram.** Processador perto de 100%,
   conexões do banco perto do máximo configurado, memória cheia.
2. **O tempo de resposta sobe quando a carga sobe.**

Onde olhar, num primeiro momento:

- **O painel do provedor** onde o sistema roda mostra, por máquina, o uso de processador,
  memória e rede ao longo do tempo.
- **No servidor Linux**, o comando `top` lista os processos. A coluna `%CPU` diz quanto
  processador cada um usa: 100% é **um núcleo inteiro**. Numa máquina de 4 núcleos, o total
  pode chegar a 400%.
- **No banco**, quantas conexões estão em uso contra o limite configurado, e quais consultas
  estão demorando.

Exemplo de leitura (valores de exemplo): três cópias do servidor a 30–40% de processador, e o
banco a 95%, com 97 de 100 conexões em uso. O gargalo é o banco.

Os dois primeiros passos da escada da seção 4 têm nome: trocar por uma máquina maior é
**escalar na vertical**; pôr mais cópias atrás de um balanceador é **escalar na horizontal**.
As aulas 6.3 e 6.4 aprofundam.

### A4 · Um caso real: um comando digitado errado (S3, 2017)

Em 28 de fevereiro de 2017, o S3, serviço de armazenamento de arquivos da Amazon Web Services,
ficou fora do ar por cerca de quatro horas na região do Norte da Virgínia, nos Estados Unidos.
Segundo o relatório público da própria AWS, um engenheiro rodou um comando para tirar de
operação um pequeno número de servidores, e um dos parâmetros foi digitado errado: saiu um
conjunto muito maior, incluindo partes de que o resto do serviço dependia. Religar essas partes
demorou mais do que o esperado.

Muitos sites e apps que guardavam arquivos no S3 daquela região pararam junto. A AWS mudou a
ferramenta para tirar servidores mais devagar e nunca abaixo de um mínimo.

O que o caso ensina: "alguém sobe uma configuração errada" acontece nas maiores empresas. E um
defeito num serviço de que você depende vira falha para o seu usuário se o seu sistema não tem
plano B para aquela dependência.
