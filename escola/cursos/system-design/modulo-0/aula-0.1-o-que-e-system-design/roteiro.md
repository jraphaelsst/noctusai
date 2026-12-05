# Aula 0.1 — O que é system design (e o que não é)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 0 · Como pensar em sistemas |
| Duração-alvo | ~5,5 min de narração (≈ 790 palavras a ~140 palavras/min) |
| Objetivo | Ao final, o aluno sabe o que é system design, o que não é, e quais são as 3 perguntas que um arquiteto faz sobre qualquer sistema. |
| Pré-requisito | nenhum |
| Fontes (internas, não narradas) | DDIA cap. 1 (pp. 1–4, 20) · vídeo S2 (K1, K4, K8) · S3 L05 (encerramento do arquiteto de soluções) |
| Aplicação de referência | iFood (app de delivery), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | **v3 (2026-12-04), kit do curso, linha v1.2:** 4:20, 180,7 ppm (voz 1,10×, pausas aparadas), −16,0 LUFS / −1,8 dBTP, 0 violações de legenda em 79 (legendas sincronizadas por palavra), 0 quadros com legenda sobre o desenho (eram 3.034 na v2). Aguardando o dono. Histórico: v2 5:59 (pausas inseridas, abandonada). Arquivos fora do git: `_private-studies/system-design/producao/aula-0.1/`. |
| Pendente para a próxima re-produção | passo 6 (adaptação ao Renato), 2026-12-04: a história curta da crise do software, com uma linha do tempo de 4 marcos escritos à mão (Renato Augusto, YouTube `oDXDYjksMds` [01:34–12:54]), entra só quando a aula for re-produzida. Não foi aplicada agora porque a aula já está produzida e nenhuma flag de precisão exige mudar a narração (a aula não cita SOLID; se um dia citar: princípios reunidos por Robert Martin, sigla de Michael Feathers). Roteiro sem mudança; nada a re-produzir por enquanto |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 40 s)

**TELA:** um celular. Um dedo toca em "Fazer pedido" num app de delivery. A tela congela no toque.

**NARRAÇÃO:**
Você abre um app de delivery, escolhe uma pizza e toca em "fazer pedido". Um segundo depois aparece: "pedido confirmado".
Agora a pergunta desta aula: o que aconteceu nesse um segundo?
Quem programa há pouco tempo costuma responder "o app chamou a API e salvou no banco". Não está errado. Mas é só a ponta do iceberg. E é exatamente debaixo da água que mora o system design.

### 2. O que system design NÃO é (≈ 50 s)

**TELA:** três cartões riscados, um de cada vez: "Telas bonitas", "Escolher framework", "Desenhar caixinhas".

**NARRAÇÃO:**
Antes de dizer o que é, vamos tirar três confusões do caminho.
Primeira: system design não é design de interface. Cores, botões e telas são outra área, com outro nome. Aqui a gente fala do que roda por trás das telas.
Segunda: não é escolher framework. Trocar uma linguagem por outra quase nunca resolve um problema de arquitetura.
Terceira, e essa é a mais comum: não é sair desenhando caixinha de servidor, banco e balanceador de carga. Desenhar vem depois. Primeiro vêm as perguntas. A gente volta nisso daqui a pouco.

### 3. O conceito (≈ 2 min)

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

### 4. Exemplo real (≈ 1 min 30 s)

**TELA:** volta o toque em "Fazer pedido". Agora a câmera "mergulha" e mostra as peças acendendo em sequência.

**NARRAÇÃO:**
Volta para a pizza.
Quando você abriu o app, o cardápio apareceu na hora. Ele provavelmente veio de um **cache**, não do banco.
Quando você digitou "calabresa", quem achou foi o **índice de busca**.
Quando você tocou em "fazer pedido", o pedido foi gravado no **banco de dados**. Essa é a fonte da verdade.
Logo depois, uma mensagem entrou numa **fila**: avisar o restaurante, mandar a notificação para o seu celular, chamar um entregador. Nada disso precisou acontecer antes do "pedido confirmado".
E de madrugada, um **processamento em lote** junta todos os pedidos do dia para gerar o relatório de vendas do restaurante.
Cinco peças, um toque. É assim que um sistema de verdade se parece por baixo.

### 5. O que você abre mão (≈ 1 min)

**TELA:** o preço da pizza muda no banco: R$ 50 → R$ 55. No cache, continua R$ 50. Um alerta vermelho pisca entre os dois.

**NARRAÇÃO:**
Agora o lado que ninguém conta: cada peça nova tem um preço.
O restaurante mudou o preço da pizza de cinquenta para cinquenta e cinco reais. O banco já sabe. Mas o cache ainda mostra cinquenta.
Quem garante que os dois vão concordar? Nenhuma ferramenta faz isso por você. Essa garantia agora é sua.
Essa é a primeira lição de arquitetura: **toda peça que você adiciona resolve um problema e cria uma responsabilidade.** Ganhar velocidade com um cache custa o trabalho de manter o cache certo. Não existe peça de graça.

### 5b. Da prática (≈ 30 s)

**TELA:** logos genéricos de "big tech" com diagramas enormes atrás; um aviso aparece por cima: "o problema deles ≠ o seu".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: não copie a arquitetura das grandes empresas.
O desenho delas parece complicado porque resolve problemas que talvez você nunca tenha: milhões de acessos por segundo, times espalhados pelo mundo.
Começar com as peças delas sem ter os problemas delas é pagar o preço sem levar o benefício.
Comece pelas perguntas, que vêm a seguir.

### 6. As três perguntas (≈ 1 min)

**TELA:** três ícones grandes aparecem um a um: um raio (falha), uma seta subindo (cresce), um calendário virando páginas (muda).

**NARRAÇÃO:**
Então, se não começamos desenhando caixinhas, começamos por onde?
Por três perguntas, que você vai carregar pelo curso inteiro.
**O que acontece quando ele falha?** Um disco queima, um serviço fica lento, alguém faz uma configuração errada. O sistema continua funcionando? Isso se chama **confiabilidade**.
**O que acontece quando ele cresce?** Dez vezes mais usuários, dez vezes mais dados. Ele aguenta, e o que precisa mudar? Isso se chama **escalabilidade**.
**O que acontece quando ele muda?** Daqui a dois anos, outras pessoas vão mexer nele. Vai ser fácil ou vai ser um pesadelo? Isso se chama **manutenibilidade**.
Cada uma dessas palavras vai ganhar aulas próprias. Por enquanto, guarde as perguntas.

### 7. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha na tela.

**NARRAÇÃO:**
Resumindo: system design não é sobre telas, nem sobre framework, nem sobre caixinhas. É sobre escolher peças, ligar essas peças, e saber responder o que acontece quando o sistema falha, cresce e muda.
Na próxima aula, a gente olha para qualquer aplicação de um jeito novo: como um sistema de dados.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. "Aquele app tem um system design bonito" está se referindo às telas e cores do app. **Certo ou errado?**
2. Cite as 3 perguntas que um arquiteto faz sobre qualquer sistema.
3. Você colocou um cache na frente do banco de dados. Que nova responsabilidade passou a ser sua?

<details><summary>Respostas</summary>

1. Errado. Isso é design de interface. System design é como as peças por trás das telas se organizam.
2. O que acontece quando ele **falha**? Quando ele **cresce**? Quando ele **muda**?
3. Garantir que o cache não mostre dado velho depois que o banco mudou: manter os dois em sincronia.
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Escolha um app que você usa todo dia (banco, rede social, transporte, delivery…).

1. Cite **3 informações** que ele guarda no banco de dados.
2. Cite **1 coisa** que ele provavelmente guarda em cache (dica: o que aparece instantaneamente quando você abre).
3. Cite **1 coisa** que ele faz "depois", por fila (dica: o que chega para você alguns segundos mais tarde).
4. Responda numa frase cada uma das 3 perguntas para esse app: o que acontece se ele **falhar**, **crescer 10×** e **mudar**?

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
