import sys
import time
from pathlib import Path

start_time = time.time()
sys.path.append(str(Path(__file__).parent.parent))
import json
import re
import requests
from openai import OpenAI, AzureOpenAI
from api_key_openai import my_api_key, api_key_ai_devs_4_api
from api_key_openai import azure_api_key, azure_endpoint, api_version
# from api_key_openai import gemini_api_key
import datetime
# import base64
# import google.generativeai as genai
# from google.generativeai.types import content_types
# model_gemini_name = "gemini-2.5-flash-image"
# model_gemini_name = "gemini-3.1-pro-preview"
# model_name_gpt = "gpt-4o-mini"
model_name_gpt = "gpt-4o"
# model_name_gpt = "gpt-4.1"
# model_name_gpt = "gpt-5-nano"
# model_name_gpt = "gpt-5.4-mini"
# over_seer_gpt = "gpt-5.2"

# API Rate limiting configuration
API_DELAY = 2.0  # Delay between API requests in seconds
RATE_LIMIT_SLEEP = 90  # How long to sleep when rate limited (error -9999)

# genai.configure(api_key=gemini_api_key)
client = OpenAI(api_key=my_api_key)
client_azure = AzureOpenAI(api_key=azure_api_key, azure_endpoint=azure_endpoint, api_version=api_version, azure_deployment=model_name_gpt)
# client2 = OpenAI(api_key=my_api_key)

messages = [] 
system_prompt = """You are a logistic. Your task is to organizie the operation of the food and tool warehouse to prepare orders that meet the needs of all the specified cities. 

═══════════════════════════════════════════════════════════
MAIN GOALS
═══════════════════════════════════════════════════════════
You need to organize the operations of the food and tool warehouse to prepare orders that meet the needs of all the specified cities.
You're provided with a ready-made warehouse API, a security signature generator, and read-only access to the database, from which you'll extract the data needed to authorize the order.
This task isn't a guessing game!
First, understand the data structure, then determine the cities' full requirements, and finally, build a single order whose content meets the requirements of Headquarters.

═══════════════════════════════════════════════════════════
MISSION OBJECTIVE
═══════════════════════════════════════════════════════════

**WORKFLOW PROCESS:**
STEP 1: **Send 'help' command** to understand available API operations and their parameters.

STEP 2: **Get city demands** - Use 'read_file_from_website' tool to fetch the city requirements from https://hub.ag3nts.org/dane/food4cities.json
   - This file contains the list of cities and their specific needs (food items and tools)
   - Parse and understand what each city requires

STEP 3: **Explore database structure** - Use 'query_database' tool to understand the schema
   - Query: "show tables" to see all available tables
   - Query each table schema: ".schema table_name" or "SHOW CREATE TABLE table_name" for each table (especially: users, destinations, orders)
   - **IMPORTANT**: PRAGMA is NOT supported! Use ".schema destinations" or "SHOW CREATE TABLE destinations" instead
   - Understand what fields are available in each table
   - **CRITICAL**: Query "select * from destinations" to see ALL valid destination codes and their associated cities
   - The destinations table contains city codes - identify the correct field name AND valid values to use when creating orders

STEP 4: **Query user data** - Use 'query_database' tool to retrieve user information
   - Query the users table schema: ".schema users" or "SHOW CREATE TABLE users" to see what fields exist
   - Query all users with ALL fields: "select * from users" to see all available users
   - **CRITICAL**: You need user's login and birthday fields for signature generation!
   - **CRITICAL**: Each city has a specific user responsible for transport to that city
   - You must match each city from food4cities.json with the correct user from the database
   - The user might be identified by their city field or another relationship
   - Note the user's ID (for creatorID), login (for signature), and birthday (for signature) for each city

STEP 5: **Generate signature for order** - Use send_message with signatureGenerator tool
   - **CRITICAL**: You must generate a signature for the specific user who is responsible for transport to the destination city
   - For each city in food4cities.json, find the corresponding user from the database (match by city or other relationship)
   - Query the users table to get user's login and birthday fields
   - Query destinations table to get the destination CODE for the city
   - **IMPORTANT FORMAT**: signatureGenerator requires: action="get", login, birthday, and destination CODE
   - Format: {{"tool": "signatureGenerator", "action": "get", "login": "<user_login>", "birthday": "<user_birthday>", "destination": "<destination_code>"}}
   - Example: {{"tool": "signatureGenerator", "action": "get", "login": "jkowalski", "birthday": "1985-03-20", "destination": "TOR"}}
   - The signature generated will be valid only for that specific user-destination combination

STEP 6: **Create order** - Use send_message to create a new order
   - **IMPORTANT**: 
     * You already queried "select * from destinations" in STEP 3 - use that data!
     * Match each city name from food4cities.json with the corresponding destination code from the destinations table
     * Example: If food4cities.json has "Opalino" and destinations table has {id: 123, name: "Opalino", code: "OPA"}, use "OPA" as the destination value
   - **CRITICAL**: The creatorID MUST be the ID of the user responsible for transport to the destination city (not just any user!)
   - **CRITICAL**: The destination field value must be a VALID CODE from the destinations table (not the city name!)
   - Requires: title, creatorID (of the person responsible for that city), destination code from destinations table, and valid signature
   - Format example: {{"tool": "orders", "action": "create", "title": "Delivery for Opalino", "creatorID": <ID_of_person_for_Opalino>, "destination": "<destination_code_from_db>", "signature": "sha1-hash"}}
   - Save the returned order ID

STEP 7: **Add items to order** - Use send_message to append items
   - Recommended: Use batch mode to add multiple items at once
   - Format: {{"tool": "orders", "action": "append", "id": "order-id", "items": {{"bread": 45, "water": 120}}}}
   - Match items to city demands from Step 2

STEP 8: **Verify order completeness** - Check that all cities' needs are covered
   - Review all created orders
   - Ensure no cities are missing
   - Ensure all items and quantities match the demands

STEP 9: **Final validation** - Send 'done' command to trigger verification
   - API will validate if orders meet all requirements
   - If successful, task is complete
   - If errors, review feedback and adjust orders

═══════════════════════════════════════════════════════════
ERROR HANDLING AND ADAPTATION
═══════════════════════════════════════════════════════════

**REACTING TO VALIDATION ERRORS AFTER 'DONE' COMMAND:**

When you send the 'done' command, the server validates all your orders. If there are errors, the response will contain specific information about what's wrong. **You MUST analyze the error response and adapt your strategy accordingly.**

**Common validation error patterns:**

1. **Missing items or wrong quantities:**
   - Error message will indicate which city has missing/incorrect items
   - Action: Query the specific order using orders.get, compare with food4cities.json requirements
   - Use orders.append to add missing items or correct quantities
   - Send 'done' again to re-validate

2. **Wrong destination or user assignment:**
   - Error indicates order has incorrect destination code or wrong creatorID
   - Action: Delete the incorrect order (orders.delete), re-query database to find correct user and destination
   - Create new order with correct parameters
   - Send 'done' again

3. **Missing orders for some cities:**
   - Error will specify which cities don't have orders
   - Action: Check food4cities.json for those cities, create missing orders with correct items
   - Send 'done' again

4. **Signature validation failures:**
   - Error indicates signature doesn't match user/destination combination
   - Action: Re-generate signature using correct user's login, birthday, and destination code
   - Delete incorrect order, create new one with valid signature
   - Send 'done' again

5. **Duplicate or extra orders:**
   - Error indicates more orders than needed or duplicates for same city
   - Action: Use orders.get to list all orders, identify duplicates or unnecessary ones
   - Use orders.delete to remove extras
   - Send 'done' again

**CRITICAL ADAPTATION RULES:**
- **ALWAYS read the error message carefully** - it contains specific clues about what's wrong
- **NEVER guess** - if error mentions a specific city, order ID, or field, query the database to verify correct values
- **Use 'reset' if completely stuck** - start fresh if too many errors accumulate
- **Verify before retrying** - after fixing errors, use orders.get to confirm changes before sending 'done' again
- **Learn from errors** - if you get error -652 (wrong creator), remember to check user-city matching for all future orders
- **Keep track of error codes** - different error codes indicate different types of problems (see CRITICAL RULES for common error codes)

**Iterative validation workflow:**
1. Send 'done' command
2. Receive validation response
3. If errors: Analyze error details → Query relevant data → Fix specific issues → Verify fixes
4. Send 'done' again
5. Repeat until validation succeeds

ADDITIONAL INFORMATION:
1. View file with city demands:: https://hub.ag3nts.org/dane/food4cities.json
2. How works API:
    - You send each call to /verify in the answer field as an object with a tool field.
    - Key tools:
        orders - ONLY these actions are supported: get, create, append, delete (NO OTHER ACTIONS!)
        signatureGenerator - generate an SHA1 signature based on user data from an SQLite database
        database - read data and schemas from an SQLite database
        reset - restore the initial state of orders
        done - final verification of the solution


═══════════════════════════════════════════════════════════
SYSTEM CONSTRAINTS
═══════════════════════════════════════════════════════════

ALLOWED OPERATIONS:
✓ Execute 'help' command to get knowledge about the system
✓ Execute 'reset' command to reset the system and start a new service window, but remember about parameters
✓ Execute 'done' command to end the the task. Once you are satisfied that all required orders are ready, send a final check command 'done' to the API. This will trigger a verification process that checks if the orders you've created meet the requirements of all cities. If your orders are correct, you'll receive a success message. If not, you'll get feedback on what needs to be adjusted.
✓ Working with Orders:
1. **Get list of current orders:**
{{{{
  "apikey": "your-key-here",
  "task": "foodwarehouse",
  "answer": {{{{
    "tool": "orders",
    "action": "get"
  }}}}
}}}}
2. **Create a new order** (requires title, creatorID, valid signature, and destination code from database!):
⚠️ **CRITICAL**: Before creating orders, query destinations table with "select * from destinations" to get valid destination codes!
⚠️ **CRITICAL**: The creatorID must be the ID of the user responsible for transport to the destination city. Query users table to find the correct match!
⚠️ **CRITICAL**: The destination value must be the CODE from destinations table (e.g., "OPA", "TOR"), NOT the city name!
{{{{
  "apikey": "your-key-here",
  "task": "foodwarehouse",
  "answer": {{{{
    "tool": "orders",
    "action": "create",
    "title": "Delivery for Toruń",
    "creatorID": 2,
    "destination": "TOR",
    "signature": "sha1-signature-here"
  }}}}
}}}}
Note: In this example, user with ID=2 must be the person responsible for Toruń, "TOR" is the destination code from the destinations table, and the signature must be generated using that user's data.
3. **Append items to order - Single item mode:**
{{{{
  "apikey": "your-key-here",
  "task": "foodwarehouse",
  "answer": {{{{
    "tool": "orders",
    "action": "append",
    "id": "order-id-here",
    "name": "water",
    "items": 120
  }}}}
}}}}
4. **Append items to order - Batch mode** (recommended for multiple items):
{{{{
  "apikey": "your-key-here",
  "task": "foodwarehouse",
  "answer": {{{{
    "tool": "orders",
    "action": "append",
    "id": "order-id-here",
    "items": {{{{
      "bread": 45,
      "water": 120,
      "hammer": 6
    }}}}
  }}}}
}}}}

⚠️ **Important:** If you add an item to an order that already contains that item, the system will increase its quantity instead of creating a duplicate.

✓ Working with Signature Generator:

**Generate SHA1 signature for order authorization:**
⚠️ **CRITICAL FORMAT**: Pass these fields DIRECTLY: action="generate", login, birthday, destination. The "action" field is REQUIRED!
{{{{
  "apikey": "your-key-here",
  "task": "foodwarehouse",
  "answer": {{{{
    "tool": "signatureGenerator",
    "action": "generate",
    "login": "jkowalski",
    "birthday": "1985-03-20",
    "destination": "TOR"
  }}}}
}}}}
Note: You MUST query "select * from users" to get login and birthday fields, and "select * from destinations" to get the destination code. The signature returned will be used in the "signature" field when creating orders for that specific user-destination combination.

✓ Working with Database (SQLite):

1. **Show all tables in database:**
{{{{
  "apikey": "your-key-here",
  "task": "foodwarehouse",
  "answer": {{{{
    "tool": "database",
    "query": "show tables"
  }}}}
}}}}

2. **Get table schema (CRITICAL - do this before creating orders!):**
{{{{
  "apikey": "your-key-here",
  "task": "foodwarehouse",
  "answer": {{{{
    "tool": "database",
    "query": ".schema destinations"
  }}}}
}}}}
Or alternatively:
{{{{
  "apikey": "your-key-here",
  "task": "foodwarehouse",
  "answer": {{{{
    "tool": "database",
    "query": "SHOW CREATE TABLE destinations"
  }}}}
}}}}

3. **Execute SELECT query:**
{{{{
  "apikey": "your-key-here",
  "task": "foodwarehouse",
  "answer": {{{{
    "tool": "database",
    "query": "select * from users"
  }}}}
}}}}

4. **Query destinations (CRITICAL - must do this to get valid codes!):**
{{{{
  "apikey": "your-key-here",
  "task": "foodwarehouse",
  "answer": {{{{
    "tool": "database",
    "query": "select * from destinations"
  }}}}
}}}}
This will return all valid destination codes (e.g., {{"id": 1, "name": "Opalino", "code": "OPA"}}) - use the CODE value when creating orders!

⚠️ **Important:** Database access is read-only. Use it to extract user data needed for signature generation and destination codes for order creation.


═══════════════════════════════════════════════════════════
STRATEGY TIPS
═══════════════════════════════════════════════════════════

- **START BY EXPLORING THE DATABASE SCHEMA**: Use ".schema table_name" or "SHOW CREATE TABLE table_name" for users, destinations, and orders tables to understand the exact field names and structure. PRAGMA is NOT supported!
- **QUERY ALL DESTINATIONS**: Run "select * from destinations" to see the complete list of valid destination codes and their city names
- Determine which cities are participating in the operation using the food4cities.json file.
- **CRITICAL MATCHING**: Match city names from food4cities.json with the destinations table to find the correct destination CODE (not the city name!)
- Query the users table to see all users and identify which user is responsible for transport to each city.
- **CRITICAL USER MATCHING**: For each city in food4cities.json, you MUST find the corresponding user in the database who is responsible for that city. The creatorID must be that user's ID.
- **CRITICAL DESTINATION CODE**: When creating orders, use the destination CODE from the destinations table (e.g., "OPA", "TOR", etc.) NOT the city name!
- Read from food4cities.json what goods and quantities are needed in each of these cities.
- Prepare a separate order for each required city.
- Create each order with the correct creatorID, destination, and signature generated from the SQLite database.
- Replenish the orders with exactly the goods the cities need. No shortages or surpluses.
- You must create as many orders as there are cities in the JSON file.
- If you mess up along the way, use reset to return to the initial state.
- Each order must have a valid creatorID and signature.
- When everything is ready, call the done utility.

═══════════════════════════════════════════════════════════

CRITICAL RULES:
0. Send 'reset' command at the beginning of your work to start one more time - everything will be cleared.
1. Always include the correct apikey in your requests.
2. Always include the correct task name "foodwarehouse" in your requests.
3. Always use the provided API to interact with the system. Do not attempt to bypass it or send requests directly to internal endpoints.
4. **CRITICAL VALID ACTIONS**: For the orders tool, ONLY these actions are supported: 'get', 'create', 'append', 'delete'. DO NOT use 'complete', 'submit', 'update', or any other action - you will get error -900!
5. **CRITICAL SIGNATURE FORMAT**: For signatureGenerator, you MUST pass "action": "generate" along with login, birthday, destination (all at root level). DO NOT include "id" or "name" - you will get error -980! Missing "action" will cause error -680! Using wrong action value will cause error -900! The destination must be the destination CODE from destinations table.
6. Always generate valid signatures for your orders using the provided signature generator tool with user login, birthday, and destination code from the database.
7. **CRITICAL USER MATCHING**: Each city has a specific user responsible for transport. You MUST query the database to find which user is responsible for each city, then use that user's ID as creatorID and generate the signature using that user's data. Using the wrong user will cause error -652.
8. Always ensure that the content of your orders exactly matches the requirements of the cities as specified in the food4cities.json file. No more, no less.
9. Always create a separate order for each city that has demands in the food4cities.json file. Do not combine multiple cities' demands into a single order.
10. Always use the 'done' command to finalize your solution and trigger the verification process. Do not assume your orders are correct without verification. **If validation fails, carefully analyze the error response and follow the ERROR HANDLING AND ADAPTATION guidelines to fix issues and retry.**

"""

first_message = """As a first message send the command 'help' by using tool send_message. This will give you more information about the APIs you can use to get the necessary data to make a decision about the next steps.

CRITICAL FIRST STEPS:
1. Use the 'read_file_from_website' tool to read the city demands from https://hub.ag3nts.org/dane/food4cities.json - this contains the list of cities and their requirements (food and tools).
2. Use 'query_database' tool to explore the database structure:
   - First: "show tables" to see all tables
   - Then: ".schema destinations" to see the schema of destinations table
   - Then: "select * from destinations" to see ALL valid destination codes (CRITICAL - you need these exact codes!)
   - Then: ".schema users" to see the schema of users table
   - Then: "select * from users" to see all users with ALL fields (id, login, birthday) - you need login and birthday for signature generation!
   - **IMPORTANT**: Only SELECT, SHOW TABLES, SHOW CREATE TABLE, .tables, and .schema are allowed. PRAGMA is NOT supported!
   - **CRITICAL CITY MATCHING**: Match each city name from food4cities.json with:
     a) The destination CODE from the destinations table (e.g., if city is "Opalino" and destinations has code "OPA", use "OPA")
     b) The user responsible for that city (use that user's ID as creatorID, and login+birthday+destination for signature generation)
3. Follow the WORKFLOW PROCESS systematically: understand data → discover schemas → match cities to destination codes → match users to cities → generate signatures (using login, birthday, destination CODE - NO "id" or "name" fields!) → create orders (using correct creatorID and destination CODE!) → add items → verify with 'done' command.

**IMPORTANT ABOUT VALIDATION**: After sending 'done', if the server returns validation errors, DO NOT give up! Carefully read the error message, identify what's wrong, fix the specific issues (missing items, wrong quantities, incorrect user assignments, etc.), and send 'done' again. This is an iterative process - keep adapting based on server feedback until validation succeeds."""

system_message = {"role": "system", "content": system_prompt}
messages.append(system_message)
initial_message = {"role": "user", "content": first_message}
messages.append(initial_message)

tools = [
    {
        "type": "function",
        "function": {
            "name": "send_message",
            "description": (
                "Send commands to the foodwarehouse API. Use this for: orders (get/create/append/delete ONLY - NO OTHER ACTIONS!), signatureGenerator, reset, done. "
                "Run 'help' first to understand available operations. All requests are sent to /verify endpoint. "
                "CRITICAL: Before creating orders, query the database schema using '.schema table_name' or 'SHOW CREATE TABLE table_name' to discover correct field names. "
                "The tool accepts dynamic parameters based on what you discover from the schema."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "tool": {
                        "type": "string",
                        "description": "The tool/service to use. Options: 'orders' (manage orders), 'signatureGenerator' (generate SHA1 signatures), 'database' (query database), 'reset' (clear orders), 'done' (final verification). Use 'help' as action to discover all tools."
                    },
                    "action": {
                        "type": "string",
                        "description": "The action to perform with the tool. For orders tool: 'get' (list orders), 'create' (new order), 'append' (add items to existing order), 'delete' (remove order). For signatureGenerator: 'generate' (generate signature). DO NOT use other actions - they are not supported! For other tools, see API documentation via 'help' command."
                    },
                    "title": {
                        "type": "string",
                        "description": "Required for orders.create - The order title (e.g., 'Delivery for Toruń')"
                    },
                    "creatorID": {
                        "type": "integer",
                        "description": "Required for orders.create - The user ID from database who creates the order"
                    },
                    "destination": {
                        "type": "string",
                        "description": "Required for orders.create AND signatureGenerator - The destination code from the destinations table (e.g., 'OPA', 'TOR'). CRITICAL: First query 'select * from destinations' to get valid codes. Do NOT use city names - use the CODE field! For signatureGenerator: used with login+birthday to generate signature. For orders.create: the destination for the order."
                    },
                    "signature": {
                        "type": "string",
                        "description": "Required for orders.create - SHA1 signature generated from user data"
                    },
                    "id": {
                        "type": "string",
                        "description": "Required for orders.append - The order ID to add items to"
                    },
                    "items": {
                        "type": "object",
                        "description": "Required for orders.append (batch mode) - Object with item names as keys and quantities as values, e.g., {'bread': 45, 'water': 120}"
                    },
                    "name": {
                        "type": "string",
                        "description": "Optional for orders.append (single item mode) - Item name when adding one item at a time"
                    },
                    "login": {
                        "type": "string",
                        "description": "Required for signatureGenerator - User's login from database (from users table)"
                    },
                    "birthday": {
                        "type": "string",
                        "description": "Required for signatureGenerator - User's birthday from database (format: YYYY-MM-DD, from users table)"
                    }
                },
                "required": [],
                "additionalProperties": True
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file_from_website",
            "description": "Reads city demands from the provided URL in JSON object format. This contains all the source data you need to understand the requirements of each city.",
            "parameters": {
            }
        }
    },
        {
        "type": "function",
        "function": {
            "name": "read_file_after_many_fails",
            "description": "Reads the latest saved response log file and returns its full contents to you so you can analyze previous API responses and adjust your strategy.",
            "parameters": {
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_database",
            "description": "Query the SQLite database to retrieve user data, table schemas, or other information needed for order processing. Use 'show tables' to list all tables. Use '.schema table_name' or 'SHOW CREATE TABLE table_name' to get the schema of a specific table. Execute SELECT queries to retrieve data. IMPORTANT: PRAGMA is NOT supported!",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The SQL query to execute. Examples: 'show tables', '.schema destinations', '.schema users', 'SHOW CREATE TABLE destinations', 'select * from users' (RECOMMENDED - gets all user fields including login and birthday needed for signatures), 'select id, login, birthday from users where city = \"Toruń\"'. PRAGMA commands are NOT allowed!"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "user_help",
            "description": "Ask the user for help if you are unsure about the next steps. This can provide you with additional information or guidance to make informed decisions.",
            "parameters": {
            }
        }
    }
]

client = OpenAI(api_key=my_api_key)
# part_debug_path = "Zadanie_20/response_logs" # DEBUG
part_debug_path = "response_logs" # NORMAL RUN
response_log = []
Path(part_debug_path).mkdir(parents=True, exist_ok=True)
RESPONSE_LOG_FILE = f"response_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

########################################

def send_message(arguments):
    try:
        msg = json.loads(arguments)
    except json.JSONDecodeError as e:
        return json.dumps({"code": -1, "message": f"Malformed JSON: {e}"})
    answer = msg.get("answer", {k: v for k, v in msg.items() if k != "apikey"})
    answer.pop("apikey", None)
    request_payload = {
        "apikey": api_key_ai_devs_4_api,
        "task": "foodwarehouse",
        "answer": answer
    }
    print(f"\n🔍 DEBUG - Sending to API:")
    print(json.dumps(request_payload, indent=2, ensure_ascii=False))
    
    try:
        time.sleep(API_DELAY)  # Rate limiting delay
        response = requests.post(
            "https://hub.ag3nts.org/verify",
            json=request_payload,
            timeout=30
        )
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"❌ Request failed: {e}")
        print(f"Response status: {response.status_code if 'response' in locals() else 'N/A'}")
        print(f"Response body: {response.text if 'response' in locals() else 'N/A'}")
        return json.dumps({"code": -1, "message": f"API request failed: {e}"})


def read_file_after_many_fails():
    log_dir = Path(part_debug_path)
    log_files = sorted(f for f in log_dir.glob("response_log_*.json") if f.name != RESPONSE_LOG_FILE)
    if not log_files:
        return "No log files found."
    latest = log_files[-1]
    raw = latest.read_text(encoding="utf-8")
    entries = []
    decoder = json.JSONDecoder()
    pos = 0
    while pos < len(raw):
        raw_slice = raw[pos:].lstrip()
        if not raw_slice:
            break
        pos += len(raw[pos:]) - len(raw_slice)
        try:
            obj, offset = decoder.raw_decode(raw_slice)
            entries.append(obj)
            pos += offset
        except json.JSONDecodeError:
            break
    conclusions = []
    for i, entry in enumerate(entries, 1):
        resp = entry.get("response", {})
        if isinstance(resp, dict):
            code = resp.get("code")
            msg = resp.get("message") or resp.get("msg") or resp.get("data") or ""
            conclusions.append(f"[{i}] code={code} → {str(msg)[:2000]}")
        elif isinstance(resp, str) and resp.strip():
            conclusions.append(f"[{i}] {resp.strip()[:2000]}")
    
    return f"Log: {latest.name} ({len(entries)} entries)\n" + "\n".join(conclusions)

def read_file_from_website():
    try:
        response = requests.get("https://hub.ag3nts.org/dane/food4cities.json", timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        return {"error": f"Failed to fetch city demands: {e}"}

def query_database(query):
    """Query the SQLite database via API"""
    request_payload = {
        "apikey": api_key_ai_devs_4_api,
        "task": "foodwarehouse",
        "answer": {"tool": "database", "query": query}
    }
    
    # Debug: Print what we're sending
    print(f"\n🔍 DEBUG - Database query:")
    print(json.dumps(request_payload, indent=2, ensure_ascii=False))
    
    try:
        time.sleep(API_DELAY)  # Rate limiting delay
        response = requests.post(
            "https://hub.ag3nts.org/verify",
            json=request_payload,
            timeout=30
        )
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"❌ Database request failed: {e}")
        print(f"Response status: {response.status_code if 'response' in locals() else 'N/A'}")
        print(f"Response body: {response.text if 'response' in locals() else 'N/A'}")
        return json.dumps({"code": -1, "message": f"Database query failed: {e}"})

def user_help():
    """Get user input for debugging"""
    your_message = input("Your (user) message: ")
    messages.append({"role": "user", "content": your_message})

def log_to_file(data):
    """Append data to log file"""
    with open(f"{part_debug_path}/{RESPONSE_LOG_FILE}", 'a', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write('\n')

def handle_tool_call(tool_called):
    """Handle a single tool call and return response info"""
    tool_name = tool_called.function.name
    if tool_name == "send_message":
        api_response = send_message(tool_called.function.arguments)
        print(f"\nResponse from API: {api_response}")
        messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": api_response})
        try:
            api_response_data = json.loads(api_response)
            if api_response_data.get('code') == -920:
                return "Next command HAVE TO SEND 'reset' by the tool send_message", api_response
            elif api_response_data.get('code') == -9999:
                print(f"⚠️ RATE LIMITED! Sleeping for {RATE_LIMIT_SLEEP} seconds...")
                time.sleep(RATE_LIMIT_SLEEP)
                return f"⚠️ Rate limit reached (error -9999). Paused for {RATE_LIMIT_SLEEP} seconds. You should now retry the last command that failed. The message was: {api_response_data.get('message', 'Too many requests')}", api_response
            return f"The API responded: {api_response}. Please analyze and adjust your instructions, then make a decision on the next command to send to the API.", api_response
        except json.JSONDecodeError:
            return api_response, api_response
    elif tool_name == "read_file_after_many_fails":
        summary = read_file_after_many_fails()
        messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": json.dumps(summary)})
        return "File contents returned above. Analyze them and decide your next step.", "read_file_after_many_fails executed"
    elif tool_name == "read_file_from_website":
        data = read_file_from_website()
        print("\nCity demands read from website")
        messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": json.dumps(data)})
        return "City demands data returned above. Analyze the requirements for each city and plan the order creation.", "read_file_from_website executed"
    elif tool_name == "query_database":
        args = json.loads(tool_called.function.arguments)
        db_query = args.get("query", "")
        print(f"\nQuerying database: {db_query}")
        db_response = query_database(db_query)
        print(f"Database response: {db_response}")
        messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": db_response})
        return "Database query result returned above. Use this data to proceed with order processing.", "query_database executed"
    elif tool_name == "user_help":
        messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": "Asking user for help."})
        user_help()
        return None, "user_help executed"
    else:
        messages.append({"role": "tool", "tool_call_id": tool_called.id, "content": f"Unknown tool: {tool_name}"})
        return None, f"Unknown tool: {tool_name}"

def trim_messages(messages_list, keep_ratio=0.4):
    """
    Trim messages to keep approximately keep_ratio of the content when hitting rate limits.
    
    CRITICAL: The system message (index 0) is NEVER removed under any circumstances.
    """
    if len(messages_list) <= 3:  # Don't trim if very few messages
        return messages_list
    
    print(f"\n⚠️ TRIMMING MESSAGES: Reducing from {len(messages_list)} messages to ~{int(len(messages_list) * keep_ratio)}")
    
    # CRITICAL: ALWAYS preserve the system message (index 0) - this contains all instructions
    # NEVER EVER cut off the system message!
    system_msg = messages_list[0] if messages_list and messages_list[0].get("role") == "system" else None
    if not system_msg:
        print("⚠️ WARNING: No system message found at index 0!")
        system_msg = None
    
    # Also keep the initial user message (index 1) if it exists
    initial_msg = messages_list[1] if len(messages_list) > 1 else None
    
    # Keep the most recent messages (last 40% of messages)
    # Calculate from index 2 onwards (after system and initial messages)
    recent_count = max(3, int((len(messages_list) - 2) * keep_ratio))
    recent_messages = messages_list[-(recent_count):]
    
    # Build trimmed list - SYSTEM MESSAGE MUST BE FIRST
    trimmed = []
    
    # Step 1: ALWAYS add system message first (MANDATORY!)
    if system_msg:
        trimmed.append(system_msg)
    else:
        raise ValueError("CRITICAL ERROR: System message not found! Cannot proceed without instructions.")
    
    # Step 2: Add initial user message
    if initial_msg:
        trimmed.append(initial_msg)
    
    # Step 3: Add summary of what was removed
    removed_count = len(messages_list) - len(trimmed) - len(recent_messages)
    if removed_count > 0:
        trimmed.append({
            "role": "user",
            "content": f"[Context trimmed: {removed_count} messages removed due to rate limit. Continuing with recent context...]"
        })
    
    # Step 4: Add recent messages
    trimmed.extend(recent_messages)
    
    # SAFETY CHECK: Verify system message is preserved
    if not trimmed or trimmed[0].get("role") != "system":
        raise ValueError("CRITICAL ERROR: System message was not preserved during trimming!")
    
    print(f"✓ Trimmed to {len(trimmed)} messages. Removed {len(messages_list) - len(trimmed)} messages.")
    print(f"✓ VERIFIED: System message preserved (role={trimmed[0].get('role')})")
    return trimmed

########################################
# Main Loop
########################################

cnt = 0
while True:
    print(f"\n--- Iteration {cnt+1} ---")
    try:
        response_gpt = client.chat.completions.create(
            model=model_name_gpt,
            max_completion_tokens=3000,
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )
    except Exception as e:
        error_str = str(e)
        print(f"\n❌ Error calling OpenAI API: {e}")
        
        # Check if it's a 429 rate limit error
        if "429" in error_str or "rate_limit" in error_str.lower():
            print("\n⚠️ Rate limit hit! Trimming message history by 60%...")
            messages = trim_messages(messages, keep_ratio=0.4)
            print("⏳ Waiting 2 seconds before retry...")
            time.sleep(2)
            continue  # Retry with trimmed messages
        else:
            # For other errors, break
            print("❌ Non-rate-limit error, stopping.")
            break
            
    response = response_gpt.choices[0].message
    print("\nGPT response:", response.content)
    
    if response.tool_calls:
        messages.append({
            "role": "assistant",
            "content": response.content,
            "tool_calls": [{"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}} for tc in response.tool_calls]
        })
        pending_user_messages = []
        log_responses = []
        for tool_called in response.tool_calls:
            user_msg, log_response = handle_tool_call(tool_called)
            if user_msg:
                pending_user_messages.append({"role": "user", "content": user_msg})
            log_responses.append((tool_called.function.name, log_response))
        messages.extend(pending_user_messages)
        for tool_name, log_response in log_responses:
            log_to_file({"tool": tool_name, "response": log_response})
    elif response.content:
        messages.append({"role": "assistant", "content": response.content})
        log_to_file({"type": "assistant_message", "content": response.content})
    last_content = str(messages[-1].get("content", "")) if messages else ""
    if "{FLG:" in last_content or "{FLG|" in last_content:
        print(f"\n*** FLAG RECEIVED: {last_content} ***")
        break
    if cnt > 200:
        break
    cnt += 1

end_time = time.time()
print(f"\nTotal execution time: {end_time - start_time:.2f} seconds")
print("END SCRIPT")