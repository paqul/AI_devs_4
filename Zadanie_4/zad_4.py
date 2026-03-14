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
from tools_logistics import get_documents_from_files



# Dane niezbędne do wyepełnienia deklaracji:
# Nadawca (identyfikator): 450202122
# Punkt nadawczy: Gdańsk
# Punkt docelowy: Żarnowiec
# Waga: 2,8 tony (2800 kg)
# Budżet: 0 PP (przesyłka ma być darmowa lub finansowana przez System)
# Zawartość: kasety z paliwem do reaktora
# Uwagi specjalne: brak - nie dodawaj żadnych uwag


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
            "name": "future_function",
            "description": "This is a placeholder for a future function.",
            "parameters": {
                "type": "object",
                "properties": {
                    "one": {
                        "type": "string",
                        "description": "This is a placeholder for a future function."
                    },
                    "two": {
                        "type": "string",
                        "description": "This is a placeholder for a future function."
                    },
                    "three": {
                        "type": "string",
                        "description": "This is a placeholder for a future function."
                    }
                },
                "required": ["one", "two", "three"]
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

# Check if the model wants to call a tool
if response_message.tool_calls:
    print(f"\nTool calls detected: {len(response_message.tool_calls)}")
    
    # Add the assistant's message with tool_calls
    messages.append(response_message)
    
    # Process each tool call
    for tool_call in response_message.tool_calls:
        function_name = tool_call.function.name
        function_args = json.loads(tool_call.function.arguments)
        
        print(f"\nExecuting tool: {function_name}")
        print(f"Arguments: {function_args}")
        
        # Execute the appropriate function
        if function_name == "get_documents_from_files":
            # Call the actual Python function
            function_response = get_documents_from_files()
            print(f"\nRetrieved {len(function_response)} documents")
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
    actual_message = response_message.content
    print(f"\nDirect response (no tool calls): {actual_message[:200]}...")


person_data_json = {
  "apikey": api_key_ai_devs_4_api,
  "task": "sendit",
  "answer": {
    "declaration": f"{actual_message}"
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




