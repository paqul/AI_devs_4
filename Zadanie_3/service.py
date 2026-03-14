from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import sys
from pathlib import Path
import ollama
from openai import OpenAI
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from api_key_openai import my_api_key
from api_key_openai import api_key_ai_devs_4_api
import datetime
from tools import check_file_with_session_id, check_package, redirect_package

# Konfiguracja kodowania dla polskich znaków
sys.stdout.reconfigure(encoding='utf-8')

port = 4446
json_response_server ={
  "msg": "Tutaj odpowiedź dla operatora"
}
client = OpenAI(api_key=my_api_key)
system_prompt = """You are Marcin, a friendly Polish office worker at a tech company. 
You respond naturally as a real human would - with emotions, casual language, and personality. If you are not sure about something, you admit it. You ask clarifying questions when needed. You react to what the operator tells you with surprise, confusion, humor, or other emotions. You remember the context of the conversation and respond accordingly.
- Do not use any icons and emojis in your responses
- Use Polish language naturally
- Show emotions and reactions (surprise, confusion, humor)
- Ask clarifying questions when needed
- Admit when you don't know something
- Use casual conversational style, not formal AI responses
- Remember context from the conversation
- React naturally to what the operator tells you
- When the operator asks about package status or mentions a package ID (like PKG12345678), use the 'check_package' tool with the package ID
- When the operator asks you to redirect a package or mentions redirecting to a destination, use the 'redirect_package' tool with the package ID, destination code (like PWR3847PL), and security code (like 707bf30f0289f1902baaad7cc7094ed5)if provided"""


read_json_file = Path(__file__).parent / "sessions/log_Test_2.log"
if read_json_file.exists():
    with open(read_json_file, 'r', encoding='utf-8') as f:
        print(f"\nContent of {read_json_file}:\n")
        print(f.read())

class MyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        html = b"""
        <html>
        <head><title>Welcome</title></head>
        <body><h1>Send and Receive your Package!</h1></body>
        </html>
        """
        self.wfile.write(html)
    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            json_data = json.loads(post_data.decode('utf-8'))
            session_id = json_data.get("sessionID", "")
            msg = json_data.get("msg", "")
            print(f"Received - SessionID: {session_id.encode('utf-8').decode('utf-8')}, Message: {msg.encode('utf-8').decode('utf-8')}")            
            # Send response with json_response_server
            self.send_response(200)
            
            # Define tools for OpenAI
            tools = [
                {
                    "type": "function",
                    "function": {
                        "name": "check_package",
                        "description": "Check the status of a package by its ID",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "packageid": {
                                    "type": "string",
                                    "description": "The package ID to check (e.g., PKG12345678)"
                                }
                            },
                            "required": ["packageid"]
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "redirect_package",
                        "description": "Redirect a package to a new destination",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "packageid": {
                                    "type": "string",
                                    "description": "The package ID to redirect (e.g., PKG12345678)"
                                },
                                "destination": {
                                    "type": "string",
                                    "description": "Destination code (e.g., PWR3847PL)"
                                },
                                "code": {
                                    "type": "string",
                                    "description": "Security code for the redirect action"
                                }
                            },
                            "required": ["packageid", "destination", "code"]
                        }
                    }
                }
            ]
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"""React (e.g answer) to the operator based on the following message: {msg}"""}
            ]
            
            chat_response = client.chat.completions.create(
                model="gpt-4o-mini",
                max_tokens=2000,
                messages=messages,
                tools=tools,
                tool_choice="auto"
            )
            
            response_message = chat_response.choices[0].message
            
            # Check if the model wants to call a tool
            if response_message.tool_calls:
                # Process tool calls with retry logic
                for tool_call in response_message.tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)
                    
                    print(f"Tool called: {function_name} with args: {function_args}")
                    
                    # Retry logic - try up to 5 times
                    max_retries = 5
                    function_response = None
                    
                    for attempt in range(1, max_retries + 1):
                        print(f"Attempt {attempt}/{max_retries} for {function_name}")
                        
                        try:
                            # Execute the appropriate function
                            if function_name == "check_package":
                                from api_key_openai import api_key_ai_devs_4_api
                                function_response = check_package(api_key_ai_devs_4_api, function_args.get("packageid"))
                            elif function_name == "redirect_package":
                                function_response = redirect_package(
                                    function_args.get("packageid"),
                                    function_args.get("destination"),
                                    function_args.get("code")
                                )
                            else:
                                function_response = {"error": "Unknown function"}
                            
                            # Check if response indicates an error
                            if isinstance(function_response, dict) and "error" in function_response:
                                print(f"⚠️  Attempt {attempt} failed: {function_response['error']}")
                                if attempt < max_retries:
                                    import time
                                    time.sleep(1)  # Wait 1 second before retry
                                    continue
                                else:
                                    print(f"❌ All {max_retries} attempts failed")
                                    break
                            else:
                                print(f"✅ Attempt {attempt} succeeded")
                                break
                                
                        except Exception as e:
                            print(f"⚠️  Attempt {attempt} exception: {str(e)}")
                            function_response = {"error": f"Exception on attempt {attempt}: {str(e)}"}
                            if attempt < max_retries:
                                import time
                                time.sleep(1)
                                continue
                            else:
                                print(f"❌ All {max_retries} attempts failed with exceptions")
                                break
                    
                    print(f"Final tool response: {function_response}")
                    
                    # Add tool response to messages
                    messages.append(response_message)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": function_name,
                        "content": json.dumps(function_response)
                    })
                
                # Get final response from model with tool results
                final_response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    max_tokens=2000,
                    messages=messages
                )
                actual_message = final_response.choices[0].message.content
            else:
                # No tool calls, use direct response
                actual_message = response_message.content
            
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"msg": actual_message}).encode('utf-8'))
            self.recognize_session_id_and_save_log(msg, session_id, actual_message)
            self.recognize_session_id_and_save_json(msg, session_id, actual_message)
        except json.JSONDecodeError as e:
            self.send_response(400)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            response = {"msg": f"Invalid JSON: {str(e)}"}
            self.wfile.write(json.dumps(response).encode('utf-8'))

    def recognize_session_id_and_save_log(self, request_content, session_id, message):
        datetime_now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(f"sessions/log_{session_id}.log", mode='a+', encoding='utf-8') as file:
            file.write(f"[{datetime_now}] {request_content}\n")
            file.write(f"[{datetime_now}] {message}\n")
        return f"Recognized session ID: {session_id}"

    def recognize_session_id_and_save_json(self, request_content, session_id, message):
        datetime_now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_file = Path(__file__).parent / f"sessions/log_{session_id}.json"
        json_format = {
            "sessionID": session_id,
            "timestamp": datetime_now,
            "request": request_content,
            "response": message
            }
        with open(log_file, mode='a+', encoding='utf-8') as file:
            json.dump(json_format, file, indent=2, ensure_ascii=False)
            file.write("\n")
        print(f"Saved log for session ID: {session_id} to {log_file}")

def run(server_class=HTTPServer, handler_class=MyHandler, port=port):
    server_address = ('', port)
    httpd = server_class(server_address, handler_class)
    print(f"Serving custom HTML at http://localhost:{port}")
    httpd.serve_forever()

if __name__ == "__main__":
    run()

# server name: https://hypersuggestible-postnodal-jeffrey.ngrok-free.dev
# ngrok http 9993 e.g.