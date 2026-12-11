"""``permutas.qualificacao`` -- the registry of asking permuta owners what they accept (migration 416).

Operator-agnostic (a person today, the Julia agent later): every row says `operador_tipo` + `operador_nome`. Writes are single-transaction SQL
functions (state + intent-named events); the one "may we contact this owner?" answer is `service.pode_contatar_proprietario`.
"""
