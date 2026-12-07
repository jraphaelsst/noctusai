# Estudo técnico de arquitetura: índice

Biblioteca de estudo em 34 capítulos: do computador por dentro até o desenho de sistemas distribuídos. Serve ao estudo próprio e é a base técnica da versão 1.1 do curso `escola/cursos/system-design/`. **A versão 1 do curso não muda.** Só depois de prontos os capítulos, o conteúdo segue para os agentes.

## Capítulos

Estado: `planejado` → `rascunho` → `revisado`.

| Nº | Capítulo | Estado |
|---|---|---|
| | **Parte 1: Fundamentos** | |
| 01 | Computador por dentro: CPU, memória, armazenamento | planejado |
| 02 | Sistema operacional: processos, threads, E/S, Linux | planejado |
| 03 | Linguagens e execução: compilada, interpretada, JIT, tipos, paradigmas | planejado |
| 04 | Algoritmos e estruturas que sustentam sistemas: hash, B-tree, LSM, filtro de Bloom | planejado |
| 05 | Git e colaboração | planejado |
| | **Parte 2: Rede e web** | |
| 06 | Redes: IP, TCP, UDP, DNS, TLS | planejado |
| 07 | HTTP 1.1 a 3, navegador e servidores web | planejado |
| 08 | APIs: REST, gRPC, GraphQL, webhooks, tempo real | planejado |
| 09 | Segurança web e identidade | planejado |
| 10 | Frameworks web: CGI, MVC, SPA, SSR, ORM | planejado |
| | **Parte 3: Dados** | |
| 11 | Modelo relacional e SQL | planejado |
| 12 | Índices, planos e otimização no Postgres | planejado |
| 13 | Transações, isolamento e concorrência | planejado (piloto) |
| 14 | NoSQL e como escolher um banco | planejado |
| 15 | Cache e CDN | planejado |
| 16 | Replicação, particionamento e sharding | planejado |
| | **Parte 4: Código** | |
| 17 | Clean Code, SOLID, Object Calisthenics, DRY, KISS, YAGNI | planejado |
| 18 | Padrões de projeto | planejado |
| 19 | Testes automatizados | planejado |
| 20 | Refatoração e código legado | planejado |
| | **Parte 5: Arquitetura de software** | |
| 21 | Níveis, requisitos, ADR, C4, papéis | planejado |
| 22 | DDD estratégico e tático, EventStorming | planejado |
| 23 | Camadas, Hexagonal, Clean, Onion | planejado |
| 24 | Do monólito ao modular e aos microsserviços | planejado (piloto) |
| 25 | Eventos: filas, logs, EDA, CQRS, event sourcing, saga, outbox | planejado |
| | **Parte 6: Solução e escala** | |
| 26 | Capacidade e desempenho | planejado |
| 27 | Escala: balanceamento, elasticidade, antipadrões | planejado |
| 28 | Sistemas distribuídos: consistência, CAP, consenso, idempotência | planejado |
| 29 | Disponibilidade, resiliência, observabilidade, caos | planejado |
| 30 | Containers: Docker e Kubernetes | planejado |
| 31 | CI/CD e deploy | planejado |
| 32 | Cloud, serverless e custo | planejado |
| 33 | Segurança de infraestrutura | planejado |
| 34 | Prática de system design: casos completos | planejado |

Arquivo de cada capítulo: `NN-nome-curto.md`. Código executável: `codigo/NN/`.

## Estrutura de um capítulo

Cerca de 6 mil palavras, nesta ordem:

1. **O problema em uma frase**
2. **História e evolução:** linha do tempo; o que doía antes, o que cada passo resolveu e o que criou de novo
3. **Como funciona por dentro:** o mecanismo, não só a definição
4. **Código:** Python e SQL que rodam, com a saída real
5. **Arquitetura:** diagramas mermaid
6. **Tecnologias e frameworks comparados**
7. **Otimização e números**
8. **O que dá errado:** falhas reais, sintoma, causa, correção
9. **Quando usar e quando não usar**
10. **Na NoctusAI:** onde aparece no nosso código, com caminho do arquivo
11. **Laboratório:** prática guiada, com resultado esperado
12. **Autoavaliação:** perguntas com respostas comentadas
13. **Ligação com o curso:** aulas da versão 1 que este capítulo aprofunda
14. **Fontes**

## Régua de qualidade

- **Código foi executado.** Trecho que não rodou leva a marca `não executado`. Número medido traz máquina e versão; número de terceiros traz a fonte.
- **Fato datado ou numérico tem fonte aberta e lida:** documentação oficial, artigo original, livro. Sem confirmação, o texto diz isso ou sai.
- **Todo termo novo é explicado na primeira vez.** O leitor programa, mas pode nunca ter visto o assunto.
- **Toda escolha mostra o custo.** Nada é "melhor" sem dizer para quê.
- **Texto próprio, fontes públicas.** O repositório é público: nada copiado de material pago ou privado.
