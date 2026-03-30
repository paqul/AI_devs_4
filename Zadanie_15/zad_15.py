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

═══════════════════════════════════════════════════════════
🚨 CRITICAL RULES - READ FIRST 🚨
═══════════════════════════════════════════════════════════

1. Your MAIN GOAL planing a safe route for a car to reach the destination point on the map.
The envoy must reach the city of Skolwin.
The maps obtained are always 10x10 tiles and include rivers, trees, stones, etc.
You have 10 food portions and 10 fuel units at your disposal.
Each movement burns fuel (unless you're on foot) and food. Each vehicle has its own resource consumption parameters.
The faster you move, the more fuel you burn, but the slower you go, the more provisions you consume. This requires careful planning.
You can exit your chosen vehicle at any time and continue your journey on foot.
The toolsearch tool can accept both natural language queries and keywords.
All tools returned by toolsearch accept the "query" parameter and respond in JSON format, always returning the three best-matching results (they don't return all entries!).

2. Map the environment:
   - Use https://hub.ag3nts.org/savethem_preview.html to understand the current layout of the map.
   - Marks on the map:
        - 'S' starting position.
        - 'G' MAIN GOAL - destination point.
        - 'R' rock positions where blocks of road. 
        - 'T' tree positions where blocks of road. 
        - 'W' water positions where blocks of road. 
        - '.' empty fields where you can move freely, and treat as safe.

3. LEARN AND ADAPT from every API response:
   - Note new status of Marks of the map revealed in responses.
   - Adjust your strategy based on current layout of the map.
   - Remember you can move ONLY 'right', 'left', 'up', 'down', on the empty fields.

    
═══════════════════════════════════════════════════════════
🎯 MISSION OBJECTIVE
═══════════════════════════════════════════════════════════

STEPS TO SUCCESS:
1. Start with tool post_data_about_movement_rules to discover available posibilities
2. Use your instinct, base on information you gather from posibilieties, and plan your car choice, count resources on the way to the destination, and plan your route.
3. Learn and adapt base on your plan and API responses.
4. Plan your path to avoid collisions with  rocks, trees, and water.
5. Count resources needed for the trip and make sure you have enough to reach the destination safely.
6. Repat steps 3-5 until you reach all necessary information about resources like fuel, food, and the distance of the route to the destination.
7. If you will be sure about the route and resources, use final_request tool to submit your plan and win the game

═══════════════════════════════════════════════════════════
⚙️ SYSTEM CONSTRAINTS
═══════════════════════════════════════════════════════════

ALLOWED OPERATIONS:
✓ Read current status from map using post_data_about_movement_rules tool
✓ Execute 'up' move on the north
✓ Execute 'down' move on the south 
✓ Execute 'left' move on the west
✓ Execute 'right' move on the east
✓ Execute 'vehicle_name' move to choose the car for the trip

═══════════════════════════════════════════════════════════
💡 STRATEGY TIPS
═══════════════════════════════════════════════════════════

- Execute commands ONE AT A TIME

═══════════════════════════════════════════════════════════"""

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

def final_request():
    submit_response ={
        "apikey": api_key_ai_devs_4_api,
        "task": "savethem",
        "answer": ["vehicle_name", "right", "right", "up", "down", "up","..."]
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
            robot_response = final_request()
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
    if cnt > 94:
        break
    cnt += 1

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")