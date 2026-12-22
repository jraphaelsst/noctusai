/**
 * Strings WAITING FOR MÔNICA'S APPROVAL. Every text of the patients' site that is not in the official list
 * (`oficiais.ts`) is here and nowhere else, so she can review them together.
 *
 * Three of them replace official texts that are false in this design, because Mônica reads every concluded entry:
 *   - `passo7.orientacao`  (official: "...só envia para a Mônica se decidir")
 *   - `comoUsar`           (official "Como usar": "Tudo fica guardado só neste aparelho...")
 *   - `leitura`            (official storage notes: "Seus registros ficam só neste aparelho...")
 * Never write here that a text stays only on the device, or that Mônica sees only what is sent.
 */

export const APP = "Entre Sessões";
export const EMPRESA = "um app da Nós no Limiar";

/** Who reads what. Shown before the first entry and again beside "Salvar registro". */
export const leitura = {
  titulo: "Antes de escrever",
  paragrafos: [
    "Quando você salva um registro, a Mônica pode ler o texto inteiro.",
    "Enquanto ele é um rascunho, só você vê. O rascunho fica guardado na sua conta, e você pode terminar depois.",
    "Você pode mudar ou apagar um registro quando quiser. A mudança só aparece para a Mônica quando você enviar.",
    "Ela não acompanha o diário o tempo todo. Se precisar de ajuda agora, use os telefones no fim desta página.",
  ],
  entendi: "Entendi, quero escrever",
  agoraNao: "Voltar para o diário",
  aoSalvar: "Ao tocar em \"Salvar registro\", a Mônica poderá ler tudo o que você escreveu aqui.",
} as const;

export const passo7 = {
  orientacao: "Isso ajuda a Mônica a saber por onde começar. Qualquer que seja a escolha, ela pode ler o registro depois que você salvar.",
} as const;

export const comoUsar = {
  titulo: "Como usar",
  introducao: "Este é um espaço seu para escrever o que acontece entre uma sessão e outra. A Mônica lê os registros que você salva.",
  itens: [
    { titulo: "Faça um registro quando algo marcar seu dia.", texto: "São 7 passos curtos. O texto vai sendo guardado enquanto você escreve." },
    { titulo: "Escolha uma pergunta para hoje.", texto: "No passo 5 há cinco perguntas. Toque na que mais chamar sua atenção. Escrever a resposta é opcional." },
    { titulo: "Decida se quer conversar sobre isso.", texto: "No último passo, marque Sim, Talvez ou Por enquanto, não. Depois toque em \"Salvar registro\"." },
    { titulo: "Releia quando quiser.", texto: "Seus registros ficam na aba Diário, do mais novo ao mais antigo." },
  ],
} as const;

export const geral = {
  carregando: "Carregando",
  tentarDeNovo: "Tentar de novo",
  tentando: "Tentando de novo",
  voltar: "Voltar",
  voltarInicio: "Voltar para o início",
  fecharAviso: "Fechar aviso",
  pularParaConteudo: "Ir para o conteúdo",
  sair: "Sair",
  menu: "Menu principal",
  abrirPerfil: "Abrir seu perfil",
  falhaCarregar: "Não foi possível carregar esta parte agora.",
  falarComMonica: "Falar com a Mônica no WhatsApp",
  semDado: "Não informado",
  atualizando: "Atualizando",
  textoDeSeguranca: "Se precisar de ajuda agora",
  naoEncontrada: { titulo: "Página não encontrada", texto: "O endereço pode ter mudado. Volte para o início e procure por lá." },
  erroTela: { titulo: "Esta página parou de funcionar", texto: "Abra a página de novo. O que já estava salvo continua na sua conta.", botao: "Abrir de novo" },
  semConfiguracao: "O Entre Sessões está fora do ar por um problema de configuração. Tente mais tarde.",
} as const;

export const abas = { inicio: "Início", diario: "Diário", sessoes: "Sessões", financeiro: "Financeiro", perfil: "Perfil" } as const;

/** By error code. `padrao` closes every list: there is always a sentence that says what to do. */
export const erros: Record<string, string> = {
  CONVITE_INVALIDO: "Este convite não vale mais. Peça um novo link para a Mônica.",
  CONTA_JA_VINCULADA: "Esta conta já está ligada a um convite. Entre com ela para abrir o Entre Sessões.",
  CONTA_DE_EQUIPE: "Este e-mail já é usado por alguém da equipe. Crie sua conta com outro e-mail.",
  TERMO_DESATUALIZADO: "O termo mudou agora há pouco. Leia a versão nova e confirme de novo.",
  PEDIDO_ABERTO: "Já existe um pedido aberto para esta sessão. Acompanhe a resposta no início.",
  HORARIO_INDISPONIVEL: "Este horário acabou de ser ocupado. Escolha outro da lista.",
  SESSAO_NAO_REMARCAVEL: "Esta sessão não pode mais ser remarcada por aqui. Fale com a Mônica.",
  ESTADO_INVALIDO: "Este pedido mudou enquanto a página estava aberta. Confira a situação atual abaixo.",
  ANOTACAO_INCOMPLETA: "Faltou preencher uma parte. Volte ao passo indicado e complete.",
  semConexao: "Sem conexão agora. Confira a internet e tente de novo.",
  demorou: "A resposta demorou demais. Tente de novo.",
  muitas: "Foram muitos pedidos seguidos. Espere alguns minutos e tente de novo.",
  sessaoExpirada: "Seu acesso expirou. Entre de novo.",
  naoEncontrado: "Isto não existe mais. Volte e confira a lista.",
  servidor: "O site está instável agora. Espere um pouco e tente de novo.",
  padrao: "Algo impediu esta ação. Tente de novo em alguns minutos.",
};

export const acesso = {
  convite: {
    pagina: "Convite",
    titulo: "Crie sua conta",
    texto: "A Mônica convidou você para o Entre Sessões, um lugar para ver suas sessões e escrever entre uma e outra.",
    conferindo: "Conferindo seu convite",
    ligando: "Ligando sua conta ao convite",
    semLink: {
      titulo: "Abra o link do convite",
      texto: "Para criar a conta, toque de novo no link que a Mônica enviou para você. Ele vale por três dias.",
    },
    invalido: { titulo: "Este convite não vale mais", texto: "O link pode ter vencido ou já ter sido usado. Peça um novo para a Mônica." },
    outraConta: {
      titulo: "Usar esta conta?",
      texto: "Você já entrou neste aparelho com",
      usar: "Ligar esta conta ao convite",
      trocar: "Usar outra conta",
    },
    confirmarSenha: {
      titulo: "Agora, entre com sua senha",
      texto: "Pedimos sua senha só desta vez, antes de ligar sua conta ao convite. Assim temos certeza de que só você abre o seu diário.",
      botao: "Entrar e usar o convite",
    },
    senhaRecusada: {
      texto: "Se você tem certeza da senha, este e-mail pode já ter tido outra. Crie uma senha nova: o link vai para o seu e-mail, que só você abre. Depois, entre com ela e seguimos daqui.",
      botao: "Criar uma senha nova",
    },
    naoLigou: "Sua senha está certa, mas não conseguimos ligar a conta ao convite. Seu convite continua valendo. Fale com a Mônica.",
    jaTenho: "Já tenho conta, quero entrar",
    querCriar: "Ainda não tenho conta",
    criar: "Criar minha conta",
    criando: "Criando sua conta",
  },
  confirmeEmail: {
    titulo: "Confirme seu e-mail",
    texto: "Enviamos uma mensagem para",
    passos: "Toque no link da mensagem usando este mesmo aparelho. Depois, entre com a senha que você acabou de criar.",
    jaTem: "Se você já tinha uma conta com este e-mail, a mensagem não chega. Nesse caso, entre com sua senha.",
    reenviar: "Enviar o e-mail de novo",
    reenviado: "E-mail enviado de novo. Olhe também a caixa de spam.",
    corrigir: "Usar outro e-mail",
  },
  voltouSemConvite: "Falta um passo. Abra de novo o link do convite que a Mônica enviou e entre com a sua senha.",
  linkVencido: "O link do e-mail venceu ou já foi usado. Peça um novo aqui.",
  outroNavegador: "Este link precisa ser aberto no mesmo navegador em que você fez o pedido. Se o seu e-mail já foi confirmado, entre com sua senha.",
  googleCancelado: "A entrada com o Google não foi concluída. Tente de novo ou use e-mail e senha.",
  entrar: {
    pagina: "Entrar",
    titulo: "Entre na sua conta",
    botao: "Entrar",
    entrando: "Entrando",
    esqueci: "Esqueci minha senha",
    primeiraVez: "É sua primeira vez aqui? Abra o link do convite que a Mônica enviou.",
    saiuPorTempo: "Você ficou um tempo sem usar o site, então saímos da sua conta para proteger seus registros.",
    saiu: "Você saiu da sua conta neste aparelho.",
    saiuDeTodos: "Você saiu da sua conta em todos os aparelhos.",
    reautenticar: {
      titulo: "Falta confirmar que é você",
      texto: "Seu e-mail já tinha uma conta antiga. Para proteger seus registros, ela precisa de uma senha nova.",
      comGoogle: "Crie uma senha nova ou entre com o Google.",
      criarSenha: "Criar uma senha nova",
    },
  },
  google: "Entrar com o Google",
  ou: "ou",
  campos: {
    email: "E-mail",
    senha: "Senha",
    senhaNova: "Senha nova",
    repetir: "Repita a senha",
    ajudaSenha: "Use pelo menos 8 caracteres.",
    mostrar: "Mostrar senha",
    esconder: "Esconder senha",
  },
  validacao: {
    email: "Escreva um e-mail completo, como nome@exemplo.com.",
    senhaVazia: "Escreva sua senha.",
    senhaCurta: "A senha precisa ter pelo menos 8 caracteres.",
    senhaDiferente: "As duas senhas estão diferentes. Escreva a mesma nas duas.",
  },
  recuperar: {
    pagina: "Senha",
    titulo: "Crie uma senha nova",
    texto: "Escreva o e-mail da sua conta. Vamos enviar um link para você criar a senha.",
    botao: "Enviar o link",
    enviando: "Enviando",
    enviado: "Se existe uma conta com este e-mail, o link chega em alguns minutos. Abra o link neste mesmo navegador.",
    voltar: "Voltar para a entrada",
    voltarConvite: "Voltar para o convite",
    salvar: "Salvar a senha nova",
    salvando: "Salvando",
    salva: "Senha nova salva.",
  },
  /** Supabase Auth codes. */
  erros: {
    invalid_credentials: "E-mail ou senha não conferem. Confira os dois ou crie uma senha nova.",
    email_not_confirmed: "Falta confirmar seu e-mail. Toque no link que enviamos para você.",
    weak_password: "Esta senha é fácil de adivinhar. Escolha uma mais longa.",
    same_password: "Esta é a senha que você já usa. Escolha uma diferente.",
    over_request_rate_limit: "Foram muitas tentativas seguidas. Espere alguns minutos e tente de novo.",
    over_email_send_rate_limit: "Já enviamos um e-mail há pouco. Espere alguns minutos antes de pedir outro.",
    signup_disabled: "A criação de contas está fechada agora. Fale com a Mônica.",
    reauthentication_needed: "Para trocar a senha, saia, toque em \"Esqueci minha senha\" e siga o link do e-mail.",
  } as Record<string, string>,
} as const;

export const espera = {
  pagina: "Quase pronto",
  titulo: "Sua conta foi criada",
  texto: "Agora a Mônica vai confirmar com você que esta conta é sua. Depois disso, suas sessões e o diário aparecem aqui.",
  oQueFazer: "Você pode fechar esta página e voltar mais tarde. Ela confere sozinha quando você volta.",
  conferir: "Conferir agora",
  conferindo: "Conferindo",
  ainda: "A Mônica ainda não confirmou.",
} as const;

export const semConvite = {
  titulo: "Falta ligar sua conta",
  texto: "Esta conta não está ligada a um convite. Abra de novo o link que a Mônica enviou ou peça um novo para ela.",
} as const;

export const acessoPausado = {
  pagina: "Acesso pausado",
  titulo: "Seu acesso está pausado",
  texto: "Por enquanto, o diário e as sessões não abrem por aqui.",
  oQueFazer: "Fale com a Mônica para saber mais ou para voltar a usar.",
} as const;

export const termo = {
  pagina: "Termo",
  aceitar: "Li e concordo",
  salvando: "Salvando sua resposta",
  recusar: "Se você não concorda, toque em Sair e converse com a Mônica. Suas sessões continuam normalmente.",
  aceitoEm: "Você concordou em",
} as const;

export const inicio = {
  pagina: "Início",
  proxima: "Sua próxima sessão",
  semProxima: "Nenhuma sessão marcada por aqui ainda. Quando a Mônica marcar, ela aparece nesta página.",
  escreverTitulo: "Aconteceu algo que você quer guardar?",
  escrever: "Escrever um registro",
  continuarTitulo: "Você tem um rascunho",
  continuar: "Terminar o rascunho",
  remarcar: "Pedir para remarcar",
} as const;

export const diario = {
  pagina: "Diário",
  titulo: "Seu diário",
  vazio: { titulo: "Nenhum registro ainda", texto: "Quando algo marcar seu dia, escreva aqui. São 7 passos curtos." },
  rascunho: "Rascunho",
  editado: "Editado",
  mudancasSoSuas: "Mudanças só suas",
  pendentes: {
    titulo: "Você tem mudanças que a Mônica ainda não vê",
    texto: "Ela continua lendo a versão anterior até você enviar.",
    ver: "Ver a versão nova",
    versaoAtual: "Versão que a Mônica lê agora",
    continuar: "Continuar mudando",
  },
  levarSim: "Quero conversar",
  levarTalvez: "Talvez conversar",
  semTexto: "Rascunho sem texto no primeiro passo",
  abrir: "Abrir registro de",
  terminar: "Terminar rascunho de",
  registroDe: "Registro de",
  rascunhoSoSeu: "Este rascunho ainda não foi salvo como registro. A Mônica não vê rascunhos.",
  editar: "Mudar este registro",
  apagar: "Apagar este registro",
  apagarRascunho: "Apagar este rascunho",
  confirmarApagar: {
    titulo: "Apagar este registro?",
    texto: "O texto sai do diário para você e para a Mônica, e não dá para recuperar. Ela vê somente que um registro foi apagado e a data.",
    textoRascunho: "O texto do rascunho some e não dá para recuperar.",
    sim: "Apagar",
    nao: "Manter",
  },
  apagando: "Apagando",
  rotulos: {
    happened: "O que aconteceu",
    mind: "O que veio à minha mente",
    emotions: "Emoções",
    did: "O que eu fiz",
    question: "Pergunta escolhida",
    answer: "Minha resposta",
    awakened: "O que a pergunta despertou",
    extra: "Mais uma coisa",
    bring: "Conversar na próxima sessão",
  },
} as const;

export const escrita = {
  pagina: "Escrever",
  editando: "Mudando um registro salvo",
  avisoEdicao: "A Mônica continua lendo a versão anterior até você tocar em \"Enviar mudanças para a Mônica\". Quando você enviar, ela recebe um aviso de que o registro mudou.",
  exemplo: "Um exemplo",
  campo: "Seu texto",
  resposta: "Sua resposta (opcional)",
  voltarPasso: "Voltar um passo",
  limite: (restam: number) => (restam === 1 ? "Resta 1 caractere." : `Restam ${restam} caracteres.`),
  situacao: {
    pendente: "Guardando seu texto",
    salvando: "Guardando seu texto",
    salvo: "Rascunho guardado",
    salvoEdicao: "Mudanças guardadas. Só você vê por enquanto.",
    erro: "Seu texto ainda não foi guardado",
  },
  erroAjuda: "Ele continua nesta página. Não feche antes de guardar.",
  erroAjudaExpirou: "Ele continua nesta página. Abra o site em outra aba, entre de novo e volte aqui para guardar.",
  guardarAgora: "Guardar agora",
  enviarMudancas: "Enviar mudanças para a Mônica",
  enviandoMudancas: "Enviando mudanças",
  mudancasEnviadas: "Mudanças enviadas. A Mônica já pode ler a versão nova.",
  descartarMudancas: "Descartar mudanças",
  mudancasDescartadas: "Mudanças descartadas. O registro ficou como estava.",
  voltarRegistro: "Voltar para o registro",
  confirmarDescartar: {
    titulo: "Descartar as mudanças?",
    texto: "O registro volta a ser o que a Mônica já lê. O que você mudou se perde.",
    sim: "Descartar",
    nao: "Manter mudanças",
  },
  sairSemSalvar: {
    titulo: "Sair sem guardar?",
    texto: "O que você escreveu por último ainda não foi guardado e vai se perder.",
    sim: "Sair sem guardar",
    nao: "Ficar nesta página",
  },
  irParaPassoFaltando: (n: number) => `Completar o passo ${n}`,
  podeLer: "A Mônica já pode ler.",
} as const;

export const saida = {
  rapida: "Saída rápida",
  rapidaAjuda: "fecha o diário na hora, sai da sua conta e abre outro site.",
  saindo: "Guardando e saindo",
  falhou: {
    titulo: "Seu texto ainda não foi guardado",
    texto: "Escondemos a página para proteger você. O que você escreveu continua aqui. Tente guardar de novo antes de sair.",
    tentar: "Guardar e sair",
    descartar: "Sair e perder o texto",
  },
  falhouTodos: "Não foi possível sair dos outros aparelhos agora. Tente de novo.",
} as const;

export const sessoes = {
  pagina: "Sessões",
  titulo: "Suas sessões",
  proxima: "Próxima",
  passadas: "Sessões passadas",
  semPassadas: "Suas sessões passadas vão aparecer aqui.",
  minutos: (n: number) => `${n} minutos`,
  registros: (n: number) => (n === 1 ? "Ver 1 registro" : `Ver ${n} registros`),
  semRegistros: "Nenhum registro ligado a esta sessão.",
} as const;

export const remarcar = {
  pagina: "Remarcar",
  titulo: "Pedir para remarcar",
  sessaoAtual: "Sessão atual",
  mantem: "Sua sessão continua neste horário até a Mônica confirmar a mudança.",
  escolha: "Horários livres",
  semHorarios: "Nenhum horário livre nos próximos dias. Conte abaixo o que funciona para você.",
  outro: "Outro horário",
  outroRotulo: "Quais dias e horários funcionam para você? Escreva só isso, não escreva nada íntimo aqui.",
  outroExemplo: "Por exemplo: terças depois das 18h.",
  enviar: "Enviar pedido",
  enviando: "Enviando",
  enviado: "Pedido enviado. A Mônica responde por aqui.",
  validacaoEscolha: "Escolha um horário ou toque em \"Outro horário\".",
  validacaoTexto: "Escreva os dias e horários que funcionam para você.",
  naoPode: "Esta sessão não pode ser remarcada por aqui.",
  contraproposta: "A Mônica sugeriu outro horário",
  recado: "Recado da Mônica",
  aceitar: "Aceitar este horário",
  aceitando: "Aceitando",
  aceito: "Sessão remarcada.",
  sugerirOutro: "Pedir outro horário",
  cancelar: "Desistir do pedido",
  confirmarCancelar: {
    titulo: "Desistir do pedido?",
    texto: "Sua sessão continua no horário atual.",
    sim: "Desistir do pedido",
    nao: "Manter o pedido",
  },
  cancelado: "Pedido cancelado. Sua sessão continua no horário atual.",
  voce: "Você pediu",
  situacao: {
    aguardando_clinica: "Esperando a resposta da Mônica",
    aguardando_paciente: "Esperando sua resposta",
    confirmada: "Remarcação confirmada",
    recusada: "Não foi possível remarcar",
    cancelada: "Pedido cancelado",
  },
  verPedido: "Ver o pedido",
  ultimos: "Pedidos de remarcação",
} as const;

export const financeiro = {
  pagina: "Financeiro",
  titulo: "Seus pagamentos",
  texto: "Aqui você acompanha os valores das suas sessões. Para pagar ou tirar dúvidas, fale com a Mônica.",
  pago: "Pago",
  aberto: "Em aberto",
  atrasado: "Em atraso",
  sendo: "sendo",
  emAtraso: "em atraso",
  vazio: "Nenhum valor lançado ainda.",
  sessaoDe: "Sessão de",
  semSessao: "Outro valor",
  vence: "Vence em",
  venceu: "Venceu em",
  pagoAte: "Já pago",
  situacao: { open: "Em aberto", partial: "Pago em parte", settled: "Pago", canceled: "Cancelado", cancelled: "Cancelado" } as Record<string, string>,
} as const;

export const perfil = {
  pagina: "Perfil",
  titulo: "Seu perfil",
  foto: {
    titulo: "Sua foto",
    alt: "Sua foto",
    escolher: "Escolher foto",
    trocar: "Trocar foto",
    remover: "Remover foto",
    enviando: "Enviando a foto",
    ajuda: "JPG, PNG ou WebP, até 5 MB.",
    tipo: "Este arquivo não é uma foto JPG, PNG ou WebP. Escolha outro.",
    grande: "Esta foto passa de 5 MB. Escolha uma menor.",
    salva: "Foto salva.",
    removida: "Foto removida.",
  },
  dados: {
    titulo: "Seus dados",
    nome: "Nome",
    telefone: "Telefone com DDD",
    nascimento: "Data de nascimento",
    email: "E-mail",
    emailAjuda: "O e-mail é o da sua conta e não muda por aqui. Se precisar trocar, fale com a Mônica.",
    salvar: "Salvar meus dados",
    salvando: "Salvando",
    salvos: "Seus dados foram salvos.",
    nomeVazio: "Escreva seu nome.",
    telefoneInvalido: "Escreva o telefone com DDD, como (11) 91234-5678.",
    nascimentoInvalido: "Escreva uma data que já passou.",
  },
  senha: { titulo: "Senha", texto: "Se você entra com o Google, criar uma senha é opcional.", salvar: "Salvar a senha nova", salva: "Senha nova salva." },
  tela: {
    titulo: "Deixe na tela inicial do celular",
    texto: "Assim o Entre Sessões abre com um toque, como os outros aplicativos.",
    iphone: { nome: "iPhone", passos: ["Abra esta página no Safari.", "Toque no botão de compartilhar, o quadrado com uma seta para cima.", "Role a lista e toque em \"Adicionar à Tela de Início\".", "Toque em \"Adicionar\"."] },
    android: { nome: "Android", passos: ["Abra esta página no Chrome.", "Toque nos três pontos, no alto da tela.", "Toque em \"Adicionar à tela inicial\" ou \"Instalar app\".", "Confirme."] },
    nota: "Na primeira vez que abrir pelo ícone, você entra de novo com seu e-mail e senha.",
  },
  termo: { titulo: "Termo", ver: "Ler o termo que você aceitou" },
  sessao: {
    titulo: "Acesso",
    texto: (minutos: number) => `Depois de ${minutos} minutos sem uso, o site sai da sua conta sozinho.`,
    sair: "Sair deste aparelho",
    sairTodos: "Sair de todos os aparelhos",
    confirmar: { titulo: "Sair de todos os aparelhos?", texto: "Você vai precisar entrar de novo em cada um.", sim: "Sair de todos", nao: "Ficar" },
  },
  encerrar: {
    titulo: "Encerrar a conta",
    texto: "Você pode pedir para encerrar a conta e apagar seus registros. A Mônica recebe o pedido e é ela quem conclui. Suas sessões continuam normalmente.",
    botao: "Pedir para encerrar minha conta",
    enviando: "Enviando o pedido",
    enviado: "Pedido enviado. A Mônica vai falar com você.",
    confirmar: {
      titulo: "Pedir para encerrar a conta?",
      texto: "A Mônica recebe um aviso. Sua conta e seus registros continuam aqui até ela concluir.",
      sim: "Enviar o pedido",
      nao: "Manter minha conta",
    },
  },
} as const;
