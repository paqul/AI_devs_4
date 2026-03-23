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
log_entries = []
password = ""
confirmation_code = ""
date = ""
help_responses = []  # Store only help responses

# File to save conversation state
STATE_FILE = "full_conversation.json"
HELP_RESPONSES_FILE = "full_help_responses.json"

def save_conversation_state(messages1, messages2, messages3, password, date, confirmation_code, cnt, log_entries):
    """Save the current conversation state to a JSON file."""
    state = {
        "messages1": messages1,
        "messages2": messages2,
        "messages3": messages3,
        "password": password,
        "date": date,
        "confirmation_code": confirmation_code,
        "iteration": cnt,
        "log_entries": log_entries,
        "timestamp": datetime.datetime.now().isoformat()
    }
    try:
        with open(STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        print(f"  💾 State saved to {STATE_FILE}")
    except Exception as e:
        print(f"  ⚠ Failed to save state: {e}")

def load_conversation_state():
    """Load conversation state from JSON file if it exists."""
    try:
        if Path(STATE_FILE).exists():
            with open(STATE_FILE, 'r', encoding='utf-8') as f:
                state = json.load(f)
            print(f"     Loaded previous state from {STATE_FILE}")
            print(f"     Previous iteration: {state.get('iteration', 0)}")
            print(f"     Password: {state.get('password', 'Not found')}")
            print(f"     Date: {state.get('date', 'Not found')}")
            print(f"     Code: {state.get('confirmation_code', 'Not found')}")
            return state
    except Exception as e:
        print(f"  ⚠ Failed to load state: {e}")
    return None

def save_help_response(page_number, response_text):
    """Save help response to a separate JSON file."""
    global help_responses
    help_entry = {
        "page": page_number,
        "timestamp": datetime.datetime.now().isoformat(),
        "response": response_text
    }
    help_responses.append(help_entry)
    try:
        with open(HELP_RESPONSES_FILE, 'w', encoding='utf-8') as f:
            json.dump(help_responses, f, ensure_ascii=False, indent=2)
        print(f"  📝 Help response saved to {HELP_RESPONSES_FILE}")
    except Exception as e:
        print(f"  ⚠ Failed to save help response: {e}")



def send_help(page_number=1):
    message_help ={
      "apikey": api_key_ai_devs_4_api,
      "action": "help",
      "page": page_number
    }
    verify_response = requests.post("https://hub.ag3nts.org/api/zmail", json=message_help)
    print(f"\nSent to API. Status: {verify_response.status_code}")
    print(f"API Response: {verify_response.text}")
    save_help_response(page_number, verify_response.text)
    
    return verify_response

def send_get_inbox(page_number=1):
    message_get_inbox ={
      "apikey": api_key_ai_devs_4_api,
      "action": "getInbox",
      "page": page_number
    }
    verify_response2 = requests.post("https://hub.ag3nts.org/api/zmail", json=message_get_inbox)
    print(f"\nSent to API. Status: {verify_response2.status_code}")
    print(f"API Response: {verify_response2.text}")
    return verify_response2

def send_final_message():
    final_message = {
    "apikey": api_key_ai_devs_4_api,
    "task": "mailbox",
    "answer": {
        "password": password,
        "date": date,
        "confirmation_code": f"SEC-{confirmation_code}"
    }}

    final_response = requests.post("https://hub.ag3nts.org/verify", json=final_message)
    print(f"\n Sent to API. Status: {final_response.status_code}")
    print(f"API Response: {final_response.text}")
    return final_response

system_prompt = f"""You are a data searcher assistant that helps to solve the task. 
REMEMBER YOUR CONTEXT AND ALL THE INFORMATION YOU HAVE SEEN PREVIOUSLY.

WORKFLOW:
1. First, you will receive help documentation that describes all available API actions
2. Analyze the help documentation to understand what tools/actions are available
3. Then use the available tools to solve the task by finding the password, date, and confirmation code

AVAILABLE TOOLS:
The tools available to you will be dynamically discovered from the help documentation. Pay close attention to:
- Available actions and their names
- Required and optional parameters for each action
- Response formats and data structures

TASK:
Your goal is to find three pieces of information from the mailbox:
1. PASSWORD - access password to the system
2. DATE - when someone plans an attack on the plant (format: YYYY-MM-DD)
3. CONFIRMATION CODE - a security code in format SEC-[32 CHARACTER CODE] (total 36 characters)

IMPORTANT RULES:
- Always use JSON format for API requests
- Include the "apikey" field in every request
- The "action" field specifies what operation to perform
- Use "page" parameter for paginated results
- Analyze all available information before making requests
- Use the tools strategically to find all three required pieces of information

Once you have all three pieces of information (password, date, and confirmation code), call send_final_message() to submit your answer.
"""

tools = []

def update_tools_from_help(help_response):
    """Parse help response and update tools list with new actions."""
    global tools
    try:
        help_data = json.loads(help_response)
    except Exception as e:
        print(f"[update_tools_from_help] Could not parse help response as JSON: {e}\nRaw response: {help_response}")
        return
    
    # Get actions - can be dict or list
    actions_data = help_data.get("actions") or help_data.get("available_actions") or {}
    
    # Convert dict to list of action objects with names
    if isinstance(actions_data, dict):
        actions = []
        for action_name, action_info in actions_data.items():
            action_obj = {
                "name": action_name,
                "description": action_info.get("description", ""),
                "params": action_info.get("params", {})
            }
            actions.append(action_obj)
    elif isinstance(actions_data, list):
        actions = actions_data
    else:
        print(f"[update_tools_from_help] 'actions' format not recognized. Got: {type(actions_data)}")
        return
    
    print(f"  🔧 Found {len(actions)} actions in help documentation")
    
    for action in actions:
        if not isinstance(action, dict):
            print(f"[update_tools_from_help] Skipping non-dict action: {action}")
            continue
        if "name" not in action:
            print(f"[update_tools_from_help] Skipping action with no 'name': {action}")
            continue
        
        # Build OpenAI function schema
        params_info = action.get("params", {})
        
        # Convert params to OpenAI format
        properties = {}
        required = []
        
        if isinstance(params_info, dict):
            for param_name, param_desc in params_info.items():
                if param_name == "action":
                    continue  # Skip the action parameter as it's implicit
                
                param_type = "string"  # Default type
                if "integer" in str(param_desc).lower() or param_name == "page":
                    param_type = "integer"
                
                properties[param_name] = {
                    "type": param_type,
                    "description": str(param_desc)
                }
                
                # Mark as required if description contains "Required"
                if "required" in str(param_desc).lower():
                    required.append(param_name)
        
        tool_def = {
            "type": "function",
            "function": {
                "name": action["name"],
                "description": action.get("description", ""),
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required
                }
            }
        }
        
        # Avoid duplicates
        if not any(t["function"]["name"] == tool_def["function"]["name"] for t in tools):
            tools.append(tool_def)
            print(f"    ✓ Added tool: {action['name']}")
    
    # Always ensure help and final_message are present
    if not any(t["function"]["name"] == "send_help" for t in tools):
        tools.append({
            "type": "function",
            "function": {
                "name": "send_help",
                "description": "Get help documentation from the ZMail API.",
                "parameters": {
                    "type": "object",
                    "properties": {"page_number": {"type": "integer", "description": "The page number", "default": 1}},
                    "required": []
                }
            }
        })
    if not any(t["function"]["name"] == "send_final_message" for t in tools):
        tools.append({
            "type": "function",
            "function": {
                "name": "send_final_message",
                "description": "Submit the final answer with the password, date, and confirmation code.",
                "parameters": {"type": "object", "properties": {}, "required": []}
            }
        })

messages1 = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": """Your task is to find the password, date and confirmation code from the mailbox.
Use the tools you learned about from the help documentation to retrieve and analyze emails.
ALWAYS USE THE JSON FORMAT FOR API REQUESTS AND RESPONSES.
PRIORITY: Find when someone plans ATTACK ON THE PLANT in format YYYY-MM-DD
"""}
]

messages2 = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": """Your task is to find the password, date and confirmation code from the mailbox.
Use the tools you learned about from the help documentation to retrieve and analyze emails.
ALWAYS USE THE JSON FORMAT FOR API REQUESTS AND RESPONSES.
PRIORITY: Find PASSWORD TO SYSTEM
"""}
]

messages3 = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": """Your task is to find the password, date and confirmation code from the mailbox.
Use the tools you learned about from the help documentation to retrieve and analyze emails.
ALWAYS USE THE JSON FORMAT FOR API REQUESTS AND RESPONSES.
PRIORITY: Find CONFIRMATION CODE in format SEC-[32 CHARACTER CODE] (total 36 characters)
"""}
]

# Load previous conversation state if exists
loaded_state = load_conversation_state()
if loaded_state:
    messages1 = loaded_state.get("messages1", messages1)
    messages2 = loaded_state.get("messages2", messages2)
    messages3 = loaded_state.get("messages3", messages3)
    password = loaded_state.get("password", password)
    date = loaded_state.get("date", date)
    confirmation_code = loaded_state.get("confirmation_code", confirmation_code)
    log_entries = loaded_state.get("log_entries", log_entries)
    print("  ✅ Resumed from previous state\n")

# Load previous help responses if they exist
try:
    if Path(HELP_RESPONSES_FILE).exists():
        with open(HELP_RESPONSES_FILE, 'r', encoding='utf-8') as f:
            loaded_data = json.load(f)
        # Handle both old format (single dict) and new format (list of dicts)
        if isinstance(loaded_data, list):
            help_responses = loaded_data
        elif isinstance(loaded_data, dict):
            help_responses = [loaded_data]  # Convert single dict to list
        print(f"  📂 Loaded {len(help_responses)} previous help responses\n")
except Exception as e:
    print(f"  ⚠ Failed to load help responses: {e}")

client = OpenAI(api_key=my_api_key)
cnt = 0
learning_phase_complete = False

while True:
    print(f"ITERATION {cnt}...")
    
    # ITERATION 0: Get help documentation
    if cnt == 0:
        print("📚 Phase 1: Getting help documentation...")
        try:
            initial_help_response = send_help(1)
            update_tools_from_help(initial_help_response.text)
            
            print(f"\n  📋 Total tools available: {len(tools)}")
            for tool in tools:
                print(f"     - {tool['function']['name']}: {tool['function']['description'][:60]}...")
            
            # Add help response to all message lists for learning
            help_learning_message = {
                "role": "user",
                "content": f"""Here is the help documentation from the API:

{initial_help_response.text}

Please analyze this help documentation carefully. It contains information about:
1. Available actions/functions you can call
2. Required parameters for each action
3. How to format requests

In the next iteration, you will use this knowledge to solve the task."""
            }
            messages1.append(help_learning_message)
            messages2.append(help_learning_message)
            messages3.append(help_learning_message)
            
            # Ask LLM to acknowledge the learning
            chat_response = client.chat.completions.create(
                model="gpt-4o-mini",
                max_tokens=8000,
                messages=messages1,
                tools=[],  # No tools yet, just learning
                tool_choice="none"
            )
            response_message = chat_response.choices[0].message
            
            # Convert response to dict for storage
            response_dict = {
                "role": response_message.role,
                "content": response_message.content
            }
            
            messages1.append(response_dict)
            messages2.append(response_dict)
            messages3.append(response_dict)
            
            print(f"✅ LLM learned from help: {response_message.content[:100] if response_message.content else 'No content'}...")
            cnt += 1
            time.sleep(2)
            continue
            
        except Exception as e:
            print(f"Could not get initial help: {e}")
            break
    
    # ITERATION 1+: Let LLM solve the task with learned tools
    if confirmation_code == "" and password == "" and date == "":
        chat_response = client.chat.completions.create(
                model="gpt-4o-mini",
                max_tokens=8000,
                messages=messages1,
                tools=tools,
                tool_choice="auto"
            )
    elif confirmation_code == "" and password == "" and  date != "":
        chat_response = client.chat.completions.create(
                model="gpt-4o-mini",
                max_tokens=8000,
                messages=messages2,
                tools=tools,
                tool_choice="auto"
            )
    elif confirmation_code == "" and password != "" and date != "":
        chat_response = client.chat.completions.create(
                model="gpt-4o-mini",
                max_tokens=8000,
                messages=messages3,
                tools=tools,
                tool_choice="auto"
            )
    else:
        chat_response = client.chat.completions.create(
                model="gpt-4o-mini",
                max_tokens=8000,
                messages=[{"role": "system", "content": system_prompt},
                          {"role": "user", "content": f"""Send final message with password: {password}, date: {date} and confirmation code: SEC-{confirmation_code} to the API using the send_final_message() tool."""}],
                tools=tools,
                tool_choice="auto"
            )

    response_message = chat_response.choices[0].message
    tool_calls = response_message.tool_calls
    
    # Add assistant message to conversation history (skip for iteration 0, already handled)
    if cnt > 0:
        # Convert response_message to dict format
        response_dict = {
            "role": response_message.role,
            "content": response_message.content
        }
        
        # Add tool_calls if present
        if tool_calls:
            response_dict["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                }
                for tc in tool_calls
            ]
        
        if confirmation_code == "" and password == "" and date == "":
            messages1.append(response_dict)
        elif confirmation_code == "" and password == "" and date != "":
            messages2.append(response_dict)
        elif confirmation_code == "" and password != "" and date != "":
            messages3.append(response_dict)
    
    if tool_calls:
        print(f"  → LLM wants to call {len(tool_calls)} tool(s)")
        
        for tool_call in tool_calls:
            function_name = tool_call.function.name
            print(f"\n  📞 Calling: {function_name}")

            # Parse arguments
            try:
                args = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError as e:
                print(f"  ⚠ JSON decode error: {e}")
                args = {}


            # Prepare request dict for logging
            request_dict = {
                "function": function_name,
                "arguments": args
            }

            # Execute the appropriate function

            if function_name == "send_help":
                page_num = args.get("page_number", 1)
                function_response = send_help(page_num)
                response_text = function_response.text
                # Dynamically update tools after help response
                update_tools_from_help(response_text)
            elif function_name == "send_get_inbox":
                page_num = args.get("page_number", 1)
                function_response = send_get_inbox(page_num)
                response_text = function_response.text
            elif function_name == "send_final_message":
                function_response = send_final_message()
                print(f"  ✅ Final message sent! Status: {function_response.text}")
                response_text = function_response.text
                print(response_text)
                print(f"  ✅ Final message sent!")
            else:
                # Generic API call handler for dynamically discovered actions
                print(f"  🌐 Making generic API call for action: {function_name}")
                api_request = {
                    "apikey": api_key_ai_devs_4_api,
                    "action": function_name
                }
                # Add any additional parameters from args
                api_request.update(args)
                
                try:
                    function_response = requests.post("https://hub.ag3nts.org/api/zmail", json=api_request)
                    response_text = function_response.text
                    print(f"  📥 API Response Status: {function_response.status_code}")
                except Exception as e:
                    response_text = json.dumps({"error": str(e)})
                    print(f"  ❌ API call failed: {e}")

            # Parse response as JSON if possible, else store as string
            try:
                parsed_response = json.loads(response_text)
            except Exception:
                parsed_response = response_text

            # Add request/response to log_entries
            log_entries.append({"request": request_dict, "response": parsed_response})

            # Extract info from any API response that contains data
            if function_name in ["send_get_inbox", "getInbox", "getThread", "getMessages", "search"]:
                try:
                    response_data = parsed_response if isinstance(parsed_response, dict) else {}
                    
                    # Handle different response structures
                    data_to_check = []
                    
                    # For inbox/search results
                    if "data" in response_data:
                        data_to_check = response_data.get("data", [])
                    # For getMessages results (might be direct content)
                    elif "messages" in response_data:
                        data_to_check = response_data.get("messages", [])
                    # For single message response
                    elif isinstance(response_data, dict) and ("content" in response_data or "subject" in response_data):
                        data_to_check = [response_data]
                    
                    for item in data_to_check:
                        if not isinstance(item, dict):
                            continue
                        
                        content_text = ""
                        if "content" in item:
                            content_text = item.get("content", "")
                        if "subject" in item:
                            content_text += " " + item.get("subject", "")
                        
                        content_lower = content_text.lower()
                        
                        # Search for password
                        password_match = re.search(r'password[:\s]+([A-Za-z0-9_\-]+)', content_text, re.IGNORECASE)
                        if password_match and password == "":
                            password = password_match.group(1)
                            print(f"  🔑 Found password: {password}")
                        
                        # Search for date
                        date_match = re.search(r'(202[0-9]-[0-1][0-9]-[0-3][0-9])', content_text)
                        if date_match and date == "":
                            date = date_match.group(1)
                            print(f"  📅 Found date: {date}")
                        
                        # Search for confirmation code
                        code_match = re.search(r'SEC-([A-Za-z0-9]{32})', content_text, re.IGNORECASE)
                        if code_match and confirmation_code == "":
                            confirmation_code = code_match.group(1)
                            print(f"  🎫 Found confirmation code: SEC-{confirmation_code}")
                except Exception as e:
                    print(f"  ⚠ Error extracting info: {e}")

            if function_name == "send_final_message" and confirmation_code != "" and password != "" and date != "":
                print(f"\n🎉 Task completed!")
                print(f"Password: {password}")
                print(f"Date: {date}")
                print(f"Confirmation Code: SEC-{confirmation_code}")
                print(f"API Response: {response_text}")
                break

            # Add tool response to appropriate messages list
            tool_call_response = {
                "tool_call_id": tool_call.id,
                "role": "tool",
                "name": function_name,
                "content": response_text
            }
            if confirmation_code == "" and password == "" and date == "":
                messages1.append(tool_call_response)
            elif confirmation_code == "" and password == "" and date != "":
                messages2.append(tool_call_response)
            elif confirmation_code == "" and password != "" and date != "":
                messages3.append(tool_call_response)
    else:
        # No tool calls - only break if we're past the learning phase (cnt > 0)
        if cnt > 0:
            print("  → No tool calls requested")
            break
    
    # Save conversation state and log after each iteration
    save_conversation_state(messages1, messages2, messages3, password, date, confirmation_code, cnt, log_entries)
    with open("Zad9v3_log.json", mode='w', encoding='utf-8') as file:
        json.dump(log_entries, file, ensure_ascii=False, indent=2)
    
    # Log state file at end of iteration
    print(f"  📋 State file: {STATE_FILE}")
    
    cnt += 1
    if cnt >= 50:
        print("⚠ Reached maximum iterations")
        break
    
    # Small delay
    time.sleep(2)

end_time = time.time()

# Final save of conversation state
print("\n💾 Saving final conversation state...")
save_conversation_state(messages1, messages2, messages3, password, date, confirmation_code, cnt, log_entries)

print(f"\n⏱ Total execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")