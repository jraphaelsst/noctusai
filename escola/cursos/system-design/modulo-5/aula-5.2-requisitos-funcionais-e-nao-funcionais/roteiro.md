# Aula 5.2 — Requisitos funcionais e não funcionais

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Requisitos e estimativas: decidir com números |
| Duração-alvo | ~3,6 min de narração (≈ 632 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno separa o que o sistema faz (requisito funcional) de como ele precisa se comportar (requisito não funcional), e escreve cada requisito não funcional com um número que dá para medir. |
| Pré-requisito | Aula 5.1 |
| Fontes (internas, não narradas) | DDIA cap. 1 (vocabulário de requisitos; confiabilidade, escalabilidade, manutenibilidade) · S3 L05 (insight I2-01: funcional guia o desenho de baixo nível, não funcional guia o de alto nível) · Renato Augusto, YouTube `FfigYiI2fKc` [06:01–09:01] (exemplos de não funcionais; o caso da venda de ingressos que caiu no pico) e [23:01–24:01] (disponibilidade como cláusula de contrato) · Renato Augusto, YouTube `JBivKeZVex0` [01:31–02:00] (em entrevista, os requisitos vêm dados) · Renato Augusto, YouTube `3XSijmIZxXU` [01:00–06:00] (requisitos do caso de ingressos) · conta própria: 0,5% × 86.400 s = 432 s ≈ 7 min 12 s por dia; 0,5% × 730,5 h ≈ 3 h 39 min por mês |
| Aplicação de referência | Uber (real: o que faz × quão rápido) · venda de ingressos para grandes shows (real, como Ticketmaster e Sympla) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** um site de ingressos genérico, sem marca. Um contador "visitas por hora: 10.000" e tudo verde. O relógio chega à hora da abertura de vendas de um grande show; o contador salta para "1.000.000 ao mesmo tempo". As peças **Servidor (API)** e **Banco de dados** ganham o halo de alerta; a tela de pagamento trava com um ✗ e o rótulo "fora do ar" (valores de exemplo).

**NARRAÇÃO:**
Um site de venda de ingressos funciona bem o ano inteiro, com cerca de dez mil visitas por hora.
Aí abre a venda de um grande show, e um milhão de pessoas entram ao mesmo tempo. O pagamento trava e o site cai.
O curioso: o sistema fazia tudo o que devia fazer. Listava shows, reservava assentos, cobrava. O que faltou não foi uma função. Foi um comportamento.

### 2. O conceito: o que faz × como se comporta (≈ 1 min 20 s)

**TELA:** duas colunas. Coluna "**faz**" (requisito funcional), com verbos: "listar eventos", "buscar evento", "comprar ingresso". Coluna "**como se comporta**" (requisito não funcional), com palavras vagas que, uma por uma, viram números: "rápido" → "95 de cada 100 buscas em menos de 500 ms"; "aguenta muita gente" → "10.000.000 de pessoas ao mesmo tempo no dia do show"; "não falha" → "99,9% do tempo no ar"; "correto" → "nunca vender o mesmo assento duas vezes" (valores de exemplo).

**NARRAÇÃO:**
Requisito é o que o sistema precisa cumprir. E existem dois tipos.
O **requisito funcional** diz o que o sistema faz. Costuma ser um verbo: listar eventos, buscar um evento, comprar um ingresso. Se ele falta, o usuário percebe na hora, porque o botão não existe.
O **requisito não funcional** diz como o sistema precisa se comportar enquanto faz isso: quão rápido, para quantas pessoas, quanto tempo no ar, com que garantia de dado certo, a que custo. Ele também se chama **atributo de qualidade**.
Os dois guiam partes diferentes do desenho. Os funcionais decidem as telas, os endpoints e as tabelas. Os não funcionais decidem quantas peças existem, quantas cópias, onde elas ficam. É por isso que eles definem a arquitetura.
E a regra mais importante desta aula: **requisito não funcional precisa de número**. "Rápido" não se mede. "Noventa e cinco de cada cem buscas em menos de meio segundo" se mede, e dá para saber se o sistema cumpriu.

### 3. Exemplo real: ingressos e corridas (≈ 1 min)

**TELA:** a lista completa do caso de ingressos, com cada linha caindo na coluna certa. Funcionais: ver eventos, buscar eventos, comprar ingresso. Não funcionais: 10.000.000 de pessoas ao mesmo tempo no dia de grande evento; busca em menos de 500 ms; busca que tolera erro de digitação; nunca o mesmo assento para duas pessoas; 100 leituras para cada escrita; alta disponibilidade (valores de exemplo). Depois, um canto do quadro mostra o app de corridas: "pedir corrida" na coluna "faz", "achar motorista em poucos segundos" na outra.

**NARRAÇÃO:**
Veja o caso dos ingressos montado como requisitos.
Funcionais, são três: ver os eventos, buscar um evento e comprar o ingresso.
Os não funcionais são mais numerosos, e são eles que dão trabalho. Aguentar dez milhões de pessoas ao mesmo tempo no dia de um grande show. Responder a busca em menos de meio segundo. Nunca vender o mesmo assento para duas pessoas. E saber que, para cada compra, acontecem umas cem leituras.
No app de corridas da aula anterior, é igual. "Pedir corrida" é funcional. "Achar um motorista em poucos segundos" é não funcional, e é ele que obriga o sistema a guardar a posição dos carros de um jeito especial.
Repare: uma lista funcional quase idêntica pode virar arquiteturas muito diferentes. Quem decide a diferença são os números da segunda coluna.

### 4. O que você abre mão (≈ 35 s)

**TELA:** os requisitos não funcionais viram controles deslizantes, todos no máximo. Uma etiqueta de preço em cor de alerta cresce. Depois, três controles ficam acesos ("assento único", "pico de abertura", "busca rápida") e os outros descem para um nível razoável.

**NARRAÇÃO:**
Cada requisito não funcional tem preço. Mais disponibilidade pede mais cópias. Mais rapidez pede cache e mais máquinas. Garantia forte de dado certo pode custar velocidade.
Não dá para pedir tudo no máximo. O trabalho é escolher os **dois ou três** que definem o sistema e deixar os outros num nível razoável, por escrito.

### 5. Da prática: disponibilidade é contrato (≈ 1 min 5 s)

**TELA:** um contrato genérico com uma cláusula destacada: "disponibilidade mínima: 99,5%". Embaixo, a conta escrita à mão:
- "1 dia = 86.400 s"
- "0,5% de 86.400 s = 432 s ≈ 7 min 12 s por dia"
- "≈ 3 h 39 min por mês"
Ao lado, uma lista do que conta como "fora do ar": servidor caído, lentidão crítica, tempo esgotado, banco falhando, erro de DNS.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: muitas vezes, o requisito não funcional mora num **contrato**. A empresa fecha com um cliente grande, e lá está a cláusula: disponibilidade mínima de noventa e nove vírgula cinco por cento. Ficar abaixo vira multa e prejuízo.
E fora do ar não é só o servidor desligado. Lentidão crítica, tempo esgotado, banco falhando, erro de DNS: para quem usa, tudo isso é "não funciona". Vale combinar, no próprio contrato, o que conta como fora do ar.
Agora, faça a conta, porque ela costuma circular errada. Um dia tem oitenta e seis mil e quatrocentos segundos. Meio por cento disso são quatrocentos e trinta e dois segundos: **cerca de sete minutos e doze segundos por dia**, ou umas três horas e trinta e nove minutos por mês. Não são poucos segundos por dia, como às vezes se diz; a conta diária e a mensal precisam bater uma com a outra.
Esse número guia o desenho: uma queda de dez minutos já estoura o dia.

### 6. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o requisito funcional diz o que o sistema faz; o não funcional diz como ele se comporta, e precisa de número. São os não funcionais que desenham a arquitetura.
Na próxima aula: quando alguém diz "precisa escalar", a pergunta que vem antes. Escalar o quê?

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. "O usuário pode cancelar um pedido" e "o cancelamento responde em menos de um segundo". Qual é funcional e qual é não funcional?
2. Por que "o sistema precisa ser rápido" ainda não é um bom requisito?
3. Um contrato pede 99,5% de disponibilidade. Quanto tempo fora do ar isso permite, mais ou menos, por dia?

<details><summary>Respostas</summary>

1. Cancelar é funcional (o que o sistema faz). Responder em menos de um segundo é não funcional (como ele se comporta).
2. Porque não tem número: não dá para medir nem saber se foi cumprido. Um bom requisito diz quanto, para quantos e com que medida (por exemplo, 95 de cada 100 respostas em menos de meio segundo).
3. Cerca de 7 minutos e 12 segundos por dia (0,5% de 86.400 segundos = 432 segundos), ou umas 3 horas e 39 minutos por mês.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Use o app que você escolheu na aula 5.1.

1. Escreva de **3 a 5 requisitos funcionais** (verbos).
2. Escreva de **3 a 5 requisitos não funcionais**, cada um com número e com o jeito de medir. Exemplo: "a lista de pedidos abre em menos de 1 s para 95 de cada 100 aberturas, medido no celular".
3. Marque os **dois ou três** não funcionais que mais definem esse sistema. Justifique em uma linha cada.
4. Escolha um alvo de disponibilidade (99%, 99,5% ou 99,9%) e calcule quanto tempo fora do ar ele permite por dia e por mês. Peça à IA que você usa para conferir a conta, e confira a dela.

## Frase-resumo

> **O funcional diz o que o sistema faz; o não funcional diz como ele se comporta, com número. São os não funcionais que desenham a arquitetura.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Requisito funcional | o que o sistema faz (listar, buscar, comprar) |
| Requisito não funcional | como o sistema se comporta: rapidez, capacidade, disponibilidade, garantia do dado, custo |
| Atributo de qualidade | outro nome para requisito não funcional |
| Disponibilidade | a fração do tempo em que o sistema funciona para quem usa (99,5% ≈ 7 min 12 s fora do ar por dia) |
| SLA | acordo de nível de serviço: o contrato que fixa números como a disponibilidade, e a multa se não forem cumpridos |
