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
from api_key_openai import gemini_api_key
import datetime
import base64
import google.generativeai as genai
from google.generativeai.types import content_types
# model_gemini_name = "gemini-2.5-flash-image"
model_gemini_name = "gemini-3.1-pro-preview"
model_name_gpt = "gpt-4o"
over_seer_gpt = "gpt-5.2"

genai.configure(api_key=gemini_api_key)
client = OpenAI(api_key=my_api_key)
client2 = OpenAI(api_key=my_api_key)  # Separate client for GPT-4o-mini

# Initialize separate message logs for each agent
gemini_log = []
drone_log = []
overseer_log = []

GEMINI_LOG_FILE = f"gemini_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
DRONE_LOG_FILE = f"gpt_drone_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
OVERSEER_LOG_FILE = f"overseer_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

def log_message(sender, message_type, content, metadata=None):
    """Log a message to appropriate log file"""
    log_entry = {
        "sender": sender,
        "type": message_type,
        "content": content[:500] if isinstance(content, str) else str(content)[:500],  # Truncate long content
        "metadata": metadata or {}
    }
    
    # Route to appropriate log based on sender
    if sender == "GEMINI":
        gemini_log.append(log_entry)
    elif sender == "GPT_DRONE":
        drone_log.append(log_entry)
    elif sender in ["OVERSEER", "USER", "SYSTEM"]:
        overseer_log.append(log_entry)
    else:
        overseer_log.append(log_entry)  # Default to overseer log
    
    print(f"📝 Logged: {sender} - {message_type}")

def save_logs():
    """Save all message logs to separate JSON files"""
    try:
        with open(GEMINI_LOG_FILE, 'w', encoding='utf-8') as f:
            json.dump(gemini_log, f, ensure_ascii=False, indent=2)
        print(f"\n💾 Gemini log saved to {GEMINI_LOG_FILE}")
        
        with open(DRONE_LOG_FILE, 'w', encoding='utf-8') as f:
            json.dump(drone_log, f, ensure_ascii=False, indent=2)
        print(f"💾 Drone log saved to {DRONE_LOG_FILE}")
        
        with open(OVERSEER_LOG_FILE, 'w', encoding='utf-8') as f:
            json.dump(overseer_log, f, ensure_ascii=False, indent=2)
        print(f"💾 Overseer log saved to {OVERSEER_LOG_FILE}")
    except Exception as e:
        print(f"\n⚠️ Failed to save logs: {e}")

######## GEMINAI CONFIGURATION ########
gemini_system_prompt = f"""You are an AI assistant designed to analyze images and extract information from them.
Your goal is to find the dam on the picture.

The image is divided into a GRID of sectors. Count carefully:
- Columns run LEFT to RIGHT
- Rows run TOP to BOTTOM
- Return coordinates in format: (column, row) where (1,1) is the TOP-LEFT corner of the image. and Bottom-right is (4,3).
- Do not exceed column 4 and row 3 as the grid is only 4x3.
Study the image carefully and return ONLY the sector coordinates where the dam is located."""

# Download image
image_url = f"https://hub.ag3nts.org/data/{api_key_ai_devs_4_api}/drone.png"
image_path = "drone_image.png"

print(f"📥 Downloading image from {image_url}...")
try:
    image_response = requests.get(image_url)
    image_response.raise_for_status()
    with open(image_path, 'wb') as f:
        f.write(image_response.content)
    print(f"✅ Image downloaded to {image_path}")
    log_message("SYSTEM", "image_download", f"Downloaded image from {image_url}")
except Exception as e:
    print(f"❌ Failed to download image: {e}")
    log_message("SYSTEM", "error", f"Failed to download image: {e}")

# Upload image to Gemini
print("📤 Uploading image to Gemini...")
uploaded_file = genai.upload_file(path=image_path, display_name="Drone Image")
print(f"✅ Image uploaded: {uploaded_file.uri}")
log_message("SYSTEM", "gemini_upload", f"Uploaded to Gemini: {uploaded_file.uri}")
model = genai.GenerativeModel(
    model_name=model_gemini_name,
    system_instruction=gemini_system_prompt
)
# Start chat session
chat = model.start_chat()

# Query Gemini until we get valid coordinates
print("\n🔍 Querying Gemini for dam coordinates...")
gemini_coordinates = None
gemini_attempts = 0
max_gemini_attempts = 10

while not gemini_coordinates and gemini_attempts < max_gemini_attempts:
    gemini_attempts += 1
    gemini_query = [
        uploaded_file,
        """Please analyze this image and find the dam next to water.

The image is divided into a GRID of sectors. Count the sectors carefully:
- Start from (1,1) at the TOP-LEFT corner
- Columns increase from LEFT to RIGHT
- Rows increase from TOP to BOTTOM
- Format: (column, row)

Identify which sector contains the dam and return coordinates in format: (column,row)"""
    ]
    
    log_message("USER", "gemini_request", f"Attempt {gemini_attempts}: Analyzing uploaded image for dam location")
    response_gemini = model.generate_content(gemini_query)
    gemini_response_text = response_gemini.text
    log_message("GEMINI", "response", gemini_response_text, {"attempt": gemini_attempts})
    
    print(f"📥 Gemini response (attempt {gemini_attempts}): {gemini_response_text}")
    
    # Extract coordinates from response
    coord_match = re.search(r'\((\d+)\s*,\s*(\d+)\)', gemini_response_text)
    if coord_match:
        x, y = coord_match.groups()
        gemini_coordinates = f"({x},{y})"
        print(f"✅ Coordinates found: {gemini_coordinates}")
        log_message("SYSTEM", "coordinates_found", gemini_coordinates, {"attempt": gemini_attempts})
    else:
        print(f"⚠️ No valid coordinates in response, asking again...")
        log_message("SYSTEM", "coordinates_retry", "No valid coordinates found", {"attempt": gemini_attempts})

if not gemini_coordinates:
    print("❌ Failed to get valid coordinates from Gemini")
    log_message("SYSTEM", "error", "Failed to get coordinates after max attempts")
    sys.exit(1)

######## END OF GEMINI CONFIGURATION ########


######## GPT DRONE CONFIGURATION ########
# Fetch drone documentation
print("\n📄 Fetching drone documentation...")
drone_doc_url = "https://hub.ag3nts.org/dane/drone.html"
try:
    drone_doc_response = requests.get(drone_doc_url)
    drone_doc_response.raise_for_status()
    drone_documentation = drone_doc_response.text
    print(f"✅ Documentation fetched ({len(drone_documentation)} chars)")
    log_message("SYSTEM", "drone_doc_fetch", f"Fetched drone documentation from {drone_doc_url}", {"length": len(drone_documentation)})
except Exception as e:
    print(f"❌ Failed to fetch documentation: {e}")
    log_message("SYSTEM", "error", f"Failed to fetch drone documentation: {e}")
    sys.exit(1)

gpt_drone_system_prompt = f"""You are drone specialist AI assistant designed to analyze documentation and provide instructions for drone operation.
Your goal is to find the most efficient way to operate the drone using ONLY the instructions documented below.

DRONE DOCUMENTATION:
{drone_documentation}

IMPORTANT RULES:
- Use ONLY the instructions that appear in the documentation above
- Do NOT invent or assume any instructions that aren't explicitly documented
- Study the documentation carefully to understand valid commands
- Commands are case-sensitive and must match exactly as documented
- Identification code of the Żarnowiec power plant: PWR6132PL

COORDINATE SYSTEM:
- Sectors are in format (column, row)
- Column = horizontal position (increases left to right)
- Row = vertical position (increases top to bottom)
- Example: (2,4) means column 2, row 4

When you receive a target location in format (column, row), provide the exact sequence of documented instructions needed to:
1. Navigate the drone to that exact sector
2. Destroy the dam at that location
2. Destroy the dam at that location

When ready to provide FINAL instructions, use the submit_drone_instructions tool with an array of valid instruction strings.
"""

# Tools for gpt_drone
drone_tools = [{
    "type": "function",
    "function": {
        "name": "submit_drone_instructions",
        "description": "Submit final drone instructions to the API for execution",
        "parameters": {
            "type": "object",
            "properties": {
                "instructions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Array of drone instructions to execute"
                }
            },
            "required": ["instructions"]
        }
    }
}]

# Query GPT_drone for instructions
print(f"\n🤖 Querying GPT_drone for instructions to sector {gemini_coordinates}...")
drone_msg = [
    {"role": "system", "content": gpt_drone_system_prompt},
    {"role": "user", "content": f"The dam is located at sector {gemini_coordinates}. Provide drone instructions to fly to this sector and destroy the dam. Use the submit_drone_instructions tool when you have the final instructions ready."}
]

log_message("USER", "gpt_drone_request", f"Request instructions for sector {gemini_coordinates}")

# Query drone in loop in case refinement needed
drone_attempts = 0
max_drone_attempts = 35
instructions_submitted = False
last_error_code = None
consecutive_same_errors = 0

while not instructions_submitted and drone_attempts < max_drone_attempts:
    drone_attempts += 1
    print(f"\n🔄 GPT_drone attempt {drone_attempts}")
    
    response_gpt_drone = client.chat.completions.create(
        model=model_name_gpt,
        messages=drone_msg,
        tools=drone_tools,
        tool_choice="auto"
    )
    
    drone_message = response_gpt_drone.choices[0].message
    
    # Log content if present
    if drone_message.content:
        print(f"💬 GPT_drone: {drone_message.content}")
        log_message("GPT_DRONE", "response", drone_message.content, {"attempt": drone_attempts})
    
    # Check if drone is submitting instructions
    if drone_message.tool_calls:
        tool_call = drone_message.tool_calls[0]
        
        # Add assistant message with tool call to history
        drone_msg.append({
            "role": "assistant",
            "content": drone_message.content,
            "tool_calls": [{
                "id": tool_call.id,
                "type": "function",
                "function": {
                    "name": tool_call.function.name,
                    "arguments": tool_call.function.arguments
                }
            }]
        })
        
        if tool_call.function.name == "submit_drone_instructions":
            instructions_args = json.loads(tool_call.function.arguments)
            instructions = instructions_args.get("instructions", [])
            
            # Build submission payload
            submission = {
                "apikey": api_key_ai_devs_4_api,
                "task": "drone",
                "answer": {"instructions": instructions}
            }
            
            # Submit to API
            print(f"\n🚁 GPT_DRONE submitting instructions:")
            for idx, inst in enumerate(instructions, 1):
                print(f"   {idx}. {inst}")
            
            try:
                submit_response = requests.post(
                    "https://hub.ag3nts.org/verify",
                    json=submission
                )
                response_text = submit_response.text
                print(f"\n📥 API Response: {response_text}")
                log_message("GPT_DRONE", "submission", json.dumps(submission), {"api_response": response_text})
                
                # Check if successful or needs retry
                if "{FLG|" in response_text:
                    print("✅ Success! Flag detected in response.")
                    log_message("SYSTEM", "success", "Flag detected", {"flag": response_text})
                    instructions_submitted = True
                    
                    # Add tool response to conversation
                    drone_msg.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": f"Success! {response_text}"
                    })
                else:
                    # Parse error response
                    try:
                        error_data = json.loads(response_text)
                        error_code = error_data.get("code", "unknown")
                        error_message = error_data.get("message", response_text)
                        print(f"❌ Error {error_code}: {error_message}")
                        
                        # Track consecutive same errors
                        if error_code == last_error_code:
                            consecutive_same_errors += 1
                        else:
                            consecutive_same_errors = 1
                            last_error_code = error_code
                        
                        print(f"📊 Consecutive occurrences of error {error_code}: {consecutive_same_errors}")
                        log_message("SYSTEM", "error_tracking", f"Error {error_code} occurred {consecutive_same_errors} times consecutively")
                        
                        # Add tool response indicating failure
                        drone_msg.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": f"Submission failed with error {error_code}: {error_message}"
                        })
                        
                        # Check if error is about UNKNOWN location (not positioning)
                        # -945: "I don't know that location" = wrong coordinates → re-query Gemini
                        # -880: "won't hit the dam" = wrong navigation/positioning → let drone fix
                        unknown_location_codes = [-945]
                        unknown_location_keywords = ["don't know that location", "unknown location", "invalid coordinates"]
                        
                        is_location_error = (error_code in unknown_location_codes or 
                                           any(keyword in error_message.lower() for keyword in unknown_location_keywords))
                        
                        if is_location_error:
                            print("🔍 Location error detected - re-querying Gemini for coordinates...")
                            log_message("SYSTEM", "location_error_detected", f"Re-querying Gemini due to error {error_code}", {"error_message": error_message})
                            
                            # Ask Gemini again for coordinates
                            gemini_requery = f"""Previous analysis gave coordinates {gemini_coordinates}, but the drone mission failed with error: "{error_message}"

Please re-analyze the image MORE CAREFULLY and provide the EXACT sector coordinates where the dam is located.

Remember:
- Start from (1,1) at TOP-LEFT
- Columns increase LEFT to RIGHT
- Rows increase TOP to BOTTOM
- Format: (column, row)

Count the sectors carefully and return ONLY the dam coordinates in format: (column,row)"""
                            
                            gemini_response = chat.send_message(gemini_requery)
                            gemini_new_text = gemini_response.text
                            log_message("GEMINI", "requery_response", gemini_new_text, {"previous": gemini_coordinates})
                            print(f"📥 Gemini re-analysis: {gemini_new_text}")
                            
                            # Try to extract new coordinates
                            coord_match = re.search(r'\((\d+)\s*,\s*(\d+)\)', gemini_new_text)
                            if coord_match:
                                x, y = coord_match.groups()
                                new_coordinates = f"({x},{y})"
                                old_coordinates = gemini_coordinates
                                if new_coordinates != old_coordinates:
                                    print(f"🔄 Updating coordinates: {old_coordinates} → {new_coordinates}")
                                    gemini_coordinates = new_coordinates
                                    log_message("SYSTEM", "coordinates_updated", new_coordinates, {"old": old_coordinates})
                                else:
                                    print(f"ℹ️ Gemini confirmed same coordinates: {gemini_coordinates}")
                            
                            feedback = f"""The mission failed with location error {error_code}: "{error_message}"

Gemini has re-analyzed the image. The target dam is at sector {gemini_coordinates}.

Previous instructions you tried:
{json.dumps(instructions, indent=2)}

Analyze what went wrong with the navigation and submit CORRECTED instructions using submit_drone_instructions tool."""
                        else:
                            # Non-location error - could be positioning, invalid command, etc.
                            print("⚠️ Navigation/command error - coordinates are correct, fixing instructions...")
                            
                            # Check if we should reset to defaults after consecutive failures
                            reset_hint = ""
                            if consecutive_same_errors >= 3:
                                print(f"🔄 Same error {consecutive_same_errors} times - suggesting default settings reset")
                                reset_hint = f"""

⚠️ ALERT: This error has occurred {consecutive_same_errors} times consecutively!
Your current approach isn't working. Try a COMPLETELY DIFFERENT strategy:
1. START FROM SCRATCH - ignore your previous attempts
2. RESET to default drone settings if possible (check documentation for reset/default commands)
3. Use the SIMPLEST possible navigation approach
4. Review the documentation from the beginning for commands you may have missed"""
                            
                            # Check specific error types
                            if "won't hit" in error_message.lower() or "drop it somewhere nearby" in error_message.lower():
                                error_hint = f"""This is a POSITIONING error. The target coordinates {gemini_coordinates} are correct, but your drone positioning/navigation is wrong.

The error "{error_message}" means your drone won't be in the right position to hit the dam when it fires.

Analyze:
- Are you using the correct sequence of movement commands to position above the target?
- Did you verify the drone is at the exact target sector before performing destruction?
- Check the documentation for proper positioning and targeting commands"""
                            elif "unknown instruction" in error_message.lower():
                                error_hint = "The command doesn't exist in documentation - review ALL valid commands carefully and use EXACT command names"
                            else:
                                error_hint = "Read the error message carefully and adjust accordingly"
                            
                            feedback = f"""Your submission failed with error code {error_code}: "{error_message}"

Previous instructions you submitted:
{json.dumps(instructions, indent=2)}

{error_hint}{reset_hint}

{error_hint}

Review the documentation, identify the correct commands, and submit corrected instructions using submit_drone_instructions tool."""
                        
                        drone_msg.append({"role": "user", "content": feedback})
                        log_message("SYSTEM", "api_error", f"Error {error_code}: {error_message}", {"attempt": drone_attempts, "instructions": instructions})
                    except json.JSONDecodeError:
                        # Not JSON, just pass the raw response
                        print(f"⚠️ Non-JSON response, asking drone to adjust")
                        
                        drone_msg.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": f"API Response: {response_text}"
                        })
                        drone_msg.append({"role": "user", "content": f"The API responded: {response_text}. Please analyze and adjust your instructions, then submit again using submit_drone_instructions tool."})
                        log_message("SYSTEM", "non_json_response", response_text, {"attempt": drone_attempts})
                    
                    instructions_submitted = False  # Allow retry
                    
            except Exception as e:
                error_msg = f"Failed to submit instructions: {e}"
                print(f"\n❌ {error_msg}")
                log_message("SYSTEM", "error", str(e), {"attempt": drone_attempts})
                drone_msg.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": error_msg
                })
                drone_msg.append({"role": "user", "content": f"{error_msg}. Please adjust and try again."})
    else:
        # No tool call - drone is discussing/analyzing
        if drone_message.content:
            drone_msg.append({"role": "assistant", "content": drone_message.content})
            print("⚠️ Drone is analyzing, waiting for submission...")
            drone_msg.append({"role": "user", "content": "Please use the submit_drone_instructions tool when you're ready to submit your final instructions."})
        else:
            print("⚠️ No content or tool call from drone")
            log_message("SYSTEM", "error", "No response from drone", {"attempt": drone_attempts})

if not instructions_submitted:
    print("❌ Failed to get valid instructions from GPT_drone")
    log_message("SYSTEM", "error", "Failed to submit instructions after max attempts")

######## END OF DRONE CONFIGURATION ########


end_time = time.time()
log_message("SYSTEM", "script_end", f"Execution completed in {end_time - start_time:.2f} seconds")
save_logs()  # Save all logged messages to separate files
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")