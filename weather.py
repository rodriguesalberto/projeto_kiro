"""
weather.py — Script de linha de comando para consulta de clima por CEP brasileiro.

Uso: python weather.py <CEP>
"""

import sys
import re
import argparse
from datetime import datetime

import requests


# ---------------------------------------------------------------------------
# Exceções customizadas
# ---------------------------------------------------------------------------

class CepNotFoundError(Exception):
    """CEP não encontrado na API_CEP."""


class ServiceUnavailableError(Exception):
    """Serviço externo inacessível (rede, timeout)."""


class WeatherDataError(Exception):
    """Dados climáticos ausentes ou malformados."""


# ---------------------------------------------------------------------------
# Funções (stubs — serão implementadas nas tarefas seguintes)
# ---------------------------------------------------------------------------

def validate_cep(cep: str) -> str:
    """Valida e normaliza o CEP informado.

    Retorna a string normalizada com 8 dígitos sem hífen.
    Lança ValueError se o formato for inválido.
    """
    cep_normalizado = cep.replace("-", "", 1)
    if not re.fullmatch(r'\d{8}', cep_normalizado):
        raise ValueError(
            "Erro: CEP inválido. Informe 8 dígitos numéricos (ex: 01310-100)."
        )
    return cep_normalizado


def parse_args():
    """Analisa os argumentos de linha de comando.

    Retorna o namespace do argparse com o atributo `cep`.
    """
    # Verificar número de argumentos antes de usar argparse,
    # para ter controle total sobre as mensagens de erro.
    positional_args = [a for a in sys.argv[1:] if not a.startswith("-")]

    if len(sys.argv) < 2 or (len(positional_args) == 0):
        print("Uso: weather <CEP>", file=sys.stderr)
        sys.exit(1)

    if len(positional_args) > 1:
        print("Erro: apenas um CEP deve ser informado.", file=sys.stderr)
        sys.exit(1)

    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("cep")
    return parser.parse_args()


def fetch_viacep(cep: str) -> dict:
    """Consulta a ViaCEP e retorna dados de endereço.

    Retorna dicionário com campos `localidade` e `uf`.
    Lança CepNotFoundError se o CEP não existir.
    Lança ServiceUnavailableError em caso de falha de rede.
    """
    try:
        response = requests.get(
            f"https://viacep.com.br/ws/{cep}/json/",
            timeout=10,
        )
        data = response.json()
    except (requests.Timeout, requests.ConnectionError):
        raise ServiceUnavailableError(
            "Erro: não foi possível conectar ao serviço de CEP. Verifique sua conexão."
        )

    if data.get("erro"):
        raise CepNotFoundError()

    return {"localidade": data["localidade"], "uf": data["uf"]}


def fetch_coordinates(cep: str) -> tuple:
    """Consulta o Nominatim para obter coordenadas geográficas do CEP.

    Retorna tupla (latitude, longitude) como floats.
    Lança CepNotFoundError se o CEP não for encontrado.
    Lança ServiceUnavailableError em caso de falha de rede.
    """
    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "postalcode": cep,
                "countrycodes": "br",
                "format": "json",
                "limit": 1,
            },
            headers={"User-Agent": "weather-cep-script/1.0"},
            timeout=10,
        )
        data = response.json()
    except (requests.Timeout, requests.ConnectionError):
        raise ServiceUnavailableError(
            "Erro: não foi possível conectar ao serviço de CEP. Verifique sua conexão."
        )

    if not data:
        raise CepNotFoundError()

    return (float(data[0]["lat"]), float(data[0]["lon"]))


def parse_weather_response(response: dict) -> dict:
    """Extrai temperatura e probabilidade de precipitação da resposta da Open-Meteo.

    Retorna dicionário com chaves `temperature` e `precipitation_probability`.
    Lança WeatherDataError se os campos estiverem ausentes ou nulos após fallback.
    """
    current = response.get("current", {})
    temperatura = current.get("temperature_2m")
    precipitacao = current.get("precipitation_probability")

    # Fallback horário quando precipitation_probability é None no bloco current
    if precipitacao is None:
        hourly = response.get("hourly", {})
        hourly_times = hourly.get("time", [])
        hourly_precip = hourly.get("precipitation_probability", [])
        current_time = current.get("time")
        if current_time and current_time in hourly_times:
            idx = hourly_times.index(current_time)
            precipitacao = hourly_precip[idx] if idx < len(hourly_precip) else None
        elif hourly_precip:
            # Use the first available hourly value as best-effort fallback
            precipitacao = hourly_precip[0]

    if temperatura is None or precipitacao is None:
        raise WeatherDataError()

    return {"temperature": temperatura, "precipitation_probability": precipitacao}


def fetch_weather(lat: float, lon: float) -> dict:
    """Consulta a Open-Meteo e retorna dados climáticos atuais.

    Retorna dicionário com campos `temperature` e `precipitation_probability`.
    Lança ServiceUnavailableError em caso de falha de rede.
    Lança WeatherDataError se os dados estiverem ausentes ou malformados.
    """
    try:
        response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,precipitation_probability",
                "hourly": "precipitation_probability",
                "forecast_days": 1,
                "timezone": "auto",
            },
            timeout=10,
        )
    except (requests.Timeout, requests.ConnectionError):
        raise ServiceUnavailableError(
            "Erro: não foi possível conectar ao serviço de clima. Verifique sua conexão."
        )

    return parse_weather_response(response.json())


def format_output(
    cep: str,
    cidade: str,
    estado: str,
    temperatura: float,
    precipitacao: int,
    dt: datetime,
) -> str:
    """Formata os dados para exibição no terminal.

    Retorna string formatada multi-linha com os seis campos obrigatórios.
    """
    cep_formatado = f"{cep[:5]}-{cep[5:]}"
    data_hora = dt.strftime("%d/%m/%Y %H:%M")
    temperatura_int = int(round(temperatura))
    return (
        f"CEP:         {cep_formatado}\n"
        f"Localidade:  {cidade} - {estado}\n"
        f"Data/Hora:   {data_hora}\n"
        f"Temperatura: {temperatura_int}°C\n"
        f"Chuva:       {precipitacao}%"
    )


def print_result(output: str) -> None:
    """Exibe a string formatada no stdout."""
    print(output)


def main() -> None:
    """Ponto de entrada. Orquestra o pipeline e gerencia códigos de saída."""
    try:
        args = parse_args()
        cep = validate_cep(args.cep)
        dados_cep = fetch_viacep(cep)
        lat, lon = fetch_coordinates(cep)
        dados_clima = fetch_weather(lat, lon)
        dt = datetime.now()
        output = format_output(
            cep=cep,
            cidade=dados_cep["localidade"],
            estado=dados_cep["uf"],
            temperatura=dados_clima["temperature"],
            precipitacao=dados_clima["precipitation_probability"],
            dt=dt,
        )
        print_result(output)
        sys.exit(0)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)
    except CepNotFoundError:
        print("Erro: CEP não encontrado.", file=sys.stderr)
        sys.exit(1)
    except ServiceUnavailableError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)
    except WeatherDataError:
        print("Erro: dados climáticos indisponíveis para esta localização.", file=sys.stderr)
        sys.exit(1)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    main()
