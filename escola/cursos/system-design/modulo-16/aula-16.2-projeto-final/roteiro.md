# Aula 16.2 — Projeto final

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 16 · Projeto final |
| Duração-alvo | ~12,8 min de narração (≈ 2232 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação |
| Objetivo | Ao final, o aluno redesenha o seu projeto-espinha de ponta a ponta seguindo o roteiro da 15.1 (o que o problema testa → perguntas → estimativa do que pode machucar → entidades → API → um fluxo por requisito → desenho ingênuo, problemas e correções → trade-offs), com cada peça justificada por um número, os fios do curso conferidos (inclusive a fonte e a idade de cada cópia, o evento com nome de intenção por mudança de estado e o custo por mês de cada peça), um pré-mortem e as decisões em ADRs abertas pelo resumo de três linhas para quem decide. |
| Pré-requisito | Aula 16.1 e Módulo 15 (em especial 15.1) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V08` [14:31–19:30] (o projeto que cresce e conta a história da sua evolução) · E1, vídeo `E1:V02` [03:01–04:30] (repositório cheio de projetos feitos por IA prova pouco; aqui a posição é nossa: publicar o raciocínio) · E1, vídeo `E1:V20` [01:31–11:31] e `E1:V15` (o roteiro de entrevista, via 15.1) · S3 insights I2-03, I2-71, I2-74, I2-76 · mapa de necessidades v2: G8, G14, decisões #6 e #9, §2.6 (clones publicados com ADR, números e trade-offs), regras §6.1–§6.4 · Gary Klein, "Performing a Project Premortem" (*Harvard Business Review*, 2007) · checagem de fatos 2026-12-15: Gary Klein, "Performing a Project Premortem", *HBR*, set. 2007, https://hbr.org/2007/09/performing-a-project-premortem (página com paywall; texto lido na cópia em PDF https://comprobo24.github.io/assignments/performing_a_project_premortem.pdf): "Research conducted in 1989 by Deborah J. Mitchell […], Jay Russo […] and Nancy Pennington […] found that prospective hindsight […] increases the ability to correctly identify reasons for future outcomes by 30%" (pesquisadores são autores públicos), lido 2026-12-15 |
| Aplicação de referência | o projeto-espinha do aluno; na tela, a agenda de uma rede de clínicas como exemplo trabalhado (simulado) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do banco `banco-de-perguntas.md` (P2, P8, P12), que tem 17 perguntas com gabarito |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O7 e banco de 16 perguntas em `banco-de-perguntas.md`, muitas integrando o curso (perfil de carga, Little, percentis, cache, fila e idempotência, consistência, custo) com ponteiro para a aula de origem; "Para aprofundar" A1–A5 (a conta da clínica passo a passo, de onde vem cada fio, como escrever "não entrou, e por quê", o pré-mortem passo a passo, seis perguntas para achar os problemas do desenho ingênuo); teste 1 vira conta com dado novo (academias); ponteiros no teste; glossário + 3 termos; narração inalterada (883 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · checagem de fatos, 2026-12-15: +1 frase no A4 com a pesquisa de 1989 citada por Klein (+30%) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 8. Aprofundando (≈ 6 min 50 s)

**TELA:** o roteiro do projeto do §2 encolhe para o canto. Entra o título "Aprofundando" e cinco rótulos: A1, A2, A3, A4, A5.

**NARRAÇÃO:**
Até aqui, o básico: o roteiro do projeto final, o exemplo da clínica e os fios do curso. Agora, cinco partes que você vai usar ao fazer o seu: a conta da clínica passo a passo, de onde vem cada fio do checklist, como escrever o que não entrou, o pré-mortem, e as seis perguntas que acham os problemas do desenho ingênuo.

#### A1 — A conta da clínica, passo a passo

**TELA:** um guardanapo (aula 5.5) com sete linhas que se escrevem uma a uma (valores de exemplo):
1. **por dia:** 2 mil clínicas × 50 consultas = 100 mil agendamentos/dia
2. **por segundo, no horário comercial:** 10 h = 36.000 s → 100.000 ÷ 36.000 ≈ **2,8/s** (pelo dia inteiro, 86.400 s, daria 1,2/s e esconderia a noite vazia)
3. **pico:** às 8 h ≈ 12/s → fator de pico 12 ÷ 2,8 ≈ 4 (faixa de 2 a 10)
4. **leituras:** ~17 consultas à agenda por agendamento → 12 × 17 ≈ **200 leituras/s** (hipótese a medir)
5. **armazenamento:** ~1 KB por agendamento → 100 MB/dia → ~36 GB/ano → 1 TB em quase 28 anos → "sharding: não entrou"
6. **em andamento (Lei de Little, aula 6.1 §3):** 12/s × 0,2 s ≈ 2,4 → pool de 10 conexões sobra
7. **números de bolso (aula 15.1 §2):** banco relacional bem indexado = milhares de escritas simples/s → 12 está duas ordens de grandeza abaixo
Conclusão em destaque: "o volume não é o problema".

**NARRAÇÃO:**
A conta da clínica é o guardanapo da aula 5.5, aplicado. São sete passos.
Por dia: duas mil clínicas, vezes cinquenta consultas, dá cem mil agendamentos por dia.
Por segundo, no horário em que acontece. As clínicas agendam em horário comercial, digamos dez horas, que são trinta e seis mil segundos. Cem mil dividido por trinta e seis mil: uns dois vírgula oito por segundo. Dividir pelo dia inteiro daria um vírgula dois, e esconderia que a noite é vazia.
O pico: às oito da manhã, quando as clínicas abrem, chega a umas doze por segundo. Isso é um fator de pico de mais ou menos quatro, dentro da faixa de dois a dez da aula 5.5.
As leituras: quem agenda olha antes vários horários. Com umas dezessete consultas à agenda por agendamento, no pico são umas duzentas leituras por segundo. É uma hipótese, a medir.
O armazenamento: cerca de um quilobyte por agendamento, com quem, quando, onde e o estado. São cem megabytes por dia, uns trinta e seis gigabytes por ano. Para chegar a um terabyte, seriam quase vinte e oito anos. Por isso, dividir o banco em pedaços, o sharding, fica com folga no "não entrou".
O que está em andamento ao mesmo tempo: pela Lei de Little, doze por segundo vezes dois décimos de segundo por agendamento, uns dois pedidos e meio no pico. Um grupo de dez conexões com o banco sobra.
E a comparação com os números de bolso: um banco relacional comum, bem indexado, faz milhares de escritas simples por segundo. Doze está duas ordens de grandeza abaixo.
Conclusão: o volume não é o problema. Procure em outro lugar o que este sistema testa.

#### A2 — De onde vem cada fio do checklist

**TELA:** uma tabela de três colunas, "Fio", "Onde foi ensinado", "Como conferir no seu desenho", linha a linha:

| Fio | Onde foi ensinado | Como conferir no seu desenho |
|---|---|---|
| cada peça tem um número | aula 00.1 §4; aula 0.5 §4 | ao lado de cada peça, o número que a fez entrar |
| todo consumidor é idempotente | aula 6.8 §4; aula 7.5 §4 | cada fila e cada webhook tem um identificador único gravado na mesma transação do efeito, ou um efeito condicional |
| o degrau de cada escada e o número que faz subir | escala: aula 6.4 §2 e §4; busca: aula 8.2 §3; leitura separada: aula 13.6 §4; tempo real: aula 15.4a §2; saga: aula 12.8 §3 e §4 | para cada escada, o degrau atual e o gatilho do próximo |
| consistência por tipo de dado | aula 12.4 §3 | uma tabela: dado → lido de onde → atraso aceito |
| cada cópia sabe a sua fonte e a sua idade | aula 13.1 §2 e §4 (e o A1 dela) | cache, busca, tabela de leitura: a fonte de cada uma e o atraso medido |
| evento com nome de intenção por mudança de estado | aula 13.5 §2; aula 13.1 §2 | a lista de eventos no passado ("agendamento confirmado", "sinal cobrado"), um por transição |
| o sistema mede o que faz | aula 7.6 §2; aula 6.2 §3 | latência em p95/p99, tráfego, erros e saturação de cada fluxo |
| custo por mês, por peça | aula 5.7 §2 | a soma vai para a primeira linha do resumo de três linhas (aula 16.1 §7) |

**NARRAÇÃO:**
Cada linha do checklist foi ensinada numa aula. Se uma linha não fechar no seu projeto, volte a ela. A tabela na tela traz a aula exata de cada fio; aqui, o que conferir no seu desenho.
**Cada peça tem um número**: ao lado de cada peça, o número que a fez entrar. Uma peça só entra quando você tem o problema.
**Todo consumidor é idempotente**, ou seja, processar a mesma mensagem duas vezes dá o mesmo resultado. Cada fila e cada webhook tem um identificador único, gravado na mesma transação do efeito, ou um efeito condicional.
**O degrau de cada escada, e o número que faz subir**: escala, busca, leitura separada, tempo real e saga. Para cada escada que o projeto usa, escreva o degrau atual e o gatilho do próximo.
**Consistência por tipo de dado**: uma tabela com o dado, de onde ele é lido, e o atraso aceito. Telas leem cópias; decisões leem a fonte.
**Cada cópia sabe a sua fonte e a sua idade**: o cache, a busca, a tabela de leitura. A fonte de cada uma, e o atraso medido.
**Um evento com nome de intenção por mudança de estado**: a lista de eventos no passado, como "agendamento confirmado" e "sinal cobrado", um por transição.
**O sistema mede o que faz**: latência em p95 e p99, tráfego, erros e saturação, de cada fluxo.
E **custo por mês, por peça**: a soma vai para a primeira linha do resumo de três linhas da aula 16.1.

#### A3 — Como escrever "não entrou, e por quê"

**TELA:** um modelo de linha com cinco campos: "peça · o que resolveria · número de hoje · gatilho (número com janela, A3 da aula 16.1) · primeiro degrau (de preferência)". Três linhas preenchidas (valores de exemplo):
- **sharding** · dados ou escritas além de uma máquina · hoje: ≈ 36 GB/ano e 12 escritas/s no pico · gatilho: dados > 1 TB, ou escritas > 2 mil/s por 7 dias · primeiro degrau: partição na mesma máquina (aula 6.4 §4)
- **broker de eventos** · vários times consumindo os mesmos eventos · hoje: um time, uma fila no próprio banco · gatilho: um segundo time precisa consumir · primeiro degrau: outbox (aula 12.7)
- **WebSocket** · avisos instantâneos nos dois sentidos · hoje: o aviso "sua vez" tolera alguns segundos · gatilho: o atraso por consulta periódica passa do que o produto aceita · primeiro degrau: SSE, só do servidor para o cliente (aula 15.4a §2)
Por fim, uma linha sem número e sem gatilho, carimbada "lista de desejos".

**NARRAÇÃO:**
A lista do que não entrou tem uma linha por peça ausente, com quatro partes obrigatórias: a peça, o que ela resolveria, o número de hoje, e o gatilho que a faria entrar, um número com janela. E, de preferência, uma quinta: o primeiro degrau quando o gatilho disparar.
Três exemplos da clínica.
**Sharding** resolveria dados ou escritas além de uma máquina. Hoje: uns trinta e seis gigabytes por ano e doze escritas por segundo no pico. Gatilho: dados acima de um terabyte, ou escritas acima de duas mil por segundo por sete dias. Primeiro degrau: partição na mesma máquina.
**Broker de eventos** resolveria vários times consumindo os mesmos eventos. Hoje: um time, e uma fila no próprio banco. Gatilho: um segundo time precisa consumir os eventos. Primeiro degrau: a outbox.
**WebSocket** resolveria avisos instantâneos nos dois sentidos. Hoje: o aviso "sua vez" tolera alguns segundos. Gatilho: o atraso do aviso, feito por consulta periódica, passa do que o produto aceita. Primeiro degrau: SSE, porque a conversa é só do servidor para o cliente.
Uma linha sem número de hoje, ou sem gatilho, não serve. Vira só uma lista de desejos.

#### A4 — O pré-mortem, passo a passo

**TELA:** um cartão "Gary Klein · *Harvard Business Review* · 2007 · retrospectiva antecipada". Cinco passos:
1. apresente o plano (o desenho e o documento de design)
2. "estamos daqui a 6 meses; o sistema **falhou** feio"
3. cada pessoa escreve, sozinha e em silêncio, as causas (sozinho: pelo menos cinco)
4. juntem as causas, uma de cada pessoa por rodada, até acabarem
5. as três mais prováveis ou mais caras → **correção** no desenho, ou **gatilho** na lista do que não entrou
Dois exemplos da clínica: "lembrete saiu duas vezes" → correção: consumidor idempotente com o id do agendamento (aula 7.5 §4) · "as 8 h da segunda derrubaram a agenda" → gatilho: p95 do agendamento > 500 ms no pico por 3 segundas seguidas (aula 6.2 §3).

**NARRAÇÃO:**
O pré-mortem foi descrito por Gary Klein em dois mil e sete. Ele se apoia numa ideia chamada **retrospectiva antecipada**: explicar um fato como se ele já tivesse acontecido faz as pessoas acharem mais causas do que perguntar "o que pode dar errado?". Klein cita uma pesquisa de mil novecentos e oitenta e nove em que imaginar que o fato já aconteceu aumentou em trinta por cento a capacidade de apontar as causas certas.
Na prática, cinco passos.
Um: apresente o plano. Aqui, o seu desenho e o documento de design.
Dois: diga "estamos daqui a seis meses, e o sistema falhou feio". Não é "pode falhar". Já falhou.
Três: cada pessoa escreve, sozinha e em silêncio, as causas que imagina. Sozinha, para a primeira ideia dita em voz alta não puxar as outras. Se você está fazendo sozinho, escreva pelo menos cinco antes de escolher.
Quatro: juntem as causas, uma de cada pessoa por rodada, até acabarem.
Cinco: escolham as três mais prováveis ou mais caras. Cada uma vira uma **correção** no desenho, como uma peça, uma restrição ou um teste, ou vira um **gatilho** na lista do que não entrou.
Dois exemplos na clínica. "O lembrete saiu duas vezes e os pacientes reclamaram." Isso vira uma correção: consumidor idempotente, com o identificador do agendamento. "As oito da manhã da segunda-feira derrubaram a agenda." Isso vira um gatilho: p95 do agendamento acima de quinhentos milissegundos no pico, por três segundas seguidas.

#### A5 — Como achar os problemas do desenho ingênuo: seis perguntas por fluxo

**TELA:** um fluxo da clínica ("agendar consulta") e seis perguntas que passam por ele, sempre na mesma ordem; cada "sim" vira um problema numerado na lista do §4:
1. dois pedidos disputam a mesma coisa ao mesmo tempo? → restrição ou escrita condicional no banco (aula 12.1 §4)
2. algo lento dentro da requisição? → fila com worker e consumidor idempotente (aula 6.8 §2 a §4)
3. chama alguém de fora e pode falhar no meio? → passos compensáveis, pivô e reexecutáveis, com chave de idempotência (aula 12.8 §3; aula 7.5 §3)
4. lido muito mais que escrito, ou a mesma conta refeita sempre? → cache com contrato (aula 6.6 §3) ou tabela de leitura (aula 13.6 §4)
5. uma peça cai e tudo cai? → redundância, servidor sem estado atrás de um balanceador (aula 6.5 §4; aula 7.2 §2)
6. algum número cresce sem limite? → conta de crescimento (A1) → peça ou gatilho
Rodapé: "nenhum 'sim'? o fluxo fica ingênuo, e está certo assim".

**NARRAÇÃO:**
Por último, como achar os problemas do desenho ingênuo. Pegue cada fluxo, um por requisito, e faça seis perguntas, sempre na mesma ordem. Cada "sim" vira um problema numerado na sua lista.
Um: dois pedidos podem disputar a mesma coisa ao mesmo tempo, como o mesmo horário ou a última vaga? A correção mora no banco: uma restrição, ou uma escrita condicional.
Dois: algo lento acontece dentro da requisição, como enviar mensagem ou gerar um PDF? Vai para uma fila, com um worker e um consumidor idempotente.
Três: o fluxo chama alguém de fora e pode falhar no meio, como uma cobrança? Aí entram os passos da saga: compensáveis, o pivô, e os reexecutáveis, com chave de idempotência.
Quatro: algo é lido muito mais do que escrito, ou a mesma conta é refeita sempre? Cache com contrato, ou uma tabela de leitura.
Cinco: se uma peça cair, tudo cai? Redundância, com servidor sem estado atrás de um balanceador.
Seis: algum número cresce sem limite, como dados, arquivos ou conexões? Faça a conta de crescimento, e decida se entra uma peça ou um gatilho.
Se nenhuma pergunta der "sim" para um fluxo, ele fica ingênuo. E está certo assim.

### 9. Com a IA (≈ 1 min 15 s)

#### IA1 — o básico com a IA

**TELA:** um terminal com o Claude Code aberto (exemplo; qualquer assistente de IA serve). O pedido aparece em texto: "Refaça a minha estimativa da agenda de clínicas, mostrando a unidade em cada passo: 2 mil clínicas, 50 consultas por clínica por dia, 10 horas de horário comercial. Depois, diga o que este problema testa." A resposta entra, curta (exemplo plausível):
- "2.000 clínicas × 50 consultas/dia = 100.000 agendamentos/dia"
- "100.000 ÷ 36.000 s ≈ 2,8 agendamentos/s no horário comercial"
- "Volume pequeno: um banco aguenta. O que testa: dois pacientes disputando o mesmo horário."
Ao lado, um cartão "confira" com três itens que ganham ✓ um a um: "unidade em cada linha", "dividiu pelo horário comercial", "o que testa não é o volume".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. No curso, o exemplo é o Claude Code; qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Peça que ela refaça a sua estimativa mostrando as unidades, e diga o que o problema testa.
Confira com a aula. Cada linha tem a unidade: por dia, por segundo. A divisão foi pelo horário comercial, não pelo dia inteiro. E a conclusão bate com a sua: o volume é pequeno, e o que o problema testa é a disputa pelo mesmo horário.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Aja como entrevistador, uma pergunta por vez, sobre o meu desenho. Depois, passe o fluxo 'agendar consulta' pelas seis perguntas, escreva a lista do que não entrou com os quatro campos, e faça um pré-mortem com três causas." A resposta (exemplo) entra; três trechos ganham ✗, com a correção ao lado:
- "para escalar, adicione Kafka, microsserviços e sharding" ✗ "para 3 pedidos por segundo? cada peça precisa do seu número (A1)"
- "100.000 agendamentos/dia = 100.000 escritas/s no banco" ✗ "por dia tratado como por segundo (A1)"
- "não entrou: WebSocket · talvez no futuro" ✗ "sem número de hoje nem gatilho: lista de desejos (A3)"

**NARRAÇÃO:**
Agora, aprofundando. Peça que ela faça o papel de entrevistador, uma pergunta por vez. Depois, as seis perguntas no fluxo de agendar, a lista do que não entrou e um pré-mortem.
Na revisão, três erros típicos. Primeiro, o tamanho da resposta. Peça "uma arquitetura escalável" e ela tende a propor broker, microsserviços e sharding para três pedidos por segundo. Cada peça precisa do seu número; sem número, ela vai para a lista do que não entrou. Segundo, as unidades. Por dia e por segundo trocados mudam a conta em oitenta e seis mil e quatrocentas vezes, o número de segundos de um dia. Terceiro, a linha do que não entrou sem número de hoje e sem gatilho. Isso é lista de desejos, não decisão.

### 10. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Embaixo, o portão "prova do Nível 3".

**NARRAÇÃO:**
Resumindo: comece pelo que o problema testa, desenhe ingênuo, corrija com números e registre cada escolha.
Depois do projeto final, vem a prova do Nível três: uma entrevista de system design simulada. Você já fez uma, com o seu próprio sistema.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Uma rede de 800 academias abre reservas de aulas com vagas limitadas: cada academia recebe umas 120 reservas por dia, num horário de funcionamento de 12 horas, e o pico é de umas 5 vezes a média. Faça a conta por segundo. O que este problema testa, e que peça você não coloca no primeiro desenho? (→ §3, A1)
2. Depois que a cobrança do sinal foi feita (o pivô), o que o sistema pode fazer se a confirmação falhar? (→ §4; aula 12.8 §3)
3. A IA sugeriu um broker de eventos e sharding para a sua loja, que recebe vinte pedidos por hora. O que você faz com essas duas sugestões no documento de design? (→ §5, §9, A3)

<details><summary>Respostas</summary>

1. 800 × 120 = 96 mil reservas por dia; em 12 horas (43.200 s) dá ≈ 2,2 por segundo, e no pico ≈ 11 por segundo. Volume pequeno: um banco comum aguenta com folga. O que o problema testa é a **disputa** pela última vaga da turma, resolvida no banco (restrição ou escrita condicional). Sharding, broker e microsserviços ficam de fora, na lista do que não entrou, cada um com o seu gatilho (ver §3 e A1).
2. Só tentar de novo, com a mesma chave de idempotência, até confirmar. Depois do pivô, não se desfaz; antes dele, dava para liberar o horário (ver §4 e aula 12.8 §3).
3. Elas vão para "não entrou, e por quê", cada uma com o gatilho que a faria entrar (por exemplo, outro time consumindo os eventos; dados acima de 1 TB, valores de exemplo). Vinte pedidos por hora são uns 0,006 por segundo: nenhuma das duas tem um número que a justifique, e o gatilho evita construir o que ainda não se precisa (ver §5, §9 e A3).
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
