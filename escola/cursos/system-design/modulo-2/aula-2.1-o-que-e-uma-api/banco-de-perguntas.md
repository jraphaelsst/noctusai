# Banco de perguntas — Aula 2.1 — O que é uma API e por que ela é um contrato

> Documentação interna do curso (procedimento: skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção n do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Nenhuma pergunta aponta para aula posterior.

## Mapa do assunto

### Conceitos
- API: a porta pela qual um programa usa outro (sigla: interface de programação de aplicações) → §2
- Cliente (quem chama) e servidor (quem atende); papéis, não máquinas → §2 · aula 1.4 §2
- O que o contrato define: pedidos que existem, dados de entrada (formato), resposta de sucesso, respostas de erro → §2
- O que o contrato não define: como o servidor cumpre (banco, linguagem, número de máquinas) → §2, §3
- Contrato: duas partes, cada uma promete algo; liberdade por dentro, compromisso na fronteira → §3
- Fronteira: onde termina o que o cliente vê → §3, Glossário
- Código de erro fixo × mensagem para pessoas → §4, A3
- Unidade do valor como parte do contrato (menor unidade da moeda) → §4, A1
- OpenAPI: o contrato num arquivo que máquinas leem → §5, A2
- Cada contrato conhecido é uma dependência → §6
- Lei de Hyrum: com usuários suficientes, todo comportamento visível vira dependência → §6

### Números e contas
- Converter valor para a menor unidade: R$ 49,90 → 4990 (multiplica por 100 em moedas com centavos) → §4
- Moeda sem centavos (iene): 100 = 100 ienes, não 1 → A1
- Erro de unidade custa ×100 ou ÷100 no valor cobrado → §4, A1

### Como fazer
- Ler a documentação: lista de pedidos, campos (nome, tipo, obrigatório, unidade), exemplo de resposta, lista de erros → A1
- Conferir a documentação com um pedido de teste e comparar com o exemplo → A1
- Ler um trecho de OpenAPI: `paths`, método, `requestBody`, `required`, `type`, `responses` → A2
- Ler uma resposta de erro e escolher o campo que o programa compara (`type`/código), não `title`/`detail` → §4, A3
- Escrever um contrato antes do código (pedido, entrada, sucesso, dois erros) → Exercício, §8

### Julgamento
- Quando uma mudança é só "por dentro" (livre) e quando toca a fronteira (promessa) → §3
- Desenhar a resposta como contrato, não como espelho da tabela do banco → §8
- Conhecer só os contratos de que precisa → §6
- Dizer explicitamente o que é garantido (ex.: a ordem da lista) → §6, Teste 3
- Contrato antes do código: é mais barato corrigir contrato que ninguém usa ainda → §5, §8

### Crenças erradas
- "Se eu não documentei, posso mudar à vontade" — refutada por: a ordem da lista que ninguém prometeu e um cliente usou (lei de Hyrum) → §6
- "Comparar o texto do erro funciona" — refutada por: o serviço que traduz as mensagens e o app que deixa de reconhecer o erro → §4, Teste 1
- "Entre serviços internos não existe contrato, mudo quando quiser" — refutada por: o endereço da nota fiscal que muda e quebra pedidos, devoluções e relatórios → §6
- "Valor é valor, todo serviço de pagamento usa o mesmo formato" — refutada por: Stripe em menor unidade × Mercado Pago com casas decimais → §4, A1
- "Devolver a tabela como está poupa trabalho" — refutada por: a tabela que precisa ser dividida e já virou contrato → §8, Teste 2

### Casos reais
- Stripe: valor na menor unidade da moeda, erros tipados, contrato estável por anos (documentação pública) → §4, A1
- Mercado Pago: valor com casas decimais (`transaction_amount`) (documentação pública) → §4, A1
- Problem Details, RFC 9457: formato padrão de erro → A3
- Serviço de pedidos de marketplace que conhece três contratos (simulado, da prática) → §6

### Ligações
- Vem de: aula 1.4 (cliente e servidor, o caminho do pedido), aula 1.6 (método, caminho, status, corpo; 201 e 400) → aula 1.4 §2, aula 1.6 §2–§3
- Vai para: 2.2 (o formato REST do contrato), 2.4 (mudar o contrato sem quebrar), 4.1 (quem pode chamar), saga no nível 3 → §9, §6
- Confunde-se com: "API = o servidor inteiro" (não: é só a fronteira); "API = biblioteca/SDK" (o cliente pronto é gerado do contrato, não é o contrato) → §2, §5

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o que é uma API e listar o que o contrato define e o que ele deixa de fora (§2);
- **O2** explicar por que a API é um contrato: o que pode mudar por dentro e o que não pode mudar na fronteira (§3);
- **O3** diferenciar o código fixo de um erro da mensagem para pessoas e interpretar uma resposta de erro (§4, A3);
- **O4** calcular o valor no formato que o contrato pede (menor unidade × decimais) (§4, A1);
- **O5** encontrar, numa documentação ou num arquivo OpenAPI, os pedidos, os campos obrigatórios, os tipos e os erros (§5, A1, A2);
- **O6** decidir o que um serviço expõe na resposta e quais contratos ele deve conhecer (§6, §8);
- **O7** criticar um contrato (inclusive gerado por IA) e refutar crenças erradas sobre o que "está no contrato" (§6, §8).

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Os números das perguntas são diferentes dos exemplos da aula.

**P1 · O1 · explicar · → §2**
Um app de delivery chama a API de um serviço de mapas para calcular o tempo de entrega. Liste as quatro coisas que o contrato dessa API define e dê um exemplo de algo que ele **não** define.
- *Gabarito:* define os pedidos que existem (ex.: "calcular rota"), os dados de entrada e o formato (origem, destino), o que volta no sucesso (tempo, distância) e o que volta no erro (endereço não encontrado). Não define como o serviço calcula: que banco usa, que algoritmo, quantas máquinas. Isso fica atrás da porta.
- *Erro típico:* incluir "o banco de dados que o serviço usa". O cliente nunca vê isso; se visse, a porta estaria aberta.

**P2 · O2 · explicar · → §3**
Por que o time do serviço de pagamento pode trocar o banco de dados inteiro num fim de semana sem avisar ninguém, mas não pode renomear o campo `status` para `situacao`?
- *Gabarito:* o banco está do lado de dentro da fronteira; nenhum cliente depende dele. O nome do campo está no contrato: todo cliente que lê `status` quebra no dia da troca, inclusive clientes que o time nem conhece.
- *Erro típico:* "renomear é uma mudança pequena, então é segura". O tamanho da mudança no código não importa; importa se ela toca a fronteira.

**P3 · O4 · calcular · → §4**
Uma API de pagamento pede o valor na menor unidade da moeda. Que número você manda para cobrar R$ 1.234,56? E o que acontece se o seu código mandar `1234`, esquecendo os centavos e a conversão?
- *Gabarito:* 1.234,56 × 100 = **123456**. Mandando `1234`, a API entende 1.234 centavos = **R$ 12,34**: cobra cem vezes menos.
- *Erro típico:* mandar `1234.56`. A API espera um inteiro: no melhor caso recusa o pedido; no pior, um código mal feito arredonda e cobra errado.

**P4 · O4 · calcular · → §4, A1**
Sua loja usa dois serviços de pagamento: o A pede o valor em centavos, o B pede com casas decimais. Um produto custa R$ 89,00. (a) Que valor vai para cada um? (b) Um colega copia o número enviado ao A e manda igual para o B. Quanto o B cobra?
- *Gabarito:* (a) A: **8900**; B: **89.00**. (b) O B lê 8900 como R$ **8.900,00**: cem vezes mais.
- *Erro típico:* achar que "valor" significa a mesma coisa nos dois. A unidade é cláusula do contrato de cada serviço.

**P5 · O5 · achar · → A1**
Você vai integrar uma API de frete que nunca usou. Em que partes da documentação você procura (a) se o campo `peso` é obrigatório e em que unidade ele vai, e (b) o que fazer quando o CEP não é atendido?
- *Gabarito:* (a) na descrição dos dados de entrada do pedido "calcular frete": nome, tipo, obrigatório e a unidade (gramas ou quilos) na descrição do campo. (b) na lista de erros: o código fixo do erro de CEP não atendido e o significado. Depois, um pedido de teste para comparar com o exemplo.
- *Erro típico:* procurar só o exemplo de resposta de sucesso. O exemplo não diz o que é obrigatório nem lista os erros.

**P6 · O5 · interpretar · → A2**
Leia o trecho de contrato abaixo (valores de exemplo) e responda: quais campos são obrigatórios? O pedido `{"cep": "01001000", "peso": 1.5}` é aceito? Que respostas o contrato promete?
```yaml
/fretes:
  post:
    requestBody:
      required: true
      content:
        application/json:
          schema:
            type: object
            required: [cep, peso]
            properties:
              cep: {type: string}
              peso: {type: integer, description: em gramas}
              seguro: {type: boolean}
    responses:
      "201": {description: cotação criada}
      "400": {description: pedido inválido}
```
- *Gabarito:* obrigatórios: `cep` e `peso`; `seguro` é opcional. O pedido é recusado (400): `peso` precisa ser inteiro em gramas, e `1.5` não é inteiro; o certo seria `1500`. Promete 201 (cotação criada) e 400 (pedido inválido).
- *Erro típico:* aceitar `1.5` porque "é um número". O tipo `integer` e a unidade na descrição fazem parte do contrato.

**P7 · O3 · interpretar · → §4, A3**
Seu app recebeu a resposta abaixo. Qual campo o código do app deve comparar para decidir o que mostrar, e por que não os outros?
```json
{"type": "https://api.exemplo.com/erros/saldo-insuficiente",
 "title": "Saldo insuficiente",
 "status": 422,
 "detail": "Faltam R$ 12,00 para concluir.",
 "codigo": "saldo_insuficiente"}
```
- *Gabarito:* `type` (ou o campo próprio `codigo`), porque é o código fixo prometido no contrato. `title` e `detail` são para pessoas: podem mudar de redação ou idioma. `status` diz só a família do problema (aqui, "o problema está no pedido"); vários erros diferentes podem ter o mesmo status.
- *Erro típico:* comparar `title == "Saldo insuficiente"`. Quebra no dia em que alguém corrige a frase ou traduz a API.

**P8 · O3 · diferenciar · → §4**
Qual a diferença entre o código de um erro e a mensagem do erro? Dê um exemplo de cada para "e-mail já cadastrado" e diga quem lê cada um.
- *Gabarito:* o código é um identificador fixo, como `email_ja_cadastrado`, lido pelo programa para decidir (ex.: mostrar o link "entrar"). A mensagem é texto, como "Este e-mail já tem conta.", lida por pessoas; pode mudar de redação ou idioma sem quebrar nada.
- *Erro típico:* "são a mesma coisa em formatos diferentes". Só o código é promessa; a mensagem não.

**P9 · O1, O2 · diferenciar · → §2, §3, §6**
Separe em "faz parte do contrato" e "fica atrás da porta": (a) o nome do campo `data_entrega`; (b) o banco ser PostgreSQL; (c) a data vir no formato `2026-12-15`; (d) a linguagem do servidor; (e) o código de erro `cep_invalido`; (f) a ordem em que a lista de pedidos volta, que a documentação não menciona.
- *Gabarito:* contrato: (a), (c), (e). Atrás da porta: (b), (d). (f) não foi prometida, mas é visível; pela lei de Hyrum alguém pode depender dela. O certo é decidir: ou prometer a ordem por escrito, ou deixar claro que ela não é garantida.
- *Erro típico:* pôr (f) em "atrás da porta" sem ressalva. Tudo o que o cliente vê pode virar dependência.

**P10 · O6 · decidir · → §6**
O serviço de pedidos já chama estoque, nota fiscal e entrega. Alguém propõe que ele também chame o serviço de recomendações, só para pôr "você também pode gostar" na tela de confirmação. O que você decide e por quê?
- *Gabarito:* não pôr essa chamada no serviço de pedidos. Cada contrato conhecido é uma dependência: se o serviço de recomendações mudar ou cair, fechar pedido passa a correr risco por um enfeite. Quem precisa das recomendações é a tela; ela pode chamar o serviço de recomendações diretamente.
- *Erro típico:* "é só mais uma chamada". A conta não é de linhas de código; é de quantos contratos, se mudarem, obrigam a mexer no pedido.

**P11 · O6 · decidir · → §3, §8**
A tabela `clientes` tem as colunas `id`, `nome`, `email`, `id_vendedor_interno`, `flag_migracao_2024` e `criado_em`. A tela de perfil precisa mostrar nome, e-mail e "cliente desde". O que a resposta da API deve conter?
- *Gabarito:* só o que a tela precisa, com nomes pensados para o contrato: `id`, `nome`, `email`, `cliente_desde`. `id_vendedor_interno` e `flag_migracao_2024` são detalhes de dentro: publicá-los vira promessa e impede de mudá-los depois.
- *Erro típico:* devolver a linha inteira "porque talvez alguém use". Esse "talvez" é exatamente o problema: alguém vai usar, e a coluna fica presa.

**P12 · O7 · refutar · → §6**
Um colega diz: "A documentação não fala da ordem da lista, então posso mudar a ordem à vontade; quem quebrar foi porque usou errado." Responda com o que a aula mostra.
- *Gabarito:* tecnicamente a ordem não estava prometida, mas com usuários suficientes alguém depende de todo comportamento visível (lei de Hyrum). Quem quebra é o seu cliente, e o problema volta para você. Antes de mudar, avise; e daqui em diante diga por escrito o que é garantido.
- *Erro típico:* concordar por ser "culpa do cliente". O custo de quebrar recai sobre os dois lados, e é por isso que os serviços de pagamento mudam tão devagar.

**P13 · O7 · refutar · → §6**
"Contrato é coisa de API pública. Entre os nossos serviços internos a gente muda quando quiser." Refute com o caso da aula.
- *Gabarito:* o time da nota fiscal mudou um endereço interno e quebrou pedidos, devoluções e relatórios ao mesmo tempo. Um serviço interno também tem chamadores que dependem do contrato; a diferença é só que eles estão na mesma empresa.
- *Erro típico:* "dentro da empresa é só avisar". Muitas vezes nem se sabe quem chama; foi o que aconteceu com os três chamadores.

**P14 · O7 · decidir · → §8**
Você pediu à IA "faça a API de cobrança" e ela entregou o código pronto, com a resposta `{"valor": 49.9, "erro": "Cartão recusado"}`. O que você aponta, e em que ordem refaz o pedido?
- *Gabarito:* dois problemas: dinheiro como número com vírgula e sem unidade dita (49.9 de quê?), e erro só com texto, sem código fixo. Refaça na ordem certa: peça primeiro o contrato (OpenAPI), revise campo a campo (valor em centavos como inteiro, ou unidade explícita; erro com código fixo), e só então peça o código.
- *Erro típico:* corrigir o código e manter a ordem "código primeiro". O contrato é o que fica; corrigir depois de publicado custa a confiança de quem já depende.

**P15 · O5 · explicar · → §5, A2**
Explique por que escrever o contrato em OpenAPI, e não só num texto livre, ajuda o time. Cite três coisas que saem do arquivo.
- *Gabarito:* porque máquinas conseguem ler o arquivo. Dele saem a documentação, clientes prontos (código que chama a API) e testes que comparam a versão nova do contrato com a antiga e avisam quando uma promessa sumiu.
- *Erro típico:* "OpenAPI é só documentação bonita". A parte mais valiosa é o teste automático de quebra.

**P16 · O7 · interpretar · → §8, A2, A3**
Você pediu à IA o contrato de "criar cobrança" em OpenAPI, antes do código. No arquivo que ela devolveu, a resposta 201 traz `id_interno`, `criado_em_utc` e `valor: 49.9`, e o erro 402 traz só `{"mensagem": "Cartão recusado"}`. O que esse arquivo diz que vai virar promessa, e o que você pede para ela corrigir?
- *Gabarito:* três coisas viram promessa se o arquivo for aceito: campos internos da tabela (`id_interno`, nomes de coluna), dinheiro como número com vírgula sem unidade, e um erro sem código fixo. Peça: só os campos que o cliente precisa, valor como inteiro em centavos (ou unidade dita na descrição), e o erro no formato Problem Details, com um `type` fixo que o cliente pode testar. Depois, leia o arquivo de novo antes de pedir o código.
- *Erro típico:* aceitar porque "o arquivo é válido". Válido quer dizer que o formato está certo; não quer dizer que a promessa é boa.

### Cobertura

| Objetivo | Perguntas |
|---|---|
| O1 | P1, P9 |
| O2 | P2, P9 |
| O3 | P7, P8 |
| O4 | P3, P4 |
| O5 | P5, P6, P15 |
| O6 | P10, P11 |
| O7 | P12, P13, P14, P16 |

| Tipo | Perguntas |
|---|---|
| explicar | P1, P2, P15 |
| calcular | P3, P4 |
| achar | P5 |
| diferenciar | P8, P9 |
| decidir | P10, P11, P14 |
| refutar | P12, P13 |
| interpretar | P6, P7, P16 |

Teste da aula (no roteiro): T1 ≈ P7 (§4, A3); T2 ≈ P11 (§3, §8); T3 ≈ P12 (§6).

## Conferência nos dois sentidos

- Toda pergunta aponta uma seção que existe e ensina aquilo: P5–P7 dependem dos itens A1–A3, criados nesta revisão; P6 usa os status 201 e 400, ensinados na aula 1.6 §3; P7 usa 422 só como "família 4xx" (aula 1.6 §3), sem cobrar o significado do 422, que é da aula 2.2.
- Todo objetivo tem pergunta (tabela acima).
- Todo item do mapa tem seção; os itens de "como fazer" (ler documentação, ler OpenAPI, ler erro) não tinham seção antes desta revisão e ganharam A1–A3.
- Exercício: o passo 4 (OpenAPI com a IA) agora tem o "como ler" em A2.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa do assunto em 7 camadas; 7 objetivos; 15 perguntas. Lacunas encontradas: a aula pedia OpenAPI no exercício sem ensinar a ler um, e falava de erros com código fixo sem mostrar uma resposta de erro inteira, nem onde a documentação lista os erros. Fechadas com A1 (ler a documentação), A2 (OpenAPI linha por linha) e A3 (Problem Details, RFC 9457). Narração sem mudança (967 palavras). Teste da aula com ponteiros. Nenhum erro de precisão encontrado no conteúdo existente.
- Lacunas que ficaram: autenticação da chamada (quem pode chamar) fica para a 4.1; o significado de 409 e 422 é da 2.2 e não é cobrado aqui.
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — checagem de fatos: 2 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§8) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A2 e A3); os ponteiros §8 continuam valendo; nova P16 (interpretar a saída da IA, → §8, A2, A3).
