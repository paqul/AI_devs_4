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
number_of_test = 4
retry_after = 40
wait_time_503 = 5
file_path = Path(__file__).parent / "responses_messages" / f"responses_messages_{number_of_test}.json"

# Create directory if it doesn't exist
file_path.parent.mkdir(exist_ok=True)

while cnt <= 60:
  if "{FLG:" in {verify_response.text}:
    break
  
  # Read previous responses to determine next action
  previous_responses = ""
  if file_path.exists():
    with open(file_path, 'r', encoding='utf-8') as f:
        previous_responses = f.read()
        print(f"Previous responses loaded from file")
  
  cnt += 1
  
  user_prompt = f"""Your task: Open route {route_code} following the 3-step workflow (reconfigure -> setstatus -> save).

Step 1: Check what has already been done by analyzing previous API responses below.
Step 2: Determine the NEXT action needed to complete the workflow.
Step 3: Generate the appropriate API call for that next action.

Previous API responses (if any):
{previous_responses if previous_responses else "No previous responses - start with 'reconfigure' action"}

Based on the previous responses, generate the NEXT action in the workflow to open route {route_code}."""

  messages = [
      {"role": "system", "content": railway_system_prompt},
      {"role": "user", "content": user_prompt}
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
        if verify_response.status_code == 429:
          retry_after = json.loads(verify_response.text)['retry_after']
          print(f"Rate limit exceeded. Waiting for {retry_after} seconds before retrying...")
          sleep(retry_after)
        elif verify_response.status_code == 503:
          retry_after = json.loads(verify_response.text)['retry_after']
          print(f"Service unavailable. Waiting for {wait_time_503} seconds before retrying...")
          sleep(wait_time_503)
          wait_time_503 *= 2  # Exponential backoff for 503 errors
      else:
        break
  except Exception as e:
      print(f"Passed Status: {e}")
      print(f"Status Code: {verify_response.status_code}")
      print(f"Response: {verify_response.text}")
      file_path = Path(__file__).parent / "responses_messages" / f"responses_messages_{number_of_test}.json"
      file_path.parent.mkdir(exist_ok=True)
      if file_path.exists():
          with open(file_path, 'r', encoding='utf-8') as f:
              try:
                  responses = json.load(f)
              except:
                  responses = []
      else:
          responses = []
      try:
          response_data = json.loads(verify_response.text)
      except:
          response_data = verify_response.text
      entry = {
          "timestamp": datetime.datetime.now().isoformat(),
          "request": content,
          "response": response_data
      }
      responses.append(entry)
      with open(file_path, 'w', encoding='utf-8') as f:
          json.dump(responses, f, indent=2, ensure_ascii=False)

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")