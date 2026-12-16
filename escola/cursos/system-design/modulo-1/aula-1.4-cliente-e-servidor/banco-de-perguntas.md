# Banco de perguntas — Aula 1.4 — Cliente e servidor

> Documentação do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção n do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

### Conceitos
- Cliente pede, servidor atende; requisição e resposta → §2
- Cliente e servidor são papéis, não máquinas (a API é cliente do banco) → §2
- O servidor que precisa avisar: conexão aberta ou notificação do sistema → §2
- O caminho em cinco passos: requisição com credencial → rede (balanceador) → API confere → banco grava → resposta → §3
- Quem pediu vem da credencial verificada, nunca do corpo → §3
- Atualização otimista → §3, A3
- Contador pronto (derivado) num cache → §3
- Ponto a ponto → §4
- Três resultados de uma chamada: certo, erro, não sei; tempo limite → §5, A2
- Ação que aguenta repetição: definir × somar; unicidade → §5, A2

### Números e contas
- Função local: nanossegundos; chamada pela rede: milissegundos → §5
- Contar linhas a cada visualização × ler um contador pronto → §3
- Repetição de "somar" multiplica o erro pelo número de chegadas duplicadas → §5, A2

### Como fazer
- Desenhar o caminho de uma ação em até 6 passos, com quem decide o quê → §3, Exercício
- Achar a requisição de uma ação nas ferramentas de desenvolvedor (aba Rede, filtro Fetch/XHR, Payload, Response, Timing) → A1
- Reescrever uma ação de "somar" para "definir" → A2
- Diante do "não sei": repetir (se aguenta) ou perguntar o estado → A2

### Julgamento
- O servidor nunca confia no cliente só porque ele pediu → §3
- Otimista quando quase sempre dá certo e desfazer é barato; nunca em pagamento → §3, A3
- O modelo central protege a verdade e as regras, ao preço de viagens pela rede e de um ponto que, caindo, para todos → §4
- Desenhe o caminho sempre: a rede não é uma função local → §5

### Crenças erradas
- "A curtida aconteceu no meu celular" — refutada por: o caminho de cinco passos até o banco → §1, §3
- "Servidor é um tipo de máquina" — refutada por: a API é servidor para o app e cliente do banco → §2
- "Se o pedido diz `usuario: 9`, é o usuário 9" — refutada por: qualquer um monta uma requisição; o corpo é escrito pelo cliente → §3
- "Sem resposta = não aconteceu" — refutada por: o pedido pode ter sido gravado e só a resposta se perdeu → §5, A2
- "Chamar a API é como chamar uma função" — refutada por: milissegundos, sem resposta, chegada dupla → §5
- "Ponto a ponto dispensa servidor" — refutada por: quase sempre há um servidor apresentando as pontas → §4

### Casos reais
- O toque em "curtir" no Instagram (comportamento observável: o coração fica vermelho antes da confirmação) → §3
- O reloginho e os tiques do WhatsApp (comportamento observável) → A3
- Chamadas de vídeo ponto a ponto → §4

### Ligações
- Vem de: cache como cópia → aula 1.1 §7; contador como dado derivado → aula 0.2 §4; conexões e processos → aula 1.2 §3
- Vai para: a rede por dentro (1.5), HTTP (1.6), latência (1.7), balanceador (módulo 6), autorização por objeto (4.1), idempotência (7.5), tempo real (módulo 15)
- Confunde-se com: "falhou" × "não sei"; cliente/servidor × máquina; autenticação (quem é) × o que o corpo diz

## Objetivos

Ao final, o aluno consegue:

- **O1** explicar cliente, servidor, requisição e resposta, e por que são papéis, não máquinas;
- **O2** desenhar o caminho de uma ação até o banco e de volta, dizendo quem decide o quê;
- **O3** decidir de onde vem a identidade de quem pede e criticar código que a lê do corpo;
- **O4** decidir quando a tela pode se adiantar (atualização otimista);
- **O5** explicar os três resultados de uma chamada e desenhar a ação para aguentar repetição;
- **O6** encontrar, no navegador, a requisição que uma ação gerou;
- **O7** diferenciar o modelo cliente e servidor do ponto a ponto e dizer o custo do modelo central.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique por que a curtida precisa ir até um servidor, em vez de ficar guardada no celular de quem curtiu.
- *Gabarito:* outras pessoas precisam vê-la. O dado tem que morar num lugar que todo mundo alcança, e esse lugar é o servidor (com o banco de dados).
- *Erro típico:* "para fazer backup". O motivo principal é ser visto pelos outros, não guardar uma cópia.

**P2 · O1 · diferenciar · → §2**
Um serviço de notas fiscais recebe pedidos da loja e, para cada um, chama a API da prefeitura. Em cada conversa, ele é cliente ou servidor?
- *Gabarito:* servidor para a loja (atende o pedido); cliente da prefeitura (pede a ela). Papéis, não máquinas.
- *Erro típico:* "é servidor, porque roda num data center". O papel depende de quem pede e quem atende naquela conversa.

**P3 · O2 · decidir · → §3, Exercício**
Desenhe o caminho de "salvar um post para ver depois" em até 6 passos e diga, em cada um, quem decide o quê.
- *Gabarito:* (1) cliente monta o pedido "salvar post 88" com a credencial; (2) atravessa a rede (balanceador escolhe a máquina); (3) API confere a credencial, se o post existe e se a pessoa pode vê-lo; (4) banco grava "pessoa X salvou post 88"; (5) resposta "ok"; (6) o app confirma o ícone. Quem decide se o salvamento existe é o servidor.
- *Erro típico:* deixar o app decidir ("o app marca como salvo e pronto"), ou esquecer a conferência de permissão no passo 3.

**P4 · O3 · decidir · → §3**
O pedido de "apagar comentário 310" chega com a credencial da pessoa 12 e o corpo `{"autor": 45}`. O comentário é da pessoa 45. O que o servidor faz?
- *Gabarito:* ignora o `autor` do corpo e usa a identidade da credencial (12). O comentário não é da pessoa 12, então recusa. Quem pede vem da credencial verificada; o corpo é escrito pelo cliente.
- *Erro típico:* apagar porque "o pedido disse que o autor é 45". Qualquer um escreve o que quiser no corpo.

**P5 · O3 · refutar · → §3**
Um colega diz: "não precisa conferir nada no servidor, o app já esconde o botão de apagar para quem não é o autor". Responda.
- *Gabarito:* qualquer pessoa consegue montar uma requisição sem o app (o pedido é só uma mensagem pela rede). Esconder o botão é conforto de tela; a regra tem que estar no servidor, que nunca confia no cliente só porque ele pediu.
- *Erro típico:* "só um hacker faria isso". Basta copiar o pedido nas ferramentas do navegador e mudar um número.

**P6 · O4 · decidir · → §3, A3**
Para cada ação, diga se a tela pode se adiantar: (a) marcar uma notificação como lida; (b) confirmar a compra de um ingresso; (c) seguir um perfil; (d) enviar um comentário.
- *Gabarito:* (a) sim; (c) sim: quase sempre dão certo e desfazer é barato. (b) não: espera o servidor, um "deu certo" falso custa dinheiro. (d) em parte: mostra o comentário com um sinal de "enviando" até a confirmação.
- *Erro típico:* "otimista em tudo, porque a tela fica mais rápida". O critério é o custo de errar, não a velocidade.

**P7 · O5 · explicar · → §5, A2**
Explique por que "não recebi resposta" não é o mesmo que "o pedido falhou".
- *Gabarito:* o pedido pode ter chegado e sido gravado, e só a resposta se perdeu na volta. O resultado é desconhecido: pode ter acontecido ou não.
- *Erro típico:* desfazer tudo e mandar de novo como se nada tivesse acontecido. Se a ação não aguenta repetição, isso duplica.

**P8 · O5 · decidir · → §5, A2**
O botão "adicionar ao carrinho" manda "some 1 à quantidade do produto 15". Com rede ruim, o app repete o pedido quando não recebe resposta. O que pode dar errado, e como reescrever a ação?
- *Gabarito:* se o primeiro pedido foi gravado e só a resposta se perdeu, a repetição soma de novo: 2 unidades em vez de 1. Reescrever para definir: "o carrinho tem 1 unidade do produto 15" (ou o app manda a quantidade final). Chegando duas vezes, o estado é o mesmo.
- *Erro típico:* "desligar a repetição". Aí o pedido que realmente se perdeu não chega nunca.

**P9 · O5 · calcular · → §5, A2**
Um app recebe 4 milhões de curtidas por dia, e 0,5% dos pedidos chegam duas vezes por causa de repetições. Se cada pedido for "some 1 ao contador", quantas curtidas falsas o contador ganha por dia? E se for "a pessoa X curtiu a foto Y", com unicidade?
- *Gabarito:* 4.000.000 × 0,005 = 20.000 curtidas a mais por dia com "somar". Com "definir" e unicidade, zero: a segunda linha igual é recusada.
- *Erro típico:* "0,5% é pouco, não importa". São 20 mil por dia, e os números nunca mais batem com as linhas.

**P10 · O5 · calcular · → §3**
Uma foto tem 2 milhões de curtidas e é vista 300 vezes por segundo. Quantas linhas o banco precisaria contar por segundo se contasse as curtidas a cada visualização? E lendo um contador pronto?
- *Gabarito:* 2.000.000 × 300 = 600 milhões de linhas por segundo. Com o contador pronto, 300 leituras de um número por segundo. Por isso o contador fica pronto, muitas vezes num cache.
- *Erro típico:* "o banco é rápido, conta na hora". A conta cresce com curtidas × visualizações.

**P11 · O6 · achar · → A1**
Você quer ver o pedido que o site manda quando você favorita um produto. Onde você clica, que filtro usa e em que aba vê o corpo enviado e a resposta?
- *Gabarito:* ferramentas de desenvolvedor (F12 ou Cmd + Option + I) → aba Rede (*Network*) → filtro Fetch/XHR → faça a ação → clique na linha nova → *Payload* (corpo enviado) e *Response* (resposta).
- *Erro típico:* procurar na aba de elementos da página (o HTML). O pedido à API aparece na aba Rede.

**P12 · O6 · interpretar · → A1, §3**
Na aba Rede, a linha da ação mostra: `POST /api/salvos` · status `200` · *Payload* `{"post": 88}` · *Timing* 140 ms. Ligue cada informação a um passo do caminho da aula. Onde está "quem pediu"?
- *Gabarito:* `POST /api/salvos` e o *Payload* são a requisição montada pelo cliente (passo 1); os 140 ms são a ida e volta pela rede mais o trabalho do servidor (passos 2 a 5); o `200` é a resposta (passo 5). Quem pediu não está no corpo: vai na credencial (num cabeçalho ou *cookie*), que o servidor confere no passo 3.
- *Erro típico:* procurar o usuário no *Payload* e concluir que "o pedido não diz quem é". Quem é vem da credencial, de propósito.

**P13 · O7 · diferenciar · → §4**
Qual a diferença entre o modelo cliente e servidor e o ponto a ponto? Qual o preço do modelo central?
- *Gabarito:* no cliente e servidor, todos falam com um servidor, que guarda a verdade e protege as regras; no ponto a ponto, os aparelhos conversam direto (chamada de vídeo), quase sempre com um servidor só para apresentar as pontas. O preço do central: cada ação é uma viagem pela rede (tempo, falha no meio), e se o servidor cai, todos param.
- *Erro típico:* "ponto a ponto não tem servidor nenhum". Quase sempre há um para apresentar as pontas.

**P14 · O3, O5 · interpretar · → §7; §3; A2**
A IA escreveu a rota "seguir um perfil": lê `quem_segue` do corpo da requisição e faz `seguidores = seguidores + 1`. No app, se a resposta não chega em 3 s, o pedido é repetido. O que acontece numa rede ruim, e o que você corrige?
- *Gabarito:* (a) quem segue deve sair da credencial verificada, não do corpo: qualquer um escreve no corpo o número de outra pessoa (§3). (b) somar e repetir: se o primeiro pedido foi gravado e só a resposta se perdeu, a repetição conta dois seguidores. Defina em vez de somar: uma linha "A segue B", protegida por unicidade; o número de seguidores se calcula a partir dessas linhas (A2).
- *Erro típico:* tirar a repetição e tratar "sem resposta" como falha. É o "não sei": o pedido pode ter sido gravado.

### Cobertura

| Objetivo | Perguntas |
|---|---|
| O1 | P1, P2 |
| O2 | P3, P12 |
| O3 | P4, P5, P14 |
| O4 | P6 |
| O5 | P7, P8, P9, P10, P14 |
| O6 | P11, P12 |
| O7 | P13 |

| Tipo | Perguntas |
|---|---|
| explicar | P1, P7 |
| calcular | P9, P10 |
| achar | P11 |
| diferenciar | P2, P13 |
| decidir | P3, P4, P6, P8 |
| refutar | P5 |
| interpretar | P12, P14 |

Teste da aula (no roteiro): Teste 1 ≈ P2 (diferenciar papéis), Teste 2 ≈ P4 (decidir), Teste 3 ≈ P7/P8 (decidir com o "não sei"), mantidos e com ponteiros.

## Conferência nos dois sentidos

- P11 e P12 só existem porque A1 ensina a achar a requisição (antes, o bônus do exercício pedia isso sem ensinar). P12 não cobra a leitura detalhada de cabeçalhos e status, que é a aula 1.6: só liga cada campo aos passos desta aula.
- P8 e P9 dependem de A2 (definir × somar, unicidade); P6 de A3.
- Todo objetivo tem pergunta; todo item do mapa tem seção.
- Ponteiros para outras aulas: nenhum nas perguntas; as ligações citam 0.2, 1.1 e 1.2 (anteriores) e "vai para" (posteriores, sem ser cobradas).

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa do assunto, 7 objetivos e 13 perguntas. Lacunas viraram leitura: A1 (achar a requisição nas ferramentas de desenvolvedor: o bônus do exercício pedia isso e nenhuma aula ensinava), A2 (tempo limite, definir × somar, unicidade, repetir × perguntar o estado), A3 (tabela de quando a tela se adianta; o reloginho e os tiques do WhatsApp). Narração sem mudança (903 palavras).
- **Lacunas que ficaram:** dinheiro que "soma" (saldo) precisa de outra ferramenta (chave de idempotência), com aula própria (7.5); aqui só é citado. A leitura detalhada da requisição (método, cabeçalhos, status) fica para a 1.6.
- 2026-12-15 ("Aprofundando"): decisão do dono, sem leitura fora do vídeo e sem teto de 6 min. O "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo. Narração 903 → 1.477 palavras (~5,2 → ~8,4 min).
- 2026-12-15 (ordem nova e "Com a IA" como demonstração, decisão do dono): a aula segue Da prática → Aprofundando → Com a IA; o §7 "Com a IA" demonstra a aula com uma IA em duas partes, IA1 (o básico) e IA2 (aprofundando), com os erros típicos antigos mantidos no IA2 (ou no IA1, quando são do básico). As perguntas que apontam para §7 continuam valendo. Nova P14 (interpretar, → §7): ler a saída da IA no nível do Aprofundando, com números diferentes dos da demonstração. Narração 1.477 → 1.622 palavras.
