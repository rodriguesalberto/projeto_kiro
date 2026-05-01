"""
Testes de integração para o pipeline completo de weather.py.

Todas as chamadas HTTP são mockadas para isolar o comportamento do pipeline.
"""

import sys
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from weather import (
    CepNotFoundError,
    ServiceUnavailableError,
    WeatherDataError,
    fetch_viacep,
    fetch_coordinates,
    fetch_weather,
    format_output,
    validate_cep,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_viacep_response(localidade="São Paulo", uf="SP", erro=False):
    """Cria um mock de resposta da ViaCEP."""
    mock = MagicMock()
    if erro:
        mock.json.return_value = {"erro": True}
    else:
        mock.json.return_value = {
            "cep": "01310-100",
            "localidade": localidade,
            "uf": uf,
            "logradouro": "Avenida Paulista",
        }
    return mock


def make_nominatim_response(lat="-23.5614", lon="-46.6558"):
    """Cria um mock de resposta do Nominatim."""
    mock = MagicMock()
    mock.json.return_value = [{"lat": lat, "lon": lon, "display_name": "Avenida Paulista"}]
    return mock


def make_openmeteo_response(temperature=28.0, precipitation=20):
    """Cria um mock de resposta da Open-Meteo."""
    mock = MagicMock()
    mock.json.return_value = {
        "current": {
            "time": "2025-06-15T14:00",
            "temperature_2m": temperature,
            "precipitation_probability": precipitation,
        },
        "hourly": {
            "time": ["2025-06-15T14:00"],
            "precipitation_probability": [precipitation],
        },
    }
    return mock


# ---------------------------------------------------------------------------
# Testes de integração do pipeline completo
# ---------------------------------------------------------------------------

class TestPipelineCompleto:
    """Testes do pipeline completo com todas as APIs mockadas."""

    def test_pipeline_sucesso_retorna_saida_correta(self):
        """Pipeline completo com todas as APIs mockadas → saída contém todos os campos."""
        cep = "01310100"
        dt_fixo = datetime(2025, 6, 15, 14, 30)

        with patch("weather.requests.get") as mock_get:
            mock_get.side_effect = [
                make_viacep_response("São Paulo", "SP"),
                make_nominatim_response("-23.5614", "-46.6558"),
                make_openmeteo_response(28.0, 20),
            ]

            dados_cep = fetch_viacep(cep)
            lat, lon = fetch_coordinates(cep)
            dados_clima = fetch_weather(lat, lon)
            output = format_output(
                cep=cep,
                cidade=dados_cep["localidade"],
                estado=dados_cep["uf"],
                temperatura=dados_clima["temperature"],
                precipitacao=dados_clima["precipitation_probability"],
                dt=dt_fixo,
            )

        assert "01310-100" in output
        assert "São Paulo" in output
        assert "SP" in output
        assert "15/06/2025 14:30" in output
        assert "28°C" in output
        assert "20%" in output

    def test_pipeline_sucesso_formato_completo(self):
        """Pipeline completo produz saída no formato exato esperado."""
        cep = "01310100"
        dt_fixo = datetime(2025, 6, 15, 14, 30)

        with patch("weather.requests.get") as mock_get:
            mock_get.side_effect = [
                make_viacep_response("São Paulo", "SP"),
                make_nominatim_response("-23.5614", "-46.6558"),
                make_openmeteo_response(28.0, 20),
            ]

            dados_cep = fetch_viacep(cep)
            lat, lon = fetch_coordinates(cep)
            dados_clima = fetch_weather(lat, lon)
            output = format_output(
                cep=cep,
                cidade=dados_cep["localidade"],
                estado=dados_cep["uf"],
                temperatura=dados_clima["temperature"],
                precipitacao=dados_clima["precipitation_probability"],
                dt=dt_fixo,
            )

        expected = (
            "CEP:         01310-100\n"
            "Localidade:  São Paulo - SP\n"
            "Data/Hora:   15/06/2025 14:30\n"
            "Temperatura: 28°C\n"
            "Chuva:       20%"
        )
        assert output == expected

    def test_pipeline_cep_com_hifen(self):
        """Pipeline aceita CEP com hífen e normaliza corretamente."""
        cep_raw = "01310-100"
        cep = validate_cep(cep_raw)
        assert cep == "01310100"

        dt_fixo = datetime(2025, 6, 15, 14, 30)

        with patch("weather.requests.get") as mock_get:
            mock_get.side_effect = [
                make_viacep_response("São Paulo", "SP"),
                make_nominatim_response("-23.5614", "-46.6558"),
                make_openmeteo_response(28.0, 20),
            ]

            dados_cep = fetch_viacep(cep)
            lat, lon = fetch_coordinates(cep)
            dados_clima = fetch_weather(lat, lon)
            output = format_output(
                cep=cep,
                cidade=dados_cep["localidade"],
                estado=dados_cep["uf"],
                temperatura=dados_clima["temperature"],
                precipitacao=dados_clima["precipitation_probability"],
                dt=dt_fixo,
            )

        assert "01310-100" in output


# ---------------------------------------------------------------------------
# Testes de erros no pipeline
# ---------------------------------------------------------------------------

class TestPipelineErros:
    """Testes de cenários de erro no pipeline."""

    def test_viacep_retorna_erro_lanca_cep_not_found(self):
        """Pipeline com ViaCEP retornando {'erro': True} → CepNotFoundError lançada."""
        cep = "00000000"

        with patch("weather.requests.get") as mock_get:
            mock_get.return_value = make_viacep_response(erro=True)

            with pytest.raises(CepNotFoundError):
                fetch_viacep(cep)

    def test_cep_invalido_lanca_value_error(self):
        """Pipeline com CEP inválido → ValueError lançada."""
        with pytest.raises(ValueError, match="CEP inválido"):
            validate_cep("1234")

    def test_cep_com_letras_lanca_value_error(self):
        """CEP com letras → ValueError lançada."""
        with pytest.raises(ValueError, match="CEP inválido"):
            validate_cep("0131010A")

    def test_cep_vazio_lanca_value_error(self):
        """CEP vazio → ValueError lançada."""
        with pytest.raises(ValueError, match="CEP inválido"):
            validate_cep("")

    def test_nominatim_lista_vazia_lanca_cep_not_found(self):
        """Nominatim retornando lista vazia → CepNotFoundError lançada."""
        cep = "00000000"

        with patch("weather.requests.get") as mock_get:
            mock_nominatim = MagicMock()
            mock_nominatim.json.return_value = []
            mock_get.return_value = mock_nominatim

            with pytest.raises(CepNotFoundError):
                fetch_coordinates(cep)

    def test_openmeteo_sem_temperatura_lanca_weather_data_error(self):
        """Open-Meteo sem temperatura → WeatherDataError lançada."""
        with patch("weather.requests.get") as mock_get:
            mock_response = MagicMock()
            mock_response.json.return_value = {
                "current": {
                    "time": "2025-06-15T14:00",
                    "temperature_2m": None,
                    "precipitation_probability": 20,
                },
                "hourly": {
                    "time": [],
                    "precipitation_probability": [],
                },
            }
            mock_get.return_value = mock_response

            with pytest.raises(WeatherDataError):
                fetch_weather(-23.5614, -46.6558)

    def test_viacep_timeout_lanca_service_unavailable(self):
        """ViaCEP com timeout → ServiceUnavailableError lançada."""
        import requests as req

        with patch("weather.requests.get") as mock_get:
            mock_get.side_effect = req.Timeout()

            with pytest.raises(ServiceUnavailableError):
                fetch_viacep("01310100")
