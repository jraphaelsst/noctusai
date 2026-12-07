# Aula 16.1 — Registro de decisão (ADR)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 16 · Projeto final |
| Duração-alvo | ~5,6 min de narração (≈ 987 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno escreve um registro de decisão (ADR) com contexto e números, opções consideradas, a decisão, o que se abre mão, a dívida assumida, a premissa da qual a decisão depende e o gatilho que manda revisá-la; passa as opções pelas perguntas fixas do arquiteto (melhor para quê? medido como? o que acontece quando falha? como desfaço? quanto custa por mês?), usa o efeito Lindy só como desempate e abre o ADR com o resumo de três linhas para quem decide (custo por mês, risco evitado com evidência medida, o que destrava). |
| Pré-requisito | Módulos 0 a 15 (em especial 0.4, 0.5, 9.3 e 15.1) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V30` [12:30–15:00] (as variáveis sem proteção e a justificativa que não estava no código) · E1, vídeo `E1:V34` [17:01–19:00] (triângulo de ferro; a qualidade cede quando os três vértices travam) · E1, vídeo `E1:V46` [09:00–10:30] (reescrever sem plano cria um problema novo) · E1, vídeo `E1:V48` [10:31–11:01] (o arquiteto precisa convencer quem decide o investimento) · Michael Nygard, "Documenting Architecture Decisions" (2011) · relatório público da comissão de investigação do voo 501 do Ariane 5 (1996), §2.2 (e §2.1: a função de alinhamento só servia antes da decolagem e continuava por cerca de 50 s, herança do Ariane 4; a unidade reserva, com o mesmo programa, falhou 72 ms antes da principal) · Nassim Taleb, *Antifragile* (2012), efeito Lindy (usado só como desempate, opinião nossa) · aula 00.1 ("melhor para quê?") · S2 · S3 insights I1-72, I2-03 · mapa de necessidades v2, decisão #38 |
| Aplicação de referência | uma decisão do projeto-espinha: a busca de profissionais na agenda de clínicas (simulado) · Ariane 5, voo 501 (real, contado por fontes públicas) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 1 min 5 s)

**TELA:** uma linha do tempo curta, desenhada à mão: "4 jun. 1996 · lançamento" → "≈ 37 s · desvio" → "autodestruição". Depois, uma fileira de 7 caixas com o rótulo "conversões que podiam estourar". Quatro ganham um escudo em tinta; três ficam sem escudo. Uma delas, com o rótulo "BH", pisca na cor de alerta. Depois, um cartão vazio com o título "por que só quatro?" e, embaixo, a anotação "a resposta existia, mas não estava aqui". Por fim, duas caixas iguais lado a lado, "unidade principal" e "unidade reserva", com o mesmo rótulo "mesmo programa"; as duas ganham o ✗ quase juntas, com a etiqueta "a reserva falhou primeiro".

**NARRAÇÃO:**
Em mil novecentos e noventa e seis, o primeiro voo do foguete Ariane cinco terminou cerca de trinta e sete segundos depois da decolagem. Um número grande demais não coube numa variável pequena, o sistema de navegação parou e o foguete se desviou e se destruiu.
A investigação achou algo mais interessante que o erro. Os engenheiros tinham analisado sete conversões arriscadas e protegido quatro. As outras três ficaram sem proteção **de propósito**: no foguete anterior, aqueles valores nunca chegavam perto do limite, e o processador tinha uma meta de carga a respeitar.
A decisão tinha motivo. O problema é que o motivo não estava escrito perto do código. O Ariane cinco era mais rápido, a premissa venceu, e ninguém tinha como saber que ela existia.
E repare em dois detalhes. A função que falhou só tinha utilidade antes da decolagem; continuava rodando depois por herança do foguete anterior. E a unidade reserva rodava o mesmo programa, então falhou do mesmo jeito, uma fração de segundo antes. Redundância com o mesmo código repete a mesma premissa.

### 2. O conceito: um registro por decisão (≈ 1 min)

**TELA:** uma ficha em papel claro, com os campos aparecendo um por vez: "título", "status", "contexto", "opções", "decisão", "o que eu abro mão", "dívida assumida", "premissa", "revisar quando". Os dois últimos campos ganham um contorno na cor de acento.

**NARRAÇÃO:**
Um **registro de decisão de arquitetura**, ou **ADR**, é um documento curto que guarda uma decisão importante e o porquê dela. Um por decisão, de uma página no máximo, guardado junto do código.
O formato mais usado tem poucos campos. Um **título** que diz a decisão. Um **status**: proposta, aceita ou substituída. O **contexto**: o problema, com os números que pesaram. As **opções** que você considerou. A **decisão**. E as **consequências**: o que você ganha, do que abre mão e que dívida assume.
Este curso acrescenta dois campos, por causa do foguete. A **premissa**: o que precisa continuar verdadeiro para a decisão valer. E o **gatilho de revisão**: o número que, se mudar, manda reabrir a decisão.
Um ADR não se edita depois de aceito. Se a decisão muda, você escreve um novo, e o antigo ganha o status "substituída". Assim, a história fica inteira.

### 3. Exemplo real: a busca do projeto-espinha (≈ 1 min)

**TELA:** a ficha preenchida, com o título "ADR-007 · Busca de profissionais com a busca de texto do próprio banco". Contexto: "40 mil profissionais; pico de 50 buscas/s; meta p95 de 300 ms" (valores de exemplo). Opções, como uma escada de três degraus: "1 · LIKE com %" → "2 · busca de texto do banco, com índice" → "3 · motor de busca separado"; o degrau 2 acende. Abro mão: "ranking simples; sem sinônimos". Dívida: "erros de digitação não são tolerados". Premissa: "catálogo abaixo de 1 milhão; uma língua". Revisar quando: "p95 acima de 300 ms por 7 dias, ou catálogo acima de 1 milhão".

**NARRAÇÃO:**
Veja um ADR do projeto-espinha usado como exemplo no curso, a agenda de clínicas.
A decisão: buscar profissionais com a busca de texto do próprio banco de dados.
O contexto traz os números: quarenta mil profissionais cadastrados, cinquenta buscas por segundo no pico, e a meta de responder em até trezentos milissegundos.
As opções são os degraus da escada de busca que você viu no curso: o filtro simples, que varre a tabela inteira; a busca de texto do banco, com índice; e um motor de busca separado.
A escolha é o degrau do meio. Abre mão de um ranking sofisticado. Assume uma dívida: erros de digitação ainda não são tolerados.
A premissa é um catálogo abaixo de um milhão de itens, numa língua só. E o gatilho diz quando reabrir: se a resposta passar de trezentos milissegundos por uma semana, ou se o catálogo passar de um milhão.
Repare que o gatilho é um número. Ninguém precisa lembrar da decisão; o painel avisa.

### 4. Antes de decidir: as perguntas fixas (≈ 50 s)

**TELA:** um cartão em tinta, "perguntas do arquiteto", com cinco linhas que se acendem uma por vez: "melhor para quê?", "medido como?", "o que acontece quando falha?", "como eu desfaço?", "quanto custa por mês?". Depois, duas opções empatadas numa balança equilibrada; uma etiqueta pequena, "desempate: há quanto tempo está em produção no mundo?", inclina a balança para a opção mais antiga. Um selo: "opinião nossa".

**NARRAÇÃO:**
Antes de escrever as opções, passe cada uma pelas mesmas perguntas. Você já viu a primeira no começo do curso: **melhor para quê?** Latência, custo, consistência? Depois: medido como? O que acontece quando falha? Como eu desfaço? Quanto custa por mês?
Perguntas fixas evitam que a opção da moda ganhe por entusiasmo.
E se, depois delas, duas opções empatam? Um desempate, e aqui é opinião nossa: fique com a que está em produção, no mundo, há mais tempo. É o chamado efeito Lindy: o que já durou muito tende a durar mais, com mais gente que conhece e mais falhas já descobertas. É desempate, nunca o primeiro critério.

### 5. Dívida registrada e dívida que apodrece (≈ 45 s)

**TELA:** o triângulo de ferro com os vértices "escopo", "prazo", "custo" e a palavra "qualidade" no centro. Os três vértices travam com um cadeado; a qualidade fica na cor de alerta. Ao lado, duas fichas: uma com o rótulo "dívida registrada: dono, motivo, gatilho" e um ✓; outra, apagada, com o rótulo "dívida esquecida" e manchas que crescem.

**NARRAÇÃO:**
Todo projeto vive preso a três coisas: escopo, prazo e custo. Quando as três ficam travadas ao mesmo tempo, quem cede, em silêncio, é a qualidade.
Às vezes ceder é a decisão certa. Entregar antes, com um atalho, pode valer muito. A diferença está em registrar. Uma **dívida registrada** tem motivo, dono e gatilho de pagamento. Uma dívida que ninguém escreveu vira apodrecimento: o código piora e ninguém sabe mais por quê.
E a decisão mais cara de todas, reescrever um sistema do zero, merece um ADR mais que qualquer outra. Reescrever sem plano só troca um problema por outro.

### 6. O que você abre mão (≈ 25 s)

**TELA:** uma balança. No prato "o que eu ganho": "o porquê sobrevive às pessoas". No prato "o que eu pago": "meia hora por decisão", "disciplina de manter".

**NARRAÇÃO:**
O custo: escrever um bom ADR leva meia hora, e o hábito exige disciplina. Registro que ninguém lê também é desperdício.
Por isso, o ADR é curto, fica junto do código e só existe para decisões difíceis de desfazer. Escolher o nome de uma variável não precisa de ADR. Escolher o banco de dados precisa.

### 7. Da prática (≈ 55 s)

**TELA:** uma sala de reunião vista de cima, com um tile "diretoria". Primeiro, um balão com uma longa explicação técnica; a diretoria fica cinza. Depois, um cartão curto com três linhas (valores de exemplo): "custo: R$ 1.800 por mês", "risco evitado: 12 horas de incidente no último trimestre (registro de incidentes)", "destrava: lançar a busca por especialidade". Cada linha ganha uma seta fina para a sua fonte: "fatura", "painel", "registro de incidentes". A diretoria acende.

**NARRAÇÃO:**
Quem forma arquitetos lembra sempre que o arquiteto precisa convencer: a liderança, o produto, quem aprova o orçamento. A recomendação costuma ser investir em comunicação e persuasão.
O conselho é bom. Acrescentamos uma coisa, que é opinião nossa: **o que sobrevive a uma reunião difícil é o número**. Comece o ADR com um resumo de três linhas para quem decide: quanto custa por mês; que risco evita, com a evidência medida, como as horas de incidente do último trimestre; e o que a decisão destrava.
Cada número vem de um dado medido: a fatura, o painel, o registro de incidentes. Se ainda não existe a medida, o resumo diz isso, e o primeiro pedido passa a ser medir.
Retórica convence quem já concorda. Um número bem medido convence quem não concorda.

### 8. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA" com dois pedidos: "escreva este ADR com os meus números" e "ataque a premissa: qual vence primeiro?". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "número sem fonte? ✗" e "gatilho vago, como 'se crescer muito'? ✗".

**NARRAÇÃO:**
Com a IA, entregue os seus números e peça o rascunho do ADR. Depois, peça que ela ataque a premissa. E confira duas coisas.
Primeiro, a origem de cada número. Assistentes completam lacunas com valores que parecem plausíveis e não vieram de lugar nenhum. Cada número precisa da sua fonte.
Segundo, o gatilho. "Revisar se crescer muito" não é gatilho; um gatilho é um número que um painel consegue vigiar.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: um ADR guarda a decisão, o porquê, o preço e a premissa. E diz, com um número, quando a decisão precisa ser revista.
Na próxima aula: o projeto final, em que você redesenha o seu projeto-espinha inteiro.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. No caso do Ariane 5, as três conversões ficaram sem proteção por descuido? O que faltou, de verdade? E por que a unidade reserva não salvou o voo?
2. Uma decisão registrada num ADR mudou. Você edita o ADR antigo ou faz outra coisa?
3. O ADR da escolha do banco termina com "revisar se o sistema crescer muito". O que está errado, e como você reescreve?

<details><summary>Respostas</summary>

1. Não foi descuido: houve uma análise, e a justificativa era que, no foguete anterior, aqueles valores ficavam longe do limite (e havia uma meta de carga do processador). Faltou registrar essa premissa junto do código, para que alguém a revisse quando o contexto mudou. A reserva rodava o mesmo programa: a mesma premissa falhou nas duas unidades.
2. Escreve um ADR novo com a nova decisão, e o antigo ganha o status "substituída". O ADR aceito não se edita, para a história ficar inteira.
3. O gatilho é vago: ninguém sabe quando ele dispara, e nenhum painel consegue vigiá-lo. Um gatilho é um número ligado à premissa, por exemplo "p95 da consulta principal acima de 300 ms por 7 dias, ou mais de 500 escritas por segundo no pico" (valores de exemplo).
</details>

---

## Exercício (≈ 45 min, fora do vídeo; é o primeiro entregável do projeto final)

Escreva **3 ADRs** do seu projeto-espinha, com os campos da aula, em até uma página cada:

1. **A escolha do banco de dados** (Módulo 8): use o padrão de acesso e a consistência que você precisa, não o nome da tecnologia.
2. **Uma peça que você colocou** porque um número pediu (cache, fila, réplica, busca): escreva o número.
3. **Uma peça que você decidiu NÃO colocar** (sharding, um broker de mensagens, microsserviços): escreva a premissa e o gatilho que fariam você mudar de ideia.

Em cada um, comece com o resumo de três linhas para quem decide: custo por mês, risco evitado com a evidência medida, o que a decisão destrava. Passe as opções pelas perguntas fixas da aula; se duas empatarem, diga qual desempate usou.

Bônus, com a sua IA: dê um dos seus ADRs ao Claude Code, ou à IA que você usa, e peça: "qual premissa deste ADR é mais provável de vencer primeiro, e que número eu deveria vigiar?". Responda você antes de ler a resposta dela.

## Frase-resumo

> **Um ADR guarda a decisão, o porquê, o preço e a premissa, e diz com um número quando a decisão precisa ser revista.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| ADR (registro de decisão de arquitetura) | documento curto, um por decisão, com contexto, opções, decisão e consequências |
| Status do ADR | proposta, aceita ou substituída; um ADR aceito não se edita, é substituído por outro |
| Premissa | o que precisa continuar verdadeiro para a decisão valer |
| Gatilho de revisão | o número que, se mudar, manda reabrir a decisão |
| Dívida técnica registrada | atalho escolhido de propósito, com motivo, dono e gatilho de pagamento |
| Apodrecimento do código | a piora sem registro: o código degrada e ninguém sabe mais por quê |
| Triângulo de ferro | escopo, prazo e custo; quando os três travam, quem cede é a qualidade |
| Perguntas fixas do arquiteto | melhor para quê? medido como? o que acontece quando falha? como desfaço? quanto custa por mês? |
| Efeito Lindy | a ideia de que uma tecnologia que já dura há muito tende a durar mais; aqui, só como desempate |
| Resumo para quem decide | as três linhas do topo do ADR: custo por mês, risco evitado com evidência, o que destrava |
