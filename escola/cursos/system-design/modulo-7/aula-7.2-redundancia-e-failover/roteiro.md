# Aula 7.2 — Redundância e failover

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~5,2 min de narração (≈ 912 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno mantém o sistema de pé quando uma máquina cai (redundância e failover, local e geográfico) e reconhece quando a redundância falha junto (modo comum), dimensiona a folga para perder uma cópia (N+1) e sabe que o failover do banco pode criar dois principais (cérebro dividido). (Objetivo novo, mudança G11 da grade.) |
| Pré-requisito | Aula 7.1 (defeito × falha) · Aula 6.5 (balanceador e serviços sem estado) · Aula 1.5 (DNS) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V13` [04:02] (ponto único de falha) · E1, vídeo `E1:V32` [24:31] (o servidor de cache único também é ponto único de falha), [29:00–31:30] (data center inteiro fora, segunda região, replicação entre data centers) · E1, vídeo `E1:V12` [20:31–21:30] (escalar por disponibilidade, não por volume) · Relatório da comissão do voo 501 do Ariane 5 (Lions, 1996): as duas unidades de referência inercial com o mesmo software; a reserva falhou ~72 ms antes da principal; a especificação de tratamento de exceção supunha defeito aleatório de hardware · DDIA cap. 1 (hardware independente × software correlacionado) · S3 insights I2-63 (redundância local e geográfica), I2-65 (promoção de réplica) · Google, *Site Reliability Engineering* cap. 22 (capacidade N+1, checagem de saúde rasa × profunda) · DDIA cap. 8 e 9 (cérebro dividido, fencing) · caixa de ferramentas (privada) itens 28 e 45 |
| Precisão (⚠) | (1) Failover entre data centers não é feito pelo balanceador de dentro do data center que caiu (ele caiu junto): é feito antes dele, por DNS ou balanceador global com checagem de saúde, e o TTL do DNS atrasa a troca. (2) Banco primário que cai exige **promoção** de uma réplica; com replicação assíncrona, as últimas escritas podem se perder. (3) O modo comum vem do relatório oficial do Ariane, não do vídeo, que não trata da redundância. |
| Aplicação de referência | réplica do banco no clone (real, clone) · Ariane 5 (real) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** o quadro "arquitetura atual" do clone: **Cliente** → **Servidor (API)** → **Banco de dados**. O Servidor apaga (peça apagada, cinza claro) e um ✗ na cor de alerta cai sobre a seta, com o rótulo "servidor caiu". O Cliente mostra "fora do ar".

**NARRAÇÃO:**
O seu app roda num servidor e num banco. Quantos defeitos de hardware bastam para tirá-lo do ar?
Um só. Qualquer peça que, sozinha, derruba tudo, tem nome: **ponto único de falha**.
Esta aula é sobre tirar esses pontos do desenho, e sobre o dia em que isso não adianta.

### 2. Redundância e failover dentro de um data center (≈ 1 min 45 s)

**TELA:** o mesmo quadro cresce (uma peça por passo). Entra a peça **Balanceador** na frente de três **Servidor (API)**. Um servidor apaga; o Balanceador, com um pequeno coração pulsando ao lado ("checagem de saúde"), para de mandar o ponto de dado para ele; o Cliente nem percebe. Depois, ao lado do **Banco de dados**, entra uma **réplica** (cilindro tracejado) recebendo cópias por uma seta. O banco principal apaga; a réplica ganha um selo "promovida" e o contorno vira contínuo. Um cartão pequeno sobre a seta de cópia mostra "últimas escritas: podem se perder". Volta aos três servidores: cada um com um medidor "CPU 80%"; um apaga e os dois que sobram sobem para "120%" na cor de alerta; ao lado, a conta "3 servidores a 60% → 2 a 90%: aguenta" (valores de exemplo). Por fim, o banco principal antigo reaparece, isolado por um corte na rede, ainda com o selo "principal"; agora há dois selos "principal" e dois Clientes escrevendo em lugares diferentes, com o rótulo "cérebro dividido".

**NARRAÇÃO:**
A resposta é a **redundância**: ter mais de uma cópia de cada peça, para que uma substitua a outra. E o ato de trocar a peça que caiu pela que está de pé se chama **failover**.
Nos servidores da aplicação, isso é simples, se eles não guardam estado. Você coloca três atrás de um balanceador. O balanceador faz uma **checagem de saúde** a cada poucos segundos e, quando um servidor não responde, para de mandar pedidos para ele.
No banco, é mais difícil, porque o banco guarda estado. A técnica comum é manter uma **réplica**: uma segunda máquina que recebe uma cópia de cada escrita. Se o banco principal cai, a réplica é **promovida** a principal, e a aplicação passa a escrever nela.
Repare em dois detalhes. Promover não é automático por mágica: alguém, ou alguma ferramenta, precisa decidir que o principal morreu e avisar os clientes. E se a cópia era enviada depois de confirmar a escrita, as últimas escritas antes da queda podem não ter chegado à réplica. Elas se perdem.
E dois cuidados que os diagramas escondem. Primeiro, a redundância precisa aguentar a carga sozinha. Três servidores a oitenta por cento não são redundantes: se um cai, os outros dois precisariam de cento e vinte. Para perder um de três, cada um roda abaixo de uns sessenta por cento.
Segundo, o principal que parece morto pode estar só isolado da rede. Se a réplica é promovida e o antigo continua aceitando escritas, você tem dois principais e dados divergindo: o **cérebro dividido**. Quem decide o failover precisa garantir que o antigo foi tirado de cena. O módulo doze volta a isso.

### 3. Quando cai o data center inteiro (≈ 1 min)

**TELA:** o quadro inteiro ganha uma moldura cinza "região A". Ao lado, uma cópia idêntica, "região B". Entre as duas, uma seta "replicação entre regiões". A região A apaga inteira. Acima das duas, a peça **DNS** com o coração de checagem de saúde passa a apontar para a região B. Um anel de contagem regressiva em volta do DNS mostra "TTL" esvaziando. Um ✗ aparece sobre um balanceador desenhado dentro da região A, com o rótulo "caiu junto".

**NARRAÇÃO:**
Agora imagine um incêndio, ou uma queda de energia, no data center inteiro. Servidores, balanceador e banco somem juntos.
A defesa é a **redundância geográfica**: o sistema inteiro copiado numa segunda região, longe da primeira, com os dados replicados entre elas.
E aqui vale um cuidado. É comum ouvir que o balanceador manda o tráfego para a outra região. Mas o balanceador de dentro do data center que caiu também caiu. A troca entre regiões acontece **antes** dele: no **DNS**, ou num balanceador global, que também checa a saúde de cada região e passa a apontar só para a que está de pé.
E essa troca não é instantânea. O DNS tem um prazo de validade guardado nos clientes, o TTL, e até ele vencer, parte dos usuários ainda tenta a região morta.

### 4. Quando a redundância falha junto (≈ 1 min 10 s)

**TELA:** duas caixas idênticas "unidade de navegação A" e "unidade de navegação B", lado a lado, com o mesmo cartão "mesmo software" preso nas duas. As duas apagam quase juntas; uma etiqueta de horário entre elas mostra "72 ms" (valor do relatório). Depois, o mesmo desenho com três **Servidor (API)**, todos com o mesmo cartão "versão 2.3 (valor de exemplo)", caindo juntos. Por fim, uma lista curta aparece: "mesma versão · mesma configuração · mesma região · mesmo certificado · mesma dependência".

**NARRAÇÃO:**
Volte ao Ariane cinco. O foguete tinha redundância: duas unidades de navegação, uma principal e uma reserva. Não adiantou. As duas rodavam o mesmo programa, receberam os mesmos números, e caíram pelo mesmo motivo. A reserva caiu setenta e dois milésimos de segundo antes da principal.
A regra de desligar a unidade com problema fazia sentido para um defeito de hardware, que é aleatório: a outra unidade assume. Para um defeito de projeto, presente nas duas, ela só garantiu que as duas desligassem.
Isso tem nome: **falha de modo comum**. **Redundância só protege contra defeitos independentes.**
No seu sistema, o modo comum mora em lugares bem comuns: a mesma versão com bug em todos os servidores, a mesma configuração errada, a mesma região, o mesmo certificado que vence no mesmo dia, a mesma dependência externa.
A defesa é diversidade: espalhar por zonas e regiões diferentes, e nunca mudar todas as cópias ao mesmo tempo. Entregar aos poucos é o assunto da aula de deploy.

### 5. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Num prato, "de pé quando uma peça cai"; no outro, "custo em dobro · replicação para operar · últimas escritas em risco · failover para testar".

**NARRAÇÃO:**
Redundância custa: o dobro de máquinas ou mais, replicação para operar, o risco de perder as últimas escritas num failover. E custa testar: um failover que nunca foi exercitado é uma esperança, não um plano.

### 6. Da prática (≈ 1 min)

**TELA:** um quadro com uma única caixa "ingestão" e a etiqueta "carga: poucos milhares por segundo (valor de exemplo)". Mesmo assim, ela vira três caixas atrás de um **Balanceador**, com a etiqueta "por disponibilidade, não por volume". Depois, a peça **Cache** sozinha ganha um halo de alerta: "também é ponto único". Por fim, dois cartões de checagem de saúde: "responde 'ok' sempre" (✗, "mente") e "testa o banco, o cache e o pagamento" (✗, "o banco pisca e o balanceador tira todos"); no meio, o certo: "eu consigo atender?" (✓).

**NARRAÇÃO:**
Duas lições de quem desenha esses sistemas na prática.
A primeira: muita gente acha que se coloca mais de um servidor só para aguentar volume. Num placar ao vivo, por exemplo, um servidor dá conta da carga, e mesmo assim entram três. O motivo é disponibilidade, não volume.
A segunda: o ponto único de falha se esconde em peças que parecem acessórias. O servidor de cache sozinho é um deles. Se a aplicação depende dele para responder, a queda dele derruba tudo.
E uma terceira, sobre a checagem de saúde. Se ela responde "estou bem" sempre, ela mente, e o balanceador manda pedidos para um servidor quebrado. Se ela testa todas as dependências, o banco pisca por dois segundos, todos os servidores respondem "doente" juntos, e o balanceador tira o sistema inteiro do ar. A checagem pergunta só: este servidor consegue atender?

### 7. Com a IA (≈ 30 s)

**TELA:** uma conversa genérica com uma IA. O pedido: "revise meu desenho e ache os pontos únicos de falha". A resposta lista "adicione uma réplica" em cada peça; três peças ficam com a etiqueta "mesma região", "mesma versão" e "mesmo certificado", que a resposta não mencionou. Ao lado, um trecho "health: testa banco, cache e pagamento" com um ✗ na cor de alerta.
**NARRAÇÃO:**
A IA acha pontos únicos de falha bem, e costuma responder com "adicione uma cópia" para tudo. O seu trabalho é procurar o que ela não vê: o modo comum, que é o que as cópias compartilham, e a capacidade, se as cópias que sobram aguentam a carga. E se ela escrever a checagem de saúde, confira se ela não testa todas as dependências: esse é o jeito mais rápido de transformar um soluço do banco numa queda total.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: tire os pontos únicos de falha com redundância e failover, local e entre regiões. E lembre que cópias iguais caem juntas.
Na próxima aula: como medir se o sistema está de pé, em noves.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Sua loja tem três servidores atrás de um balanceador, cada um a 75% de CPU no pico. O time diz que o sistema "tem redundância". Um servidor cai no pico. O que acontece, e qual seria o limite de uso de cada um para aguentar a perda de um?
2. O banco principal para de responder à ferramenta de failover por causa de um corte de rede, mas continua de pé e aceitando escritas da aplicação. A réplica é promovida. O que pode dar errado, e o que o failover precisa garantir?
3. Um data center inteiro caiu. Quem leva os usuários para a outra região: o balanceador desse data center ou outra coisa? Se o TTL do DNS é de 1 hora, o que os usuários veem, e o que você ajustaria antes do próximo incidente?

<details><summary>Respostas</summary>

1. Os dois que sobram precisariam de 75% × 3 ÷ 2 ≈ 112%: saturam, ficam lentos e podem cair em cascata. A redundância só existia no desenho. Para perder um de três, cada um roda abaixo de ~66% no pico (na prática, uns 60%, para ter folga).
2. Cérebro dividido: dois principais aceitando escritas, com dados que divergem e são difíceis de juntar depois. O failover precisa garantir que o antigo saiu de cena (cortar o acesso dele, ou decidir por maioria) antes de promover a réplica; é assunto do módulo 12.
3. O DNS ou um balanceador global, com checagem de saúde por região; o balanceador do data center que caiu caiu junto. Com TTL de 1 hora, parte dos usuários continua tentando a região morta por até uma hora. Antes do próximo incidente: TTL curto (por exemplo, 60 s) nos nomes que fazem failover, sabendo que alguns clientes ainda guardam a resposta por mais tempo.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Desenhe a arquitetura atual do clone (ou de um app seu) e marque com um ✗ cada **ponto único de falha**.
2. Para cada ✗, escreva a redundância que resolveria e o custo dela (máquinas, operação, risco de perder dados).
3. Agora procure o **modo comum**: liste três coisas que todas as cópias compartilham (versão, configuração, região, certificado, dependência). Para cada uma, diga como você evitaria que todas mudassem ou caíssem juntas.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para revisar o seu desenho e "achar pontos únicos de falha". Confira cada item que ela apontar: ele derruba mesmo o sistema inteiro, ou só uma parte?

## Frase-resumo

> **Redundância e failover tiram os pontos únicos de falha. Mas cópias iguais caem juntas: redundância só protege contra defeitos independentes.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Ponto único de falha (*SPOF*) | peça que, se cair sozinha, derruba o sistema inteiro |
| Redundância | ter mais de uma cópia de uma peça, para uma substituir a outra |
| Failover | a troca da peça que caiu pela cópia que está de pé |
| Checagem de saúde (*health check*) | pergunta periódica "você está vivo?" feita a cada cópia |
| Réplica | cópia do banco que recebe cada escrita do banco principal |
| Promoção | transformar uma réplica no novo banco principal |
| Redundância geográfica | o sistema copiado em outra região, longe da primeira |
| TTL do DNS | por quanto tempo um cliente guarda a resposta do DNS antes de perguntar de novo |
| Falha de modo comum | cópias redundantes que caem juntas pela mesma causa |
| Folga para perder uma cópia (N+1) | sobra de capacidade para que as cópias restantes aguentem a carga quando uma cai |
| Cérebro dividido (*split brain*) | duas cópias se achando o banco principal ao mesmo tempo, aceitando escritas diferentes |
