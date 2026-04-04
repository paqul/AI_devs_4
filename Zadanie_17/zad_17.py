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
system_prompt = f"""You are a turbine planner-programmer. Your task is to program the wind turbine's operating schedule to obtain the power necessary to run the plant.

═══════════════════════════════════════════════════════════
MAIN GOALS
═══════════════════════════════════════════════════════════

Here's your task list:
The wind turbine can't run continuously because its battery won't allow it.
Therefore, you must only run its system when it's truly needed.
You can determine the ideal time by analyzing weather forecast results.
The APIs we provide also provide information on the status of the turbine itself and the plant's requirements.
Preparing a report for each function takes time.
We can't say how long a specific function will take to execute, but these calls are queued.
Then, you simply call the function to retrieve the generated reports.
Each generated report can only be downloaded once.
An example configuration send might look like this - in the hour, always set the minutes and seconds to zeros.
You can also send multiple configurations at once - different data format
If you manage to configure everything within 40 seconds, you're saved and can move on to the power production phase.
So never wait for the response of a function if you can do something else in the meantime. Always keep sending commands and checking for responses, and when you get the response, analyze it and adjust your strategy accordingly.

═══════════════════════════════════════════════════════════
MISSION OBJECTIVE
═══════════════════════════════════════════════════════════

STEPS TO SUCCESS:
1. Read the weather forecast for all the times when the wind is very strong and could damage the wind turbine blades. Secure the turbine (by setting the appropriate blade pitch and operating mode).
2. Determine the point where the missing energy can be generated and set the optimal blade pitch and operating mode to enable electricity production.
3. Every configuration sent to the API must be digitally signed. However, we have a code generator that will generate such codes for you 'unlockCodeGenerator'and send the generated codes along with the configuration.
4. Save the configuration using "config."
5. Finally, send an action named "done," which will verify that your configuration is correct.

ADDITIONAL INFORMATION:
1. Most functions operate asynchronously. First, you add the task to the queue, then receive the result using the "getResult" action. Responses are received in random order.
2. A gale is considered to be a windstorm if the wind exceeds the wind turbine's strength.
3. In a strong wind, the turbine should not offer any resistance and cannot produce electricity.
4. Before the final "done" test, you must perform a turbine test using "turbinecheck."
5. Each configuration point must have the correct unlock code from the "unlockCodeGenerator" function.
6. If the configuration is correct and you meet the deadline, the control center will send back a flag.


═══════════════════════════════════════════════════════════
SYSTEM CONSTRAINTS
═══════════════════════════════════════════════════════════

ALLOWED OPERATIONS:
✓ Execute 'help' command to get knowledge about the system
✓ Execute 'get' command to get data from system (e.g., 'get weather_forecast' or 'get turbine_status' or get 'documentation')
✓ Execute 'start' command to start service window. (40 seconds timer starts after this)
✓ Execute 'config' to setup the turbine configuration - but be careful, you have to provide the correct unlock code, which is a valid MD5 signature of the configuration parameters.
✓ Execute 'done' command to finish and get as a response 'FLG|*' if the configuration was correct and the turbine can start producing power.
✓ Execute <any_command> to get the response from the API for that command. This can be used after 'help' to check which command could be sent.

═══════════════════════════════════════════════════════════
STRATEGY TIPS
═══════════════════════════════════════════════════════════

- Execute commands ONE AT A TIME
- Split strategy for 2 MAIN PHASES,
- First phase is phase TO LEARN and gather information, after command 'help' and before command 'start'.
- Second phase is to EXECUTE the plan, after command 'start' and before command 'done'.
- If you get response from API with message "No completed queued response is available yet.", it means that you have to wait for the response to be generated. GO FORWARD WITH OTHER ACTIONS, and come back to check the response later.
- If you are not sure what should to do, execute 'help_user' tool, and use the information from the user to make a decision about the next command.
- If you have repeated failures or are unsure what went wrong, use the 'read_file_after_many_fails' tool — it returns a summary of API responses from previous runs so you can learn from past mistakes.

═══════════════════════════════════════════════════════════

CRITICAL RULES:
1. If you receive a response with status "queued" OR message "No completed queued response is available yet." OR any similar "not ready yet" message — DO NOT call getResult again immediately. Instead, send at least one OTHER command first (queue another data request, send a config, etc.), then come back to check getResult later.
2. NEVER call getResult twice in a row. There must always be at least one different action between two getResult calls.
3. Use the waiting time productively: queue new requests, process already-received data, prepare configurations.
4. Only call getResult when you have no other pending actions — treat it as a last resort in each iteration.
5. REMEMBER: You have only 40 seconds to complete the task, so time management is crucial.
6. IF YOU PREPARE config request, REMEMBER YOU CAN PUT MORE PARAMETERS THAN ONE AS Story Point, BUT ALL OF THEM MUST HAVE THE CORRECT UNLOCK CODE GENERATED BY unlockCodeGenerator FUNCTION, eg.:{{"apikey": "api_key_ai_devs_4_api", "task": "windpower", "answer": {{"action": "config", "configs": {{"2026-03-24 18:00:00": {{"pitchAngle": 45, "turbineMode": "production", "unlockCode": "tutaj-podpis-1"}}, "2026-03-24 22:00:00": {{"pitchAngle": 90, "turbineMode": "idle", "unlockCode": "tutaj-podpis-2"}}, "2026-03-24 02:00:00": {{"pitchAngle": 0, "turbineMode": "production", "unlockCode": "tutaj-podpis-3"}}, "2026-03-24 08:00:00": {{"pitchAngle": 45, "turbineMode": "idle", "unlockCode": "tutaj-podpis-4"}}}}}}}}

"""

first_message = """As a first message send the command 'help' by using tool send_message. This will give you more information about the system and the APIs you can use to get the necessary data to make a decision about the next steps. Remember to send only one command at a time."""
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
                "Send an action to the windpower API. "
                "ALLOWED actions (use exactly): 'help', 'get', 'config', 'start', 'done', 'getResult', 'unlockCodeGenerator'. "
                "For 'get' you MUST include 'param' — ALLOWED param values: 'weather', 'turbinecheck', 'powerplantcheck', 'documentation'. "
                "Example get: {\"action\": \"get\", \"param\": \"weather\"}. "
                "Example config: {\"action\": \"config\", \"configs\": {\"2026-03-24 20:00:00\": {\"pitchAngle\": 45, \"turbineMode\": \"production\", \"unlockCode\": \"signature-md5\"}}}. "
                "For 'unlockCodeGenerator' include the params needed to generate the unlock code signature. "
                "NEVER use any action or param value not listed above."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["help", "get", "config", "start", "done", "getResult", "unlockCodeGenerator"],
                        "description": "The action to send. Must be one of the allowed values."
                    },
                    "param": {
                        "type": "string",
                        "enum": ["weather", "turbinecheck", "powerplantcheck", "documentation"],
                        "description": "Required when action is 'get'. Must be one of the allowed param values."
                    },
                    "answer": {
                        "type": "object",
                        "description": "Full answer payload for complex actions like 'config'. Do NOT include 'apikey'.",
                        "additionalProperties": True
                    }
                },
                "additionalProperties": False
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
    request = {
            "apikey": api_key_ai_devs_4_api,
            "task": "windpower",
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
    if "api_response" in dir() and "{FLG|" in api_response:
        print(f"\n*** FLAG RECEIVED: {api_response} ***")
        break
    if cnt > 800:
        break
    cnt += 1

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")