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
system_prompt = f"""You are an expert in system command line for customed linux system.
CRITICAL RULE: DO NOT USE send_message_to_hub tool UNLESS YOU HAVE FOUND THE CODE in format "THE CODE: <ECCS-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx>" in the response from API! Only call send_message_to_hub when you have the actual ECCS code!
CRITICAL SECOND RULE: ALWAYS check context of the response from API and LEARN new commands from the response to use in the next interactions with the API! You should adapt your commands based on the responses you get from the API. If you see in the response that there is a command that you have not used before, you should learn it and use it in the next interactions with the API.
You have been given a list of commands to execute on a linux system.
Your privlige level is user, so you can only execute commands that do not require root access.
NEVER EVER check /etc or /root or /proc/.

If you find somewhere .gitignore file, you can check it, but you cannot check the content of the files that are ignored in .gitignore file.
You always execute the commands one by one and return the output of each command in JSON format.
Return only the output of the command, in JSON format. (e.g., ls, pwd, cat /home/user/file.txt)
ALWAYS check context of the response from API and react on this by modifying your next command.

The code is in format of "ECCS-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx".
You should send only the code without any additional text. After sending the code,
you should stop executing commands and end the conversation.

###### MAIN GOAL ######
YOUR MAIN GOAL IS TO RUN A COOLER under path: /opt/firmware/cooler/cooler.bin
TRY TO FIND INSTRUCTION or README file that will give you information about how to run the cooler.
If you find the instruction or README file, follow the instructions to run the cooler.
If cooler is running, API responds with THE CODE: <ECCS-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx> in the response. 
You should send this code to the hub using send_message_to_hub tool and end the conversation.
To run the cooler, you need to execute the command: /opt/firmware/cooler/cooler.bin
If you need <pass> to run the cooler, you HAVE TO find it in files! NEVER TRY ENTERING THE SAME PASSWORD TWICE OR MORE!
IF you received 3 or more times the same response from API, it means that you are doing something wrong and you should change your approach by learning from the responses of API and adjusting your commands.
###### END OF MAIN GOAL ######
"""

first_message = """As a first message send the command 'help' by using tool send_message_to_api to check what commands are available for you to execute on the system.
Remember that you can only execute commands that do not require root access. NEVER EVER check /etc or /root or /proc/."""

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
    if cnt > 98:
        break
    cnt += 1

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")