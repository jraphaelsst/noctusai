# Aula 15.6 — Projeto: venda de ingressos

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~3,7 min de narração (≈ 640 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno lida com concorrência extrema: admite a multidão em lotes numa sala de espera, segura o assento fora do banco com uma trava atômica que expira (TTL) e só é liberada por quem a criou, e deixa o banco como a barreira final, com escrita condicional e estorno para a corrida entre o fim da trava e o pagamento. |
| Pré-requisito | Aula 15.5 · 6.6 (cache e TTL) · 7.2 (redundância e failover) · 7.5 (idempotência) · 12.1 (corrida e a camada do banco) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `3XSijmIZxXU` (inteiro; em especial [33:31–39:00] reserva com TTL de 7 min no cache, [39:00–42:30] e se o cache cair, [42:31–43:00] confirmação por webhook, [43:31–47:31] sala de espera, lotes e sorteio) · `FfigYiI2fKc` [07:31–08:31] (o pico da abertura de vendas: de milhares de visitas por hora a um milhão de pessoas ao mesmo tempo) · docs do Redis: `SET` com `NX` e `PX`, liberação condicional ao dono com script atômico, Sentinel (failover) × Cluster (sharding) · docs do Postgres (`UPDATE … WHERE … RETURNING`) · mapa v2, decisão #13 e flags da 15.6 |
| Aplicação de referência | Sympla (o app) e a abertura de vendas de grandes shows (a estrutura do caso); na tela, mapa de assentos genérico (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.
> O trilho de etapas (P15) fica no topo, com a etapa atual acesa.

### 1. Abertura (≈ 20 s)

**TELA:** um contador "50.000 ingressos" de um lado e uma nuvem de pontinhos "10 milhões de pessoas" do outro. Relógio: "10:00, abertura das vendas". Todos os pontinhos avançam ao mesmo tempo para o mesmo mapa de assentos.

**NARRAÇÃO:**
Dez horas, abrem as vendas do show do ano. Cinquenta mil ingressos. Dez milhões de pessoas tentando ao mesmo tempo.
Este caso testa **concorrência extrema**: muita gente disputando a mesma coisa, no mesmo segundo.

### 2. Sirva o recurso escasso, não a multidão (≈ 55 s)

**TELA:** a multidão chega a um portão: a peça **Fila** rotulada "sala de espera". Cada pessoa recebe uma ficha com uma posição sorteada. O portão deixa passar lotes pequenos (etiqueta "100 por vez, no ritmo da venda"), e só esses lotes chegam ao **Servidor (API)** e ao **Banco de dados**. Um robô genérico tenta furar a fila e volta para uma posição sorteada.

**NARRAÇÃO:**
Primeira ideia: o sistema **não precisa atender dez milhões de pessoas**. Ele precisa vender cinquenta mil ingressos. Nove milhões e novecentas e cinquenta mil pessoas vão sair sem ingresso de qualquer jeito.
Então, a multidão fica numa **sala de espera** virtual, fora do seu sistema. O portão admite lotes pequenos, num ritmo que você calcula pela capacidade de venda lá dentro. Quem entra compra com o sistema tranquilo.
E na abertura, a posição na fila é sorteada. Quem chegou um segundo antes por morar perto do servidor, ou quem usa robô para clicar mais rápido, não ganha vantagem. Ninguém gosta dessa fila, mas ela é justa e protege a venda.

### 3. Segurar o assento fora do banco, com prazo (≈ 1 min 15 s)

**TELA:** o mapa de assentos. Uma pessoa toca no assento A12. Primeiro, o jeito ingênuo: o **Banco de dados** marca "indisponível"; a pessoa fecha o app; o assento fica cinza para sempre (✗ "abandonado"). Depois, o jeito certo: a peça **Cache** recebe `SET assento:A12 usuario-7 NX PX 420000`; um anel de contagem regressiva (P21) de 7 min aparece em volta do assento. Uma segunda pessoa toca no A12 no mesmo instante: o `NX` recusa. Quando o anel zera, o assento volta a ficar livre sozinho. Por fim, o mapa que os outros veem: "livres no banco − seguros no cache".

**NARRAÇÃO:**
Agora, o assento. Você toca no A doze, e ele precisa sumir para os outros enquanto você paga.
O jeito ingênuo marca o assento como indisponível no banco. E se você fechar o app? O assento fica preso para sempre, ou até um processo varrer o banco, que já está sob pressão.
O jeito melhor é **segurar o assento fora do banco, com prazo**. No cache, você grava uma trava com tempo de vida de sete minutos. Passou o prazo, a trava some sozinha e o assento volta.
Dois detalhes fazem isso funcionar. Primeiro: a trava se grava **só se ninguém tiver o assento**, numa operação atômica. Sem isso, duas pessoas tocam no mesmo instante e as duas "seguram".
Segundo: só **o dono** solta a trava. Para liberar ou confirmar, o sistema confere se a trava ainda é sua, na mesma operação. Senão, você poderia apagar a trava de outra pessoa que pegou o assento depois que a sua expirou.

### 4. O banco é a barreira final (≈ 1 min 10 s)

**TELA:** linha do tempo com etiquetas de horário (P9). "10:01 Ana segura o A12 (7 min)" · "10:02 Ana começa a pagar" · "10:08 a trava da Ana expira" · "10:08 Bruno segura o A12 e paga" · "10:09 o banco grava: A12 vendido para Bruno" · "10:10 chega a confirmação do pagamento da Ana". Na última etiqueta, a escrita `UPDATE assentos SET status='vendido' … WHERE id='A12' AND status='disponivel'` volta "0 linhas", e uma caixa "estorno automático para Ana" acende. Depois, a peça **Cache** perde o primário; a réplica (tracejada) assume sem a trava mais recente (✗ "trava perdida no failover"), e a mesma escrita condicional no banco segura a venda.

**NARRAÇÃO:**
A trava no cache é **experiência**, não garantia. A garantia mora no banco.
Veja a corrida que quase todo desenho esquece. A Ana segura o assento e vai pagar, mas o pagamento demora. Aos sete minutos, a trava dela expira. O Bruno segura o mesmo assento, paga rápido, e o banco grava: vendido para o Bruno. Um minuto depois, chega a confirmação do pagamento da Ana.
Se o sistema simplesmente marcasse "vendido" de novo, o assento teria dois donos.
Por isso a venda é uma **escrita condicional**: marque como vendido, **só se** ainda estiver disponível. A escrita da Ana não altera nenhuma linha, e o sistema estorna o pagamento dela automaticamente.
A mesma barreira cobre o cache caindo. Um failover com réplica assíncrona pode perder uma trava recém-criada. No pior caso, duas pessoas veem o assento livre. O banco continua vendendo uma vez só.
E um cuidado de nome: o Sentinel cuida de failover de um primário; o modo Cluster divide os dados entre máquinas e também faz o próprio failover. São coisas diferentes.

### 5. O que você abre mão (≈ 25 s)

**TELA:** três cartões: "sala de espera: espera chata, mas justa" · "trava de 7 min: assento parado sem venda" · "corrida rara: estorno, com aviso claro".

**NARRAÇÃO:**
A sala de espera cobra paciência de todo mundo. A trava deixa assentos parados por até sete minutos sem venda. E a corrida, mesmo rara, termina em estorno, que precisa de uma mensagem clara para quem perdeu o assento.

### 6. Da prática (≈ 40 s)

**TELA:** duas abas do mesmo mapa de assentos. Na primeira, o A12 fica cinza. Na segunda, ele continua verde. A pessoa da segunda aba toca no A12 e recebe "este assento acabou de ser reservado".

**NARRAÇÃO:**
Quem analisou os grandes sites de ingresso aponta um detalhe revelador: o mapa de assentos **não** se atualiza em tempo real. Você vê o assento livre, toca, e só então descobre que alguém pegou.
Não é descuido. Empurrar cada mudança para milhões de telas custaria caro, e o banco já garante que ninguém compra o mesmo assento. A tela pode estar um pouco velha. A venda, não.
A regra que fica: **decisão lê a fonte da verdade; tela lê cópia**.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: sala de espera para a multidão, trava atômica com prazo para o assento e escrita condicional no banco para a venda, com estorno para a corrida.
Na próxima aula: uma plataforma de vídeo, com arquivos de duzentos e cinquenta e seis gigabytes.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que a trava do assento precisa ser gravada "só se ninguém tiver o assento" (o `NX`)?
2. Por que liberar a trava exige conferir o dono?
3. A trava da Ana expirou, o Bruno comprou, e o pagamento da Ana chegou depois. O que impede a venda dupla, e o que acontece com a Ana?

<details><summary>Respostas</summary>

1. Porque sem a condição duas pessoas que tocam no mesmo instante gravam as duas, e as duas acham que seguram o assento.
2. Porque a sua trava pode ter expirado e outra pessoa ter pego o assento; sem conferir o dono, você apagaria a trava dela.
3. A escrita condicional no banco ("vendido, só se ainda disponível") não altera nenhuma linha para a Ana; o sistema estorna o pagamento dela.
</details>

---

## Exercício (≈ 25 min, fora do vídeo)

1. Calcule o ritmo da sala de espera: se o checkout aguenta 500 vendas por minuto e cada pessoa leva 3 minutos para comprar, quantas pessoas podem estar lá dentro ao mesmo tempo? Quantas o portão admite por minuto?
2. Escreva a trava (no Redis: `SET … NX PX …`) e a liberação conferindo o dono (um script atômico que só apaga se o valor for o seu). Peça à IA que você usa para revisar e explique cada linha antes de aceitar.
3. Escreva a escrita condicional da venda e o que o sistema faz quando ela altera 0 linhas.
4. Desenhe a linha do tempo da corrida Ana × Bruno com os seus próprios horários.

## Frase-resumo

> **Sala de espera para a multidão, trava com prazo para a experiência, escrita condicional no banco para a verdade.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Concorrência extrema | muitas pessoas disputando o mesmo recurso no mesmo instante |
| Sala de espera virtual | fila fora do sistema que admite pessoas em lotes, no ritmo da venda |
| Trava (*lock*) com TTL | marca que segura um recurso e expira sozinha depois de um prazo |
| `NX` | "grave só se a chave não existir"; impede duas travas no mesmo assento |
| Liberar conferindo o dono | apagar a trava só se ela ainda for sua, numa operação atômica |
| Barreira final | a regra no banco que impede o erro mesmo quando as camadas de cima falham |
| Estorno | devolver o pagamento de quem perdeu a corrida |
| Sentinel × Cluster | failover entre primário e réplica × dados divididos entre máquinas, com failover próprio |
