# from google import genai
from openai import OpenAI
my_api_key = "[OPENAI_KEY_REDACTED]"

# Gemini-3-Flash-Preview

# client = genai.Client()

# interaction =  client.interactions.create(
#     model="gemini-3-flash-preview",
#     input="Tell me a short joke about programming."
# )

# OpenAI GPT-5.4

client = OpenAI()

response = client.responses.create(
  model="gpt-5.4",
  input="Tell me a three sentence bedtime story about a unicorn."
)

print(response)