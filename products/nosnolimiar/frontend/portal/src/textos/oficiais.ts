/**
 * OFFICIAL texts, approved by Mônica. Copied VERBATIM from
 * `projects/app/entre-sessoes/guia-diario-entre-sessoes/01-produto/04-textos-oficiais.md`.
 * Never edit one here, not even for style: a change needs her approval first. `oficiais.test.ts` compares this file
 * with that document. Strings that still wait for her live in `pendentes.ts`.
 */
import type { Levar } from "../dados/tipos";

export const CREDITO = {
  antes: "Mônica Tangerino, Psicanalista Clínica e Escritora do livro ",
  livro: "Funcionar Não é Estar Bem",
} as const;

/** One paragraph, in bold; the two numbers are `tel:` links. */
export const SEGURANCA = {
  antes:
    "Este diário ajuda entre as sessões, mas não substitui a análise. Se estiver difícil agora, ou se sentir que pode se machucar ou que não consegue se manter segura, ligue para o SAMU ",
  meio: " ou vá a um pronto atendimento. O CVV também atende pelo ",
  depois: ", gratuitamente, 24 horas por dia.",
} as const;

export const CONTATO = { codigo: "5511975518400", visivel: "(11) 97551-8400" } as const;

export const ABERTURA_TITULO = "Um espaço seu entre uma sessão e outra.";
export const SAUDACAO = { antes: "Olá, ", depois: "que bom ter você aqui!" } as const;

export const EMOCOES = [
  { id: "ansiedade", rotulo: "Ansiedade" },
  { id: "tristeza", rotulo: "Tristeza" },
  { id: "medo", rotulo: "Medo" },
  { id: "vergonha", rotulo: "Vergonha" },
  { id: "culpa", rotulo: "Culpa" },
  { id: "raiva", rotulo: "Raiva" },
  { id: "frustracao", rotulo: "Frustração" },
  { id: "solidao", rotulo: "Solidão" },
  { id: "alegria", rotulo: "Alegria" },
  { id: "paz", rotulo: "Paz" },
  { id: "amor", rotulo: "Amor" },
  { id: "carinho", rotulo: "Carinho" },
  { id: "gratidao", rotulo: "Gratidão" },
  { id: "alivio", rotulo: "Alívio" },
  { id: "orgulho", rotulo: "Orgulho" },
  { id: "nao-sei", rotulo: "Não sei nomear" },
] as const;

export const PERGUNTAS = [
  { id: "p1", texto: "O que você gosta de fazer simplesmente porque sente prazer, mesmo que isso não tenha nenhuma utilidade prática?" },
  { id: "p2", texto: "Quando foi a última vez que você se surpreendeu positivamente com alguma atitude sua? O que aconteceu?" },
  { id: "p3", texto: "Existe alguma coisa que você faz por costume, mas que hoje talvez já não combine tanto com quem você é?" },
  { id: "p4", texto: "Em quais momentos do seu dia você sente que pode ser você mesma, sem se preocupar tanto com o que os outros vão pensar?" },
  { id: "p5", texto: "Se você pudesse dar um pouco mais de espaço para uma vontade sua nesta semana, qual seria?" },
] as const;

export const DESPERTOU = [
  { id: "d1", texto: "Lembrei de uma situação que vivi." },
  { id: "d2", texto: "Percebi algo que ainda não tinha pensado." },
  { id: "d3", texto: "Fiquei curiosa para entender melhor isso." },
  { id: "d4", texto: "Senti vontade de escrever mais." },
  { id: "d5", texto: "Não soube muito bem o que responder." },
  { id: "d6", texto: "Foi bom dedicar um momento a mim." },
] as const;

export const LEVAR: ReadonlyArray<{ id: Levar; rotulo: string }> = [
  { id: "sim", rotulo: "Sim" },
  { id: "talvez", rotulo: "Talvez" },
  { id: "nao", rotulo: "Por enquanto, não" },
];

export const PASSOS = {
  1: {
    titulo: "O que aconteceu?",
    orientacao: "Conte do seu jeito, em poucas linhas: o que te marcou nesse dia, o que você não quer esquecer. Pode ser algo grande ou um detalhe.",
    exemplo: "Minha mãe ligou e perguntou de novo quando eu ia visitar. Respondi que ia ver e desliguei rápido.",
  },
  2: {
    titulo: "O que veio à sua mente?",
    orientacao: "O primeiro pensamento, lembrança ou imagem que apareceu, sem filtrar. Pode parecer solto, contraditório ou sem sentido.",
    exemplo: "Lembrei dos almoços de domingo na casa dela. Senti o cheiro da panela de pressão.",
  },
  3: {
    titulo: "Qual emoção veio junto?",
    orientacao: "Toque nas emoções que reconhece, quantas quiser, ou nenhuma. Se não souber nomear, marque \"não sei nomear\".",
  },
  4: {
    titulo: "O que você fez?",
    orientacao: "Opcional. O que você fez logo depois, ou deixou de fazer: um gesto, uma fala, um silêncio.",
    exemplo: "Fiquei olhando o telefone um tempo e depois lavei a louça.",
  },
  5: {
    titulo: "Uma pergunta para hoje",
    orientacao: "Você não precisa encontrar uma resposta imediatamente. Algumas perguntas nos fazem perceber coisas que nunca havíamos considerado. Escreva o que vier à sua mente, mesmo que pareça contraditório ou difícil de explicar.",
    escolha: "Escolha a pergunta que mais chamar sua atenção.",
  },
  6: {
    titulo: "O que essa pergunta despertou em você?",
    orientacao: "Escolha as opções que mais combinam com sua experiência. Não existe resposta certa.",
    extra: "Quer guardar mais alguma coisa dessa reflexão?",
    extraPlaceholder: "Por exemplo: uma frase que ficou, uma dúvida, algo que você quer lembrar...",
  },
  7: { titulo: "Tem alguma coisa sobre isso que você gostaria de conversar na sua próxima sessão?" },
} as const;

export const VALIDACAO = {
  passo1: "Escreva ao menos uma frase para continuar.",
  passo5: "Escolha uma pergunta para continuar.",
  passo7: "Escolha uma das três opções para salvar.",
} as const;

export const AVISO_SALVO = "Registro salvo.";
export const AVISO_SALVO_LEVAR = "Registro salvo e marcado para levar à análise.";
export const AVISO_APAGADO = "Registro apagado.";

export const SALVAR_REGISTRO = "Salvar registro";
export const passoDe = (n: number) => `Passo ${n} de 7`;
export const irParaPasso = (n: number) => `Ir para o passo ${n}`;
