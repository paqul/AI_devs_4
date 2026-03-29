import sys
import time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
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
from deterministic_funcion import save_to_json

#################### RUN NGROK ##########################
# 'ngrok http 9993' # RUN LOCAL SERVER ON PORT 9993

class MyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        response = {
            "message": "Welcome",
            "description": "Send and Receive your Package!"
        }
        self.wfile.write(json.dumps(response).encode("utf-8"))


# messages = [] 
# system_prompt = f"""You are a robot operator. Your task is move robot to destination point.
# ═══════════════════════════════════════════════════════════
# 🚨 CRITICAL RULES - READ FIRST 🚨
# ═══════════════════════════════════════════════════════════

# 1. Your MAIN GOAL is to reach position (5,7) on the map, without any collisions with moving blocks.
#    You start at position (5,1).

# 2. Map the environment:
#    - Use get_current_status_mapping to understand the current layout.
#    - Map is divided for 5x7 grid reference, with (1,1) at top-left and (5,7) at bottom-right.
#    - Marks on the map:
#         - 'P' starting position (5,1).
#         - 'G' MAIN GOAL - position (5,7).
#         - 'B' postions where blocks of reactor are located. 
#         - '.' empty fields where you can move.

# 3. LEARN AND ADAPT from every API response:
#    - Note new status of moving blocks revealed in responses.
#    - Observe rotation of blocks behavior patterns.
#    - Adjust your strategy based on moving blocks messages.
#    - Remember you can move ONLY 'right', 'left', or 'wait' for blocks to clear the path.

# 4. Blocks behavior:
#    - Blocks move up and down in a cycle, with each block occupying two spaces.
#    - Each reactor block occupies exactly two spaces and moves up and down cyclically. When it reaches the highest position, it begins to return to the bottom, and when it reaches the lowest position, it returns to the top.
#    - The blocks only move when you issue commands. This means that waiting, for example, 10 seconds won't change anything on the board. If you want the board state to change without moving the robot, send the wait command.
#    - The blocks move in a fixed pattern. For example, if you see that after sending 'right' command, the block in position (3,4) moved up, you can expect that after sending 'right' command again, the same block will move up again.

# ═══════════════════════════════════════════════════════════
# 🎯 MISSION OBJECTIVE
# ═══════════════════════════════════════════════════════════

# STEPS TO SUCCESS:
# 1. Start with 'start' to discover available commands
# 2. Use get_current_status_mapping to understand the map layout and block positions
# 3. Analyze the movement patterns of the blocks
# 4. Plan your path to avoid collisions with moving blocks
# 5. Execute commands to move towards the goal
# 6. Adjust your strategy based on block movements
# 7. Reach the destination safely
# 8. If will be blocked, use 'wait' to let blocks move and clear the path
# 9. If you make a mistake, use 'reset' to start over

# ═══════════════════════════════════════════════════════════
# ⚙️ SYSTEM CONSTRAINTS
# ═══════════════════════════════════════════════════════════

# ALLOWED OPERATIONS:
# ✓ Read current status from map using get_current_status_mapping tool
# ✓ Execute 'start' command to initialize the system
# ✓ Execute 'right' or 'left' to move the robot in the desired direction
# ✓ Execute 'wait' command to wait before obstacles on the way to destination are cleared
# ✓ Execute 'reset' command if you screw up and need to start again from scratch

# ═══════════════════════════════════════════════════════════
# 💡 STRATEGY TIPS
# ═══════════════════════════════════════════════════════════

# - Execute commands ONE AT A TIME

# ═══════════════════════════════════════════════════════════"""

# first_message = """As a first message send the command 'start' by using tool send_message_to_robot."""
# system_message = {"role": "system", "content": system_prompt}
# messages.append(system_message)
# initial_message = {"role": "user", "content": first_message}
# messages.append(initial_message)

# tools = [
#     {
#         "type": "function",
#         "function": {
#             "name": "get_current_status_mapping",
#             "description": "Sending get request to https://hub.ag3nts.org/reactor_preview.html to get current map status. Use this tool to understand the current layout of the map, including the position of the robot, the goal, and the moving blocks. This information is crucial for planning your moves and avoiding collisions.",
#             "parameters": {
#             }
#         }
#     },
#     {
#         "type": "function",
#         "function": {
#             "name": "send_message_to_robot",
#             "description": "Send a command to the robot. The command should be a valid instruction such as 'start', 'right', 'left', 'wait', or 'reset'. Use this tool to control the robot's movements and actions as you navigate towards the goal while avoiding moving blocks.",
#             "parameters": {
#                 "type": "object",
#                 "properties": {
#                     "command": {
#                         "type": "string",
#                         "description": "The command to execute on the robot. This should be a valid instruction such as 'start', 'right', 'left', 'wait', or 'reset'."
#                     }
#                 },
#                 "required": ["command"],
#                 "additionalProperties": False
#             }
#         }
#     }
# ]

# client = OpenAI(api_key=my_api_key)
# part_debug_path = "Zadanie_14/logs_robots" # DEBUG
# # part_debug_path = "logs_robots" # NORMAL RUN
# # Initialize separate message logs for each agent
# shell_log = []
# hub_log = []
# Path(part_debug_path).mkdir(parents=True, exist_ok=True)
# ROBOT_LOG_FILE = f"robot_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
# RESPONSE_LOG_FILE = f"response_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

# ########################################
# def send_message_to_robot(messages):
#     msg = json.loads(messages)
#     request = {
#             "apikey": api_key_ai_devs_4_api,
#             "task": "reactor",
#             "answer": {
#                 "command": msg["command"]
#                 }
#             }
#     submit_response = requests.post("https://hub.ag3nts.org/verify", json=request)
#     return submit_response.text

def final_message():
    msg = {
        "apikey": api_key_ai_devs_4_api,
        "task": "negotiations",
        "answer": {
            "action": "check"
        }
    }
    final_response = requests.post("https://hub.ag3nts.org/verify", json=msg)
    return final_response.text

response = final_message()
print(f"\nFinal response: {response}")

# ########################################

# cnt = 0
# while True:
#     print(f"\n--- Iteration {cnt+1} ---")
#     response_gpt = client_azure.chat.completions.create(
#             model=model_name_gpt,
#             # max_tokens=4500,
#             max_completion_tokens=1000,
#             messages=messages,
#             tools=tools,
#             tool_choice="auto"
#         )
#     response = response_gpt.choices[0].message
#     print("\nGPT-4o response:", response.content)
#     api_response = None
#     hub_response = None
    
#     if response.tool_calls and len(response.tool_calls) > 0:
#         if response.tool_calls[0].function.name == "send_message_to_robot":
#             tool_called = response.tool_calls[0]
#             robot_response = send_message_to_robot(tool_called.function.arguments)
#             print(f"\nResponse from robot: {robot_response}")
#             if json.loads(robot_response)['code'] == -920:
#                 messages.append({"role": "user", "content": "Next command HAVE TO SEND 'reset' by the tool send_message_to_robot"}) # gpt-4o-mini
#             else:
#                 messages.append({"role": "function", "name": tool_called.function.name, "content": robot_response}) # gpt-4o-mini
#                 messages.append({"role": "user", "content": f"The API responded: {robot_response}. Please analyze and adjust your instructions, then make a decision on the next command to send to the robot."})

#         elif response.tool_calls[0].function.name == "get_current_status_mapping":
#             tool_called = response.tool_calls[0]
#             http_response = get_current_status_mapping()
#             print(f"\nResponse from API: {http_response}")
#             if json.loads(http_response)['code'] == -9999:
#                 time.sleep(60)  # Sleep for 60 seconds if rate limited
#             elif json.loads(http_response)['code'] == -733:
#                 time.sleep(json.loads(http_response)['ban']['ttl_seconds'])
#             elif json.loads(http_response)['code'] == -735:
#                 time.sleep(json.loads(http_response)['ban']['seconds_left'])
#             # elif json.loads(http_response)['code'] == -871:
#             #     time.sleep(60)  # Sleep for 60 seconds if invalid password
#             messages.append({"role": "function", "name": tool_called.function.name, "content": http_response}) # gpt-4o-mini
#             messages.append({"role": "user", "content": f"The API responded: {http_response}. Please analyze and adjust your instructions, then make a decision on the next command to send to the robot."})

#     if response.content:
#         messages.append({"role": "assistant", "content": response.content})
       

#     if response.content:
#         with open(f"{part_debug_path}/{RESPONSE_LOG_FILE}", 'a+') as f:
#             json.dump({"request": messages, "response": response.content}, f, indent=2)
#     if api_response:
#         with open(f"{part_debug_path}/{ROBOT_LOG_FILE}", 'a+') as f:
#             json.dump({"request": tool_called.function.arguments, "response": json.loads(api_response)}, f, indent=2)


# #############################
#     if cnt > 24:
#         break
#     cnt += 1

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")