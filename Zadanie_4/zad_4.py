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
            "description": "Fill the railway logistics declaration with the pre-defined shipping data for nuclear fuel cassettes from Gdańsk to Żarnowiec. Returns a complete declaration with sender ID (450202122), origin (Gdańsk), destination (Żarnowiec), weight (2800 kg), budget (0 PP - free shipping), and contents (kasety z paliwem do reaktora).",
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

# Check if the model wants to call a tool
def call_tool_and_get_response(msg_response):
    if msg_response.tool_calls:
        print(f"\nTool calls detected: {len(msg_response.tool_calls)}")
        
        # Add the assistant's message with tool_calls
        messages.append(msg_response)
        
        # Process each tool call
        for tool_call in msg_response.tool_calls:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)
            
            print(f"\nExecuting tool: {function_name}")
            print(f"Arguments: {function_args}")
            
            # Execute the appropriate function
            if function_name == "get_documents_from_files":
                # Call the actual Python function
                function_response = get_documents_from_files()
                print(f"\nRetrieved {len(function_response)} documents")
            elif function_name == "fill_declaration":
                # Call the fill_declaration function
                function_response = fill_declaration()
                print(f"\nGenerated declaration: {function_response}")
            elif function_name == "save_declaration_to_file":
                declaration = function_args.get("declaration")
                session_id = function_args.get("session_id")
                save_declaration_to_file(declaration, session_id)
                function_response = {"status": "Declaration saved to file"}
                print(f"\nDeclaration saved to file for session {session_id}")
            else:
                function_response = {"error": "Unknown function"}
            
            # Add tool response to messages
            # Convert response to string: JSON-encode lists/dicts, or use as-is for strings
            if isinstance(function_response, (list, dict)):
                content_str = json.dumps(function_response, ensure_ascii=False)
            else:
                content_str = str(function_response)
            
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": function_name,
                "content": content_str
            })
        
        # Get final response from model with tool results
        print("\nGetting final response from OpenAI with tool results...")
        final_response = client.chat.completions.create(
            model="gpt-4o-mini",
            max_tokens=2000,
            messages=messages
        )
        actual_message = final_response.choices[0].message.content
        print(f"\nFinal response: {actual_message[:200]}...")
    else:
        # No tool calls, use direct response
        actual_message = msg_response.content
        print(f"\nDirect response (no tool calls): {actual_message[:200]}...")
    return actual_message

actual_message = call_tool_and_get_response(response_message)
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
actual_message_2 = call_tool_and_get_response(response_message_second)

#THIRD REQUEST - SAVE DECLARATION
#SECOND REQUEST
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
actual_message_3 = call_tool_and_get_response(response_message_third)

# if "```" in actual_message_2:
#     parts = actual_message_2.split("```")
#     if len(parts) >= 3:
#         # Get content between first ``` and last ```
#         clear_declaration = parts[1].strip()
#     else:
#         clear_declaration = actual_message_2
# else:
clear_declaration = actual_message_2


person_data_json = {
  "apikey": api_key_ai_devs_4_api,
  "task": "sendit",
  "answer": {
    "declaration": f"{clear_declaration}"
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




