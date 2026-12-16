# Banco de perguntas — Aula 0.3 — Arquitetura é comportamento

> Documento interno do curso (não exibido ao aluno como está). Feito pela skill
> `escola-conteudo-e-perguntas` na revisão 2 (2026-12-15). Ponteiros: `→ §n` é a seção n do
> `roteiro.md`; `→ An` é a parte n da seção "Aprofundando" do roteiro; `→ aula 0.n §m` é aula anterior.

## Mapa do assunto

Comparado com a linha da 0.3 na `GRADE.md` ("listar as 4 situações que um arquiteto examina:
crescer, falhar, sofrer pressão, evoluir"), com o DDIA cap. 1 (defeito × falha; carga) e com
Release It! (timeouts, degradação).

**1. Conceitos**
- arquitetura é comportamento, não o desenho → §1
- as quatro situações: cresce, falha, sofre pressão, evolui → §2
- crescer (devagar) × pressão (pico, de uma vez) → §2
- defeito (uma peça) × falha (o usuário sem atendimento) → §2, glossário
- degradação graciosa → §3
- lento é pior que cair; timeout → §3, A1
- os três planos B: degradar, esperar, parar → A2
- cada passo move o gargalo: máquina maior, balanceador, cópias de leitura e cache, fila → §4
- escalar na vertical × na horizontal → A3
- onde gastar esforço: dinheiro, pagamento, integração crítica → §5, §6

**2. Números e contas**
- "dez vezes mais usuários"; "mil × um milhão" → §2
- "os pedidos triplicam em quinze minutos" → §3
- pedidos por segundo ≈ pedidos ao mesmo tempo ÷ tempo de cada pedido → A1
- o efeito do timeout na conta → A1
- leitura de uso: 100% = um núcleo; 400% numa máquina de 4 núcleos → A3

**3. Como fazer**
- aplicar as quatro situações a um app → §3, Exercício
- pôr timeout em toda chamada a outro serviço e escolher o plano B → §3, A1, A2
- achar o gargalo: peça perto do limite, tempo subindo com a carga; painel, `top`, conexões do banco → A3
- prever o próximo gargalo depois de cada passo → §4
- pedir à IA a lista de dependências com "cai" e "fica lenta" → §8

**4. Julgamento**
- a máquina maior é simples e dura mais do que parece, mas tem teto e é ponto único → §4
- cópias de leitura aliviam leituras, não gravações, e podem atrasar → §4
- só dar o próximo passo quando medir que precisa → §4
- preparar para tudo custa caro; gastar onde o erro custa caro → §5, §6
- qual plano B para cada dependência → A2

**5. Crenças erradas** (com o caso que a refuta)
- "se funciona na terça à tarde, está pronto" → o teste vem no pico e na falha (§1)
- "um defeito numa peça derruba tudo" → bons sistemas impedem que um defeito vire falha (§2)
- "lento é melhor que fora do ar" → a conta do A1: de 500 para 10 pedidos por segundo
- "mais cópias do servidor resolvem o pico" → o gargalo pula para o banco (§4)
- "cópias de leitura aliviam o banco em tudo" → as gravações continuam no principal (§4)
- "configuração errada é coisa de empresa pequena" → o caso do S3 em 2017 (A4)
- "microsserviços resolvem lentidão" → sem medir o gargalo, é a solução grande no escuro (§8)

**6. Casos reais**
- o app de delivery na sexta à noite (ilustrativo) → §3
- a escada de crescimento de um app genérico → §4
- a queda do S3 na região do Norte da Virgínia, 28/02/2017 (relatório público da AWS) → A4

**7. Ligações**
- vem de: 0.1 (as três perguntas; a fila; "cobrar, não"), 0.2 (cópia que atrasa), 00.3 (requisitos não funcionais)
- vai para: 0.4 (o custo de cada passo é um trade-off), 0.5 (medir antes de escolher), 1.2 (quantos pedidos ao mesmo tempo), 6.3–6.5 (gargalo, vertical × horizontal, balanceador), 7.1 e 7.4 (falha × defeito; degradação, retry, disjuntor), 11 (réplicas)
- confunde-se com: crescer × pressão; defeito × falha; cair × ficar lento

## Objetivos

Ao final, o aluno consegue…

- **O1** explicar por que arquitetura é comportamento e diferenciar as quatro situações (crescer × pressão). *(mapa 1, 5)*
- **O2** diferenciar defeito de falha e explicar a degradação graciosa, inclusive com um caso real. *(mapa 1, 6)*
- **O3** calcular o efeito de uma dependência lenta na capacidade e explicar por que o timeout resolve. *(mapa 2, 3)*
- **O4** decidir o plano B de cada dependência (degradar, esperar ou parar). *(mapa 1, 4)*
- **O5** explicar "cada passo move o gargalo" e prever o próximo gargalo. *(mapa 1, 4)*
- **O6** encontrar o gargalo lendo sinais de uso. *(mapa 2, 3)*
- **O7** decidir onde vale gastar esforço de arquitetura. *(mapa 4)*
- **O8** criticar uma resposta da IA que esquece o "fica lenta" ou propõe a solução grande sem medir. *(mapa 3, 5)*

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Os números
das perguntas são diferentes dos exemplos da aula. Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · diferenciar · → §2**
Um app de ingressos passa de 20 mil para 200 mil usuários ao longo de um ano. No mesmo app, a venda de um festival abre às 10h e 150 mil pessoas entram em cinco minutos. Qual situação é cada uma, e por que a diferença importa?
- *Gabarito:* a primeira é crescer: a carga aumenta devagar e dá tempo de adaptar. A segunda é pressão: o pico chega de uma vez, sem tempo de reagir. Um sistema pode aguentar o crescimento e cair no pico, se não foi preparado para a carga chegar toda junta.
- *Erro típico:* chamar as duas de "crescer" porque nas duas há mais usuários. O que separa é a velocidade com que a carga chega.

**P2 · O1 · explicar · → §1; §2**
Explique por que "o sistema funciona" não diz muito sobre a arquitetura dele, e o que um arquiteto pergunta no lugar.
- *Gabarito:* numa terça à tarde, quase todo sistema funciona. Arquitetura é como o sistema se comporta quando cresce, falha, sofre pressão e evolui. O arquiteto pergunta pelo comportamento nessas quatro situações; a tecnologia vem depois, como resposta.
- *Erro típico:* responder com tecnologia ("depende do banco que ele usa"). As perguntas são sobre comportamento.

**P3 · O2 · diferenciar · → §2; glossário**
Um sistema tem dois servidores. Um deles queima e o balanceador passa todo o tráfego para o outro; ninguém percebe. Houve defeito, falha, ou os dois? E se houvesse só um servidor?
- *Gabarito:* houve defeito (uma peça saiu do esperado), mas não falha (o usuário continuou atendido). Com um servidor só, o mesmo defeito viraria falha.
- *Erro típico:* "se ninguém percebeu, não aconteceu nada". Aconteceu um defeito; o desenho impediu que virasse falha.

**P4 · O3 · decidir · → §3; A1** *(teste da aula, pergunta 1)*
O serviço de frete não caiu: passou a responder em dez segundos. Por que isso pode ser pior do que cair, e o que o app precisa ter para continuar aceitando pedidos?
- *Gabarito:* um serviço lento prende cada pedido que espera por ele, e a espera se acumula até travar o app inteiro. O app precisa de um timeout na chamada e de uma degradação graciosa (por exemplo, seguir com um frete padrão e avisar o cliente).
- *Erro típico:* "lento é melhor, pelo menos responde". Cada pedido preso ocupa um lugar que outro pedido precisava.

**P5 · O3 · calcular · → A1**
Um servidor atende 60 pedidos ao mesmo tempo. Normalmente, cada pedido leva 0,3 s. Quantos pedidos por segundo ele aguenta? O serviço de pagamento fica lento e cada pedido passa a levar 6 s: e agora? Chegam 40 pedidos por segundo. Com um timeout de 1 s (cada pedido preso no máximo 1,3 s), o servidor dá conta?
- *Gabarito:* normal: 60 ÷ 0,3 = **200 por segundo**. Lento: 60 ÷ 6 = **10 por segundo**, e os 40 que chegam não cabem. Com timeout: 60 ÷ 1,3 ≈ **46 por segundo**: dá conta dos 40.
- *Erro típico:* multiplicar em vez de dividir, ou achar que o servidor "ainda aguenta 200 porque o servidor não mudou". O servidor é o mesmo; o tempo de cada pedido é que mudou.

**P6 · O4 · decidir · → A2**
Para cada dependência de um app de delivery, escolha o plano B quando ela cai ou estoura o timeout, e diga por quê: (a) a recomendação de pratos; (b) a cobrança no cartão; (c) o e-mail com a nota fiscal; (d) o cálculo do tempo de entrega.
- *Gabarito:* (a) degradar: mostra pratos populares ou nenhuma recomendação. (b) parar: não confirma o pedido sem cobrar e avisa o cliente. (c) esperar: o e-mail vai para a fila e sai depois. (d) degradar: mostra uma faixa padrão ("40 a 60 minutos").
- *Erro típico:* degradar a cobrança ("confirma e cobra depois"). Confirmar sem cobrar é pior do que pedir para tentar de novo.

**P7 · O5 · decidir · → §4** *(teste da aula, pergunta 2)*
Você pôs três cópias do servidor atrás de um balanceador, e o site continua lento nos horários de pico. Onde está, provavelmente, o novo gargalo, e por quê?
- *Gabarito:* no banco de dados: agora ele recebe o tráfego das três cópias do servidor. Cada passo move o gargalo; o próximo passo (cópias de leitura, cache) só vem depois de medir.
- *Erro típico:* "pôr mais cópias do servidor". O servidor deixou de ser o problema.

**P8 · O5 · refutar · → §4**
Um app registra a leitura de milhares de sensores a cada segundo e quase nunca consulta os dados. O banco está saturado. Um colega diz: "vamos pôr três cópias de leitura e resolver". Responda.
- *Gabarito:* cópias de leitura aliviam leituras; as gravações continuam indo todas para o banco principal. Aqui a carga é quase toda de gravação, então as cópias não aliviam o que está saturado. Antes de escolher o passo, meça o que satura.
- *Erro típico:* "mais cópias do banco sempre ajudam". Só ajudam a parte da carga que elas podem atender.

**P9 · O6 · interpretar · → A3; §4**
Estes são os números do horário de pico. Onde está o gargalo, e qual a primeira coisa a medir antes do próximo passo?

| Peça | Uso no pico |
|---|---|
| Servidor, cópia 1 | processador 36% |
| Servidor, cópia 2 | processador 41% |
| Servidor, cópia 3 | processador 33% |
| Banco de dados | processador 96%; 118 de 120 conexões em uso |
| Cache | memória 45% |

Tempo de resposta: 0,25 s às 18h; 2,8 s às 20h.

- *Gabarito:* o banco: perto do limite (96% e quase todas as conexões) enquanto o resto sobra, e o tempo sobe com a carga. Antes de escolher o passo, medir se a carga do banco é de leitura ou de gravação: se for leitura, cópias de leitura e cache ajudam; se for gravação, não.
- *Erro típico:* apontar o cache "porque ele está na frente do banco", ou propor mais cópias do servidor. Os servidores estão sobrando.

**P10 · O6 · achar · → A3**
Seu servidor Linux ficou lento. Que comando mostra quanto processador cada processo usa, em que coluna você olha, e o que significa um processo marcar 100% numa máquina de 8 núcleos?
- *Gabarito:* o comando `top`, coluna `%CPU`. 100% é um núcleo inteiro: numa máquina de 8 núcleos, o total vai até 800%, e esse processo está usando um oitavo da máquina. Se ele só consegue usar um núcleo, porém, ele mesmo pode ser o gargalo.
- *Erro típico:* ler 100% como "a máquina inteira está no limite".

**P11 · O7 · decidir · → §5; §6** *(teste da aula, pergunta 3)*
Você tem uma semana de trabalho de arquitetura para um app de delivery e precisa dividir entre a tela "sobre nós", a busca e o pagamento. Onde vai a maior parte, e por quê?
- *Gabarito:* no pagamento: envolve dinheiro, integração com terceiros e consequências sérias se der errado. A tela "sobre nós" quase não precisa de nada.
- *Erro típico:* dividir por igual "para não deixar nada de fora". Saber onde não gastar esforço também é arquitetura.

**P12 · O8 · decidir · → §8; §4**
O site fica lento no pico, e a IA propõe "dividir o app em seis microsserviços e dobrar os servidores". O que você pergunta antes de aceitar, e o que está faltando na proposta?
- *Gabarito:* qual peça é o gargalo, medido? Sem essa medida, a proposta é a solução grande no escuro: pode atacar uma peça que está sobrando e deixar o gargalo onde está (por exemplo, o banco). Falta também perguntar o que acontece com cada dependência quando ela fica lenta.
- *Erro típico:* aceitar porque "microsserviços escalam melhor". Escalar o que não é o gargalo não muda nada.

**P13 · O2 · explicar · → A4**
Explique, com o caso do S3 em 2017, como um defeito num serviço virou falha para muitos sistemas, e qual das quatro situações o caso ilustra.
- *Gabarito:* um comando com um parâmetro digitado errado tirou de operação muito mais servidores do que devia; o S3 da região ficou fora por cerca de quatro horas. Os sistemas que dependiam dele sem plano B pararam junto. É a situação "falha", com a causa mais comum que a aula cita: uma configuração errada.
- *Erro típico:* "foi falta de servidor (pressão)". Não houve pico: houve um erro humano numa peça de que muitos dependiam.

**P14 · O3, O4, O8 · interpretar · → §8; A1; A2**
A IA devolveu esta tabela para o seu app de agendamento de consultas: "confirmação por SMS · timeout de 20 s · plano B: parar (não agenda sem o SMS)" e "pagamento do sinal · sem timeout · plano B: degradar (agenda e cobra depois)". O SMS normalmente responde em 0,3 s. O que você corrige em cada linha?
- *Gabarito:* SMS: 20 s é quase setenta vezes o tempo normal; o timeout fica um pouco acima dos 0,3 s (por exemplo, 1 s) (A1). E o plano B é esperar: o SMS pode sair depois, pela fila, sem prejuízo; recusar a consulta por falta de SMS é pior para quem usa (A2). Pagamento do sinal: sem timeout, uma lentidão prende cada pedido e derruba a capacidade (A1); precisa de timeout. E o plano é parar: agendar sem a cobrança que garante a vaga é pior do que pedir para tentar de novo (A2).
- *Erro típico:* conferir só o que acontece quando cai. A tabela da IA não trata o "fica lenta", e é ele que pede o timeout.

### Conferência nos dois sentidos (2026-12-15)

- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P13 · O3: P4, P5, P14 · O4: P6, P14 · O5: P7, P8 · O6: P9, P10 · O7: P11 · O8: P12, P14.
- **Toda pergunta aponta seção que existe e ensina aquilo:** P5 usa a fórmula e o efeito do timeout do A1; P6 a tabela do A2; P9 e P10 os sinais e o `top` do A3; P13 o caso do A4; P8 a frase do §4 ("as cópias aliviam as leituras; as gravações continuam indo todas para o banco principal").
- **Todo item do mapa tem seção:** sim.
- **Releitura como aluno:** P10 traz "se ele só consegue usar um núcleo, ele mesmo pode ser o gargalo" no gabarito; isso não está ensinado e não é cobrado: a pergunta cobra o significado de 100% (A3). O exercício (passo 5) pede "plano B (degradar, esperar ou parar)": agora ensinado no A2.
- **Contagem por tipo:** diferenciar 2 (P1, P3) · explicar 2 (P2, P13) · decidir 5 (P4, P6, P7, P11, P12) · calcular 1 (P5) · refutar 1 (P8) · interpretar 2 (P9, P14) · achar 1 (P10). **Total: 14.**
- **Teste da aula:** P4, P7 e P11.

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): mapa em 7 camadas; objetivos O1–O8;
  banco com 13 perguntas. Narração sem mudança (808 palavras). O exercício pedia "plano B
  (degradar, esperar ou parar)" e a aula só ensinava degradar: virou o A2. A afirmação "lento é
  pior que cair" ganhou a conta (A1), "só dê o próximo passo quando medir" ganhou o como medir
  (A3, com os nomes vertical e horizontal) e "alguém sobe uma configuração errada" ganhou um
  caso real datado (A4, S3 em 2017). Teste mantido, com ponteiros. Nenhum erro de precisão no
  conteúdo existente; no A1, a frase "quando cai, a resposta vem na hora" foi escrita com a
  ressalva de que uma máquina que cai também pode deixar o pedido sem resposta.
- Lacunas que ficaram: novas tentativas com espera e disjuntor (aula 7.4); a conta completa de
  concorrência (aula 5.4) e de conexões (aula 1.2).
- 2026-12-15 ("Aprofundando"): decisão do dono, sem leitura fora do vídeo e sem teto de 6 min. O "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo. Narração 808 → 1.653 palavras (~4,6 → ~9,4 min).
- 2026-12-15 — checagem de fatos: 1 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 (ordem nova e "Com a IA" como demonstração, decisão do dono): a aula segue Da prática → Aprofundando → Com a IA; o §8 "Com a IA" demonstra a aula com uma IA em duas partes, IA1 (o básico) e IA2 (aprofundando), com os erros típicos antigos mantidos no IA2 (ou no IA1, quando são do básico). As perguntas que apontam para §8 continuam valendo. Nova P14 (interpretar, → §8): ler a saída da IA no nível do Aprofundando, com números diferentes dos da demonstração. Narração 1.653 → 1.839 palavras.
