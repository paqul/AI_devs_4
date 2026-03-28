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
# from api_key_openai import gemini_api_key
import datetime

# {
#   "request": "{\"message\":\"ECCS-f94910fd4c2c2b561b7533eefe365d2f\"}",
#   "response": {
#     "code": -965,
#     "message": "Invalid confirmation format. Use 40 hex chars with optional \"ECCS-\" prefix."
#   }
# }

# msg = json.loads(messages)
"""ECCS-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"""
request = {
        "apikey": api_key_ai_devs_4_api,
        "task": "firmware",
        "answer": {
            "confirmation": "f94910fd4c2c2b561b7533eefe365d2f"
            }
        }

submit_response = requests.post("https://hub.ag3nts.org/verify", json=request)
print(submit_response.text)

reboot_request = {
        "apikey": api_key_ai_devs_4_api,
        "cmd": 'reboot'
        }
submit_response = requests.post("https://hub.ag3nts.org/api/shell", json=reboot_request)
print(submit_response.text)
print("END SCRIPT")