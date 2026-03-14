from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import sys
from pathlib import Path
import ollama
import datetime
from tools import check_file_with_session_id, check_package, redirect_package

# Konfiguracja kodowania dla polskich znaków
sys.stdout.reconfigure(encoding='utf-8')

port = 5252
json_response_server ={
  "msg": "Tutaj odpowiedź dla operatora"
}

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
- If session ID is the same as in the log file, use 'check_file_with_session_id' tool to check the content of the log file and respond based on that content.
- If the operator asks you to check if a package is available, use the 'check_package' tool with the provided package name.
- If the operator asks you to redirect to a package documentation, use the 'redirect_package' tool with the provided package name."""


read_json_file = Path(__file__).parent / "sessions/log_Testowy ID sesji.log"
if read_json_file.exists():
    with open(read_json_file, 'r', encoding='utf-8') as f:
        print(f"\nContent of {read_json_file}:\n")
        print(f.read())

class MyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        llm_response = ollama.chat(
            model='qwen3-vl:4b',
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': 'be polite'}
            ],
            tools=[check_package , redirect_package, check_file_with_session_id]
        )
        self.wfile.write(json.dumps(llm_response['message']['content']).encode('utf-8'))
    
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
            llm_response = ollama.chat(
                model='qwen3-vl:4b',
                messages=[
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': 'react (e.g answer) the operator based on the following message: ' + msg}
                ],
                tools=[check_package , redirect_package, check_file_with_session_id]
            )
            print(f"Sending response: {llm_response['message']['content']}")
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(llm_response['message']['content']).encode('utf-8'))
            self.recognize_session_id_and_save_log(msg, session_id, llm_response['message']['content'])
            self.recognize_session_id_and_save_json(msg, session_id, llm_response['message']['content'])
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