# Aula 5.5 — Estimativas de guardanapo

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Requisitos e estimativas: decidir com números |
| Duração-alvo | ~12,2 min de narração (≈ 2127 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação |
| Objetivo | Ao final, o aluno estima requisições por segundo, armazenamento e banda com contas simples, sempre com **fator de pico** e **tráfego de fundo**, e separa estimativa de capacidade (confiável em 10×) de estimativa de prazo. (Objetivo novo, G10.) |
| Pré-requisito | Aulas 5.1 a 5.4 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V27` [09:32–10:30] (proporção 10:1), [12:01–14:32] (a estimativa completa do encurtador: 100 milhões por dia, 10:1, 10 anos, 100 bytes) e [17:00–20:01] (tamanho do código, 62⁷) · E1, vídeo `E1:V15` [05:01–06:32] (3 milhões de uploads por dia ≈ 35 escritas/s; "qualquer banco mediano resolve") · E1, vídeo `E1:V20` [04:01–05:00] (visualizações por dia; armazenamento pelo tamanho máximo do upload) · E1, vídeo `E1:V34` [03:30–09:30] (estimativa de prazo é probabilidade; falácia do planejamento), como contraste · caixa de ferramentas do estudo do especialista, itens 15 (tráfego de fundo: pollers, tarefas agendadas, webhooks, atualização automática do front) e 34 (prazo em P50/P90) · S3 L05 §4 (estimativa a partir do tamanho máximo de arquivo; I2-74) · DDIA cap. 1 (média × extremos) · contas nossas: tráfego de fundo do armazenamento de arquivos (10 milhões de agentes ÷ 30 s ≈ 333 mil req/s); visualizações por segundo (500 milhões ÷ 86.400 ≈ 5,8 mil/s); banda como hipótese (≈ 1,7 milhão de espectadores simultâneos supondo 5 min por visualização × 3 Mbps ≈ 5 Tbps) |
| Aplicação de referência | encurtador de URL (caso de entrevista, como o Bitly; estimativa completa) · YouTube (armazenamento e banda, real) · armazenamento de arquivos na nuvem (real, como o Google Drive; tráfego de fundo) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 16 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): correção de redação ("três vezes acima da média" → "três vezes a média"); tráfego de fundo do próprio front-end (painel que se atualiza sozinho), tarefas agendadas e webhooks; prazo em P50 e P90; bloco novo "Com a IA" (bits × bytes); teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas; "Para aprofundar" A1–A5 (unidades e atalhos; concorrência e banda pela lei de Little; cópias, índices e crescimento no volume; onde achar o tráfego de fundo num sistema que existe; como montar P50/P90); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |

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

### 7. Aprofundando (≈ 6 min 20 s)

**TELA:** o guardanapo do §2 encolhe para o canto. Entra o título "Aprofundando" e cinco rótulos: A1, A2, A3, A4, A5.

**NARRAÇÃO:**
Até aqui, o básico: o método do guardanapo, o pico, o tráfego de fundo, e por que capacidade não é prazo. Agora, cinco coisas: os atalhos de unidade, a conta de quantos ao mesmo tempo e de banda, o que a conta de volume ainda não contou, onde achar o tráfego de fundo num sistema que já existe, e como montar um prazo honesto.

#### A1 — Unidades e atalhos que cabem no guardanapo

**TELA:** quatro cartões de atalho:
- **Tempo:** 1 dia = 86.400 s ≈ 100.000 (10⁵), erro de ~15% · 1 mês ≈ 2,6 milhões de s · 1 ano ≈ 31,5 milhões de s
- **Prefixos:** 1 KB = 1.000 bytes · 1 MB = 1.000 KB · 1 GB = 1.000 MB · 1 TB = 1.000 GB · 1 PB = 1.000 TB (KiB, MiB, GiB contam de 1.024 em 1.024; diferença de poucos por cento)
- **Bits e bytes:** 1 byte = 8 bits · Mbps, Gbps (b minúsculo) = bits · MB, GB (B maiúsculo) = bytes · 100 Mbps ÷ 8 ≈ 12,5 MB/s
- **Unidade em cada linha:** "1.160" ✗ · "1.160 escritas/s" ✓
Embaixo, o exemplo: "20 milhões de fotos/dia × 2 MB → 20.000.000 ÷ 100.000 ≈ 200 fotos/s · 20.000.000 × 2 MB = 40 TB por dia".

**NARRAÇÃO:**
O guardanapo só funciona se você não se perder nas unidades. Quatro atalhos resolvem quase tudo.
**Tempo.** Um dia tem oitenta e seis mil e quatrocentos segundos. Quando só a ordem de grandeza importa, arredonde para cem mil. O erro é de uns quinze por cento, irrelevante numa estimativa que pode errar em dez vezes. Um mês tem uns dois milhões e seiscentos mil segundos; um ano, uns trinta e um milhões e meio.
**Prefixos.** No guardanapo, cada prefixo é mil vezes o anterior: quilo, mega, giga, tera, peta. Os sistemas operacionais às vezes contam de mil e vinte e quatro em mil e vinte e quatro. A diferença é de poucos por cento e não muda a decisão.
**Bits e bytes.** Um byte tem oito bits. Velocidade de rede vem em bits por segundo, com "b" minúsculo; tamanho de arquivo vem em bytes, com "B" maiúsculo. Para passar de megabits para megabytes por segundo, divida por oito. Uma conexão de cem megabits carrega uns doze megabytes e meio por segundo.
E **escreva a unidade em cada linha**. "Mil cento e sessenta" não diz nada. "Mil cento e sessenta escritas por segundo" diz. Quando as unidades de uma linha não fecham, por exemplo, você somou "por dia" com "por segundo", a conta está errada antes de qualquer número.
Um exemplo: vinte milhões de fotos por dia, de dois megabytes cada. Por segundo, vinte milhões dividido por cem mil: umas duzentas fotos por segundo. Volume: vinte milhões vezes dois megabytes, quarenta terabytes por dia.

#### A2 — Quantos ao mesmo tempo, e quanta banda

**TELA:** duas contas, uma embaixo da outra:
- "ao mesmo tempo = chegadas × duração (mesma unidade)" → 72.000.000 músicas/dia × 3 min ÷ 1.440 min/dia = **150.000 pessoas ouvindo**, em média
- "banda = pessoas ao mesmo tempo × taxa de cada uma" → 150.000 × 160 kbps = 24.000.000.000 bits/s = **24 Gbps**, em média
Depois, um gráfico do dia: metade das pessoas concentrada em 4 horas; a faixa dessas horas sobe bem acima da linha da média, com a etiqueta "× fator de pico (§4)".

**NARRAÇÃO:**
Duas perguntas aparecem em quase todo sistema de mídia ou de conexão aberta: quantas pessoas estão usando **ao mesmo tempo**, e quantos bits saem por segundo.
A primeira é a lei de Little, da aula 5.4: o que está em andamento é o número de chegadas vezes quanto tempo cada uma dura. Aqui, o "em andamento" é gente ouvindo. E as unidades precisam ser as mesmas. Se você tem músicas tocadas por dia, multiplique pelos minutos de cada uma e divida pelos mil quatrocentos e quarenta minutos do dia.
Setenta e dois milhões de músicas por dia, de três minutos cada: dá cento e cinquenta mil pessoas ouvindo ao mesmo tempo, em média.
A segunda é multiplicação: banda é o número de pessoas ao mesmo tempo vezes a taxa de cada uma. Se cada música sai a cento e sessenta quilobits por segundo, são vinte e quatro gigabits por segundo, em média.
E cuidado: isso é a média do dia. Se metade das pessoas ouve nas mesmas quatro horas, o "ao mesmo tempo" dessas horas é bem maior. Como tudo no guardanapo, o pico leva o fator de pico.

#### A3 — O que a conta de volume ainda não contou

**TELA:** a conta "itens × tamanho × tempo = 36,5 TB de dados úteis" (o encurtador do §3). Três camadas se empilham em cima dela:
1. **Cópias:** fator de replicação 3 (comum, confirme o do seu banco) → ~110 TB; backup é mais uma cópia, à parte
2. **Índices e sobras:** "+ margem (suposição)" (índice: aula 3.4)
3. **Crescimento:** a barra do décimo ano maior que a do primeiro; etiqueta "pergunta 8 da prancheta (aula 5.1)"
No fim: "ordem de grandeza: igual (dezenas a centenas de TB) · fatura: muda (aula 5.7)".

**NARRAÇÃO:**
A conta de itens, vezes tamanho, vezes tempo, dá o volume de **dados úteis**. O disco que você compra é maior, por três motivos.
Primeiro, **cópias**. Bancos e serviços de armazenamento guardam o mesmo dado em mais de um lugar, para não perder nada se uma máquina quebrar. Se o sistema guarda três cópias, o que se chama de fator de replicação três, os trinta e seis terabytes e meio do encurtador viram uns cento e dez. Três é um valor comum, mas confirme o do seu banco. E backup é mais uma cópia, à parte.
Segundo, **índices e sobras**. O índice, a estrutura que acha uma linha sem ler a tabela toda, ocupa espaço. O próprio banco também guarda espaço interno. Na dúvida, some uma margem, e escreva que é suposição.
Terceiro, **crescimento**. "Cem milhões por dia, durante dez anos" supõe que o ritmo não muda. Se o uso cresce todo ano, o décimo ano é maior que o primeiro. Escreva a suposição de crescimento.
Nada disso muda a ordem de grandeza do encurtador, que segue em dezenas a centenas de terabytes, mais do que cabe com folga num banco só. Mas muda a fatura, que é o assunto da aula 5.7.

#### A4 — Onde achar o tráfego de fundo num sistema que já existe

**TELA:** quatro cenas curtas:
1. um navegador com as ferramentas do desenvolvedor abertas (F12), aba **Rede** (Network); ninguém clica, e linhas aparecem sozinhas; contador: "chamadas por minuto × abas abertas";
2. um log de acesso agrupado por rota, com uma rota recebendo pedidos num ritmo constante às 3 h da manhã; etiquetas "sincronização · verificação de saúde · robôs";
3. uma lista de tarefas agendadas (cron): "a cada 5 min", "a cada 1 h", com a frequência e o trabalho de cada uma;
4. o painel de um fornecedor que manda webhooks: "avisos enviados".

**NARRAÇÃO:**
No guardanapo, você **imagina** o tráfego de fundo. Num sistema que já está no ar, dá para **encontrá-lo**, em quatro lugares.
No navegador. Abra a página que fica aberta o dia todo, como um painel ou uma caixa de entrada. Aperte F12 para abrir as ferramentas do desenvolvedor, vá à aba Rede e não clique em nada por um minuto. Cada linha que aparece sozinha é tráfego de fundo. Conte quantas chamadas aparecem por minuto e multiplique pelo número de abas abertas ao mesmo tempo.
No log de acesso do servidor. Ele tem uma linha por requisição, com a rota, o endereço chamado, e o horário. Agrupe por rota e veja quais recebem pedidos num ritmo constante, inclusive de madrugada. Quase sempre são sincronização, verificação de saúde ou robôs.
Na lista de tarefas agendadas. Toda tarefa que roda "a cada tantos minutos" é carga que ninguém clicou. Anote a frequência e quanto trabalho cada execução faz.
E no painel dos fornecedores. Serviços que mandam avisos automáticos para você, os webhooks, como os de pagamento ou de mensagens, costumam mostrar quantos avisos enviaram. Esse número entra na conta.

#### A5 — Como montar um prazo em P50 e P90

**TELA:** três passos:
1. "abra o código e quebre a tarefa em partes que você já fez algo parecido";
2. "compare com o passado: quanto levou de verdade";
3. "dê dois números: **P50** (cumpre metade das vezes) e **P90** (cumpre 9 de cada 10)", com uma lista de incógnitas ao lado: "não sei se a API do fornecedor aceita lote".
Depois, um cartão: "falácia do planejamento · Kahneman e Tversky, 1979". Uma foto genérica de uma casa de ópera com a linha: "Ópera de Sydney · previsão: 1963, ~7 milhões de dólares australianos · real: 1973, ~102 milhões". Por fim, duas colunas: "capacidade: o número existe e pode ser contado; errar dentro de 10× não muda a solução" × "prazo: o trabalho ainda vai revelar o que você não sabe → faixa".

**NARRAÇÃO:**
Prazo é probabilidade. Três passos dão uma faixa honesta.
Primeiro, abra o código e quebre a tarefa em partes pequenas o bastante para você já ter feito algo parecido.
Segundo, compare com o passado. Quanto tempo tarefas parecidas levaram de verdade? Não quanto você achou que levariam. Esse histórico vale mais que a intuição.
Terceiro, dê dois números. O **P50** é o prazo que você cumpre metade das vezes. O **P90** é o que você cumpre nove de cada dez. Ao lado, escreva as incógnitas que separam um do outro.
Por que não um número só? Porque a mente imagina o caminho sem imprevistos. Os psicólogos Daniel Kahneman e Amos Tversky chamaram isso de **falácia do planejamento**, em mil novecentos e setenta e nove. Um caso clássico é a Ópera de Sydney: prevista para ficar pronta em mil novecentos e sessenta e três, por uns sete milhões de dólares australianos, foi inaugurada em mil novecentos e setenta e três, custando uns cento e dois milhões.
E a diferença com a capacidade: na capacidade, o número que você estima existe e pode ser contado, pessoas ou bytes; errar dentro de dez vezes não muda a classe da solução. No prazo, o próprio trabalho ainda vai revelar o que você não sabe. Por isso, uma faixa.

### 8. Com a IA (≈ 1 min 10 s)

#### IA1 — o básico com a IA

**TELA:** um terminal com o Claude Code aberto (exemplo; qualquer assistente de IA serve). O pedido aparece em texto: "Faça a estimativa de guardanapo de um encurtador de URL: 100 milhões de links novos por dia, 10 leituras por escrita, guardados por 10 anos, 100 bytes cada. Passo a passo, com a unidade escrita em cada linha, e com fator de pico." A resposta entra, curta (exemplo plausível):
- "100.000.000 links/dia ÷ 86.400 s ≈ 1.160 escritas/s"
- "× 10 ≈ 11.600 leituras/s · com pico 3× ≈ 35.000 leituras/s"
- "100.000.000 × 365 × 10 × 100 bytes ≈ 36,5 TB"
Ao lado, um cartão "confira" com três itens que ganham ✓ um a um: "unidade em cada linha", "fator de pico aplicado", "ordem de grandeza bate com a aula".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. No curso, o exemplo é o Claude Code; qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Dê o enunciado do encurtador e peça a estimativa passo a passo, com a unidade escrita em cada linha. Unidade escrita é erro que aparece.
Confira com a aula. Cada linha diz o que conta: escritas por segundo, leituras por segundo, terabytes. Ela aplicou o fator de pico, e disse qual. E a ordem de grandeza bate com a sua: umas mil e cem escritas, umas onze mil leituras, dezenas de terabytes.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Agora um serviço de música: 72 milhões de músicas tocadas por dia, 3 minutos cada, a 160 kbps. Quantas pessoas ouvindo ao mesmo tempo, quanta banda, e quanto disco com 3 cópias? Liste também o tráfego de fundo que você está supondo." A resposta (exemplo) entra; três trechos ganham ✗, com a correção ao lado:
- "banda: 150.000 × 160 kbps = 24 GB/s" ✗ "bit trocado por byte: são 24 Gbps, uns 3 GB/s (A1)"
- "150.000 ouvindo ao mesmo tempo, no pico" ✗ "isso é a média do dia; falta o fator de pico (A2)"
- "tráfego de fundo: nenhum" ✗ "e a verificação de saúde, a sincronização do app, as tarefas agendadas? (§4, A4)"

**NARRAÇÃO:**
Agora, aprofundando. Peça a conta de quantos ao mesmo tempo e de banda, o volume com cópias, e a lista do tráfego de fundo que ela está supondo.
Na revisão, três erros típicos. Primeiro, misturar bits com bytes. Banda de rede costuma vir em bits por segundo, arquivo em bytes; um byte tem oito bits, e o erro muda a conta oito vezes. Segundo, parar na média, chamando de pico o número do dia inteiro. Terceiro, esquecer o tráfego de fundo, as requisições que ninguém clicou. Quando o número dela divergir do seu, a divergência ensina: refaça a linha em que os dois se separam.

### 9. Fechamento (≈ 20 s)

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
