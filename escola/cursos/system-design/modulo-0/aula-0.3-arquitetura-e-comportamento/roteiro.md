# Aula 0.3 — Arquitetura é comportamento

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 0 · Como pensar em sistemas |
| Duração-alvo | ~10,5 min de narração (≈ 1.839 palavras a ~175 palavras/min), sem teto, mais as pausas de interação |
| Objetivo | Ao final, o aluno avalia um sistema pelas 4 situações em que o comportamento dele importa (crescer, falhar, sofrer pressão, evoluir) e sabe onde vale gastar esforço de arquitetura. |
| Pré-requisito | Aulas 0.1 e 0.2 |
| Fontes (internas, não narradas) | DDIA cap. 1 (pp. 4–8, 16) · Release It! (Nygard), timeouts e degradação · DDIA cap. 5 (atraso de replicação) · S2 K2 · S3 insight I2-06 · E1, vídeo `E1:V32` [07:00–33:45] (escalar passo a passo: máquina maior, balanceador, réplicas, cache, tarefa pesada para a fila; cada passo move o gargalo) · checagem de fatos 2026-12-15: AWS, resumo público do incidente do S3, 28/02/2017, us-east-1, entrada do comando digitada errado, 9h37–13h54 PST (~4 h 17 min), ferramenta passou a remover capacidade mais devagar e nunca abaixo do mínimo, https://aws.amazon.com/message/41926/ (lido 2026-12-15) |
| Aplicação de referência | iFood no almoço de domingo · Pix fora do ar, reais · "arquitetura atual" de um app genérico crescendo passo a passo (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. São as perguntas P4, P7 e P11 do banco (`banco-de-perguntas.md`, 13 perguntas com gabarito), cada uma com o ponteiro da seção que a responde |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): nova seção "cada passo move o gargalo" (quadro que cresce + halo de gargalo, padrões P1 e P2), com o Balanceador; ritmo de 175 palavras/min · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): degradação graciosa e timeout (lento é pior que cair) no exemplo; precisão na escada de crescimento (a máquina maior dura mais do que parece; cópias de leitura não aliviam gravações e podem atrasar); nova seção 7 "Com a IA" (esquece o "fica lenta"; propõe a solução grande sem medir o gargalo); teste reescrito em cenários; glossário ganha degradação graciosa, timeout e cópia de leitura; marcadores de tempo recontados · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O8 e banco de 13 perguntas em `banco-de-perguntas.md`; narração sem mudança (808 palavras); nova seção "Para aprofundar" (A1 a conta do lento; A2 os três planos B, que o exercício pedia sem a aula ensinar; A3 onde olhar para achar o gargalo; A4 o caso do S3 em 2017); teste com ponteiros; glossário ganha "plano B", "escalar na vertical" e "escalar na horizontal" · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 7. Aprofundando (≈ 4 min 50 s)

**TELA:** os quatro cartões da seção 2 voltam pequenos em volta do sistema: Cresce · Falha · Sofre pressão · Evolui. Uma etiqueta em tinta: "Aprofundando".

**NARRAÇÃO:**
Até aqui, o básico. Agora, as contas e os casos: por que um serviço lento derruba mais que um serviço caído, os três planos B quando uma parte falha, onde olhar para achar o gargalo, e um caso real de configuração errada.

#### A1 — A conta do lento: por que esperar derruba

**TELA:** um servidor desenhado como uma sala com 100 cadeiras: "100 pedidos ao mesmo tempo". Em cima, a fórmula: "pedidos por segundo ≈ pedidos ao mesmo tempo ÷ tempo de cada pedido".

**NARRAÇÃO:**
Um servidor atende um número limitado de pedidos ao mesmo tempo. A aula um ponto dois explica por quê. E a conta de quantos pedidos por segundo ele aguenta é simples: pedidos ao mesmo tempo, dividido pelo tempo de cada pedido.

**TELA:** valores de exemplo, em três quadros. "Normal: cada pedido 0,2 s → 100 ÷ 0,2 = 500 por segundo". "Frete lento: cada pedido espera 10 s → 100 ÷ 10 = 10 por segundo"; chegam 60 por segundo, 50 ficam de fora, a fila na porta cresce e o app ganha o halo de alerta, com a etiqueta "nada caiu". "Timeout de 1 s + frete padrão: cada pedido ≤ ~1,2 s → 100 ÷ 1,2 ≈ 83 por segundo"; os 60 passam ✓.

**NARRAÇÃO:**
Um exemplo, com valores de exemplo. O servidor atende cem pedidos ao mesmo tempo.
No normal, cada pedido leva dois décimos de segundo. Cem dividido por zero vírgula dois: quinhentos pedidos por segundo.
Agora o serviço de frete fica lento, e cada pedido passa a esperar dez segundos por ele. Cem dividido por dez: dez pedidos por segundo.
Na sexta à noite, chegam sessenta pedidos por segundo. Cinquenta por segundo ficam sem lugar, a espera cresce e o app trava. Repare: nada caiu. Só ficou lento.
Agora ponha um timeout de um segundo na chamada ao frete, com frete padrão quando ele estoura. Cada pedido fica preso no máximo cerca de um vírgula dois segundo. Cem dividido por um vírgula dois dá uns oitenta e três pedidos por segundo. Os sessenta passam.

**TELA:** dois caminhos. "Caiu: 'não deu' rápido → plano B". "Lento: cada pedido preso esperando". Uma tesoura com o rótulo "timeout" corta a espera longa e a transforma em "não deu" rápido. Etiqueta: "um pouco acima do tempo normal · nunca 'esperar para sempre'". Embaixo, pequeno: "Módulo 7: novas tentativas, disjuntor".

**NARRAÇÃO:**
Por isso, lento pode ser pior que cair. Quando o serviço cai, muitas vezes a resposta "não deu" vem rápido, e o pedido segue o plano B. Quando fica lento, cada pedido fica preso esperando. E às vezes uma máquina que cai também deixa o pedido esperando sem resposta: mais um motivo para o timeout.
O timeout transforma o lento num "não deu" rápido. Ele fica um pouco acima do tempo normal da chamada, nunca em "esperar para sempre". O Módulo sete aprofunda, com novas tentativas e o disjuntor.

#### A2 — Os três planos B: degradar, esperar, parar

**TELA:** uma tabela que se preenche linha por linha: "Plano B · O que faz · Quando usar · Exemplo".
- **Degradar** · segue sem a parte, com algo mais simples · a parte melhora a experiência, mas não é essencial · frete padrão; o endereço em texto quando o mapa não carrega
- **Esperar** · guarda a tarefa e faz depois · a tarefa pode acontecer mais tarde sem prejuízo · a notificação espera na fila (aula 0.1)
- **Parar** · recusa a ação, com aviso claro · seguir sem a parte é pior do que não fazer · não confirmar o pedido se a cobrança não respondeu

**NARRAÇÃO:**
Quando uma dependência cai ou estoura o timeout, o sistema tem três saídas.
**Degradar**: seguir sem a parte, com algo mais simples. Serve quando a parte melhora a experiência, mas não é essencial. O frete padrão, ou mostrar o endereço em texto quando o mapa não carrega.
**Esperar**: guardar a tarefa e fazer depois. Serve quando a tarefa pode acontecer mais tarde sem prejuízo. É a notificação esperando na fila, como na aula zero ponto um.
**Parar**: recusar a ação, com um aviso claro. Serve quando seguir sem a parte é pior do que não fazer. Por exemplo, não confirmar o pedido se a cobrança não respondeu.
A pergunta que decide é: o que é pior para quem usa e para o negócio, seguir sem a parte, fazer depois ou não fazer? No pagamento, confirmar um pedido sem cobrança é pior do que pedir para tentar de novo.

#### A3 — Onde olhar para achar o gargalo

**TELA:** o quadro "arquitetura atual" da seção 4. Duas etiquetas de sinal: "1 · uma peça perto do limite enquanto as outras sobram" · "2 · o tempo de resposta sobe quando a carga sobe".

**NARRAÇÃO:**
O gargalo é a peça que chega ao limite primeiro. O sinal tem duas partes. Primeiro, uma peça está perto do limite enquanto as outras sobram: processador perto de cem por cento, conexões do banco perto do máximo configurado, memória cheia. Segundo, o tempo de resposta sobe quando a carga sobe.

**TELA:** três lugares para olhar. "Painel do provedor: processador, memória e rede por máquina, ao longo do tempo". Um terminal com a saída do comando `top`, a coluna `%CPU` circulada: "100% = 1 núcleo inteiro · 4 núcleos → até 400%". "Banco: conexões em uso × limite · consultas demorando".

**NARRAÇÃO:**
Onde olhar, num primeiro momento? Em três lugares.
No painel do provedor onde o sistema roda. Ele mostra, por máquina, o uso de processador, memória e rede ao longo do tempo.
No servidor Linux, o comando top lista os processos. Olhe a coluna de CPU: ela diz quanto processador cada processo usa. Cuidado: cem por cento ali é um núcleo inteiro. Numa máquina de quatro núcleos, o total pode chegar a quatrocentos por cento.
E no banco: quantas conexões estão em uso contra o limite configurado, e quais consultas estão demorando.

**TELA:** valores de exemplo. "Servidor 1: 32% · Servidor 2: 38% · Servidor 3: 35%" em verde; "Banco: 95% · 97/100 conexões" com o halo de alerta. Depois, os dois primeiros passos da escada da seção 4 ganham nome: "máquina maior = escalar na vertical" · "mais cópias atrás do balanceador = escalar na horizontal". Pequeno: "aulas 6.3 e 6.4".

**NARRAÇÃO:**
Um exemplo de leitura, com valores de exemplo: três cópias do servidor entre trinta e quarenta por cento de processador, e o banco a noventa e cinco por cento, com noventa e sete de cem conexões em uso. O gargalo é o banco.
E os dois primeiros passos daquela escada de crescimento têm nome. Trocar por uma máquina maior é **escalar na vertical**. Pôr mais cópias atrás de um balanceador é **escalar na horizontal**. As aulas seis ponto três e seis ponto quatro aprofundam.

#### A4 — Um caso real: um comando digitado errado (S3, 2017)

**TELA:** uma linha do tempo: "28 fev. 2017 · S3 (armazenamento de arquivos da AWS) · região Norte da Virgínia, EUA · ~4 h fora". Um terminal genérico com um comando "tirar poucos servidores de operação"; um parâmetro fica vermelho, e um bloco muito maior de servidores se apaga, incluindo partes de que o resto do serviço dependia. Em volta, tiles genéricos de sites e apps, sem logo, se apagam junto. Fonte no canto: "relatório público da AWS".

**NARRAÇÃO:**
Por último, um caso real. Em vinte e oito de fevereiro de dois mil e dezessete, o S3, o serviço de armazenamento de arquivos da Amazon Web Services, ficou fora do ar por cerca de quatro horas na região do Norte da Virgínia, nos Estados Unidos.
Segundo o relatório público da própria AWS, um engenheiro rodou um comando para tirar de operação um pequeno número de servidores, e um dos parâmetros foi digitado errado. Saiu um conjunto muito maior, incluindo partes de que o resto do serviço dependia. E religar essas partes demorou mais do que o esperado.
Muitos sites e apps que guardavam arquivos no S3 daquela região pararam junto.

**TELA:** a ferramenta corrigida: "tira servidores mais devagar · nunca abaixo de um mínimo". Depois, o app de delivery com uma dependência apagada e um plano B aceso.

**NARRAÇÃO:**
A AWS mudou a ferramenta para tirar servidores mais devagar, e nunca abaixo de um mínimo.
O que o caso ensina? "Alguém sobe uma configuração errada" acontece nas maiores empresas. E um defeito num serviço de que você depende vira falha para o seu usuário, se o seu sistema não tem plano B para aquela dependência.

### 8. Com a IA (≈ 1 min 30 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (ou a IA que você usa), com o selo "demonstração · a IA executa, você julga". O pedido: "Liste as dependências externas do meu app de delivery e diga, para cada uma, o que acontece quando ela cai e quando fica lenta." A resposta (exemplo), uma tabela: "frete · cai: erro na tela" · "pagamento · cai: o pedido não fecha" · "mapa · cai: tela sem mapa". A coluna "fica lenta" vem vazia; o aluno a acrescenta, e ela se enche de pontos de interrogação.

**NARRAÇÃO:**
Agora, a aula feita com uma IA. Aqui, o Claude Code; o pedido é o mesmo na IA que você usa.
O básico: peça a lista das dependências do seu sistema, com o que acontece quando cada uma cai e quando fica lenta.
Repare na tabela que voltou: a coluna "cai" está preenchida, a coluna "fica lenta" está vazia. É o primeiro erro típico: ela responde o "cai" e esquece o "fica lenta". E um serviço de terceiros que fica lento é uma das falhas desta aula. Peça a segunda coluna, e não aceite a tabela sem ela.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Para cada dependência, proponha o timeout e o plano B (degradar, esperar ou parar). E, com esta leitura do painel, diga o que fazer para aguentar o dobro: 3 servidores entre 30% e 40% de processador; banco a 95%, com 97 de 100 conexões em uso." A resposta (exemplo): "frete · timeout de 30 s · degradar (frete padrão)" · "pagamento · degradar: confirma o pedido e cobra depois" · "para crescer: dividir em microsserviços e passar para 6 servidores". Marcas em tinta: "30 s ≫ tempo normal da chamada (A1)" · "pagamento: parar, não degradar (A2)" · "qual gargalo foi medido? → o banco (A3)".

**NARRAÇÃO:**
Agora, aprofundando. Peça o timeout e o plano B de cada dependência e, com a leitura do painel, o que fazer para aguentar o dobro.
Confira com as três partes. O frete veio com timeout de trinta segundos. Pelo A um, o timeout fica um pouco acima do tempo normal da chamada; trinta segundos prendem cada pedido quase como se não houvesse timeout. O pagamento veio com o plano "degradar, cobrar depois". Pelo A dois, confirmar um pedido sem cobrança é pior do que pedir para tentar de novo. Ali, o plano é parar.
E o segundo erro típico: para crescer, ela propõe a solução grande de uma vez, dividir em serviços e dobrar os servidores, sem perguntar qual peça é o gargalo medido. Leia o painel, como no A três: os servidores sobram; o banco está a noventa e cinco por cento, com noventa e sete de cem conexões. Mais servidores só mandariam mais pedidos para o banco. Volte à pergunta da aula: qual peça satura primeiro?

### 9. Fechamento (≈ 10 s)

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
