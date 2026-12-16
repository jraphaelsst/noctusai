# Módulo 10 — Decompor sistemas: domínio e fronteiras

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 3 · Arquiteto |
| Objetivo do módulo | Ao final, o aluno decompõe um sistema pelo negócio: acha o core (10.1), traça fronteiras onde a linguagem muda (10.2), descobre eventos e contextos num workshop (10.3), liga contextos sem contaminar um com o modelo do outro (10.4) e organiza o núcleo para que banco, framework e fornecedor sejam detalhes trocáveis (10.5). |
| Pré-requisito | Módulo 9 (em especial 9.4, monólito modular primeiro) · Aula 0.5 (KISS e YAGNI) · Aula 3.3 (transações e restrições) |
| Aulas | 5 (numeração final 10.1 a 10.5; as mudanças G1 a G15 da grade não mexem neste módulo) |
| Duração total de narração | ≈ 55,2 min de roteiro (soma das fichas: 2.035 + 1.752 + 1.824 + 1.947 + 2.094 = 9.652 palavras a ~175 palavras/min, com as seções "Aprofundando" e "Com a IA" de cada aula), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15); antes da demonstração com a IA (2026-12-15), ≈ 49,0 min (8.567 palavras); antes da mudança de 2026-12-15, ≈ 25,4 min (4.439 palavras) |
| Aplicações de referência | iFood (10.1, 10.2) · workshop do delivery, simulado (10.3) · integração com gateway de pagamento (10.4) · troca de gateway de pagamento no clone, com banco trocável em segundo (10.5) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | Canal do especialista (E1) (ver "Fontes do especialista (E1)" abaixo) · S3 L05 (lacunas G11, G12, G13; insights I2-10 a I2-29) · Khononov, *Learning Domain-Driven Design* (2021), lido antes de Evans · Evans, *Domain-Driven Design* (2003) · Brandolini, *Introducing EventStorming* · Cockburn, "Hexagonal Architecture" (2005) · Martin, *Clean Architecture* (2017) |
| Fio condutor | o app de delivery visto pelo negócio: as ilhas (10.1), as salas onde "pedido" muda de sentido (10.2), a parede de eventos que revela as salas (10.3), o tradutor na porta do pagamento (10.4) e a tomada que aceita qualquer gateway (10.5) |
| Projeto-espinha | o exercício da 10.5 fecha o módulo: o projeto do aluno (padrão: a loja do aluno) ganha **mapa de subdomínios e contextos e a porta do gateway de pagamento com Fake + Real** (mais a fábrica e um invariante no lugar certo), fechando com uma frase de decisão e um número |
| Próximo módulo | 11 · Dados distribuídos I: replicação e particionamento |
| Status | roteiros v0 das 5 aulas prontos (2026-12-04); revisão de conteúdo e enriquecimento em 2026-12-05 (aplicada por recomendação, dono avalia); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [10.1](aula-10.1-dominio-e-subdominios/roteiro.md) | Domínio e subdomínios (core, suporte, genérico) | achar o coração do negócio; construir o core, comprar o genérico (com conciliação), fazer o suporte simples; a classificação decide o estilo do código | ~11,6 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [10.2](aula-10.2-bounded-contexts-e-linguagem-ubiqua/roteiro.md) | Bounded contexts e linguagem ubíqua | a palavra que muda de sentido marca a fronteira; contexto é fronteira de modelo, não obrigatoriamente serviço; teste de prontidão para virar serviço | ~10,0 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [10.3](aula-10.3-event-storming-na-pratica/roteiro.md) | Event Storming na prática | eventos no passado, comandos, atores, políticas e dúvidas numa parede; o caminho infeliz; os contextos aparecem onde a linguagem muda | ~10,4 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [10.4](aula-10.4-context-map-e-camada-anticorrupcao/roteiro.md) | Context map e camada anticorrupção | parceria, cliente-fornecedor, conformista e anticorrupção (e o espelho: serviço aberto); adaptador × camada anticorrupção; três vazamentos clássicos | ~11,1 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [10.5](aula-10.5-arquitetura-limpa-e-hexagonal/roteiro.md) | Arquitetura limpa e hexagonal (visão de arquiteto) | a dependência aponta para dentro; a porta é do núcleo e tem o nome da necessidade dele; quando criar porta; o contrato (suíte única no Fake e no real); onde mora o invariante | ~12,0 min | v0 | não produzida (fase de conteúdo, sem mídia) |

## Termos que o módulo introduz

domínio · subdomínio (core, suporte, genérico) · DDD · churn · contexto delimitado
(*bounded context*) · linguagem ubíqua · modelo · esquema do banco · fronteira de time ·
Event Storming · evento de domínio · comando · ator · política · sistema externo · ponto de
dúvida (*hotspot*) · context map · parceria · cliente-fornecedor · conformista · camada
anticorrupção · padrão adaptador · webhook · arquitetura hexagonal (portas e adaptadores) ·
arquitetura limpa · núcleo · porta · adaptador · Fake · fábrica · inversão de dependência ·
invariante · entidade rica · caso de uso · conciliação · porta pública (de um módulo) · teste de prontidão · caminho feliz / caminho infeliz · serviço aberto com linguagem publicada · estado desconhecido · contrato (de uma porta) · pré-condição · pós-condição · suíte de contrato · mock. A definição de cada um está no glossário da aula
que o apresenta.

## Decisões do módulo

- 2026-12-04: Khononov antes de Evans como leitura do módulo (mapa v2, decisão #10); a classificação de subdomínios e os padrões de integração seguem a versão dele.
- 2026-12-04: 10.5 usa a **troca de gateway de pagamento** como exemplo principal e o banco trocável em segundo (mapa v2, decisão #12): troca de fornecedor acontece, troca de banco quase nunca.
- 2026-12-04: ⚠ precisão ensinada na 10.5: **a porta pertence ao núcleo** (o fonte resume hexagonal como "inversão de dependência + adaptador" sem dizer onde mora a interface); `Protocol` (ou uma interface) + função fábrica bastam, contêiner de injeção é opcional; Fake preferido a mock, com teste de contrato rodando igual contra Real e Fake.
- 2026-12-04: regra ensinada na 10.5 para resolver a contradição do fonte entre YAGNI (gateway trocável como capacidade especulativa) e inversão de dependência ("se nunca vai trocar, o embrulho basta"): **crie uma porta quando ela embrulha IO que você não controla e já tem 2 implementações hoje, o Fake contando como uma** (mapa v2, decisão #37).
- 2026-12-04: "ensinar os dois" na 10.5: entidade rica (posição do fonte; o serviço como sinal de entidade anêmica) × camada de serviços + restrições do banco, com a regra **"o invariante mora onde todo caminho de escrita passa"**: um só escritor orientado a objetos → entidade; vários escritores no mesmo banco (API, tarefas, scripts, outros serviços) → banco, com a entidade dando as mensagens de erro.
- 2026-12-04: ⚠ precisão na 10.2: contexto delimitado é fronteira de modelo e de linguagem, não obrigatoriamente serviço; começa como módulo do monólito modular, com esquema próprio no mesmo banco.
- 2026-12-04: ⚠ precisão na 10.3: Event Storming é ferramenta de descoberta, útil mesmo sem mensageria; o fonte coloca o broker no centro de quase toda comunicação, o curso mantém "eventos gravados na mesma transação; broker só quando atravessa processos ou times" (mapa v2, decisão #26; aprofundado na 13.5).
- 2026-12-04: 10.4 separa o padrão adaptador (muda a forma da chamada) da camada anticorrupção (traduz conceitos: estados, erros, eventos), usando a ponte do vídeo do adaptador; o embrulho do gateway do vídeo de inversão de dependência entra como "semente" da camada.
- 2026-12-04: as pontes de padrões e SOLID (adaptador, fachada, getters e setters, Demeter, Liskov) entram com até 1 min cada, só onde servem ao raciocínio de arquiteto; o resto fica no apêndice "Leitura recomendada".
- 2026-12-05: revisão de conteúdo e enriquecimento das 5 aulas (aplicada por recomendação, dono avalia). Contribuições: 10.1 comprar ≠ esquecer (conciliação) e "a classificação decide o estilo do código" (Khononov, cap. 10); 10.2 teste de prontidão para virar serviço (porta pública verificada por máquina, tabelas só do módulo, nenhuma transação entre módulos) e "três modelos não é a duplicação que o DRY condena"; 10.3 o caminho infeliz e "cada evento da parede vira uma linha gravada na mesma transação"; 10.4 serviço aberto com linguagem publicada e os três vazamentos clássicos da camada anticorrupção; 10.5 a porta tem o nome da necessidade do núcleo e o contrato (pré, pós, invariante) como uma suíte única rodando no Fake e no real. Perguntas do teste reescritas como cenários de decisão.
- 2026-12-05: ⚠ precisão na 10.4: na tabela de tradução da tela, "canceled" do gateway é **cancelado**, não recusado (a recusa vem do erro `card_declined`); o valor é inteiro em centavos, nunca ponto flutuante.
- 2026-12-05: bloco **"Com a IA"** (≈ 30 s, entre "Da prática" e "Fechamento") nas 5 aulas, aplicado por recomendação (dono avalia): o que pedir à IA em cada tema e os erros típicos que o aluno precisa pegar (crítico tratado como core e um microsserviço por subdomínio; fundir modelos de contextos diferentes "para remover duplicação"; eventos com cara de banco e só o caminho feliz; caso padrão da tradução devolvendo sucesso e dinheiro em ponto flutuante; mock no lugar de Fake, Fake que sempre aprova e tipos do fornecedor na assinatura da porta).
- 2026-12-15: **revisão 2, destrinchar antes de perguntar** (skill `escola-conteudo-e-perguntas`, aplicada por recomendação, dono avalia): cada aula ganhou `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos, 13 a 14 perguntas com gabarito comentado e erro típico, nos 7 tipos) e a seção "Para aprofundar" no roteiro (10.1 A1–A4: tabela das quatro perguntas, construir × comprar, conciliação na prática, subdomínio × contexto × serviço; 10.2 A1–A3: entrevista e tabela de campos, tirar e provar a ausência de uma ligação escondida, linguagem ubíqua por contexto; 10.3 A1–A4: conduzir o workshop, cores e modelo de leitura, da parede à métrica, evento de domínio × técnico; 10.4 A1–A4: tabela de tradução Stripe × Mercado Pago, montante × jusante e núcleo compartilhado, achar o vazamento, webhooks; 10.5 A1–A4: suíte de contrato em código, ferramenta do banco por invariante, conta Fake × real, inversão × injeção × contêiner). Testes com ponteiros. ⚠ precisões: 10.4, a narração dizia que Stripe e Mercado Pago mandam "valores em centavos" (o Mercado Pago manda reais com casas decimais; virou "valores num formato próprio"); 10.5, a resposta do teste deixava entender que um `CHECK` garante "confirmado não muda de valor" (pede gatilho); 10.2, a resposta do teste citava "evento" antes da 10.3. Objetivos das aulas sem mudança; narração sem mudança, exceto +1 palavra na 10.4.
- 2026-12-15: **"Para aprofundar" virou a seção narrada "Aprofundando"** (decisão do dono): a aula tem o conteúdo inteiro, primeiro o básico, depois o aprofundamento, tudo narrado (TELA + NARRAÇÃO), em partes A1, A2… com os mesmos números (os ponteiros `→ An` do banco continuam válidos). Não existe mais teto de 6 min nem leitura fora do vídeo; aula longa ganha capítulos e checagens. Narração do Aprofundando: 10.1 +913 palavras; 10.2 +692 palavras; 10.3 +787 palavras; 10.4 +870 palavras; 10.5 +876 palavras. Produção de vídeo adiada: fase de conteúdo, sem mídia. Diário do aluno pergunta se a parte "Aprofundando" ficou clara.
- 2026-12-15: **ordem da aula Da prática → Aprofundando → Com a IA; Com a IA vira demonstração** (decisão do dono, METODOLOGIA §3): a seção Com a IA, agora a última antes do fechamento, demonstra a aula com um assistente de IA (o curso mostra o Claude Code) em duas partes: IA1, o básico com a IA (o pedido na tela, a resposta, o que confere e o que não), e IA2, aprofundando com a IA (partes do Aprofundando aplicadas com a IA e os erros típicos dela nesse nível, que o aluno pega na revisão). Os erros típicos antigos continuam. Cada banco ganhou 1 pergunta de interpretar a saída da IA. Nenhuma parte A dependia do Com a IA antigo; corrigida uma referência de numeração velha na 10.2 (A3 citava a "seção oito"; o método genérico está na seção sete, Da prática). Narração do módulo: 8.567 → 9.652 palavras.
- 2026-12-04: no Event Storming, a tela usa rótulo + ícone por tipo de cartão e as cores da linha do curso; as cores de post-it do workshop real (Brandolini) são só mencionadas na narração, para não abrir seis cores novas na paleta.

## Peças novas propostas

Nenhuma. O módulo usa peças registradas e elementos de cena sem cor própria:
- **Banco de dados** (10.2, 10.5) e **Servidor (API)** (10.5), já registrados ou propostos;
- **sala de contexto** (10.2 a 10.4): retângulo com parede contínua em tinta e rótulo, não é peça;
- **cartões do Event Storming** (10.3): rótulo + ícone sobre o papel, sem cor nova;
- **hexágono do núcleo** e **tomada/porta** (10.5): tinta e linha;
- **sistema externo / gateway externo** (10.3, 10.4): caixa contornada cinza com rótulo. Não confundir com a variante **Gateway** (de Servidor), que é o gateway de API do módulo 14.

## Aplicações de referência

| Aula | Aplicação | Tipo | Como a aula usa |
|---|---|---|---|
| 10.1 | iFood | real | pedido e entrega (core), pagamento, login e nota (genéricos), cadastro de restaurante e cardápio (suporte) |
| 10.2 | iFood · banco | real | "pedido" para cliente, restaurante e entregador; "limite" para crédito e para prevenção a fraude |
| 10.3 | workshop do delivery | simulado | a linha do tempo do pedido ao entregue, com comandos, políticas, um ponto de dúvida e os quatro contextos |
| 10.4 | gateway de pagamento (Stripe, Mercado Pago) | real | a tabela de tradução de estados, erros e valores na camada anticorrupção |
| 10.5 | clone com gateway trocável · banco trocável | real (clone) | a tomada "pagamento" com Stripe, Mercado Pago e Fake, escolhidos por uma fábrica |

Nomes de empresas aparecem só na narração; a tela desenha formas genéricas.

## Fontes do especialista (E1)

`E1:V44` (10.1, 10.2, 10.5) · `E1:V10` (10.1) · `E1:V42` (10.2, 10.5) ·
`E1:V21` (10.3) · `E1:V23` (10.3) · `E1:V45` (10.4, 10.5) · `E1:V62`
(10.4, 10.5) · `E1:V60` (10.5) · `E1:V37` (10.5) · `E1:V54` (10.5) ·
`E1:V47` (10.5). Timestamps na ficha de cada aula. Tudo em paráfrase nossa, nenhuma
citação.
