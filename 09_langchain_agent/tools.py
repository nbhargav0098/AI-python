def get_menu():
  return [
    {"id": "P01", "name": "Paneer roll", "price": "200 Rs"},
    {"id": "P02", "name": "Veg burger", "price": "150 Rs"},
    {"id": "P03", "name": "Margherita pizza", "price": "250 Rs"},
    {"id": "P04", "name": "Masala dosa", "price": "120 Rs"},
    {"id": "P05", "name": "Chole bhature", "price": "160 Rs"},
    {"id": "P06", "name": "Veg biryani", "price": "220 Rs"},
    {"id": "P07", "name": "Hakka noodles", "price": "180 Rs"},
    {"id": "P08", "name": "French fries", "price": "100 Rs"},
    {"id": "P09", "name": "Cold coffee", "price": "110 Rs"},
    {"id": "P10", "name": "Gulab jamun", "price": "80 Rs"},
  ]


def get_stock(item_id: str):
  stock = {
    "P01": 15,
    "P02": 20,
    "P03": 8,
    "P04": 25,
    "P05": 12,
    "P06": 10,
    "P07": 18,
    "P08": 30,
    "P09": 0,
    "P10": 40,
  }
  item_id = item_id.upper()
  if item_id not in stock:
    return f"No item found with id {item_id}"
  return {"id": item_id, "stock": stock[item_id]}
