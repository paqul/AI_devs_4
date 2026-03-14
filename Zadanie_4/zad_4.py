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
from api_key_openai import port
from api_key_openai import session_id


# Dane niezbędne do wyepełnienia deklaracji:
# Nadawca (identyfikator): 450202122
# Punkt nadawczy: Gdańsk
# Punkt docelowy: Żarnowiec
# Waga: 2,8 tony (2800 kg)
# Budżet: 0 PP (przesyłka ma być darmowa lub finansowana przez System)
# Zawartość: kasety z paliwem do reaktora
# Uwagi specjalne: brak - nie dodawaj żadnych uwag


# Define tools for OpenAI
tools = [
    {
        "type": "function",
        "function": {
            "name": "check_package",
            "description": "Check the current status, location, and delivery information of a package. USE THIS WHEN: operator asks where a package is, wants to know status ('sprawdź', 'gdzie jest', 'jaki status', 'czy dotarła'), or only provides package ID without mentioning redirect or destination. DO NOT USE for redirect requests.",
            "parameters": {
                "type": "object",
                "properties": {
                    "packageid": {
                        "type": "string",
                        "description": "The package ID to check (e.g., PKG12345678)"
                    }
                },
                "required": ["packageid"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "redirect_package",
            "description": "Change a package's destination to a new location. USE THIS ONLY WHEN: operator explicitly asks to redirect ('przekieruj', 'zmień kierunek', 'wyślij do'), provides a destination code, or provides a security code. REQUIRES all three: package ID, destination code, and security code. Extract destination from parentheses like 'Zabrze (PWR3847PL)' → PWR3847PL. Extract security code from phrases like 'Kod zabezpieczający to abc123'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "packageid": {
                        "type": "string",
                        "description": "The package ID to redirect. MUST be in format PKG followed by 8 digits (e.g., PKG12345678). NEVER use package content descriptions like 'rdzenie', 'prowiant', 'cores' as the package ID. Always use the actual PKG number from earlier messages in the conversation if not mentioned again."
                    },
                    "destination": {
                        "type": "string",
                        "description": "The destination code where the package should be redirected. Often appears in parentheses after a city name, e.g., 'Zabrze (PWR3847PL)' means destination code is PWR3847PL."
                    },
                    "code": {
                        "type": "string",
                        "description": "The security code required for redirection. Often follows phrases like 'Kod zabezpieczający to' or 'security code is'. Example: ca7f0e63beecf409477930c35515dd0f"
                    }
                },
                "required": ["packageid", "destination", "code"]
            }
        }
    }
]
system_prompt = """You are a helpful data analyst working in railway logistics. Your job is to assist the operator in managing and redirecting packages based on their requests. You have access to two tools: check_package and redirect_package, which allow you to check the status of a package and redirect it to a new destination, respectively."""
messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": f"""{msg}"""}
]
chat_response = client.chat.completions.create(
    model="gpt-4o-mini",
    max_tokens=2000,
    messages=messages,
    tools=tools,
    tool_choice="auto"
)

response_message = chat_response.choices[0].message


person_data_json = {
  "apikey": api_key_ai_devs_4_api,
  "task": "sendit",
  "answer": {
    "declaration": "tutaj-wstaw-caly-tekst-deklaracji"
  }
}

print("\nSending POST request to https://hub.ag3nts.org/verify...")
try:
    verify_response = requests.post("https://hub.ag3nts.org/verify", json=person_data_json)
    print(f"Status Code: {verify_response.status_code}")
    print(f"Response: {verify_response.text}")
except Exception as e:
    print(f"Error sending request: {e}")


end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")




