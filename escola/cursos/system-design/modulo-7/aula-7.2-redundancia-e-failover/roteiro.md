# Aula 7.2 — Redundância e failover

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~12,4 min de narração (≈ 2162 palavras a ~175 palavras/min), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno mantém o sistema de pé quando uma máquina cai (redundância e failover, local e geográfico) e reconhece quando a redundância falha junto (modo comum), dimensiona a folga para perder uma cópia (N+1) e sabe que o failover do banco pode criar dois principais (cérebro dividido). (Objetivo novo, mudança G11 da grade.) |
| Pré-requisito | Aula 7.1 (defeito × falha) · Aula 6.5 (balanceador e serviços sem estado) · Aula 1.5 (DNS) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V13` [04:02] (ponto único de falha) · E1, vídeo `E1:V32` [24:31] (o servidor de cache único também é ponto único de falha), [29:00–31:30] (data center inteiro fora, segunda região, replicação entre data centers) · E1, vídeo `E1:V12` [20:31–21:30] (escalar por disponibilidade, não por volume) · Relatório da comissão do voo 501 do Ariane 5 (Lions, 1996): as duas unidades de referência inercial com o mesmo software; a reserva falhou ~72 ms antes da principal; a especificação de tratamento de exceção supunha defeito aleatório de hardware · DDIA cap. 1 (hardware independente × software correlacionado) · S3 insights I2-63 (redundância local e geográfica), I2-65 (promoção de réplica) · Google, *Site Reliability Engineering* cap. 22 (capacidade N+1, checagem de saúde rasa × profunda) · DDIA cap. 8 e 9 (cérebro dividido, fencing) · caixa de ferramentas (privada) itens 28 e 45 · **Checagem de fatos 2026-12-15:** Lions (1996) §2.1: a reserva "had already ceased to function during the previous data cycle (72 milliseconds period)"; §3.1 (f): a principal falhou "approx. 0.05 seconds later": https://esamultimedia.esa.int/docs/esa-x-1819eng.pdf (lido 2026-12-15) |
| Precisão (⚠) | (1) Failover entre data centers não é feito pelo balanceador de dentro do data center que caiu (ele caiu junto): é feito antes dele, por DNS ou balanceador global com checagem de saúde, e o TTL do DNS atrasa a troca. (2) Banco primário que cai exige **promoção** de uma réplica; com replicação assíncrona, as últimas escritas podem se perder. (3) O modo comum vem do relatório oficial do Ariane, não do vídeo, que não trata da redundância. |
| Aplicação de referência | réplica do banco no clone (real, clone) · Ariane 5 (real) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (14 perguntas, com gabarito) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 13 perguntas; "Para aprofundar" A1–A7 (folga para qualquer N, tempo de failover, síncrona × assíncrona, zona × região, TTL com `dig`, checagem de saúde certa, tirar o antigo de cena); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** o quadro "arquitetura atual" do clone: **Cliente** → **Servidor (API)** → **Banco de dados**. O Servidor apaga (peça apagada, cinza claro) e um ✗ na cor de alerta cai sobre a seta, com o rótulo "servidor caiu". O Cliente mostra "fora do ar".

**NARRAÇÃO:**
O seu app roda num servidor e num banco. Quantos defeitos de hardware bastam para tirá-lo do ar?
Um só. Qualquer peça que, sozinha, derruba tudo, tem nome: **ponto único de falha**.
Esta aula é sobre tirar esses pontos do desenho, e sobre o dia em que isso não adianta.

### 2. Redundância e failover dentro de um data center (≈ 1 min 45 s)

**TELA:** o mesmo quadro cresce (uma peça por passo). Entra a peça **Balanceador** na frente de três **Servidor (API)**. Um servidor apaga; o Balanceador, com um pequeno coração pulsando ao lado ("checagem de saúde"), para de mandar o ponto de dado para ele; o Cliente nem percebe. Depois, ao lado do **Banco de dados**, entra uma **réplica** (cilindro tracejado) recebendo cópias por uma seta. O banco principal apaga; a réplica ganha um selo "promovida" e o contorno vira contínuo. Um cartão pequeno sobre a seta de cópia mostra "últimas escritas: podem se perder". Volta aos três servidores: cada um com um medidor "CPU 80%"; um apaga e os dois que sobram sobem para "120%" na cor de alerta; ao lado, a conta "3 servidores a 60% → 2 a 90%: aguenta" (valores de exemplo). Por fim, o banco principal antigo reaparece, isolado por um corte na rede, ainda com o selo "principal"; agora há dois selos "principal" e dois Clientes escrevendo em lugares diferentes, com o rótulo "cérebro dividido".

**NARRAÇÃO:**
A resposta é a **redundância**: ter mais de uma cópia de cada peça, para que uma substitua a outra. E o ato de trocar a peça que caiu pela que está de pé se chama **failover**.
Nos servidores da aplicação, isso é simples, se eles não guardam estado. Você coloca três atrás de um balanceador. O balanceador faz uma **checagem de saúde** a cada poucos segundos e, quando um servidor não responde, para de mandar pedidos para ele.
No banco, é mais difícil, porque o banco guarda estado. A técnica comum é manter uma **réplica**: uma segunda máquina que recebe uma cópia de cada escrita. Se o banco principal cai, a réplica é **promovida** a principal, e a aplicação passa a escrever nela.
Repare em dois detalhes. Promover não é automático por mágica: alguém, ou alguma ferramenta, precisa decidir que o principal morreu e avisar os clientes. E se a cópia era enviada depois de confirmar a escrita, as últimas escritas antes da queda podem não ter chegado à réplica. Elas se perdem.
E dois cuidados que os diagramas escondem. Primeiro, a redundância precisa aguentar a carga sozinha. Três servidores a oitenta por cento não são redundantes: se um cai, os outros dois precisariam de cento e vinte. Para perder um de três, cada um roda abaixo de uns sessenta por cento.
Segundo, o principal que parece morto pode estar só isolado da rede. Se a réplica é promovida e o antigo continua aceitando escritas, você tem dois principais e dados divergindo: o **cérebro dividido**. Quem decide o failover precisa garantir que o antigo foi tirado de cena. O módulo doze volta a isso.

### 3. Quando cai o data center inteiro (≈ 1 min)

**TELA:** o quadro inteiro ganha uma moldura cinza "região A". Ao lado, uma cópia idêntica, "região B". Entre as duas, uma seta "replicação entre regiões". A região A apaga inteira. Acima das duas, a peça **DNS** com o coração de checagem de saúde passa a apontar para a região B. Um anel de contagem regressiva em volta do DNS mostra "TTL" esvaziando. Um ✗ aparece sobre um balanceador desenhado dentro da região A, com o rótulo "caiu junto".

**NARRAÇÃO:**
Agora imagine um incêndio, ou uma queda de energia, no data center inteiro. Servidores, balanceador e banco somem juntos.
A defesa é a **redundância geográfica**: o sistema inteiro copiado numa segunda região, longe da primeira, com os dados replicados entre elas.
E aqui vale um cuidado. É comum ouvir que o balanceador manda o tráfego para a outra região. Mas o balanceador de dentro do data center que caiu também caiu. A troca entre regiões acontece **antes** dele: no **DNS**, ou num balanceador global, que também checa a saúde de cada região e passa a apontar só para a que está de pé.
E essa troca não é instantânea. O DNS tem um prazo de validade guardado nos clientes, o TTL, e até ele vencer, parte dos usuários ainda tenta a região morta.

### 4. Quando a redundância falha junto (≈ 1 min 10 s)

**TELA:** duas caixas idênticas "unidade de navegação A" e "unidade de navegação B", lado a lado, com o mesmo cartão "mesmo software" preso nas duas. As duas apagam quase juntas; uma etiqueta de horário entre elas mostra "um ciclo de dados (72 ms) antes" (valor do relatório). Depois, o mesmo desenho com três **Servidor (API)**, todos com o mesmo cartão "versão 2.3 (valor de exemplo)", caindo juntos. Por fim, uma lista curta aparece: "mesma versão · mesma configuração · mesma região · mesmo certificado · mesma dependência".

**NARRAÇÃO:**
Volte ao Ariane cinco. O foguete tinha redundância: duas unidades de navegação, uma principal e uma reserva. Não adiantou. As duas rodavam o mesmo programa, receberam os mesmos números, e caíram pelo mesmo motivo. A reserva caiu um ciclo de dados antes da principal: uma fração de segundo.
A regra de desligar a unidade com problema fazia sentido para um defeito de hardware, que é aleatório: a outra unidade assume. Para um defeito de projeto, presente nas duas, ela só garantiu que as duas desligassem.
Isso tem nome: **falha de modo comum**. **Redundância só protege contra defeitos independentes.**
No seu sistema, o modo comum mora em lugares bem comuns: a mesma versão com bug em todos os servidores, a mesma configuração errada, a mesma região, o mesmo certificado que vence no mesmo dia, a mesma dependência externa.
A defesa é diversidade: espalhar por zonas e regiões diferentes, e nunca mudar todas as cópias ao mesmo tempo. Entregar aos poucos é o assunto da aula de deploy.

### 5. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Num prato, "de pé quando uma peça cai"; no outro, "custo em dobro · replicação para operar · últimas escritas em risco · failover para testar".

**NARRAÇÃO:**
Redundância custa: o dobro de máquinas ou mais, replicação para operar, o risco de perder as últimas escritas num failover. E custa testar: um failover que nunca foi exercitado é uma esperança, não um plano.

### 6. Da prática (≈ 1 min)

**TELA:** um quadro com uma única caixa "ingestão" e a etiqueta "carga: poucos milhares por segundo (valor de exemplo)". Mesmo assim, ela vira três caixas atrás de um **Balanceador**, com a etiqueta "por disponibilidade, não por volume". Depois, a peça **Cache** sozinha ganha um halo de alerta: "também é ponto único". Por fim, dois cartões de checagem de saúde: "responde 'ok' sempre" (✗, "mente") e "testa o banco, o cache e o pagamento" (✗, "o banco pisca e o balanceador tira todos"); no meio, o certo: "eu consigo atender?" (✓).

**NARRAÇÃO:**
Duas lições de quem desenha esses sistemas na prática.
A primeira: muita gente acha que se coloca mais de um servidor só para aguentar volume. Num placar ao vivo, por exemplo, um servidor dá conta da carga, e mesmo assim entram três. O motivo é disponibilidade, não volume.
A segunda: o ponto único de falha se esconde em peças que parecem acessórias. O servidor de cache sozinho é um deles. Se a aplicação depende dele para responder, a queda dele derruba tudo.
E uma terceira, sobre a checagem de saúde. Se ela responde "estou bem" sempre, ela mente, e o balanceador manda pedidos para um servidor quebrado. Se ela testa todas as dependências, o banco pisca por dois segundos, todos os servidores respondem "doente" juntos, e o balanceador tira o sistema inteiro do ar. A checagem pergunta só: este servidor consegue atender?

### 7. Aprofundando (≈ 6 min 20 s)

**TELA:** o título "Aprofundando", com sete etiquetas em fila: "A1 a folga", "A2 o tempo do failover", "A3 síncrona × assíncrona", "A4 zona × região", "A5 ver o TTL", "A6 a checagem certa", "A7 o principal antigo".

**NARRAÇÃO:**
Até aqui, o básico. Agora, as contas, os ajustes e os cuidados que fazem a redundância funcionar de verdade no dia da queda.

#### A1 — A conta da folga, para qualquer número de cópias

**TELA:** a regra em destaque: "N cópias, aguentar perder 1 → a carga cabe em N − 1". Embaixo, duas fórmulas: "uso máximo no pico = (N − 1) ÷ N" e "se uma cai, cada sobrevivente carrega: uso × N ÷ (N − 1)". Depois, a tabela, linha por linha:

| Cópias (N) | Limite de uso para perder uma |
|---|---|
| 2 | 50% |
| 3 | ≈ 66% |
| 4 | 75% |
| 10 | 90% |

Ao lado, barras de servidores: com 2, metade de cada barra fica cinza, "parada esperando a queda"; com 10, só uma fatia fina. Um velocímetro de CPU perto de 100% com uma fila crescendo antes do teto. Rótulo final: "N+1".

**NARRAÇÃO:**
Primeiro, a folga. Se você tem um certo número de cópias e quer aguentar a perda de uma, a carga inteira precisa caber nas que sobram.
Então cada cópia roda, no pico, no máximo a esta fração da capacidade: o número de cópias menos um, dividido pelo número de cópias. E se uma cai, cada sobrevivente passa a carregar o uso de antes vezes N, dividido por N menos um.
Na tabela: com duas cópias, o limite é cinquenta por cento. Com três, uns sessenta e seis. Com quatro, setenta e cinco. Com dez, noventa.
Repare: quanto mais cópias, menor o desperdício. Com duas, metade da capacidade fica parada esperando a queda.
Na prática, fique um pouco abaixo do limite. Perto de cem por cento, o servidor já fica lento: a fila cresce antes de a CPU chegar ao teto.
Esse jeito de pensar tem nome: **N mais um**. A capacidade de que você precisa, mais uma.

#### A2 — Quanto tempo leva um failover

**TELA:** uma linha do tempo com três trechos coloridos somados: "1 detectar (checagem a cada 10 s × 3 falhas ≈ 30 s)", "2 decidir e promover (segundos a minutos)", "3 o cliente achar o novo caminho (TTL do DNS)". A conta do exemplo: "30 s + TTL de 300 s ≈ 5,5 min de usuários indo para o lugar errado". Embaixo de cada trecho, o custo de encurtá-lo: "checar rápido demais → trocas por engano", "TTL curto demais → mais consultas ao DNS".

**NARRAÇÃO:**
O failover não acontece no instante da queda. Ele soma três tempos.
Um: **detectar**. A checagem roda de tempos em tempos, e só tira a peça depois de algumas falhas seguidas, para não reagir a um soluço. Checagem a cada dez segundos, tirar depois de três falhas: até uns trinta segundos.
Dois: **decidir e promover**. No banco, alguém, ou uma ferramenta, decide que o principal morreu e promove a réplica. Depende da ferramenta: de segundos a minutos.
Três: **o cliente achar o novo caminho**. Se a troca é por DNS, quem já tinha a resposta antiga continua usando ela até o TTL vencer.
Somando: trinta segundos de detecção, mais um TTL de trezentos segundos, dá uns cinco minutos e meio de usuários ainda indo para o lugar errado.
Cada parcela se ajusta, e cada ajuste tem custo. Checar muito rápido gera trocas por engano. TTL muito curto gera mais consultas ao DNS.

#### A3 — Replicação síncrona × assíncrona

**TELA:** duas colunas. "Síncrona": o principal envia a escrita à réplica, espera o "recebi", só então responde "gravado"; um relógio mostra a ida e volta somada a toda escrita; embaixo, "nada confirmado se perde · se a réplica cair, precisa de regra para não travar". "Assíncrona": o principal responde "gravado" e a cópia segue logo depois; uma faixa "atraso da réplica"; um raio no meio da faixa apaga as últimas escritas. Embaixo, a regra prática: "dinheiro, pedido pago → síncrona (ou pelo menos uma réplica síncrona)" · "contadores, histórico de navegação → assíncrona serve". Por fim, duas caixas: "réplica: cópia viva, pronta agora, copia os erros (`DELETE` errado chega em segundos)" e "backup: cópia parada, para restaurar depois", com o carimbo "um não substitui o outro".

**NARRAÇÃO:**
Agora, como a réplica recebe os dados.
Na replicação **síncrona**, o banco principal só responde "gravado" depois que a réplica confirma que recebeu. Nada que foi confirmado se perde num failover. Mas toda escrita espera a ida e volta até a réplica. E se a réplica cair, o principal precisa de uma regra para não travar.
Na **assíncrona**, o principal responde "gravado" e manda a cópia logo depois. É rápida. Mas a réplica fica alguns instantes atrás, o que se chama **atraso da réplica**. E uma queda nesse instante perde as últimas escritas.
A regra prática: o que não pode ser perdido depois de confirmado, como dinheiro e pedido pago, pede síncrona, ou pelo menos uma réplica síncrona. O que aceita perder alguns segundos, como contadores e histórico de navegação, pode ser assíncrono.
E não confunda réplica com **backup**. A réplica é uma cópia viva, pronta para assumir agora, e copia também os erros: um comando que apaga dados por engano chega nela em segundos. O backup é uma cópia parada, para restaurar depois. Um não substitui o outro. O módulo onze aprofunda a replicação.

#### A4 — Zona × região

**TELA:** um mapa com uma região, "São Paulo", dividida em três prédios: "zona A", "zona B", "zona C", cada um com seus ícones de energia, refrigeração e rede; entre eles, "poucos ms". Longe, uma segunda região, ligada por uma linha comprida "dezenas de ms ou mais". Rótulos: "várias zonas: protege de perder um prédio, ainda permite síncrona" · "várias regiões: protege de desastre regional, replicação costuma ser assíncrona". Uma escada: "começo: várias zonas numa região" → "passo caro: segunda região, se o requisito pedir".

**NARRAÇÃO:**
Quando se fala em "data center", a nuvem tem dois níveis.
Cada **região** é uma área geográfica, como São Paulo. E cada região é dividida em **zonas de disponibilidade**: data centers separados, com energia, refrigeração e rede próprias, mas perto o bastante para conversar em poucos milissegundos.
Espalhar cópias por zonas protege contra a perda de um prédio, e ainda permite replicação síncrona.
Espalhar por **regiões** protege contra um desastre regional, ou contra uma região inteira do provedor fora do ar. Mas a distância põe dezenas de milissegundos, ou mais, entre as cópias. Por isso, a replicação entre regiões costuma ser assíncrona.
A maioria dos sistemas começa com várias zonas numa região. A segunda região é um passo caro, que se justifica pelo requisito.

#### A5 — Como ver o TTL de um nome

**TELA:** um terminal:
```
$ dig +noall +answer api.loja.com
api.loja.com.   287   IN   A   203.0.113.10
```
Cada campo da linha de resposta ganha uma etiqueta: "nome", "TTL em segundos", "classe", "tipo (A = endereço IPv4)", "endereço". O comando roda de novo e o 287 cai para 241. Depois, o comando com `@ns1.provedor.com` no fim, com o rótulo "servidor autoritativo: o valor configurado". Uma linha do tempo de migração: "baixar o TTL para 60 s com antecedência → esperar o TTL antigo vencer → trocar". Nota no canto: "alguns clientes guardam além do TTL".

**NARRAÇÃO:**
Para ver o TTL na prática, use o comando dig, que você já usou no exercício da aula um ponto cinco. Ele pergunta ao DNS e mostra a resposta.
Leia a linha da tela da esquerda para a direita: o nome; o número, que é o **TTL em segundos**; a classe; o tipo de registro, aqui um endereço IPv4; e o endereço.
Rode de novo depois de um tempo, e o TTL diminui. É o tempo que falta para a cópia guardada pelo seu resolvedor vencer.
Para ver o valor configurado, pergunte direto ao servidor autoritativo do domínio, com a arroba e o nome dele no fim do comando.
Antes de uma migração, ou num nome que faz failover, baixe o TTL com antecedência, por exemplo para sessenta segundos, e espere o TTL antigo vencer.
Um cuidado: alguns clientes e resolvedores guardam a resposta por mais tempo que o TTL. O DNS reduz a janela; não zera.

#### A6 — A checagem de saúde certa

**TELA:** a pergunta no alto: "este servidor consegue atender agora?". Três fichas. "Rasa demais: 'respondo 200 sempre'": um servidor travado por dentro, sem conexões livres, ainda recebendo pedidos. "Profunda demais: testa banco, cache, pagamento, e-mail": o banco compartilhado pisca, todos os servidores ficam vermelhos juntos e o balanceador tira todos; rótulo "a dependência virou modo comum". "A certa": o processo responde, o pool tem conexões livres, há disco. Depois, dois contadores: "tirar após 3 falhas seguidas" e "devolver após 2 sucessos seguidos", e um servidor que, sem eles, pisca entrando e saindo. Por fim, duas perguntas separadas: "está vivo? → se não, reinicie" e "está pronto? → se não, tire do balanceador, sem reiniciar".

**NARRAÇÃO:**
A checagem de saúde responde uma pergunta só: **este servidor consegue atender agora?**
Rasa demais, ela mente. "Respondo duzentos sempre": o processo pode estar travado por dentro, sem conexões livres, e continua recebendo pedidos.
Profunda demais, ela derruba tudo. Se a checagem testa banco, cache, pagamento e e-mail, quando uma dependência compartilhada pisca, **todos** os servidores respondem "doente" juntos, e o balanceador tira o sistema inteiro. A dependência virou modo comum da checagem.
A certa: o processo responde, e os recursos **dele** estão bons. Há conexões livres no pool, há espaço em disco. O que fazer quando uma dependência compartilhada cai é assunto da degradação, não da checagem.
Dois ajustes completam. Tirar a peça só depois de algumas falhas **seguidas**, por exemplo três. E devolver só depois de alguns sucessos seguidos, por exemplo dois. Sem isso, um servidor no limite entra e sai do balanceador o tempo todo.
E muitas plataformas separam duas perguntas. "Está vivo?": se não, reinicie o processo. "Está pronto para receber pedidos?": se não, tire do balanceador, sem reiniciar.

#### A7 — Tirar o principal antigo de cena

**TELA:** um banco principal com uma linha de rede cortada, isolado mas aceso, e uma réplica sendo promovida; um ponto de interrogação "morto ou só isolado?". Três saídas numeradas: "1 cortar o acesso: o endereço ou proxy passa a apontar só para o novo"; "2 desligar à força: painel do provedor ou energia (STONITH, 'atire na cabeça do outro nó')"; "3 número de mandato: cada principal recebe um número que só cresce; o armazenamento recusa escrita de número antigo". Na terceira, o antigo volta com o número 7 e o armazenamento, que já viu o 8, carimba "recusado".

**NARRAÇÃO:**
Por fim: um principal que "parece morto" pode estar vivo e só isolado. Antes de promover a réplica, quem faz o failover garante que o antigo não aceita mais escritas. Há três jeitos comuns.
Um: **cortar o acesso**. A aplicação chega ao banco por um endereço ou um proxy, que passa a apontar só para o novo. O antigo fica sem clientes.
Dois: **desligar o antigo à força**, pelo painel do provedor ou pela energia. Isso tem um apelido em inglês, STONITH: "atire na cabeça do outro nó".
Três: **número de mandato**. Cada principal recebe um número que só cresce, e o armazenamento recusa escritas de quem tem número antigo. Assim, mesmo que o antigo volte, ninguém aceita o que ele escreve.
O módulo doze volta a isso, com consenso: como várias máquinas concordam sobre quem é o principal.

### 8. Com a IA (≈ 1 min 15 s)

#### IA1 — o básico com a IA

**TELA:** o terminal de um assistente de IA (o exemplo é o Claude Code; qualquer assistente serve), com o desenho do sistema colado em texto: "balanceador → 2 servidores de app → 1 cache → banco principal + réplica, tudo na zona A, mesma versão, um certificado". O pedido: "Ache os pontos únicos de falha deste desenho e diga como cada um faz failover." A resposta: "1. cache: adicione uma réplica"; "2. balanceador: adicione um segundo"; "3. banco: a réplica já cobre; promova-a se o principal cair". Ao lado, um cartão "confira": "cache e balanceador: pontos únicos ✓"; "o que as cópias compartilham? zona A, mesma versão, mesmo certificado: a resposta não citou ✗". Carimbo no canto: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. O exemplo é o Claude Code, mas vale para qualquer assistente.
O básico: cole o desenho do seu sistema e peça os pontos únicos de falha, e como cada um faz failover. A IA acha bem: o cache sozinho, o balanceador sozinho. E responde "adicione uma cópia" para tudo.
O seu trabalho é procurar o que ela não vê: o **modo comum**, o que as cópias compartilham. Aqui, tudo está na mesma zona, roda a mesma versão e usa o mesmo certificado. Duas cópias que caem juntas valem uma.

#### IA2 — aprofundando com a IA

**TELA:** um novo pedido: "Com 3 servidores rodando a 80% de CPU no pico, aguento perder um? E escreva a checagem de saúde de `/health`." A resposta: "Sim: com 3 cópias você tem redundância N+1." Uma conta aparece ao lado, a da A1: "limite com 3 = (3 − 1) ÷ 3 ≈ 66%" · "se uma cai: 80% × 3 ÷ 2 = 120%", e o "Sim" ganha ✗. Depois, o código sugerido: "`/health`: testa banco, cache e pagamento; se algum falhar, 500". Ele ganha ✗ na cor de alerta, com uma seta para a ficha "profunda demais" da A6: "o banco pisca e o balanceador tira todos". Por fim, a versão corrigida: "processo responde · pool com conexões livres · disco".

**NARRAÇÃO:**
Agora, aprofundando. Peça à IA duas coisas da seção anterior: a conta da folga e a checagem de saúde.
Na folga, ela diz "três cópias, então você tem N mais um". Faça você a conta da parte um. Com três cópias, o limite é uns sessenta e seis por cento. A oitenta, se uma cai, as outras duas vão a cento e vinte. Três caixas não garantem a folga; a carga é que garante.
Na checagem de saúde, confira o erro típico: ela testa todas as dependências, banco, cache e pagamento. Esse é o jeito mais rápido de transformar um soluço do banco numa queda total. Peça a versão da parte seis: o processo responde, e os recursos dele estão bons.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: tire os pontos únicos de falha com redundância e failover, local e entre regiões. E lembre que cópias iguais caem juntas.
Na próxima aula: como medir se o sistema está de pé, em noves.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Sua loja tem três servidores atrás de um balanceador, cada um a 75% de CPU no pico. O time diz que o sistema "tem redundância". Um servidor cai no pico. O que acontece, e qual seria o limite de uso de cada um para aguentar a perda de um? *(→ §2, A1)*
2. O banco principal para de responder à ferramenta de failover por causa de um corte de rede, mas continua de pé e aceitando escritas da aplicação. A réplica é promovida. O que pode dar errado, e o que o failover precisa garantir? *(→ §2, A7)*
3. Um data center inteiro caiu. Quem leva os usuários para a outra região: o balanceador desse data center ou outra coisa? Se o TTL do DNS é de 1 hora, o que os usuários veem, e o que você ajustaria antes do próximo incidente? *(→ §3, A5)*

<details><summary>Respostas</summary>

1. Os dois que sobram precisariam de 75% × 3 ÷ 2 ≈ 112%: saturam, ficam lentos e podem cair em cascata. A redundância só existia no desenho. Para perder um de três, cada um roda abaixo de ~66% no pico (na prática, uns 60%, para ter folga) (§2, A1).
2. Cérebro dividido: dois principais aceitando escritas, com dados que divergem e são difíceis de juntar depois. O failover precisa garantir que o antigo saiu de cena (cortar o acesso dele, ou decidir por maioria) antes de promover a réplica; é assunto do módulo 12 (§2, A7).
3. O DNS ou um balanceador global, com checagem de saúde por região; o balanceador do data center que caiu caiu junto. Com TTL de 1 hora, parte dos usuários continua tentando a região morta por até uma hora. Antes do próximo incidente: TTL curto (por exemplo, 60 s) nos nomes que fazem failover, sabendo que alguns clientes ainda guardam a resposta por mais tempo (§3, A5).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Desenhe a arquitetura atual do clone (ou de um app seu) e marque com um ✗ cada **ponto único de falha**.
2. Para cada ✗, escreva a redundância que resolveria e o custo dela (máquinas, operação, risco de perder dados).
3. Agora procure o **modo comum**: liste três coisas que todas as cópias compartilham (versão, configuração, região, certificado, dependência). Para cada uma, diga como você evitaria que todas mudassem ou caíssem juntas.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para revisar o seu desenho e "achar pontos únicos de falha". Confira cada item que ela apontar: ele derruba mesmo o sistema inteiro, ou só uma parte?

## Frase-resumo

> **Redundância e failover tiram os pontos únicos de falha. Mas cópias iguais caem juntas: redundância só protege contra defeitos independentes.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Ponto único de falha (*SPOF*) | peça que, se cair sozinha, derruba o sistema inteiro |
| Redundância | ter mais de uma cópia de uma peça, para uma substituir a outra |
| Failover | a troca da peça que caiu pela cópia que está de pé |
| Checagem de saúde (*health check*) | pergunta periódica "você está vivo?" feita a cada cópia |
| Réplica | cópia do banco que recebe cada escrita do banco principal |
| Promoção | transformar uma réplica no novo banco principal |
| Redundância geográfica | o sistema copiado em outra região, longe da primeira |
| TTL do DNS | por quanto tempo um cliente guarda a resposta do DNS antes de perguntar de novo |
| Falha de modo comum | cópias redundantes que caem juntas pela mesma causa |
| Folga para perder uma cópia (N+1) | sobra de capacidade para que as cópias restantes aguentem a carga quando uma cai |
| Cérebro dividido (*split brain*) | duas cópias se achando o banco principal ao mesmo tempo, aceitando escritas diferentes |
