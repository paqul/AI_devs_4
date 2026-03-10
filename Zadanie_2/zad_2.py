import sys
import json
import csv
import requests
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from openai import OpenAI
from api_key_openai import my_api_key
from api_key_openai import api_key_ai_devs_4_api

#ELEKTROWNIE

try:
    power_plant_list = requests.get(f"https://hub.ag3nts.org/data/{api_key_ai_devs_4_api}/findhim_locations.json")
    print(f"Status Code: {power_plant_list.status_code}")
    print(f"Response: {power_plant_list.text}")
except Exception as e:
    print(f"Error sending request: {e}")

power_plants = Path(__file__).parent / "power_plants.json"
with open(power_plants, 'w', encoding='utf-8') as f:
    json.dump(power_plant_list.json(), f, indent=2, ensure_ascii=False)
print(f"Saved power plants to: {power_plants}")

#LISTA PODEJRZANYCH OSÓB

suspected_people_list = filtred_people_file = Path(__file__).parent / "filtred_people_next_task.json"
with open(suspected_people_list, 'r', encoding='utf-8') as f:
    suspected_people = json.load(f)

print(suspected_people)

def check_suspected_person(suspected_people):
    api_key = suspected_people['apikey']
    correct_json_suspected_people = []
    for person in suspected_people['answer']:
        print(f"Checking person: {person['name']} {person['surname']}")
        person_data_json = {
            "apikey": api_key,
            "name": person['name'],
            "surname": person['surname']}
        correct_json_suspected_people.append(person_data_json)
    return correct_json_suspected_people
        
correct_json_suspected_people = check_suspected_person(suspected_people)
print(f"\nCorrect JSON suspected people: {correct_json_suspected_people}")


def check_person(correct_json_suspected_people):
    for person in correct_json_suspected_people:
        coordinates = requests.post("https://hub.ag3nts.org/api/location", json=person)
        # print(f"Status Code: {coordinates.status_code}")
        # print(f"Response: {coordinates.text}")
        print(f"Coordinates for {person['name']} {person['surname']}: {coordinates.text}")
        save_coordinates_file = Path(__file__).parent / f"{person['name']}_{person['surname']}_coordinates.json"
        with open(save_coordinates_file, 'a+', encoding='utf-8') as f:            
            json.dump(coordinates.json(), f, indent=2, ensure_ascii=False)
        print(f"Saved coordinates for {person['name']} {person['surname']} to: {save_coordinates_file}")


check_person(correct_json_suspected_people)

# LISTA POZIOMÓW DOSTĘPU

def check_suspected_person_for_access_key(suspected_people):
    api_key = suspected_people['apikey']
    correct_json_suspected_people = []
    for person in suspected_people['answer']:
        print(f"Checking person: {person['name']} {person['surname']}")
        person_data_json = {
            "apikey": api_key,
            "name": person['name'],
            "surname": person['surname'],
            "birthYear": person["born"]}
        correct_json_suspected_people.append(person_data_json)
    return correct_json_suspected_people
        
correct_json_suspected_people_for_access_key = check_suspected_person_for_access_key(suspected_people)
print(f"\nCorrect JSON suspected people: {correct_json_suspected_people_for_access_key}")

def check_access_level(correct_json_suspected_people_for_access_key):
    for person in correct_json_suspected_people_for_access_key:
        access_level_response = requests.post("https://hub.ag3nts.org/api/accesslevel", json=person)
        print(f"Access level for {person['name']} {person['surname']}: {access_level_response.text}")
        save_access_level_file = Path(__file__).parent / f"{person['name']}_{person['surname']}_access_level.json"
        with open(save_access_level_file, 'a+', encoding='utf-8') as f:            
            json.dump(access_level_response.json(), f, indent=2, ensure_ascii=False)
        print(f"Saved access level for {person['name']} {person['surname']} to: {save_access_level_file}")

check_access_level(correct_json_suspected_people_for_access_key)

# Read all generated files and prepare data for GPT
print("\n" + "="*60)
print("Reading all generated files...")
print("="*60)

# Load power plants
with open(power_plants, 'r', encoding='utf-8') as f:
    power_plants_data = json.load(f)
print(f"✓ Loaded {len(power_plants_data)} power plants")

# Load all person files (coordinates and access levels)
folder = Path(__file__).parent
all_people_data = []

for person in suspected_people['answer']:
    person_data = {
        "name": person['name'],
        "surname": person['surname'],
        "born": person['born']
    }
    
    # Load coordinates file
    coord_file = folder / f"{person['name']}_{person['surname']}_coordinates.json"
    if coord_file.exists():
        with open(coord_file, 'r', encoding='utf-8') as f:
            person_data['coordinates'] = json.load(f)
    
    # Load access level file
    access_file = folder / f"{person['name']}_{person['surname']}_access_level.json"
    if access_file.exists():
        with open(access_file, 'r', encoding='utf-8') as f:
            person_data['access_level'] = json.load(f)
    
    all_people_data.append(person_data)
    print(f"✓ Loaded data for {person['name']} {person['surname']}")

print(f"\n✓ Total people with complete data: {len(all_people_data)}")
print("="*60 + "\n")

client = OpenAI(api_key=my_api_key)

responseSchema = {
  "type": "json_schema",
  "name": "response",
  "strict": True,
  "schema": {
    "type": "object",
    "properties": {
      "apikey": {
        "type": "string",
        "strict": f"{api_key_ai_devs_4_api}"
      },
      "task": {
        "type": "string",
        "description": "findhim'"
      },
      "answer": {
        "name": "found name for person",
        "surname": "found surname for person",
        "accessLevel": "access level for person",
        "powerPlant": "found power plant code"
        }
      }
    },
    "required": ["apikey", "task", "answer"],
    "additionalProperties": False
}

chat_response = client.chat.completions.create(
    model="gpt-4o-mini",
    max_tokens=2000,
    messages=[
        {"role": "system", "content": f"You are analyzing location data. Task: Find which person was closest to any power plant. Compare results for all persons and select nearest. Return JSON format: {{'apikey': '{api_key_ai_devs_4_api}', 'task': 'findhim', 'answer': {{'name': '...', 'surname': '...', 'accessLevel': '...', 'powerPlant': '...'}}}}"},
        {"role": "user", "content": f"""Here is all the data from the files:
POWER PLANTS (with code):
{json.dumps(power_plants_data, indent=2, ensure_ascii=False)}
PEOPLE DATA (with coordinates and access levels):
{json.dumps(all_people_data, indent=2, ensure_ascii=False)}
Analyze the coordinates and find which person was closest to which power plant. To final answer add Power plant code instead of name of power plant.
"""}
    ],
    response_format={"type": "json_object"}
)

result = json.loads(chat_response.choices[0].message.content)
print("\nGPT Analysis Result:")
print(json.dumps(result, indent=2, ensure_ascii=False))

save_report_file = Path(__file__).parent / "report.json"
with open(save_report_file, 'w', encoding='utf-8') as f:        
    json.dump(result, f, indent=2, ensure_ascii=False)    
print(f"\n✓ Saved report to: {save_report_file}")       


print("\nSending POST request to https://hub.ag3nts.org/verify...")
try:
    verify_response = requests.post("https://hub.ag3nts.org/verify", json=result)
    print(f"Status Code: {verify_response.status_code}")
    print(f"Response: {verify_response.text}")
except Exception as e:
    print(f"Error sending request: {e}")