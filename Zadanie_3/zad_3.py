import sys
import json
import csv
import time
import datetime
import requests
from pathlib import Path
import threading
start_time = time.time()
sys.path.append(str(Path(__file__).parent.parent))

from openai import OpenAI
import ollama # qwen3-vl:4b
from api_key_openai import my_api_key
from api_key_openai import api_key_ai_devs_4_api

from service import run

# Start server in background thread
server_thread = threading.Thread(target=run, kwargs={'port': 3000}, daemon=True)
server_thread.start()
print("Server started in background on port 3000")

# Server setup
server_url = "http://localhost:3000"
test_request_data = {
  "sessionID": "Testowy ID sesji",
  "msg": "Dowolne zapytanie wysłane przez operatora systemu"
}

def recognize_session_id_and_save_log(request_content, session_id, message):
    datetime_now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(f"log_{session_id}.log", mode='a+', encoding='utf-8') as file:
        file.write(f"[{datetime_now}] {request_content}\n")
        file.write(f"[{datetime_now}] {message}\n")
    return f"Recognized session ID: {session_id}"

# response = ollama.chat(model='qwen3-vl:4b', messages=[
#   {
#     'role': 'user',
#     'content': 'Do you remember about what we talked about in the previous tasks? If yes, please summarize it in 2-3 sentences.',
#   },
# ])
# print(response['message']['content'])

print(f"\nSending POST request to {server_url} with the following JSON schema:")
try:
    verify_response = requests.post(server_url, json=test_request_data)
    print(f"Status Code: {verify_response.status_code}")
    print(f"Response: {verify_response.text}")
    response_content = json.loads(verify_response.text)
    recognize_session_id_and_save_log(test_request_data['msg'], test_request_data['sessionID'], response_content['msg'])
except Exception as e:
    print(f"Error sending request: {e}")

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")






# power_plants = Path(__file__).parent / "power_plants.json"
# with open(power_plants, 'w', encoding='utf-8') as f:
#     json.dump(power_plant_list.json(), f, indent=2, ensure_ascii=False)
# print(f"Saved power plants to: {power_plants}")

# #LISTA PODEJRZANYCH OSÓB

# suspected_people_list = filtred_people_file = Path(__file__).parent / "filtred_people_next_task.json"
# with open(suspected_people_list, 'r', encoding='utf-8') as f:
#     suspected_people = json.load(f)

# print(suspected_people)

# def check_suspected_person(suspected_people):
#     api_key = suspected_people['apikey']
#     correct_json_suspected_people = []
#     for person in suspected_people['answer']:
#         print(f"Checking person: {person['name']} {person['surname']}")
#         person_data_json = {
#             "apikey": api_key,
#             "name": person['name'],
#             "surname": person['surname']}
#         correct_json_suspected_people.append(person_data_json)
#     return correct_json_suspected_people
        
# correct_json_suspected_people = check_suspected_person(suspected_people)
# print(f"\nCorrect JSON suspected people: {correct_json_suspected_people}")


# def check_person(correct_json_suspected_people):
#     for person in correct_json_suspected_people:
#         coordinates = requests.post("https://hub.ag3nts.org/api/location", json=person)
#         # print(f"Status Code: {coordinates.status_code}")
#         # print(f"Response: {coordinates.text}")
#         print(f"Coordinates for {person['name']} {person['surname']}: {coordinates.text}")
#         save_coordinates_file = Path(__file__).parent / f"{person['name']}_{person['surname']}_coordinates.json"
#         with open(save_coordinates_file, 'a+', encoding='utf-8') as f:            
#             json.dump(coordinates.json(), f, indent=2, ensure_ascii=False)
#         print(f"Saved coordinates for {person['name']} {person['surname']} to: {save_coordinates_file}")


# check_person(correct_json_suspected_people)

# # LISTA POZIOMÓW DOSTĘPU

# def check_suspected_person_for_access_key(suspected_people):
#     api_key = suspected_people['apikey']
#     correct_json_suspected_people = []
#     for person in suspected_people['answer']:
#         print(f"Checking person: {person['name']} {person['surname']}")
#         person_data_json = {
#             "apikey": api_key,
#             "name": person['name'],
#             "surname": person['surname'],
#             "birthYear": person["born"]}
#         correct_json_suspected_people.append(person_data_json)
#     return correct_json_suspected_people
        
# correct_json_suspected_people_for_access_key = check_suspected_person_for_access_key(suspected_people)
# print(f"\nCorrect JSON suspected people: {correct_json_suspected_people_for_access_key}")

# def check_access_level(correct_json_suspected_people_for_access_key):
#     for person in correct_json_suspected_people_for_access_key:
#         access_level_response = requests.post("https://hub.ag3nts.org/api/accesslevel", json=person)
#         print(f"Access level for {person['name']} {person['surname']}: {access_level_response.text}")
#         save_access_level_file = Path(__file__).parent / f"{person['name']}_{person['surname']}_access_level.json"
#         with open(save_access_level_file, 'a+', encoding='utf-8') as f:            
#             json.dump(access_level_response.json(), f, indent=2, ensure_ascii=False)
#         print(f"Saved access level for {person['name']} {person['surname']} to: {save_access_level_file}")

# check_access_level(correct_json_suspected_people_for_access_key)

# # Read all generated files and prepare data for GPT
# print("\n" + "="*60)
# print("Reading all generated files...")
# print("="*60)

# # Load power plants
# with open(power_plants, 'r', encoding='utf-8') as f:
#     power_plants_data = json.load(f)
# print(f"✓ Loaded {len(power_plants_data)} power plants")

# # Load all person files (coordinates and access levels)
# folder = Path(__file__).parent
# all_people_data = []

# for person in suspected_people['answer']:
#     person_data = {
#         "name": person['name'],
#         "surname": person['surname'],
#         "born": person['born']
#     }
    
#     # Load coordinates file
#     coord_file = folder / f"{person['name']}_{person['surname']}_coordinates.json"
#     if coord_file.exists():
#         with open(coord_file, 'r', encoding='utf-8') as f:
#             person_data['coordinates'] = json.load(f)
    
#     # Load access level file
#     access_file = folder / f"{person['name']}_{person['surname']}_access_level.json"
#     if access_file.exists():
#         with open(access_file, 'r', encoding='utf-8') as f:
#             person_data['access_level'] = json.load(f)
    
#     all_people_data.append(person_data)
#     print(f"✓ Loaded data for {person['name']} {person['surname']}")

# print(f"\n✓ Total people with complete data: {len(all_people_data)}")
# print("="*60 + "\n")

 


