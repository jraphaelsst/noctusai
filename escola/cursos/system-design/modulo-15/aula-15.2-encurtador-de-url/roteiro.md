# Aula 15.2 — Projeto: encurtador de URL

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~14,6 min de narração (≈ 2.563 palavras a ~175 palavras/min; sem teto de tempo, decisão do dono 2026-12-15), mais as pausas de interação; inclui a seção "Aprofundando" (≈ 1.382 palavras) e a seção "Com a IA" (≈ 315 palavras) |
| Objetivo | Ao final, o aluno aplica o roteiro da 15.1 num caso simples: estima pelo que machuca (armazenamento), calcula o tamanho do código pela tabela 62ⁿ, escolhe entre contador em base 62 e código aleatório com insert condicional pela regra "link privado → aleatório", decide entre 301 e 302 (e conta cliques por evento, sem linha quente) e refaz a conta com 10× de volume. |
| Pré-requisito | Aula 15.1 · 1.6 (301 × 302) · 5.5 (estimativas) · 6.6 (cache) · 11.5 (particionamento) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V27` (inteiro; em especial [11:01–14:32] perguntas e estimativas, [17:31–19:30] tabela 62ⁿ, [21:00–27:00] hash e colisão, [27:32–31:30] conversão de base, [32:31–37:00] enumeração e ofuscação, [40:31–43:00] contador central, [43:00–47:00] cache e 301 × 302) · RFC 9110 §15.4 (301, 302, 307, 308) · RFC 4648 §5 (base64 segura para URL) · docs do Postgres (`INSERT … ON CONFLICT DO NOTHING`, sequências) · documentação do Sqids (sucessor do Hashids, que avisa que a codificação não é segurança) · mapa v2, decisão #31 e flags da 15.2 · revisão 2026-12-05: caixa de ferramentas #31 (o redirecionamento mede: cada clique é um dado) e #10 (identificador público não enumerável); geradores criptográficos (Python `secrets`, Web Crypto `getRandomValues`) |
| Aplicação de referência | Bitly (real); na tela, um domínio de exemplo `exe.mp/` (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: partes A1–A6 (base 62 ida e volta, paradoxo do aniversário com conta, código do caminho aleatório com `secrets` e `ON CONFLICT … RETURNING`, contador durável e blocos, 301/302/307/308 conferidos com `curl -I`, contas de banda, cache e cliques); glossário +3; teste com ponteiros; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.
> O trilho de etapas (P15) fica no topo, com a etapa atual acesa.

### 1. Abertura (≈ 20 s)

**TELA:** um link longo, cheio de parâmetros, encolhe até virar `exe.mp/2tx`. Um dedo toca no link curto e o navegador pula para a página original.

**NARRAÇÃO:**
Um link enorme vira um link curto. Quem clica no curto vai parar no original.
Parece o sistema mais simples do mundo, e é por isso que ele aparece tanto em entrevista. **A simplicidade esconde três decisões**: o tamanho do código, como gerar o código sem repetir, e como redirecionar.

### 2. O que machuca: as contas (≈ 1 min)

**TELA:** estação "estimar o que machuca" acesa. Um guardanapo com a cadeia, linha por linha (valores de exemplo): "100 milhões de links/dia ÷ 86.400 s ≈ 1.160 escritas/s" · "× 10 leituras por escrita ≈ 11.600 leituras/s" · "× pico (2 a 10)" · "10 anos: 365 bilhões de linhas" · "× 100 bytes ≈ 36,5 TB". As duas últimas linhas ganham o halo de alerta; as de cima ficam neutras.

**NARRAÇÃO:**
O caso clássico vem com números assim: cem milhões de links novos por dia, dez leituras para cada escrita, guardar por dez anos, cerca de cem bytes por link.
Por segundo, isso dá perto de **mil cento e sessenta escritas** e **onze mil e seiscentas leituras**. E toda estimativa leva fator de pico: no horário cheio, multiplique por duas, por cinco, às vezes por dez.
Parece muito, mas não é o que machuca. Onze mil leituras por segundo, a maioria repetida, cabem numa camada de API com cache na frente.
O que machuca está na última linha: em dez anos, **trezentos e sessenta e cinco bilhões de linhas**, uns **trinta e seis terabytes**. É isso que justifica dividir os dados entre máquinas. O motivo de particionar é o armazenamento, não a vazão.

### 3. Quantos caracteres? A tabela 62ⁿ (≈ 1 min)

**TELA:** a tabela 62ⁿ (padrão P5), uma linha por quadro: "1 → 62" · "2 → 3.844" · "3 → 238 mil" · "4 → 14,8 milhões" · "5 → 916 milhões" · "6 → 56,8 bilhões" · "7 → 3,52 trilhões". Uma linha horizontal marca "365 bilhões". A linha 6 fica abaixo dela, em cinza; a linha 7 passa e acende. Ao lado, o alfabeto: "0–9 · A–Z · a–z = 62 símbolos". Depois, um botão "× 10": a linha horizontal sobe para "3,65 trilhões", passa a linha 7, que fica cinza, e a linha "8 → 218 trilhões" acende.

**NARRAÇÃO:**
O código usa dígitos, letras maiúsculas e minúsculas: sessenta e dois símbolos. Com um caractere, sessenta e duas combinações. Com dois, três mil oitocentas e quarenta e quatro. Cada caractere a mais multiplica por sessenta e dois.
Com seis, cinquenta e seis bilhões: não chega aos trezentos e sessenta e cinco. Com **sete**, três trilhões e meio. Sete caracteres atendem.
Um detalhe: existe uma base sessenta e quatro própria para URLs, com hífen e sublinhado. A base sessenta e dois não vem de uma proibição da URL. Vem do requisito: só letras e números.
E se o volume crescer dez vezes? Um bilhão de links por dia dá três trilhões e seiscentos e cinquenta bilhões em dez anos. Passa de sessenta e dois elevado a sete. A mesma tabela responde: **oito caracteres**. Refazer a conta com dez vezes mais é o teste mais barato de um desenho.

### 4. Gerar o código: dois caminhos e uma regra (≈ 1 min 35 s)

**TELA:** dois trilhos paralelos (padrão P3). Trilho de cima, "contador": um número `11157` passa por uma divisão por 62, com os restos `2`, `55`, `59` caindo um a um e virando `2`, `t`, `x`; resultado `2tx`. Logo atrás, os vizinhos `2tw`, `2ty` acendem em sequência, com a etiqueta "dá para adivinhar". Uma peça **Cache** rotulada "contador" pisca e reemite o mesmo número depois de uma troca de primário (✗ "repetiu", padrão P14). Trilho de baixo, "aleatório": um código sorteado vai ao **Banco de dados** com "insert se não existir"; a maioria entra direto; uma vez em dez, volta e sorteia de novo. Etiqueta: "após 10 anos, ~10% do espaço ocupado → ~1,1 tentativa". No fim, a regra em tinta: "link privado → aleatório".

**NARRAÇÃO:**
Primeiro caminho: **um contador**. Cada link novo ganha o próximo número, e o número é convertido para base sessenta e dois com divisões sucessivas. Onze mil cento e cinquenta e sete vira dois, t, x. Nunca repete, e o código começa curto.
O preço: é **enumerável**. Quem vê dois t x tenta dois t y e acha o link de outra pessoa. É o link adivinhável da aula quatro ponto um. Embaralhar o alfabeto com uma chave secreta, como faz a biblioteca Hashids, **esconde, mas não protege**: com amostras suficientes, dá para reverter, e a própria biblioteca sucessora avisa isso.
E o contador precisa ser durável. Um contador em memória com réplica assíncrona pode, numa troca de primário, entregar de novo um número já usado. Use uma sequência do banco, ou reserve blocos de números para cada servidor.
Segundo caminho: **código aleatório** de sete caracteres. Colisão existe, sim, e cedo. Mas resolve barato: você tenta inserir **só se o código não existir**, numa operação só, sem ler antes. Se colidiu, sorteia outro. Depois de dez anos, o espaço está uns dez por cento ocupado: em média, **uma vírgula uma tentativa** por link.
A regra que decide: **link privado, use aleatório**. Link público e curtíssimo, o contador serve.

### 5. Redirecionar: 301 ou 302 (≈ 1 min 15 s)

**TELA:** linhas de vida (padrão P13), duas sequências lado a lado. À esquerda, "301": o navegador pergunta uma vez ao **Servidor (API)**, guarda a resposta e, nas próximas vezes, pula direto para o destino; o servidor fica em cinza. À direita, "302": cada clique passa pelo servidor, que consulta o **Cache**, registra um evento "link clicado" e redireciona. Embaixo: "Cache-Control ajusta os dois" · "307 e 308 também existem". Depois, um link do lado "301" vira golpe (halo de alerta): o servidor troca o destino, mas os navegadores que guardaram a resposta continuam indo ao destino antigo (✗ "não dá para corrigir", P14). Do lado "302", o evento "link clicado" cai numa **Fila** e um **worker** soma os cliques por minuto; uma linha riscada ao lado: "UPDATE cliques = cliques + 1 na linha do link".

**NARRAÇÃO:**
O código **trezentos e um** diz ao navegador: mudou de vez, guarde. Nos próximos cliques, ele nem passa pelo seu servidor. Menos carga para você.
O **trezentos e dois** diz: por enquanto está lá. Cada clique passa pelo seu servidor. Mais carga, mas você **vê cada clique**: conta, mede, pode expirar o link ou derrubar um link de golpe.
Por isso, encurtadores comerciais preferem o trezentos e dois. E o cache dá conta dessa carga: ele descobre sozinho, por popularidade, quais links estão quentes.
O trezentos e um tem ainda um custo escondido: o navegador pode guardar a resposta por muito tempo. Se o link virar golpe, quem já clicou continua indo ao destino antigo, e você não tem como corrigir.
E como contar os cliques? Não some um na linha do link a cada clique: quando um link viraliza, milhares de cliques por segundo disputam a mesma linha. Registre o evento "link clicado" numa fila, sem esperar, e some depois. **Cada clique vira um dado**, e o redirecionamento continua rápido.

### 6. O que você abre mão (≈ 20 s)

**TELA:** três pares de pratos de balança: "contador: curto × adivinhável" · "aleatório: seguro × sempre 7 caracteres" · "302: medir × mais carga".

**NARRAÇÃO:**
O contador entrega códigos curtos e paga em previsibilidade. O aleatório entrega segurança e paga com sete caracteres desde o primeiro link. O trezentos e dois entrega controle e paga em carga.

### 7. Da prática (≈ 40 s)

**TELA:** o quadro "arquitetura atual" completo: **Cliente** → **Balanceador** → **Servidor (API)** ×3 → **Cache** → **Banco de dados** com partições P0, P1, P2. Ao lado, uma peça "contador" com o rótulo "sequência durável".

**NARRAÇÃO:**
Quem treina esse caso para entrevista repete um alerta: a maioria tropeça na geração do código, não no desenho. E a tabela de potências de sessenta e dois é o que mostra raciocínio.
O caminho que se vê com mais frequência é contador em memória com ofuscação. Aqui você aprendeu os dois caminhos, com o defeito de cada um e a regra para escolher.
Antes de responder, pergunte ao entrevistador: os links podem ser privados? A resposta muda a sua escolha.

### 8. Aprofundando (≈ 7 min 55 s)

**TELA:** o quadro "arquitetura atual" do encurtador, em tamanho menor, com seis lupas pequenas espalhadas: sobre o código `2tx` (A1), sobre o sorteio (A2, A3), sobre o contador (A4), sobre a seta de redirecionamento (A5) e sobre o guardanapo das contas (A6).

**NARRAÇÃO:**
Até aqui, o básico: as contas, o tamanho do código, os dois caminhos para gerá-lo e o redirecionamento. Agora, vamos fazer cada uma dessas peças funcionar de verdade, com a conta, o comando e o código.

#### A1 — Converter para base 62 e voltar, passo a passo

**TELA:** o alfabeto em fila, com o valor embaixo de cada símbolo: "`0–9` → 0 a 9 · `A–Z` → 10 a 35 · `a–z` → 36 a 61". Depois, a divisão em escada, linha por linha:

```
200.000 ÷ 62 = 3.225   resto 50
  3.225 ÷ 62 =    52   resto  1
     52 ÷ 62 =     0   resto 52
```

Uma seta sobe pelos restos, de baixo para cima: "52, 1, 50 → `q`, `1`, `o` → **`q1o`**". Em seguida, a volta: "62⁰ = 1 · 62¹ = 62 · 62² = 3.844" e a soma "`q1o` = 52 × 3.844 + 1 × 62 + 50 × 1 = 199.888 + 62 + 50 = **200.000**". No fim, a leitura errada, de cima para baixo, aparece com ✗ (P14): "`o1q`".

**NARRAÇÃO:**
Primeiro, a conversão que a aula mostrou de passagem. O alfabeto vai nesta ordem: os dígitos valem de zero a nove, as maiúsculas de dez a trinta e cinco, e as minúsculas de trinta e seis a sessenta e um.
A ida, do número para o código: divida por sessenta e dois e guarde o resto. Repita com o quociente até ele chegar a zero.
Com duzentos mil: dividido por sessenta e dois dá três mil duzentos e vinte e cinco, resto cinquenta. Três mil duzentos e vinte e cinco dividido por sessenta e dois dá cinquenta e dois, resto um. Cinquenta e dois dividido por sessenta e dois dá zero, resto cinquenta e dois.
Agora leia os restos **de baixo para cima**: cinquenta e dois, um, cinquenta. Isso vira q minúsculo, um, o minúsculo. O código é q, um, o.
A volta, do código para o número: cada posição vale uma potência de sessenta e dois, da direita para a esquerda. Um, sessenta e dois, três mil oitocentos e quarenta e quatro. Então q, um, o vale cinquenta e dois vezes três mil oitocentos e quarenta e quatro, mais um vezes sessenta e dois, mais cinquenta. Dá duzentos mil, o número de onde você partiu.
O erro mais comum é ler os restos de cima para baixo, o que daria o, um, q. Por isso, confira sempre fazendo a volta.

#### A2 — Colisão: por que aparece cedo, e por que não assusta

**TELA:** um salão com pessoas entrando, cada uma com uma data de aniversário no peito. Na 23ª pessoa, duas datas iguais acendem: "23 pessoas → mais provável que sim do que não". Depois, a fórmula: "primeira colisão provável (50%) ≈ **1,18 × √N** sorteios". O guardanapo: "7 caracteres: N = 62⁷ ≈ 3,52 trilhões · √N ≈ 1,88 milhão · × 1,18 ≈ **2,2 milhões** de links → primeiro dia do caso da aula". Em seguida, uma segunda fórmula: "fração ocupada p → tentativas em média = **1 ÷ (1 − p)**", e uma tabela curta: "10% → 1 ÷ 0,9 ≈ 1,11" · "50% → 2 → hora de ganhar um caractere".

**NARRAÇÃO:**
Na aula, eu disse que, no caminho aleatório, a colisão aparece cedo. Quão cedo?
Sorteando códigos num espaço de N valores, a primeira colisão fica provável depois de uns um vírgula dezoito vezes a raiz de N sorteios. Isso é o **paradoxo do aniversário**: numa sala com só vinte e três pessoas, já é mais provável que duas façam aniversário no mesmo dia do que não.
Com sete caracteres, N é sessenta e dois elevado a sete, uns três trilhões e meio. A raiz disso é perto de um milhão e oitocentos e oitenta mil. Vezes um vírgula dezoito, uns dois milhões e duzentos mil links. No caso da aula, com cem milhões de links por dia, isso acontece no primeiro dia. Por isso o desenho **tem** de tratar colisão.
Mas tratar é barato, e essa é outra conta. Se uma fração p do espaço já está ocupada, cada sorteio colide com chance p. O número médio de tentativas é um dividido por um menos p.
Com dez por cento ocupado, um dividido por zero vírgula nove: perto de uma vírgula uma tentativa. Com metade ocupada, duas tentativas. Aí é hora de ganhar um caractere.

#### A3 — O código do caminho aleatório

**TELA:** duas peças lado a lado. À esquerda, "o sorteio":

```python
import secrets
codigo = "".join(secrets.choice(ALFABETO) for _ in range(7))
```

com a etiqueta "no navegador ou no Node: `crypto.getRandomValues`". Abaixo, um atalho riscado (P14): "byte aleatório % 62", com a régua "0 a 255 · 256 não é múltiplo de 62 → os primeiros símbolos saem mais vezes (viés)". E outro riscado: "`random` comum → previsível". À direita, "a gravação":

```sql
INSERT INTO links (codigo, destino) VALUES ($1, $2)
ON CONFLICT (codigo) DO NOTHING
RETURNING codigo;
```

com duas saídas: "voltou 1 linha → gravou ✓" · "voltou 0 linhas → colidiu → sorteia outro". Embaixo, a coluna `codigo` com o cadeado "UNIQUE (aula 12.1 §4)". Por fim, duas linhas de vida riscadas: as duas fazem "SELECT: não existe" e as duas tentam gravar (condição de corrida, aula 12.1).

**NARRAÇÃO:**
O caminho aleatório tem duas peças, e as duas têm uma armadilha.
A primeira é o sorteio. Ele precisa de um gerador **criptográfico**. Em Python, use o módulo **secrets**, que existe para isso: sorteie um símbolo do alfabeto sete vezes. No navegador ou no Node, a função é a getRandomValues.
A armadilha aqui é um atalho comum: pegar um byte aleatório e tirar o resto da divisão por sessenta e dois. Um byte vai de zero a duzentos e cinquenta e cinco, e duzentos e cinquenta e seis não é múltiplo de sessenta e dois. Então os primeiros símbolos saem um pouco mais vezes. Isso se chama **viés**. A função do secrets já resolve isso para você.
E o aleatório comum da linguagem é previsível: quem vê saídas suficientes consegue prever as próximas.
A segunda peça é a gravação, numa operação só. A coluna do código precisa de uma **restrição de unicidade**: o banco recusa um segundo código igual. No Postgres, o comando da tela insere e, se o código já existir, não faz nada. O final dele pede de volta o código gravado.
Se voltou uma linha, gravou. Se não voltou **nenhuma**, colidiu: sorteie outro e tente de novo.
A armadilha é ler antes para ver se existe, e só depois inserir. Entre as duas operações, abre-se a janela da condição de corrida: duas requisições leem "não existe", e as duas tentam gravar o mesmo código.

#### A4 — O contador durável, na prática

**TELA:** três quadros em sequência. Quadro 1, "sequência do banco":

```sql
CREATE SEQUENCE links_seq;
SELECT nextval('links_seq');
```

com o log do banco ao lado, gravando a sequência junto com os links, e uma régua de números com buracos: "41, 42, 44, 45" e a etiqueta "buraco ✓ · repetição ✗". Quadro 2, "blocos de números": três **Servidores (API)**, cada um com uma faixa ("1–1.000", "1.001–2.000", "2.001–3.000") reservada com um único `UPDATE` no contador central; um servidor cai e o resto da faixa vira cinza: "perdidos = buraco, nunca repetição". Quadro 3, "contador em memória com réplica assíncrona": o primário entrega até 5.000; a réplica só tinha até 4.990; o primário cai, a réplica assume e entrega 4.991 a 5.000 de novo (✗ "repetiu", P14). A restrição `UNIQUE` na coluna `codigo` acende como rede de segurança: "repetição → erro, não link para o destino errado".

**NARRAÇÃO:**
Agora o outro caminho, o contador. Na aula eu disse: ele precisa ser durável. Na prática, há duas formas.
A primeira é a **sequência do banco**. No Postgres, você cria uma sequência e pede o próximo número com a função nextval. A sequência é gravada no log do banco junto com os próprios links. Então ela tem a mesma garantia que eles: sobrevive a reinício e, com replicação síncrona, a uma troca de primário.
Ela pode **pular** números. Uma transação que pegou um número e falhou não o devolve. Para um encurtador, buraco não é problema. Problema é repetição.
A segunda forma resolve outro incômodo. Pedir ao banco um número por link põe todo o tráfego de escrita numa peça só. A saída são **blocos de números**: cada servidor reserva uma faixa, por exemplo mil números de uma vez, com uma única atualização no contador central, e gasta essa faixa sozinho, em memória. Se o servidor cair, os números que sobraram se perdem. Viram buraco, nunca repetição.
E por que o contador em memória com réplica assíncrona repete? Imagine: o primário entregou até o número cinco mil, mas a réplica só tinha recebido até o quatro mil novecentos e noventa quando ele caiu. A réplica vira primário e entrega de novo do quatro mil novecentos e noventa e um ao cinco mil. Os links com esses códigos já estão gravados no banco, que é outra peça. O código repete.
A restrição de unicidade na coluna do código é a rede de segurança: ela transforma essa repetição num erro, em vez de um link que leva ao destino errado.

#### A5 — Os quatro redirecionamentos, e como ver qual o servidor manda

**TELA:** uma tabela 2 × 2: linhas "permanente" e "temporário"; colunas "pode trocar POST por GET" e "não pode trocar o método". Células: "301" · "308" · "302" · "307". Etiqueta: "RFC 9110". Ao lado: "link curto = sempre GET → 302 ≈ 307 e 301 ≈ 308". Um cartão: "quanto tempo o navegador guarda = `Cache-Control` (aula 1.6 §5) · 301 sem `Cache-Control` → pode ficar guardado por tempo indefinido". Depois, um terminal:

```
$ curl -I https://exe.mp/2tx
HTTP/2 302
location: https://…
cache-control: …
```

com as três linhas destacadas, uma por vez: "o código" · "o destino" · "quanto tempo pode ser guardado". Por fim: "`curl -IL` → segue os saltos e mostra cada um".

**NARRAÇÃO:**
Na aula, você viu o trezentos e um e o trezentos e dois. Na verdade, a especificação do HTTP define quatro redirecionamentos.
Dois são permanentes: o trezentos e um e o trezentos e oito. Dois são temporários: o trezentos e dois e o trezentos e sete.
A diferença entre os pares é o método. Com trezentos e um e trezentos e dois, o navegador pode trocar um POST por um GET ao seguir o destino. É um comportamento histórico. Com trezentos e sete e trezentos e oito, não pode: o POST continua POST.
Para um link curto, que é sempre um GET, o trezentos e dois e o trezentos e sete têm o mesmo efeito. O trezentos e um e o trezentos e oito também.
E quanto tempo o navegador guarda a resposta quem decide é o cabeçalho **Cache-Control**. Um trezentos e um sem esse cabeçalho pode ficar guardado por tempo indefinido.
Como ver o que um servidor manda? Com o comando curl, menos i maiúsculo, que mostra só o cabeçalho da resposta. Leia três linhas: a primeira, com o código; a linha location, com o destino; e a linha cache-control, com quanto tempo a resposta pode ser guardada.
Com menos i l, o curl segue os redirecionamentos e mostra cada salto.

#### A6 — As outras contas do encurtador: banda, cache e cliques

**TELA:** um guardanapo (valores de exemplo, sobre o caso da aula), com três contas, uma por vez: "**banda**: resposta 302 ≈ 500 B (cabeçalhos) × 11.600/s ≈ 5,8 MB/s × 8 ≈ **46 Mbps** → não machuca" · "**cache**: 1% de 365 bilhões = 3,65 bilhões × 100 B ≈ **365 GB** → poucas máquinas de cache (aula 6.6 §2)" · "**cliques**: link viral, 5.000 cliques/s → 5.000 `UPDATE`/s na mesma linha, cada um esperando a trava do anterior ✗ · com fila + worker por minuto → **1** `UPDATE`/min (`cliques = cliques + 300.000`) ✓ · evento bruto guardado para relatórios (aula 13.2)".

**NARRAÇÃO:**
Por último, três contas que a aula não precisou fazer em voz alta. Os valores são de exemplo, sobre o caso da aula.
A banda. Uma resposta trezentos e dois tem uns quinhentos bytes, só cabeçalhos. Onze mil e seiscentas respostas por segundo vezes quinhentos bytes dá uns cinco vírgula oito megabytes por segundo. Vezes oito, uns quarenta e seis megabits. É pouco. No encurtador, a banda não machuca, e por isso ela nem apareceu na narração principal.
A memória do cache. Se um por cento dos trezentos e sessenta e cinco bilhões de links recebe quase todos os cliques, são três bilhões e seiscentos e cinquenta milhões de links, vezes cem bytes: uns trezentos e sessenta e cinco gigabytes. Cabe em poucas máquinas de cache. E o cache aprende sozinho quais são esses links, porque ele guarda o que foi pedido.
Os cliques. Um link viral com cinco mil cliques por segundo faria cinco mil atualizações por segundo na **mesma linha**, cada uma esperando a trava da anterior. Com o evento na fila e um worker que soma por minuto, essa linha recebe **uma** atualização por minuto, somando trezentos mil de uma vez. E o evento bruto fica guardado para os relatórios.

### 9. Com a IA (≈ 1 min 50 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code, o exemplo do curso, com a etiqueta "qualquer assistente serve". O pedido, em texto: "Estou projetando um encurtador de URL: 100 milhões de links novos por dia, guardados por 10 anos, e alguns links são privados. Quantos caracteres o código precisa ter, contador ou aleatório, e 301 ou 302? Mostre as contas." A resposta da IA, curta: "100 milhões × 365 × 10 = 365 bilhões de links · 62⁶ ≈ 56,8 bilhões → não cabe · 62⁷ ≈ 3,52 trilhões → 7 caracteres · há link privado → código aleatório · 302, para ver cada clique". Ao lado, o cartão "confira": "a conta bate com a tabela 62ⁿ da §3? ✓" · "seguiu a regra 'link privado → aleatório'? ✓" · "o 302 veio com o motivo certo? ✓".

**NARRAÇÃO:**
Agora, a aula inteira feita com uma IA. O exemplo do curso é o Claude Code, mas qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Passe os números do caso e peça as três decisões da aula, com as contas: quantos caracteres, contador ou aleatório, trezentos e um ou trezentos e dois.
Ela devolve: trezentos e sessenta e cinco bilhões de links em dez anos. Seis caracteres dão uns cinquenta e sete bilhões, não cabe. Sete dão uns três trilhões e meio, cabe. Como há link privado, código aleatório. E trezentos e dois, para ver cada clique.
Confira com a aula: a conta bate com a tabela de potências de sessenta e dois; a escolha segue a regra "link privado, aleatório"; e o trezentos e dois vem com o motivo certo. Aqui ela acertou. O seu trabalho foi conferir, não acreditar.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. O pedido: "Agora escreva, em Python com Postgres, o caminho aleatório: o sorteio do código, a gravação sem duplicar e o redirecionamento. E converta 200.000 para base 62." A resposta da IA aparece, e quatro trechos ganham marca de falha (P14), um por vez, cada um com a correção ao lado: "`random.choice(ALFABETO)`" → "`secrets.choice` (A3)" · "`SELECT` para ver se existe, depois `INSERT`" → "`INSERT … ON CONFLICT (codigo) DO NOTHING RETURNING codigo` (A3)" · "`redirect(destino, 301)  # melhor desempenho`" → "302, se o produto conta cliques; confira com `curl -I` (A5)" · "200.000 → `o1q`" → "`q1o`: restos de baixo para cima; a volta de `o1q` dá 192.314 (A1)".

**NARRAÇÃO:**
Agora, o aprofundado. Peça o código do caminho aleatório, com o sorteio, a gravação e o redirecionamento, e a conversão de duzentos mil para base sessenta e dois. Revise com as partes do Aprofundando. Quatro erros típicos aparecem nesse nível.
O sorteio: ela usa o aleatório comum da linguagem. Para link privado, o gerador precisa ser **criptográfico**, o secrets da parte A3. O aleatório comum é previsível.
A gravação: é comum a IA ler para ver se o código existe e só depois inserir. Entre as duas operações, outra requisição pode gravar o mesmo código. O insert condicional resolve numa operação só; se não voltar nenhuma linha, sorteie outro.
O redirecionamento: ela costuma escolher o trezentos e um "por desempenho". Pergunte se o produto precisa contar cliques, e confira com o curl o código que o servidor manda de verdade.
E a conversão: ela devolve o, um, q. Leu os restos de cima para baixo. Faça a volta, como na parte A1: o, um, q não dá duzentos mil.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o armazenamento é o que machuca; sete caracteres atendem; contador é curto e adivinhável, aleatório com insert condicional é seguro; e o trezentos e dois te deixa ver cada clique.
Na próxima aula: o feed de uma rede social e o problema do fan-out.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O seu encurtador cresce dez vezes: 1 bilhão de links por dia, guardados por 10 anos. Os 7 caracteres ainda servem? Mostre a conta. (→ §2, §3)
2. Um colega diz: "embaralhei o alfabeto com uma chave secreta, então os links privados estão protegidos". O que está errado? (→ §4)
3. Um cliente quer saber quantas pessoas clicaram em cada link, e um dos links dele vai viralizar. Você responde com 301 ou 302? E como conta os cliques sem travar o banco? (→ §5, A6)

<details><summary>Respostas</summary>

1. Não (§3). 10 anos dão ~3,65 trilhões de links, mais que 62⁷ ≈ 3,52 trilhões. Com 8 caracteres, 62⁸ ≈ 218 trilhões: o espaço fica menos de 2% ocupado, e o código aleatório quase nunca colide.
2. Embaralhar é ofuscação (§4), não segurança: com amostras, dá para reverter a sequência. Link privado pede código aleatório de alta entropia (ou login).
3. 302 (§5): cada clique passa pelo servidor, que pode registrar e contar. Com 301, o navegador guarda o destino e os próximos cliques não chegam até você. Para contar, registre um evento por clique numa fila e some depois; somar um na mesma linha a cada clique faz milhares de requisições disputarem a mesma linha (A6).
</details>

---

## Exercício (≈ 25 min, fora do vídeo)

1. Refaça as contas com os seus números: 10 milhões de links por dia, 20 leituras por escrita, guardar por 5 anos. Quantos caracteres você precisa? O que machuca agora?
2. Converta à mão o número 1.000.000 para base 62 (alfabeto `0–9`, `A–Z`, `a–z`). Depois peça à IA que você usa (no piloto, o Claude Code) para escrever a conversão e confira com o seu resultado.
3. Escreva a instrução de "inserir só se o código não existir" no banco que você conhece (no Postgres: `INSERT … ON CONFLICT DO NOTHING`) e explique por que ela dispensa a leitura antes. Peça à IA o gerador do código aleatório e confira se ela usa um gerador criptográfico.
4. Decida: o seu encurtador terá links privados? Escolha contador ou aleatório e justifique em duas frases.

## Frase-resumo

> **No encurtador, o que machuca é o armazenamento; link privado pede código aleatório com insert condicional, e o 302 te deixa ver cada clique.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Base 62 | escrever números com 62 símbolos (0–9, A–Z, a–z) |
| Tabela 62ⁿ | quantos códigos diferentes cabem em n caracteres de base 62 |
| Contador | gerador que entrega números em sequência, sem repetir |
| Enumerável | quando, vendo um código, dá para adivinhar os vizinhos |
| Ofuscação | esconder um padrão sem protegê-lo de verdade (Hashids) |
| Insert condicional | gravar só se a chave ainda não existir, numa operação atômica |
| Paradoxo do aniversário | colisões aleatórias aparecem bem antes do que a intuição diz |
| 301 × 302 | redirecionamento permanente (o navegador guarda) × temporário (cada clique passa pelo servidor) |
| Gerador criptográfico | fonte de aleatoriedade imprevisível, própria para códigos e tokens que não podem ser adivinhados |
| Linha quente | uma linha do banco que muitas requisições querem alterar ao mesmo tempo, e que vira fila de espera |
| Sequência (do banco) | contador durável que o próprio banco guarda (no Postgres, `nextval`); não repete, mas pode pular números |
| Bloco de números | faixa de ids que um servidor reserva de uma vez no contador central e gasta sozinho, sem pedir um por um |
| 307 × 308 | as versões de 302 e 301 que proíbem o navegador de trocar o método (um POST continua POST) |
