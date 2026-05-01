"""
Testes para validate_cep() em weather.py.

Inclui testes baseados em exemplos e testes de propriedade com Hypothesis.
"""

import re
import pytest
from hypothesis import given, settings
import hypothesis.strategies as st

from weather import validate_cep


# ---------------------------------------------------------------------------
# Testes baseados em exemplos
# ---------------------------------------------------------------------------

def test_cep_sem_hifen_valido():
    """CEP com 8 dígitos sem hífen deve ser aceito e retornado sem alteração."""
    assert validate_cep("01310100") == "01310100"


def test_cep_com_hifen_valido():
    """CEP no formato NNNNN-NNN deve ser aceito e normalizado (hífen removido)."""
    assert validate_cep("01310-100") == "01310100"


def test_cep_com_letras_invalido():
    """CEP contendo letras deve lançar ValueError."""
    with pytest.raises(ValueError):
        validate_cep("0131010A")


def test_cep_com_7_digitos_invalido():
    """CEP com apenas 7 dígitos deve lançar ValueError."""
    with pytest.raises(ValueError):
        validate_cep("0131010")


def test_cep_com_9_digitos_invalido():
    """CEP com 9 dígitos deve lançar ValueError."""
    with pytest.raises(ValueError):
        validate_cep("013101000")


def test_cep_string_vazia_invalida():
    """String vazia deve lançar ValueError."""
    with pytest.raises(ValueError):
        validate_cep("")


def test_mensagem_de_erro():
    """A mensagem de erro deve ser exatamente a especificada."""
    with pytest.raises(ValueError, match=r"Erro: CEP inválido\. Informe 8 dígitos numéricos \(ex: 01310-100\)\."):
        validate_cep("abc")


# ---------------------------------------------------------------------------
# Testes de propriedade (Hypothesis)
# ---------------------------------------------------------------------------

# Propriedade 2: CEPs válidos são sempre aceitos pela validação
# Valida: Requisito 2.1
@given(
    st.from_regex(r'\d{5}-\d{3}', fullmatch=True)
    | st.from_regex(r'\d{8}', fullmatch=True)
)
@settings(max_examples=200)
def test_valid_cep_always_accepted(cep):
    """**Validates: Requirements 2.1**

    Para qualquer CEP válido (8 dígitos com ou sem hífen),
    validate_cep() deve retornar a string normalizada sem lançar exceção.
    """
    result = validate_cep(cep)
    assert re.fullmatch(r'\d{8}', result), (
        f"Resultado '{result}' não é uma string de 8 dígitos"
    )


# Propriedade 3: Entradas inválidas são sempre rejeitadas pela validação
# Valida: Requisito 2.2
@given(
    st.text().filter(lambda s: not re.fullmatch(r'\d{5}-\d{3}|\d{8}', s))
)
@settings(max_examples=200)
def test_invalid_cep_always_rejected(cep):
    """**Validates: Requirements 2.2**

    Para qualquer string que não corresponda ao padrão de CEP válido,
    validate_cep() deve lançar ValueError.
    """
    with pytest.raises(ValueError):
        validate_cep(cep)
