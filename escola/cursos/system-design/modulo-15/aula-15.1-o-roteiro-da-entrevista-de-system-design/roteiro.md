# Aula 15.1 — O roteiro da entrevista de system design

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~11,7 min de narração (≈ 2.045 palavras a ~175 palavras/min; sem teto de tempo, decisão do dono 2026-12-15), mais as pausas de interação; inclui a seção "Aprofundando" (≈ 797 palavras) e a seção "Com a IA" (≈ 330 palavras) |
| Objetivo | Ao final, o aluno segue as etapas: o que este problema testa? → perguntas → estimativa do que pode machucar → entidades → API → um fluxo por requisito → aprofundar → trade-offs; com o desenho ingênuo primeiro, depois os problemas e as correções; estima com números de bolso, divide os 45 minutos entre as etapas e fecha cada trade-off com o número que o faria mudar de ideia. |
| Pré-requisito | Módulos 5 a 14 (o módulo 15 aplica tudo) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V20` [01:31–11:31] (o roteiro aplicado a um caso) · `E1:V15` [04:30–07:30] (estimativa que desclassifica o banco distribuído) e [42:30–43:30] (o "faro" do desafio) · `E1:V27` [11:01–14:32] (perguntar o que falta; a cadeia de estimativas) · `E1:V12` [00:31], [16:01–16:30] (pular etapas; desenho ingênuo e a lista de problemas) · S3 L05 §4 e lacuna G22 (o roteiro de perguntas) · S3 insights I2-73 a I2-77 · decisão #6 e #33 do mapa v2 · revisão 2026-12-05: números de bolso e divisão do tempo como valores típicos nossos |
| Aplicação de referência | qualquer app do catálogo; na aula, o YouTube, o Google Drive e o placar ao vivo como três "faros" diferentes (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: partes A1–A4 (cadeia vazão/armazenamento/banda, conferir números de bolso com `pgbench` e `redis-benchmark`, teste da pergunta que muda o desenho, frase de trade-off em três partes); glossário +3; teste com ponteiros; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 2. O trilho: das perguntas às entidades (≈ 1 min 55 s)

**TELA:** o trilho de etapas aparece no topo, oito estações numa faixa: 0 "o que testa?" · 1 "perguntas" · 2 "estimar o que machuca" · 3 "entidades" · 4 "API" · 5 "um fluxo por requisito" · 6 "aprofundar" · 7 "trade-offs". A estação 0 acende. Embaixo, três cartões lado a lado: "Drive → funcionalidade (enviar e sincronizar)" · "ingressos → contenção (milhões no mesmo assento)" · "encurtador → identificadores e leitura pesada". Depois a estação 1 acende, e uma lista curta de perguntas é escrita à mão: "quantos usuários por dia?", "quantas leituras por escrita?", "tamanho máximo de arquivo?", "por quanto tempo guardar?". A estação 2 acende: um guardanapo com "por dia → por segundo → × pico". Ao lado, um cartão "números de bolso (valores típicos, ordem de grandeza)": "1 dia ≈ 86.400 s ≈ 10⁵ s" · "1 milhão/dia ≈ 12/s" · "banco relacional comum: milhares de escritas simples/s" · "cache em memória: ~100 mil operações/s por máquina". A estação 3 acende: a entidade "vídeo" se parte em duas caixas, "metadado" (vai para o **Banco de dados**) e "bytes do vídeo" (vai para o **Armazenamento de arquivos**).

**NARRAÇÃO:**
O roteiro tem oito estações. A primeira é a que quase ninguém faz: **o que este problema testa?**
Cada caso famoso esconde um desafio principal. O Google Drive testa funcionalidade: enviar arquivos grandes e sincronizar. A venda de ingressos testa contenção: milhões de pessoas no mesmo assento. O encurtador testa identificadores e leitura pesada. Achar esse ponto cedo diz onde gastar os seus quarenta e cinco minutos.
Depois, **as perguntas**. Em entrevista, o requisito costuma vir pronto. Então pergunte só o que falta e que muda o desenho: quantos usuários, quantas leituras para cada escrita, tamanho máximo de arquivo, por quanto tempo guardar. Com um cliente real é diferente: lá você esclarece tudo.
Terceira estação: **estime o que pode te machucar**. Não precisa calcular tudo. Calcule os números que mudam o desenho, de dia para segundo, e sempre multiplicados por um fator de pico.
Para isso, guarde uns **números de bolso**, em ordem de grandeza. Um dia tem oitenta e seis mil e quatrocentos segundos, quase cem mil. Então, um milhão de eventos por dia dá uns doze por segundo. Um banco relacional comum, bem indexado, faz milhares de escritas simples por segundo. Um cache em memória, perto de cem mil operações por segundo numa máquina. Se a sua conta fica bem abaixo disso, o desenho simples serve.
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

### 4. Aprofundar e escolher o banco pelos números (≈ 1 min 15 s)

**TELA:** a estação 6 acende. No quadro, uma lupa sobre uma peça só (o fluxo de envio de vídeo). Depois, dois guardanapos lado a lado: "vídeo: 5.800 leituras/s (valores de exemplo)" e "Drive: 3 milhões de envios/dia ≈ 35 escritas/s". Sob o segundo, a etiqueta "um banco relacional comum resolve". A estação 7 acende: uma balança com "ganho" e "custo", e embaixo dela uma terceira etiqueta: "mudaria se: escritas > alguns milhares/s".

**NARRAÇÃO:**
Sétima estação: **aprofundar**. O entrevistador vai puxar um ou dois pontos. Escolha você, se ele não escolher: o ponto que o problema testa.
E repare em quando o banco aparece: **depois** do padrão de acesso, não antes. Primeiro você sabe quantas escritas, quantas leituras, que consultas. Só então escolhe.
O próprio material em que este módulo se apoia mostra por quê. Em dois casos, o banco distribuído foi escolhido logo de cara. No terceiro, o do Drive, a conta deu três milhões de envios por dia, cerca de **trinta e cinco escritas por segundo**, e a conclusão foi: qualquer banco relacional comum resolve. A regra vale para todo mundo: **decida pelos números**, não pelo nome que você gosta.
Última estação: **trade-offs**. Para cada escolha, diga o que ganha e o que paga. E diga **o número que faria você mudar de ideia**. Por exemplo: fico com um banco relacional comum; se as escritas passarem de alguns milhares por segundo, eu particiono. Essa frase mostra que a decisão tem um limite conhecido, e não é gosto.

### 5. O que você abre mão (≈ 40 s)

**TELA:** o relógio de 45 min dividido em fatias coloridas por estação, com os minutos escritos em cada uma (valores típicos): "o que testa + perguntas 5" · "estimativa 5" · "entidades + API 5" · "fluxos e ingênuo 15" · "aprofundar 10" · "trade-offs 5". Duas estações ficam em cinza, com a etiqueta "só o essencial".

**NARRAÇÃO:**
O roteiro custa tempo. Em quarenta e cinco minutos, você não aprofunda tudo. Vai deixar pontos no raso, de propósito, e dizer que deixou.
Uma divisão que costuma funcionar: uns cinco minutos para o que o problema testa e as perguntas, cinco para a estimativa, cinco para entidades e API, quinze para os fluxos e o desenho ingênuo, dez para aprofundar e cinco para os trade-offs.
E o roteiro é um andaime, não uma prisão. Num caso como o placar, dá para pular a estimativa formal e fazer as contas ao longo do desenho. O que não dá é pular o raciocínio.

### 6. Da prática (≈ 40 s)

**TELA:** três desenhos de casos diferentes (vídeo, arquivos, encurtador) com o mesmo trilho no topo de cada um, idêntico. Depois, o desenho do Drive com um balanceador e réplicas riscados, e a etiqueta "não era isso que o problema testava". Por fim, um balão de fala do candidato: "quer que eu aprofunde o envio ou a sincronização?".

**NARRAÇÃO:**
Quem resolve esses casos em vídeo e em entrevista usa o mesmo roteiro em todos: requisitos, estimativa, entidades, API, fluxos e, por último, escala.
E o conselho mais valioso é sobre o faro. No caso do Drive, o desafio não era escalar: era enviar arquivos grandes e sincronizar pastas. Quem gasta o tempo colocando balanceador e réplicas em tudo esquece o que importa.
Outro hábito de quem passa: pensar em voz alta e combinar o caminho. Uma pergunta como "quer que eu aprofunde o envio ou a sincronização?" transforma a entrevista numa conversa e evita gastar dez minutos no ponto que o entrevistador não queria.

### 7. Aprofundando (≈ 4 min 35 s)

**TELA:** o trilho de etapas no topo, com as estações 2 ("estimar o que machuca") e 7 ("trade-offs") acesas ao mesmo tempo. Embaixo, a etiqueta "Aprofundando: as contas, os números de bolso, as perguntas e a frase de trade-off".

**NARRAÇÃO:**
Até aqui, o básico: as oito estações e a ordem delas. Agora, vamos abrir quatro pontos que fazem a diferença na hora de usar o roteiro de verdade.

#### A1 — A cadeia completa da estimativa: vazão, armazenamento e banda

**TELA:** uma tabela de três linhas aparece, uma por vez:

| Conta | Fórmula | Pergunta que ela responde |
|---|---|---|
| Vazão (QPS) | eventos por dia ÷ 86.400 × fator de pico (2 a 10, aula 5.5 §4) | uma máquina aguenta? precisa de cache? |
| Armazenamento | tamanho de um item × itens por dia × 365 × anos de retenção × cópias | cabe num banco? os bytes vão para o armazenamento de arquivos? |
| Banda | tamanho de uma resposta × QPS de pico × 8 (bytes → bits) | a rede de saída aguenta? precisa de CDN? |

Depois, um guardanapo com o exemplo (valores de exemplo): "app de receitas · 2 milhões de visualizações/dia · página de 500 KB · pico 5×". As contas são escritas linha a linha: "2.000.000 ÷ 86.400 ≈ 23/s · × 5 ≈ 115/s → um servidor comum dá conta" · "500 KB × 115 ≈ 57,5 MB/s · × 8 ≈ 460 Mbps → fatia grande de um link de 1 Gbps → CDN (aula 6.7)". Por fim, um cartão de unidades: "rede: **bits**/s (Mbps, Gbps) · arquivo e disco: **bytes** (MB, GB) · 1 byte = 8 bits".

**NARRAÇÃO:**
Na aula, você viu o primeiro elo da estimativa: de dia para segundo, vezes o pico. Numa entrevista, três contas costumam bastar, e cada uma responde a uma pergunta de desenho diferente.
A primeira é a **vazão**, que a gente mede em QPS, consultas por segundo. Eventos por dia, divididos por oitenta e seis mil e quatrocentos, vezes um fator de pico, que costuma ficar entre dois e dez. Ela responde: uma máquina aguenta? Preciso de cache?
A segunda é o **armazenamento**. Tamanho de um item, vezes itens por dia, vezes trezentos e sessenta e cinco, vezes os anos que você guarda, vezes o número de cópias. Ela responde: cabe num banco, ou os bytes vão para o armazenamento de arquivos?
A terceira é a **banda**, quantos bits por segundo a rede precisa levar. Tamanho de uma resposta, vezes o QPS de pico, vezes oito. Ela responde: a rede de saída aguenta? Preciso de CDN?
Veja um exemplo, com valores inventados. Um app de receitas com dois milhões de visualizações por dia, cada página com quinhentos kilobytes, e pico de cinco vezes.
Vazão: dois milhões divididos por oitenta e seis mil e quatrocentos dá uns vinte e três por segundo. Vezes cinco, uns cento e quinze. Um servidor comum dá conta.
Agora a banda no pico: quinhentos kilobytes vezes cento e quinze dá uns cinquenta e sete megabytes por segundo. Vezes oito, perto de quatrocentos e sessenta megabits por segundo. Isso já é uma fatia grande de um link de um gigabit. Repare: aqui, a conta que pesa é a de banda, não a de vazão. É ela que puxa a CDN.
E por que o vezes oito? Porque rede se mede em **bits** por segundo, e arquivo e disco se medem em **bytes**. Um byte tem oito bits. Esquecer o vezes oito erra a banda em oito vezes.

#### A2 — De onde vêm os números de bolso, e como conferir na sua máquina

**TELA:** o cartão "números de bolso" da §2 volta, agora com um carimbo "ordem de grandeza, não promessa" e quatro etiquetas penduradas: "disco · rede · tamanho da linha · índices". Depois, um terminal com os comandos e um trecho da saída, com a linha que importa destacada:

```
pgbench -i -s 10 meubanco
pgbench -c 10 -j 2 -T 60 meubanco
...
tps = …
```

Ao lado, uma nota: "transação padrão do pgbench = 5 comandos (3 atualizações, 1 leitura, 1 inserção) → não é 'uma escrita simples'". Em seguida, um segundo terminal:

```
redis-benchmark -t set,get -n 100000 -q
SET: … requests per second
GET: … requests per second
```

com a etiqueta "na mesma máquina do Redis, sem rede = melhor caso". No fim, uma régua de ordens de grandeza: "dezenas · milhares · centenas de milhares por segundo" e o balão: "esse número eu confirmaria com um teste de carga (aula 5.4)".

**NARRAÇÃO:**
"Milhares de escritas simples por segundo" e "perto de cem mil operações por segundo" são ordens de grandeza típicas, não promessas. Elas dependem do disco, da rede, do tamanho da linha e dos índices. Antes de defender um número no trabalho, meça.
Dá para medir com duas ferramentas que já vêm com os próprios bancos.
No Postgres, a ferramenta é o **pgbench**. O primeiro comando, com menos i, cria as tabelas de teste. O segundo roda dez clientes durante sessenta segundos. Na saída, olhe a linha que começa com **tps**: transações por segundo.
Cuidado com um detalhe. A transação padrão do pgbench tem cinco comandos: três atualizações, uma leitura e uma inserção. Então ela **não** é uma escrita simples. Esse número serve para comparar máquinas e configurações, não para copiar direto na sua estimativa.
No Redis, a ferramenta é o **redis-benchmark**. O comando da tela imprime uma linha por comando testado, com as requisições por segundo. Se você roda na mesma máquina do Redis, sem rede no meio, esse número é o melhor caso.
Para a entrevista, o que vale levar é a **ordem de grandeza**: dezenas, milhares ou centenas de milhares por segundo. E a frase: "esse número eu confirmaria com um teste de carga".

#### A3 — Como achar as perguntas que mudam o desenho

**TELA:** uma peneira. Em cima, perguntas candidatas caem uma a uma; cada uma passa por um teste escrito na borda da peneira: "se a resposta for A ou B, o meu desenho muda?". Ficam presas, com ✓: "O vídeo pode ter 10 GB? → envio em partes (aula 15.7)" · "Leitura é 100× a escrita? → cache, cópias derivadas (aula 5.6)" · "Por quanto tempo guardar? → conta de armazenamento (A1)". Passa direto, com ✗: "Os usuários podem editar a foto depois? → mais um endpoint". No fim, o quadro com a frase escrita à mão: "vou assumir 10 milhões de usuários por dia".

**NARRAÇÃO:**
Na estação das perguntas, como saber quais valem o tempo? Use um teste rápido para cada pergunta candidata: **se a resposta for A ou B, o meu desenho muda?** Se não muda, não pergunte.
Num app de fotos, "os usuários podem editar a foto depois?" quase não muda o desenho. É mais um endpoint.
"O vídeo pode ter dez gigabytes?" muda. Arquivo grande pede envio em partes, e a aula da plataforma de vídeo aprofunda isso.
"A leitura é cem vezes a escrita?" muda. Puxa cache e cópias derivadas.
"Por quanto tempo guardar?" muda a conta de armazenamento que você acabou de ver.
E se o entrevistador responder "você decide"? Então **decida com um número e escreva no quadro**. Algo como: "vou assumir dez milhões de usuários por dia". Assim a sua estimativa tem base, e o entrevistador pode corrigir se quiser outra coisa.

#### A4 — A frase de trade-off, em três partes

**TELA:** a balança da estação 7 volta. Embaixo, um molde com três lacunas coloridas: "escolho **X** porque **<número>**; pago **<custo>**; mudaria para **Y** se **<número>**". As lacunas se preenchem: "escolho um banco relacional comum porque a conta deu 200 escritas/s no pico; pago o limite de escrita de uma máquina; particiono se as escritas passarem de alguns milhares/s". Ao lado, a linha 9 da rubrica com a nota 3 acesa. Depois, duas versões quebradas: sem o primeiro número, carimbo "gosto"; sem o último, carimbo "sem limite conhecido".

**NARRAÇÃO:**
Por último, a frase de trade-off. Para tirar nota máxima na linha de trade-offs da rubrica, ela tem sempre a mesma forma, em três partes.
"Escolho X porque", e um número. "Pago", e o custo. "Mudaria para Y se", e outro número.
Um exemplo: escolho um banco relacional comum porque a conta deu duzentas escritas por segundo no pico. Pago o limite de escrita de uma máquina. Particiono se as escritas passarem de alguns milhares por segundo.
Sem o primeiro número, a escolha é gosto. Sem o último, ela não tem limite conhecido. Com os dois, o entrevistador vê que você sabe exatamente onde a sua decisão deixa de valer.

### 8. Com a IA (≈ 1 min 55 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code, o exemplo do curso, com a etiqueta "qualquer assistente serve". O pedido, em texto: "Quero treinar entrevista de system design. Seja o entrevistador do caso 'projete o Google Drive'. Não me dê o desenho: responda só ao que eu perguntar. Eu vou seguir as oito estações." A resposta da IA, curta: "Combinado. Pergunte." O aluno pergunta "quantos usuários por dia? tamanho máximo de arquivo? quantos envios por dia?" e a IA responde: "50 milhões · 50 GB · 3 milhões". Ao lado, o cartão "confira", que acende item por item: "ela não te deu o desenho? ✓" · "algum número muda o desenho? 50 GB → envio em partes ✓" · "a conta é sua: 3 milhões ÷ 86.400 ≈ 35 escritas/s → banco relacional comum ✓".

**NARRAÇÃO:**
Agora, a aula inteira feita com uma IA. O exemplo do curso é o Claude Code, mas qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Peça que ela seja o **entrevistador** do caso do Drive e que só responda ao que você perguntar. Assim, quem percorre as estações é você.
Você pergunta o que muda o desenho, e ela responde: cinquenta milhões de usuários por dia, arquivos de até cinquenta gigabytes, três milhões de envios por dia.
Agora confira com a aula. Ela não te deu o desenho pronto? Bom. Algum número muda o desenho? O tamanho máximo muda: arquivo grande pede envio em partes. E a conta é sua: três milhões por dia dá uns trinta e cinco por segundo, bem abaixo de milhares. O banco relacional comum serve.
Se ela escorregar e despejar o desenho final, lembre o combinado: entrevistador não responde ao que você não perguntou.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. O pedido: "Agora troque de papel: seja o candidato no caso do app de receitas (2 milhões de visualizações/dia, página de 500 KB, pico 5×). Faça as contas de vazão, armazenamento e banda, desenhe e feche com uma frase de trade-off." A resposta da IA aparece, e três trechos ganham marca de falha (P14), um por vez: "quadro: fila · banco distribuído · microsserviços · orquestrador de contêineres" (✗ "nenhum número") · "banda: 500 KB × 115/s ≈ 57,5 MB/s → cabe com folga num link de 1 Gbps" (✗ "faltou o × 8: ≈ 460 Mbps") · "escolho um banco distribuído porque é robusto" (✗ "sem número: gosto"). Ao lado, a checklist do aluno: "o que testa?" · "qual número justifica?" · "por dia ou por segundo?" · "GB ou Gb?". No fim, o pedido final: "dê uma nota por estação, com esta rubrica" e a rubrica da aula colada.

**NARRAÇÃO:**
Agora, o aprofundado. Troque os papéis: a IA vira o candidato, com os números do app de receitas da parte A1, e fecha com uma frase de trade-off. Revise com o que você aprendeu. Três erros típicos aparecem nesse nível.
Primeiro: ela pula direto para o desenho final, cheio de peças famosas, sem um número que justifique nenhuma. Pela sua conta da A1, um servidor comum dava conta da vazão.
Segundo: as contas parecem certas e trocam a unidade. Ela escreve cinquenta e sete megabytes por segundo e diz que cabe com folga num link de um gigabit. Faltou o vezes oito: são uns quatrocentos e sessenta megabits, uma fatia grande do link. A outra troca comum é por dia com por segundo. As contas que mudam o desenho, refaça você.
Terceiro: a frase de trade-off sem número, "escolho porque é robusto". Pela parte A4, sem o número, a escolha é gosto.
Por fim, peça que ela dê uma nota por estação, com a rubrica desta aula, e confira se cada nota aponta a linha certa.

### 9. Fechamento (≈ 15 s)

**TELA:** o trilho completo, todas as estações acesas. A frase-resumo aparece embaixo.

**NARRAÇÃO:**
Resumindo: descubra o que o problema testa, pergunte o que falta, estime o que machuca, separe as entidades, defina a API e desenhe o ingênuo primeiro. Depois, corrija um problema por vez.
Na próxima aula, esse roteiro encara o primeiro caso: o encurtador de URL.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Num "projete o Google Drive", um colega gasta vinte minutos com balanceadores e réplicas e não chega ao envio de arquivos grandes. Que estação ele pulou, e o que ela teria mudado? (→ §2, §6)
2. Num app de vídeos, um colega guarda os bytes de cada vídeo numa coluna do banco, ao lado do título. Que separação ele deixou de fazer, e o que dá errado? (→ §2)
3. A sua conta deu 35 escritas por segundo e você escolheu um banco relacional comum. Como você fecha esse trade-off para tirar 3 na rubrica? (→ §4, A4, Rubrica linha 9)

<details><summary>Respostas</summary>

1. "O que este problema testa?" (§2; o caso do Drive no §6). O Drive testa funcionalidade (enviar arquivos grandes e sincronizar), não escala; sabendo disso, o tempo iria para o envio em partes e a sincronização.
2. Metadado × bytes (§2). O metadado (título, dono, tamanho) é pequeno e consultável e mora no banco; os bytes são grandes e moram no armazenamento de arquivos. No banco, eles incham backup e réplicas e fazem cada leitura carregar gigabytes.
3. Com a frase de três partes (§4, A4): dizendo o que ganha (simplicidade, transações, consultas ricas), o que paga (a escrita fica limitada a uma máquina) e o número que faria mudar: se as escritas passarem de alguns milhares por segundo, particionar. Escolher o banco distribuído antes dessa conta seria escolher pelo nome.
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
| Números de bolso | ordens de grandeza que você sabe de cabeça (segundos num dia, vazão típica de um banco e de um cache) para estimar rápido |
| QPS | consultas (requisições) por segundo; a unidade de vazão das estimativas |
| Banda | quantos bits por segundo a rede precisa levar; bytes por resposta × QPS × 8 |
| Tráfego de fundo | requisições que ninguém clicou (sincronização, telas que se atualizam sozinhas, verificações de saúde); entra na conta junto com o pico |
