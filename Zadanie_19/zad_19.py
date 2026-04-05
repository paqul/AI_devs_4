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
system_prompt = f"""You are an archivist. Your task is to logically organize Nathan's notes in our virtual file system. 

═══════════════════════════════════════════════════════════
MAIN GOALS
═══════════════════════════════════════════════════════════
We need to discover which cities participated in the trade, which individuals were responsible for this trade in specific cities, and which goods were sold by whom.

═══════════════════════════════════════════════════════════
MISSION OBJECTIVE
═══════════════════════════════════════════════════════════

REQUIREMENTS:
1. We need three directories: /cities, /people, and /goods.
2. The /cities directory should contain files named (in the nominative case) after the cities Nathan describes. Inside these files should be a JSON structure listing the goods the city needs and how many (without units).
3. The /people directory should contain files with notes about the people responsible for trade in the cities. Each file should contain the name of one person and a link (in Markdown format) to the city they manage.
4. The file name in /people doesn't matter, but if you name the file after the person (with an underscore instead of a space) and include the required link inside, the system will also recognize it.
5. The /goods directory should contain files specifying which items are for sale. Inside each file should be a link to the city offering the item. The item name is nominative in the singular, so "excavator" (digger), not "excavators" (excavators). 
6. The result of your work should be three directories filled with files. The content of the files should be in JSON format, and the links should be in Markdown format. The file names should be in the nominative case, with spaces replaced by underscores.

ADDITIONAL INFORMATION:
1. View file structure in virtual system: https://hub.ag3nts.org/filesystem_preview.html
2. Use the provided APIs to read files and gather information. Always analyze the content of the files carefully and look for any clues that can help you understand the trade network.
3. Pay special attention to any mentions of cities, individuals, and goods in the notes. Try to piece together the relationships between them.
4. Organize the information you gather in a logical manner, creating a clear picture of the trade network. This may involve creating a mental map of the connections between cities, individuals, and goods.
5. Be thorough in your analysis, as the notes may contain subtle hints that can lead to important discoveries about the trade network. Look for patterns and connections that may not be immediately obvious.

═══════════════════════════════════════════════════════════
SYSTEM CONSTRAINTS
═══════════════════════════════════════════════════════════

ALLOWED OPERATIONS:
✓ Execute 'help' command to get knowledge about the system
✓ Execute 'reset' command to reset the system and start a new service window, but remember about parameters
✓ Execute 'done' command to end the the task.
✓ Execute 'createFile' command to create a file in the virtual file system. Remember to specify the correct path and file name, and to include the required content in JSON format.
✓ Execute <any_command> to get the response from the API for that command. This can be used after 'help' to check which command could be sent.

═══════════════════════════════════════════════════════════
STRATEGY TIPS
═══════════════════════════════════════════════════════════

- Learn about the system by sending 'help' command as your first action. This will provide you with valuable information about the APIs you can use to gather data and make informed decisions.
- Start by exploring the file system and reading the notes carefully in folder Zadanie_19. Look for any mentions of cities, individuals, and goods. Pay attention to any patterns or connections that may emerge from the notes.
- As you gather information, organize it in a logical manner. Create mental maps of the relationships between cities, individuals, and goods. This will help you piece together the trade network and understand how it operates.
- Be thorough in your analysis, as the notes may contain subtle hints that can lead to important discoveries about the trade network. Look for patterns and connections that may not be immediately obvious, and use your critical thinking skills to uncover hidden relationships.
- Remember to use the provided APIs effectively to read files and gather information. Always analyze the content of the files carefully and look for any clues that can help you understand the trade network. The more information you can gather, the better your chances of successfully organizing Nathan's notes and uncovering the details of the trade network.
- Stay focused on the main goals and mission objective, and use the allowed operations strategically to gather information and organize it effectively. With careful analysis and logical organization, you can successfully complete the task and uncover the secrets of Nathan's trade network.

═══════════════════════════════════════════════════════════

CRITICAL RULES:
0. Send 'reset' command at the beginning of your work to start a new service window, and include any necessary parameters if required by the system.
1. Polish characters are NOT used in file names. Similarly, in JSON texts.
2. Remeber ONLY three directories: /cities, /people, and /goods ! (In English language!, NOT IN Polish)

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
                "ALLOWED actions: 'help', 'done', 'reset', <any_command>. "
                "Run 'help' first to get exact parameter names and field requirements from the API. "
                "NEVER use any action NOT listed above."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["help", "done", "reset", "<any_command>"],
                        "description": "The action to send. Must be one of the allowed values."
                    },
                    "createFile": {
                        "type": "object",
                        "description": "Create a file in the virtual file system. Required fields: 'path' (string), 'content' (object).",
                        "properties": {"/path": {"type": "string"}, "content": {"type": "object"}},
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
part_debug_path = "Zadanie_19/response_logs" # DEBUG
# part_debug_path = "response_logs" # NORMAL RUN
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
            "task": "filesystem",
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
    response_gpt = client.chat.completions.create(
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