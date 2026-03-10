import sys
import json
import csv
import requests
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from openai import OpenAI
from api_key_openai import my_api_key
from api_key_openai import api_key_ai_devs_4_api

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
        "description": "Task name, should be 'people'"
      },
      "answer": {
        "type": "array",
        "items": {
          "type": "object",
          "properties": {
            "name": {
              "type": "string",
              "description": "First name of the person"
            },
            "surname": {
              "type": "string",
              "description": "Surname of the person"
            },
            "gender": {
              "type": "string",
              "description": "Gender: M for male, F for female"
            },
            "born": {
              "type": "integer",
              "description": "Birth year (e.g., 1987)"
            },
            "city": {
              "type": "string",
              "description": "City of residence"
            },
            "tags": {
              "type": "array",
              "items": {"type": "string"},
              "description": "Skills/tags from: IT, transport, education, medicine, working with people, working with vehicles, physical work. Don't create new tags, only use these."
            }
          },
          "required": ["name", "surname", "gender", "born", "city", "tags"],
          "additionalProperties": False
        }
      }
    },
    "required": ["apikey", "task", "answer"],
    "additionalProperties": False
  }
}

# Read all data from people.csv
csv_file_path = Path(__file__).parent / "people.csv"
people_data = []

with open(csv_file_path, 'r', encoding='utf-8') as file:
    csv_reader = csv.DictReader(file)
    for row in csv_reader:
        people_data.append(row)

print(f"Total people read from CSV: {len(people_data)}")

people =[]
for person in people_data:
    if person['gender'] == "M" and person['birthPlace'] == "Grudziądz":
        # Check age in 2026 (must be between 20 and 40)
        birth_year = int(person['birthDate'].split('-')[0])
        age_in_2026 = 2026 - birth_year
        if 20 <= age_in_2026 <= 40:
            print(f"Found a match: {person['name']} {person['surname']}, born {birth_year}, age {age_in_2026}")
            people.append(person)

print(f"Filtered Total people (men, Grudziądz, age 20-40 in 2026): {len(people)}")   

# people
    
chat_response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=2000,
        messages=[
            {"role": "system", "content": f"Extract people information as JSON with this EXACT structure: {{\"apikey\": \"{api_key_ai_devs_4_api}\", \"task\": \"people\", \"answer\": [array]}}. Each person in answer array must have: name, surname, gender, born (year as integer), city (birthPlace value), tags (array). Extract birth year from birthDate. Assign tags ONLY from: IT, transport, education, medicine, working with people, working with vehicles, physical work."},
            {"role": "user", "content": f"Extract all people information from: {people}"}
        ],
        response_format={"type": "json_object"}
    )
    
raw_content = chat_response.choices[0].message.content
    
print(f"\nTotal people processed: {raw_content}")
json_content = json.loads(chat_response.choices[0].message.content)
print(json.dumps(json_content, indent=2, ensure_ascii=False))

print(f"\nRaw response length: {len(raw_content)} chars")
print(f"Raw response:\n{raw_content}\n")


all_people_file = Path(__file__).parent / "all_people.json"
with open(all_people_file, 'w', encoding='utf-8') as f:
    json.dump(json_content, f, indent=2, ensure_ascii=False)
print(f"Saved all people to: {all_people_file}")


chat_response2 = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=800,
        messages=[
            {"role": "system", "content": f"Extract people information as JSON with this EXACT structure: {{\"apikey\": \"{api_key_ai_devs_4_api}\", \"task\": \"people\", \"answer\": [array]}}. Each person in answer array must have: name, surname, gender, born (year as integer), city (birthPlace value), tags (array). Extract birth year from birthDate. Assign tags ONLY from: transport"},
            {"role": "user", "content": f"Extract all people information from: {raw_content} with tag 'transport'"}
        ],
        response_format={"type": "json_object"}
    )
    
raw_content2 = chat_response2.choices[0].message.content
print(f"\nTotal people processed: {raw_content2}")
json_content2 = json.loads(chat_response2.choices[0].message.content)
print(json.dumps(json_content2, indent=2, ensure_ascii=False))

print(f"\nRaw response length: {len(raw_content2)} chars")
print(f"Raw response:\n{raw_content2}\n")

filtered_people_file = Path(__file__).parent / "filtred_people_next_task.json"
with open(filtered_people_file, 'w', encoding='utf-8') as f:
    json.dump(json_content2, f, indent=2, ensure_ascii=False)
print(f"Saved filtered people to: {filtered_people_file}")


print("\nSending POST request to https://hub.ag3nts.org/verify...")
try:
    verify_response = requests.post("https://hub.ag3nts.org/verify", json=json_content2)
    print(f"Status Code: {verify_response.status_code}")
    print(f"Response: {verify_response.text}")
except Exception as e:
    print(f"Error sending request: {e}")
