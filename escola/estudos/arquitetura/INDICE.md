# Estudo técnico de arquitetura: índice

Biblioteca de estudo em 44 capítulos: do computador por dentro até o desenho, a operação e o custo de sistemas distribuídos. Serve ao estudo próprio e é a base técnica da versão 1.1 do curso `escola/cursos/system-design/`. **A versão 1 do curso não muda.** Só depois de prontos os capítulos, o conteúdo segue para os agentes.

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
| 13 | Transações, isolamento e concorrência | revisado (piloto) |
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
| 24 | Do monólito ao modular e aos microsserviços | revisado (piloto) |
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
| | **Parte 7: Decisão, processo e áreas complementares** | |
| 35 | Escolher linguagem e stack | planejado |
| 36 | Frontend por dentro: renderização, estado, desempenho, acessibilidade | planejado |
| 37 | Aplicativos móveis e de desktop | planejado |
| 38 | Engenharia de dados: lote, fluxo, warehouse, análise | planejado |
| 39 | Sistemas com IA: LLM, RAG, agentes, avaliação | planejado |
| 40 | SaaS para várias empresas: isolamento, cobrança, limites | planejado |
| 41 | Servidores e infraestrutura como código: escolher, dimensionar, operar | planejado |
| 42 | Processo de engenharia: requisitos, planejamento, estimativa, revisão | planejado |
| 43 | Qualidade, economia de software e prática profissional | planejado |
| 44 | Matemática aplicada: probabilidade, estatística, filas | planejado |

A Parte 7 fecha lacunas em relação às 18 áreas de conhecimento do SWEBOK V4, o guia de engenharia de software da IEEE ([lista consultada em 2026-12-07](https://en.wikipedia.org/wiki/Software_Engineering_Body_of_Knowledge); fonte secundária, porque a página da IEEE recusou o acesso), e acrescenta o que as nossas plataformas usam.

Arquivo de cada capítulo: `NN-nome-curto.md`. Código executável: `codigo/NN/`.

## Estrutura de um capítulo

Cerca de 8 mil palavras, sem contar as fontes, nesta ordem:

1. **O problema em uma frase**
2. **História e evolução:** linha do tempo; o que doía antes, o que cada passo resolveu e o que criou de novo
3. **Como funciona por dentro:** o mecanismo, não só a definição
4. **Código:** Python e SQL que rodam, com a saída real
5. **Arquitetura:** diagramas mermaid
6. **Tecnologias e frameworks comparados**
7. **Otimização e números**
8. **O que dá errado:** falhas reais, sintoma, causa, correção
9. **Como decidir:** as opções; o que cada uma ganha e perde (confiabilidade dos dados, desempenho, custo, conhecimento da equipe, operação); qual prioridade muda a resposta; o que perguntar quando a IA propõe uma delas
10. **Na NoctusAI:** onde aparece no nosso código, com caminho do arquivo
11. **Laboratório:** prática guiada, com resultado esperado
12. **Autoavaliação:** perguntas com respostas comentadas
13. **Ligação com o curso:** aulas da versão 1 que este capítulo aprofunda
14. **Fontes**

## Régua de qualidade

- **Código foi executado.** Trecho que não rodou leva a marca `não executado`. Número medido traz máquina e versão; número de terceiros traz a fonte.
- **Nada de palpite.** Toda afirmação técnica se apoia em fonte aberta e lida (documentação oficial, artigo original, livro, blog técnico confiável) ou em experimento executado, com referência numerada `[n]` ao lado. Se as fontes discordam, as duas aparecem. O que não se confirma sai, ou é declarado como não confirmado.
- **O teste prova o que o texto diz.** O conserto é testado contra a mesma falha que mostrou o problema; o script para quando a checagem falha.
- **Opinião leva nome.** Preferência nossa vem marcada como "nossa leitura"; um caso de uma empresa não vira regra geral.
- **A decisão tem um caso completo:** a IA propõe, o leitor questiona, pede evidência que ele mesmo confere e, se quiser, muda a escolha.
- **Falha nossa ainda aberta não entra no texto público.**
- **Outra pessoa confere.** Antes de `revisado`, um revisor que não escreveu o capítulo abre as fontes e roda o código.
- **Todo termo novo é explicado na primeira vez.** O leitor programa, mas pode nunca ter visto o assunto.
- **Toda escolha mostra o custo.** Nada é "melhor" sem dizer para quê.
- **Texto próprio, fontes públicas.** O repositório é público: nada copiado de material pago ou privado.
