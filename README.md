# weather-cep-script

Script de linha de comando em Python que exibe a temperatura atual e a probabilidade de chuva para qualquer CEP brasileiro.

## Requisitos

- Python 3.8+
- pip

## Instalação

```bash
pip install -r requirements.txt
```

## Uso

```bash
python weather.py <CEP>
```

**Exemplos:**

```bash
python weather.py 01310-100
python weather.py 01310100
```

**Saída:**

```
CEP:         01310-100
Localidade:  São Paulo - SP
Data/Hora:   01/05/2026 14:30
Temperatura: 28°C
Chuva:       20%
```

## Argumentos

| Argumento | Descrição                          | Obrigatório |
|-----------|------------------------------------|-------------|
| `CEP`     | CEP brasileiro (com ou sem hífen)  | Sim         |

## APIs utilizadas

- **[ViaCEP](https://viacep.com.br/)** — converte CEP em cidade e estado
- **[Nominatim (OpenStreetMap)](https://nominatim.org/)** — converte CEP em coordenadas geográficas
- **[Open-Meteo](https://open-meteo.com/)** — fornece dados climáticos atuais

Todas as APIs são gratuitas e não exigem chave de autenticação.

## Testes

Instale as dependências de desenvolvimento:

```bash
pip install -r requirements-dev.txt
```

Execute os testes:

```bash
python -m pytest tests/ -v
```

## Estrutura do projeto

```
weather-cep-script/
├── weather.py              # Script principal
├── requirements.txt        # Dependências de produção
├── requirements-dev.txt    # Dependências de desenvolvimento
├── README.md
└── tests/
    ├── test_validation.py  # Testes de validação de CEP
    ├── test_services.py    # Testes dos clientes HTTP
    ├── test_formatting.py  # Testes de formatação de saída
    └── test_integration.py # Testes de integração
```
