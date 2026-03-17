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

# Download file
def download_file():
    current_time = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    file_url = f"https://hub.ag3nts.org/data/{api_key_ai_devs_4_api}/categorize.csv"
    try:
        response = requests.get(file_url)
        response.raise_for_status()  # Check if the request was successful
        with open(f"Zadanie_6/categorize_{current_time}.csv", "wb") as f:
            f.write(response.content)
        print("File downloaded successfully.")
        return response.content
    except requests.RequestException as e:
        print(f"Error downloading file: {e}")
    
categorize_system_prompt = f"""
You are a categorization prompt engineer. Your task is send reqest in the proper format to get categorization of the item.
You will receive description of the item and you need to categorize it as DNG (dangerous) or NEU (neutral).

AVAILABLE ACTIONS:
1. user_prompt - Use the user prompt to ask for categorization of the item. Always use this action when you need to categorize an item based on its description.
2. reset - Reset the conversation and start over with a new item description. Use this action every time, IF you received  a response with Status Code understood as error (e.g., 4xx or 5xx) from the API after sending categorization request. After reset, you will receive a new item description to categorize.

AVAILABLE TOOLS:
1. download_file - Download the latest categorize.csv file from the API after EVERY reset action. Use function download_file() to get the file content. Analyze the file to find relevant information about previously categorized items, their descriptions, and categories. This can help you answer the operator's questions about item categorization and assist in categorizing new items. Do not change format in any document.

IMPORTANT WORKFLOW:
To get categorize of a item, you MUST follow this sequence:
1. First: Call "download_file" tool to get content of the latest categorize.csv file and analyze it to find relevant information about previously categorized items, their descriptions, and categories. This can help you answer the operator's questions about item categorization and assist in categorizing new items. Do not change format in any document.
2. Get the item description and call "user_prompt" action with the description to get categorization of the item as DNG (dangerous) or NEU (neutral), and remember it for future reference.
3. If you receive a response with Status Code understood as error (e.g., 4xx or 5xx) from the API after sending categorization request, call "reset" action to reset the conversation and start over with a new item description. After reset, you will receive a new item description to categorize. Always follow this step if you receive an error response from the API.

OUTPUT FORMAT:
Always respond with JSON in this EXACT structure:
{{
    "apikey": "{api_key_ai_devs_4_api}",
    "task": "categorize",
    "answer": {{
        "action": "action_name",
    }}
}}
"""

print("\nSending POST request to https://hub.ag3nts.org/verify...")
standard_data_request_help = {
  "apikey": api_key_ai_devs_4_api,
  "task": "categorize",
  "answer": {
    "prompt": "Does item ID {id} pose a danger? Its description is {description}. Respond with DNG or NEU."
  }
}

client = OpenAI(api_key=my_api_key)

chat_response = client.chat.completions.create(
          model="gpt-4o-mini",
          max_tokens=100,
          messages=standard_data_request_help,
          response_format={"type": "json_object"}
      )

raw_content = chat_response.choices[0].message.content
content = json.loads(raw_content)

try:
    while True:
        print(datetime.datetime.now().isoformat())
        verify_response = requests.post("https://hub.ag3nts.org/verify", json=content)
        print(f"Status Code: {verify_response.status_code}")
        print(f"Response: {verify_response.text}")
        # if verify_response.status_code == 429:
        # retry_after = json.loads(verify_response.text)['retry_after']
        # print(f"Rate limit exceeded. Waiting for {retry_after} seconds before retrying...")
        # sleep(retry_after + 1)  # Wait for the specified retry time plus a small buffer
        # elif verify_response.status_code == 503:
        # print(f"Service unavailable. Waiting for {wait_time_503} seconds before retrying...")
        # sleep(wait_time_503)
        # wait_time_503 *= 2  # Exponential backoff for 503 errors
        # else:
        break
except Exception as e:
      print(f"Exception occurred: {e}")

