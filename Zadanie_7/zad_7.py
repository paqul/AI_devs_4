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
            """Analyze this 3x3 electricity grid puzzle. Describe EACH cell in this EXACT format:

Cell (Row, Column): [Orientation in degrees: 0/90/180/270] | [Wire connections: List only N, S, E, W sides that have wires]

Example format:
Cell (1,1): 0° | N,E
Cell (1,2): 90° | S,W
...continue for all 9 cells...

Go systematically: Row 1 (columns 1-3), Row 2 (columns 1-3), Row 3 (columns 1-3).
Use ONLY 0°, 90°, 180°, or 270° for orientation.
List wire connections in alphabetical order (E,N,S,W)."""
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
            """Analyze this 3x3 electricity grid puzzle. Describe EACH cell in this EXACT format:

Cell (Row, Column): [Orientation in degrees: 0/90/180/270] | [Wire connections: List only N, S, E, W sides that have wires]

Example format:
Cell (1,1): 0° | N,E
Cell (1,2): 90° | S,W
...continue for all 9 cells...

Go systematically: Row 1 (columns 1-3), Row 2 (columns 1-3), Row 3 (columns 1-3).
Use ONLY 0°, 90°, 180°, or 270° for orientation.
List wire connections in alphabetical order (E,N,S,W)."""
        )
        return analysis
    else:
        print(f"Failed to download current solution image. Status code: {image_response.status_code}")
        return "Failed to download image"
    
def comparation_images():
    correct_analysis = get_correct_solution_image()
    current_analysis = get_current_image()
    
    print("\n--- Correct Solution Analysis ---")
    print(correct_analysis)
    
    print("\n--- Current State Analysis ---")
    print(current_analysis)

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
        

system_prompt = """You are solving a 3x3 electricity grid puzzle. Your goal is to rotate pieces until the current grid EXACTLY matches the target solution.

AVAILABLE TOOLS:
- get_correct_solution_image(): Returns TARGET grid in format "Cell (R,C): Degrees | Connections"
- get_current_image(): Returns CURRENT grid in format "Cell (R,C): Degrees | Connections"
- rotate_image(row, column): Rotates a piece 90° clockwise. Row and column are 1-3

COMPARISON METHOD - Do 1:1 line-by-line comparison:
1. Get both descriptions (target and current)
2. For each Cell (R,C) position, compare the two lines directly:
   
   TARGET:  Cell (1,1): 0° | E,N
   CURRENT: Cell (1,1): 90° | N,W
   
   ✓ Position matches? (1,1) = (1,1) YES
   ✓ Orientation matches? 0° = 90° NO → MISMATCH
   ✓ Connections match? E,N = N,W NO → MISMATCH
   → ACTION: rotate_image(1, 1)

3. A cell MATCHES only when orientation AND connections are IDENTICAL
4. Process all 9 cells this way

WORKFLOW:
1. Call get_correct_solution_image() → save target data
2. Call get_current_image() → get current data
3. Compare line-by-line for cells (1,1) through (3,3)
4. Rotate any cells where orientation OR connections differ
5. After rotations, call get_current_image() again
6. Repeat until ALL 9 cells match exactly (same degrees AND same connections)
7. When all match, provide final answer

IMPORTANT:
- Compare EVERY cell position 1:1
- Both orientation (degrees) AND connections (N/S/E/W) must be identical
- When all 9 cells match perfectly, STOP and provide final answer
"""

client = OpenAI(api_key=my_api_key)

messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": """Solve the electricity puzzle using 1:1 comparison.

STEP BY STEP:
1. Get target format: Cell (R,C): Degrees | Connections
2. Get current format: Cell (R,C): Degrees | Connections  
3. Compare each line directly:
   - Cell (1,1): Does orientation match? Do connections match?
   - Cell (1,2): Does orientation match? Do connections match?
   - ...continue for all 9 cells...
4. Rotate any cell where EITHER value differs
5. Re-check after rotations

Only when ALL 9 comparisons show EXACT match (same degrees AND same connections), then confirm completion."""}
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

for i in range(60):
    print(f"\n--- Iteration {i+1} ---")
    
    # Capture messages sent as request
    request_snapshot = [{"role": m.get("role") if isinstance(m, dict) else m.role, 
                         "content": m.get("content") if isinstance(m, dict) else m.content} 
                        for m in messages[-3:]]  # Last 3 messages for context
    
    chat_response = client.chat.completions.create(
        model="gpt-4o",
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

