# Metodologia da escola — vale para todo curso

> v0, 2026-12-04. Nasceu do piloto (curso de System Design). Cada regra traz a data da
> decisão do dono ou a fonte. Regra marcada **(piloto)** ainda está sendo testada no
> primeiro curso e pode mudar.

## 0 · Tudo com IA, com qualquer IA (decisão do dono, 2026-12-04)

- **A escola ensina soluções digitais assistidas por IA.** Todo curso ensina a fazer com
  um assistente de IA ao lado: o aluno pensa, decide e revisa; a IA ajuda a construir.
- **O método é agnóstico de motor.** A aula pode mostrar uma ferramenta específica (no
  piloto, Claude Code), mas nunca depende dela: o que se ensina é o raciocínio, as
  perguntas e a revisão. O aluno escolhe a IA e consegue acompanhar com qualquer uma.
  Quando um passo muda de uma ferramenta para outra, a aula diz o que muda.
- **A IA não substitui o entendimento.** O aluno sempre explica a decisão com as próprias
  palavras; o tutor da escola dá pistas, não a resposta pronta.

## 1 · Formato de entrega: telas interativas (decisão do dono, 2026-12-04)

Os cursos são **telas interativas dentro do produto**, não vídeos estáticos. Narração,
animação e legenda continuam, mas a aula conversa com o aluno:

- pausas de checagem ("está fazendo sentido até aqui?", "alguma dúvida?");
- o tutor responde a dúvida e volta para a aula, ou segue em frente se estiver tudo bem;
- quizzes, checkboxes e exercícios com retorno ao longo da aula.

**Ordem de trabalho:** primeiro os roteiros (conteúdo e forma), depois os mockups das
telas para validar a interação, depois o produto. Os blocos **TELA** dos roteiros são a
base de cada tela. As pausas de seção do vídeo são os lugares das checagens interativas
(§6).

## 2 · Princípios de toda aula

- **A aula tem o conteúdo inteiro, sem teto de tempo (decisão do dono, 2026-12-15):** um
  conceito por aula, ensinado por completo **dentro da aula**: primeiro o básico, depois o
  aprofundamento (seção "Aprofundando", §3). Não existe leitura complementar separada para
  caber num limite de minutos. Aula longa ganha capítulos e pontos de checagem (§6), não
  cortes. Se uma aula junta dois conceitos, vira duas aulas; se um conceito é grande, a
  aula fica longa. *(Substitui a regra anterior de vídeos abaixo de 6 minutos.)*
- **Simples sem ser raso:** linguagem de quem começa do zero, mas o termo técnico certo
  aparece sempre e é explicado na hora.
- **Tom profissional:** nada de promessa. O raciocínio do especialista, mostrado passo a passo.
- **Dois públicos, uma trilha:** iniciantes e quem já sabe seguem a mesma trilha; quem já
  sabe pula pela prova de nível (se o curso tiver níveis).
- **O teste da aula é opcional (decisão do dono, 2026-12-04):** 3 perguntas no **final**
  da aula, só para consolidar e para o aluno se autoavaliar, se quiser. Responder ou
  acertar nunca é obrigatório e não bloqueia o avanço. Não existe teste no início para
  pular a aula. Por enquanto, nenhum teste barra ninguém.
- **Só se cobra o que foi ensinado (decisão do dono, 2026-12-15):** toda pergunta de
  checagem, quiz, exercício ou prova aponta onde o conteúdo foi ensinado: a seção desta
  aula (`→ §2`) ou uma aula anterior (`→ M6 §3`). Vale também para o **como fazer**: um
  exercício que pede "abra o relatório no Fundos.NET" só existe depois que alguma aula
  ensinou a achar e ler esse relatório. Pergunta sem ponteiro, ou com ponteiro para aula
  ainda não escrita, **não vai para o aluno**: ou se escreve o conteúdo antes, ou a pergunta
  espera. Antes de fechar uma aula, confira a lista de perguntas contra o conteúdo, item a
  item.
- **Destrinchar antes de perguntar (decisão do dono, 2026-12-15):** antes de escrever
  qualquer pergunta, faça o mapa do assunto (conceitos, contas, como fazer, julgamento,
  crenças erradas, casos reais, ligações), complete o conteúdo até cobrir o mapa, e só
  então monte o banco de perguntas, variando o tipo (explicar, calcular, achar,
  diferenciar, decidir, refutar, interpretar) e com gabarito comentado. Procedimento:
  skill `escola-conteudo-e-perguntas`.

## 3 · Formato da aula

Toda aula segue a mesma ordem:

1. Uma pergunta de abertura.
2. O conceito: **o básico**.
3. Um exemplo real.
4. "O que você abre mão" (o custo ou a troca daquela ideia).
5. **"Da prática"**: um conselho de quem já viveu aquilo (§4).
6. **"Aprofundando"**: tudo o que o mapa do assunto pede além do básico (contas,
   como fazer, exceções, casos), narrado na aula como as outras seções, em partes
   rotuladas (A1, A2…) para os ponteiros das perguntas. Não usa nada que só o "Com a IA"
   apresenta. *(Decisão do dono, 2026-12-15.)*
7. **"Com a IA"** (por último, antes do fechamento): **demonstra** a aula com um
   assistente de IA, em duas partes: **IA1, o básico com a IA** (o que pedir e o que
   conferir no que ela devolve) e **IA2, aprofundando com a IA** (as partes do
   Aprofundando aplicadas com a IA, e os erros típicos dela nesse nível, que o aluno
   precisa pegar na revisão; §0: a IA executa, você julga). Num tema de estudo ou de
   carreira, a demonstração é estudar e decidir com IA. *(Decisão do dono, 2026-12-15.)*
8. Fechamento com a frase-resumo.
9. O teste da aula: 3 perguntas opcionais, para autoavaliação. De preferência **cenários de
   decisão** ("o que você faz quando…"), não perguntas de memória.
10. Um exercício curto, aplicado a algo real.
11. Glossário da aula.

O mapa do assunto, os objetivos e o banco de perguntas da aula ficam em
`banco-de-perguntas.md`, ao lado do roteiro (skill `escola-conteudo-e-perguntas`).

O roteiro alterna blocos **NARRAÇÃO** (o texto da voz) e **TELA** (o que a animação ou a
tela interativa mostra).

## 4 · A camada "Da prática"

Fontes de quem trabalha na área (aulas, palestras, entrevistas) trazem conselhos e
histórias que os livros não contam. Isso entra no curso, **reescrito por nós**:

- os conselhos são extraídos para um **banco de insights** numerado, e cada insight diz em
  que módulo e aula entra;
- na aula, vira um bloco de 30 a 60 segundos, em nossas palavras, nunca uma citação;
- opinião é marcada como opinião; onde a fonte simplifica demais, a aula ensina a versão
  precisa e diz por quê;
- os visuais das fontes servem de referência, nunca de cópia.
- **o especialista não é nomeado (decisão do dono, 2026-12-05):** nem na narração, nem na
  documentação do curso no repositório. A fonte aparece como um código (E1, E2…) e cada vídeo
  por apelido; a chave fica em `_private-studies/`, fora do git. O conselho é contado na nossa
  voz ("um conselho de quem trabalha com isso…"), sem atribuição.

**O especialista é a primeira fonte, não uma fonte inquestionável (decisão do dono,
2026-12-04).** Para cada solução, ferramenta ou caminho que ele propõe, a pergunta é: é a
melhor opção para esse problema hoje? Se existe uma alternativa melhor, registramos a
escolha e o porquê (em que contexto o caminho dele vence, em que contexto a alternativa
vence), e a aula ensina o caminho dele, a alternativa ou os dois, com a regra de decisão.

**Ordem das fontes (decisão do dono, 2026-12-04):** o conteúdo do especialista do curso
vem primeiro, porque traz conselho, experiência real e visão de mercado. Livros e
documentação oficial entram só onde o especialista não cobre o assunto, ou para corrigir
uma simplificação. Antes de escrever os roteiros de um nível, todo o material público do
especialista é mapeado: transcrições e **visuais** (cadernos de quadros com a fala de cada
momento), guardados fora do git e usados como referência para as nossas telas.

## 5 · Documentação técnica do curso (interna, não exibida ao aluno)

Decisão do dono (2026-12-04): **todo curso é documentado e especificado**, em três
camadas. Nada disso aparece para o aluno.

| Camada | Onde fica | O que tem |
|---|---|---|
| Curso | `cursos/<curso>/GRADE.md` | público, níveis, todos os módulos e aulas com objetivo e fontes, princípios específicos, decisões |
| Módulo | `cursos/<curso>/modulo-N/README.md` | ficha técnica do módulo (nível, objetivo, pré-requisito, duração, fontes, fio condutor, aplicações de referência, status) + tabela das aulas + termos introduzidos + decisões |
| Aula | topo de cada `roteiro.md`, seção "Ficha técnica" | módulo, duração-alvo, objetivo, pré-requisito, fontes, aplicação de referência, teste da aula, status do roteiro, produção (vídeo) |

Regras:
- A ficha do módulo nasce junto com o primeiro roteiro do módulo. Antes disso, a seção
  do módulo na `GRADE.md` é a especificação dele.
- Toda mudança numa aula atualiza a ficha da aula, a tabela do módulo e, se mudar
  objetivo ou status, a linha da aula na `GRADE.md`, no mesmo commit.
- A produção de cada aula (versão do vídeo, duração medida, voz, loudness, capítulos)
  fica na linha "Produção (vídeo)" da ficha; os arquivos de mídia ficam fora do git.

## 6 · Produção da aula (piloto)

> **Agora não se produz mídia (decisão do dono, 2026-12-15).** Nesta fase os cursos
> têm só o esqueleto e o conteúdo: grade, fichas, roteiros (NARRAÇÃO + TELA) e bancos de
> perguntas. Voz, animação, vídeo e áudio ficam para depois; as regras abaixo valem quando
> a produção for retomada.

> **Como produzir** (em lote ou sozinha, e como editar depois): [`PRODUCAO.md`](PRODUCAO.md).
> **A cara de cada curso** (cores, peças, tipografia, layout, voz): `cursos/<curso>/LINHA-DE-DESIGN.md`
> + `linha-de-design.json`. Toda aula de um curso segue a linha desse curso.

Medido na aula 0.1 do piloto (v1 → v2, 2026-12-04). Detalhe técnico no editor:
`KNOWLEDGE-BASE/CONTEXT/PATTERNS/media/script-to-media-production.md` e o perfil `curso`
em `video-edit-spec.md`.

- **Voz:** narração sintética a partir do texto NARRAÇÃO, palavra por palavra. Voz de
  banco (sem pessoa real) ou voz clonada **só com termo de consentimento assinado que
  cubra o curso**. Um termo feito para outro uso não vale.
- **Animação:** uma cena por bloco TELA, cada cena e cada elemento presos à palavra em
  que aparecem. As peças recorrentes do curso mantêm o mesmo ícone e a mesma cor.
  Texto na tela só do roteiro.
- **Ritmo dinâmico (decisão do dono, 2026-12-04):** aula lenta e parada cansa. A voz é
  acelerada (1,10×, tom preservado) e os silêncios são **aparados** até um teto (frase
  ≤ 0,30 s, seção ≤ 0,80 s); nunca se insere silêncio. Alvo: 165 a 185 palavras por
  minuto. Quem quer pensar pausa o player; as checagens interativas são as pausas.
- **Legendas:** fechadas (o aluno liga e desliga) no player do curso; cópia com legenda
  fixa só para redes sociais. Sincronizadas por palavra e geradas dos tempos finais da voz:
  se a velocidade da fala mudar, as legendas mudam junto (decisão do dono, 2026-12-04).
  Texto verbatim; até 42 caracteres por linha e 2 linhas; o teto de leitura é derivado
  da própria fala, não um número fixo.
- **Áudio:** −16 LUFS ±1, pico ≤ −1 dBTP. Sem música e sem efeitos sob a narração.
- **Visual:** movimento contínuo, nenhum quadro parado mais de ~4 s; transições de
  200 a 400 ms, nunca acima de 500 ms; sem zoom grande nem
  piscar mais de 3 vezes por segundo.
- **Capítulos e pontos de pausa:** um capítulo por seção, e 2 pontos de checagem no meio
  da aula, colocados nas pausas de seção, mais 1 no final. Eles viram as checagens
  interativas (§1).
- **Revisão do dono:** os roteiros vão para um documento de revisão comentável; o dono
  comenta parte por parte, e cada comentário volta para o roteiro no repositório.

## 7 · Aplicação de referência para cada conteúdo (decisão do dono, 2026-12-04)

Todo conteúdo teórico se apoia num exemplo prático real ou verossímil. Na elaboração de
cada módulo, cada aula ganha a sua **aplicação de referência**:

- de preferência um **app real** que o aluno conhece e que é um reflexo daquele conteúdo
  (ex.: o feed do Twitter para leitura vs escrita, o YouTube para armazenamento e banda);
  1 ou mais exemplos para cada tipo de aplicação e de arquitetura;
- se nenhum app mostra bem o conteúdo, uma **solução simulada**, pequena e localizada
  (ex.: a agenda de uma clínica pequena), desde que o problema seja verossímil.

Os apps reais viram as **aulas práticas**: construir com IA uma versão "clone" do app, no
estilo dos vídeos de clone que existem no YouTube. O roteiro, o código e o visual são
nossos; não reproduzimos tutorial de terceiros nem usamos marca ou layout do original.

Nesta etapa **só se mapeia** qual app serve para qual conteúdo, num arquivo
`cursos/<curso>/APLICACOES-DE-REFERENCIA.md`. Estudar o funcionamento interno do app e
construir o clone vêm depois, quando a aula prática for escrita.

## 8 · Casos reais e nomes de ferramentas (decisão do dono, 2026-12-15)

- **Casos reais entram quando são públicos**: incidente, decisão ou número divulgado pela
  própria empresa, por órgão público ou por imprensa, com data e fonte. **Não entram** dados
  sensíveis (dado pessoal de cliente ou de vítima, saúde, finanças de pessoa física) nem
  pessoas privadas: o caso fala da empresa ou do sistema, nunca do funcionário, do invasor
  ou da vítima pelo nome. **Figura pública pode ser nomeada** (ex.: fundadores e executivos
  conhecidos), sempre pelo que fez em público.
- **Ferramentas e produtos podem ser citados pelo nome** (k6, PostgreSQL, Debezium,
  Pydantic…), como exemplo e não como única opção, com a versão anotada quando a saída ou o
  comando dependem dela.
- Fato de caso real sem fonte aberta fica marcado **[não verificado]** até ser conferido;
  antes de qualquer produção, todos são checados (skill `noc-research`: página aberta, URL
  completa, data).
