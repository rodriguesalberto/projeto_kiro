"""
Testes para a função format_output em weather.py.

Inclui testes baseados em exemplos e testes de propriedade (Hypothesis).
"""

import re
from datetime import datetime

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from weather import format_output


# ---------------------------------------------------------------------------
# Testes baseados em exemplos
# ---------------------------------------------------------------------------

SAMPLE_DT = datetime(2025, 6, 15, 14, 30)


def test_output_contains_cep_with_hyphen():
    """Saída contém o CEP formatado com hífen."""
    output = format_output("01310100", "São Paulo", "SP", 28.0, 20, SAMPLE_DT)
    assert "01310-100" in output


def test_output_contains_cidade():
    """Saída contém o nome da cidade."""
    output = format_output("01310100", "São Paulo", "SP", 28.0, 20, SAMPLE_DT)
    assert "São Paulo" in output


def test_output_contains_estado():
    """Saída contém a sigla do estado."""
    output = format_output("01310100", "São Paulo", "SP", 28.0, 20, SAMPLE_DT)
    assert "SP" in output


def test_output_contains_datetime_format():
    """Saída contém data/hora no formato DD/MM/AAAA HH:MM."""
    output = format_output("01310100", "São Paulo", "SP", 28.0, 20, SAMPLE_DT)
    assert "15/06/2025 14:30" in output


def test_output_contains_temperatura_with_celsius():
    """Saída contém temperatura com símbolo °C."""
    output = format_output("01310100", "São Paulo", "SP", 28.0, 20, SAMPLE_DT)
    assert "28°C" in output


def test_output_contains_precipitacao_with_percent():
    """Saída contém probabilidade de chuva com %."""
    output = format_output("01310100", "São Paulo", "SP", 28.0, 20, SAMPLE_DT)
    assert "20%" in output


def test_output_full_format():
    """Saída completa corresponde ao formato esperado."""
    output = format_output("01310100", "São Paulo", "SP", 28.0, 20, SAMPLE_DT)
    expected = (
        "CEP:         01310-100\n"
        "Localidade:  São Paulo - SP\n"
        "Data/Hora:   15/06/2025 14:30\n"
        "Temperatura: 28°C\n"
        "Chuva:       20%"
    )
    assert output == expected


def test_output_temperatura_rounded():
    """Temperatura é arredondada para inteiro."""
    output = format_output("01310100", "São Paulo", "SP", 28.6, 20, SAMPLE_DT)
    assert "29°C" in output


def test_output_cep_with_hyphen_input():
    """CEP com hífen na entrada é normalizado corretamente na saída."""
    # validate_cep normaliza para 8 dígitos antes de chamar format_output
    output = format_output("01310100", "Campinas", "SP", 25.0, 10, SAMPLE_DT)
    assert "01310-100" in output


# ---------------------------------------------------------------------------
# Testes de propriedade (Hypothesis)
# ---------------------------------------------------------------------------

# Estratégias reutilizáveis
cep_strategy = st.from_regex(r"\d{8}", fullmatch=True)
cidade_strategy = st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=("Cs",)))
estado_strategy = st.from_regex(r"[A-Z]{2}", fullmatch=True)
temperatura_strategy = st.floats(min_value=-50, max_value=60, allow_nan=False, allow_infinity=False)
precipitacao_strategy = st.integers(min_value=0, max_value=100)
dt_strategy = st.datetimes(min_value=datetime(1900, 1, 1), max_value=datetime(2100, 12, 31))


@settings(max_examples=100)
@given(
    cep=cep_strategy,
    cidade=cidade_strategy,
    estado=estado_strategy,
    temperatura=temperatura_strategy,
    precipitacao=precipitacao_strategy,
    dt=dt_strategy,
)
def test_output_contains_all_fields(cep, cidade, estado, temperatura, precipitacao, dt):
    """
    Propriedade 6: A saída formatada sempre contém todos os campos obrigatórios.

    **Valida: Requisito 5.1**
    """
    output = format_output(cep, cidade, estado, temperatura, precipitacao, dt)

    # CEP formatado com hífen
    cep_formatado = f"{cep[:5]}-{cep[5:]}"
    assert cep_formatado in output, f"CEP formatado '{cep_formatado}' não encontrado na saída"

    # Cidade e estado
    assert cidade in output, f"Cidade '{cidade}' não encontrada na saída"
    assert estado in output, f"Estado '{estado}' não encontrado na saída"

    # Data/hora no formato DD/MM/AAAA HH:MM
    data_hora = dt.strftime("%d/%m/%Y %H:%M")
    assert data_hora in output, f"Data/hora '{data_hora}' não encontrada na saída"

    # Temperatura com °C
    temperatura_int = int(round(temperatura))
    assert f"{temperatura_int}°C" in output, f"Temperatura '{temperatura_int}°C' não encontrada na saída"

    # Precipitação com %
    assert f"{precipitacao}%" in output, f"Precipitação '{precipitacao}%' não encontrada na saída"


@settings(max_examples=100)
@given(
    cep=cep_strategy,
    cidade=cidade_strategy,
    estado=estado_strategy,
    temperatura=temperatura_strategy,
    precipitacao=precipitacao_strategy,
    dt=dt_strategy,
)
def test_format_output_is_deterministic(cep, cidade, estado, temperatura, precipitacao, dt):
    """
    Propriedade 7: A formatação é determinística.

    Duas chamadas com os mesmos argumentos produzem a mesma string.

    **Valida: Requisito 6.3**
    """
    output1 = format_output(cep, cidade, estado, temperatura, precipitacao, dt)
    output2 = format_output(cep, cidade, estado, temperatura, precipitacao, dt)
    assert output1 == output2, "format_output não é determinístico para os mesmos argumentos"
