# Aula 9.3 — Dívida técnica e sistemas legados

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 9 · Evolução: mudar sem quebrar |
| Duração-alvo | ~4,6 min de narração (≈ 799 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno trata dívida como decisão registrada, não como acidente: separa dívida intencional (registrada, com gatilho para pagar) de apodrecimento (diagnosticado pelos quatro sintomas) e paga a dívida de um legado com técnicas que têm nome (testes de caracterização, costuras, estrangulamento), reusando por biblioteca antes de criar serviço. |
| Pré-requisito | Aula 0.5 (registrar atalhos) · Aula 9.1 (os quatro sintomas) |
| Fontes (internas, não narradas) | Ward Cunningham, relato no OOPSLA 1992 (a metáfora da dívida) · Michael Feathers, *Working Effectively with Legacy Code* (2004: testes de caracterização, costuras) · Martin Fowler, "StranglerFigApplication" (2004) · relatório do comitê de investigação do Ariane 5 (Lions, 1996, seção 2.2: sete conversões em risco, quatro protegidas, sem justificativa registrada no código para as outras três) · E1, vídeo `E1:V46` (núcleo: os sintomas e as saídas: testes nas áreas sensíveis, redesenho com estrangulamento, reescrita só com plano) [04:30–10:00] · E1, vídeo `E1:V24` [06:30–09:00] (legado é o que já fatura) · E1, vídeo `E1:V30` [13:31–14:30] (as variáveis protegidas e as não protegidas) · S3 insights I1-71 a I1-73 · Ward Cunningham, vídeo "Debt Metaphor" (2009: a metáfora não é licença para código mal feito) · Adam Tornhill, *Your Code as a Crime Scene* (2015: pontos quentes = frequência de mudança × complexidade) · lacuna G9 |
| Aplicação de referência | o sistema central antigo de um banco convivendo com o app novo, real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): precisão sobre a metáfora original de Cunningham (lançar com o entendimento do momento e reorganizar ao aprender; não é licença para código mal feito); priorizar a dívida que cobra juros (frequência de mudança × complexidade); bloco novo "Com a IA"; teste reescrito com cenários |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: o legado é o que paga as contas (≈ 25 s)

**TELA:** à esquerda, um bloco cinza e grande com o rótulo "sistema central do banco, décadas" (simulado). À direita, um celular com o app novo. Entre os dois, os pontos de dado de cada Pix passam pelo bloco cinza. Um contador de valores corre sobre ele: "R$ por segundo" (valor de exemplo).

**NARRAÇÃO:**
Todo dev sonha com projeto novo, do zero. Mas repare onde passa o dinheiro: o app novo do banco é bonito, e cada transferência ainda atravessa um sistema central com décadas de idade.
**Legado é o sistema que já tem cliente e já fatura.** Por isso mexer nele vale tanto, e por isso dá medo.

### 2. Dívida técnica: escolhida ou acumulada (≈ 1 min 40 s)

**TELA:** um gráfico de juros compostos: uma linha "custo de cada mudança" que sobe devagar e depois dispara. Em seguida, a tela se divide em dois cartões. Cartão "dívida intencional": uma ficha de registro com quatro linhas: "o atalho", "por quê", "quando pagar", "o gatilho" (ex.: "quando passar de 10 lojas", valor de exemplo). Cartão "apodrecimento": a checklist dos quatro sintomas da aula 9.1, acendendo sozinha.

**NARRAÇÃO:**
A expressão **dívida técnica** foi criada por Ward Cunningham, no começo dos anos noventa. A ideia: um atalho no código é como um empréstimo. Você ganha tempo agora e paga juros depois, em cada mudança que fica mais cara. Se não paga, os juros crescem.
Um detalhe de precisão: na ideia original, a dívida era lançar com o entendimento que se tinha naquele momento, e reorganizar o código conforme se aprende mais. Não era licença para escrever código mal feito.
Existem dois tipos bem diferentes.
**A dívida intencional** é uma decisão. "Vamos lançar com o cálculo simples de frete e trocar quando passarmos de dez lojas." Ela fica registrada: o atalho, o porquê, e o gatilho que manda pagar. Pode ser uma linha num arquivo de decisões, um marcador no código ou um cartão no quadro do time. O formato importa menos do que existir. Isso é engenharia.
**O apodrecimento** ninguém decidiu. Ele se acumula, entrega após entrega, e você só percebe pelos quatro sintomas: rigidez, fragilidade, imobilidade e viscosidade.
A diferença entre as duas é o registro.

### 3. Exemplo: três variáveis sem justificativa (≈ 45 s)

**TELA:** sete caixinhas lado a lado, com o rótulo "conversões com risco de estouro" (do relatório do Ariane 5). Quatro ganham um escudo: "protegida". Três ficam sem nada; uma delas acende na cor de alerta. Embaixo, um campo vazio: "justificativa no código: —".

**NARRAÇÃO:**
Volte ao Ariane cinco. A investigação encontrou sete conversões de número com risco de estouro. Quatro tinham proteção. Três ficaram sem, e uma delas derrubou o voo.
Provavelmente havia um motivo: no foguete anterior, aqueles valores não passavam do limite, e o processador era apertado. Mas **não havia nenhuma justificativa registrada no código.** Quando o software foi para um foguete novo, ninguém sabia que existia uma premissa a conferir.
Uma decisão boa, sem registro, vira dívida invisível.

### 4. Como pagar sem parar o sistema (≈ 1 min 20 s)

**TELA:** três ferramentas entram, uma por vez, sobre o bloco cinza do legado. "Testes de caracterização": uma câmera fotografa entradas e saídas do sistema como estão hoje. "Costura (*seam*)": um ponto do código ganha uma emenda onde dá para trocar o comportamento. "Estrangulamento": uma peça **Servidor (API)** nova aparece na frente do legado e recebe todos os pedidos; uma rota de cada vez passa a ir para o código novo, e o bloco cinza encolhe a cada passo.

**NARRAÇÃO:**
Pagar dívida num legado tem técnicas com nome, e vale aprender os nomes.
**Testes de caracterização.** Antes de mexer, você fotografa o que o sistema faz hoje: estas entradas produzem estas saídas, mesmo que alguma pareça errada. Esses testes não dizem o que é certo. Dizem quando você mudou algo sem querer.
**Costuras.** São pontos do código onde dá para trocar um comportamento sem editar o resto: um parâmetro, uma interface, um adaptador. É por ali que o código novo entra.
**Estrangulamento.** O nome vem de uma figueira que cresce em volta de outra árvore até substituí-la. Você põe uma camada na frente do legado. Ela recebe tudo e, aos poucos, manda cada funcionalidade para o código novo. Um dia o legado não recebe mais nada, e pode ser desligado. No banco, é assim que o app novo convive com o sistema central: ele fala com uma API nova na frente do legado, e cada função migra quando estiver pronta.
Um cuidado de precisão: para reaproveitar uma parte presa no legado, o primeiro passo é extraí-la como **módulo ou biblioteca**. Virar um serviço separado só se justifica se ela precisar rodar separada.

### 5. O que você abre mão (≈ 35 s)

**TELA:** uma balança. Prato "estrangular aos poucos": "dois sistemas por um tempo", "a camada da frente para manter". Prato "reescrever tudo do zero": "regras que ninguém documentou somem", "meses sem entregar nada novo".

**NARRAÇÃO:**
Estrangular é lento: por um tempo, você mantém dois sistemas e a camada da frente.
A alternativa tentadora é reescrever tudo do zero. O risco: o sistema velho guarda regras que ninguém documentou, e a reescrita só descobre isso quando um cliente reclama.

### 6. Da prática (≈ 1 min 25 s)

**TELA:** uma escada de saídas, do mais leve ao mais pesado (P19): "testes nas áreas sensíveis" → "redesenho com estrangulamento" → "reescrita, só com plano". Ao lado de cada degrau, o nome técnico da aula entra como etiqueta. Depois, um gráfico de pontos: eixo horizontal "quantas vezes o arquivo mudou no último ano", eixo vertical "complexidade". O canto de cima à direita acende na cor de alerta com o rótulo "pague aqui primeiro"; o canto de cima à esquerda, "feio, mas parado", fica cinza (valores de exemplo).

**NARRAÇÃO:**
Quem trabalha com isso propõe uma escada de saídas para um código que apodreceu. Começar com testes nas áreas mais sensíveis, como barreira de contenção. Depois, se a empresa topar, redesenhar com estrangulamento. E reescrever do zero só em último caso, e nunca sem um plano.
A escada é boa. O que somamos é o nome de cada técnica, porque técnica com nome você pesquisa, aplica e ensina para o time.
E somamos uma regra para escolher por onde começar: **pague a dívida que cobra juros**. Juros só existem onde o código muda. Um módulo feio que ninguém toca há três anos quase não cobra nada. Um arquivo complicado que aparece em boa parte das entregas cobra todo dia. O histórico de versões mostra os dois: cruze quantas vezes cada arquivo mudou com o quanto ele é complexo, e comece pelo canto onde os dois são altos.

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "escreva testes de caracterização para este trecho: entradas e saídas como estão hoje, sem corrigir nada". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "teste que afirma o comportamento 'certo', e não o atual? ✗" e "'melhor reescrever do zero' como primeira sugestão? ✗".

**NARRAÇÃO:**
Com a IA, peça testes de caracterização e peça também o levantamento de quais arquivos mais mudam no histórico. As duas tarefas são rápidas para ela.
E confira dois erros comuns. O assistente escreve o teste com o comportamento que ele acha certo, e não com o atual; aí o teste deixa de fotografar e passa a opinar. E propõe reescrever do zero logo de cara, sem conhecer as regras que o legado guarda.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: dívida boa é decisão registrada, com gatilho para pagar. Apodrecimento se diagnostica pelos sintomas e se paga aos poucos, com técnica que tem nome.
Na próxima aula: monólito, monólito modular e microsserviços.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Há dois anos, o time lançou um cálculo de frete fixo "só por enquanto", sem registrar nada. Hoje o frete aparece em metade das entregas e cada ajuste quebra algo. Isso começou como que tipo de dívida, o que faltou, e por que agora ela é prioridade?
2. O que um teste de caracterização garante, e o que ele não garante?
3. Você quer reaproveitar o cálculo de impostos que está preso no legado. Qual é o primeiro passo, e quando ele viraria um serviço separado?

<details><summary>Respostas</summary>

1. Começou como uma escolha, mas sem registro (o atalho, o porquê, o gatilho), então ninguém sabia quando pagar, e ela virou apodrecimento, visível pelos sintomas (fragilidade). Agora é prioridade porque cobra juros: o código muda muito e é complicado. Dívida intencional é decidida e registrada; apodrecimento se acumula sem decisão.
2. Garante que você percebe quando mudou o comportamento atual sem querer. Não garante que o comportamento atual está certo.
3. Extrair como módulo ou biblioteca, com testes de caracterização antes. Ele só viraria serviço se precisasse rodar separado (escala, time ou isolamento diferentes).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Liste três atalhos que existem hoje no seu projeto. Para cada um, escreva o registro de dívida: o atalho, o porquê, quando pagar e o gatilho (um número ou um evento).
2. Escolha a parte mais frágil do seu projeto e escreva três testes de caracterização para ela, só descrevendo entradas e saídas atuais.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para gerar esses testes de caracterização a partir do código. Antes de aceitar, rode os testes contra o código atual: todos precisam passar sem você mudar nada. Se algum falhar, ele não está caracterizando, está opinando.

## Frase-resumo

> **Dívida boa é decisão registrada, com gatilho para pagar. Apodrecimento se diagnostica pelos sintomas e se paga aos poucos, com técnica que tem nome.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Sistema legado | sistema antigo que continua em uso, com clientes e receita |
| Dívida técnica | atalho que economiza tempo agora e encarece as mudanças depois |
| Dívida intencional | atalho escolhido e registrado, com o motivo e o gatilho para pagar |
| Ponto quente (*hotspot*) | arquivo que muda muito e é complexo; é onde a dívida cobra mais juros |
| Apodrecimento | piora acumulada do código sem decisão de ninguém |
| Teste de caracterização | teste que fotografa o comportamento atual antes de mexer |
| Costura (*seam*) | ponto onde dá para trocar um comportamento sem editar o resto do código |
| Estrangulamento (*strangler fig*) | substituir o legado aos poucos, com uma camada na frente que desvia cada funcionalidade para o novo |
