# Banco de perguntas — Aula 8.1 — Relacional vs documento

> Documentação interna. Método: skill `escola-conteudo-e-perguntas`. Ponteiros: `→ §n` = seção n do roteiro; `→ An` = parte An da seção "Aprofundando" (narrada); `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### Conceitos
- Banco de documento: o item inteiro numa ficha, com as listas dentro → §1, §2
- Documento como árvore; relação um-para-muitos → §2
- Localidade: o que é lido junto, guardado junto → §2
- Junção (*join*) → §2
- Relação muitos-para-um e o problema da cópia → §2
- Esquema na escrita × esquema na leitura (o esquema muda de lugar, não some) → §3
- JSONB: documento dentro de uma coluna relacional → §4
- Índice GIN e a pergunta que ele atende ("contém?") → §4, §8, A1
- `->`, `->>` e `@>`; índice de expressão → A1
- Desnormalizar: cópia de propósito × cópia por engano → A2

### Números e contas
- 1 leitura (documento) × várias tabelas juntadas (relacional) para a mesma tela → §2
- Milhares de perfis apontando para uma empresa: milhares de cópias para corrigir se copiar → §2
- linha acima de ~2 kB: o JSONB grande é comprimido e, se preciso, vai para fora da linha (TOAST); mudar um campo regrava o valor inteiro → §4, A1
- Dinheiro em JSON lido como ponto flutuante perde centavos (10,1 não é exato em binário) → §6

### Como fazer
- Separar coluna de verdade × JSONB pela régua "filtra, liga, soma ou garante" → §4
- Criar a tabela com colunas tipadas + coluna `jsonb` e o índice GIN → A1
- Escrever a consulta na forma que o índice atende (`@>`), ou criar o índice de expressão para `->>` → A1
- Rodar `EXPLAIN` e ler `Seq Scan` × `Index Scan`/`Bitmap Index Scan` → §8, A1
- Pôr regra dentro do JSONB com `CHECK` → A3

### Julgamento
- Documento vence: esquema que varia de verdade + leitura no formato da árvore → §2, §6
- Relacional vence: dado que se liga a outros (muitos-para-um) → §2, §5
- JSONB como meio-termo na maioria dos casos de atributos variados → §4, §6
- Campo que muda muito não mora dentro do documento → §4, A1
- Cópia certa quando é foto de um momento (preço no pedido) → A2
- Uma tabela com coluna "tipo" + detalhes no JSONB, em vez de uma tabela por tipo → §6
- Índice pequeno numa tabela pequena: o banco pode preferir varrer; teste com volume → A1

### Crenças erradas (com o caso que refuta)
- "Banco de documento não tem esquema" → o esquema vai para o código que lê (§3); e dá para validar na entrada (A3)
- "Dado muito acessado pede banco de documento" → frequência se resolve com índice e cache em qualquer modelo (§6)
- "Atributos variados exigem trocar de banco" → catálogo notebook × camiseta resolvido com JSONB (§4)
- "Criei um índice GIN, então toda consulta no JSONB fica rápida" → `->>` com igualdade não usa o GIN comum (§8, A1)
- "Dinheiro pode ir no JSON como número" → ponto flutuante arredonda centavos (§6)
- "Toda cópia de dado é erro" → preço no pedido é cópia certa (A2)

### Casos reais
- Perfil do LinkedIn como documento (exemplo do DDIA cap. 2) → §1, §2
- Catálogo de loja com atributos variados (notebook × camiseta) → §4
- Conta com depósito, saque e Pix numa tabela só, detalhes no JSONB → §6

### Ligações
- Vem de: aula 3.2 (relacional e SQL), aula 3.4 (índices) → ficha técnica; §2, §4
- Vai para: 8.2 (outros tipos de banco e a escada da busca); 8.5 (escolher pelo padrão de acesso)
- Confunde-se com: "NoSQL = sem esquema" (§3); índice GIN × índice B-tree comum (A1)

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar a diferença entre um-para-muitos e muitos-para-um e por que a segunda complica o documento.
- **O2** diferenciar esquema na escrita de esquema na leitura e dizer onde a regra mora em cada um.
- **O3** decidir, para um conjunto de dados, o que vira coluna, tabela própria ou JSONB, pela régua "filtra, liga, soma ou garante".
- **O4** escrever a consulta no JSONB na forma que o índice atende e conferir com `EXPLAIN` se o índice foi usado.
- **O5** calcular a ordem de grandeza do custo de guardar um campo que muda muito dentro de um documento grande.
- **O6** criticar os motivos errados para trocar de banco (frequência de acesso, "sem esquema") e o desenho com dinheiro dentro do JSON.
- **O7** decidir quando uma cópia do dado é certa (foto de um momento) e quando é erro.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique com suas palavras por que guardar o nome da empresa dentro de cada perfil vira problema, mas guardar a lista de cargos dentro do perfil não vira.
- *Gabarito:* os cargos pertencem só àquele perfil (um-para-muitos): ninguém mais os usa, então ficam bem na árvore. A empresa é compartilhada por milhares de perfis (muitos-para-um): copiada em cada um, uma mudança de nome exige corrigir milhares de cópias, e qualquer cópia esquecida fica errada.
- *Erro típico:* "o problema é o tamanho do documento". Não é tamanho; é o dado compartilhado virar cópia.

**P2 · O2 · explicar · → §3**
Explique por que "banco de documento não tem esquema" é uma descrição ruim.
- *Gabarito:* o esquema continua existindo: o código que lê espera certos campos com certos tipos. A diferença é quem confere: no relacional, o banco na gravação (esquema na escrita); no documento, o código na leitura (esquema na leitura).
- *Erro típico:* "não tem esquema, então qualquer formato serve". O formato errado aparece depois, como erro no código que lê.

**P3 · O5 · calcular · → §4, A1**
Uma loja tem 20.000 produtos. Cada um guarda num JSONB de ~6 kB as fotos, a descrição e também o estoque. O estoque muda, em média, 30 vezes por dia por produto. Quanto o banco regrava por dia só por causa do estoque? E se o estoque fosse coluna própria, numa linha de ~120 bytes?
- *Gabarito:* 20.000 × 30 = 600.000 mudanças/dia. Dentro do JSONB: 600.000 × 6 kB ≈ 3,6 GB/dia regravados (o JSONB grande é regravado inteiro, A1). Em coluna: 600.000 × 120 B ≈ 72 MB/dia. Ordem de grandeza: ~50 vezes menos. Por isso campo que muda muito não mora no documento.
- *Erro típico:* contar só os 4 bytes do número do estoque. O banco não regrava só o número: regrava o valor do JSONB inteiro.

**P4 · O4 · achar · → A1, §8**
Você criou `CREATE INDEX ON produtos USING GIN (atributos)` e escreveu `WHERE atributos->>'cor' = 'azul'`. Como você descobre se o índice foi usado, e o que procura na saída?
- *Gabarito:* roda `EXPLAIN` antes da consulta. Se aparecer `Seq Scan on produtos`, o índice não foi usado; se aparecer `Bitmap Index Scan on <nome do índice GIN>`, foi. Neste caso o esperado é `Seq Scan`: o GIN comum atende `@>`, não `->>` com igualdade. Reescreva como `atributos @> '{"cor": "azul"}'` ou crie um índice de expressão em `(atributos->>'cor')`.
- *Erro típico:* "se o índice existe, o banco usa". O índice serve a uma forma de pergunta, não à coluna inteira.

**P5 · O4 · interpretar · → A1**
Num teste com 40 linhas, o `EXPLAIN` da consulta `WHERE atributos @> '{"memoria_gb": 16}'` mostrou `Seq Scan on produtos`, mesmo com o índice GIN criado. O índice está errado?
- *Gabarito:* não necessariamente. Com 40 linhas, ler a tabela inteira é mais barato que usar o índice, e o planejador escolhe a varredura. A consulta está na forma que o GIN atende (`@>`). O teste certo é com volume parecido com o real.
- *Erro típico:* apagar o índice e criar outro. O problema é o volume do teste, não o índice.

**P6 · O3 · diferenciar · → §4**
Na tabela de produtos, qual a diferença entre "preço" e "tecido" que manda um para coluna e o outro para o JSONB? Dê mais um exemplo de cada lado.
- *Gabarito:* o preço é filtrado, somado e precisa de regra (não negativo, decimal exato): coluna. O tecido só existe em parte dos produtos e só se mostra: JSONB. Outros: estoque, categoria, data de cadastro (coluna); resolução da tela, voltagem (JSONB).
- *Erro típico:* "o preço vai no JSONB porque todo produto tem". Ter em todos ajuda, mas o motivo é filtrar, somar e garantir.

**P7 · O7 · diferenciar · → A2, §2**
Qual a diferença entre copiar o nome da empresa em cada perfil e copiar o preço do produto em cada pedido? Por que um é erro e o outro é certo?
- *Gabarito:* a empresa deve ser a mesma em todo lugar: se mudar de nome, todas as cópias deveriam mudar, então copiar é erro (aponte para ela). O preço do pedido é foto do momento da compra: se o catálogo mudar amanhã, o pedido de ontem não pode mudar. A pergunta: "se o original mudar, a cópia deve mudar junto?"
- *Erro típico:* "toda cópia é desnormalização e deve ser evitada". Algumas cópias são o dado certo.

**P8 · O3 · decidir · → §2, §4, §6**
Você vai guardar receitas culinárias: cada receita tem título, autor (que tem perfil próprio com seguidores), uma lista de ingredientes com quantidade e uma lista de passos. A tela sempre mostra a receita inteira. O que vai em documento/JSONB e o que fica em tabela própria?
- *Gabarito:* ingredientes e passos pertencem só à receita e são lidos inteiros com ela: cabem na árvore (documento ou JSONB). O autor é muitos-para-um (muitas receitas, um autor com perfil próprio): fica em tabela própria, e a receita aponta para ele. Se a aplicação filtrar receitas por ingrediente com frequência, vale índice GIN no JSONB com `@>`, ou ingrediente em tabela própria.
- *Erro típico:* copiar o nome e a foto do autor dentro de cada receita. Quando o autor mudar a foto, milhares de receitas ficam velhas.

**P9 · O3 · decidir · → §6**
Uma plataforma de eventos tem inscrições de três tipos (presencial, online, grupo), cada uma com campos diferentes. Um colega propõe três tabelas, uma por tipo. Qual a alternativa, e o que fica fora do JSONB?
- *Gabarito:* uma tabela `inscricoes` com coluna `tipo` e os detalhes que variam num JSONB. Ficam em coluna própria o que se filtra, liga, soma ou garante: o evento (chave estrangeira), a pessoa, a data da inscrição, o valor pago (decimal exato) e o status.
- *Erro típico:* pôr tudo no JSONB, inclusive valor e data. Perde a regra do banco e o índice simples.

**P10 · O6 · refutar · → §6**
Um colega diz: "o feed de notícias é muito acessado, então vamos tirar do Postgres e pôr num banco de documento". Responda.
- *Gabarito:* frequência de acesso se resolve com índice e cache, em qualquer modelo. Os motivos de verdade para documento são esquema que varia de verdade e leitura no formato da árvore. Se nenhum dos dois vale, trocar de banco não resolve a carga.
- *Erro típico:* "documento é mais rápido". Rápido para ler a árvore inteira de uma vez, não para qualquer leitura.

**P11 · O6 · refutar · → §6**
Alguém defende guardar `{"valor": 19.9}` num JSON porque "o número vai certinho". Em que caso isso quebra?
- *Gabarito:* muita biblioteca lê número JSON como ponto flutuante binário, que não representa 19,9 exatamente. Somando milhares de valores, os centavos escorregam. Dinheiro vai em coluna com tipo decimal exato (como `numeric`), ou em centavos inteiros.
- *Erro típico:* "o banco guarda certo, então está certo". O erro aparece em quem lê e soma, fora do banco.

**P12 · O2 · decidir · → A3, §3**
O time escolheu JSONB para atributos, mas já achou memórias gravadas como `"16"` (texto) em uns produtos e `16` (número) em outros, e a busca falha. O que você faz?
- *Gabarito:* põe a regra no banco: um `CHECK` que exige o tipo, por exemplo `jsonb_typeof(atributos->'memoria_gb') = 'number'`, depois de corrigir os dados existentes. Esquema na leitura não impede ter regra; a escolha é onde ela mora.
- *Erro típico:* tratar os dois formatos em cada consulta. Espalha a regra pelo código e o próximo programador esquece.

**P13 · O4 · interpretar · → A1, §8**
A IA gerou: `CREATE INDEX ON produtos USING GIN (atributos);` e a consulta `SELECT * FROM produtos WHERE atributos->>'marca' = 'Acme';`. Leia o par e diga o que vai acontecer em produção, com 2 milhões de linhas.
- *Gabarito:* o índice GIN comum não atende `->>` com igualdade: o `EXPLAIN` deve mostrar `Seq Scan`, ou seja, 2 milhões de linhas lidas a cada busca. Corrija a consulta para `atributos @> '{"marca": "Acme"}'` ou crie índice de expressão em `(atributos->>'marca')`. E, se marca é filtro frequente, talvez seja coluna de verdade.
- *Erro típico:* "está certo, porque o índice é na coluna atributos". O índice tem de servir à forma da pergunta.

**P14 · O1 · interpretar · → §2**
Um documento de pedido guarda: `{"cliente": {"nome": "...", "email": "..."}, "itens": [...], "entrega": {...}}`. Quais partes são um-para-muitos e qual parte é muitos-para-um disfarçada de cópia? O que acontece quando o cliente troca de e-mail?
- *Gabarito:* itens e entrega pertencem ao pedido (um-para-muitos, cabem na árvore). O cliente é muitos-para-um: muitos pedidos, um cliente. O e-mail copiado fica velho em todos os pedidos antigos; quem precisa do e-mail atual deve apontar para o cliente. (O nome no momento da compra pode ser foto certa, A2; o e-mail de contato, não.)
- *Erro típico:* "o cliente pertence ao pedido". O cliente existe sem o pedido e aparece em muitos.

**P15 · O6 · interpretar · → §8, §6**
Você pediu à IA o desenho da tabela de operações de uma conta (depósito, saque, Pix). Ela respondeu:
`CREATE TABLE operacoes (id bigint PRIMARY KEY, dados jsonb NOT NULL);` · exemplo de linha: `{"tipo": "pix", "valor": 150.1, "data": "2026-12-15", "conta": 42, "chave_pix": "…"}` · "Usei só JSONB porque as operações são consultadas com muita frequência e o JSON é mais rápido de ler."
O que você aceita e o que você pede para mudar?
- *Gabarito:* aceita a ideia de uma tabela só com os detalhes variáveis em JSONB. Pede para mudar: (1) valor, data, conta e tipo saem do JSON para colunas normais, com o valor em `numeric` (decimal exato) e regra (`NOT NULL`, `CHECK`); no JSON, muita biblioteca lê `150.1` como ponto flutuante e arredonda centavos; (2) o motivo está errado: frequência de acesso se resolve com índice e cache, em qualquer modelo; os motivos de verdade para o JSONB aqui são os detalhes que variam por tipo.
- *Erro típico:* aceitar o desenho porque "funciona" no teste com poucos valores redondos. O arredondamento aparece em produção, na soma de muitos centavos.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P14 · O2: P2, P12 · O3: P6, P8, P9 · O4: P4, P5, P13 · O5: P3 · O6: P10, P11, P15 · O7: P7.
- **Toda pergunta aponta seção que existe e ensina aquilo:** `@>`, `->>`, índice de expressão e leitura do `EXPLAIN` → A1 (criado nesta revisão); "reescreve tudo" e TOAST → §4 + A1; `CHECK` no JSONB → A3; cópia de propósito → A2.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 2 (P1, P2) · calcular 1 (P3) · achar 1 (P4) · diferenciar 2 (P6, P7) · decidir 3 (P8, P9, P12) · refutar 2 (P10, P11) · interpretar 4 (P5, P13, P14, P15). **Total: 15.**

## Revisão
- 2026-12-15 (revisão 2): mapa do assunto em 7 camadas; objetivos O1–O7; "Para aprofundar" com A1 (JSONB na prática: `@>`, `->`/`->>`, índice de expressão, leitura do `EXPLAIN`, TOAST), A2 (cópia de propósito × por engano) e A3 (regra dentro do JSONB); glossário ganhou `@>`, `->`/`->>`, índice de expressão, desnormalizar, TOAST; teste da aula com ponteiros; exercício passo 4 aponta para A1 (antes pedia conferir o índice sem ensinar a ler o `EXPLAIN`). Narração sem mudança (845 palavras). Nenhum erro de precisão encontrado no conteúdo existente. Lacuna que fica: muitos-para-muitos e as junções limitadas dos bancos de documento não são ensinadas; não são cobradas.
- 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (§7), com A1–A3 narrados em TELA/NARRAÇÃO (531 palavras, ≈ 3 min); sem teto de tempo; narração total 1376 palavras (~7,9 min). Ponteiros `→ An` mantidos.
- 2026-12-15 — checagem de fatos: 1 confirmado (~2 kB), 1 corrigido (o limite é da linha, não do valor; o valor é comprimido antes de ir para fora da linha), 0 sem fonte
- 2026-12-15: ordem Da prática → Aprofundando → Com a IA; o "Com a IA" virou demonstração (IA1 o básico com a IA, IA2 aprofundando com a IA), com os erros típicos antigos mantidos na IA2. Ponteiros `→ §n` do Com a IA continuam válidos. Pergunta nova: P15 (interpretar o desenho que a IA propôs, com dinheiro no JSON e motivo errado, → §8, §6). Total 15.
