---
name: escola-conteudo-e-perguntas
description: Use to write or review a school lesson's content and questions — "escrever a aula", "revisar a aula", "criar as perguntas", "banco de perguntas", "destrinchar o assunto". Map first, then ask.
version: 0.4.0
---

> **Scope + triggers:** Use whenever a lesson of any school course is written or revised, and before ANY question, exercise, quiz or exam item is created — "escreve a aula M<n>", "revisa os módulos", "cria as perguntas", "monta o banco de perguntas", "aprofunda o conteúdo", "destrincha o assunto". Codified 2026-12-15 at the owner's request, after the M7/M8 revisions of the investments course showed that mapping the subject first changes most of the lesson. Output in pt-BR. Video production of a finished lesson is the separate skill `escola-producao-aula`.

# escola-conteudo-e-perguntas — destrinchar antes de perguntar

**Pergunta boa nasce de assunto bem destrinchado.** Escrever as perguntas direto do texto da aula produz perguntas rasas e cobra o que não foi ensinado. A ordem é sempre esta: **mapa do assunto → conteúdo que cobre o mapa → objetivos → banco de perguntas → conferência nos dois sentidos.** Regras de fundo: `escola/METODOLOGIA.md` (§2 "só se cobra o que foi ensinado", §3 formato da aula).

## Workflow

1. **Junte as fontes.** Leia:
   - a linha da aula no mapa do curso (investimentos: `project-history/plans/escola-investimentos/08-trilha-do-curso.md`, colunas "sai sabendo", "Exercício", "Checagem" e "Cobre"; System Design: a linha da aula em `escola/cursos/system-design/GRADE.md`, a ficha do módulo `modulo-N/README.md`, `MAPA-DE-NECESSIDADES.md` e a ficha técnica do roteiro);
   - os documentos técnicos do tema;
   - a ementa oficial que a aula cobre (ex.: itens da ANBIMA CPA/C-Pro I);
   - as aulas vizinhas (pré-requisitos e próxima aula).

   Fato novo só com fonte e data (skill `noc-research`); sem fonte, marque como não verificado.
2. **Destrinche o assunto: o mapa.** Para o tema da aula, liste tudo o que o aluno precisa para dominá-lo, em sete camadas:
   - **conceitos**: o que é, com as palavras do aluno;
   - **números e fórmulas**: a conta, com unidade e exemplo;
   - **procedimentos**: o *como fazer*, ou seja, onde achar o dado, qual documento abrir e qual campo ler;
   - **julgamento**: quando a regra vale, quando não vale, exceções e nuances (ex.: cíclico × estrutural);
   - **crenças erradas**: o que o iniciante acredita e está errado, cada uma com o caso que a refuta;
   - **casos reais**: dado datado e com fonte, que mostra o conceito funcionando;
   - **ligações**: de qual aula vem, para qual vai e com qual conceito se confunde.

   Compare o mapa com a ementa oficial e com a linha do curso. **O que faltar no mapa é lacuna da aula.**
3. **Escreva ou complete o conteúdo** até cada item do mapa ter uma seção que o ensine. Siga o formato da escola (pergunta de abertura → conceito → exemplo real → o que se abre mão → crença errada atacada de frente). Um conceito por vez, linguagem de quem começa do zero, termo técnico explicado na hora. Item de outra aula ainda não escrita: explique na hora, numa revisão curta, e diga que a aula própria aprofunda.

   **Básico, depois aprofundando, tudo dentro da aula (decisão do dono, 2026-12-15).** Não há teto de tempo nem leitura complementar separada. O básico vai nas seções de conceito e exemplo; o resto do mapa (contas, como fazer, exceções, casos) vai na seção **"Aprofundando"** do roteiro (depois de "Da prática"; o "Com a IA" vem por último e demonstra o básico e depois o aprofundado com a IA, partes IA1 e IA2 — METODOLOGIA §3), narrada (NARRAÇÃO + TELA) como as outras, em partes rotuladas **A1, A2…** para os ponteiros. Aula longa ganha capítulos e checagens, não cortes. Dois conceitos viram duas aulas.
4. **Escreva os objetivos:** "ao final, o aluno consegue…", com verbos de níveis diferentes: explicar, calcular, encontrar, diferenciar, decidir, criticar. Cada objetivo aponta para itens do mapa.
5. **Monte o banco de perguntas.** Pelo menos uma pergunta por objetivo, variando o **tipo**:

   | Tipo | Exemplo de forma |
   |---|---|
   | **explicar** | "Explique com suas palavras por que…" |
   | **calcular** | conta com **dado novo**, nunca o mesmo número do exemplo |
   | **achar** | "Em que documento e em que campo você encontra…" |
   | **diferenciar** | "Qual a diferença entre X e Y? Dê um exemplo de cada" |
   | **decidir** | cenário: "você tem… acontece… o que faz e por quê?" |
   | **refutar** | "Um amigo diz '…'. Responda com um caso real" |
   | **interpretar** | tabela ou gráfico real: "o que estes números dizem?" |

   Cada pergunta leva: **objetivo**, **tipo**, **ponteiro** (`→ §n` ou `→ M<k> §n`), **gabarito comentado** e **erro típico** (a resposta errada mais provável e por que ela é errada). Distratores de múltipla escolha vêm das crenças erradas do mapa.
6. **Escolha o que vai para o aluno:**
   - **teste da aula:** 3 perguntas opcionais no fim, de preferência de decidir ou interpretar;
   - **exercício:** um, aplicado a dado real;
   - **checagem:** pontos de pausa no meio da aula.

   O resto fica no banco para quiz, revisão espaçada e prova.
7. **Confira nos dois sentidos:**
   - toda pergunta aponta uma seção que existe e de fato ensina **aquilo** (o como fazer incluído);
   - todo objetivo tem pergunta;
   - todo item do mapa tem seção.

   Releia cada pergunta como um aluno que só leu a aula: ele consegue responder? Se não, o conteúdo volta ao passo 3.
8. **Registre na aula:** seções "Mapa do assunto", "Objetivos" e "Banco de perguntas" (com gabarito), e uma linha "Revisão" com a data e o que mudou.
   - **caderno escrito** (investimentos): no próprio arquivo da aula;
   - **curso em vídeo** (System Design): num arquivo `banco-de-perguntas.md` ao lado do `roteiro.md`; no roteiro, o teste da aula ganha o ponteiro de cada pergunta e a ficha técnica registra a mudança na linha "Mudanças".

   Ponteiros: `→ §3` (seção do roteiro ou do caderno), `→ A2` (parte da seção "Aprofundando"), `→ aula 3.2 §4` ou `→ M6 §3` (outra aula).

## Guardrails

- **Nada é cobrado sem ser ensinado** antes, nesta aula ou em aula anterior já escrita.
- Pergunta de memória pura ("qual a alíquota?") é exceção. Prefira aplicar e decidir.
- Número de exemplo e número de pergunta são **diferentes**: o aluno deve saber fazer, não lembrar.
- Caso real é caso de estudo, nunca recomendação (linha regulatória do curso).
- Dado pessoal do dono nunca entra na aula.

## Depth
`escola/METODOLOGIA.md` · exemplo aplicado: `project-history/investimentos/caderno/M7-metricas-de-fii.md` · produção em vídeo: skill `escola-producao-aula`.
