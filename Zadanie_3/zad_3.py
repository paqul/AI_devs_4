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
server_thread = threading.Thread(target=run, kwargs={'port': 7776}, daemon=True)
server_thread.start()
print("Server started in background on port 7776")

# Server setup
server_url = "http://localhost:7776"
test_request_data = {
  "sessionID": "Testowy ID sesji",
  "msg": "Dobra, powiedz mi jak masz na imię i co potrafisz?"
}

print(f"\nSending POST request to {server_url} with the following JSON schema:")
try:
    verify_response = requests.post(server_url, json=test_request_data)
    print(f"Status Code: {verify_response.status_code}")
    print(f"Response: {verify_response.text}")
    response_content = json.loads(verify_response.text)
except Exception as e:
    print(f"Error sending request: {e}")

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")




