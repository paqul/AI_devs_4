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
# client = OpenAI(api_key=my_api_key)
client_azure = AzureOpenAI(api_key=azure_api_key, azure_endpoint=azure_endpoint, api_version=api_version, azure_deployment=model_name_gpt)
# client2 = OpenAI(api_key=my_api_key)

messages = [] 
system_prompt = f"""You are a Operational Logistician. Your task is plan resources and logistics operations for trip.

MAIN GOAL reach a destination point in the most efficient way possible, while managing resources and navigating terrain challenges.
LEARN AND ADAPT from every API response!!
Availble requests to API:
- POST /api/toolsearch with body {{"apikey": api_key_ai_devs_4_api, "query": "<your_query_here>"}} to get notes about movement rules and terrain. Example query: "I need notes about movement rules and terrain" or different phrase according to JSON format required by the tool.
- POST /verify with body {{"apikey": api_key_ai_devs_4_api, "task": "savethem", "answer": ["<your_array_command_here>"]}} to send final command to the robot. Example command: ["move forward 10 meters"].
"""

first_message = """As a first message, listen your instinct and execute tool post_data_about_movement_rules and send phrase 'I need notes about movement rules and terrain' or different phrase according to JSON format required by the tool. This will give you information about the terrain and movement rules, which is crucial for planning your route and resource management."""
system_message = {"role": "system", "content": system_prompt}
messages.append(system_message)
initial_message = {"role": "user", "content": first_message}
messages.append(initial_message)


tools = [
    {
        "type": "function",
        "function": {
            "name": "post_data_about_movement_rules",
            "description": "Send message to get notes about movement rules and terrain.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "A natural language query or keywords to get information about movement rules and terrain. Example: 'I need notes about movement rules and terrain' or different phrase according to JSON format required by the tool."
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "final_request",
            "description": "This is tool to finish a game by sending final message as as setup of commands to execute. The content of the message should be a JSON object with the following format: {\"query\": [\"<your_command_here>\"]}.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        },
                     }
                },
                "required": ["query"],
                "additionalProperties": False
            }
        }
    }
]

client = OpenAI(api_key=my_api_key)
# part_debug_path = "Zadanie_13/savethem_log" # DEBUG
part_debug_path = "savethem_log" # NORMAL RUN
# Initialize separate message logs for each agent
savethem_log = []
Path(part_debug_path).mkdir(parents=True, exist_ok=True)
SAVETHEM_LOG_FILE = f"savethem_log{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

########################################

def post_data_about_movement_rules(message):
    submit_response ={
        "apikey": api_key_ai_devs_4_api,
        "query": message
        }
    submit_response = requests.post("https://hub.ag3nts.org/api/toolsearch", json=submit_response)
    return submit_response.text

def final_request(message: list):
    submit_response ={
        "apikey": api_key_ai_devs_4_api,
        "task": "savethem",
        "answer": message
    }
    submit_response = requests.post("https://hub.ag3nts.org/verify", json=submit_response)
    return submit_response.text


cnt = 0
while True:
    print(f"\n--- Iteration {cnt+1} ---")
    response_gpt = client_azure.chat.completions.create(
            model=model_name_gpt,
            # max_tokens=4500,
            max_completion_tokens=1000,
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )
    response = response_gpt.choices[0].message
    print("\nGPT-4o response:", response.content)
    api_response = None
    hub_response = None
    
    if response.tool_calls and len(response.tool_calls) > 0:
        if response.tool_calls[0].function.name == "final_request":
            tool_called = response.tool_calls[0]
            args = json.loads(tool_called.function.arguments)
            commands = args.get("query", args) if isinstance(args, dict) else args
            robot_response = final_request(commands)
            print(f"\nResponse from robot: {robot_response}")
            if json.loads(robot_response)['code'] == -920:
                pass
                # messages.append({"role": "user", "content": "Next command HAVE TO SEND 'reset' by the tool send_message_to_robot"}) # gpt-4o-mini
            else:
                messages.append({"role": "function", "name": tool_called.function.name, "content": robot_response}) # gpt-4o-mini
                messages.append({"role": "user", "content": f"The API responded: {robot_response}. Please analyze and adjust your instructions, then make a decision on the next command to send to the robot."})

        elif response.tool_calls[0].function.name == "post_data_about_movement_rules":
            tool_called = response.tool_calls[0]
            http_response = post_data_about_movement_rules(tool_called.function.arguments)
            print(f"\nResponse from API: {http_response}")
            if json.loads(http_response)['code'] == -9999:
                time.sleep(60)  # Sleep for 60 seconds if rate limited
            elif json.loads(http_response)['code'] == -733:
                time.sleep(json.loads(http_response)['ban']['ttl_seconds'])
            elif json.loads(http_response)['code'] == -735:
                time.sleep(json.loads(http_response)['ban']['seconds_left'])
            # elif json.loads(http_response)['code'] == -871:
            #     time.sleep(60)  # Sleep for 60 seconds if invalid password
            messages.append({"role": "function", "name": tool_called.function.name, "content": http_response}) # gpt-4o-mini
            messages.append({"role": "user", "content": f"The API responded: {http_response}. Please analyze and adjust your instructions, then make a decision on the next command to send to the robot."})

    if response.content:
        messages.append({"role": "assistant", "content": response.content})
       

    if response.content:
        with open(f"{part_debug_path}/{SAVETHEM_LOG_FILE}", 'a+') as f:
            json.dump({"request": messages, "response": response.content}, f, indent=2)
    if api_response:
        with open(f"{part_debug_path}/{SAVETHEM_LOG_FILE}", 'a+') as f:
            json.dump({"request": tool_called.function.arguments, "response": json.loads(api_response)}, f, indent=2)


#############################
    if cnt > 0 and cnt % 20 == 0:
        messages.append({"role": "user", "content": f"You have completed {cnt} iterations. Based on all the information gathered so far, please submit your best current route plan now using the final_request tool. Do not wait — use what you know."})

    if cnt > 99:
        break
    cnt += 1

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")