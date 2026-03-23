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
STATE_FILE = "zad_9_conversation_state2.json"
HELP_RESPONSES_FILE = "help_responses3.json"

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
            json.dump(json.loads(help_entry['response']), f, ensure_ascii=False, indent=2)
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
REMEMBER YOUR CONTEXT AND ALL THE INFORMATION YOU HAVE SEEN IN THE PREVIOUSLY.

You have access to the following tools:
1. send_help(page_number) - returns the content of the help page with the given page number.
2. Learning the content of the help pages is crucial as it provides information about the available actions and how to use the API effectively. The help pages may contain details about the structure of requests, required parameters, and examples of how to interact with the API. By analyzing the help content, you can understand what actions you can perform (e.g., retrieving inbox content, sending messages, etc.) and how to format your requests correctly in JSON format. This knowledge will guide you in making informed requests to the API to find the password, date, and confirmation code needed to solve the task.
3. You can use the tools by calling them with the appropriate parameters. For example, to get the content of the help page 1, you can call send_help(1). To get the content of the inbox page 2, you can call send_get_inbox(2). To send the final message, you can call send_final_message().
4. You can get the content of the help and inbox pages by calling the respective functions. The content will be returned as a response from the API. You can analyze the content to find the necessary information to solve the task.
5. Based on the content of the help you can create requests to the API similar like JSON object in the example below:
{{
    "apikey": "api_key_ai_devs_4_api",
    "action": "help",
    "page": 1
}}
6. send_final_message() - sends the final message with the password, date and confirmation code to the API.

IMPORTANT:
- Always Use JSON format for the requests to the API.
- Do not write any text outside of the JSON object when you call the tools.
- The JSON object should be properly formatted and should contain all the necessary fields as shown in the example above.
- Do not forget to include the "apikey" field with your API key in every request you make to the API.
- The "action" field should specify the action you want to perform (e.g., "help", "getInbox", etc.) and the "page" field should specify the page number if applicable.
- Always follow this format when calling the tools to ensure that your requests are properly understood by the API.

Additionally, if you discover new available functions or actions in the response from the help tool, you are allowed and encouraged to use them by constructing the appropriate JSON request, even if they are not listed above. Always adapt to the available API capabilities as described in the help documentation.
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
    actions = help_data.get("actions") or help_data.get("available_actions") or []
    if not isinstance(actions, list):
        print(f"[update_tools_from_help] 'actions' is not a list. Got: {type(actions)}. Value: {actions}")
        return
    for action in actions:
        if not isinstance(action, dict):
            print(f"[update_tools_from_help] Skipping non-dict action: {action}")
            continue
        if "name" not in action:
            print(f"[update_tools_from_help] Skipping action with no 'name': {action}")
            continue
        tool_def = {
            "type": "function",
            "function": {
                "name": action["name"],
                "description": action.get("description", ""),
                "parameters": action.get("parameters", {"type": "object", "properties": {}, "required": []})
            }
        }
        # Avoid duplicates
        if not any(t["function"]["name"] == tool_def["function"]["name"] for t in tools):
            tools.append(tool_def)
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
To do this, you need to analyze the content of the help and inbox pages that you can get by calling the respective functions. The content will be returned as a response from the API. You can analyze the content to find the necessary information about API requests in JSON FORMAT.
Based on the content of the help you can create requests to the API similar like JSON object.
     
     FIND WHEN SMOEONE PLANS ATTACK ON THE PLANT IN FORMAT YYYY-MM-DD,
     """}
]

messages2 = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": """Your task is to find the password, date and confirmation code from the mailbox.
To do this, you need to analyze the content of the help and inbox pages that you can get by calling the respective functions. The content will be returned as a response from the API. You can analyze the content to find the necessary information about API requests in JSON FORMAT.
Based on the content of the help you can create requests to the API similar like JSON object.
     
     FIND PASSWORD TO SYSTEM
     """}
]

messages3 = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": """Your task is to find the password, date and confirmation code from the mailbox.
To do this, you need to analyze the content of the help and inbox pages that you can get by calling the respective functions. The content will be returned as a response from the API. You can analyze the content to find the necessary information about API requests in JSON FORMAT.
Based on the content of the help you can create requests to the API similar like JSON object.
     
     FIND CONFIRMATION CODE FROM TICKET SEND BY SOMEONE IN FORMAT SEC-[32 CHARACTER_CODE] IN SUM EQUAL TO 36CHARACTERS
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
            help_responses = json.load(f)
        print(f"  📂 Loaded {len(help_responses)} previous help responses\n")
except Exception as e:
    print(f"  ⚠ Failed to load help responses: {e}")

client = OpenAI(api_key=my_api_key)
cnt = 0

while True:
    print(f"ITERATION {cnt}...")
    if confirmation_code == "" and password == "" and date == "":
        chat_response = client.chat.completions.create(
                model="gpt-4o-mini",
                max_tokens=8000,  # Reduced to avoid rate limits
                messages=messages1,
                tools=tools,
                tool_choice="auto"
            )
    elif confirmation_code == "" and password == "" and  date != "":
        chat_response = client.chat.completions.create(
                model="gpt-4o-mini",
                max_tokens=8000,  # Reduced to avoid rate limits
                messages=messages2,
                tools=tools,
                tool_choice="auto"
            )
    elif confirmation_code == "" and password != "" and date != "":
        chat_response = client.chat.completions.create(
                model="gpt-4o-mini",
                max_tokens=8000,  # Reduced to avoid rate limits
                messages=messages3,
                tools=tools,
                tool_choice="auto"
            )
    else:
        chat_response = client.chat.completions.create(
                model="gpt-4o-mini",
                max_tokens=8000,  # Reduced to avoid rate limits
                messages=[{"role": "system", "content": system_prompt},
                          {"role": "user", "content": f"""Send final message with password: {password}, date: {date} and confirmation code: SEC-{confirmation_code} to the API using the send_final_message() tool."""}],
                tools=tools,
                tool_choice="auto"
            )

    response_message = chat_response.choices[0].message
    tool_calls = response_message.tool_calls

    # Always update tools from help if the first message is a help call
    if cnt == 0:
        # Try to get initial help page and update tools before main loop
        try:
            initial_help_response = send_help(1)
            update_tools_from_help(initial_help_response.text)
        except Exception as e:
            print(f"Could not update tools from initial help: {e}")
    
    # Add assistant message to conversation history
    if confirmation_code == "" and password == "" and date == "":
        messages1.append(response_message)
    elif confirmation_code == "" and password == "" and date != "":
        messages2.append(response_message)
    elif confirmation_code == "" and password != "" and date != "":
        messages3.append(response_message)
    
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
                response_text = "Unknown function"

            # Parse response as JSON if possible, else store as string
            try:
                parsed_response = json.loads(response_text)
            except Exception:
                parsed_response = response_text

            # Add request/response to log_entries
            log_entries.append({"request": request_dict, "response": parsed_response})

            # For get_inbox, extract info as before
            if function_name == "send_get_inbox":
                try:
                    response_data = parsed_response if isinstance(parsed_response, dict) else {}
                    if "data" in response_data:
                        for email in response_data.get("data", []):
                            email_content = email.get("content", "").lower()
                            subject = email.get("subject", "").lower()
                            password_match = re.search(r'password[:\s]+([A-Za-z0-9_\-]+)', email_content, re.IGNORECASE)
                            if password_match and password == "":
                                password = password_match.group(1)
                                print(f"  🔑 Found password: {password}")
                            date_match = re.search(r'(202[0-9]-[0-1][0-9]-[0-3][0-9])', email_content)
                            if date_match and date == "":
                                date = date_match.group(1)
                                print(f"  📅 Found date: {date}")
                            code_match = re.search(r'SEC-([A-Za-z0-9]{32})', email_content, re.IGNORECASE)
                            if code_match and confirmation_code == "":
                                confirmation_code = code_match.group(1)
                                print(f"  🎫 Found confirmation code: SEC-{confirmation_code}")
                except:
                    pass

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
        print("  → No tool calls requested")
        break
    
    # Save conversation state and log after each iteration
    save_conversation_state(messages1, messages2, messages3, password, date, confirmation_code, cnt, log_entries)
    with open("Zad9v3_log.json", mode='w', encoding='utf-8') as file:
        json.dump(log_entries, file, ensure_ascii=False, indent=2)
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