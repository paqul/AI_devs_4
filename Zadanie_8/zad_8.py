import sys
import json
import csv
import time
import datetime
import requests
from pathlib import Path
import threading
import re
start_time = time.time()
sys.path.append(str(Path(__file__).parent.parent))

from openai import OpenAI
from api_key_openai import my_api_key
from api_key_openai import api_key_ai_devs_4_api
from api_key_openai import port
from api_key_openai import session_id
from time import sleep
import tiktoken



# def count_tokens_messages(messages, model="gpt-4"):
#     try:
#         encoding = tiktoken.encoding_for_model(model)
#     except KeyError:
#         encoding = tiktoken.get_encoding("cl100k_base")
#     tokens_per_message = 3  # Every message follows <|start|>{role/name}\n{content}<|end|>\n
#     tokens_per_name = 1  # If there's a name, the role is omitted
#     num_tokens = 0
#     for message in messages:
#         num_tokens += tokens_per_message
#         for key, value in message.items():
#             num_tokens += len(encoding.encode(value))
#             if key == "name":
#                 num_tokens += tokens_per_name
#     num_tokens += 3  # Every reply is primed with <|start|>assistant<|message|>
#     return num_tokens

# Download file
def download_file():
    current_time = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    file_url = f"https://hub.ag3nts.org/data/{api_key_ai_devs_4_api}/failure.log"
    try:
        response = requests.get(file_url)
        response.raise_for_status()  # Check if the request was successful
        file_path = Path(__file__).parent / f"failure_{current_time}.log"
        with open(file_path, "wb") as f:
            print("Amounts of lines: ", len(response.content.decode('utf-8').splitlines()))
            f.write(response.content)
        print(f"File downloaded successfully to {file_path}")
        return response.content.decode('utf-8')
    except requests.RequestException as e:
        print(f"Error downloading file: {e}")
        return None

def search_file(file_content=None, looking_content=None):
    text = ""
    if file_content is None:
        file_content = download_file()
    lines = file_content.splitlines()
    for line in lines:
        splited_line = re.split(r'\[|\] \[|\] ', line)
        splited_line = [s for s in splited_line if s]
        if looking_content.lower() in splited_line[2].lower() and ("ERRO" in splited_line[1] or "WARN" in splited_line[1] or "CRIT" in splited_line[1]):
        # if looking_content.lower() in splited_line[2].lower():
            print(f"Found line with content '{line}'")
            text += line + "\n"
    return text

def count_tokens(text, model="gpt-4"):
    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    tokens = encoding.encode(text)
    return len(tokens)

mlines = search_file(looking_content="pump")
print(mlines)



x = count_tokens(mlines, "gpt-4o-mini")
print(x)

tools = [
    {
        "type": "function",
        "function": {
            "name": "download_file",
            "description": "Download the latest failure.log file from the API. Returns the log content as a string.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    }
]

### Format leveel ###
# [2026-03-20 21:25:10] [ERRO] STMTURB12 feedback loop exceeded correction budget. Thermal conversion rate is reduced.
# [2026-03-20 21:25:36] [ERRO] FIRMWARE validation queue returned nonblocking fault set. Runtime proceeds in constrained mode.
# [2026-03-20 21:26:02] [INFO] Reservoir telemetry from WTANK07 updated. Fill estimate remains under observation.
# [2026-03-20 21:26:28] [CRIT] ECCS8 cannot remove heat with the current WTANK07 volume. Reactor protection initiates critical stop.
# [2026-03-20 21:26:55] [WARN] Fill trajectory in WTANK07 is slower than expected. Cooling reserve may become constrained.
        
failure_system_prompt = f"""
You are a log analysis assistant analyzing entrys in logs.

WORKFLOW:
1. First, call the "download_file" tool to get the log file content
2. Parse the log to find ALL entries that need analysis
3. Create a SINGLE prompt that includes ONE log entry from the file
4. Send the analysis request to the API with ONE entry at a time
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
    {"role": "system", "content": failure_system_prompt},
    {"role": "user", "content": "Please download the log file, parse all entries, and process them one by one. Start with the first entry."}
]




if 'reset' in json.loads(verify_response.text)['message']:
        verify_prompt = {
        "apikey": "tutaj-twój-klucz",
        "task": "failure",
        "answer": {
            "logs": "[2026-02-26 06:04] [CRIT] ECCS8 runaway outlet temp. Protection interlock initiated reactor trip."
            "\\n[2026-02-26 06:11] [WARN] PWR01 input ripple crossed warning limits."
            "\\n[2026-02-26 10:15] [CRIT] WTANK07 coolant below critical threshold. Hard trip initiated."
        }
        }
        verify_response = requests.post("https://hub.ag3nts.org/verify", json=verify_prompt)
        print(f"Sent reset prompt. Status Code: {verify_response.status_code}")
        print(f"Response: {verify_response.text}")
        with open(log_path, mode='a', encoding='utf-8') as file:
            json.dump({"request": content, "response": verify_response.text}, file, indent=2, ensure_ascii=False)
            file.write("\n")