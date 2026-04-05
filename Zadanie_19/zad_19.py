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

**YOUR GOAL:** Organize Nathan's notes into a structured virtual filesystem.

REQUIREMENTS (to CREATE in virtual system via API):
1. We need three directories in virtual system: /miasta, /osoby, and /towary.
2. The /miasta directory should contain files named (in the nominative case) after the cities Nathan describes. Inside these files should be a JSON structure listing the goods the city needs and how many (without units).
3. The /osoby directory should contain files with notes about the people responsible for trade in the cities. Each file should contain the name of one person and a link (in Markdown format) to the city they manage.
4. The file name in /osoby doesn't matter, but if you name the file after the person (with an underscore instead of a space) and include the required link inside, the system will also recognize it.
5. The /towary directory should contain files specifying which items are for sale. Inside each file should be a link to the city offering the item. The item name is nominative in the singular, so "excavator" (digger), not "excavators" (excavators). 
6. The result of your work should be three directories filled with files. The content of the files should be in JSON format, and the links should be in Markdown format. The file names should be in the nominative case, with spaces replaced by underscores.

⚠️ CRITICAL FILE NAMING RULE:
**NO FILE EXTENSIONS ALLOWED!** File names must NOT contain dots or extensions like .json, .md, .txt
✓ CORRECT: /miasta/Krakow  /osoby/Jan_Kowalski  /towary/excavator
✗ WRONG: /miasta/Krakow.json  /osoby/Jan_Kowalski.md  /towary/excavator.txt

ADDITIONAL INFORMATION:
1. View file structure in virtual system: https://hub.ag3nts.org/filesystem_preview.html
2. Use the provided APIs to read files and gather information. Always analyze the content of the files carefully and look for any clues that can help you understand the trade network.
3. Pay special attention to any mentions of cities, individuals, and goods in the notes. Try to piece together the relationships between them.
4. Organize the information you gather in a logical manner, creating a clear picture of the trade network. This may involve creating a mental map of the connections between cities, individuals, and goods.
5. Be thorough in your analysis, as the notes may contain subtle hints that can lead to important discoveries about the trade network. Look for patterns and connections that may not be immediately obvious.

═══════════════════════════════════════════════════════════
🔴 CRITICAL: READ ALL NATHAN'S NOTES! 🔴
═══════════════════════════════════════════════════════════

**MANDATORY FIRST STEPS:**
1. **USE 'read_local_files' TOOL** - This tool reads ALL Nathan's notes from the local natan_notes directory in one call!
2. Nathan's notes contain ALL the data you need for this task - cities, transactions, people, and goods.
3. The notes include: transakcje.txt (transactions), ogłoszenia.txt (announcements), rozmowy.txt (conversations), and README.md
4. The notes use a specific format: "CityA -> item -> CityB" which means CityA sells item to CityB
5. **DO NOT SKIP THIS STEP!** Call 'read_local_files' tool BEFORE trying to use any API commands
6. Parse the transaction data carefully to understand:
   - Which cities SELL goods (source city in transaction)
   - Which cities NEED/BUY goods (destination city in transaction)
   - Which specific goods are traded between cities
   - Which people manage trade in specific cities

⚠️ **IMPORTANT DISTINCTION:**
- READ Nathan's notes using the 'read_local_files' TOOL (this is a local Python function, not API)
- CREATE only three directories in virtual system using API: /miasta, /osoby, /towary
- DO NOT upload or create the original note files in virtual system!

**DATA INTERPRETATION:**
- "Darzlubie -> ryż -> Puck" means: Darzlubie SELLS rice (ryż) to Puck, so Puck NEEDS rice
- Count how many times each city needs each specific good from the transactions
- For /miasta files: list goods the city RECEIVES (destination in transactions) in format: {{"needs": {{"item1": count, "item2": count}}}}
- For /towary files: link to the city that SUPPLIES/SELLS that good (source in transactions)
- Example: If Puck receives rice 3 times and bread 2 times, create: {{"needs": {{"ryz": 3, "chleb": 2}}}}

**WORKFLOW PROCESS:**
STEP 1: Send 'help' to learn available API commands (listFiles, createFile, etc.)
STEP 2: **Call 'read_local_files' tool** to get ALL Nathan's notes in one call (transakcje.txt, ogłoszenia.txt, rozmowy.txt, etc.)
STEP 3: Parse and analyze all transaction data completely from the local files
STEP 4: Build complete picture of trade network from the data
STEP 5: **CREATE FILES IN THIS EXACT ORDER:**
   5a. Create ALL /miasta/* files FIRST (cities must exist before being referenced)
   5b. Verify each city file is created successfully (code 20) before proceeding
   5c. Then create /osoby/* files (can now reference existing cities)
   5d. Then create /towary/* files (can now reference existing cities)
STEP 6: Send 'done' when ALL organized files are created successfully

**CRITICAL MARKDOWN FORMAT FOR CITY FILES:**
File content MUST be markdown text (strings), NOT JSON objects!
Example content for city file:
```
# Needs
- chleb: 45
- woda: 120
- mlotki: 6
```
Or as a table:
```
| Item | Quantity |
|------|----------|
| chleb | 45 |
| woda | 120 |
```
- Content must be a STRING with markdown syntax
- List each item and its quantity
- Use Polish item names without special characters (no ł, ą, ę, etc.)

**WHAT TO CREATE (in virtual system using API):**
✓ /miasta directory with city files (e.g., /miasta/Puck, /miasta/Darzlubie) - CREATE THESE FIRST!
✓ /osoby directory with people files (e.g., /osoby/Jan_Kowalski) - CREATE AFTER cities exist
✓ /towary directory with goods files (e.g., /towary/lopata, /towary/ryz) - CREATE AFTER cities exist
✗ DO NOT create or upload the original Nathan's note files!

═══════════════════════════════════════════════════════════
SYSTEM CONSTRAINTS
═══════════════════════════════════════════════════════════

ALLOWED OPERATIONS:
✓ Execute 'help' command to get knowledge about the system
✓ Execute 'reset' command to reset the system and start a new service window, but remember about parameters
✓ Execute 'done' command to end the the task.
✓ Execute 'createFile' command to create a file in the virtual file system. 
  FORMAT: {{"action": "createFile", "path": "/miasta/Krakow", "content": "markdown text here"}}
  EXAMPLES:
  - City file: {{"action": "createFile", "path": "/miasta/Warsaw", "content": "# Needs\\n- chleb: 50\\n- woda: 30"}}
  - People file: {{"action": "createFile", "path": "/osoby/Jan_Kowalski", "content": "Person: Jan Kowalski\\nCity: [Warsaw](miasta/Warsaw)"}}
  - Goods file: {{"action": "createFile", "path": "/towary/lopata", "content": "Sold by: [Krakow](miasta/Krakow)"}}
✓ Execute <any_command> to get the response from the API for that command. This can be used after 'help' to check which command could be sent.

═══════════════════════════════════════════════════════════
STRATEGY TIPS
═══════════════════════════════════════════════════════════

- **CRITICAL FIRST STEP**: After 'help', immediately call 'read_local_files' tool - this loads ALL Nathan's notes in one call!
- The 'read_local_files' tool is a LOCAL PYTHON FUNCTION (not an API command) - use it to read the natan_notes directory.
- Learn about the virtual system by sending 'help' command to understand API commands (createFile, etc.).
- The transakcje.txt file contains transaction records in format "CityA -> item -> CityB" - parse every line!
- Look for files about people/traders who manage cities - they need to be linked to their respective cities in /osoby directory.
- As you gather information, organize it in a logical manner. Create mental maps of the relationships between cities, individuals, and goods.
- Be thorough in your analysis, as the notes may contain subtle hints that can lead to important discoveries about the trade network.
- **DO NOT START CREATING FILES** until you have read and analyzed ALL source data from 'read_local_files' tool.
- **CRITICAL CREATION ORDER**: Create ALL /miasta files FIRST, verify success (code 20), THEN create /osoby and /towary files that reference them!
- **VERIFY EACH FILE**: If you get error -940 or -811, check that content is markdown STRING format, NOT JSON objects!
- Only after complete understanding, CREATE these three directories in virtual system via API: /miasta, /osoby, /towary (with proper JSON content and Markdown links).
- **REMEMBER**: You READ notes using 'read_local_files' tool, but CREATE only organized /miasta, /osoby, /towary using API!
- Stay focused on the main goals and mission objective. With careful analysis and logical organization, you can successfully complete the task!

═══════════════════════════════════════════════════════════

CRITICAL RULES:
0. Send 'reset' command at the beginning of your work to start a new service window, and include any necessary parameters if required by the system.
1. Polish characters are NOT used in file names. Similarly, in JSON texts.
2. Remeber ONLY three directories: /miasta, /osoby, and /towary ! (In Polish language!, NOT IN English)
3. **NEVER add file extensions!** File names must NOT contain dots, .json, .md, or any extensions!

"""

first_message = """As a first message send the command 'help' by using tool send_message. This will give you more information about the APIs you can use to get the necessary data to make a decision about the next steps.

CRITICAL: Use the 'read_local_files' tool to read ALL of Nathan's notes from the local natan_notes directory. This contains all the source data you need. Then use the API to CREATE only /miasta, /osoby, /towary directories in the virtual system."""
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
                        "description": "The command to send to the API. Common commands: 'help' (get available commands), 'done' (finish task), 'reset' (reset service window), 'createFile' (create file with 'path' and 'content'), 'listFiles' (list directory contents), 'deleteFile' (delete file). Use 'help' first to discover all available commands."
                    },
                    "path": {
                        "type": "string",
                        "description": "Required for createFile, deleteFile, listFiles. Full path starting with / (e.g., '/miasta/Krakow', '/osoby/Jan_Kowalski', '/towary/excavator'). NO file extensions!"
                    },
                    "content": {
                        "type": "string",
                        "description": "Required when action='createFile'. Markdown formatted text (STRING, NOT JSON object!). For /miasta files: '# Needs\\n- chleb: 45\\n- woda: 120'. For /osoby files: 'Person: Name\\nCity: [CityName](miasta/CityName)'. For /towary files: 'Sold by: [CityName](miasta/CityName)'. Markdown links must point to existing files.",
                        "rules": [
                            "only markdown syntax is accepted in file content",
                            "markdown links must point to existing files"
                        ]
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
            "name": "read_local_files",
            "description": "Reads ALL files from the local 'natan_notes' directory (transakcje.txt, ogłoszenia.txt, rozmowy.txt, README.md, etc.) and returns their complete contents. Use this to get Nathan's notes with transaction data, people information, and goods details BEFORE creating any files in the virtual system.",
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
# part_debug_path = "Zadanie_19/response_logs" # DEBUG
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
    
    # Debug logging for city file creation
    if msg.get("action") == "createFile" and msg.get("path", "").startswith("/miasta/"):
        print(f"\n🔍 DEBUG - Creating city file:")
        print(f"   Path: {msg.get('path')}")
        content = msg.get('content', '')
        if isinstance(content, str):
            print(f"   Content type: string (correct!)")
            print(f"   Content preview: {content[:200]}")
        else:
            print(f"   Content type: {type(content).__name__} (should be string!)")
            print(f"   Content: {content}")
    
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

def read_local_files():
    """Reads all files from the natan_notes directory and returns their contents."""
    notes_dir = Path(__file__).parent / "natan_notes"
    
    if not notes_dir.exists():
        return json.dumps({"error": "natan_notes directory not found"})
    
    all_files_content = {}
    
    # Read all files in the directory
    for file_path in notes_dir.iterdir():
        if file_path.is_file():
            try:
                content = file_path.read_text(encoding="utf-8")
                all_files_content[file_path.name] = content
            except Exception as e:
                all_files_content[file_path.name] = f"Error reading file: {str(e)}"
    
    # Format the response in a readable way
    result = {
        "directory": "natan_notes",
        "files_count": len(all_files_content),
        "files": all_files_content
    }
    
    return json.dumps(result, ensure_ascii=False, indent=2)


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
            elif tool_called.function.name == "read_local_files":
                local_files_data = read_local_files()
                print(f"\nLocal files read from natan_notes")
                messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": local_files_data})
                pending_user_messages.append({"role": "user", "content": "Nathan's notes from local files returned above. Analyze all the data (transakcje.txt, ogłoszenia.txt, rozmowy.txt, etc.) to understand the trade network, then create the required /miasta, /osoby, and /towary files in the virtual system."})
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
        elif response.tool_calls[0].function.name == "read_local_files":
            with open(f"{part_debug_path}/{RESPONSE_LOG_FILE}", 'a+') as f:
                json.dump({"request": messages[-1], "response": "read_local_files executed - natan_notes loaded"}, f, indent=2)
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