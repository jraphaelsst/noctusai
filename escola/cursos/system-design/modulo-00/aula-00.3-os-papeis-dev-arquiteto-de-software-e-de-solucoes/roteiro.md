# Aula 00.3 — Os papéis: dev, arquiteto de software, arquiteto de soluções

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 00 · Antes de começar: como estudar este curso |
| Duração-alvo | ~5,2 min de narração (≈ 905 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe o que cada papel decide (dev, arquiteto de software, arquiteto de soluções), separa design de baixo nível de design de alto nível e requisitos funcionais de não funcionais, e sabe questionar um conselho de especialista perguntando em que contexto ele vale. |
| Pré-requisito | Aulas 00.1 e 00.2 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V31` [01:30–09:30] (software × soluções; requisitos funcionais × não funcionais; o caso da venda de ingressos; o arquiteto híbrido) · E1, vídeo `E1:V48` [00:30–02:31] (o que o arquiteto faz), [07:31–08:30] (diagramas de alto e baixo nível), [09:00–11:01] (comunicação; a porcentagem citada ali é tratada como mito) · E1, vídeo `E1:V23` [13:31–14:30] (exposição prolongada a problema), [22:00–23:00] (mesma matéria em profundidades diferentes) · E1, vídeo `E1:V10` [10:31–11:32] (vagas sênior por indicação) · S3 L05 (G23) · S3 insights I2-01 a I2-07, I1-92 · mapa de necessidades v2 (⚠ da 00.3; decisão #41) |
| Aplicação de referência | o checkout de um e-commerce e a venda de ingressos de um show grande (real, desenhados com peças genéricas) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): "atributos de qualidade" como nome do não funcional; requisito não funcional só vale com número; a fila de espera virtual como resposta de arquitetura ao pico (não é só mais servidor); arquiteto de soluções também decide comprar × construir; nova seção 8 "Com a IA" (inventa números; confunde requisito com solução); teste reescrito em cenários; glossário ganha "fila de espera virtual"; marcadores de tempo recontados |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um site de ingressos genérico. Num dia comum, um contador "10 mil visitas por hora" e um ✓. Corte para o dia em que abre a venda de um show grande: o contador salta para "1 milhão de pessoas ao mesmo tempo" (valores de exemplo). O botão "pagar" gira e vira um ✗ na cor de alerta. Por cima, a pergunta: "quem errou?".

**NARRAÇÃO:**
Um site de venda de ingressos funciona perfeitamente num dia comum. Escolher o setor, reservar o assento, pagar: tudo certo.
Aí abre a venda de um show enorme. Um milhão de pessoas entram ao mesmo tempo, e o pagamento trava.
Nenhuma regra de negócio estava errada. O sistema fazia tudo o que precisava fazer. Então, quem errou, e onde?

### 2. O que o sistema faz e como ele se comporta (≈ 1 min 5 s)

**TELA:** duas colunas. À esquerda, "requisitos funcionais: o que faz", com cartões "reservar assento", "pagar", "emitir ingresso". À direita, "requisitos não funcionais: como se comporta", com cartões "responder em até 200 ms", "aguentar o pico da abertura", "99,9% de disponibilidade", "não estourar o orçamento" (valores de exemplo). O ✗ da abertura pula para a coluna da direita. Depois, um cartão riscado, "o sistema deve ser rápido", ao lado de um cartão aceso, "95% dos pagamentos em até 2 s, com 1 milhão de pessoas na abertura" (valores de exemplo). Por fim, na frente do Servidor (API), surge uma fila de tiles genéricos de pessoas com o rótulo "fila de espera virtual": ela deixa passar poucos por vez, e o ✗ vira ✓.

**NARRAÇÃO:**
Todo sistema tem dois tipos de requisito.
Os **requisitos funcionais** dizem o que ele faz: reservar um assento, cobrar, emitir o ingresso.
Os **requisitos não funcionais**, também chamados de **atributos de qualidade**, dizem como ele precisa se comportar fazendo isso: responder em até duzentos milissegundos, aguentar o pico da abertura, ficar no ar noventa e nove vírgula nove por cento do tempo, sem estourar o orçamento.
No site de ingressos, os funcionais estavam todos certos. O que falhou foi um não funcional: ninguém projetou o sistema para aquele pico.
Repare também que um requisito não funcional só serve se tiver número. "O sistema deve ser rápido" não diz nada. "Noventa e cinco por cento dos pagamentos respondem em até dois segundos, com um milhão de pessoas na abertura" dá para testar.
E a resposta nem sempre é mais servidor. Muitos sites de ingresso põem as pessoas numa **fila de espera virtual** e deixam entrar poucas por vez. O pico continua lá fora, mas o pagamento só recebe o que aguenta. É uma decisão de arquitetura, e ela muda o que o usuário vive.
Essa separação é o primeiro passo para entender quem decide o quê.

### 3. Três papéis, três perguntas (≈ 55 s)

**TELA:** três tiles em fila, cada um com a sua pergunta embaixo. "Dev: como eu construo esta funcionalidade?" · "Arquiteto de software: como o sistema se organiza por dentro?" · "Arquiteto de soluções: como o sistema inteiro aguenta, falha e custa?". Uma chave em tinta une os dois arquitetos, com o rótulo "muitas vezes, a mesma pessoa".

**NARRAÇÃO:**
Com isso, dá para separar três papéis.
O **dev** constrói as funcionalidades: escreve o código, testa, corrige. A pergunta dele é: como eu faço isto funcionar bem?
O **arquiteto de software** decide como o sistema se organiza por dentro: em que módulos ele se divide, como esses módulos conversam, que padrões o time segue. Para isso, ele precisa entender o negócio antes de qualquer tecnologia.
O **arquiteto de soluções** decide como o sistema inteiro roda: quanto ele aguenta, o que acontece quando uma máquina cai, quanto custa no mês, o que comprar pronto e o que construir. É ele que olha primeiro para os requisitos não funcionais.
Na prática, as fronteiras se misturam. Muitas empresas nem têm o cargo: um grupo de pessoas sêniores faz esse trabalho. E muita gente acumula os dois chapéus e é chamada só de arquiteto de software.
Por isso, pense em arquitetura como **um conjunto de habilidades**, não como um cargo. Você pratica antes de ganhar o título.

### 4. O mesmo checkout, de perto e de longe (≈ 45 s)

**TELA:** o mesmo checkout desenhado duas vezes, lado a lado. À esquerda, "de perto": caixas em tinta com os nomes "Carrinho", "Pedido", "Pagamento" e setas de chamada entre elas. À direita, "de longe": as peças **Cliente**, **Balanceador**, **Servidor (API)**, **Banco de dados**, **Cache** e **Fila**, com o ponto de dado passando. Um rótulo embaixo da esquerda, "baixo nível", e outro embaixo da direita, "alto nível". Depois, um pequeno asterisco ao lado de "baixo nível" com a nota "em entrevista: design de classes".

**NARRAÇÃO:**
Olhe o mesmo checkout de dois jeitos.
De perto, você vê módulos e classes: carrinho, pedido, pagamento, e como um chama o outro. Isso costuma se chamar **design de baixo nível**.
De longe, você vê as peças do sistema: o cliente, o servidor, o banco, um cache, uma fila. Isso é o **design de alto nível**, e é o foco principal deste curso.
Um cuidado com os nomes. Há quem diga que o arquiteto de software faz o baixo nível e o de soluções faz o alto. É uma convenção útil, não uma regra. Em entrevistas de emprego, "design de baixo nível" costuma significar outra coisa: modelar classes e objetos de um problema pequeno. Pergunte sempre o que a pessoa quer dizer com o termo.

### 5. O que você abre mão (≈ 20 s)

**TELA:** uma balança. No prato "o que eu ganho": "decisões que não se contradizem". No prato "o que eu pago": "estudar os dois lados". O tile do projeto-espinha, na cor de acento, aparece no centro da balança.

**NARRAÇÃO:**
O custo: se especializar cedo num só lado é mais rápido, mas tem um preço. Onde cortar o sistema e como fazê-lo aguentar o pico dependem um do outro. Quem só sabe um lado desenha coisas que o outro lado não consegue rodar.
Por isso o curso ensina os dois, nessa ordem: primeiro o alto nível, depois as fronteiras do domínio, no Nível três.

### 6. Da prática (≈ 45 s)

**TELA:** um cartão com uma frase de efeito em tinta: "85% do sucesso vem das habilidades com pessoas". Uma lupa passa por cima e revela a etiqueta "origem: levantamento de opiniões, 1918; nada foi medido". O número se apaga; a frase "comunicação importa" continua. Depois, três perguntas aparecem embaixo do cartão: "em que contexto?", "a que carga, medida?", "qual o custo?".

**NARRAÇÃO:**
Um conselho que quem forma arquitetos repete muito, e com razão: **comunicação importa**. O arquiteto precisa explicar escolhas difíceis de um jeito simples, para o time e para quem decide o orçamento.
Às vezes, esse conselho vem junto com um número: oitenta e cinco por cento do sucesso viria das habilidades com pessoas. Esse número não se sustenta. Ele vem de um relatório antigo que reunia opiniões, sem medição.
E isso é uma lição sobre como estudar com qualquer especialista, inclusive os deste curso: a experiência dele é a primeira fonte, mas não é inquestionável. O conselho pode estar certo e o número, não.
Diante de qualquer recomendação, pergunte: em que contexto isso vale? A que carga, medida, isso responde? Qual é o custo? Quando o curso discordar do especialista, ele vai dizer onde e por quê.

### 7. Nota lateral: certificação (≈ 15 s)

**TELA:** um cartão menor, à margem, com o rótulo "nota lateral". Dentro: "certificação de entrada em nuvem: sinal barato no currículo · não substitui os fundamentos · nuvem no Módulo 14".

**NARRAÇÃO:**
Uma nota lateral, porque essa pergunta aparece sempre: vale tirar uma certificação de nuvem? A de entrada é um sinal barato no currículo e pode valer a pena. Ela não substitui os fundamentos. A nuvem aparece no Módulo catorze, depois que as peças já fazem sentido.

### 8. Com a IA (≈ 20 s)

**TELA:** à esquerda, três cartões vagos do aluno: "rápido", "escalável", "seguro". Uma seta passa pelo tile neutro "IA" e volta com perguntas em tinta: "quantos usuários no pico?", "em quanto tempo?". Ao lado, dois cartões de alerta, na cor de alerta: "inventou o número" e "usar Kafka" com a etiqueta "isso é solução, não requisito".

**NARRAÇÃO:**
Peça à IA para transformar os seus requisitos vagos em requisitos com número, e para perguntar a você o que faltar.
Dois erros comuns. Ela inventa os números em vez de perguntar, e um número inventado parece decisão. E ela mistura requisito com solução: "usar uma fila", "usar microsserviços" não é requisito, é uma resposta. O requisito é o comportamento que essa resposta deveria garantir.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: requisitos funcionais dizem o que o sistema faz; os não funcionais, como ele se comporta. O dev constrói, o arquiteto de software organiza por dentro, o de soluções faz o todo aguentar. E todo conselho vem com um contexto.
No próximo módulo, começa o Nível um: como pensar em sistemas.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A ficha da loja tem três linhas: "login com Google", "usar Redis" e "a vitrine abre em até 1 s no celular". Classifique cada uma.
2. Abriu a venda de um show e um milhão de pessoas chegaram ao mesmo tempo. Cite uma resposta de arquitetura que não seja "pôr mais servidores", e diga que papel costuma decidi-la.
3. Alguém recomenda uma arquitetura dizendo que "é o que as grandes empresas usam". Qual pergunta da aula você faria primeiro?

<details><summary>Respostas</summary>

1. "Login com Google" é funcional (o que o sistema faz). "A vitrine abre em até 1 s no celular" é não funcional, e já tem número. "Usar Redis" não é requisito: é uma solução, e precisa dizer qual comportamento ela garante.
2. Uma fila de espera virtual, que deixa entrar poucas pessoas por vez e protege o pagamento. Costuma ser decisão do arquiteto de soluções (como o sistema inteiro aguenta o pico); na prática, a mesma pessoa pode ter os dois papéis.
3. Em que contexto isso vale, a que carga, medida, isso responde (ou qual é o custo). Uma empresa grande resolve problemas de uma carga que talvez você não tenha.
</details>

---

## Exercício: fechamento do módulo no projeto-espinha (≈ 30 min, fora do vídeo)

Use o seu projeto-espinha (aula 00.1). Se não tem um, use o padrão, a loja do aluno.

1. Escreva **3 requisitos funcionais** dele (o que ele faz). São as 3 funções principais do projeto.
2. Escreva **3 requisitos não funcionais** (como ele precisa se comportar). Use um número em cada um, mesmo que seja um chute por enquanto (ex.: "a vitrine abre em até 1 segundo no celular"). Sem número, ainda não é requisito: "rápido" vira "em até ___ segundos"; "aguenta muita gente" vira "___ pessoas ao mesmo tempo".
3. Para cada requisito não funcional, escreva qual papel cuidaria dele e por quê.
4. **A decisão com número.** Junte à ficha da 00.1 (nome, uma frase, quem usa) um chute do número de usuários no primeiro mês e feche com uma frase: "o meu projeto é ___, para ___, e eu espero ___ usuários no primeiro mês". O chute será refeito com conta no Módulo 5.

Bônus, com a sua IA: peça ao Claude Code, ou à IA que você usa, uma "arquitetura recomendada" para o seu projeto. Para cada peça que ela sugerir, faça as três perguntas da aula: em que contexto, a que carga, qual o custo. Marque as peças que você ainda não tem número para justificar. Se ela colocar um número nos seus requisitos sem perguntar, pergunte de onde ele veio.

## Frase-resumo

> **Funcionais: o que o sistema faz. Não funcionais: como ele se comporta. Arquitetura é um conjunto de habilidades, e todo conselho vem com um contexto.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Requisito funcional | o que o sistema faz (reservar, cobrar, emitir) |
| Requisito não funcional | como o sistema se comporta fazendo isso (tempo de resposta, pico, disponibilidade, custo); também chamado de atributo de qualidade; só vale com número |
| Fila de espera virtual | sala de espera na frente do sistema que deixa entrar poucas pessoas por vez durante um pico |
| Dev | quem constrói e mantém as funcionalidades no código |
| Arquiteto de software | quem decide a organização interna: módulos, como conversam, padrões do time |
| Arquiteto de soluções | quem decide como o sistema inteiro roda: capacidade, falhas, custo |
| Design de baixo nível | o sistema visto de perto: módulos e classes; em entrevistas, costuma ser modelar classes |
| Design de alto nível | o sistema visto de longe: cliente, servidor, banco, cache, fila e como se ligam |
| Certificação de nuvem | prova de um fornecedor de nuvem; a de entrada é sinal de currículo, não substitui fundamentos |
