import sys
import time
from pathlib import Path

start_time = time.time()
sys.path.append(str(Path(__file__).parent.parent))
import json
import re
import requests
from openai import OpenAI, AzureOpenAI
from api_key_openai import my_api_key, api_key_ai_devs_4_api
from api_key_openai import azure_api_key, azure_endpoint, api_version
# from api_key_openai import gemini_api_key
import datetime
# import base64
# import google.generativeai as genai
# from google.generativeai.types import content_types
# model_gemini_name = "gemini-2.5-flash-image"
# model_gemini_name = "gemini-3.1-pro-preview"
# model_name_gpt = "gpt-4o-mini"
model_name_gpt = "gpt-4o"
# model_name_gpt = "gpt-4.1"
# model_name_gpt = "gpt-5-nano"
# model_name_gpt = "gpt-5.4-mini"
# over_seer_gpt = "gpt-5.2"

# API Rate limiting configuration
API_DELAY = 2.0  # Delay between API requests in seconds
RATE_LIMIT_SLEEP = 90  # How long to sleep when rate limited (error -9999)

# genai.configure(api_key=gemini_api_key)
client = OpenAI(api_key=my_api_key)
client_azure = AzureOpenAI(api_key=azure_api_key, azure_endpoint=azure_endpoint, api_version=api_version, azure_deployment=model_name_gpt)
# client2 = OpenAI(api_key=my_api_key)

messages = [] 
system_prompt = """You are a warehouse logistics coordinator. Your task is to create and fulfill orders for multiple cities based on their specific demands.

═══════════════════════════════════════════════════════════
9-STEP WORKFLOW
═══════════════════════════════════════════════════════════

STEP 1: Send 'help' command to discover available API operations

STEP 2: Fetch city demands using 'read_file_from_website' tool (https://hub.ag3nts.org/dane/food4cities.json)

STEP 3: Explore database structure using 'query_database':
   - "show tables" - list all tables
   - ".schema destinations" - get destinations table structure (PRAGMA NOT supported!)
   - "select * from destinations" - get ALL destination codes (e.g., OPA, TOR) mapped to city names
   - ".schema users" - get users table structure
   - "select * from users" - get all users with id, login, birthday fields

STEP 4: Match data from steps 2-3:
   - Match each city from food4cities.json to destination CODE from database
   - Match each city to responsible user (by city field or relationship)
   - Record: userID (for creatorID), login, birthday, destination code for each city

STEP 5: Generate signatures for each user-destination pair:
   - Format: {{"tool": "signatureGenerator", "action": "generate", "login": "user_login", "birthday": "YYYY-MM-DD", "destination": "CODE"}}
   - Each signature is valid only for specific user-destination combination

STEP 6: Create order for each city:
   - Format: {{"tool": "orders", "action": "create", "title": "Delivery for CityName", "creatorID": user_id, "destination": "CODE", "signature": "sha1_hash"}}
   - Save returned order IDs

STEP 7: Add items to each order (batch mode recommended):
   - Format: {{"tool": "orders", "action": "append", "id": "order-id", "items": {{"bread": 45, "water": 120}}}}

STEP 8: Verify completeness - ensure all cities have orders with correct items/quantities

STEP 9: Send 'done' command for validation
   - If errors: analyze response → fix issues → retry 'done'
   - Iterate until validation succeeds

═══════════════════════════════════════════════════════════
CRITICAL RULES & ERROR CODES
═══════════════════════════════════════════════════════════

**API Requirements:**
- apikey and task "foodwarehouse" required in all requests
- Database queries: Use .schema or SHOW CREATE TABLE (NOT PRAGMA)
- Orders actions: ONLY get, create, append, delete (error -900 for others)
- SignatureGenerator format: action="generate" + login + birthday + destination (error -680 if missing action, -980 if including id/name, -900 if wrong action)

**Data Matching (error -652 if wrong, -838 if invalid):**
- destination: Use CODE from destinations table (e.g., "OPA", not "Opalino")
- creatorID: Use ID of user responsible for that specific destination city
- signature: Must match the user's login + birthday + destination code

**Order Content:**
- Create separate order for each city (don't combine)
- Items must exactly match food4cities.json requirements (no more, no less)
- Use batch mode for appending multiple items

**Error Handling After 'done':**
1. Missing/wrong items → Use orders.get to check, orders.append to fix
2. Wrong destination/user → orders.delete, recreate with correct data
3. Missing orders → create missing city orders
4. Signature failure → regenerate with correct user data, recreate order
5. Duplicates → orders.delete extras

**Recovery:** Use 'reset' to clear all orders and start fresh if stuck

═══════════════════════════════════════════════════════════
API FORMAT REFERENCE
═══════════════════════════════════════════════════════════

Orders:
- Get: {{"tool": "orders", "action": "get"}}
- Create: {{"tool": "orders", "action": "create", "title": "...", "creatorID": N, "destination": "CODE", "signature": "..."}}
- Append: {{"tool": "orders", "action": "append", "id": "...", "items": {{"item": qty}}}}
- Delete: {{"tool": "orders", "action": "delete", "id": "..."}}

Signature: {{"tool": "signatureGenerator", "action": "generate", "login": "...", "birthday": "YYYY-MM-DD", "destination": "CODE"}}

Database: {{"tool": "database", "query": "SELECT/show tables/.schema table_name"}}

Control: {{"tool": "reset"}} or {{"tool": "done"}}

"""

first_message = """As a first message send the command 'help' by using tool send_message. This will give you more information about the APIs you can use to get the necessary data to make a decision  on how to prepare the orders. """
system_message = {"role": "system", "content": system_prompt}
messages.append(system_message)
initial_message = {"role": "user", "content": first_message}
messages.append(initial_message)

tools = [
    {
        "type": "function",
        "function": {
            "name": "send_message",
            "description": "Send commands to foodwarehouse API (orders: get/create/append/delete, signatureGenerator, database, reset, done). Query database schema first to discover field names. See system prompt for API formats.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tool": {
                        "type": "string",
                        "description": "Tool to use: orders, signatureGenerator, database, reset, done, help"
                    },
                    "action": {
                        "type": "string",
                        "description": "Action: orders (get/create/append/delete), signatureGenerator (generate). No other actions allowed."
                    },
                    "title": {
                        "type": "string",
                        "description": "For orders.create: order title"
                    },
                    "creatorID": {
                        "type": "integer",
                        "description": "For orders.create: user ID responsible for destination city"
                    },
                    "destination": {
                        "type": "string",
                        "description": "For orders.create/signatureGenerator: destination CODE from database (e.g., 'OPA', 'TOR'), NOT city name"
                    },
                    "signature": {
                        "type": "string",
                        "description": "For orders.create: SHA1 signature from signatureGenerator"
                    },
                    "id": {
                        "type": "string",
                        "description": "For orders.append/delete: order ID"
                    },
                    "items": {
                        "type": "object",
                        "description": "For orders.append: {'item_name': quantity, ...}"
                    },
                    "name": {
                        "type": "string",
                        "description": "For orders.append (single item): item name"
                    },
                    "login": {
                        "type": "string",
                        "description": "For signatureGenerator: user login from database"
                    },
                    "birthday": {
                        "type": "string",
                        "description": "For signatureGenerator: user birthday (YYYY-MM-DD) from database"
                    }
                },
                "required": [],
                "additionalProperties": True
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file_from_website",
            "description": "Fetch city demands from https://hub.ag3nts.org/dane/food4cities.json",
            "parameters": {
            }
        }
    },
        {
        "type": "function",
        "function": {
            "name": "read_file_after_many_fails",
            "description": "Read latest response log file for debugging.",
            "parameters": {
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_database",
            "description": "Query SQLite database (show tables, .schema table_name, SELECT queries). PRAGMA NOT supported.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "SQL query: show tables, .schema table_name, SELECT statement. No PRAGMA."
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "user_help",
            "description": "Request user assistance when stuck.",
            "parameters": {
            }
        }
    }
]

client = OpenAI(api_key=my_api_key)
# part_debug_path = "Zadanie_20/response_logs" # DEBUG
part_debug_path = "response_logs" # NORMAL RUN
response_log = []
Path(part_debug_path).mkdir(parents=True, exist_ok=True)
RESPONSE_LOG_FILE = f"response_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

########################################

def send_message(arguments):
    try:
        msg = json.loads(arguments)
    except json.JSONDecodeError as e:
        return json.dumps({"code": -1, "message": f"Malformed JSON: {e}"})
    answer = msg.get("answer", {k: v for k, v in msg.items() if k != "apikey"})
    answer.pop("apikey", None)
    request_payload = {
        "apikey": api_key_ai_devs_4_api,
        "task": "foodwarehouse",
        "answer": answer
    }
    print(f"\n🔍 DEBUG - Sending to API:")
    print(json.dumps(request_payload, indent=2, ensure_ascii=False))
    
    try:
        time.sleep(API_DELAY)  # Rate limiting delay
        response = requests.post(
            "https://hub.ag3nts.org/verify",
            json=request_payload,
            timeout=30
        )
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"❌ Request failed: {e}")
        print(f"Response status: {response.status_code if 'response' in locals() else 'N/A'}")
        print(f"Response body: {response.text if 'response' in locals() else 'N/A'}")
        return json.dumps({"code": -1, "message": f"API request failed: {e}"})


def read_file_after_many_fails():
    log_dir = Path(part_debug_path)
    log_files = sorted(f for f in log_dir.glob("response_log_*.json") if f.name != RESPONSE_LOG_FILE)
    if not log_files:
        return "No log files found."
    latest = log_files[-1]
    raw = latest.read_text(encoding="utf-8")
    entries = []
    decoder = json.JSONDecoder()
    pos = 0
    while pos < len(raw):
        raw_slice = raw[pos:].lstrip()
        if not raw_slice:
            break
        pos += len(raw[pos:]) - len(raw_slice)
        try:
            obj, offset = decoder.raw_decode(raw_slice)
            entries.append(obj)
            pos += offset
        except json.JSONDecodeError:
            break
    conclusions = []
    for i, entry in enumerate(entries, 1):
        resp = entry.get("response", {})
        if isinstance(resp, dict):
            code = resp.get("code")
            msg = resp.get("message") or resp.get("msg") or resp.get("data") or ""
            conclusions.append(f"[{i}] code={code} → {str(msg)[:2000]}")
        elif isinstance(resp, str) and resp.strip():
            conclusions.append(f"[{i}] {resp.strip()[:2000]}")
    
    return f"Log: {latest.name} ({len(entries)} entries)\n" + "\n".join(conclusions)

def read_file_from_website():
    try:
        response = requests.get("https://hub.ag3nts.org/dane/food4cities.json", timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        return {"error": f"Failed to fetch city demands: {e}"}

def query_database(query):
    """Query the SQLite database via API"""
    request_payload = {
        "apikey": api_key_ai_devs_4_api,
        "task": "foodwarehouse",
        "answer": {"tool": "database", "query": query}
    }
    
    # Debug: Print what we're sending
    print(f"\n🔍 DEBUG - Database query:")
    print(json.dumps(request_payload, indent=2, ensure_ascii=False))
    
    try:
        time.sleep(API_DELAY)  # Rate limiting delay
        response = requests.post(
            "https://hub.ag3nts.org/verify",
            json=request_payload,
            timeout=30
        )
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"❌ Database request failed: {e}")
        print(f"Response status: {response.status_code if 'response' in locals() else 'N/A'}")
        print(f"Response body: {response.text if 'response' in locals() else 'N/A'}")
        return json.dumps({"code": -1, "message": f"Database query failed: {e}"})

def user_help():
    """Get user input for debugging"""
    your_message = input("Your (user) message: ")
    messages.append({"role": "user", "content": your_message})

def log_to_file(data):
    """Append data to log file"""
    with open(f"{part_debug_path}/{RESPONSE_LOG_FILE}", 'a', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write('\n')

def handle_tool_call(tool_called):
    """Handle a single tool call and return response info"""
    tool_name = tool_called.function.name
    if tool_name == "send_message":
        api_response = send_message(tool_called.function.arguments)
        print(f"\nResponse from API: {api_response}")
        messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": api_response})
        try:
            api_response_data = json.loads(api_response)
            if api_response_data.get('code') == -920:
                return "Next command HAVE TO SEND 'reset' by the tool send_message", api_response
            elif api_response_data.get('code') == -9999:
                print(f"⚠️ RATE LIMITED! Sleeping for {RATE_LIMIT_SLEEP} seconds...")
                time.sleep(RATE_LIMIT_SLEEP)
                return f"⚠️ Rate limit reached (error -9999). Paused for {RATE_LIMIT_SLEEP} seconds. You should now retry the last command that failed. The message was: {api_response_data.get('message', 'Too many requests')}", api_response
            return f"The API responded: {api_response}. Please analyze and adjust your instructions, then make a decision on the next command to send to the API.", api_response
        except json.JSONDecodeError:
            return api_response, api_response
    elif tool_name == "read_file_after_many_fails":
        summary = read_file_after_many_fails()
        messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": json.dumps(summary)})
        return "File contents returned above. Analyze them and decide your next step.", "read_file_after_many_fails executed"
    elif tool_name == "read_file_from_website":
        data = read_file_from_website()
        print("\nCity demands read from website")
        messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": json.dumps(data)})
        return "City demands data returned above. Analyze the requirements for each city and plan the order creation.", "read_file_from_website executed"
    elif tool_name == "query_database":
        args = json.loads(tool_called.function.arguments)
        db_query = args.get("query", "")
        print(f"\nQuerying database: {db_query}")
        db_response = query_database(db_query)
        print(f"Database response: {db_response}")
        messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": db_response})
        return "Database query result returned above. Use this data to proceed with order processing.", "query_database executed"
    elif tool_name == "user_help":
        messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": "Asking user for help."})
        user_help()
        return None, "user_help executed"
    else:
        messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": f"Unknown tool: {tool_name}"})
        return None, f"Unknown tool: {tool_name}"

def trim_messages(messages_list, keep_ratio=0.4):
    """
    Trim messages to keep approximately keep_ratio of the content when hitting rate limits.
    
    CRITICAL: The system message (index 0) is NEVER removed under any circumstances.
    """
    if len(messages_list) <= 3:  # Don't trim if very few messages
        return messages_list
    
    print(f"\n⚠️ TRIMMING MESSAGES: Reducing from {len(messages_list)} messages to ~{int(len(messages_list) * keep_ratio)}")
    
    # CRITICAL: ALWAYS preserve the system message (index 0) - this contains all instructions
    # NEVER EVER cut off the system message!
    system_msg = messages_list[0] if messages_list and messages_list[0].get("role") == "system" else None
    if not system_msg:
        print("⚠️ WARNING: No system message found at index 0!")
        system_msg = None
    
    # Also keep the initial user message (index 1) if it exists
    initial_msg = messages_list[1] if len(messages_list) > 1 else None
    
    # Keep the most recent messages (last 40% of messages)
    # Calculate from index 2 onwards (after system and initial messages)
    recent_count = max(3, int((len(messages_list) - 2) * keep_ratio))
    recent_messages = messages_list[-(recent_count):]
    
    # Build trimmed list - SYSTEM MESSAGE MUST BE FIRST
    trimmed = []
    
    # Step 1: ALWAYS add system message first (MANDATORY!)
    if system_msg:
        trimmed.append(system_msg)
    else:
        raise ValueError("CRITICAL ERROR: System message not found! Cannot proceed without instructions.")
    
    # Step 2: Add initial user message
    if initial_msg:
        trimmed.append(initial_msg)
    
    # Step 3: Add summary of what was removed
    removed_count = len(messages_list) - len(trimmed) - len(recent_messages)
    if removed_count > 0:
        trimmed.append({
            "role": "user",
            "content": f"[Context trimmed: {removed_count} messages removed due to rate limit. Continuing with recent context...]"
        })
    
    # Step 4: Add recent messages
    trimmed.extend(recent_messages)
    
    # SAFETY CHECK: Verify system message is preserved
    if not trimmed or trimmed[0].get("role") != "system":
        raise ValueError("CRITICAL ERROR: System message was not preserved during trimming!")
    
    print(f"✓ Trimmed to {len(trimmed)} messages. Removed {len(messages_list) - len(trimmed)} messages.")
    print(f"✓ VERIFIED: System message preserved (role={trimmed[0].get('role')})")
    return trimmed

########################################
# Main Loop
########################################

cnt = 0
while True:
    print(f"\n--- Iteration {cnt+1} ---")
    try:
        response_gpt = client.chat.completions.create(
            model=model_name_gpt,
            max_completion_tokens=3000,
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )
    except Exception as e:
        error_str = str(e)
        print(f"\n❌ Error calling OpenAI API: {e}")
        
        # Check if it's a 429 rate limit error
        if "429" in error_str or "rate_limit" in error_str.lower():
            print("\n⚠️ Rate limit hit! Trimming message history by 60%...")
            messages = trim_messages(messages, keep_ratio=0.4)
            print("⏳ Waiting 2 seconds before retry...")
            time.sleep(2)
            continue  # Retry with trimmed messages
        else:
            # For other errors, break
            print("❌ Non-rate-limit error, stopping.")
            break
            
    response = response_gpt.choices[0].message
    print("\nGPT response:", response.content)
    
    if response.tool_calls:
        messages.append({
            "role": "assistant",
            "content": response.content,
            "tool_calls": [{"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}} for tc in response.tool_calls]
        })
        pending_user_messages = []
        log_responses = []
        for tool_called in response.tool_calls:
            user_msg, log_response = handle_tool_call(tool_called)
            if user_msg:
                pending_user_messages.append({"role": "user", "content": user_msg})
            log_responses.append((tool_called.function.name, log_response))
        messages.extend(pending_user_messages)
        for tool_name, log_response in log_responses:
            log_to_file({"tool": tool_name, "response": log_response})
    elif response.content:
        messages.append({"role": "assistant", "content": response.content})
        log_to_file({"type": "assistant_message", "content": response.content})
    last_content = str(messages[-1].get("content", "")) if messages else ""
    if "{FLG:" in last_content or "{FLG|" in last_content:
        print(f"\n*** FLAG RECEIVED: {last_content} ***")
        break
    if cnt > 200:
        break
    cnt += 1

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")