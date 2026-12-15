# Aula 1.3 — Concorrência vs paralelismo

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~10,0 min de narração (≈ 1.758 palavras a ~175 palavras/min), sem teto, mais as pausas de interação |
| Objetivo | Ao final, o aluno diferencia concorrência de paralelismo e reconhece onde cada um aparece num servidor: concorrência para esperar muitas coisas, paralelismo para calcular mais rápido. |
| Pré-requisito | Aula 1.2 |
| Fontes (internas, não narradas) | S3 L04 (tópico 8c; lacuna G5) · S3 insight I1-22 · conhecimento consolidado de sistemas operacionais e programação concorrente (núcleos, laço de eventos, condição de corrida, lei de Amdahl) · documentação do Node.js (laço de eventos) · relato público da equipe do WhatsApp (2012: mais de 2 milhões de conexões TCP simultâneas num servidor, com Erlang) · E1, vídeo `E1:V19` [22:06–26:32] (paralelismo de CPU e GPU como arma de quem quebra senhas; a conta de tentativas do vídeo é ilustrativa, não medida, e não ensinamos que o bcrypt "deixou de ser seguro": ver 4.3) · versão precisa: trava otimista quase não custa com pouca contenção · OWASP Password Storage Cheat Sheet (funções que exigem memória, como Argon2id, limitam o ataque paralelo) · documentação do Node.js "Don't Block the Event Loop" · lei de Amdahl (1967) com conta de exemplo · atualização condicional como correção da corrida (caixa de ferramentas, flag 1.3/12.1) e #17 (testes de concorrência disparam em paralelo) · checagem de fatos 2026-12-15: WhatsApp, "1 million is so 2011", 6/1/2012: mais de 2 milhões de conexões TCP num servidor, Erlang em FreeBSD, https://blog.whatsapp.com/1-million-is-so-2011 (lido 2026-12-15) |
| Aplicação de referência | WhatsApp (milhões de conexões abertas), real · quebra de uma base de senhas vazada (sem marca), simulada (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. Banco completo (14 perguntas com gabarito, mapa do assunto e objetivos) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" ganha o paralelismo do atacante (núcleos e placa de vídeo testando senhas); proteção contra corrida "quase não custa com pouca disputa" · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): regra do laço de eventos (nunca segurar a thread); correção da corrida em um passo (gravação condicional); Amdahl com número (10% sequencial ⇒ ≤ 10×); núcleos de um processador comum corrigidos para 8–16; bloco novo "Com a IA"; teste e exercício bônus de corrida em paralelo · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (a conta da espera: quanto a concorrência rende e soma × maior; Amdahl com qualquer número de núcleos; a gravação condicional em SQL e como ler `UPDATE 0`; tirar conta pesada do laço de eventos e threads no Python); exercício aponta para A1 e A3; teste com ponteiros; narração sem mudança (890 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma cozinha desenhada em formas simples. Primeiro, um cozinheiro com quatro panelas no fogo, indo de uma para outra. Depois, quatro cozinheiros, cada um com a sua panela.

**NARRAÇÃO:**
Um cozinheiro sozinho prepara quatro pratos: põe a água para ferver, corta a cebola enquanto espera, mexe o molho, volta para a massa.
Quatro cozinheiros preparam quatro pratos, cada um no seu.
Nos dois casos, os pratos ficam prontos "ao mesmo tempo". Mas são duas coisas diferentes, e cada uma tem nome.

### 2. O conceito (≈ 40 s)

**TELA:** duas linhas do tempo. Em cima, "concorrência": uma única faixa ("1 núcleo") com blocos coloridos A, B e C se alternando. Embaixo, "paralelismo": quatro faixas ("4 núcleos"), cada uma com o seu bloco, todas ao mesmo tempo. Por fim, as duas ideias se juntam: quatro faixas, cada uma alternando vários blocos.

**NARRAÇÃO:**
**Concorrência** é lidar com várias tarefas no mesmo período, alternando entre elas. Todas estão em andamento, mas, a cada instante, só uma está sendo executada de fato. É o cozinheiro sozinho.
**Paralelismo** é executar várias tarefas no mesmo instante, de verdade. Para isso, é preciso mais de um executor: no computador, mais de um **núcleo** de processador. São os quatro cozinheiros.
Concorrência é sobre como você **organiza** o trabalho. Paralelismo é sobre como você o **executa**.
Dá para ter concorrência sem paralelismo: um processador de um núcleo só, alternando entre tarefas tão rápido que parece tudo junto. E as duas coisas se combinam. Hoje, quase todo servidor é concorrente e paralelo ao mesmo tempo.

### 3. Onde isso aparece num servidor (≈ 1 min 10 s)

**TELA:** uma requisição vira uma barra fatiada: "processador: 2 ms", "esperando o banco: 40 ms", "esperando outro serviço: 30 ms". Quase toda a barra fica cinza, com o rótulo "esperando". Depois, duas montagens: "várias threads" (o escalonador alterna entre elas) e "laço de eventos" (uma única thread que dispara as esperas e segue atendendo). Em seguida, no laço de eventos, um bloco longo "cálculo de 200 ms" entra na única thread e todas as requisições atrás dele param, com um halo de alerta. Por fim, uma imagem sendo dividida em quatro pedaços, um por núcleo. Nota: "valores de exemplo".

**NARRAÇÃO:**
Olhe para uma requisição num servidor típico. Ela usa o processador por poucos milissegundos. No resto do tempo, ela está **esperando**: a resposta do banco de dados, de outro serviço, da rede.
Esperar não ocupa o processador. Então, enquanto uma requisição espera, o servidor pode avançar outra. Isso é concorrência, e é ela que deixa um servidor atender milhares de pessoas com poucos núcleos.
Há dois jeitos comuns de fazer isso. Um é ter várias threads e deixar o sistema operacional alternar entre elas. O outro é o **laço de eventos**, usado pelo Node.js, por exemplo: uma única thread executa o seu código e nunca fica parada esperando. Ela dispara a espera, atende outra requisição e volta quando a resposta chega.
O laço de eventos tem uma regra de ouro: nunca segure a thread. Uma conta de duzentos milissegundos no meio dele congela todas as requisições desse processo durante esses duzentos milissegundos. Conta pesada vai para outro processo ou outra thread.
Já o paralelismo ajuda quando o trabalho é conta pesada: redimensionar uma imagem, comprimir um vídeo, calcular um relatório. Aí não há espera para aproveitar. O que acelera é dividir o trabalho entre os núcleos.

### 4. Exemplo real: o WhatsApp (≈ 40 s)

**TELA:** um servidor com milhares de pontinhos ao redor, cada um uma conexão aberta. Quase todos ficam apagados, esperando; de vez em quando um acende, quando chega uma mensagem. Texto: "mais de 2 milhões de conexões num servidor (relato da equipe, 2012)". Depois, os pontinhos são distribuídos entre os núcleos da máquina.

**NARRAÇÃO:**
O WhatsApp é um exemplo clássico. Cada celular com o app aberto mantém uma conexão ligada com os servidores, para receber a mensagem na hora em que ela chega.
Quase todas essas conexões passam a maior parte do tempo paradas, esperando. Em dois mil e doze, a equipe contou ter passado de dois milhões de conexões abertas num único servidor.
Isso só funciona com muita concorrência e pouco custo por conexão. Eles usavam a linguagem Erlang, que tem os próprios "processos", muito mais leves que os do sistema operacional, e que cria milhões deles. E a máquina virtual do Erlang espalha esses processos leves por todos os núcleos.
Concorrência para as milhões de esperas, paralelismo para usar a máquina inteira.

### 5. O que você abre mão (≈ 45 s)

**TELA:** duas tarefas leem a mesma caixa "estoque: 1" ao mesmo tempo. As duas veem "1", as duas vendem, as duas gravam "0". Resultado: dois itens vendidos, um em estoque. Rótulo: "condição de corrida". Em seguida, a correção: uma única gravação "diminua 1 só se o estoque for maior que zero"; a segunda tarefa recebe "nada alterado" e não vende. Depois, uma barra de trabalho com 10% marcado "não se divide": com 4, 16 e 1.000 núcleos, a barra encolhe cada vez menos e para perto de "10× mais rápido, no máximo". Nota: "valores de exemplo".

**NARRAÇÃO:**
O preço da concorrência: quando duas tarefas mexem no mesmo dado em momentos que se misturam, o resultado pode sair errado. Dois compradores leem o mesmo estoque, de um item só, e os dois conseguem comprar. Isso se chama **condição de corrida**, e vai voltar várias vezes neste curso. O erro está em ler, decidir e gravar em três passos separados. Muitas vezes a correção é um passo só: pedir ao banco "diminua um, só se o estoque for maior que zero". A boa notícia: quando a disputa pelo mesmo dado é rara, a proteção quase não custa.
E o paralelismo tem teto. A parte do trabalho que não dá para dividir continua em sequência. Se dez por cento do trabalho não se divide, nem mil núcleos deixam a tarefa mais de dez vezes mais rápida.

### 6. Da prática (≈ 50 s)

**TELA:** uma pergunta no centro: "o servidor está esperando ou calculando?". Duas setas: "esperando → concorrência" e "calculando → paralelismo". Depois, o quadro muda para o lado de quem ataca: uma fileira de 16 núcleos, cada um testando uma senha ("tentativa 1", "tentativa 2"…), e em seguida uma placa de vídeo com milhares de núcleos pequenos em grade, todos acesos. Um contador "senhas testadas por segundo" dispara. Nota: "conta ilustrativa, valores de exemplo".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: antes de sair adicionando threads, pergunte se o servidor está esperando ou calculando. Esperando, a resposta é concorrência. Calculando, é paralelismo. Errar essa leitura gasta máquina sem ganhar velocidade.
E um caso que mostra o paralelismo do outro lado: quem rouba uma base de senhas. Testar senhas é conta pura, sem nenhuma espera, e cada tentativa é independente das outras. É o trabalho perfeito para dividir.
Um processador de computador comum tem de oito a dezesseis núcleos. Uma placa de vídeo tem milhares de núcleos pequenos. Cada núcleo a mais é mais tentativas por segundo.
É por isso que senhas são guardadas com funções lentas de propósito, que também exigem muita memória por tentativa: a memória é o que a placa de vídeo não tem para todos os núcleos ao mesmo tempo. Isso volta na aula de senhas, no módulo quatro.

### 7. Aprofundando (≈ 3 min 56 s)

**TELA:** as duas linhas do tempo da seção 2 voltam pequenas: "concorrência" e "paralelismo". Uma etiqueta em tinta: "Aprofundando".

**NARRAÇÃO:**
Até aqui, o básico. Agora, as contas e o como fazer: quanto a concorrência rende, a conta completa do teto do paralelismo, a gravação condicional em SQL e como tirar a conta pesada do caminho.

#### A1 — A conta da espera: quanto a concorrência rende

**TELA:** valores de exemplo. A barra de uma requisição: "processador 2 ms" + "esperando 70 ms (banco e outro serviço)". Dois quadros. "Sem concorrência: 72 ms cada → 1.000 ÷ 72 ≈ 14 req/s por núcleo". "Com concorrência: núcleo ocupado só nos 2 ms → teto 1.000 ÷ 2 = 500 req/s por núcleo (~35×)". Uma etiqueta pequena: "na prática, abaixo disso; a ordem de grandeza vale".

**NARRAÇÃO:**
Pegue uma requisição que usa o processador por dois milissegundos e espera setenta: o banco e outro serviço. São valores de exemplo.
Sem concorrência, uma requisição de cada vez, cada uma ocupa setenta e dois milissegundos. Então um núcleo atende mil dividido por setenta e dois: umas catorze requisições por segundo.
Com concorrência, enquanto uma espera, outra avança. O núcleo só fica ocupado nos dois milissegundos de conta. O teto passa a ser mil dividido por dois: quinhentas requisições por segundo por núcleo. Umas trinta e cinco vezes mais, com o mesmo hardware. Na prática fica abaixo disso, porque outros custos entram, mas a ordem de grandeza é essa.

**TELA:** o exercício de baixar páginas. "Uma de cada vez": 20 barras de ~300 ms enfileiradas → "soma ≈ 6 s". "Concorrente": as 20 barras empilhadas, começando juntas → "≈ a mais lenta: 0,3–0,5 s". Depois, milhares de setas contra um site genérico, que responde "recusado"; um limitador com a etiqueta "poucos pedidos abertos de cada vez".

**NARRAÇÃO:**
A mesma ideia explica o exercício de baixar páginas. Baixando vinte páginas uma de cada vez, o tempo total é a soma dos vinte tempos. Baixando de forma concorrente, as esperas se sobrepõem, e o total fica perto do tempo da mais lenta.
Por exemplo: vinte páginas de uns trezentos milissegundos cada dão uns seis segundos em sequência, e perto de três a cinco décimos de segundo de forma concorrente.
Um cuidado: disparar milhares de pedidos ao mesmo tempo contra o mesmo site faz ele recusar ou atrasar. Programas sérios limitam quantos pedidos ficam abertos de cada vez.

#### A2 — Amdahl com qualquer número de núcleos

**TELA:** a fórmula, escrita à mão: "ganho = 1 ÷ (s + (1 − s) ÷ N)", com "s = fração que não se divide" e "N = núcleos". Nome no canto: "lei de Amdahl".

**NARRAÇÃO:**
No fim da seção sobre o que você abre mão, a regra dizia o teto do paralelismo. Essa regra tem nome: lei de Amdahl. E a conta completa diz o ganho com qualquer número de núcleos.
Chame de s a fração do trabalho que não se divide, e de N o número de núcleos. O ganho é um dividido por s, mais um menos s dividido por N.

**TELA:** a tabela com s = 0,1, linha por linha: "4 · 1 ÷ (0,1 + 0,9 ÷ 4) · ~3,1×" · "16 · 1 ÷ (0,1 + 0,9 ÷ 16) · ~6,4×" · "1.000 · 1 ÷ (0,1 + 0,0009) · ~9,9×" · "infinitos · 1 ÷ 0,1 · 10× (o teto)". Uma seta curva liga 16 a 1.000: "não chega a dobrar".

**NARRAÇÃO:**
Com dez por cento que não se divide: com quatro núcleos, o ganho é umas três vírgula uma vezes. Com dezesseis, umas seis vírgula quatro. Com mil núcleos, nove vírgula nove. E com infinitos núcleos, dez vezes: o teto.
Repare: de dezesseis para mil núcleos, o ganho não chega a dobrar. Antes de comprar núcleos, encolha a parte sequencial.

#### A3 — A gravação condicional em SQL, e como ler a resposta

**TELA:** a versão em três passos, com dois compradores lado a lado:
```
1. SELECT estoque FROM produtos WHERE id = 7;   → 1
2. (o programa decide: "tem estoque, pode vender")
3. UPDATE produtos SET estoque = 0 WHERE id = 7;
```
Os dois compradores fazem o passo 1 antes de qualquer um chegar ao passo 3; os dois vendem ✗.

**NARRAÇÃO:**
Agora, a correção da condição de corrida, em SQL. Primeiro, a versão errada, em três passos. Um: o programa lê o estoque do produto sete, e recebe um. Dois: o programa decide "tem estoque, pode vender". Três: grava o estoque como zero.
Com dois compradores ao mesmo tempo, os dois podem fazer o passo um antes de qualquer um chegar ao passo três. E os dois vendem.

**TELA:** a versão em um passo:
```
UPDATE produtos SET estoque = estoque - 1
 WHERE id = 7 AND estoque > 0;
```
Duas respostas do terminal do PostgreSQL: "`UPDATE 1` → vendeu: confirma" · "`UPDATE 0` → nada mudou: 'esgotado'". Etiqueta: "nas bibliotecas: 'linhas afetadas'".

**NARRAÇÃO:**
Agora a versão em um passo: um update que diminui o estoque em um, só onde o id é sete e o estoque é maior que zero.
O banco faz a leitura, a condição e a gravação juntos, e não deixa as duas ordens se misturarem na mesma linha.
E a resposta diz quantas linhas mudaram. No terminal do PostgreSQL aparece update um, quando vendeu porque havia estoque, ou update zero, quando nada mudou porque o estoque já era zero. Nas bibliotecas de programação, o mesmo número vem como "linhas afetadas". O programa decide por ele: um, confirma a venda; zero, avisa "esgotado".

#### A4 — Tirar a conta pesada do caminho

**TELA:** o laço de eventos da seção 3, com uma conta pesada saindo dele por três portas: "thread de trabalho (Node: `worker_threads`)" · "outro processo" · "fila de trabalhos". Na terceira, uma lista: "gerar o PDF do pedido 123"; o servidor responde na hora "seu PDF está sendo gerado"; outro processo pega a tarefa. Etiqueta: "conta de segundos → fila".

**NARRAÇÃO:**
Por último, como tirar a conta pesada do caminho. No Node.js, ela sai do laço de eventos de três jeitos.
Uma thread de trabalho; no Node, o módulo worker threads.
Outro processo.
Ou uma fila de trabalhos. O servidor anota "gerar o PDF do pedido cento e vinte e três" numa lista, responde na hora "seu PDF está sendo gerado", e outro processo pega a tarefa e a executa. A fila é a saída mais comum quando a conta demora segundos.

**TELA:** um cuidado com o Python. Quatro threads de um processo CPython diante de uma única catraca com o rótulo "GIL": só uma passa por vez. Duas etiquetas: "espera (rede, disco) → threads ajudam ✓" · "conta pesada → threads não aceleram ✗ → vários processos (`multiprocessing`)". Pequeno: "versões recentes: variante sem a trava, ainda opcional".

**NARRAÇÃO:**
E um cuidado com o Python. No Python padrão, o CPython, uma trava chamada **GIL** deixa só uma thread executar código Python por vez.
Threads ajudam quando o programa espera, por rede ou disco. Mas não deixam conta pesada mais rápida. Para conta pesada em paralelo, o caminho é usar vários processos, com o módulo multiprocessing.
Versões recentes do Python oferecem uma variante sem essa trava, ainda opcional.

### 8. Com a IA (≈ 1 min 30 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (ou a IA que você usa), com o selo "demonstração · a IA executa, você julga". O pedido: "Classifique cada trabalho como espera ou cálculo: (a) buscar o frete numa API, (b) gerar a miniatura de uma foto, (c) ler o pedido no banco. Depois, escreva em Python assíncrono a rota que faz (a) e (c)." A resposta (exemplo): "(a) espera ✓ · (b) cálculo ✓ · (c) espera ✓" e o código "async def rota(): frete = requests.get(url_frete) …". O trecho `requests.get` ganha o halo de alerta: "chamada que bloqueia dentro do código assíncrono → segura o laço de eventos".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. Aqui, o Claude Code; o pedido é o mesmo na IA que você usa.
O básico: peça que ela classifique cada trabalho, espera ou cálculo, e escreva a versão concorrente de uma rota.
A classificação veio certa: buscar o frete e ler o banco são espera; gerar a miniatura é cálculo. Mas olhe o código. Dentro da função assíncrona, ela usou uma chamada que bloqueia para buscar o frete. É o primeiro erro típico: essa chamada trava o laço de eventos sem ninguém perceber, porque com um usuário só tudo funciona. Lembre a regra de ouro da aula: nunca segure a thread. Peça a versão que não bloqueia.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Escreva a venda do último item do produto 7 e um teste que prove que dois compradores não levam o mesmo item." A resposta (exemplo): "1 · SELECT estoque … → 1 · 2 · se estoque > 0 · 3 · UPDATE … SET estoque = 0" e o teste "comprar(); comprar(); verificar estoque == 0". Marcas em tinta: "ler, decidir e gravar em 3 passos → um UPDATE com `AND estoque > 0`, e ler as linhas afetadas (A3)" · "teste em sequência: a corrida nunca aparece → disparar os dois ao mesmo tempo". Depois, um terceiro balão da IA: "para gerar os PDFs mais rápido, use threads no Python". Ele ganha ✗: "conta pesada + GIL → processos ou fila (A4)".

**NARRAÇÃO:**
Agora, aprofundando. Peça a venda do último item e um teste que prove que dois compradores não levam o mesmo item.
Dois erros típicos. O estoque lido, decidido e gravado em três passos: é a condição de corrida. A correção é a do A três: um update só, com a condição estoque maior que zero, e ler quantas linhas mudaram. Update um, vendeu; update zero, esgotado.
E o teste manda os dois pedidos um depois do outro. Em sequência, a corrida nunca aparece, e o teste passa com o código errado. O teste precisa disparar os dois ao mesmo tempo.
Por último, ela sugere threads no Python para gerar PDFs mais rápido. Gerar PDF é conta pesada, e, pelo A quatro, a trava do Python padrão não deixa threads fazerem conta em paralelo. O caminho é usar vários processos, ou uma fila.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: concorrência é organizar várias tarefas no mesmo período; paralelismo é executá-las no mesmo instante. Servidores passam a maior parte do tempo esperando, por isso vivem de concorrência.
Na próxima aula: o caminho completo de um clique, do celular até o banco de dados e de volta.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (14 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um servidor em Node.js atende bem, até que entra uma rota nova que gera um PDF de 300 ms no próprio processo. A partir daí, todas as rotas ficam lentas, até as mais simples. Por quê, e o que fazer? (→ §3, A4)
2. Um servidor passa 90% do tempo de cada requisição esperando o banco de dados. O que ajuda mais a atender mais gente: mais núcleos ou mais concorrência? (→ §3, A1)
3. Um teste clica duas vezes, uma depois da outra, em "comprar" o último item, e passa: só uma compra entra. Isso prova que não há condição de corrida? Como testar de verdade? (→ §5, §8, A3)

<details><summary>Respostas</summary>

1. O laço de eventos tem uma única thread executando o código. Enquanto ela gera o PDF, nenhuma outra requisição avança. A geração do PDF vai para outro processo, outra thread ou uma fila de trabalhos; o laço só dispara e espera. (§3; como tirar a conta do laço: A4)
2. Mais concorrência: enquanto uma requisição espera o banco, o servidor avança outra. Mais núcleos ajudariam se o gargalo fosse cálculo. (§3; a conta: A1)
3. Não. Em sequência, o segundo pedido já lê o estoque zerado; a corrida só aparece quando os dois leem antes de qualquer um gravar. O teste precisa disparar os dois pedidos ao mesmo tempo (em paralelo, com duas conexões ao banco) e conferir que só um vendeu. (§5, §8; a gravação condicional e como ler o resultado: A3)
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Classifique cada tarefa como "mais espera" ou "mais cálculo", e diga se ela pede concorrência ou paralelismo:
   - um chat mantendo 10 mil pessoas conectadas;
   - converter mil fotos para um tamanho menor;
   - uma API que, a cada pedido, consulta o banco e um serviço de frete;
   - gerar o relatório de vendas do ano.
2. Com a IA que você usa (no piloto, o Claude Code), peça dois scripts: um que baixa 20 páginas da internet uma de cada vez, e outro que baixa as mesmas 20 de forma concorrente. Meça o tempo dos dois e explique a diferença **com as suas palavras** (o que esperar de cada um: A1).
3. Peça à IA para revisar a sua classificação do item 1. Onde vocês discordarem, decida você, com uma justificativa de uma linha.
4. Bônus (corrida): peça à IA um teste que dispara 10 compras **ao mesmo tempo** contra um estoque de 1 item, numa versão "ler, decidir, gravar" e numa versão com gravação condicional. Confira você quantas vendas cada versão aceitou (como ler a resposta do banco: A3).

## Frase-resumo

> **Concorrência é organizar várias tarefas; paralelismo é executá-las ao mesmo tempo. Servidor que espera pede concorrência; servidor que calcula pede paralelismo.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Concorrência | lidar com várias tarefas no mesmo período, alternando entre elas |
| Paralelismo | executar várias tarefas no mesmo instante, em executores diferentes |
| Núcleo | uma unidade do processador capaz de executar instruções por conta própria |
| Laço de eventos | modelo em que uma thread dispara as esperas e segue atendendo, sem ficar parada |
| Condição de corrida | erro em que o resultado depende da ordem em que tarefas concorrentes mexem no mesmo dado |
| Lei de Amdahl | o limite do paralelismo: a parte que não se divide define o ganho máximo (10% sequencial ⇒ no máximo 10× mais rápido) |
| Chamada bloqueante | uma chamada que prende a thread até terminar; no laço de eventos, trava todas as requisições do processo |
| Erlang | linguagem com processos próprios, muito leves, feita para muitas conexões ao mesmo tempo |
| Placa de vídeo (GPU) | processador com milhares de núcleos pequenos, ótimo para conta repetida e independente |
| Gravação condicional | uma única ordem ao banco que só altera o dado se uma condição for verdadeira (A3) |
| Fila de trabalhos | lista onde o servidor deixa tarefas demoradas para outro processo executar depois (A4) |
| GIL | trava do Python padrão que deixa só uma thread executar código Python por vez (A4) |
