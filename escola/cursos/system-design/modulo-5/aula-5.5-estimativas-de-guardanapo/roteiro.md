# Aula 5.5 — Estimativas de guardanapo

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Requisitos e estimativas: decidir com números |
| Duração-alvo | ~5,0 min de narração (≈ 879 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno estima requisições por segundo, armazenamento e banda com contas simples, sempre com **fator de pico** e **tráfego de fundo**, e separa estimativa de capacidade (confiável em 10×) de estimativa de prazo. (Objetivo novo, G10.) |
| Pré-requisito | Aulas 5.1 a 5.4 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V27` [09:32–10:30] (proporção 10:1), [12:01–14:32] (a estimativa completa do encurtador: 100 milhões por dia, 10:1, 10 anos, 100 bytes) e [17:00–20:01] (tamanho do código, 62⁷) · E1, vídeo `E1:V15` [05:01–06:32] (3 milhões de uploads por dia ≈ 35 escritas/s; "qualquer banco mediano resolve") · E1, vídeo `E1:V20` [04:01–05:00] (visualizações por dia; armazenamento pelo tamanho máximo do upload) · E1, vídeo `E1:V34` [03:30–09:30] (estimativa de prazo é probabilidade; falácia do planejamento), como contraste · caixa de ferramentas do estudo do especialista, itens 15 (tráfego de fundo: pollers, tarefas agendadas, webhooks, atualização automática do front) e 34 (prazo em P50/P90) · S3 L05 §4 (estimativa a partir do tamanho máximo de arquivo; I2-74) · DDIA cap. 1 (média × extremos) · contas nossas: tráfego de fundo do armazenamento de arquivos (10 milhões de agentes ÷ 30 s ≈ 333 mil req/s); visualizações por segundo (500 milhões ÷ 86.400 ≈ 5,8 mil/s); banda como hipótese (≈ 1,7 milhão de espectadores simultâneos supondo 5 min por visualização × 3 Mbps ≈ 5 Tbps) |
| Aplicação de referência | encurtador de URL (caso de entrevista, como o Bitly; estimativa completa) · YouTube (armazenamento e banda, real) · armazenamento de arquivos na nuvem (real, como o Google Drive; tráfego de fundo) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 15 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): correção de redação ("três vezes acima da média" → "três vezes a média"); tráfego de fundo do próprio front-end (painel que se atualiza sozinho), tarefas agendadas e webhooks; prazo em P50 e P90; bloco novo "Com a IA" (bits × bytes); teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas; "Para aprofundar" A1–A5 (unidades e atalhos; concorrência e banda pela lei de Little; cópias, índices e crescimento no volume; onde achar o tráfego de fundo num sistema que existe; como montar P50/P90); ponteiros no teste; narração sem mudança |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um guardanapo de papel sobre a mesa. Uma caneta escreve "100.000.000 por dia" e para. Rótulo em cima: "um banco só ou vários?".

**NARRAÇÃO:**
Você ainda não tem sistema, nem medição. Mas precisa decidir: um banco aguenta, ou vão ser vários?
Para isso não é preciso precisão. É preciso a **ordem de grandeza** certa, e ela cabe num guardanapo.

### 2. O método do guardanapo (≈ 1 min 5 s)

**TELA:** o guardanapo ganha uma linha de etapas, da esquerda para a direita: **por dia → por segundo → × leitura → × retenção → × pico**. Embaixo, dois atalhos escritos à mão: "1 dia = 86.400 s ≈ 100.000 s" e "1.000.000 por dia ≈ 12 por segundo".

**NARRAÇÃO:**
A estimativa de guardanapo segue uma linha de etapas.
Começa com um número **por dia**, que é como os requisitos costumam vir.
Depois vira **por segundo**. Um dia tem oitenta e seis mil e quatrocentos segundos, quase cem mil. Um atalho que ajuda: um milhão por dia dá umas doze por segundo.
Depois multiplica pela **proporção de leitura**: se para cada escrita há dez leituras, multiplica por dez.
Depois multiplica pela **retenção**, para saber o volume guardado: quanto cada item ocupa, vezes quantos itens, vezes por quanto tempo eles ficam.
E por último, o passo que mais se esquece: o **pico**.

### 3. Exemplo: o encurtador de URL (≈ 1 min 10 s)

**TELA:** o guardanapo preenchido linha por linha (enunciado de entrevista):
- "100.000.000 links novos por dia ÷ 86.400 ≈ 1.160 escritas/s";
- "× 10 leituras para cada escrita ≈ 11.600 leituras/s";
- "100.000.000 × 365 × 10 anos = 365.000.000.000 links";
- "× 100 bytes ≈ 36,5 TB";
- "código: 62⁶ ≈ 57 bilhões (pouco) · 62⁷ ≈ 3,5 trilhões (cabe) → 7 caracteres".

**NARRAÇÃO:**
Um caso clássico de entrevista: o encurtador de URL. O enunciado diz: cem milhões de links novos por dia, dez leituras para cada escrita, cada link guardado por dez anos, ocupando uns cem bytes.
Por segundo: cem milhões divididos por oitenta e seis mil e quatrocentos dão umas **mil cento e sessenta escritas por segundo**. Vezes dez, umas **onze mil e seiscentas leituras por segundo**.
Em dez anos: cem milhões vezes trezentos e sessenta e cinco vezes dez dão **trezentos e sessenta e cinco bilhões de links**. Vezes cem bytes, uns **trinta e seis terabytes e meio**.
E a mesma conta decide o tamanho do código curto. Com letras e números, são sessenta e dois símbolos. Seis caracteres dão uns cinquenta e sete bilhões de combinações, pouco. Sete dão três trilhões e meio. Sete caracteres bastam.

### 4. Os dois números que faltam: pico e fundo (≈ 1 min 45 s)

**TELA:** um gráfico de um dia: a média é uma linha reta; o tráfego real é uma onda com um pico à noite de três vezes a média. Rótulo: "fator de pico: 2× a 10×". O número de leituras do encurtador muda para "≈ 35.000/s no pico" (fator 3, valor de exemplo). Depois, o caso do armazenamento de arquivos: "3.000.000 de uploads por dia ≈ 35 escritas/s" aparece pequeno; ao lado, entram muitos computadores com uma peça **Cliente** cada, todos perguntando "mudou algo?" a cada 30 s, e a conta "10.000.000 ÷ 30 s ≈ 333.000 req/s" cresce até cobrir a primeira. Por fim, um painel de navegador aberto em muitas abas, cada uma com quatro setas que se repetem num relógio de 10 s: "20.000 abas × 4 chamadas ÷ 10 s = 8.000 req/s, com zero cliques"; ao lado, etiquetas menores: "tarefas agendadas", "webhooks", "verificações de saúde" (valores de exemplo).

**NARRAÇÃO:**
A conta por dia dá a **média**. Só que o tráfego não é plano: tem horário de pico, dia de promoção, um link que viraliza. Por isso todo número leva um **fator de pico**, normalmente entre duas e dez vezes a média. Com fator três, o encurtador precisa de umas trinta e cinco mil leituras por segundo, não onze mil.
O segundo número esquecido é o **tráfego de fundo**: requisições que ninguém clicou. Pense num serviço de armazenamento de arquivos. Três milhões de uploads por dia são só umas trinta e cinco escritas por segundo. Parece pouco. Mas o programa de sincronização, instalado em dez milhões de computadores, pergunta ao servidor "mudou algo?" a cada trinta segundos. Isso dá uns **trezentos e trinta mil pedidos por segundo**, muito mais que os uploads.
O mesmo acontece no seu próprio front-end. Uma tela de painel que se atualiza sozinha a cada dez segundos, com quatro chamadas, aberta em vinte mil abas, gera oito mil requisições por segundo sem nenhum clique. Some também tarefas agendadas, avisos que outros sistemas mandam para você, os chamados webhooks, e verificações de saúde.
E um terceiro cuidado: estime pela **média, não pelo teto**. Se cada vídeo pode ter até duzentos e cinquenta e seis gigas, multiplicar um milhão de uploads pelo tamanho máximo dá um teto de pior caso, não uma estimativa.

### 5. Capacidade não é prazo (≈ 1 min 5 s)

**TELA:** dois guardanapos lado a lado. O da esquerda, "estimativa de **capacidade**": "365 bilhões de links → vários bancos" e o selo "certa dentro de 10×". O da direita, "estimativa de **prazo**": "a tarefa leva 2 dias?", e o número se abre numa faixa "P50: 3 dias · P90: 6 dias", com uma curva de probabilidade de cauda longa à direita (valores de exemplo).

**NARRAÇÃO:**
A mesma palavra, estimativa, serve para duas coisas muito diferentes.
A **estimativa de capacidade** conta coisas contáveis: pessoas, cliques, bytes. Ela só precisa acertar a ordem de grandeza, dentro de dez vezes, porque a pergunta é qual **tipo** de solução usar.
A **estimativa de prazo**, quanto tempo uma tarefa leva, é outra coisa. Ela é uma probabilidade, e a mente tende a imaginar o caminho sem problemas. Por isso prazo se dá em faixa, depois de abrir o código e de comparar com tarefas parecidas que já foram feitas. Uma forma útil: **P50 e P90**. O P50 é o prazo que você bate metade das vezes; o P90, o que você bate nove de cada dez. Se o P90 é o dobro do P50, a faixa está dizendo que há incógnitas, e vale nomeá-las.

### 6. O que você abre mão e da prática (≈ 1 min)

**TELA:** o guardanapo do armazenamento de arquivos, com "35 escritas/s" circulado. Uma peça **Banco de dados** sozinha recebe um ✓. Ao lado, um cilindro cheio de partições, desenhado com as peças **partição**, fica cinza com o rótulo "não precisa". Depois, uma janela de conversa genérica: "Refaça esta estimativa e me diga onde ela pode errar em 10×."

**NARRAÇÃO:**
O que você abre mão: precisão. O guardanapo escolhe a classe da solução. O número exato vem depois, do teste de carga da aula anterior.
E um conselho de quem faz isso em entrevista e no trabalho: **deixe a conta escolher, não o reflexo**. No caso do armazenamento de arquivos, trinta e cinco escritas por segundo cabem em qualquer banco mediano; sair escolhendo um banco distribuído ali é exagero. Já no encurtador, o que pede dividir o banco não é a vazão, é o volume: trezentos e sessenta e cinco bilhões de linhas e dezenas de terabytes, antes de contar as cópias.
Para treinar, faça a conta você mesmo e depois peça à IA que você usa para refazê-la e apontar onde ela pode errar. Quando os números de vocês divergirem, a divergência ensina.

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "refaça esta estimativa passo a passo, com as unidades escritas em cada linha". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "média sem fator de pico, e sem tráfego de fundo? ✗" e "megabits por segundo somados com megabytes? ✗ (1 byte = 8 bits)".

**NARRAÇÃO:**
Com a IA, peça a estimativa passo a passo, com a unidade escrita em cada linha. Unidade escrita é erro que aparece.
E confira dois erros comuns. Parar na média, sem fator de pico e sem tráfego de fundo. E misturar bits com bytes: banda de rede costuma vir em megabits por segundo, e arquivo, em megabytes. Um byte tem oito bits; o erro muda a conta oito vezes.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: por dia, por segundo, vezes leitura, vezes retenção, vezes pico. E não esqueça o tráfego de fundo. Capacidade se estima pela ordem de grandeza; prazo se estima em faixa.
Na próxima aula: o que fazer quando a leitura pesa muito mais que a escrita.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um app recebe 50 milhões de pedidos por dia. Quantos por segundo em média, mais ou menos? E no pico, com fator 4? *(→ §2, §4)*
2. A sua loja tem um painel de pedidos que se atualiza sozinho a cada 15 segundos, com 4 chamadas, e fica aberto em 20.000 abas no dia da promoção. Quantas requisições por segundo isso gera sem nenhum clique, e como se chama esse tipo de carga? *(→ §4)*
3. A sua estimativa diz 2.000 leituras por segundo; a medição depois mostra 4.500. A estimativa falhou? E por que, quando alguém pede o prazo de uma tarefa, a resposta deve vir em faixa (P50 e P90)? *(→ §5, A5)*

<details><summary>Respostas</summary>

1. Uns 580 por segundo (50 milhões ÷ 86.400); no pico, uns 2.300 por segundo (§2, §4).
2. Umas 5.300 por segundo (20.000 × 4 ÷ 15). É **tráfego de fundo**: requisições que nenhuma pessoa clicou, mas que o sistema recebe mesmo assim, como a sincronização perguntando "mudou algo?", tarefas agendadas, webhooks, robôs e verificações de saúde (§4).
3. Não falhou, se a classe de solução continua a mesma: a estimativa de capacidade só precisa acertar a ordem de grandeza, e conta coisas contáveis. O prazo é uma probabilidade afetada por incertezas e pelo otimismo de quem estima; o P50 e o P90 dizem isso com honestidade, e a distância entre eles mostra o tamanho das incógnitas (§5, A5).
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

Estimativa de guardanapo de um YouTube simplificado (valores de exemplo do enunciado):
100 milhões de pessoas por dia, 5 vídeos assistidos por pessoa, 1 milhão de uploads por dia, upload **médio** de 500 MB (o máximo é 256 GB).

1. Visualizações por segundo, em média e no pico (escolha e justifique o fator).
2. Armazenamento novo por dia, pela média. Compare com o teto (1 milhão × 256 GB): quantas vezes maior é o teto?
3. Banda: suponha que cada visualização dura 5 minutos em média, a 3 Mbps. Quantas pessoas assistem ao mesmo tempo, e quantos bits por segundo saem? (Dica: visualizações por dia × minutos ÷ 1.440 minutos do dia; a conta está explicada no A2.)
4. Tráfego de fundo: liste duas fontes de requisições que ninguém clica nesse sistema.
5. Peça à IA que você usa para refazer as contas. Onde vocês divergem, quem errou e por quê?

Respostas de referência: ~5.800 visualizações/s em média; 500 TB/dia pela média contra 256 PB/dia de teto (~500× maior); ~1,7 milhão de pessoas ao mesmo tempo e ~5 Tbps (por isso o vídeo sai de uma CDN, assunto do módulo 6).

## Frase-resumo

> **Por dia → por segundo → × leitura → × retenção → × pico, e some o tráfego de fundo. Capacidade se estima pela ordem de grandeza; prazo, em faixa.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Estimativa de guardanapo | conta rápida que acerta a ordem de grandeza para escolher o tipo de solução |
| Ordem de grandeza | o tamanho do número em potências de dez: dezenas, milhares, milhões |
| Fator de pico | quantas vezes o pico passa da média (normalmente de 2× a 10×) |
| Tráfego de fundo | requisições que ninguém clicou: sincronização, telas que se atualizam sozinhas, tarefas agendadas, webhooks, robôs, verificações de saúde |
| Retenção | por quanto tempo o dado fica guardado |
| Teto de pior caso | a conta com o valor máximo permitido; limita, mas não estima |
| Estimativa de capacidade | estimar carga e volume (contáveis), certa dentro de 10× |
| Estimativa de prazo | estimar quanto tempo uma tarefa leva: uma probabilidade, dada em faixa |
| P50 / P90 | o prazo que se cumpre metade das vezes / nove de cada dez; a distância entre os dois mostra as incógnitas |
| Webhook | aviso que outro sistema manda para o seu, por conta própria; também é tráfego de fundo |
| Falácia do planejamento | a tendência de imaginar a tarefa sem imprevistos e estimar prazo curto demais |
| Fator de replicação | quantas cópias de cada dado o sistema guarda (ex.: 3); multiplica o volume |
| Bit / byte | a menor unidade de informação / um grupo de 8 bits; rede em bits por segundo, arquivo em bytes |

## Para aprofundar (leitura, fora do vídeo)

### A1 — Unidades e atalhos que cabem no guardanapo

O guardanapo só funciona se você não se perder nas unidades. Quatro atalhos resolvem quase tudo:

- **Tempo.** Um dia tem 86.400 segundos; arredonde para 100.000 (10⁵) quando só a ordem de grandeza importa. O erro é de uns 15%, irrelevante para uma estimativa que pode errar em 10×. Um mês tem uns 2,6 milhões de segundos; um ano, uns 31,5 milhões.
- **Prefixos.** Na conta de guardanapo, cada prefixo é mil vezes o anterior: 1 KB = 1.000 bytes, 1 MB = 1.000 KB, 1 GB = 1.000 MB, 1 TB = 1.000 GB, 1 PB = 1.000 TB. (Sistemas operacionais às vezes contam de 1.024 em 1.024 e escrevem KiB, MiB, GiB; a diferença é de poucos por cento e não muda a decisão.)
- **Bits e bytes.** Um byte tem 8 bits. Velocidade de rede vem em **bits** por segundo (Mbps, Gbps, com "b" minúsculo); tamanho de arquivo vem em **bytes** (MB, GB, com "B" maiúsculo). Para passar de Mbps a MB/s, divida por 8: uma conexão de 100 Mbps carrega até ~12,5 MB por segundo.
- **Escreva a unidade em cada linha.** "1.160" não diz nada; "1.160 escritas/s" diz. Quando as unidades de uma linha não fecham (por exemplo, você somou "por dia" com "por segundo"), a conta está errada antes de qualquer número.

Exemplo: 20 milhões de fotos por dia, 2 MB cada. Por segundo: 20.000.000 ÷ 100.000 ≈ 200 fotos/s. Volume por dia: 20.000.000 × 2 MB = 40.000.000 MB = 40 TB por dia.

### A2 — Quantos ao mesmo tempo, e quanta banda

Duas perguntas aparecem em quase todo sistema de mídia ou de conexão aberta: quantas pessoas estão usando **ao mesmo tempo**, e quantos bits saem por segundo.

A primeira é a lei de Little da aula 5.4: **em andamento = chegadas por unidade de tempo × quanto tempo cada uma dura**. Só que aqui o "em andamento" é gente assistindo, e as unidades precisam ser as mesmas. Se você tem visualizações **por dia**, use a duração **em dias**, ou, o que dá no mesmo, multiplique pelos minutos de cada visualização e divida pelos 1.440 minutos do dia.

Exemplo: 72 milhões de músicas tocadas por dia, cada uma com 3 minutos. Ao mesmo tempo: 72.000.000 × 3 ÷ 1.440 = 150.000 pessoas ouvindo, em média.

A segunda é multiplicação: **banda = pessoas ao mesmo tempo × taxa de cada uma**. Se cada música sai a 160 kbps (quilobits por segundo): 150.000 × 160.000 bits/s = 24.000.000.000 bits/s = 24 Gbps em média. E, como tudo no guardanapo, o pico leva o fator de pico (§4).

Cuidado: essa é a média do dia. Se metade das pessoas ouve nas mesmas 4 horas, o "ao mesmo tempo" dessas horas é bem maior que a média.

### A3 — O que a conta de volume ainda não contou

A conta "itens × tamanho × tempo" (§2, §3) dá o volume **de dados úteis**. O disco que você compra é maior, por três motivos:

1. **Cópias.** Bancos e serviços de armazenamento guardam o mesmo dado em mais de um lugar para não perder nada se uma máquina quebrar. Se o sistema guarda 3 cópias (um **fator de replicação** de 3, valor comum, mas confirme o do seu banco), os 36,5 TB do encurtador viram uns 110 TB. Backup é mais uma cópia, à parte.
2. **Índices e sobras.** Índices (a estrutura que acha uma linha sem ler a tabela toda, aula 3.4) e o espaço interno do próprio banco ocupam mais. Na dúvida, some uma margem e escreva que é suposição.
3. **Crescimento.** "100 milhões por dia, durante 10 anos" supõe que o ritmo não muda. Se o uso cresce todo ano, o volume do décimo ano é maior que o do primeiro. Escreva a suposição de crescimento (pergunta 8 da prancheta da aula 5.1).

Nada disso muda a ordem de grandeza do encurtador (dezenas a centenas de terabytes, mais do que cabe com folga num banco só), mas muda a fatura (aula 5.7).

### A4 — Onde achar o tráfego de fundo num sistema que já existe

No guardanapo você **imagina** o tráfego de fundo. Num sistema que já está no ar, dá para **encontrá-lo**:

1. **No navegador.** Abra a página que fica aberta o dia todo (um painel, uma caixa de entrada), aperte F12 para abrir as ferramentas do desenvolvedor, vá à aba **Rede** (Network) e não clique em nada por um minuto. Cada linha que aparece sozinha é tráfego de fundo. Conte quantas chamadas aparecem por minuto e multiplique pelo número de abas abertas ao mesmo tempo.
2. **No log de acesso do servidor.** O log tem uma linha por requisição, com a rota (o endereço chamado) e o horário. Agrupe por rota e veja quais rotas recebem pedidos num ritmo constante, inclusive de madrugada: quase sempre são sincronização, verificação de saúde ou robôs.
3. **Na lista de tarefas agendadas.** Toda tarefa que roda "a cada X minutos" (num cron ou num agendador do seu provedor) é carga que ninguém clicou. Anote a frequência e quanto trabalho cada execução faz.
4. **No painel dos fornecedores.** Serviços que mandam webhooks para você (pagamento, mensagens) costumam mostrar quantos avisos enviaram. Esse número entra na conta.

### A5 — Como montar um prazo em P50 e P90

Prazo é probabilidade (§5). Três passos dão uma faixa honesta:

1. **Abra o código e quebre a tarefa** em partes pequenas o bastante para você já ter feito algo parecido.
2. **Compare com o passado.** Quanto tempo tarefas parecidas levaram de verdade (não quanto você achou que levariam)? Esse histórico vale mais que a intuição.
3. **Dê dois números.** O P50: o prazo que você cumpre metade das vezes. O P90: o que você cumpre nove de cada dez. Ao lado, escreva as incógnitas que separam um do outro ("não sei se a API do fornecedor aceita lote").

Por que não um número só: a mente imagina o caminho sem imprevistos. Os psicólogos Daniel Kahneman e Amos Tversky chamaram isso de **falácia do planejamento** (1979). Um caso clássico é a Ópera de Sydney: prevista para ficar pronta em 1963 por uns 7 milhões de dólares australianos, foi inaugurada em 1973, custando uns 102 milhões.

A diferença com a capacidade: na capacidade, o número que você estima existe e pode ser contado (pessoas, bytes); errar dentro de 10× não muda a classe da solução. No prazo, o próprio trabalho ainda vai revelar o que você não sabe; por isso a faixa.
