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

### First Help request to the API
try:
  print("\nSending POST request to https://hub.ag3nts.org/verify...")
  standard_data_request_help = {
  "apikey": api_key_ai_devs_4_api,
  "task": "railway",
  "answer": {
    "action": "help",
  }}
  verify_response = requests.post("https://hub.ag3nts.org/verify", json=standard_data_request_help)
  while verify_response.status_code == 503:
    print(f"Status Code: {verify_response.status_code}")
    print(f"Response: {verify_response.text}")
    sleep(10)
  else:
    print(f"Status Code: {verify_response.status_code}")
    print(f"Response: {verify_response.text}")
except Exception as e:
    print(f"Error sending request: {e}")
### End of help request to the API


### Second selected request to the API
client = OpenAI(api_key=my_api_key)
route_code = "X-01"
railway_system_prompt = f"""You are a railway system controller assistant. Your task is to analyze requests and generate proper API calls.

AVAILABLE ACTIONS:
1. help - Show available actions and parameters
   - Requires: []
   
2. reconfigure - Enable reconfigure mode for the given route
   - Requires: ["route"]
   
3. getstatus - Get current status for the given route
   - Requires: ["route"]
   
4. setstatus - Set route status while in reconfigure mode
   - Requires: ["route", "value"]
   - Allowed values: ["RTOPEN", "RTCLOSE"]
   - RTOPEN = open the route
   - RTCLOSE = close the route
   
5. save - Exit reconfigure mode for the given route
   - Requires: ["route"]

ROUTE FORMAT: [a-z]-[0-9]{{1,2}} (case-insensitive, e.g., a-1, b-12, z-5)

IMPORTANT WORKFLOW:
To change status of a route, you MUST follow this sequence:
1. First: Call "reconfigure" action with the route
2. Then: Call "setstatus" action with route and value (RTOPEN or RTCLOSE)
3. Finally: Call "save" action with the route to apply changes

OUTPUT FORMAT:
Always respond with JSON in this EXACT structure:
{{
    "apikey": "{api_key_ai_devs_4_api}",
    "task": "railway",
    "answer": {{
        "action": "action_name",
        "route": "route_code",
        "value": "RTOPEN or RTCLOSE (only for setstatus)"
    }}
}}

For help action, only include "action" field in answer object.
"""
cnt = 0
retry_after = 40
while cnt <= 10:
  if "{FLG:" in {verify_response.text}:
    break
  cnt += 1
  messages = [
      {"role": "system", "content": railway_system_prompt},
      {"role": "user", "content": f"Try to open route {route_code} following the workflow. Start by calling the first action."}
  ]
  chat_response = client.chat.completions.create(
          model="gpt-4o-mini",
          max_tokens=2000,
          messages=messages,
          response_format={"type": "json_object"}
      )
  raw_content = chat_response.choices[0].message.content
  content = json.loads(raw_content)
  try:
    while True:
      verify_response = requests.post("https://hub.ag3nts.org/verify", json=content)
      if str(json.loads(verify_response.text)['code']).startswith("-"):
        print(f"Status Code: {verify_response.status_code}")
        print(f"Response: {verify_response.text}")
        retry_after = json.loads(verify_response.text)['retry_after']
        print(f"Rate limit exceeded. Waiting for {retry_after} seconds before retrying...")
        sleep(retry_after)
      else:
        break
  except Exception as e:
      print(f"Passed Status: {e}")
      print(f"Status Code: {verify_response.status_code}")
      print(f"Response: {verify_response.text}")
      with open("Zadanie_5\\responses_messages.json", 'a+', encoding='utf-8') as f:
          json.dump({"response": verify_response.text}, f, indent=2, ensure_ascii=False)

### End of help request to the API

# return_test = {
#   "apikey": "[AIDEVS_API_KEY_REDACTED]",
#   "task": "railway",
#   "answer": {
#     "action": "reconfigure",
#     "route": "x-01"
#     }}
#             {
#                 "action": "setstatus",
#                 "requires": [
#                     "route",
#                     "value"
#                 ],
#                 "optional": [],
#                 "about": "Set route status while in reconfigure mode.",
#                 "allowed_values": [
#                     "RTOPEN",
#                     "RTCLOSE"
#                 ]
#             },










# verify_response = requests.post("https://hub.ag3nts.org/verify", json=test)
# print(f"Status Code: {verify_response.status_code}")
# print(f"Response: {verify_response.text}")









#####
#### corect answer:
# correct_response = {
#     "ok": true,
#     "action": "help",
#     "help": {
#         "actions": [
#             {
#                 "action": "help",
#                 "requires": [],
#                 "optional": [],
#                 "about": "Show available actions and parameters."
#             },
#             {
#                 "action": "reconfigure",
#                 "requires": [
#                     "route"
#                 ],
#                 "optional": [],
#                 "about": "Enable reconfigure mode for the given route."
#             },
#             {
#                 "action": "getstatus",
#                 "requires": [
#                     "route"
#                 ],
#                 "optional": [],
#                 "about": "Get current status for the given route."
#             },
#             {
#                 "action": "setstatus",
#                 "requires": [
#                     "route",
#                     "value"
#                 ],
#                 "optional": [],
#                 "about": "Set route status while in reconfigure mode.",
#                 "allowed_values": [
#                     "RTOPEN",
#                     "RTCLOSE"
#                 ]
#             },
#             {
#                 "action": "save",
#                 "requires": [
#                     "route"
#                 ],
#                 "optional": [],
#                 "about": "Exit reconfigure mode for the given route."
#             }
#         ],
#         "route_format": "[a-z]-[0-9]{1,2} (case-insensitive)",
#         "status_values": {
#             "RTOPEN": "open",
#             "RTCLOSE": "close"
#         },
#         "notes": [
#             "To change status of the road, you must first set it to \"reconfigure\" mode."
#         ]
#     }
# }
#####


end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")




