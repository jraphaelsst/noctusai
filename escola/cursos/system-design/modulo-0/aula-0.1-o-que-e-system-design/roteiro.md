# Aula 0.1 — O que é system design (e o que não é)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 0 · Como pensar em sistemas |
| Duração-alvo | ~9,9 min de narração (≈ 1.724 palavras a ~175 palavras/min), sem teto, mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe o que é system design, o que não é, e quais são as 3 perguntas que um arquiteto faz sobre qualquer sistema. |
| Pré-requisito | nenhum |
| Fontes (internas, não narradas) | DDIA cap. 1 (pp. 1–4, 20) · vídeo S2 (K1, K4, K8) · S3 L05 (encerramento do arquiteto de soluções) · S3 insight I2-38 · E1, vídeo `E1:V36` [01:34–12:54] (por que a disciplina existe) · relatório da conferência de engenharia de software da OTAN (Garmisch, 1968) · checagem de fatos 2026-12-15: conferência da OTAN em Garmisch, 7–11/10/1968, com o debate sobre a "software crisis" (relatório Naur e Randell), http://homepages.cs.ncl.ac.uk/brian.randell/NATO/nato1968.PDF (lido 2026-12-15) |
| Aplicação de referência | iFood (app de delivery), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. São as perguntas P1, P8 e P6 do banco (`banco-de-perguntas.md`, 13 perguntas com gabarito), cada uma com o ponteiro da seção que a responde |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): entra a seção 3 "De onde vem essa disciplina" (a crise do software, 4 marcos, que estava pendente para a re-produção); "mostrar pode atrasar, cobrar não" no custo do cache; ordem das seções alinhada à METODOLOGIA §3 (as três perguntas antes do Da prática, que agora fecha apontando para elas); nova seção 9 "Com a IA"; a TELA do Da prática troca "logos genéricos" por tiles sem logo (linha de design, lista "evitar"); teste reescrito em cenários; exercício ganha o passo 5 com a IA; glossário ganha "crise do software"; duração recontada a ~175 palavras/min (a ficha usava 140). **A narração mudou: a v3 produzida ficou fora do roteiro e precisa de nova produção com TTS** · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O8 e banco de 13 perguntas em `banco-de-perguntas.md`; a seção 6 ganha uma frase com os dois jeitos de manter o cache certo (a seção 9 mandava perguntar "como fica certo" sem ensinar a resposta): 1.005 → 1.033 palavras; nova seção "Para aprofundar" (A1 reconhecer as cinco peças de fora do app; A2 validade e apagar na mudança, com a conta do atraso); teste com ponteiros; glossário ganha "validade (TTL)" e "invalidar" · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) · versão anterior, fora do roteiro atual: **v3 (2026-12-04), kit do curso, linha v1.2:** 4:20, 180,7 ppm (voz 1,10×, pausas aparadas), −16,0 LUFS / −1,8 dBTP, 0 violações de legenda em 79 (legendas sincronizadas por palavra), 0 quadros com legenda sobre o desenho (eram 3.034 na v2). Aguardando o dono. Histórico: v2 5:59 (pausas inseridas, abandonada). Arquivos fora do git: `_private-studies/system-design/producao/aula-0.1/`. |
| Pendente para a próxima re-produção | aplicado em 2026-12-05: a crise do software (E1, vídeo `E1:V36` [01:34–12:54]; conferência de engenharia de software da OTAN, 1968) entrou na seção 3. A aula continua sem citar SOLID (se um dia citar: princípios reunidos por Robert Martin, sigla de Michael Feathers). **Re-produzir a aula inteira (nova narração)** |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** um celular. Um dedo toca em "Fazer pedido" num app de delivery. A tela congela no toque.

**NARRAÇÃO:**
Você abre um app de delivery, escolhe uma pizza e toca em "fazer pedido". Um segundo depois aparece: "pedido confirmado".
Agora a pergunta desta aula: o que aconteceu nesse um segundo?
Quem programa há pouco tempo costuma responder "o app chamou a API e salvou no banco". Não está errado. Mas é só a ponta do iceberg. E é exatamente debaixo da água que mora o system design.

### 2. O que system design NÃO é (≈ 30 s)

**TELA:** três cartões riscados, um de cada vez: "Telas bonitas", "Escolher framework", "Desenhar caixinhas".

**NARRAÇÃO:**
Antes de dizer o que é, vamos tirar três confusões do caminho.
Primeira: system design não é design de interface. Cores, botões e telas são outra área, com outro nome. Aqui a gente fala do que roda por trás das telas.
Segunda: não é escolher framework. Trocar uma linguagem por outra quase nunca resolve um problema de arquitetura.
Terceira, e essa é a mais comum: não é sair desenhando caixinha de servidor, banco e balanceador de carga. Desenhar vem depois. Primeiro vêm as perguntas. A gente volta nisso daqui a pouco.

### 3. De onde vem essa disciplina (≈ 35 s)

**TELA:** uma linha do tempo horizontal no papel claro, com 4 marcos escritos à mão, sem fotos, que entram um por vez: "anos 1960 · os programas crescem mais rápido que as equipes" → "1968 · a 'crise do software' ganha nome" → "anos 1970–1990 · módulos, programação estruturada, objetos" → "anos 2000 · milhões de pessoas no mesmo sistema". O último marco fica aceso, e dele sai uma seta para as palavras "dados · escala · falha".

**NARRAÇÃO:**
Essa preocupação não é nova. Nos anos sessenta, os computadores ficaram mais potentes, e os programas cresceram mais rápido do que as equipes conseguiam controlar: projetos atrasados, caros e cheios de defeitos.
Em mil novecentos e sessenta e oito, uma conferência deu nome ao problema, a **crise do software**, e popularizou a expressão engenharia de software. Vieram os módulos, a programação estruturada, a orientação a objetos: jeitos de dividir a complexidade.
Com a internet, chegou o problema de hoje: milhões de pessoas usando o mesmo sistema ao mesmo tempo, com dados que não podem se perder. É dele que o system design trata.

### 4. O conceito (≈ 1 min 5 s)

**TELA:** uma caixa de ferramentas se abre. Saem cinco peças, cada uma com um ícone e o nome: Banco de dados · Cache · Busca · Fila · Processamento em lote.

**NARRAÇÃO:**
Quase toda aplicação moderna é montada com as mesmas cinco peças.
Um **banco de dados**, para guardar a informação e achar de novo depois.
Um **cache**, para lembrar o resultado de uma consulta cara e responder rápido na próxima vez.
Um **índice de busca**, para o usuário achar coisas digitando uma palavra ou usando filtros.
Uma **fila**, para mandar uma tarefa para outro processo fazer depois, sem deixar o usuário esperando.
E o **processamento em lote**, que de tempos em tempos pega um volume grande de dados acumulados e calcula alguma coisa.

**TELA:** as cinco peças se encaixam em volta de uma caixa central chamada "Seu código". Linhas ligam tudo.

**NARRAÇÃO:**
Nenhuma dessas peças resolve tudo sozinha. Então você junta várias, e quem cola uma na outra é o seu código.
E aqui está a virada de chave: no momento em que você junta essas peças atrás de uma mesma API, você criou um sistema novo. Um sistema que não existia, feito sob medida para o seu problema.
Isso faz de você mais do que alguém que programa telas e endpoints. Você passa a ser quem projeta um sistema de dados.
**System design é isso: decidir quais peças usar, como ligá-las, e o que o sistema garante para quem usa.**

### 5. Exemplo real (≈ 40 s)

**TELA:** volta o toque em "Fazer pedido". Agora a câmera "mergulha" e mostra as peças acendendo em sequência.

**NARRAÇÃO:**
Volta para a pizza.
Quando você abriu o app, o cardápio apareceu na hora. Ele provavelmente veio de um **cache**, não do banco.
Quando você digitou "calabresa", quem achou foi o **índice de busca**.
Quando você tocou em "fazer pedido", o pedido foi gravado no **banco de dados**. Essa é a fonte da verdade.
Logo depois, uma mensagem entrou numa **fila**: avisar o restaurante, mandar a notificação para o seu celular, chamar um entregador. Nada disso precisou acontecer antes do "pedido confirmado".
E de madrugada, um **processamento em lote** junta todos os pedidos do dia para gerar o relatório de vendas do restaurante.
Cinco peças, um toque. É assim que um sistema de verdade se parece por baixo.

### 6. O que você abre mão (≈ 1 min)

**TELA:** o preço da pizza muda no banco: R$ 50 → R$ 55. No cache, continua R$ 50. Um halo de alerta pisca entre os dois. Depois, duas setas saem do pedido: "mostrar o cardápio" aponta para o Cache, com a etiqueta "pode atrasar"; "cobrar" aponta para o Banco de dados, com a etiqueta "lê a fonte da verdade".

**NARRAÇÃO:**
Agora o lado que ninguém conta: cada peça nova tem um preço.
O restaurante mudou o preço da pizza de cinquenta para cinquenta e cinco reais. O banco já sabe. Mas o cache ainda mostra cinquenta.
Quem garante que os dois vão concordar? Nenhuma ferramenta faz isso por você. Essa garantia agora é sua. Há dois jeitos básicos de cumprir: a cópia no cache vale só por alguns segundos e expira, ou o sistema apaga a cópia sempre que o banco muda.
Essa é a primeira lição de arquitetura: **toda peça que você adiciona resolve um problema e cria uma responsabilidade.** Ganhar velocidade com um cache custa o trabalho de manter o cache certo. Não existe peça de graça.
Na prática, a saída comum é separar mostrar de cobrar. O cardápio pode vir do cache, com alguns segundos de atraso. Na hora de fechar o pedido, o preço é lido do banco, e se mudou, o cliente vê o preço novo antes de confirmar. Mostrar pode atrasar. Cobrar, não.

### 7. As três perguntas (≈ 40 s)

**TELA:** três ícones grandes aparecem um a um: um raio (falha), uma seta subindo (cresce), um calendário virando páginas (muda).

**NARRAÇÃO:**
Então, se não começamos desenhando caixinhas, começamos por onde?
Por três perguntas, que você vai carregar pelo curso inteiro.
**O que acontece quando ele falha?** Um disco queima, um serviço fica lento, alguém faz uma configuração errada. O sistema continua funcionando? Isso se chama **confiabilidade**.
**O que acontece quando ele cresce?** Dez vezes mais usuários, dez vezes mais dados. Ele aguenta, e o que precisa mudar? Isso se chama **escalabilidade**.
**O que acontece quando ele muda?** Daqui a dois anos, outras pessoas vão mexer nele. Vai ser fácil ou vai ser um pesadelo? Isso se chama **manutenibilidade**.
Cada uma dessas palavras vai ganhar aulas próprias. Por enquanto, guarde as perguntas.

### 8. Da prática (≈ 20 s)

**TELA:** tiles genéricos de "empresa grande", sem logo, com diagramas enormes atrás; um aviso aparece por cima: "o problema deles ≠ o seu".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: não copie a arquitetura das grandes empresas.
O desenho delas parece complicado porque resolve problemas que talvez você nunca tenha: milhões de acessos por segundo, times espalhados pelo mundo.
Começar com as peças delas sem ter os problemas delas é pagar o preço sem levar o benefício.
Comece pelas três perguntas, aplicadas ao seu problema, não ao delas.

### 9. Aprofundando (≈ 2 min 54 s)

**TELA:** a caixa de ferramentas da seção 4 volta, fechada. Uma etiqueta em tinta: "Aprofundando".

**NARRAÇÃO:**
Até aqui, o básico. Agora, duas coisas que você vai usar já no exercício: como reconhecer as cinco peças olhando o app de fora, e como o cache fica certo quando o banco muda.

#### A1 — Como reconhecer as cinco peças de fora do app

**TELA:** uma tabela de três colunas, escrita à mão, que se preenche linha por linha: "Peça · O sinal, de fora · Exemplo".
- Banco de dados · continua lá quando você troca de celular, sai e entra de novo · seus pedidos antigos, seu endereço
- Cache · aparece na hora ao abrir; às vezes um pouco desatualizado, muda quando você atualiza a tela · o cardápio; um contador que "pula" ao recarregar
- Índice de busca · aceita erro de digitação, sugere enquanto você digita, filtra por várias coisas ao mesmo tempo · "calabreza" acha "calabresa"
- Fila · algo chega segundos ou minutos **depois** da ação, e a ação não esperou · o e-mail de confirmação; "o restaurante aceitou o seu pedido"
- Processamento em lote · aparece de tempos em tempos, calculado sobre muitos dados · o resumo da semana; a retrospectiva do ano

**NARRAÇÃO:**
Você não vê o código de um app. Mas vê o comportamento dele, e cada peça deixa um sinal.
O banco de dados é o que continua lá quando você troca de celular, sai da conta e entra de novo: seus pedidos antigos, seu endereço.
O cache aparece na hora quando você abre o app. Às vezes mostra algo um pouco desatualizado, que muda quando você atualiza a tela. O cardápio, ou um contador que pula quando você recarrega.
O índice de busca aceita erro de digitação, sugere enquanto você digita e filtra por várias coisas ao mesmo tempo. Você escreve calabresa com zê, e ele acha a calabresa certa.
A fila aparece quando algo chega segundos ou minutos depois da ação, e a ação não esperou por ele. O e-mail de confirmação. O aviso "o restaurante aceitou o seu pedido".
E o processamento em lote é o que aparece de tempos em tempos, calculado sobre muitos dados: o resumo da semana, a retrospectiva do ano.

**TELA:** um carimbo "hipótese" cai sobre a tabela. Ao lado, um celular com uma pequena caixa dentro, rotulada "cópia no aparelho".

**NARRAÇÃO:**
Um cuidado: olhando de fora, isso é hipótese, não certeza. Um app pode guardar uma cópia no próprio celular, e aí o que aparece na hora vem do aparelho, não de um cache no servidor. É por isso que o exercício diz "provavelmente".

#### A2 — Como o cache fica certo: validade e apagar na mudança

**TELA:** dois caminhos lado a lado, com títulos: "1 · Validade (TTL)" e "2 · Apagar na mudança (invalidar)".

**NARRAÇÃO:**
No preço da pizza, a gente viu que manter o cache certo é responsabilidade sua, e que existem dois jeitos básicos. Vamos olhar cada um de perto.

**TELA:** caminho 1. Uma cópia do cardápio no cache com um relógio de areia de 30 s. Uma linha do tempo embaixo, com valores de exemplo: "12:00:00 cópia feita (vale até 12:00:30)" → "12:00:10 preço muda no banco" → "12:00:30 cópia vence". O trecho entre 12:00:10 e 12:00:30 fica marcado em vermelho: "20 s de preço velho". Depois, a marca de 12:00:10 escorrega para logo depois de 12:00:00: "pior caso ≈ 30 s".

**NARRAÇÃO:**
O primeiro jeito é a **validade**, em inglês TTL, de *time to live*, tempo de vida. Cada cópia no cache vale por um tempo, por exemplo trinta segundos. Passou esse tempo, o cache descarta a cópia, e a próxima leitura busca de novo no banco. É simples. E o atraso máximo é a própria validade.
Faça a conta comigo. A cópia do cardápio foi feita ao meio-dia em ponto, com validade de trinta segundos. Ela vale até meio-dia e trinta segundos. O preço mudou no banco ao meio-dia e dez segundos. De dez a trinta, quem abre o cardápio vê o preço velho: vinte segundos.
E o pior caso? É a mudança acontecer logo depois da cópia. Aí são quase trinta segundos de preço velho.

**TELA:** caminho 2. O preço muda no banco; no mesmo instante, uma borracha apaga a cópia no cache. A próxima leitura busca R$ 55. Depois, três setas de "grava o preço" saem de três lugares do código; duas apagam a cópia, a terceira esquece, e a cópia velha fica com o halo de alerta.

**NARRAÇÃO:**
O segundo jeito é **apagar na mudança**. O nome técnico é **invalidar**. Quando o banco muda, o código apaga a cópia do cache, e a próxima leitura busca o valor novo. O atraso fica perto de zero.
O custo: todo lugar do código que grava aquele dado precisa lembrar de apagar a cópia. Se um só esquecer, a cópia velha fica lá.

**TELA:** os dois caminhos se juntam: "apagar na mudança + validade como rede de segurança". Embaixo, de novo: "cobrar → lê o banco".

**NARRAÇÃO:**
Por isso é comum usar os dois juntos: apagar na mudança e, como rede de segurança, uma validade. Se alguém esquecer de apagar, a cópia velha vence sozinha.
E, seja qual for o jeito, a regra da aula continua: cobrar lê o banco. O cache volta com calma no módulo seis.

### 10. Com a IA (≈ 1 min 25 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (ou a IA que você usa), com o selo "demonstração · a IA executa, você julga". O pedido: "Mapeie o app de delivery que eu uso nas cinco peças (banco de dados, cache, índice de busca, fila, processamento em lote) e responda às três perguntas: o que acontece quando ele falha, quando cresce e quando muda." A resposta (exemplo): um diagrama com as cinco peças acesas de uma vez e, só no fim, três linhas: "falha: use réplicas · cresce: use mais servidores · muda: use microsserviços". Uma a uma, cada peça ganha duas etiquetas em tinta: "resolve o quê?" e "cria que responsabilidade?". O Cache fica com a segunda etiqueta em branco e ganha o halo de alerta.

**NARRAÇÃO:**
Agora, a aula feita com uma IA. Aqui, o Claude Code; o pedido é o mesmo na IA que você usa.
O básico: peça que ela mapeie um app que você usa nas cinco peças e responda às três perguntas.
Repare na ordem do que voltou. Primeiro o desenho, com as cinco peças acesas; as perguntas só no fim, e respondidas com mais peças. É o erro típico deste assunto: as caixinhas antes das perguntas, sem dizer que problema cada peça resolve. Faça você o trabalho de julgar. Para cada peça, pergunte: resolve o quê, e cria que responsabilidade? No cache, a segunda pergunta fica sem resposta.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Para cada peça, diga o sinal, visto de fora, de que o app a usa. Para o cache do cardápio, diga como ele fica certo quando o preço muda e quanto tempo de preço velho, no pior caso." A resposta (exemplo): "Cache: o cardápio abre na hora, então o app usa Redis · validade de 5 min · pior caso: o cliente vê o preço novo na hora". Três marcas em tinta: "sinal de fora = hipótese, não certeza (A1)" · "validade de 5 min → pior caso ≈ 5 min de preço velho (A2)" · "e quem cobra? → lê o banco".

**NARRAÇÃO:**
Agora, aprofundando. Peça o sinal de fora de cada peça e, para o cache do cardápio, como ele fica certo e quanto tempo de preço velho no pior caso.
Confira três pontos. "O cardápio abre na hora, então o app usa Redis": olhando de fora, isso é hipótese, não certeza. Pode ser uma cópia no próprio celular, como você viu no A um.
"Validade de cinco minutos, e o cliente vê o preço novo na hora": não fecha. Pela conta do A dois, com validade de cinco minutos, o pior caso é quase cinco minutos de preço velho. Para ser quase na hora, é preciso apagar na mudança. E esse é o outro erro típico: ela põe o cache sem dizer como ele fica certo quando o banco muda.
Por último, lembre a regra da aula: cobrar lê o banco, nunca a cópia.

### 11. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha na tela.

**NARRAÇÃO:**
Resumindo: system design não é sobre telas, nem sobre framework, nem sobre caixinhas. É sobre escolher peças, ligar essas peças, e saber responder o que acontece quando o sistema falha, cresce e muda.
Na próxima aula, a gente olha para qualquer aplicação de um jeito novo: como um sistema de dados.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um colega diz: "o system design do nosso app é ótimo, a gente usa o framework mais moderno e as telas ficaram lindas". O que ele está confundindo? *(→ §2; §4)*
2. No app de delivery, o serviço que manda as notificações cai por dez minutos. Qual das três perguntas isso testa, e o que um bom desenho garante ao cliente nesse tempo? *(→ §7; §5)*
3. O cardápio mostra a pizza a R$ 50 (vindo do cache), mas o banco já tem R$ 55. O cliente toca em "fazer pedido". De onde o preço cobrado deve ser lido, e o que o cliente vê? *(→ §6)*

<details><summary>Respostas</summary>

1. Telas são design de interface, e framework é ferramenta. System design é escolher as peças por trás das telas, ligá-las e saber o que acontece quando o sistema falha, cresce e muda. (§2; §4)
2. "O que acontece quando ele **falha**?" (confiabilidade). O pedido continua sendo aceito e gravado no banco; a notificação espera na fila e chega quando o serviço voltar. (§7; §5)
3. Do banco de dados, a fonte da verdade. Como o preço mudou, o cliente vê R$ 55 antes de confirmar. Mostrar pode atrasar; cobrar, não. (§6)
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Escolha um app que você usa todo dia (banco, rede social, transporte, delivery…).

1. Cite **3 informações** que ele guarda no banco de dados.
2. Cite **1 coisa** que ele provavelmente guarda em cache (dica: o que aparece instantaneamente quando você abre).
3. Cite **1 coisa** que ele faz "depois", por fila (dica: o que chega para você alguns segundos mais tarde).
4. Responda numa frase cada uma das 3 perguntas para esse app: o que acontece se ele **falhar**, **crescer 10×** e **mudar**?
5. **Com a IA:** peça ao Claude Code, ou à IA que você usa, o mesmo mapa das cinco peças para esse app. Compare com o seu: para cada peça que ela sugeriu e você não, ela disse que problema a peça resolve? Se não disse, pergunte.

Não existe resposta exata: o objetivo é treinar o olhar.

## Frase-resumo

> **System design é escolher as peças, ligar as peças e saber o que acontece quando o sistema falha, cresce e muda.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Banco de dados | onde a informação é guardada para ser encontrada depois; a fonte da verdade |
| Cache | memória rápida que guarda um resultado caro para reaproveitar |
| Índice de busca | estrutura que permite achar dados por palavra ou filtro |
| Fila | lugar onde uma tarefa espera para ser feita depois, por outro processo |
| Processamento em lote | cálculo feito de tempos em tempos sobre muitos dados acumulados |
| Confiabilidade | continuar funcionando certo mesmo quando algo dá errado |
| Escalabilidade | ter como lidar com o crescimento |
| Manutenibilidade | continuar fácil de entender e mudar com o passar do tempo |
| Crise do software | nome dado, no fim dos anos 1960, a projetos de software que atrasavam, estouravam o custo e saíam cheios de defeitos |
| Validade (TTL) | por quanto tempo uma cópia no cache vale; passou, ela é descartada e buscada de novo (do inglês *time to live*) |
| Invalidar | apagar a cópia do cache quando o dado original muda, para a próxima leitura buscar o valor novo |
