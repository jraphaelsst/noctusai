# Aula 7.3 — Disponibilidade, "noves" e SLAs

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~3,6 min de narração (≈ 627 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno converte uma porcentagem de disponibilidade (99,9%) em minutos de indisponibilidade por dia e por mês, separa SLI, SLO e SLA e escreve um SLO medível para um serviço. |
| Pré-requisito | Aula 7.2 (redundância) · Aula 6.2 (percentis) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `FfigYiI2fKc` [23:01–24:01] (a cláusula de 99,5% no contrato; o que conta como fora do ar) · Google, *Site Reliability Engineering* (2016), cap. 3 (orçamento de erro, 100% é o alvo errado) e cap. 4 (SLI, SLO, SLA) · DDIA cap. 1 · S3 insights I2-61 (noves como orçamento; quatro noves < 9 s por dia), I2-62 (banco não pode parar dias), I2-64 (deploy consome o orçamento) |
| Precisão (⚠) | 99,5% dá **432 s = 7 min 12 s por dia**, não "18 s por dia" (SOLUC [23:31]); o número mensal do vídeo (~3 h 39 min) está certo para o mês médio de 30,4 dias. Na narração, a conta aparece em uma frase. Tabela (mês médio de 30,4 dias): 99% → 14 min 24 s/dia, ~7 h 18 min/mês · 99,5% → 7 min 12 s, ~3 h 39 min · 99,9% → 1 min 26 s, ~43 min 50 s · 99,99% → 8,6 s, ~4 min 23 s · 99,999% → 0,86 s, ~26 s. Composição em série: 0,999³ ≈ 0,997. Em paralelo, 1 − (1 − a)², **só se as cópias forem independentes** (ponte com o modo comum da 7.2). |
| Aplicação de referência | página de status de um serviço de nuvem · contrato com SLA, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um contrato genérico em papel claro. Uma cláusula acende em tinta: "o sistema deve estar disponível em 99,5% do tempo". Embaixo, uma caixa vazia: "fora do ar permitido por dia: ___".

**NARRAÇÃO:**
Sua empresa fecha um contrato grande. No meio dele, uma cláusula: o sistema precisa estar disponível noventa e nove vírgula cinco por cento do tempo.
Parece quase cem. Mas quanto tempo fora do ar isso permite por dia? Pense num número antes de continuar.

### 2. Noves em minutos (≈ 1 min 10 s)

**TELA:** a tabela de noves monta uma linha por vez, com duas colunas, "por dia" e "por mês": 99% · 14 min 24 s · ~7 h 18 min; 99,5% · 7 min 12 s · ~3 h 39 min; 99,9% · 1 min 26 s · ~44 min; 99,99% · 8,6 s · ~4 min 23 s; 99,999% · 0,86 s · ~26 s. Ao lado da linha de 99,5%, a conta: "0,5% × 86.400 s = 432 s". Uma seta ao longo das linhas, com o rótulo "cada nove: dez vezes menos tempo".

**NARRAÇÃO:**
A conta é simples. Um dia tem oitenta e seis mil e quatrocentos segundos. Meio por cento disso são quatrocentos e trinta e dois segundos: **sete minutos e doze segundos por dia**, ou cerca de três horas e trinta e nove minutos num mês.
Talvez você já tenha visto um número bem menor para esse caso. Desconfie de número que você não refez: a conta leva dez segundos.
Agora a escada. Noventa e nove vírgula nove, os famosos **três noves**, dá um minuto e vinte e seis segundos por dia, uns quarenta e quatro minutos por mês. Quatro noves: menos de nove segundos por dia. Cinco noves: menos de um segundo.
Cada nove a mais divide o tempo permitido por dez. E, na prática, multiplica o custo para chegar lá: mais redundância, mais automação, gente de plantão.

### 3. SLI, SLO e SLA (≈ 1 min 20 s)

**TELA:** três cartões empilhados, um por vez. Cartão SLI: um medidor "pedidos bem-sucedidos e em menos de 300 ms ÷ todos os pedidos (valores de exemplo)", medido do lado da peça **Cliente**. Cartão SLO: "≥ 99,9% em 30 dias corridos". Cartão SLA: "≥ 99,5% no mês, senão crédito na fatura". Ao lado do SLO, uma barra "orçamento de erro: 43 min/mês" que vai esvaziando com pequenos blocos rotulados "deploy", "queda do banco", "experimento".

**NARRAÇÃO:**
A porcentagem sozinha não diz nada. Fora do ar quer dizer o quê? Servidor desligado, claro. Mas e a página que demora quarenta segundos? E o erro de DNS? Para o usuário, também é fora do ar.
Por isso a disponibilidade se define em três camadas.
O **SLI** é o indicador: o que você mede. Por exemplo: dos pedidos que chegaram, quantos responderam com sucesso e em menos de trezentos milissegundos.
O **SLO** é o objetivo interno: quanto desse indicador você quer. Por exemplo: noventa e nove vírgula nove por cento, numa janela de trinta dias.
O **SLA** é o contrato: o que você promete ao cliente, e o que paga se não cumprir, geralmente um desconto na fatura. O SLA fica abaixo do SLO, para que você perceba o problema antes de pagar por ele.
E o que sobra entre cem por cento e o SLO tem nome: **orçamento de erro**. Com três noves, são uns quarenta e quatro minutos por mês. Deploys, quedas e experimentos gastam desse orçamento. Se ele acabar, as mudanças arriscadas param até ele voltar.

### 4. A conta que ninguém faz: dependências (≈ 50 s)

**TELA:** o **Servidor (API)** do clone depende, em série, de três caixas: **Banco de dados**, **Cache** e "pagamento (externo)", cada uma com a etiqueta "99,9%". A conta aparece: "0,999 × 0,999 × 0,999 ≈ 99,7%". Depois, duas cópias em paralelo, com "1 − (0,001 × 0,001)" e um asterisco: "só se forem independentes".

**NARRAÇÃO:**
Agora a conta que quase ninguém faz. Se o seu serviço precisa de três dependências ao mesmo tempo, e cada uma tem três noves, as indisponibilidades se somam. Você fica com cerca de noventa e nove vírgula sete por cento, abaixo do que cada peça promete.
Com cópias em paralelo, a conta melhora muito, mas só se as cópias caírem de forma independente. Lembre do modo comum da aula passada.
Por isso, um serviço não promete mais do que as dependências em série deixam, a não ser que ele saiba funcionar sem alguma delas. Esse é o assunto da próxima aula.

### 5. O que você abre mão (≈ 25 s)

**TELA:** uma escada com cinco degraus de noves; cada degrau mais alto mostra uma pilha maior de moedas e um plantonista a mais. No topo, "100%" riscado.

**NARRAÇÃO:**
Cada nove custa caro, e cem por cento é o alvo errado. O usuário não percebe a diferença entre quatro e cinco noves, porque o próprio celular e a rede dele falham mais que isso. Escolha o número que o negócio precisa, não o maior que cabe na apresentação.

### 6. Da prática (≈ 40 s)

**TELA:** uma página de status genérica, com cinco serviços em linhas e uma régua de 90 dias de quadradinhos; quase todos verdes, dois amarelos e um vermelho. Um balão sobre o vermelho: "lento também conta".

**NARRAÇÃO:**
Quem já assinou um contrato desses aprende rápido duas coisas.
A primeira: o número da cláusula vira o centro do trabalho de arquitetura. Escalar, replicar, automatizar o deploy, tudo passa a ser justificado por ele.
A segunda: tudo o que deixa o usuário sem resposta conta contra você. Servidor fora, lentidão crítica, tempo esgotado, banco com erro, DNS errado. E deploy também: um sistema que para por meia hora a cada entrega gasta o orçamento do mês inteiro em uma tarde.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: converta os noves em minutos, defina o que conta como fora do ar, e escreva um SLO com orçamento de erro.
Na próxima aula: como perder uma parte do sistema sem perder o todo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Quanto tempo fora do ar por dia permite uma disponibilidade de 99,9%? Mostre a conta.
2. Qual a diferença entre SLO e SLA, e por que o SLA costuma ser mais baixo?
3. Seu serviço depende, ao mesmo tempo, de duas peças com 99,9% cada. O serviço pode prometer 99,9%?

<details><summary>Respostas</summary>

1. 0,1% de 86.400 s = 86,4 s, cerca de 1 min 26 s por dia (uns 44 min por mês).
2. O SLO é o objetivo interno; o SLA é a promessa em contrato, com consequência se não for cumprida. O SLA fica abaixo do SLO para o time perceber e corrigir antes de pagar a multa.
3. Não, se precisa das duas: 0,999 × 0,999 ≈ 99,8%. Só promete mais se souber funcionar sem uma delas (degradação) ou se tiver cópias independentes delas.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha um serviço do clone (ou de um app seu), por exemplo "criar pedido".
2. Escreva o **SLI** em uma linha: o que conta como pedido bom (status e tempo máximo) e onde se mede.
3. Escreva o **SLO**: a porcentagem e a janela. Converta o que sobra em **orçamento de erro** por mês, em minutos.
4. Liste as dependências em série desse serviço e faça a conta da disponibilidade máxima que elas deixam.
5. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para montar a tabela de noves por dia, por mês e por ano. Refaça você mesmo duas linhas com a calculadora e confira se bateu.

## Frase-resumo

> **Converta os noves em minutos, defina o que conta como fora do ar e escreva um SLO com orçamento de erro.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Disponibilidade | a fração do tempo (ou dos pedidos) em que o sistema responde como deveria |
| "Noves" | jeito de falar da disponibilidade: três noves = 99,9% |
| SLI (indicador de nível de serviço) | o que se mede, por exemplo a fração de pedidos bons |
| SLO (objetivo de nível de serviço) | quanto do indicador o time quer, numa janela de tempo |
| SLA (acordo de nível de serviço) | a promessa em contrato, com consequência se não for cumprida |
| Orçamento de erro | o que sobra entre 100% e o SLO; o quanto se pode falhar no período |
| Dependência em série | peça sem a qual o serviço não responde; as indisponibilidades se somam |
