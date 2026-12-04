# Aula 3.4 — Índices: como o banco acha as coisas rápido

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Dados: o básico que ninguém pode pular |
| Duração-alvo | ~3,8 min de narração (≈ 661 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica o custo e o benefício de um índice: leitura muito mais rápida em troca de escrita mais lenta e espaço, e sabe em quais colunas vale criar um. |
| Pré-requisito | Aulas 3.2 e 3.3 |
| Fontes (internas, não narradas) | DDIA cap. 3 (índices como estrutura derivada; custo na escrita; árvores B, profundidade O(log n), poucos níveis mesmo com muitos dados) · S3 L04 (SQL tuning; insight I1-52) · documentação do PostgreSQL (índices criados automaticamente para chave primária e restrição única, não para colunas de chave estrangeira; `EXPLAIN`) · conhecimento de livro-texto: varredura completa, índice único, índice composto |
| Aplicação de referência | busca de usuário por @ no Instagram, real (ver `../../APLICACOES-DE-REFERENCIA.md`). Só comportamento observável (o @ é único, o perfil abre rápido); nada sobre o banco interno do app. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma barra de endereço com "/ana.souza" (exemplo inventado) e o perfil abrindo na hora. Atrás, a tabela usuarios na peça Banco de dados: as linhas passam rápido, uma por uma, com um contador "linhas lidas" que sobe sem parar em direção a "1.000.000.000" (valores de exemplo).

**NARRAÇÃO:**
Você abre um perfil no Instagram pelo arroba e ele aparece num instante. Só que existem mais de um bilhão de contas.
Se o banco tivesse que olhar conta por conta até achar a certa, cada busca levaria muito tempo e ocuparia a máquina inteira.
Ele não olha conta por conta. Ele usa um **índice**.

### 2. O conceito: o índice (≈ 1 min 5 s)

**TELA:** um livro aberto no índice remissivo do fim: "transação ... p. 212". Depois, ao lado da tabela usuarios, surge uma estrutura separada: a coluna arroba em ordem alfabética, cada valor com uma seta para a sua linha na tabela. A lista se reorganiza numa árvore de três níveis; a busca desce, nível por nível: "a–m" → "an–ap" → "ana.souza" → a linha. Os ramos descartados ficam cinza a cada passo.

**NARRAÇÃO:**
Sem índice, o banco faz o que se chama de **varredura completa** da tabela: lê linha por linha, da primeira à última, comparando cada uma. Funciona com mil linhas. Com um bilhão, não.
Um **índice** é uma estrutura separada, mantida pelo próprio banco, que guarda os valores de uma coluna **em ordem**, cada um apontando para a linha onde está o resto do dado. É como o índice no fim de um livro: você não lê o livro inteiro para achar a palavra "transação". Vai ao índice, que está em ordem alfabética, e ele diz a página.
O tipo de índice mais comum nos bancos relacionais é a **árvore B**. Ela organiza os valores em níveis, como um índice de índices. A busca começa no topo e, a cada nível, descarta quase tudo o que não interessa. Por isso, mesmo com um bilhão de entradas, a busca desce poucos níveis, normalmente três ou quatro, em vez de ler um bilhão de linhas.
E como os valores estão em ordem, o mesmo índice serve também para intervalos e para o começo de um texto: os pedidos entre segunda e sexta, ou os arrobas que começam com "ana".

### 3. Exemplo real: o arroba no Instagram (≈ 40 s)

**TELA:** o comando aparece:

```sql
CREATE UNIQUE INDEX idx_usuarios_arroba ON usuarios (arroba);
```

Embaixo, a mesma consulta antes e depois: "sem índice: 1.000.000.000 linhas lidas" → "com índice: 4 níveis, 1 linha lida" (valores de exemplo). Depois, uma tentativa de criar outra conta "ana.souza" é barrada com um "X" e o rótulo "arroba já existe". Por fim, a busca "contém 'souza'" aparece ao lado, e a peça Busca acende, com o rótulo "módulo 8".

**NARRAÇÃO:**
Para abrir um perfil pelo arroba, o índice certo fica na coluna do arroba. E aqui ele faz um segundo trabalho: como cada arroba só pode existir uma vez, o índice é **único**. Se alguém tentar criar uma conta com um arroba que já existe, o banco recusa. A regra fica garantida no lugar certo.
Repare numa coisa: o índice ajuda as buscas que usam a coluna indexada do jeito que ela está ordenada. Uma busca por "souza em qualquer posição do nome" não aproveita a ordem, porque o começo do texto é desconhecido. Para esse tipo de pergunta, e para tolerar erro de digitação, existe outra peça, a **busca**, com um índice próprio. Ela volta no módulo oito.

### 4. O que você abre mão (≈ 35 s)

**TELA:** um novo usuário entra na tabela. Três setas saem dele, para três índices diferentes, cada uma com o rótulo "atualizar". Um medidor "trabalho por escrita" sobe a cada índice; outro, "espaço", também. Um quarto índice aparece com o rótulo "nenhuma consulta usa" e fica cinza.

**NARRAÇÃO:**
Agora o custo. O índice acelera a leitura e cobra na escrita.
Cada vez que uma linha é criada, alterada ou apagada, o banco precisa atualizar os índices daquela tabela. Uma tabela com dez índices faz bem mais trabalho a cada escrita do que uma com um só.
O índice também ocupa espaço, em disco e na memória. E um índice que nenhuma consulta usa é só custo.
Por isso não se cria índice em tudo. Ele vai nas colunas pelas quais o sistema **busca, filtra, ordena ou junta tabelas** de verdade, e só depois de olhar quais consultas realmente acontecem.

### 5. Da prática (≈ 45 s)

**TELA:** o resultado de um comando `EXPLAIN` aparece com a linha "Seq Scan on pedidos" destacada em amarelo. Um índice é criado em `pedidos.restaurante_id`, e o mesmo `EXPLAIN` agora mostra "Index Scan" destacado. Ao lado, uma janela de conversa genérica, sem marca, com a pergunta "o que este plano de execução quer dizer?".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: deixar SQL rápido é uma habilidade própria, e ela começa por **medir**. Quase todo banco tem um comando, normalmente chamado **EXPLAIN**, que mostra o plano de execução: se a consulta vai varrer a tabela inteira ou usar um índice. Olhe o plano antes e depois de criar o índice.
Uma armadilha comum: alguns bancos, como o PostgreSQL, criam índice sozinhos para a chave primária, mas não para as colunas de chave estrangeira. A coluna do restaurante na tabela de pedidos fica sem índice até alguém criar. E é justamente por ela que o sistema mais busca.
Se o plano parecer grego, cole na IA que você usa e peça uma explicação linha por linha. Depois confira se a explicação bate com o que você mediu.

### 6. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: um índice é uma cópia ordenada de uma coluna que leva direto à linha. Ele troca escrita mais lenta e espaço por leitura muito mais rápida. Crie onde o sistema realmente busca, e meça antes e depois.
Na próxima aula: o erro de desempenho mais comum entre a aplicação e o banco, o problema N mais um.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O que o banco faz para achar uma linha quando a coluna buscada não tem índice?
2. Se índice deixa a leitura tão mais rápida, por que não criar um índice em todas as colunas?
3. Um índice na coluna do arroba ajuda a buscar "todos os arrobas que **contêm** souza"? Por quê?

<details><summary>Respostas</summary>

1. Uma varredura completa: lê a tabela linha por linha, comparando cada uma.
2. Porque cada índice precisa ser atualizado em toda escrita na tabela e ocupa espaço; um índice que nenhuma consulta usa é só custo.
3. Não, em geral. O índice guarda os valores em ordem, e isso só ajuda quando se conhece o começo do texto. Para "contém" e para tolerar erro de digitação, usa-se a peça busca, com um índice próprio.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Meça um índice com a ajuda da IA que você usa (no curso, o Claude Code serve de exemplo).

1. Peça à IA um script que crie, no **SQLite**, uma tabela de usuários com um milhão de linhas de arrobas inventados.
2. Rode `EXPLAIN QUERY PLAN` numa busca por um arroba e anote o que aparece (no SQLite, "SCAN" quer dizer varredura completa). Meça o tempo da busca.
3. Crie um índice único na coluna do arroba. Rode o plano e a busca de novo. Anote o que mudou.
4. Agora meça o contrário: o tempo para inserir cem mil linhas novas **sem** o índice e **com** ele. O que você ganhou e o que você pagou?
5. Peça à IA para explicar o plano de execução linha por linha e confira com o que você mediu.

Se não puder rodar nada: na tabela de pedidos da aula 3.2, liste as colunas que você indexaria e, para cada uma, a consulta que justifica o índice.

## Frase-resumo

> **Um índice é uma cópia ordenada de uma coluna que leva direto à linha: troca escrita mais lenta e espaço por leitura muito mais rápida. Crie onde o sistema busca, e meça.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Índice | estrutura separada, mantida pelo banco, com os valores de uma coluna em ordem apontando para as linhas |
| Varredura completa (*full table scan*) | ler a tabela inteira, linha por linha, para achar o que se procura |
| Árvore B (*B-tree*) | o tipo de índice mais comum: valores ordenados em poucos níveis, como um índice de índices |
| Índice único | índice que também impede dois valores iguais na coluna |
| Plano de execução | o caminho que o banco escolheu para responder uma consulta (varrer ou usar índice) |
| EXPLAIN | o comando que mostra o plano de execução |
