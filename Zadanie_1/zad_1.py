import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from openai import OpenAI
from api_key_openai import my_api_key

# OpenAI GPT-5.4
client = OpenAI(api_key=my_api_key)

chat_response = client.chat.completions.create(
  model="gpt-4o",
  max_tokens=100,
  messages=[
    {"role": "user",
     "content": "Tell me a three sentence bedtime story about a unicorn."}
  ]
)

print(chat_response.choices[0].message.content)