# Aula 16.2 — Projeto final

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 16 · Projeto final |
| Duração-alvo | ~5,0 min de narração (≈ 883 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno redesenha o seu projeto-espinha de ponta a ponta seguindo o roteiro da 15.1 (o que o problema testa → perguntas → estimativa do que pode machucar → entidades → API → um fluxo por requisito → desenho ingênuo, problemas e correções → trade-offs), com cada peça justificada por um número, os fios do curso conferidos (inclusive a fonte e a idade de cada cópia, o evento com nome de intenção por mudança de estado e o custo por mês de cada peça), um pré-mortem e as decisões em ADRs abertas pelo resumo de três linhas para quem decide. |
| Pré-requisito | Aula 16.1 e Módulo 15 (em especial 15.1) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V08` [14:31–19:30] (o projeto que cresce e conta a história da sua evolução) · E1, vídeo `E1:V02` [03:01–04:30] (repositório cheio de projetos feitos por IA prova pouco; aqui a posição é nossa: publicar o raciocínio) · E1, vídeo `E1:V20` [01:31–11:31] e `E1:V15` (o roteiro de entrevista, via 15.1) · S3 insights I2-03, I2-71, I2-74, I2-76 · mapa de necessidades v2: G8, G14, decisões #6 e #9, §2.6 (clones publicados com ADR, números e trade-offs), regras §6.1–§6.4 · Gary Klein, "Performing a Project Premortem" (*Harvard Business Review*, 2007) |
| Aplicação de referência | o projeto-espinha do aluno; na tela, a agenda de uma rede de clínicas como exemplo trabalhado (simulado) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** o tile do projeto-espinha da aula 00.1, na cor de acento, agora coberto de etiquetas, uma por módulo. As etiquetas se soltam e caem numa folha em branco com o título "arquitetura atual". A folha fica vazia por um instante.

**NARRAÇÃO:**
O seu projeto-espinha ganhou uma capacidade em cada módulo. Agora, a pergunta final: se você começasse do zero hoje, sabendo tudo o que sabe, desenharia igual?
Nesta aula, você redesenha o projeto inteiro, com o mesmo roteiro de uma entrevista de system design, e cada peça precisa de um número que a justifique.

### 2. O roteiro (≈ 55 s)

**TELA:** o trilho de etapas no topo do quadro, como na 15.1: "0 · o que testa" → "1 · perguntas" → "2 · estimativa" → "3 · entidades" → "4 · API" → "5 · fluxos" → "6 · problemas e correções" → "7 · trade-offs". A etapa atual acende conforme a narração.

**NARRAÇÃO:**
O roteiro é o do Módulo quinze.
Primeiro: **o que este problema testa?** Todo sistema tem um ponto que dói mais. Depois, as **perguntas** que faltam. Depois, a **estimativa**, só do que pode machucar.
Em seguida, as **entidades**, separando o metadado, que vai para o banco, do arquivo grande, que vai para o armazenamento. Depois, a **API**.
Aí vem o desenho, **um fluxo por requisito**. Começa ingênuo, de propósito. Você lista os problemas dele e corrige um por vez.
Por último, os **trade-offs**: o que cada correção custou.

### 3. O exemplo: uma rede de clínicas (≈ 1 min)

**TELA:** o tile "agenda de clínicas". Um cartão de estimativa preenche linha a linha (valores de exemplo): "2 mil clínicas × 50 consultas/dia = 100 mil agendamentos/dia" · "≈ 3/s no horário comercial; ≈ 12/s no pico das 8h" · "≈ 200 leituras/s no pico" · "≈ 100 MB/dia de dados". Abaixo, a conclusão em tinta: "volume pequeno: um banco aguenta". Depois, dois pacientes, como tiles genéricos, tocam o mesmo horário ao mesmo tempo; o horário pisca na cor de alerta com o rótulo "o que este problema testa".

**NARRAÇÃO:**
Veja o exemplo trabalhado do curso: a agenda de uma rede de clínicas.
Duas mil clínicas, cinquenta consultas por dia em cada uma: cem mil agendamentos por dia. Isso dá uns três por segundo em horário comercial, e uma dúzia no pico das oito da manhã. As leituras chegam a umas duzentas por segundo. Dados, cerca de cem megabytes por dia.
A conta diz algo importante: **o volume é pequeno**. Um banco de dados bem configurado aguenta com folga.
Então o que este problema testa? A **disputa**. Dois pacientes tentando o mesmo horário no mesmo segundo. E as chamadas lentas para fora: o lembrete por mensagem e a cobrança do sinal.
Se você tivesse começado pelo sharding, teria resolvido um problema que não existe.

### 4. Do desenho ingênuo às correções (≈ 1 min 15 s)

**TELA:** o quadro "arquitetura atual" com o desenho ingênuo: **Cliente** → **Servidor (API)** → **Banco de dados**. Ao lado, uma lista numerada de problemas, riscada um por um conforme as peças entram, sem que as peças antigas saiam do lugar: "1 · dois pacientes, um horário" → uma restrição de unicidade aparece dentro do banco · "2 · lembrete lento dentro da requisição" → entram **Fila** e um **worker** (Servidor com engrenagem), com a etiqueta "consumidor idempotente" · "3 · cobrança do sinal" → uma linha com o ponto de não retorno: "reservar" → "cobrar" (pivô, aceso) → "confirmar" · "4 · busca de profissionais" → entra **Busca** como degrau 2 da escada, ligada ao banco, com a etiqueta "ADR-007" · "5 · painel do dono lento" → uma tabela de leitura tracejada no mesmo banco · "6 · uma instância cai" → entram o **Balanceador** e uma segunda instância do Servidor.

**NARRAÇÃO:**
Comece ingênuo: o cliente, um servidor, um banco. Agora, a lista de problemas.
**Um:** dois pacientes, um horário. A correção mora no banco, a fonte da verdade: uma regra de unicidade para profissional e horário. O segundo pedido falha de forma limpa.
**Dois:** o lembrete por mensagem é lento e trava a requisição. Ele vai para uma fila, e um processo separado envia. E todo padrão assíncrono termina igual: **quem consome é idempotente**, para que uma entrega repetida não mande dois lembretes.
**Três:** a cobrança do sinal. Reservar, cobrar, confirmar. Antes da cobrança, dá para desfazer e liberar o horário. Depois dela, só dá para tentar de novo, com a mesma chave de idempotência.
**Quatro:** a busca de profissionais usa o degrau do meio da escada de busca, como diz o ADR sete.
**Cinco:** o painel do dono lê uma tabela de leitura no mesmo banco. Ele pode atrasar alguns segundos; a agenda, não.
**Seis:** se o único servidor cair, tudo cai. Entram um balanceador e uma segunda instância, sem estado.

### 5. Os fios do curso (≈ 1 min 5 s)

**TELA:** um checklist em tinta, cada linha ganhando o ✓: "cada peça tem um número" · "todo consumidor é idempotente" · "em cada escada, sei o degrau e o número que me faz subir" · "consistência escolhida por tipo de dado" · "cada cópia sabe a sua fonte e a sua idade" · "cada mudança de estado grava um evento com nome de intenção" · "o sistema mede o que faz" · "custo por mês, por peça" (valores de exemplo ao lado: "R$ 420/mês"). Abaixo, uma coluna "não entrou, e por quê": "sharding: só acima de 1 TB" · "broker de eventos: só com outro time consumindo" · "WebSocket: o aviso de 'sua vez' começa com consulta periódica" (valores de exemplo).

**NARRAÇÃO:**
Antes de entregar, confira os fios que atravessaram o curso.
Cada peça tem um número que a justifica? Todo consumidor de fila é idempotente? Em cada escada, busca, tempo real, leitura separada, escala e saga, você sabe em que degrau está e qual número faria você subir?
A consistência foi escolhida por tipo de dado? Cada cópia derivada sabe qual é a sua fonte e quão atrasada está? Cada mudança de estado grava um evento com o nome da intenção? E o sistema registra o que faz, para você medir?
E quanto custa por mês, peça por peça? Essa conta abre o documento, no resumo de três linhas da aula anterior.
E escreva também o que **não** entrou: sharding, um broker de eventos, WebSocket. Para cada um, o gatilho que faria entrar. Saber o que deixar de fora é metade do projeto.

### 6. O que entregar, e o que você abre mão (≈ 40 s)

**TELA:** quatro cartões sobre a mesa: "documento de design · 2 páginas", "desenho em camadas", "3 a 5 ADRs", "apresentação · 10 min". Depois, uma balança: no prato "o que eu ganho", "um projeto que eu defendo"; no prato "o que eu pago", "várias horas", "expor o meu raciocínio".

**NARRAÇÃO:**
A entrega tem quatro partes: um documento de design de duas páginas, o desenho em camadas, de três a cinco ADRs e uma apresentação de dez minutos, como numa entrevista.
O custo é real: são várias horas de trabalho, e você expõe o seu raciocínio para alguém discordar. É exatamente esse o ponto.

### 7. Da prática (≈ 1 min)

**TELA:** dois desenhos lado a lado: à esquerda, o desenho do Módulo 1, com três peças e o rótulo "módulo 1"; à direita, o redesenho final, com o rótulo "módulo 16". Depois, um repositório genérico cheio de pastas se apaga, e o documento de design com os ADRs fica aceso. Por fim, um cartão "daqui a 6 meses, o sistema falhou. Por quê?" com três linhas que se preenchem; cada linha ganha uma seta para o desenho ("correção") ou para a coluna "não entrou" ("gatilho").

**NARRAÇÃO:**
Um conselho de quem fez carreira assim: o projeto que cresce com você é a melhor medida da sua evolução. Coloque o desenho do Módulo um ao lado do de hoje. A diferença é o que você aprendeu.
E uma posição nossa: hoje, qualquer pessoa gera um repositório inteiro com IA. Código, sozinho, prova pouco. Publique o **raciocínio**: as perguntas, os números, os ADRs, o que ficou de fora. É isso que alguém que contrata quer ver.
Antes de apresentar, faça um exercício que times experientes usam: o **pré-mortem**. Imagine que, daqui a seis meses, o sistema falhou. Escreva as três causas mais prováveis. Cada uma vira uma correção no desenho ou um gatilho na lista do que não entrou.

### 8. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA" com dois pedidos: "refaça a minha estimativa e mostre as unidades em cada passo" e "aja como entrevistador: uma pergunta por vez". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "broker, microsserviços ou sharding para 3 pedidos/s? ✗" e "pedidos por dia tratados como por segundo? ✗".

**NARRAÇÃO:**
Com a IA, peça que ela refaça a sua estimativa mostrando as unidades, e que faça o papel de entrevistador. E confira duas coisas.
Primeiro, o tamanho da resposta. Peça "uma arquitetura escalável" e ela tende a propor broker, microsserviços e sharding para três pedidos por segundo. Cada peça precisa do seu número; sem número, ela vai para a lista do que não entrou.
Segundo, as unidades. Por dia e por segundo trocados mudam a conta em oitenta e seis mil e quatrocentas vezes, o número de segundos de um dia.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Embaixo, o portão "prova do Nível 3".

**NARRAÇÃO:**
Resumindo: comece pelo que o problema testa, desenhe ingênuo, corrija com números e registre cada escolha.
Depois do projeto final, vem a prova do Nível três: uma entrevista de system design simulada. Você já fez uma, com o seu próprio sistema.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Na agenda de clínicas, a estimativa mostrou um volume pequeno. Então, o que o problema testa de verdade?
2. Depois que a cobrança do sinal foi feita (o pivô), o que o sistema pode fazer se a confirmação falhar?
3. A IA sugeriu um broker de eventos e sharding para a sua loja, que recebe vinte pedidos por hora. O que você faz com essas duas sugestões no documento de design?

<details><summary>Respostas</summary>

1. A disputa pelo mesmo horário (dois pacientes ao mesmo tempo) e as chamadas lentas para fora (lembrete e cobrança), não o volume.
2. Só tentar de novo, com a mesma chave de idempotência, até confirmar. Depois do pivô, não se desfaz; antes dele, dava para liberar o horário.
3. Elas vão para "não entrou, e por quê", cada uma com o gatilho que a faria entrar (por exemplo, outro time consumindo os eventos; dados acima de 1 TB, valores de exemplo). Saber o que deixar de fora também é decisão, e o gatilho evita construir o que ainda não se precisa.
</details>

---

## Exercício: o projeto final (≈ 6 a 10 horas, fora do vídeo)

Redesenhe o seu projeto-espinha de ponta a ponta. A entrega:

1. **Documento de design (até 2 páginas)**, aberto pelo resumo de três linhas da 16.1 (custo por mês, risco evitado com evidência, o que destrava) e, depois, na ordem do roteiro:
   - o que este problema testa (uma frase);
   - as perguntas que faltavam e as respostas que você assumiu;
   - a estimativa do que pode machucar, com fator de pico (ex.: requisições por segundo, armazenamento por ano, mensagens por dia);
   - as entidades (metadado × arquivo) e a API (de 5 a 8 endpoints);
   - um fluxo por requisito.
2. **Desenho em camadas:** o desenho ingênuo e, por cima, uma peça por correção, com a lista numerada de problemas riscados.
3. **Checklist dos fios:** número por peça; consumidor idempotente; o degrau de cada escada e o número que faz subir; consistência por tipo de dado; a fonte e a idade de cada cópia derivada; um evento com nome de intenção por mudança de estado; o que o sistema mede; o custo por mês de cada peça.
4. **"Não entrou, e por quê":** ao menos 3 peças, cada uma com o gatilho.
5. **De 3 a 5 ADRs** (os da aula 16.1 contam).
6. **Pré-mortem:** "daqui a 6 meses, o sistema falhou": as três causas mais prováveis, cada uma ligada a uma correção ou a um gatilho.
7. **Apresentação de 10 minutos:** grave ou apresente para alguém. Termine com os três trade-offs mais caros.

Bônus, com a sua IA: peça ao Claude Code, ou à IA que você usa, para agir como entrevistador de system design e questionar o seu desenho durante dez minutos, uma pergunta por vez. Anote as perguntas que você não soube responder: são a sua lista de revisão.

## Frase-resumo

> **Comece pelo que o problema testa, desenhe ingênuo, corrija com números e registre cada escolha.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Documento de design | o texto curto que leva do problema ao desenho: perguntas, números, entidades, API, fluxos e trade-offs |
| O que o problema testa | o ponto em que o sistema mais dói; decide onde gastar o esforço |
| Desenho ingênuo | a primeira versão, a mais simples, feita para revelar os problemas |
| Pivô (numa saga) | o passo depois do qual não se desfaz mais, só se tenta de novo |
| Chave de idempotência | identificador que faz um pedido repetido ter efeito uma vez só |
| Tabela de leitura | cópia arrumada para uma tela, mantida a partir da fonte da verdade; pode atrasar |
| Gatilho | o número que faria uma peça ausente entrar no desenho |
| Pré-mortem | imaginar que o sistema já falhou e listar as causas mais prováveis, antes de ele ir ao ar |
