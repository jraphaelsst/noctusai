# Aula 3.3 — Transações e ACID na vida real

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Dados: o básico que ninguém pode pular |
| Duração-alvo | ~3,8 min de narração (≈ 658 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica o problema que cada letra de ACID resolve (falha no meio, dado inválido, acesso simultâneo, perda do que foi confirmado) e o que commit e rollback fazem. |
| Pré-requisito | Aulas 3.1 e 3.2 |
| Fontes (internas, não narradas) | S3 L03 (ACID, commit/rollback; insights I1-23, I1-48) · DDIA cap. 7 (significado preciso de cada letra; o C depende da aplicação; isolamento serializável vs níveis fracos; durabilidade não é absoluta) · S3 part 2 §8 (o C de ACID ≠ o C de CAP) · conhecimento de livro-texto: atualização perdida com leitura-e-escrita sob *read committed*, `SELECT … FOR UPDATE`, transações curtas sem chamada externa |
| Aplicação de referência | transferência via Pix, real (ver `../../APLICACOES-DE-REFERENCIA.md`). Simplificação declarada na aula: as duas contas no mesmo banco. Pix entre instituições atravessa sistemas e fica para a aula 12.8. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** uma transferência Pix de "R$ 100,00" (valores de exemplo) da conta A para a conta B, as duas na peça Banco de dados. Duas operações aparecem em sequência: "tirar 100 de A" e "pôr 100 em B". A primeira acontece; o saldo de A cai. Entre as duas, a peça Servidor (API) fica cinza, com o rótulo de alerta "servidor caiu". O dinheiro fica parado no meio, sem dono.

**NARRAÇÃO:**
Você faz um Pix de cem reais. Para o sistema, isso são pelo menos duas operações: tirar cem reais da sua conta e colocar cem reais na conta de quem recebe.
Agora imagine que o servidor cai bem no meio, entre a primeira e a segunda.
O dinheiro saiu da sua conta e não chegou a lugar nenhum. É para impedir isso que existe a **transação**.

### 2. O conceito: transação, commit e rollback (≈ 35 s)

**TELA:** as duas operações entram numa caixa com o rótulo "transação". Dois finais possíveis saem dela: "COMMIT", com as duas operações valendo; e "ROLLBACK", com as duas desfeitas e os saldos voltando ao valor de antes. No canto, uma nota pequena: "aqui: as duas contas no mesmo banco".

**NARRAÇÃO:**
Uma **transação** é um grupo de operações que o banco trata como uma unidade.
Você abre a transação, faz as operações e, no final, pede o **commit**: "confirme tudo". Se algo dá errado no meio, acontece o **rollback**: tudo o que foi feito naquela transação é desfeito, como se nunca tivesse começado.
Para simplificar, pense nas duas contas no mesmo banco. Entre bancos diferentes, o Pix atravessa vários sistemas, e esse é assunto do módulo doze.
As garantias que um banco de dados dá às transações têm uma sigla famosa: **ACID**. São quatro letras, e cada uma resolve um problema diferente.

### 3. As quatro letras, no Pix (≈ 1 min 30 s)

**TELA:** quatro cartões em linha: A, C, I, D. Cada um acende com o seu problema escrito embaixo: A, "caiu no meio"; C, "saldo inválido"; I, "dois Pix ao mesmo tempo"; D, "acabou a luz depois do OK". No cartão I, a animação mostra dois Pix de "R$ 80" saindo de uma conta com "R$ 100"; os dois leem "100", os dois passam, e o saldo termina em "−R$ 60", na cor de alerta. Depois a cena se repete com um cadeado na linha do saldo: o segundo Pix espera, lê "20" e é recusado.

**NARRAÇÃO:**
**A, de atomicidade.** O problema: falhar no meio. A garantia: ou tudo acontece, ou nada acontece. O débito e o crédito valem juntos, ou nenhum dos dois vale. Atômico, aqui, quer dizer indivisível. Não tem nada a ver com velocidade.
**C, de consistência.** O problema: o dado ficar inválido. As regras do negócio, como "o saldo não pode ficar negativo" ou "uma transferência não cria nem some com dinheiro", continuam verdadeiras depois da transação. Um detalhe que pouca gente conta: quem define essas regras é a aplicação. O banco ajuda a garantir algumas delas, com restrições no esquema, mas não adivinha a regra que ninguém escreveu.
**I, de isolamento.** O problema: duas transações ao mesmo tempo. Você tem cem reais e dispara dois Pix de oitenta quase no mesmo instante. Se cada um lê o saldo, vê cem e segue em frente, os dois passam, e a conta fica com sessenta reais negativos. Isolamento é a garantia de que transações simultâneas não se atrapalham. Atenção: o nível de isolamento padrão de muitos bancos **não** bloqueia esse caso sozinho. Você precisa pedir, travando a linha do saldo, ou fazendo a checagem e o débito numa operação só. Os níveis de isolamento têm uma aula inteira no módulo doze.
**D, de durabilidade.** O problema: perder o que já foi confirmado. Depois que o banco respondeu "confirmado", a transferência sobrevive mesmo que o servidor desligue no segundo seguinte, porque já foi gravada em armazenamento permanente. Mas durabilidade não é imortalidade: se o disco for destruído e não houver cópia, nenhum banco salva o dado. Por isso existem réplicas e backups.

### 4. O que você abre mão (≈ 20 s)

**TELA:** várias transações numa fila diante de uma linha com cadeado; a primeira segura o cadeado e as outras esperam. Um relógio corre e um medidor "operações por segundo" desce. Depois, dois bancos separados, cada um com a sua caixa "transação", e uma seta entre eles que nenhuma das duas caixas cobre.

**NARRAÇÃO:**
Garantia custa. Para isolar, o banco às vezes faz uma transação **esperar** a outra terminar. Quanto mais longa a transação, mais gente fica na fila, e menos operações por segundo o banco aguenta.
E a garantia vale dentro de um banco de dados. Quando a operação atravessa sistemas diferentes, uma transação só não alcança tudo, e é preciso outra técnica.

### 5. Da prática (≈ 40 s)

**TELA:** uma caixa "transação" aberta; de dentro dela, uma seta sai para a peça Servidor (API) de um "gateway de pagamento" externo e fica girando. Atrás, outras transações se acumulam esperando o cadeado. Depois a cena se refaz: a chamada ao gateway acontece fora da caixa, e a transação fica curta, só com as gravações.

**NARRAÇÃO:**
Dois conselhos de quem trabalha com isso.
O primeiro é de carreira: ACID é uma das perguntas mais comuns em entrevista técnica, e muita gente não consegue explicar letra por letra. E quem pula ACID agora volta para ele depois, porque toda a discussão de consistência em sistemas distribuídos é feita em comparação com essas garantias.
O segundo é técnico: **mantenha a transação curta**. Não deixe uma transação aberta esperando um serviço externo, como um gateway de pagamento. Se ele demorar trinta segundos, a linha fica travada por trinta segundos, e todo mundo que precisa dela espera junto. Chame o serviço externo fora da transação, e use a transação só para gravar o resultado.

### 6. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha, com os quatro cartões A, C, I, D embaixo.

**NARRAÇÃO:**
Resumindo: uma transação faz várias operações valerem como uma só. Atomicidade resolve a falha no meio, consistência protege as regras, isolamento resolve o acesso ao mesmo tempo, e durabilidade garante que o confirmado fica.
Na próxima aula: como o banco acha uma linha entre bilhões sem olhar todas. Os índices.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O servidor cai entre o débito e o crédito de uma transferência. Qual letra de ACID impede que o dinheiro suma, e como?
2. Dois Pix de R$ 80 saem ao mesmo tempo de uma conta com R$ 100. Qual letra trata disso, e por que só "usar uma transação" pode não bastar?
3. Por que não é uma boa ideia chamar um gateway de pagamento de dentro de uma transação aberta?

<details><summary>Respostas</summary>

1. A, de atomicidade: a transação não teve commit, então o banco desfaz o débito (rollback) e é como se nada tivesse acontecido.
2. I, de isolamento. O nível de isolamento padrão de muitos bancos deixa as duas transações lerem o mesmo saldo; é preciso travar a linha ou fazer a checagem e o débito numa operação só (ou usar um nível de isolamento mais forte).
3. Porque a transação fica aberta, segurando travas, enquanto espera o serviço externo; todo mundo que precisa daquelas linhas espera junto e o banco atende menos operações por segundo.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Veja uma transação acontecer de verdade, com a ajuda da IA que você usa (no curso, o Claude Code serve de exemplo).

1. Peça à IA os comandos para criar, no **SQLite**, uma tabela de contas com saldo e a regra "saldo não pode ser negativo" (uma restrição `CHECK`). Crie duas contas, com R$ 100 e R$ 0.
2. Abra uma transação (`BEGIN`), faça o débito e o crédito, e termine com `ROLLBACK`. Consulte os saldos: o que mudou?
3. Repita terminando com `COMMIT`. Consulte de novo.
4. Tente transferir R$ 150 da conta que tem R$ 100. Qual letra de ACID apareceu aqui, e quem escreveu a regra: você ou o banco?
5. Pense num app que você usa: escreva uma ação dele que precisa ser **tudo ou nada**, e o que daria errado se ela parasse no meio.

## Frase-resumo

> **Uma transação faz várias operações valerem como uma só. A resolve a falha no meio, C protege as regras, I resolve o acesso ao mesmo tempo, D guarda o confirmado.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Transação | grupo de operações que o banco trata como uma unidade |
| Commit | o pedido de confirmar tudo o que foi feito na transação |
| Rollback | desfazer tudo o que foi feito na transação, como se ela nunca tivesse começado |
| Atomicidade | tudo ou nada: a transação não fica pela metade |
| Consistência (em ACID) | as regras do negócio continuam valendo depois da transação; quem define as regras é a aplicação |
| Isolamento | transações simultâneas não se atrapalham; o quanto, depende do nível escolhido |
| Durabilidade | o que foi confirmado sobrevive a uma queda do servidor |
| Restrição (*constraint*) | regra declarada no esquema que o banco recusa violar (ex.: saldo ≥ 0) |
| Trava (*lock*) | marca que faz outras transações esperarem para mexer na mesma linha |
