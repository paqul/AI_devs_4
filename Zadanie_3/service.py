from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from urllib import response

# Twój endpoint musi umieć odbierać dane w następującym formacie:

# {
#   "sessionID": "dowolny-id-sesji",
#   "msg": "Dowolna wiadomość wysłana przez operatora systemu"
# }

# Twój endpoint w odpowiedzi powinien zwrócić:

# {
#   "msg": "Tutaj odpowiedź dla operatora"
# }

json_request = {
  "sessionID": "dowolny-id-sesji",
  "msg": "Dowolna wiadomość wysłana przez operatora systemu"
}

json_response ={
  "msg": "Tutaj odpowiedź dla operatora"
}

class MyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(json_response).encode('utf-8'))
    
    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            json_data = json.loads(post_data.decode('utf-8'))
            session_id = json_data.get("sessionID", "")
            msg = json_data.get("msg", "")
            print(f"Received - SessionID: {session_id}, Message: {msg}")
            # Process the message and create response
            response_msg = f"Received your message: {msg}"
            # Send response
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            response = {"msg": response_msg}
            self.wfile.write(json.dumps(response).encode('utf-8'))
        except json.JSONDecodeError as e:
            self.send_response(400)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            response = {"msg": f"Invalid JSON: {str(e)}"}
            self.wfile.write(json.dumps(response).encode('utf-8'))

def run(server_class=HTTPServer, handler_class=MyHandler, port=3000):
    server_address = ('', port)
    httpd = server_class(server_address, handler_class)
    print(f"Serving custom HTML at http://localhost:{port}")
    
    httpd.serve_forever()

if __name__ == "__main__":
    run()