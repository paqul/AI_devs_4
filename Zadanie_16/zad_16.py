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
from playwright_client import PlaywrightClient, BrowserSession
from playwright.sync_api import Playwright, sync_playwright, expect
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
system_prompt = f"""You are a administrator assistant. Your task is make a changes in webpage by backend.

Your task is to make changes to the OKO Operations Center using the API issued by the headquarters.
We have obtained the login and password to access this system, but you are not allowed to make any manual changes. 
All editing must be done through our backdoor.


ACCOUNT DETAILS:
Operator's web panel: https://oko.ag3nts.org/
Login: Zofia
Password: Zofia2026!
Key: {api_key_ai_devs_4_api}
END OF ACCOUNT DETAILS

═══════════════════════════════════════════════════════════
MAIN GOALS
═══════════════════════════════════════════════════════════

Here's your task list:
1. Scrap a website 'https://oko.ag3nts.org/', save to file and extract information about the town of Skolwin. Change the classification of the report about the town of Skolwin so that it's not a report about sightings of vehicles and people, but rather an animal report.
2. Learn from responsoe after sending 'help' command what are the allowed operations and strategy tips.
3. Change the classification of the report about the town of Skolwin so that it's not a report about sightings of vehicles and people, but rather an animal report.
4. In the task list, find the task related to the town of Skolwin and mark it as completed. In the task description, indicate that animals, such as beavers, were seen there.
5. We need to redirect the operators' attention to another, uninhabited town to save Skolwin. Therefore, make sure that the report about detected human movement near the town of Komarowo appears in the incident list.
6. Once you've completed all of this, trigger the "done" action.


═══════════════════════════════════════════════════════════
SYSTEM CONSTRAINTS
═══════════════════════════════════════════════════════════

ALLOWED OPERATIONS:
✓ Read website content and save it to a file.
✓ Extract specific information from the saved file.
✓ Execute 'help' command to initialize the system
✓ Execute 'done' command to finish

═══════════════════════════════════════════════════════════
STRATEGY TIPS
═══════════════════════════════════════════════════════════

- Execute commands ONE AT A TIME
- If you are not sure what should to do, execute 'help_user' tool, and use the information from the user to make a decision about the next command.

═══════════════════════════════════════════════════════════"""

first_message = """As a first message send the command 'help' by using tool send_message."""
system_message = {"role": "system", "content": system_prompt}
messages.append(system_message)
initial_message = {"role": "user", "content": first_message}
messages.append(initial_message)

tools = [
    {
        "type": "function",
        "function": {
            "name": "scrap_website",
            "description": "Scrap a website 'https://oko.ag3nts.org/'and save its content to a file.",
            "parameters": {
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_message",
            "description": (
                "Send a command to the API. "
                "For simple actions use 'command': 'help' or 'done'. "
                "For 'update' use the 'answer' object with ONLY these allowed fields: "
                "action, page, id, content, title, done. "
                "NEVER include 'apikey' in the answer — it is added automatically. "
                "The 'id' must be a 32-character hexadecimal string (get it from scraped page data). "
                "Example update: {\"action\": \"update\", \"id\": \"<32-char-hex>\", \"title\": \"new title\", \"content\": \"new content\"}"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Simple action string: 'help' or 'done'."
                    },
                    "answer": {
                        "type": "object",
                        "description": "Full answer payload for 'update' actions. Allowed fields: action, page, id, content, title, done. The 'id' must be a 32-character hexadecimal string from the scraped page. Do NOT include 'apikey'. Example: {\"action\": \"update\", \"id\": \"a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4\", \"title\": \"new title\", \"content\": \"new content\"}",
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
            "name": "browser_action",
            "description": (
                "Execute a single Playwright browser action on the open page. "
                "Use this to click buttons, fill inputs, select options, navigate, or read page content. "
                "The action is a Python expression string using the variable 'page'. "
                "Examples: \"page.get_by_role('textbox', name='Login').fill('Zofia')\", "
                "\"page.get_by_role('button', name='Zaloguj').click()\", "
                "\"page.content()\". "
                "After click/fill actions the current page HTML is returned automatically."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "description": "A valid Python Playwright expression using 'page', e.g. page.get_by_role('button', name='Submit').click()"
                    }
                },
                "required": ["action"],
                "additionalProperties": False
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
browser = BrowserSession()
response_log = []
Path(part_debug_path).mkdir(parents=True, exist_ok=True)
RESPONSE_LOG_FILE = f"response_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

########################################
def html_to_text(html: str) -> str:
    """Strip HTML tags/scripts/styles and collapse whitespace to reduce content filter triggers."""
    html = re.sub(r'<script[^>]*>.*?</script>', ' ', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'<style[^>]*>.*?</style>', ' ', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'<[^>]+>', ' ', html)
    html = re.sub(r'&[a-zA-Z]+;', ' ', html)
    html = re.sub(r'\s+', ' ', html).strip()
    return html[:12000]

def send_message(arguments):
    msg = json.loads(arguments)
    answer = msg.get("answer") if "answer" in msg else {"action": msg["command"]}
    answer.pop("apikey", None)  # never send apikey inside answer block
    request = {
            "apikey": api_key_ai_devs_4_api,
            "task": "okoeditor",
            "answer": answer
            }
    submit_response = requests.post("https://hub.ag3nts.org/verify", json=request)
    return submit_response.text

def scrap_website():
    raw = browser.scrap()
    return html_to_text(raw)

def user_help():
    your_message = input("Your (user) message: ")
    messages.append({"role": "user", "content": your_message})

########################################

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
    
    if response.tool_calls and len(response.tool_calls) > 0:
        messages.append({"role": "assistant", "content": response.content, "tool_calls": [{"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}} for tc in response.tool_calls]})
        pending_user_messages = []
        for tool_called in response.tool_calls:
            if tool_called.function.name == "send_message":
                api_response = send_message(tool_called.function.arguments)
                print(f"\nResponse from API: {api_response}")
                messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": api_response})
                if json.loads(api_response)['code'] == -920:
                    pending_user_messages.append({"role": "user", "content": "Next command HAVE TO SEND 'reset' by the tool send_message"})
                else:
                    pending_user_messages.append({"role": "user", "content": f"The API responded: {api_response}. Please analyze and adjust your instructions, then make a decision on the next command to send to the API."})
            elif tool_called.function.name == "scrap_website":
                http_response = scrap_website()
                print(f"\nResponse from API: {http_response}")
                messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": http_response})
                pending_user_messages.append({"role": "user", "content": f"The API responded: {http_response}. Please analyze and adjust your instructions, then make a decision on the next command to send to the API."})
            elif tool_called.function.name == "user_help":
                messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": "Asking user for help."})
                user_help()
            elif tool_called.function.name == "browser_action":
                args = json.loads(tool_called.function.arguments)
                action_str = args.get("action", "")
                print(f"\nExecuting browser action: {action_str}")
                br_result = browser.execute_browser_action(action_str)
                messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": html_to_text(br_result)})
                pending_user_messages.append({"role": "user", "content": "Browser action executed. Current page state returned. Decide the next step."})
            elif tool_called.function.name == "playwright_scrap":
                website_content = browser.scrap()
                messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": website_content})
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
        elif response.tool_calls[0].function.name == "scrap_website":
            with open(f"{part_debug_path}/{RESPONSE_LOG_FILE}", 'a+') as f:
                json.dump({"request": messages[-1], "response": (http_response)}, f, indent=2)
        elif response.tool_calls[0].function.name == "user_help":
            with open(f"{part_debug_path}/{RESPONSE_LOG_FILE}", 'a+') as f:
                json.dump({"request": messages[-1], "response": "User provided help input"}, f, indent=2)
        elif response.tool_calls[0].function.name == "playwright_scrap":
            with open(f"{part_debug_path}/{RESPONSE_LOG_FILE}", 'a+') as f:
                json.dump({"request": messages[-1], "response": website_content}, f, indent=2)

#############################
    if cnt > 100:
        break
    cnt += 1

browser.close()
end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")