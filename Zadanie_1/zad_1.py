# from google import genai
from openai import OpenAI
from api_key_openai import my_api_key
# Gemini-3-Flash-Preview

# client = genai.Client()

# interaction =  client.interactions.create(
#     model="gemini-3-flash-preview",
#     input="Tell me a short joke about programming."
# )

# OpenAI GPT-5.4
print(my_api_key)
client = OpenAI(api_key=my_api_key)

response = client.responses.create(
  model="gpt-5.4",
  input="Tell me a three sentence bedtime story about a unicorn."
)

print(response)