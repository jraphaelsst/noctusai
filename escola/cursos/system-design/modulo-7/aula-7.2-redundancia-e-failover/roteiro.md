# Aula 7.2 — Redundância e failover

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~3,8 min de narração (≈ 672 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno mantém o sistema de pé quando uma máquina cai (redundância e failover, local e geográfico) e reconhece quando a redundância falha junto (modo comum). (Objetivo novo, mudança G11 da grade.) |
| Pré-requisito | Aula 7.1 (defeito × falha) · Aula 6.5 (balanceador e serviços sem estado) · Aula 1.5 (DNS) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `hhy6EDDjy-o` [04:02] (ponto único de falha) · Renato Augusto, YouTube `9g7twJrXqoY` [24:31] (o servidor de cache único também é ponto único de falha), [29:00–31:30] (data center inteiro fora, segunda região, replicação entre data centers) · Renato Augusto, YouTube `GwK9hxNS7l4` [20:31–21:30] (escalar por disponibilidade, não por volume) · Relatório da comissão do voo 501 do Ariane 5 (Lions, 1996): as duas unidades de referência inercial com o mesmo software; a reserva falhou ~72 ms antes da principal; a especificação de tratamento de exceção supunha defeito aleatório de hardware · DDIA cap. 1 (hardware independente × software correlacionado) · S3 insights I2-63 (redundância local e geográfica), I2-65 (promoção de réplica) |
| Precisão (⚠) | (1) Failover entre data centers não é feito pelo balanceador de dentro do data center que caiu (ele caiu junto): é feito antes dele, por DNS ou balanceador global com checagem de saúde, e o TTL do DNS atrasa a troca. (2) Banco primário que cai exige **promoção** de uma réplica; com replicação assíncrona, as últimas escritas podem se perder. (3) O modo comum vem do relatório oficial do Ariane, não do vídeo, que não trata da redundância. |
| Aplicação de referência | réplica do banco no clone (real, clone) · Ariane 5 (real) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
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

### 2. Redundância e failover dentro de um data center (≈ 1 min 20 s)

**TELA:** o mesmo quadro cresce (uma peça por passo). Entra a peça **Balanceador** na frente de três **Servidor (API)**. Um servidor apaga; o Balanceador, com um pequeno coração pulsando ao lado ("checagem de saúde"), para de mandar o ponto de dado para ele; o Cliente nem percebe. Depois, ao lado do **Banco de dados**, entra uma **réplica** (cilindro tracejado) recebendo cópias por uma seta. O banco principal apaga; a réplica ganha um selo "promovida" e o contorno vira contínuo. Um cartão pequeno sobre a seta de cópia mostra "últimas escritas: podem se perder".

**NARRAÇÃO:**
A resposta é a **redundância**: ter mais de uma cópia de cada peça, para que uma substitua a outra. E o ato de trocar a peça que caiu pela que está de pé se chama **failover**.
Nos servidores da aplicação, isso é simples, se eles não guardam estado. Você coloca três atrás de um balanceador. O balanceador faz uma **checagem de saúde** a cada poucos segundos e, quando um servidor não responde, para de mandar pedidos para ele.
No banco, é mais difícil, porque o banco guarda estado. A técnica comum é manter uma **réplica**: uma segunda máquina que recebe uma cópia de cada escrita. Se o banco principal cai, a réplica é **promovida** a principal, e a aplicação passa a escrever nela.
Repare em dois detalhes. Promover não é automático por mágica: alguém, ou alguma ferramenta, precisa decidir que o principal morreu e avisar os clientes. E se a cópia era enviada depois de confirmar a escrita, as últimas escritas antes da queda podem não ter chegado à réplica. Elas se perdem.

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

### 6. Da prática (≈ 40 s)

**TELA:** um quadro com uma única caixa "ingestão" e a etiqueta "carga: poucos milhares por segundo (valor de exemplo)". Mesmo assim, ela vira três caixas atrás de um **Balanceador**, com a etiqueta "por disponibilidade, não por volume". Depois, a peça **Cache** sozinha ganha um halo de alerta: "também é ponto único".

**NARRAÇÃO:**
Duas lições de quem desenha esses sistemas na prática.
A primeira: muita gente acha que se coloca mais de um servidor só para aguentar volume. Num placar ao vivo, por exemplo, um servidor dá conta da carga, e mesmo assim entram três. O motivo é disponibilidade, não volume.
A segunda: o ponto único de falha se esconde em peças que parecem acessórias. O servidor de cache sozinho é um deles. Se a aplicação depende dele para responder, a queda dele derruba tudo.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: tire os pontos únicos de falha com redundância e failover, local e entre regiões. E lembre que cópias iguais caem juntas.
Na próxima aula: como medir se o sistema está de pé, em noves.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que fazer failover do banco é mais difícil do que fazer failover dos servidores da aplicação?
2. Um data center inteiro caiu. Quem leva os usuários para a outra região: o balanceador desse data center ou outra coisa? Por quê?
3. Você tem três servidores atrás de um balanceador e sobe uma versão com bug nos três ao mesmo tempo. A redundância protege? Que nome tem isso?

<details><summary>Respostas</summary>

1. Porque o banco guarda estado: é preciso promover uma réplica, avisar a aplicação para escrever nela e aceitar que as últimas escritas, se a cópia era assíncrona, podem se perder. Os servidores sem estado são só retirados da lista do balanceador.
2. Outra coisa: o DNS ou um balanceador global, com checagem de saúde por região. O balanceador do data center que caiu caiu junto.
3. Não protege: as três cópias têm o mesmo defeito e caem juntas. É uma falha de modo comum.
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
