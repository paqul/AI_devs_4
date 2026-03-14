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
from time import sleep

# {
#   "apikey": "tutaj-twoj-klucz",
#   "task": "railway",
#   "answer": {
#     "action": "help"
#   }
# }

# server_url = f"http://localhost:{port}"
# server_url = "https://hypersuggestible-postnodal-jeffrey.ngrok-free.dev"

person_data_json = {
  "apikey": api_key_ai_devs_4_api,
  "task": "railway",
  "answer": {
    "action": "help",
  }
}

print("\nSending POST request to https://hub.ag3nts.org/verify...")
try:
    verify_response = requests.post("https://hub.ag3nts.org/verify", json=person_data_json)

    while verify_response.status_code == 503:
      print(f"Status Code: {verify_response.status_code}")
      print(f"Response: {verify_response.text}")
      sleep(10)
    else:
      print(f"Status Code: {verify_response.status_code}")
      print(f"Response: {verify_response.text}")
except Exception as e:
    print(f"Error sending request: {e}")


#####
#### corect answer:
correct_response = {
    "ok": true,
    "action": "help",
    "help": {
        "actions": [
            {
                "action": "help",
                "requires": [],
                "optional": [],
                "about": "Show available actions and parameters."
            },
            {
                "action": "reconfigure",
                "requires": [
                    "route"
                ],
                "optional": [],
                "about": "Enable reconfigure mode for the given route."
            },
            {
                "action": "getstatus",
                "requires": [
                    "route"
                ],
                "optional": [],
                "about": "Get current status for the given route."
            },
            {
                "action": "setstatus",
                "requires": [
                    "route",
                    "value"
                ],
                "optional": [],
                "about": "Set route status while in reconfigure mode.",
                "allowed_values": [
                    "RTOPEN",
                    "RTCLOSE"
                ]
            },
            {
                "action": "save",
                "requires": [
                    "route"
                ],
                "optional": [],
                "about": "Exit reconfigure mode for the given route."
            }
        ],
        "route_format": "[a-z]-[0-9]{1,2} (case-insensitive)",
        "status_values": {
            "RTOPEN": "open",
            "RTCLOSE": "close"
        },
        "notes": [
            "To change status of the road, you must first set it to \"reconfigure\" mode."
        ]
    }
}
#####





end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")




