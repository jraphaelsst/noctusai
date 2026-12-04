# Aula 6.3 — Gargalos e saturação

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~3,5 min de narração (≈ 617 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno acha o recurso que satura primeiro, olhando utilização, saturação e erros de cada recurso (incluindo os esquecidos: conexões com o banco, processos, travas), e sabe que cada correção move o gargalo para a próxima peça. |
| Pré-requisito | Aulas 6.1 e 6.2 · Aula 3.4 (índices) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `vRO0UfvsbDw` [03:30–05:00] (o banco como elo mais fraco: limite de conexões, fila, timeout no front) · `9g7twJrXqoY` [12:30–13:01] (depois de abrir a camada web, o banco é quem não aguenta) · `8Z8JAtEEan0` [07:31–08:00] (leituras caras competem com as escritas por memória, CPU, conexões e disco) · `xJllDyCIyws` [01:00–04:02] (as dores do crescimento descendo de camada) · DDIA cap. 1 · S3 L05; insights I2-44, I2-48 · método USE (Brendan Gregg) · teoria de filas, modelo M/M/1 (espera na fila = ρ/(1−ρ) × tempo de serviço) |
| Aplicação de referência | o clone sob teste de carga, real (clone); a busca com `LIKE '%…%'` multiplicada pela carga (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** padrão "um quadro que cresce" (P1): o título "arquitetura atual" em tinta e, embaixo, **Cliente** → **Servidor (API)** → **Banco de dados**. Pontos de dado entram cada vez mais rápido. O mostrador de latência sobe e aparecem os primeiros ✗.

**NARRAÇÃO:**
Você roda um teste de carga no clone. A partir de certo ponto, a latência dispara e os erros começam.
A pergunta não é "o sistema está lento?". A pergunta é: **qual recurso acabou primeiro?**
Esse recurso tem nome. É o **gargalo**. E achar o gargalo antes de mexer em qualquer coisa economiza dinheiro e semanas de trabalho no lugar errado.

### 2. Gargalo, utilização e saturação (≈ 1 min 10 s)

**TELA:** uma ampulheta: a parte de cima cheia de pontos, o gargalo estreito deixando passar um de cada vez. Depois, ao lado da peça **Servidor (API)**, uma lista de recursos com uma barrinha de uso cada: "CPU", "memória", "disco", "rede", "conexões com o banco", "processos", "travas". Por fim, três rótulos por recurso: "utilização", "saturação", "erros".

**NARRAÇÃO:**
O gargalo é o recurso que limita a vazão do sistema inteiro. Como o gargalo da ampulheta: não importa quanta areia há em cima, passa o que o gargalo deixa.
E recurso não é só processador e memória. É também disco, rede, e os que todo mundo esquece: as conexões com o banco, os processos que atendem pedidos, as travas numa tabela.
Para cada recurso, olhe três coisas.
A **utilização**: quanto do tempo ele está ocupado.
A **saturação**: quanto trabalho está esperando porque ele está ocupado. É a fila na frente dele.
E os **erros**: pedidos recusados, conexões negadas, tempo esgotado.
Esse jeito de olhar tem nome, **método USE**, das iniciais em inglês. O recurso com fila crescendo é o gargalo. A utilização mostra que ele está ocupado; a saturação mostra que ele já não dá conta.

### 3. Por que cem por cento é tarde demais (≈ 40 s)

**TELA:** um gráfico: eixo horizontal "utilização", eixo vertical "espera na fila (em tempos de serviço)". Três pontos marcados: "50% → 1×", "80% → 4×", "90% → 9×". A curva sobe quase na vertical perto de 100%. Rótulo pequeno: "modelo simples de fila".

**NARRAÇÃO:**
Um recurso não vai bem até cem por cento e depois quebra. A espera começa a crescer muito antes.
Num modelo simples de fila, a cinquenta por cento de utilização, cada pedido espera, em média, o tempo de um atendimento. A oitenta por cento, espera quatro. A noventa, nove.
Repare: o tempo de cada atendimento quase não mudou. O que cresceu foi a espera.
Por isso se planeja com folga. E por isso a cauda da aula anterior é a primeira a sentir: ela é feita das esperas.

### 4. O halo que desce (≈ 1 min 10 s)

**TELA:** de volta à "arquitetura atual" (P1 + P2). O **Servidor (API)** ganha o halo de alerta, rótulo "CPU 100%". Duas cópias do Servidor entram ao lado dele. O halo pula para o **Banco de dados**, rótulo "conexões: 100/100" (valores de exemplo), com uma fila de pontos na frente. Uma seta de volta ao Cliente ganha um ✗ com a palavra "timeout". Depois, dentro do banco, aparece a consulta "WHERE nome LIKE '%pizza%'" com o rótulo "varre a tabela inteira" e um contador "× 1.000 por segundo" (valores de exemplo).

**NARRAÇÃO:**
Agora siga a carga pelo desenho. Primeiro, o processador do servidor do app chega a cem por cento. Você coloca mais servidores. Resolvido?
O gargalo não sumiu. Ele **desceu**. Agora são três servidores mandando consultas para o mesmo banco. O banco tem um limite de conexões simultâneas. Quando ele enche, os pedidos fazem fila, o app fica esperando, e o cliente recebe tempo esgotado.
Uma consulta que era inofensiva vira o problema. Uma busca com "LIKE" e porcentagem no começo varre a tabela inteira. Com dez usuários, ninguém percebe. Com mil buscas por segundo, ela come o processador do banco.
Ela tem conserto, com um índice feito para texto, que o curso mostra no módulo de modelos de dados. Mas antes alguém precisa medir e descobrir que o problema é ela.
É a regra desta aula: **cada correção move o gargalo para a próxima peça**. Escalar é seguir o halo.

### 5. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Num prato: "folga: paga por máquina parada". No outro: "sem folga: a cauda explode no pico".

**NARRAÇÃO:**
Folga custa dinheiro: trabalhar a cinquenta por cento é pagar por metade da máquina parada na maior parte do tempo.
Trabalhar perto do limite é barato até o primeiro pico, quando a fila cresce e a cauda explode. Quanto de folga manter é uma decisão de negócio, feita com os números do módulo cinco.

### 6. Da prática (≈ 45 s)

**TELA:** a peça **Banco de dados** no centro. Em volta dela, quatro etiquetas acendem: "atomicidade", "isolamento", "índices", "travas". Duas setas chegam ao mesmo tempo, "leitura cara" e "escrita", e disputam os mesmos recursos: "memória", "CPU", "conexões", "disco".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: quando o sistema cresce, **olhe para o banco primeiro**. Ele é o elo mais caro da cadeia. Cada operação paga atomicidade, isolamento, índices e travas, e o número de conexões é limitado.
E uma leitura cara não atrapalha só a si mesma. Ela disputa memória, processador, conexões e disco com as escritas, e o carrinho de compras fica lento por causa de uma tela de vitrine.
Mas olhar primeiro não é concluir antes. Às vezes o gargalo está no app. Meça cada recurso e só então mexa.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o gargalo é o recurso com fila. Ache-o olhando utilização, saturação e erros, e lembre que cada correção o empurra para a próxima peça.
Na próxima aula: máquina maior ou mais máquinas.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Qual é a diferença entre utilização e saturação de um recurso?
2. Você colocou mais três servidores de app e o sistema continua caindo no pico. Qual é o próximo lugar para olhar, e por quê?
3. Por que um recurso a 90% de utilização já pode estar deixando os usuários esperando muito?

<details><summary>Respostas</summary>

1. Utilização é quanto do tempo o recurso está ocupado. Saturação é quanto trabalho está esperando por ele (a fila).
2. O banco de dados (ou outro recurso compartilhado por todos os servidores, como as conexões com ele): mais servidores de app mandam mais consultas para o mesmo banco, e o gargalo desce para ele.
3. Porque a espera na fila cresce muito antes de 100%: num modelo simples, a 90% cada pedido espera em média nove vezes o tempo de um atendimento.
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. Rode o teste de carga do clone até a latência disparar. Enquanto ele roda, olhe pelo menos quatro recursos: CPU e memória do app, CPU do banco e conexões abertas no banco.
2. Monte uma tabela com uma linha por recurso e três colunas: utilização, saturação (tem fila?) e erros. Marque o gargalo.
3. Com a sua IA: mostre ao Claude Code, ou à IA que você usa, a rota mais lenta e o plano de execução da consulta dela (o `EXPLAIN` da aula 3.4). Peça uma hipótese de por que ela é o gargalo e, antes de aceitar, explique você mesmo a hipótese.
4. Escreva uma linha: se você corrigir esse gargalo, qual peça você espera que vire o próximo?

## Frase-resumo

> **O gargalo é o recurso com fila. Ache-o pela utilização, pela saturação e pelos erros; cada correção o empurra para a próxima peça.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Gargalo | o recurso que limita a vazão do sistema inteiro |
| Utilização | quanto do tempo um recurso está ocupado |
| Saturação | quanto trabalho espera por um recurso ocupado; a fila na frente dele |
| Método USE | olhar, para cada recurso, utilização, saturação e erros (*Utilization, Saturation, Errors*) |
| Limite de conexões | quantas conexões simultâneas o banco aceita; acabar com elas é um gargalo comum |
| Teste de carga | mandar carga crescente e controlada a um sistema para achar onde ele satura |
