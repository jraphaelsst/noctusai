# Aula 6.4 — Escalar vertical vs horizontal

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~5,4 min de narração (≈ 951 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno escala primeiro na vertical, sabe quando a horizontal entra (teto, queda de uma máquina, pico curto) e explica por que o banco é o último a escalar; ajusta o número de processos junto com a máquina maior e reconhece o caso em que escalar não resolve (recurso finito): serve o recurso escasso com controle de admissão e limite por pessoa. *(objetivo novo, G9; ampliado na revisão de 2026-12-05)* |
| Pré-requisito | Aula 6.3 (gargalos) · Aula 0.5 (KISS e YAGNI) · Aula 3.1 (onde mora o estado) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V13` [01:00–05:32] (vertical sempre primeiro; teto, custo e ponto único de falha) e [28:30–30:00] (manter o nó grande e somar réplicas menores, com peso) · `E1:V04` [08:00–09:30] (banco maior, consulta igual: a estrada larga com o mesmo caminhão) · `E1:V44` [02:31–03:01] (monólito escala na vertical e na horizontal) · `E1:V26` [04:02] (no banco, vertical primeiro também) · `E1:V48` [05:30] · DDIA cap. 1 ("Approaches for coping with load") · S3 L05; insight I2-48 · blog de engenharia do Instagram ("What Powers Instagram", 2011; "Sharding & IDs at Instagram") · tabelas públicas de preço de instâncias de nuvem (preço por vCPU quase linear dentro de uma família) · E1, vídeo `E1:V17` [15:01], [44:01] (sirva o recurso escasso, não a multidão; limite de entrada por usuário) · docs públicas de salas de espera virtuais de CDNs (controle de admissão na borda) |
| Aplicação de referência | o crescimento do Instagram nos primeiros anos, real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** a "arquitetura atual" da aula 6.3 (P1). O **Servidor (API)** está com o halo de alerta. Duas placas aparecem na frente dele: "máquina maior" e "mais máquinas".

**NARRAÇÃO:**
O servidor do app virou o gargalo. Você tem dois caminhos: trocar por uma máquina maior, ou colocar mais máquinas.
Os dois funcionam. A pergunta desta aula é a ordem.

### 2. Vertical primeiro (≈ 1 min 30 s)

**TELA:** a peça **Servidor (API)** "engorda" no lugar, e os números escritos nela mudam: "4 CPU · 16 GB" → "16 CPU · 64 GB" (valores de exemplo). O halo some. Embaixo, três etiquetas: "nada muda no código", "nada novo para operar", "troca em minutos". Depois, duas etiquetas na cor de alerta: "teto: a maior máquina existe" e "uma máquina só: se cair, cai tudo". Por fim, um detalhe: dentro do Servidor de 16 CPU, só um processo trabalha e os outros 15 núcleos ficam apagados; o número de processos sobe para "16" e os núcleos acendem.

**NARRAÇÃO:**
**Escalar na vertical** é dar mais recursos à mesma máquina: mais processador, mais memória, disco mais rápido.
A vantagem é enorme e costuma ser esquecida: nada muda no código e não aparece nenhuma peça nova para operar. Na nuvem, trocar o tamanho da máquina leva minutos, com uma reinicialização.
Por isso, quem trabalha com isso começa sempre por aqui. É o mesmo raciocínio da aula de KISS: a solução mais simples que aguenta a carga medida.
Só um cuidado: a máquina maior só ajuda se o programa usa o que ganhou. Muitos servidores de app rodam um processo por núcleo, ou um só. Se você passa de quatro para dezesseis núcleos e mantém um processo, a vazão não muda. Ajuste o número de processos junto. No banco, o ganho mais forte da vertical costuma ser a memória: quando os dados mais usados cabem nela, a leitura de disco quase some.
Você vai ouvir que máquina grande fica cara depressa. Na nuvem, dentro de uma mesma família de máquinas, o preço por processador costuma crescer quase em linha com o tamanho. O que pesa de verdade são outras duas coisas.
A primeira é o **teto**: a maior máquina disponível existe, e um dia a carga passa dela.
A segunda é que continua sendo **uma máquina só**. Se ela cai, para manutenção ou por defeito, o sistema inteiro cai junto.

### 3. Quando a horizontal entra (≈ 1 min 10 s)

**TELA:** uma multidão de pontos cresce na frente do Servidor grande até o halo voltar. Então o Servidor se divide: ele fica, e duas cópias menores aparecem ao lado. Na frente das três, entra uma peça nova, o **Balanceador** (garfo de setas: uma entrada, três saídas), com o rótulo "estreia". Sobre as setas, os pesos "3", "1", "1" (valores de exemplo). Por fim, três gatilhos aparecem como cartões: "passou do teto", "não pode parar quando uma máquina cai", "pico curto".

**NARRAÇÃO:**
**Escalar na horizontal** é colocar várias cópias iguais do servidor e dividir os pedidos entre elas. Quem divide é uma peça nova, o **balanceador de carga**. Ele é o assunto da próxima aula.
A horizontal entra em três situações. Quando a carga medida passa do teto da maior máquina. Quando o sistema não pode parar porque uma máquina caiu. E quando o pico é curto, como uma Black Friday, e não vale pagar uma máquina enorme o ano inteiro.
E uma dica de quem já fez: a horizontal **complementa** a vertical, não a substitui. Você pode manter a máquina grande que já tem, somar cópias menores e mais baratas, e mandar mais pedidos para a grande, dando um peso maior a ela no balanceador.
Existe um pré-requisito: qualquer cópia precisa conseguir atender qualquer pedido. Isso só funciona se o servidor não guardar estado só dele. É o outro tema da próxima aula.

### 4. Por que o banco é o último (≈ 1 min 10 s)

**TELA:** à esquerda, três Servidores idênticos, sem nada dentro, com o rótulo "cópias fáceis: não guardam estado". À direita, a peça **Banco de dados** com o rótulo "o banco É o estado". Uma escada (P19) sobe ao lado do banco, um degrau por vez: "máquina maior" → "índices e consultas" → "cache" → "réplicas de leitura" (a réplica é o Banco tracejado) → "partição na mesma máquina" (o Banco com gavetas internas) → "sharding" (o Banco com fatias P0 e P1). Cada degrau mostra o custo embaixo, em tinta: "nenhum", "trabalho", "dado atrasado", "atraso da réplica", "toda consulta precisa saber onde está o dado".

**NARRAÇÃO:**
Os servidores do app viram cópias com facilidade porque não guardam nada importante. Se um morre, outro assume.
O banco é diferente: **o banco é o estado**. Copiar o banco exige que cada escrita chegue a todas as cópias, e uma cópia de leitura pode ficar alguns instantes atrás. Dividir o banco em partes exige que cada consulta saiba em que parte o dado está, e uma operação que atravessa partes perde a transação simples.
Por isso o banco sobe uma escada própria, sempre na ordem do mais barato: máquina maior, índices e consultas melhores, cache na frente, réplicas para leitura, partição na mesma máquina e, só no fim, o sharding, entre máquinas.
O Instagram seguiu essa ordem nos primeiros anos. O código do app rodava em muitas máquinas iguais atrás de balanceadores. O banco, um Postgres, foi a última peça a ser dividida: primeiro ganhou réplicas e só depois foi particionado, quando uma máquina não bastava mais.

### 5. Quando escalar não resolve: sirva o recurso escasso (≈ 1 min)

**TELA:** uma multidão de pontos na frente do **Balanceador**, rótulo "1.000.000 de pessoas às 10h" (valores de exemplo). Atrás dos Servidores, o **Banco de dados** com o rótulo "30.000 lugares" e o halo de alerta. Mais Servidores entram e o halo do Banco só cresce. Então uma peça **Fila** entra na frente do Balanceador, com o rótulo "sala de espera": os pontos recebem um número de posição e passam só "2.000 por minuto" (valores de exemplo). Por fim, um ponto que tenta furar a fila, pedindo de novo e de novo, bate num limite com um ✗ (P14) e o nome "limite por pessoa".

**NARRAÇÃO:**
Existe um caso em que escalar não resolve. A venda de ingressos de um show abre às dez horas. São trinta mil lugares e um milhão de pessoas.
Você pode multiplicar os servidores, mas o recurso disputado não cresce: são os mesmos trinta mil lugares, as mesmas linhas no banco, travadas uma de cada vez. Mais servidores só levam mais gente, mais depressa, ao mesmo gargalo.
A saída é **servir o recurso escasso, não a multidão**. Na entrada, uma sala de espera dá a cada pessoa uma posição e deixa entrar na compra só quantas o estoque e o pagamento aguentam. É o **controle de admissão**. Junto, um limite de pedidos por pessoa, para quem aperta atualizar sem parar não passar na frente.
A regra: se o recurso pode crescer, escale. Se ele é finito, controle quem entra.

### 6. O que você abre mão (≈ 30 s)

**TELA:** lado a lado de estados (P7). À esquerda, "vertical": "simples · teto · um ponto de falha". À direita, "horizontal": "mais peças · deploy em N máquinas · estado fora · escalar automático demora a reagir".

**NARRAÇÃO:**
A vertical paga com o teto e com o ponto único de falha.
A horizontal paga com peças a mais: um balanceador, um deploy que precisa chegar a várias máquinas, o estado tirado do servidor e mais lugares para olhar quando algo dá errado. E o escalar automático demora alguns minutos para reagir: para um pico que você conhece, suba as máquinas antes.

### 7. Da prática (≈ 35 s)

**TELA:** um quadro com um monólito de uma máquina só e uma seta com a pergunta "microsserviços?" riscada. No lugar, a seta leva a "máquina maior" e depois a "três cópias do mesmo monólito".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: não faz sentido escalar na horizontal sem ter tentado a vertical.
E um erro comum é achar que, para escalar, é preciso quebrar o sistema em microsserviços. Um monólito escala nas duas direções: máquina maior primeiro e, depois, várias cópias do mesmo monólito atrás de um balanceador. Distribuir o código é outra decisão, com outros motivos, que o curso trata no módulo de evolução.

### 8. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA" com o pedido: "o servidor do app é o gargalo (medido); qual é o próximo passo?". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "Kubernetes, microsserviços e escalar automático já no primeiro passo? ✗" e "máquina maior com o mesmo número de processos? ✗".

**NARRAÇÃO:**
Com a IA, descreva o gargalo que você mediu e peça o próximo passo, com o custo dele. Confira duas coisas.
É comum a IA pular direto para a horizontal: orquestrador de contêineres, microsserviços, escalar automático. Peça que ela comece pelo degrau vertical e diga o que mudaria a resposta.
E, se ela sugerir a máquina maior, confira se ajustou também o número de processos do app.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: escale primeiro na vertical. A horizontal entra no teto, na queda de uma máquina ou no pico curto. E o banco vem por último, porque ele é o estado.
Na próxima aula: o balanceador, e por que o servidor não deve guardar estado.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você trocou o servidor do app de 4 para 16 núcleos, e a vazão não mudou. O painel mostra o processador da máquina em 7%. O que você verifica primeiro? E, a partir de que ponto, a vertical deixa de ser a resposta?
2. Uma venda de ingressos tem 20 mil lugares e 800 mil pessoas esperando a abertura. Por que dobrar o número de servidores não resolve, e o que resolve?
3. Por que é fácil fazer cópias do servidor do app e difícil fazer cópias do banco?

<details><summary>Respostas</summary>

1. Se o app usa os núcleos novos: com o mesmo número de processos (às vezes um só), os núcleos extras ficam parados. Ajuste o número de processos. A vertical deixa de ser a resposta no teto (a maior máquina existe) e quando o sistema não pode parar se essa única máquina cair.
2. Porque o recurso disputado (os lugares, as mesmas linhas no banco) não cresce com os servidores: mais servidores só levam mais gente ao mesmo gargalo. Resolve servir o recurso escasso: uma sala de espera na entrada que deixa entrar na compra só quantas pessoas o estoque e o pagamento aguentam (controle de admissão), mais um limite de pedidos por pessoa.
3. Porque o servidor do app não guarda o estado: qualquer cópia atende qualquer pedido. O banco é o estado: copiar exige levar cada escrita a todas as cópias (e a réplica pode atrasar), e dividir exige saber onde cada dado mora.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Pegue o gargalo que você achou na aula 6.3. Escreva qual é o próximo passo **vertical** para ele (que recurso cresce, e quanto), o que mais precisa mudar junto (número de processos, memória do banco) e o que você espera medir depois.
2. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para comparar o preço mensal de duas máquinas de uma mesma família de nuvem, uma com o dobro da outra. Confira na página de preços do provedor se o preço dobrou, mais que dobrou ou menos.
3. Escreva em duas linhas o gatilho que faria o clone passar para a horizontal: um número (carga, disponibilidade ou pico) e o que precisa mudar no código antes.

## Frase-resumo

> **Escale primeiro na vertical. A horizontal entra no teto, na queda de uma máquina ou no pico curto. O banco vem por último, porque o banco é o estado.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Escalar na vertical (*scale up*) | dar mais recursos (CPU, memória, disco) à mesma máquina |
| Escalar na horizontal (*scale out*) | colocar várias cópias iguais e dividir a carga entre elas |
| Ponto único de falha | a peça que, se cair, derruba o sistema inteiro |
| Balanceador de carga | a peça que recebe os pedidos e divide entre as cópias; estreia aqui, aprofundada na aula 6.5 |
| Peso (no balanceador) | quanto mais pedidos uma cópia recebe que as outras; útil para a máquina maior |
| Réplica de leitura | cópia do banco que atende leituras e pode ficar um pouco atrás do original |
| Partição e *sharding* | dividir uma tabela em partes; primeiro na mesma máquina (partição), e só no fim cada parte numa máquina diferente (*sharding*, módulo 11) |
| Escalar automático (*autoscaling*) | subir e descer cópias conforme a carga; reage com alguns minutos de atraso |
| Controle de admissão | deixar entrar só a quantidade de pedidos que o recurso escasso aguenta; o resto espera com uma posição ou é recusado com aviso |
| Sala de espera (*waiting room*) | fila na entrada que dá a cada pessoa uma posição e libera a entrada num ritmo fixo |
