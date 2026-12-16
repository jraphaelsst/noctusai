# Banco de perguntas — Aula 10.3 — Event Storming na prática

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("descobrir eventos, comandos e contextos num workshop") e com a ficha do módulo 10.

**1. Conceitos**
- Event Storming (Brandolini; formatos visão geral e processo) → §2, A1
- evento de domínio (no passado) → §2
- comando, ator, política, sistema externo, ponto de dúvida → §2
- modelo de leitura (o que o ator olha para decidir) → A2
- caminho feliz × infeliz → §4
- evento de domínio × evento técnico → §6, A4
- eventos-marco → A1

**2. Números e contas**
- tempo entre dois eventos (tempo de aceite) e mediana → A3
- taxa de um evento infeliz sobre um evento-base → A3
- tempo e tamanho do workshop (valores de exemplo) → §5, A1

**3. Como fazer**
- conduzir: preparação, tempestade, linha do tempo, marcos, peças, caminho infeliz, dúvidas, contextos, depois → A1
- nomear: evento no passado, comando no imperativo, política "sempre que…, então…" → A2
- achar contextos onde a linguagem muda → §3
- transformar a parede em tabela de eventos gravada na mesma transação → §4, A3
- reescrever evento técnico em evento de domínio (três testes) → A4
- preparar com a IA e conferir os vícios → §8

**4. Julgamento**
- quando o workshop paga (processo longo, várias áreas) e quando é exagero (cadastro simples) → §5
- quem escreve os eventos (o negócio) e quem conduz → §5, A1
- o resultado é hipótese; revisar faz parte → §5, §6
- broker só quando o evento atravessa processos ou times → §6

**5. Crenças erradas (e o que as refuta)**
- "Event Storming é para quem vai usar mensageria" → refuta: é ferramenta de descoberta; o curso grava eventos na mesma transação (§6)
- "evento é qualquer mudança no banco" → refuta: "registro atualizado" não diz nada ao negócio nem mede nada (§6, A4)
- "a parede do caminho feliz basta" → refuta: as regras de verdade moram nos desvios (§4)
- "a parede é a planta final" → refuta: o caso das apostas, "concurso" não era contexto próprio (§6)
- "o dev escreve os eventos, o negócio confere" → refuta: quem vive o negócio escreve; quem programa pergunta e ordena (§5)

**6. Casos reais**
- workshop do delivery (simulado) → §3, §4
- sistema de apostas e o "concurso" revisto (conselho de E1) → §6

**7. Ligações**
- vem de: 10.2 (a palavra que muda marca a fronteira), 3.3 (transação: gravar o evento junto com o dado)
- vai para: 10.4 (como os contextos se relacionam), módulos 12 e 13 (eventos gravados, broker quando atravessa processos)
- confunde-se com: comando × evento; política × comando; evento de domínio × evento técnico; diagrama de fluxo de telas

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar cada peça da parede (evento, comando, ator, política, sistema externo, ponto de dúvida, modelo de leitura).
- **O2** diferenciar evento de comando, política de comando, e evento de domínio de evento técnico.
- **O3** conduzir um workshop e encontrar candidatos a contexto na parede.
- **O4** calcular métricas do negócio a partir de uma tabela de eventos.
- **O5** decidir quando o workshop vale a pena e cobrar o caminho infeliz.
- **O6** criticar listas de eventos (de colegas ou da IA) e a crença de que Event Storming é só para mensageria.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Formato: **nº · objetivo · tipo · ponteiro**. O teste da aula (no roteiro) tem 3 perguntas próprias, com ponteiros.

**P1 · O1 · explicar · → §2**
Explique por que os eventos da parede são escritos no passado.
- *Gabarito:* no passado, o cartão vira um fato do negócio que já aconteceu ("Consulta remarcada"); isso obriga o grupo a pensar no que acontece, não em telas ou botões. E fatos podem ser ordenados numa linha do tempo.
- *Erro típico:* "é só uma convenção de estilo". O tempo verbal muda o que o grupo discute: fatos em vez de funcionalidades.

**P2 · O2 · diferenciar · → §2, A2**
Numa clínica, classifique cada cartão e corrija o nome se precisar: "Agendar consulta", "Consulta agendada", "Paciente", "Sempre que a consulta for agendada, envie lembrete 24 h antes", "Sistema do convênio".
- *Gabarito:* comando (imperativo, certo); evento (passado, certo); ator; política ("sempre que…, então…"); sistema externo. Nenhum precisa de correção.
- *Erro típico:* chamar a política de comando porque "ela manda enviar". Comando é intenção de um ator; política é reação automática a um evento.

**P3 · O2 · refutar · → §6, A4**
Um colega diz: "evento é qualquer mudança no banco, então 'Paciente atualizado' é um bom evento". Responda.
- *Gabarito:* é um evento técnico: diz o que aconteceu com o registro, não no negócio. "Paciente atualizado" pode ser "Endereço do paciente corrigido", "Convênio do paciente trocado" ou "Paciente marcado como inativo", com regras diferentes. Teste: alguém do negócio diria a frase? Dá para medir algo com ela?
- *Erro típico:* aceitar porque "é verdade que o paciente foi atualizado". Verdade não basta; o evento precisa dizer o fato do negócio.

**P4 · O3 · achar · → §3**
A parede de uma escola de idiomas tem, da esquerda para a direita: "Matrícula feita", "Mensalidade paga", "Turma montada", "Professor alocado", "Aula dada", "Presença registrada", "Certificado emitido". Onde a linguagem muda, e quais contextos você propõe?
- *Gabarito:* no começo se fala de matrícula e pagamento (Matrículas e Financeiro); no meio, de turma, professor e aula (Pedagógico ou Turmas); no fim, de presença e certificado (Acadêmico ou Certificação). Candidatos: Matrículas, Financeiro, Turmas e Certificação. É hipótese para revisar.
- *Erro típico:* um contexto por evento. O contexto aparece onde muda o vocabulário, não a cada cartão.

**P5 · O3 · decidir · → A1, §5**
Você vai conduzir o primeiro workshop de uma transportadora. O diretor de TI quer escrever os eventos sozinho, antes, "para ganhar tempo", e mostrar a parede pronta ao pessoal da operação. O que você propõe?
- *Gabarito:* não. Quem vive o negócio escreve os eventos, todos ao mesmo tempo, na tempestade; quem programa pergunta, ordena e anota dúvidas. Uma parede pronta só confirma o que o TI já sabe e esconde os desvios que a operação conhece.
- *Erro típico:* aceitar porque economiza horas. As horas economizadas são justamente as que pagariam o workshop.

**P6 · O4 · calcular · → A3**
Para cinco pedidos, o "Pagamento aprovado" e o "Pedido aceito pelo restaurante" aconteceram com estas diferenças: 3 min, 2 min, 11 min, 4 min, 3 min. Qual a mediana do tempo de aceite? E a média? Qual descreve melhor o restaurante?
- *Gabarito:* ordenando: 2, 3, 3, 4, 11 → mediana **3 min**. Média = 23 ÷ 5 = **4,6 min**. A mediana descreve melhor o caso típico; o pedido de 11 min puxa a média e merece ser olhado à parte (pior caso).
- *Erro típico:* tomar a média como "o tempo do restaurante". Um caso ruim distorce a média; olhe a mediana e os piores casos.

**P7 · O4 · calcular · → A3**
Num mês, houve 2.400 eventos "Pedido pronto" e 60 eventos "Nenhum entregador encontrado". Qual a taxa de pedidos sem entregador? Que evento a parede precisava ter para essa conta existir?
- *Gabarito:* 60 ÷ 2.400 = **2,5%**. A conta só existe porque o evento do caminho infeliz "Nenhum entregador encontrado" foi para a parede e virou linha gravada.
- *Erro típico:* dividir por todos os pedidos feitos. A base é quem chegou a precisar de entregador (os prontos).

**P8 · O4 · interpretar · → A3**
A tabela de eventos mostra, para o pedido 1.207: "Pedido feito 20:10", "Pagamento aprovado 20:10", "Pedido pronto 20:40". Não existe "Pedido aceito pelo restaurante", mas o pedido está no banco com status "aceito". O que provavelmente aconteceu, e como evitar?
- *Gabarito:* o status foi gravado e o evento não: a gravação do evento estava numa operação separada, e algo falhou entre as duas (ou o código esqueceu). O histórico mente. A correção é gravar o evento na mesma transação que muda o status (aula 3.3 §2).
- *Erro típico:* "o restaurante não aceitou". O status diz que aceitou; o que falta é o fato gravado.

**P9 · O5 · decidir · → §5**
Uma ONG quer um sistema com três telas de cadastro de voluntários e um relatório. Alguém sugere um Event Storming de um dia inteiro com oito pessoas. Você recomenda?
- *Gabarito:* não. Para um sistema simples, com poucas telas de cadastro, o workshop é exagero. Ele paga quando o processo é longo, atravessa várias áreas e ninguém sozinho conhece tudo.
- *Erro típico:* "sempre vale descobrir o domínio". Vale, mas o custo (horas de gente experiente) precisa ter retorno.

**P10 · O5 · decidir · → §4**
A parede do processo de reembolso de um plano de saúde tem nove eventos, todos de sucesso. Faltam 40 minutos. Como você usa esse tempo?
- *Gabarito:* em cada evento, perguntar "e se não acontecer?": "Documento recusado", "Prazo de análise vencido", "Reembolso negado", "Pagamento do reembolso falhou". É ali que moram as regras de verdade (quem avisa, em quanto tempo, o que se devolve) e a maior parte dos pontos de dúvida.
- *Erro típico:* acrescentar mais eventos de sucesso para "completar o fluxo". O fluxo feliz já está claro; o valor está nos desvios.

**P11 · O1 · explicar · → A2**
O que é um modelo de leitura, e por que escrever esse cartão revela trabalho que ninguém tinha listado?
- *Gabarito:* é a informação que o ator olha para decidir o comando (o restaurante vê a lista de pedidos esperando e então aceita). Cada modelo de leitura é uma tela, um relatório ou uma consulta que alguém precisa construir.
- *Erro típico:* confundir com o evento ("lista de pedidos" é um fato?). Não é fato; é o que se olha antes de agir.

**P12 · O6 · refutar · → §6**
Um colega diz: "não vamos usar fila de mensagens neste projeto, então Event Storming não serve para nós". Responda.
- *Gabarito:* Event Storming é uma ferramenta de descoberta do negócio, útil mesmo sem mensageria. No curso, os eventos são gravados na mesma transação do dado; um intermediário de mensagens só entra quando o evento atravessa processos ou times.
- *Erro típico:* concordar porque "evento" lembra fila. O evento da parede é um fato do negócio, não uma mensagem num broker.

**P13 · O6 · interpretar · → §8, A4**
A IA devolveu para um fluxo de assinatura: "AssinaturaCriada, AssinaturaAtualizada, StatusAlterado, PagamentoProcessado". Aponte os dois vícios e reescreva a lista.
- *Gabarito:* (1) cara de banco: "AssinaturaAtualizada" e "StatusAlterado" não dizem o fato; viram, por exemplo, "Plano trocado", "Assinatura cancelada pelo cliente". (2) só caminho feliz: faltam "Pagamento recusado", "Assinatura suspensa por falta de pagamento", "Período de teste encerrado sem conversão". "PagamentoProcessado" vira "Pagamento aprovado".
- *Erro típico:* corrigir só os nomes e esquecer os eventos de falha.

**P14 · O6 · interpretar · → §8, A3, A4**
Numa clínica, a IA leu o código e devolveu: eventos "ConsultaSalva", "ConsultaAtualizada" e "StatusConsultaAlterado" (agendada → confirmada → realizada ou faltou); e a conta "taxa de faltas do mês = 45 faltas ÷ 1.200 consultas agendadas = 3,75%". A clínica quer a taxa de faltas entre as consultas cujo horário já passou (realizadas ou faltas): 900 no mês. Reescreva os eventos e corrija a conta.
- *Gabarito:* eventos de domínio: "Consulta agendada", "Consulta confirmada pelo paciente", "Consulta realizada", "Paciente faltou"; "ConsultaSalva" e "ConsultaAtualizada" falam do registro e saem (A4: alguém do negócio diria a frase? qual mudança, e por quê?). Conta: 45 ÷ 900 = **5%**. O denominador é quem podia ter faltado, como a taxa sem entregador divide pelos "Pedido pronto" (A3).
- *Erro típico:* aceitar os 3,75%, que dividem também por consultas futuras e canceladas e fazem a falta parecer menor.

### Conferência nos dois sentidos (2026-12-15)

- Toda pergunta aponta seção existente desta aula (§2–§8, A1–A4) ou a aula 3.3 §2 (anterior); nenhuma aponta aula posterior.
- Objetivos cobertos: O1 (P1, P11), O2 (P2, P3), O3 (P4, P5), O4 (P6, P7, P8), O5 (P9, P10), O6 (P12, P13, P14).
- Tipos: explicar (P1, P11), calcular (P6, P7), achar (P4), diferenciar (P2), decidir (P5, P9, P10), refutar (P3, P12), interpretar (P8, P13, P14).
- Exercício: os passos 2 a 4 têm o "como" em A1 (conduzir) e A2 (nomear); o passo 5 usa §8 (Com a IA).

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 13 perguntas. A aula ganhou as partes A1 (conduzir o workshop: preparação, passos, eventos-marco, o depois; formatos visão geral × processo), A2 (cores do workshop real; o modelo de leitura; como nomear cada cartão), A3 (da parede à tabela de eventos gravada na mesma transação; tempo de aceite, mediana e taxa sem entregador) e A4 (evento de domínio × técnico, três testes). Teste com ponteiros. Narração sem mudança (824 palavras). Nenhum erro de precisão encontrado no conteúdo existente.
- **2026-12-15 (Aprofundando narrado, decisão do dono):** a antiga leitura "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (TELA + NARRAÇÃO, partes A1, A2… com os mesmos números); sem teto de tempo. Os ponteiros `→ An` continuam válidos; nenhuma pergunta mudou.
- **Lacunas que ficaram:** tamanho do grupo e tempos do A1 são valores de exemplo. O formato "desenho de software" (agregados) ficou fora de propósito.
- 2026-12-15 — checagem de fatos: 2 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados) — data (2013) e cores do Brandolini; fontes na ficha
- **2026-12-15 (ordem nova; Com a IA como demonstração, decisão do dono):** a seção Com a IA (§8) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os erros típicos antigos continuam nela. Nova pergunta P14 (interpretar a saída da IA no nível aprofundado). Banco com 14 perguntas; os ponteiros antigos para a seção Com a IA continuam válidos.
