"""Processos de venda -- the assistant BFF to social-wiring (contract rev5, `processos-venda-CONTRACT.md`).

The browser talks ONLY to ``/api/processos/*`` (this product, user JWT). The BFF owns hop 1 (the platform ``noc_`` token,
scope ``processos:*``) and hop 2 (a <=60 s Ed25519 user assertion bound to ONE request); SW's credentials never reach the
browser and the BFF never asserts a role (SW resolves role + participation itself).
"""
