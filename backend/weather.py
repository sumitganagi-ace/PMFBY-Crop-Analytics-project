
import requests


def get_weather(latitude, longitude):

    url = "https://api.open-meteo.com/v1/forecast"

    parameters = {
        "latitude": latitude,
        "longitude": longitude,
        "current": [
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation",
            "wind_speed_10m"
        ],
        "timezone": "auto"
    }

    try:

        response = requests.get(
            url,
            params=parameters,
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        current = data.get("current", {})

        return {
            "status": "success",
            "temperature": current.get("temperature_2m"),
            "humidity": current.get("relative_humidity_2m"),
            "rainfall": current.get("precipitation"),
            "wind_speed": current.get("wind_speed_10m"),
            "time": current.get("time")
        }

    except requests.RequestException as error:

        print("Weather API error:", error)

        return {
            "status": "error",
            "message": "Could not retrieve weather information"
        }

    except (ValueError, TypeError):

        return {
            "status": "error",
            "message": "Invalid weather data received"
        }
