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
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do banco `banco-de-perguntas.md` (P2, P8, P12), que tem 16 perguntas com gabarito |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O7 e banco de 16 perguntas em `banco-de-perguntas.md`, muitas integrando o curso (perfil de carga, Little, percentis, cache, fila e idempotência, consistência, custo) com ponteiro para a aula de origem; "Para aprofundar" A1–A5 (a conta da clínica passo a passo, de onde vem cada fio, como escrever "não entrou, e por quê", o pré-mortem passo a passo, seis perguntas para achar os problemas do desenho ingênuo); teste 1 vira conta com dado novo (academias); ponteiros no teste; glossário + 3 termos; narração inalterada (883 palavras) |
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

1. Uma rede de 800 academias abre reservas de aulas com vagas limitadas: cada academia recebe umas 120 reservas por dia, num horário de funcionamento de 12 horas, e o pico é de umas 5 vezes a média. Faça a conta por segundo. O que este problema testa, e que peça você não coloca no primeiro desenho? (→ §3, A1)
2. Depois que a cobrança do sinal foi feita (o pivô), o que o sistema pode fazer se a confirmação falhar? (→ §4; aula 12.8 §3)
3. A IA sugeriu um broker de eventos e sharding para a sua loja, que recebe vinte pedidos por hora. O que você faz com essas duas sugestões no documento de design? (→ §5, §8, A3)

<details><summary>Respostas</summary>

1. 800 × 120 = 96 mil reservas por dia; em 12 horas (43.200 s) dá ≈ 2,2 por segundo, e no pico ≈ 11 por segundo. Volume pequeno: um banco comum aguenta com folga. O que o problema testa é a **disputa** pela última vaga da turma, resolvida no banco (restrição ou escrita condicional). Sharding, broker e microsserviços ficam de fora, na lista do que não entrou, cada um com o seu gatilho (ver §3 e A1).
2. Só tentar de novo, com a mesma chave de idempotência, até confirmar. Depois do pivô, não se desfaz; antes dele, dava para liberar o horário (ver §4 e aula 12.8 §3).
3. Elas vão para "não entrou, e por quê", cada uma com o gatilho que a faria entrar (por exemplo, outro time consumindo os eventos; dados acima de 1 TB, valores de exemplo). Vinte pedidos por hora são uns 0,006 por segundo: nenhuma das duas tem um número que a justifique, e o gatilho evita construir o que ainda não se precisa (ver §5, §8 e A3).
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
| Retrospectiva antecipada | imaginar que um fato futuro já aconteceu e explicar por quê; é o mecanismo do pré-mortem (A4) |
| Linha de "não entrou" | peça ausente + o número de hoje + o gatilho que a faria entrar + o primeiro degrau quando disparar (A3) |
| Fator de pico (revisto) | quantas vezes o pico passa da média; na clínica, ≈ 4 (aula 5.5) |

## Para aprofundar (leitura, fora do vídeo)

**A1 · A conta da clínica, passo a passo** (valores de exemplo). É o guardanapo da aula 5.5, aplicado:
1. **Por dia:** 2 mil clínicas × 50 consultas = 100 mil agendamentos por dia.
2. **Por segundo, no horário em que acontece:** as clínicas agendam em horário comercial, digamos 10 horas = 36 mil segundos. 100.000 ÷ 36.000 ≈ **2,8 por segundo**. Dividir pelo dia inteiro (86.400 s) daria 1,2 por segundo e esconderia que a noite é vazia.
3. **Pico:** às 8h, quando as clínicas abrem, chega a umas 12 por segundo. Isso é um **fator de pico** de 12 ÷ 2,8 ≈ 4, dentro da faixa de 2 a 10 da aula 5.5.
4. **Leituras:** quem agenda olha antes vários horários; com umas 17 consultas à agenda por agendamento no pico, 12 × 17 ≈ 200 leituras por segundo (hipótese a medir).
5. **Armazenamento:** cerca de 1 KB por agendamento (quem, quando, onde, estado) → 100 mil × 1 KB = 100 MB por dia → uns 36 GB por ano. Para chegar a 1 TB, seriam quase 28 anos. Por isso "sharding: só acima de 1 TB" fica, com folga, em "não entrou".
6. **Em andamento ao mesmo tempo:** pela Lei de Little (aula 6.1 §3), 12 por segundo × 0,2 s por agendamento ≈ 2,4 pedidos em andamento no pico. Um grupo de 10 conexões com o banco sobra.
7. **Comparação com os números de bolso** (aula 15.1 §2): um banco relacional comum, bem indexado, faz milhares de escritas simples por segundo. 12 está duas ordens de grandeza abaixo. Conclusão: o volume não é o problema; procure em outro lugar o que o sistema testa.

**A2 · De onde vem cada fio do checklist.** Cada linha do checklist da §5 foi ensinada numa aula; volte a ela se a linha não fechar no seu projeto.

| Fio | Onde foi ensinado | Como conferir no seu desenho |
|---|---|---|
| cada peça tem um número | aula 00.1 §4 ("uma peça só entra quando você tem o problema"); aula 0.5 §4 (medir antes de escolher) | ao lado de cada peça, o número que a fez entrar |
| todo consumidor é idempotente | aula 6.8 §4; aula 7.5 §4 | cada fila e cada webhook tem um identificador único gravado na mesma transação do efeito, ou um efeito condicional |
| o degrau de cada escada e o número que faz subir | escala: aula 6.4 §2 e §4; busca: aula 8.2 §3; leitura separada: aula 13.6 §4; tempo real: aula 15.4a §2; saga: aula 12.8 §3 e §4 | para cada escada que o projeto usa, o degrau atual e o gatilho do próximo |
| consistência por tipo de dado | aula 12.4 §3 ("telas leem cópias, decisões leem a fonte") | uma tabela: dado → lido de onde → atraso aceito |
| cada cópia sabe a sua fonte e a sua idade | aula 13.1 §2 e §4 (e o A1 dela, como medir a idade) | cache, busca, tabela de leitura: a fonte de cada uma e o atraso medido |
| evento com nome de intenção por mudança de estado | aula 13.5 §2; aula 13.1 §2 (o CDC sabe o quê, não por quê) | a lista de eventos no passado ("agendamento confirmado", "sinal cobrado"), um por transição |
| o sistema mede o que faz | aula 7.6 §2 (os quatro sinais de ouro); aula 6.2 §3 (percentis) | latência em p95/p99, tráfego, erros e saturação de cada fluxo |
| custo por mês, por peça | aula 5.7 §2 | a soma vai para a primeira linha do resumo de três linhas (aula 16.1 §7) |

**A3 · Como escrever "não entrou, e por quê".** Uma linha por peça ausente, com quatro partes obrigatórias: a peça; o que ela resolveria; o número de hoje; o gatilho que a faria entrar (número com janela, como no A3 da aula 16.1). E, de preferência, uma quinta: o primeiro degrau quando o gatilho disparar. Exemplos da clínica (valores de exemplo):
- **sharding** · resolveria dados ou escritas além de uma máquina · hoje: ≈ 36 GB por ano e 12 escritas por segundo no pico · gatilho: dados acima de 1 TB, ou escritas acima de 2 mil por segundo por 7 dias · primeiro degrau: partição na mesma máquina (aula 6.4 §4);
- **broker de eventos** · resolveria vários times consumindo os mesmos eventos · hoje: um time, uma fila no próprio banco · gatilho: um segundo time precisa consumir os eventos · primeiro degrau: outbox (aula 12.7);
- **WebSocket** · resolveria avisos instantâneos nos dois sentidos · hoje: o aviso "sua vez" tolera alguns segundos · gatilho: o atraso do aviso por consulta periódica passa do que o produto aceita · primeiro degrau: SSE, porque a conversa é só do servidor para o cliente (aula 15.4a §2).
Uma linha sem número de hoje ou sem gatilho não serve: vira só uma lista de desejos.

**A4 · O pré-mortem, passo a passo.** Gary Klein descreveu o método em 2007 (*Harvard Business Review*). Ele se apoia numa ideia chamada **retrospectiva antecipada**: explicar um fato como se ele já tivesse acontecido faz as pessoas acharem mais causas do que perguntar "o que pode dar errado?". Na prática:
1. Apresente o plano (aqui, o seu desenho e o documento de design).
2. Diga: "estamos daqui a 6 meses; o sistema falhou feio". Não é "pode falhar": já falhou.
3. Cada pessoa escreve, sozinha e em silêncio, as causas que imagina. Sozinho evita que a primeira ideia dita em voz alta puxe as outras. Fazendo sozinho, escreva pelo menos cinco antes de escolher.
4. Juntem as causas, uma de cada pessoa por rodada, até acabarem.
5. Escolha as três mais prováveis ou mais caras. Cada uma vira uma **correção** no desenho (entra uma peça, uma restrição, um teste) ou um **gatilho** na lista do que não entrou.
Exemplo na clínica: "o lembrete saiu duas vezes e os pacientes reclamaram" → correção: consumidor idempotente com o id do agendamento (aula 7.5 §4). "As 8h da segunda-feira derrubaram a agenda" → gatilho: p95 do agendamento acima de 500 ms no pico por 3 segundas seguidas (aula 6.2 §3).

**A5 · Como achar os problemas do desenho ingênuo: seis perguntas por fluxo.** Pegue cada fluxo (um por requisito) e faça estas perguntas, sempre na mesma ordem. Cada "sim" vira um problema numerado na lista da §4:
1. **Dois pedidos podem disputar a mesma coisa ao mesmo tempo?** (o mesmo horário, a última vaga) → a correção mora no banco: restrição ou escrita condicional (aula 12.1 §4).
2. **Algo lento acontece dentro da requisição?** (enviar mensagem, gerar PDF) → fila com worker e consumidor idempotente (aula 6.8 §2 a §4).
3. **O fluxo chama alguém de fora e pode falhar no meio?** (cobrança) → passos compensáveis, pivô e reexecutáveis, com chave de idempotência (aula 12.8 §3; aula 7.5 §3).
4. **Algo é lido muito mais do que escrito, ou a mesma conta é refeita sempre?** → cache com contrato (aula 6.6 §3) ou tabela de leitura (aula 13.6 §4).
5. **Se uma peça cair, tudo cai?** → redundância, com servidor sem estado atrás de um balanceador (aula 6.5 §4; aula 7.2 §2).
6. **Algum número cresce sem limite?** (dados, arquivos, conexões) → faça a conta de crescimento (A1) e decida se entra uma peça ou um gatilho.
Se nenhuma pergunta der "sim" para um fluxo, ele fica ingênuo, e está certo assim.
