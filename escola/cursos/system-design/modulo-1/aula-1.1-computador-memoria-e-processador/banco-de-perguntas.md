# Banco de perguntas — Aula 1.1 — Computador, memória e processador

> Documentação do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção n do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

### Conceitos
- Processador (CPU) executa; memória (RAM) é a mesa de trabalho; disco (SSD/HD) é o armário → §2
- Volátil × persistente: desligou, a memória esvazia; o disco continua → §2, §6
- O processador não trabalha direto no disco: o dado é copiado para a memória antes → §2
- Leitura sequencial × leitura em lugar qualquer → §3
- Cache: cópia em memória do que vai ser pedido de novo; existe em cada nível (processador, sistema operacional, aplicação) → §3, §4, §7, A1
- Bit; todo número tem tamanho fixo; estouro → §5, A2
- Ponto flutuante guarda aproximação (0,1 não cabe exato em binário) → §5, A3
- "Memória" do celular = armazenamento, não RAM → A4

### Números e contas
- Escada: cache do processador ~1–10 ns · memória ~100 ns · SSD ~100 µs · HD ~10 ms → §3
- Escala humana (memória = 1 s → SSD ~17 min → HD > 1 dia) → §3
- Cache pela rede ~0,1–0,5 ms; consulta com índice ~1–5 ms → §7
- N leituras em sequência somam N × a ida e volta → §7, Teste 2
- Limite de n bits: 2ⁿ − 1 sem sinal, 2ⁿ⁻¹ − 1 com sinal (8, 16, 32, 64 bits) → §5, A2
- Tempo até estourar = teto ÷ ritmo → A2
- Velocidade de leitura = tamanho ÷ tempo → A1

### Como fazer
- Medir leitura fria × leitura quente, esvaziando o cache do sistema antes (reiniciar, `sudo purge`, `drop_caches`) → A1, Exercício
- Ver memória e disco da máquina no monitor de atividade → Exercício
- Conferir o tipo de uma coluna (migração; `\d tabela` no `psql`) e o nome do inteiro de 64 bits (`bigint`) → A2
- Guardar dinheiro em centavos inteiros ou `numeric` → A3

### Julgamento
- O que não pode se perder precisa chegar ao disco; a memória guarda cópias para responder rápido → §6, §7
- Cache vale para o que é muito lido; a versão que vale continua no banco → §4, §7
- Fazer a conta inteira: cache pela rede custa a viagem → §7, §9
- Identificadores e contadores que só crescem nascem com 64 bits; o custo (4 bytes por valor) é pequeno → §5, A2
- Dinheiro nunca em ponto flutuante; medida física pode → §5, A3
- Gravar custa mais que ler porque a confirmação espera o disco → §6

### Crenças erradas
- "O cache responde em nanossegundos" — refutada por: o cache costuma estar em outra máquina, 0,1–0,5 ms pela rede → §7, §9
- "SSD é quase tão rápido quanto a memória" — refutada por: a escada (~1.000× mais lento numa leitura em lugar qualquer) → §3
- "32 bits nunca acaba" — refutada por: contador de visualizações do YouTube, 2014 → §5
- "Se está na memória, está salvo" — refutada por: o reinício esvazia a memória (carrinho do Teste 1) → §2, §6
- "O computador faz conta com vírgula exata" — refutada por: 0,1 + 0,2 = 0,30000000000000004 → A3
- "A segunda leitura foi mais rápida porque o programa aprendeu" — refutada por: o cache do sistema guardou o arquivo na memória → §4, A1
- "Meu celular tem 256 GB de memória" — refutada por: isso é armazenamento; a RAM tem 4–16 GB → A4

### Casos reais
- Buscador grande com índice dividido entre milhares de máquinas, em memória → §4
- Ariane 5, voo 501 (1996): valor ligado à velocidade horizontal (BH) convertido de 64 bits para inteiro de 16 bits com sinal, estouro, navegação desligada (relatório da comissão de inquérito, Lions, 1996) → §5
- Therac-25 (anos 1980): contador de 1 byte que virava zero a cada 256 passagens e pulava a checagem (Leveson e Turner, 1993) → §5
- YouTube (2014): contador de visualizações passou do teto de 32 bits (2.147.483.647); o YouTube já o tinha passado para 64 bits meses antes → §5

### Ligações
- Vem de: peças Cache e Banco de dados e o teste do derivado ("se apagar, dá para reconstruir?") → aula 0.2 §4
- Vai para: sistema operacional e processos (1.2), latência e distância (1.7), cache como peça (módulo 6), armazenamento (módulo 8)
- Confunde-se com: cache do processador × cache do sistema × cache da aplicação (a mesma ideia em três níveis) → §3, §4, §7; memória × armazenamento → A4

## Objetivos

Ao final, o aluno consegue:

- **O1** explicar o papel do processador, da memória e do disco e a diferença entre volátil e persistente;
- **O2** calcular com a escada de ordens de grandeza (memória, SSD, HD, cache pela rede), inclusive somando leituras em sequência;
- **O3** decidir o que fica só em memória e o que precisa chegar ao disco, tratando o cache como cópia;
- **O4** medir o efeito do cache do sistema numa leitura de arquivo e encontrar o tipo e o limite de um campo;
- **O5** calcular o limite de um número de n bits e o tempo até ele estourar, e escolher o tamanho certo;
- **O6** diferenciar inteiro e ponto flutuante e dizer o que usar para dinheiro;
- **O7** criticar uma conta ou um esquema (seu ou da IA) que esquece a rede ou o tamanho dos números.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique, com suas palavras, por que um programa que vai usar um dado guardado no disco precisa primeiro trazê-lo para a memória.
- *Gabarito:* o processador só trabalha com o que está na memória (e nos caches dele); o disco é o armário onde o dado fica guardado. O sistema copia o dado do disco para a memória, e só então o processador o usa. Por isso a primeira leitura de um arquivo custa a viagem ao disco.
- *Erro típico:* "o processador lê direto do disco, só que mais devagar". Ignora a cópia para a memória, que é justamente o que o cache aproveita depois.

**P2 · O1 · diferenciar · → §2, A4**
Qual a diferença entre a "memória" de 128 GB anunciada num celular e os 8 GB de RAM dele? Dê um exemplo do que fica em cada uma.
- *Gabarito:* os 128 GB são armazenamento (memória flash, persistente): fotos, apps instalados. Os 8 GB são a RAM (volátil): os apps abertos agora. Reiniciou, as fotos continuam e os apps abertos recarregam.
- *Erro típico:* tratar os dois como a mesma coisa, "a memória maior é mais rápida". O nome "memória" engana; a pergunta é se o conteúdo sobrevive ao desligar.

**P3 · O2 · calcular · → §3**
Uma rotina faz 2.000 leituras, cada uma num lugar qualquer do armazenamento. Em ordem de grandeza, quanto tempo ela gasta só nessas leituras se os dados estão (a) na memória, (b) num SSD, (c) num HD?
- *Gabarito:* (a) 2.000 × 100 ns = 0,2 ms; (b) 2.000 × 100 µs = 0,2 s; (c) 2.000 × 10 ms = 20 s. Cada degrau multiplica por ~1.000 e ~100.
- *Erro típico:* errar a unidade (tratar µs como ms) e achar que SSD e HD "dão quase o mesmo". O degrau entre eles é de cem vezes.

**P4 · O2 · calcular · → §7**
Uma página faz 120 leituras em sequência num cache que fica em outra máquina, no mesmo data center. Quanto tempo isso custa, no mínimo e no máximo, e o que você mudaria?
- *Gabarito:* 120 × 0,1 ms = 12 ms até 120 × 0,5 ms = 60 ms, só em viagens. Saída: buscar em lote (uma viagem com vários itens) ou guardar os itens juntos.
- *Erro típico:* usar 100 ns por leitura e concluir "12 µs, de graça". Esquece a rede.

**P5 · O3 · decidir · → §2, §6, §7**
Num app de entregas, quais destes dados podem ficar só em memória e quais precisam chegar ao disco: (a) o pedido confirmado e pago; (b) a lista de restaurantes mais vistos da última hora, recalculada a cada 5 minutos; (c) a posição do entregador no mapa, atualizada a cada 3 segundos. Justifique.
- *Gabarito:* (a) disco: perder um pedido pago não tem conserto. (b) pode ficar em memória: é derivado e dá para recalcular. (c) em memória, em geral: a próxima posição chega em 3 s, e perder uma não faz falta (se for preciso guardar o trajeto, aí ele vai ao disco). O critério é "perder isso tem conserto?".
- *Erro típico:* "tudo no banco, por segurança". Paga o custo de gravar o que não precisa durar; ou o inverso, deixar o pedido só em memória porque é mais rápido.

**P6 · O3 · refutar · → §7**
Um colega diz: "colocamos o saldo dos clientes no cache; agora o cache é a fonte da verdade e podemos parar de gravar no banco". Responda.
- *Gabarito:* o cache é uma cópia em memória e pode sumir a qualquer momento (reinício, falta de espaço). A versão que vale continua no disco, no banco de dados. Saldo é original, não derivado: se sumir, não se reconstrói.
- *Erro típico:* "dá, se o cache tiver muita memória". Tamanho não resolve volatilidade.

**P7 · O4 · achar · → A1, Exercício**
Você gerou um arquivo de 1 GB e o leu duas vezes logo em seguida: as duas leituras levaram 0,4 s. Por que esse experimento não mediu o disco, e o que você faz antes de medir de novo (no seu sistema)?
- *Gabarito:* o arquivo acabou de ser gravado e ficou no cache do sistema operacional; as duas leituras vieram da memória. Antes de medir, esvazie o cache: reiniciar (qualquer sistema), `sudo purge` (macOS) ou `sync; echo 3 | sudo tee /proc/sys/vm/drop_caches` (Linux).
- *Erro típico:* "o SSD é rápido assim mesmo". 1 GB em 0,4 s é 2,5 GB/s, plausível para memória; sem esvaziar o cache não há como saber.

**P8 · O4 · interpretar · → A1**
Saída do script (valores de exemplo): `leitura 1: 3,2 s` · `leitura 2: 0,4 s` · arquivo de 800 MB. Calcule a velocidade de cada leitura e diga de onde veio cada uma.
- *Gabarito:* 800 ÷ 3,2 = 250 MB/s (disco: primeira leitura, com o cache vazio); 800 ÷ 0,4 = 2.000 MB/s (memória: o sistema guardou o arquivo no cache). Oito vezes mais rápida.
- *Erro típico:* "a segunda foi mais rápida porque o programa aprendeu o caminho". Quem guardou foi o sistema operacional, não o programa.

**P9 · O4 · achar · → A2**
Onde você confere se a coluna `id` da tabela `clientes` tem 32 ou 64 bits, e que nome do tipo indica 64 bits no PostgreSQL?
- *Gabarito:* no arquivo que criou a tabela (a migração), ao lado do nome da coluna, ou no `psql` com `\d clientes`. 64 bits: `bigint` (ou `bigserial`, se for automático). `integer`/`serial` é 32 bits.
- *Erro típico:* achar que `serial` já é 64 bits. `serial` é `integer`; o de 64 é `bigserial`.

**P10 · O5 · calcular · → §5, A2**
Um sistema de pagamentos gera 20 milhões de transações por dia e usa um identificador inteiro de 32 bits **sem sinal**. Em quanto tempo ele estoura? E se fosse com sinal?
- *Gabarito:* sem sinal: ~4,3 bilhões ÷ 20 milhões ≈ 215 dias. Com sinal: ~2,1 bilhões ÷ 20 milhões ≈ 107 dias. Nos dois casos, menos de um ano: nasce com 64 bits.
- *Erro típico:* usar o teto com sinal no caso sem sinal, ou achar que "sem sinal resolve". Só dobra o prazo.

**P11 · O5 · decidir · → §5, A2**
Você está criando três colunas: (a) o identificador dos pedidos de uma loja que espera crescer; (b) a nota de 1 a 5 de uma avaliação; (c) o contador de curtidas de uma publicação. Que tamanho de inteiro escolhe para cada uma, e por quê?
- *Gabarito:* (a) 64 bits: identificador que só cresce. (c) 64 bits: contador que só cresce, como o caso do YouTube. (b) um inteiro pequeno basta (16 ou 32 bits): o valor nunca passa de 5, não é um contador. O custo de 64 bits é pequeno (4 bytes por valor), então na dúvida, 64.
- *Erro típico:* "32 bits para tudo, é o padrão". O padrão é o que estourou no caso do YouTube.

**P12 · O6 · diferenciar · → §5, A3**
Qual a diferença entre guardar um preço como ponto flutuante e como centavos em um inteiro? Dê um exemplo de dado em que o ponto flutuante serve.
- *Gabarito:* o ponto flutuante guarda uma aproximação (0,1 não cabe exato em binário); somas de muitos valores deixam de bater em centavos e comparações de igualdade falham. Centavos em inteiro são exatos (R$ 19,90 = 1990). Ponto flutuante serve para medidas físicas: temperatura, distância, peso de um sensor.
- *Erro típico:* "ponto flutuante é só menos preciso nas casas finais, não faz diferença para dinheiro". Faz: o erro se acumula e a conta "pago = devido" dá falso.

**P13 · O6 · refutar · → A3**
Um colega diz: "o computador faz conta exata, é só usar duas casas decimais". Responda com um caso que ele pode testar.
- *Gabarito:* em quase toda linguagem, `0.1 + 0.2` devolve `0.30000000000000004`: o ponto flutuante não guarda 0,1 exato. Arredondar na tela esconde o erro, mas ele continua na soma. Para dinheiro: centavos em inteiro ou `numeric`.
- *Erro típico:* "é só arredondar na hora de mostrar". Esconde o sintoma; a soma de um milhão de lançamentos continua errada.

**P14 · O7 · interpretar · → §5, §9, A2**
A IA gerou este trecho de esquema e o comentário dela: `id serial primary key` · `visualizacoes integer` · `preco real` · "o cache responde em ~100 ns, então podemos ler o perfil do usuário nele a cada item da lista". Aponte os três problemas e a correção de cada um.
- *Gabarito:* (1) `serial` e `integer` são 32 bits: identificador e contador que só crescem pedem `bigserial`/`bigint`. (2) `real` é ponto flutuante: preço vai em centavos inteiros ou `numeric`. (3) o cache pela rede custa 0,1–0,5 ms por leitura, não 100 ns: ler uma vez (ou em lote), não a cada item.
- *Erro típico:* aceitar o esquema porque "roda". Os três problemas não aparecem no primeiro dia, só quando a tabela cresce ou a lista fica longa.

### Cobertura

| Objetivo | Perguntas |
|---|---|
| O1 | P1, P2 |
| O2 | P3, P4 |
| O3 | P5, P6 |
| O4 | P7, P8, P9 |
| O5 | P10, P11 |
| O6 | P12, P13 |
| O7 | P14 (e P4, P6) |

| Tipo | Perguntas |
|---|---|
| explicar | P1 |
| calcular | P3, P4, P10 |
| achar | P7, P9 |
| diferenciar | P2, P12 |
| decidir | P5, P11 |
| refutar | P6, P13 |
| interpretar | P8, P14 |

Teste da aula (no roteiro): Teste 1 ≈ P5 (decidir), Teste 2 ≈ P4 (interpretar um plano), Teste 3 ≈ P10 (calcular), mantidos e com ponteiros.

## Conferência nos dois sentidos

- Toda pergunta aponta uma seção que existe e ensina aquilo: P7–P9 dependem do "como fazer" que entrou em A1 e A2; P12–P13 de A3; P2 de A4.
- Todo objetivo tem pergunta (tabela acima).
- Todo item do mapa tem seção; o "como fazer" do exercício (esvaziar o cache, ler a velocidade) agora está em A1.
- Ponteiros para outras aulas: só aula 0.2 (anterior).

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa do assunto, 7 objetivos e 14 perguntas. Lacunas viraram leitura: A1 (medir sem o cache do sistema; ler tamanho ÷ tempo), A2 (2ⁿ, tabela de limites, tempo até estourar, `smallint`/`integer`/`bigint`, `serial` × `bigserial`, onde conferir o tipo), A3 (0,1 + 0,2 e dinheiro em centavos ou `numeric`), A4 (memória × armazenamento). **Erro de precisão corrigido no exercício:** o script gerava o arquivo e o lia em seguida; o arquivo recém-gravado já estava no cache do sistema, então a "primeira leitura" também media a memória. O exercício agora esvazia o cache antes (A1). Narração sem mudança (1.035 palavras, perto do teto). Teste com ponteiros.
- **Lacunas que ficaram:** comandos de esvaziar o cache conferidos para macOS e Linux; para Windows a aula só indica reiniciar. O tipo `numeric` e o desenho de dinheiro no banco ficam para o módulo de dados (sem número de aula citado aqui, para não apontar para frente).
- 2026-12-15 ("Aprofundando"): decisão do dono, sem leitura fora do vídeo e sem teto de 6 min. O "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo. Narração 1.035 → 1.922 palavras (~5,9 → ~11,0 min).
- 2026-12-15 — checagem de fatos: 2 confirmados, 1 corrigidos, 0 sem fonte (mantidos marcados). Corrigido: o YouTube já tinha trocado o contador para 64 bits meses antes; a narração dizia que "teve de passar". Fontes com URL na ficha do roteiro.
- 2026-12-15 (ordem nova e "Com a IA" como demonstração, decisão do dono): a aula segue Da prática → Aprofundando → Com a IA; o §9 "Com a IA" demonstra a aula com uma IA em duas partes, IA1 (o básico) e IA2 (aprofundando), com os erros típicos antigos mantidos no IA2 (ou no IA1, quando são do básico). As perguntas que apontam para §9 continuam valendo. Sem pergunta nova: o banco já tem uma pergunta de interpretar a saída da IA. Narração 1.931 → 2.098 palavras.
