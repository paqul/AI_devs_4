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
    
    lines = file_content.splitlines()
    found_in_this_search = []
    for line in lines:
        splited_line = re.split(r'\[|\] \[|\] ', line)
        splited_line = [s for s in splited_line if s]
        if len(splited_line) >= 3 and ("ERRO" in splited_line[1] or "WARN" in splited_line[1] or "CRIT" in splited_line[1]):
            # If looking_content is provided, filter by it; otherwise return all critical logs
            if looking_content is None or looking_content == "" or looking_content.lower() in line.lower():
                # Check uniqueness based on message without timestamp
                log_without_timestamp = line[22:]  # Skip "[2026-03-20 21:25:10] " part for comparison
                if log_without_timestamp not in [entry[22:] for entry in final_request_content]:
                    final_request_content.append(line)  # Store full line including timestamp
                    found_in_this_search.append(line)
                    print(f"FINAL REQUEST CONTENT: Found line with content '{line}'")
    
    # Return the results found in this search
    text = "\n".join(found_in_this_search)
    return text if text else "No matching logs found."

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
            "description": "Search the downloaded failure.log file for keywords, phrases, or full sentences describing system malfunctions. Returns ONLY critical log entries (ERRO, WARN, CRIT levels) - INFO messages are filtered out. If no search term is provided, returns ALL critical logs.",
            "parameters": {
                "type": "object",
                "properties": {
                    "looking_content": {
                        "type": "string",
                        "description": "Optional: Keyword, phrase, or sentence fragment to search for. Can be single words (e.g., 'pump', 'reactor', 'coolant') OR descriptive phrases (e.g., 'feedback loop exceeded', 'transient disturbed', 'coolant below critical', 'ripple crossed warning'). Leave empty or omit to get ALL critical logs."
                    }
                },
                "required": []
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
2. search_file: Search for keywords OR FULL PHRASES describing malfunctions - returns ONLY critical logs (ERRO/WARN/CRIT, no INFO)
   - Can be called WITHOUT looking_content to get ALL critical logs
   - Can be called WITH specific terms/phrases to filter results
3. count_tokens: Count tokens in text
4. create_prompt_for_llm: Create API prompt based on log entries

WORKFLOW:
1. Call download_file() once
2. Call search_file() with no parameters to see ALL critical logs OR search with specific terms:
   - System components: 'ECCS', 'PWR', 'WTANK', 'STMTURB', 'pump', 'reactor', 'coolant'
   - Malfunction phrases: 'exceeded', 'disturbed', 'below critical', 'crossed warning', 'trip', 'fault', 'failure'
   - Full phrases: 'feedback loop exceeded', 'coolant below critical threshold'
3. Analyze results and search for additional terms/phrases as needed
4. Create final prompt with ALL critical log entries using create_prompt_for_llm()
5. AFTER submitting, you'll receive API feedback - react to it!
   - If API says "need more logs", search for more specific phrases
   - If API gives hints about what's missing, search for those exact terms
   - If API says "success", you're done

IMPORTANT: 
- search_file() with no parameters returns ALL critical logs - use this first to see what's available
- Then use specific phrases to filter if there's too much data
- Choose search terms dynamically based on API feedback
- NEVER remove all WARN logs - they can be critical for understanding issues, even if CRIT logs are more severe
- NEVER add to additonal numeration to any logs.
"""

client = OpenAI(api_key=my_api_key)

messages = [
    {"role": "system", "content": failure_system_prompt},
    {"role": "user", "content": """Analyze the failure log:
    1. Download the log file
    2. Search for system malfunctions using:
       - System component names (ECCS, PWR, WTANK, STMTURB, etc.)
       - Malfunction phrases (exceeded, disturbed, below critical, crossed warning, trip, fault, etc.)
    3. Find all relevant error entries
    4. Create the final prompt with all critical logs
    
    Use descriptive phrases like 'feedback loop exceeded' or 'coolant below critical' to find specific issues.
    Choose search terms intelligently based on what you discover in the logs.
    """}
]

downloaded_file_content = None
cnt = 0
while True:
    print(f"ITERATION {cnt}...")
    
    # Trim context if messages list gets too large (keep system, first user, and last 20 messages)
    if len(messages) > 25:
        print(f"  ⚠ Trimming context: {len(messages)} messages → keeping last 20 + system prompt")
        messages = [messages[0], messages[1]] + messages[-20:]
    
    try:
        chat_response = client.chat.completions.create(
            model="gpt-4o-mini",
            max_tokens=8000,  # Reduced to avoid rate limits
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )
    except Exception as e:
        if "rate_limit" in str(e).lower() or "429" in str(e):
            print(f"  ⚠ Rate limit hit. Waiting 2 seconds...")
            time.sleep(2)
            continue
        else:
            print(f"  ❌ Error: {e}")
            raise
    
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
                with open("New_Eight_test_task8.json", mode='a', encoding='utf-8') as file:
                    json.dump({"request": message_content, "response": verify_response.text}, file, indent=2, ensure_ascii=False)
                    file.write("\n")
                api_feedback = verify_response.text
                
                # Handle "Stronger compression is needed" response
                if "Stronger compression is needed" in api_feedback:
                    print(f"\n⚠️ API requested stronger compression. Analyzing token usage...")
                    
                    # Parse token usage from API response (e.g., "Token usage: 2032/1500 (135.47%)")
                    token_match = re.search(r'Token usage:\s*(\d+)\s*/\s*(\d+)', api_feedback)
                    token_match = re.search(r'Token usage:\s*(\d+)\s*/\s*(\d+)', api_feedback)
                    if token_match:
                        current_tokens = int(token_match.group(1))
                        max_tokens = int(token_match.group(2))
                        usage_percent = (current_tokens / max_tokens) * 100
                        print(f"  → Current: {current_tokens} tokens, Max: {max_tokens} tokens ({usage_percent:.1f}%)")
                        print(f"  → Need to reduce by: {current_tokens - max_tokens} tokens")
                    else:
                        # Fallback if no token info found
                        current_tokens = None
                        max_tokens = None
                        print(f"  → No token info found in response, using heuristic compression")
                    
                    original_count = len(final_request_content)
                    
                    # Prioritize by severity: CRIT > ERRO > WARN
                    crit_entries = [line for line in final_request_content if "CRIT" in line]
                    erro_entries = [line for line in final_request_content if "ERRO" in line and "CRIT" not in line]
                    warn_entries = [line for line in final_request_content if "WARN" in line]
                    
                    print(f"  → Current distribution: {len(crit_entries)} CRIT, {len(erro_entries)} ERRO, {len(warn_entries)} WARN")
                    
                    # Token-aware compression
                    if current_tokens and max_tokens:
                        # Build compressed list progressively
                        compressed = []
                        compressed.extend(crit_entries)  # Keep all CRIT
                        
                        # Calculate current token count
                        current_log = "\n".join(compressed + erro_entries + warn_entries)
                        token_count = count_tokens(current_log, "gpt-4o-mini")
                        
                        # Add ERRO entries if we have budget
                        if token_count < max_tokens:
                            compressed.extend(erro_entries)
                            current_log = "\n".join(compressed)
                            token_count = count_tokens(current_log, "gpt-4o-mini")
                        
                        # Add WARN entries only if still under budget
                        if token_count < max_tokens and warn_entries:
                            # Add WARN entries one by one until we hit the limit
                            for warn_entry in warn_entries:
                                test_log = "\n".join(compressed + [warn_entry])
                                test_tokens = count_tokens(test_log, "gpt-4o-mini")
                                if test_tokens < max_tokens * 0.9:  # Stay at 90% to be safe
                                    compressed.append(warn_entry)
                                else:
                                    break
                        
                        final_request_content[:] = compressed
                        final_tokens = count_tokens("\n".join(final_request_content), "gpt-4o-mini")
                        print(f"  → Compressed to {final_tokens} tokens ({(final_tokens/max_tokens)*100:.1f}% of limit)")
                    else:
                        # Fallback: Remove WARN, then half of ERRO if needed
                        final_request_content[:] = crit_entries + erro_entries
                        if len(final_request_content) > 20:
                            final_request_content[:] = crit_entries + erro_entries[:len(erro_entries)//2]
                    
                    print(f"  → Reduced from {original_count} to {len(final_request_content)} entries")
                    
                    messages.append({
                        "role": "user",
                        "content": f"API Response: {api_feedback}\n\nThe API needs stronger compression. I've reduced the log data to fit within token limits (prioritizing CRIT > ERRO > WARN). Now create a new prompt with ONLY the compressed data from final_request_content."
                    })
                else:
                    messages.append({
                        "role": "user",
                        "content": f"API Response: {api_feedback}\n\nBased on this response, continue your analysis. If the API needs more specific logs, search for relevant keywords and create an updated prompt."
                    })
    
    # Small delay to prevent rate limiting
    time.sleep(1)
    
    if cnt >= 50:
        print("Reached maximum iterations.")
        break
    cnt += 1

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")
