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
model_gemini_name = "gemini-2.5-flash-image"
# model_name = "gemini-3.1-pro-preview"
model_name_gpt = "gpt-4o-mini"

genai.configure(api_key=gemini_api_key)
client = OpenAI(api_key=my_api_key)

######## GEMINAI CONFIGURATION ########
gemini_system_prompt = f"""You are an AI assistant designed to analyzing images and extracting information
from them. Your goal is to find dam on the picture divided by sectors counting from (1,1) in left top corner of image."""

model = genai.GenerativeModel(
    model_name=model_gemini_name,
    system_instruction=gemini_system_prompt
)
# Start chat session
chat = model.start_chat()
initial_message = {"TEST": "This is a test message to start the conversation. Please analyze the image and provide your insights."}
response_gemini = chat.send_message(initial_message)
######## END OF CONFIGURATION ########


######## GPT CONFIGURATION ########
gpt_drone_system_prompt = f"""You are drone specialist AI assistant designed to analyzing documentation and providing instructions for drone operation.
Your goal is to find the most efficient way to operate the drone. REMEMBER all functions and settings of the drone and use them to achieve the goal.
You have access to the following page: https://hub.ag3nts.org/dane/drone.html.
LEARN all functions and settings of the drone from the page and use them to achieve the goal.
NEVER USE OTHER WEBSITED THAN THE ONE PROVIDED ABOVE. If you need to use the drone,  prepare instructions for the drone in the following JSON format:
{{
  "apikey": {api_key_ai_devs_4_api},
  "task": "drone",
  "answer": {
    "instructions": [
      "instruction_1",
      "instruction_2",
      "instruction_n..."
    ]
  }
}}
"""
drone_msg = [{ "role": "system", "content": gpt_drone_system_prompt },
             { "role": "user", "content": "TEST - it is first test message" }]

response_gpt_drone = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=drone_msg,
        tool_choice="auto",
        response_format={"type": "json_object"}
    )
drone_message = response_gpt_drone.choices[0].message
######## END OF CONFIGURATION ########


#GEMINAI - send initial message to start the conversation


response_message = response_gpt_drone.choices[0].message
response_gemini = chat.send_message(initial_message)