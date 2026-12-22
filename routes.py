"""Illustrative Addis Ababa stops and sample route data."""
STOPS = ["Bole", "Megenagna", "Piassa", "Mexico", "Merkato"]

ROUTES = [
    {"name": "Bole – Piassa", "stops": ["Bole", "Megenagna", "Piassa"],
     "minutes": 35, "wait": 8, "capacity": "Moderate"},
    {"name": "Bole – Merkato", "stops": ["Bole", "Mexico", "Merkato"],
     "minutes": 40, "wait": 6, "capacity": "Busy"},
    {"name": "Megenagna – Merkato", "stops": ["Megenagna", "Piassa", "Mexico", "Merkato"],
     "minutes": 32, "wait": 10, "capacity": "Available"},
    {"name": "Piassa – Mexico", "stops": ["Piassa", "Mexico"],
     "minutes": 18, "wait": 5, "capacity": "Moderate"},
]
