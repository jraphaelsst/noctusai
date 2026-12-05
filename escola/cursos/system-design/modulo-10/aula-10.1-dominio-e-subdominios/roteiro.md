# Aula 10.1 — Domínio e subdomínios (core, suporte, genérico)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Decompor sistemas: domínio e fronteiras |
| Duração-alvo | ~5,0 min de narração (≈ 876 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno acha o coração do negócio: separa o sistema em subdomínios, classifica cada um como core, suporte ou genérico, e decide onde construir com cuidado, onde fazer simples e onde comprar pronto. |
| Pré-requisito | Aula 0.3 (gastar esforço onde o erro custa caro) · Módulo 9 (monólito modular × microsserviços) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V44` [09:00–11:31] (domínio ainda sendo descoberto; o e-commerce cortado errado) · E1, vídeo `E1:V10` [15:00–15:30] (o churn como pergunta de negócio antes da técnica) · S3 L05 0:16:30–0:19:30 (insights I2-10, I2-11, I2-12) · Khononov, *Learning Domain-Driven Design* (O'Reilly, 2021), cap. 1 (tipos de subdomínio e como cada um é tratado) e cap. 10 (heurísticas: o tipo de subdomínio escolhe o padrão da lógica de negócio) |
| Aplicação de referência | iFood: pedido e entrega (core), pagamento (genérico), cadastro de restaurante e cardápio (suporte), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): comprar ≠ esquecer (conciliação); a classificação decide o estilo do código (Khononov, cap. 10); bloco "Com a IA"; perguntas do teste viraram cenários |
| Produção (vídeo) | não produzida |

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

### 8. Com a IA (≈ 30 s)

**TELA:** uma janela de conversa genérica com o pedido "classifique os subdomínios deste negócio e discorde de mim". A resposta aparece com dois trechos marcados na cor de alerta: "pagamento: core (é crítico)" e "um microsserviço por subdomínio". Ao lado, dois cartões de conferência com ✓: "onde ganhamos a disputa?" e "módulo antes de serviço".

**NARRAÇÃO:**
A IA é boa para esta tarefa se você der o contexto: o que a empresa vende, a quem, e contra quem disputa. Peça a classificação e peça que ela discorde de você.
Dois erros dela aparecem muito. Ela confunde crítico com core, e marca pagamento ou login como core porque "não pode falhar". E ela transforma cada subdomínio num microsserviço logo de saída. Subdomínio é uma classificação de negócio; o recorte começa como módulo.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: nem toda parte do sistema vale o mesmo. Construa o core com cuidado, compre o genérico e faça o suporte simples.
Na próxima aula: por que a mesma palavra, como "pedido", pode querer dizer coisas diferentes, e por que isso marca uma fronteira.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O pagamento é crítico para um app de delivery. Isso faz dele um subdomínio core? Por quê?
2. Uma startup de agendamento para clínicas tem quatro pessoas no time. Duas estão construindo um sistema de login próprio, e o motor que encaixa consultas na agenda dos médicos, o que os clientes elogiam, está atrasado. O que você recomenda, e por quê?
3. Uma loja virtual e uma empresa que vende maquininhas de cartão usam pagamento. Para qual delas o pagamento é core? O que muda no código de cada uma?

<details><summary>Respostas</summary>

1. Não. Crítico quer dizer que, se falhar, o negócio para; core quer dizer que é ali que a empresa ganha a disputa. O pagamento de um app de delivery é crítico e genérico: existe solução pronta, e ninguém escolhe o app por causa dele.
2. Login é genérico: compre ou integre um serviço pronto e leve as duas pessoas para o motor de agenda, que é o core (é ali que os clientes escolhem o produto). Login feito à mão queima meses que o core precisa.
3. Para a empresa de maquininhas, pagamento é o core: modelo rico, testes de cada regra, histórico dos eventos. Para a loja, é genérico: integra um fornecedor, com um tradutor na porta e a conciliação diária. A mesma parte troca de tipo conforme a estratégia.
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
