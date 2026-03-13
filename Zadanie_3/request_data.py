import json
import requests
from pathlib import Path

request_data = {
  "sessionID": "Testowy ID sesji",
  "msg": "Dowolna wiadomość wysłana przez operatora systemu"
}

print("\nSending POST request to http://localhost:3000 with the following JSON schema:")
try:
    verify_response = requests.post("http://localhost:3000", json=request_data)
    print(f"Status Code: {verify_response.status_code}")
    print(f"Response: {verify_response.text}")
except Exception as e:
    print(f"Error sending request: {e}")