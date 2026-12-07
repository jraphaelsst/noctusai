# Aula 6.9 — Anti-padrões de desempenho

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~4,6 min de narração (≈ 798 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno reconhece seis anti-padrões de desempenho (Busy Database, No Caching, Chatty I/O, Improper Instantiation, Noisy Neighbor, Retry Storm), liga cada um à correção que o módulo ensinou e usa a lista como revisão do próprio projeto; sabe que as novas tentativas se multiplicam numa cadeia (só uma camada tenta de novo) e que toda chamada para fora tem tempo-limite. |
| Pré-requisito | Aulas 6.1 a 6.8 · Aula 3.5 (o problema N+1) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V04` [12:01–13:02] (a consulta monstruosa do painel da diretoria no banco que atende o app) · `E1:V33` [03:30–05:00] (sem cache, o banco repete o mesmo trabalho) · `E1:V11` [17:01–17:30] (o que parecia tempo real era consulta repetida) e [33:31–34:30] (uma conexão nova com o cache para cada usuário) · `E1:V21` [08:30–09:30] (um serviço fora do ar derrubando os outros em cascata) · catálogo de anti-padrões de desempenho do Azure Architecture Center (Busy Database, No Caching, Chatty I/O, Improper Instantiation, Noisy Neighbor, Retry Storm) · S3 L05 + board (G17); insights I2-49, I2-50 · Google SRE book, cap. 22 ("Addressing Cascading Failures": amplificação de novas tentativas entre camadas, orçamento de tentativas) · docs da biblioteca `requests` do Python (sem tempo-limite por padrão) |
| Precisão (⚠ do mapa) | a correção do Improper Instantiation é criar uma vez e compartilhar (um cliente ou um pool por processo); compartilhar uma instância é certo desde que ela não guarde estado de um pedido específico |
| Aplicação de referência | o painel administrativo lento de um sistema interno, simulado; um anti-padrão por cena (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Projeto-espinha (G14) | capacidade nova do módulo 6 no projeto do aluno: **orçamento de desempenho** da rota principal (meta em percentil, gargalo medido, uma correção do módulo aplicada e a revisão dos seis anti-padrões) — ver o Exercício |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a tela genérica de um "painel administrativo" de um sistema interno, com o indicador de carregamento girando. Ao lado, seis cartões virados para baixo, numerados de 1 a 6.

**NARRAÇÃO:**
Um painel administrativo de um sistema interno. Ninguém mexeu nele, e ele foi ficando lento, mês a mês.
Quase sempre, a causa é um de poucos erros conhecidos. Eles têm nome: **anti-padrões de desempenho**. Os nomes vêm em inglês, de um catálogo público, e vale conhecê-los assim, porque é como aparecem em revisões e entrevistas.
O catálogo tem dez. Aqui ficam os seis que mais aparecem, um por cena.

### 2. Busy Database e No Caching (≈ 1 min)

**TELA:** cartão 1, "Busy Database": a peça **Banco de dados** com o halo de alerta. Dentro dela, uma consulta enorme se escreve: "faturamento por cidade e categoria · 90 dias · por semana · comparado ao ano anterior" (valores de exemplo). As setas do app, de leitura e de escrita, ficam presas na fila. Correção: a consulta sai do banco do app e vai para uma réplica (Banco tracejado) ou para um resumo calculado antes, num lote. Cartão 2, "No Caching": a mesma consulta "lista de status" repetida mil vezes; correção: a peça **Cache** entra com o anel de TTL.

**NARRAÇÃO:**
Primeiro, o **Busy Database**, o banco ocupado demais. O banco está fazendo trabalho que não é dele. Pode ser regra de negócio escrita dentro dele, ou um relatório pesado. Por exemplo, o faturamento por cidade e categoria dos últimos noventa dias, semana a semana, comparado com o ano anterior, rodando no mesmo banco que atende os pedidos. Essa consulta disputa tudo com o app, e o carrinho de compras fica lento.
A correção: deixar o banco do app fazer o que só ele faz, guardar e buscar. Regra vai para os servidores do app, que escalam fácil. Relatório pesado vai para uma réplica, ou é calculado antes, em lote.
Segundo, o **No Caching**: buscar a mesma coisa no banco mil vezes por minuto. Você já sabe a correção. Cache, com contrato.

### 3. Chatty I/O e Improper Instantiation (≈ 1 min)

**TELA:** cartão 3, "Chatty I/O": o painel lista 50 pedidos (valores de exemplo) e, para cada um, uma setinha separada vai ao banco buscar o cliente: 51 setas. Correção: uma única seta grossa, "uma consulta com todos os clientes". Ao lado, o navegador mandando "tem novidade?" a cada segundo, e a resposta "não" quase sempre. Cartão 4, "Improper Instantiation": cada usuário que chega abre uma conexão nova com a peça **Cache**: 100 usuários, 100 linhas (valores de exemplo). Correção: as 100 linhas viram uma só, compartilhada.

**NARRAÇÃO:**
Terceiro, o **Chatty I/O**, a conversa picada. O painel mostra cinquenta pedidos e, para cada um, faz uma consulta separada para buscar o cliente. São cinquenta e uma idas ao banco. É o problema N mais um, do módulo três. O mesmo vale para a tela que pergunta "tem novidade?" a cada segundo, quando quase nunca tem.
A correção: menos idas, maiores. Uma consulta que traz tudo, ou o servidor avisando quando há novidade.
Quarto, o **Improper Instantiation**: criar de novo, a cada pedido, algo que deveria ser criado uma vez. O caso clássico é abrir uma conexão nova com o banco ou com o cache para cada usuário. Com cem usuários, cem conexões, até o cache recusar.
A correção: criar uma vez e compartilhar, com um grupo de conexões reaproveitadas. Compartilhar é seguro desde que o objeto não guarde nada de um pedido específico.

### 4. Noisy Neighbor e Retry Storm (≈ 1 min 20 s)

**TELA:** cartão 5, "Noisy Neighbor": vários clientes, cada um com uma cor, dividindo o mesmo Banco. Um deles dispara "exportar 1.000.000 de linhas" (valores de exemplo) e todos os outros ficam lentos. Correção: um limite por cliente e uma **Fila** separada para os trabalhos pesados. Cartão 6, "Retry Storm": um serviço fica lento; cada Cliente tenta de novo na hora, e os pontos se multiplicam até o serviço cair com um ✗. Correção: as novas tentativas se espalham no tempo, com esperas que crescem e uma pitada de acaso, e param depois de um limite. Por fim, uma cadeia de três serviços, cada um com "3 tentativas": o contador no último sobe "3 → 9 → 27 chamadas por pedido" (valores de exemplo).

**NARRAÇÃO:**
Quinto, o **Noisy Neighbor**, o vizinho barulhento. Vários clientes dividem o mesmo banco, e um deles exporta um milhão de linhas. Todo mundo fica lento por causa de um só.
A correção: limite por cliente, e trabalho pesado numa fila separada, para não disputar com o resto.
Sexto, o **Retry Storm**, a tempestade de novas tentativas. Um serviço fica lento. Cada cliente que não recebe resposta tenta de novo, imediatamente. A carga dobra, triplica, e o serviço que estava só lento cai de vez.
A correção: tentar de novo com esperas que crescem a cada vez, com um pouco de acaso para os clientes não voltarem todos juntos, e com um limite de tentativas. A aula sete ponto quatro mostra como.
E, como você viu na conta de capacidade da aula cinco ponto quatro, as tentativas se multiplicam em cadeia. Se três serviços, um chamando o outro, tentam três vezes cada, o último recebe até vinte e sete chamadas para cada pedido do usuário. Por isso, numa cadeia, só uma camada deve tentar de novo.

### 5. Da prática (≈ 50 s)

**TELA:** uma cadeia de serviços: Pedido → Estoque → Aviso → Nota fiscal. A Nota fiscal cai com um ✗. O ✗ pula para trás, serviço por serviço, até o Pedido (P14).

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: os anti-padrões andam juntos. Uma cadeia de serviços que se chamam um ao outro e esperam a resposta mostra bem. O sistema da SEFAZ, que autoriza a nota fiscal eletrônica, sai do ar. Quem chamava fica esperando até esgotar o tempo, quem chamava esse também, e a falha anda para trás até derrubar tudo.
E muitas bibliotecas de chamada HTTP vêm, por padrão, sem tempo-limite nenhum: esperam para sempre. Toda chamada para fora precisa de um tempo-limite escrito, e menor que o de quem está esperando por você.
Repare que a fila e o recibo da aula passada cortam essa corrente.

### 6. O que você abre mão (≈ 25 s)

**TELA:** os seis cartões virados para cima, em grade. Embaixo de cada um, o preço da correção em tinta: "réplica atrasa", "dado velho", "consulta maior", "estado compartilhado", "limite incomoda", "falha demora a aparecer".

**NARRAÇÃO:**
Cada correção cobra o seu preço: a réplica atrasa, o cache envelhece, o limite incomoda o cliente grande.
Por isso a lista não é para decorar. É para **revisar**: antes de escalar, passe o seu desenho pelos seis e veja se você não está pagando máquina por um erro.

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA" com o pedido: "procure os seis anti-padrões nesta rota". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "chamada para fora sem tempo-limite, com novas tentativas em laço? ✗" e "consulta dentro do laço, escondida pela biblioteca do banco? ✗".

**NARRAÇÃO:**
Com a IA, use a lista como revisão: mostre o código da rota e peça que ela procure os seis. Ela é boa nisso. Mas o código que ela mesma escreve costuma trazer dois deles.
Primeiro, a chamada para fora sem tempo-limite, com novas tentativas em laço, sem espera e sem limite.
Segundo, o N mais um escondido: a biblioteca do banco busca o cliente de cada pedido, um por um, sem que a consulta apareça no código. Conte as consultas no log, não no código.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o mapa do módulo: vazão, percentis, gargalo, vertical e horizontal, balanceador, cache, CDN, fila, anti-padrões.

**NARRAÇÃO:**
Resumindo: seis nomes, seis correções que você já conhece. Use a lista para revisar antes de comprar máquina.
E assim fecha o módulo de desempenho. No próximo, confiabilidade: o que fazer quando as coisas quebram.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um painel lista 200 clientes e faz uma consulta separada para buscar a cidade de cada um. Qual anti-padrão é esse, e qual é a correção?
2. O pedido do usuário passa por três serviços em cadeia, e cada um tenta de novo até 3 vezes quando o próximo não responde. O último serviço fica lento. Quantas chamadas ele pode receber para cada pedido do usuário, e o que você muda?
3. O relatório da diretoria roda no mesmo banco que atende as compras. Qual anti-padrão é esse, e para onde o relatório pode ir?

<details><summary>Respostas</summary>

1. Chatty I/O (o problema N+1): 201 idas ao banco. A correção é uma consulta só, que traz as cidades de todos de uma vez.
2. Até 27 (3 × 3 × 3): cada tentativa é carga nova em cima de um serviço que já não dá conta, e a cadeia multiplica. Só uma camada deve tentar de novo; as tentativas esperam cada vez mais, com um pouco de acaso, e param depois de um limite. E toda chamada tem um tempo-limite.
3. Busy Database. O relatório vai para uma réplica de leitura ou é calculado antes, em lote, longe do banco que atende o app.
</details>

---

## Exercício (≈ 40 min, fora do vídeo) — fecha o módulo no seu projeto

**Projeto-espinha: o seu projeto ganha um orçamento de desempenho.** Use o projeto que você escolheu no começo do curso (ou o clone, se ainda não escolheu).

1. **Meta:** escolha a rota mais importante do projeto e escreva a meta dela no formato da aula 6.2: percentil, lugar de medida e janela.
2. **Medida:** rode o teste de carga (aula 6.1), anote p50, p95, p99 e taxa de erro, e marque o gargalo com a tabela de utilização, saturação e erros (aula 6.3).
3. **Uma correção:** aplique **uma** correção do módulo ao gargalo: máquina maior, cache com contrato, fila com worker idempotente, ou a correção de um anti-padrão. Meça de novo e anote para onde o gargalo foi.
4. **Revisão:** passe o desenho pelos seis anti-padrões. Para cada um, escreva "não tem", "tem, corrigido" ou "tem, fica para depois, porque…".
5. **Com a sua IA:** mostre ao Claude Code, ou à IA que você usa, o código da rota e peça que ela procure os seis anti-padrões. Para cada um que ela apontar, confirme você mesmo no código antes de aceitar, e explique a correção com as suas palavras.
6. Guarde tudo num registro de decisão curto, no projeto: meta, números antes e depois, correção escolhida e o que você aceitou pagar por ela.

## Frase-resumo

> **Seis nomes, seis correções que você já conhece. Antes de comprar máquina, revise o desenho pelos anti-padrões.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Anti-padrão | um erro comum, com nome, que parece razoável e cobra caro depois |
| Busy Database | o banco fazendo trabalho que não é dele (regra de negócio, relatório pesado) |
| No Caching | buscar a mesma coisa de novo e de novo, sem cache |
| Chatty I/O | muitas idas pequenas à rede ou ao banco onde poucas maiores bastariam (inclui o N+1) |
| Improper Instantiation | criar a cada pedido o que deveria ser criado uma vez e compartilhado (conexões, clientes) |
| Grupo de conexões (*pool*) | conexões abertas uma vez e reaproveitadas pelos pedidos |
| Noisy Neighbor | um cliente que consome o recurso compartilhado e deixa os outros lentos |
| Retry Storm | novas tentativas imediatas que multiplicam a carga e derrubam um serviço lento |
| Tempo-limite (*timeout*) | quanto tempo uma chamada espera antes de desistir; sem ele, a espera pode ser infinita |
| Espera crescente com acaso (*backoff* com *jitter*) | esperar cada vez mais entre tentativas, com uma variação aleatória; aprofundado na aula 7.4 |
| Orçamento de desempenho | meta em percentil + medida + gargalo + correção registrada, por rota |
