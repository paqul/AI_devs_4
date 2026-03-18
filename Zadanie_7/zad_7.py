import sys
import json
import csv
import os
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
import base64

def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def get_correct_solution_image():
    image_correct_response = requests.get("https://hub.ag3nts.org/i/solved_electricity.png")
    if image_correct_response.status_code == 200:
        with open("solved_electricity.png", "wb") as f:
            f.write(image_correct_response.content)
        print("Correct solution image downloaded successfully.")
        return image_correct_response.content
    else:
        print(f"Failed to download correct solution image. Status code: {image_correct_response.status_code}")

def get_current_image():
    image_response = requests.get(f"https://hub.ag3nts.org/data/{api_key_ai_devs_4_api}/electricity.png")
    if image_response.status_code == 200:
        with open("current_electricity.png", "wb") as f:
            f.write(image_response.content)
        print("Current solution image downloaded successfully.")
        return image_response.content
    else:
        print(f"Failed to download current solution image. Status code: {image_response.status_code}")

def rotate_image(row, column):
        rotation_request = {
            "apikey": api_key_ai_devs_4_api,
            "task": "electricity",
            "answer": {
                "rotate": f"{row}x{column}"
            }
            }
        modified_image_response = requests.post(f"https://hub.ag3nts.org/data/{api_key_ai_devs_4_api}/electricity.png", json=rotation_request)
        if modified_image_response.status_code == 200:
            print(f"Rotated piece at row {row}, column {column} successfully.")
        else:
            print(f"Failed to rotate piece at row {row}, column {column}. Status code: {modified_image_response.status_code}")

system_prompt = f"""You are an agent solving a puzzle called "Electricity". 
The goal of the puzzle is to rotate the pieces of a grid to connect the power source according to schematic.
The grid is represented as a 3x3 matrix, where each cell can be rotated to connect the paths.

Available actions:
- get_correct_solution_image(): Retrieve the correct solution image of the grid.
- get_current_image(): Retrieve the current state of the grid as an image.
- rotate(row, column): Rotate the piece at the specified row and column.

WORKFLOW:
1. call get_correct_solution_image() to get the correct solution image of the grid.
2. call get_current_image() to get the current state of the grid.
3. Analyze the differences between the current image and the correct solution image to determine which pieces need to be rotated.
4. For each piece that needs to be rotated, call rotate(row, column) with the appropriate row and column indices to rotate the piece.
5. Repeat steps 2-4 until the current image matches the correct solution image, indicating that the puzzle is solved.
Remember to keep track of the state of the grid after each rotation and adjust your strategy accordingly to efficiently solve the puzzle. Good luck!
"""
client = OpenAI(api_key=my_api_key)

messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": "Start solving the puzzle."}
]

print("First User prompt:")
print(messages[1]["content"])

tools = [
    {
        "type": "function",
        "function": {
            "name": "get_correct_solution_image",
            "description": "Retrieve the correct solution image of the grid",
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
            "name": "get_current_image",
            "description": "Retrieve the current state of the grid as an image",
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
            "name": "rotate_image",
            "description": "Rotate the piece at the specified row and column",
            "parameters": {
                "type": "object",
                "properties": {
                    "row": {
                        "type": "integer",
                        "description": "The row index of the piece to rotate (1-3)"
                    },
                    "column": {
                        "type": "integer",
                        "description": "The column index of the piece to rotate (1-3)"
                    }
                },
                "required": ["row", "column"]
            }
        }
    }
]

# Create the directory if it doesn't exist
os.makedirs(os.path.join("answer_log_paths"), exist_ok=True)

# Map function names to actual functions
available_functions = {
    "get_correct_solution_image": get_correct_solution_image,
    "get_current_image": get_current_image,
    "rotate_image": rotate_image
}

for i in range(10):
    print(f"\n--- Iteration {i+1} ---")
    
    chat_response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=5000,
        messages=messages,
        tools=tools,
        tool_choice="auto"
        )
    answer = chat_response.choices[0].message.content
    if answer is None:
        answer = "None"
    else:
        answer = json.dumps(answer, ensure_ascii=False)

    with open(os.path.join("answer_log_paths", "answer_log.json"), mode='a', encoding='utf-8') as file:
        json.dump({"timestamp": datetime.datetime.now().isoformat(), "request": messages[1]["content"], "response": answer}, file, indent=2, ensure_ascii=False)
        file.write("\n")








# response = client.chat.completions.create(
#     model="gpt-4o-mini",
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