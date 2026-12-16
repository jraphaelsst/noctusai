# Módulo 3 — Dados: o básico que ninguém pode pular

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 1 · Fundamentos |
| Objetivo do módulo | Ao final, o aluno sabe onde cada dado de um app mora (guardado, calculado, temporário), modela dados em tabelas e relações, explica o que uma transação garante letra por letra de ACID e onde ela acaba, escolhe o tipo certo para dinheiro, decide onde um índice vale o custo medindo com EXPLAIN e reconhece e corrige o problema N+1. |
| Pré-requisito | Módulo 0 · Módulo 1 (aulas 1.4 cliente e servidor e 1.7 latência) · Módulo 2 (a API como fronteira) |
| Aulas | 5 |
| Duração total de narração | ≈ 59,5 min de roteiro (soma das fichas: 2.008 + 2.131 + 1.979 + 2.342 + 1.953 = 10.413 palavras a ~175 palavras/min; sem teto de tempo, com a seção narrada "Aprofundando" em cada aula; era ≈ 56,5 min, 9.881 palavras, antes do Com a IA em IA1/IA2 (2026-12-15); ≈ 28,7 min, 5.024 palavras, antes de 2026-12-15), mais as pausas de interação |
| Aplicações de referência | carrinho do Mercado Livre · extrato bancário · pedidos do iFood · dinheiro em centavos · Pix · checkout de loja num banco só · busca por @ no Instagram · busca de produto (laboratório) · feed de um clone de Instagram — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | DDIA cap. 1, 2, 3 e 7 (S1) · S3 (S3: L03, L04 e insights I1-23, I1-24, I1-26, I1-28, I1-46, I1-47, I1-48, I1-52, I1-53, I1-78, I1-79) · documentação do PostgreSQL e do SQLite (índices automáticos, `EXPLAIN`, `PRAGMA foreign_keys`) · IEEE 754 · LGPD art. 6º, III · conhecimento de livro-texto |
| Fontes do especialista (E1) | YouTube `E1:V03` (3.1) · `E1:V35` (3.2) · `E1:V01` (3.3) · `E1:V07` (3.3) · `E1:V09` (3.4) · `E1:V04` (3.4); timestamps nas fichas. 3.5 segue só com fonte nossa (crédito só aqui e nas fichas) |
| Fio condutor | a peça Banco de dados vista por dentro: onde o dado mora (3.1), como ele se organiza (3.2), como ele muda com segurança (3.3), como ele é achado rápido (3.4) e como a aplicação conversa com ele sem desperdício (3.5) |
| Projeto-espinha | o exercício da 3.5 fecha o módulo: o projeto do aluno (padrão: a loja do aluno) ganha **o esquema, a transação do pedido, os índices e nenhum N+1 na página do produto**; fecha com uma frase de decisão e as consultas por página (1 a 2). Escada completa em `../APLICACOES-DE-REFERENCIA.md` |
| Próximo módulo | 4 · Segurança básica (todo sistema precisa) |
| Status | roteiros v1 de 3.1–3.4 (adaptados com o material do especialista, passo 6) e v0 de 3.5 (2026-12-04); aguardando o primeiro aluno |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [3.1](aula-3.1-onde-mora-o-estado/roteiro.md) | Onde mora o estado | guardado × calculado × temporário; "se sumir agora, o que se perde?"; saldo como reflexo do extrato; a tela lê cópia, a decisão lê a fonte; cópia sobrevive ao original | ~11,5 min | v1 | não produzida |
| [3.2](aula-3.2-banco-relacional-e-sql/roteiro.md) | Banco relacional e SQL | tabelas, chaves, cardinalidade, SQL declarativo; restrições no esquema; identificadores como texto numa forma canônica; dinheiro em centavos ou decimal, nunca ponto flutuante | ~12,2 min | v1 | não produzida |
| [3.3](aula-3.3-transacoes-e-acid/roteiro.md) | Transações e ACID na vida real | commit e rollback; o problema que cada letra resolve; atualização condicional (saldo e transição de estado); onde a transação acaba (fila e gateway ficam fora) | ~11,3 min | v1 | não produzida |
| [3.4](aula-3.4-indices/roteiro.md) | Índices: como o banco acha as coisas rápido | varredura × índice; árvore B; índice composto e ordem das colunas; índice invertido; curinga no começo; medir com EXPLAIN ANALYZE; cada índice é uma escrita a mais | ~13,4 min | v1 | não produzida |
| [3.5](aula-3.5-o-problema-n-mais-1/roteiro.md) | O problema N+1 | reconhecer pelo log de consultas; corrigir com JOIN ou busca em lote, com lista limitada; o mesmo padrão entre app e API | ~11,2 min | v0 | não produzida |

## Termos que o módulo introduz

estado · fonte da verdade · dado calculado · sessão · token · servidor sem estado
(*stateless*) · tabela · chave primária · chave estrangeira · cardinalidade · SQL ·
declarativo · JOIN · esquema · migração · ORM · transação · commit · rollback ·
atomicidade · consistência (em ACID) · isolamento · durabilidade · restrição
(*constraint*) · trava (*lock*) · índice · varredura completa · árvore B · índice único ·
plano de execução · EXPLAIN · EXPLAIN ANALYZE · índice invertido · GIN · `pg_trgm` · custo do plano · ponto flutuante · decimal · centavos em inteiro · escrita dupla · proliferação de cópias derivadas · minimização · problema N+1 · ida e volta (*round trip*) · carregamento
preguiçoso · carregamento antecipado · busca em lote · log de consultas · dado derivado guardado · estado na memória do processo · restrição (`NOT NULL`, `UNIQUE`, `CHECK`, já na 3.2) · forma canônica · atualização condicional · transição de estado · índice composto · criação concorrente de índice · paginação. A definição de
cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: na 3.1, o total do carrinho (calculado) que vira o total do pedido (guardado) é o exemplo central de "fato do passado não se recalcula". Serviço sem estado só é apresentado aqui; o aprofundamento fica na 6.5.
- 2026-12-04: na 3.3, o Pix é simplificado para "as duas contas no mesmo banco", e a aula diz isso em voz alta. Pix entre instituições atravessa sistemas e fica para o módulo 12: 12.7 (escrita dupla e caixa de saída) e 12.8 (Saga: compensar, pivô e reexecutar).
- 2026-12-04: versão precisa ensinada na 3.3 (METODOLOGIA §4): o C de ACID são as regras da aplicação, que o banco ajuda a garantir com restrições; o isolamento padrão de muitos bancos não impede, sozinho, o saque duplo de leitura-e-escrita. O C de CAP fica para a 12.5 (CAP e PACELC); a comparação com BASE, para a 12.6.
- 2026-12-04 (v0): na 3.4, só o índice de árvore B. Busca por "contém" e por erro de digitação é apontada para a peça Busca (índice invertido, aula 8.2).
- 2026-12-04 (v1, passo 6, adaptação com o material do especialista): ⚑ "Da prática" da 3.3 trocado (checkout de um monólito numa transação só + publicar na fila antes do commit: a transação só cobre o banco) e da 3.4 trocado (laboratório com EXPLAIN ANALYZE: LIKE ~5 ms, busca por texto sem índice 139 ms, com GIN 0,3 ms; indexar tudo encarece a escrita). 3.1 ganha o saldo como reflexo do extrato e as cópias que sobrevivem à fonte; 3.2 ganha o dinheiro como tipo de coluna. Versões precisas ensinadas: proliferação de cópias derivadas × minimização (coletar só o necessário); decimal = inteiro + escala, não texto; float64 e int64 com 8 bytes (o ganho do float é velocidade); decimal criado de texto, arredondamento definido, moeda junto, nunca o tipo `money`, dinheiro em JSON como texto ou centavos; varredura cresce em linha reta; só o `%` inicial derruba a árvore B (`pg_trgm` para `%x%`); "custo" do plano é estimativa; cada índice é uma escrita a mais. A 3.4 agora apresenta o índice invertido em 30 s; a peça Busca continua na 8.2. O caso de uma tabela por tipo de operação (vídeo de event sourcing, [10:00–11:01]) não entrou na 3.2: é argumento para event sourcing, não para modelagem relacional básica.
- 2026-12-04: na 3.5, a fonte ensina só o JOIN como correção. A aula ensina as duas correções (JOIN e busca em lote / carregamento antecipado) e a regra geral: o número de consultas não pode crescer com a lista.
- 2026-12-04: exercícios práticos usam SQLite (insight I1-46: nada a instalar) e a IA que o aluno usar; quem não puder rodar tem uma versão no papel.
- 2026-12-04: **projeto-espinha, escada canônica** (revisão de estrutura, B1): a 3.5 ganha o bloco "Exercício: fechamento do módulo no projeto-espinha" (30 a 60 min, fecha com uma frase de decisão e um número). É só exercício: a narração não mudou. A escada completa está em `../APLICACOES-DE-REFERENCIA.md`.
- 2026-12-04: exemplos de casos reais sensíveis removidos; o curso usa exemplos genéricos (decisão do dono).
- 2026-12-05 (revisão de conteúdo e enriquecimento, aplicada por recomendação, dono avalia): **bloco novo "Com a IA" (≈ 30 s) em todas as aulas do módulo**, entre "Da prática" e "Fechamento": o que pedir à IA e os erros típicos que o aluno precisa pegar (estado na memória do processo e decisão lida do cache, 3.1; dinheiro em float, identificador como número e regra só no código, 3.2; ler-conferir-gravar e chamada externa com transação aberta, 3.3; índice sem medir e índice criado travando a tabela, 3.4; acesso escondido em laço e "correção" com cache, 3.5).
- 2026-12-05 (idem): conteúdo novo por aula: 3.1 dado derivado guardado e "a tela lê cópia, a decisão lê a fonte"; 3.2 restrições no esquema e identificadores (CPF, CEP, telefone) como texto numa forma canônica; 3.3 atualização condicional (1 × 0 linhas) para o saldo e para transições de estado (o padrão completo fica na 13.7); 3.4 índice composto e ordem das colunas; 3.5 lista limitada (paginação), contador guardado e N+1 entre app e API. Testes reescritos com cenários. As aulas ficam entre 5,4 e 5,9 min, dentro do teto de ~6 min; nenhuma divisão.

- 2026-12-15 (revisão 2, destrinchar antes de perguntar; skill `escola-conteudo-e-perguntas`, aplicada por recomendação, dono avalia): cada aula ganhou `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos, banco com gabarito comentado e erro típico): 3.1 com 15 perguntas, 3.2 com 16, 3.3 com 15, 3.4 com 16, 3.5 com 15. Todas ganharam "Para aprofundar (leitura, fora do vídeo)": 3.1 A1–A4 (guardar × recalcular e conferência; cache × derivado guardado e validade; como descobrir onde mora um dado; estado no aparelho); 3.2 A1–A2 (SQL por partes no SQLite, com `STRICT`, mensagens de erro e `GROUP BY`; dinheiro: teto de 32 bits em centavos, parcelas, arredondamento, caso do índice de Vancouver); 3.3 A1–A4 (quem pede o rollback; `.changes on`, `FOR UPDATE`, trava × condicional; teto de vazão numa linha quente; caso Flexcoin e C de ACID × C de CAP); 3.4 A1–A4 (ler o plano no SQLite e no PostgreSQL; contas da árvore e da varredura; quando o índice não ajuda; índice de chave estrangeira, índice sem uso, cuidados do `CONCURRENTLY`); 3.5 A1–A4 (ligar o log de consultas; teste que conta consultas; nome da correção em cada ORM; contas do N+1 e da correção). Testes da aula com ponteiros; na 3.5, a pergunta 1 virou leitura de log. Exercícios passaram a apontar para o "como fazer" que pedem (antes, 3.2 pedia `GROUP BY`, 3.3 pedia ver "zero linhas" no SQLite e 3.5 pedia ligar o log e escrever o teste de contagem sem que nenhuma aula ensinasse). Correções de precisão fora da narração: SQLite aceita texto em coluna de número sem `STRICT` (3.2); o rollback não é automático quando um comando falha e o programa segue (3.3); a regra do `text_pattern_ops` vale para qualquer ordenação diferente de C, e a padrão é a do servidor (3.4). Narração sem mudança em todas as aulas; objetivos da GRADE sem mudança.
- 2026-12-15: **"Para aprofundar" virou a seção narrada "Aprofundando"** (decisão do dono: a aula tem o conteúdo inteiro, primeiro o básico e depois o aprofundamento, tudo narrado; sem leitura fora do vídeo e sem teto de 6 min; METODOLOGIA §2 e §3 item 4a). Cada roteiro ganhou a seção "Aprofundando" (TELA + NARRAÇÃO) com as mesmas partes A1, A2… (os ponteiros `→ An` dos bancos continuam valendo); a leitura foi apagada; durações novas na tabela. Nenhuma pergunta mudou; nenhuma mídia produzida (fase de conteúdo).
- 2026-12-15: **ordem da aula Da prática → Aprofundando → Com a IA, e o "Com a IA" vira demonstração** (decisão do dono; METODOLOGIA §3): em cada aula, IA1 (o básico feito com um assistente, o Claude Code como exemplo: o pedido, a resposta e o que conferir) e IA2 (partes do Aprofundando aplicadas com a IA, com os erros típicos que já existiam). Dependências: pontes ajustadas à ordem nova em 3.2 A2 (o tipo da coluna do dinheiro), 3.4 A1 (EXPLAIN) e 3.5 (abertura do Aprofundando: log de consultas e teste que conta), que diziam que o "Da prática" vinha "logo a seguir". Cada banco ganhou 1 pergunta de interpretar a saída da IA. Narração do módulo: 9.881 → 10.413 palavras.

## Peças novas propostas

Nenhuma. Na linha de design v1.4, Cliente e Servidor (API) já estão no registro
(`../LINHA-DE-DESIGN.md` §3); a v1 da 3.3 usa também a peça Fila (já registrada), do lado de
fora da moldura de transação. Padrões de tela usados na v1: P4 e P20 (3.3), P10 (3.4), P6
(3.2, o valor em centavos anotado por partes).

Também aparecem elementos de cena que não são peças recorrentes (não pedem cor própria):
o retângulo "memória", o cartão "sessão", o cartão de extrato e o rastro tracejado de cópias (3.1), as tabelas desenhadas presas à peça
Banco de dados (3.2 a 3.5), a moldura tracejada "transação", as gavetas do banco e o cadeado de trava (3.3), a árvore do
índice e o índice invertido (3.4) e o log de consultas (3.5). Se a árvore do índice voltar em módulos
seguintes (8.3), vale avaliar se ela vira peça.

## Aplicações de referência

| Aula | Exemplo prático | Tipo | Como entra |
|---|---|---|---|
| 3.1 | carrinho do Mercado Livre (banco, sessão, cache) · extrato bancário · mensagem de chat apagada que deixa rastro (notificação, índice de busca, backup) | real · genérico · genérico | só comportamento observável: o carrinho aparece em outro aparelho, o total muda com o preço; o saldo é a soma das linhas |
| 3.2 | pedidos do iFood (cliente, restaurante, itens) · R$ 10,99 → 1099 centavos | real · genérico | a consulta "meus pedidos" é ilustrativa; nada sobre o banco interno do app |
| 3.3 | transferência via Pix · checkout de loja num banco só · cadastro com e-mail de boas-vindas | real · simulado | Pix simplificado para duas contas no mesmo banco; o cadastro mostra a fila fora da transação |
| 3.4 | busca de usuário por @ no Instagram · busca de produto (10 mil linhas) | real · laboratório | o @ é único e o perfil abre rápido; números de escala com "valores de exemplo"; o laboratório mede LIKE × busca por texto sem e com GIN |
| 3.5 | feed de um clone de Instagram (posts, autor, curtidas) | real (clone) | o aluno provoca e corrige o N+1 no exercício |
