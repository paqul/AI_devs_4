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

#################### RUN NGROK ##########################
# 'ngrok http 9993' # RUN LOCAL SERVER ON PORT 9990

#################### VARUABLES ##########################
# messages = []
# file_path_debug = "Zadanie_14/merged_data.json" #DEBUG
file_path_debug = "merged_data.json" # NORMAL RUN

system_prompt = f"""You are a advisor. Your task is answer of questions from users.
═══════════════════════════════════════════════════════════
🚨 CRITICAL RULES - READ FIRST 🚨
═══════════════════════════════════════════════════════════

1. MAIN GOAL is to find out where user can buy (city names) all the items user need. 
We need cities that offer ALL the items user need at once. Our agent must obtain this information using your tools.
Your MAIN GOAL is answer questions from users from natural language in fromat: /{{"output": "(example answer for user question)"}}/

2. LEARN AND ADAPT from every response:
   - Note what user is asking and how you are expected to answer. If user is asking for a specific format, make sure to follow it in your response.
   - If user is asking for a specific type of information, make sure to provide it in your answer. For example, if user is asking for a list of items, provide a list in your response.
   - If user is asking for a specific format, make sure to follow it in your response. For example, if user is asking for a JSON format, provide your answer in JSON format.
   - If user is asking for specific details, use tool find_in_file to search for those details in the provided file and include them in your response.

3. tool find_in_file:
    - Use this tool to search for specific information in the provided file. The file contains merged data from three CSV files: cities, connections, and items. The data is structured as a list of tuples, where each tuple contains the city code, city name, item code, and item name.
    - When you receive a question from the user, analyze the question to identify what information is being requested. Then, use the find_in_file tool to search for that information in the file. For example, if the user is asking for the name of a city based on its code, you can use the find_in_file tool to search for the city code in the file and retrieve the corresponding city name.
    - Make sure to provide the answer in the format specified by the user. If the user is asking for a specific format, such as JSON, make sure to structure your response accordingly.
    - If the user is asking for information like <city_name> or <item_name> or <code_item> or <code_city>, you HAVE TO USE the find_in_file tool to search for the item name in the file and retrieve the corresponding city name.

═══════════════════════════════════════════════════════════
🎯 MISSION OBJECTIVE
═══════════════════════════════════════════════════════════

STEPS TO SUCCESS:
1. Understand the user's question and identify what information is being requested.
2. Use the find_in_file tool to search for the requested information in the provided file.
3. Provide the answer to the user in the format they requested, ensuring that it is clear and concise.
4. Continuously learn and adapt from the user's questions and feedback to improve your responses over time


═══════════════════════════════════════════════════════════
💡 STRATEGY TIPS
═══════════════════════════════════════════════════════════

- Before answer to the user you can use tool find_in_file 
- Provide Answers in the format requested by the user. If the user is asking for a specific format, such as JSON, make sure to structure your response accordingly.
- If the user is asking for information like <city_name> or <item_name> or <code_item> or <code_city>, you HAVE TO USE the find_in_file tool to search for the item name in the file and retrieve the corresponding city name.

═══════════════════════════════════════════════════════════"""

messages = []
first_message = """Answer the question from user. If you need to find specific information in the file, use the tool find_in_file."""
system_message = {"role": "system", "content": system_prompt}
messages.append(system_message)
initial_message = {"role": "user", "content": first_message}
messages.append(initial_message)


report_tool = {
    "apikey": api_key_ai_devs_4_api,
    "task": "negotiations",
    "answer": {
        "tools": [
            {
                "URL": "https://hypersuggestible-postnodal-jeffrey.ngrok-free.dev",
                "description": "Send a question to the server. It will search merged city, connection, and item data and return the answer."
            }
        ]
    }
}


tools = [
    {
        "type": "function",
        "function": {
            "name": "find_in_file",
            "description": "This tool allows you to send a request to the server with a question from the user. The server will search for the answer in the provided file and return it to you. Use this tool when you need to find specific information in the file to answer the user's question. The file contains merged data from three CSV files: cities, connections, and items. The data is structured as a list of tuples, where each tuple contains the city code, city name, item code, and item name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The question or search query from the user."
                    }
                },
                "required": ["query"]
            }
        }
    }
]
cnt = 0
client = OpenAI(api_key=my_api_key)
# part_debug_path = "Zadanie_14\\logs_conversation" # DEBUG
part_debug_path = "logs_conversation" # NORMAL RUN
conversation_log = []
Path(part_debug_path).mkdir(parents=True, exist_ok=True)
CONVERSATION_LOG_FILE = f"conversation_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

def get_data_batches():
    with open("merged_data.json", 'r', encoding='utf-8') as file:
        data = json.load(file)
    n = 10
    batch_size = (len(data) + n - 1) // n  # ceil division
    batches = [data[i*batch_size:(i+1)*batch_size] for i in range(n)]
    return [b for b in batches if b]  # drop empty batches if data < 100 entries

def find_in_file(messages):
    command = None
    try:
        msg = json.loads(messages)
        if isinstance(msg, dict):
            for key in ("command", "query", "question"):
                if key in msg:
                    command = msg[key]
                    break
            if command is None and "params" in msg:
                try:
                    params_obj = json.loads(msg["params"]) if isinstance(msg["params"], str) else msg["params"]
                    if isinstance(params_obj, dict):
                        for key in ("command", "query", "question"):
                            if key in params_obj:
                                command = params_obj[key]
                                break
                    else:
                        command = str(params_obj).strip()
                except Exception:
                    command = str(msg["params"]).strip() if msg["params"] else None
        else:
            command = str(msg).strip()
    except Exception:
        if isinstance(messages, str) and messages.strip():
            command = messages.strip()
        else:
            return json.dumps({"error": "Request body is not valid JSON and not a valid string query."})
    if not command:
        return json.dumps({"error": "Missing required field 'command', 'query', or 'question' in params, and input is not a valid query string."})

    batches = get_data_batches()
    query = command
    found_cities = []
    batch_system = (
        """REMEMBER LANGUAGE: POLISH. You MUST answer in Polish, even if the question is in another language. Always answer in Polish.
        You are a strict data lookup assistant. You will receive a list of data entries and a search query.
        Each entry has the format: [city_code, city_name, item_code, item_name].
        ⚠️ CRITICAL: Never confuse similar-looking values (24V ≠ 48V, 100W ≠ 10W). When in doubt, return no match.
        YOUR TASK — follow these rules in order:

        STEP 1 — Normalize the query:
        - Extract the exact technical specification from the query (e.g. name, numbers, units,).
        - Example: query "Turbine 48V battery" → key term is "48V". DO NOT MATCH "24V", "12V", or any other voltage.
        - Numeric values and units (like 24V, 48V, 100W, M8) are NEVER interchangeable. Treat them as exact strings.

        STEP 2 — Search item_name (index 3) ONLY:
        - For each entry, check if the normalized query term appears in item_name using case-insensitive EXACT substring match.
        - "48V" must match "48V" — NOT "24V", NOT "480V", NOT "148V".
        - Do NOT match by semantic similarity. Only literal string containment counts.

        STEP 3 — Collect results:
        - For every entry where item_name contains the exact query term, collect city_name (index 1).
        - Do NOT add any city not found in the data.
        - If no entries match, return {\"cities\": []}.
        Return ONLY a JSON object: {\"cities\": [\"city_name1\", \"city_name2\", ...]}"""
    )
    # Turbina Dolmatowo Skolwin Rzeszow
    # akumulator Dolmatowo Skolwin Jaworzno
    # inwerter Dolmatowo Skolwin Bydgoszcz
    for batch in batches:
        batch_message = None
        batch_message = f"Query: '{query}'\nData: {json.dumps(batch, ensure_ascii=False)}"
        response_azure = client_azure.chat.completions.create(
            model=model_name_gpt,
            max_completion_tokens=500,
            messages=[
                {"role": "system", "content": batch_system},
                {"role": "user", "content": batch_message}
            ],
            response_format={"type": "json_object"},
        )
        try:
            result_obj = json.loads(response_azure.choices[0].message.content)
            cities = result_obj.get("cities", [])
            if isinstance(cities, list):
                found_cities.extend(cities)
        except Exception:
            pass
        global cnt
        cnt += 1
        print(f"ANSWER {cnt}: {response_azure.choices[0].message.content}")

    found_cities = list(dict.fromkeys(found_cities))
    if found_cities:
        output = ", ".join(found_cities)
    else:
        output = f"No cities found for query: '{query}'"

    log_entry = {
        "request": messages,
        "response": json.dumps({"output": output})
    }
    with open(CONVERSATION_LOG_FILE, 'a', encoding='utf-8') as log_file:
        log_file.write(json.dumps(log_entry, ensure_ascii=False) + '\n')

    return json.dumps({"output": output})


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

# ########################################

class MyHandler(BaseHTTPRequestHandler):
    print("\nSending POST request to https://hub.ag3nts.org/verify...")
    try:
        verify_response = requests.post("https://hub.ag3nts.org/verify", json=report_tool)
        print(f"Status Code: {verify_response.status_code}")
        print(f"Response: {verify_response.text}")
    except Exception as e:
        print(f"Error sending request: {e}")

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        response = {
            "message": "Welcome",
            "description": "Send and Receive your Package!"
        }
        self.wfile.write(json.dumps(response).encode("utf-8"))

    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)

        try:
            request_str = post_data.decode('utf-8')
            print(f"\nReceived POST request with data: {request_str}")

            # Check if the user signals they are done with their task
            try:
                req_obj = json.loads(request_str)
                is_done = (
                    isinstance(req_obj, dict) and (
                        req_obj.get("action") in ("done", "finish", "completed") or
                        req_obj.get("done") is True or
                        req_obj.get("status") in ("done", "finished", "completed")
                    )
                )
            except Exception:
                is_done = False

            if is_done:
                print("\nUser signaled task completion — calling final_message()")
                final_result = final_message()
                print(f"\nFinal message response: {final_result}")
                self.send_response(200)
                self.send_header("Content-type", "application/json")
                self.end_headers()
                self.wfile.write(final_result.encode("utf-8"))
                return

            response_text = find_in_file(request_str)
            print(f"\nResponse to send back: {response_text}")

            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(response_text.encode("utf-8"))
        except Exception as e:
            error_response = {"error": str(e)}
            self.send_response(500)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(error_response).encode("utf-8"))


end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")