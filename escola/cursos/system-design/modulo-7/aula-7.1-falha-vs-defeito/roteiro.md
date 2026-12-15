# Aula 7.1 — Falha vs defeito: falhas vão acontecer

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~5,1 min de narração (≈ 900 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno separa defeito, erro e falha, classifica um defeito como de hardware, de software ou humano e diz como cada tipo é tratado. |
| Pré-requisito | Aula 0.3 (defeito × falha, primeira vez) · Aula 1.1 (bits e números no computador) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V30` (vídeo inteiro; [11:30–15:00] a conversão sem proteção e a decisão sem justificativa; [36:02] o código reaproveitado do Ariane 4) · E1, vídeo `E1:V22` (vídeo inteiro; [08:00–09:00] a segurança que passou do hardware para o software) · E1, vídeo `E1:V35` [06:02–07:30] (Patriot) · DDIA cap. 1, "Reliability" (pp. 5–8: defeito × falha, hardware / software / humano, dez mil discos) · Relatório da comissão de inquérito do voo 501 do Ariane 5 (J. L. Lions, 1996) · Leveson e Turner, "An Investigation of the Therac-25 Accidents" (IEEE Computer, 1993) · GAO/IMTEC-92-26 (1992), Patriot em Dhahran · Avizienis et al. (2004), cadeia defeito → erro → falha · S3 insights: nenhum específico · Leveson e Turner (1993) também para a condição de corrida do Therac-25 (edição da prescrição em ~8 s) · caixa de ferramentas (privada) itens 17 e 43 (teste de concorrência em paralelo; conversão estreitando) |
| Precisão (⚠) | Números refeitos das investigações oficiais, não do vídeo: Therac-25 com 6 acidentes conhecidos e 3 mortes; Patriot com registrador de **ponto fixo de 24 bits** (não "float"), deriva de ~0,34 s em 100 h e janela de rastreio deslocada ~687 m, 28 mortos; Ariane 5: o estouro foi o defeito, mas quem transformou o erro em falha foi a política de tratamento de exceção (desligar a unidade) e a interface (o computador de bordo leu o diagnóstico como dado de voo) |
| Aplicação de referência | Ariane 5 · Therac-25 · Patriot, reais (o mapa v2 substitui as "quedas públicas" genéricas; ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (13 perguntas, com gabarito) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 13 perguntas; "Para aprofundar" A1–A4 (conta dos discos, conta do Patriot, achar o tratamento que engole o erro, onde cortar a cadeia); ponteiros no teste; narração sem mudança |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** um foguete genérico desenhado em traço de tinta sobe numa linha vertical. Um contador no canto: "T + 0 s … 37 s". No 37, o foguete vira de lado e some num traço na cor de alerta. Embaixo, o título: "4 de junho de 1996".

**NARRAÇÃO:**
Quatro de junho de mil novecentos e noventa e seis. Um foguete novo, o Ariane cinco, sobe no primeiro voo. Trinta e sete segundos depois, ele vira de lado e se destrói.
A causa costuma ser contada numa frase: um número não coube na variável.
Essa frase é verdadeira. Mas ela conta só um terço da história, e os outros dois terços são o assunto desta aula.

### 2. Defeito, erro e falha (≈ 1 min 30 s)

**TELA:** três quadros em sequência, ligados por setas, com os rótulos "defeito", "erro" e "falha". Quadro 1: uma linha de código genérica "converter(velocidade) → inteiro de 16 bits", sem nenhuma proteção em volta. Quadro 2: o número "velocidade" cresce até não caber na caixinha de 16 posições; a caixinha transborda na cor de alerta e aparece o rótulo "exceção". Quadro 3: duas caixas iguais "unidade de navegação A" e "unidade de navegação B" apagam juntas; uma terceira caixa "computador de bordo" recebe um cartão "diagnóstico" e o lê como "dado de voo"; o foguete vira. Uma moldura tracejada aparece entre o quadro 1 e o 3, com o rótulo "duas chances de conter".

**NARRAÇÃO:**
Para entender, separe três palavras que no dia a dia viram uma só.
O **defeito** é a causa: um bug, um disco que queima, uma configuração errada. No Ariane, o defeito era uma linha que convertia um número grande, a velocidade horizontal, para um inteiro de dezesseis bits, sem nenhuma proteção. O código vinha do Ariane quatro, um foguete mais lento, em que esse valor nunca ficava tão grande.
O **erro** é o estado errado lá dentro. No Ariane cinco, a velocidade cresceu bem mais rápido, o número não coube, e o programa levantou uma exceção.
A **falha** é o que quem usa o sistema vê: o serviço parou, ou entregou errado. E aqui está o ponto. A regra de tratamento dizia: deu exceção, desligue a unidade. A unidade reserva rodava o mesmo programa e já tinha desligado do mesmo jeito. Sem as duas, o computador de bordo leu a mensagem de diagnóstico como se fosse dado de voo e virou os motores até o limite.
Entre o defeito e a falha, houve duas chances de conter o estrago, e as duas foram perdidas.
Por isso, **sistema confiável não é o que não tem defeito. É o que impede o defeito de virar falha.** O nome disso é **tolerância a defeitos**.

### 3. Três origens, três tratamentos (≈ 1 min 40 s)

**TELA:** três colunas: "Hardware", "Software", "Humano". Na coluna Hardware, uma grade de 10.000 pontos cinza (valores de exemplo, como no livro), e um ponto por dia piscando na cor de alerta; embaixo, "tratamento: redundância". Na coluna Software, três caixas iguais caindo ao mesmo tempo, e um relógio "100 h ligado" com um ponteiro que se desloca aos poucos (Patriot); embaixo, "tratamento: testar no cenário novo, isolar, reiniciar, medir". Na coluna Humano, um painel com a mensagem "MALFUNCTION 54" e um dedo apertando "P" quatro vezes; embaixo, "tratamento: interface clara, recuperação rápida".

**NARRAÇÃO:**
Todo defeito vem de um de três lugares, e cada lugar pede um tratamento diferente.
**Hardware.** Disco, memória, fonte, cabo. Esses defeitos são aleatórios e, em geral, independentes. Mas em escala eles são constantes: com dez mil discos, algum queima praticamente todo dia. O tratamento é a **redundância**, que é o assunto da próxima aula.
**Software.** Aqui o defeito é sistemático: está em todas as cópias ao mesmo tempo. Foi o caso do Ariane. E foi o caso do sistema antimíssil Patriot, em mil novecentos e noventa e um. O relógio interno contava décimos de segundo, e um décimo não tem representação exata em binário. O erro era minúsculo, mas crescia com o tempo ligado. Depois de cem horas, o relógio estava um terço de segundo atrasado, a janela de rastreio se deslocou cerca de setecentos metros e um míssil não foi interceptado. Vinte e oito soldados morreram.
Contra software, redundância sozinha não basta. O que ajuda: testar com os dados do cenário novo, isolar processos, deixar cair e reiniciar, e medir em produção.
**Humano.** Em estudos com grandes serviços na internet, erro de configuração feito por pessoas aparece como a causa principal das quedas. O Therac vinte e cinco, uma máquina de radioterapia, mostra o lado perverso disso. Ela tirou as travas físicas das versões anteriores e confiou tudo ao software. Quando algo dava errado, o painel mostrava uma mensagem críptica, e os operadores tinham aprendido a apertar "prosseguir". Foram seis acidentes conhecidos e três mortes.
O tratamento: interfaces que tornam o certo fácil, ambientes de teste parecidos com o real, e voltar atrás rápido.

### 4. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Num prato, "defeitos tolerados"; no outro, "custo: máquinas extras, testes, tempo". Ao lado, uma ficha com duas listas: "toleramos" e "não toleramos (e por quê)".

**NARRAÇÃO:**
Tolerar defeitos custa: máquinas a mais, testes mais longos, mais tempo de projeto. Ninguém tolera tudo.
Então a troca é escolher **quais** defeitos você vai tolerar, e escrever quais você decidiu não tolerar, com o motivo.

### 5. Da prática (≈ 1 min 5 s)

**TELA:** uma ficha de código com sete variáveis listadas; quatro ganham um escudo, três ficam sem nada. Ao lado, um balão vazio com o rótulo "por quê?". Depois, um carimbo "já voou dezenas de vezes" sobre uma caixa de código, e uma seta para um foguete maior. Por fim, duas setas, "tarefa do teclado" e "tarefa do feixe", chegam ao mesmo cartão "prescrição"; com um relógio "8 s (valor do relatório)", a ordem das setas se inverte e o cartão fica na cor de alerta. Embaixo, dois testes lado a lado: "um depois do outro: passa" e "os dois ao mesmo tempo: falha".

**NARRAÇÃO:**
Quem estudou esses casos a fundo costuma tirar três lições deles.
A primeira: no Ariane, a investigação achou sete conversões arriscadas. Quatro foram protegidas, três não, e não havia uma linha no código explicando por quê. Uma decisão sem justificativa escrita vira armadilha para quem vem depois.
A segunda: "esse código já funcionou" não é argumento. O código que funcionou num sistema carrega as premissas daquele sistema. Mudou a faixa de valores, mudou o risco.
A terceira vem do Therac. O defeito mais grave dele não era a mensagem críptica: era uma **condição de corrida**, duas partes do programa mexendo no mesmo dado ao mesmo tempo, com um resultado que depende de quem chega primeiro. Ela só aparecia quando um operador experiente editava a prescrição em poucos segundos. Nos testes, feitos no ritmo de quem está aprendendo, nunca apareceu. A lição prática: teste de concorrência dispara as operações **ao mesmo tempo**, nunca uma depois da outra. O módulo doze volta a esse caso.
E um cuidado nosso: esses casos circulam com números errados, até em bons vídeos. Os números desta aula vêm das investigações oficiais, porque é nelas que o detalhe está certo.

### 6. Com a IA (≈ 30 s)

**TELA:** uma conversa genérica com uma IA. O pedido: "liste os modos de falha desta função e diga o que acontece em cada um". A resposta traz um trecho "except: devolve 0"; o "0" ganha um halo na cor de alerta e uma seta o leva até a caixa "relatório", com o rótulo "parece dado de verdade". Ao lado, um carimbo "você julga".

**NARRAÇÃO:**
Com a IA, um bom pedido é: liste os modos de falha desta função e diga o que o usuário veria em cada um.
E confira duas coisas na resposta. Primeiro, se ela engole o erro: capturar a exceção e devolver zero, ou uma lista vazia, transforma um erro visível num dado falso que segue adiante. Foi o que o Ariane fez com o diagnóstico. Segundo, se ela escolhe um tipo estreito demais para um número que cresce. É o mesmo defeito, em outra linguagem.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o defeito é a causa, o erro é o estado errado, a falha é o que o usuário vê. Defeitos vão acontecer; o trabalho é impedir que virem falha.
Na próxima aula: redundância, e o dia em que ela falha junto.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A função que lê o saldo de um cliente dá timeout no banco. O código captura a exceção e devolve saldo zero, e a tela mostra "R$ 0,00". Qual é o defeito, qual é o erro e qual é a falha? Onde a cadeia deveria ter sido cortada? *(→ §2, §6)*
2. Você tem três servidores idênticos e um deles começa a responder errado por causa de um bug que depende da data. Os outros dois salvam o sistema? Compare com um disco que queima num deles. *(→ §3)*
3. Um teste clica "confirmar" duas vezes, uma depois da outra, e passa. Em produção, dois cliques quase simultâneos criam dois registros. Que tipo de defeito é esse, e como o teste deveria ter sido escrito? *(→ §5)*

<details><summary>Respostas</summary>

1. Defeito: o tratamento que transforma "não sei o saldo" em "saldo zero" (e, por trás, a causa do timeout). Erro: o valor zero, falso, dentro do sistema. Falha: o cliente vê um saldo errado, o que é pior do que ver "não foi possível carregar". A cadeia deveria ter sido cortada no tratamento: mostrar a falha como falha, sem inventar dado. É o mesmo desenho do Ariane, em que o diagnóstico foi lido como dado de voo (§2, §6).
2. Não com segurança: o bug é de software, sistemático, e está nas três cópias; quando a data chegar para um, chega para todos. O disco queimado é defeito de hardware, em geral independente, e aí as outras duas cópias assumem (§3).
3. Software: uma condição de corrida, que só aparece quando as duas operações se cruzam no tempo. O teste deveria disparar as duas ao mesmo tempo (em paralelo) e conferir que existe um registro só, como no caso do Therac-25 (§5).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Pegue o clone (ou um app seu). Liste três defeitos possíveis: um de hardware, um de software e um humano.
2. Para cada um, escreva a cadeia em uma linha: **defeito → erro → falha que o usuário veria**.
3. Para cada um, escreva onde a cadeia poderia ser cortada e qual dos três tratamentos serve.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para "listar os modos de falha" de um trecho do seu código (por exemplo, a função que salva um pedido). Depois classifique você mesmo cada item como hardware, software ou humano, e risque o que a IA inventou sem base no código.
5. Confira: procure no mesmo trecho um tratamento que engole o erro (captura a exceção e segue com um valor padrão). Se achar, escreva o que o usuário veria no lugar.

## Frase-resumo

> **Defeito é a causa, erro é o estado errado, falha é o que o usuário vê. Defeitos vão acontecer: o trabalho é impedir que virem falha.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Defeito (*fault*) | a causa: um bug, um disco que queima, uma configuração errada |
| Erro (*error*) | o estado errado dentro do sistema, causado por um defeito |
| Falha (*failure*) | o que quem usa vê: o serviço parou ou entregou errado |
| Tolerância a defeitos | projetar para que um defeito não vire falha |
| Defeito sistemático | defeito presente em todas as cópias ao mesmo tempo (típico de software) |
| Estouro (*overflow*) | valor grande demais para o espaço reservado a ele |
| Exceção | sinal de que algo deu errado durante a execução, que o programa precisa tratar |
| Condição de corrida (*race condition*) | duas partes do programa mexem no mesmo dado ao mesmo tempo, e o resultado depende de quem chega primeiro |

## Para aprofundar (leitura, fora do vídeo)

**A1 · A conta dos discos: quantos defeitos de hardware esperar.** O fabricante informa o **MTTF** (*mean time to failure*, tempo médio até a falha) de um disco: em média, quanto tempo um disco dura. O livro de referência do curso cita discos com MTTF de 10 a 50 anos. Parece muito, mas é a média de **um** disco. Com muitos, a conta é: **defeitos por dia ≈ número de discos ÷ MTTF em dias**. Com 10.000 discos e MTTF de 27 anos (≈ 10.000 dias): 10.000 ÷ 10.000 = **um disco por dia**. É daí que vem o "algum queima praticamente todo dia" da narração. A mesma conta vale para memória, fonte e servidor inteiro. Lição: em escala, defeito de hardware não é exceção, é rotina, e a troca precisa ser automática.

**A2 · A conta do Patriot, e por que reiniciar ajudava.** O relógio do sistema contava o tempo em **décimos de segundo**. Para converter em segundos, multiplicava por 0,1. Só que 0,1 não tem representação exata em binário: é uma dízima (0,0001100110011…), como 1/3 em decimal. O registrador de **ponto fixo de 24 bits** cortava a dízima, e cada décimo carregava um erro de cerca de **0,000000095 s**. A conta do relatório oficial (GAO, 1992): 100 horas = 360.000 s = **3.600.000 décimos**; 3.600.000 × 0,000000095 ≈ **0,34 s** de atraso. Um míssil Scud anda mais de 1.600 metros por segundo, e a investigação calculou que a janela onde o radar procurava o alvo se deslocou **687 metros**: o alvo ficou fora dela. Como o erro cresce com o tempo ligado, **reiniciar zera o relógio**. O relatório registra que o problema já tinha sido percebido depois de 8 horas seguidas de operação, que a recomendação de reiniciar "periodicamente" não dizia de quanto em quanto tempo, e que o software corrigido chegou a Dhahran no dia seguinte ao ataque. Um detalhe que circula errado: não era "float" (ponto flutuante), era ponto fixo.

**A3 · Como achar o tratamento que engole o erro.** "Engolir o erro" é capturar a exceção e seguir como se nada tivesse acontecido. As formas mais comuns:
- Python: `except: pass`, ou `except Exception: return 0` (ou `[]`, `None`, `{}`);
- JavaScript/TypeScript: `catch (e) {}`, `catch { return 0 }`, `.catch(() => [])`;
- Java/C#: `catch (Exception e) {}`.

Para achar, busque os tratamentos de exceção no código, por exemplo com `grep -rnE "except|catch" src/` (ou a busca do seu editor), e leia as linhas logo depois de cada um. Para cada trecho, três perguntas: (1) o erro fica **registrado**, com o contexto (qual pedido, qual cliente)? (2) **quem chamou fica sabendo** que deu errado? (3) o trecho **inventa um valor** (zero, lista vazia) que segue adiante como dado de verdade? Se a resposta da 3 é sim, o usuário vai ver um dado falso, como o "R$ 0,00" do teste da aula. O conserto é deixar o erro subir até quem sabe o que fazer, ou devolver um estado "indisponível" que a tela mostra como tal. Registrar bem o erro é assunto da aula de observabilidade.

**A4 · Onde cortar a cadeia.** Entre o defeito e a falha há quatro lugares para agir:
1. **Prevenir o defeito:** revisão, tipos certos (um inteiro grande o bastante), testes com os dados do cenário novo.
2. **Conter o erro onde ele nasce:** conferir a faixa antes de converter; ao receber um valor impossível, recusar aquele item com motivo, em vez de cortar o valor ou travar tudo.
3. **Fazer a falha ser honesta e pequena:** falhar só a parte afetada, com mensagem clara ("não foi possível carregar"), nunca com dado inventado. Uma falha que se anuncia é fácil de tolerar; uma resposta errada em silêncio, não.
4. **Recuperar:** reiniciar o processo, trocar pela cópia, voltar a versão anterior.

No Ariane 5, havia chance em todos os quatro. O relatório oficial mostra ainda um detalhe que dói: a função onde o número estourou (o alinhamento das unidades de navegação) **não tinha utilidade depois da decolagem**; ela continuava rodando por cerca de 40 segundos por herança do Ariane 4. Um defeito numa parte dispensável derrubou o todo porque a regra era "deu exceção, desligue a unidade inteira".
