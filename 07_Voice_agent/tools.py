"""Tools the model can call. To add one: write the function, describe it in TOOLS, register it in available_tools."""
import requests


def weather_tool(city: str):
  try:
    url = f"https://wttr.in/{city.lower()}?format=%C+%t"
    res = requests.get(url, timeout=10)
    if res.status_code == 200:
      return f"The weather in {city} is {res.text}"
    return "Something went wrong"
  except requests.RequestException:
    return "Could not reach the weather service"


# what the model reads to decide when and how to call each tool
TOOLS = [{
  "type": "function",
  "function": {
    "name": "weather_tool",
    "description": "Get the current weather for a city",
    "parameters": {
      "type": "object",
      "properties": {
        "city": {"type": "string", "description": "City name, for example Bangalore"}
      },
      "required": ["city"],
    },
  },
}]

# tool name -> real Python function
available_tools = {"weather_tool": weather_tool}
