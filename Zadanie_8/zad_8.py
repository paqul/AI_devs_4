import sys
import time
from pathlib import Path
start_time = time.time()
sys.path.append(str(Path(__file__).parent.parent))
import json
import csv
import datetime
import requests
import threading
import re
from openai import OpenAI
from api_key_openai import my_api_key
from api_key_openai import api_key_ai_devs_4_api
from api_key_openai import port
from api_key_openai import session_id
from time import sleep
import tiktoken

final_request_content = []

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
        return "No file content provided"
    if looking_content is None:
        return "No search term provided"
    
    lines = file_content.splitlines()
    for line in lines:
        splited_line = re.split(r'\[|\] \[|\] ', line)
        splited_line = [s for s in splited_line if s]
        # if looking_content.lower() in splited_line[2].lower():
        if looking_content.lower() in splited_line[2].lower() and ("ERRO" in splited_line[1] or "WARN" in splited_line[1] or "CRIT" in splited_line[1]):
            text += line + "\n"
            log_without_timestamp = line[22:]  # Skip "[2026-03-20 21:25:10] " part for comparison
            if log_without_timestamp not in [entry[22:] for entry in final_request_content]:
                final_request_content.append(line)  # Store full line including timestamp
                print(f"FINAL REQUEST CONTENT:Found line with content '{line}'")
    if len(final_request_content) > 60:
        text = "\n".join(final_request_content[-40:])  # Keep only the last 50 unique entries
        return text
    else:
        return text

def count_tokens(text, model="gpt-4"):
    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    tokens = encoding.encode(text)
    return len(tokens)

def create_prompt_for_llm(log_entry):
    entry_prompt = ""
    prompt  = {
        "apikey": f"{api_key_ai_devs_4_api}",
        "task": "failure",
        "answer": {
            "logs": f"{log_entry}"
        }
        }
    return prompt

tools = [
    {
        "type": "function",
        "function": {
            "name": "download_file",
            "description": "Download the failure.log file from the API and return its contents as a string.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_file",
            "description": "Search the downloaded failure.log file for specific keywords or phrases. Returns ONLY critical log entries (ERRO, WARN, CRIT levels) - INFO messages are filtered out. The log file is already downloaded and stored - just provide the search term.",
            "parameters": {
                "type": "object",
                "properties": {
                    "looking_content": {
                        "type": "string",
                        "description": "Keyword or phrase to search for (e.g., 'pump', 'reactor', 'coolant', 'temperature', 'power')"
                    }
                },
                "required": ["looking_content"]
            }
        }
    },
        {
        "type": "function",
        "function": {
            "name": "count_tokens",
            "description": "Count the number of tokens in a given text using the specified model.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "The text to count tokens for"
                    },
                    "model": {
                        "type": "string",
                        "description": "The model to use for tokenization (e.g., 'gpt-4', 'gpt-4o-mini')",
                        "default": "gpt-4o-mini"
                    }
                },
                "required": ["text"]
            }
        }
    },
            {
        "type": "function",
        "function": {
            "name": "create_prompt_for_llm",
            "description": "Create a prompt for the LLM based on the given log entry.",
            "parameters": {
                "type": "object",
                "properties": {
                    "log_entry": {
                        "type": "string",
                        "description": "The log entry or entries to create a prompt for"
                    }
                },
                "required": ["log_entry"]
            }
        }
    }
]

### Format leveel ###
# [2026-03-20 21:25:10] [ERRO] STMTURB12 feedback loop exceeded correction budget. Thermal conversion rate is reduced.
# [2026-03-20 21:25:36] [ERRO] FIRMWARE validation queue returned nonblocking fault set. Runtime proceeds in constrained mode.

        
failure_system_prompt = f"""
You are a log analysis assistant analyzing entries in logs.

You have access to the following tools:
1. download_file: Download the latest failure.log file - call this ONCE at the start
2. search_file: Search the downloaded log for keywords - returns ONLY critical logs (ERRO/WARN/CRIT, no INFO)
3. count_tokens: Count tokens in text
4. create_prompt_for_llm: Create API prompt based on log entries

WORKFLOW:
1. Call download_file() once
2. Call search_file multiple times with different keywords (reactor, pump, coolant, temperature, power, trip, critical, etc.)
3. Analyze results and search for additional terms as needed
4. Create final prompt with ALL critical log entries using create_prompt_for_llm()
5. AFTER submitting, you'll receive API feedback - react to it!
   - If API says "need more logs", search for more specific keywords
   - If API gives hints about what's missing, search for those terms
   - If API says "success", you're done

IMPORTANT: 
- search_file automatically filters to ERRO/WARN/CRIT only (no INFO logs)
- Choose search keywords dynamically based on API feedback
- Read API responses carefully and adjust your search strategy
"""

client = OpenAI(api_key=my_api_key)

messages = [
    {"role": "system", "content": failure_system_prompt},
    {"role": "user", "content": """Analyze the failure log:
    1. Download the log file
    2. Search for critical failure keywords (reactor, pump, coolant, temperature, power, etc.)
    3. Find all relevant error entries
    4. Create the final prompt with all critical logs
    
    Choose search terms intelligently based on what you discover in the logs.
    """}
]

downloaded_file_content = None
cnt = 0
while True:
    print(f"ITERATION {cnt}...")
    chat_response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=9000,
        messages=messages,
        tools=tools,
        tool_choice="auto"
    )
    
    response_message = chat_response.choices[0].message
    often_tool_calls = response_message.tool_calls
    if response_message.content:
        print(f"\nAssistant response: {response_message.content}")
    elif often_tool_calls:
        print(f"\nTool calls detected: {len(often_tool_calls)}")
        messages.append(response_message)
        for tool_call in often_tool_calls:
            function_name = tool_call.function.name
            print(f"\nExecuting tool: {function_name}")
            if function_name == "download_file":
                function_response = download_file()
                tool_call_response = {
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": str(function_response)
                }
                messages.append(tool_call_response)
                downloaded_file_content = function_response
            elif function_name == "search_file":
                try:
                    args = json.loads(tool_call.function.arguments)
                except json.JSONDecodeError as e:
                    print(f"  ⚠ JSON decode error: {e}")
                    print(f"  Arguments preview: {tool_call.function.arguments[:200]}...")
                    tool_call_response = {
                        "tool_call_id": tool_call.id,
                        "role": "tool",
                        "name": function_name,
                        "content": "Error: Could not parse arguments."
                    }
                    messages.append(tool_call_response)
                    continue
                    
                looking_content = args.get("looking_content")
                print(f"  → LLM searching for: '{looking_content}'")
                
                if downloaded_file_content is None:
                    function_response = "Error: No file downloaded yet. Call download_file first."
                else:
                    function_response = search_file(downloaded_file_content, looking_content)
                    print(f"  → Found {len(function_response.splitlines()) if function_response else 0} lines")
                
                tool_call_response = {
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": str(function_response)
                }
                messages.append(tool_call_response)
            elif function_name == "count_tokens":
                args = json.loads(tool_call.function.arguments)
                text_to_count = args.get("text", "")
                model_to_use = args.get("model", "gpt-4o-mini")
                token_count = count_tokens(text=text_to_count, model=model_to_use)
                tool_call_response = {
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": str(token_count)
                }
                messages.append(tool_call_response)
            elif function_name == "create_prompt_for_llm":
                if tool_call.function.arguments[-1] != "}":
                    tool_call.function.arguments += '"}'
                args = json.loads(tool_call.function.arguments)
                log_entry = args.get("log_entry", "")
                token_cnt = count_tokens(log_entry, "gpt-4o-mini")
                print(f"  → Log entry size: {token_cnt} tokens ({len(log_entry)} chars)")
                if token_cnt > 10000:
                    print(f"  ⚠ WARNING: Log entry is very large ({token_cnt} tokens)!")
                prompt_for_llm = create_prompt_for_llm(log_entry=log_entry)
                tool_call_response = {
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": json.dumps(prompt_for_llm)
                }
                messages.append(tool_call_response)
                message_content = json.loads(tool_call_response.get("content", "{}"))
                verify_response = requests.post("https://hub.ag3nts.org/verify", json=message_content)
                print(f"\n📤 Sent to API. Status: {verify_response.status_code}")
                print(f"📥 API Response: {verify_response.text}")
                with open("Seventh_test_task8.json", mode='a', encoding='utf-8') as file:
                    json.dump({"request": message_content, "response": verify_response.text}, file, indent=2, ensure_ascii=False)
                    file.write("\n")
                api_feedback = verify_response.text
                messages.append({
                    "role": "user",
                    "content": f"API Response: {api_feedback}\n\nBased on this response, continue your analysis. If the API needs more specific logs, search for relevant keywords and create an updated prompt."
                })
    if cnt >= 15:
        print("Reached maximum iterations.")
        break
    cnt += 1

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")
