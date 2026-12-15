# Banco de perguntas — Aula 10.4 — Context map e camada anticorrupção

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("ligar contextos sem contaminar um com o modelo do outro") e com a ficha do módulo 10.

**1. Conceitos**
- context map (modelos e times) → §2
- parceria, cliente-fornecedor, conformista, camada anticorrupção → §2
- serviço aberto com linguagem publicada; caminhos separados → §2
- montante × jusante; núcleo compartilhado; conformista e ACL como posturas de quem está a jusante → A2
- padrão adaptador × camada anticorrupção → §4
- webhook → §3, A4
- estado desconhecido → §5

**2. Números e contas**
- lugares que mudam quando o fornecedor muda (12 → 1) → §1, §3, A3
- dinheiro: inteiro em centavos; 1099 = R$ 10,99; decimal → centavos sem truncar → §3, A1

**3. Como fazer**
- montar a tabela de tradução (estados, erros, valores) a partir da documentação → §3, A1
- achar o vazamento: importações, nomes de estado fora da camada, id do fornecedor como chave → A3
- tratar webhooks: assinatura, repetidos, tradução, tipo desconhecido → A4
- pedir à IA a tabela + um teste por estado, e conferir → §9

**4. Julgamento**
- quando pôr a camada (modelo estranho, instável, fora do controle, tocando o core) e quando ser conformista → §6
- o embrulho como semente da camada → §7
- núcleo compartilhado só em pedaço pequeno e estável → A2

**5. Crenças erradas (e o que as refuta)**
- "adaptador = camada anticorrupção" → refuta: o adaptador muda a forma; a camada traduz conceitos (§4)
- "status desconhecido pode cair no caso padrão 'aprovado'" → refuta: estado desconhecido vira "em análise" com alarme (§5)
- "o id do fornecedor serve de chave primária" → refuta: no segundo gateway, a chave não serve (§5)
- "dinheiro em ponto flutuante é ok" → refuta: arredonda centavos; 19.99 × 100 truncado dá 1998 (§9, A1)
- "todo gateway manda centavos" → refuta: o Mercado Pago manda reais com casas decimais (A1)
- "toda fronteira precisa de camada anticorrupção" → refuta: entre módulos seus bem desenhados, conformista basta (§6)

**6. Casos reais**
- estados públicos do Stripe (*PaymentIntent*) e do Mercado Pago → §3, A1
- a classe de pedidos que chama a biblioteca direto e quebra na atualização (conselho de E1) → §7

**7. Ligações**
- vem de: 10.2 e 10.3 (contextos), 2.1 (API como contrato), 3.2 (dinheiro em inteiro), 7.5 (idempotência), 10.1 (genérico comprado, conciliação)
- vai para: 10.5 (a camada encaixada numa porta do núcleo)
- confunde-se com: padrão adaptador (§4), fachada; conformista × parceria

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o context map e as relações entre contextos (incluindo montante × jusante).
- **O2** diferenciar adaptador de camada anticorrupção, e conformista de anticorrupção.
- **O3** decidir que relação usar em cada ligação, pelo custo e pelo risco.
- **O4** montar e conferir a tabela de tradução de um fornecedor real, incluindo valores em centavos.
- **O5** encontrar e medir os vazamentos de um modelo de fora no código.
- **O6** criticar traduções (de colegas ou da IA) com caso padrão otimista, ponto flutuante ou erros que atravessam.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Formato: **nº · objetivo · tipo · ponteiro**. O teste da aula (no roteiro) tem 3 perguntas próprias, com ponteiros.

**P1 · O1 · explicar · → §2, A2**
Explique o que quer dizer "o gateway está a montante do seu contexto de Pagamento" e por que isso pede proteção do seu lado.
- *Gabarito:* a montante é quem tem o modelo que influencia o outro; quando ele muda, quem está a jusante sofre. O fornecedor muda o modelo sem pedir licença, então quem está a jusante escolhe: adotar como vem (conformista) ou traduzir na fronteira (camada anticorrupção).
- *Erro típico:* achar que "a montante" quer dizer "mais importante". Quer dizer de quem depende quem.

**P2 · O2 · diferenciar · → §4**
Qual a diferença entre um adaptador e uma camada anticorrupção? Dê um exemplo de algo que só a camada faz.
- *Gabarito:* o adaptador encaixa uma interface em outra, mudando nome de método e forma dos parâmetros. A camada traduz conceitos: estados, erros, eventos, valores. Exemplo: transformar o `requires_action` do fornecedor em "aguardando cliente", ou o erro `card_declined` numa recusa do seu domínio.
- *Erro típico:* "a camada é um adaptador maior". O tamanho não é o critério; o que muda é o que se traduz (forma × significado).

**P3 · O3 · decidir · → §6, §2**
Seu sistema usa (a) o módulo Estoque, do mesmo time, bem desenhado; (b) a API de CEP dos Correios, só para preencher endereço; (c) um gateway de pagamento cujo status decide se o pedido é entregue. Que relação em cada ligação?
- *Gabarito:* (a) conformista ou parceria: modelo bom, estável, do mesmo time. (b) conformista costuma bastar: o modelo é simples e não toca o core (um embrulho pequeno ajuda nos testes). (c) camada anticorrupção: modelo de fora, instável e tocando o core.
- *Erro típico:* pôr camada anticorrupção em tudo "por segurança". A camada custa código e testes; vale onde o modelo de fora toca o core.

**P4 · O4 · interpretar · → A1, §5**
A camada recebeu estes três avisos do Mercado Pago: `status: "approved"`, `status: "in_process"`, `status: "partially_captured"` (status inventado, o mesmo da tela do §5; suponha que não está na sua tabela). O que a camada entrega ao core em cada caso?
- *Gabarito:* "aprovado"; "em análise"; e, para o desconhecido, "em análise" com alarme para alguém olhar — nunca sucesso nem estorno presumido.
- *Erro típico:* mapear o desconhecido para "aprovado" porque o nome "parece" captura. Estado que a tabela não conhece não se adivinha; vai para análise.

**P5 · O4 · calcular · → A1**
O Mercado Pago informa `transaction_amount: 4.35`. Um colega converte com `int(4.35 * 100)` e grava. Quanto fica gravado, e qual é a conversão certa? E no Stripe, o que quer dizer `amount: 435`?
- *Gabarito:* em ponto flutuante, 4.35 × 100 = 434,99999…; `int` corta e grava **434**, um centavo a menos. A certa: converter a partir do texto com decimal exato (`Decimal("4.35") * 100` = 435) ou arredondar, nunca truncar. No Stripe, `435` já é inteiro na menor unidade: R$ 4,35.
- *Erro típico:* "4,35 × 100 é 435, a conta é óbvia". No papel, sim; no ponto flutuante do computador, não.

**P6 · O5 · achar · → A3**
Como você descobre, no terminal, quantos arquivos do seu projeto conhecem o fornecedor de pagamento, além dos que importam a biblioteca dele?
- *Gabarito:* `rg -l "import stripe|from stripe"` para as importações, e uma busca pelos nomes de estado dele (`rg -n "succeeded|requires_action"`) para achar o modelo que atravessou sem importar. Também olhar as tabelas: chave primária com cara de id do fornecedor (`pi_…`).
- *Erro típico:* buscar só as importações. Os estados do fornecedor podem estar espalhados como texto, sem importar nada.

**P7 · O5 · interpretar · → A3, §1**
A busca devolveu: `pagamentos/gateway_stripe.py`, `checkout/finalizar.py`, `pedidos/status.py`, `relatorios/vendas.py`. O que isso diz, e qual a meta?
- *Gabarito:* quatro lugares conhecem o fornecedor: quando ele mudar, os quatro podem quebrar. Só o primeiro deveria aparecer (a camada). A meta é um: checkout, pedidos e relatórios passam a usar o modelo do seu domínio.
- *Erro típico:* "o relatório pode conhecer, ele só lê". Ler o modelo de fora também quebra quando o fornecedor muda o nome de um estado.

**P8 · O6 · refutar · → §5**
Um colega diz: "se o gateway mandar um status novo, o caso padrão devolve 'aprovado'; melhor do que travar o pedido do cliente". Responda.
- *Gabarito:* estado desconhecido nunca vira sucesso: você entregaria produto sem saber se recebeu. A tradução certa é "em análise", com um alarme para alguém olhar, e um teste que garanta esse caminho.
- *Erro típico:* aceitar pelo argumento da experiência do cliente. Entregar sem receber é perda certa; segurar alguns minutos é um incômodo.

**P9 · O3 · decidir · → §5**
A tabela `pagamentos` usa como chave primária o id do pagamento do Stripe. A empresa vai adicionar o Mercado Pago como segundo gateway. O que muda, e como você corrige?
- *Gabarito:* os ids do Mercado Pago têm outro formato e outro espaço; a chave não serve para os dois, e todo lugar que liga pela chave do Stripe quebra. Correção: chave primária sua, e o id de fora numa coluna "id_externo" (mais uma coluna "fornecedor").
- *Erro típico:* "guarda o id do Mercado Pago na mesma coluna, eles não colidem". Mesmo sem colidir, o modelo de fora continua sendo a identidade do seu dado.

**P10 · O1 · diferenciar · → A2, §2**
Qual a diferença entre núcleo compartilhado e serviço aberto com linguagem publicada? Quando cada um faz sentido?
- *Gabarito:* núcleo compartilhado: dois contextos dividem o mesmo pedaço de código do modelo, e toda mudança é combinada entre os dois times — faz sentido num pedaço pequeno e estável (o tipo "Dinheiro em centavos"). Serviço aberto: o fornecedor publica um modelo público, estável e versionado, separado do interno, para muitos clientes — faz sentido quando vários consomem.
- *Erro típico:* tratar os dois como "compartilhar o modelo". No serviço aberto, o modelo interno fica livre; no núcleo compartilhado, não.

**P11 · O2 · refutar · → §4, A2**
Um colega diz: "conformista é uma relação ruim; bom design sempre traduz". Responda.
- *Gabarito:* conformista é uma das duas posturas de quem está a jusante, e é a certa quando o modelo do outro é bom e estável e o custo de traduzir não se paga (dois módulos seus bem feitos). Traduzir sempre é custo de código e testes sem ganho.
- *Erro típico:* concordar porque "anticorrupção protege". Protege quando há do que proteger.

**P12 · O6 · interpretar · → §9, A1**
A IA gerou esta tradução. Aponte os problemas.
```
def traduzir(status, valor):
    if status == "succeeded": return ("aprovado", valor)
    if status == "canceled":  return ("recusado", valor)
    return ("aprovado", valor)   # padrão
```
(`valor` chega como `10.99`.)
- *Gabarito:* (1) `canceled` é cancelado, não recusado (recusa vem do erro `card_declined`). (2) O caso padrão devolve sucesso: um estado desconhecido vira "aprovado"; deveria ser "em análise" com alarme. (3) O valor passa como decimal em ponto flutuante; deveria virar inteiro em centavos (1099), convertido sem truncar.
- *Erro típico:* ver só o caso padrão e deixar passar o "cancelado = recusado" e o dinheiro em ponto flutuante.

**P13 · O4 · decidir · → A4, aula 7.5**
O gateway mandou o mesmo aviso "pagamento aprovado" duas vezes, com o mesmo identificador de aviso, e o seu sistema emitiu duas notas fiscais. O que faltou na camada, e o que mais ela deveria conferir antes de processar?
- *Gabarito:* faltou ignorar repetidos: guardar o identificador do aviso e não processar de novo (idempotência, aula 7.5). Antes disso, conferir a assinatura do aviso (no Stripe, `Stripe-Signature`) e só então traduzir para o idioma do core.
- *Erro típico:* "o gateway não deveria mandar duas vezes". Manda; avisos podem chegar repetidos, e quem recebe é que se protege.

**P14 · O6 · interpretar · → §9, A1, A4, aula 7.5**
A IA escreveu a tradução do Mercado Pago:

```
"approved"   → aprovado
"in_process" → em análise
"rejected"   → recusado
"canceled"   → cancelado
senão        → em análise + alarme
valor_centavos = int(valor * 100)
webhook: confere a assinatura, traduz e atualiza o pedido
```

O que está certo e o que você corrige?
- *Gabarito:* certo: as três primeiras linhas e o caso padrão (estado desconhecido vira "em análise" com alarme), e a assinatura conferida. Corrigir: (1) o Mercado Pago escreve `cancelled`, com dois "l"; com `canceled`, todo cancelamento cairia no caso padrão (A1). (2) `int(valor * 100)` passa por ponto flutuante: 19.99 vira 1998; converta por decimal, e 19.99 vira 1999 centavos (A1). (3) falta ignorar o aviso repetido, guardando o id do aviso (A4; aula 7.5).
- *Erro típico:* achar o `canceled` inofensivo "porque cai em análise". Cai, mas o cancelamento real nunca é tratado como cancelamento.

### Conferência nos dois sentidos (2026-12-15)

- Toda pergunta aponta seção existente desta aula (§1–§9, A1–A4) ou a aula 7.5 (anterior); nenhuma aponta aula posterior.
- Objetivos cobertos: O1 (P1, P10), O2 (P2, P11), O3 (P3, P9), O4 (P4, P5, P13), O5 (P6, P7), O6 (P8, P12, P14).
- Tipos: explicar (P1), calcular (P5), achar (P6), diferenciar (P2, P10), decidir (P3, P9, P13), refutar (P8, P11), interpretar (P4, P7, P12, P14).
- Exercício: o passo 2 (tabela de tradução) tem o modelo em A1; o passo 3 (listar arquivos que importam) tem o "como" em A3.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 13 perguntas. A aula ganhou as partes A1 (tabela de tradução com estados públicos do Stripe e do Mercado Pago; valor inteiro × decimal; a armadilha de truncar 19.99 × 100), A2 (montante × jusante; núcleo compartilhado; relações organizadas como em Khononov), A3 (achar e medir o vazamento com busca) e A4 (webhooks: assinatura, repetidos, tradução, tipo desconhecido). Teste com ponteiros.
- **2026-12-15 (Aprofundando narrado, decisão do dono):** a antiga leitura "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (TELA + NARRAÇÃO, partes A1, A2… com os mesmos números); sem teto de tempo. Os ponteiros `→ An` continuam válidos; nenhuma pergunta mudou.
- **Erro de precisão corrigido:** a narração de §3 dizia que "um gateway como o Stripe ou o Mercado Pago" usa "valores em centavos"; o Mercado Pago usa reais com casas decimais (`transaction_amount`). A frase virou "valores num formato próprio" (853 → 854 palavras) e A1 explica a diferença. A tela de §5 marca "partially_captured" como status inventado para o exemplo.
- **Lacunas que ficaram:** nenhuma; a tabela de A1 foi conferida na documentação do Stripe e do Mercado Pago em 2026-12-15 (fontes na ficha). A documentação muda: reconferir perto da gravação.
- 2026-12-15 — checagem de fatos: 3 confirmados, 1 corrigidos, 0 sem fonte (mantidos marcados) — tabela de estados Stripe × Mercado Pago, valor inteiro × decimal, conta do ponto flutuante; corrigida a P4: o aviso `status: "partially_refunded"` não existe no Mercado Pago (é `status_detail` de approved) e virou o status inventado `partially_captured` do §5, com o erro típico ajustado
- **2026-12-15 (ordem nova; Com a IA como demonstração, decisão do dono):** a seção Com a IA (§9) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os erros típicos antigos continuam nela. Nova pergunta P14 (interpretar a saída da IA no nível aprofundado). Banco com 14 perguntas; os ponteiros antigos para a seção Com a IA continuam válidos.
