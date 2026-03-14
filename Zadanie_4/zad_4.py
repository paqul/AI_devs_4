import sys
import json
import csv
import time
import datetime
import requests
from pathlib import Path
import threading
start_time = time.time()
sys.path.append(str(Path(__file__).parent.parent))
from api_key_openai import my_api_key
from api_key_openai import api_key_ai_devs_4_api
from api_key_openai import port
from api_key_openai import session_id as session
import datetime
from openai import OpenAI
from tools_logistics import get_documents_from_files, fill_declaration, save_declaration_to_file
from call_tool_and_responses import call_tool_and_get_response

# Define tools for OpenAI
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_documents_from_files",
            "description": "Analyze all documents from the 'documents' folder to find relevant information about package IDs, their contents, and destinations. This can help you answer the operator's questions about package status and assist in redirecting packages. Use this tool when you need to find specific details about packages that may not be mentioned in the current conversation but could be present in the documents. Do not change format in any document.",
            "parameters": {
                "type": "object",
                "properties": {
                    "req_document": {
                        "type": "string",
                        "description": "Use information for specific document if you need to find details about packages that may not be mentioned in the current conversation but could be present in the documents. Specify the document name (e.g., 'log_Test_41.md') to get information from that document. If you want to analyze all documents, use 'all' as the value."
                    }
                },
                "required": ["req_document"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "fill_declaration",
            "description": "Fill the railway logistics declaration with the pre-defined shipping data for nuclear fuel cassettes from Gdańsk to Żarnowiec. Returns a complete declaration with sender ID (450202122), origin (Gdańsk), destination (Żarnowiec), weight (2800 kg), budget (0 PP - free shipping), and contents (kasety z paliwem do reaktora). If all required data is already provided in the declaration, get information from the rest of the documents if something is missing. Do not change format in any document.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_declaration_to_file",
            "description": "Save the railway logistics declaration to a markdown file in the 'documents' folder. The file name will include the session ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "declaration": {
                        "type": "object",
                        "description": "The declaration data to save"
                    },
                    "session_id": {
                        "type": "string",
                        "description": "The session ID to use in the file name"
                    }
                },
                "required": ["declaration", "session_id"]
            }
        }
    }
]
system_prompt = """You are a helpful data analyst working in railway logistics. Your job is to assist in package management and documentation analysis.

You have access to the following tools:
- get_documents_from_files: Analyzes documents from the 'documents' folder to find relevant information about package IDs, their contents, destinations, shipping requirements, and logistics data. Use this tool to extract information from markdown files that can help with package declarations, tracking, and management.

Your task is to:
1. Extract and analyze relevant information from documents
2. Fill out shipping declarations with accurate data from the documents
3. Format responses according to the requirements
4. Do not modify or change the format of any documents - only read and analyze them

The documents may contain information about:
- If you find format DD-MM-YYYY, fill it real date in declaration
- Package IDs and tracking numbers
- Sender/receiver identifiers
- Shipping points (origin and destination)
- Package weights and dimensions
- Budget allocations
- Package contents and special handling requirements
"""
messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": f"""Get document zalacznik-E from the 'documents' folder and analyze it to find relevant information about package IDs, their contents, and destinations. This can help you answer the operator's questions about package status and assist in redirecting packages. Do not change format in any document."""}
]

client = OpenAI(api_key=my_api_key)
chat_response = client.chat.completions.create(
    model="gpt-4o-mini",
    max_tokens=2000,
    messages=messages,
    tools=tools,
    tool_choice="auto",
    # response_format={"type": "md_object"}
)

response_message = chat_response.choices[0].message
print(response_message)



actual_message = call_tool_and_get_response(response_message, messages)
#SECOND REQUEST
messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": f"""Get {actual_message} and fill the railway logistics declaration with the pre-defined shipping data for nuclear fuel cassettes from Gdańsk to Żarnowiec. Returns a complete declaration with sender ID (450202122), origin (Gdańsk), destination (Żarnowiec), weight (2800 kg), budget (0 PP - free shipping), and contents (kasety z paliwem do reaktora). Save in file with name declaration-{session}.md in the 'documents' folder."""}
]
chat_response_second = client.chat.completions.create(
    model="gpt-4o-mini",
    max_tokens=2000,
    messages=messages,
    tools=tools,
    tool_choice="auto",
    # response_format={"type": "md_object"}
)

response_message_second = chat_response_second.choices[0].message
actual_message_2 = call_tool_and_get_response(response_message_second, messages)

#THIRD REQUEST - SAVE DECLARATION
messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": f"""Get content of declaration {actual_message_2} and save in file with name declaration-{session}.md in the 'documents' folder."""}
]
chat_response_third = client.chat.completions.create(
    model="gpt-4o-mini",
    max_tokens=2000,
    messages=messages,
    tools=tools,
    tool_choice="auto",
    # response_format={"type": "md_object"}
)

response_message_third = chat_response_third.choices[0].message
actual_message_3 = call_tool_and_get_response(response_message_third, messages)
clear_declaration = actual_message_2

file_path = Path(__file__).parent / "documents" / f"declaration-{session}.md"
with open(file_path, 'r', encoding='utf-8') as f:
    full_text = f.read()


# FORTH REQUEST
# messages = [
#     {"role": "system", "content": f"You have to finish filling declaration-{session}.md."},
#     {"role": "user", "content": f"""Get content of information {actual_message}from all documents and fill the railway logistics declaration with the pre-defined shipping data for nuclear fuel cassettes from Gdańsk to Żarnowiec. Returns a complete declaration with sender ID (450202122), origin (Gdańsk), destination (Żarnowiec), weight (2800 kg), budget (0 PP - free shipping), and contents (kasety z paliwem do reaktora). Save in file with name declaration-{session}.md in the 'documents' folder. Do not change format in any document."""}
# ]
# chat_response_fourth = client.chat.completions.create(
#     model="gpt-4o-mini",
#     max_tokens=2000,
#     messages=messages,
#     tools=tools,
#     tool_choice="auto",
#     # response_format={"type": "md_object"}
# )

# response_message_fourth = chat_response_fourth.choices[0].message
# actual_message_4 = call_tool_and_get_response(response_message_fourth, messages)
# clear_declaration = actual_message_4


person_data_json = {
  "apikey": api_key_ai_devs_4_api,
  "task": "sendit",
  "answer": {
    "declaration": f"{full_text}"
  }
}

print("\nSending POST request to https://hub.ag3nts.org/verify...")
try:
    verify_response = requests.post("https://hub.ag3nts.org/verify", json=person_data_json)
    print(f"Status Code: {verify_response.status_code}")
    print(f"Response: {verify_response.text}")
except Exception as e:
    print(f"Error sending request: {e}")


end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")




