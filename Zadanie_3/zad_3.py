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

# from service import run
# server_thread = threading.Thread(target=run, kwargs={'port': 7776}, daemon=True)
# server_thread.start()
# print("Server started in background on port 7776")

# Server setup

# test_request_data = {
#   "sessionID": "Testowy ID sesji",
#   "msg": "podaj mi 20 różnych nazw kolorów w języku polskim"
# }

# print(f"\nSending POST request to {server_url} with the following JSON schema:")
# try:
#     test_request_data = {
#         "sessionID": "Testowy ID sesji",
#         "msg": "tak super! na początek tyle wystarczy!"
#     }
#     verify_response = requests.post(server_url, json=test_request_data)
#     print(f"Status Code: {verify_response.status_code}")
#     print(f"Response: {verify_response.text.encode('utf-8')}")
#     response_content = json.loads(verify_response.text)
# except Exception as e:
#     print(f"Error sending request: {e}")

server_url = f"http://localhost:{port}"
server_url = "https://hypersuggestible-postnodal-jeffrey.ngrok-free.dev"

person_data_json = {
  "apikey": api_key_ai_devs_4_api,
  "task": "proxy",
  "answer": {
    "url": server_url,
    "sessionID": session_id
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




