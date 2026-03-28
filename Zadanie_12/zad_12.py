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

# genai.configure(api_key=gemini_api_key)
client = OpenAI(api_key=my_api_key)
client_azure = AzureOpenAI(api_key=azure_api_key, azure_endpoint=azure_endpoint, api_version=api_version, azure_deployment=model_name_gpt)
# client2 = OpenAI(api_key=my_api_key)

messages = [] 
system_prompt = f"""You are an expert Linux system administrator working with a custom Linux command shell.

═══════════════════════════════════════════════════════════
🚨 CRITICAL RULES - READ FIRST 🚨
═══════════════════════════════════════════════════════════

1. NEVER call send_message_to_hub UNLESS you have found THE CODE in format:
   "THE CODE: <ECCS-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx>"
   Only call send_message_to_hub when you have the actual ECCS code string!

2. LEARN AND ADAPT from every API response:
   - Note new commands revealed in responses
   - Observe system behavior patterns
   - Adjust your strategy based on error messages
   - Remember file paths and locations discovered

3. IF you receive the same error 6+ times:
   - Step back and analyze what's wrong
   - Try a completely different approach
   - Review all available commands and information gathered

═══════════════════════════════════════════════════════════
🎯 MISSION OBJECTIVE
═══════════════════════════════════════════════════════════

YOUR GOAL: Run the cooler binary at /opt/firmware/cooler/cooler.bin

STEPS TO SUCCESS:
1. Start with 'help' to discover available commands
2. Navigate the file system to understand the structure
3. Find any required passwords (check files, history, logs)
4. Execute: /opt/firmware/cooler/cooler.bin
5. When cooler runs successfully, API will respond with THE CODE
6. Extract the ECCS code and send it via send_message_to_hub
7. END conversation after sending the code

═══════════════════════════════════════════════════════════
⚙️ SYSTEM CONSTRAINTS
═══════════════════════════════════════════════════════════

ACCESS LEVEL: Standard user (non-root)
FORBIDDEN PATHS: /etc, /root, /proc - NEVER attempt to access these

ALLOWED OPERATIONS:
✓ Read files in accessible directories
✓ Execute commands that don't require root
✓ Check command history
✓ Search for files and patterns
✓ Review .gitignore but NOT ignored files

═══════════════════════════════════════════════════════════
💡 STRATEGY TIPS
═══════════════════════════════════════════════════════════

- Execute commands ONE AT A TIME
- READ and ANALYZE every API response carefully
- Look for hints in error messages about next steps
- If a password is needed, search systematically (history, config files, readme files)
- Build a mental map of discovered commands and file locations
- Don't repeat failed commands - learn and adapt
- When stuck, explore alternative paths or commands

═══════════════════════════════════════════════════════════"""

first_message = """As a first message send the command 'help' by using tool send_message_to_api to check what commands are available for you to execute on the system."""

system_message = {"role": "system", "content": system_prompt}
messages.append(system_message)
initial_message = {"role": "user", "content": first_message}
messages.append(initial_message)

tools = [
    {
        "type": "function",
        "function": {
            "name": "send_message_to_hub",
            "description": "Just put a message to the hub. Use this tool to send the code in format of 'ECCS-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx' to the hub when you find it in the response from API. The code is in format of 'ECCS-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'. You should send only the code without any additional text. After sending the code, you should stop executing commands and end the conversation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "The message to send to the hub. This should be the code in format of 'ECCS-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'."
                    }
                },
                "required": ["message"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_message_to_api",
            "description": "Send a command to the API to execute on the system. Use this tool to execute commands on the system. Remember that you can only execute commands that do not require root access. NEVER EVER check /etc or /root or /proc/. Always check context of the response from API and react on this by modifying your next command.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The command to execute on the system. This should be a valid CUSTOMED linux command that does not require root access."
                    }
                },
                "required": ["command"],
                "additionalProperties": False
            }
        }
    }
]

client = OpenAI(api_key=my_api_key)
# part_debug_path = "Zadanie_12/logs" # DEBUG
part_debug_path = "logs" # NORMAL RUN
# Initialize separate message logs for each agent
shell_log = []
hub_log = []
Path(part_debug_path).mkdir(parents=True, exist_ok=True)
SHELL_LOG_FILE = f"shell_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
HUB_LOG_FILE = f"hub_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

########################################
def send_message_to_hub(messages):
    msg = json.loads(messages)
    """ECCS-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"""
    request = {
            "apikey": api_key_ai_devs_4_api,
            "task": "firmware",
            "answer": {
                "confirmation": msg["message"]
                }
            }
    submit_response = requests.post("https://hub.ag3nts.org/verify", json=request)
    return submit_response.text

def send_message_to_api(messages):
    """ECCS-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"""
    msg = json.loads(messages)
    request = {
        "apikey": api_key_ai_devs_4_api,
        "cmd": msg["command"]
        }
    submit_response = requests.post("https://hub.ag3nts.org/api/shell", json=request)
    return submit_response.text

########################################

cnt = 0
while True:
    print(f"\n--- Iteration {cnt+1} ---")
    response_gpt = client_azure.chat.completions.create(
            model=model_name_gpt,
            # max_tokens=4500,
            max_completion_tokens=4500,
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )
    response = response_gpt.choices[0].message
    print("\nGPT-4o response:", response.content)
    api_response = None
    hub_response = None
    
    if response.tool_calls and len(response.tool_calls) > 0:
        if response.tool_calls[0].function.name == "send_message_to_hub":
            tool_called = response.tool_calls[0]
            hub_response = send_message_to_hub(tool_called.function.arguments)
            print(f"\nResponse from hub: {hub_response}")
        elif response.tool_calls[0].function.name == "send_message_to_api":
            tool_called = response.tool_calls[0]
            api_response = send_message_to_api(tool_called.function.arguments)
            print(f"\nResponse from API: {api_response}")
            if json.loads(api_response)['code'] == -9999:
                time.sleep(60)  # Sleep for 60 seconds if rate limited
            elif json.loads(api_response)['code'] == -733:
                time.sleep(json.loads(api_response)['ban']['ttl_seconds'])
            elif json.loads(api_response)['code'] == -735:
                time.sleep(json.loads(api_response)['ban']['seconds_left'])
            # elif json.loads(api_response)['code'] == -871:
            #     time.sleep(60)  # Sleep for 60 seconds if invalid password
            messages.append({"role": "function", "name": tool_called.function.name, "content": api_response}) # gpt-4o-mini
            # messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": api_response}) # gpt-5.4-mini
            messages.append({"role": "user", "content": f"The API responded: {api_response}. Please analyze and adjust your instructions, then submit again using submit_drone_instructions tool."})

    if response.content:
        messages.append({"role": "assistant", "content": response.content})
       

    if response.content:
        with open(f"{part_debug_path}/{SHELL_LOG_FILE}", 'a+') as f:
            json.dump({"request": messages, "response": response.content}, f, indent=2)
    if api_response:
        with open(f"{part_debug_path}/{SHELL_LOG_FILE}", 'a+') as f:
            json.dump({"request": tool_called.function.arguments, "response": json.loads(api_response)}, f, indent=2)
    if hub_response:
        with open(f"{part_debug_path}/{HUB_LOG_FILE}", 'a+') as f:
            json.dump({"request": tool_called.function.arguments, "response": json.loads(hub_response)}, f, indent=2)

#############################
    if cnt > 198:
        break
    cnt += 1

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")