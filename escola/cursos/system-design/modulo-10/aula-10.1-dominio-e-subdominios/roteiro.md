# Aula 10.1 — Domínio e subdomínios (core, suporte, genérico)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Decompor sistemas: domínio e fronteiras |
| Duração-alvo | ~11,6 min de narração (≈ 2.035 palavras a ~175 palavras/min; a seção "Aprofundando" tem ≈ 913 palavras; a seção "Com a IA" tem ≈ 321 palavras), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno acha o coração do negócio: separa o sistema em subdomínios, classifica cada um como core, suporte ou genérico, e decide onde construir com cuidado, onde fazer simples e onde comprar pronto. |
| Pré-requisito | Aula 0.3 (gastar esforço onde o erro custa caro) · Módulo 9 (monólito modular × microsserviços) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V44` [09:00–11:31] (domínio ainda sendo descoberto; o e-commerce cortado errado) · E1, vídeo `E1:V10` [15:00–15:30] (o churn como pergunta de negócio antes da técnica) · S3 L05 0:16:30–0:19:30 (insights I2-10, I2-11, I2-12) · Khononov, *Learning Domain-Driven Design* (O'Reilly, 2021), cap. 1 (tipos de subdomínio e como cada um é tratado) e cap. 10 (heurísticas: o tipo de subdomínio escolhe o padrão da lógica de negócio) |
| Aplicação de referência | iFood: pedido e entrega (core), pagamento (genérico), cadastro de restaurante e cardápio (suporte), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (15 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): comprar ≠ esquecer (conciliação); a classificação decide o estilo do código (Khononov, cap. 10); bloco "Com a IA"; perguntas do teste viraram cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; partes A1–A4 (tabela das quatro perguntas para classificar, conta de construir × comprar, conciliação na prática com `metadata`/`external_reference`, subdomínio × contexto × serviço); teste com ponteiros; narração sem mudança (875 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** o desenho do app de delivery das aulas anteriores, todo em cinza. Uma etiqueta pergunta: "onde vai o seu melhor time?". Três setas hesitam entre "login", "cardápio" e "entrega".

**NARRAÇÃO:**
Você tem um time pequeno e um app de delivery para construir. Login, cardápio, pagamento, entrega, avaliação, relatórios.
Tudo parece importante. Mas o seu melhor time só pode estar num lugar de cada vez.
Onde ele deve estar?

### 2. O conceito: o domínio e as três ilhas (≈ 1 min 30 s)

**TELA:** o fundo vira um mar claro com o título **Domínio: entrega de comida**. Surgem ilhas de tamanhos diferentes. A maior, em tinta, ganha o rótulo **core**. Duas médias, em cinza, ganham **suporte**. Várias pequenas, contornadas, ganham **genérico**. Ao lado de cada rótulo, uma linha curta: "vantagem", "precisa existir", "problema já resolvido".

**NARRAÇÃO:**
Primeiro, dois termos. **Domínio** é o negócio que o software atende: aqui, levar comida do restaurante até a casa de alguém.
Esse domínio se divide em partes menores, os **subdomínios**. E eles não valem a mesma coisa.
O **subdomínio core**, ou central, é onde a empresa ganha ou perde a disputa com os concorrentes. É complexo, muda o tempo todo e ninguém vende pronto.
O **subdomínio genérico** é um problema que todo mundo tem e que já foi resolvido: pagamento com cartão, login, emissão de nota fiscal. Existe solução pronta, testada por milhares de empresas.
O **subdomínio de suporte** precisa existir para o negócio funcionar, é específico do seu caso, mas não dá vantagem nenhuma. Normalmente é simples: cadastro, telas de administração.
Essa divisão vem do design orientado a domínio, o DDD. Aqui usamos a versão do livro do Vlad Khononov, que é mais direta para quem começa.

### 3. Exemplo real: o delivery dividido (≈ 1 min 30 s)

**TELA:** as ilhas ganham nomes. Core: "pedido e entrega" (com o ponto de dado correndo de restaurante até uma casa). Genérico: "pagamento", "login", "nota fiscal". Suporte: "cadastro de restaurante e cardápio", "painel de avaliações". Embaixo de cada grupo aparece a decisão: **construir com cuidado** · **comprar ou integrar** · **fazer simples**.

**NARRAÇÃO:**
Num app como o iFood, o core é a promessa: o pedido certo, chegando quente, no tempo que o app disse. Isso é escolher o entregador, prever o tempo de preparo e o trajeto, lidar com o restaurante que atrasa. É ali que um concorrente ganha ou perde clientes.
Pagamento é genérico. Ele é crítico, claro: se falhar, nada funciona. Mas crítico não quer dizer core. Ninguém escolhe um app de delivery porque o processamento de cartão é original. Você integra um gateway de pagamento e pronto.
O cadastro do restaurante e do cardápio é suporte. Precisa existir, tem regras do seu negócio, mas um formulário bem feito resolve.
E cada tipo pede uma decisão diferente. **No core, você constrói, com as melhores pessoas e os testes mais cuidadosos. No genérico, você compra ou integra. No suporte, você faz simples.**
Um cuidado: comprar não quer dizer esquecer. O gateway integrado ainda pede trabalho na borda: traduzir os estados dele para os seus e conferir, todo dia, se o que ele cobrou bate com os seus pedidos. Essa conferência se chama **conciliação**.

### 4. Como achar o core (≈ 50 s)

**TELA:** duas perguntas aparecem como cartões: "onde a empresa ganha dinheiro e concentra regras?" e "se um concorrente copiasse isto amanhã, perderíamos clientes?". Uma ilha muda de cinza para tinta ao longo de uma linha do tempo com o rótulo "anos depois".

**NARRAÇÃO:**
Duas perguntas ajudam a achar o core.
A primeira: onde a empresa ganha dinheiro e onde se concentram as regras mais difíceis? Num e-commerce, é o pedido e o checkout, não o relatório de vendas.
A segunda: se um concorrente copiasse isso amanhã, a gente perderia clientes? Se a resposta é não, provavelmente não é core.
E um detalhe: a classificação muda com o tempo. Para uma loja comum, pagamento é genérico. Para uma empresa que vende pagamento, ele é o core inteiro. A mesma parte pode trocar de ilha quando a estratégia muda.

### 5. A classificação decide o estilo do código (≈ 45 s)

**TELA:** as três ilhas voltam, cada uma com uma ferramenta desenhada ao lado. Core: "modelo rico + testes de regra + histórico de eventos (10.5, 13.7)". Suporte: "telas de cadastro direto no banco, uma transação por ação". Genérico: "fornecedor + tradutor na porta (10.4)". Uma seta grossa sai do core até a palavra "rigor".

**NARRAÇÃO:**
A classificação não decide só quem trabalha onde. Ela decide também **como** o código é escrito.
No core, as regras são muitas e mudam toda semana. Ali vale um modelo rico, testes de cada regra e o histórico do que aconteceu, assuntos das aulas dez ponto cinco e treze ponto sete.
No suporte, um cadastro direto no banco, uma transação por ação, já resolve. Pôr o mesmo rigor ali é gastar o tempo que o core precisa.
No genérico, o código seu é pouco: o tradutor na porta do fornecedor, que é a aula dez ponto quatro.

### 6. O que você abre mão (≈ 30 s)

**TELA:** uma balança. Num prato, "login feito à mão" com um relógio girando. No outro, "core comprado de um fornecedor" com um cadeado na mão de outra pessoa. As duas ficam na cor de alerta.

**NARRAÇÃO:**
Classificar errado custa caro nos dois sentidos.
Construir à mão um subdomínio genérico, como o seu próprio sistema de login, queima meses que deveriam ir para o core.
E comprar o core pronto entrega a sua vantagem para um fornecedor, que vende a mesma coisa para o seu concorrente.
Por isso a classificação é uma hipótese. Você escreve, discute com quem conhece o negócio e revisa.

### 7. Da prática (≈ 50 s)

**TELA:** um e-commerce desenhado com três caixas: "produtos", "pedidos", "clientes". Depois, "estoque" aparece grudado em "produtos" e "promoções" estica uma linha até "produtos" e outra até "pedidos". As caixas ficam com o halo de alerta e o rótulo "recortar tudo de novo".

**NARRAÇÃO:**
Do canal do especialista (E1) vêm dois conselhos que se completam.
O primeiro: no começo de um projeto, o domínio ainda está sendo descoberto. Ele conta o caso de um e-commerce que nasceu dividido em produtos, pedidos e clientes. Com o tempo, o estoque se mostrou colado ao produto, e as promoções mexiam em produto e em pedido ao mesmo tempo. Se cada parte já fosse um serviço com banco próprio, era recortar tudo de novo. Por isso o recorte começa como módulos de um monólito, e só endurece quando o domínio fica claro.
O segundo: a empresa não existe para ter software, existe para vender e não perder clientes. Se o cancelamento de clientes, o **churn**, sobe, o arquiteto precisa entender o negócio antes de propor tecnologia. **Ninguém acorda querendo microsserviços.**

### 8. Aprofundando (≈ 5 min 15 s)

**TELA:** as três ilhas encolhem para o canto. No centro, o título **Aprofundando** e quatro marcadores: "A1 · classificar tudo", "A2 · a conta", "A3 · conciliação", "A4 · três palavras".

**NARRAÇÃO:**
Até aqui, o básico: as três ilhas e a decisão que cada uma pede. Agora, vamos aprofundar em quatro partes. Como classificar todas as partes do sistema, a conta de construir ou comprar, como se faz a conciliação, e três palavras que o iniciante mistura.

#### A1 — Classificar, passo a passo: a tabela das quatro perguntas

**TELA:** uma tabela se monta linha a linha.

| Pergunta | Core | Suporte | Genérico |
|---|---|---|---|
| 1. Dá vantagem sobre o concorrente? (se ele copiasse amanhã, perderíamos clientes?) | sim | não | não |
| 2. Existe pronto (serviço, biblioteca, código aberto) que resolve o **nosso** caso? | não | não, ou só em parte | sim |
| 3. As regras são complexas? | sim | não, quase sempre simples | pode ser (criptografia, imposto), mas outro já resolveu |
| 4. As regras mudam com frequência do nosso lado? | sim, toda semana | pouco | pouco; quem muda é o fornecedor |

**NARRAÇÃO:**
As duas perguntas da seção quatro acham o core. Para classificar todas as partes, faça quatro perguntas a cada uma e anote sim ou não.
Primeira: dá vantagem sobre o concorrente? Ou seja, se ele copiasse amanhã, a gente perderia clientes?
Segunda: existe pronto, um serviço, uma biblioteca, um código aberto, que resolve o nosso caso?
Terceira: as regras são complexas?
Quarta: as regras mudam com frequência do nosso lado?

**TELA:** a coluna da pergunta 1 acende; depois a da pergunta 2. Um cartão: "3 ou mais fornecedores vendem isto? → forte sinal de genérico".

**NARRAÇÃO:**
Como ler a tabela. A pergunta um separa o core do resto. As outras só confirmam.
A pergunta dois separa suporte de genérico. Nenhum dos dois dá vantagem. A diferença é que o genérico já existe pronto, igual para todo mundo. O suporte é específico do seu negócio, mas simples o bastante para você mesmo fazer.
Um teste rápido para a pergunta dois: procure fornecedores. Se três ou mais empresas vendem aquilo como produto, como login, envio de e-mail, nota fiscal ou pagamento, é forte sinal de genérico.
Na pergunta três, o genérico pode ter regras complexas, como criptografia ou imposto. Mas alguém já resolveu. E na quatro, quem muda as regras do genérico é o fornecedor, não você.

**TELA:** duas caixas lado a lado: "biblioteca de login · milhares de linhas · genérico" e "motor de encaixe de consultas · poucas centenas de linhas · core". Embaixo, a clínica de exemplo com as respostas: motor de encaixe (sim, não, sim, sim → **core**) · cadastro de convênios (não, não, não, pouco → **suporte**) · login e nota fiscal de serviço (não, sim, sim, pouco → **genérico**).

**NARRAÇÃO:**
Um cuidado: core não é a parte com mais código. Uma biblioteca de login tem milhares de linhas e é genérica. O motor que encaixa consultas na agenda pode ter poucas centenas de linhas e ser o core, porque é ali que o cliente escolhe o produto.
Veja um exemplo: uma empresa que vende software de agenda para clínicas. O motor de encaixe de consultas responde sim, não, sim, sim. É core. O cadastro de convênios responde não, não, não, pouco. É suporte. Login e nota fiscal de serviço respondem não, sim, sim, pouco. São genéricos.

#### A2 — A conta de construir × comprar (valores de exemplo)

**TELA:** duas colunas, com o selo "valores de exemplo".
- **Construir o login:** 2 pessoas × 3 meses = 6 pessoa-mês × R$ 20 mil = **R$ 120 mil** · manutenção ≈ 20% ao ano = **R$ 24 mil/ano**
- **Comprar:** integração ½ pessoa-mês = **R$ 10 mil** (uma vez) · R$ 1.500/mês = **R$ 18 mil/ano**
- **Em 2 anos:** construir ≈ 120 + 24 + 24 = **R$ 168 mil** · comprar ≈ 10 + 18 + 18 = **R$ 46 mil**

**NARRAÇÃO:**
A decisão de comprar o genérico fica mais clara com uma conta. Os números são de exemplo. Os seus vêm do seu time e dos preços do fornecedor.
Construir o login: duas pessoas por três meses. São seis **pessoa-mês**, ou seja, seis meses de trabalho de uma pessoa. A vinte mil reais por pessoa-mês, contando salário e encargos, dá cento e vinte mil reais.
Depois vem a manutenção: recuperação de senha, segundo fator, correções de segurança. Conte uns vinte por cento do custo inicial por ano. Vinte e quatro mil por ano.
Comprar: um serviço pronto a mil e quinhentos reais por mês. Dezoito mil por ano. Mais a integração, meio pessoa-mês, dez mil, uma vez só.
Em dois anos, construir custa cerca de cento e sessenta e oito mil. Comprar, cerca de quarenta e seis mil.

**TELA:** um terceiro custo aparece por cima da coluna "construir", em tinta: "custo de oportunidade: 6 pessoa-mês fora do core". Embaixo, as duas fórmulas:
- custo de construir = pessoa-mês × custo do pessoa-mês + manutenção por ano × anos
- custo de comprar = integração + mensalidade × 12 × anos + o trabalho de conciliar (A3)

**NARRAÇÃO:**
E a conta ainda esconde o custo maior, o **custo de oportunidade**: o que você deixou de fazer. Aqui, são os seis pessoa-mês que não foram para o core.
Para o core, a conta se inverte. Comprar pronto entrega a vantagem a um fornecedor, que vende a mesma coisa ao seu concorrente.
Na tela ficam as duas fórmulas, para você usar com os seus números. Repare que o custo de comprar inclui o trabalho de conciliar, que é a próxima parte.

#### A3 — Conciliação, na prática

**TELA:** um pedido do seu sistema, "pedido 4821", e uma cobrança do gateway ligada a ele por um fio. No fio, dois rótulos: "Stripe: `metadata`" e "Mercado Pago: `external_reference`".

**NARRAÇÃO:**
Conciliar é conferir, todo dia, se o que o fornecedor registrou bate com o que o seu sistema registrou. São quatro passos.
Passo um: ligue cada cobrança ao seu pedido desde o início. Quando você cria a cobrança, manda junto o identificador do seu pedido. Os gateways têm um campo para isso. No Stripe, ele se chama metadata. No Mercado Pago, external reference. Sem essa ligação, a conciliação vira adivinhação.
Passo dois: no fim do dia, baixe a lista de cobranças do fornecedor, pela exportação do painel ou pela API de listagem dele.
Passo três: pegue a sua lista, os pedidos que o seu sistema marcou como pagos no mesmo dia.

**TELA:** as duas listas se encaixam pelo identificador do pedido. Três linhas sobram, cada uma com uma etiqueta: "cobrado sem pedido pago → corrija o pedido" · "pedido pago sem cobrança → não entregue antes de entender" · "valor diferente → desconto de um lado só, centavos". Embaixo, o placar de exemplo: "1.200 pedidos pagos · 1.198 cobranças · 2 valores diferentes = 4 casos hoje".

**NARRAÇÃO:**
Passo quatro: junte as duas listas pelo identificador do pedido e procure três tipos de divergência.
Cobrado sem pedido pago: o cliente pagou, mas o seu sistema não registrou. Muitas vezes, um aviso do gateway se perdeu. Investigue e corrija o pedido.
Pedido pago sem cobrança: o seu sistema acha que recebeu, mas o fornecedor não cobrou. Não entregue antes de entender.
E valor diferente: os dois existem, mas os valores não batem. Um desconto aplicado de um lado só, centavos arredondados.
Um exemplo: mil e duzentos pedidos pagos no seu sistema, mil cento e noventa e oito cobranças no gateway, e duas linhas com valor diferente. São quatro casos para alguém olhar hoje, não no fim do mês. Uma divergência por dia é rotina. Cem é sinal de defeito na integração.

#### A4 — Subdomínio, contexto e serviço não são a mesma coisa

**TELA:** três camadas empilhadas. Em cima, "**subdomínio** · parte do problema · você descobre" (a ilha "entrega", com o rótulo "existia antes do app"). No meio, "**contexto delimitado** · fronteira no software · você desenha (aula 10.2)". Embaixo, "**serviço** · unidade de publicação · decisão de time e de carga (aula 9.4)". Uma seta riscada liga direto a camada de cima à de baixo: "um microsserviço por subdomínio".

**NARRAÇÃO:**
Para fechar, três palavras que o iniciante mistura.
**Subdomínio** é uma parte do problema. Existe no negócio, mesmo sem software. A entrega existia antes do app. Você descobre os subdomínios.
**Contexto delimitado** é uma fronteira que você desenha no software, onde cada palavra tem um sentido só. É o assunto da próxima aula. Um subdomínio pode virar um contexto, ou mais de um.
**Serviço** é uma unidade de publicação: um programa que roda e é publicado separado. É uma decisão de time e de carga, como você viu na aula nove ponto quatro.
Por isso, "um microsserviço por subdomínio" pula duas decisões. O recorte começa como módulo de um monólito modular, e só vira serviço quando um time ou um número pede.

### 9. Com a IA (≈ 1 min 50 s)

**TELA:** as três ilhas recuam. Na frente, o título **Com a IA** e dois marcadores: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". Embaixo, um terminal do Claude Code, com dois selos: "exemplo: Claude Code · vale o assistente que você usa" e "respostas da IA: exemplos ilustrativos".

**NARRAÇÃO:**
Por último, a aula de novo, agora com um assistente de IA. O curso mostra o Claude Code; serve o que você usa. Primeiro o básico, depois o aprofundado. A IA executa. Quem julga é você.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto:

> Nosso negócio: um app de delivery de comida numa cidade média. Disputamos clientes com o iFood pelo tempo de entrega. Partes: login, cardápio, pagamento, entrega, avaliação, relatórios. Classifique cada parte como core, suporte ou genérico, com uma linha de porquê. Depois discorde de mim: acho que a avaliação é core.

**TELA:** a resposta da IA aparece linha a linha:

```
core      entrega: é onde vocês disputam com o iFood
core      pagamento: não pode falhar
genérico  login
suporte   cardápio, relatórios
avaliação: discordo. É suporte: ninguém troca de app pela tela de nota.
```

Ao lado, os cartões de conferência: "entrega core" ✓ · "login genérico, cardápio suporte" ✓ · "discordou com argumento" ✓ · "pagamento core porque não pode falhar" na cor de alerta, com a etiqueta "crítico ≠ core (§3)".

**NARRAÇÃO:**
Comece pelo básico: dê o contexto e peça a classificação. O pedido da tela diz o que a empresa vende, contra quem disputa e quais são as partes. E termina pedindo que a IA discorde de você. Sem isso, ela tende a concordar.
Agora leia a resposta com as duas perguntas da seção quatro. Entrega como core: confere, é ali que se ganha a disputa. Login genérico e cardápio de suporte: conferem. Ela discordou da avaliação com um argumento. Bom; e quem decide continua sendo você.
Falta uma linha: pagamento como core, porque não pode falhar. É o erro típico dela neste tema: confundir crítico com core. Crítico quer dizer que, se falhar, o negócio para. Core quer dizer que é ali que a empresa ganha a disputa. Pagamento é crítico e genérico.

#### IA2 — aprofundando com a IA

**TELA:** o segundo pedido:

> Para cada parte, responda as quatro perguntas: dá vantagem? existe pronto? as regras são complexas? mudam com frequência do nosso lado? Depois, a conta de construir × comprar o login em 2 anos: construir são 6 pessoa-mês a R$ 20 mil, com manutenção de 20% ao ano; comprar custa R$ 1.500 por mês, com integração de meio pessoa-mês. Por fim, proponha a arquitetura.

**TELA:** a resposta:

```
login: não · sim · sim · pouco  → genérico
construir: 6 × 20 mil = R$ 120 mil
comprar:   1.500 × 24 = R$ 36 mil
arquitetura: um microsserviço por subdomínio, cada um com o seu banco
```

A tabela do login ganha ✓. As duas contas ficam na cor de alerta, com as etiquetas "faltou a manutenção: + 24 + 24" e "faltou a integração: + 10". Embaixo, a conta refeita pelas fórmulas de A2: **R$ 168 mil × R$ 46 mil**, e o cartão "+ custo de oportunidade". A última linha também fica em alerta: "subdomínio ≠ serviço (A4)".

**NARRAÇÃO:**
No aprofundado, peça o que as partes A1 e A2 ensinaram: a tabela das quatro perguntas, e a conta de construir ou comprar, com os seus números.
A tabela do login confere: não, sim, sim, pouco. Genérico.
A conta, não. Do lado de construir, ela esqueceu a manutenção, vinte e quatro mil por ano. Do lado de comprar, esqueceu a integração, dez mil. Refeita pelas fórmulas de A2, fica cento e sessenta e oito mil contra quarenta e seis mil. Aqui a decisão não muda. Numa conta apertada, mudaria. E o custo de oportunidade, que ela nem citou, você acrescenta.
Por último, o outro erro típico: um microsserviço por subdomínio, cada um com o seu banco. Subdomínio é uma parte do problema; serviço é uma unidade de publicação, como você viu em A4. O recorte começa como módulo.
A IA fez em segundos o trabalho braçal. As três correções vieram de você.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: nem toda parte do sistema vale o mesmo. Construa o core com cuidado, compre o genérico e faça o suporte simples.
Na próxima aula: por que a mesma palavra, como "pedido", pode querer dizer coisas diferentes, e por que isso marca uma fronteira.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (15 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O pagamento é crítico para um app de delivery. Isso faz dele um subdomínio core? Por quê? (→ §3)
2. Uma startup de agendamento para clínicas tem quatro pessoas no time. Duas estão construindo um sistema de login próprio, e o motor que encaixa consultas na agenda dos médicos, o que os clientes elogiam, está atrasado. O que você recomenda, e por quê? (→ §3, §6, A2)
3. Uma loja virtual e uma empresa que vende maquininhas de cartão usam pagamento. Para qual delas o pagamento é core? O que muda no código de cada uma? (→ §4, §5, A3)

<details><summary>Respostas</summary>

1. Não. Crítico quer dizer que, se falhar, o negócio para; core quer dizer que é ali que a empresa ganha a disputa. O pagamento de um app de delivery é crítico e genérico: existe solução pronta, e ninguém escolhe o app por causa dele (§3).
2. Login é genérico: compre ou integre um serviço pronto e leve as duas pessoas para o motor de agenda, que é o core (é ali que os clientes escolhem o produto). Login feito à mão queima meses que o core precisa (§3, §6); a conta de construir × comprar está em A2.
3. Para a empresa de maquininhas, pagamento é o core: modelo rico, testes de cada regra, histórico dos eventos (§4, §5). Para a loja, é genérico: integra um fornecedor, com um tradutor na porta e a conciliação diária (§3, A3). A mesma parte troca de tipo conforme a estratégia.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Use o seu projeto-espinha (ou a loja do aluno, o padrão do curso).

1. Liste de 6 a 10 partes do sistema (ex.: login, catálogo, carrinho, pagamento, notificações, relatórios).
2. Classifique cada uma como **core**, **suporte** ou **genérico** e escreva, em uma linha, por quê.
3. Para cada genérico, escreva o que você usaria pronto (um serviço, uma biblioteca, um fornecedor).
4. Com a sua IA: cole a lista no Claude Code, ou na IA que você usa, e peça que ela discorde de **duas** classificações suas, com argumentos. Decida você, e registre o motivo.

## Frase-resumo

> **Nem toda parte vale o mesmo: construa o core com cuidado, compre o genérico e faça o suporte simples.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Domínio | o negócio que o software atende |
| Subdomínio | uma parte do domínio com problema e regras próprias |
| Subdomínio core (central) | onde a empresa ganha a disputa; complexo, muda muito, não existe pronto |
| Subdomínio genérico | problema que todo mundo tem e que já tem solução pronta (pagamento, login) |
| Subdomínio de suporte | necessário e específico do negócio, mas sem vantagem; normalmente simples |
| DDD (*Domain-Driven Design*) | design orientado a domínio: o modelo do software segue o negócio |
| Churn | taxa de cancelamento de clientes num período |
| Conciliação | conferência periódica entre o que o fornecedor registrou (cobranças) e o que o seu sistema registrou (pedidos) |
