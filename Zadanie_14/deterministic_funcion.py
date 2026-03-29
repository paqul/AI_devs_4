import os
import json
import time
import requests
import sys
from pathlib import Path

csv_cities_path = "Zadanie_14/cities.csv"
csv_connections_path = "Zadanie_14/connections.csv"
csv_items_path = "Zadanie_14/items.csv"

def read_file_csv(file_path):
    with open(file_path, 'r') as file:
        data = file.read()
    return data

def merger_csv_files(item_path, connections_path, cities_path):
    final_data = []
    connections_data = read_file_csv(connections_path) # first is item, second is cities // codes
    cities_data = read_file_csv(cities_path) # first is cities names, second is codes
    items_data = read_file_csv(item_path) # first is items names, second is codes
    for line in connections_data.splitlines():
        item_code_connection, city_code_connection = line.split(",")
        for city_line in cities_data.splitlines():
            city_name, city_code = city_line.split(",")
            if city_code == city_code_connection:
                for item_line in items_data.splitlines():
                    item_name, item_code = item_line.split(",")
                    if item_code == item_code_connection:
                        final_data.append((city_code_connection, city_name, item_code_connection, item_name))
    return final_data

def save_to_json(data, file_name):
    with open(file_name, 'w') as json_file:
        json.dump(data, json_file, indent=4)


merged_data = merger_csv_files(csv_items_path, csv_connections_path, csv_cities_path)
print(f"Total merged entries: {len(merged_data)}")
print(merged_data)

save_to_json(merged_data, "merged_data.json")





