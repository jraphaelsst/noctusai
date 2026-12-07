# Aula 0.2 — Toda aplicação é um sistema de dados

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 0 · Como pensar em sistemas |
| Duração-alvo | ~4,1 min de narração (≈ 718 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno descreve qualquer aplicação como dados que entram, são guardados, consultados, transformados e enviados, e separa o dado original do dado derivado. |
| Pré-requisito | Aula 0.1 |
| Fontes (internas, não narradas) | DDIA cap. 1 (p. 1, "data-intensive") · DDIA, introdução da Parte III (sistemas de registro × dados derivados: o derivado pode ser recriado a partir da fonte) · S2 K1, K9 · S3 insight I2-30 · E1, vídeo `E1:V03` [07:31–08:31] (o saldo como reflexo do extrato) |
| Aplicação de referência | iFood · Instagram (foto entra, é guardada, vira feed) · extrato bancário (o saldo é a soma das linhas), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): entra a seção 4 "O extrato: o teste do derivado" (estava pendente para a re-produção), com a regra "se apagar, dá para reconstruir?" (DDIA, definição de dado derivado); precisão na seção 2 ("nos aplicativos do dia a dia", não em toda aplicação); nova seção 7 "Com a IA" (decidir em cima de cópia; gravar em dois lugares sem dizer quem vence); teste reescrito em cenários; exercício ganha o passo 5; glossário ganha "teste do derivado"; duração recontada a ~175 palavras/min (a ficha usava 140). **A narração mudou: a v2.1 aprovada ficou fora do roteiro e precisa de nova produção com TTS** |
| Produção (vídeo) | **v2.1 (2026-12-04), aprovada pelo dono (v2) + legendas sincronizadas por palavra:** 3:00, 174,7 ppm (voz 1,10×), −16,0 LUFS / −1,9 dBTP, 0 violações em 50 legendas, sincronia .srt/.vtt/queimada ok. Histórico: v1 4:07 (pausas inseridas). Arquivos fora do git: `_private-studies/system-design/producao/aula-0.2/`. |
| Pendente para a próxima re-produção | aplicado em 2026-12-05: o extrato (E1, vídeo `E1:V03` [07:31–08:31]) entrou na seção 4; a ideia volta na 3.1 e na 13.7 (event sourcing). **Re-produzir a aula inteira (nova narração)**; o re-render cosmético da linha v1.4 (cor sucesso) deixa de ser necessário, porque a produção nova já nasce na linha atual |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** duas lentes lado a lado sobre o mesmo app. Na lente da esquerda, telas e botões. Na da direita, setas e caixas com dados fluindo.

**NARRAÇÃO:**
Quando você olha para um aplicativo, o que você vê?
Quem programa há pouco tempo vê telas, botões, endpoints, controllers, tabelas.
Quem projeta sistemas vê outra coisa: dados. Dados chegando, dados parados, dados se movendo de um lugar para outro.
Nesta aula você vai trocar de lente.

### 2. O conceito: o ciclo do dado (≈ 45 s)

**TELA:** um ciclo com cinco verbos que acendem um por vez: Entra → É guardado → É consultado → É transformado → É enviado.

**NARRAÇÃO:**
Quase toda aplicação moderna tem um problema em comum, e ele não é velocidade de processador. Nos aplicativos do dia a dia, o processador raramente é o limite.
O difícil é o dado: quanto dado existe, o quanto ele é complicado e a velocidade com que ele muda.
Por isso, um jeito poderoso de olhar para qualquer sistema é seguir o dado. Ele passa por cinco momentos.
Ele **entra**: alguém digita, clica, envia um arquivo.
Ele é **guardado**: vai para um lugar de onde pode ser encontrado depois.
Ele é **consultado**: alguém pede para ver.
Ele é **transformado**: é calculado, resumido, reorganizado.
E ele é **enviado**: sai para outra parte do sistema, ou para outro sistema.
Telas, endpoints e tabelas continuam existindo. Só que agora você enxerga o que eles fazem de verdade: mexer com dados.

### 3. Exemplo real: uma foto numa rede social (≈ 50 s)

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

### 4. O extrato: o teste do derivado (≈ 35 s)

**TELA:** um cartão de extrato bancário genérico, com linhas que entram uma por vez: "+ R$ 100", "− R$ 30", "+ R$ 50" (valores de exemplo). Embaixo, a linha "saldo" se forma como a soma das linhas: R$ 120. Depois, o saldo é apagado e recalculado a partir das linhas, com a etiqueta "derivado: dá para reconstruir". As linhas ganham a etiqueta "original: se apagar, perdeu".

**NARRAÇÃO:**
Um exemplo que você conhece: o extrato do banco. Cada linha é um fato: entraram cem reais, saíram trinta. O saldo é a soma das linhas.
Os bancos guardam o saldo pronto, para responder rápido. Mas ele é um derivado: se ele sumir, dá para recalcular a partir das linhas. Se uma linha sumir, nada a traz de volta.
Esse é o teste mais simples para separar os dois: **se eu apagar isto, consigo reconstruir a partir de outra coisa?** Se sim, é derivado. Se não, é o original, e é ele que você protege primeiro.

### 5. O que você abre mão (≈ 35 s)

**TELA:** o post tem 1.000 curtidas no banco. O contador na tela mostra 998. Os dois números piscam lado a lado.

**NARRAÇÃO:**
Cada dado derivado é uma cópia. E toda cópia pode ficar diferente do original.
O contador mostra 998 curtidas, mas o banco já tem mil. Quem está certo?
O original. Sempre.
Essa é a regra que você leva desta aula: **para cada informação, saiba qual é a fonte da verdade.** O resto são cópias que podem atrasar, e o seu sistema precisa saber quanto atraso é aceitável.
Num contador de curtidas, alguns segundos de atraso não fazem mal a ninguém. No saldo de uma conta bancária, a conversa é outra. A gente volta nisso mais para frente no curso.

### 6. Da prática (≈ 20 s)

**TELA:** um diagrama de tabelas ligado por linhas se transforma num fluxo de eventos de negócio: "pedido criado", "pagamento aprovado".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: a grande virada de quem vira arquiteto é parar de pensar em tabelas e telas e passar a pensar no negócio, ou seja, no que acontece com o dado.
"Um pedido foi criado." "Um pagamento foi aprovado." Esses fatos são o coração do sistema. As tabelas são só onde eles ficam guardados.

### 7. Com a IA (≈ 30 s)

**TELA:** um trecho de código genérico gerado pelo tile neutro "IA": "se estoque_no_cache > 0: vender". A palavra "cache" ganha o halo de alerta, e uma seta corrige a leitura para o Banco de dados. Depois, duas gravações em sequência, "banco" e "cache", com um ✗ entre elas e a pergunta "quem vence?".

**NARRAÇÃO:**
Peça à IA para seguir o dado de uma ação do seu projeto e marcar, para cada informação, qual é o original e quais são cópias.
E confira dois erros comuns no código que ela escreve. Ela decide em cima de uma cópia: confere o estoque no cache, ou o saldo num contador, quando a decisão devia ler o original. E ela grava em dois lugares, um depois do outro, sem dizer o que acontece se a segunda gravação falhar. Pergunte sempre: de onde vem este número, e quem vence se der diferença?

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: toda aplicação é um sistema de dados. Siga o dado, ache a fonte da verdade e trate o resto como cópia.
Na próxima aula, a gente vê como um arquiteto julga um sistema: pelo comportamento dele.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A página de um restaurante no app mostra "nota 4,7". Essa nota é dado original ou derivado? Como você sabe?
2. O saldo guardado de uma conta diz R$ 200, mas a soma das linhas do extrato dá R$ 170. Em qual você confia, e o que faz com o outro?
3. Quanto atraso em relação ao original é aceitável em cada caso: o contador de curtidas de um post; o estoque consultado na hora de fechar uma compra?

<details><summary>Respostas</summary>

1. Derivado: é calculada a partir das avaliações. Se a nota sumir, dá para recalcular; se as avaliações sumirem, não.
2. No extrato, que é o original. O saldo guardado é derivado: recalcule a partir das linhas (e investigue por que divergiu).
3. Curtidas: alguns segundos de atraso não fazem mal. Estoque na hora de fechar a compra: nenhum; a decisão lê o original, não uma cópia.
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Escolha uma ação que você faz todo dia num app (mandar mensagem, pagar uma conta, pedir um carro…).

1. Siga o dado pelos cinco momentos: onde ele **entra**, onde é **guardado**, quem **consulta**, o que é **transformado**, para onde é **enviado**.
2. Qual é o **dado original** dessa ação?
3. Cite **2 dados derivados** que provavelmente nascem dela.
4. Para cada derivado: quanto atraso em relação ao original seria aceitável? Segundos? Minutos? Nenhum?
5. Aplique o teste da aula a cada um: se ele sumir, dá para reconstruir a partir do original? Peça à IA que você usa a mesma análise e confira se ela marcou algum derivado como original, ou o contrário.

## Frase-resumo

> **Siga o dado: ache a fonte da verdade e trate o resto como cópia.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Aplicação intensiva em dados | aquela cujo desafio principal é o dado (volume, complexidade, mudança), não o processador |
| Dado original (fonte da verdade) | o registro oficial de um fato; quando há dúvida, ele vence |
| Dado derivado | cópia ou cálculo feito a partir do original para servir outro uso |
| Armazenamento de arquivos | onde ficam arquivos grandes, como fotos e vídeos |
| Teste do derivado | se apagar e der para reconstruir a partir de outra coisa, é derivado; se não, é original |
