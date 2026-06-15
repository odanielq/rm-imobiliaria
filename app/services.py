from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

from .config import Config

CENTAVOS = Decimal("0.01")


class OrcamentoErro(ValueError):
    pass


@dataclass(frozen=True)
class DadosOrcamento:
    tipo: str
    quartos: int
    garagem: bool
    vagas_estudio: int
    possui_criancas: bool
    parcelas_contrato: int


def dinheiro(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVOS, rounding=ROUND_HALF_UP)


def moeda(valor: Decimal) -> str:
    valor = dinheiro(valor)
    texto = f"R$ {valor:,.2f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _bool_form(valor: Any) -> bool:
    return str(valor).lower() in {"sim", "true", "1", "on", "yes"}


def _inteiro(valor: Any, campo: str) -> int:
    try:
        return int(valor)
    except (TypeError, ValueError):
        raise OrcamentoErro(f"O campo '{campo}' deve ser um número inteiro.")


def validar_dados(form: dict[str, Any]) -> DadosOrcamento:
    tipo = str(form.get("tipo", "")).strip().lower()
    if tipo not in Config.TIPOS_VALIDOS:
        raise OrcamentoErro("Tipo de imóvel inválido. Escolha apartamento, casa ou estudio.")

    quartos = _inteiro(form.get("quartos", 1), "quartos")
    parcelas_contrato = _inteiro(form.get("parcelas_contrato", 1), "parcelas_contrato")
    vagas_estudio = _inteiro(form.get("vagas_estudio", 0), "vagas_estudio")

    if quartos < 1:
        raise OrcamentoErro("A quantidade de quartos deve ser no mínimo 1.")
    if tipo == "estudio" and quartos != 1:
        raise OrcamentoErro("Estúdio possui valor fixo e deve ser cadastrado com 1 quarto.")
    if tipo in {"apartamento", "casa"} and quartos > 2:
        raise OrcamentoErro("Apartamentos e casas aceitam orçamento para 1 ou 2 quartos, conforme as regras do desafio.")
    if not 1 <= parcelas_contrato <= Config.MAX_PARCELAS_CONTRATO:
        raise OrcamentoErro("O contrato pode ser dividido de 1 até 5 parcelas. Não use zero.")
    if vagas_estudio < 0:
        raise OrcamentoErro("A quantidade de vagas do estúdio não pode ser negativa.")

    return DadosOrcamento(
        tipo=tipo,
        quartos=quartos,
        garagem=_bool_form(form.get("garagem", "nao")),
        vagas_estudio=vagas_estudio,
        possui_criancas=_bool_form(form.get("possui_criancas", "nao")),
        parcelas_contrato=parcelas_contrato,
    )


def calcular_acrescimo_quartos(dados: DadosOrcamento) -> Decimal:
    if dados.tipo in Config.ACRESCIMO_QUARTO_EXTRA and dados.quartos == 2:
        return Config.ACRESCIMO_QUARTO_EXTRA[dados.tipo]
    return Decimal("0.00")


def calcular_garagem(dados: DadosOrcamento) -> Decimal:
    if dados.tipo in {"apartamento", "casa"}:
        return Config.GARAGEM_CASA_APARTAMENTO if dados.garagem else Decimal("0.00")

    if dados.tipo == "estudio":
        if dados.vagas_estudio == 0:
            return Decimal("0.00")
        if dados.vagas_estudio <= 2:
            return Config.ESTUDIO_DUAS_VAGAS
        extras = dados.vagas_estudio - 2
        return Config.ESTUDIO_DUAS_VAGAS + (Config.ESTUDIO_VAGA_EXTRA * extras)

    raise OrcamentoErro("Tipo de imóvel inválido para cálculo de garagem.")


def calcular_desconto(dados: DadosOrcamento, subtotal: Decimal) -> Decimal:
    if dados.tipo == "apartamento" and not dados.possui_criancas:
        return subtotal * Config.DESCONTO_AP_SEM_CRIANCAS
    return Decimal("0.00")


def calcular_aluguel(dados: DadosOrcamento) -> dict[str, Decimal]:
    base = Config.ALUGUEL_BASE[dados.tipo]
    acrescimo_quartos = calcular_acrescimo_quartos(dados)
    acrescimo_garagem = calcular_garagem(dados)
    subtotal = base + acrescimo_quartos + acrescimo_garagem
    desconto = calcular_desconto(dados, subtotal)
    total = subtotal - desconto

    return {
        "base": dinheiro(base),
        "acrescimo_quartos": dinheiro(acrescimo_quartos),
        "acrescimo_garagem": dinheiro(acrescimo_garagem),
        "subtotal": dinheiro(subtotal),
        "desconto": dinheiro(desconto),
        "aluguel_mensal": dinheiro(total),
    }


def calcular_contrato(parcelas_contrato: int) -> dict[str, Decimal | int]:
    if not 1 <= parcelas_contrato <= Config.MAX_PARCELAS_CONTRATO:
        raise OrcamentoErro("Parcelas do contrato devem estar entre 1 e 5.")

    valor_parcela = Config.CONTRATO_TOTAL / Decimal(parcelas_contrato)
    return {
        "contrato_total": dinheiro(Config.CONTRATO_TOTAL),
        "parcelas_contrato": parcelas_contrato,
        "valor_parcela_contrato": dinheiro(valor_parcela),
    }


def gerar_detalhes(dados: DadosOrcamento, calculo: dict[str, Decimal]) -> list[str]:
    detalhes = [
        f"Tipo de imóvel: {dados.tipo.title()}",
        f"Aluguel base: {moeda(calculo['base'])}",
    ]

    if calculo["acrescimo_quartos"] > 0:
        detalhes.append(f"Acréscimo por 2 quartos: {moeda(calculo['acrescimo_quartos'])}")
    if calculo["acrescimo_garagem"] > 0:
        detalhes.append(f"Acréscimo por garagem/estacionamento: {moeda(calculo['acrescimo_garagem'])}")
    if calculo["desconto"] > 0:
        detalhes.append(f"Desconto de 5% para apartamento sem crianças: -{moeda(calculo['desconto'])}")

    detalhes.append(f"Aluguel mensal orçado: {moeda(calculo['aluguel_mensal'])}")
    return detalhes


def calcular_orcamento(form: dict[str, Any]) -> dict[str, Any]:
    dados = validar_dados(form)
    aluguel = calcular_aluguel(dados)
    contrato = calcular_contrato(dados.parcelas_contrato)
    detalhes = gerar_detalhes(dados, aluguel)

    return {
        "dados": dados,
        "aluguel": aluguel,
        "contrato": contrato,
        "detalhes": detalhes,
        "aluguel_mensal_formatado": moeda(aluguel["aluguel_mensal"]),
        "contrato_total_formatado": moeda(contrato["contrato_total"]),
        "valor_parcela_contrato_formatado": moeda(contrato["valor_parcela_contrato"]),
    }


def gerar_csv_12_parcelas(orcamento: dict[str, Any], pasta_destino: str | Path) -> Path:
    pasta = Path(pasta_destino)
    pasta.mkdir(parents=True, exist_ok=True)

    nome = f"orcamento_{datetime.now():%Y%m%d_%H%M%S}.csv"
    caminho = pasta / nome

    aluguel_mensal: Decimal = orcamento["aluguel"]["aluguel_mensal"]
    parcela_contrato: Decimal = orcamento["contrato"]["valor_parcela_contrato"]
    qtd_parcelas_contrato: int = int(orcamento["contrato"]["parcelas_contrato"])

    with caminho.open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(["Mês", "Aluguel", "Parcela do contrato", "Total do mês"])

        for mes in range(1, Config.MESES_ORCAMENTO + 1):
            contrato_mes = parcela_contrato if mes <= qtd_parcelas_contrato else Decimal("0.00")
            total_mes = aluguel_mensal + contrato_mes
            escritor.writerow([mes, moeda(aluguel_mensal), moeda(contrato_mes), moeda(total_mes)])

    return caminho
