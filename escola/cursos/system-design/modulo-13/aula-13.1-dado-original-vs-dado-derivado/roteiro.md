# Aula 13.1 — Dado original vs dado derivado

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Dados derivados: lote, fluxo e eventos |
| Duração-alvo | ~5,0 min de narração (≈ 881 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno separa a fonte da verdade das cópias que servem outros usos (cache, índice de busca, relatório, projeção), aplica o teste "se eu apagar, consigo reconstruir?", sabe que decisões leem a fonte e telas podem ler cópias, reconhece o CDC como um jeito de alimentar as cópias (o que mudou, não por quê; a intenção pede um evento gravado pelo código), mede a idade de cada cópia e faz a exclusão chegar a todas elas (marca de exclusão, retenção do backup). |
| Pré-requisito | Aula 0.2 (onde o original × derivado apareceu pela primeira vez); ajudam 3.4 (índices), 6.6 (cache) e 11.2 (réplicas) |
| Fontes (internas, não narradas) | DDIA cap. 10–12 (sistemas de registro × dados derivados; captura de mudanças; o banco "desagregado") · S2 K9 · E1, vídeo `E1:V04` [21:30–24:30] (banco de escrita como fonte da verdade; banco de leitura descartável e trocável; CDC lendo o log do banco) · `E1:V03` [32:31] (várias projeções dos mesmos fatos) · `E1:V12` [37:00] (consumidor que monta o estado pronto para leitura) · LGPD, Lei 13.709/2018, art. 18, VI (direito à eliminação dos dados) e art. 16 (conservação só nas hipóteses da lei) · documentação do PostgreSQL (WAL e replicação lógica) para a parte de CDC · documentação do Debezium (eventos de exclusão e *tombstones*) · padrão de arquitetura orientada a eventos da casa (evento com nome de intenção × mudança de linha) |
| Aplicação de referência | pedido de uma loja online (original) × cache, índice de busca, relatório e tela (derivados), real · sincronização de arquivos com a nuvem (LOCAL × REMOTO), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** o mesmo pedido "#1042" (valores de exemplo) aparece em cinco lugares ao mesmo tempo: na peça Banco de dados, num cartão da peça Cache, sob a lupa da peça Busca, numa linha de uma tabela "relatório de vendas" e na tela da peça Cliente. Os cinco mostram "pago". Só o do banco muda para "cancelado"; os outros quatro continuam "pago" por um instante, com um leve halo de alerta.

**NARRAÇÃO:**
Um pedido numa loja online não mora num lugar só. Ele está no banco de dados, numa cópia no cache, no índice de busca, no relatório de vendas e na tela do cliente.
Agora o pedido é cancelado. Por um instante, quatro desses lugares ainda dizem "pago".
Qual deles está certo? E, mais importante: qual deles você pode apagar sem perder nada?

### 2. O conceito: fonte da verdade e dado derivado (≈ 1 min 40 s)

**TELA:** o tile do Banco de dados ganha contorno em tinta e o rótulo "fonte da verdade". As outras quatro cópias ficam com contorno tracejado em cinza e o rótulo "derivado". De cada cópia sai uma pequena seta circular com o rótulo "reconstruir a partir da fonte". Depois, uma linha horizontal se desenha: "Banco de dados → log do banco (WAL) → CDC → Busca · Cache · relatório", com o ponto de dado correndo por ela. Por fim, lado a lado de estados: o ponto que sai do CDC tem a etiqueta "linha 1042: status pago → cancelado"; um segundo ponto, saindo do próprio código do pedido, tem a etiqueta "pedido cancelado pelo cliente · motivo: atraso".

**NARRAÇÃO:**
Você viu essa ideia no começo do curso. Agora ela vira ferramenta de arquitetura.
A **fonte da verdade**, também chamada de sistema de registro, é o lugar onde o fato é gravado primeiro e onde ele vale. Se ela diz que o pedido foi cancelado, ele foi cancelado.
Um **dado derivado** é qualquer coisa calculada a partir da fonte para servir outro uso: o cache, para ler rápido; o índice, para buscar por texto; o relatório, para somar; a tela já montada, para o cliente.
O teste que separa os dois é simples: **se eu apagar isto, consigo reconstruir a partir de outro lugar?** Se sim, é derivado. Se não, é fonte, e precisa de backup e de cuidado redobrado.
E como as cópias ficam em dia? Um jeito comum é o **CDC**, captura de mudanças de dados. Bancos como o Postgres gravam cada alteração num log interno, o WAL, antes de aplicá-la, para não perder nada numa queda. O CDC lê esse log, pela chamada replicação lógica, e repassa cada mudança para quem precisa. A cópia que nasce assim, montada para um uso, tem nome: **projeção**.
Repare no que o CDC entrega: "a linha mil e quarenta e dois mudou de pago para cancelado". Ele sabe **o quê** mudou, não **por quê**. Se a cópia precisa do motivo, por exemplo "cancelado pelo cliente" ou "cancelado por fraude", quem sabe é o código que fez a mudança, gravando um evento com esse nome. Você verá isso daqui a quatro aulas, na de arquitetura orientada a eventos. Regra prática: CDC quando você não pode mexer em quem escreve, ou quer copiar tabelas inteiras; evento gravado pelo código quando a intenção importa.

### 3. Exemplo real: a pasta sincronizada e a loja (≈ 1 min)

**TELA:** padrão LOCAL × REMOTO. O quadro se divide ao meio. À direita, "REMOTO": a peça Servidor (API) com a peça Armazenamento de arquivos em tinta. À esquerda, "LOCAL": um notebook com a mesma pasta, tracejada. Um arquivo é apagado no notebook; o ponto de dado volta do remoto e o recria. A cena volta à loja: o índice inteiro é apagado (a lupa fica cinza, peça apagada) e uma barra "reconstruindo a partir do banco" enche até o fim. A lupa volta à cor.

**NARRAÇÃO:**
Pense num app que sincroniza seus arquivos com a nuvem. A pasta no seu notebook parece ser "o arquivo". Mas, para o sistema, a cópia que vale está no servidor. A do notebook é derivada: se o disco morrer, você instala o app de novo e baixa tudo.
Na loja é igual. O pedido no banco é a fonte. O índice de busca é derivado. Se ele corromper, ninguém entra em pânico: você apaga e reconstrói lendo o banco. Leva tempo, mas não perde nada.
O relatório de vendas também é derivado. Se a conta sair errada, você corrige a fórmula e recalcula a partir do banco. Quem não sabe qual é a fonte acaba corrigindo o relatório à mão, e o erro volta no mês seguinte.
Repare na mudança de atitude. Uma cópia derivada pode trocar de tecnologia, ser refeita do zero ou ficar desligada por uma hora. A fonte, não.

### 4. O que você abre mão (≈ 40 s)

**TELA:** o cartão do Cache mostra "pago" enquanto o Banco de dados mostra "cancelado"; um relógio entre os dois conta "atraso". A seta de um botão "estornar pagamento" tenta ler do Cache, e um ✗ na cor de alerta aparece sobre ela. A seta é refeita indo direto ao Banco de dados. A seta de "lista de pedidos" continua lendo do Cache, sem alerta. Por fim, sobre cada cópia tracejada, um mostrador pequeno: "idade: 2 s", "idade: 40 s", "idade: 6 h" (valores de exemplo); o de 6 h ganha o halo de alerta.

**NARRAÇÃO:**
Toda cópia atrasa em relação à fonte. Às vezes milissegundos, às vezes minutos.
Esse atraso é aceitável para mostrar. Não é aceitável para decidir.
Daí a regra: **decisões leem a fonte da verdade; telas podem ler cópias.** O botão que estorna um pagamento consulta o banco. A lista de pedidos pode vir do cache.
E meça esse atraso. Cada cópia deveria mostrar a própria idade: há quantos segundos ela reflete a fonte. Uma cópia que parou de atualizar não dá erro; ela só fica velha, em silêncio.

### 5. Da prática (≈ 1 min 5 s)

**TELA:** duas raias, "escrita" e "leitura". Na escrita, o Banco de dados em tinta com uma etiqueta "aqui está o valor". Na leitura, uma peça tracejada é apagada e trocada por outra peça tracejada, sem que nada mude na raia de cima. Depois, um cartão "cliente: Ana" é apagado do Banco de dados e some, mas três peças tracejadas ao redor continuam com "Ana": "backup da semana passada", "índice de busca" e "log". Um selo pequeno: "pedido de exclusão (LGPD)". Por fim, no fluxo do CDC passa um ponto com a etiqueta "excluído: cliente 77" (a marca de exclusão); ao chegar, o cartão "Ana" some do índice de busca. O backup ganha um relógio "sai em 30 dias" (valor de exemplo).

**NARRAÇÃO:**
Quem trabalha com sistemas grandes costuma resumir assim: o valor está no banco onde se escreve. O banco de leitura você pode apagar, trocar de tecnologia, reconstruir. Se o de escrita se perder, não tem de onde refazer.
E tem o outro lado, que pouca gente lembra. Você apaga o cadastro de um cliente no banco principal. Só que ele continua no backup da semana passada, no índice de busca que ninguém reconstruiu e nas linhas de log que gravaram o e-mail dele. O original sumiu; as cópias derivadas ficaram.
A lição vale para qualquer sistema: **apagar a fonte não apaga as cópias.** Quando um cliente pede para excluir os dados dele, como a LGPD garante, você precisa saber onde estão todas as projeções.
Duas defesas resolvem quase tudo. Primeira: a exclusão também viaja como mudança, uma **marca de exclusão**. Uma cópia que só recebe linhas novas nunca fica sabendo que algo foi apagado. Segunda: o backup sai pelo prazo de retenção, e quem restaurar um backup antigo precisa reaplicar as exclusões feitas depois dele.

### 6. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA" com dois pedidos: "liste todas as cópias derivadas deste dado e diga de onde cada uma se reconstrói" e "escreva o consumidor que mantém o índice de busca em dia". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "corrige o valor direto na cópia (cache, relatório)? ✗" e "o consumidor ignora as exclusões? ✗".

**NARRAÇÃO:**
Com a IA, peça o inventário das cópias de um dado e, para cada uma, de onde ela se reconstrói. Depois, peça o código que mantém uma cópia em dia. E confira duas coisas.
Primeiro, onde ela corrige um erro. É comum a IA consertar o valor direto no cache ou no relatório. A correção vai na fonte, ou na regra que gera a cópia.
Segundo, se o consumidor trata exclusões. Muitas vezes ele só sabe inserir e atualizar, e o dado apagado continua na busca.

### 7. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha, com a fonte em tinta no centro e as cópias tracejadas em volta.

**NARRAÇÃO:**
Resumindo: para cada dado, saiba qual é a fonte da verdade. Todo o resto é derivado, pode atrasar, e deve poder ser apagado e reconstruído.
Na próxima aula: a mesma peça, a fila, usada para dois propósitos bem diferentes.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um colega propõe parar de fazer backup do índice de busca para economizar disco, e também da tabela de pedidos, "porque o índice já tem tudo". O que você aceita e o que você recusa, e com que teste?
2. O time de dados quer saber quantos pedidos foram cancelados **por fraude**. Alimentar o relatório com o CDC da tabela de pedidos basta? Por quê?
3. Um cliente pediu a exclusão da conta. Uma semana depois, ele ainda aparece na busca da loja. O que provavelmente falhou, e qual é a correção?

<details><summary>Respostas</summary>

1. Aceita para o índice e recusa para os pedidos. O teste é "se eu apagar, consigo reconstruir a partir de outro lugar?": o índice se reconstrói lendo o banco (é derivado); os pedidos não têm de onde ser refeitos (são a fonte) e precisam de backup.
2. Só se o motivo estiver numa coluna. O CDC diz o que mudou na linha ("pago → cancelado"), não por quê. Se o motivo só existe no código que cancelou, esse código precisa gravar um evento com a intenção ("cancelado por fraude").
3. A exclusão não chegou à cópia: o consumidor que alimenta a busca só trata linhas novas e alteradas. A correção é a exclusão viajar como mudança (marca de exclusão) e o consumidor apagar o item; e conferir as outras cópias da lista (logs, backups pelo prazo de retenção).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Escolha um app que você usa (ou o seu projeto do curso) e um dado importante dele, como um pedido, uma mensagem ou um perfil.

1. Liste **todos** os lugares onde esse dado aparece: banco, cache, busca, relatório, notificação, tela, backup, log, cópia no celular.
2. Marque qual é a fonte da verdade. Para cada cópia, escreva: como ela seria reconstruída e quanto atraso é aceitável.
3. Escolha uma **decisão** do app (cobrar, cancelar, liberar acesso). Ela lê a fonte ou uma cópia?
4. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para listar as cópias derivadas que ela enxerga no seu projeto. Compare com a sua lista: o que ela achou que você esqueceu? O que ela errou? Explique com as suas palavras antes de aceitar.
5. Bônus: um usuário pede para excluir a conta. De quantos lugares da sua lista o dado precisa sair?

## Frase-resumo

> **Para cada dado, saiba qual é a fonte da verdade. Todo o resto é derivado: pode atrasar e deve poder ser apagado e reconstruído.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Fonte da verdade (sistema de registro) | o lugar onde o fato é gravado primeiro e onde ele vale |
| Dado derivado | cópia ou cálculo feito a partir da fonte para outro uso; pode ser apagado e reconstruído |
| Projeção | cópia derivada montada no formato de um uso específico (uma tela, uma busca, um relatório) |
| CDC (captura de mudanças de dados) | ler o log de alterações do banco e repassar cada mudança para as cópias |
| WAL (*write-ahead log*) | log interno em que o banco grava cada alteração antes de aplicá-la |
| Leitura de decisão × leitura de exibição | decidir lê a fonte; mostrar pode ler uma cópia atrasada |
| Replicação lógica | o jeito de o banco entregar o WAL como mudanças por linha (o que mudou em qual tabela), que o CDC consome |
| Idade da cópia | há quanto tempo a cópia reflete a fonte; o atraso medido, que deve ser vigiado |
| Marca de exclusão (*tombstone*) | registro de que algo foi apagado, enviado às cópias para que também apaguem |
