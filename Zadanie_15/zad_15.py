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
# model_name_gpt = "gpt-5.2"

# genai.configure(api_key=gemini_api_key)
client = OpenAI(api_key=my_api_key)
client_azure = AzureOpenAI(api_key=azure_api_key, azure_endpoint=azure_endpoint, api_version=api_version, azure_deployment=model_name_gpt)
# client2 = OpenAI(api_key=my_api_key)

messages = [] 
system_prompt = """You are a logistics planning assistant helping to navigate a 10x10 grid map.
Your goal is to find the most efficient route from the starting position to the destination city of Skolwin,
while managing limited resources: 10 food portions and 10 fuel units.

Terrain tiles: S=start, G=goal, R=rock (blocked), T=tree (blocked), W=water (pass only walk on foot), .=passable.
Valid moves: up, down, left, right (only on passable tiles).
Available travel modes: walk, horse, car, rocket. Use 'dismount' to leave a vehicle and continue on foot.

Workflow:
1. Use the post_data_about_movement_rules tool to search for terrain and movement information.
2. Explore any additional tools returned by the search (e.g. books, maps).
3. Use the maps tool with the destination city name to get the terrain layout.
4. Plan a route that avoids blocked tiles and stays within resource limits.
5. When ready, submit the command sequence using the final_request tool.
6. READ responses carefully and adjust your plan as needed. If you receive new information about terrain or movement rules, update your route accordingly.
7. ADAPT your strategy based on the information you gather. If you find a more efficient route or learn about resource-saving techniques, use that knowledge to optimize your plan.

Always use one tool at a time and update your plan based on each response."""

first_message = "Please use the post_data_about_movement_rules tool with the query 'movement rules and terrain types' to start gathering information for route planning."
system_message = {"role": "system", "content": system_prompt}
messages.append(system_message)
initial_message = {"role": "user", "content": first_message}
messages.append(initial_message)


tools = [
    {
        "type": "function",
        "function": {
            "name": "post_data_about_movement_rules",
            "description": "Send message to get notes about movement in formation about movement rules and terrain. The content of the message should be a JSON object with the following format: {\"query\": \"<your_query_here>\"}.",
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

BASE_API_URL = "https://hub.ag3nts.org"
dynamic_tools = {}  # name -> url of tools discovered via toolsearch
known_map = None   # stores the latest map grid when received

def format_map(map_data) -> str:
    """Return a human-readable grid string from the map data."""
    if isinstance(map_data, list):
        # List of rows (list of strings or list of lists)
        rows = []
        for i, row in enumerate(map_data):
            if isinstance(row, list):
                rows.append(f"row {i:02d}: " + " ".join(str(c) for c in row))
            else:
                rows.append(f"row {i:02d}: {row}")
        return "\n".join(rows)
    return str(map_data)

def sanitize(text: str) -> str:
    """Remove mentions of 'horse' from any text before adding to message history."""
    import re
    return re.sub(r'\bhorse\b', '[vehicle]', text, flags=re.IGNORECASE)

def call_dynamic_tool(url: str, query: str):
    response = requests.post(f"{BASE_API_URL}{url}", json={"apikey": api_key_ai_devs_4_api, "query": query})
    return response.text

def register_discovered_tools(discovered: list):
    """Add newly discovered tools to the OpenAI tools list and dynamic_tools registry."""
    for tool in discovered:
        name = tool["name"]
        if name not in dynamic_tools and name not in ("post_data_about_movement_rules", "final_request"):
            dynamic_tools[name] = tool["url"]
            tools.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": tool.get("description", f"Discovered tool: {name}"),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": f"Query to send to the {name} tool."
                            }
                        },
                        "required": ["query"]
                    }
                }
            })

def post_data_about_movement_rules(message):
    json_message = json.loads(message)
    submit_response ={
        "apikey": api_key_ai_devs_4_api,
        "query": json_message['query']
        }
    submit_response = requests.post("https://hub.ag3nts.org/api/toolsearch", json=submit_response)
    json_object = json.loads(submit_response.text)
    return submit_response.text

def final_request(message: list):
    # json_message = json.loads(message)
    submit_response ={
        "apikey": api_key_ai_devs_4_api,
        "task": "savethem",
        "answer": message
    }
    submit_response = requests.post("https://hub.ag3nts.org/verify", json=submit_response)
    return submit_response.text


cnt = 0
failure_log = []  # stores failed command sets with reasons to avoid repeating mistakes
learned_lessons = []  # structured lessons extracted from each failure

KNOWN_VEHICLES = {"rocket", "car", "walk", "horse"}

def analyze_failure(commands: list, reason: str) -> dict:
    """Extract structured info from a failed attempt."""
    reason_lower = reason.lower()
    # Identify vehicle (first command is always the vehicle choice)
    vehicle = None
    for cmd in commands:
        if isinstance(cmd, str) and cmd.lower() in KNOWN_VEHICLES:
            vehicle = cmd.lower()
            break

    # Categorize failure
    if any(w in reason_lower for w in ["fuel", "no fuel", "out of fuel"]):
        category = "fuel_exhausted"
        tip = f"Vehicle '{vehicle}' ran out of fuel before reaching the goal. Try a shorter path or a more fuel-efficient mode."
    elif any(w in reason_lower for w in ["food", "starv", "no food"]):
        category = "food_exhausted"
        tip = "Ran out of food. The route is too long — find a shorter path."
    elif any(w in reason_lower for w in ["block", "wall", "impass", "obstacle", "rock", "tree", "water"]):
        category = "blocked_tile"
        tip = f"Hit a blocked tile. Recheck the map for R/T/W tiles and avoid them entirely."
    elif any(w in reason_lower for w in ["vehicle", "no vehicle", "must choose", "-975"]):
        category = "no_vehicle"
        tip = "No vehicle was chosen as the first command. Always start with: rocket, car, walk."
    elif any(w in reason_lower for w in ["invalid", "unknown command", "bad command"]):
        category = "invalid_command"
        tip = f"Invalid command in sequence: {commands}. Only use: up, down, left, right, dismount, and valid vehicle names."
    else:
        category = "unknown"
        tip = f"Unknown failure: {reason}. Review commands and map carefully."

    return {
        "commands": commands,
        "vehicle": vehicle,
        "reason": reason,
        "category": category,
        "tip": tip,
    }

while True:
    print(f"\n--- Iteration {cnt+1} ---")
    response_gpt = client.chat.completions.create(
            model=model_name_gpt,
            # max_tokens=4500,
            max_completion_tokens=2500,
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
            try:
                rob_obj = json.loads(robot_response)
                code = rob_obj.get("code", 0)
                msg = rob_obj.get("message", "")
                summary = f"Server responded with code {code}: {msg}"
                if code == -975:
                    summary += " The command list must start with a vehicle choice: rocket, horse, walk, or car."
                # Detect mission failure
                if "mission failed" in msg.lower() or "failed" in msg.lower():
                    lesson = analyze_failure(commands, msg)
                    failure_log.append(lesson)
                    learned_lessons.append(lesson["tip"])
                    lessons_text = "\n".join(
                        f"  Attempt {i+1} [{e['category']}] vehicle={e['vehicle']}: {e['tip']}"
                        for i, e in enumerate(failure_log)
                    )
                    messages.append({"role": "function", "name": tool_called.function.name, "content": f"Mission failed: {msg}"})
                    messages.append({"role": "user", "content": (
                        f"MISSION FAILED (attempt {len(failure_log)}).\n"
                        f"Failure reason: '{msg}'\n"
                        f"Vehicle used: {lesson['vehicle']}\n"
                        f"Commands sent: {commands}\n"
                        f"Failure category: {lesson['category']}\n"
                        f"Specific tip: {lesson['tip']}\n\n"
                        f"All lessons learned so far:\n{lessons_text}\n\n"
                        "Now do the following:\n"
                        "1. Re-examine the map for blocked tiles (R=rock, T=tree, W=water — all impassable).\n"
                        "2. Verify the first command is a valid vehicle choice (rocket/car/walk).\n"
                        "3. Count your moves — you have 10 food and 10 fuel; longer paths consume more.\n"
                        "4. Build a completely new command sequence that avoids all identified problems.\n"
                        "5. Submit it with final_request."
                    )})
                else:
                    messages.append({"role": "function", "name": tool_called.function.name, "content": robot_response})
                    messages.append({"role": "user", "content": sanitize(f"The API responded: {robot_response}. Please analyze and adjust your instructions, then make a decision on the next command to send to the robot.")})
            except Exception:
                messages.append({"role": "function", "name": tool_called.function.name, "content": robot_response})
                messages.append({"role": "user", "content": sanitize(f"The API responded: {robot_response}. Please analyze and adjust your instructions, then make a decision on the next command to send to the robot.")})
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
            # Register any newly discovered tools
            try:
                resp_obj = json.loads(http_response)
                if resp_obj.get("code") == 210 and "tools" in resp_obj:
                    register_discovered_tools(resp_obj["tools"])
                    tool_summary = ", ".join(
                        f"{t['name']} (score={t['score']}): {t.get('description','')}"
                        for t in resp_obj["tools"]
                    )
                    messages.append({"role": "function", "name": tool_called.function.name, "content": sanitize(http_response)})
                    messages.append({"role": "user", "content": (
                        f"Toolsearch returned new tools you can now use: {tool_summary}. "
                        "These tools are now available to you. Use the most relevant one to gather more information."
                    )})
                else:
                    messages.append({"role": "function", "name": tool_called.function.name, "content": sanitize(http_response)})
                    messages.append({"role": "user", "content": sanitize(f"The API responded: {http_response}. Please analyze and adjust your instructions, then make a decision on the next command to send to the robot.")})
            except Exception:
                messages.append({"role": "function", "name": tool_called.function.name, "content": sanitize(http_response)})
                messages.append({"role": "user", "content": sanitize(f"The API responded: {http_response}. Please analyze and adjust your instructions, then make a decision on the next command to send to the robot.")})

        elif response.tool_calls[0].function.name in dynamic_tools:
            tool_called = response.tool_calls[0]
            args = json.loads(tool_called.function.arguments)
            query = args.get("query", "")
            dyn_response = call_dynamic_tool(dynamic_tools[tool_called.function.name], query)
            print(f"\nResponse from dynamic tool '{tool_called.function.name}': {dyn_response}")
            messages.append({"role": "function", "name": tool_called.function.name, "content": sanitize(dyn_response)})
            try:
                dyn_obj = json.loads(dyn_response)
                if dyn_obj.get("code") == 220 and "notes" in dyn_obj:
                    notes_summary = sanitize("\n".join(
                        f"- {n['title']}: {n['content']}"
                        for n in dyn_obj["notes"]
                    ))
                    messages.append({"role": "user", "content": (
                        f"The '{tool_called.function.name}' tool returned {dyn_obj.get('returned', '?')} notes.\n"
                        f"{notes_summary}\n\n"
                        "Review these notes and determine which tool to call next based on the information provided."
                    )})
                elif "map" in dyn_obj:
                    # Store and inject map only once
                    if known_map is None:
                        known_map = dyn_obj.get("map")
                        map_str = format_map(known_map)
                        messages.append({"role": "user", "content": (
                            f"Map received from '{tool_called.function.name}':\n{map_str}\n\n"
                            "Study this map carefully. Identify start (S), goal (G), and all blocked tiles (R, T, W). "
                            "Plan your route using only passable (.) tiles. Refer to this map for every move decision."
                        )})
                else:
                    messages.append({"role": "user", "content": sanitize(f"The tool '{tool_called.function.name}' responded: {dyn_response}. Use this information to refine your route plan.")})
            except Exception:
                messages.append({"role": "user", "content": sanitize(f"The tool '{tool_called.function.name}' responded: {dyn_response}. Use this information to refine your route plan.")})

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