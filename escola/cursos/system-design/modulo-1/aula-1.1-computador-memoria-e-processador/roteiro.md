# Aula 1.1 — Computador, memória e processador

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~12,0 min de narração (≈ 2.098 palavras a ~175 palavras/min), sem teto, mais as pausas de interação |
| Objetivo | Ao final, o aluno explica por que a memória é rápida e o disco é lento, e o que isso muda num sistema: o que fica em memória, o que precisa chegar ao disco e por que o cache existe; e sabe que todo número guardado tem tamanho fixo (e um limite), escolhendo 64 bits para identificadores e contadores que só crescem. |
| Pré-requisito | Módulo 0 |
| Fontes (internas, não narradas) | S3 L03 (fase 1, tópicos 1 a 3) · S3 insights I1-17, I1-20 · ordens de grandeza de latência de memória, SSD e HD (conhecimento consolidado de arquitetura de computadores; tabela "latency numbers every programmer should know", valores atualizados) · DDIA cap. 1 (durabilidade) · *Ariane 5 Flight 501 Failure*, relatório da comissão de inquérito (J. L. Lions, 1996: estouro na conversão do viés horizontal, BH, para inteiro de 16 bits) · E1, vídeo `E1:V35` [02:10–04:18] (fração que não cabe em binário) · E1, vídeo `E1:V30` [09:50–10:12] (inteiro de 16 bits) · E1, vídeo `E1:V22` [26:04–27:31] (contador de 8 bits) · versões precisas: relatório da comissão de inquérito do Ariane 501 (Lions, 1996: estouro na conversão de 64 bits para inteiro de 16 bits, unidade inercial desligada) · Leveson e Turner (1993), "An Investigation of the Therac-25 Accidents" (variável de 1 byte incrementada em vez de receber valor fixo: a cada 256 passagens virava 0 e a checagem era pulada) · IEEE 754 (0,1 sem representação binária exata) · Redis pela rede no mesmo data center ≈ 0,1–0,5 ms (a escada de latências segue a tabela padrão, não a do vídeo) · caso público do contador de visualizações do YouTube passado para 64 bits (2014; anúncio público da plataforma) · caixa de ferramentas #43 (contadores e identificadores em 64 bits) e #26 (dinheiro nunca em ponto flutuante) · checagem de fatos 2026-12-15: relatório da comissão de inquérito do Ariane 501 (4/6/1996; BH em ponto flutuante de 64 bits → inteiro de 16 bits com sinal; função herdada do Ariane 4), https://www.cs.toronto.edu/~krj/courses/2307/disasters/ariane5rep.html (lido 2026-12-15) · Leveson e Turner (1993), Therac-25: variável Class3 de 1 byte, zera a cada 256ª passagem e a checagem do colimador é pulada, https://www.se.rit.edu/~swen-342/resources/Leveson,%20Turner%20-%20An%20Investigation%20of%20the%20Therac-25%20Accidents%20-%20IEEE%20Computer%20v26n7%20-%201993-07.pdf (lido 2026-12-15) · YouTube, dez./2014: passou de 2.147.483.647 visualizações; contador já trocado para 64 bits "a couple months ago", https://www.pbs.org/newshour/arts/gangnam-style-music-video-exceeds-youtubes-view-limit (lido 2026-12-15) |
| Aplicação de referência | buscador do Google (respostas vindas da memória), real · script que lê um CSV grande, simulado · Ariane 5 (1996) e Therac-25 (anos 1980), casos históricos reais, só como exemplos de número que não cabe (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. Banco completo (14 perguntas com gabarito, mapa do assunto e objetivos) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): nova seção "Todo número tem tamanho" (16 bits do Ariane 5, contador de 8 bits do Therac-25, 0,1 em binário); cache pela rede em 0,1–0,5 ms no "Da prática" · revisão de precisão (arquiteto), 2026-12-04 (Ariane 5: o valor convertido era o viés horizontal, BH, segundo o relatório da comissão de inquérito do voo 501, 1996) · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): caches dentro do processador (a mesma ideia em cada nível); inteiro de 32 bits e o caso do contador de visualizações (identificadores e contadores em 64 bits); bloco novo "Com a IA"; teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (medir sem o cache do sistema, a conta dos bits e os tipos do banco, 0,1 + 0,2 e dinheiro, "memória" do celular); exercício corrigido (o arquivo recém-gerado já está no cache do sistema, então a primeira leitura também saía rápida); teste com ponteiros; narração sem mudança (1.035 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas barras de progresso lado a lado. À esquerda, "buscar na internet": enche quase na hora. À direita, "ler uma planilha grande no meu computador": avança devagar. Nota embaixo: "valores de exemplo".

**NARRAÇÃO:**
Você digita uma pergunta num buscador e a resposta aparece em menos de um segundo, depois de vasculhar um índice de bilhões de páginas.
Um script simples, que lê uma planilha grande no seu próprio computador, pode demorar mais do que isso.
Boa parte da diferença está em **onde o dado está na hora em que ele é lido**.

### 2. O conceito: as três partes que importam (≈ 40 s)

**TELA:** um computador se abre em três blocos: **Processador (CPU)**, **Memória (RAM)** e **Disco (SSD ou HD)**. Uma seta leva um dado do Disco para a Memória, e outra da Memória para o Processador. Depois a máquina "desliga": a Memória fica vazia, o Disco continua cheio.

**NARRAÇÃO:**
Para pensar em sistemas, um computador tem três partes que importam.
O **processador**, ou CPU, executa as instruções do programa.
A **memória**, ou RAM, é a mesa de trabalho: guarda o que os programas estão usando agora.
O **disco**, hoje quase sempre um SSD, às vezes um HD, é o armário. Guarda tudo o que precisa continuar existindo.
E aqui está a diferença que muda tudo. A memória é **volátil**: desligou a máquina, o conteúdo some. O disco é **persistente**: o dado continua lá amanhã.
O processador não trabalha direto no disco. Para usar um dado guardado, o sistema primeiro copia esse dado do disco para a memória. Só então o processador consegue trabalhar com ele.

### 3. Por que a memória é tão mais rápida (≈ 1 min 5 s)

**TELA:** uma régua de tempo. Primeiro uma marca pequena colada no Processador: "cache do processador ~1–10 ns". Depois três marcas: Memória "~100 ns", SSD "~100 µs", HD "~10 ms". Depois a régua vira escala humana: "se a memória levasse 1 segundo…" → SSD "~17 minutos" → HD "mais de 1 dia". Nota: "ordens de grandeza, valores de exemplo".

**NARRAÇÃO:**
Quanto mais rápida? Os números mudam de máquina para máquina; guarde a ordem de grandeza.
Buscar um dado na memória leva perto de cem nanossegundos. Um nanossegundo é um bilionésimo de segundo.
Ler um bloco num lugar qualquer de um SSD leva perto de cem microssegundos: umas mil vezes mais.
Num HD, com disco girando e braço que se move, perto de dez milissegundos: umas cem mil vezes mais que a memória.
Em escala humana fica mais fácil. Se buscar na memória levasse um segundo, ler do SSD levaria uns dezessete minutos. E ler do HD, mais de um dia.
O motivo é físico. A memória responde por sinal elétrico, pertinho do processador. O SSD lê chips de memória flash em blocos. O HD ainda depende de peças que se movem.
E a mesma ideia se repete dentro do próprio processador: ele tem memórias pequenas e ainda mais rápidas, de poucos nanossegundos, que guardam o que acabou de ser usado.
E ler em sequência, um bloco atrás do outro, é bem mais rápido do que pular de lugar em lugar. Por isso bancos de dados gravam em sequência.

### 4. Exemplo real: o buscador e a planilha (≈ 40 s)

**TELA:** à esquerda, várias máquinas, cada uma com um pedaço do índice dentro do bloco Memória e a peça **Busca** na frente; as respostas saem rápidas. À direita, um script lendo um arquivo linha por linha direto do Disco. Na segunda execução do script, uma cópia do arquivo aparece na Memória e a barra corre mais rápido.

**NARRAÇÃO:**
Voltando aos dois casos do começo.
Um buscador grande divide o seu índice entre milhares de máquinas e mantém em memória a parte que responde às buscas. A consulta quase não toca o disco.
O script faz o contrário: lê a planilha do disco toda vez que roda. Rode duas vezes seguidas e a segunda costuma ser mais rápida: o sistema operacional guardou em memória o que acabou de ler, apostando que você vai pedir de novo.
Esse é o princípio de uma peça que você já conhece: o **cache**. Guardar em memória o que vai ser pedido outra vez, para não voltar ao disco nem refazer a conta.

### 5. Todo número tem tamanho (≈ 1 min 25 s)

**TELA:** uma fileira de 16 caixas numeradas; a primeira, destacada, tem o rótulo "sinal"; as outras 15 guardam o valor. Embaixo: "maior valor: 32.767". Um número "ligado à velocidade horizontal (BH)" maior que isso tenta entrar e transborda, com uma marca de falha. Depois, 8 caixas com um contador: "254" → "255" → **"0"**, o zero aceso na cor de alerta e uma checagem de segurança riscada. Por fim, a fração "1/3 = 0,333…" ao lado de "0,1 em binário = 0,000110011…", as duas cortadas na borda da caixa. Por último, um contador de visualizações com a etiqueta "inteiro de 32 bits: até ~2,1 bilhões" chega ao teto e ganha um halo de alerta; ao lado, a mesma caixa maior, "64 bits (trocada meses antes)", tranquila.

**NARRAÇÃO:**
A memória guarda tudo em bits, zeros e uns, e todo número ocupa um número fixo deles.
Um inteiro de dezesseis bits, com um bit para o sinal, vai só até trinta e dois mil, setecentos e sessenta e sete. Em mil novecentos e noventa e seis, o foguete Ariane cinco reaproveitou um código que convertia um valor ligado à velocidade horizontal para esse tamanho. No foguete novo, mais rápido, não coube, a navegação desligou e o foguete foi destruído no ar.
Um contador de oito bits vai de zero a duzentos e cinquenta e cinco. Some um, e ele volta para zero. Numa máquina de radioterapia dos anos oitenta, o Therac vinte e cinco, um contador assim indicava "confira a posição antes de disparar". A cada duzentas e cinquenta e seis passagens, ele virava zero, e a checagem era pulada.
E tem número que nem cabe exato: zero vírgula um, em binário, é uma dízima sem fim, como um terço para nós. Isso volta quando falarmos de dinheiro no banco.
Isso não é coisa de foguete antigo. Um inteiro de trinta e dois bits, com sinal, vai até uns dois vírgula um bilhões. Em dois mil e catorze, o contador de visualizações de um vídeo muito popular do YouTube passou desse teto. O YouTube contou que tinha visto isso chegando meses antes e já tinha passado o contador para sessenta e quatro bits. No seu sistema vale o mesmo: identificadores e contadores que só crescem nascem com sessenta e quatro bits.

### 6. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Num prato, "memória: rápida". No outro, três pesos: "cara por gigabyte", "cabe menos", "some quando desliga".

**NARRAÇÃO:**
O preço da memória: por gigabyte, ela é muito mais cara que o disco, e cabe bem menos numa máquina. E ela some quando a máquina desliga ou quando o programa cai.
Por isso, todo dado que não pode se perder precisa chegar ao disco. Quando um banco confirma que salvou o seu pedido, ele esperou o registro dessa mudança chegar ao disco. Essa espera é um dos motivos de gravar custar mais do que ler.

### 7. Da prática (≈ 35 s)

**TELA:** a peça **Cache** aparece entre um Servidor (API) e a peça **Banco de dados**. Embaixo do Cache, o rótulo "memória"; embaixo do Banco de dados, "disco". Uma seta tracejada vai do Banco de dados para o Cache com o rótulo "cópia". Entre o Servidor (API) e o Cache, uma linha de Rede com a etiqueta "~0,1–0,5 ms pela rede"; entre o Servidor (API) e o Banco de dados, "~1–5 ms, consulta com índice". Nota: "ordens de grandeza".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: quem entende a diferença entre memória e disco não decora padrões, deduz.
O cache deixa de ser truque e vira consequência: guardar em memória o que é muito lido faz sentido.
Mas faça a conta inteira. O cache costuma ficar em outra máquina, e buscar nele pela rede leva de um décimo a meio milissegundo, não cem nanossegundos. Ainda é umas dez vezes melhor que uma consulta ao banco, e alivia o banco.
E o cache é uma cópia, que pode sumir a qualquer momento. A versão que vale continua no disco, no banco de dados.

### 8. Aprofundando (≈ 5 min 04 s)

**TELA:** as três partes da seção 2 voltam pequenas no canto: processador, memória, disco. Uma etiqueta em tinta: "Aprofundando".

**NARRAÇÃO:**
Até aqui, o básico. Agora, quatro partes que você vai usar no exercício e no trabalho: como medir sem se enganar com o cache do sistema, a conta do tamanho de um número, por que zero vírgula um mais zero vírgula dois não dá zero vírgula três, e de que memória se fala quando o celular tem duzentos e cinquenta e seis gigas.

#### A1 — Como medir sem se enganar com o cache do sistema

**TELA:** um programa grava um arquivo no disco; uma cópia do arquivo fica, ao mesmo tempo, numa área da memória livre com o rótulo "cache do sistema operacional (cache de páginas)". Depois, a leitura do mesmo arquivo busca na memória, não no disco.

**NARRAÇÃO:**
Quando um programa grava um arquivo, o sistema operacional guarda uma cópia do que foi gravado na memória livre. Isso se chama **cache do sistema operacional**, ou cache de páginas. Quando um programa lê um arquivo, acontece o mesmo. A aposta do sistema é que alguém vai pedir aquele dado de novo.
E isso engana quem mede. Se o seu script gera um arquivo de quinhentos megabytes e logo em seguida o lê, a primeira leitura já encontra quase tudo na memória e sai rápida. Você mediu a memória, não o disco.

**TELA:** "esvazie o cache entre gerar e ler", e quatro linhas:
- qualquer sistema: reinicie o computador
- macOS: `sudo purge`
- Linux: `sync; echo 3 | sudo tee /proc/sys/vm/drop_caches`
- Windows: reinicie (não há comando simples e padrão)
No comando do Linux, `sync` ganha a etiqueta "grava no disco o que estava pendente" e `echo 3` a etiqueta "descarta o cache".

**NARRAÇÃO:**
Para medir o disco de verdade, esvazie esse cache entre gerar e ler.
O jeito que funciona em qualquer sistema é reiniciar o computador.
No macOS, no Terminal, o comando sudo purge.
No Linux, o comando que está na tela. A primeira parte, sync, grava no disco o que estava pendente. A segunda, o echo três, manda o sistema descartar o cache.
No Windows, reinicie: não há um comando simples e padrão para isso.

**TELA:** valores ilustrativos: "1ª leitura: 500 MB em 2,5 s = 200 MB/s → disco" · "2ª leitura: 500 MB em 0,25 s = 2.000 MB/s → memória" · "10×". Etiqueta pequena: "pouca memória livre → a 2ª melhora menos".

**NARRAÇÃO:**
Depois, leia o resultado como velocidade: tamanho dividido por tempo. Um exemplo, com valores ilustrativos. Quinhentos megabytes lidos em dois segundos e meio na primeira vez dão duzentos megabytes por segundo: veio do disco. Em vinte e cinco centésimos de segundo na segunda vez, dão dois mil megabytes por segundo: veio da memória, dez vezes mais.
Os seus números vão ser outros. O que importa é a diferença entre as duas leituras. E se a máquina tiver pouca memória livre, o sistema pode não conseguir guardar o arquivo inteiro, e a segunda leitura melhora menos.

#### A2 — A conta do tamanho de um número, e os nomes dos tipos no banco

**TELA:** fileiras de bits que dobram: "1 bit → 2 valores · 2 bits → 4 · n bits → 2ⁿ". Depois, duas faixas: "sem sinal: 0 até 2ⁿ − 1" · "com sinal: −2ⁿ⁻¹ até 2ⁿ⁻¹ − 1".

**NARRAÇÃO:**
Com n bits, dá para escrever dois elevado a n valores diferentes, porque cada bit dobra as possibilidades.
Sem sinal, só positivos, os valores vão de zero até dois elevado a n, menos um. Com sinal, um bit vai para o sinal: os valores vão de menos dois elevado a n menos um até a mesma potência, menos um. Ou seja, o maior valor cai mais ou menos pela metade.

**TELA:** a tabela, linha por linha: "Bits · Maior sem sinal · Maior com sinal" · "8 · 255 · 127" · "16 · 65.535 · 32.767" · "32 · 4.294.967.295 (~4,3 bilhões) · 2.147.483.647 (~2,1 bilhões)" · "64 · ~1,8 × 10¹⁹ · ~9,2 × 10¹⁸ (~9,2 quintilhões)".

**NARRAÇÃO:**
Na prática: com oito bits, o maior valor é duzentos e cinquenta e cinco sem sinal, ou cento e vinte e sete com sinal. Com dezesseis bits, sessenta e cinco mil e quinhentos, ou trinta e dois mil e setecentos. Com trinta e dois bits, uns quatro vírgula três bilhões sem sinal, ou uns dois vírgula um bilhões com sinal. E com sessenta e quatro bits, uns nove quintilhões com sinal.

**TELA:** a conta do estouro: "teto ÷ ritmo" → "9,2 × 10¹⁸ ÷ 10⁶ por segundo ≈ 9,2 × 10¹² s ≈ 290 mil anos". Etiqueta: "custo: + 4 bytes por valor".

**NARRAÇÃO:**
Quanto tempo até um contador estourar? Teto dividido pelo ritmo de crescimento. Um contador de sessenta e quatro bits com sinal, somando um milhão por segundo, leva uns nove vírgula dois vezes dez elevado a doze segundos. Uns duzentos e noventa mil anos.
Por isso sessenta e quatro bits é a escolha segura para identificadores e contadores. E o custo é pequeno: quatro bytes a mais por valor guardado.

**TELA:** os nomes no banco. "PostgreSQL: `smallint` 16 · `integer` 32 · `bigint` 64 · `serial` = integer · `bigserial` = bigint". "MySQL: `INT` 32 · `BIGINT` 64". Depois, um terminal do `psql` com `\d pedidos`, a coluna de tipo circulada; ao lado, "ou a migração que criou a tabela".

**NARRAÇÃO:**
E os nomes no banco. No PostgreSQL, o banco usado neste curso, os inteiros se chamam smallint, de dezesseis bits, integer, de trinta e dois, e bigint, de sessenta e quatro. Um identificador automático do tipo serial é um integer; o bigserial é um bigint. No MySQL, INT tem trinta e dois bits, e BIGINT, sessenta e quatro.
Para conferir o tipo de uma coluna, olhe o arquivo que criou a tabela, a migração, e procure o tipo ao lado do nome da coluna. No PostgreSQL, o comando barra d pedidos, no terminal do banco, o psql, mostra cada coluna da tabela de pedidos com o seu tipo.

#### A3 — Por que 0,1 + 0,2 não dá 0,3, e o que usar para dinheiro

**TELA:** "1/3 = 0,333… (sem fim em decimal)" ao lado de "0,1 = 0,0001100110011… (sem fim em binário)". Depois, um console: `0.1 + 0.2` → `0.30000000000000004`. Dois cartões: "temperatura: não importa" ✓ · "dinheiro: milhões de lançamentos, centavos que não batem, 'pago == devido?' → falso" ✗.

**NARRAÇÃO:**
Assim como um terço não tem fim em decimal, zero vírgula três, três, três, sem parar, zero vírgula um não tem fim em binário. O **ponto flutuante** guarda uma aproximação. Na maioria das linguagens, zero ponto um mais zero ponto dois devolve zero vírgula três, seguido de uma fila de zeros e um quatro no final.
Numa medida de temperatura, esse erro não importa. Em dinheiro, importa. Somando milhões de lançamentos, os centavos começam a não bater. E uma comparação como "o valor pago é igual ao devido?" pode dar falso.

**TELA:** duas saídas: "centavos em inteiro de 64 bits: R$ 19,90 → 1990" · "decimal exato (PostgreSQL: `numeric`)". Embaixo, em tinta: "dinheiro nunca em ponto flutuante".

**NARRAÇÃO:**
Para dinheiro, use uma de duas saídas. Guardar centavos num inteiro de sessenta e quatro bits: dezenove e noventa vira mil novecentos e noventa. Ou usar um tipo decimal exato, que guarda dígitos decimais; no PostgreSQL, o numeric.
O tema volta quando o curso tratar de dados e de dinheiro no banco. Por ora, a regra é: dinheiro nunca em ponto flutuante.

#### A4 — "Meu celular tem 256 GB de memória": qual memória?

**TELA:** um celular aberto em duas peças. Uma grande, "armazenamento · memória flash · persistente · 256 GB (fotos e apps)". Uma pequena, "RAM · volátil · 4 a 16 GB (ordem de grandeza)". O celular desliga: as fotos continuam; os apps abertos somem e, ao religar, recarregam.

**NARRAÇÃO:**
Por último, uma confusão do dia a dia. "Memória do celular" quer dizer, quase sempre, o espaço para fotos e apps. Isso é **armazenamento**: memória flash, persistente, o "disco" do celular.
A memória desta aula, a RAM, é outra peça, bem menor: num celular comum, de quatro a dezesseis gigas, em ordem de grandeza. Por isso as fotos continuam lá quando o celular desliga, e os apps abertos precisam recarregar depois de reiniciar.
Quando ler "memória" num texto técnico, confira de qual se trata: a volátil, a RAM, ou o armazenamento persistente.

### 9. Com a IA (≈ 1 min 25 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (ou a IA que você usa), com o selo "demonstração · a IA executa, você julga". O pedido: "Em ordem de grandeza, quanto tempo leva buscar um dado na memória, ler um bloco do SSD, ler do HD e buscar no cache que fica em outra máquina?" A resposta (exemplo): "memória ~100 ns · SSD ~100 µs · HD ~10 ms · cache (Redis) ~100 ns, porque fica em memória". A régua da seção 3 volta, e as três primeiras marcas ganham ✓. A última linha ganha o halo de alerta: "e a rede? → 0,1 a 0,5 ms".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. Aqui, o Claude Code; o pedido é o mesmo na IA que você usa.
O básico: peça as ordens de grandeza da memória, do SSD, do HD e de um cache que fica em outra máquina.
As três primeiras batem com a régua da aula: cem nanossegundos, cem microssegundos, dez milissegundos. A quarta, não. Ela diz que o cache responde em cem nanossegundos, porque fica em memória. Esqueceu a rede. É um erro típico: o que importa é a viagem até o cache, de um décimo a meio milissegundo, como no Da prática. Ainda é bom, mas é umas mil vezes mais que cem nanossegundos.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Crie a tabela de pedidos de uma loja que espera até 50 pedidos por segundo, por 5 anos, com o valor de cada pedido." A resposta (exemplo), em SQL: "CREATE TABLE pedidos (id serial PRIMARY KEY, valor real, criado_em timestamptz);". Marcas em tinta: "serial = integer, 32 bits: teto ≈ 2,1 bilhões" · a conta "50 × 86.400 × 365 ≈ 1,6 bilhão por ano · × 5 ≈ 7,9 bilhões" com ✗ "estoura em pouco mais de 1 ano → bigserial (A2)" · "real = ponto flutuante → numeric, ou centavos em bigint (A3)".

**NARRAÇÃO:**
Agora, aprofundando. Peça que a IA crie uma tabela de pedidos, e confira o tipo de cada campo.
Ela usou serial no identificador. Pelo A dois, serial é um integer, de trinta e dois bits, com teto de uns dois vírgula um bilhões. Faça a conta do estouro: cinquenta pedidos por segundo, vezes oitenta e seis mil e quatrocentos segundos, dão um vírgula seis bilhão por ano, e uns sete vírgula nove bilhões em cinco anos. O identificador estoura em pouco mais de um ano. O certo é o bigserial, de sessenta e quatro bits.
E o valor veio como real, que é ponto flutuante. Pelo A três, dinheiro nunca em ponto flutuante: use numeric, ou centavos num inteiro de sessenta e quatro bits.
Para cada campo que ela criar, pergunte: qual é o limite, e quando ele chega?

### 10. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: memória é rápida, pequena e volátil. Disco é mais lento, maior e persistente. Grande parte do desenho de um sistema é decidir o que fica em cada um. E todo número guardado tem tamanho: saiba qual é o limite dele.
Na próxima aula: quem reparte o processador e a memória entre os programas, o sistema operacional.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (14 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Uma loja guarda o carrinho de cada cliente só na memória do servidor, sem gravar em lugar nenhum. O servidor reinicia no meio de uma promoção. O que os clientes perdem, e o que muda se o carrinho for gravado no banco de dados? (→ §2, §6)
2. Num plano, alguém escreveu: "o cache responde em 100 nanossegundos, então cada página pode fazer 500 leituras nele sem custo". O que está errado nessa conta? (→ §7)
3. A tabela de pedidos usa um identificador inteiro de 32 bits com sinal e recebe 5 milhões de pedidos por dia (valores de exemplo). Em quanto tempo, em ordem de grandeza, o identificador estoura, e qual é a correção? (→ §5, A2)

<details><summary>Respostas</summary>

1. Perdem o carrinho: a memória é volátil e foi esvaziada no reinício. Gravado no banco, o carrinho está no disco, que é persistente; o servidor volta e o carrinho continua lá. A memória pode guardar uma cópia para responder rápido, mas a versão que vale fica no disco. (§2, §6)
2. O cache costuma estar em outra máquina: cada leitura é uma viagem pela rede, de 0,1 a 0,5 ms, não 100 ns. Quinhentas leituras em sequência somam de 50 a 250 ms, o que é muito tempo para uma página. Leia em lote ou guarde menos coisas separadas. (§7)
3. O teto é cerca de 2,1 bilhões; 2,1 bilhões ÷ 5 milhões por dia ≈ 430 dias, pouco mais de um ano. A correção é usar um inteiro de 64 bits (no PostgreSQL, `bigint`) desde a criação da tabela, porque trocar depois, com a tabela cheia, é uma migração cara. (§5; a conta e os nomes dos tipos: A2)
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Meça a diferença no seu próprio computador.

1. Peça à IA que você usa (no piloto, o Claude Code) um script curto que gere um arquivo de texto grande (uns 500 MB) e um segundo script que meça o tempo de ler esse arquivo inteiro **duas vezes seguidas**.
   Entre os dois, **esvazie o cache do sistema** (reinicie o computador ou use o comando do A1): o arquivo que acabou de ser gravado ainda está na memória, e sem esse passo a primeira leitura também sai rápida.
2. Rode o script e anote os dois tempos. A segunda leitura foi mais rápida? Explique o porquê **com as suas palavras**, antes de perguntar à IA.
3. Agora pergunte à IA a explicação dela e compare. Se discordar de algo, peça a fonte (a documentação do seu sistema operacional, por exemplo).
4. Abra o monitor de atividade do seu computador: quanta memória e quanto disco ele tem? Quantas vezes o disco é maior?

Para ler os tempos: divida o tamanho pelo tempo e compare as velocidades (A1).

Bônus: pense num app que você usa todo dia. Que dado dele você acha que fica em memória, e qual precisa estar no disco?

## Frase-resumo

> **Memória é rápida, pequena e volátil; disco é lento, grande e persistente. Desenhar um sistema é decidir o que fica em cada um.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Processador (CPU) | a parte que executa as instruções dos programas |
| Memória (RAM) | onde fica o que está em uso agora; rápida e volátil |
| Disco (SSD, HD) | onde fica o que precisa continuar existindo; mais lento e persistente |
| Volátil | que se perde quando a máquina desliga |
| Persistente | que continua guardado depois de desligar |
| Nanossegundo, microssegundo, milissegundo | um bilionésimo, um milionésimo e um milésimo de segundo |
| Leitura sequencial | ler blocos vizinhos, um atrás do outro; bem mais rápida que pular de lugar em lugar |
| Cache | cópia em memória de algo que vai ser pedido de novo |
| Bit | a menor unidade de informação: zero ou um |
| Estouro (*overflow*) | quando o resultado não cabe no número de bits reservado: o valor transborda ou volta para zero |
| Cache do processador | memórias pequenas dentro do processador, de poucos nanossegundos, que guardam o que acabou de ser usado |
| Inteiro de 32 e de 64 bits | números inteiros de tamanho fixo; o de 32 bits com sinal vai até ~2,1 bilhões, o de 64 bits vai muito além de qualquer contador real |
| Ponto flutuante | o formato que guarda números com vírgula de forma aproximada; ótimo para medidas, errado para dinheiro |
| Cache do sistema operacional | memória que o sistema usa para guardar o que acabou de ler ou gravar no disco, para a próxima leitura não voltar ao disco (A1) |
| `smallint`, `integer`, `bigint` | os nomes, no PostgreSQL, dos inteiros de 16, 32 e 64 bits (A2) |
| Decimal (`numeric`) | tipo de número com vírgula guardado de forma exata, em dígitos decimais; o certo para dinheiro (A3) |
| Armazenamento | onde o dado fica guardado de forma persistente (disco, SSD, memória flash do celular); no dia a dia, chamado de "memória" por engano (A4) |
