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
over_seer_gpt = "gpt-4o"

genai.configure(api_key=gemini_api_key)
client = OpenAI(api_key=my_api_key)
client2 = OpenAI(api_key=my_api_key)  # Separate client for GPT-4o-mini

######## GEMINAI CONFIGURATION ########
gemini_system_prompt = f"""You are an AI assistant designed to analyzing images and extracting information
from them. Your goal is to find dam on the picture divided by sectors counting from (1,1) in left top corner of image.
Required image is here: https://hub.ag3nts.org/data/{api_key_ai_devs_4_api}/drone.png"""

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
        model=model_name_gpt,
        messages=drone_msg,
        tool_choice="auto",
        response_format={"type": "json_object"}
    )
drone_message = response_gpt_drone.choices[0].message
######## END OF CONFIGURATION ########

######## OVERSEER CONFIGURATION ########
over_seer_system_prompt = f"""You are an overseer AI assistant designed to analyze and compare responses from different AI models and solve FINAL TASK.
Your goal is to evaluate the quality and relevance of the responses provided by the GPT-4o-mini and Gemini models
and determine which one is more accurate and useful for the given task.
Gemini's response is based on analyzing the image and extracting information from it,
while GPT-4o-mini's response is based on analyzing documentation and providing instructions for drone operation.

Your FINAL TASK is target the dam on the pictue divided by sectors counting from (1,1) in left top corner of image,
and use the dron to send into this secotor and blow up the dam. 
Use your instinct to anlyze the responses."""

initial_message = {"role": "user", "content": f"""Here are the responses from both models:
                   \n\nGPT-4o-mini response:\n{response_gpt_drone.choices[0].message.content}
                   \n\nGemini response:\n{response_gemini.text}\n\nPlease analyze both responses
                     and provide your evaluation."""}

tools = [{
    "type": "function",
    "function": {
        "name": "send_to_other_llm",
        "description": "Send message to another LLM for additional analysis or clarification",
        "parameters": {
            "type": "object",
            "properties": {
                "target_llm": {
                    "type": "string",
                    "description": "Which LLM to send to: 'gemini' or 'gpt_drone'",
                    "enum": ["gemini", "gpt_drone"]
                },
                "message": {
                    "type": "string",
                    "description": "Message to send to the LLM"
                }
            },
            "required": ["target_llm", "message"]
        }
    }
}]

over_seer = client2.chat.completions.create(
        model=over_seer_gpt,
        messages=[
            {"role": "system", "content": over_seer_system_prompt},
            {"role": "user", "content": initial_message}
        ],
        tools=tools,
        tool_choice="auto",
    )
######## END OF CONFIGURATION ########

cnt = 0
while True:
    over_seer_response_message = over_seer.choices[0].message
    often_tool_calls = over_seer_response_message.tool_calls

    if over_seer_response_message.content:
        print(f"\nAssistant response: {over_seer_response_message.content}")

    if often_tool_calls:
        print(f"\nTool calls detected: {len(often_tool_calls)}")
        
        for tool_call in often_tool_calls:
            function_name = tool_call.function.name
            
            if function_name == "send_to_other_llm":
                args = json.loads(tool_call.function.arguments)
                target_llm = args.get("target_llm")
                message = args.get("message")
                print(f"\n📤 Sending to {target_llm}: {message[:100]}...")
                # Send to appropriate LLM
                if target_llm == "gemini":
                    function_response = chat.send_message(message)
                    response_text = function_response.text
                elif target_llm == "gpt_drone":
                    drone_msg.append({"role": "user", "content": message})
                    gpt_response = client.chat.completions.create(
                        model=model_name_gpt,
                        messages=drone_msg
                    )
                    response_text = gpt_response.choices[0].message.content
                    drone_msg.append({"role": "assistant", "content": response_text})
                else:
                    response_text = f"Unknown target LLM: {target_llm}"
                print(f"📥 Response: {response_text[:200]}...")
                tool_call_response = {
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": str(response_text)
                }
    if cnt >= 5:
        print("⚠ Reached maximum iterations for overseer response")
        break
    cnt += 1
    if "{FLG|" in response_text:
        print("✅ Final response detected, stopping overseer loop")
        break


end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")