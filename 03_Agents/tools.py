import requests

def weather_tool(city: str):
  url = f"https://wttr.in/{city.lower()}?format=%C+%t"
  res = requests.get(url)
  if(res.status_code == 200):
    return f"The weather in the {city} is {res.text}"
  return "Something went wrong"


