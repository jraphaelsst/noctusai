# Perguntas para o owner — modelo de negócio v0 + CNPJ

> **Como responder:** por voz, em ~10 minutos. Para cada pergunta basta dizer o número e a letra (ex.: "P1 a, P2 b…"). Onde houver **(rec.)** é a recomendação; "pode seguir a recomendação" em um bloco inteiro também vale.
> **Referência:** `modelo-de-negocio-v0.md` (mesma pasta) e `project-history/plans/abertura-cnpj/plano-abertura-cnpj.md` §3.
> **Tamanho:** 27 perguntas em 7 blocos.

---

## Bloco 1 — O que vendemos (2 min)

**P1. Como cobrar o Assistant?**
a) por linha de WhatsApp, até 3 usuários **(rec.)** · b) por usuário · c) preço único sem limite
→ Muda: o limite que o app controla (linhas ou usuários) e a conta de infraestrutura (cada linha é um servidor de WhatsApp).

**P2. Quem pode assinar o Assistant?**
a) corretor pessoa física e imobiliária **(rec.)** · b) só imobiliária (CNPJ)
→ Muda: com "a", o CDC vale (arrependimento em 7 dias, ver P25) e o cadastro aceita CPF.

**P3. Teste grátis?**
a) 7 dias sem cartão, só Assistant **(rec.)** · b) 14 dias, os dois produtos · c) sem teste
→ Muda: o Asaas hoje não faz teste grátis; "a" ou "b" exige codificar o teste nele.

**P4. Implantação no Social Wiring é obrigatória?**
a) obrigatória no SW, opcional no Assistant **(rec.)** · b) opcional nos dois
→ Muda: sem implantação, o cliente SW entra sem funil, Julia e pré-venda configurados. Isso contradiz "opcional" (CONFLITO no spec).

**P5. O SW pode ser assinado sozinho no site na v0?**
a) não, só vendido por você com implantação; o site mostra "fale com a gente" **(rec.)** · b) sim, os dois no site
→ Muda: "a" adia o onboarding self-service do SW e reduz o que precisa estar pronto para o CNPJ.

## Bloco 2 — Preço (2 min)

**P6. Unidade de preço do SW?**
a) por imobiliária, com usuários inclusos + usuário extra **(rec.)** · b) só por usuário · c) por faixa de imóveis
→ Muda: a regra de limite no convite e a página de preços.

**P7. Quantos usuários inclusos no SW?**
a) 3 · b) 5 **(rec.)** · c) 10
→ Muda: o limite codificado e o preço do usuário extra (faixa R$ 39–69).

**P8. Em que ponto das faixas começamos?**
a) Assistant R$ 97 / SW R$ 690 (entrar barato) · b) Assistant R$ 147 / SW R$ 990 **(rec.)** · c) Assistant R$ 197 / SW R$ 1.490 (premium)
→ Muda: margem por cliente e argumento de venda. Implantação SW na faixa R$ 2.500–9.000 (rec. R$ 4.000); diga o número se quiser outro.

## Bloco 3 — Uso de IA (2 min)

**P9. O que "50% de margem" quer dizer?**
a) preço = custo × 1,5, cerca de 30% de margem sobre o preço · b) preço = custo × 2, cerca de 45–50% de margem sobre o preço (já está no código) **(rec.)**
→ Muda: o preço da IA em 33%. Exemplo: US$ 1 de custo vira R$ 9,48 em "a" e R$ 12,65 em "b".

**P10. Modelo de cobrança da IA?**
a) franquia mensal no plano + recarga pré-paga **(rec.)** · b) só créditos pré-pagos · c) franquia + excedente na próxima fatura
→ Muda: "a" reaproveita a carteira que existe; "c" exige cobrança pós-paga (não existe).

**P11. Quando a IA zera, o que acontece?**
a) só a IA para; o agente passa a conversa para um humano e você é avisado **(rec.)** · b) a IA continua e cobra depois
→ Muda: "b" cria risco de calote e exige "c" da P10.

**P12. Como mostrar a IA ao cliente?**
a) em reais ("R$ 37 de IA disponíveis") **(rec.)** · b) em créditos
→ Muda: só o texto da tela; o código já calcula os dois.

## Bloco 4 — Atraso, cancelamento e custos (1,5 min)

**P13. Atraso no pagamento:**
a) 7 dias normal com aviso, depois 8 dias só leitura, depois corta **(rec.)** · b) corta no 1º dia · c) 30 dias normais
→ Muda: os prazos codificados e o risco de prestar serviço sem receber.

**P14. Depois do cancelamento, guardar os dados por quanto tempo?**
a) 30 dias · b) 90 dias **(rec.)** · c) 1 ano
→ Muda: a data mostrada ao cliente e a rotina de apagar. O `legal-advisor` confirma.

**P15. Certidões (InfoSimples, ~R$ 0,25 cada) entram na conta do cliente?**
a) não, ficam no preço do SW · b) sim, descontam da carteira de IA com a mesma margem **(rec.)**
→ Muda: hoje esse custo é só da NoctusAI.

**P16. Criação de mídia (CoreStudio) entra no SW v0?**
a) não, fica para depois como produto à parte **(rec.)** · b) sim, como módulo
→ Muda: o que precisa ser testado para o critério 3 do CNPJ.

**P17. O SW v0 é só para imobiliárias que usam o Vista?**
a) sim **(rec.)** · b) não, também com cadastro manual de imóveis
→ Muda: o que a implantação precisa cobrir e testar.

## Bloco 5 — Posicionamento (1 min)

**P18. A tagline do site usa "produtora de sistemas de gestão"?**
a) "NoctusAI — a produtora de sistemas de gestão. Sua empresa inteira em um app." **(rec.)** · b) "Sistemas de gestão com IA, um para cada mercado. Começando pelas imobiliárias." · c) "A empresa vira um produto: vendas, gestão, financeiro e impostos em um sistema só."
→ Muda: o texto do site. Em todas, a palavra-chave é **sistema/software**, e o CNAE continua de tecnologia (nunca "consultoria em gestão", risco CRA). O `legal-advisor` revisa a escolhida.

**P19. Agente "Suporte" com ticket: se não ficar pronto até a abertura do CNPJ?**
a) segura a abertura (é o critério 7) · b) abre com suporte humano por WhatsApp e o agente vem logo depois **(rec.)**
→ Muda: o que trava a data de 10/01/2027.

## Bloco 6 — Abertura do CNPJ (2 min)

**P20. Teste do pagamento antes de cobrar clientes?**
a) só no sandbox do gateway **(rec.)** · b) sandbox + uma cobrança real pequena no seu CPF, estornada depois
→ Muda: "b" testa nota e estorno de verdade, mas mexe no seu CPF e já gera imposto.

**P21. Cidade e estado da sede, e se é endereço residencial?**
(resposta livre: cidade/UF; residencial sim ou não)
→ Muda: o ISS (alíquota municipal) e se a prefeitura aceita sede em casa. Alternativa: endereço fiscal.

**P22. Nome da empresa?**
a) "NoctusAI Tecnologia Ltda." **(rec.)** · b) "Noctus Tecnologia Ltda." · c) outro
→ Muda: o registro na Junta e a busca de marca.

**P23. Capital social?**
a) R$ 1.000 · b) R$ 10.000 **(rec.)** · c) outro valor
→ Muda: credibilidade com cliente e banco; é dinheiro que você declara colocar na empresa.

**P24. Desde quando "Noctus/NoctusAI" é usado em público?**
(resposta livre: mês e ano, e onde — site, Instagram, contrato)
→ Muda: a prova de uso anterior no pedido de marca no INPI.

**P25. Vender online para pessoa física (corretor)?**
a) sim, com arrependimento em 7 dias nos termos **(rec., se P2 = a)** · b) não, só CNPJ
→ Muda: termos de uso, reembolso e o cadastro.

## Bloco 7 — Pró-labore e treinamento (1 min)

**P26. Pró-labore (com o contador):**
a) mínimo para manter o Fator R (28% da receita) desde o 1º mês **(rec.)** · b) valor fixo que você define
→ Muda: o imposto: com Fator R, 6% (Anexo III); sem, 15,5% (Anexo V). Exemplo: R$ 10 mil de receita ⇒ pró-labore R$ 2.800, DAS R$ 600 contra R$ 1.550. Diga também o mês de início.

**P27. Treinamento será vendido separado?**
a) não, faz parte da implantação **(rec.)** · b) sim, como serviço à parte
→ Muda: "b" pede CNAE de treinamento (8599-6/04) e classe 41 no INPI.

---

**Se não der tempo de tudo:** as que travam a codificação são P1, P4, P6, P7, P9, P10, P13. As que travam a abertura do CNPJ são P21, P22, P23, P26.

## Bloco extra: IA inclusa × IA cobrada à parte (ideia do owner, 11/12/2026)

**P28. Como vender a IA: os dois modelos lado a lado na página de preços?**
- **A. Plano com créditos:** assinatura (ex.: SW R$ 990) e IA paga pelo uso, com margem de 50%, mais recarga.
- **B. Plano "IA inclusa":** assinatura mais cara (ex.: SW R$ 1.190) e IA sem cobrança à parte, até um limite de uso justo. O limite é invisível para quase todos; acima dele, a Noctus avisa e conversa.
- **C. Só créditos, sem assinatura:** o owner já descartou.
- **Recomendação:** oferecer A e B **lado a lado** como dois planos, e não como teste A/B escondido. Com poucos clientes um teste A/B não tem significância, e o que o cliente escolhe já é o dado.
- **O que a conta diz:** no uso de hoje da One, a IA custa para a Noctus cerca de R$ 15/mês. Os R$ 200 a mais do plano B cobrem cerca de 13 vezes esse uso.
  - **Riscos:**
    - o uso pesado no Assistant, onde a IA chega a 23% do plano;
    - modelos caros (o Opus custa 2,5 vezes o Sonnet).
  - **Proteção:**
    - um limite de uso justo por plano;
    - o modelo padrão escolhido pela Noctus (só chave da plataforma).
- **O que medir:**
  - a escolha entre A e B;
  - a conversão do visitante em assinante;
  - o custo de IA por cliente;
  - a margem líquida por plano;
  - quantos clientes do plano B passam do limite.
  Revisão no dia 60.
- **O que muda no código:** o plano B é a franquia mensal (E-07) com um valor alto, não um sistema novo. A carteira continua registrando o custo real, e o painel mostra a margem do plano B também.
