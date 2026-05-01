"""
tests/test_services.py — Testes unitários para os clientes HTTP e parser climático.

Cobre: fetch_viacep, fetch_coordinates, parse_weather_response, fetch_weather.
"""

import pytest
import requests
from unittest.mock import patch, MagicMock

from weather import (
    fetch_viacep,
    fetch_coordinates,
    parse_weather_response,
    fetch_weather,
    CepNotFoundError,
    ServiceUnavailableError,
    WeatherDataError,
)


# ---------------------------------------------------------------------------
# fetch_viacep
# ---------------------------------------------------------------------------

class TestFetchViacep:
    def _mock_response(self, json_data):
        mock = MagicMock()
        mock.json.return_value = json_data
        return mock

    def test_valid_response_returns_localidade_and_uf(self):
        mock_resp = self._mock_response({
            "cep": "01310-100",
            "localidade": "São Paulo",
            "uf": "SP",
            "logradouro": "Avenida Paulista",
        })
        with patch("requests.get", return_value=mock_resp):
            result = fetch_viacep("01310100")
        assert result["localidade"] == "São Paulo"
        assert result["uf"] == "SP"

    def test_erro_true_raises_cep_not_found(self):
        mock_resp = self._mock_response({"erro": True})
        with patch("requests.get", return_value=mock_resp):
            with pytest.raises(CepNotFoundError):
                fetch_viacep("00000000")

    def test_timeout_raises_service_unavailable(self):
        with patch("requests.get", side_effect=requests.Timeout):
            with pytest.raises(ServiceUnavailableError) as exc_info:
                fetch_viacep("01310100")
        assert "CEP" in str(exc_info.value)

    def test_connection_error_raises_service_unavailable(self):
        with patch("requests.get", side_effect=requests.ConnectionError):
            with pytest.raises(ServiceUnavailableError) as exc_info:
                fetch_viacep("01310100")
        assert "CEP" in str(exc_info.value)


# ---------------------------------------------------------------------------
# fetch_coordinates
# ---------------------------------------------------------------------------

class TestFetchCoordinates:
    def _mock_response(self, json_data):
        mock = MagicMock()
        mock.json.return_value = json_data
        return mock

    def test_valid_response_returns_float_tuple(self):
        mock_resp = self._mock_response([
            {"lat": "-23.5614", "lon": "-46.6558", "display_name": "Avenida Paulista"}
        ])
        with patch("requests.get", return_value=mock_resp):
            lat, lon = fetch_coordinates("01310100")
        assert isinstance(lat, float)
        assert isinstance(lon, float)
        assert lat == pytest.approx(-23.5614)
        assert lon == pytest.approx(-46.6558)

    def test_empty_list_raises_cep_not_found(self):
        mock_resp = self._mock_response([])
        with patch("requests.get", return_value=mock_resp):
            with pytest.raises(CepNotFoundError):
                fetch_coordinates("00000000")

    def test_timeout_raises_service_unavailable(self):
        with patch("requests.get", side_effect=requests.Timeout):
            with pytest.raises(ServiceUnavailableError) as exc_info:
                fetch_coordinates("01310100")
        assert "CEP" in str(exc_info.value)

    def test_connection_error_raises_service_unavailable(self):
        with patch("requests.get", side_effect=requests.ConnectionError):
            with pytest.raises(ServiceUnavailableError):
                fetch_coordinates("01310100")


# ---------------------------------------------------------------------------
# parse_weather_response
# ---------------------------------------------------------------------------

class TestParseWeatherResponse:
    def test_valid_precipitation_probability_extracted(self):
        response = {
            "current": {
                "time": "2025-06-15T14:00",
                "temperature_2m": 28.1,
                "precipitation_probability": 20,
            }
        }
        result = parse_weather_response(response)
        assert result["temperature"] == 28.1
        assert result["precipitation_probability"] == 20

    def test_none_precipitation_uses_hourly_fallback(self):
        response = {
            "current": {
                "time": "2025-06-15T02:00",
                "temperature_2m": 22.5,
                "precipitation_probability": None,
            },
            "hourly": {
                "time": [
                    "2025-06-15T00:00",
                    "2025-06-15T01:00",
                    "2025-06-15T02:00",
                    "2025-06-15T03:00",
                ],
                "precipitation_probability": [5, 10, 35, 40],
            },
        }
        result = parse_weather_response(response)
        assert result["temperature"] == 22.5
        assert result["precipitation_probability"] == 35

    def test_missing_temperature_raises_weather_data_error(self):
        response = {
            "current": {
                "time": "2025-06-15T14:00",
                "temperature_2m": None,
                "precipitation_probability": 20,
            }
        }
        with pytest.raises(WeatherDataError):
            parse_weather_response(response)

    def test_missing_both_fields_raises_weather_data_error(self):
        response = {
            "current": {
                "time": "2025-06-15T14:00",
                "temperature_2m": None,
                "precipitation_probability": None,
            }
        }
        with pytest.raises(WeatherDataError):
            parse_weather_response(response)

    def test_none_precipitation_no_hourly_fallback_raises_error(self):
        response = {
            "current": {
                "time": "2025-06-15T14:00",
                "temperature_2m": 25.0,
                "precipitation_probability": None,
            },
            "hourly": {
                "time": [],
                "precipitation_probability": [],
            },
        }
        with pytest.raises(WeatherDataError):
            parse_weather_response(response)


# ---------------------------------------------------------------------------
# fetch_weather
# ---------------------------------------------------------------------------

class TestFetchWeather:
    def _mock_response(self, json_data):
        mock = MagicMock()
        mock.json.return_value = json_data
        return mock

    def test_valid_response_returns_correct_dict(self):
        mock_resp = self._mock_response({
            "current": {
                "time": "2025-06-15T14:00",
                "temperature_2m": 28.1,
                "precipitation_probability": 20,
            },
            "hourly": {
                "time": ["2025-06-15T14:00"],
                "precipitation_probability": [20],
            },
        })
        with patch("requests.get", return_value=mock_resp):
            result = fetch_weather(-23.5614, -46.6558)
        assert result["temperature"] == 28.1
        assert result["precipitation_probability"] == 20

    def test_timeout_raises_service_unavailable(self):
        with patch("requests.get", side_effect=requests.Timeout):
            with pytest.raises(ServiceUnavailableError) as exc_info:
                fetch_weather(-23.5614, -46.6558)
        assert "clima" in str(exc_info.value)

    def test_connection_error_raises_service_unavailable(self):
        with patch("requests.get", side_effect=requests.ConnectionError):
            with pytest.raises(ServiceUnavailableError) as exc_info:
                fetch_weather(-23.5614, -46.6558)
        assert "clima" in str(exc_info.value)
