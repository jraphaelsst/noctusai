# Aula 15.1 — O roteiro da entrevista de system design

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~4,3 min de narração (≈ 749 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno segue as etapas: o que este problema testa? → perguntas → estimativa do que pode machucar → entidades → API → um fluxo por requisito → aprofundar → trade-offs; com o desenho ingênuo primeiro, depois os problemas e as correções. |
| Pré-requisito | Módulos 5 a 14 (o módulo 15 aplica tudo) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `JBivKeZVex0` [01:31–11:31] (o roteiro aplicado a um caso) · `qMPfjCH3qQU` [04:30–07:30] (estimativa que desclassifica o banco distribuído) e [42:30–43:30] (o "faro" do desafio) · `m_anIoKW7Jg` [11:01–14:32] (perguntar o que falta; a cadeia de estimativas) · `GwK9hxNS7l4` [00:31], [16:01–16:30] (pular etapas; desenho ingênuo e a lista de problemas) · S3 L05 §4 e lacuna G22 (o roteiro de perguntas) · S3 insights I2-73 a I2-77 · decisão #6 e #33 do mapa v2 |
| Aplicação de referência | qualquer app do catálogo; na aula, o YouTube, o Google Drive e o placar ao vivo como três "faros" diferentes (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.
> Em todo o módulo 15, o **trilho de etapas** (padrão P15) fica numa faixa no topo do quadro, com a etapa atual acesa.

### 1. Abertura (≈ 25 s)

**TELA:** um quadro em branco com um relógio no canto marcando "45:00" e começando a descer. No centro, só a frase: "Projete o YouTube." O cursor pisca e nada aparece.

**NARRAÇÃO:**
Quarenta e cinco minutos, um quadro em branco e uma frase: "projete o YouTube".
Quem trava nesse momento quase nunca trava por falta de conhecimento. Trava por falta de **ordem**.
Esta aula te dá a ordem. Ela vale para entrevista e vale para o seu trabalho: é o mesmo roteiro que você vai usar em todas as aulas deste módulo.

### 2. O trilho: das perguntas às entidades (≈ 1 min 35 s)

**TELA:** o trilho de etapas aparece no topo, oito estações numa faixa: 0 "o que testa?" · 1 "perguntas" · 2 "estimar o que machuca" · 3 "entidades" · 4 "API" · 5 "um fluxo por requisito" · 6 "aprofundar" · 7 "trade-offs". A estação 0 acende. Embaixo, três cartões lado a lado: "Drive → funcionalidade (enviar e sincronizar)" · "ingressos → contenção (milhões no mesmo assento)" · "encurtador → identificadores e leitura pesada". Depois a estação 1 acende, e uma lista curta de perguntas é escrita à mão: "quantos usuários por dia?", "quantas leituras por escrita?", "tamanho máximo de arquivo?", "por quanto tempo guardar?". A estação 2 acende: um guardanapo com "por dia → por segundo → × pico". A estação 3 acende: a entidade "vídeo" se parte em duas caixas, "metadado" (vai para o **Banco de dados**) e "bytes do vídeo" (vai para o **Armazenamento de arquivos**).

**NARRAÇÃO:**
O roteiro tem oito estações. A primeira é a que quase ninguém faz: **o que este problema testa?**
Cada caso famoso esconde um desafio principal. O Google Drive testa funcionalidade: enviar arquivos grandes e sincronizar. A venda de ingressos testa contenção: milhões de pessoas no mesmo assento. O encurtador testa identificadores e leitura pesada. Achar esse ponto cedo diz onde gastar os seus quarenta e cinco minutos.
Depois, **as perguntas**. Em entrevista, o requisito costuma vir pronto. Então pergunte só o que falta e que muda o desenho: quantos usuários, quantas leituras para cada escrita, tamanho máximo de arquivo, por quanto tempo guardar. Com um cliente real é diferente: lá você esclarece tudo.
Terceira estação: **estime o que pode te machucar**. Não precisa calcular tudo. Calcule os números que mudam o desenho, de dia para segundo, e sempre multiplicados por um fator de pico.
Quarta: **as entidades**. Leia os requisitos e ache os substantivos: usuário, vídeo, arquivo, assento. E separe uma coisa que pega muita gente: o **metadado**, que é título, dono e tamanho, mora no banco. Os **bytes** do vídeo moram no armazenamento de arquivos. São duas entidades, com dois destinos.

### 3. API, fluxos e o desenho ingênuo (≈ 1 min 20 s)

**TELA:** a estação 4 acende: dois cartões de endpoint, `POST /videos` e `GET /watch?v={id}`. A estação 5 acende e o quadro de "arquitetura atual" (padrão P1) começa simples: **Cliente** → **Servidor (API)** → **Banco de dados**. Ao lado, a lista de problemas do desenho ingênuo (padrão P16), numerada, vai sendo escrita: "1. cada requisição recalcula o placar no banco" · "2. 10 milhões de telas perguntando ao mesmo tempo" · "3. um servidor só". Depois, a correção do item 1 entra no quadro: a peça **Cache** aparece entre o Servidor (API) e o Banco de dados, e o item 1 é riscado. O halo de gargalo (padrão P2) pula para o Servidor (API).

**NARRAÇÃO:**
Quinta estação: **a API**. Um endpoint para cada requisito funcional, com o método, o caminho e o que entra e sai. Poucos e claros.
Sexta: **um fluxo por requisito**. Pegue um requisito de cada vez e desenhe o caminho do dado, do cliente até onde ele mora.
E aqui vem o hábito mais útil do módulo: **desenhe primeiro o ingênuo**. Cliente, servidor, banco. Depois, liste os problemas desse desenho, em voz alta, numerados.
No placar ao vivo de uma Copa, o desenho ingênuo recalcula o placar no banco a cada requisição. Problema um: o banco recalcula a mesma coisa milhões de vezes. Problema dois: dez milhões de telas perguntando ao mesmo tempo. Problema três: um servidor só.
Agora corrija um problema por vez. O placar pronto vai para um cache, e o problema um sai da lista. O gargalo pula para a próxima peça, e você segue.
Esse laço, ingênuo, problemas, correção, mostra raciocínio. Jogar o desenho final de uma vez só mostra memória.

### 4. Aprofundar e escolher o banco pelos números (≈ 1 min)

**TELA:** a estação 6 acende. No quadro, uma lupa sobre uma peça só (o fluxo de envio de vídeo). Depois, dois guardanapos lado a lado: "vídeo: 5.800 leituras/s (valores de exemplo)" e "Drive: 3 milhões de envios/dia ≈ 35 escritas/s". Sob o segundo, a etiqueta "um banco relacional comum resolve". A estação 7 acende: uma balança com "ganho" e "custo".

**NARRAÇÃO:**
Sétima estação: **aprofundar**. O entrevistador vai puxar um ou dois pontos. Escolha você, se ele não escolher: o ponto que o problema testa.
E repare em quando o banco aparece: **depois** do padrão de acesso, não antes. Primeiro você sabe quantas escritas, quantas leituras, que consultas. Só então escolhe.
O próprio material em que este módulo se apoia mostra por quê. Em dois casos, o banco distribuído foi escolhido logo de cara. No terceiro, o do Drive, a conta deu três milhões de envios por dia, cerca de **trinta e cinco escritas por segundo**, e a conclusão foi: qualquer banco relacional comum resolve. A regra vale para todo mundo: **decida pelos números**, não pelo nome que você gosta.
Última estação: **trade-offs**. Para cada escolha, diga o que ganha e o que paga.

### 5. O que você abre mão (≈ 25 s)

**TELA:** o relógio de 45 min dividido em fatias coloridas por estação; a fatia "aprofundar" é a maior. Duas estações ficam em cinza, com a etiqueta "só o essencial".

**NARRAÇÃO:**
O roteiro custa tempo. Em quarenta e cinco minutos, você não aprofunda tudo. Vai deixar pontos no raso, de propósito, e dizer que deixou.
E o roteiro é um andaime, não uma prisão. Num caso como o placar, dá para pular a estimativa formal e fazer as contas ao longo do desenho. O que não dá é pular o raciocínio.

### 6. Da prática (≈ 40 s)

**TELA:** três desenhos de casos diferentes (vídeo, arquivos, encurtador) com o mesmo trilho no topo de cada um, idêntico. Depois, o desenho do Drive com um balanceador e réplicas riscados, e a etiqueta "não era isso que o problema testava".

**NARRAÇÃO:**
Quem resolve esses casos em vídeo e em entrevista usa o mesmo roteiro em todos: requisitos, estimativa, entidades, API, fluxos e, por último, escala.
E o conselho mais valioso é sobre o faro. No caso do Drive, o desafio não era escalar: era enviar arquivos grandes e sincronizar pastas. Quem gasta o tempo colocando balanceador e réplicas em tudo esquece o que importa.
Para treinar, use a IA que você usa, no piloto o Claude Code, como entrevistador: peça um caso e que ela só responda às suas perguntas. Depois, peça uma avaliação de cada estação.

### 7. Fechamento (≈ 15 s)

**TELA:** o trilho completo, todas as estações acesas. A frase-resumo aparece embaixo.

**NARRAÇÃO:**
Resumindo: descubra o que o problema testa, pergunte o que falta, estime o que machuca, separe as entidades, defina a API e desenhe o ingênuo primeiro. Depois, corrija um problema por vez.
Na próxima aula, esse roteiro encara o primeiro caso: o encurtador de URL.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que a primeira estação é "o que este problema testa?", antes mesmo das perguntas?
2. Num app de vídeos, por que "vídeo" vira duas entidades diferentes?
3. Um colega escolhe o banco de dados antes de calcular quantas escritas por segundo o sistema terá. Qual o risco?

<details><summary>Respostas</summary>

1. Porque cada caso tem um desafio principal (funcionalidade, contenção, identificadores). Saber qual é diz onde gastar o tempo, e evita escalar o que não precisava.
2. Porque o metadado (título, dono, tamanho) é texto pequeno e consultável, e mora no banco; os bytes do vídeo são grandes e moram no armazenamento de arquivos.
3. Escolher pelo nome, não pela carga: pode trazer um banco distribuído e caro para uma carga de dezenas de escritas por segundo, que um banco comum resolveria.
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha um app do catálogo (ou o seu projeto-espinha) e escreva o que ele **testa**, em uma frase.
2. Escreva as quatro perguntas que mais mudariam o desenho, e invente respostas com números (marque "valores de exemplo").
3. Faça a estimativa só do que pode machucar, com fator de pico.
4. Separe as entidades (metadado × bytes, se houver) e escreva dois endpoints.
5. Desenhe o ingênuo, liste três problemas e corrija um.
6. Peça à IA que você usa para fazer o papel de entrevistador e avaliar cada estação. Se ela discordar de você, explique com as suas palavras por que você manteria ou mudaria a decisão. Use a rubrica abaixo para dar a nota.

## Rubrica da entrevista (artefato de fechamento; é a rubrica da prova do Nível 3)

Uma linha por etapa do roteiro. Cada etapa vale de 0 a 3. A mesma rubrica corrige a prova do Nível 3 (entrevista de system design simulada) e serve ao aluno para se autoavaliar neste exercício e no projeto final (16.2).

| Etapa | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| 1. O que este problema testa | não diz | diz um tema genérico ("escala") | nomeia o que machuca, sem ligar ao requisito | nomeia o que machuca e liga a um requisito |
| 2. Perguntas | não pergunta; começa desenhando | pergunta, mas nada muda o desenho | pergunta o que muda o desenho | pergunta o que muda o desenho e registra as respostas com números |
| 3. Estimativa do que pode machucar | sem conta | conta de tudo, sem foco | conta do que machuca, sem pico | conta do que machuca, com fator de pico e a conclusão que ela muda |
| 4. Entidades | não separa | lista tabelas soltas | separa as entidades | separa as entidades e o metadado dos bytes, quando houver |
| 5. API | sem endpoints | endpoints sem método ou status | endpoints com método e status | endpoints com método, status, paginação e idempotência onde precisa |
| 6. Um fluxo por requisito | sem fluxo | um fluxo para tudo | um fluxo por requisito | um fluxo por requisito, com o caminho da leitura e o da escrita |
| 7. Desenho ingênuo, problemas e correções | pula para o desenho final | desenho ingênuo sem lista de problemas | lista os problemas e corrige alguns | corrige um problema por vez, cada correção com o problema que resolve |
| 8. Aprofundar | não aprofunda | aprofunda uma peça qualquer | aprofunda a peça que machuca | aprofunda a peça que machuca e escolhe o banco depois do padrão de acesso |
| 9. Trade-offs | não diz o que paga | diz que "tem custo" | nomeia o que ganha e o que paga | nomeia o que ganha, o que paga e o número que faria mudar a decisão |

**Critério transversal: justificado com um número.** Vale para todas as etapas: uma decisão sem número (carga, latência, custo, volume) não passa de 2 na etapa em que aparece.

Para passar na prova do Nível 3: nenhuma etapa com 0 e pelo menos 18 dos 27 pontos.

## Frase-resumo

> **Descubra o que o problema testa, estime o que machuca, desenhe o ingênuo primeiro e corrija um problema por vez.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Roteiro da entrevista | a ordem das etapas para projetar um sistema: o que testa, perguntas, estimativa, entidades, API, fluxos, aprofundar, trade-offs |
| "O que este problema testa?" | o desafio principal escondido no caso (funcionalidade, contenção, leitura pesada, tempo real) |
| Entidade | uma coisa do domínio que o sistema guarda (usuário, vídeo, assento) |
| Metadado | a informação sobre um arquivo (título, dono, tamanho), guardada no banco |
| Blob | os bytes brutos de um arquivo, guardados no armazenamento de arquivos |
| Desenho ingênuo | a versão mais simples que atende os requisitos, desenhada antes de qualquer otimização |
| Fator de pico | quantas vezes o pico passa da média; toda estimativa leva um |
