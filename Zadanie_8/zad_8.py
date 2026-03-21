import sys
import json
import csv
import time
import datetime
import requests
from pathlib import Path
import threading
import re
from openai import OpenAI
from api_key_openai import my_api_key
from api_key_openai import api_key_ai_devs_4_api
from api_key_openai import port
from api_key_openai import session_id
from time import sleep
import tiktoken
start_time = time.time()
sys.path.append(str(Path(__file__).parent.parent))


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
            "name": "search_file",
            "description": "Search the latest failure.log file from the API for specific content. Returns the matching log entries as a string.",
            "parameters": {
                "type": "object",
                "properties": {
                    "looking_content": {
                        "type": "string",
                        "description": "The content to search for in the log file"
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
You are a log analysis assistant analyzing entrys in logs.
Build Context from log entries and analyze them one by one and REMEMBER it.

You have access to the following tools:
1. search_file: Search the latest failure.log file from the API for specific content. Returns the matching log entries as a string.
2. count_tokens: Count the number of tokens in a given text using the specified model.
3. create_prompt_for_llm: Create a prompt for the LLM based on the given log entry.

OUTPUT FORMAT:
use create_prompt_for_llm tool, snend the prompt to the API and respond with JSON in the specified structure:
"prompt", because create_prompt_for_llm tool already creates the prompt for you, so just send it to the API and respond with JSON.
Always respond with JSON in the specified structure. Do not include any additional text or formatting.
"""

client = OpenAI(api_key=my_api_key)

messages = [
    {"role": "system", "content": failure_system_prompt},
    {"role": "user", "content": "Use availale tools to analyze the log entries and create prompts for the LLM. Answer for requirement from reposnse from API and remember context of all responses."}
]

cnt = 0
while True:
    chat_response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=1500,
        messages=messages,
        tools=tools,
        tool_choice="auto"
    )
    response_message = chat_response.choices[0].message

    often_tool_calls = response_message.tool_calls
    if often_tool_calls:
        print(f"\nTool calls detected: {len(often_tool_calls)}")
        messages.append(response_message)
        for tool_call in often_tool_calls:
            function_name = tool_call.function.name
            print(f"\nExecuting tool: {function_name}")
            if function_name == "search_file":
                function_response = search_file(looking_content="pump")
                tool_call_response = {
                    "type": "tool_response",
                    "tool_response": {
                        "name": function_name,
                        "response": function_response
                    }
                }
                messages.append(tool_call_response)
            elif function_name == "count_tokens":
                text_to_count = tool_call.arguments.get("text", "")
                model_to_use = tool_call.arguments.get("model", "gpt-4o-mini")
                token_count = count_tokens(text=text_to_count, model=model_to_use)
                tool_call_response = {
                    "type": "tool_response",
                    "tool_response": {
                        "name": function_name,
                        "response": token_count
                    }
                }
                messages.append(tool_call_response)
            elif function_name == "create_prompt_for_llm":
                log_entry = tool_call.arguments.get("log_entry", "")
                prompt_for_llm = create_prompt_for_llm(log_entry=log_entry)
                tool_call_response = {
                    "type": "tool_response",
                    "tool_response": {
                        "name": function_name,
                        "response": prompt_for_llm
                    }
                }
                messages.append(tool_call_response)

        # raw_content = response_message.content
        # content = json.loads(raw_content)
        # print(datetime.datetime.now().isoformat())
        # messages.append({"role": "assistant", "content": raw_content})
    if cnt == 8:
        break

verify_response = requests.post("https://hub.ag3nts.org/verify", json=messages)
print(f"Sent reset prompt. Status Code: {verify_response.status_code}")
print(f"Response: {verify_response.text}")
with open("First_test_task8.json", mode='a', encoding='utf-8') as file:
    json.dump({"request": messages, "response": verify_response.text}, file, indent=2, ensure_ascii=False)
    file.write("\n")


end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")
