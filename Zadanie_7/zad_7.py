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
# from tools_logistics import get_documents_from_files, fill_declaration, save_declaration_to_file
# from call_tool_and_responses import call_tool_and_get_response
import base64

# def encode_image(image_path):
#     with open(image_path, "rb") as image_file:
#         return base64.b64encode(image_file.read()).decode('utf-8')

def correct_solution_image():
    image_correct_response = requests.get("https://hub.ag3nts.org/i/solved_electricity.png")
    if image_correct_response.status_code == 200:
        with open("solved_electricity.png", "wb") as f:
            f.write(image_correct_response.content)
        print("Correct solution image downloaded successfully.")
        return image_correct_response.content
    else:
        print(f"Failed to download correct solution image. Status code: {image_correct_response.status_code}")

def current_image():
    image_response = requests.get(f"https://hub.ag3nts.org/data/{api_key_ai_devs_4_api}/electricity.png")
    if image_response.status_code == 200:
        with open("current_electricity.png", "wb") as f:
            f.write(image_response.content)
        print("Current solution image downloaded successfully.")
        return image_response.content
    else:
        print(f"Failed to download current solution image. Status code: {image_response.status_code}")

# https://hub.ag3nts.org/data/tutaj-twój-klucz/electricity.png





# # Construct absolute path to the image
# image_file_path = Path(__file__).parent / "images" / "trasy-wylaczone.png"
# base64_image = encode_image(image_file_path)
# client_img = OpenAI(api_key=my_api_key)
# response = client_img.chat.completions.create(
#     model="gpt-4o",
#     messages=[
#         {
#             "role": "user",
#             "content": [
#                 {"type": "text", "text": "Get the name of road between Gdańsk and Żarnowiec from this image:"},
#                 {
#                     "type": "image_url",
#                     "image_url": {
#                         "url": f"data:image/jpeg;base64,{base64_image}"
#                     }
#                 }
#             ]
#         }
#     ]
# )
# print(response.choices[0].message.content)