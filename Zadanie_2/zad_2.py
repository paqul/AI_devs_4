import sys
import json
import csv
import requests
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from openai import OpenAI
from api_key_openai import my_api_key
from api_key_openai import api_key_ai_devs_4_api

client = OpenAI(api_key=my_api_key)

responseSchema = {
  "type": "json_schema",
  "name": "response",
  "strict": True,
  "schema": {
    "type": "object",
    "properties": {
      "apikey": {
        "type": "string",
        "strict": f"{api_key_ai_devs_4_api}"
      },
      "task": {
        "type": "string",
        "description": "Task name, should be 'people'"
      },
      "answer": {
        "type": "array",
        "items": {
          "type": "object",
          "properties": {
            "name": {
              "type": "string",
              "description": "First name of the person"
            },
            "surname": {
              "type": "string",
              "description": "Surname of the person"
            },
            "gender": {
              "type": "string",
              "description": "Gender: M for male, F for female"
            },
            "born": {
              "type": "integer",
              "description": "Birth year (e.g., 1987)"
            },
            "city": {
              "type": "string",
              "description": "City of residence"
            },
            "tags": {
              "type": "array",
              "items": {"type": "string"},
              "description": "Skills/tags from: IT, transport, education, medicine, working with people, working with vehicles, physical work. Don't create new tags, only use these."
            }
          },
          "required": ["name", "surname", "gender", "born", "city", "tags"],
          "additionalProperties": False
        }
      }
    },
    "required": ["apikey", "task", "answer"],
    "additionalProperties": False
  }
}


