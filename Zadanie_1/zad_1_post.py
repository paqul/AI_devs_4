import requests

# Your data to send
data = {
    "apikey": "your-api-key",
    "task": "people",
    "answer": [
        # your people array
    ]
}

# Send POST request
response = requests.post("https://hub.ag3nts.org/verify", json=data)

# Check response
print(f"Status Code: {response.status_code}")
print(f"Response: {response.json()}")