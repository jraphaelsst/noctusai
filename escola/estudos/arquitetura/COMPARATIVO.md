# Comparativo: V1 e V2

A coluna V1 foi medida em 2026-12-07 no commit `aea01f569`. A V2 é medida do mesmo jeito quando existir; até lá fica `a medir`.

"V1" aqui é o curso que existe hoje. A `GRADE.md` dele usa numeração própria e se chama v2.2.

## Curso: quantitativo

| Medida | V1 | V2 |
|---|---:|---:|
| Aulas com roteiro | 105 | a medir |
| Palavras nos roteiros | 273.632 | a medir |
| Blocos de código nos roteiros | 7 | a medir |
| Diagramas mermaid nos roteiros | 0 | a medir |
| Aulas com pelo menos um link de fonte | 3 | a medir |
| Afirmações conferidas por revisor (amostra) | não medido | a medir |

Método: arquivos `roteiro.md`; palavras separadas por espaço, com as marcações de tela incluídas; blocos delimitados por três crases. Falta de link não quer dizer que a aula esteja errada: quer dizer que o leitor não consegue conferir por ali.

## Curso: qualitativo

Mesma amostra de aulas nas duas versões, avaliada às cegas, nota de 0 a 4 por critério: explica o mecanismo por dentro; conta por que a tecnologia surgiu; tem código que roda; mostra o custo de cada escolha; ensina a decidir; permite conferir as fontes; dá para entender na primeira leitura.

## Agentes

Três momentos: **antes** (sem o material de estudo), **V1** (o que já foi acrescentado) e **V2** (depois dos capítulos).

| Medida | V1: no `dev` | V1: na fila | V2 |
|---|---:|---:|---:|
| Agentes com acréscimos | 15 | 5 (os mesmos) | a medir |
| Linhas acrescentadas nos arquivos dos agentes | 57 | 11 | a medir |
| Linhas acrescentadas na base de conhecimento | 1.239 | 362 | a medir |

Método: `git show --numstat`, linhas acrescentadas, sem o `INDEX.md`, nos commits a4d21e24f, 3bda7154a, 4c36a1a26, 26c68c5f5, ee6d38403, 67872ee35, eabbc61e2 e 31a7e4000 (no `dev`) e 6368e3048 (na fila).

A qualidade se mede com os mesmos problemas resolvidos por cada versão e notas às cegas.
