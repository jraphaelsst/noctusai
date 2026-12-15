# Banco de perguntas — Aula 9.4 — Monólito, monólito modular, microsserviços

> Feito pela skill `escola-conteudo-e-perguntas` em 2026-12-15, comparado com a linha 9.4 da `GRADE.md` ("saber por que começar pelo monólito modular, e quando (e como) extrair um serviço") e com a ficha do módulo (decisão §2.6 e os flags da 9.4). Documento interno. Ponteiros: `§n` = seção do roteiro; `An` = parte rotulada da seção narrada "Aprofundando" do roteiro; `aula X.Y` = aula anterior.

## Mapa do assunto

### 1. Conceitos
- monólito, monólito modular, microsserviços → §2
- microsserviço se define por publicação e manutenção independentes → §2
- monólito distribuído → §2
- porta pública de um módulo; fronteira dos dados (esquema por módulo) → §2, A1
- lei de Conway → §3
- granularidade → §4
- monólito primeiro (Fowler, 2015) → §1
- escalar por papel → §3, A3
- extrair um serviço; sinais; a exceção das três condições juntas → §5

### 2. Números e contas
- chamada dentro do programa < 1 µs × pela rede ~1 ms (valores típicos) → §6, A2
- tempo de chamadas em série soma; em paralelo ≈ a mais lenta → A2
- disponibilidade em série: produto (0,999¹⁰ ≈ 99,0%) → §6, A2, aula 7.3 §5
- converter disponibilidade em tempo fora do ar por mês → A2, aula 7.3 §2
- Prime Video: custo do componente ~90% menor, segundo a equipe → §4

### 3. Como fazer
- desenhar módulos pelo nome do negócio e escrever a porta pública → exercício, §2
- montar a verificação automática de fronteiras (ferramenta por linguagem ou teste com `ast`) e provar que ela falha → A1, §7
- separar os dados por esquema e permissão → A1
- escalar por papel com o mesmo artefato, uma variável e o balanceador separando pelo caminho → A3
- extrair pela porta que já existe, com dados próprios e estrangulamento → §5, aula 9.3 §4

### 4. Julgamento
- monólito modular primeiro: domínio desconhecido, custo desde o dia 1, problema de times → §3
- sinais para extrair: time no próprio ritmo, carga diferente, banco de outro tipo, isolamento de falha ou segurança → §5
- exceção: carga grande medida + domínio conhecido + time que opera distribuído, as três juntas → §5
- particionar não exige microsserviços antes → §7
- custo do modular: fronteira por disciplina, um deploy para todos → §6, A3

### 5. Crenças erradas (com o que as refuta)
- "microsserviço é serviço pequeno / separado" → o critério é publicação independente; monólito distribuído (§2)
- "no monólito não dá para escalar só uma parte" → escalar por papel (§3, A3)
- "a Amazon voltou ao monólito" → Prime Video: um componente com granularidade errada (§4)
- "microsserviços resolvem desempenho" → resolvem antes de tudo um problema de times; a rede custa tempo e falhas (§3, §6)
- "pasta separada já é fronteira" → pasta não impede importação (§7, A1)
- "para particionar o banco, primeiro quebre em microsserviços" → dá para particionar no modular (§7)
- "uma chamada a mais pela rede não faz diferença" → disponibilidade em série e milissegundos somados (§6, A2)

### 6. Casos reais
- Shopify: monólito modular no centro, verificação de fronteiras, Packwerk (2019–2020) → §4, A1
- Netflix: microsserviços com centenas de times, migração 2008–2016 → §4
- Prime Video (2023): monitoramento de qualidade num processo só, custo −90% → §4

### 7. Ligações
- vem de: KISS e YAGNI → aula 0.5 · balanceador → aula 6.5 · construir uma vez → aula 7.7 §2 · disponibilidade em série → aula 7.3 §5 · retentativas → aula 7.4 · sintomas e manutenibilidade → aula 9.1 · estrangulamento e biblioteca antes de serviço → aula 9.3 §4
- vai para: prova do Nível 2; módulo 10 (domínio e fronteiras), módulo 11 (particionamento)
- confunde-se com: monólito modular × monólito distribuído (os dois têm "partes"; só um tem os custos da rede sem independência) → §2

### Lacunas que ficaram
- Como desenhar as fronteiras pelo domínio (contextos delimitados) fica para o módulo 10, de propósito; aqui o aluno só nomeia módulos pelo negócio.
- Comunicação entre serviços (síncrona × assíncrona, consistência entre bancos) é só citada; aprofundada nos módulos 12 e 13.

## Objetivos

Ao final, o aluno consegue:
- **O1** diferenciar monólito, monólito modular, microsserviços e monólito distribuído pelo critério de publicação independente;
- **O2** explicar os três motivos para começar pelo monólito modular;
- **O3** calcular o preço da rede em tempo e em disponibilidade;
- **O4** decidir quando e como extrair um serviço, incluindo escalar por papel em vez de extrair;
- **O5** interpretar os casos Shopify, Netflix e Prime Video na versão precisa;
- **O6** montar e conferir uma verificação automática de fronteiras, e criticar a importação que fura a porta pública.

## Banco de perguntas

**P1 · O1 · diferenciar · → §2**
Qual a diferença entre um monólito e um monólito modular, se os dois são um programa só publicado de uma vez?
- *Gabarito:* no monólito modular o programa é dividido em módulos com fronteira (cada um com a sua parte do banco e uma porta pública), e os outros só falam com ele pela porta. No monólito sem módulos, tudo chama tudo.
- *Erro típico:* "o modular tem pastas separadas". Pasta não é fronteira; o que define é a porta pública respeitada (e verificada).

**P2 · O1 · interpretar · → §2**
Os serviços "pedidos" e "estoque" têm bancos próprios. Mas toda mudança em pedidos muda o formato da mensagem que estoque lê, e os dois sempre são publicados no mesmo dia, juntos. Como você classifica esse sistema?
- *Gabarito:* monólito distribuído: mesmo com bancos separados, eles não são publicados de forma independente. Têm os custos da rede sem a independência. A saída é tornar o formato compatível (aula 9.2) para cada um publicar no seu ritmo.
- *Erro típico:* "bancos separados, então são microsserviços". Banco separado é necessário, não suficiente.

**P3 · O2 · explicar · → §3**
Por que mover uma fronteira é barato num monólito modular e caro entre microsserviços? Use o exemplo da loja (estoque e promoções).
- *Gabarito:* no começo não se conhece o domínio: o estoque se revela colado em produtos, e as promoções cruzam produtos e pedidos. Dentro de um programa, mover a fronteira é refatorar. Entre serviços com bancos separados, é migrar dados, mudar contratos e publicar vários serviços: um projeto.
- *Erro típico:* "dá para planejar as fronteiras certas desde o início". O motivo do modular primeiro é justamente que o domínio ainda é desconhecido.

**P4 · O2 · refutar · → §3, §6**
Um colega diz: "microsserviços são uma técnica de desempenho: quanto mais serviços, mais rápido". Responda.
- *Gabarito:* eles resolvem antes de tudo um problema de times (lei de Conway: o desenho copia como os times conversam). Em desempenho, cada chamada que vira rede custa ~1 ms em vez de < 1 µs e pode falhar; escalar uma parte se faz também no monólito, por papel.
- *Erro típico:* aceitar que separar acelera. Separar acrescenta rede.

**P5 · O3 · calcular · → §6, A2, aula 7.3 §5**
Uma página depende, em série, de 5 serviços, cada um com 99,5% de disponibilidade. Qual a disponibilidade da página, e quanto tempo ela pode ficar fora do ar num mês de 30 dias, comparado com um serviço só de 99,5%?
- *Gabarito:* 0,995⁵ ≈ **97,5%**. Fora do ar: 2,5% de 720 h ≈ **18 h por mês**, contra 0,5% de 720 h = 3,6 h (3 h 36 min) para um só.
- *Erro típico:* somar ou tirar a média ("cada um tem 99,5%, então a página também"). Em série, as disponibilidades se multiplicam.

**P6 · O3 · calcular · → A2**
Uma tela faz 40 chamadas internas em sequência. Quanto tempo elas custam dentro do programa e quanto custariam se cada uma virasse uma chamada de rede (valores típicos)? E se 10 delas pudessem ir em paralelo?
- *Gabarito:* dentro do programa: menos de 40 µs, desprezível. Pela rede: ~40 ms. Com 10 em paralelo, essas 10 custam mais ou menos o tempo da mais lenta (~1 ms), então ~31 ms no total (30 em sequência + ~1 do grupo paralelo).
- *Erro típico:* "1 ms é nada". Um a um é; somados em sequência, viram dezenas de milissegundos, e cada um pode falhar.

**P7 · O4 · decidir · → §3, A3**
Na Black Friday, só os pagamentos ficam saturados no seu monólito modular. O time quer extrair o módulo de pagamentos para um serviço "para poder escalar". O que você propõe antes?
- *Gabarito:* escalar por papel: a mesma imagem do programa, uma variável `PAPEL=pagamentos`, o balanceador mandando `/pagamentos` para esse grupo, que cresce sozinho. Extrair só se aparecer um sinal da §5 (time no próprio ritmo, isolamento de falha etc.).
- *Erro típico:* achar que escalar uma parte exige serviço separado.

**P8 · O4 · decidir · → §5**
Três módulos pedem para virar serviço: (a) "notificações", que precisa ficar de pé mesmo quando o resto cai, porque avisa sobre a falha; (b) "clientes", porque o código está confuso; (c) "relatórios", porque "microsserviços são o padrão de mercado". Quais você extrai?
- *Gabarito:* só (a): isolamento de falha é um sinal da §5. (b) é dívida, se paga dentro do módulo (aula 9.3). (c) não é sinal: falta o número ou o time que pede.
- *Erro típico:* extrair (b) para "começar limpo". A bagunça vai junto para o serviço, agora com rede no meio.

**P9 · O4 · decidir · → §5**
Uma empresa vai refazer um sistema que já existe: a carga de 2 milhões de pedidos por dia está medida e o domínio é bem conhecido, mas o time nunca operou um sistema distribuído. Pode começar com microsserviços?
- *Gabarito:* não pela regra da aula: a exceção exige as três condições juntas, e falta a terceira (time que já opera sistemas distribuídos). Comece pelo monólito modular com fronteiras verificadas, escale por papel e extraia quando um sinal pedir.
- *Erro típico:* "duas de três já basta". A regra é as três juntas, porque o custo operacional cai sobre quem opera.

**P10 · O4 · decidir · → §5, aula 9.3 §4**
O módulo de busca vai virar serviço. Descreva o "como", aproveitando o que o monólito modular já deu.
- *Gabarito:* a fronteira já está limpa: os outros já chamam a busca pela porta pública, que vira a API do serviço. Os dados da busca já são só dela; ganham o seu banco (o motor de busca) e recebem as mudanças por uma fila. A troca acontece aos poucos, por estrangulamento: a porta passa a mandar parte dos pedidos para o serviço novo até ir tudo.
- *Erro típico:* começar copiando as tabelas de outros módulos para o serviço. Se a busca lia tabelas alheias, a fronteira não estava limpa, e isso se corrige antes de extrair.

**P11 · O5 · refutar · → §4**
"A Amazon provou com o Prime Video que microsserviços não prestam: voltaram ao monólito." Responda.
- *Gabarito:* foi **um componente**, o que monitora a qualidade do vídeo, dividido em pedaços pequenos demais num caminho de dados muito pesado. Juntá-lo num processo cortou o custo dele em uns 90%, segundo a equipe. A lição é sobre granularidade errada, não sobre microsserviços em geral.
- *Erro típico:* generalizar de um componente para a empresa inteira.

**P12 · O5 · diferenciar · → §4, §3**
O Shopify usa um monólito modular no centro; a Netflix usa microsserviços. Os dois estão certos? Diferencie os contextos.
- *Gabarito:* sim, cada um no seu contexto. O Shopify mantém um programa central com fronteiras verificadas automaticamente. A Netflix tem centenas de times e carga gigante, e fez anos de migração com uma plataforma pronta para isso; o problema de times (Conway) justifica a separação.
- *Erro típico:* "um dos dois está errado". A escolha depende de times, carga e maturidade, não de moda.

**P13 · O6 · achar · → A1**
Seu projeto é em TypeScript (ou Python). Que ferramenta você usaria para barrar importações que furam a porta pública, e como prova que ela funciona?
- *Gabarito:* TypeScript: a regra `no-restricted-imports` do ESLint ou o dependency-cruiser; Python: o import-linter (ou um teste curto com `ast`). Prova: quebrar uma fronteira de propósito, ver a verificação falhar, desfazer.
- *Erro típico:* configurar e confiar sem quebrar de propósito. Uma verificação que nunca falhou pode não estar olhando nada.

**P14 · O6 · interpretar · → §7, A1**
A verificação de fronteiras falhou com: `modulos/pedidos/servico.py: importa modulos.catalogo.repositorio`. O que essa linha diz, e como se corrige?
- *Gabarito:* o módulo `pedidos` importou algo de dentro de `catalogo` (o repositório, que é interno), furando a porta pública. Corrige-se chamando a função equivalente em `modulos.catalogo.api` (ou acrescentando-a à porta, se não existir). Não se corrige liberando a regra.
- *Erro típico:* mudar a regra para aceitar a importação "só desta vez". É assim que a fronteira apodrece em silêncio.

**P15 · O3, O4 · interpretar · → §9**
Para o cadastro de alunos de uma escola (time de 4 pessoas, uns 2.000 alunos), a IA propôs 7 microsserviços e escreveu: "Como cada serviço tem 99,9% de disponibilidade, o sistema fica com 99,9%. O tempo extra de rede é desprezível." A página de matrícula chama 5 deles em série. Responda com as contas.
- *Gabarito:* (1) nenhum serviço veio com o sinal que o justifica: um time só e carga pequena pedem monólito modular (§3, §5); (2) em série, as disponibilidades se multiplicam: 0,999⁵ ≈ 99,5%, não 99,9% (A2); (3) a rede não é desprezível: 5 chamadas em série custam uns 5 ms, contra menos de 5 µs dentro do programa, e cada uma pode falhar (A2).
- *Erro típico:* aceitar o 99,9% porque cada serviço tem 99,9%. A página depende de todos ao mesmo tempo.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4 · O3: P5, P6, P15 · O4: P7, P8, P9, P10, P15 · O5: P11, P12 · O6: P13, P14.
- **Contagem por tipo:** explicar 1 (P3) · diferenciar 2 (P1, P12) · calcular 2 (P5, P6) · achar 1 (P13) · decidir 4 (P7, P8, P9, P10) · refutar 2 (P4, P11) · interpretar 3 (P2, P14, P15). **Total: 15.**
- **Ponteiros:** §1–§10 e A1–A3 desta aula; aulas anteriores 7.3 §5 e 9.3 §4. P2 cita a aula 9.2 só como saída, no gabarito. Nenhum aponta aula posterior.
- **Como fazer ensinado:** o exercício pedia "uma verificação automática que falhe quando um módulo importar algo de dentro de outro", sem nenhuma aula ensinar a montar uma → agora A1. Escalar por papel era só afirmado na §3 → agora A3.
- **Todo item do mapa tem seção:** sim, exceto as "Lacunas que ficaram", que são de módulos posteriores e não são cobradas.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O6; "Para aprofundar" A1–A3 criado (verificação de fronteiras: import-linter, ESLint `no-restricted-imports`, dependency-cruiser, ArchUnit, Packwerk e um teste com `ast`, mais a fronteira dos dados por esquema; o preço da rede em conta, com minutos por mês; escalar por papel em quatro passos). Teste da aula: ponteiros; pergunta 3 (memória do Prime Video) trocada por uma de decidir (P8 adaptada). Glossário: verificação de fronteiras, escalar por papel. Narração sem mudança (929 palavras). Conteúdo existente conferido (Fowler 2015, Prime Video 2023 com custo −90%, 0,999¹⁰ ≈ 99,0%, ~10× mais falha): sem erro.
- **2026-12-15 (decisão do dono):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam válidos. Sem teto de tempo para a aula.
- 2026-12-15 — checagem de fatos: 3 confirmados (Packwerk 2020; Netflix 2008–2016; Prime Video ~90% por cobertura secundária), 1 corrigido ("mais de 90%" → "uns 90%, segundo a equipe": o original saiu do ar e a fonte lida diz 90%), 0 sem fonte
- **2026-12-15 (ordem nova da aula):** o Com a IA (§9) vem depois do Aprofundando e vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os ponteiros → §9 continuam válidos. Pergunta nova P15 (interpretar a saída da IA no IA2, → §9). Nenhuma parte A usava algo que só o Com a IA antigo apresentava.
