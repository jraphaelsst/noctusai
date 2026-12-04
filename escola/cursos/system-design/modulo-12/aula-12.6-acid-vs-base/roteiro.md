# Aula 12.6 — ACID vs BASE

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~3,6 min de narração (≈ 628 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe o que cada modelo promete (ACID: tudo ou nada, regras, isolamento e durabilidade dentro de um banco; BASE: disponível, estado que muda sozinho, consistência eventual) e escolhe por operação, não por empresa. |
| Pré-requisito | Aula 3.3 (transações e ACID) · Aulas 12.2 e 12.4 |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `wfcEM5GNOaE` [01:30–03:30] (o checkout do monólito numa transação só; a atomicidade) e [05:01–06:31] (o checkout dividido entre serviços perde o tudo-ou-nada) · S3 insights I1-23, I2-60 · DDIA cap. 7 (o significado de cada letra; o C é da aplicação; "ACID" varia entre bancos) · Pritchett, *BASE: An Acid Alternative*, ACM Queue, 2008 |
| Precisão ensinada (⚠) | o "C" do ACID é uma propriedade da aplicação (o banco só garante as regras que estiverem escritas como restrição); o "I" do ACID quase nunca é serializável por padrão (aula 12.2); BASE não é um padrão nem uma garantia técnica, é uma postura de projeto; a escolha é por operação, e um mesmo sistema usa os dois |
| Aplicação de referência | contador de curtidas (BASE serve) × transferência entre contas (ACID) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: dois nomes que parecem rivais (≈ 25 s)

**TELA:** duas palavras grandes, "ACID" e "BASE", uma de cada lado, como se fossem times. A linha do meio se apaga e as duas palavras passam a ficar na mesma página, cada uma ao lado de uma operação.

**NARRAÇÃO:**
ACID e BASE costumam aparecer como rivais: bancos relacionais de um lado, bancos distribuídos do outro. Como se você escolhesse um time.
Não é assim. Cada sigla é **uma lista de promessas**. E a pergunta útil não é "qual time?". É: **esta operação precisa de quais promessas?**

### 2. O que o ACID promete (≈ 1 min 20 s)

**TELA:** a peça **Banco de dados** com uma moldura de transação tracejada em volta de três linhas (padrão P20): "criar pedido", "baixar estoque", "registrar pagamento". As quatro letras entram uma por vez, cada uma com uma frase:
- A: "falhou no meio? nada fica"
- C: "as regras da aplicação continuam valendo (com restrições escritas)"
- I: "o que se vê das outras transações (o nível importa: aula 12.2)"
- D: "confirmou? sobrevive a uma queda"

**NARRAÇÃO:**
**A, atomicidade.** Um grupo de escritas acontece inteiro ou não acontece. Se algo falhar no meio, o banco descarta tudo. Não sobra pedido criado sem estoque baixado.
**C, consistência.** As regras do seu negócio continuam valendo depois da transação, como "estoque nunca negativo". Um detalhe importante: essas regras são **suas**. O banco só garante as que você escreveu como restrição. O resto depende do seu código.
**I, isolamento.** O quanto uma transação enxerga das outras ao mesmo tempo. Você viu na aula dois que o padrão quase nunca é o nível mais forte. "Tem ACID" não quer dizer "não tem anomalia".
**D, durabilidade.** Depois que o banco disse "confirmado", o dado sobrevive a uma queda da máquina.
Uma condição atravessa as quatro letras: elas valem **dentro de um banco**. Quando a operação atravessa dois bancos, nenhuma delas vem de graça.

### 3. O que o BASE promete (≈ 1 min)

**TELA:** três cartões com as letras do BASE: "Basicamente disponível: responde, mesmo que com dado velho" · "eStado flexível: as cópias mudam sozinhas enquanto se acertam" · "Eventualmente consistente: ficam iguais, sem prazo". Ao lado, um contador de curtidas em três réplicas tracejadas, mostrando 1.203, 1.205 e 1.204 (valores de exemplo), que convergem para 1.205.

**NARRAÇÃO:**
O **BASE** é outra lista, bem mais curta. O nome é um trocadilho com o ACID: em inglês, as duas palavras são ácido e base, os opostos da química.
**Basicamente disponível**: o sistema responde, mesmo que com um dado um pouco velho.
**Estado flexível**: o valor de uma cópia pode mudar sozinho, sem ninguém escrever, enquanto as cópias se acertam.
**Eventualmente consistente**: se as escritas pararem, as cópias ficam iguais, sem prazo definido.
Repare no tom: quase não há garantia. E é de propósito. O BASE não é um padrão técnico. É uma **postura de projeto**: aceitar promessas fracas para ganhar disponibilidade e escala. O preço vai para o seu código, que precisa lidar com estado intermediário, conflito e nova tentativa.

### 4. Escolher por operação (≈ 1 min)

**TELA:** um único sistema de rede social com dois caminhos. "Curtir" vai para três réplicas tracejadas com a etiqueta "BASE serve". "Transferir saldo da carteira" vai para uma peça **Banco de dados** com a moldura de transação e a etiqueta "ACID". Depois, a moldura do checkout se quebra em três peças Banco de dados de três serviços, cada um com a sua moldura, e entre elas uma interrogação: "e o tudo ou nada?".

**NARRAÇÃO:**
Um contador de curtidas pode ser BASE. Se a contagem ficar dois segundos atrás, ninguém perde nada, e o sistema aguenta picos enormes.
Uma transferência entre contas precisa de ACID. Ou o dinheiro sai de uma conta e entra na outra, ou nada acontece.
E as duas coisas convivem **no mesmo sistema**. A escolha é por operação, não por empresa nem por produto.
Agora a parte que leva às próximas aulas. Num sistema único, o checkout inteiro cabe numa transação. Quando ele é dividido em serviços, cada um com o próprio banco, a moldura se quebra em três. O tudo ou nada **acabou**, a não ser que um protocolo coordene os três, como você vai ver. Como gravar e avisar outro sistema sem perder nada, e como desfazer um checkout pela metade, são as duas próximas aulas.

### 5. O que você abre mão (≈ 20 s)

**TELA:** a balança. Prato "ACID": "garantias fortes, mas presas a um banco e com custo de coordenação". Prato "BASE": "escala e disponibilidade, mas a complexidade vai para o código". Depois, uma etiqueta "tem ACID" ganha duas perguntas penduradas: "qual isolamento padrão?" e "confirmou e caiu: sobrevive?".

**NARRAÇÃO:**
A troca: o ACID dá garantias fortes, mas presas a um banco e com custo de coordenação. O BASE dá escala e disponibilidade, e manda a complexidade para o seu código.
E um aviso: "este banco tem ACID" diz pouco sozinho. Pergunte qual nível de isolamento é o padrão e o que acontece com uma escrita confirmada se a máquina cair um segundo depois.

### 6. Da prática (≈ 40 s)

**TELA:** à esquerda, um servidor único com três gavetas (pedidos, estoque, pagamento) e uma moldura de transação em volta. À direita, a mesma loja em três caixas separadas, sem moldura comum (padrão P4). Um rótulo sobre a seta entre as duas: "o que você perde ao dividir".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: num sistema único, o checkout inteiro é uma transação só. Criar o pedido, baixar o estoque e registrar o pagamento acontecem juntos, ou nada acontece. É simples e é muito valioso.
Quando a empresa divide isso em serviços, perde essa garantia de graça e passa a precisar de padrões inteiros para compensar.
Na nossa opinião, isso é um bom motivo para manter juntos, no mesmo banco, os dados que **precisam mudar juntos**, enquanto der.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: ACID promete tudo ou nada dentro de um banco; BASE promete pouco, de propósito, em troca de escala. Escolha por operação.
Na próxima aula: o que acontece quando você precisa gravar no banco **e** avisar outro sistema.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Quem garante o "C" do ACID: o banco ou a aplicação?
2. O que o "E" do BASE promete e o que ele não promete?
3. Por que dividir um checkout em três serviços com três bancos faz perder a atomicidade?

<details><summary>Respostas</summary>

1. A aplicação define as regras. O banco só garante as que estiverem escritas como restrição (por exemplo, `CHECK (estoque >= 0)` ou `UNIQUE`).
2. Promete que as cópias ficam iguais se as escritas pararem. Não promete quando, nem que a leitura de agora mostra o valor mais novo.
3. Porque a transação vale dentro de um banco. Com três bancos, cada um confirma a sua parte sozinho; se o terceiro falhar, os dois primeiros já confirmaram.
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

1. Liste cinco operações do projeto-espinha (ou da loja do aluno). Para cada uma, escreva **ACID** ou **BASE serve**, e uma linha com o motivo.
2. Para uma operação marcada como ACID, escreva quais regras do negócio ela protege e **quais estão escritas como restrição no banco**. As que não estão dependem só do seu código.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para propor restrições (`CHECK`, `UNIQUE`, chave estrangeira) que transformem regras do seu código em regras do banco. Antes de aceitar, explique cada uma com as suas palavras.

## Frase-resumo

> **ACID promete tudo ou nada dentro de um banco; BASE promete pouco, de propósito, em troca de escala. Escolha por operação, não por empresa.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Atomicidade | um grupo de escritas acontece inteiro ou é descartado inteiro |
| Consistência (no ACID) | as regras do negócio continuam valendo; o banco só garante as escritas como restrição |
| Isolamento | o quanto uma transação enxerga das outras ao mesmo tempo (aula 12.2) |
| Durabilidade | o que foi confirmado sobrevive a uma queda |
| BASE | postura de projeto: basicamente disponível, estado flexível, eventualmente consistente |
| Estado flexível (*soft state*) | o valor de uma cópia pode mudar sem nova escrita, enquanto as cópias se acertam |
| Moldura de transação | o conjunto de escritas que entra na mesma transação; o que fica fora dela não tem tudo ou nada |
