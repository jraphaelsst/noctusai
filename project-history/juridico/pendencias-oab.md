# Pendências que exigem advogado (OAB) — NoctusAI

> Lista viva do agente jurídico interno (`legal-advisor`, escopo jurídico interno). Só acrescenta; item resolvido fica com a decisão, a data e o advogado.
> Por que existe: o agente pesquisa, rascunha e aponta riscos, mas **não é advogado** (Lei 8.906/94 arts. 1, 3 e 4). Toda decisão com efeito jurídico passa por um advogado inscrito na OAB antes de valer.
> Fonte de cada item: `KB § PATTERNS/legal/company-counsel-canon.md` (seção indicada). Sem dados pessoais nem nomes de clientes aqui: contratos e partes ficam no repositório privado.

| id | Tema | Por que exige OAB (norma) | Risco se não resolver | Prazo / gatilho | Status | Decisão · data · advogado (nome, OAB nº) |
|---|---|---|---|---|---|---|
| J-001 | Objeto social e CNAEs; exposição ao CRA (canon §2.3, §5.1) | Lei 4.769/65 arts. 2, 3, 15; jurisprudência dividida | Autuação e multa do CRA; registro obrigatório | Antes de abrir o CNPJ | aberta: posicionamento decidido | Dono, 10/12/2026: o diagnóstico é vendido como parte da implantação da plataforma, nunca como consultoria de gestão. Falta o advogado validar o texto do objeto e os CNAEs. |
| J-002 | Posição do módulo jurídico para clientes; vale um TAC pela Res. CFOAB 16/2026? (canon §5.3) | Lei 8.906/94 art. 1 II; CFOAB ago/2026 | Ação da OAB por exercício ilegal da advocacia | Antes de vender o módulo jurídico | adiada | Dono, 10/12/2026: sem serviço jurídico para clientes por ora. Fica só o que o Social Wiring já tem (contrato, certidões, documentos) e o uso interno na NoctusAI. |
| J-003 | Texto final de MSA, termos SaaS, SLA, DPA e teto de responsabilidade (canon §3) | Contrato com efeito jurídico; CC, CDC, LGPD | Cláusula nula; responsabilidade sem teto; propriedade intelectual do cliente por padrão (Lei 9.609 art. 4) | Antes do primeiro cliente pagante | aberta: cláusula de PI decidida | Dono, 10/12/2026: o contrato diz que o software, as configurações e os prompts são da NoctusAI; o cliente recebe licença de uso. Falta o advogado revisar o texto final. |
| J-004 | Preços perto de corretagem (canon §5.2) | Lei 6.530/78 arts. 3 e 6 | Exercício ilegal da corretagem | Antes de qualquer cobrança por resultado | aberta | |
| J-005 | Política e modelo de contrato PJ (canon §7) | CLT art. 3 e art. 442-B; STF Tema 1389 em aberto | Vínculo empregatício reconhecido | Antes do primeiro prestador | aberta | |
| J-006 | Instrumento de investimento e vesting (canon §2.5–2.6) | LC 182/2021; LC 123 art. 61-A | Sócio de fato; diluição mal feita | Antes do primeiro investidor ou sócio | aberta | |
| J-007 | Arbitragem ou foro, por porte de cliente (canon §3.11) | Lei 9.307/96 art. 4 §2; CPC art. 63 | Cláusula ineficaz | Junto com J-003 | aberta | |
| J-008 | Qualquer processo, protesto, notificação extrajudicial ou resposta a CRA, CRECI, OAB, CRC, ANPD ou Procon (canon §9) | Lei 8.906/94 art. 1 | Revelia, perda de prazo | Ao receber | gatilho | |
| J-009 | Dependências AGPL/GPL (canon §4.4) | Lei 9.609/98 art. 9; Lei 9.610/98; termos da licença | Obrigação de abrir código | Na varredura de licenças | aberta | |
| J-010 | Leitura de seguro E&O e cyber (canon §6.4) | Contrato de seguro (CC art. 757 e seguintes; fora do canon, conferir) | Sinistro sem cobertura | Antes do primeiro cliente pagante | aberta | |
