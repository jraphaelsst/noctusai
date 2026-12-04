# Aula 10.5 — Arquitetura limpa e hexagonal (visão de arquiteto)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Decompor sistemas: domínio e fronteiras |
| Duração-alvo | ~4,4 min de narração (≈ 763 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe por que o núcleo não depende do banco nem do framework: a dependência aponta para dentro, a porta pertence ao núcleo e os adaptadores ficam na borda; sabe quando vale criar uma porta (IO que não controlamos e já com 2 implementações, o Fake contando como uma) e onde mora cada invariante (onde todo caminho de escrita passa). |
| Pré-requisito | Aula 10.4 · Aula 0.5 (KISS e YAGNI) · Aula 3.3 (transações e restrições do banco) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `s8g32ePcPps` [01:00–02:00] (hexagonal = inversão de dependência + adaptador), [16:30–20:30] (a interface no meio; "se nunca vai trocar, o embrulho já basta"; trocar por outro gateway sem mexer no processador) · Renato Augusto, YouTube `JXeJUfBCg4U` [14:00–15:00] (camadas de aplicação, domínio e testes dentro de cada módulo) · pontes: `Fg1kEjaaBrs` [13:00–14:30] (tomada e adaptadores; objeto falso para teste), `4Aq9UHQ5f5Y` [04:30–06:00] (o controlador que conhece o fluxo), `PXHqooNlkVM` [11:59–12:31] (a entidade guarda as regras; o serviço como sinal de entidade anêmica), `KXaPJhG9yCk` [15:31–16:01] (banco, framework e mensageria são detalhes), `f6-5ANuTkys` (substituição de Liskov: toda implementação honra o contrato) · Renato Augusto, YouTube `wjtfJ9c4KdM` [00:01–00:32] (o gateway trocável como capacidade especulativa) · S3 L05 0:34:30–0:41:30 (insights I2-24 a I2-29) · Cockburn, "Hexagonal Architecture" (2005) · Martin, *Clean Architecture* (2017), regra da dependência · docs do Python (`typing.Protocol`, PEP 544) |
| Aplicação de referência | troca de gateway de pagamento (principal) · banco trocável (secundário), real (clone) (ver `../../APLICACOES-DE-REFERENCIA.md`; o exemplo principal segue o mapa de necessidades v2, decisão #12) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** a caixa "checkout" do clone ligada a uma tomada na parede com o rótulo **pagamento**. Um plugue "gateway A" está encaixado. Uma etiqueta pergunta: "trocar por gateway B sem tocar no checkout?".

**NARRAÇÃO:**
O seu gateway de pagamento subiu a taxa. A empresa quer trocar de fornecedor.
Em quanto tempo você troca, sem mexer em uma linha da regra do checkout?

### 2. O conceito: a dependência aponta para dentro (≈ 1 min 15 s)

**TELA:** um hexágono no centro, com o rótulo **núcleo** (entidades e casos de uso). Na borda, pequenos encaixes com o rótulo **porta**. Fora, à esquerda, os adaptadores de entrada: "HTTP", "linha de comando", "teste". À direita, os de saída: **Banco de dados**, "gateway de pagamento", "e-mail". Todas as setas de dependência apontam de fora para dentro do hexágono.

**NARRAÇÃO:**
A arquitetura hexagonal, também chamada de portas e adaptadores, e a arquitetura limpa dizem a mesma coisa central: **a dependência aponta para dentro**.
No centro fica o **núcleo**: as regras do negócio e os casos de uso. O núcleo não sabe que existe HTTP, nem qual banco, nem qual gateway.
Quando o núcleo precisa de algo de fora, ele declara uma **porta**: um contrato com as palavras dele. Por exemplo: "cobrar este pedido e me dizer se foi aprovado".
Do lado de fora ficam os **adaptadores**. Os de entrada trazem pedidos para o núcleo: uma rota HTTP, um comando, um teste. Os de saída implementam as portas: o adaptador do banco, o adaptador do gateway.
E aqui está a precisão que muita explicação pula: **a porta pertence ao núcleo**. É o núcleo que define o contrato, e o adaptador é que depende dele. Se a interface mora junto da biblioteca do fornecedor, a dependência continua apontando para fora.

### 3. Exemplo: a tomada do pagamento (≈ 1 min)

**TELA:** a tomada **pagamento** com três plugues lado a lado: "Stripe", "Mercado Pago", "Fake (para testes)". Uma pequena caixa "fábrica" lê uma linha de configuração "PAGAMENTO=…" e escolhe o plugue. Abaixo, um trecho de código genérico: "class Pagamentos(Protocol): def cobrar(pedido) -> Resultado" e "def criar_pagamentos(config) -> Pagamentos".

**NARRAÇÃO:**
No clone, o caso de uso de checkout recebe uma porta de pagamentos. Ele chama cobrar e recebe aprovado ou recusado, no idioma do domínio. É a camada anticorrupção da aula passada, agora encaixada numa porta.
Atrás da porta, podem estar o Stripe, o Mercado Pago ou um **Fake**: uma implementação falsa, em memória, que responde como o real, para os testes.
Quem escolhe qual usar é uma **fábrica**: uma função que lê a configuração e devolve o adaptador certo.
E não precisa de cerimônia. Em Python, um protocolo de tipagem e uma função fábrica bastam; em outras linguagens, uma interface e uma função. Um contêiner de injeção de dependências é opcional.
O segundo exemplo clássico é o banco trocável. Ele existe, mas trocar de banco quase nunca acontece. Trocar de fornecedor acontece toda hora. Por isso o pagamento é o exemplo principal.

### 4. Quando criar uma porta (≈ 45 s)

**TELA:** dois cartões com ✓: "embrulha IO que eu não controlo" e "já tem 2 implementações hoje (o Fake conta)". Embaixo, um terceiro cartão riscado, na cor de alerta: "talvez um dia eu troque".

**NARRAÇÃO:**
Então toda dependência vira porta? Não. A regra que usamos tem duas condições.
Primeira: a porta embrulha entrada e saída que você **não controla**: um fornecedor, uma API externa, um banco.
Segunda: ela **já tem duas implementações hoje**. E o Fake de teste conta como uma.
"Talvez um dia eu troque" não é motivo. É a capacidade especulativa que a aula de YAGNI condenou. Mas um fornecedor externo que você precisa testar sem chamar de verdade já tem duas implementações no primeiro dia: o real e o Fake.

### 5. Onde moram as regras (≈ 1 min)

**TELA:** à esquerda, uma entidade "Pedido" com métodos "adicionarItem", "aplicarCupom", "confirmar", e uma barreira em volta, com o rótulo "um só caminho de escrita". À direita, quatro setas chegando ao **Banco de dados**: "API", "tarefa agendada", "script de correção", "outro serviço". No banco, três selos: "CHECK", "UNIQUE", "chave estrangeira". O título: **o invariante mora onde todo caminho de escrita passa**.

**NARRAÇÃO:**
Falta decidir onde ficam as regras que nunca podem ser violadas, os **invariantes**. Por exemplo: um pedido confirmado não muda de valor.
Existem duas escolas, e as duas estão certas no contexto delas.
Uma diz: a **entidade rica** guarda as próprias regras. Em vez de alguém ler o preço e decidir o desconto de fora, você pede ao pedido que aplique o cupom, e ele recusa se não pode.
A outra diz: uma camada de serviços aplica as regras, e o **banco** garante os invariantes com restrições.
A regra que decide: **o invariante mora onde todo caminho de escrita passa.** Se só o seu código orientado a objetos escreve, a entidade é a barreira certa. Se a API, as tarefas agendadas, os scripts e outros serviços escrevem no mesmo banco, só o banco vê todos eles. Ali entram as restrições, e a entidade continua dando as mensagens de erro boas.

### 6. O que você abre mão (≈ 30 s)

**TELA:** um CRUD simples de três telas cercado por cinco camadas de caixas, com o rótulo "exagero" na cor de alerta. Ao lado, o checkout com um hexágono do tamanho certo, com ✓.

**NARRAÇÃO:**
O custo é indireção: mais arquivos, mais nomes, mais um passo entre a rota e o banco.
Num cadastro simples, cinco camadas são exagero. O hexágono paga no core e onde há fornecedor externo, que são exatamente os lugares onde mudança e teste mais importam.

### 7. Da prática (≈ 45 s)

**TELA:** um controlador genérico chamando, em sequência, "cobrar", "baixar estoque" e "enviar e-mail". As três chamadas se movem para dentro de um único caso de uso "finalizar compra", e o controlador fica com uma linha só.

**NARRAÇÃO:**
O Renato Augusto resume a hexagonal como inversão de dependência mais o padrão adaptador, e mostra a troca de gateway sem mexer no processador de pedidos. Ele também é honesto sobre o limite: se você nunca vai trocar, o embrulho já resolve. A nossa regra das duas implementações é o critério que fecha essa dúvida.
De outro vídeo dele vem um sinal prático: quando o controlador conhece a ordem do fluxo, cobrar, baixar estoque, mandar e-mail, essa ordem está no lugar errado. Ela pertence a um caso de uso, que é a porta de entrada do núcleo.
E o resumo dele, que vale guardar: banco, framework e mensageria são detalhes. **O domínio vem primeiro.**

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o núcleo declara as portas, os adaptadores ficam na borda, e cada invariante mora onde toda escrita passa.
Com isso fecha o módulo dez. No próximo, os dados saem de uma máquina só: replicação e particionamento.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A interface de pagamento deve ficar junto da biblioteca do fornecedor ou no núcleo? Por quê?
2. Você integra um serviço de e-mail e quer testar sem mandar e-mail de verdade. Pela regra da aula, vale criar uma porta? Por quê?
3. Três sistemas escrevem na tabela de pedidos: a API, um job noturno e um script de correção. Onde deve morar o invariante "pedido confirmado não muda de valor"?

<details><summary>Respostas</summary>

1. No núcleo. A porta é o contrato do núcleo, com as palavras dele; o adaptador depende dela. Se ela mora com o fornecedor, a dependência continua apontando para fora.
2. Sim. É IO que você não controla e já tem duas implementações hoje: o adaptador real e o Fake de teste.
3. No banco (uma restrição ou uma função que toda escrita usa), porque é o único lugar por onde os três passam. A entidade pode continuar validando para dar mensagens boas, mas a barreira final é o banco.
</details>

---

## Exercício (≈ 45 min, fora do vídeo) · projeto-espinha

Este exercício fecha o Módulo 10 no seu **projeto-espinha**. Capacidade nova: **mapa de subdomínios e contextos, e a porta do gateway de pagamento com Fake + Real**. Use o seu projeto ou, se não tiver um, o padrão do curso: **a loja do aluno** (catálogo, carrinho, checkout, pagamento, avisos).

1. Junte o que você fez nas aulas 10.1 a 10.4 num documento curto: os subdomínios classificados, os contextos e o context map.
2. Escreva a porta do **gateway de pagamento** (ou de outro fornecedor externo, se o seu projeto não cobra) no idioma do seu domínio, com 1 a 3 operações.
3. Implemente três coisas: o adaptador **real**, um **Fake** em memória e a **fábrica** que escolhe pela configuração. Escreva um teste de contrato que rode igual contra os dois (o real pode rodar só no ambiente de testes do fornecedor).
4. Escolha **um** invariante do seu core e escreva onde ele mora, pela regra "onde todo caminho de escrita passa". Se for o banco, escreva a restrição.
5. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para gerar o Fake a partir da porta. Antes de aceitar, explique você mesmo por que cada resposta do Fake imita o real, e rode o teste de contrato.
6. Feche com **uma frase de decisão e um número** no diário de arquitetura do projeto (ex.: "o pagamento ganhou porta porque já tem 2 implementações hoje, o real e o Fake; o checkout não importa nenhuma biblioteca do fornecedor").

## Frase-resumo

> **O núcleo declara as portas; os adaptadores ficam na borda; o invariante mora onde toda escrita passa.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Arquitetura hexagonal (portas e adaptadores) | o núcleo no centro, conversando com o mundo só por portas; os adaptadores ficam na borda |
| Arquitetura limpa | variação da mesma ideia em camadas, com a regra: a dependência aponta para dentro |
| Núcleo | as regras do negócio e os casos de uso, sem saber de banco, framework ou fornecedor |
| Porta | contrato declarado pelo núcleo, nas palavras dele, para falar com o lado de fora |
| Adaptador | implementação de uma porta para uma tecnologia concreta (banco, gateway, HTTP) |
| Fake | implementação falsa e funcional de uma porta, usada nos testes no lugar do real |
| Fábrica | função que lê a configuração e devolve o adaptador certo |
| Inversão de dependência | a regra de negócio depende de abstrações; os detalhes dependem delas |
| Invariante | regra que nunca pode ser violada (pedido confirmado não muda de valor) |
| Entidade rica | objeto do domínio que guarda e aplica as próprias regras |
| Caso de uso | uma ação do sistema do ponto de vista do usuário, que coordena o fluxo no núcleo |
