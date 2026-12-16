# Aula 5.1 — Comece pelas perguntas, não pela tecnologia

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Requisitos e estimativas: decidir com números |
| Duração-alvo | ~8,4 min de narração (≈ 1462 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação |
| Objetivo | Ao final, o aluno faz as perguntas certas antes de desenhar qualquer coisa: descobre o que o problema testa, pergunta o que falta e registra as suposições. |
| Pré-requisito | Nível 1 completo (módulos 0 a 4) |
| Fontes (internas, não narradas) | S2 K4 (arquitetura começa por perguntas) · S3 L05 (G22; insights I2-71, I2-74: cada resposta muda a arquitetura, um usuário × cinco milhões) · E1, vídeo `E1:V27` [11:01–11:30] (em entrevista, pergunte o tráfego e a proporção) · E1, vídeo `E1:V15` [42:30–43:01] (descobrir o foco do desafio) · `MAPA-DE-NECESSIDADES.md` decisão #35 (entrevista × cliente real) e passo 0 da decisão #6 |
| Aplicação de referência | Uber (real: o que faz × quão rápido precisa achar o motorista) · armazenamento de arquivos na nuvem (real, como o Google Drive: o foco é a funcionalidade, não a escala) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 15 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): escopo explícito ("o que fica de fora"); bloco novo "Com a IA"; teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1 (prancheta como registro: origem e dono da suposição), A2 (quanto perguntar e quando parar) e A3 (que parte do desenho cada pergunta move); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** um quadro em branco com o título "Projete um app de corridas". À esquerda, uma mão já começa a desenhar: peça **Cliente**, peça **Servidor (API)**, peça **Banco de dados**, uma peça **Fila**, um **Balanceador**. À direita, outra mão não desenha nada: escreve uma lista que começa com "Quantas pessoas usam?".

**NARRAÇÃO:**
Alguém pede: projete um app de corridas, como o Uber.
Uma pessoa pega a caneta e começa a desenhar caixas: servidor, banco, fila, balanceador.
Outra pessoa não desenha nada. Começa a perguntar.
Quem está mais perto de uma boa arquitetura é a segunda. Esta aula mostra por quê.

### 2. O conceito: perguntas antes do desenho (≈ 1 min 25 s)

**TELA:** uma prancheta com o título **Antes do quadro**. Os itens entram um por um, cada um com uma caixa de marcar vazia:
- 0. O que este problema testa?
- 1. Quem usa, e quantos?
- 2. Quais são as 2 ou 3 funções do núcleo?
- 3. Quanto se lê e quanto se escreve?
- 4. Quanto dado, e de que tamanho?
- 5. Quão rápido precisa responder?
- 6. Pode mostrar dado atrasado?
- 7. Pode ficar fora do ar? Quanto?
- 8. Quanto cresce em um ano?
Ao lado, dois quadros pequenos: "1 usuário" com uma peça **Servidor (API)** e uma peça **Banco de dados**; "5.000.000 de usuários" com várias peças. Rótulo embaixo: "sistemas diferentes" (valores de exemplo).

**NARRAÇÃO:**
A arquitetura existe para responder a um problema. Sem conhecer o problema, qualquer desenho é chute.
Por isso, antes de qualquer caixa, vem uma lista de perguntas. A primeira é a pergunta zero: **o que este problema testa?** Em alguns sistemas o difícil é o volume; em outros, é uma funcionalidade delicada, como não vender o mesmo assento duas vezes.
Depois vêm as perguntas de sempre. Quem usa, e quantos? Quais são as duas ou três funções do núcleo, sem as quais o produto não existe? Quanto se lê e quanto se escreve? Quanto dado, e de que tamanho? Quão rápido precisa responder? Pode mostrar um dado alguns segundos atrasado? Pode ficar fora do ar, e por quanto tempo? Quanto cresce em um ano?
**Cada resposta muda o desenho.** Um sistema para uma pessoa e um sistema para cinco milhões de pessoas não são o mesmo sistema maior: são sistemas diferentes.
E perceba que nenhuma dessas perguntas tem nome de tecnologia. A tecnologia vem depois, como consequência das respostas.

### 3. Exemplo real: o app de corridas (≈ 1 min)

**TELA:** um mapa genérico com pontinhos de carro. Duas colunas aparecem: "o que ele faz" (pedir corrida, achar motorista, acompanhar o carro) e "quão rápido" (achar motorista em poucos segundos, posição nova a cada 4 s). Embaixo, uma conta escrita à mão: "100.000 motoristas ativos ÷ 4 s = 25.000 posições por segundo" (valores de exemplo). A seta da conta acende a pergunta 3 da prancheta.

**NARRAÇÃO:**
Vamos ao app de corridas. A pergunta zero: o que ele testa? Achar um motorista perto, rápido, com carros que não param de se mexer.
Agora as perguntas de sempre. O que ele faz? O passageiro pede a corrida, o sistema acha um motorista e os dois acompanham o carro no mapa.
E como precisa se comportar? Achar o motorista em poucos segundos. E cada celular de motorista manda a posição a cada poucos segundos.
Repare no que essa resposta faz. Com cem mil motoristas ativos mandando a posição a cada quatro segundos, são vinte e cinco mil escritas por segundo, só de posição. Valores de exemplo, mas a ordem de grandeza é a que importa.
Uma pergunta sobre o comportamento acabou de revelar a maior carga do sistema. E ela não é o pedido de corrida, que é raro perto disso.

### 4. Entrevista ou cliente real? (≈ 1 min)

**TELA:** o quadro se divide em dois. À esquerda, "entrevista": um enunciado pronto com os números já escritos, e só duas linhas em branco marcadas "falta". À direita, "cliente real": um enunciado de uma linha, "quero um app de pedidos", e a prancheta inteira em branco. Embaixo dos dois lados entra a mesma faixa: "fica de fora: pagamento parcelado, app de entregador, relatórios fiscais" (valores de exemplo).

**NARRAÇÃO:**
Um cuidado: o lugar muda quantas perguntas você faz.
Numa entrevista de system design, os requisitos costumam vir no enunciado, com números. Ali, pergunte **só o que falta**, e diga em voz alta as suposições que você fez para preencher o resto.
Com um cliente real, quase nada vem pronto. Aí você esclarece tudo, e **escreve as respostas**. Elas viram os requisitos, que são o assunto da próxima aula.
Nos dois casos, escreva também **o que fica de fora**. Uma linha dizendo "nesta versão, não tem pagamento parcelado nem app de entregador" evita meses de discussão depois, e protege o desenho de crescer sem ninguém decidir.

### 5. O que você abre mão (≈ 30 s)

**TELA:** um relógio ao lado da prancheta, girando. Algumas caixas ficam marcadas, outras recebem a etiqueta "suposição: 1 milhão de usuários (confirmar)".

**NARRAÇÃO:**
O custo de perguntar é tempo. E existe o risco de nunca sair das perguntas.
Você não vai saber tudo antes de começar. Quando uma resposta não existe, faça uma **suposição explícita**, anote e siga em frente. Uma suposição escrita pode ser corrigida depois; uma suposição escondida vira defeito de arquitetura.

### 6. Da prática (≈ 50 s)

**TELA:** o enunciado de um serviço de armazenamento de arquivos. Duas lentes passam por cima: a lente "escala" fica cinza; a lente "funcionalidade" acende "upload grande" e "retomar upload que caiu". Depois, uma janela de conversa genérica, sem marca: "Faça o papel de um cliente que quer um app de pedidos. Responda só ao que eu perguntar."

**NARRAÇÃO:**
Dois conselhos de quem faz isso todo dia.
O primeiro: em entrevista, quando os números não vierem, pergunte. Qual é o tráfego por dia? Qual é a proporção entre leitura e escrita? É com esses números que a conta começa.
O segundo: descubra o foco antes de gastar tempo. No desafio clássico de armazenamento de arquivos, como o Google Drive, o difícil não é a escala. É a funcionalidade: subir um arquivo enorme e retomar quando a conexão cai. Quem passa a entrevista desenhando réplicas e balanceadores perde o que importava.
Para treinar, peça à IA que você usa para fazer o papel de um cliente que só responde ao que você perguntar. As perguntas que você esqueceu aparecem rápido.

### 7. Aprofundando (≈ 3 min 10 s)

**TELA:** a prancheta do §2 encolhe para o canto. Entra o título "Aprofundando" e três rótulos: A1, A2, A3.

**NARRAÇÃO:**
Até aqui, o básico: perguntar antes de desenhar. Agora, três coisas que fazem a prancheta funcionar de verdade: como registrar as respostas, quanto perguntar e o que cada pergunta move no desenho.

#### A1 — A prancheta como registro: pergunta, resposta, origem, impacto

**TELA:** a prancheta vira uma tabela de quatro colunas: "Pergunta", "Resposta", "Origem", "Se a resposta mudar, o que muda no desenho". As linhas entram uma a uma:
- "Quem usa, e quantos?" · "3.000 pedidos por dia, quase todos entre 11 h e 14 h" · "cliente (dono da lanchonete)" · "número de servidores; se precisa de balanceador"
- "Pode ficar fora do ar?" · "no almoço, não" · "cliente" · "se precisa de uma segunda máquina pronta para assumir"
- "Quanto dado guarda?" · "suposição: 2 anos de pedidos (confirmar com o contador)" · "suposição" · "tamanho do banco; quanto custa guardar"
Rótulo: "valores de exemplo". No fim da folha, uma linha: "fica de fora: pagamento parcelado (decidido com o cliente em 15/12)".

**NARRAÇÃO:**
No papel, a prancheta vira uma tabela com quatro colunas: a pergunta, a resposta, a origem da resposta e o que muda no desenho se a resposta mudar.
Veja o exemplo de uma lanchonete. Três mil pedidos por dia, quase todos no almoço: quem disse foi o dono. Fora do ar no almoço, não pode: também foi o dono. Quanto tempo guardar os pedidos? Ninguém sabe ainda. Então a linha diz: suposição, dois anos, confirmar com o contador.
Três regras para preencher.
Primeira: **toda resposta tem origem**. Cliente, enunciado ou suposição. Quem lê a tabela sabe na hora em que número pode confiar.
Segunda: **suposição tem dono e prazo**. Escreva quem confirma e, se puder, até quando. Suposição sem dono nunca é confirmada.
Terceira: **a última coluna decide a ordem**. As perguntas cuja resposta muda o desenho, como escala, fora do ar e atraso aceitável, são confirmadas primeiro. As que não mudam nada podem esperar.
E a linha "fica de fora" entra no fim da mesma folha, com o motivo e a data em que foi decidido.

#### A2 — Quanto perguntar, e quando parar

**TELA:** uma escada de três degraus: "1. pergunta zero" → "2. funções do núcleo" → "3. perguntas que mudam o desenho". Abaixo da escada, uma caixa cinza: "o resto vira suposição". Depois, um relógio de entrevista de 45 min com uma fatia marcada "3 a 10 min: entender e fechar o escopo".

**NARRAÇÃO:**
Quanto perguntar? Existe uma ordem.
Primeiro a pergunta zero, porque ela diz onde gastar o tempo. Depois, as funções do núcleo. Depois, as perguntas cuja resposta muda o desenho. O resto pode virar suposição.
E quando parar? Quando as respostas que faltam não mudariam o desenho, ou quando ninguém tem a resposta agora. Nesse ponto, faça a suposição explícita e siga.
Numa entrevista, o tempo é curto. Os livros de preparação costumam sugerir algo entre três e dez minutos para entender o problema e fechar o escopo, numa entrevista de uns quarenta e cinco minutos. Passou disso sem desenhar nada, é o risco que você viu agora há pouco: não sair das perguntas.
Com cliente real, o tempo é maior, mas a regra é a mesma: as respostas que mudam o desenho vêm primeiro, por escrito.

#### A3 — Que parte do desenho cada pergunta move

**TELA:** uma tabela de três colunas: "Pergunta da prancheta", "O que a resposta decide (exemplos)", "Aula que aprofunda". As linhas acendem uma a uma, junto com a narração:
- 0. O que este problema testa? · onde você gasta o tempo: volume, tempo real ou uma funcionalidade delicada · esta aula
- 1. Quem usa, e quantos? · uma máquina ou várias, e se precisa de balanceador · 5.3, 5.4
- 2. Funções do núcleo · quais peças existem no desenho · 5.2
- 3. Quanto se lê e quanto se escreve? · muita leitura pede cache e cópias para leitura; muita escrita pede dividir o banco · 5.6
- 4. Quanto dado, de que tamanho? · um banco basta ou é preciso dividir; arquivos grandes vão para um armazenamento de arquivos · 5.5
- 5. Quão rápido responder? · o que fica na requisição e o que vai para uma fila, para ser feito depois · módulo 6
- 6. Pode mostrar dado atrasado? · se sim, cache e cópias ajudam; se não, a leitura vai ao dado mais novo · módulos 6, 11 e 12
- 7. Pode ficar fora do ar? · se precisa de máquina reserva e troca automática · módulo 7
- 8. Quanto cresce em um ano? · quanta folga deixar desde o começo · 5.4, 5.5

**NARRAÇÃO:**
Por último, um mapa: que parte do desenho cada pergunta move.
A pergunta zero decide onde você gasta o tempo. Quem usa, e quantos, decide se é uma máquina ou várias, e se precisa de balanceador, a peça que divide as requisições entre as máquinas. As funções do núcleo decidem quais peças existem.
Quanto se lê e quanto se escreve: muita leitura pede cache, que é uma cópia rápida do que é lido, e cópias do banco só para leitura. Muita escrita pede dividir o banco.
Quanto dado: se um banco basta, e se arquivos grandes vão para um armazenamento próprio de arquivos.
Quão rápido responder: o que fica na requisição e o que vai para uma fila, para ser feito depois.
Pode mostrar dado atrasado? Se pode, cache e cópias ajudam. Se não pode, a leitura vai ao dado mais novo.
Pode ficar fora do ar? Isso decide se precisa de máquina reserva com troca automática. E quanto cresce em um ano decide quanta folga deixar desde o começo.
Você não precisa saber ainda **como** fazer cada coisa dessa tabela. As aulas da última coluna ensinam. O que esta aula pede é saber **que** a resposta mexe naquela parte, para perguntar primeiro.

### 8. Com a IA (≈ 1 min 20 s)

#### IA1 — o básico com a IA

**TELA:** um terminal com o Claude Code aberto (exemplo; qualquer assistente de IA serve). O pedido aparece em texto: "Vou projetar um app de pedidos para uma lanchonete. Antes de propor qualquer tecnologia, responda à pergunta zero (o que este problema testa?) e liste as perguntas que faltam. Todo número que você usar, escreva como 'suposição:'." A resposta entra, curta (exemplo plausível):
- "Pergunta zero: o pico do almoço, muitos pedidos em pouco tempo."
- "Perguntas: quantos pedidos por dia? pode ficar fora do ar no almoço? quanto tempo guardar os pedidos? quanto cresce em um ano?"
- "Suposição: 3.000 pedidos por dia."
Ao lado, um cartão "confira" com três itens que ganham ✓ um a um: "disse onde está a dificuldade", "nenhuma tecnologia ainda", "o número tem a etiqueta 'suposição'".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. No curso, o exemplo é o Claude Code; qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Peça a pergunta zero e as perguntas que faltam, antes de qualquer tecnologia, e peça que todo número venha marcado como suposição.
Leia a resposta e confira com a aula. Ela disse onde está a dificuldade: o pico do almoço. Listou perguntas de quem usa, quanto e quão rápido. Não propôs nenhuma peça. E o número de pedidos veio com a etiqueta "suposição". Se faltar uma dessas três coisas, peça de novo.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Monte a prancheta como tabela: pergunta, resposta, origem e o que muda no desenho se a resposta mudar. Ponha primeiro as perguntas que mais mudam o desenho. Depois, faça o papel do dono da lanchonete e responda só ao que eu perguntar." A resposta (exemplo) entra como tabela; três trechos ganham ✗, com a correção ao lado:
- "Tecnologia: microsserviços, fila e cluster" ✗ "pulou para a tecnologia antes das respostas"
- "Usuários: 1 milhão · origem: (vazio)" ✗ "número sem origem: é suposição e não diz"
- "1ª linha: idioma do app · última linha: pode ficar fora do ar?" ✗ "a ordem não segue o que muda o desenho (A1, A3)"

**NARRAÇÃO:**
Agora, aprofundando. Peça a prancheta como tabela, com a origem de cada resposta e o que muda no desenho, e com as perguntas que mais mexem nele no topo. Depois, peça que ela faça o papel do dono e responda só ao que você perguntar. As perguntas que você esqueceu aparecem rápido.
Na revisão, três erros típicos. Primeiro, pular direto para a tecnologia: fila, cluster, microsserviços, antes de saber quem usa. Segundo, número inventado apresentado como fato. "Um milhão de usuários" sem origem é suposição, e toda suposição da IA precisa da etiqueta, igual às suas. Terceiro, a ordem. Se a primeira linha é o idioma do app e o fora do ar ficou no fim, a tabela não seguiu a coluna que decide o que se confirma primeiro. Aponte o erro e peça de novo.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: antes de desenhar, pergunte o que o problema testa, faça as perguntas de sempre e anote as suposições.
Na próxima aula: como transformar essas respostas em requisitos, separando o que o sistema faz de como ele precisa se comportar.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você recebe o enunciado "projete a venda de ingressos de um grande show". Qual é a resposta provável da pergunta zero, e qual pergunta você faria primeiro por causa dela? *(→ §2)*
2. No app de corridas, que pergunta revelou a maior carga do sistema, e qual era essa carga? *(→ §3)*
3. Numa entrevista, o enunciado já traz quase todos os números, mas não diz quanto tempo um arquivo fica guardado. O que você faz, e o que muda se a sua suposição estiver errada? *(→ §4, §5)*

<details><summary>Respostas</summary>

1. O difícil não é listar shows: é não vender o mesmo assento duas vezes com muita gente tentando comprar no mesmo minuto. Por isso, a primeira pergunta é sobre esse momento: quantas pessoas entram na abertura das vendas, e para quantos assentos. A pergunta zero diz onde está a dificuldade e evita gastar tempo no que não importa (§2).
2. A pergunta sobre o comportamento: a cada quantos segundos o celular do motorista manda a posição. Com muitos motoristas, isso vira dezenas de milhares de escritas por segundo, bem mais que os pedidos de corrida (§3).
3. Pergunta só o que falta; se não houver resposta, assume um valor, diz em voz alta e anota ("suposição: guardado por 5 anos"). Se estiver errado, muda o volume guardado e, com ele, quantos bancos ou discos o desenho pede; por isso a suposição fica visível, para ser corrigida (§4, §5; o registro com origem e dono está em A1).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha um app que você usa todo dia. Responda à pergunta zero: **o que esse sistema testa?** (volume, tempo real, uma funcionalidade delicada, outra coisa?)
2. Escreva as oito perguntas da prancheta para ele e responda cada uma com um número ou uma faixa. Onde não souber, escreva "suposição:" e o valor que você assumiria.
3. Com a IA que você usa (no curso, o Claude Code serve de exemplo): peça que ela faça o papel do dono desse app e responda **só ao que você perguntar**. Faça as suas perguntas. No fim, peça que ela diga quais perguntas importantes você não fez.
4. Compare as respostas dela com as suas suposições. Qual suposição mais mudaria o desenho se estivesse errada?

## Frase-resumo

> **Antes de desenhar, pergunte: o que este problema testa, quem usa, quanto, quão rápido. Cada resposta muda o desenho; a tecnologia vem depois.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Pergunta zero | "o que este problema testa?": onde está a dificuldade real do sistema |
| Requisito | o que o sistema precisa fazer ou cumprir, combinado antes de construir |
| Suposição explícita | um valor que você assumiu por falta de resposta, anotado para ser confirmado depois |
| Funções do núcleo | as duas ou três funções sem as quais o produto não existe |
| Fora do escopo | o que a versão combinada não faz, escrito para ninguém presumir o contrário |
| Entrevista de system design | entrevista em que se projeta um sistema no quadro, a partir de um enunciado |
| Origem da resposta | de onde veio um número da prancheta: cliente, enunciado ou suposição (A1) |
