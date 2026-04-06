import sys
import time
from pathlib import Path
start_time = time.time()
sys.path.append(str(Path(__file__).parent.parent))
import json
import re
import requests
import base64
from openai import OpenAI
from api_key_openai import my_api_key, api_key_ai_devs_4_api

# Model configuration
model_name_gpt = "gpt-4o-mini"  # Using mini for cost efficiency, can upgrade if needed

client = OpenAI(api_key=my_api_key)

# API endpoint
VERIFY_URL = "https://hub.ag3nts.org/verify"

# Store collected information about Syjon
syjon_data = {
    "cityName": None,
    "cityArea": None,
    "warehousesCount": None,
    "phoneNumber": None
}

# Store all received materials for analysis
collected_materials = {
    "transcriptions": [],
    "decoded_files": [],
    "metadata": []
}


def send_command(action, extra_data=None):
    """Send command to radiomonitoring API"""
    payload = {
        "apikey": api_key_ai_devs_4_api,
        "task": "radiomonitoring",
        "answer": {
            "action": action
        }
    }
    
    # Add extra data if provided (for transmit action)
    if extra_data:
        payload["answer"].update(extra_data)
    
    print(f"\n{'='*60}")
    print(f"Sending command: {action}")
    if extra_data:
        print(f"Extra data: {json.dumps(extra_data, indent=2)}")
    
    response = requests.post(VERIFY_URL, json=payload)
    result = response.json()
    
    print(f"Response code: {result.get('code')}")
    print(f"Response message: {result.get('message')}")
    print(f"{'='*60}\n")
    
    return result


def is_noise(text):
    """Check if text is just noise/static without useful information"""
    if not text or len(text.strip()) < 10:
        return True
    
    # Common noise patterns
    noise_patterns = [
        r'^[^a-zA-Z0-9]*$',  # Only special characters
        r'^(\w+\s*){1,3}$',  # Very short (1-3 words)
    ]
    
    for pattern in noise_patterns:
        if re.match(pattern, text.strip()):
            return True
    
    # Check if text mentions Syjon or relevant keywords
    relevant_keywords = ['syjon', 'miasto', 'city', 'obszar', 'area', 'magazyn', 'warehouse', 
                         'telefon', 'phone', 'kontakt', 'contact', 'powierzchnia']
    text_lower = text.lower()
    
    # If it contains relevant keywords, it's not noise
    if any(keyword in text_lower for keyword in relevant_keywords):
        return False
    
    return False  # By default, keep for analysis


def decode_base64_file(attachment, meta):
    """Decode base64 attachment and return decoded content"""
    try:
        decoded = base64.b64decode(attachment)
        
        # Check if it's JSON
        if 'json' in meta.lower():
            try:
                return json.loads(decoded.decode('utf-8'))
            except:
                return decoded.decode('utf-8', errors='ignore')
        
        # Try to decode as text
        try:
            return decoded.decode('utf-8')
        except:
            # Binary data - return info about it
            return f"[Binary data, {len(decoded)} bytes, type: {meta}]"
    except Exception as e:
        print(f"Error decoding file: {e}")
        return None


def analyze_material_with_llm(material, material_type="text"):
    """Use LLM to extract Syjon information from material"""
    
    prompt = f"""Analyze this radio intercept material and extract information about a city called "Syjon".

We need to find:
1. cityName - the REAL name of the city referred to as "Syjon"
2. cityArea - the area of the city in square kilometers (as a number, we'll round it later)
3. warehousesCount - the number of warehouses in Syjon (as integer)
4. phoneNumber - contact phone number for Syjon (as string, digits only)

Material type: {material_type}
Material content:
{material}

Extract ONLY the information you find. If you don't find specific information, respond with null for that field.
Respond in JSON format:
{{
  "cityName": "name or null",
  "cityArea": number or null,
  "warehousesCount": number or null,
  "phoneNumber": "number or null"
}}
"""
    
    try:
        response = client.chat.completions.create(
            model=model_name_gpt,
            messages=[
                {"role": "system", "content": "You are an intelligence analyst extracting specific information from intercepted communications. Be precise and only extract explicitly stated information."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.3
        )
        
        result = json.loads(response.choices[0].message.content)
        print(f"LLM Analysis result: {json.dumps(result, indent=2)}")
        return result
    except Exception as e:
        print(f"Error analyzing with LLM: {e}")
        return None


def update_syjon_data(new_data):
    """Update syjon_data with new information"""
    global syjon_data
    
    if not new_data:
        return
    
    for key in syjon_data.keys():
        if key in new_data and new_data[key] is not None:
            if syjon_data[key] is None:
                syjon_data[key] = new_data[key]
                print(f"✓ Found {key}: {new_data[key]}")


def is_data_complete():
    """Check if we have all required information"""
    return all(value is not None for value in syjon_data.values())


def listen_and_collect():
    """Listen to radio signals and collect materials"""
    listen_count = 0
    max_listens = 100  # Safety limit
    
    while listen_count < max_listens:
        listen_count += 1
        print(f"\n--- Listen attempt #{listen_count} ---")
        
        result = send_command("listen")
        
        # Check if we're done listening
        if result.get('code') != 100:
            print(f"Listening finished or error: {result.get('message')}")
            break
        
        # Process transcription (text)
        if 'transcription' in result:
            transcription = result['transcription']
            print(f"Received transcription: {transcription[:100]}...")
            
            # Skip if it's noise
            if is_noise(transcription):
                print("⊗ Detected as noise, skipping...")
                continue
            
            # Store for later analysis
            collected_materials['transcriptions'].append(transcription)
            
            # Analyze with LLM
            analysis = analyze_material_with_llm(transcription, "transcription")
            update_syjon_data(analysis)
        
        # Process attachment (binary file)
        elif 'attachment' in result:
            meta = result.get('meta', 'unknown')
            filesize = result.get('filesize', 0)
            attachment = result['attachment']
            
            print(f"Received file: type={meta}, size={filesize} bytes, base64_length={len(attachment)}")
            
            # Decision: should we decode and analyze?
            # Skip very large files to save costs
            if filesize > 100000:  # 100KB limit
                print("⊗ File too large, skipping to save costs...")
                continue
            
            # Decode the file
            decoded = decode_base64_file(attachment, meta)
            
            if decoded:
                print(f"Decoded content preview: {str(decoded)[:200]}...")
                collected_materials['decoded_files'].append({
                    'meta': meta,
                    'content': decoded
                })
                
                # Analyze with LLM if it's text-based
                if isinstance(decoded, (str, dict)):
                    analysis = analyze_material_with_llm(
                        json.dumps(decoded) if isinstance(decoded, dict) else decoded,
                        f"file ({meta})"
                    )
                    update_syjon_data(analysis)
        
        # Check if we have all data
        if is_data_complete():
            print("\n✓✓✓ All required information collected! ✓✓✓")
            break
        
        # Small delay to avoid overwhelming the API
        time.sleep(0.5)
    
    print(f"\nTotal listens: {listen_count}")
    print(f"Collected transcriptions: {len(collected_materials['transcriptions'])}")
    print(f"Collected files: {len(collected_materials['decoded_files'])}")


def format_area(area_value):
    """Format area to exactly 2 decimal places with proper rounding"""
    if area_value is None:
        return None
    
    # Ensure it's a float and round to 2 decimal places
    rounded = round(float(area_value), 2)
    
    # Format to string with exactly 2 decimal places
    return f"{rounded:.2f}"


def transmit_report():
    """Send final report with all collected information"""
    
    # Format the area correctly
    formatted_area = format_area(syjon_data['cityArea'])
    
    report_data = {
        "cityName": syjon_data['cityName'],
        "cityArea": formatted_area,
        "warehousesCount": int(syjon_data['warehousesCount']) if syjon_data['warehousesCount'] else None,
        "phoneNumber": str(syjon_data['phoneNumber'])
    }
    
    print("\n" + "="*60)
    print("FINAL REPORT TO TRANSMIT:")
    print(json.dumps(report_data, indent=2))
    print("="*60 + "\n")
    
    # Check if we have all data
    if not all(v is not None for v in report_data.values()):
        print("⚠ WARNING: Some data is missing!")
        print("Missing fields:", [k for k, v in report_data.items() if v is None])
        
        # Optionally analyze all materials again
        print("\nAttempting deeper analysis of all collected materials...")
        analyze_all_materials()
    
    # Send the report
    result = send_command("transmit", report_data)
    return result


def analyze_all_materials():
    """Perform deeper analysis on all collected materials"""
    print("\n--- Analyzing all collected materials together ---")
    
    # Combine all materials
    all_text = "\n\n".join(collected_materials['transcriptions'])
    
    for file_data in collected_materials['decoded_files']:
        content = file_data['content']
        if isinstance(content, dict):
            all_text += "\n\n" + json.dumps(content)
        elif isinstance(content, str):
            all_text += "\n\n" + content
    
    # Analyze combined materials
    if all_text:
        analysis = analyze_material_with_llm(all_text, "combined materials")
        update_syjon_data(analysis)


def main():
    """Main execution flow"""
    print("="*60)
    print("RADIO MONITORING TASK - SYJON CITY INTELLIGENCE")
    print("="*60)
    
    # Step 1: Start session
    print("\nStep 1: Starting monitoring session...")
    start_result = send_command("start")
    
    if start_result.get('code') != 0:
        print(f"Error starting session: {start_result}")
        return
    
    # Step 2: Listen and collect materials
    print("\nStep 2: Listening to radio signals and collecting materials...")
    listen_and_collect()
    
    # Step 3: Display collected information
    print("\n" + "="*60)
    print("COLLECTED INFORMATION ABOUT SYJON:")
    print(json.dumps(syjon_data, indent=2))
    print("="*60)
    
    # Step 4: Transmit report
    print("\nStep 3: Transmitting final report...")
    final_result = transmit_report()
    
    print("\n" + "="*60)
    print("FINAL RESULT:")
    print(json.dumps(final_result, indent=2))
    print("="*60)
    
    # Execution time
    elapsed_time = time.time() - start_time
    print(f"\nTotal execution time: {elapsed_time:.2f} seconds")


if __name__ == "__main__":
    main()
