# Aula 3.2 — Banco relacional e SQL

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Dados: o básico que ninguém pode pular |
| Duração-alvo | ~4,0 min de narração (≈ 697 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe quando tabelas e relações são a escolha certa: dados ligados entre si, regras que o banco precisa garantir e perguntas que ainda não se conhecem. |
| Pré-requisito | Aula 3.1 |
| Fontes (internas, não narradas) | S3 L03 (bancos relacionais: CRUD, relacionamentos e cardinalidade; insights I1-26, I1-28, I1-46, I1-47) · DDIA cap. 2 (modelo relacional, SQL declarativo, joins, relacional vs documento) · conhecimento de livro-texto: chaves primária e estrangeira, normalização, migrações de esquema |
| Aplicação de referência | pedidos do iFood (cliente, restaurante, itens), real (ver `../../APLICACOES-DE-REFERENCIA.md`). A consulta mostrada é ilustrativa; não afirma nada sobre o banco interno do app. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** um pedido de delivery na tela: cliente "Ana", restaurante "Cantina Exemplo", itens "2 × pizza" e "1 × refrigerante". O pedido vira uma planilha única; novas linhas de pedidos entram e a coluna "restaurante" se enche de "Cantina Exemplo" repetido. As repetições ganham um contorno amarelo, uma de cada vez.

**NARRAÇÃO:**
Um pedido de delivery parece uma coisa só. Mas olhe de perto: tem um cliente, um restaurante e vários pratos, cada um com quantidade e preço.
Se você guardar tudo isso numa planilha só, o nome do restaurante se repete em cada linha de cada pedido. E no dia em que o restaurante mudar de nome, você vai ter que caçar todas as cópias.
O banco relacional nasceu para resolver exatamente isso.

### 2. O conceito: tabelas, chaves e relações (≈ 1 min 10 s)

**TELA:** a planilha se desmonta em quatro tabelas: clientes, restaurantes, pedidos e itens_do_pedido, todas presas à peça Banco de dados. Cada tabela mostra suas colunas e duas ou três linhas. A coluna id de cada tabela ganha um ícone de chave (chave primária). Setas saem de pedidos.cliente_id para clientes.id e de pedidos.restaurante_id para restaurantes.id (chaves estrangeiras), com o rótulo "1 → N". Por fim, a tabela pratos entra, e itens_do_pedido aparece no meio, ligando pedidos e pratos, com o rótulo "N ↔ N" e a coluna quantidade.

**NARRAÇÃO:**
Num banco relacional, os dados ficam em **tabelas**. Cada tabela guarda um tipo de coisa: clientes, restaurantes, pedidos. Cada linha é um registro, e cada coluna é um atributo, com um tipo definido, como texto, número ou data.
Toda linha tem uma **chave primária**, um identificador único. O cliente quarenta e dois é sempre o cliente quarenta e dois.
E as tabelas se ligam por **chaves estrangeiras**. O pedido não copia o nome do restaurante: ele guarda só o identificador do restaurante. O nome mora num lugar só. Mudou o nome? Muda numa linha, e todos os pedidos já mostram o certo.
Essas ligações têm uma **cardinalidade**. Um cliente faz muitos pedidos: é uma relação de um para muitos. Um pedido tem vários pratos, e o mesmo prato aparece em vários pedidos: é de muitos para muitos. Esse caso pede uma tabela no meio, a de itens do pedido, que liga os dois e guarda a quantidade.
Para perguntar coisas ao banco, você usa **SQL**. E o SQL tem uma característica importante: ele é **declarativo**. Você diz **o que** quer, por exemplo "os pedidos da Ana, com o nome do restaurante", e o próprio banco decide **como** buscar. Juntar duas tabelas pela chave tem nome: **JOIN**.

### 3. Exemplo real: os pedidos de um app de delivery (≈ 50 s)

**TELA:** uma consulta SQL aparece linha por linha:

```sql
SELECT pedidos.id, restaurantes.nome, pedidos.total
FROM pedidos
JOIN restaurantes ON restaurantes.id = pedidos.restaurante_id
WHERE pedidos.cliente_id = 42;
```

Ao lado, o resultado: três linhas com número do pedido, nome do restaurante e total (valores de exemplo). Depois, uma tentativa de inserir um pedido com `restaurante_id = 999` desce em direção à tabela e é barrada por um "X", com o rótulo "restaurante 999 não existe". Por fim, uma nova consulta aparece sem esforço ao lado da primeira: "os 10 restaurantes com mais pedidos no bairro".

**NARRAÇÃO:**
Num app de delivery como o iFood, a tela "meus pedidos" precisa de uma pergunta como esta: os pedidos do cliente quarenta e dois, cada um com o nome do restaurante.
E o banco relacional faz mais do que responder. Ele **protege os dados**. Se um defeito no código tentar criar um pedido para um restaurante que não existe, a chave estrangeira recusa. Se a coluna do total exige um número, um texto não entra. Essas regras, guardadas junto com as tabelas, formam o **esquema**.
Por isso, tabelas e relações são a escolha certa quando os dados são **ligados entre si**, quando você precisa de **regras garantidas pelo próprio banco**, e quando ainda não sabe todas as perguntas que vai fazer. Amanhã alguém pede "os dez restaurantes com mais pedidos no bairro". Com tabelas e SQL, é só mais uma consulta.

### 4. O que você abre mão (≈ 35 s)

**TELA:** uma balança. No prato "o que eu ganho": "cada dado num lugar só", "regras garantidas", "perguntas novas". No prato "o que eu pago": "esquema para manter", "JOIN a cada leitura", "mudança com migração". Ao fundo, apagada, a silhueta de um documento único com todos os dados do pedido dentro, com o rótulo "módulo 8".

**NARRAÇÃO:**
O preço vem junto.
O esquema é rígido de propósito. Para acrescentar um campo, você muda a tabela com uma **migração**, e numa tabela enorme isso exige cuidado.
Juntar muitas tabelas a cada leitura também tem custo. Se a sua tela sempre lê um bloco inteiro de dados que quase não se liga a nada, um modelo de **documento** pode servir melhor. Esse é o assunto do módulo oito.
E quando uma máquina só não aguenta mais, espalhar um banco relacional por várias dá mais trabalho do que em alguns outros tipos de banco. Mas, para a grande maioria dos sistemas, esse dia demora muito a chegar.

### 5. Da prática (≈ 40 s)

**TELA:** duas tabelas com a seta "1 → N" em destaque. Ao lado, uma linha de código de framework, `pedido.restaurante.nome`, se abre como uma tampa e revela por baixo o SQL que ela gera. Depois, um único arquivo com o rótulo "banco.sqlite" aparece numa pasta, sem nenhum servidor em volta.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: não pule o básico de relações e cardinalidade. Muita gente vai direto para um framework que cria as tabelas sozinho, e só descobre o que é um para muitos quando o sistema fica lento.
Junto com o framework vem o **ORM**, uma camada que transforma tabelas em objetos do código. Ele ajuda, mas esconde o SQL. A opinião de quem dá esse conselho: escreva SQL à mão de vez em quando, porque é em SQL que uma consulta lenta é investigada.
E, para começar, um banco pequeno como o **SQLite**, que fica num único arquivo e não precisa de um servidor de banco instalado, deixa você focar só no SQL.

### 6. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: tabelas guardam cada coisa num lugar só, chaves ligam as tabelas, e o SQL deixa você perguntar o que quiser. Use tabelas e relações quando os dados se ligam e as regras precisam ser garantidas.
Na próxima aula: o que fazer quando duas operações precisam dar certo juntas, ou nenhuma delas. As transações.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que a tabela de pedidos guarda o identificador do restaurante, e não o nome dele?
2. Um pedido tem vários pratos e um prato aparece em vários pedidos. Como isso fica em tabelas?
3. Cite duas situações em que tabelas e relações são a escolha certa.

<details><summary>Respostas</summary>

1. Para o nome morar num lugar só: se ele mudar, muda numa linha. E a chave estrangeira impede um pedido de apontar para um restaurante que não existe.
2. Com uma tabela no meio (itens do pedido), que liga pedido e prato e guarda a quantidade: uma relação de muitos para muitos.
3. Quando os dados são ligados entre si; quando o banco precisa garantir regras (tipos, chaves); quando ainda não se conhecem todas as perguntas que serão feitas aos dados.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Modele os pedidos de um app de delivery (ou de outro app que você usa).

1. No papel, liste as **tabelas**, as colunas principais de cada uma, a **chave primária** e as **chaves estrangeiras**.
2. Ao lado de cada ligação, escreva a **cardinalidade**: um para muitos ou muitos para muitos.
3. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para transformar o seu modelo em comandos SQL para **SQLite** e escrever duas consultas: "os pedidos de um cliente, com o nome do restaurante" e "os restaurantes com mais pedidos".
4. Revise o que a IA escreveu: algum nome está repetido em duas tabelas? Toda ligação tem chave estrangeira? Se você tiver como rodar, tente inserir um pedido para um restaurante que não existe e veja o banco recusar. Atenção: no SQLite, a checagem de chave estrangeira vem desligada e precisa do comando `PRAGMA foreign_keys = ON;`. Se a IA não mencionou isso, pergunte por quê.

## Frase-resumo

> **Tabelas guardam cada coisa num lugar só, chaves ligam as tabelas, SQL pergunta o que você quiser. Use quando os dados se ligam e as regras precisam ser garantidas.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Tabela | conjunto de linhas do mesmo tipo de coisa, com colunas de tipo definido |
| Chave primária | identificador único de cada linha |
| Chave estrangeira | coluna que aponta para a chave primária de outra tabela; o banco recusa ligação para o que não existe |
| Cardinalidade | quantos de um lado se ligam a quantos do outro (um para muitos, muitos para muitos) |
| SQL | a linguagem para criar, consultar e alterar dados num banco relacional |
| Declarativo | você diz o que quer; o banco decide como buscar |
| JOIN | juntar linhas de duas tabelas pela chave que as liga |
| Esquema | a estrutura das tabelas e as regras que o banco garante (tipos, chaves, restrições) |
| Migração | mudança controlada no esquema de um banco que já tem dados |
| ORM | camada do framework que transforma tabelas em objetos do código e gera o SQL por baixo |
