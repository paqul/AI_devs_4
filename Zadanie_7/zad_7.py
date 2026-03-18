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

def analyze_image_with_vision(image_path, prompt):
    """Use GPT-4 Vision to analyze an image"""
    client_vision = OpenAI(api_key=my_api_key)
    base64_image = encode_image(image_path)
    
    response = client_vision.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=2000,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{base64_image}"
                        }
                    }
                ]
            }
        ]
    )
    return response.choices[0].message.content

def get_correct_solution_image():
    image_correct_response = requests.get("https://hub.ag3nts.org/i/solved_electricity.png")
    if image_correct_response.status_code == 200:
        with open("solved_electricity.png", "wb") as f:
            f.write(image_correct_response.content)
        print("Correct solution image downloaded successfully.")
        
        # Analyze the image with vision
        analysis = analyze_image_with_vision(
            "solved_electricity.png",
            "Describe this 3x3 grid puzzle image in detail. For each cell, describe the orientation of the pieces and how they connect. Use row and column coordinates (1-3)."
        )
        return analysis
    else:
        print(f"Failed to download correct solution image. Status code: {image_correct_response.status_code}")
        return "Failed to download image"

def get_current_image():
    image_response = requests.get(f"https://hub.ag3nts.org/data/[AIDEVS_API_KEY_REDACTED]/electricity.png")
    if image_response.status_code == 200:
        with open("current_electricity.png", "wb") as f:
            f.write(image_response.content)
        print("Current solution image downloaded successfully.")
        
        # Analyze the image with vision
        analysis = analyze_image_with_vision(
            "current_electricity.png",
            "Describe this 3x3 grid puzzle image in detail. For each cell (row, column), describe the current orientation of the pieces and how they connect. Use row and column coordinates (1-3)."
        )
        return analysis
    else:
        print(f"Failed to download current solution image. Status code: {image_response.status_code}")
        return "Failed to download image"

def rotate_image(row, column):
        rotation_request = {
            "apikey": api_key_ai_devs_4_api,
            "task": "electricity",
            "answer": {
                "rotate": f"{row}x{column}"
            }
            }
        modified_image_response = requests.post(f"https://hub.ag3nts.org/verify", json=rotation_request)
        if modified_image_response.status_code == 200:
            print(f"Rotated piece at row {row}, column {column} successfully.")
        else:
            print(f"Failed to rotate piece at row {row}, column {column}. Status code: {modified_image_response.status_code}")

# |RESET|
# https://hub.ag3nts.org/data/[AIDEVS_API_KEY_REDACTED]/electricity.png?reset=1
modified_image_response = requests.get(f"https://hub.ag3nts.org/data/[AIDEVS_API_KEY_REDACTED]/electricity.png?reset=1")
        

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
6. Once the puzzle is solved, provide a final answer describing the solution and include the analysis of both the correct image and the current image in the final answer.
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
    
    # Capture messages sent as request
    request_snapshot = [{"role": m.get("role") if isinstance(m, dict) else m.role, 
                         "content": m.get("content") if isinstance(m, dict) else m.content} 
                        for m in messages[-3:]]  # Last 3 messages for context
    
    chat_response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_completion_tokens=2000,
        messages=messages,
        tools=tools,
        tool_choice="auto"
    )
    
    response_message = chat_response.choices[0].message
    messages.append(response_message)  # Append the whole message object first
    
    # Prepare response data for logging
    if response_message.tool_calls:
        response_data = {
            "tool_calls": [{"name": tc.function.name, "arguments": tc.function.arguments} 
                          for tc in response_message.tool_calls]
        }
    else:
        response_data = {"content": response_message.content}
    
    # Log the request and response
    with open(os.path.join("answer_log_paths", "answer_log_final.json"), mode='a', encoding='utf-8') as file:
        log_entry = {
            "timestamp": datetime.datetime.now().isoformat(),
            "iteration": i+1,
            "request": request_snapshot,
            "response": response_data
        }
        json.dump(log_entry, file, indent=2, ensure_ascii=False)
        file.write("\n")
    
    if response_message.tool_calls:
        for tool_call in response_message.tool_calls:
            function_name = tool_call.function.name  # Use dot notation
            arguments = json.loads(tool_call.function.arguments)  # Parse JSON string
            print(f"Executing tool: {function_name} with arguments: {arguments}")
            
            # Execute the function and capture result
            result = available_functions[function_name](**arguments) if arguments else available_functions[function_name]()
            
            # Add tool result back to messages
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": function_name,
                "content": str(result) if result else "Success"
            })
    else:
        # No tool calls - this is the final answer
        print(f"Final answer: {response_message.content}")
        break  # Exit the loop

