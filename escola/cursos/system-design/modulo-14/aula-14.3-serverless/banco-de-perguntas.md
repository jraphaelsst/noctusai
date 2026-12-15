# Banco de perguntas — Aula 14.3 — Serverless

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula. Preços são de exemplo e vêm no enunciado: o aluno é avaliado pela conta.

## Mapa do assunto

**1. Conceitos**
- serverless: o servidor existe, mas não é problema seu → §2
- função, gatilho (arquivo, fila, HTTP, horário) → §2
- escala por cópias em paralelo; zero sem evento → §2
- cobrança por chamada e por tempo × memória (GB-segundo) → §2, A1
- padrão: trabalho curto, por evento, sem horário → §3
- idempotência; repetição do evento e da chamada → §3, A4
- destino para os eventos que falham → §3, A4
- limites: tempo máximo, início a frio, sem estado, conexões → §4
- teto de concorrência por conta → §6
- ponto de empate função × contêiner → §5, A1

**2. Números e contas**
- GB-s = memória × duração; custo por milhão de chamadas → A1
- ponto de empate = custo do servidor ÷ custo por milhão → §5, A1
- chamadas/s = chamadas/mês ÷ ~2,63 milhões de segundos → A1
- cópias × conexões ≤ limite do banco → A3

**3. Como fazer**
- calcular o custo e o empate → A1; calculadora na aula 14.1 A2
- ler a linha `REPORT` (duração, memória usada, `Init Duration`) → A2
- cliente do banco fora do *handler*; concorrência reservada; intermediário → A3
- filtro de prefixo no gatilho; nome determinístico; destino em falha → A4
- dividir trabalho longo ou trocar por worker → A5

**4. Julgamento**
- função para volume baixo, irregular ou imprevisível; contêiner para alto e constante → §5
- função como cola entre serviços → §6
- trabalho longo vai para outra peça → §4, A5
- menos memória pode ser mais lento (menos processador) → A2

**5. Crenças erradas (e o que as refuta)**
- "serverless = sem servidor" → refuta: o servidor é do provedor (§2)
- "função é sempre mais barata" → refuta: empate em ~6 chamadas/s constantes; Prime Video (§5)
- "escala infinita" → refuta: o provedor limita as cópias simultâneas (§6)
- "evento chega uma vez" → refuta: aviso pode repetir; o provedor reexecuta (§3)
- "abrir conexão dentro da função é inofensivo" → refuta: mil cópias esgotam o Postgres (§4, A3)
- "evento que falha some sem problema" → refuta: sem destino, ele é descartado em silêncio (§3, A4)

**6. Casos reais**
- retorno do conversor de vídeo de uma plataforma de vídeo → §3, §6
- Prime Video (componente de monitoramento, 2023) → §5; aula 9.4
- laço de gatilho na mesma pasta (alerta dos provedores) → §3

**7. Ligações**
- vem de: 6.8 (fila e worker), 7.5 (idempotência), 6.3 (`max_connections`), 9.4 (Prime Video), 13.2 (mensagens mortas), 14.1 (modelo de cobrança, calculadora), 14.2 (escalar)
- vai para: 14.4 (permissões da função), 14.5 (comunicação entre serviços)
- confunde-se com: contêiner gerenciado (14.1); worker de fila (6.8)

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o que é uma função, o que a dispara e como ela é cobrada.
- **O2** decidir entre função, worker de fila e API para um trabalho, por volume, duração e latência.
- **O3** calcular o custo mensal de uma função e o ponto de empate com um servidor ligado.
- **O4** encontrar no log o início a frio e a memória usada, e interpretar a linha.
- **O5** proteger o banco e a conta (conexões, concorrência, laço) e tornar a função idempotente com destino para falhas.
- **O6** criticar argumentos e código de função (laço, conexão por chamada, "sempre mais barato").

## Banco de perguntas

Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · explicar · → §2**
Explique o que "serverless" quer dizer de verdade e como a cobrança muda em relação a um servidor ligado.
- *Gabarito:* existe servidor, mas é do provedor: ele liga, roda e desliga ambientes. Você paga por chamada e pelo tempo × memória; sem evento, a conta é zero. O servidor ligado cobra por hora, com ou sem uso.
- *Erro típico:* "não existe servidor". Existe, só não é problema seu.

**P2 · O2 · decidir · → §3, §4, A5**
Para cada trabalho, função, worker de fila ou dentro da API: (a) gerar o PDF de um recibo (2 s) quando um pagamento é confirmado, 2 mil por dia; (b) transcodificar vídeos de 40 minutos; (c) validar o CPF no formulário enquanto o usuário digita.
- *Gabarito:* (a) função: curto, por evento, volume baixo. (b) worker de fila em contêiner: pode passar do tempo máximo (30 min no Lambda, em dez. 2026) e é pesado. (c) dentro da API (ou no próprio navegador): é síncrono, o usuário espera, e não justifica um salto extra nem início a frio.
- *Erro típico:* (b) em função "porque escala". O tempo máximo e o custo de GB-s tiram a função desse papel.

**P3 · O3 · calcular · → A1**
Uma função usa 1 GB e dura 300 ms. Preços de exemplo: US$ 0,20 por milhão de chamadas e US$ 0,0000166667 por GB-s. Quanto custa um milhão de chamadas?
- *Gabarito:* 1 × 0,3 = 0,3 GB-s por chamada; 300.000 GB-s × 0,0000166667 ≈ US$ 5,00; + US$ 0,20 = US$ 5,20.
- *Erro típico:* esquecer a memória (usar só 0,3 s × preço). O preço é por GB-segundo.

**P4 · O3 · calcular · → A1**
Com o custo da P3 (US$ 5,20 por milhão), qual o ponto de empate com um contêiner de US$ 45 por mês? Em chamadas por segundo, constantes?
- *Gabarito:* 45 ÷ 5,20 ≈ 8,7 milhões de chamadas por mês; ÷ 2,63 milhões de segundos ≈ 3,3 chamadas por segundo, o tempo todo.
- *Erro típico:* dividir pelos segundos de um dia. O mês tem ~2,63 milhões de segundos.

**P5 · O3 · interpretar · → §5, A1**
Uma função recebe 2 chamadas/s de madrugada e 40 chamadas/s das 9h às 18h, todos os dias. O ponto de empate dela é 5 chamadas/s constantes. A conta tende a favorecer a função ou o contêiner?
- *Gabarito:* média do dia: (40 × 9 h + 2 × 15 h) ÷ 24 h ≈ 16,3 chamadas/s, acima do empate de 5. O contêiner tende a ganhar no total (com auto-scaling no horário comercial, aula 14.2). Mas é preciso refazer a conta com os preços reais.
- *Erro típico:* olhar só a madrugada ("quase sem chamadas, função"). A conta é do mês inteiro.

**P6 · O4 · achar · → A2**
Os usuários reclamam que "às vezes a primeira resposta demora". Onde você confirma se é início a frio, e o que procura?
- *Gabarito:* nos logs da função (CloudWatch Logs, no Lambda), nas linhas `REPORT`: as que têm `Init Duration` são inícios a frio; o valor diz quanto o ambiente levou para ligar. Contar quantas linhas têm o campo dá a frequência.
- *Erro típico:* olhar só `Duration`. Ela mede o código, não a espera do ambiente.

**P7 · O4 · interpretar · → A2**
`REPORT … Duration: 2310.5 ms Billed Duration: 2311 ms Memory Size: 2048 MB Max Memory Used: 180 MB`. O que a linha diz e o que você testa?
- *Gabarito:* não houve início a frio (sem `Init Duration`); a chamada usou 180 MB de 2.048. Dá para testar menos memória para baixar o custo, medindo a duração: no Lambda, menos memória também é menos processador, então a duração pode subir.
- *Erro típico:* baixar para 256 MB sem medir. Pode ficar mais lento e até mais caro por chamada.

**P8 · O5 · calcular · → A3; aula 6.3**
O Postgres aceita 150 conexões; a API usa até 60 e os workers 20; você quer 10 de folga. Qual a concorrência reservada máxima para uma função que abre uma conexão por cópia?
- *Gabarito:* 150 − 60 − 20 − 10 = 60 cópias.
- *Erro típico:* reservar 150. Esquece que o banco é compartilhado.

**P9 · O5 · decidir · → A4, §3**
Uma função gera miniaturas e grava em `fotos/mini_<nome>.jpg`, no mesmo balde e pasta que a dispara (`fotos/`). O que acontece e como você corrige?
- *Gabarito:* cada miniatura gravada em `fotos/` dispara a função de novo: laço até a conta. Corrigir gravando em outra pasta (`miniaturas/`) ou outro balde, e filtrar o gatilho por prefixo (`originais/`).
- *Erro típico:* pôr um `if` no código para ignorar nomes com "mini_". Cada gravação ainda dispara e cobra uma chamada; o filtro deve estar no gatilho.

**P10 · O5 · decidir · → A4; aula 7.5**
Uma função soma pontos de fidelidade quando chega o evento "compra paga". O evento às vezes chega duas vezes. Como torná-la idempotente?
- *Gabarito:* gravar o id do evento (ou da compra) numa tabela de processados com restrição de unicidade, na mesma transação da soma; a segunda entrega esbarra e é ignorada. O truque do nome determinístico não serve para soma.
- *Erro típico:* "checar se o saldo já mudou". Não há como saber pelo saldo se aquela compra já foi somada.

**P11 · O5 · interpretar · → A4**
Uma função assíncrona falhou com um evento malformado. Quantas vezes o Lambda tenta, por padrão, e para onde o evento vai depois, se nada estiver configurado?
- *Gabarito:* a chamada original mais duas novas tentativas; depois, sem destino configurado, o evento é descartado. Com destino de falha (fila de mensagens mortas ou *on-failure*), ele fica guardado para análise.
- *Erro típico:* "fica tentando para sempre". Isso é o comportamento de uma fila sem limite de tentativas, não da invocação assíncrona.

**P12 · O6 · interpretar · → §8, A3**
Código gerado pela IA:
```
def handler(evento, contexto):
    conn = psycopg.connect(URL_DO_BANCO)
    ...
```
O que está errado, e como fica?
- *Gabarito:* abre uma conexão nova a cada chamada; com muitas cópias, esgota o banco. A conexão vai para fora do *handler* (criada uma vez por ambiente e reaproveitada) e passa por um intermediário de conexões; a concorrência é limitada.
- *Erro típico:* "fechar a conexão no fim resolve". Fecha, mas cada chamada ainda abre uma, e mil cópias abrem mil.

**P13 · O6 · refutar · → §5; aula 9.4**
"Serverless é sempre mais barato, porque só paga o que usa." Responda com um caso.
- *Gabarito:* paga por chamada; com volume alto e constante, a soma passa o custo de um servidor ligado (empate de ~6 chamadas/s no exemplo da aula). O componente de monitoramento do Prime Video, de alto volume, ficou caro em funções e voltou a ser um processo só.
- *Erro típico:* tirar a regra oposta ("serverless é caro"). Depende do formato da carga.

**P14 · O6 · refutar · → §6**
"Com função, a escala é infinita: mil, um milhão de chamadas simultâneas, tanto faz." Responda.
- *Gabarito:* o provedor limita quantas cópias rodam ao mesmo tempo por conta (e por região); além disso, o banco atrás não aguenta. Escalar muito não é escalar infinito, nem barato.
- *Erro típico:* confundir "escala sem eu configurar" com "sem limite".

**P15 · O2 · diferenciar · → §3, §4; aula 6.8**
Diferencie uma função disparada por mensagem na fila de um worker em contêiner consumindo a mesma fila. Quando cada um vence?
- *Gabarito:* a função liga sob demanda, cobra por chamada, tem tempo máximo e início a frio, e escala sozinha; vence com volume baixo ou irregular e tarefas curtas. O worker fica ligado, cobra por hora, não tem tempo máximo e controla melhor conexões; vence com volume alto e constante ou tarefas longas.
- *Erro típico:* "são iguais, os dois consomem a fila". O que muda é a cobrança e os limites.

**P16 · O6 · interpretar · → §8, A3, A4**
Função gerada pela IA: `def handler(event, ctx): conn = psycopg.connect(DSN) …`; o gatilho é "qualquer arquivo novo no balde `fotos`", e a miniatura é gravada em `fotos/miniaturas/`; não há destino de falha. Aponte os três problemas e a correção de cada um.
- *Gabarito:* (1) conexão aberta dentro da função principal: cada chamada abre uma nova, e um pico esgota o banco; crie o cliente fora da função, limite as cópias com concorrência reservada e passe por um intermediário de conexões (A3). (2) a miniatura gravada no mesmo balde, sem filtro, dispara a função de novo: laço que só para na conta; filtre o gatilho por prefixo (`originais/`) e sufixo, ou grave em outro balde (A4). (3) sem destino de falha, depois das tentativas o evento é descartado em silêncio; configure uma fila de mensagens mortas (A4). Revisar a saída da IA é o passo da §8.
- *Erro típico:* corrigir o laço mudando só o nome do arquivo de saída. Se ele continua no balde e no prefixo do gatilho, o laço continua.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P15 · O3: P3, P4, P5 · O4: P6, P7 · O5: P8, P9, P10, P11 · O6: P12, P13, P14, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** contas em A1; linha `REPORT` em A2; conexões e concorrência reservada em A3 (limite do banco na 6.3); filtro de prefixo, nome determinístico e tentativas em A4 (tabela de processados na 7.5); trabalho longo em A5; Prime Video na §5 e na 9.4.
- **Exercício:** o passo 4 aponta para A1 e para a calculadora da 14.1 A2.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P1) · calcular 3 (P3, P4, P8) · achar 1 (P6) · diferenciar 1 (P15) · decidir 3 (P2, P9, P10) · refutar 2 (P13, P14) · interpretar 5 (P5, P7, P11, P12, P16). **Total: 16.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 15 perguntas. "Para aprofundar" novo: A1 (GB-segundo e ponto de empate, conferindo os números da §5), A2 (ler a linha `REPORT`; `Init Duration`), A3 (cliente fora do *handler*, concorrência reservada, intermediário), A4 (filtro de prefixo, nome determinístico, tentativas assíncronas e destino de falha), A5 (trabalho longo). Glossário: GB-segundo, concorrência reservada, linha `REPORT`. Teste com ponteiros. Narração inalterada. Contas da §5 conferidas (US$ 1,87 por milhão; empate ≈ 16 milhões/mês ≈ 6/s): corretas.
- **Conferido em 2026-12-15 (era [não verificado]):** os preços de exemplo de A1 batem com a página de preços do AWS Lambda (fonte na ficha).
- **Lacunas que ficaram:** orquestradores de etapas (Step Functions e equivalentes) não são ensinados nem cobrados.
- **2026-12-15 (decisão do dono):** "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2… (os ponteiros `→ An` continuam valendo); sem teto de tempo. Narração: 1589 palavras, 764 delas na seção nova.
- **2026-12-15 — checagem de fatos:** 4 confirmados (US$ 0,20/milhão, US$ 0,0000166667/GB-s, memória até 10.240 MB, concorrência padrão 1.000), 1 corrigido (tempo máximo do Lambda: 15 → 30 min, na narração, na TELA, na ficha e no gabarito da P1), 0 sem fonte.
- **2026-12-15 (Com a IA vira demonstração):** a ordem passou a ser Da prática → Aprofundando → Com a IA; a §8 "Com a IA" agora tem IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da versão anterior mantidos. P16 acrescentada (interpretar a saída da IA, → §8, A3, A4); total 16. Ponteiros `→ §8` existentes continuam válidos. Narração: 1.755 palavras (222 no Com a IA, antes 68).
