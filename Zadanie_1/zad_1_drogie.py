import sys
import json
import csv
import requests
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from openai import OpenAI
from api_key_openai import my_api_key
from api_key_openai import api_key_ai_devs_4_api

# OpenAI GPT-5.4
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

# Process in batches to avoid token limits
batch_size = 350  # Process 350 people at a time
all_results = []

for i in range(0, len(people_data), batch_size):
    batch = people_data[i:i + batch_size]
    batch_lines = []
    
    for row in batch:
        person_line = f"{row['name']},{row['surname']},{row['gender']},{row['birthDate']},{row['birthPlace']},{row['birthCountry']},\"{row['job']}\""
        batch_lines.append(person_line)
    
    content_batch = "\n".join(batch_lines)
    
    print(f"Processing batch {i//batch_size + 1} of {(len(people_data) + batch_size - 1)//batch_size}...")
    
    chat_response = client.chat.completions.create(
        model="gpt-4o",
        max_tokens=8000,
        messages=[
            {"role": "system", "content": f"Extract all people information and format as a JSON object with an 'answer' array. Extract birth year from dates in format YYYY-MM-DD. Assign appropriate tags from: IT, transport, education, medicine, working with people, working with vehicles, physical work."},
            {"role": "user", "content": f"Extract all people information from: {content_batch}"}
        ],
        response_format={"type": "json_object"}
    )
    
    raw_content = chat_response.choices[0].message.content
    
    try:
        batch_result = json.loads(raw_content)
        
        # Extract answer array from batch result
        if 'answer' in batch_result:
            all_results.extend(batch_result['answer'])
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON in batch {i//batch_size + 1}: {e}")
        print(f"Raw response (first 500 chars): {raw_content[:500]}")
        print(f"Raw response (last 500 chars): {raw_content[-500:]}")
        print("Skipping this batch...")

# Combine all results
result = {
    "apikey": api_key_ai_devs_4_api,
    "task": "people",
    "answer": all_results
}

print(f"\nTotal people processed: {len(all_results)}")
print(json.dumps(result, indent=2, ensure_ascii=False))

# Save result to JSON file
all_people_file = Path(__file__).parent / "all_people.json"
with open(all_people_file, 'w', encoding='utf-8') as f:
    json.dump(result, f, indent=2, ensure_ascii=False)
print(f"Saved all people to: {all_people_file}")


second_chat_response = client.chat.completions.create(
    model="gpt-4o",
    max_tokens=5000,
    messages=[
        {"role": "system", "content": f"Extract people with transport tag base on : {json.dumps(responseSchema)}. If the response is invalid, return 'Invalid' and explain why."},
        {"role": "user", "content": f"Select people, there are men, whoes have between 20 and 40 years old in 2026 and borned in Grudziądz: {result}"}
    ],
    response_format={"type": "json_object"}
)

result2 = json.loads(second_chat_response.choices[0].message.content)
print(json.dumps(result2, indent=2, ensure_ascii=False))

# Save result2 to JSON file
filtered_people_file = Path(__file__).parent / "filtered_people.json"
with open(filtered_people_file, 'w', encoding='utf-8') as f:
    json.dump(result2, f, indent=2, ensure_ascii=False)
print(f"Saved filtered people to: {filtered_people_file}")

# Send POST request to verify endpoint
print("\nSending POST request to https://hub.ag3nts.org/verify...")
try:
    verify_response = requests.post("https://hub.ag3nts.org/verify", json=result2)
    print(f"Status Code: {verify_response.status_code}")
    print(f"Response: {verify_response.text}")
except Exception as e:
    print(f"Error sending request: {e}")



#ANSWER:
# {
#        "apikey": "tutaj-twój-klucz-api",
#        "task": "people",
#        "answer": [
#          {
#            "name": "Jan",
#            "surname": "Kowalski",
#            "gender": "M",
#            "born": 1987,
#            "city": "Warszawa",
#            "tags": ["tag1", "tag2"]
#          },
#          {
#            "name": "Anna",
#            "surname": "Nowak",
#            "gender": "F",
#            "born": 1993,
#            "city": "Grudziądz",
#            "tags": ["tagA", "tagB", "tagC"]
#          }
#        ]
#      }