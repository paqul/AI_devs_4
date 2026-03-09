import sys
import json
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from openai import OpenAI
from api_key_openai import my_api_key

# OpenAI GPT-5.4
client = OpenAI(api_key=my_api_key)

personSchema = {
  "type": "json_schema",
  "name": "person",
  "strict": True,
  "schema": {
    "type": "object",
    "properties": {
      "name": {
        "type": ["string", "null"],
        "description": "First name of the person. Use null if not mentioned."
      },
      "surname": {
        "type": ["string", "null"],
        "description": "Surname of the person. Use null if not mentioned."
      },
      "gender": {
        "type": ["string", "null"],
        "description": "Gender of the person. Use null if not mentioned."
      },
      "age": {
        "type": ["number", "null"],
        "description": "Age in years. Use null if not mentioned or unclear."
      },
      "city": {
        "type": ["string", "null"],
        "description": "City of residence. Use null if not mentioned."
      },
      "tags": {
        "type": "array",
        "items": { "type": "string" },
        "description": "Tags representing the person's skills or areas of expertise. Use an empty array if none mentioned."
      }
    },
    "required": ["name", "surname", "gender", "age", "city", "tags"],
    "possible_tags": ["IT", "transport", "education", "medicine", "working with people", "working with vehicles", "physical work"],
    "additionalProperties": False
  }
}

content_once = rf"Lena,Tomaszewska,F,1993-05-29,Starachowice,Polska,\"Ten fachowiec zajmuje się przyłączaniem urządzeń AGD do sieci elektrycznej w domach klientów. Dba o prawidłowe podłączenie lodówek, pralek i kuchenek, zapewniając bezpieczeństwo użytkowania. Jest często wzywany do sprawdzania poprawności działania instalacji.\"", "\n",
rf"Klaudia,Jabłońska,F,1996-01-19,Tczew,Polska,\"Jego domeną jest tworzenie projektów budynków, od koncepcji artystycznej po detale wykonawcze. Musi dbać o piękno, użyteczność i bezpieczeństwo każdej konstrukcji. Jego praca stanowi fundament dla urbanistyki.\"", "\n",
rf"Klaudia,Wróbel,F,1956-08-20,Łuków,Polska,\"Ten ekspert wykorzystuje swoje głębokie zrozumienie liczb i ich własności do rozwiązywania problemów teoretycznych i praktycznych. Jego praca nad równaniami diofantycznymi czy wielomianami jest istotna dla kryptografii i teorii liczb.\"", "\n",

chat_response = client.chat.completions.create(
  model="gpt-4o",
  max_tokens=250,
  messages=[
    {"role": "system", "content": f"Extract person information according to this schema: {json.dumps(personSchema)}"},
    {"role": "user", "content": f"Extract person information from: {content_once}"}
  ],
  response_format={"type": "json_object"}
)

result = json.loads(chat_response.choices[0].message.content)
print(json.dumps(result, indent=2, ensure_ascii=False))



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