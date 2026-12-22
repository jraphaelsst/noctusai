"""The consent text a patient reads and accepts before her first use.

PENDING Mônica's approval (owner decision 2026-12-22: Mônica now, a lawyer later). Any edit to the text asks every
patient again: the acceptance is stored with the sha256 of what she read. Bump `version` with it.
"""
from noctusai_lib.domain.client_portal import Terms

TERMS = Terms(
    version="2026-12-22",
    title="Antes de começar",
    body_md="""O **Entre Sessões** é um espaço da Nós no Limiar para você acompanhar suas sessões e, se quiser, escrever entre elas.

**Quem lê o que você escreve**

- Um rascunho é só seu. Mônica não vê.
- Quando você conclui uma anotação, Mônica Tangerino, sua psicanalista, pode ler.
- Se você editar uma anotação concluída, Mônica lê o texto atual e vê que houve uma edição.
- Se você apagar uma anotação, o texto é removido. Mônica vê apenas que uma anotação foi apagada e a data.

**O que guardamos**

- Seus dados de cadastro, suas sessões e os valores delas.
- As anotações que você escreve. São dados sensíveis, tratados com o seu consentimento e usados só no seu atendimento.
- Nenhuma inteligência artificial lê as suas anotações.

**Seus direitos**

- Você pode editar e apagar suas anotações quando quiser.
- Você pode pedir uma cópia dos seus dados, a correção ou a exclusão deles, ou retirar este consentimento. Fale com Mônica.

**Isto não é um atendimento de urgência**

Mônica não acompanha as anotações em tempo real. Se você estiver em perigo ou precisar de ajuda imediata, ligue 192
(SAMU) ou 188 (CVV, 24 horas).

Ao aceitar, você confirma que leu e concorda com o uso dos seus dados como descrito aqui.""",
)

__all__ = ["TERMS"]
