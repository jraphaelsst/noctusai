# Aula 6.4 — Escalar vertical vs horizontal

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~11,9 min de narração (≈ 2.088 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação; por bloco: básico, Da prática e fechamento 884 · Aprofundando 940 · Com a IA 264 |
| Objetivo | Ao final, o aluno escala primeiro na vertical, sabe quando a horizontal entra (teto, queda de uma máquina, pico curto) e explica por que o banco é o último a escalar; ajusta o número de processos junto com a máquina maior e reconhece o caso em que escalar não resolve (recurso finito): serve o recurso escasso com controle de admissão e limite por pessoa. *(objetivo novo, G9; ampliado na revisão de 2026-12-05)* |
| Pré-requisito | Aula 6.3 (gargalos) · Aula 0.5 (KISS e YAGNI) · Aula 3.1 (onde mora o estado) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V13` [01:00–05:32] (vertical sempre primeiro; teto, custo e ponto único de falha) e [28:30–30:00] (manter o nó grande e somar réplicas menores, com peso) · `E1:V04` [08:00–09:30] (banco maior, consulta igual: a estrada larga com o mesmo caminhão) · `E1:V44` [02:31–03:01] (monólito escala na vertical e na horizontal) · `E1:V26` [04:02] (no banco, vertical primeiro também) · `E1:V48` [05:30] · DDIA cap. 1 ("Approaches for coping with load") · S3 L05; insight I2-48 · blog de engenharia do Instagram ("What Powers Instagram", 2011; "Sharding & IDs at Instagram") · tabelas públicas de preço de instâncias de nuvem (preço por vCPU quase linear dentro de uma família) · E1, vídeo `E1:V17` [15:01], [44:01] (sirva o recurso escasso, não a multidão; limite de entrada por usuário) · docs públicas de salas de espera virtuais de CDNs (controle de admissão na borda) · **Checagem de fatos 2026-12-15:** Ticketmaster, comunicado de 19/11/2022 ("3.5 billion total system requests – 4x our previous peak"; pré-cadastro Verified Fan com mais de 3,5 milhões de pessoas): https://business.ticketmaster.com/press-release/taylor-swift-the-eras-tour-onsale-explained/ (lido 2026-12-15) |
| Aplicação de referência | o crescimento do Instagram nos primeiros anos, real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro para a seção que ensina. Banco completo (15 perguntas com gabarito, mapa do assunto e objetivos) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas; "Para aprofundar" com A1 (processos × núcleos: conferir e ajustar), A2 (comparar preço na nuvem, que o exercício pede), A3 (a conta da sala de espera, caso Ticketmaster 2022) e A4 (réplica não aumenta a escrita; atraso de replicação); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** a "arquitetura atual" da aula 6.3 (P1). O **Servidor (API)** está com o halo de alerta. Duas placas aparecem na frente dele: "máquina maior" e "mais máquinas".

**NARRAÇÃO:**
O servidor do app virou o gargalo. Você tem dois caminhos: trocar por uma máquina maior, ou colocar mais máquinas.
Os dois funcionam. A pergunta desta aula é a ordem.

### 2. Vertical primeiro (≈ 1 min 30 s)

**TELA:** a peça **Servidor (API)** "engorda" no lugar, e os números escritos nela mudam: "4 CPU · 16 GB" → "16 CPU · 64 GB" (valores de exemplo). O halo some. Embaixo, três etiquetas: "nada muda no código", "nada novo para operar", "troca em minutos". Depois, duas etiquetas na cor de alerta: "teto: a maior máquina existe" e "uma máquina só: se cair, cai tudo". Por fim, um detalhe: dentro do Servidor de 16 CPU, só um processo trabalha e os outros 15 núcleos ficam apagados; o número de processos sobe para "16" e os núcleos acendem.

**NARRAÇÃO:**
**Escalar na vertical** é dar mais recursos à mesma máquina: mais processador, mais memória, disco mais rápido.
A vantagem é enorme e costuma ser esquecida: nada muda no código e não aparece nenhuma peça nova para operar. Na nuvem, trocar o tamanho da máquina leva minutos, com uma reinicialização.
Por isso, quem trabalha com isso começa sempre por aqui. É o mesmo raciocínio da aula de KISS: a solução mais simples que aguenta a carga medida.
Só um cuidado: a máquina maior só ajuda se o programa usa o que ganhou. Muitos servidores de app rodam um processo por núcleo, ou um só. Se você passa de quatro para dezesseis núcleos e mantém um processo, a vazão não muda. Ajuste o número de processos junto. No banco, o ganho mais forte da vertical costuma ser a memória: quando os dados mais usados cabem nela, a leitura de disco quase some.
Você vai ouvir que máquina grande fica cara depressa. Na nuvem, dentro de uma mesma família de máquinas, o preço por processador costuma crescer quase em linha com o tamanho. O que pesa de verdade são outras duas coisas.
A primeira é o **teto**: a maior máquina disponível existe, e um dia a carga passa dela.
A segunda é que continua sendo **uma máquina só**. Se ela cai, para manutenção ou por defeito, o sistema inteiro cai junto.

### 3. Quando a horizontal entra (≈ 1 min 10 s)

**TELA:** uma multidão de pontos cresce na frente do Servidor grande até o halo voltar. Então o Servidor se divide: ele fica, e duas cópias menores aparecem ao lado. Na frente das três, entra uma peça nova, o **Balanceador** (garfo de setas: uma entrada, três saídas), com o rótulo "estreia". Sobre as setas, os pesos "3", "1", "1" (valores de exemplo). Por fim, três gatilhos aparecem como cartões: "passou do teto", "não pode parar quando uma máquina cai", "pico curto".

**NARRAÇÃO:**
**Escalar na horizontal** é colocar várias cópias iguais do servidor e dividir os pedidos entre elas. Quem divide é uma peça nova, o **balanceador de carga**. Ele é o assunto da próxima aula.
A horizontal entra em três situações. Quando a carga medida passa do teto da maior máquina. Quando o sistema não pode parar porque uma máquina caiu. E quando o pico é curto, como uma Black Friday, e não vale pagar uma máquina enorme o ano inteiro.
E uma dica de quem já fez: a horizontal **complementa** a vertical, não a substitui. Você pode manter a máquina grande que já tem, somar cópias menores e mais baratas, e mandar mais pedidos para a grande, dando um peso maior a ela no balanceador.
Existe um pré-requisito: qualquer cópia precisa conseguir atender qualquer pedido. Isso só funciona se o servidor não guardar estado só dele. É o outro tema da próxima aula.

### 4. Por que o banco é o último (≈ 1 min 10 s)

**TELA:** à esquerda, três Servidores idênticos, sem nada dentro, com o rótulo "cópias fáceis: não guardam estado". À direita, a peça **Banco de dados** com o rótulo "o banco É o estado". Uma escada (P19) sobe ao lado do banco, um degrau por vez: "máquina maior" → "índices e consultas" → "cache" → "réplicas de leitura" (a réplica é o Banco tracejado) → "partição na mesma máquina" (o Banco com gavetas internas) → "sharding" (o Banco com fatias P0 e P1). Cada degrau mostra o custo embaixo, em tinta: "nenhum", "trabalho", "dado atrasado", "atraso da réplica", "toda consulta precisa saber onde está o dado".

**NARRAÇÃO:**
Os servidores do app viram cópias com facilidade porque não guardam nada importante. Se um morre, outro assume.
O banco é diferente: **o banco é o estado**. Copiar o banco exige que cada escrita chegue a todas as cópias, e uma cópia de leitura pode ficar alguns instantes atrás. Dividir o banco em partes exige que cada consulta saiba em que parte o dado está, e uma operação que atravessa partes perde a transação simples.
Por isso o banco sobe uma escada própria, sempre na ordem do mais barato: máquina maior, índices e consultas melhores, cache na frente, réplicas para leitura, partição na mesma máquina e, só no fim, o sharding, entre máquinas.
O Instagram seguiu essa ordem nos primeiros anos. O código do app rodava em muitas máquinas iguais atrás de balanceadores. O banco, um Postgres, foi a última peça a ser dividida: primeiro ganhou réplicas e só depois foi particionado, quando uma máquina não bastava mais.

### 5. Quando escalar não resolve: sirva o recurso escasso (≈ 1 min)

**TELA:** uma multidão de pontos na frente do **Balanceador**, rótulo "1.000.000 de pessoas às 10h" (valores de exemplo). Atrás dos Servidores, o **Banco de dados** com o rótulo "30.000 lugares" e o halo de alerta. Mais Servidores entram e o halo do Banco só cresce. Então uma peça **Fila** entra na frente do Balanceador, com o rótulo "sala de espera": os pontos recebem um número de posição e passam só "2.000 por minuto" (valores de exemplo). Por fim, um ponto que tenta furar a fila, pedindo de novo e de novo, bate num limite com um ✗ (P14) e o nome "limite por pessoa".

**NARRAÇÃO:**
Existe um caso em que escalar não resolve. A venda de ingressos de um show abre às dez horas. São trinta mil lugares e um milhão de pessoas.
Você pode multiplicar os servidores, mas o recurso disputado não cresce: são os mesmos trinta mil lugares, as mesmas linhas no banco, travadas uma de cada vez. Mais servidores só levam mais gente, mais depressa, ao mesmo gargalo.
A saída é **servir o recurso escasso, não a multidão**. Na entrada, uma sala de espera dá a cada pessoa uma posição e deixa entrar na compra só quantas o estoque e o pagamento aguentam. É o **controle de admissão**. Junto, um limite de pedidos por pessoa, para quem aperta atualizar sem parar não passar na frente.
A regra: se o recurso pode crescer, escale. Se ele é finito, controle quem entra.

### 6. O que você abre mão (≈ 30 s)

**TELA:** lado a lado de estados (P7). À esquerda, "vertical": "simples · teto · um ponto de falha". À direita, "horizontal": "mais peças · deploy em N máquinas · estado fora · escalar automático demora a reagir".

**NARRAÇÃO:**
A vertical paga com o teto e com o ponto único de falha.
A horizontal paga com peças a mais: um balanceador, um deploy que precisa chegar a várias máquinas, o estado tirado do servidor e mais lugares para olhar quando algo dá errado. E o escalar automático demora alguns minutos para reagir: para um pico que você conhece, suba as máquinas antes.

### 7. Da prática (≈ 35 s)

**TELA:** um quadro com um monólito de uma máquina só e uma seta com a pergunta "microsserviços?" riscada. No lugar, a seta leva a "máquina maior" e depois a "três cópias do mesmo monólito".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: não faz sentido escalar na horizontal sem ter tentado a vertical.
E um erro comum é achar que, para escalar, é preciso quebrar o sistema em microsserviços. Um monólito escala nas duas direções: máquina maior primeiro e, depois, várias cópias do mesmo monólito atrás de um balanceador. Distribuir o código é outra decisão, com outros motivos, que o curso trata no módulo de evolução.

### 8. Aprofundando (≈ 5 min 20 s)

**TELA:** o título "Aprofundando" entra, com quatro cartões numerados: "A1 · máquina maior, mesmos processos", "A2 · comparar preço na nuvem", "A3 · a conta da sala de espera", "A4 · réplica não aumenta escrita".

**NARRAÇÃO:**
Até aqui, o básico. Agora, o como fazer de cada degrau.
Como conferir se o app usa a máquina maior. Como comparar o preço de duas máquinas na nuvem. A conta da sala de espera. E por que uma réplica do banco não aumenta a escrita.

#### A1 — Máquina maior, mesmo número de processos: como conferir e ajustar

**TELA:** a peça **Servidor (API)** com dezesseis quadradinhos de núcleo dentro. Um único processo ocupa um quadradinho, que fica cheio; os outros quinze ficam vazios. Rótulos: "Node.js: seu código numa linha só" e "Python: uma trava interna → um núcleo por processo para o código Python".

**NARRAÇÃO:**
Um **processo** é um programa em execução. Muitos servidores de app usam, em cada processo, um núcleo do processador de cada vez.
O Node.js roda o seu código JavaScript numa linha só. O Python, por causa de uma trava interna do interpretador, também usa, na prática, um núcleo por processo para o código Python.
Se a máquina tem dezesseis núcleos e o app roda um processo, quinze núcleos ficam sem nada para fazer.

**TELA:** um terminal Linux com três comandos, um de cada vez:

```
nproc                      → 16
top   (aperte 1)           → %Cpu0  99.7 us ... %Cpu1  0.3 us ... %Cpu15  0.0 us
ps aux | grep <nome do app> → 1 linha
```

(valores de exemplo). A linha `%Cpu0` se acende na cor de alerta; as outras ficam apagadas.

**NARRAÇÃO:**
Para conferir, numa máquina Linux, são três comandos.
`nproc` mostra quantos núcleos a máquina tem.
`top` mostra o processador. Aperte a tecla um, e ele passa a mostrar **cada núcleo** numa linha. O `htop` mostra uma barra por núcleo. Procure um núcleo perto de cem por cento e os outros quase parados. É o mesmo cuidado da aula seis ponto três: a média da máquina esconde o núcleo cheio.
E `ps`, filtrando pelo nome do app, conta quantos processos dele estão rodando.

**TELA:** três trechos de configuração, um embaixo do outro:

```
gunicorn app:app --workers 33        # (2 × 16) + 1, ponto de partida
uvicorn app:app --workers 16
pm2 start app.js -i max              # um processo por núcleo
```

Depois, a peça **Servidor (API)** com quatro processos, cada um com um grupo de "20" fios até o **Banco de dados**: o total "80 conexões" aparece ao lado do limite do banco.

**NARRAÇÃO:**
Para ajustar: o número de processos é uma configuração do servidor de aplicação.
No Gunicorn, do Python, é a opção `--workers`. A documentação dele sugere começar com duas vezes o número de núcleos, mais um, e ajustar medindo. No Uvicorn, também `--workers`. No Node.js, o módulo `cluster`, ou um gerenciador como o PM2, sobe um processo por núcleo.
Depois de mudar, rode o teste de carga de novo. A vazão tem de subir. Se não subiu, o gargalo é outro, o banco, por exemplo. O halo desceu, como na aula seis ponto três.
E um cuidado que liga com aquela aula: cada processo abre o seu próprio grupo de conexões com o banco. Quatro processos com vinte conexões cada pedem oitenta. Confira o limite do banco antes de multiplicar processos.

#### A2 — Comparar o preço de duas máquinas na nuvem

**TELA:** uma tabela da família m7i da AWS: "`m7i.large` · 2 vCPU · 8 GiB", "`m7i.xlarge` · 4 vCPU · 16 GiB", "`m7i.2xlarge` · 8 vCPU · 32 GiB". Uma seta "× 2" entre cada linha. Depois, uma lista de quatro passos que se marca item por item: "mesma região e mesmo sistema" · "mesma família" · "preço/hora × ~730 = mês" · "mês ÷ vCPU". Por fim, as colunas de "preço por vCPU" de dois tamanhos ficam quase iguais, com o rótulo "não é mais cara por unidade".

**NARRAÇÃO:**
Os provedores de nuvem organizam as máquinas em **famílias**, com a mesma geração de processador e a mesma proporção de memória por núcleo, e em **tamanhos** dentro de cada família.
Na AWS, por exemplo, a família m7i tem os tamanhos *large*, *xlarge* e *2xlarge*. Cada um dobra o anterior. O número de processadores vem em **vCPU**, o núcleo virtual que o provedor vende.
Para comparar, siga quatro passos.
Primeiro, na página de preços, fixe a mesma região e o mesmo sistema operacional. O preço muda com os dois.
Segundo, pegue dois tamanhos da **mesma família**.
Terceiro, o preço vem por hora. Para o mês, multiplique por cerca de setecentas e trinta horas, a média de horas de um mês.
Quarto, divida o preço do mês pelo número de vCPU.
Se o preço por vCPU é quase o mesmo nos dois tamanhos, a máquina maior não é mais cara por unidade. O argumento contra a vertical é o teto e o ponto único de falha, como diz a aula.
Comparar famílias diferentes mistura duas perguntas. Faça primeiro a comparação dentro da mesma família.

#### A3 — A conta da sala de espera

**TELA:** a sala de espera da §5, com o **Banco de dados** "30.000 lugares" ao fundo. Um cartão faz a conta (valores de exemplo): "simultâneos aguentados (teste de carga): 6.000" · "tempo de uma compra: 3 min" · "ritmo = 6.000 ÷ 3 min = 2.000/min". Depois, duas contas: "posição 100.000 → espera ≈ 100.000 ÷ 2.000 = 50 min" e "30.000 lugares ÷ 2.000/min ≈ 15 min de liberação". Uma pessoa lá atrás na fila recebe um aviso cedo: "os lugares devem acabar antes da sua vez".

**NARRAÇÃO:**
A sala de espera libera pessoas para a compra num **ritmo fixo**. Esse ritmo não se escolhe no chute. Ele sai do que a parte escassa aguenta, com a Lei de Little da aula seis ponto um usada ao contrário.
Duas medidas. Quantas pessoas podem estar comprando ao mesmo tempo sem a compra ficar lenta, medido em teste de carga: digamos seis mil. E quanto tempo uma compra leva, da entrada ao pagamento: digamos três minutos.
O ritmo é seis mil dividido por três minutos: duas mil pessoas por minuto.
Com o ritmo, a sala consegue dizer a cada pessoa quanto falta. A espera é a posição dividida pelo ritmo. Quem está na posição cem mil espera uns cinquenta minutos.
E ela consegue ser honesta sobre o estoque. Com trinta mil lugares e uma compra por pessoa, os lugares acabam depois de uns quinze minutos de liberação. Quem está muito atrás deve saber disso cedo, em vez de esperar uma hora por nada.

**TELA:** um cartão de caso real: "Pré-venda da turnê *Eras* (Taylor Swift) · Ticketmaster · EUA · novembro de 2022". Três etiquetas: "fila e cadastro prévio de fãs", "mesmo assim: falhas e filas paradas", "comunicado da empresa (19/11/2022): ~3,5 bilhões de requisições, 4× o pico anterior". Embaixo, a lição: "ritmo e tamanho da sala cabem no pior caso · limite por pessoa e contra robôs faz parte do desenho".

**NARRAÇÃO:**
Um caso real. Na pré-venda da turnê *Eras*, da Taylor Swift, nos Estados Unidos, em novembro de 2022, a Ticketmaster usou fila e cadastro prévio de fãs. E mesmo assim teve falhas e filas paradas.
No comunicado que publicou na semana da venda, a empresa disse ter recebido cerca de três bilhões e meio de requisições, quatro vezes o maior pico que já tinha tido.
A lição para esta aula: a sala de espera protege o recurso escasso, mas o ritmo e o tamanho da sala precisam caber no pior caso. E o limite por pessoa, inclusive contra robôs, é parte do desenho, não um detalhe.

#### A4 — Réplica de leitura não aumenta a escrita

**TELA:** o **Banco de dados** principal com duas cópias ao lado, rótulo "réplicas de leitura". Setas de leitura ("L") vão para as três peças; setas de escrita ("E") vão só para o principal, e de lá cada escrita é copiada para as duas réplicas: um contador mostra "1 escrita → feita 3 vezes".

**NARRAÇÃO:**
Uma **réplica de leitura** é uma cópia do banco que recebe, do banco principal, cada mudança gravada nele.
As leituras podem ir para a réplica. As **escritas continuam indo para o principal**, e depois cada uma é aplicada também em cada réplica.
Por isso, duas réplicas aliviam as leituras, mas não aumentam a capacidade de escrita. Cada escrita agora é feita três vezes: no principal e nas duas cópias.

**TELA:** linhas de vida (P13): **Cliente**, **Banco de dados** principal, réplica. O Cliente grava "nome novo" no principal. Um intervalo "atraso de replicação" se abre antes de a mudança chegar à réplica. Nesse intervalo, o Cliente lê da réplica e recebe "nome antigo" na cor de alerta. Depois, a correção: "logo depois de escrever → ler do principal".

**NARRAÇÃO:**
E a réplica fica um pouco atrás do principal. É o **atraso de replicação**: normalmente frações de segundo, às vezes mais, sob carga.
O efeito que o usuário vê: ele edita o próprio perfil, a próxima tela lê da réplica e mostra o perfil antigo.
A correção comum é ler do principal logo depois de a pessoa escrever, por alguns segundos, ou só para quem escreveu.
Por isso a réplica vem depois de índices, consultas e cache, na escada do banco. Ela resolve leitura, e traz um problema novo.

### 9. Com a IA (≈ 1 min 30 s)

**TELA:** o título "Com a IA" entra com dois cartões: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". No canto, um lembrete fixo: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula de novo, desta vez feita com um assistente de IA. Aqui, o Claude Code; serve o que você usa.
A IA executa. Quem julga o que ela devolve é você.

#### IA1 — o básico com a IA

**TELA:** o terminal do Claude Code. O pedido aparece digitado:

```
> O servidor do meu app (4 vCPU, um monólito) é o gargalo: medi o processador
> no limite no teste de carga. Qual é o próximo passo, e quanto ele custa?
```

A resposta entra (exemplo plausível, resumido):

```
1. Migre para Kubernetes com escalar automático horizontal.
2. Separe o monólito em microsserviços para escalar cada parte.
3. Evite máquinas grandes: o preço cresce mais rápido que o tamanho.
```

O cartão "confira" marca: a linha 1 com ✗ na cor de alerta, "pulou o degrau vertical (§2)"; a linha 2 com ✗, "monólito escala nas duas direções (§7)"; a linha 3 com ✗, "na mesma família, preço por vCPU quase linear (§2)". Embaixo, o pedido de volta: "> Comece pelo degrau vertical e diga o que mudaria a sua resposta."

**NARRAÇÃO:**
Comece pelo básico. Descreva o gargalo que você mediu e peça o próximo passo, com o custo.
É comum a IA pular direto para a horizontal: orquestrador de contêineres, escalar automático, microsserviços. Nenhum dos três é o primeiro passo.
Um monólito escala nas duas direções, sem ser quebrado. E a terceira linha repete um mito: dentro da mesma família, o preço por processador cresce quase em linha com o tamanho.
Peça que ela comece pelo degrau vertical, e diga o que mudaria a resposta. A horizontal entra no teto, na queda de uma máquina ou no pico curto.

#### IA2 — aprofundando com a IA

**TELA:** um segundo pedido: "> Vou passar de m7i.xlarge para m7i.4xlarge (16 vCPU). O que mais muda? O app roda com Gunicorn." A resposta (trecho):

```
Troque o tipo da instância e reinicie. Nada muda no app.
Preço: m7i.4xlarge custa US$ ... por hora.
```

O cartão "confira" marca: "nada muda no app" com ✗ na cor de alerta, "mesmos processos → 12 núcleos parados (A1)"; o preço com um "?" , "de memória: confira na página do provedor, mesma região (A2)". O aluno pede o número de processos. Nova resposta:

```
gunicorn app:app --workers 33     # (2 × 16) + 1
```

O cartão marca ✓ ("ponto de partida, A1") e acende um item novo: "33 processos × grupo de 20 conexões = 660 · limite do banco: 100 ✗ (A1)".

**NARRAÇÃO:**
Agora, o Aprofundando. Diga à IA a máquina nova e pergunte o que mais muda.
"Nada muda no app" é o segundo erro típico: máquina maior com o mesmo número de processos. Com um processo por núcleo antigo, os núcleos novos ficam parados, e a vazão não sobe. Peça o ajuste, e confira depois com o `top`, núcleo por núcleo.
O preço que ela dá veio de memória. Confira na página do provedor, na mesma região, e faça a conta por processador.
A configuração do Gunicorn sai certa: duas vezes os núcleos, mais um. Mas cada processo abre o próprio grupo de conexões. Trinta e três processos com vinte conexões cada pedem seiscentas e sessenta, e o banco aceita cem.
A IA sugeriu o passo. Quem conferiu o que ele derruba foi você.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: escale primeiro na vertical. A horizontal entra no teto, na queda de uma máquina ou no pico curto. E o banco vem por último, porque ele é o estado.
Na próxima aula: o balanceador, e por que o servidor não deve guardar estado.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você trocou o servidor do app de 4 para 16 núcleos, e a vazão não mudou. O painel mostra o processador da máquina em 7%. O que você verifica primeiro? E, a partir de que ponto, a vertical deixa de ser a resposta? (→ §2; como conferir: A1)
2. Uma venda de ingressos tem 20 mil lugares e 800 mil pessoas esperando a abertura. Por que dobrar o número de servidores não resolve, e o que resolve? (→ §5)
3. Por que é fácil fazer cópias do servidor do app e difícil fazer cópias do banco? (→ §4)

<details><summary>Respostas</summary>

1. Se o app usa os núcleos novos: com o mesmo número de processos (às vezes um só), os núcleos extras ficam parados. Ajuste o número de processos (ver §2; o passo a passo está em A1). A vertical deixa de ser a resposta no teto (a maior máquina existe) e quando o sistema não pode parar se essa única máquina cair (§2, §3).
2. Porque o recurso disputado (os lugares, as mesmas linhas no banco) não cresce com os servidores: mais servidores só levam mais gente ao mesmo gargalo. Resolve servir o recurso escasso: uma sala de espera na entrada que deixa entrar na compra só quantas pessoas o estoque e o pagamento aguentam (controle de admissão), mais um limite de pedidos por pessoa (ver §5).
3. Porque o servidor do app não guarda o estado: qualquer cópia atende qualquer pedido. O banco é o estado: copiar exige levar cada escrita a todas as cópias (e a réplica pode atrasar), e dividir exige saber onde cada dado mora (ver §4).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Pegue o gargalo que você achou na aula 6.3. Escreva qual é o próximo passo **vertical** para ele (que recurso cresce, e quanto), o que mais precisa mudar junto (número de processos, memória do banco) e o que você espera medir depois.
2. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para comparar o preço mensal de duas máquinas de uma mesma família de nuvem, uma com o dobro da outra. Confira na página de preços do provedor se o preço dobrou, mais que dobrou ou menos.
3. Escreva em duas linhas o gatilho que faria o clone passar para a horizontal: um número (carga, disponibilidade ou pico) e o que precisa mudar no código antes.

## Frase-resumo

> **Escale primeiro na vertical. A horizontal entra no teto, na queda de uma máquina ou no pico curto. O banco vem por último, porque o banco é o estado.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Escalar na vertical (*scale up*) | dar mais recursos (CPU, memória, disco) à mesma máquina |
| Escalar na horizontal (*scale out*) | colocar várias cópias iguais e dividir a carga entre elas |
| Ponto único de falha | a peça que, se cair, derruba o sistema inteiro |
| Balanceador de carga | a peça que recebe os pedidos e divide entre as cópias; estreia aqui, aprofundada na aula 6.5 |
| Peso (no balanceador) | quanto mais pedidos uma cópia recebe que as outras; útil para a máquina maior |
| Réplica de leitura | cópia do banco que atende leituras e pode ficar um pouco atrás do original |
| Partição e *sharding* | dividir uma tabela em partes; primeiro na mesma máquina (partição), e só no fim cada parte numa máquina diferente (*sharding*, módulo 11) |
| Escalar automático (*autoscaling*) | subir e descer cópias conforme a carga; reage com alguns minutos de atraso |
| Controle de admissão | deixar entrar só a quantidade de pedidos que o recurso escasso aguenta; o resto espera com uma posição ou é recusado com aviso |
| Sala de espera (*waiting room*) | fila na entrada que dá a cada pessoa uma posição e libera a entrada num ritmo fixo |
| Processo (aqui) | um programa do app em execução; em muitos servidores de aplicação, cada processo usa um núcleo de cada vez (A1) |
| vCPU | o núcleo virtual que o provedor de nuvem vende; a unidade de tamanho das máquinas (A2) |
| Ritmo de liberação | quantas pessoas por minuto a sala de espera deixa entrar: simultâneos que a compra aguenta ÷ tempo de cada compra (A3) |
| Atraso de replicação | quanto a réplica de leitura está atrás do banco principal; quem acabou de escrever pode ler o valor antigo (A4) |
