import sys
import time
from pathlib import Path

start_time = time.time()
sys.path.append(str(Path(__file__).parent.parent))
import json
import re
import requests
from openai import OpenAI
from api_key_openai import my_api_key, api_key_ai_devs_4_api

# Global variables to store found items
password = ""
confirmation_code = ""
date = ""

# Conversation history
messages = []

# Tools for OpenAI
tools = []

class MockResponse:
    def __init__(self, text, status_code):
        self.text = text
        self.status_code = status_code

def extract_data_from_response(response_data):
    """Extract password, date, and confirmation code from API response."""
    global password, date, confirmation_code
    
    if not isinstance(response_data, dict):
        return
    
    # Get items array from response
    items = response_data.get("items", [])
    if not items:
        return
    
    print(f"  🔍 Scanning {len(items)} items for data...")
    
    for item in items:
        if not isinstance(item, dict):
            continue
        
        # Collect all text content from the item
        content_text = ""
        content_text += item.get("message", "") + " "
        content_text += item.get("content", "") + " "
        content_text += item.get("subject", "") + " "
        content_text += item.get("snippet", "") + " "
        
        if not content_text.strip():
            continue
        
        # Search for password - look for "hasłem:" or after line break
        if password == "":
            # Try multiple patterns
            password_match = re.search(r'has[łl]em[:\s]+([A-Z][A-Za-z0-9_\-!@#$%^&*()+=]{3,})', content_text, re.IGNORECASE)
            if not password_match:
                password_match = re.search(r'password[:\s]+([A-Z][A-Za-z0-9_\-!@#$%^&*()+=]{3,})', content_text, re.IGNORECASE)
            if not password_match:
                # Look for standalone uppercase words (likely passwords)
                password_match = re.search(r'\n([A-Z][A-Z0-9]{4,})\n', content_text)
            if password_match:
                password = password_match.group(1)
                print(f"  🔑 Found password: {password}")
        
        # Search for date (YYYY-MM-DD)
        if date == "":
            date_match = re.search(r'(202[0-9]-[0-1][0-9]-[0-3][0-9])', content_text)
            if date_match:
                date = date_match.group(1)
                print(f"  📅 Found date: {date}")
        
        # Search for confirmation code (SEC-32chars)
        if confirmation_code == "":
            code_match = re.search(r'(SEC-[A-Za-z0-9]{32})', content_text, re.IGNORECASE)
            if code_match:
                confirmation_code = code_match.group(1)
                print(f"  🎫 Found confirmation code: {confirmation_code}")

def send_final_message():
    """Send final answer with all three items."""
    # Validate all fields are populated
    if password == "" or date == "" or confirmation_code == "":
        missing = []
        if password == "":
            missing.append("password")
        if date == "":
            missing.append("date")
        if confirmation_code == "":
            missing.append("confirmation_code")
        
        error_message = {
            "status": 400,
            "message": f"Cannot send - missing: {', '.join(missing)}",
            "missing": missing
        }
        print(f"\n⚠️ Cannot send - missing: {', '.join(missing)}")
        return MockResponse(json.dumps(error_message), 400)
    
    # All items found - send to API
    final_message = {
        "apikey": api_key_ai_devs_4_api,
        "task": "mailbox",
        "answer": {
            "password": password,
            "date": date,
            "confirmation_code": confirmation_code
        }
    }
    
    print(f"\n🎉 Sending final answer:")
    print(f"   Password: {password}")
    print(f"   Date: {date}")
    print(f"   Confirmation Code: {confirmation_code}")
    
    response = requests.post("https://hub.ag3nts.org/verify", json=final_message)
    print(f"\n✅ API Response: {response.text}")
    return response

def update_tools_from_help(help_response):
    """Parse help response and create OpenAI function tools."""
    global tools
    try:
        help_data = json.loads(help_response)
    except:
        return
    
    actions_data = help_data.get("actions", {})
    
    # Convert dict format to list if needed
    if isinstance(actions_data, dict):
        action_list = []
        for action_name, action_details in actions_data.items():
            action_obj = {"name": action_name}
            action_obj.update(action_details if isinstance(action_details, dict) else {})
            action_list.append(action_obj)
        actions_data = action_list
    
    # Create OpenAI tools
    tools = []
    for action in actions_data:
        if not isinstance(action, dict):
            continue
        
        action_name = action.get("name", "unknown")
        description = action.get("description", f"Execute {action_name} action")
        
        tool = {
            "type": "function",
            "function": {
                "name": action_name,
                "description": description,
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        }
        
        # Parse params if available
        params_data = action.get("params", {})
        if isinstance(params_data, dict):
            for param_name, param_desc in params_data.items():
                if param_name != "action":  # Skip action param
                    tool["function"]["parameters"]["properties"][param_name] = {
                        "type": "string",
                        "description": str(param_desc)
                    }
        
        tools.append(tool)
    
    # Add send_final_message tool
    tools.append({
        "type": "function",
        "function": {
            "name": "send_final_message",
            "description": "Send final answer when you have found ALL THREE items: password, date, and confirmation_code",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    })
    
    print(f"  🛠️ Tools updated: {len(tools)} functions available")

# System prompt
system_prompt = """You are a data search assistant. Find ALL THREE items from the mailbox:
1. PASSWORD - system access password (look for "hasło" in Polish)
2. DATE - attack date in YYYY-MM-DD format
3. CONFIRMATION CODE - format SEC-[32 characters]

IMPORTANT:
- Use POLISH keywords in search: "hasło", "atak", "SEC-", "potwierdzenie", "kod"
- Call getMessages with messageID to read full email content
- Once you find ALL THREE items, call send_final_message

Available actions: help, getInbox, getThread, getMessages, search, reset"""

# Initialize
messages.append({"role": "system", "content": system_prompt})

client = OpenAI(api_key=my_api_key)

# Get help to discover tools
print("📚 Getting API help...")
help_response = requests.post("https://hub.ag3nts.org/api/zmail", json={
    "apikey": api_key_ai_devs_4_api,
    "action": "help"
})
update_tools_from_help(help_response.text)

messages.append({
    "role": "user",
    "content": f"API Help:\n{help_response.text}\n\nFind the PASSWORD, DATE, and CONFIRMATION CODE from the mailbox."
})

# Main loop
iteration = 0
max_iterations = 30

while iteration < max_iterations:
    iteration += 1
    print(f"\n{'='*60}")
    print(f"ITERATION {iteration}")
    print(f"Status: Password={'✓' if password else '✗'} | Date={'✓' if date else '✗'} | Code={'✓' if confirmation_code else '✗'}")
    print(f"{'='*60}")
    
    # Check if we have all items
    if password and date and confirmation_code:
        print(f"\n🎉 ALL ITEMS FOUND! Sending final message...")
        send_final_message()
        break
    
    # Call OpenAI
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        tools=tools,
        tool_choice="auto"
    )
    
    response_message = response.choices[0].message
    tool_calls = response_message.tool_calls
    
    if not tool_calls:
        print("  ⚠️ No tool calls - adding message to prompt")
        messages.append({
            "role": "assistant",
            "content": response_message.content or ""
        })
        continue
    
    # Add assistant message
    messages.append({
        "role": "assistant",
        "content": response_message.content or "",
        "tool_calls": [{"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}} for tc in tool_calls]
    })
    
    # Execute tool calls
    for tool_call in tool_calls:
        function_name = tool_call.function.name
        print(f"\n  📞 {function_name}", end="")
        
        try:
            args = json.loads(tool_call.function.arguments)
        except:
            args = {}
        
        # Execute function
        if function_name == "send_final_message":
            result = send_final_message()
            response_text = result.text
        else:
            # Generic API call
            api_request = {
                "apikey": api_key_ai_devs_4_api,
                "action": function_name
            }
            api_request.update(args)
            
            result = requests.post("https://hub.ag3nts.org/api/zmail", json=api_request)
            response_text = result.text
            print(f" → {result.status_code}")
            
            # Try to extract data from response
            try:
                response_data = json.loads(response_text)
                extract_data_from_response(response_data)
            except:
                pass
        
        # Add tool response to messages
        messages.append({
            "tool_call_id": tool_call.id,
            "role": "tool",
            "name": function_name,
            "content": response_text
        })
    
    time.sleep(1)

if iteration >= max_iterations:
    print(f"\n⚠️ Reached max iterations")
    print(f"Found: Password={password or 'NO'} | Date={date or 'NO'} | Code={confirmation_code or 'NO'}")

end_time = time.time()
print(f"\n⏱ Time: {end_time - start_time:.1f}s")
print("END")
