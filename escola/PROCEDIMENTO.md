# Procedimento — como montar um curso da escola

> v0, 2026-12-04, aprendido no piloto (System Design). Cada passo diz o que sai dele e
> quem aprova. Quando este procedimento rodar no segundo curso, ele vira uma skill
> (`.claude/skills/`), como manda a regra de procedimento repetido.

| # | Passo | O que sai | Quem aprova | Onde o piloto está |
|---|---|---|---|---|
| 1 | **Contexto e fontes.** O dono diz o objetivo, o público e as fontes (livros, cursos, vídeos), e com que IA as aulas vão mostrar o trabalho (o método vale para qualquer IA, `METODOLOGIA.md` §0). Fontes protegidas vão para fora do git. | `SOURCES.md` com cada fonte e onde está guardada | dono | `system-design/00-sources/SOURCES.md` |
| 2 | **Extração.** Primeiro todo o material do especialista (aulas, canal, palestras: transcrições + cadernos visuais), depois os livros, só para o que faltar. Cada fonte vira uma síntese nossa, por capítulo ou aula. Conselhos práticos viram um banco de insights numerado. | arquivos de conhecimento + banco de insights | — | `system-design/01-knowledge/` |
| 2b | **Mapa de necessidades → aprender com o especialista → reavaliar.** Primeiro o mapa do que o curso precisa (aula por aula: conceito, prática, visual, exemplo). Depois todo o material do especialista é absorvido. Então o mapa **e as decisões já tomadas** (grade, exemplos, ferramentas, arquitetura) são reavaliados: onde o especialista mostra uma arquitetura, ferramenta ou abordagem melhor, a nossa muda. Só depois se planeja e se constrói o resto. | `MAPA-DE-NECESSIDADES.md` (v1 antes, v2 depois do especialista) + lista de decisões revistas | dono | `cursos/system-design/MAPA-DE-NECESSIDADES.md` |
| 3 | **Grade.** Níveis, módulos e aulas, cada aula com objetivo e fontes; lacunas das fontes listadas. | `cursos/<curso>/GRADE.md` | dono | `cursos/system-design/GRADE.md` |
| 4 | **Aplicações de referência.** Para cada aula da grade, 1 ou mais apps reais que reflitam o conteúdo; sem app, uma solução simulada pequena e verossímil. Só o mapa: nada de estudar o app por dentro ou copiá-lo ainda (`METODOLOGIA.md` §7). | `cursos/<curso>/APLICACOES-DE-REFERENCIA.md` | dono | `cursos/system-design/APLICACOES-DE-REFERENCIA.md` |
| 5 | **Aulas-piloto.** As primeiras 3 a 5 aulas no formato da `METODOLOGIA.md` §3, com ficha técnica (incluindo a aplicação de referência) e diário do aluno. Elas definem a forma do curso. | `modulo-N/README.md` + `aula-*/roteiro.md` + `diario-do-aluno.md` | dono | `cursos/system-design/modulo-0/` |
| 6 | **Revisão do dono.** Os roteiros vão para um documento comentável; cada comentário volta para o repositório e é respondido na conversa. | roteiros revisados | dono | documento de revisão do Módulo 0 |
| 7 | **Produção-piloto de uma aula.** Narração sintética + animação por bloco TELA + edição no perfil `curso`. Desta aula nasce a **linha de design do curso** (`cursos/<curso>/LINHA-DE-DESIGN.md` + JSON); da segunda aula em diante, todas são produzidas pelo padrão de `PRODUCAO.md`. | vídeo limpo + vídeo legendado + legendas + capítulos + pontos de pausa + relatório | dono ouve e aprova | aula 0.1, v2 |
| 8 | **Mockups das telas interativas.** Das aulas-piloto, com as checagens nos pontos de pausa. | mockups clicáveis | dono | pendente |
| 9 | **Replicar.** As demais aulas seguem a forma validada; cada lição aprendida volta para `METODOLOGIA.md`. | o curso completo | dono, por módulo | pendente |
| 10 | **Produto.** A escola vira produto da plataforma quando o piloto estiver validado. | produto | dono | pendente |

## O que já aprendemos no piloto

- Escrever 5 aulas antes de produzir qualquer uma: a forma se define comparando aulas,
  não olhando uma só.
- Duração: o roteiro estima mal; a duração real sai da narração gerada mais as pausas
  (aula 0.1: ~5,5 min de roteiro, 5:59 produzida).
- Uma voz clonada de cliente não pode narrar curso da escola sem um termo que cubra esse
  uso (o termo da Mônica proíbe narrar conteúdo da própria NoctusAI).
- Edição de aula não é edição de reel: o perfil `curso` (ritmo dinâmico com pausas aparadas, −16 LUFS,
  legenda fechada) é diferente do perfil de rede social.
- Exemplo real em cada conteúdo: o mapa de aplicações de referência entra logo depois da
  grade, antes de escrever aulas, para que todo exemplo dos roteiros já aponte para um app
  que o aluno conhece ou para uma situação simulada verossímil.
