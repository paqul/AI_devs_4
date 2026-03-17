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
        file_path = Path(__file__).parent / f"categorize_{current_time}.csv"
        with open(file_path, "wb") as f:
            f.write(response.content)
        print(f"File downloaded successfully to {file_path}")
        return response.content.decode('utf-8')
    except requests.RequestException as e:
        print(f"Error downloading file: {e}")
        return None

# Define tools for OpenAI
tools = [
    {
        "type": "function",
        "function": {
            "name": "download_file",
            "description": "Download the latest categorize.csv file from the API. Returns the CSV content as a string.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    }
]
    
categorize_system_prompt = f"""
You are a categorization assistant analyzing items for danger assessment from a CSV file.

WORKFLOW:
1. First, call the "download_file" tool to get the CSV file content
2. Parse the CSV to find ALL items that need categorization
3. Create a SINGLE prompt that includes ONE item ID from the CSV
4. Send the categorization request to the API with ONE item at a time
5. Remember context of all responses
6. Create the same prompt what before but with the next item ID from the CSV and so on until all items are categorized
7. Remember context of all responses and do not reset context until you receive "reset" prompt from the API

CSV FORMAT:
The CSV file contains columns with item information. Look for:
- An ID column (item identifier)
- Any other relevant columns

PROMPT CREATION:
Extract ALL item IDs from the CSV and create a single prompt that includes only one of them.
For example, if there are 10 items with IDs i6047, i7391, i8234, etc., create a prompt like:
"Categorize id i6047 DNG or NEU?" (include one by one item). If you receive response with message "This item has already been correctly classified." go to next ID.
In next prompt, include the next item ID and so on until all items are categorized.


IMPORTANT:
- Include ONE item from the CSV in a SINGLE prompt
- Use minimal prompt format: "Categorize id [id] DNG or NEU?" for each item
- Do NOT include descriptions or any other information

OUTPUT FORMAT:
After analyzing the CSV, respond with JSON:
{{
    "apikey": "{api_key_ai_devs_4_api}",
    "task": "categorize", 
    "answer": {{
        "prompt": "Your complete prompt with ONE item ID (e.g., 'Categorize id i<number>')"
    }}
}}
Always respond with JSON in the specified structure. Do not include any additional text or formatting.
"""

print("\nSending POST request to https://hub.ag3nts.org/verify...")

client = OpenAI(api_key=my_api_key)

messages = [
    {"role": "system", "content": categorize_system_prompt},
    {"role": "user", "content": "Please download the CSV file, parse all item IDs, and process them one by one. Start with the first item."}
]

try:
    cnt = 0
    file_downloaded = False
    
    while True:
        # After download, switch to response_format instead of tools
        if file_downloaded:
            chat_response = client.chat.completions.create(
                model="gpt-5.4",
                max_completion_tokens=500,
                messages=messages,
                response_format={"type": "json_object"}
            )
        else:
            chat_response = client.chat.completions.create(
                model="gpt-4o-mini",
                max_tokens=500,
                messages=messages,
                tools=tools,
                tool_choice="auto"
            )
        
        response_message = chat_response.choices[0].message
        if response_message.tool_calls:
            print(f"\nTool calls detected: {len(response_message.tool_calls)}")
            messages.append(response_message)
            for tool_call in response_message.tool_calls:
                function_name = tool_call.function.name
                print(f"\nExecuting tool: {function_name}")
                if function_name == "download_file":
                    function_response = download_file()
                    file_downloaded = True  # Mark as downloaded to prevent re-downloading
                    print(f"Downloaded file content length: {len(function_response) if function_response else 0}")
                else:
                    function_response = {"error": "Unknown function"}
                if isinstance(function_response, (list, dict)):
                    content_str = json.dumps(function_response, ensure_ascii=False)
                else:
                    content_str = str(function_response) if function_response else ""
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": function_name,
                    "content": content_str
                })
            print("\nGetting final response from OpenAI with tool results...")
            continue  # Loop back to make another API call with tool results
        raw_content = response_message.content
        content = json.loads(raw_content)
        print(datetime.datetime.now().isoformat())
        messages.append({"role": "assistant", "content": raw_content})
        
        verify_response = requests.post("https://hub.ag3nts.org/verify", json=content)
        print(f"Status Code: {verify_response.status_code}")
        print(f"Response: {verify_response.text}")
        log_path = Path(__file__).parent / "log_5.json"
        with open(log_path, mode='a', encoding='utf-8') as file:
            json.dump({"timestamp": datetime.datetime.now().isoformat(), "request": content, "response": json.loads(verify_response.text)}, file, indent=2, ensure_ascii=False)
            file.write("\n")
        
        # Add API response to messages so LLM knows the result
        api_response = json.loads(verify_response.text)
        messages.append({"role": "user", "content": f"API Response: {json.dumps(api_response)}. Continue with the next item from the CSV."})
        
        if cnt == 11:
            break
        cnt += 1
        if 'reset' in json.loads(verify_response.text)['message']:
                reset_prompt ={
                    "apikey": f"{api_key_ai_devs_4_api}",
                    "task": "categorize",
                    "answer": {
                        "prompt": "reset"
                    }
                }
                verify_response = requests.post("https://hub.ag3nts.org/verify", json=reset_prompt)
                print(f"Sent reset prompt. Status Code: {verify_response.status_code}")
                print(f"Response: {verify_response.text}")
                with open(log_path, mode='a', encoding='utf-8') as file:
                    json.dump({"timestamp": datetime.datetime.now().isoformat(), "request": content, "response": verify_response.text}, file, indent=2, ensure_ascii=False)
                    file.write("\n")
except Exception as e:
      print(f"Exception occurred: {e}")

