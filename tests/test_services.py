from decimal import Decimal

import pytest

from app.services import OrcamentoErro, calcular_orcamento, moeda


def test_apartamento_1_quarto_sem_criancas_tem_desconto():
    resultado = calcular_orcamento({
        "tipo": "apartamento",
        "quartos": "1",
        "garagem": "nao",
        "possui_criancas": "nao",
        "vagas_estudio": "0",
        "parcelas_contrato": "5",
    })
    assert resultado["aluguel"]["aluguel_mensal"] == Decimal("665.00")
    assert resultado["contrato"]["valor_parcela_contrato"] == Decimal("400.00")


def test_apartamento_2_quartos_com_garagem_sem_criancas():
    resultado = calcular_orcamento({
        "tipo": "apartamento",
        "quartos": "2",
        "garagem": "sim",
        "possui_criancas": "nao",
        "vagas_estudio": "0",
        "parcelas_contrato": "4",
    })
    # 700 + 200 + 300 = 1200; desconto 5% = 60; total = 1140
    assert resultado["aluguel"]["aluguel_mensal"] == Decimal("1140.00")
    assert resultado["contrato"]["valor_parcela_contrato"] == Decimal("500.00")


def test_casa_2_quartos_com_garagem():
    resultado = calcular_orcamento({
        "tipo": "casa",
        "quartos": "2",
        "garagem": "sim",
        "possui_criancas": "sim",
        "vagas_estudio": "0",
        "parcelas_contrato": "2",
    })
    assert resultado["aluguel"]["aluguel_mensal"] == Decimal("1450.00")
    assert resultado["contrato"]["valor_parcela_contrato"] == Decimal("1000.00")


def test_estudio_com_duas_vagas():
    resultado = calcular_orcamento({
        "tipo": "estudio",
        "quartos": "1",
        "garagem": "nao",
        "possui_criancas": "sim",
        "vagas_estudio": "2",
        "parcelas_contrato": "5",
    })
    assert resultado["aluguel"]["aluguel_mensal"] == Decimal("1450.00")


def test_estudio_com_quatro_vagas():
    resultado = calcular_orcamento({
        "tipo": "estudio",
        "quartos": "1",
        "garagem": "nao",
        "possui_criancas": "sim",
        "vagas_estudio": "4",
        "parcelas_contrato": "5",
    })
    # 1200 + 250 + 2*60 = 1570
    assert resultado["aluguel"]["aluguel_mensal"] == Decimal("1570.00")


def test_parcela_zero_nao_quebra_divisao_por_zero():
    with pytest.raises(OrcamentoErro, match="Não use zero"):
        calcular_orcamento({
            "tipo": "casa",
            "quartos": "1",
            "garagem": "nao",
            "possui_criancas": "sim",
            "vagas_estudio": "0",
            "parcelas_contrato": "0",
        })


def test_tipo_invalido_nao_vira_estudio():
    with pytest.raises(OrcamentoErro, match="Tipo de imóvel inválido"):
        calcular_orcamento({
            "tipo": "hacker",
            "quartos": "1",
            "garagem": "nao",
            "possui_criancas": "sim",
            "vagas_estudio": "0",
            "parcelas_contrato": "1",
        })


def test_quartos_3_invalido():
    with pytest.raises(OrcamentoErro, match="1 ou 2 quartos"):
        calcular_orcamento({
            "tipo": "casa",
            "quartos": "3",
            "garagem": "nao",
            "possui_criancas": "sim",
            "vagas_estudio": "0",
            "parcelas_contrato": "1",
        })


def test_moeda_formata_brasil():
    assert moeda(Decimal("1234.50")) == "R$ 1.234,50"
