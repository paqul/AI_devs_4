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

messages = [] 
batch = None
system_prompt = f"""You are an expert in sensor data analysis.
You have been given a list of JSON files, each containing sensor name and operator notes.
Your task is to identify any incorrect sensors based on the provided operator notes.
Return only the filenames of sensors that have problems mentioned in their operator notes, in JSON format. (e.g., ["0001.json", "0005.json"])"""
messages.append({"role": "system", "content": system_prompt})

# Initialize separate message logs for each agent
gemini_log = []
drone_log = []
overseer_log = []
GEMINI_LOG_FILE = f"zad_11_gemini_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
DRONE_LOG_FILE = f"zad_11_gpt_drone_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
OVERSEER_LOG_FILE = f"zad_11_overseer_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

# Sensor data ranges for validation
# sensors_url = f"https://hub.ag3nts.org/dane/sensors.zip"
temperature_K_correct_range = [553,873]
pressure_bar_correct_range = [60,161]
water_level_meters_correct_range = [5.0,16.0]
voltage_supply_v_correct_range = [229.0,232.0]
humidity_percent_correct_range = [40.0,81.0]
########################################

def check_sensors(list_of_sensors, sensor_data):
    correctness_flag = []
    
    # Define all possible sensors and their corresponding keys
    all_sensors = {
        "temperature": "temperature_K",
        "pressure": "pressure_bar",
        "water": "water_level_meters",
        "voltage": "voltage_supply_v",
        "humidity": "humidity_percent"
    }
    
    # Check sensors that should be present
    for sensor in list_of_sensors:
        if sensor == "temperature":
            correctness_flag.append(is_valide(temperature_K_correct_range, sensor_data.get("temperature_K", 0)))
        elif sensor == "pressure":
            correctness_flag.append(is_valide(pressure_bar_correct_range, sensor_data.get("pressure_bar", 0)))
        elif sensor == "water":
            correctness_flag.append(is_valide(water_level_meters_correct_range, sensor_data.get("water_level_meters", 0)))
        elif sensor == "voltage":
            correctness_flag.append(is_valide(voltage_supply_v_correct_range, sensor_data.get("voltage_supply_v", 0)))
        elif sensor == "humidity":
            correctness_flag.append(is_valide(humidity_percent_correct_range, sensor_data.get("humidity_percent", 0)))
    
    # Check sensors that should NOT be present (value should be 0)
    for sensor_type, sensor_key in all_sensors.items():
        if sensor_type not in list_of_sensors:
            value = sensor_data.get(sensor_key, 0)
            if value != 0:
                correctness_flag.append(False)
    
    return correctness_flag

def is_valide(parameter, value):
    return parameter[0] <= value <= parameter[1]

def sensor_recognition(sensor_name: str):
    recognized_sensors = []
    if "temperature" in sensor_name.lower():
        recognized_sensors.append("temperature")
    if "pressure" in sensor_name.lower():
        recognized_sensors.append("pressure")
    if "water" in sensor_name.lower():
        recognized_sensors.append("water")
    if "voltage" in sensor_name.lower():
        recognized_sensors.append("voltage")
    if "humidity" in sensor_name.lower():
        recognized_sensors.append("humidity")
    return recognized_sensors

def read_file(json_file_name: str):
    with open(fr"Zadanie_11\sensors\{json_file_name}", "r") as file:
        sensor_data = json.load(file)
    return sensor_data

incorrect_sensors = []
commented_sensors = {}
for i in range(len(list(Path("Zadanie_11/sensors").glob("*.json")))):
    sensor_data = read_file(f"{i+1:04d}.json")
    print(f"Sensor data from {i+1:04d}.json:", json.dumps(sensor_data, indent=2))
    recognized_sensors = sensor_recognition(sensor_data.get("sensor_type", ""))
    print(f"Recognized sensors from {i+1:04d}.json:", recognized_sensors)
    flag = check_sensors(recognized_sensors, sensor_data)
    if False not in flag:
        #CHECK OPERATOR NOTES
        json_name = f"{i+1:04d}.json"
        operator_notes = sensor_data.get("operator_notes", "")
        commented_sensors[json_name] = operator_notes
    else:
        incorrect_sensors.append(f"{i+1:04d}.json")
        # incorrect_sensors = [sensor for sensor, valid in zip(recognized_sensors, flag) if not valid]
        print(f"Incorrect sensors in {i+1:04d}.json:", incorrect_sensors)

    print(f"Correctness of recognized sensors in {i+1:04d}.json:", flag)
    print("-" * 50)

commented_sensors_summary = {file: notes for file, notes in commented_sensors.items() if notes.strip()}
commented_sensors_json = json.loads(json.dumps(commented_sensors_summary))

# Process in batches of 1000
# items = list(commented_sensors_json.items())
all_responses = []
for i in range(0, len(commented_sensors_json), 100):
    # global batch
    print("ITERAITONIE BATCH:", i//100 + 1)
    batch = dict(list(commented_sensors_json.items())[i:i+100])
    print(f"Processing batch {i//100 + 1} with {len(batch)} items.")
    
    # Create a copy of messages and add the current batch
    batch_messages = messages.copy()
    batch_messages.append({"role": "user", "content": f"Find damaged sensors based on operator notes. Here is the batch of commented sensors with operator notes: {json.dumps(batch, indent=2)}"})
    
    response_gpt = client.chat.completions.create(
            model=model_name_gpt,
            messages=batch_messages,
            response_format={"type": "json_object"},
        )
    reponse = response_gpt.choices[0].message
    all_responses.append(reponse.content)
    print("\nGPT-4o-mini response:", reponse.content)
    # time.sleep(0.01)

# print("\nSummary of commented sensors with operator notes indicating problems:")
print("\nSummary of commented sensors with operator notes indicating problems:")
# Parse JSON responses and extract damaged sensor filenames
for response in all_responses:
    try:
        response_data = json.loads(response)
        # Extract only .json filenames from the response
        if isinstance(response_data, dict):
            # Check if keys are filenames
            for key in response_data.keys():
                if key.endswith('.json') and key not in incorrect_sensors:
                    incorrect_sensors.append(key)
            # Check if values are filenames or lists of filenames
            for value in response_data.values():
                if isinstance(value, str) and value.endswith('.json'):
                    if value not in incorrect_sensors:
                        incorrect_sensors.append(value)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, str) and item.endswith('.json') and item not in incorrect_sensors:
                            incorrect_sensors.append(item)
        elif isinstance(response_data, list):
            for item in response_data:
                if isinstance(item, str) and item.endswith('.json') and item not in incorrect_sensors:
                    incorrect_sensors.append(item)
    except json.JSONDecodeError:
        print(f"Failed to parse response: {response}")

print("\nSummary of incorrect sensors in all files:")
print(incorrect_sensors)
sorted_incorrect_sensors = sorted(incorrect_sensors)
print(sorted_incorrect_sensors)

request = {
  "apikey": api_key_ai_devs_4_api,
  "task": "evaluation",
  "answer": {
    "recheck": sorted_incorrect_sensors
  }
}

submit_response = requests.post("https://hub.ag3nts.org/verify", json=request)
response_text = submit_response.text
print(f"\n📥 API Response: {response_text}")


end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")