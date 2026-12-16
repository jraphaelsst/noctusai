# Aula 7.8 — Chaos engineering

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~9,2 min de narração (≈ 1615 palavras a ~175 palavras/min), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno quebra o sistema de propósito, com método, para confiar na recuperação: define o estado normal por uma métrica, escreve uma hipótese, injeta um defeito real com raio de impacto pequeno e condição de parada, observa e corrige; inclui a lentidão (falha cinza), não só a queda, e mede o tempo e o ponto de recuperação restaurando o backup. |
| Pré-requisito | Aulas 7.1 a 7.7 (fecha o módulo) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V25` [18:01–19:30] (o livro *Chaos Engineering*: hipótese → injetar → observar → medir → fortalecer → repetir; o que se descobre: redundância mal projetada só duplica o problema, testes automatizados não pegam comportamento emergente, latência num serviço derruba outros em cascata) · E1, vídeo `E1:V08` [17:00–18:10] (o projeto próprio como laboratório; gerar carga artificial para estudar o que não se tem em escala real) · *Principles of Chaos Engineering* (principlesofchaos.org) · Rosenthal e Jones, *Chaos Engineering* (O'Reilly, 2020) · blog de tecnologia da Netflix: Chaos Monkey e "The Netflix Simian Army" (2011) · DDIA cap. 1 (injetar defeitos de propósito exercita o caminho de recuperação) · S3 insight I2-67 · *Principles of Chaos Engineering* · Huang et al., "Gray Failure" (HotOS 2017) · Google SRE cap. 26 (backup só vale com restauração testada; RTO e RPO) · caixa de ferramentas (privada) item 47 · **Checagem de fatos 2026-12-15:** Netflix, "Completing the Netflix Cloud Migration" (12/02/2016: início em agosto de 2008, fim em janeiro de 2016): https://about.netflix.com/en/news/completing-the-netflix-cloud-migration (lido 2026-12-15); Chaos Monkey "randomly terminating instances in production": https://netflix.github.io/chaosmonkey/ (lido 2026-12-15); Chaos Monkey já descrito em dez/2010: https://highscalability.com/netflix-continually-test-by-failing-servers-with-chaos-monke/ (lido 2026-12-15, T3). "em horário comercial" saiu da narração e do glossário [não verificado: só em fontes secundárias; o post da Netflix de jul/2011, techblog.netflix.com/2011/07/netflix-simian-army.html → Medium, deu 403] |
| Precisão (⚠) | Chaos engineering não é "derrubar coisas aleatoriamente em produção": é experimento com hipótese, grupo de controle, raio de impacto pequeno e condição de parada, e pede observabilidade e rollback antes. Começa fora da produção. A frase "redundância mal projetada só duplica o problema" é ligada aqui ao modo comum da 7.2. |
| Fio entre módulos | **Projeto-espinha (G14):** o exercício desta aula fecha o módulo com a capacidade nova do projeto do aluno: "o projeto aguenta uma queda e prova com dados". |
| Aplicação de referência | Netflix (Chaos Monkey), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (15 perguntas, com gabarito) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos e banco de 14 perguntas em `banco-de-perguntas.md`; "Para aprofundar" A1–A4 (como injetar queda e lentidão, backup × réplica e como baixar o RPO, grupo de controle e condição de parada automática, o caderno de experimentos); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 35 s)

**TELA:** o quadro "arquitetura atual" do clone, com tudo o que o módulo colocou nele: **Balanceador**, três **Servidor (API)**, **Banco de dados** com **réplica**, **Cache**, **Fila** e **worker**, um disjuntor sobre a seta do pagamento. Cada peça tem um pequeno selo "deveria aguentar". Depois, um macaco genérico desenhado em traço simples entra pela borda e desliga um servidor com um clique.

**NARRAÇÃO:**
Neste módulo, o seu sistema ganhou réplica, failover, disjuntor, plano B e rollback. No papel, ele aguenta quedas.
Mas aguenta mesmo? Você só vai saber quando um defeito acontecer, de madrugada, ou quando você mesmo causar um, de dia, com o time olhando.
Quando a Netflix levou o serviço para a nuvem, numa migração que começou em dois mil e oito, ela fez a segunda opção. Criou uma ferramenta, o **Chaos Monkey**, que desligava servidores de produção ao acaso. Quem escrevia um serviço sabia: uma máquina sua vai sumir, então o serviço precisa sobreviver a isso.

### 2. O método: um experimento, não uma bagunça (≈ 1 min 40 s)

**TELA:** um ciclo de cinco passos em volta do clone, um por vez: "1. estado normal: pedidos/min ≈ 1.200 (valor de exemplo)" → "2. hipótese: se o cache cair, os pedidos/min continuam" → "3. injetar: desligar o cache" → "4. observar: grupo de controle × grupo do experimento" → "5. corrigir e repetir". No passo 4, dois gráficos lado a lado; o do experimento cai um pouco e volta. Depois, duas versões do passo 3 lado a lado: "cache desligado" (a peça apaga, a checagem de saúde marca ✗ e o tráfego desvia em segundos) e "cache lento: +2 s (valor de exemplo)" (a peça continua acesa, a checagem marca ✓, e os bonequinhos de tarefa se acumulam no servidor até ele ganhar um halo de alerta). Rótulo: "lento engana mais que morto".

**NARRAÇÃO:**
Isso ganhou nome: **chaos engineering**, ou engenharia do caos. E o nome engana, porque o método é o oposto de bagunça. É o método científico aplicado ao seu sistema.
Primeiro, defina o **estado normal** por uma métrica que importa para o negócio, por exemplo pedidos concluídos por minuto.
Segundo, escreva uma **hipótese**: se o cache cair, os pedidos por minuto continuam no normal.
Terceiro, **injete** um defeito do mundo real: desligar uma máquina, atrasar uma dependência, encher um disco, cortar a rede entre duas peças.
Quarto, **observe**, comparando com um grupo que não sofreu o defeito.
Quinto, se a hipótese caiu, você achou um problema antes do usuário. Corrija, e repita. Depois, automatize, para o experimento rodar sempre.
Repare que o defeito injetado é sempre um que acontece de verdade. Não se trata de inventar catástrofes: o que você quer provar é que as defesas que você construiu funcionam.
E inclua sempre um experimento de lentidão, não só de queda. Uma peça desligada é fácil: a checagem de saúde percebe e o tráfego desvia. Uma peça que responde, só que em dois segundos, passa na checagem, segura as linhas de execução de quem chama e derruba o resto em cascata. É o experimento que mais acha defeito, porque testa os timeouts e o disjuntor da aula sete ponto quatro.

### 3. Pequeno primeiro, com botão de parar (≈ 1 min 20 s)

**TELA:** um alvo com três anéis: "ambiente de teste", "1% da produção", "produção". Um ponto começa no anel de dentro e só vai para fora depois de um ✓. Ao lado, um botão grande "parar o experimento" ligado à linha do SLO: quando a linha do erro cruza o SLO, o botão se aperta sozinho. Embaixo, uma lista curta de pré-requisitos com ✓: "métricas e trace (7.6) · rollback (7.7) · time presente". No fim, um cartão "backup restaurado" com dois cronômetros: "voltou em: 47 min" e "dado mais recente: 6 h antes da queda" (valores de exemplo).

**NARRAÇÃO:**
Quebrar de propósito tem regras.
Comece **pequeno**. O primeiro experimento roda num ambiente de teste. Depois, numa fatia pequena da produção. Esse tamanho tem nome: o **raio de impacto**.
Tenha uma **condição de parada**: se o erro passar do SLO, o experimento para sozinho e o sistema volta ao normal.
E tenha os pré-requisitos. Sem métricas, você não vê o que aconteceu. Sem rollback rápido, um experimento vira um incidente. Por isso esta aula fecha o módulo, e não abre.
Muitos times começam com um **game day**: um dia marcado, com o time reunido, para derrubar uma peça e ver o que acontece. Um bom primeiro experimento é restaurar o backup do banco. Backup que nunca foi restaurado é uma esperança, não um backup. E cronometre: quanto tempo levou para voltar, o seu **tempo de recuperação**, o RTO, e de quando é o último dado que voltou, o seu **ponto de recuperação**, o RPO. Esses dois números, medidos, valem mais que qualquer promessa no papel.
E anote cada experimento: a hipótese, o resultado, o que foi corrigido. Esse caderno vira a lista dos defeitos que o seu sistema comprovadamente tolera, aquela lista que a primeira aula do módulo pediu para você escrever.

### 4. O que você abre mão (≈ 20 s)

**TELA:** uma balança. Num prato, "confiança que vem de prova"; no outro, "tempo do time · risco pequeno e controlado · maturidade antes".

**NARRAÇÃO:**
O preço: tempo do time, um risco pequeno de causar o problema que você queria evitar, e maturidade antes de começar. Não é coisa do primeiro dia de um projeto. É coisa do dia em que você precisa provar que ele aguenta. E a ferramenta não substitui o método: desligar coisas sem hipótese e sem métrica é só causar uma queda.

### 5. Da prática (≈ 1 min)

**TELA:** três cartões, um por vez: "redundância igual = problema em dobro" (duas caixas idênticas caindo juntas, o desenho da 7.2); "teste passou, sistema caiu" (um ✓ de teste ao lado de um ✗ de produção); "um serviço lento, vinte caídos" (a cascata da 7.4). Depois, o projeto do aluno em acento, com um gerador de carga genérico ao lado: "carga artificial".

**NARRAÇÃO:**
Quem pratica isso conta que os experimentos ensinam três coisas que o diagrama esconde.
Redundância mal projetada não aumenta a resistência: ela só duplica o problema. É o modo comum que você já viu.
Testes automatizados não pegam o comportamento que só aparece quando as peças conversam sob carga.
E latência num único serviço pode derrubar outros vinte em cascata, sem ninguém perceber de onde veio.
E um conselho para quem está estudando: você não precisa de milhões de usuários para aprender isso. O seu próprio projeto é o laboratório. Gere carga artificial, encha o banco com dados de teste, desligue peças de propósito e veja o que quebra.

### 6. Aprofundando (≈ 3 min 40 s)

**TELA:** o título "Aprofundando", com quatro etiquetas: "A1 injetar o defeito", "A2 backup, réplica e RPO", "A3 controle e parada automática", "A4 o caderno de experimentos".

**NARRAÇÃO:**
Até aqui, o básico. Agora, o como: como injetar cada defeito com segurança, como baixar a perda de dados de verdade, como provar a causa e como guardar o que você aprendeu.

#### A1 — Como injetar o defeito, na prática

**TELA:** um ambiente de teste com três defeitos em fichas. "Queda": `docker stop cache` e o tráfego desviando. "Lentidão (a), proxy de falhas": o serviço fala com uma caixa "Toxiproxy", que repassa à dependência real com um relógio "+2 s" ou uma tesoura na conexão; rótulo "afeta só quem passa por ele". "Lentidão (b), Linux": `tc qdisc add dev eth0 root netem delay 2000ms`, com o desfazer logo abaixo, `tc qdisc del dev eth0 root`, e o rótulo "afeta TODA a interface: só em máquina de teste". "Disco cheio": um arquivo grande enchendo um disco num ambiente descartável. Sobre tudo, um cartão fixado no topo: "escreva primeiro como desfazer".

**NARRAÇÃO:**
Comece pelo que você controla, num ambiente de teste.
**Queda**: pare a peça. Por exemplo, pare o contêiner do cache, ou desligue a máquina, e veja o tráfego desviar.
**Lentidão** tem dois caminhos comuns.
O primeiro é um **proxy de falhas** entre o serviço e a dependência, como o Toxiproxy. O serviço passa a falar com o proxy, e o proxy repassa para a dependência real, acrescentando o atraso que você mandar, por exemplo dois segundos, ou cortando a conexão. É o jeito mais seguro, porque afeta só quem passa por ele.
O segundo, no Linux, é o comando tc, com o módulo netem. O primeiro comando da tela atrasa em dois segundos todo o tráfego de uma interface de rede. O segundo desfaz. Repare: ele afeta tudo o que passa pela interface. Então use só em máquina de teste, e anote o comando de desfazer **antes** de rodar.
**Disco cheio**: crie um arquivo grande no disco da peça, num ambiente descartável.
Em todos os casos, escreva primeiro como desfazer. O experimento que não sabe voltar já é um incidente.

#### A2 — Backup, réplica e como baixar o RPO

**TELA:** um primário e uma réplica; um `DELETE` sem `WHERE` cai no primário e, segundos depois, na réplica: "réplica copia o erro". Ao lado, um cofre "backup: não acompanha o erro". Três degraus: "1 backup completo diário → RPO de até 24 h"; "2 backup completo + log de escritas contínuo (PostgreSQL: arquivamento do WAL → restauração a um ponto no tempo, PITR) → RPO de minutos", com uma régua do tempo e um cursor parando pouco antes do erro; "3 réplica → para o RTO: promover é mais rápido que restaurar (aula 7.2)". Um rótulo "na prática: 2 + 3". Por fim, um cronômetro ao lado de bancos de tamanhos crescentes: "RTO da restauração cresce com o tamanho — só cronometrando você sabe o seu".

**NARRAÇÃO:**
Primeiro, uma confusão comum: **réplica não é backup**. A réplica copia tudo do primário em segundos, inclusive o erro. Um comando que apaga a tabela inteira por engano apaga na réplica também.
Backup é uma cópia que **não** acompanha o erro. E é dele que se mede o ponto de recuperação, o RPO. Há três degraus.
Um: **backup completo diário**. Na pior hora, você perde até vinte e quatro horas de dados.
Dois: **backup completo, mais o log de escritas guardado continuamente**. No PostgreSQL, isso é o arquivamento do WAL, que permite a **restauração a um ponto no tempo**. Você volta o banco a qualquer instante, até poucos minutos antes do erro, e o RPO cai para minutos.
Três: a **réplica**, que serve para o tempo de recuperação, o RTO. Se o problema é a máquina, promover a réplica é muito mais rápido que restaurar, como você viu na aula sete ponto dois.
Na prática, combinam-se o degrau dois e o três.
E o RTO de uma restauração cresce com o tamanho do banco. Só cronometrando você sabe o seu.

#### A3 — Grupo de controle e condição de parada automática

**TELA:** dois servidores atrás do balanceador, "controle" e "experimento"; só o do experimento tem o cache atrasado. Dois gráficos de "pedidos concluídos por minuto", no mesmo horário: o do controle segue reto, o do experimento cai; carimbo "hipótese caiu". Um terceiro gráfico, "ontem", riscado. Depois, a regra escrita num cartão antes do início: "se a taxa de erros do experimento passar de X% por mais de Y minutos → desfazer". O cartão é ligado por um fio a um botão "desfazer", com um alerta no meio: "automático, não depende de alguém olhando".

**NARRAÇÃO:**
Para dizer que o defeito causou a mudança, compare **ao mesmo tempo** duas partes do sistema: o grupo do experimento, que sofre o defeito, e o grupo de controle, que não sofre. Na mesma métrica de estado normal.
Comparar com "ontem" engana: o tráfego de ontem era outro.
Um exemplo: dois servidores atrás do balanceador, e só um tem o cache atrasado. Se os pedidos concluídos por minuto caem só no do experimento, a hipótese caiu.
A condição de parada se escreve como uma regra, antes de começar: se a taxa de erros do grupo do experimento passar de tanto por cento, por mais de tantos minutos, desfaça o defeito.
E a regra tem de ser automática: um alerta ligado ao comando de desfazer, ou a própria ferramenta de caos com limite. Assim ela não depende de alguém olhando a tela na hora certa.

#### A4 — O caderno de experimentos

**TELA:** uma ficha de caderno com os campos em lista: "data · estado normal (métrica e valor) · hipótese · defeito injetado e como desfazer · raio de impacto · condição de parada · resultado (com o número) · o que foi corrigido · quando repetir". As fichas se empilham e viram a lista "toleramos / não toleramos" da aula 7.1 §4, agora com um selo "com evidência". Uma ficha antiga ganha um calendário "repetir" e uma seta para uma engrenagem: "os mais importantes viram automáticos".

**NARRAÇÃO:**
Por fim, cada experimento vira uma ficha curta, sempre com os mesmos campos. Data. Estado normal, com a métrica e o valor. Hipótese. O defeito injetado e como desfazer. O raio de impacto. A condição de parada. O resultado, confirmou ou não, com o número. O que foi corrigido. E quando repetir.
O caderno é a lista, com provas, dos defeitos que o seu sistema tolera. É a mesma lista de "toleramos e não toleramos" da aula sete ponto um, agora com evidência.
E um experimento que passou hoje pode falhar amanhã, depois de uma mudança. Por isso a ficha diz quando repetir, e os mais importantes viram automáticos.

### 7. Com a IA (≈ 1 min 20 s)

#### IA1 — o básico com a IA

**TELA:** o terminal de um assistente de IA (o exemplo é o Claude Code; qualquer assistente serve), com o desenho do projeto do aluno colado em texto. O pedido: "Proponha três experimentos de caos para este projeto. Para cada um: o estado normal, a hipótese, o defeito, o raio de impacto e a condição de parada." A resposta, em três fichas: "1. derrubar o cache · hipótese: o sistema continua de pé"; "2. atrasar o banco em 2 s · hipótese: pedidos concluídos por minuto ficam acima de 95% do normal · parada: erros > 5% por 2 min · raio: 1 servidor de teste"; "3. derrubar a região inteira · raio: produção". Ao lado, um cartão "confira": "ficha 2: hipótese medível, parada e raio pequeno ✓"; "ficha 1: 'continua de pé' não é número ✗"; "ficha 3: começa pelo maior raio, em produção ✗ — pequeno primeiro". Carimbo no canto: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. O exemplo é o Claude Code, mas vale para qualquer assistente.
O básico: a IA é boa para propor experimentos. Peça três, cada um com o estado normal, a hipótese, o defeito, o raio de impacto e a condição de parada.
Depois leia como a aula ensinou. A ficha dois está boa: uma hipótese com número, uma regra de parada, um servidor de teste. A ficha um não é experimento: "continua de pé" não se mede. E a ficha três começa pelo maior raio possível, em produção. Pequeno primeiro, com botão de parar.
A hipótese, o raio e a parada são decisões suas; a IA só rascunha.

#### IA2 — aprofundando com a IA

**TELA:** um novo pedido: "Escreva o script que injeta 2 s de atraso no banco, o comando para desfazer, e me diga se a hipótese se confirmou com estes gráficos." O script aparece com duas linhas em destaque. A primeira, "alvo: qualquer servidor"; a palavra "qualquer" ganha um halo na cor de alerta e é trocada por "ambiente: teste · alvo: 1 servidor". A segunda, `tc qdisc add dev eth0 root netem delay 2000ms`, ganha a etiqueta "afeta TODA a interface" e uma seta para a alternativa da A1, "proxy de falhas (Toxiproxy): só quem passa por ele"; o comando de desfazer, `tc qdisc del dev eth0 root`, aparece **antes** do de injetar. Depois, a conclusão da IA: "a hipótese se confirmou: os pedidos concluídos ficaram estáveis em relação a ontem". "ontem" ganha ✗, e ao lado aparecem os dois gráficos da A3, "controle" e "experimento", no mesmo horário.

**NARRAÇÃO:**
Agora, aprofundando. Peça o script que injeta o defeito, o comando de desfazer, e a leitura do resultado.
Confira duas coisas antes de rodar. Se o script escolhe o alvo sem travar o ambiente: um seletor genérico demais acha a produção. E se ela usou o comando tc, que atrasa a interface inteira, quando um proxy de falhas afetaria só a dependência. Em qualquer caso, o comando de desfazer fica escrito antes do de injetar.
E quando a IA disser que a hipótese se confirmou, olhe com o que ela comparou. "Em relação a ontem" não prova nada: o tráfego de ontem era outro. Peça a comparação com o grupo de controle, no mesmo horário. Sem ela, é só uma opinião.

### 8. Fechamento do módulo (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, um mapa de metrô com a estação "Módulo 7: aguenta quedas" acendendo no projeto do aluno.

**NARRAÇÃO:**
Resumindo: confiança na recuperação vem de prova, não de desenho. Quebre de propósito, pequeno, com hipótese e botão de parar.
Com isso, o seu sistema não só cai menos: ele cai sem levar tudo junto, e você sabe provar.
No próximo módulo: onde e como guardar os dados.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um colega propõe, para sexta à tarde, desligar o banco principal de produção "para ver o que acontece". Ainda não há painel com os sinais de ouro, e o rollback é manual. Reescreva a proposta como um experimento de verdade. *(→ §2, §3)*
2. O seu experimento de desligar o cache passou: a checagem de saúde tirou o cache e os pedidos seguiram. Por que isso não prova que o sistema aguenta um cache com problema, e qual experimento você rodaria em seguida? *(→ §2, A1)*
3. Você restaura o backup do banco num ambiente de teste: leva 3 h e o dado mais recente é de 24 h antes. O SLO da loja aceita 1 h fora do ar por mês, e o negócio diz que perder um dia de pedidos é inaceitável. O que esses números dizem, e o que muda no desenho? *(→ §3, A2; aula 7.3 §2)*

<details><summary>Respostas</summary>

1. Primeiro os pré-requisitos: painel com os sinais de ouro e rollback rápido. Depois: estado normal medido (pedidos concluídos por minuto), hipótese ("se o primário cair, a réplica é promovida em menos de X min e os pedidos voltam ao normal"), raio de impacto pequeno (ambiente de teste antes da produção), condição de parada ligada ao SLO, time presente, e não numa sexta à tarde. (§2, §3)
2. Porque uma peça desligada é o caso fácil: a checagem de saúde percebe. O caso difícil é a peça lenta, que passa na checagem e segura as linhas de execução de quem chama. Próximo experimento: injetar latência no cache (por exemplo, +2 s) e conferir se o timeout e o disjuntor seguram a cascata. (§2, A1)
3. Tempo de recuperação medido: 3 h, três vezes o orçamento do mês num único incidente. Ponto de recuperação: 24 h, contra "perder um dia é inaceitável". O desenho precisa de backup contínuo (cópia do log de escritas, ou réplica), não só diário, e de um procedimento de restauração mais rápido, ensaiado de novo até caber nos números. (§3, A2)
</details>

---

## Exercício (≈ 45 min, fora do vídeo) · projeto-espinha

**Capacidade nova do projeto-espinha no Módulo 7: "o projeto aguenta uma queda e prova com dados".**

No seu projeto (o que você leva pelo curso inteiro), ou no clone se ainda não tiver um:

1. **SLO (7.3):** escreva o SLO de uma rota importante e o orçamento de erro por mês, em minutos.
2. **Observabilidade (7.6):** coloque as quatro métricas de ouro dessa rota num painel e um identificador de rastreio que aparece em todos os logs dela.
3. **Dependências (7.4):** escolha uma dependência da rota e dê a ela timeout, retry limitado com backoff e jitter (só se a operação for idempotente) e um plano B.
4. **Idempotência (7.5):** se a rota cria ou cobra algo, coloque uma chave de idempotência com restrição de unicidade no banco.
5. **Deploy (7.7):** faça um deploy e um rollback de propósito, e anote quanto tempo levou cada um.
6. **Caos (esta aula):** rode um primeiro experimento num ambiente de teste. Escreva o estado normal, a hipótese, o defeito injetado (por exemplo, desligar o cache ou atrasar a dependência em 2 s) e a condição de parada. Rode, observe no painel e anote se a hipótese se confirmou e o que você corrigiu.
7. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para propor três experimentos de caos para o seu projeto, do mais seguro ao mais arriscado. Para cada um, você mesmo decide: qual é o raio de impacto, e qual é a condição de parada? Descarte os que você não teria como observar.

Guarde as anotações: elas entram no redesenho do projeto final.

## Frase-resumo

> **Confiança na recuperação vem de prova, não de desenho. Quebre de propósito, pequeno, com hipótese e botão de parar.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Chaos engineering (engenharia do caos) | experimentos que injetam defeitos reais, de propósito, para provar que o sistema se recupera |
| Chaos Monkey | ferramenta da Netflix que desligava servidores de produção ao acaso |
| Estado normal (*steady state*) | o comportamento do sistema medido por uma métrica de negócio, usado como referência |
| Hipótese | o que você espera que aconteça com o estado normal quando o defeito for injetado |
| Raio de impacto | quanto do sistema e dos usuários o experimento pode afetar |
| Condição de parada | a regra que encerra o experimento sozinha se o estrago passar do limite |
| Game day | um dia marcado, com o time reunido, para derrubar peças de propósito e treinar a recuperação |
| Falha cinza (peça lenta) | peça que continua respondendo, só que devagar ou com erros às vezes; passa na checagem de saúde e engana mais que uma peça caída |
| Tempo de recuperação (*RTO*) | quanto tempo o sistema leva para voltar depois de uma queda |
| Ponto de recuperação (*RPO*) | quanto dado se perde numa queda, medido em tempo (o dado mais recente que volta) |
| Grupo de controle | a parte do sistema que não sofre o defeito e serve de comparação, no mesmo período |
| Restauração a um ponto no tempo (*PITR*) | voltar o banco a qualquer instante, a partir de um backup completo mais o log de escritas guardado continuamente |
| Toxiproxy | ferramenta que fica entre o seu serviço e uma dependência e injeta lentidão, corte ou erro na conexão |
