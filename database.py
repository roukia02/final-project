import json
import os

PRODUCTS_FILE = "products.json"
USERS_FILE = "users.json"
LOGS_FILE = "logs.json"

def read_json(file):
    if not os.path.exists(file):
        return []
    with open(file, "r") as f:
        return json.load(f)

def write_json(file, data):
    with open(file, "w") as f:
        json.dump(data, f, indent=2)
        