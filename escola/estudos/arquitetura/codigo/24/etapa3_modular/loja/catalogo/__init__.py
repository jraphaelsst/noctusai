"""Módulo catálogo. Interface pública: o que está em __all__. Dona da tabela catalogo_produtos."""
from ._interno import preparar, produto

__all__ = ["preparar", "produto"]
