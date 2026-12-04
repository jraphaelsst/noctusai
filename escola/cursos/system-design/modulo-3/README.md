# Módulo 3 — Dados: o básico que ninguém pode pular

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 1 · Fundamentos |
| Objetivo do módulo | Ao final, o aluno sabe onde cada dado de um app mora (guardado, calculado, temporário), modela dados em tabelas e relações, explica o que uma transação garante letra por letra de ACID, decide onde um índice vale o custo e reconhece e corrige o problema N+1. |
| Pré-requisito | Módulo 0 · Módulo 1 (aulas 1.4 cliente e servidor e 1.7 latência) · Módulo 2 (a API como fronteira) |
| Aulas | 5 |
| Duração total de narração | ≈ 19,6 min de roteiro (soma das fichas, ≈ 3.430 palavras a ~175 palavras/min), mais as pausas de interação |
| Aplicações de referência | carrinho do Mercado Livre · pedidos do iFood · Pix · busca por @ no Instagram · feed de um clone de Instagram — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | DDIA cap. 1, 2, 3 e 7 (S1) · Mapa do Arquiteto (S3: L03, L04 e insights I1-23, I1-24, I1-26, I1-28, I1-46, I1-47, I1-48, I1-52, I1-53, I1-78, I1-79) · documentação do PostgreSQL e do SQLite (índices automáticos, `EXPLAIN`, `PRAGMA foreign_keys`) · conhecimento de livro-texto |
| Fio condutor | a peça Banco de dados vista por dentro: onde o dado mora (3.1), como ele se organiza (3.2), como ele muda com segurança (3.3), como ele é achado rápido (3.4) e como a aplicação conversa com ele sem desperdício (3.5) |
| Próximo módulo | 4 · Segurança básica (todo sistema precisa) |
| Status | roteiros v0 das 5 aulas prontos (2026-12-04); aguardando o primeiro aluno |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [3.1](aula-3.1-onde-mora-o-estado/roteiro.md) | Onde mora o estado | guardado × calculado × temporário; "se sumir agora, o que se perde?" | ~4,1 min | v0 | não produzida |
| [3.2](aula-3.2-banco-relacional-e-sql/roteiro.md) | Banco relacional e SQL | tabelas, chaves, cardinalidade, SQL declarativo; quando tabelas são a escolha certa | ~4,0 min | v0 | não produzida |
| [3.3](aula-3.3-transacoes-e-acid/roteiro.md) | Transações e ACID na vida real | commit e rollback; o problema que cada letra resolve | ~3,8 min | v0 | não produzida |
| [3.4](aula-3.4-indices/roteiro.md) | Índices: como o banco acha as coisas rápido | varredura × índice; árvore B; leitura rápida em troca de escrita e espaço | ~3,8 min | v0 | não produzida |
| [3.5](aula-3.5-o-problema-n-mais-1/roteiro.md) | O problema N+1 | reconhecer pelo log de consultas; corrigir com JOIN ou busca em lote | ~3,9 min | v0 | não produzida |

## Termos que o módulo introduz

estado · fonte da verdade · dado calculado · sessão · token · servidor sem estado
(*stateless*) · tabela · chave primária · chave estrangeira · cardinalidade · SQL ·
declarativo · JOIN · esquema · migração · ORM · transação · commit · rollback ·
atomicidade · consistência (em ACID) · isolamento · durabilidade · restrição
(*constraint*) · trava (*lock*) · índice · varredura completa · árvore B · índice único ·
plano de execução · EXPLAIN · problema N+1 · ida e volta (*round trip*) · carregamento
preguiçoso · carregamento antecipado · busca em lote · log de consultas. A definição de
cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: na 3.1, o total do carrinho (calculado) que vira o total do pedido (guardado) é o exemplo central de "fato do passado não se recalcula". Serviço sem estado só é apresentado aqui; o aprofundamento fica na 6.5.
- 2026-12-04: na 3.3, o Pix é simplificado para "as duas contas no mesmo banco", e a aula diz isso em voz alta. Pix entre instituições atravessa sistemas e fica para a 12.8 (transações distribuídas e saga).
- 2026-12-04: versão precisa ensinada na 3.3 (METODOLOGIA §4): o C de ACID são as regras da aplicação, que o banco ajuda a garantir com restrições; o isolamento padrão de muitos bancos não impede, sozinho, o saque duplo de leitura-e-escrita. O C de CAP fica para a 12.6.
- 2026-12-04: na 3.4, só o índice de árvore B. Busca por "contém" e por erro de digitação é apontada para a peça Busca (índice invertido, aula 8.2).
- 2026-12-04: na 3.5, a fonte ensina só o JOIN como correção. A aula ensina as duas correções (JOIN e busca em lote / carregamento antecipado) e a regra geral: o número de consultas não pode crescer com a lista.
- 2026-12-04: exercícios práticos usam SQLite (insight I1-46: nada a instalar) e a IA que o aluno usar; quem não puder rodar tem uma versão no papel.

## Peças novas propostas

Nenhuma cor foi inventada. As peças abaixo aparecem nas TELAs com estes nomes, iguais aos
já usados nos roteiros do módulo 4; precisam entrar no registro da
`../LINHA-DE-DESIGN.md` §3 (ícone e cor) antes da produção.

| Peça proposta | Onde aparece no módulo | Observação |
|---|---|---|
| Cliente | 3.1 (celular e notebook), 3.5 (tela de feed) | o mesmo conceito com duas formas de aparelho; o ícone pode ser único e o aparelho, um detalhe |
| Servidor (API) | 3.1, 3.3, 3.5 | na 3.3 aparece também como o serviço externo "gateway de pagamento"; avaliar se serviço de terceiros merece uma variação visual |

Também aparecem elementos de cena que não são peças recorrentes (não pedem cor própria):
o retângulo "memória" e o cartão "sessão" (3.1), as tabelas desenhadas presas à peça
Banco de dados (3.2 a 3.5), a caixa "transação" e o cadeado de trava (3.3), a árvore do
índice (3.4) e o log de consultas (3.5). Se a árvore do índice voltar em módulos
seguintes (8.3), vale avaliar se ela vira peça.

## Aplicações de referência

| Aula | Exemplo prático | Tipo | Como entra |
|---|---|---|---|
| 3.1 | carrinho do Mercado Livre (banco, sessão, cache) | real | só comportamento observável: o carrinho aparece em outro aparelho, o total muda com o preço |
| 3.2 | pedidos do iFood (cliente, restaurante, itens) | real | a consulta "meus pedidos" é ilustrativa; nada sobre o banco interno do app |
| 3.3 | transferência via Pix | real | simplificada para duas contas no mesmo banco |
| 3.4 | busca de usuário por @ no Instagram | real | o @ é único e o perfil abre rápido; números de escala com "valores de exemplo" |
| 3.5 | feed de um clone de Instagram (posts, autor, curtidas) | real (clone) | o aluno provoca e corrige o N+1 no exercício |
