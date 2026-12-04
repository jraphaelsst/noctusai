# Aula 3.1 — Onde mora o estado

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Dados: o básico que ninguém pode pular |
| Duração-alvo | ~4,5 min de narração (≈ 794 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno distingue, num app real, o que é guardado (banco), o que é calculado (servidor) e o que é temporário (memória, cache), usando a pergunta "se sumir agora, o que se perde?". |
| Pré-requisito | Módulo 0 (aula 0.2) · aula 1.4 (cliente e servidor) |
| Fontes (internas, não narradas) | DDIA cap. 1 (pp. 1–3, fig. 1-1: banco, cache e código da aplicação como um sistema de dados) · S3 L04 (cache-aside; insights I1-78, I1-79) · S3 L05 (camada sem estado, `s3-mapa-do-arquiteto-part2.md`) · conhecimento de livro-texto: sessão em memória vs armazenamento compartilhado, serviços sem estado, preço registrado no pedido · Renato Augusto, YouTube `jzMghF8n26E` [07:31–08:31] (o saldo como reflexo do extrato: estado derivado) · exemplo genérico nosso (mensagem de chat apagada que sobrevive na notificação, no índice de busca e no backup) · LGPD, Lei 13.709/2018, art. 6º, III (necessidade/minimização). Versão precisa ensinada: o fenômeno é proliferação de cópias derivadas; minimização é coletar só o necessário |
| Aplicação de referência | carrinho do Mercado Livre (banco, sessão, cache), real (ver `../../APLICACOES-DE-REFERENCIA.md`). Só comportamento observável pelo usuário; nada sobre a arquitetura interna do app. Extrato bancário (saldo como soma das linhas), genérico. Mensagem de chat apagada que deixa rastro, genérico. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): saldo como reflexo do extrato (estado derivado) e "toda cópia tem vida própria" (proliferação de cópias derivadas, minimização) no "Da prática"; saiu o conselho do preço em cache. · exemplo trocado por um genérico (decisão do dono), 2026-12-04: "toda cópia tem vida própria" usa uma mensagem de chat apagada (notificação, índice de busca, backup). |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** a peça **Cliente** desenhada como um celular, com um carrinho de compras genérico: três produtos e o total "R$ 287,00" (valores de exemplo). O celular sai de cena; entra a peça Cliente desenhada como um notebook, com o mesmo carrinho e os mesmos três produtos. Uma pergunta aparece no topo: "onde estavam os três produtos?".

**NARRAÇÃO:**
Você coloca três produtos no carrinho pelo celular, fecha o app e, à noite, abre o site no computador. Os três produtos estão lá.
Onde eles estavam esse tempo todo? Não só no seu celular, senão o computador não saberia deles.
Essa pergunta tem nome em arquitetura: **onde mora o estado?**

### 2. O conceito: guardado, calculado, temporário (≈ 1 min 5 s)

**TELA:** três colunas. "Guardado", com a peça Banco de dados. "Calculado", com a peça **Servidor (API)** e um cartão de extrato: três linhas (+500, −120, −80) e, embaixo, "saldo = 300" como soma das linhas (valores de exemplo). "Temporário", com a peça Cache e um retângulo cinza com o rótulo "memória". Cada coluna acende quando é narrada. No fim, uma faixa atravessa as três: "se sumir agora, o que se perde?".

**NARRAÇÃO:**
**Estado** é tudo aquilo que o sistema precisa lembrar entre uma ação e outra. E ele mora em três lugares diferentes.
**Primeiro: o que é guardado.** Fica no banco de dados, gravado em disco, e sobrevive a um servidor que reinicia ou cai. É a fonte da verdade: se o banco diz que o carrinho tem três itens, ele tem três itens.
**Segundo: o que é calculado.** É o que o servidor produz na hora, a partir do que está guardado. O total do carrinho, por exemplo: o preço de cada item vezes a quantidade, tudo somado. Não precisa ser guardado, porque dá para calcular de novo a qualquer momento. O saldo da sua conta é outro exemplo: ele é o reflexo das linhas do extrato, a soma de tudo o que entrou e saiu.
**Terceiro: o que é temporário.** Fica na memória do servidor ou num cache. É rápido, mas pode sumir: o servidor reinicia, a memória enche, o cache expira. Por isso, o temporário precisa ser uma cópia, ou algo que dá para refazer.
Para separar os três, use uma pergunta só: **se isso sumir agora, o que se perde?** Se a resposta for "a informação, para sempre", o lugar dela é o banco. Se for "só o tempo de refazer", ela pode ser calculada ou temporária.

### 3. Exemplo real: o carrinho (≈ 1 min 15 s)

**TELA:** três camadas da esquerda para a direita: Cliente (celular), Servidor (API) e Banco de dados, com a peça Cache ao lado do servidor. Etiquetas deslizam, uma por vez, para a sua camada: "itens do carrinho" vai para o Banco de dados; "total e frete" vai para o Servidor (API); "dados de um produto muito visitado" vai para o Cache; "quem está logado" vira um cartão "sessão" dentro da memória do servidor. Depois, um segundo servidor aparece; uma requisição cai nele e o cartão "sessão" não está lá (um ponto de interrogação). Por fim, a etiqueta "total" sai do Servidor (API) e entra no Banco de dados, presa a um cartão "pedido fechado".

**NARRAÇÃO:**
Vamos aplicar isso a um carrinho como o do Mercado Livre.
Os itens do carrinho são **guardados**. Eles aparecem no computador porque estão do lado do servidor, ligados à sua conta, e não só no aparelho.
O total e o frete são **calculados**. O servidor soma os preços e consulta o frete quando você abre o carrinho. Se o preço de um produto mudou desde ontem, o total já vem certo.
Os dados de um produto muito visitado podem ficar num **cache**, que é temporário. Se o cache for apagado, nada se perde: o servidor busca de novo no banco, só que um pouco mais devagar.
A **sessão**, que é a informação de quem está logado, é um caso interessante. Se ela mora só na memória de um servidor e esse servidor reinicia, você é deslogado. E se existem dois servidores, a próxima requisição pode cair no outro, que não conhece você. Por isso, sistemas maiores tiram a sessão da memória do servidor: guardam num lugar compartilhado, ou num token que viaja com cada requisição.
Agora, um detalhe que separa quem entendeu: quando você fecha a compra, o total **deixa de ser calculado e passa a ser guardado**. O pedido registra o preço daquele momento. Se amanhã o preço mudar, o seu pedido não pode mudar junto. Um fato do passado não se recalcula.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança com três pratos em sequência. "Guardar": seguro, mais lento, duas versões para manter iguais. "Calcular": sempre atual, gasta processamento a cada pedido. "Temporário": rápido, mas pode estar velho ou sumir. Cada prato desce quando o seu preço é narrado.

**NARRAÇÃO:**
Cada lugar cobra um preço.
Guardar é seguro, mas é o caminho mais lento e ocupa espaço. E se você guarda algo que também dá para calcular, passa a ter duas versões que precisam concordar.
Calcular está sempre atualizado, mas gasta processamento em toda requisição. Com milhões de pessoas abrindo o carrinho, isso pesa.
E o temporário é rápido justamente porque não tem garantia: o cache pode estar mostrando um dado velho, e a memória pode sumir.
Decidir onde cada dado mora é decidir qual desses preços você aceita.

### 5. Da prática (≈ 55 s)

**TELA:** dois servidores lado a lado, os dois vazios por dentro. Setas de requisição alternam entre eles. A sessão e o carrinho ficam fora, embaixo, no Banco de dados e no Cache compartilhados. Um terceiro servidor entra, um dos antigos sai, e nenhuma requisição se perde. Depois, outra cena: um cartão "mensagem do chat" (a fonte) e, saindo dele, cópias que se espalham: "notificação já entregue", "índice de busca", "backup de ontem à noite". A fonte é apagada e fica tracejada; as cópias continuam acesas, formando um rastro. No fim, um carimbo: "colete só o necessário".

**NARRAÇÃO:**
Dois conselhos de quem trabalha com isso.
O primeiro: **deixe o servidor sem estado**, o que em inglês se chama *stateless*. Tudo o que precisa sobreviver vai para fora dele, para o banco ou para um cache compartilhado. Assim, qualquer servidor atende qualquer requisição, e dá para ligar mais servidores ou desligar um sem que ninguém perceba. Isso volta no módulo de desempenho.
O segundo: **toda cópia tem vida própria**. Pense numa mensagem apagada num chat. Ela sumiu da conversa, mas o texto continua na notificação que já foi entregue no aparelho do outro lado, no índice de busca do servidor e no backup de ontem à noite. Apagar a fonte não apagou as cópias.
Isso tem nome: proliferação de cópias derivadas. Cache, log e arquivo temporário também são cópias. Antes de criar uma, pergunte quem vai apagá-la. E a melhor defesa vem antes: coletar só o dado necessário, o que a LGPD chama de **minimização**.

### 6. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o banco guarda o que não pode se perder, o servidor calcula o que dá para refazer, e a memória e o cache seguram cópias temporárias. E cópia sobrevive ao original. Para decidir, pergunte: se sumir agora, o que se perde?
Na próxima aula: onde mora quase tudo que é guardado, o banco relacional.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O cache de um app é apagado sem querer. O que o usuário perde? E se fosse o banco de dados?
2. O total do carrinho é calculado. Por que o total de um pedido já fechado precisa ser guardado?
3. Você apaga uma mensagem num app. Por que ela ainda pode existir em algum lugar, e o que um sistema pode fazer para que isso aconteça menos?

<details><summary>Respostas</summary>

1. Com o cache, só velocidade: o servidor busca de novo no banco. Com o banco, a informação em si, porque ele é a fonte da verdade.
2. Porque é um fato do passado: o preço daquele momento. Se fosse recalculado, mudaria junto com o preço atual do produto.
3. Porque cópias derivadas (cache, log, arquivo temporário, backup) sobrevivem ao original. O sistema pode saber onde estão as cópias e quem as apaga, e coletar só o dado necessário (minimização).
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Escolha um app que você usa todo dia (de música, de banco, de mensagens, ou o mesmo das aulas anteriores).

1. Liste **seis informações** que aparecem numa tela desse app (por exemplo: a playlist, a música tocando agora, o número de seguidores, quem está logado).
2. Classifique cada uma: **guardada**, **calculada** ou **temporária**. Para decidir, responda por escrito: "se sumir agora, o que se perde?".
3. Ache pelo menos uma informação que é calculada enquanto você usa e **passa a ser guardada** num certo momento, como o total do carrinho que vira o total do pedido.
4. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) a mesma classificação para o mesmo app. Onde ela discordar de você, aplique a pergunta "se sumir, o que se perde?" e decida quem está certo, com as suas palavras.

## Frase-resumo

> **O banco guarda o que não pode se perder, o servidor calcula o que dá para refazer, o cache segura cópias. Pergunte: se sumir agora, o que se perde?**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Estado | tudo o que o sistema precisa lembrar entre uma ação e outra |
| Fonte da verdade | o lugar cuja versão de um dado vale quando há cópias que discordam |
| Dado calculado | resultado produzido na hora, a partir do que está guardado |
| Sessão | a informação de quem está logado, mantida entre uma requisição e outra |
| Token | um comprovante que o cliente envia em cada requisição, no lugar de uma sessão guardada no servidor |
| Servidor sem estado (*stateless*) | servidor que não guarda nada que precise sobreviver; qualquer um atende qualquer requisição |
| Proliferação de cópias derivadas | cópias de um dado (cache, log, índice de busca, backup) que se espalham e sobrevivem ao original apagado |
| Minimização | coletar e guardar só o dado necessário para a finalidade (LGPD, art. 6º) |
| Cache | cópia temporária e rápida de um dado; perdê-la custa tempo, não informação |
