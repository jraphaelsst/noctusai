# Aula 12.4 — Consistência forte, fraca e eventual

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~3,7 min de narração (≈ 650 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno escolhe a consistência **por tipo de dado** (a vitrine pode atrasar, o saldo não), separando a leitura que decide (lê a fonte da verdade) da leitura que exibe (pode ler uma cópia). |
| Pré-requisito | Aula 11.2 (réplicas e atraso) · Aula 6.6 (cache) · Aula 12.3 |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `jzMghF8n26E` [24:30–26:00] (o Pix gasto duas vezes; a decisão lê a fonte da verdade) · Renato Augusto, YouTube `bhw4-Kq_RPs` [09:31–12:00] (saldo velho numa réplica), [18:30–21:00] (curtidas podem atrasar), [40:01–41:00] (consistência escolhida por operação) · Renato Augusto, YouTube `8Z8JAtEEan0` [27:31–28:30] (produto novo aparece segundos depois) · Renato Augusto, YouTube `vRO0UfvsbDw` [28:30–29:30] (saldo não vai para o cache) · DDIA cap. 5 (ler o que escreveu, leituras monotônicas; rastrear o momento da escrita, como a posição no WAL/LSN, e ler de réplica que já alcançou) e cap. 9 (linearizabilidade) |
| Precisão ensinada (⚠) | "consistência" aqui é a das cópias (linearizabilidade e suas versões fracas), não o "C" do ACID; eventual é uma consistência fraca **com** promessa de convergência, sem prazo; entre forte e eventual existem garantias do meio (ler o que eu escrevi, leituras monotônicas) |
| Aplicação de referência | vitrine de e-commerce (pode atrasar) × saldo de conta (não pode) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: o Pix que podia ser gasto duas vezes (≈ 40 s)

**TELA:** a peça **Banco de dados** principal com "saldo R$ 1.000" e uma réplica tracejada ao lado, ainda com "R$ 1.000", ligadas por uma linha de **Rede** com um cronômetro de atraso. Um Pix de R$ 1.000 é gravado na principal (vira "R$ 0"). Antes de a cópia chegar à réplica, um segundo Pix de R$ 1.000 consulta a réplica, vê "R$ 1.000" e é aprovado. Alerta.

**NARRAÇÃO:**
Uma pessoa tem mil reais na conta e faz um Pix de mil reais. A conta principal registra: saldo zero.
Mas o saldo também é copiado para outros lugares: uma réplica do banco, um cache, uma tabela de leitura. A cópia leva alguns milissegundos para chegar.
Se o segundo Pix for aprovado olhando para uma dessas cópias, ele vê mil reais e passa. **O mesmo dinheiro foi gasto duas vezes.**
O problema não é existir cópia. É **uma decisão ler a cópia**.

### 2. Forte, fraca e eventual (≈ 1 min 15 s)

**TELA:** três cartões lado a lado (padrão P7).
- "Forte": uma linha do tempo em que, logo depois do ✓ da escrita, todas as leituras mostram o valor novo.
- "Fraca": leituras que às vezes mostram o novo, às vezes o velho, sem promessa.
- "Eventual": leituras velhas por um tempo e, depois, todas iguais; um rótulo "converge, sem prazo".
Embaixo, um quarto cartão menor: "do meio: ler o que eu escrevi · nunca voltar no tempo".

**NARRAÇÃO:**
Quando um dado tem cópias, existe uma pergunta: **quem lê depois de uma escrita vê o valor novo?**
**Consistência forte** responde sim, sempre. Depois que a escrita foi confirmada, qualquer leitura, de qualquer pessoa, vê o valor novo. É como se existisse uma cópia só. O nome técnico é linearizabilidade.
**Consistência fraca** é o contrário: nenhuma promessa de que você vê a última escrita.
**Consistência eventual** é a fraca mais comum, com uma promessa a mais: se as escritas pararem, as cópias **acabam ficando iguais**. Só não diz quando. Normalmente são milissegundos. Às vezes, numa falha, são minutos.
E existem garantias do meio, que você já viu na aula de réplicas. **Ler o que eu escrevi**: quem editou o próprio perfil vê a edição, mesmo que os outros ainda vejam a versão velha. E **nunca voltar no tempo**: quem viu o comentário novo não deixa de vê-lo ao recarregar.
Atenção: essa consistência é a das cópias. Não é o "C" do ACID, que é a regra da aplicação.

### 3. Escolher por tipo de dado (≈ 1 min 10 s)

**TELA:** uma loja virtual dividida ao meio (padrão P7). À esquerda, "vitrine": produto novo, número de avaliações, "mais vendidos", cada um com a etiqueta "pode atrasar". À direita, "decisão": estoque no checkout, saldo, preço cobrado, cada um com a etiqueta "lê a fonte da verdade". No meio, uma linha: "telas leem cópias; decisões leem a fonte".

**NARRAÇÃO:**
A escolha não é feita para o sistema inteiro. É feita **por tipo de dado e por tipo de leitura**.
Numa loja virtual, o vendedor cadastra um produto e ele aparece na vitrine dois segundos depois. Ninguém perde nada. O número de avaliações pode estar um pouco atrás. A lista de mais vendidos pode ser de cinco minutos atrás. Tudo isso é **leitura de exibição**: pode vir de uma cópia, de um cache, de uma réplica.
Agora o estoque na hora de fechar o pedido, o saldo antes de aprovar um Pix, o preço que vai ser cobrado. Isso é **leitura de decisão**: o sistema vai agir com base nela. Ela lê a **fonte da verdade**, o lugar onde a escrita é confirmada.
A regra cabe numa linha: **telas leem cópias, decisões leem a fonte.** O mesmo dado, o saldo, pode aparecer numa tela vindo de uma cópia e ser conferido na fonte na hora do Pix.

### 4. O que você abre mão (≈ 30 s)

**TELA:** a balança. Prato "forte": "mais espera, mais carga na fonte, para de responder se a fonte não está acessível". Prato "eventual": "rápido e sempre de pé, mas pode mostrar o passado".

**NARRAÇÃO:**
A troca: consistência forte custa espera e concentra carga na fonte da verdade. E, se a fonte ficar inacessível, a leitura forte prefere não responder a responder errado.
A eventual é rápida e continua de pé, mas pode mostrar o passado. Para uma vitrine, é um ótimo negócio. Para um saldo na hora de pagar, não é.

### 5. Da prática (≈ 45 s)

**TELA:** a peça **Cache** com três critérios marcados: "muito lido ✓", "muda pouco ✓", "pode atrasar ✓". Um cartão "saldo" tenta entrar no Cache e é barrado. Depois, uma consulta de banco genérica com um interruptor "leitura forte: sim / não" por operação. Por fim, a Ana edita o perfil e, por "alguns segundos" (anel de contagem regressiva, padrão P21), as leituras dela vão à fonte; as dos outros seguem na réplica tracejada.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: antes de colocar um dado em cache ou numa réplica, faça três perguntas. Ele é muito lido? Muda pouco? **Pode estar atrasado?** Se a terceira resposta for não, como no saldo, ele não vai para a cópia que decide.
Outro conselho: vários bancos deixam escolher a consistência **por operação**. A mesma tabela pode ter a leitura do saldo forte e a leitura do histórico eventual. Saber pedir isso é uma das ferramentas mais baratas que você tem.
E um truque simples para a garantia do meio: depois que alguém edita o próprio perfil, durante alguns segundos as leituras **dessa pessoa** vão para a fonte. Os outros continuam lendo a cópia. Ela vê a própria edição, e a fonte quase não sente. A versão mais precisa do truque: guarde o ponto do registro em que a escrita entrou e leia de uma réplica que já chegou até ele.

### 6. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: escolha a consistência por tipo de dado e por tipo de leitura. Telas leem cópias; decisões leem a fonte da verdade.
Na próxima aula: o teorema CAP, contado do jeito certo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Qual a diferença entre consistência fraca e consistência eventual?
2. Classifique como "exibição" ou "decisão": (a) o estoque mostrado na página do produto; (b) o estoque conferido ao fechar o pedido; (c) o saldo no topo do app; (d) o saldo antes de aprovar um Pix.
3. Uma pessoa edita o nome no perfil, recarrega e vê o nome antigo. Que garantia do meio resolveria isso?

<details><summary>Respostas</summary>

1. A fraca não promete nada sobre ver a última escrita. A eventual promete, além disso, que as cópias acabam ficando iguais se as escritas pararem, só que sem prazo.
2. (a) exibição; (b) decisão; (c) exibição; (d) decisão.
3. "Ler o que eu escrevi" (*read-your-writes*): quem escreveu passa a ler da fonte, ou de uma cópia que já recebeu a sua escrita.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Liste dez dados do projeto-espinha (ou da loja do aluno). Para cada um, escreva: **quanto tempo ele pode atrasar** sem prejuízo (zero, segundos, minutos, horas).
2. Para os que têm "zero", ache no código **onde a decisão lê esse dado**. Ela lê a fonte da verdade ou uma cópia (cache, réplica, tabela de leitura)?
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para procurar no seu código leituras de cache ou de réplica usadas antes de um `if` que decide algo (cobrar, liberar, aprovar). Confira cada resultado à mão.

## Frase-resumo

> **Escolha a consistência por tipo de dado e por tipo de leitura: telas leem cópias, decisões leem a fonte da verdade.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Consistência forte (linearizabilidade) | depois de uma escrita confirmada, toda leitura vê o valor novo, como se houvesse uma cópia só |
| Consistência fraca | nenhuma promessa de que a leitura vê a última escrita |
| Consistência eventual | fraca, com a promessa de que as cópias ficam iguais se as escritas pararem, sem prazo |
| Ler o que eu escrevi (*read-your-writes*) | quem escreveu sempre vê a própria escrita |
| Leituras monotônicas | quem já viu um valor novo não volta a ver um mais velho |
| Fonte da verdade | o lugar onde a escrita é confirmada; as outras cópias derivam dele |
| Leitura de decisão × leitura de exibição | a que o sistema usa para agir × a que só mostra algo na tela |
