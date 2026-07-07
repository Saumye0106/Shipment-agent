import os


CLAUDE_KEY = os.getenv("CLAUDE_KEY")
OPENAI_KEY = os.getenv("OPENAI_KEY")
WEATHER_KEY = os.getenv("WEATHER_KEY") or os.getenv("OPENWEATHERMAP_KEY")
FREIGHTOS_KEY = os.getenv("FREIGHTOS_KEY")
FLEXPORT_KEY = os.getenv("FLEXPORT_KEY")
MARINETRAFFIC_KEY = os.getenv("MARINETRAFFIC_KEY")
PRICING_PROVIDER = os.getenv("PRICING_PROVIDER", "mock").lower()

FREIGHTOS_URL = "https://ship.freightos.com/api/"
FREIGHTOS_QUOTES_URL = f"{FREIGHTOS_URL}v1/quotes"

FLEXPORT_URL = "https://api.flexport.com/"
FLEXPORT_QUOTES_URL = f"{FLEXPORT_URL.rstrip('/')}/quotes"

OPENWEATHER_URL = "https://api.openweathermap.org/data/2.5"
OPENWEATHER_CURRENT_URL = f"{OPENWEATHER_URL}/weather"
OPENWEATHER_FORECAST_URL = f"{OPENWEATHER_URL}/forecast"

MARINETRAFFIC_URL = "https://services.marinetraffic.com/api/"