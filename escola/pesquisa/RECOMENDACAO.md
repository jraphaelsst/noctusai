# Escola digital NoctusAI: recomendação (síntese)

> v0, 2026-12-04. Esta síntese junta três pesquisas:
> [`modelo-de-negocio.md`](modelo-de-negocio.md) (32 fontes),
> [`produto-e-experiencia.md`](produto-e-experiencia.md) (pesquisa de aprendizagem e UX) e
> [`reuso-plataforma.md`](reuso-plataforma.md) (o que a plataforma já tem).
> O enquadramento foi decidido pelo dono: a escola ensina soluções digitais assistidas por IA, é
> agnóstica de motor (`../METODOLOGIA.md` §0), a NoctusAI é a única controladora e não há
> white-label. **Tudo aqui é recomendação; as decisões são do dono** (lista no fim).

## 1 · Posicionamento em uma frase

**"Aprenda a construir software de verdade com IA, entendendo cada decisão."** A escola
tem curso interativo, tutor que dá pistas e não respostas, apps reais como referência e
qualquer IA como motor. Os concorrentes vendem vídeo, ferramenta ou certificado. Nós
vendemos o raciocínio de arquiteto, praticado com a IA que o aluno já usa.

Por que esse posicionamento se sustenta (evidência):
- **Fazer ensina mais que assistir.** O ganho de aprendizagem com prática foi mais de seis
  vezes o de ver ou ler (Koedinger 2015). A aprendizagem ativa baixou a reprovação de
  33,8% para 21,8% (Freeman 2014).
- **O tutor de IA funciona quando é guiado.** Um tutor estruturado mais que dobrou o ganho
  de aprendizagem em Harvard (Kestin 2025). O ChatGPT "puro", sem guia, piorou a nota da
  prova em 17%. Por isso o tutor fica **dentro da aula**, preso ao conteúdo dela, e é
  socrático.
- **A IA agnóstica é um fosso.** Ninguém fica preso a uma ferramenta que muda a cada
  trimestre, e o curso não envelhece quando o motor muda.

## 2 · Modelo de negócio

| Tema | Recomendação | Por quê |
|---|---|---|
| Como vender o curso 1 | **Pagamento único, 12 meses de acesso** (Pix à vista ou 12x no cartão) | Educação tem o maior churn de assinatura (~5%/mês, Recurly). Com um curso só, assinatura não se paga. |
| Preço a testar | **R$ 497 contra R$ 697** (≈ 12x R$ 49–69) | Rocketseat ONE R$ 659/ano (promoção), DIO PRO 12x R$ 99,90. |
| Porta de entrada | **Módulo 0 aberto** + tutor com cota | Mostra o método antes da compra. |
| Assinatura "todos os cursos" | só com **3 ou mais cursos** (fase 3) | |
| Aquisição | Conteúdo técnico orgânico (os cortes das aulas com legenda já são esse material) + comunidade; afiliados só depois de medir o reembolso; B2B (licença para times) na fase 2 | Comissões de afiliado de 20–80% comem a margem antes de o produto estar provado. |
| Métrica principal | **Conclusão**, não matrícula | Nos MOOCs, 3–6% de todos concluem e 44–56% dos pagantes concluem. |

**Fases**
1. **Fase 1, 0–6 meses:** curso 1 com uma **turma fundadora de 50 a 200 alunos**, só
   adultos. Lista de espera e pré-venda validam o preço.
2. **Fase 2, 6–18 meses:** curso 2 (candidato: corretores e negociação, com o Gilson, sob
   contrato de coprodução) e licenças B2B.
3. **Fase 3, 18 meses em diante:** assinatura de todos os cursos e traduções com preço
   regional.

## 3 · Produto: o MVP com 1 curso

A pesquisa de produto lista 31 funcionalidades (Must/Should/Later). O essencial em 10 telas:

1. **Landing + checkout:** aula de amostra, preço, garantia de 7 dias.
2. **Onboarding em 3 passos:** objetivo, tempo e horário, nível; termina com o plano e o
   botão "Adicionar à agenda".
3. **Home do curso:** "Continuar de onde parei", "Revisar hoje", a semana atual e a
   trilha com progresso.
4. **Player da aula:** animação narrada, capítulos, legenda fechada, transcrição
   descritiva, glossário, notas, **checagens nos pontos de pausa** e **tutor embutido**.
5. **Fim da aula:** as 3 ideias da aula, teste opcional, cartões de revisão e "Próxima aula".
6. **Minhas notas:** notas com carimbo de tempo clicável, busca e exportação em Markdown.
7. **Plano e agenda:** meta semanal e blocos ligados a uma aula específica (.ics; Google
   Calendar depois), com replanejar em um clique.
8. **Revisar:** cartões com resposta ativa, revisão espaçada.
9. **Conta e certificado:** acessibilidade, notificações, certificado verificável de
   **curso livre** e dados LGPD.
10. **Console do operador:** conteúdo (pipeline, versões, QA), suporte (caixa única), métricas
    (funil, queda por aula, checagens, temas do tutor) e alunos (acesso, reembolso).

Escolhas de design que a pesquisa sustenta:
- **Tutor dentro da aula, não num chat ao lado.** O Khanmigo mudou para isso depois de ver
  pouco efeito no formato de chat.
- **Planejamento é uma funcionalidade contínua, não um formulário único.** O efeito do
  plano feito uma vez some depois das primeiras semanas.
- **Sequência semanal sem punição e sem ranking.** O efeito da gamificação é pequeno e
  instável.
- **Sem fórum no MVP.** Fórum vazio passa sensação de abandono. No lugar, "Perguntas desta
  aula": o tutor responde e o suporte cria uma FAQ.
- **Uma transcrição descritiva resolve três coisas.** Ela cumpre a acessibilidade (WCAG
  2.2 AA), alimenta a busca e as notas e serve de contexto para o tutor.
- **Escrever o roteiro uma vez e gerar o resto a partir dele.** Narração, animação,
  legendas, capítulos, checagens, glossário e contexto do tutor saem do mesmo roteiro. É o
  pipeline que o piloto já está provando.

## 4 · O que já temos e o que falta construir

Cerca de 2/3 do MVP **já existe** na plataforma (detalhes em `reuso-plataforma.md`):
- base do produto (seed), SSO e o papel de cliente;
- pagamentos (Stripe + Asaas), comércio (Pix, parcelas, cupons) e nota fiscal;
- o produto de agentes (tutor com evals) e RAG (tutor ancorado na aula);
- agenda (Google Calendar), notificações (e-mail/WhatsApp), TTS, render de animação e
  transcrição;
- gamificação, páginas LGPD e primitivas de eventos.

**O que falta**, na ordem de construção:
1. o modelo de dados do curso (curso → módulo → aula → trecho, matrícula, progresso por
   trecho) e o **player interativo**;
2. checagens e teste opcional (banco de itens, tentativas, resultados em enum);
3. notas ancoradas no tempo da aula;
4. o tutor por aula (ferramenta "contexto da aula", volta para a aula, evals por curso);
5. o plano de estudos ligado à agenda e aos lembretes;
6. a venda do curso (o entregável "curso" no comércio → matrícula) e o certificado com
   página de verificação;
7. a projeção de analytics da escola.

Tudo isso segue as regras da casa: seed primeiro, cada mudança de estado vira evento,
tudo medível, cada rota com o seu nível de acesso, e a escola entra no catálogo como
produto (`ativo` e escopo de deploy definidos pelo dono).

## 5 · Antes da primeira venda (obrigatório)

- **CDC art. 49 + Decreto 7.962/2013:**
  - dados da empresa na página;
  - resumo do contrato antes da compra;
  - arrependimento pelo mesmo canal da compra;
  - reembolso imediato em até 7 dias.
- **Certificado de curso livre, sem "reconhecido pelo MEC".** Curso livre não é regulado
  pelo MEC, e alegar o reconhecimento é propaganda enganosa.
- **Só adultos na fase 1**, para ficar fora do ECA Digital (Lei 15.211/2025).
- **LGPD:**
  - consentimento do tutor de IA;
  - registro das perguntas feitas ao tutor;
  - exportação e exclusão de dados.
- **Contador (CRC) antes da primeira nota.** Pontos a fechar com ele:
  - Anexo III (curso livre) contra Fator R / Anexo V, que depende do CNAE;
  - NFS-e nacional;
  - IBS/CBS.

  Isto é um ponto para levar ao contador, não uma conclusão nossa.
- **Direito autoral:** só síntese nossa. Fontes protegidas ficam fora do git, e os clones de
  apps não usam marca nem layout dos originais.

## 6 · Decisões que são do dono

1. **Modelo de venda do curso 1:** pagamento único com 12 meses de acesso (recomendado),
   assinatura ou outro.
2. **Preço da pré-venda:** R$ 497, R$ 697 ou um teste A/B dos dois.
3. **Abrir o Módulo 0 de graça:** sim ou não, e o tamanho da cota do tutor no gratuito.
4. **Turma fundadora:** tamanho e data-alvo.
5. **Quando a escola entra no catálogo de produtos e com que escopo** (`ativo` +
   `deploy_scope`).
6. **Próximo passo de produto:** mockups das telas 3–5 (home, player, fim da aula) com a
   aula 0.1 (recomendado, é o passo 8 do `PROCEDIMENTO.md`) ou landing e lista de espera
   primeiro.
7. **Curso 2:** decidir depois do piloto, como o dono já disse.

## 7 · Lacunas da pesquisa

- taxas de um gateway próprio;
- referência brasileira de reembolso;
- CAC por canal;
- preços em reais de Alura, Udemy e Scrimba;
- **custo de LLM e TTS por aluno ativo**: é a mais importante, porque define a cota do
  tutor;
- alíquota de IBS/CBS para curso livre;
- data em que a NFS-e nacional passa a ser obrigatória para empresas do Simples.
