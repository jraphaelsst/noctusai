# Escola digital — pesquisa de produto e experiência

> Pesquisa web, 2026-12-04. Objetivo: desenhar uma escola digital **fácil de usar e fácil de operar**
> para a NoctusAI (operação própria, sem white-label). Curso 1: "System Design do zero ao profissional"
> (pt-BR, ~100 aulas de 5–6 min, telas interativas com narração, checkpoints, tutor de IA).
>
> **Níveis das fontes:** **T1** = revisado por pares / norma (W3C, lei). **T2** = pesquisa aplicada séria
> (NN/g, relatórios de universidade, dados de experimento publicados pela própria empresa com método
> descrito). **T3** = material de produto ou marketing (blog da empresa, números que ela mesma reporta, sem
> método). Marcação **[incerto]** = evidência fraca, mista ou que não consegui confirmar no original.
>
> **Correções de 2026-12-05** (dossiê do professor, `professor/README.md` §5; as seções citadas estão em `professor/`):
> 1. **GPT Tutor (Bastani 2025): sem dano E sem ganho.** Com as proteções, o dano no exame sumiu, mas o efeito na
>    prova sem IA foi −0,004 (nenhum ganho), e os alunos superestimaram o que aprenderam (01 #28). Vale para §0 item 2,
>    §1.4 proteção 2 e a tabela da §2.
> 2. **Kestin 2025 ("mais que o dobro")** é pós-teste imediato de um par de aulas, sem medida de retenção, e o tutor
>    tinha as soluções passo a passo no prompt (01 #31).
> 3. **Os 6 min de Guo 2014** são tempo mediano assistido, um indicador de engajamento, não um limite de
>    aprendizagem (03 #1–#3).
> 4. **O "quiz de módulo" intercalado (§1.7)** serve para temas que precisam ser distinguidos, não para glossário ou
>    vocabulário (intercalar inverteu para listas de palavras, g = −0,39) (02 #7).
> 5. **"Socrático por padrão"** é escolha de design, não método com evidência própria (01 #17, #20).
> 6. **"Interatividade antes da explicação"** é a questão contestada da falha produtiva, não padrão assentado
>    (01 #4, 05 #1–#3).

---

## 0 · As 10 recomendações principais

1. **Teste curto dentro da aula, não só no fim.** Checkpoints de 1 a 2 perguntas a cada ~2 min de vídeo.
   Num experimento, perguntas intercaladas na aula reduziram a divagação mental de ~40% para 19% e
   elevaram o teste final de 68% para 90% (Szpunar 2013, T1, amostra pequena). O formato de aula de 5–6
   min já bate com o "corte" de engajamento medido no edX (Guo 2014, T1).
2. **O tutor de IA fica preso à aula e é socrático por padrão.** Ele recebe o roteiro, o glossário e a
   resposta esperada, e dá pistas em vez de respostas. Um tutor sem esses limites piorou a prova em 17%;
   com os limites, não houve dano (Bastani 2025, PNAS, T1). Um tutor desenhado assim chegou a dobrar o
   ganho de aprendizagem (Kestin 2025, T1, uma disciplina só).
3. **O tutor fica dentro da tela, não numa aba de chat.** A própria Khan Academy admite que o Khanmigo
   como "chat ao lado" mudou pouco a aprendizagem e passou a embuti-lo no exercício, com convite
   proativo (T3).
4. **Revisão espaçada das ideias-chave de cada aula** ("Revisar hoje", 3 a 5 cartões). Testar e espaçar
   são as duas técnicas de "alta utilidade" (Dunlosky 2013, T1). Testar ganha de reler na retenção de
   uma semana (Roediger & Karpicke 2006, T1).
5. **Plano de estudo na entrada, com intenção de implementação** ("quando, onde, quanto") e exportação
   para a agenda (.ics / Google Calendar). A meta-análise de planos "se-então" mostra d = 0,65 (T1). O
   *prompt* de planejamento num MOOC subiu a conclusão em 29% (T1). **Porém**, em escala (250 cursos), o
   efeito caiu uma ordem de grandeza (PNAS 2020, T1): o plano ajuda, mas não basta sozinho.
6. **Anotação com carimbo de tempo, ligada ao momento da aula**, mais um destaque na transcrição e
   exportação em Markdown. Os alunos com checkpoints anotaram 2,6 a 3 vezes mais (Szpunar, T1).
   Atenção: grifar sozinho tem baixa utilidade (Dunlosky, T1), então a nota deve virar cartão de revisão.
7. **Sequência ("streak") gentil**: basta 1 aula para manter, há "congelamento" e a meta diária fica
   separada da sequência. Na Duolingo, separar meta e sequência deu +3,3% de retenção no dia 14. Metas
   "intensas" atrapalharam a criação do hábito (T2/T3).
8. **Ritmo com prazos suaves e opção de "reprogramar"**, em vez de prazos rígidos ou de ritmo nenhum. A
   Coursera reporta cerca de 60% mais conclusão em cursos com sessão. O dado não é randomizado (T3
   [incerto]).
9. **Acessibilidade WCAG 2.2 AA desde o dia 1.** Isso inclui legenda, transcrição descritiva e
   interativa, teclado e movimento reduzido. Como a aula é animação narrada, a transcrição descritiva
   cobre ao mesmo tempo acessibilidade, busca, anotação e o grounding do tutor (W3C, T1).
10. **Operação movida a sinais.** As perguntas feitas ao tutor e os erros nos checkpoints são o backlog
    de conteúdo. Uma aula tem versão e pode ser republicada sem perder o progresso nem as notas dos
    alunos.

---

## 1 · Experiência do aluno

### 1.1 Onboarding e nivelamento → plano
- **Por quê:** a NN/g mostra que tutoriais de entrada não melhoram o sucesso nas tarefas (91% para quem
  leu contra 94% para quem pulou, diferença não significativa) e ainda fazem a tarefa parecer mais
  difícil (T2). Perguntas de personalização devem ser poucas, justificadas e puláveis (T2).
- **Como:** no máximo 3 telas: (1) **objetivo** (entrevista de emprego / trabalho atual / curiosidade);
  (2) **tempo por semana** (30 min, 1 h, 2 h ou mais) e **dias e horário preferidos**; (3) **nível**, com
  autoavaliação mais um nivelamento opcional de 6 a 8 perguntas que pode **sugerir** pular o Módulo 0,
  nunca bloquear. O resultado é um **plano**: data prevista para terminar, aulas por semana e o botão
  "Adicionar à minha agenda". Tudo pode ser editado depois em Configurações. Nada de tour; a ajuda é
  contextual, com *tooltip* na primeira vez que cada recurso aparece.

### 1.2 Home do curso e "continuar de onde parei"
- **Como:** o card principal é **"Continuar: Aula 3.4 — Cache, 02:41"** e retoma no segundo exato. Abaixo
  ficam "Revisar hoje (4 cartões, ~3 min)", "Sua semana: 2 de 4 aulas" e a **trilha** de módulos com
  estados (concluída / em andamento / próxima / bloqueada só se houver pré-requisito real). Também há
  busca global em aulas, transcrições, glossário e nas minhas notas.
- **Por quê:** reduzir o custo de retomar é a alavanca de hábito que a Duolingo descreve ("baixar a
  barreira importa mais que o quanto se estuda", T2/T3).

### 1.3 Player da aula (tela interativa)
- **Duração:** de 5 a 6 min. No edX, a mediana de engajamento foi **de no máximo 6 min, qualquer que
  fosse o tamanho do vídeo**. A recomendação dos autores é segmentar "idealmente em menos de 6 minutos".
  Falar mais rápido não reduziu o engajamento (Guo, Kim & Rubin 2014, T1, 6,9 milhões de sessões).
  Segmentar ajuda a retenção e a transferência (meta-análise de Rey 2019: efeito pequeno a médio; Mayer:
  d mediano 0,79) (T1).
- **Recursos:** **capítulos** clicáveis na barra de progresso (um por "ideia"); velocidade de 0,75× a 2×;
  legenda pt-BR ligada por padrão e opcional; **transcrição interativa** ao lado (destaca a frase
  falada, permite clicar para pular e buscar; W3C T1); **retomada automática** (o servidor salva a
  posição a cada ~5 s e ao sair); glossário da aula na barra lateral, com os termos sublinhados na
  transcrição.
- **Teclado** (WCAG 2.1.1, nível A): espaço para tocar/pausar, ←/→ para ±5 s, `N` para nova nota, `T`
  para o tutor, `C` para legenda, `,`/`.` para velocidade, `?` para a lista de atalhos. O foco nunca fica
  escondido atrás do player (2.4.11, AA).
- **Movimento:** respeitar `prefers-reduced-motion`. Com ele, a animação vira quadros-chave estáticos e
  a narração continua. O critério 2.3.3 é AAA, mas em aula animada vale como padrão. Pausar e parar
  (2.2.2, A) estão sempre disponíveis.

### 1.4 Checkpoints no meio da aula + tutor de IA
- **Evidência do checkpoint (T1):** Szpunar, Khan & Schacter (PNAS 2013), experimento 2:
  divagação de 19% (com teste) contra 39% a 41%; anotações em 24% contra 7% a 9% dos slides; teste final
  de 90% contra 68% a 76%; e **menos ansiedade** diante da prova final. A amostra foi pequena (n = 48,
  uma aula só), então o resultado é promissor, mas precisa ser medido aqui.
- **Padrão do checkpoint:** o vídeo pausa sozinho, mostra 1 pergunta (múltipla escolha ou "prever o
  próximo passo") e depois **"Fez sentido até aqui?"** com [Sim, seguir] [Mais ou menos] [Tenho uma
  dúvida]. Errar nunca bloqueia: a tela mostra a explicação curta e oferece "rever este trecho (00:40)"
  ou "perguntar ao tutor". Toda resposta vira dado.
- **Como os fortes fazem:**
  - *Khanmigo*: socrático, "não dá a resposta, dá uma pista ou um passo" (T3). A primeira versão, como
    chat solto, "não mudou a aprendizagem tanto quanto esperávamos". Agora fica embutido no exercício e
    **pede proativamente que o aluno explique o raciocínio** (Sal Khan, T3).
  - *Duolingo Max "Explain my Answer"*: botão depois do exercício, chat curto, **volta à lição a qualquer
    momento**, 👍/👎 no fim, revisão humana contínua do conteúdo e opção de reportar uma mensagem
    errada (T3).
  - *Coursera Coach*: fundamentado no conteúdo do curso, com resumo de vídeo, preparação para quiz e
    "recap" de pré-requisitos. Números reportados pela própria empresa: +11,6% de itens concluídos por
    hora (T3, mede uso, não aprendizagem).
  - *Scrimba*: o "vídeo é a IDE". O aluno pausa e edita o código do instrutor (T3). Para system design, o
    análogo é **pausar e mexer no diagrama** (por exemplo, adicionar um cache e ver a latência).
  - *Brilliant*: interatividade antes da explicação (padrão de mercado, não verifiquei fonte primária
    [incerto]).
- **Guardrails do tutor (o mais importante):**
  1. **Grounding:** o contexto do tutor recebe o roteiro e a transcrição da aula, o glossário, os
     objetivos, as respostas e explicações dos checkpoints e os pré-requisitos. Se a pergunta fugir do
     curso, ele responde que isso fica fora da aula e aponta para a aula certa, se ela existir.
  2. **Socrático por padrão, resposta sob pedido explícito, depois de uma tentativa.** Bastani 2025
     (PNAS, ~1.000 alunos) mostra o porquê: o "GPT Base" (ChatGPT comum) melhorou a prática em 48%, mas
     **piorou a prova em 17%** porque virou muleta. O "GPT Tutor", com pistas e soluções do professor no
     prompt, melhorou a prática em 127% e **não causou dano** na prova (T1).
  3. **Kestin 2025** (Harvard, física, RCT, Sci. Rep.) mostra o lado bom: um tutor com prompt
     pedagógico, soluções fornecidas e scaffolding levou a ganhos medianos **mais de 2 vezes maiores**
     que a aula ativa presencial (T1, uma disciplina, n ≈ 194).
  4. **Volta à aula** com um botão "Voltar à aula (03:12)" sempre visível. A resposta termina com uma
     pergunta de checagem ("consegue explicar com suas palavras?").
  5. **Botão "Isto está errado"**, que gera um ticket para o operador (ver §3.2). O 👍/👎 no fim de cada
     troca.
  6. **Limites:** cota diária por aluno (custo) e registro de toda conversa, com aviso de LGPD na
     primeira abertura.

### 1.5 Anotações
- **Como:** a tecla `N` (ou o botão) cria uma nota **com carimbo de tempo** (por exemplo, 02:41, que
  leva de volta ao ponto) e um *snapshot* do capítulo. Dá para selecionar uma frase da transcrição e
  **destacar** ou **anotar**. A página "Minhas notas" filtra por módulo, aula, tag e busca. Exporta em
  **Markdown/PDF**, com links de volta às aulas. Ação "**Transformar em cartão de revisão**".
- **Por quê:** a anotação aumenta com o checkpoint (Szpunar, T1). Grifar e resumir sozinhos têm
  **baixa utilidade** (Dunlosky 2013, T1), então o valor está em ligar a nota à **recuperação**
  (cartões) e à navegação (carimbo de tempo).

### 1.6 Planejamento de estudos
- **Evidência:** planos "se-então" têm d = 0,65 sobre a intenção sozinha (Gollwitzer & Sheeran 2006, 94
  testes, T1). *Prompts* de planejamento abertos em 3 cursos HarvardX deram +29% de conclusão e +40% de
  certificados pagos (Yeomans & Reich 2017, T1). **Contraponto honesto:** a replicação em 250 MOOCs com
  250 mil alunos (Kizilcec et al., PNAS 2020) achou efeitos **uma ordem de grandeza menores**, com
  engajamento maior só nas primeiras semanas e **sem** aumento da conclusão final. Outra replicação
  deu efeito em 1 de 4 cursos (Andor et al.). A conclusão de Yeomans é que um impacto sustentado exige
  mecanismos **ao longo** do curso, não só na entrada.
- **Como (mecanismo contínuo, não um prompt único):**
  - **Meta semanal** em aulas ou minutos, escolhida no onboarding e ajustável.
  - **Blocos na agenda**: o aluno escolhe dias e horário e a escola gera os eventos com **a aula
    específica** ("Seg 20h — Aula 2.3 Load balancer"). Os eventos são exportados por **feed .ics
    assinável** (RFC 5545, funciona em Google, Apple e Outlook) e, depois, por sincronização via
    Google Calendar API.
  - **Intenção de implementação** escrita no plano: "Quando eu ___ (gatilho), vou ___ (aula)" e "Se eu
    perder o dia, eu ___".
  - **Replanejar com 1 clique** quando o aluno atrasa, como o "Reset deadlines" da Coursera (T3). Nada de
    culpa: "Ajustamos seu plano: término em 12/03".
  - **Lembretes**: e-mail e push no horário do bloco. No Brasil, WhatsApp **só com opt-in explícito**.
    Frequência máxima configurável, e um clique para pausar.
  - **Revisão semanal** (domingo): resumo do que foi feito, cartões pendentes e proposta para a semana.

### 1.7 Revisão espaçada e prática de recuperação
- **Evidência (T1):** testar ganha de reler na retenção tardia, embora reler pareça melhor nos primeiros
  5 min (Roediger & Karpicke 2006; os números 61% contra 40% em 1 semana vêm do release da universidade
  [incerto no original]). Espaçamento: o intervalo ótimo cresce com o tempo de retenção desejado, de
  cerca de 20% a 40% do prazo para 1 semana a cerca de 5% a 10% para 1 ano (Cepeda et al. 2008). Testar
  e espaçar são "alta utilidade" (Dunlosky 2013).
- **Como:** cada aula publica **3 a 5 cartões-chave** de autoria humana (ideia, definição do glossário,
  "quando usar X em vez de Y"), mais os cartões do próprio aluno. Fila diária "Revisar hoje" com meta de
  ~3 min. O agendamento usa um algoritmo aberto (FSRS, open-source da comunidade do Anki, T2), e o
  aluno escolhe a retenção desejada. A recuperação é **ativa**: o aluno responde antes de ver o verso.
  Além disso, há um "quiz de módulo" opcional, misturando aulas (intercalação: utilidade moderada).

### 1.8 Progresso, sequência e gamificação
- **Evidência:** a meta-análise de Sailer & Homner (2020, T1) mostra efeitos **pequenos** de
  gamificação: cognitivo g = 0,49 e motivacional g = 0,36. Os efeitos motivacionais e comportamentais
  são **pouco estáveis** nos estudos rigorosos. A Duolingo (T2/T3): separar meta diária de sequência deu
  +3,3% de retenção D14, +1% de usuários diários ativos e +19% de novos alunos em sequência. Metas
  "intensas" foram barreira ao hábito. O congelamento duplo deu +0,38% de usuários ativos sem aumentar o
  "pular lição" (valor do resumo da busca [incerto]).
- **Ajuda:** barra de progresso por módulo; sequência **semanal** (cumprir o plano da semana), mais
  adequada a adultos que trabalham que a diária [inferência]; 1 aula ou 1 revisão conta; congelamento;
  marcos ("Módulo 1 concluído").
- **Atrapalha / evitar no MVP:** ranking público (compara e desmotiva quem está atrás [incerto]), XP
  por tempo de tela, punição por quebrar sequência, notificações de culpa.

### 1.9 Certificado
- Certificado de conclusão com **link público de verificação** (ID único), nome, carga horária e lista de
  módulos, com botão "Adicionar ao LinkedIn". O critério é concluir as aulas, **não** a autoavaliação, que
  nunca bloqueia (decisão do produto). Nos dados do edX, quem pagou concluiu 46% a 56%, contra 3% a 6% no
  geral (T1), então o compromisso financeiro sozinho já pesa.

### 1.10 Comunidade e perguntas
- **Pequena escala:** um fórum vazio sinaliza abandono [inferência]. A Coursera reporta que alunos em
  sessão postam 40% mais (T3). **Recomendação:** no MVP, **não** abrir fórum. Abrir **"Perguntas desta
  aula"**: o tutor responde e, quando escala, o time responde e a resposta (anonimizada) vira uma FAQ
  pública da aula. A comunidade (Discord ou fórum) entra só quando houver mais de ~300 alunos ativos por
  mês [limiar arbitrário, a medir].

### 1.11 Mobile e offline
- Web responsiva primeiro, como PWA instalável. A aula toca bem em 360 px: transcrição em aba, alvos de
  toque de pelo menos 24×24 px (2.5.8, AA), sem arrastar obrigatório (2.5.7, AA; arrastar diagrama
  precisa de alternativa com clique). Offline fica para depois: baixar aulas e fazer revisão offline com
  sincronização.

### 1.12 Acessibilidade (WCAG 2.2 AA + LBI 13.146/2015)
- Legendas (1.2.2, A); audiodescrição ou alternativa (1.2.3, A; 1.2.5, AA) atendidas pela **transcrição
  descritiva**, que descreve o que a animação mostra (W3C, T1); teclado (2.1.1); pausar/parar (2.2.2);
  ajuda consistente (3.2.6: o tutor e o "Falar com a gente" no mesmo lugar em todas as telas); entrada
  redundante (3.3.7); autenticação acessível (3.3.8: login por link mágico ou Google, sem
  quebra-cabeça).
- 3Play/USF relatam ganho de aprendizagem com transcrição interativa. É estudo financiado por um
  vendedor de transcrição (T3 [incerto]).

---

## 2 · O que move conclusão e retenção (com números)

| Alavanca | Evidência | Nível |
|---|---|---|
| Linha de base | edX 2017-18: **3,13%** dos participantes concluem; **15,4%** entre os que *pretendiam* concluir; **46%** entre os pagantes (verified). 52% dos inscritos nunca entram no curso. Retenção no 2º ano caiu de 38% para 7% (Reich & Ruipérez-Valiente 2019, *Science*) | T1 |
| Aulas curtas | Engajamento mediano ≤ 6 min, independentemente da duração (Guo 2014) | T1 |
| Interatividade | "Doer effect": fazer atividades prediz desempenho melhor que ler ou ver. MOOC + atividades OLI: prova final 66% contra 57%, e cerca de 30% mais chance de chegar ao fim (Koedinger 2015, release CMU; o "6×" do título não foi verificado) | T1/T2 [incerto] |
| Quizzes intercalados | Divagação de 41% para 19%, teste final de 68% para 90% (Szpunar 2013, n pequeno) | T1 |
| Planejamento | +29% de conclusão (3 cursos); em escala, efeito cerca de 10× menor e só nas semanas iniciais | T1 |
| Prazos / coorte | Sessões: cerca de 60% mais conclusão (Coursera, **não randomizado**); curso com cronograma fixo teve 45% de retenção contra 13% no autoritmo (estudo de terceiros, com confusão no início) | T3 [incerto] |
| Compromisso pago | Pagantes concluem 46% a 56%, contra cerca de 3% a 6% (correlação, autosseleção) | T1 |
| Sequência / hábito | Duolingo: +3,3% de retenção D14 ao separar meta de sequência | T2/T3 |
| Tutor de IA | Bem desenhado: ganho mais de 2× (Kestin). Sem guardrail: prova -17% (Bastani) | T1 |

**Leitura:** nenhum "empurrão" isolado resolve (Kizilcec: "not a silver bullet"). A combinação que
ataca o problema **o curso inteiro** é: aulas curtas e interativas, revisão diária curta, plano com
replanejamento, lembrete no horário escolhido e preço pago. Isso também é o que dá para medir.

---

## 3 · Experiência do operador ("fácil de operar")

### 3.1 Pipeline de autoria → publicação
Os estados de uma aula são **Roteiro → Narração → Animação → Interações → QA → Publicada**, e cada
etapa tem um dono e um *checklist*.
- **Fonte única:** um roteiro estruturado (Markdown/YAML) com blocos `capitulo`, `fala`, `cena`,
  `checkpoint`, `termo_glossario`, `cartao`. Desse arquivo derivam a narração (TTS), as legendas (VTT),
  a transcrição descritiva, os capítulos, o glossário, os cartões e o **contexto do tutor**. Mudou o
  roteiro, tudo se regenera.
- **Pré-visualização** idêntica à do aluno, com link privado para um revisor.
- **QA automática antes de publicar:** duração ≤ 6:30; todo capítulo com checkpoint ou ideia; VTT
  sincronizado (diferença menor que 300 ms); transcrição descritiva presente; termos usados que
  existem no glossário; contraste e alvos (axe); o tutor responde a 10 perguntas-teste da aula sem
  inventar (eval de grounding).
- **Versionamento depois de publicar:** a aula tem `versao` (1.0 → 1.1 para correção, → 2.0 para
  reescrita). O progresso do aluno é preso ao **id da aula**, não à versão. As notas com carimbo de tempo
  são **remapeadas pelo capítulo e pela frase da transcrição**; se não encaixarem, recebem a marca
  "nota de versão anterior" e o link para o texto antigo. Uma versão 2.0 pode pedir "rever?" a quem já
  concluiu. Há changelog público do curso.

### 3.2 Caixa de suporte única
- Um inbox com 4 origens: (1) **escalação do tutor** (o aluno clicou "Falar com humano" ou "Isto está
  errado", ou o tutor ficou com baixa confiança); (2) e-mail/formulário; (3) pagamento e acesso; (4)
  👎 recorrente numa aula. Cada ticket mostra a aula, o minuto, a conversa com o tutor e o progresso do
  aluno.
- Ações em 1 clique: responder (o aluno recebe na aula e por e-mail), **"virar FAQ da aula"**,
  **"abrir correção de conteúdo"** (gera tarefa no pipeline 3.1), estender o acesso, reembolsar.
- SLA visível (por exemplo, 1 dia útil) e respostas prontas.

### 3.3 Analytics que importam (poucos e acionáveis)
1. **Funil do curso:** comprou → começou a aula 1 → terminou o módulo 0 → 25/50/75/100% → certificado.
2. **Queda dentro da aula** (curva de retenção por segundo, como a do YouTube) e **replays** (picos de
   replay indicam um trecho confuso).
3. **Checkpoints:** taxa de acerto e de "Tenho uma dúvida" por pergunta. Acerto abaixo de 50% ou acima
   de 95% indica uma pergunta para revisar.
4. **Perguntas ao tutor agrupadas por tema e por aula**: é o **sinal de lacuna de conteúdo** n.º 1. Junto
   vem a taxa de 👎 e a de escalação.
5. **Hábito:** % de alunos com plano, % de blocos de agenda cumpridos, revisões feitas por semana,
   retenção na semana 1, 4 e 8.
6. **Conteúdo-saúde:** aulas com mais tickets ou mais 👎.
- Tudo nasce de **eventos imutáveis** (`aula_iniciada`, `checkpoint_respondido`, `tutor_pergunta`,
  `nota_criada`, `bloco_agendado`, `revisao_feita`...). Isso casa com a arquitetura orientada a eventos e
  a "medição por design" da casa.

### 3.4 Acesso, pagamentos e reembolsos
- **Direito de arrependimento de 7 dias** (CDC art. 49: compra fora do estabelecimento, devolução
  imediata e corrigida; T1). Reembolso com 1 clique no inbox, que revoga o acesso automaticamente.
- Gestão de matrícula: conceder acesso, estender, transferir e bolsa (cupom 100%), sempre com log de
  quem fez o quê. LGPD: exportar e apagar os dados do aluno (notas, conversas com o tutor).

---

## 4 · Mapa de funcionalidades do MVP (1 curso)

| Área | Funcionalidade | Prioridade |
|---|---|---|
| Entrada | Login (link mágico / Google), checkout, liberação de acesso | **Must** |
| Entrada | Onboarding em 3 telas (objetivo, tempo, nível) → plano | **Must** |
| Entrada | Nivelamento opcional (sugere pular, nunca bloqueia) | Should |
| Home | "Continuar de onde parei" (retomada no segundo), trilha, progresso | **Must** |
| Player | Capítulos, velocidade, legenda, transcrição interativa, teclado, movimento reduzido | **Must** |
| Player | Checkpoints no meio da aula + "Fez sentido?" | **Must** |
| Player | Glossário da aula na lateral | **Must** |
| Tutor | Tutor dentro da aula, com grounding, socrático, "Voltar à aula", 👍/👎, "Isto está errado" | **Must** |
| Tutor | Cota, log e aviso de LGPD | **Must** |
| Notas | Notas com carimbo de tempo + destaque na transcrição + "Minhas notas" + exportação em MD | **Must** |
| Notas | Nota → cartão de revisão | Should |
| Plano | Meta semanal + blocos com a aula específica + feed .ics | **Must** |
| Plano | Replanejar com 1 clique, revisão semanal | Should |
| Plano | Sincronização bidirecional com Google Calendar; lembrete por WhatsApp (opt-in) | Later |
| Revisão | "Revisar hoje" com cartões autorais + FSRS | Should |
| Revisão | Quiz de módulo intercalado | Later |
| Hábito | Sequência semanal com congelamento, marcos | Should |
| Hábito | Lembretes por e-mail e push no horário do bloco | **Must** (e-mail) / Should (push) |
| Final | Autoavaliação opcional ao fim da aula | **Must** (já decidido) |
| Final | Certificado com link de verificação | **Must** |
| Social | "Perguntas desta aula" (FAQ vinda do suporte) | Should |
| Social | Fórum / Discord / ranking | Later |
| Mobile | Web responsiva / PWA | **Must** |
| Mobile | Download offline | Later |
| Operação | Pipeline roteiro → narração → animação → interações → QA, com pré-visualização | **Must** |
| Operação | Versionamento de aula + remapeamento de notas | **Must** (versão) / Should (remapeamento) |
| Operação | QA automática (duração, VTT, a11y, eval do tutor) | Should |
| Operação | Inbox único (escalação do tutor + e-mail + acesso) | **Must** |
| Operação | Painel: funil, queda por aula, checkpoints, temas do tutor | **Must** (funil + queda) / Should (o resto) |
| Operação | Reembolso de 7 dias com 1 clique, gestão de acesso, exportação/exclusão LGPD | **Must** |

## 5 · As 10 telas do MVP

1. **Landing + checkout:** o que o aluno vai aprender, uma aula de amostra, preço, garantia de 7 dias,
   pagamento.
2. **Onboarding (3 passos):** objetivo, tempo e horário, nível; termina mostrando o plano e "Adicionar à
   agenda".
3. **Home do curso:** "Continuar", "Revisar hoje", semana atual e trilha de módulos com progresso.
4. **Player da aula:** animação narrada, capítulos, transcrição/glossário/notas na lateral, checkpoints
   e tutor embutido.
5. **Fim da aula:** resumo das 3 ideias, autoavaliação opcional, cartões criados e "Próxima aula" (com
   agendamento se já passou do bloco).
6. **Minhas notas:** notas e destaques por aula, com carimbo de tempo clicável, busca, tags e
   exportação.
7. **Plano e agenda:** meta semanal, blocos com aula, assinatura .ics, replanejar e lembretes.
8. **Revisar:** fila de cartões com resposta ativa e autoavaliação de lembrança (FSRS).
9. **Conta e certificado:** perfil, preferências de acessibilidade e notificação, certificado
   verificável, dados LGPD.
10. **Console do operador:** abas *Conteúdo* (pipeline, versões, pré-visualização, QA), *Suporte*
    (inbox), *Métricas* (funil, queda, checkpoints, temas do tutor) e *Alunos* (acesso e reembolso).

---

## Fontes (acesso em 2026-12-04)

**T1 — revisado por pares / norma**
- Guo, Kim & Rubin (2014). *How Video Production Affects Student Engagement*. L@S. https://www.cs.rochester.edu/hci/pubs/pdfs/edX-MOOC-video-production-and-engagement_LAS-2014.pdf
- Szpunar, Khan & Schacter (2013). *Interpolated memory tests reduce mind wandering…* PNAS 110:6313. https://pmc.ncbi.nlm.nih.gov/articles/PMC3631699
- Bastani et al. (2025). *Generative AI without guardrails can harm learning*. PNAS 122(26). https://papers.ssrn.com/abstract=4895486 · resumo: https://knowledge.wharton.upenn.edu/article/without-guardrails-generative-ai-can-harm-education/
- Kestin, Miller et al. (2025). *AI tutoring outperforms in-class active learning*. Sci. Rep. doi:10.1038/s41598-025-97652-6 · https://news.harvard.edu/gazette/story/2024/09/professor-tailored-ai-tutor-to-physics-course-engagement-doubled/ (o artigo no PMC estava bloqueado por captcha; os dados vêm da Gazette e do resumo)
- Yeomans & Reich (2017). *Planning prompts increase and forecast course completion in MOOCs*. LAK. https://tsl.mit.edu/research/planning-prompts-increase-and-forecast-course-completion-in-massive-open-online-courses/
- Kizilcec, Reich, Yeomans et al. (2020). *Scaling up behavioral science interventions in online education*. PNAS. https://news.cornell.edu/node/319503
- Andor, Fels, Renz & Rzepka. *Do planning prompts increase educational success?* (Ruhr Econ. Papers #790). https://rem.rc.iseg.ulisboa.pt/lese/5e3/files/Papers/planning-prompts_Rzepka.pdf (visto só via busca)
- Gollwitzer & Sheeran (2006). *Implementation intentions and goal achievement: a meta-analysis*. Adv. Exp. Soc. Psych. 38. https://www.socmot.uni-konstanz.de/publications/implementation-intentions-and-goal-achievement-meta-analysis-effects-and-processes (visto via busca)
- Reich & Ruipérez-Valiente (2019). *The MOOC pivot*. Science 363:130 (postprint + tabela suplementar). https://webs.um.es/jruiperez/papers/journals/2019_Science_MOOCPivot_postprint.pdf
- Roediger & Karpicke (2006). *Test-enhanced learning*. Psych. Sci. 17:249. https://pubmed.ncbi.nlm.nih.gov/16507066/ · release: https://source.washu.edu/2006/03/repeated-testtaking-better-for-retention-than-repeated-studying-research-shows/
- Cepeda et al. (2008). *Spacing effects in learning: a temporal ridgeline*. Psych. Sci. 19:1095. https://pubmed.ncbi.nlm.nih.gov/19076480/
- Dunlosky et al. (2013). *Improving students' learning with effective learning techniques*. PSPI 14:4. https://www.psychologicalscience.org/news/releases/which-study-strategies-make-the-grade.html
- Sailer & Homner (2020). *The gamification of learning: a meta-analysis*. Ed. Psych. Rev. https://link.springer.com/article/10.1007/s10648-019-09498-w
- Rey et al. (2019). *A meta-analysis of the segmenting effect*. Ed. Psych. Rev. https://is.mpg.de/publications/rey2018segmenting (visto via busca)
- Koedinger et al. (2015). *Learning is not a spectator sport*. L@S. https://www.cmu.edu/news/stories/archives/2015/september/moocs-vs-oli.html (release; números [incerto])
- W3C. *WCAG 2.2*. https://www.w3.org/TR/WCAG22/ · *Transcripts*: https://www.w3.org/WAI/media/av/transcripts/
- Brasil. *CDC, Lei 8.078/1990, art. 49*. https://www.planalto.gov.br/ccivil_03/leis/l8078compilado.htm

**T2 — pesquisa aplicada / experimento publicado pela empresa**
- NN/g. *Mobile Tutorials: Wasted Effort or Efficiency Boost?* https://www.nngroup.com/articles/mobile-tutorials/ · *Onboarding Tutorials vs. Contextual Help*: https://www.nngroup.com/articles/onboarding-tutorials/ (visto via busca)
- Duolingo. *Improving the streak*. https://blog.duolingo.com/improving-the-streak · *Streak research*: https://blog.duolingo.com/duolingo-streak-research/ (visto via busca; números do congelamento [incerto])
- Open Spaced Repetition (FSRS). https://github.com/open-spaced-repetition/fsrs4anki/wiki/abc-of-fsrs

**T3 — material de produto / número reportado pela empresa**
- Sal Khan. *Khanmigo's first chapter changed how I think about AI*. https://blog.khanacademy.org/khanmigos-first-chapter-changed-how-i-think-about-ai-a-note-from-sal-khan/
- Duolingo. *Duolingo Max*. https://blog.duolingo.com/duolingo-max · OpenAI: https://openai.com/customer-stories/duolingo (visto via busca)
- Coursera. *Coach: providing essential learner support*. https://blog.coursera.org/coursera-coach-providing-essential-learner-support · Sessões e "Reset deadlines": https://blog.coursera.org/?p=52626 · Sessões: 60% mais conclusão (2016, não randomizado; visto via busca): https://blog.coursera.org/coming-soon-to-all-courses-flexible-session-based
- Scrimba. *Why we're creating a new video format for code*. https://medium.com/scrimba/why-were-creating-a-new-video-format-for-code-9f674f8dcc46 (visto via busca)
- 3Play Media / USF. *Captions & interactive transcripts study*. https://3playmedia.com/wp-content/uploads/USFSP_3Play_FinalReport.pdf (visto via busca; conflito de interesse)
