# Aula 0.2 — Toda aplicação é um sistema de dados

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 0 · Como pensar em sistemas |
| Duração-alvo | ~3,7 min de narração (≈ 520 palavras a ~140 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno descreve qualquer aplicação como dados que entram, são guardados, consultados, transformados e enviados, e separa o dado original do dado derivado. |
| Pré-requisito | Aula 0.1 |
| Fontes (internas, não narradas) | DDIA cap. 1 (p. 1, "data-intensive") · S2 K1, K9 · S3 insight I2-30 |
| Aplicação de referência | iFood · Instagram (foto entra, é guardada, vira feed), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | **v2.1 (2026-12-04), aprovada pelo dono (v2) + legendas sincronizadas por palavra:** 3:00, 174,7 ppm (voz 1,10×), −16,0 LUFS / −1,9 dBTP, 0 violações em 50 legendas, sincronia .srt/.vtt/queimada ok. Histórico: v1 4:07 (pausas inseridas). Arquivos fora do git: `_private-studies/system-design/producao/aula-0.2/`. |
| Pendente para a próxima re-produção | passo 6 (adaptação ao Renato), 2026-12-04: o cartão de extrato em que o saldo é a soma das linhas (Renato Augusto, YouTube `jzMghF8n26E` [07:31–08:31]) entra só quando a aula for re-produzida; até lá, a ideia aparece na 3.1 e volta na 13.7 (event sourcing). Não foi aplicada agora porque a v2 foi aprovada pelo dono e nenhuma flag de precisão exige mudar a narração. A narração (≈ 523 palavras) fica abaixo da faixa nova de 600–850; aceita enquanto a aula produzida estiver aprovada. Roteiro sem mudança; nada a re-produzir por enquanto |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** duas lentes lado a lado sobre o mesmo app. Na lente da esquerda, telas e botões. Na da direita, setas e caixas com dados fluindo.

**NARRAÇÃO:**
Quando você olha para um aplicativo, o que você vê?
Quem programa há pouco tempo vê telas, botões, endpoints, controllers, tabelas.
Quem projeta sistemas vê outra coisa: dados. Dados chegando, dados parados, dados se movendo de um lugar para outro.
Nesta aula você vai trocar de lente.

### 2. O conceito: o ciclo do dado (≈ 1 min 30 s)

**TELA:** um ciclo com cinco verbos que acendem um por vez: Entra → É guardado → É consultado → É transformado → É enviado.

**NARRAÇÃO:**
Quase toda aplicação moderna tem um problema em comum, e ele não é velocidade de processador. O processador raramente é o limite.
O difícil é o dado: quanto dado existe, o quanto ele é complicado e a velocidade com que ele muda.
Por isso, um jeito poderoso de olhar para qualquer sistema é seguir o dado. Ele passa por cinco momentos.
Ele **entra**: alguém digita, clica, envia um arquivo.
Ele é **guardado**: vai para um lugar de onde pode ser encontrado depois.
Ele é **consultado**: alguém pede para ver.
Ele é **transformado**: é calculado, resumido, reorganizado.
E ele é **enviado**: sai para outra parte do sistema, ou para outro sistema.
Telas, endpoints e tabelas continuam existindo. Só que agora você enxerga o que eles fazem de verdade: mexer com dados.

### 3. Exemplo real: uma foto numa rede social (≈ 1 min 30 s)

**TELA:** um celular publica uma foto. A foto vira um ponto de luz que percorre o diagrama, deixando cópias pelo caminho.

**NARRAÇÃO:**
Você publica uma foto numa rede social.
A foto **entra** pelo app. Ela é **guardada** num armazenamento de arquivos, e os dados do post vão para o banco de dados: quem postou, quando, a legenda.
Esse registro é o **dado original**. É a fonte da verdade sobre o seu post.
Agora repare no que nasce a partir dele.
O sistema **transforma** a foto em versões menores, para carregar rápido no celular.
Ele **envia** o post para o feed dos seus seguidores.
Cada curtida atualiza um **contador**.
Em algum lugar, um sistema de recomendação aprende que você gosta de fotos de praia.
Miniaturas, feed, contador, recomendação: nada disso é o post original. São **dados derivados**: cópias e cálculos feitos a partir da fonte para servir outro uso, mais rápido ou mais útil.
Um sistema grande é exatamente isso: um dado original e uma rede de dados derivados se espalhando a partir dele.

### 4. O que você abre mão (≈ 1 min)

**TELA:** o post tem 1.000 curtidas no banco. O contador na tela mostra 998. Os dois números piscam lado a lado.

**NARRAÇÃO:**
Cada dado derivado é uma cópia. E toda cópia pode ficar diferente do original.
O contador mostra 998 curtidas, mas o banco já tem mil. Quem está certo?
O original. Sempre.
Essa é a regra que você leva desta aula: **para cada informação, saiba qual é a fonte da verdade.** O resto são cópias que podem atrasar, e o seu sistema precisa saber quanto atraso é aceitável.
Num contador de curtidas, alguns segundos de atraso não fazem mal a ninguém. No saldo de uma conta bancária, a conversa é outra. A gente volta nisso mais para frente no curso.

### 5. Da prática (≈ 30 s)

**TELA:** um diagrama de tabelas ligado por linhas se transforma num fluxo de eventos de negócio: "pedido criado", "pagamento aprovado".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: a grande virada de quem vira arquiteto é parar de pensar em tabelas e telas e passar a pensar no negócio, ou seja, no que acontece com o dado.
"Um pedido foi criado." "Um pagamento foi aprovado." Esses fatos são o coração do sistema. As tabelas são só onde eles ficam guardados.

### 6. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: toda aplicação é um sistema de dados. Siga o dado, ache a fonte da verdade e trate o resto como cópia.
Na próxima aula, a gente vê como um arquiteto julga um sistema: pelo comportamento dele.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Na maioria das aplicações modernas, o que costuma ser o problema mais difícil: a velocidade do processador ou os dados?
2. O que é um **dado derivado**? Dê um exemplo.
3. Se o número de curtidas mostrado num post estiver diferente do número real, qual dos dois está certo?

<details><summary>Respostas</summary>

1. Os dados: o volume, a complexidade e a velocidade com que eles mudam. O processador raramente é o limite.
2. Um dado calculado ou copiado a partir de outro, para servir um uso específico. Exemplos: o contador de curtidas, o relatório de vendas, as recomendações.
3. O dado original, a fonte da verdade. O contador é derivado e pode estar atrasado.
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Escolha uma ação que você faz todo dia num app (mandar mensagem, pagar uma conta, pedir um carro…).

1. Siga o dado pelos cinco momentos: onde ele **entra**, onde é **guardado**, quem **consulta**, o que é **transformado**, para onde é **enviado**.
2. Qual é o **dado original** dessa ação?
3. Cite **2 dados derivados** que provavelmente nascem dela.
4. Para cada derivado: quanto atraso em relação ao original seria aceitável? Segundos? Minutos? Nenhum?

## Frase-resumo

> **Siga o dado: ache a fonte da verdade e trate o resto como cópia.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Aplicação intensiva em dados | aquela cujo desafio principal é o dado (volume, complexidade, mudança), não o processador |
| Dado original (fonte da verdade) | o registro oficial de um fato; quando há dúvida, ele vence |
| Dado derivado | cópia ou cálculo feito a partir do original para servir outro uso |
| Armazenamento de arquivos | onde ficam arquivos grandes, como fotos e vídeos |
