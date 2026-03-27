import sys
import time
from pathlib import Path

start_time = time.time()
sys.path.append(str(Path(__file__).parent.parent))
import json
import re
import requests
from openai import OpenAI
from api_key_openai import my_api_key, api_key_ai_devs_4_api
from api_key_openai import gemini_api_key
import datetime
import base64
import google.generativeai as genai
from google.generativeai.types import content_types
# model_gemini_name = "gemini-2.5-flash-image"
model_gemini_name = "gemini-3.1-pro-preview"
model_name_gpt = "gpt-4o-mini"
# over_seer_gpt = "gpt-5.2"

genai.configure(api_key=gemini_api_key)
client = OpenAI(api_key=my_api_key)
# client2 = OpenAI(api_key=my_api_key)

# Initialize separate message logs for each agent
gemini_log = []
drone_log = []
overseer_log = []
GEMINI_LOG_FILE = f"zad_11_gemini_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
DRONE_LOG_FILE = f"zad_11_gpt_drone_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
OVERSEER_LOG_FILE = f"zad_11_overseer_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

# Sensor data ranges for validation
temperature_K_correct_range = [553, 873]
pressure_bar_correct_range = [60, 160]
water_level_meters_correct_range = [5.0, 15.0]
voltage_supply_v_correct_range = [229.0, 231.0]
humidity_percent_correct_range = [40.0, 80.0]
########################################

sensors_url = f"https://hub.ag3nts.org/dane/sensors.zip"

with open(fr"Zadanie_11\sensors\0001.json", "r") as file:
    sensor_data_0001 = json.load(file)


print("Example sensor data (0001.json):", json.dumps(sensor_data_0001, indent=2))



example_request = {
  "apikey": api_key_ai_devs_4_api,
  "task": "evaluation",
  "answer": {
    "recheck": ["0001","0002","0003", "..."]
  }
}

example_sensor_data = {
  "sensor_type": "temperature/voltage",
  "timestamp": 1774064280,
  "temperature_K": 612,
  "pressure_bar": 0,
  "water_level_meters": 0,
  "voltage_supply_v": 230.4,
  "humidity_percent": 0,
  "operator_notes": "Readings look stable and within expected range."
}