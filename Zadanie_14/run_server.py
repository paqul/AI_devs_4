from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from zad_14 import *
from api_key_openai import azure_api_key, azure_endpoint, api_version

port = 9994
def run(server_class=HTTPServer, handler_class=MyHandler, port=port):
    server_address = ('', port)
    httpd = server_class(server_address, handler_class)
    print(f"Serving custom HTML at http://localhost:{port}")
    httpd.serve_forever()

if __name__ == "__main__":
    run()