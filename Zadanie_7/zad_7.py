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
from api_key_openai import api_key_ai_devs_4_api
from api_key_openai import gemini_api_key
import datetime
import base64
import google.generativeai as genai
from google.generativeai.types import content_types
model_name = "gemini-2.5-flash-image"
# model_name = "gemini-3.1-flash-image-preview"
model_name = "gemini-3.1-pro-preview"
# Configure Gemini
genai.configure(api_key=gemini_api_key)

def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def analyze_image_with_vision(image_path, prompt):
    """Use Gemini Flash to analyze an image"""
    # Use Gemini 2 Flash Lite

    model = genai.GenerativeModel(model_name)
    # Read the image file
    with open(image_path, 'rb') as f:
        image_data = f.read()
    
    # Generate content with both prompt and image
    response = model.generate_content([
        prompt,
        {"mime_type": "image/png", "data": image_data}
    ])
    
    return response.text

def get_correct_solution_image():
    """
    Retrieve the correct solution image of the grid.
    Returns: Analysis of the target grid in format 'Cell (R,C): Connections'
    """
    image_correct_response = requests.get("https://hub.ag3nts.org/i/solved_electricity.png")
    if image_correct_response.status_code == 200:
        with open("solved_electricity.png", "wb") as f:
            f.write(image_correct_response.content)
        print("Correct solution image downloaded successfully.")
        
        # Analyze the image with vision
        analysis = analyze_image_with_vision(
            "solved_electricity.png",
            """Analyze this 3x3 electricity grid puzzle. Describe EACH cell in this EXACT format:
            Cell (Row, Column): [Wire connections: List only N, S, E, W sides that have wires]
            Example format:
            Cell (1,1): N,E
            Cell (1,2): S,W
            ...continue for all 9 cells...
            Go systematically: Row 1 (columns 1-3), Row 2 (columns 1-3), Row 3 (columns 1-3).
            List wire connections in alphabetical order (E,N,S,W)."""
        )
        return analysis
    else:
        print(f"Failed to download correct solution image. Status code: {image_correct_response.status_code}")
        return "Failed to download image"


def get_current_image():
    """
    Retrieve the current state of the grid as an image.
    Returns: Analysis of the current grid in format 'Cell (R,C): Connections'
    """
    image_response = requests.get(f"https://hub.ag3nts.org/data/[AIDEVS_API_KEY_REDACTED]/electricity.png")
    if image_response.status_code == 200:
        with open("current_electricity.png", "wb") as f:
            f.write(image_response.content)
        print("Current solution image downloaded successfully.")
        
        # Analyze the image with vision
        analysis = analyze_image_with_vision(
            "current_electricity.png",
            """Analyze this 3x3 electricity grid puzzle. Describe EACH cell in this EXACT format:
            Cell (Row, Column): [Wire connections: List only N, S, E, W sides that have wires]
            Example format:
            Cell (1,1): N,E
            Cell (1,2): S,W
            ...continue for all 9 cells...
            Go systematically: Row 1 (columns 1-3), Row 2 (columns 1-3), Row 3 (columns 1-3).
            List wire connections in alphabetical order (E,N,S,W)."""
        )
        return analysis
    else:
        print(f"Failed to download current solution image. Status code: {image_response.status_code}")
        return "Failed to download image"

def rotate_image(row: int, column: int):
        """
        Rotate the piece at the specified row and column 90° clockwise.
        
        Args:
            row: The row index of the piece to rotate (1-3)
            column: The column index of the piece to rotate (1-3)
        """
        # Convert to int in case Gemini passes floats
        row = int(row)
        column = int(column)
        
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
- get_correct_solution_image(): Returns TARGET grid in format "Cell (R,C): Degrees | Connections" - CALL THIS FIRST
- get_current_image(): Returns CURRENT grid in format "Cell (R,C): Degrees | Connections"
- rotate_image(row, column): Rotates a piece 90° clockwise. Row and column are 1-3

COMPARISON METHOD - Do 1:1 line-by-line comparison:
1. First call get_correct_solution_image() and MEMORIZE the target
2. Then call get_current_image() for current data
3. For each Cell (R,C) position, compare the two lines directly:
   
   TARGET:  Cell (1,1): 0° | E,N
   CURRENT: Cell (1,1): 90° | N,W
   
   ✓ Position matches? (1,1) = (1,1) YES
   ✓ Orientation matches? 0° = 90° NO → MISMATCH
   ✓ Connections match? E,N = N,W NO → MISMATCH
   → ACTION: rotate_image(1, 1)

4. A cell MATCHES only when orientation AND connections are IDENTICAL
5. Process all 9 cells this way

WORKFLOW:
1. FIRST ITERATION: Call get_correct_solution_image() ONCE and MEMORIZE the target (it never changes)
2. Call get_current_image() → get current data
3. Compare line-by-line for cells (1,1) through (3,3)
4. Rotate any cells where orientation OR connections differ
5. After rotations, call get_current_image() again
6. Repeat steps 3-5 until ALL 9 cells match exactly (same degrees AND same connections)
7. When all match, call get_current_image() one last time to confirm, then respond with "Puzzle solved!" and stop.

IMPORTANT:
- Call get_correct_solution_image() ONLY ONCE at the very start
- MEMORIZE the target - it never changes
- Compare EVERY cell position 1:1
- Both orientation (degrees) AND connections (N/S/E/W) must be identical
- When all 9 cells match perfectly, STOP and provide final answer
"""

# Don't pre-load target - let AI discover it
print("Starting puzzle solver...")
print("="*50)

# Map function names to actual functions
available_functions = {
    "get_correct_solution_image": get_correct_solution_image,
    "get_current_image": get_current_image,
    "rotate_image": rotate_image
}

# Create Gemini model with function calling (only tools that can be called)
model = genai.GenerativeModel(
    model_name=model_name,
    tools=[get_correct_solution_image, get_current_image, rotate_image],
    system_instruction=system_prompt
)

# Start chat session
chat = model.start_chat()

# Initial user message
initial_message = """Solve the electricity puzzle using 1:1 comparison.

STEP BY STEP:
1. FIRST: Call get_correct_solution_image() ONCE and memorize the target (it never changes)
2. Call get_current_image() to get current grid state
3. Compare each cell directly:
   - Cell (1,1): Does orientation match? Do connections match?
   - Cell (1,2): Does orientation match? Do connections match?
   - ...continue for all 9 cells...
4. Rotate any cell where EITHER orientation OR connections differ
5. After rotations, call get_current_image() again to re-check
6. Repeat steps 3-5 until solved

Only when ALL 9 comparisons show EXACT match (same degrees AND same connections), then confirm completion.

Start now by calling get_correct_solution_image()."""


print("First User prompt:")
print(initial_message)

# Create the directory if it doesn't exist
os.makedirs(os.path.join("answer_log_paths"), exist_ok=True)

for i in range(60):
    print(f"\n--- Iteration {i+1} ---")
    
    # Send message to Gemini
    if i == 0:
        response = chat.send_message(initial_message)
    else:
        response = chat.send_message("Continue")
    
    # Log the response - safely extract text if it exists
    response_text = None
    try:
        response_text = response.text if response.text else None
    except ValueError:
        # Response contains function_call, not text
        pass
    
    response_data = {
        "text": response_text,
        "function_calls": []
    }
    
    # Check if model wants to call functions
    if response.candidates[0].content.parts:
        for part in response.candidates[0].content.parts:
            if hasattr(part, 'function_call') and part.function_call:
                fc = part.function_call
                response_data["function_calls"].append({
                    "name": fc.name,
                    "args": dict(fc.args)
                })
                print(f"Executing tool: {fc.name} with arguments: {dict(fc.args)}")
                
                # Execute the function
                function_name = fc.name
                function_args = dict(fc.args)
                
                try:
                    if function_args:
                        result = available_functions[function_name](**function_args)
                    else:
                        result = available_functions[function_name]()
                    
                    # Send function result back to Gemini
                    response = chat.send_message(
                        content_types.to_content({
                            "function_response": {
                                "name": function_name,
                                "response": {"result": str(result)}
                            }
                        })
                    )
                except Exception as e:
                    print(f"Error executing {function_name}: {e}")
                    response = chat.send_message(
                        content_types.to_content({
                            "function_response": {
                                "name": function_name,
                                "response": {"error": str(e)}
                            }
                        })
                    )
    
    # Log to file
    with open(os.path.join("answer_log_paths", "answer_log_gemini.json"), mode='a', encoding='utf-8') as file:
        log_entry = {
            "timestamp": datetime.datetime.now().isoformat(),
            "iteration": i+1,
            "response": response_data
        }
        json.dump(log_entry, file, indent=2, ensure_ascii=False)
        file.write("\n")
    
    # Check if we got a final text answer (no more function calls)
    has_function_calls = any(hasattr(part, 'function_call') and part.function_call 
                             for part in response.candidates[0].content.parts)
    
    if not has_function_calls and response_text:
        print(f"\nFinal answer: {response_text}")
        break

