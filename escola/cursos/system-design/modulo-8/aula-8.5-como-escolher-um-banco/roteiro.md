# Aula 8.5 — Como escolher um banco

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · Modelos de dados e armazenamento |
| Duração-alvo | ~4,7 min de narração (≈ 816 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno responde "qual banco?" pela consistência e pelo acesso de que precisa, não por "relacional ou não": percorre a árvore (padrão de acesso → consistência por operação → números com pico → operação), usa o eixo PACELC da **configuração** e decide por números, seja quem for que fala, contando o volume em disco com índices e cópias. |
| Pré-requisito | Aulas 8.1 a 8.4 · Aula 5.5 (estimativas de guardanapo) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V28` (núcleo: escolher pelo comportamento sob partição e sem partição; quórum e consistência ajustável por consulta no Cassandra [28:00–38:30]; opinião "Postgres é horrível para distribuído" [39:30]) · E1, vídeo `E1:V15` [05:01–09:00] (35 escritas/s e a regra de não escolher banco distribuído sem necessidade) · E1, vídeo `E1:V20` [04:01–09:31] (Cassandra escolhido por padrão para o YouTube) · E1, vídeo `E1:V27` [12:01–15:30] (estimativas e Cassandra no encurtador) · E1, vídeo `E1:V09` [32:31–34:30] (o banco resolve a busca antes do motor) · Abadi, "Consistency Tradeoffs in Modern Distributed Database System Design" (IEEE Computer, 2012: PACELC) · documentação do Cassandra (níveis de consistência ONE / QUORUM / ALL) · documentação do MongoDB (write concern e read concern) · blogs de engenharia públicos do Instagram (2012), Notion (2021) e Figma (2024) sobre Postgres particionado · caixa de ferramentas (privada) itens 15 e 35 (conta por segundo com pico; desempate pelo mais provado) · efeito Lindy como heurística (opinião marcada) |
| Aplicação de referência | armazenamento de arquivos (estilo Google Drive) · YouTube · encurtador de URL: três casos de entrevista, cada um decidido pelos números, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: a resposta errada começa com um nome (≈ 20 s)

**TELA:** uma pergunta escrita à mão: "Qual banco você usaria?". Embaixo, três respostas aparecem e ganham ✗ na cor de alerta, uma por vez: "o que a empresa grande usa", "NoSQL, porque escala", "relacional, porque os dados se relacionam". Por último, uma quarta resposta ganha ✓: "depende destes números…".

**NARRAÇÃO:**
"Qual banco você usaria?" É uma das perguntas mais comuns em entrevista, e uma das decisões mais caras de errar.
A resposta errada quase sempre começa com um nome de tecnologia. A certa começa com perguntas.

### 2. A árvore de decisão (≈ 1 min 40 s)

**TELA:** uma árvore de decisão cresce de cima para baixo, um nível por vez. Nível 1, "Como o dado é lido?": por chave · com junções · busca de texto · agregação. Nível 2, "Que operação precisa do dado atual?": saldo e estoque ✓; curtidas e visualizações, "pode atrasar". Nível 3, "Quantos?": escritas/s, leituras/s, volume guardado, cada um com "× pico". Nível 4, "Quem opera?": time, serviço gerenciado, maturidade. Ao lado da árvore, um eixo horizontal: "PACELC da configuração".

**NARRAÇÃO:**
São quatro perguntas, nesta ordem.
**Primeira: como o dado é lido?** Por chave, com junções, por busca de texto, por agregação para relatório. Isso você já sabe mapear para tipos de banco.
**Segunda: que operação precisa do dado atual?** O saldo de uma conta e o estoque de um produto precisam. A contagem de curtidas pode atrasar alguns segundos. A consistência é decidida **por operação**, não pelo sistema inteiro.
**Terceira: quantos?** Escritas por segundo, leituras por segundo e volume guardado ao longo dos anos. Sempre com o fator de pico, nunca só a média.
**Quarta: quem vai operar?** Um banco que o time não conhece, sem serviço gerenciado, cobra em madrugadas.
E, quando o sistema é distribuído, entra um eixo a mais, chamado **PACELC**. Ele pergunta duas coisas. Se a rede se partir, o banco prefere responder ou prefere ficar correto? E, mesmo sem partição, ele prefere a resposta rápida ou a garantia de dado atual?
Um cuidado de precisão: esse rótulo descreve a **configuração**, não o produto. O mesmo Cassandra lendo de uma réplica só é rápido e pode devolver dado velho. Lendo da maioria das réplicas, fica mais consistente e mais lento. Então a pergunta certa é: **dá para ajustar a consistência, por operação?**

### 3. Decidir por números: três casos de entrevista (≈ 2 min)

**TELA:** três guardanapos lado a lado (P1 de conta), com valores de exemplo. Guardanapo "Armazenamento de arquivos": "3 mi uploads/dia ÷ 86.400 ≈ 35 escritas/s · pico ×3 ≈ 105/s" → peça **Banco de dados** "Postgres" ✓ e, ao lado, a peça **Armazenamento de arquivos** com os arquivos. Guardanapo "Vídeo": "500 mi visualizações/dia ÷ 86.400 ≈ 5.800 leituras/s · pico ×3 ≈ 17.000/s" → peça **Banco de dados** + peça **Cache** + uma réplica tracejada ✓; a peça **Armazenamento de arquivos** ganha o halo (P2): "o peso está aqui". Guardanapo "Encurtador": "100 mi links/dia × 365 × 10 anos ≈ 365 bilhões de linhas × ~100 bytes ≈ 36,5 TB" → peça **Banco de dados** na variante partição, P0 a P3 ✓, com o rótulo "o volume guardado justifica". Embaixo do guardanapo do encurtador, uma segunda conta aparece em tinta mais clara: "36,5 TB + índices (~+40%) ≈ 51 TB × 3 cópias ≈ 150 TB de disco" (valores típicos).

**NARRAÇÃO:**
Agora veja a regra funcionando em três casos clássicos.
**Armazenamento de arquivos, no estilo Google Drive.** Três milhões de uploads por dia dão uns trinta e cinco registros de metadados por segundo. Com pico de três vezes, pouco mais de cem. Qualquer banco relacional faz isso com folga. Os arquivos em si vão para o armazenamento de arquivos, não para o banco.
**Plataforma de vídeo, no estilo YouTube.** Meio bilhão de visualizações por dia dão uns cinco mil e oitocentos acessos aos metadados por segundo. No pico, uns dezessete mil. Parece muito, mas é leitura repetida dos mesmos vídeos populares: cache e réplicas resolvem. O peso de verdade está nos arquivos de vídeo, não no banco.
**Encurtador de links.** Aqui o número que assusta é outro: cem milhões de links por dia, guardados por dez anos, dão trezentos e sessenta e cinco bilhões de linhas, uns trinta e seis terabytes. É o **volume guardado** que torna o particionamento uma pergunta real.
E complete a conta, porque ela costuma parar na metade. Esses trinta e seis terabytes supõem uns cem bytes por linha. Some os índices, algo como quarenta por cento a mais, e multiplique pelas cópias que você mantém, digamos três. São uns cento e cinquenta terabytes de disco. O número que decide é o de disco, não o de dado.
Repare: nos três, quem decidiu foi um número, não o nome do banco.

### 4. O que você abre mão (≈ 35 s)

**TELA:** uma balança. Prato "começar com Postgres": "um banco, transações, JSONB, busca de texto", e um cartão pequeno "escalar a escrita além de uma máquina dá trabalho (módulo 11)". Prato "banco distribuído desde o dia 1": "escala horizontal pronta", "sem junção", "modelar por consulta", "mais um sistema para operar".

**NARRAÇÃO:**
Começar com um banco relacional, como o PostgreSQL, cobre documento, busca de texto e transação num lugar só. O preço aparece quando a escrita não cabe numa máquina: aí particionar dá trabalho, e esse é assunto do módulo onze.
Começar com um banco distribuído compra essa escala antes da hora, e você paga com junções perdidas, modelagem amarrada às consultas e mais operação.

### 5. Da prática (≈ 1 min 5 s)

**TELA:** os guardanapos "Armazenamento de arquivos" e "Vídeo" lado a lado. No primeiro, o carimbo "Postgres: 35/s não pede banco distribuído". No segundo, o carimbo "Cassandra por padrão", que ganha um ✗ na cor de alerta e é trocado por "5.800/s: cache + réplicas". Embaixo, a regra: "decida por números, seja quem for que fala". Por fim, duas caixas que passam nos mesmos números, "banco A: 25 anos em produção" e "banco B: 2 anos" (valores de exemplo), e uma balança que pende para o A com a etiqueta "desempate: o mais provado e o que o time já opera".

**NARRAÇÃO:**
Um arquiteto que ensina system design deu, sem querer, a melhor lição desta aula. No caso do armazenamento de arquivos, ele fez a conta, achou trinta e cinco escritas por segundo e disse: escolher um banco altamente distribuído aqui pode até reprovar você na entrevista.
Já nos casos do vídeo e do encurtador, ele escolheu o Cassandra quase por padrão. Pela regra dele mesmo, o vídeo não pede: os números cabem em relacional com cache. O encurtador pode pedir, mas pelo volume guardado, não pela vazão.
**A regra vale para todo mundo, inclusive para quem ensina: decida por números.**
E uma opinião dele que vale contrapor: "o Postgres não serve para sistemas distribuídos". Instagram, Notion e Figma rodam Postgres particionado em escala grande.
E um desempate, opinião nossa: quando dois bancos passam nos mesmos números, escolha o mais velho e mais provado, e o que o time já sabe operar. A tecnologia que sobreviveu vinte anos tende a sobreviver mais vinte, e os defeitos dela já estão documentados.

### 6. Com a IA (≈ 30 s)

**TELA:** uma conversa genérica com uma IA. O pedido: "qual banco devo usar para o meu app?". A primeira resposta começa com um nome de banco e ganha um ✗ na cor de alerta. O pedido é reescrito: "responda às quatro perguntas, com as contas e o pico, antes de citar qualquer banco"; a nova resposta mostra um guardanapo, e uma das contas ganha um círculo: "confira esta".
**NARRAÇÃO:**
Se você perguntar à IA qual banco usar, ela tende a responder com um nome, e muitas vezes com o que está na moda. Mude o pedido: mande responder às quatro perguntas, com as contas e o fator de pico, antes de citar qualquer banco. Depois confira duas coisas: a divisão por oitenta e seis mil e quatrocentos, que é onde os números saem dez vezes errados, e se o volume guardado inclui índices e cópias.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: escolha o banco pelo acesso, pela consistência por operação e pelos números com pico. Classifique a configuração, não o produto.
No próximo módulo: como mudar um sistema sem quebrar quem já usa.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um app de agendamento para clínicas: 20 mil agendamentos por dia, pico de 10 vezes a média às 8h, nenhum horário pode ser reservado duas vezes, e cada clínica vê um relatório mensal. Percorra as quatro perguntas e diga onde mora cada dado (valores de exemplo).
2. "O banco X é AP." Por que essa frase, sozinha, é imprecisa?
3. Um sistema recebe 40 escritas por segundo no pico e guarda poucos gigabytes por ano. Um colega propõe um banco distribuído "para escalar". Qual é a sua resposta, com números?

<details><summary>Respostas</summary>

1. Lido por chave e com junções (clínica, médico, paciente, horário). A reserva precisa do dado atual: a garantia de "um horário, uma reserva" mora numa restrição de unicidade no banco, numa transação. Quantos: 20.000 ÷ 86.400 ≈ 0,23 por segundo; no pico, ≈ 2,3 por segundo; cabe com folga num relacional de uma máquina. Quem opera: um serviço gerenciado do banco que o time conhece. O relatório mensal lê uma tabela de resumo ou uma réplica, nunca a decisão de reserva.
2. Porque o comportamento depende da configuração: o mesmo banco pode ler de uma réplica (rápido, talvez desatualizado) ou da maioria (mais consistente, mais lento). Classifica-se a configuração, e a pergunta é se dá para ajustar a consistência por operação.
3. Quarenta escritas por segundo e poucos gigabytes cabem com folga num banco relacional de uma máquina. O banco distribuído traria custo de operação e perda de junções sem nenhum número que o peça.
</details>

---

## Exercício (≈ 30 min, fora do vídeo) · projeto-espinha

**Capacidade nova do seu projeto neste módulo: a decisão de dados registrada, com números, e a busca no degrau certo.**

1. Faça o guardanapo do seu projeto: escritas por segundo, leituras por segundo e volume guardado em três anos, todos com fator de pico. Use valores de exemplo se ainda não tiver tráfego real, e diga de onde veio cada número.
2. Percorra as quatro perguntas da árvore para cada dado principal do projeto. Para cada um, escreva: onde ele mora, que operação precisa dele atual, e se algum número pede outro tipo de banco.
3. Escreva o registro de decisão (o mesmo formato da aula 0.5): "escolhemos X porque estes números; mudaremos quando este número passar de Y".
4. Se o projeto tem busca de texto, suba para o segundo degrau da escada da aula 8.2: coluna gerada, índice e ordenação por relevância.
5. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para revisar o seu registro de decisão e apontar o número mais fraco. Antes de aceitar a crítica, refaça a conta você mesmo.

## Frase-resumo

> **Escolha o banco pelo acesso, pela consistência por operação e pelos números com pico. Classifique a configuração, não o produto.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Padrão de acesso | como o dado é lido e escrito: por chave, com junções, por busca, por agregação |
| Consistência por operação | decidir, para cada operação, se ela precisa do dado mais atual ou se pode ler um pouco atrasado |
| Fator de pico | quantas vezes o pico passa da média; toda estimativa usa o pico |
| Partição de rede | quando parte das máquinas deixa de conseguir falar com a outra parte |
| PACELC | eixo de decisão: na partição, disponibilidade ou consistência; sem partição, latência ou consistência |
| Consistência ajustável | escolher, por consulta, de quantas réplicas ler ou em quantas escrever (ex.: ONE, QUORUM, ALL no Cassandra) |
| Quórum | a maioria das réplicas; com 3 réplicas, o quórum é 2 |
| Metadado | dado sobre o arquivo (nome, dono, tamanho, onde está), guardado no banco; o arquivo vai para o armazenamento de arquivos |
| Registro de decisão | anotação curta da escolha, dos números que a justificam e do número que faria mudar |
| Volume em disco | o dado guardado mais os índices, vezes o número de cópias; é ele que decide o tamanho da máquina ou o particionamento |
