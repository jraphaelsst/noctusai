# escola/ — a escola digital da NoctusAI

> **Status:** pasta de trabalho, ainda não é um produto (decisão do dono, 2026-12-04).
> Vira produto quando o piloto estiver validado.

## O que é

Uma escola digital de cursos **interativos**: telas que conversam com o aluno, não vídeos
estáticos iguais aos de todo mundo. O primeiro curso é **System Design do zero ao
profissional** (`cursos/system-design/`). Ele é o **piloto**: serve para aprender a
estrutura e o procedimento de criar um curso, para depois replicar em N cursos.

**A escola ensina soluções digitais assistidas por IA** (decisão do dono, 2026-12-04).
Tudo o que se faz lá dentro usa IA: o aluno aprende construindo com um assistente de IA
ao lado, e a própria escola é produzida com IA (roteiro, narração, animação, tutor). O
método é **agnóstico de motor**: as aulas mostram uma ferramenta (no piloto, Claude Code),
mas o aluno escolhe a IA que quiser e consegue acompanhar com qualquer uma.

## Organização

| Arquivo / pasta | O que tem |
|---|---|
| [`METODOLOGIA.md`](METODOLOGIA.md) | O método que vale para **todo** curso: formato interativo, formato da aula, teste opcional, documentação técnica, produção e edição. |
| [`PRODUCAO.md`](PRODUCAO.md) | Como produzir uma aula (em lote ou sozinha) e como editá-la depois, sempre na linha de design do curso. |
| [`PROCEDIMENTO.md`](PROCEDIMENTO.md) | O passo a passo para montar um curso, das fontes até a aula produzida, aprendido no piloto. |
| [`pesquisa/`](pesquisa/) | Pesquisas da escola como negócio e produto: modelo de negócio, produto e experiência do aluno, o que a plataforma já tem para reusar. |
| `cursos/<curso>/` | Um curso: `GRADE.md` (a grade e as decisões do curso), `APLICACOES-DE-REFERENCIA.md` (qual app real ilustra cada conteúdo), `modulo-N/` (ficha do módulo + uma pasta por aula com `roteiro.md` e `diario-do-aluno.md`). |

## Regras

- **O método é separado do conteúdo.** O que serve para qualquer curso vai para
  `METODOLOGIA.md`; o que é de um curso só fica na `GRADE.md` dele.
- **O piloto ensina o método.** Toda decisão do dono tomada no piloto que vale para
  outros cursos entra em `METODOLOGIA.md` no mesmo commit, marcada com a data.
- **Fontes protegidas nunca entram no git.** O repositório é público. Material de
  terceiros fica fora do git (`_private-studies/`); aqui só entra síntese nossa.
- **Mídia fora do git.** Áudio e vídeo produzidos ficam em
  `_private-studies/<curso>/producao/`; a ficha da aula registra a versão e as medições.
