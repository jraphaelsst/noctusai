# Aula 13.6 — CQRS: a escada

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Dados derivados: lote, fluxo e eventos |
| Duração-alvo | ~3,9 min de narração (≈ 690 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno separa o modelo de escrita do de leitura no degrau certo: modelos separados no código → tabelas ou visões de leitura no mesmo banco → loja de leitura alimentada por CDC; sabe que réplica de leitura não é CQRS, que CQRS exige só modelos separados, e que decisões leem o modelo de escrita. |
| Pré-requisito | Aulas 3.4 (índices), 6.4 (escalar vertical e horizontal), 11.2 (réplicas de leitura), 13.1 (fonte × derivado, CDC) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `8Z8JAtEEan0` [03:00–07:31] (assimetria: muito mais leitura que escrita, e leitura muito mais cara, com a página de produto juntando dezenas de tabelas), [07:31–09:30] (crescer a máquina ajuda, mas consulta lenta continua lenta: a estrada com mais faixas), [10:01–11:30] (índice alivia a leitura e pesa na escrita), [13:30–14:30] (**réplica de leitura não é CQRS**, é a porta de entrada: separa só o acesso a dados), [19:31–24:30] (dois serviços, gateway roteando por verbo HTTP, banco de escrita como fonte da verdade, banco de leitura desnormalizado e descartável, CDC lendo o log do banco, fila e worker gravando no formato da leitura) · S3-P2 §2 #5, §8; insights I2-21, I2-58 (nota I2-54 atualizada: o Renato distingue réplica de CQRS no YouTube) · DDIA cap. 11–12 (visões materializadas, dados derivados, CDC) · Greg Young, *CQRS Documents* (2010) e Martin Fowler, "CQRS" (bliki), para a definição mínima · documentação do PostgreSQL (`CREATE MATERIALIZED VIEW`, `REFRESH MATERIALIZED VIEW CONCURRENTLY`) |
| Flags de precisão ensinadas | CQRS exige **só modelos separados**; banco separado é um degrau, não a definição · o desenho dele (dois serviços, dois bancos, gateway por verbo, CDC) é o **último degrau**, adotado por padrão só com carga medida que o pede · lojas de leitura defensáveis: motor de busca para busca, chave-valor para consulta por chave, documento ou tabela desnormalizada para telas · CQRS e event sourcing são independentes · a visão materializada do Postgres não se atualiza sozinha: precisa de `REFRESH MATERIALIZED VIEW` explícito ou agendado |
| Aplicação de referência | página de produto de um marketplace (Mercado Livre), real (ver `../../APLICACOES-DE-REFERENCIA.md`; o mapa v2 usa a página de produto nesta aula e deixa o extrato bancário para a 13.7) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** a página de um produto num marketplace, desenhada como blocos genéricos: título, preço, frete, vendedor, fotos, perguntas, avaliações, produtos parecidos. De cada bloco sai uma linha até uma tabela diferente na peça Banco de dados; são mais de dez linhas. Um contador: "1 clique → 1 consulta com mais de 10 junções". Ao lado, um cartão pequeno: "escritas: uma compra, uma pergunta, uma avaliação".

**NARRAÇÃO:**
Abra a página de um produto num grande marketplace. Título, preço, frete, vendedor, fotos, perguntas, avaliações, produtos parecidos. Cada bloco desses vem de uma tabela diferente.
Para montar a página, o banco junta mais de dez tabelas, a cada clique, de milhões de pessoas. Já as escritas são raras: uma compra, uma pergunta, uma avaliação.

### 2. O sintoma e as primeiras saídas (≈ 1 min 10 s)

**TELA:** o Banco de dados ganha o halo de alerta. Dois cartões lado a lado, a altura mostrando o custo: "escrita", baixo; "leitura", alto. Primeira tentativa: o tile do banco cresce ("mais CPU e memória"); o halo diminui, mas não some, e aparece a etiqueta "a consulta lenta continua lenta". Segunda: "índices"; o cartão de leitura encolhe, o de escrita cresce e ganha o halo. Terceira: aparece a variante réplica (Banco de dados tracejado) recebendo as leituras; o halo pula para ela, com a etiqueta "o mesmo modelo, copiado".

**NARRAÇÃO:**
O problema tem dois lados: **muito mais leitura que escrita**, e cada leitura **muito mais cara** que uma escrita. As leituras pesadas disputam memória, processador e conexões com as escritas, e o checkout fica lento junto.
A primeira saída é crescer a máquina. Ajuda, mas uma consulta que junta dez tabelas continua lenta numa máquina maior. Abrir mais faixas numa estrada não faz o caminhão andar mais rápido.
A segunda é criar índices. A leitura melhora, mas agora toda escrita também atualiza os índices.
A terceira é uma réplica de leitura. Ela tira carga do banco principal, mas repare: é **o mesmo modelo**, copiado. A consulta de dez junções continua lá, só que em outra máquina.

### 3. O conceito: CQRS (≈ 50 s)

**TELA:** duas raias horizontais, "comandos (escrita)" em cima e "consultas (leitura)" embaixo. Na raia de cima, o comando "fazer pergunta" passa por um portão "valida as regras" e grava em tabelas normalizadas, em tinta. Na raia de baixo, a consulta "página do produto" lê um único documento já montado, tracejado, com dados repetidos destacados.

**NARRAÇÃO:**
CQRS é a sigla, em inglês, de separar a responsabilidade de comando da de consulta. Um **comando** muda o estado e protege as regras: "comprar", "fazer pergunta". Uma **consulta** só lê, no formato da tela.
A ideia central: **o modelo de escrita e o modelo de leitura não precisam ser o mesmo**. A escrita fica normalizada, para garantir as regras. A leitura pode ser desnormalizada, com dado repetido, já montada para a tela. Repetir dado, aqui, é o preço aceito.
E o que CQRS exige é só isso: modelos separados. Banco separado é um degrau possível, não a definição.

### 4. A escada (≈ 1 min 20 s)

**TELA:** a escada de três degraus sobre a cena, cada um com uma etiqueta de custo à direita. Degrau 1, "modelos separados no código": um só Banco de dados e duas caixas de código, "comandos" e "consultas"; etiqueta "nenhum atraso". Degrau 2, "tabelas ou visões de leitura no mesmo banco": uma tabela tracejada "pagina_produto" ao lado das tabelas normalizadas, dentro da mesma moldura de transação; uma variante "visão materializada" com o relógio "recalcula a cada 5 min" (valor de exemplo); etiqueta "atraso zero ou controlado". Degrau 3, "loja de leitura separada": Banco de dados (escrita) → log do banco → CDC → variante log da Fila → worker → Busca, Cache e um banco de documentos, todos tracejados; etiqueta "consistência eventual + mais peças para operar".

**NARRAÇÃO:**
Então CQRS é uma escada, e cada degrau custa mais.
**Degrau um: modelos separados no código.** Os comandos passam por uma camada que valida e grava. As consultas passam por outra, que devolve só o que a tela usa. Mesmo banco, nenhum atraso. Já organiza muito.
**Degrau dois: tabelas de leitura no mesmo banco.** Você cria uma tabela no formato da página do produto e a atualiza na mesma transação da escrita. Ou usa uma visão materializada, que o banco recalcula quando você manda, na hora ou num agendamento. A leitura vira uma consulta simples, e o atraso é zero ou é você quem controla.
**Degrau três: uma loja de leitura separada.** O banco de escrita continua a fonte da verdade. O CDC lê o log dele, e um worker grava cada mudança no formato que a leitura quer: um motor de busca para buscar, um cache chave-valor para consultas por chave, um banco de documentos para montar telas. Aqui entra a **consistência eventual**: a leitura atrasa um pouco, e você opera mais peças.
Suba só quando o degrau de baixo não aguenta mais, e com o número medido na mão.

### 5. O que você abre mão (≈ 35 s)

**TELA:** na raia de leitura, a página mostra "estoque: 1"; na raia de escrita, o estoque já é "0". O botão "comprar" tenta ler da raia de leitura; um ✗ na cor de alerta aparece sobre a seta, e ela é refeita indo ao modelo de escrita, que responde "esgotado".

**NARRAÇÃO:**
Do degrau dois em diante, você mantém dois modelos do mesmo dado. Do degrau três em diante, eles discordam por um tempo.
Por isso vale a regra da primeira aula do módulo: **decisões leem o modelo de escrita.** A página pode mostrar "resta uma unidade" atrasada. O botão de comprar confere o estoque na fonte, dentro da transação.

### 6. Da prática (≈ 50 s)

**TELA:** o desenho do último degrau, completo: uma peça **Servidor (API)** na frente, com o rótulo "roteador", mandando "GET" para um "serviço de leitura" e "POST · PATCH · DELETE" para um "serviço de escrita"; cada um com o seu banco; o CDC no meio. O banco de leitura é apagado e trocado por outro, sem que a raia de escrita se mexa; etiqueta "aqui está o valor" no banco de escrita. Depois, a escada inteira aparece com esse desenho no topo, aceso, e os degraus 1 e 2 com a etiqueta "onde a maioria dos sistemas resolve".

**NARRAÇÃO:**
Quem ensina CQRS para entrevistas de empresas grandes faz questão de avisar: réplica de leitura não é CQRS. É a porta de entrada, porque separa só o acesso aos dados, não o modelo.
O desenho que costuma aparecer nessas aulas tem dois serviços, um portão que manda leituras para um e escritas para o outro, dois bancos e o CDC no meio. O banco de leitura pode ser apagado e trocado; o valor está no de escrita.
Esse desenho é bom. Ele é o último degrau. Para a maioria dos sistemas, o primeiro ou o segundo resolvem, sem consistência eventual e sem peça nova para operar.
E um aviso para a próxima aula: CQRS costuma aparecer junto com event sourcing, mas um não exige o outro.

### 7. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha, com as duas raias e a escada ao fundo.

**NARRAÇÃO:**
Resumindo: CQRS é separar o modelo de escrita do de leitura. Comece com modelos separados no mesmo banco e suba a escada só quando a carga medida pedir. Decisões sempre leem a escrita.
Na próxima aula: guardar o histórico como eventos, e quando isso paga.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que uma réplica de leitura não é CQRS?
2. Em qual degrau da escada aparece a consistência eventual, e por quê?
3. A página mostra "resta 1 unidade". De onde o botão "comprar" deve ler o estoque?

<details><summary>Respostas</summary>

1. Porque a réplica copia o mesmo modelo: as mesmas tabelas e a mesma consulta pesada, só em outra máquina. CQRS é ter um modelo de leitura diferente do de escrita.
2. No degrau três, a loja de leitura separada: ela é alimentada pelo CDC depois que a escrita acontece, então atrasa um pouco. Nos degraus um e dois (mesma transação), não há atraso, ou o atraso é controlado por você.
3. Do modelo de escrita (a fonte da verdade), dentro da transação da compra. A página pode ler uma cópia atrasada; a decisão, não.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Escolha uma tela pesada de um app que você usa, ou do seu projeto do curso (por exemplo, a página de um produto ou o painel de pedidos de uma loja).

1. Liste os blocos da tela e de qual tabela cada um vem. Quantas junções a consulta faria?
2. Escreva o **comando** e a **consulta** dessa parte do sistema, separados: o que o comando valida e grava; o que a consulta devolve.
3. Desenhe o degrau dois: a tabela de leitura (colunas) e em que momento ela é atualizada.
4. Escreva o número que te faria subir para o degrau três (leituras por segundo, tempo da consulta).
5. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para sugerir a tabela de leitura. Antes de aceitar, responda: ela é atualizada na mesma transação? O que acontece se a atualização falhar?

## Frase-resumo

> **CQRS é separar o modelo de escrita do de leitura. Comece no degrau mais baixo que resolve, suba só com a carga medida, e decida sempre lendo a escrita.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| CQRS | separar a responsabilidade de comando (escrita) da de consulta (leitura), com modelos diferentes |
| Comando | operação que muda o estado e protege as regras do negócio |
| Consulta | operação que só lê, no formato que a tela precisa |
| Modelo de leitura | a forma do dado preparada para ler rápido, muitas vezes desnormalizada |
| Desnormalizar | repetir dados de propósito para evitar junções na leitura |
| Visão materializada | consulta cujo resultado o banco guarda pronto e recalcula quando você pede |
| Loja de leitura | banco separado, alimentado a partir do de escrita, só para leituras |
| Consistência eventual | as cópias ficam iguais à fonte depois de um tempo, não na hora |
