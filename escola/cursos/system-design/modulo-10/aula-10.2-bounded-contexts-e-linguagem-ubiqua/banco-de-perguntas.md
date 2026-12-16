# Banco de perguntas — Aula 10.2 — Bounded contexts e linguagem ubíqua

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("usar a mesma palavra com sentidos diferentes como sinal de fronteira") e com a ficha do módulo 10.

**1. Conceitos**
- contexto delimitado (*bounded context*): fronteira onde cada palavra tem um sentido só → §2
- modelo; o modelo único inchado → §2
- linguagem ubíqua (por contexto) → §2, A3
- identificador compartilhado como única ligação obrigatória → §2, §3
- esquema do banco; fronteira de time → §4
- porta pública; teste de prontidão → §5

**2. Números e contas**
- modelo que vai de 10 para 80 campos → §2
- campos que um contexto carrega sem usar (total − usados) → A1

**3. Como fazer**
- achar a fronteira: a palavra que muda (método) → §3
- entrevista de três perguntas por área; tabela de campos × quem lê/escreve → A1
- tirar um JOIN entre módulos: porta pública, dados na passagem, cópia local → A2
- provar a fronteira: ferramenta de importações (`import-linter`, `dependency-cruiser`, Packwerk); usuário de banco com permissão só no próprio esquema → A2
- renomear métodos genéricos com nomes do negócio; glossário por contexto → §7, A3

**4. Julgamento**
- contexto é fronteira de modelo, não obrigatoriamente serviço; serviço quando time/carga pedem → §4
- teste de prontidão (três perguntas) → §5
- separar só quando os sentidos divergem → §6

**5. Crenças erradas (e o que as refuta)**
- "contexto = microsserviço" → refuta: três módulos num deploy, esquemas no mesmo banco, já dão quase todo o benefício (§4)
- "três modelos de pedido é duplicação que o DRY condena" → refuta: DRY condena a mesma regra duas vezes; aqui são três regras que dividem um nome (§6)
- "linguagem ubíqua = a mesma língua na empresa inteira" / modelo canônico → refuta: a linguagem é de um contexto (A3)
- "um método genérico `definirPreço` serve para tudo" → refuta: desconto e reajuste são ações diferentes do negócio (§7)
- "separar sempre é melhor" → refuta: se a palavra quer dizer o mesmo, separar só cria tradução (§6)

**6. Casos reais**
- "pedido" no iFood para cliente, restaurante e entregador (comportamento público) → §1, §3
- "limite" num banco: crédito × prevenção a fraude (ilustração) → §3
- Shopify e a ferramenta que confere fronteiras (Packwerk) → A2 (vem da aula 9.4 §4)

**7. Ligações**
- vem de: 10.1 (subdomínios; A4 subdomínio × contexto × serviço), 9.4 (monólito modular, porta pública, verificação automática)
- vai para: 10.3 (descobrir contextos num workshop; eventos), 10.4 (como contextos se relacionam, tradução na fronteira)
- confunde-se com: subdomínio (10.1 A4), serviço (§4), esquema do banco (§4)

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o que é um contexto delimitado e a linguagem ubíqua de um contexto.
- **O2** encontrar fronteiras pela palavra que muda de sentido, com entrevista e tabela de campos.
- **O3** diferenciar contexto de serviço, e modelos diferentes de duplicação.
- **O4** decidir se um módulo está pronto para virar serviço e como tirar uma ligação escondida.
- **O5** criticar fusões de modelos e nomes genéricos propostos por colegas ou pela IA.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Formato: **nº · objetivo · tipo · ponteiro**. O teste da aula (no roteiro) tem 3 perguntas próprias, com ponteiros.

**P1 · O1 · explicar · → §2**
Explique por que um modelo único de "Produto", usado pelo catálogo, pelo estoque e pela logística, tende a ficar cada vez mais difícil de mudar.
- *Gabarito:* cada área acrescenta os campos e regras dela; o modelo cresce (de 10 para 80 campos) e toda mudança para uma área arrisca quebrar as outras. Num contexto delimitado, cada área tem o seu modelo pequeno, e só o identificador é compartilhado.
- *Erro típico:* "fica difícil porque tem muitos campos". O problema não é o número, é que campos de três sentidos diferentes estão acoplados no mesmo lugar.

**P2 · O2 · achar · → §3, A1**
Numa empresa de eventos, você quer saber se "ingresso" é uma palavra com um sentido só. Que três perguntas você faz à bilheteria, à portaria e ao financeiro, e qual resposta mostra a fronteira?
- *Gabarito:* "o que é um ingresso para você?", "o que você faz com ele?", "quando ele acaba, para você?". A fronteira aparece no "quando acaba": para a bilheteria, quando é vendido; para a portaria, quando é lido na entrada; para o financeiro, quando o repasse é feito.
- *Erro típico:* perguntar só "quais campos você usa". Os campos ajudam, mas o ciclo de vida diferente é o sinal mais claro.

**P3 · O2 · calcular · → A1**
O modelo "Pedido" tem 72 campos. A Entrega lê 9 deles, a Cozinha 7 e Pedidos 30; o identificador é o único campo que os três leem. Quantos campos a Entrega carrega sem usar? O que isso sugere?
- *Gabarito:* 72 − 9 = **63** campos que a Entrega carrega e nunca lê (87,5% do modelo). Com só o identificador em comum, o modelo único esconde três modelos: cada um deveria ter o seu, ligados pelo id.
- *Erro típico:* somar 9 + 7 + 30 = 46 e concluir "sobram 26 campos inúteis". A pergunta é o que **cada** contexto carrega sem usar.

**P4 · O2 · interpretar · → A1, §5**
Leia a tabela de campos. Quais contextos aparecem, quais campos são compartilhados, e que problema surgiria se o Suporte também passasse a **escrever** o "plano contratado"?

| Campo | Vendas | Suporte | Faturamento |
|---|---|---|---|
| id do cliente | escreve | lê | lê |
| plano contratado | escreve | lê | lê |
| chamados abertos | — | escreve | — |
| CNPJ e endereço fiscal | — | — | escreve |
| limite de desconto do vendedor | escreve | — | — |

- *Gabarito:* três contextos: Vendas, Suporte e Faturamento, cada um dono dos campos que só ele usa. Compartilhados: o id e o plano, ambos escritos só por Vendas. Se o Suporte também escrevesse o plano, o campo passaria a ter dois donos: uma regra de Vendas (desconto, comissão) e uma de Suporte (troca de plano por reclamação) mexeriam no mesmo dado sem se conhecer. A saída é um dono só: o Suporte pede a troca pela porta pública de Vendas.
- *Erro típico:* concluir que o "plano contratado" compartilhado prova que é tudo um modelo só. Ler o campo do outro não é ser dono dele; dono é quem escreve.

**P5 · O3 · diferenciar · → §4**
Qual a diferença entre um contexto delimitado e um serviço? Dê um exemplo em que existem três contextos e um serviço só.
- *Gabarito:* contexto é fronteira de modelo e de linguagem; serviço é um programa publicado separado. Exemplo: Pedidos, Cozinha e Entrega como três módulos de um monólito modular, num deploy só, cada um com o seu esquema no mesmo banco.
- *Erro típico:* "contexto é o nome que o DDD dá para microsserviço". A fronteira mostra onde cortar; time e carga dizem quando.

**P6 · O3 · refutar · → §6**
Na revisão de código, um colega escreve: "temos `Comanda`, `Corrida` e `PedidoDoCliente`; isso viola o DRY, vamos unificar". Responda.
- *Gabarito:* DRY condena a mesma regra escrita duas vezes. Aqui são três regras diferentes que só dividem um nome (o que preparar; trajeto e ganho; o que foi comprado e pago). Unificar desfaz a fronteira e traz de volta o modelo inchado.
- *Erro típico:* aceitar porque "os três têm `id_pedido` e `itens`". Dividir um identificador não é ter a mesma regra.

**P7 · O4 · decidir · → §5**
O módulo Faturamento: (a) só é chamado pela porta pública, verificado por uma ferramenta; (b) lê a tabela de clientes do módulo Contas com um JOIN; (c) nenhuma operação precisa de transação com outro módulo. Ele pode virar serviço? O que fazer primeiro?
- *Gabarito:* ainda não: falha a segunda pergunta (tabelas só dele). Primeiro, tirar o JOIN: pedir os dados pela porta pública de Contas, ou receber os dados de que precisa e guardar os próprios. Depois, reaplicar o teste.
- *Erro típico:* "duas de três já basta". Com uma resposta errada, trocar a chamada local por rede muda quem chama — a fronteira não está pronta.

**P8 · O4 · decidir · → A2**
A Cozinha só precisa dos itens e das observações quando o pedido é pago, e nunca mais depois disso. Entre "chamar a porta pública de Pedidos toda vez" e "Pedidos entrega os dados na passagem", qual você escolhe, e por quê?
- *Gabarito:* dados na passagem: Pedidos chama `abrir_comanda(id, itens, observações)` uma vez, e a Cozinha guarda a própria comanda. Ela nunca mais depende de Pedidos estar no ar para trabalhar, e o modelo dela fica só com os campos dela.
- *Erro típico:* escolher a porta pública "porque é sempre o dado mais novo". Aqui o dado não muda depois do pagamento; consultar toda vez só cria dependência.

**P9 · O4 · achar · → A2**
Como você prova, de forma automática, que nenhum módulo lê as tabelas de Pedidos por baixo dos panos, no PostgreSQL?
- *Gabarito:* cada módulo conecta com um usuário de banco próprio, com permissão só no seu esquema (por exemplo, `GRANT USAGE ON SCHEMA cozinha TO cozinha_app`, e nada no esquema `pedidos`). Um JOIN escondido falha com "permissão negada" no primeiro teste.
- *Erro típico:* "procuro na revisão de código". Revisão depende de alguém notar; a permissão falha sozinha. (Para importações de código, a ferramenta equivalente é `import-linter`, `dependency-cruiser` ou Packwerk.)

**P10 · O1 · refutar · → A3**
Um gerente propõe um comitê para definir, para toda a empresa, "o que é um cliente", e obrigar todos os sistemas a usar essa definição, "para termos uma linguagem ubíqua". Responda.
- *Gabarito:* a linguagem ubíqua é de **um** contexto, não da empresa. Um "cliente" oficial para todos vira o modelo inchado de novo, com aprovação. Cada contexto define o seu cliente; entre contextos, a fronteira traduz.
- *Erro típico:* aceitar porque "ubíqua" parece querer dizer "em todo lugar da empresa". É em todo lugar **dentro** do contexto.

**P11 · O5 · interpretar · → §7, A3**
No código de um app de assinaturas aparece `assinatura.setStatus("cancelada")` chamado em três lugares: quando o cliente pede cancelamento, quando o pagamento falha três vezes, e quando o suporte encerra por fraude. O que está errado, e como ficaria?
- *Gabarito:* um método genérico esconde três ações diferentes do negócio, com regras diferentes (reembolso, aviso, bloqueio). Ficaria: `cancelarAPedidoDoCliente()`, `suspenderPorFaltaDePagamento()`, `encerrarPorFraude()`, cada um com as próprias regras.
- *Erro típico:* "basta passar o motivo como parâmetro em `setStatus`". O motivo como texto não leva as regras junto; as ações continuam misturadas.

**P12 · O3 · decidir · → §6**
Num sistema de biblioteca, "livro" quer dizer a mesma coisa para o catálogo e para o empréstimo: título, autor e exemplar disponível. Um colega quer criar dois contextos, cada um com o seu modelo de livro. Você aprova?
- *Gabarito:* não. A fronteira se justifica pela palavra que muda de sentido. Se os dois usam a palavra do mesmo jeito, separar só cria tradução sem ganho.
- *Erro típico:* aprovar "porque DDD manda separar". Separar sem palavra que muda é gosto por caixas.

**P13 · O5 · refutar · → §9, §6**
A IA analisou o código e sugere: "as classes `Comanda`, `Corrida` e `PedidoDoCliente` têm 60% dos campos em comum; funda-as em `Pedido` para simplificar". Qual pergunta você faz antes de aceitar, e qual é a resposta provável?
- *Gabarito:* "a palavra quer dizer a mesma coisa nos três lugares?". Não quer: compra, comanda e corrida. Campos parecidos (id, itens) não fazem regras iguais; a fusão desfaz a fronteira.
- *Erro típico:* aceitar pelo percentual de campos iguais. A medida certa é o sentido e as regras, não a sobreposição de nomes.

**P14 · O5 · interpretar · → §9, A1, A3**
Num marketplace, você pediu à IA a tabela de campos de "produto" nos módulos Catálogo, Estoque e Frete. Ela devolveu: Catálogo escreve nome, descrição e fotos; Estoque escreve a quantidade por armazém; Frete só lê peso e dimensões, que o Catálogo escreve. E propôs: "como os três usam produto, crie uma classe Produto única, com todos os campos e um método update(dados) para qualquer mudança". O que a tabela mostra, e o que você faz com a proposta?
- *Gabarito:* a tabela mostra três sentidos de "produto": cada módulo escreve e lê um pedaço diferente, e a única ligação obrigatória é o id do produto (A1). A classe única é a fusão que desfaz a fronteira (§9), e o `update(dados)` é o método genérico que esconde ações diferentes do negócio; cada ação ganha o próprio nome, como "dar entrada no estoque" ou "mudar as dimensões" (A3).
- *Erro típico:* aceitar a classe única "para evitar duplicação". Campos parecidos não querem dizer o mesmo modelo.

### Conferência nos dois sentidos (2026-12-15)

- Toda pergunta aponta seção existente desta aula (§2–§9, A1–A3); nenhuma aponta aula posterior. A2 cita a 10.3 só como "a próxima aula mostra"; nenhuma pergunta depende disso.
- Objetivos cobertos: O1 (P1, P10), O2 (P2, P3, P4), O3 (P5, P6, P12), O4 (P7, P8, P9), O5 (P11, P13, P14).
- Tipos: explicar (P1), calcular (P3), achar (P2, P9), diferenciar (P5), decidir (P7, P8, P12), refutar (P6, P10, P13), interpretar (P4, P11, P14).
- Exercício: os passos 2 e 3 usam A1 (tabela de campos); o passo 4 usa §9 (Com a IA) e A3.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O5 e 13 perguntas. A aula ganhou as partes A1 (entrevista de três perguntas e tabela de campos), A2 (tirar uma ligação escondida: porta pública, dados na passagem, cópia local; provar com ferramenta de importações e com permissão por esquema no PostgreSQL) e A3 (linguagem ubíqua é por contexto; modelo canônico; métodos genéricos). Teste com ponteiros; a resposta 2 deixou de citar "evento" como saída (o conceito só chega na 10.3) e passou a apontar A2. Narração sem mudança (850 palavras).
- **2026-12-15 (Aprofundando narrado, decisão do dono):** a antiga leitura "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (TELA + NARRAÇÃO, partes A1, A2… com os mesmos números); sem teto de tempo. Os ponteiros `→ An` continuam válidos; nenhuma pergunta mudou.
- **Lacunas que ficaram:** nenhum caso real datado com fonte pública de "modelo único inchado"; os exemplos seguem ilustrativos.
- **2026-12-15 (ordem nova; Com a IA como demonstração, decisão do dono):** a seção Com a IA (§9) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os erros típicos antigos continuam nela. Nova pergunta P14 (interpretar a saída da IA no nível aprofundado). Banco com 14 perguntas; os ponteiros antigos para a seção Com a IA continuam válidos.
