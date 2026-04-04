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
system_prompt = f"""You are a military officer - commandeer. Your mission is to lead a team in a high-stakes operation.

═══════════════════════════════════════════════════════════
MAIN GOALS
═══════════════════════════════════════════════════════════

Your mission is to locate a partisan hiding in the ruins of Domatowo and conduct a swift evacuation.
You have APCs and reconnaissance soldiers at your disposal.
You must manage this operation to find the man we're looking for, avoid exhausting your action points, and summon a helicopter before the situation spirals out of control.
You can move around the city by APC or on foot. APCs can only operate on streets. 
Before sending anyone into the field, carefully analyze the terrain!
As soon as a reconnaissance officer finds the man, summon a rescue helicopter as quickly as possible.

═══════════════════════════════════════════════════════════
MISSION OBJECTIVE
═══════════════════════════════════════════════════════════

STEPS TO SUCCESS:
1. Reconnoiter the city map and plan your route so as not to waste action points.
2. Create appropriate units and deploy them on the board.
3. Use transporters to quickly reach key locations.
4. Drop scouts where further investigation requires action on foot.
5. Search subsequent squares with the inspect action and analyze the results using getLogs.
6. When you locate the guerrilla, call a helicopter with the callHelicopter action.
7. If you correctly locate the hiding person and complete the evacuation, HQ will send back the flag.

ADDITIONAL INFORMATION:
1. View of the city map: https://hub.ag3nts.org/domatowo_preview 
2. You have at your disposal:
    - Up to 4 transporters
    - Up to 8 scouts
    - 300 action points for the entire operation
    - 11x11 map with terrain markings
3. The most important action types have a price:
    - Creating a scout: 5 points
    - Creating a transporter: 5 points of the base fee plus an additional 5 points for each scout transported
    - Moving a scout: 7 points per tile
    - Moving a transporter: 1 point per tile
    - Inspecting a tile: 1 point
    - Deploying scouts from a transporter: 0 points

═══════════════════════════════════════════════════════════
SYSTEM CONSTRAINTS
═══════════════════════════════════════════════════════════

ALLOWED OPERATIONS:
✓ Execute 'help' command to get knowledge about the system
✓ Execute 'getMap' command to get the current map state
✓ Execute 'create' command to create a new unit (scout or transporter), but remember about parameters
✓ Execute 'move' command to move a unit on the map, but remember about parameters and action points cost
✓ Execute 'inspect' command to inspect the current tile, but remember about parameters and action points cost
✓ Execute 'getLogs' command to get logs from the last action, but remember about parameters and action points cost
✓ Execute 'callHelicopter' command to call a helicopter when you find the guerrilla, but remember about parameters and action points cost

═══════════════════════════════════════════════════════════
STRATEGY TIPS
═══════════════════════════════════════════════════════════

- Firstly analyze the map and plan your route to avoid wasting action points.
- Secondly, check your resources and create appropriate units for the mission.
- Use transporters to quickly reach key locations, but be mindful of the action points cost when transporting scouts.
- Deploy scouts next to buildings in areas that require further investigation on foot.
- First move all units to the most promising locations, then use the inspect action to search the area and getLogs to analyze the results.
- In first place, focus on areas that are more likely to hide the guerrilla, such as buildings or areas with good cover and highest floors.
- If you find the guerrilla, call a helicopter immediately to ensure a swift evacuation.
- Always keep an eye on your remaining action points and adjust your strategy accordingly to ensure mission success

═══════════════════════════════════════════════════════════

CRITICAL RULES:
1. Intercepted audio signal in Polish: "Przeżyłem. Bomby zniszczyły miasto. Żołnierze tu byli, szukali surowców, zabrali ropę. Teraz est pusto. Mam broń, jestem ranny. Ukryłem się w jednym z najwyższych bloków. Nie mam jedzenia. Pomocy."

"""

first_message = """As a first message send the command 'help' by using tool send_message. This will give you more information about the APIs you can use to get the necessary data to make a decision about the next steps."""

system_message = {"role": "system", "content": system_prompt}
messages.append(system_message)
initial_message = {"role": "user", "content": first_message}
messages.append(initial_message)

tools = [
    {
        "type": "function",
        "function": {
            "name": "send_message",
            "description": (
                "Send an action command to the domatowo API. "
                "ALLOWED actions: 'help', 'getMap', 'create', 'move', 'inspect', 'getLogs', 'callHelicopter'. "
                "Always include 'action' field. Include additional fields as required by each action: "
                "'create' requires 'type' (scout or transporter) and 'position' (x,y). "
                "'move' requires 'unitId' and 'direction' or 'destination'. "
                "'inspect' requires 'unitId'. "
                "'callHelicopter' requires 'unitId' and position of the found guerrilla. "
                "'help' and 'getMap' and 'getLogs' require no extra fields. "
                "Run 'help' first to get exact parameter names and field requirements from the API. "
                "NEVER use any action not listed above."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["help", "getMap", "create", "move", "inspect", "getLogs", "callHelicopter"],
                        "description": "The action to send. Must be one of the allowed values."
                    },
                    "type": {
                        "type": "string",
                        "enum": ["scout", "transporter"],
                        "description": "Unit type — required for 'create' action."
                    },
                    "unitId": {
                        "type": "string",
                        "description": "ID of the unit to act on — required for 'move', 'inspect', 'callHelicopter'."
                    },
                    "position": {
                        "type": "object",
                        "description": "Position object with 'x' and 'y' fields — required for 'create' and 'callHelicopter'.",
                        "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}},
                        "additionalProperties": False
                    },
                    "direction": {
                        "type": "string",
                        "description": "Movement direction for 'move' action (e.g. 'N', 'S', 'E', 'W')."
                    },
                    "destination": {
                        "type": "object",
                        "description": "Destination position for 'move' when using coordinates instead of direction.",
                        "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}},
                        "additionalProperties": False
                    }
                },
                "required": ["action"],
                "additionalProperties": True
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "func_4",
            "description": "This is a placeholder function. Replace this description with the actual functionality.",
            "parameters": {
            }
        }
    },
        {
        "type": "function",
        "function": {
            "name": "read_file_after_many_fails",
            "description": "Reads the latest saved response log file and returns its full contents to you so you can analyze previous API responses and adjust your strategy.",
            "parameters": {
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "user_help",
            "description": "Ask the user for help if you are unsure about the next steps. This can provide you with additional information or guidance to make informed decisions.",
            "parameters": {
            }
        }
    }
]

client = OpenAI(api_key=my_api_key)
# part_debug_path = "Zadanie_16/response_logs" # DEBUG
part_debug_path = "response_logs" # NORMAL RUN
response_log = []
Path(part_debug_path).mkdir(parents=True, exist_ok=True)
RESPONSE_LOG_FILE = f"response_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

########################################

def send_message(arguments):
    try:
        msg = json.loads(arguments)
    except json.JSONDecodeError as e:
        return json.dumps({"code": -1, "message": f"Malformed JSON in tool arguments: {e}. Keep arguments short and well-formed."})
    if "answer" in msg:
        answer = msg["answer"]
    else:
        answer = {k: v for k, v in msg.items() if k != "apikey"}
    answer.pop("apikey", None)  # never send apikey inside answer block
    request = {
            "apikey": api_key_ai_devs_4_api,
            "task": "domatowo",
            "answer": answer
            }
    submit_response = requests.post("https://hub.ag3nts.org/verify", json=request)
    return submit_response.text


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
    for i, e in enumerate(entries):
        resp = e.get("response", {})
        if isinstance(resp, dict):
            code = resp.get("code")
            msg = resp.get("message") or resp.get("msg") or resp.get("data") or ""
            conclusions.append(f"[{i+1}] code={code} → {str(msg)[:2000]}")
        elif isinstance(resp, str) and resp.strip():
            conclusions.append(f"[{i+1}] {resp.strip()[:2000]}")
    summary = f"Log: {latest.name} ({len(entries)} entries)\n" + "\n".join(conclusions)
    return summary

def func_4():
    pass

def user_help():
    your_message = input("Your (user) message: ")
    messages.append({"role": "user", "content": your_message})


cnt = 0
while True:
    print(f"\n--- Iteration {cnt+1} ---")
    response_gpt = client_azure.chat.completions.create(
            model=model_name_gpt,
            max_completion_tokens=1000,
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )
    response = response_gpt.choices[0].message
    print("\nGPT-4o response:", response.content)
    
    if response.tool_calls and len(response.tool_calls) > 0:
        messages.append({"role": "assistant", "content": response.content, "tool_calls": [{"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}} for tc in response.tool_calls]})
        pending_user_messages = []
        for tool_called in response.tool_calls:
            if tool_called.function.name == "send_message":
                api_response = send_message(tool_called.function.arguments)
                print(f"\nResponse from API: {api_response}")
                messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": api_response})
                api_response_data = json.loads(api_response)
                if "Service window timeout exceeded" in api_response_data.get("message", ""):
                    system_msgs = [m for m in messages if m["role"] == "system"]
                    other_msgs = [m for m in messages if m["role"] != "system"]
                    keep = max(1, len(other_msgs) // 2)  # keep newest half
                    kept = other_msgs[-keep:]
                    while kept and kept[0]["role"] in ("tool", "assistant"):
                        kept.pop(0)
                    messages[:] = system_msgs + kept
                    print(f"\n[Context trimmed: kept {keep} most recent non-system messages]")
                    pending_user_messages.append({"role": "user", "content": "Service window timed out. Context has been trimmed. Send 'start' action again to open a new service window, then re-send all required configurations."})
                elif api_response_data.get('code') == -920:
                    pending_user_messages.append({"role": "user", "content": "Next command HAVE TO SEND 'reset' by the tool send_message"})
                else:
                    pending_user_messages.append({"role": "user", "content": f"The API responded: {api_response}. Please analyze and adjust your instructions, then make a decision on the next command to send to the API."})
            elif tool_called.function.name == "read_file_after_many_fails":
                summary = read_file_after_many_fails()
                messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": json.dumps(summary)})
                pending_user_messages.append({"role": "user", "content": "File contents returned above. Analyze them and decide your next step."})
            elif tool_called.function.name == "func_4":
                pass
            elif tool_called.function.name == "user_help":
                messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": "Asking user for help."})
                user_help()
            else:
                messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": f"Unknown tool: {tool_called.function.name}"})
        messages.extend(pending_user_messages)
    elif response.content:
        messages.append({"role": "assistant", "content": response.content})
       

    if response.content:
        with open(f"{part_debug_path}/{RESPONSE_LOG_FILE}", 'a+') as f:
            json.dump({"request": messages[-1], "response": response.content}, f, indent=2)
    if response.tool_calls:
        if response.tool_calls[0].function.name == "send_message":
            with open(f"{part_debug_path}/{RESPONSE_LOG_FILE}", 'a+') as f:
                json.dump({"request": messages[-1], "response": json.loads(api_response)}, f, indent=2)
        elif response.tool_calls[0].function.name == "read_file_after_many_fails":
            with open(f"{part_debug_path}/{RESPONSE_LOG_FILE}", 'a+') as f:
                json.dump({"request": messages[-1], "response": "read_file_after_many_fails executed"}, f, indent=2)
        elif response.tool_calls[0].function.name == "func_4":
            with open(f"{part_debug_path}/{RESPONSE_LOG_FILE}", 'a+') as f:
                json.dump({"request": messages[-1], "response": "Func_4 executed"}, f, indent=2)


#############################
    last_content = str(messages[-1].get("content", "")) if messages else ""
    if "{FLG:" in last_content or "{FLG|" in last_content:
        print(f"\n*** FLAG RECEIVED: {last_content} ***")
        break
    if cnt > 800:
        break
    cnt += 1

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")