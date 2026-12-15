# Banco de perguntas — Aula 5.1 — Comece pelas perguntas, não pela tecnologia

> Documentação interna. Feito pela skill `escola-conteudo-e-perguntas` em 2026-12-15, comparado com a linha 5.1 da `GRADE.md` ("fazer as perguntas certas antes de desenhar qualquer coisa") e com a ficha do módulo 5. Ponteiros: `§n` = seção do roteiro; `An` = parte rotulada da seção narrada "Aprofundando" do roteiro.

## Mapa do assunto

### 1. Conceitos
- a arquitetura responde a um problema; sem o problema, o desenho é chute → §2
- pergunta zero ("o que este problema testa?") → §2, §3
- as perguntas de sempre (prancheta de 8) → §2
- funções do núcleo → §2
- "cada resposta muda o desenho"; 1 usuário × 5 milhões são sistemas diferentes → §2
- a tecnologia vem depois, como consequência → §2
- entrevista × cliente real → §4
- fora do escopo → §4
- suposição explícita → §5
- origem da resposta (cliente, enunciado, suposição) → A1

### 2. Números e contas
- posições por segundo = motoristas ativos ÷ intervalo de envio (100.000 ÷ 4 s = 25.000/s) → §3
- comparar a carga revelada com a carga "óbvia" (pedido de corrida, raro perto disso) → §3
- ordem de grandeza importa mais que o valor exato → §3
- tempo de perguntar numa entrevista (3 a 10 min em ~45 min, guia de livros de preparação) → A2

### 3. Como fazer
- montar a prancheta e responder com número ou faixa → §2, exercício
- escrever suposição com etiqueta "suposição: … (confirmar)" → §5
- registrar pergunta · resposta · origem · impacto, com dono da suposição → A1
- escrever a linha "fica de fora", com motivo → §4, A1
- treinar com a IA no papel de cliente que só responde ao que é perguntado → §6, exercício
- pedir à IA a prancheta marcando as respostas que mudam o desenho, e conferir a saída → §8

### 4. Julgamento
- entrevista: pergunte só o que falta e diga as suposições em voz alta; cliente real: esclareça tudo e escreva → §4
- custo de perguntar é tempo; risco de nunca sair das perguntas → §5
- quando parar: as respostas que faltam não mudariam o desenho → A2
- ordem: pergunta zero → núcleo → perguntas que mudam o desenho → A2, A3
- descobrir o foco antes de gastar tempo (escala ou funcionalidade?) → §6

### 5. Crenças erradas (com o caso que refuta)
- "quem começa desenhando está mais adiantado" → §1, §6 (armazenamento de arquivos: réplicas e balanceadores não eram o problema)
- "sistema grande é o sistema pequeno, maior" → §2
- "a maior carga do app de corridas é o pedido de corrida" → §3 (posição dos motoristas)
- "em entrevista, pergunte tudo de novo" → §4 (o enunciado já traz os números)
- "suposição tem que estar certa; na dúvida, não assuma" → §5 (suposição escrita se corrige; escondida vira defeito)
- "o número que a IA deu é dado" → §8

### 6. Casos reais
- app de corridas (como o Uber): posição a cada poucos segundos como maior carga → §3 (valores de exemplo, não números da empresa)
- desafio de armazenamento de arquivos (como o Google Drive): o foco é a funcionalidade (upload grande, retomar) → §6
- venda de ingressos: não vender o mesmo assento duas vezes → §2

### 7. Ligações
- vem de: Nível 1 (desenhar cliente, API e banco; prova do Nível 1)
- vai para: 5.2 (respostas viram requisitos), 5.3 (quem usa e quantos → parâmetro de carga), 5.5 (quanto dado, crescimento), 5.6 (leitura × escrita), módulos 6, 7, 11 e 12 (velocidade, fora do ar, dado atrasado) → A3
- confunde-se com: requisito (a pergunta é o meio; o requisito é a resposta escrita) → §4, glossário

### Lacunas que ficaram
- nenhum caso real **datado** com número público da empresa: o app de corridas usa valores de exemplo (já marcado no roteiro). Não foi acrescentado número da Uber por falta de fonte conferida nesta revisão.

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar por que as perguntas vêm antes do desenho e da tecnologia;
- **O2** decidir qual é a pergunta zero de um enunciado novo e qual pergunta fazer primeiro por causa dela;
- **O3** calcular a carga que uma resposta sobre comportamento revela e compará-la com a carga "óbvia";
- **O4** diferenciar a postura de entrevista da de cliente real, e decidir quanto perguntar e quando parar;
- **O5** registrar suposições explícitas (com origem e dono) e o que fica de fora;
- **O6** criticar uma prancheta ou uma resposta de IA que pula para a tecnologia ou trata suposição como fato.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique com suas palavras por que "um sistema para cinco milhões de pessoas não é o sistema de uma pessoa, só que maior".
- *Gabarito:* cada resposta da prancheta muda o desenho. Com uma pessoa, um servidor e um banco bastam; com milhões, aparecem várias máquinas, divisão de carga e de dados. Não é a mesma forma esticada: são peças e decisões diferentes.
- *Erro típico:* "é só pôr um servidor mais forte". Trata escala como tamanho da mesma peça, e não como mudança de desenho.

**P2 · O1 · explicar · → §2**
Por que nenhuma das oito perguntas da prancheta tem nome de tecnologia?
- *Gabarito:* porque a tecnologia é consequência das respostas. Perguntar "vai usar fila?" antes de saber quão rápido precisa responder é escolher a solução antes do problema.
- *Erro típico:* "porque a tecnologia é escolhida pela empresa". Confunde preferência de ferramenta com o que o problema pede.

**P3 · O2 · decidir · → §2, A2**
Enunciado: "projete um sistema de votação ao vivo de um reality show, aberto por 10 minutos". Qual é a resposta provável da pergunta zero, e qual pergunta você faz primeiro?
- *Gabarito:* o difícil é o pico: muita gente votando nos mesmos poucos minutos, sem perder voto nem contar duas vezes. A primeira pergunta é sobre esse momento: quantos votos se esperam nos 10 minutos (e se uma pessoa pode votar mais de uma vez).
- *Erro típico:* começar por "quantos usuários cadastrados?". O total de cadastros importa pouco perto da concentração nos 10 minutos.

**P4 · O3 · calcular · → §3**
Um app de entregas tem 30.000 entregadores ativos, cada um mandando a posição a cada 5 segundos. No horário de pico chegam cerca de 5 pedidos por segundo. Quantas escritas de posição por segundo? Qual carga é maior?
- *Gabarito:* 30.000 ÷ 5 = **6.000 escritas/s**. Pedidos: **5/s**. A posição é mais de mil vezes maior. A pergunta sobre comportamento ("a cada quanto manda a posição?") revelou a carga principal.
- *Erro típico:* multiplicar em vez de dividir (30.000 × 5 = 150.000/s), ou olhar só para os pedidos porque "é o que o app vende".

**P5 · O3 · calcular · → §3**
No mesmo app da P4, o produto quer mostrar o entregador "mais suave" no mapa, com posição a cada 1 segundo. O que acontece com as escritas de posição?
- *Gabarito:* 30.000 ÷ 1 = **30.000/s**, cinco vezes mais. Uma decisão de produto (intervalo) mudou a maior carga do sistema; é por isso que a pergunta vai à prancheta antes do desenho.
- *Erro típico:* "não muda nada, o número de entregadores é o mesmo". Ignora que a carga é entregadores ÷ intervalo.

**P6 · O4 · diferenciar · → §4**
Qual a diferença entre o que você faz com as perguntas numa entrevista de system design e com um cliente real? Dê um exemplo de cada.
- *Gabarito:* na entrevista os números costumam vir no enunciado: pergunte só o que falta e diga as suposições em voz alta ("vou supor 5 anos de retenção"). Com cliente real quase nada vem pronto: esclareça tudo e escreva, porque as respostas viram os requisitos ("o dono disse: no almoço não pode cair").
- *Erro típico:* "na entrevista não se pergunta nada, para não parecer inseguro". O §4 e o §6 dizem o contrário: pergunte o que falta.

**P7 · O4 · decidir · → A2**
Entrevista de 45 minutos. Você está há 15 minutos perguntando e ainda não desenhou nada; faltam respostas sobre relatórios e sobre o idioma da interface. O que você faz?
- *Gabarito:* para de perguntar. Essas respostas não mudam o desenho do núcleo; viram suposições ditas em voz alta, e você começa a desenhar. Os livros de preparação sugerem de 3 a 10 minutos para esta fase; 15 já é o risco de "nunca sair das perguntas" (§5).
- *Erro típico:* "continuo até ter todas as respostas, porque desenho sem resposta é chute". Chute é desenho sem as respostas que **mudam** o desenho; as outras podem ser suposição.

**P8 · O5 · achar · → A1**
Numa prancheta registrada como em A1, onde você vê, sem perguntar a ninguém, se o número "2 anos de pedidos" veio do cliente ou foi assumido? E onde vê quem precisa confirmar?
- *Gabarito:* na coluna **origem** ("suposição") e no texto da própria resposta, que traz o dono ("confirmar com o contador"). Uma suposição sem dono nunca é confirmada.
- *Erro típico:* procurar na coluna "resposta" e tratar o número como fato, porque está escrito.

**P9 · O5 · decidir · → §4, A1**
O cliente de um app de agendamento para salão de beleza comenta, de passagem, "um dia quero cobrar pelo app também". O que você escreve, e onde?
- *Gabarito:* na linha "fica de fora": "nesta versão não tem pagamento pelo app (combinado com o cliente em <data>)". Isso evita que o desenho cresça sem ninguém decidir e evita meses de discussão depois.
- *Erro típico:* já desenhar o pagamento "para não ter de refazer". É crescer o escopo sem decisão.

**P10 · O5 · diferenciar · → §5, glossário**
Qual a diferença entre uma suposição explícita e uma suposição escondida? Por que uma vira defeito de arquitetura e a outra não?
- *Gabarito:* a explícita está escrita, com a etiqueta "suposição", e pode ser corrigida quando a resposta chegar. A escondida foi usada no desenho sem ninguém saber; quando está errada, ninguém sabe o que revisar, e o erro aparece como defeito.
- *Erro típico:* "a explícita está certa e a escondida está errada". As duas podem estar erradas; a diferença é se dá para achar e corrigir.

**P11 · O1 · refutar · → §6**
Um colega diz: "em entrevista de armazenamento de arquivos, mostre que sabe escalar: desenhe réplicas, balanceador e banco dividido logo de cara". Responda com o caso da aula.
- *Gabarito:* nesse desafio o difícil é a funcionalidade: subir um arquivo enorme e retomar quando a conexão cai. Quem gasta o tempo em réplicas e balanceadores perde o que a entrevista testava. A pergunta zero vem antes.
- *Erro típico:* concordar, porque "escala sempre impressiona". A escala só importa se for o que o problema testa.

**P12 · O3 · refutar · → §3**
Um colega diz: "no app de corridas, o que mais pesa é o pedido de corrida, afinal é o que gera dinheiro". Responda.
- *Gabarito:* o pedido é raro perto das posições. Com 100 mil motoristas mandando posição a cada 4 s, são 25 mil escritas por segundo só de posição (valores de exemplo). A carga vem do comportamento, não do que gera receita.
- *Erro típico:* aceitar porque "o pedido é a função principal". Função principal ≠ maior carga.

**P13 · O6 · interpretar · → §8**
Você pediu à IA o desenho de um app de pedidos e recebeu: "Use microsserviços, Kafka e um cluster de Kubernetes. Considerando 1 milhão de usuários, serão necessários 20 servidores." O que há de errado, nos dois pontos que a aula mandou conferir?
- *Gabarito:* (1) pulou para a tecnologia (microsserviços, Kafka, cluster) sem nenhuma pergunta sobre quem usa, quanto e quão rápido; (2) "1 milhão de usuários" aparece como fato, sem a etiqueta "suposição". O que pedir de volta: as perguntas que faltam e as suposições marcadas.
- *Erro típico:* discutir só se 20 servidores é muito ou pouco. A conta é o sintoma; o erro é não ter perguntado e não ter marcado a suposição.

**P14 · O6 · interpretar · → §2, A3**
A prancheta de um colega para uma rede social de fotos tem: "quantos usuários: 2 milhões (cliente)"; "leitura × escrita: ?" ; "pode mostrar dado atrasado: ?"; "idioma: português (cliente)". Ele vai começar o desenho. Qual pergunta em aberto você manda confirmar primeiro, e por quê?
- *Gabarito:* "leitura × escrita" (ou "dado atrasado"; as duas mexem no desenho). Pela A3, a proporção decide se o peso vai para cache e cópias de leitura ou para dividir as escritas; o atraso aceitável decide se cache e cópias podem ser usados. O idioma já respondido não muda o desenho.
- *Erro típico:* "está bom, já tem o número de usuários". O número de usuários sozinho não diz onde está o peso.

**P15 · O6 · interpretar · → §8**
Você pediu à IA a prancheta da lanchonete como tabela, com as perguntas que mais mudam o desenho no topo, e recebeu, nesta ordem: "1. Idioma do app: português (cliente) · 2. Cor da marca: verde (cliente) · 3. Pedidos por dia: 1 milhão · 4. Pode ficar fora do ar no almoço?: (vazio)". O que você aponta na revisão?
- *Gabarito:* (1) "1 milhão" não tem origem: é suposição e não diz, e precisa da etiqueta e de um dono para confirmar (para uma lanchonete, o número ainda parece alto demais); (2) a ordem está invertida: idioma e cor não mudam o desenho; pedidos por dia e fora do ar no almoço mudam (quantas máquinas, se precisa de uma segunda pronta), então vêm primeiro; (3) a pergunta de fora do ar está sem resposta: é a primeira a levar ao dono.
- *Erro típico:* corrigir só o número e aceitar a tabela. A ordem também é saída da IA, e a coluna "o que muda no desenho" decide o que se confirma primeiro (A1).

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P2, P11 · O2: P3 · O3: P4, P5, P12 · O4: P6, P7 · O5: P8, P9, P10 · O6: P13, P14, P15.
- **Contagem por tipo:** explicar 2 (P1, P2) · calcular 2 (P4, P5) · achar 1 (P8) · diferenciar 2 (P6, P10) · decidir 3 (P3, P7, P9) · refutar 2 (P11, P12) · interpretar 3 (P13, P14, P15). **Total: 15.**
- **Ponteiros:** todos apontam para §2–§8, A1–A3 ou o glossário desta aula; nenhum aponta para aula posterior. A3 cita aulas posteriores só como "aula que aprofunda", e as perguntas cobram apenas **que** a resposta mexe naquela parte, o que A3 ensina.
- **Números das perguntas ≠ exemplos:** P4/P5 usam 30.000 entregadores a 5 s e 1 s (o exemplo é 100.000 a 4 s; P12 retoma o exemplo de propósito, porque refuta a crença sobre o caso da aula).
- **Releitura como aluno:** P4 dá os pedidos já em "por segundo", porque a conversão de "por dia" para "por segundo" só é ensinada na 5.5. P7 depende do tempo de entrevista, que está em A2.
- **Teste da aula (roteiro):** mantidas as 3 perguntas (decidir · interpretar · decidir), agora com ponteiros §2, §3 e §4–§5.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa do assunto em 7 camadas; objetivos O1–O6; banco de 14 perguntas com os 7 tipos. Conteúdo novo só como leitura: A1 (prancheta como registro, origem e dono da suposição, linha "fica de fora" com motivo), A2 (ordem das perguntas, quando parar, tempo de entrevista), A3 (que parte do desenho cada pergunta move). Glossário: "origem da resposta". Narração sem mudança (741 palavras). Nenhum erro de precisão encontrado no conteúdo existente. Lacuna: nenhum caso real datado com número público (o app de corridas segue com valores de exemplo).
- **2026-12-15 (decisão do dono):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam válidos. Sem teto de tempo para a aula.
- **2026-12-15 (ordem nova da aula):** o Com a IA (§8) vem depois do Aprofundando e vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os ponteiros → §8 continuam válidos. Pergunta nova P15 (interpretar a saída da IA no IA2, → §8). Nenhuma parte A usava algo que só o Com a IA antigo apresentava.
