import os
from decimal import Decimal


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")
    CONTRATO_TOTAL = Decimal("2000.00")
    MAX_PARCELAS_CONTRATO = 5
    MESES_ORCAMENTO = 12

    TIPOS_VALIDOS = {"apartamento", "casa", "estudio"}

    ALUGUEL_BASE = {
        "apartamento": Decimal("700.00"),
        "casa": Decimal("900.00"),
        "estudio": Decimal("1200.00"),
    }

    ACRESCIMO_QUARTO_EXTRA = {
        "apartamento": Decimal("200.00"),
        "casa": Decimal("250.00"),
    }

    GARAGEM_CASA_APARTAMENTO = Decimal("300.00")
    ESTUDIO_DUAS_VAGAS = Decimal("250.00")
    ESTUDIO_VAGA_EXTRA = Decimal("60.00")
    DESCONTO_AP_SEM_CRIANCAS = Decimal("0.05")
