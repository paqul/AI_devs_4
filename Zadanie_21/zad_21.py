import sys
import time
from pathlib import Path
start_time = time.time()
sys.path.append(str(Path(__file__).parent.parent))
import json
import re
import requests
import base64
import datetime
import csv
import xml.etree.ElementTree as ET
from openai import OpenAI
from api_key_openai import my_api_key, api_key_ai_devs_4_api
from api_key_openai import gemini_api_key
import google.generativeai as genai
from PIL import Image
import io

# Model configuration
model_name_gpt = "gpt-5.2"  # Using mini for cost efficiency, can upgrade if needed
model_gemini_name = "gemini-2.0-flash-exp"  # Gemini for image analysis

client = OpenAI(api_key=my_api_key)
genai.configure(api_key=gemini_api_key)
gemini_model = genai.GenerativeModel(model_gemini_name)

# API endpoint
VERIFY_URL = "https://hub.ag3nts.org/verify"

# Log file path
LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)
MATERIALS_LOG_FILE = LOG_DIR / f"collected_materials_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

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


def parse_csv_data(csv_text):
    """Parse CSV text and convert to structured format"""
    try:
        # Try to parse CSV
        csv_reader = csv.DictReader(io.StringIO(csv_text))
        rows = list(csv_reader)
        
        if rows:
            print(f"✓ Parsed CSV: {len(rows)} rows, columns: {list(rows[0].keys())}")
            return {
                "format": "CSV",
                "rows": rows,
                "row_count": len(rows),
                "columns": list(rows[0].keys()) if rows else []
            }
    except Exception as e:
        print(f"CSV parsing error: {e}")
    
    return None


def parse_xml_data(xml_text):
    """Parse XML text and convert to structured format"""
    try:
        root = ET.fromstring(xml_text)
        
        def xml_to_dict(element):
            """Recursively convert XML element to dictionary"""
            result = {}
            
            # Add attributes
            if element.attrib:
                result['@attributes'] = element.attrib
            
            # Add text content
            if element.text and element.text.strip():
                result['#text'] = element.text.strip()
            
            # Add children
            for child in element:
                child_data = xml_to_dict(child)
                if child.tag in result:
                    # Multiple children with same tag - make it a list
                    if not isinstance(result[child.tag], list):
                        result[child.tag] = [result[child.tag]]
                    result[child.tag].append(child_data)
                else:
                    result[child.tag] = child_data
            
            return result
        
        parsed_data = {
            "format": "XML",
            "root_tag": root.tag,
            "data": xml_to_dict(root)
        }
        
        print(f"✓ Parsed XML: root tag = {root.tag}")
        return parsed_data
    except Exception as e:
        print(f"XML parsing error: {e}")
    
    return None


def parse_json_data(json_text):
    """Parse JSON text"""
    try:
        data = json.loads(json_text)
        print(f"✓ Parsed JSON: {type(data).__name__}")
        return {
            "format": "JSON",
            "data": data
        }
    except Exception as e:
        print(f"JSON parsing error: {e}")
    
    return None


def decode_base64_file(attachment, meta):
    """Decode base64 attachment and return decoded content with proper parsing"""
    try:
        decoded_bytes = base64.b64decode(attachment)
        
        # Try to decode as text
        try:
            decoded_text = decoded_bytes.decode('utf-8')
            
            # Attempt to identify and parse structured formats
            parsed_data = None
            
            # Try JSON first
            if 'json' in meta.lower() or decoded_text.strip().startswith('{') or decoded_text.strip().startswith('['):
                parsed_data = parse_json_data(decoded_text)
                if parsed_data:
                    return parsed_data, decoded_bytes
            
            # Try XML
            if not parsed_data and ('xml' in meta.lower() or decoded_text.strip().startswith('<')):
                parsed_data = parse_xml_data(decoded_text)
                if parsed_data:
                    return parsed_data, decoded_bytes
            
            # Try CSV
            if not parsed_data and ('csv' in meta.lower() or ',' in decoded_text[:200]):
                parsed_data = parse_csv_data(decoded_text)
                if parsed_data:
                    return parsed_data, decoded_bytes
            
            # If no structured format detected, return as plain text
            return decoded_text, decoded_bytes
            
        except UnicodeDecodeError:
            # Binary data - return info about it
            return f"[Binary data, {len(decoded_bytes)} bytes, type: {meta}]", decoded_bytes
    except Exception as e:
        print(f"Error decoding file: {e}")
        return None, None


def is_image(meta, decoded_bytes):
    """Check if the decoded data is an image"""
    # Check by MIME type
    image_types = ['image/', 'png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp']
    if any(img_type in meta.lower() for img_type in image_types):
        return True
    
    # Check by magic bytes (file signature)
    if decoded_bytes:
        # PNG: 89 50 4E 47
        if decoded_bytes[:4] == b'\x89PNG':
            return True
        # JPEG: FF D8 FF
        if decoded_bytes[:3] == b'\xFF\xD8\xFF':
            return True
        # GIF: 47 49 46 38
        if decoded_bytes[:4] in [b'GIF8', b'GIF9']:
            return True
        # WebP: 52 49 46 46 ... 57 45 42 50
        if decoded_bytes[:4] == b'RIFF' and decoded_bytes[8:12] == b'WEBP':
            return True
    
    return False


def is_audio(meta, decoded_bytes):
    """Check if the decoded data is an audio file"""
    # Check by MIME type
    audio_types = ['audio/', 'mpeg', 'mp3', 'wav', 'ogg', 'flac', 'm4a', 'aac']
    if any(audio_type in meta.lower() for audio_type in audio_types):
        return True
    
    # Check by magic bytes (file signature)
    if decoded_bytes:
        # MP3: FF FB or FF F3 or FF F2 or ID3
        if decoded_bytes[:3] == b'ID3' or decoded_bytes[:2] in [b'\xFF\xFB', b'\xFF\xF3', b'\xFF\xF2']:
            return True
        # WAV: 52 49 46 46 ... 57 41 56 45
        if decoded_bytes[:4] == b'RIFF' and decoded_bytes[8:12] == b'WAVE':
            return True
        # OGG: 4F 67 67 53
        if decoded_bytes[:4] == b'OggS':
            return True
        # FLAC: 66 4C 61 43
        if decoded_bytes[:4] == b'fLaC':
            return True
    
    return False


def save_audio_to_file(decoded_bytes, meta, index):
    """Save audio bytes to a file"""
    try:
        # Determine extension from meta
        extension = 'mp3'
        if 'mpeg' in meta.lower() or 'mp3' in meta.lower():
            extension = 'mp3'
        elif 'wav' in meta.lower():
            extension = 'wav'
        elif 'ogg' in meta.lower():
            extension = 'ogg'
        elif 'flac' in meta.lower():
            extension = 'flac'
        elif 'm4a' in meta.lower():
            extension = 'm4a'
        
        # Create audio directory
        audio_dir = LOG_DIR / "audio"
        audio_dir.mkdir(exist_ok=True)
        
        # Save file
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        audio_path = audio_dir / f"audio_{timestamp}_{index}.{extension}"
        
        with open(audio_path, 'wb') as f:
            f.write(decoded_bytes)
        
        print(f"✓ Saved audio to: {audio_path}")
        return audio_path
    except Exception as e:
        print(f"✗ Error saving audio: {e}")
        return None


def transcribe_audio_with_whisper(audio_path):
    """Use OpenAI Whisper to transcribe audio file"""
    try:
        print("🎙️ Transcribing audio with Whisper...")
        
        with open(audio_path, 'rb') as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="text"
            )
        
        print(f"Whisper transcription: {transcript[:200]}...")
        return transcript
    except Exception as e:
        print(f"✗ Error transcribing audio: {e}")
        return None


def save_image_to_file(decoded_bytes, meta, index):
    """Save image bytes to a file"""
    try:
        # Determine extension from meta
        extension = 'png'
        if 'jpeg' in meta.lower() or 'jpg' in meta.lower():
            extension = 'jpg'
        elif 'png' in meta.lower():
            extension = 'png'
        elif 'gif' in meta.lower():
            extension = 'gif'
        elif 'webp' in meta.lower():
            extension = 'webp'
        
        # Create images directory
        images_dir = LOG_DIR / "images"
        images_dir.mkdir(exist_ok=True)
        
        # Save file
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        image_path = images_dir / f"image_{timestamp}_{index}.{extension}"
        
        with open(image_path, 'wb') as f:
            f.write(decoded_bytes)
        
        print(f"✓ Saved image to: {image_path}")
        return image_path
    except Exception as e:
        print(f"✗ Error saving image: {e}")
        return None


def save_structured_data_to_file(data, meta, index):
    """Save structured data (CSV, JSON, XML) to a file"""
    try:
        # Create data directory
        data_dir = LOG_DIR / "data_files"
        data_dir.mkdir(exist_ok=True)
        
        # Determine extension and content
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if isinstance(data, dict) and 'format' in data:
            data_format = data['format']
            
            if data_format == 'CSV':
                extension = 'csv'
                # Reconstruct CSV from parsed data
                rows = data.get('rows', [])
                if rows:
                    import io
                    output = io.StringIO()
                    writer = csv.DictWriter(output, fieldnames=data['columns'])
                    writer.writeheader()
                    writer.writerows(rows)
                    content = output.getvalue()
                else:
                    content = json.dumps(data, indent=2)
                    extension = 'json'
            
            elif data_format == 'JSON':
                extension = 'json'
                content = json.dumps(data['data'], indent=2, ensure_ascii=False)
            
            elif data_format == 'XML':
                extension = 'xml'
                content = json.dumps(data, indent=2, ensure_ascii=False)  # Save parsed version
            
            else:
                extension = 'txt'
                content = json.dumps(data, indent=2, ensure_ascii=False)
        else:
            # Plain text or unknown format
            extension = 'txt'
            content = str(data)
        
        file_path = data_dir / f"data_{timestamp}_{index}.{extension}"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"✓ Saved structured data to: {file_path}")
        return file_path
    except Exception as e:
        print(f"✗ Error saving structured data: {e}")
        return None


def analyze_image_with_gemini(decoded_bytes, meta):
    """Use Gemini to analyze image and extract text/information about Syjon"""
    try:
        # Load image from bytes
        image = Image.open(io.BytesIO(decoded_bytes))
        
        prompt = """Analyze this image from a radio transmission intercept. 

We are looking for information about a city called "Syjon". Extract ANY text, numbers, or information visible in the image.

Please extract:
1. cityName - any city name mentioned (especially if related to "Syjon")
2. cityArea - any area/surface measurements (in km² or square kilometers)
3. warehousesCount - any mention of warehouse/magazyn counts
4. phoneNumber - any phone numbers or contact numbers
5. Any other text visible in the image

Respond in JSON format:
{
  "cityName": "name or null",
  "cityArea": number or null,
  "warehousesCount": number or null,
  "phoneNumber": "number or null",
  "extracted_text": "all visible text from image",
  "description": "brief description of what you see"
}

If you find ANY text or numbers in the image, include them. Be thorough."""
        
        print("🔍 Analyzing image with Gemini...")
        response = gemini_model.generate_content([prompt, image])
        
        # Parse response
        response_text = response.text
        print(f"Gemini raw response: {response_text[:300]}...")
        
        # Try to extract JSON from response
        # Sometimes Gemini wraps JSON in markdown code blocks
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Try to find JSON object directly
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
            else:
                json_str = response_text
        
        result = json.loads(json_str)
        print(f"Gemini analysis result: {json.dumps(result, indent=2, ensure_ascii=False)}")
        
        return result
    except Exception as e:
        print(f"✗ Error analyzing image with Gemini: {e}")
        # Return extracted text if JSON parsing failed but we got text
        try:
            return {
                "cityName": None,
                "cityArea": None,
                "warehousesCount": None,
                "phoneNumber": None,
                "extracted_text": response_text if 'response_text' in locals() else None,
                "description": "Error parsing response"
            }
        except:
            return None


def format_structured_data_for_analysis(data):
    """Convert structured data (CSV, JSON, XML) to readable text for LLM analysis"""
    if isinstance(data, dict):
        # Check if it's one of our parsed formats
        data_format = data.get('format')
        
        if data_format == 'CSV':
            # Format CSV data
            rows = data.get('rows', [])
            columns = data.get('columns', [])
            output = f"CSV Data ({len(rows)} rows):\n"
            output += f"Columns: {', '.join(columns)}\n\n"
            
            # Include all rows for analysis
            for i, row in enumerate(rows, 1):
                output += f"Row {i}: {json.dumps(row, ensure_ascii=False)}\n"
            
            return output
        
        elif data_format == 'XML':
            # Format XML data
            output = f"XML Data (root: {data.get('root_tag')}):\n\n"
            output += json.dumps(data.get('data', {}), indent=2, ensure_ascii=False)
            return output
        
        elif data_format == 'JSON':
            # Format JSON data
            output = "JSON Data:\n\n"
            output += json.dumps(data.get('data', {}), indent=2, ensure_ascii=False)
            return output
        
        else:
            # Regular dict
            return json.dumps(data, indent=2, ensure_ascii=False)
    
    elif isinstance(data, str):
        return data
    
    else:
        return str(data)


def analyze_material_with_llm(material, material_type="text"):
    """Use LLM to extract Syjon information from material"""
    
    # Format structured data for better analysis
    formatted_material = format_structured_data_for_analysis(material)
    
    prompt = f"""Analyze this radio intercept material and extract information about a city called "Syjon".

We need to find:
1. cityName - the REAL name of the city referred to as "Syjon"
2. cityArea - the area of the city in square kilometers (as a number, we'll round it later)
3. warehousesCount - the number of warehouses in Syjon (as integer)
4. phoneNumber - contact phone number for Syjon (as string, digits only)

Material type: {material_type}
Material content:
{formatted_material}

This may be structured data (CSV, JSON, XML) - carefully examine all fields and rows for the required information.
Look for any fields containing city names, areas, warehouse counts, or phone numbers.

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
                {"role": "system", "content": "You are an intelligence analyst extracting specific information from intercepted communications. Be precise and examine ALL data in structured formats (CSV rows, JSON fields, XML elements)."},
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


def update_syjon_data(new_data, force_update=False):
    """Update syjon_data with new information
    
    Args:
        new_data: Dictionary with new values
        force_update: If True, overwrite existing values even if not None
    """
    global syjon_data
    
    if not new_data:
        return
    
    for key in syjon_data.keys():
        if key in new_data:
            value = new_data[key]
            # Skip if value is None, 'null' string, or empty
            if value is not None and value != 'null' and value != '':
                # Force update overwrites existing values, otherwise only update if None
                if force_update or syjon_data[key] is None:
                    old_value = syjon_data[key]
                    syjon_data[key] = value
                    if old_value != value:
                        if force_update and old_value is not None:
                            print(f"✓ Updated {key}: {old_value} → {value}")
                        else:
                            print(f"✓ Found {key}: {value}")


def save_collected_materials():
    """Save all collected materials to a JSON file for later analysis"""
    try:
        save_data = {
            "timestamp": datetime.datetime.now().isoformat(),
            "syjon_data": syjon_data,
            "collected_materials": collected_materials,
            "statistics": {
                "transcriptions_count": len(collected_materials['transcriptions']),
                "decoded_files_count": len(collected_materials['decoded_files'])
            }
        }
        
        with open(MATERIALS_LOG_FILE, 'w', encoding='utf-8') as f:
            json.dump(save_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n✓ Saved all collected materials to: {MATERIALS_LOG_FILE}")
        return True
    except Exception as e:
        print(f"\n✗ Error saving materials: {e}")
        return False


def load_collected_materials(file_path=None):
    """Load previously collected materials from a JSON file"""
    global collected_materials, syjon_data
    
    try:
        # If no file specified, find the most recent one
        if file_path is None:
            log_files = sorted(LOG_DIR.glob("collected_materials_*.json"), reverse=True)
            if not log_files:
                print("No saved materials found.")
                return False
            file_path = log_files[0]
        
        print(f"\nLoading collected materials from: {file_path}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            save_data = json.load(f)
        
        # Restore collected materials
        collected_materials = save_data.get('collected_materials', collected_materials)
        
        # Optionally restore syjon_data (but don't overwrite if we have better data)
        saved_syjon = save_data.get('syjon_data', {})
        for key, value in saved_syjon.items():
            if key in syjon_data and syjon_data[key] is None and value is not None:
                syjon_data[key] = value
        
        stats = save_data.get('statistics', {})
        print(f"✓ Loaded materials: {stats.get('transcriptions_count', 0)} transcriptions, {stats.get('decoded_files_count', 0)} files")
        print(f"Timestamp: {save_data.get('timestamp', 'unknown')}")
        
        return True
    except Exception as e:
        print(f"✗ Error loading materials: {e}")
        return False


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
            print(f"Received transcription: {transcription}...")
            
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
            
            # Decode bytes first to check file type
            decoded_bytes = base64.b64decode(attachment)
            
            # Check file types
            is_image_file = is_image(meta, decoded_bytes)
            is_audio_file = is_audio(meta, decoded_bytes)
            
            # Decision: Large file handling
            if filesize > 500000:  # 500KB limit
                if is_image_file:
                    print(f"📷 Large IMAGE file detected ({filesize} bytes) - analyzing with Gemini anyway...")
                    # For large images, skip full decoding but analyze with Gemini
                    
                    # Save image to file
                    image_path = save_image_to_file(decoded_bytes, meta, listen_count)
                    
                    # Analyze image with Gemini
                    image_analysis = analyze_image_with_gemini(decoded_bytes, meta)
                    
                    if image_analysis:
                        # Store in collected materials
                        collected_materials['decoded_files'].append({
                            'meta': meta,
                            'type': 'image',
                            'image_path': str(image_path) if image_path else None,
                            'gemini_analysis': image_analysis,
                            'filesize': filesize
                        })
                        
                        # Update syjon_data with findings
                        update_syjon_data(image_analysis)
                        
                        # Also analyze extracted text with GPT if available
                        if image_analysis.get('extracted_text'):
                            print("Analyzing extracted text with GPT...")
                            text_analysis = analyze_material_with_llm(
                                image_analysis['extracted_text'],
                                "text from image"
                            )
                            update_syjon_data(text_analysis)
                    
                    # Continue to next transmission
                    continue
                
                elif is_audio_file:
                    print(f"🎙️ Large AUDIO file detected ({filesize} bytes) - transcribing with Whisper...")
                    
                    # Save audio to file
                    audio_path = save_audio_to_file(decoded_bytes, meta, listen_count)
                    
                    if audio_path:
                        # Transcribe audio with Whisper
                        transcription = transcribe_audio_with_whisper(audio_path)
                        
                        if transcription:
                            # Store in collected materials
                            collected_materials['decoded_files'].append({
                                'meta': meta,
                                'type': 'audio',
                                'audio_path': str(audio_path),
                                'transcription': transcription,
                                'filesize': filesize
                            })
                            
                            # Also add to transcriptions list for analysis
                            collected_materials['transcriptions'].append(transcription)
                            
                            # Analyze transcription with LLM
                            analysis = analyze_material_with_llm(transcription, "audio transcription")
                            update_syjon_data(analysis)
                    
                    # Continue to next transmission
                    continue
                
                else:
                    print(f"⊗ Large non-media file ({filesize} bytes), skipping to save costs...")
                    continue
            
            # For normal-sized files, decode and analyze as usual
            decoded_result = decode_base64_file(attachment, meta)
            
            # Handle tuple return (content, bytes) or single value
            if isinstance(decoded_result, tuple):
                decoded, _ = decoded_result  # We already have decoded_bytes
            else:
                decoded = decoded_result
            
            if decoded or decoded_bytes:
                # Check if it's an image
                if is_image_file:
                    print("📷 Detected IMAGE file!")
                    
                    # Save image to file
                    image_path = save_image_to_file(decoded_bytes, meta, listen_count)
                    
                    # Analyze image with Gemini
                    image_analysis = analyze_image_with_gemini(decoded_bytes, meta)
                    
                    if image_analysis:
                        # Store in collected materials
                        collected_materials['decoded_files'].append({
                            'meta': meta,
                            'type': 'image',
                            'image_path': str(image_path) if image_path else None,
                            'gemini_analysis': image_analysis
                        })
                        
                        # Update syjon_data with findings
                        update_syjon_data(image_analysis)
                        
                        # Also analyze extracted text with GPT if available
                        if image_analysis.get('extracted_text'):
                            print("Analyzing extracted text with GPT...")
                            text_analysis = analyze_material_with_llm(
                                image_analysis['extracted_text'],
                                "text from image"
                            )
                            update_syjon_data(text_analysis)
                
                elif is_audio_file:
                    print("🎙️ Detected AUDIO file!")
                    
                    # Save audio to file
                    audio_path = save_audio_to_file(decoded_bytes, meta, listen_count)
                    
                    if audio_path:
                        # Transcribe audio with Whisper
                        transcription = transcribe_audio_with_whisper(audio_path)
                        
                        if transcription:
                            # Store in collected materials
                            collected_materials['decoded_files'].append({
                                'meta': meta,
                                'type': 'audio',
                                'audio_path': str(audio_path),
                                'transcription': transcription
                            })
                            
                            # Also add to transcriptions list for analysis
                            collected_materials['transcriptions'].append(transcription)
                            
                            # Analyze transcription with LLM
                            analysis = analyze_material_with_llm(transcription, "audio transcription")
                            update_syjon_data(analysis)
                
                else:
                    # Non-image, non-audio file
                    data_path = None
                    
                    if isinstance(decoded, dict) and 'format' in decoded:
                        # Structured data (CSV, JSON, XML)
                        print(f"📊 Detected structured data: {decoded.get('format')}")
                        # Save structured data to file
                        data_path = save_structured_data_to_file(decoded, meta, listen_count)
                    else:
                        print(f"📄 Decoded content preview: {str(decoded)[:200]}...")
                    
                    collected_materials['decoded_files'].append({
                        'meta': meta,
                        'type': 'text/data',
                        'content': decoded,
                        'data_path': str(data_path) if data_path else None
                    })
                    
                    # Analyze with LLM - pass decoded directly (it handles formatting)
                    analysis = analyze_material_with_llm(
                        decoded,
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


def remove_polish_diacritics(text):
    """Remove Polish diacritical marks from text"""
    if not text:
        return text
    
    polish_chars = {
        'ą': 'a', 'ć': 'c', 'ę': 'e', 'ł': 'l', 'ń': 'n',
        'ó': 'o', 'ś': 's', 'ź': 'z', 'ż': 'z',
        'Ą': 'A', 'Ć': 'C', 'Ę': 'E', 'Ł': 'L', 'Ń': 'N',
        'Ó': 'O', 'Ś': 'S', 'Ź': 'Z', 'Ż': 'Z'
    }
    
    for pl_char, ascii_char in polish_chars.items():
        text = text.replace(pl_char, ascii_char)
    
    return text


def format_area(area_value):
    """Format area to exactly 2 decimal places with proper rounding"""
    if area_value is None or area_value == 'null' or area_value == '':
        return None
    
    try:
        # Ensure it's a float and round to 2 decimal places
        rounded = round(float(area_value), 2)
        
        # Format to string with exactly 2 decimal places
        return f"{rounded:.2f}"
    except (ValueError, TypeError):
        return None


def analyze_with_error_feedback(error_message, error_code):
    """Use LLM to find missing data based on error feedback"""
    
    # Combine all materials
    all_text = "\n\n=== TRANSCRIPTIONS ===\n\n".join(collected_materials['transcriptions'])
    
    for file_data in collected_materials['decoded_files']:
        file_type = file_data.get('type', 'unknown')
        
        if file_type == 'image':
            # Include Gemini analysis of image
            gemini_analysis = file_data.get('gemini_analysis', {})
            all_text += "\n\n=== IMAGE FILE (analyzed by Gemini) ===\n"
            all_text += f"Description: {gemini_analysis.get('description', 'N/A')}\n"
            all_text += f"Extracted Text: {gemini_analysis.get('extracted_text', 'N/A')}\n"
            all_text += f"Data from image: {json.dumps({k: v for k, v in gemini_analysis.items() if k in ['cityName', 'cityArea', 'warehousesCount', 'phoneNumber']}, indent=2)}\n"
        elif file_type == 'audio':
            # Include Whisper transcription of audio
            transcription = file_data.get('transcription', '')
            all_text += "\n\n=== AUDIO FILE (transcribed by Whisper) ===\n"
            all_text += f"Transcription: {transcription}\n"
        else:
            # Regular text/data file - use format_structured_data_for_analysis
            content = file_data.get('content')
            formatted_content = format_structured_data_for_analysis(content)
            all_text += "\n\n=== FILE ===\n\n" + formatted_content
    
    prompt = f"""You are analyzing intercepted radio communications about a city called "Syjon".

CURRENT DATA WE HAVE:
- cityName: {syjon_data['cityName']}
- cityArea: {syjon_data['cityArea']}
- warehousesCount: {syjon_data['warehousesCount']}
- phoneNumber: {syjon_data['phoneNumber']}

API ERROR RECEIVED:
Code: {error_code}
Message: {error_message}

REQUIREMENTS:
1. cityName - the REAL name of the city referred to as "Syjon" (NO Polish diacritics like ą,ć,ę,ł,ń,ó,ś,ź,ż)
2. cityArea - area in square kilometers as NUMBER (will be formatted as XX.XX with 2 decimals)
3. warehousesCount - number of warehouses as INTEGER
4. phoneNumber - phone number as STRING (digits only, no spaces or dashes)

ALL INTERCEPTED MATERIALS (including text extracted from images):
{all_text}

Search carefully through ALL the materials. Look for:
- Any mention of city names, especially alternative names for "Syjon"
- Numbers that could be area/surface measurements (km², square kilometers, powierzchnia)
- Warehouse counts (magazyn, warehouses, składy)
- Phone numbers or contact information (telefon, phone, kontakt)

Extract the information and respond in JSON format. Use actual values, NOT null:
{{
  "cityName": "actual city name without Polish diacritics",
  "cityArea": actual_number,
  "warehousesCount": actual_integer,
  "phoneNumber": "actual_phone_number"
}}"""
    
    try:
        print(f"\n--- Asking LLM to fix error: {error_message} ---")
        response = client.chat.completions.create(
            model=model_name_gpt,
            messages=[
                {"role": "system", "content": "You are an expert intelligence analyst. Extract ALL required information from the materials. Be thorough and look for indirect references."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.1
        )
        
        result = json.loads(response.choices[0].message.content)
        print(f"LLM found after error feedback: {json.dumps(result, indent=2)}")
        return result
    except Exception as e:
        print(f"Error in LLM analysis: {e}")
        return None


def ask_user_for_data(missing_fields):
    """Ask user to manually provide missing information"""
    print("\n" + "="*60)
    print("🆘 REQUESTING USER ASSISTANCE")
    print("="*60)
    print(f"The AI could not find the following information: {', '.join(missing_fields)}")
    print("\nPlease help by providing the missing data:")
    print("(Leave blank to skip a field)\n")
    
    user_data = {}
    
    for field in missing_fields:
        if field == 'cityName':
            value = input(f"Enter {field} (real name of city 'Syjon', no Polish diacritics): ").strip()
        elif field == 'cityArea':
            value = input(f"Enter {field} (area in square kilometers, e.g., 12.34): ").strip()
        elif field == 'warehousesCount':
            value = input(f"Enter {field} (number of warehouses as integer): ").strip()
        elif field == 'phoneNumber':
            value = input(f"Enter {field} (phone number, digits only): ").strip()
        else:
            value = input(f"Enter {field}: ").strip()
        
        if value:
            user_data[field] = value
    
    print("\n" + "="*60)
    return user_data


def transmit_report():
    """Send final report with all collected information, retry on errors"""
    
    max_retries = 6
    retry_count = 0
    asked_user = False  # Track if we already asked user
    
    while retry_count < max_retries:
        retry_count += 1
        print(f"\n{'='*60}")
        print(f"TRANSMISSION ATTEMPT #{retry_count}")
        print(f"{'='*60}")
        
        # Format the area correctly
        formatted_area = format_area(syjon_data['cityArea'])
        
        # Clean up warehousesCount
        warehouses = syjon_data['warehousesCount']
        if warehouses and warehouses != 'null' and warehouses != '':
            try:
                warehouses = int(warehouses)
            except (ValueError, TypeError):
                warehouses = None
        else:
            warehouses = None
        
        # Clean up phoneNumber
        phone = syjon_data['phoneNumber']
        if phone and phone != 'null' and phone != '':
            phone = str(phone).replace(' ', '').replace('-', '')  # Remove spaces and dashes
        else:
            phone = None
        
        # Clean up cityName and remove Polish diacritics
        city_name = syjon_data['cityName']
        if city_name == 'null' or city_name == '':
            city_name = None
        else:
            city_name = remove_polish_diacritics(city_name)
        
        report_data = {
            "cityName": city_name,
            "cityArea": formatted_area,
            "warehousesCount": warehouses,
            "phoneNumber": phone
        }
        
        print("\nREPORT TO TRANSMIT:")
        print(json.dumps(report_data, indent=2))
        
        # Check if we have all data
        missing_fields = [k for k, v in report_data.items() if v is None]
        if missing_fields:
            print(f"\n⚠ WARNING: Missing fields: {missing_fields}")
            
            # After 3 failed attempts, offer to load from saved file
            if retry_count >= 3 and not asked_user:
                print("\n⚠ Multiple failed attempts. Options:")
                print("1. Load previously saved materials and re-analyze")
                print("2. Manually provide the missing data")
                print("3. Continue with AI analysis")
                
                choice = input("\nEnter choice (1/2/3): ").strip()
                
                if choice == '1':
                    # Try to load from file
                    if load_collected_materials():
                        print("Re-analyzing loaded materials...")
                        new_data = analyze_with_error_feedback(
                            f"Missing required fields: {', '.join(missing_fields)}", 
                            -1
                        )
                        if new_data:
                            update_syjon_data(new_data)
                        continue
                    else:
                        print("Failed to load materials. Continuing...")
                
                elif choice == '2':
                    user_data = ask_user_for_data(missing_fields)
                    if user_data:
                        update_syjon_data(user_data, force_update=True)
                        asked_user = True
                        continue
            
            # After 2 failed attempts (original logic)
            elif retry_count >= 2 and not asked_user:
                print("\n⚠ AI has failed to find the data after multiple attempts.")
                user_data = ask_user_for_data(missing_fields)
                
                if user_data:
                    # Update syjon_data with user-provided information
                    update_syjon_data(user_data, force_update=True)
                    asked_user = True
                    # Immediately retry with user data
                    continue
                else:
                    print("No user data provided. Continuing with AI analysis...")
            
            print("Asking LLM to analyze all materials again with focus on missing data...")
            
            # Try to get missing data from LLM
            new_data = analyze_with_error_feedback(
                f"Missing required fields: {', '.join(missing_fields)}", 
                -1
            )
            if new_data:
                update_syjon_data(new_data, force_update=True)
            
            # Wait a bit before retry
            time.sleep(1)
            continue
        
        # All data present, try to send
        print("\n✓ All fields present, transmitting...")
        result = send_command("transmit", report_data)
        
        # Check result
        code = result.get('code')
        message = result.get('message', '')
        
        if code == 0 or code == 100:  # Success
            print("\n✓✓✓ REPORT ACCEPTED! ✓✓✓")
            return result
        
        # Error occurred - analyze and retry
        print(f"\n✗ Transmission failed with code {code}: {message}")
        
        # After 2 failed transmissions with errors, ask user
        if retry_count >= 2 and not asked_user:
            print("\n⚠ Multiple transmission errors. Do you want to manually correct the data?")
            response = input("Ask for help? (y/n): ").strip().lower()
            if response == 'y':
                # Ask which fields might be wrong
                print("\nWhich field(s) might be incorrect? Current values:")
                for k, v in report_data.items():
                    print(f"  {k}: {v}")
                
                fields_to_fix = input("\nEnter field names to fix (comma-separated, or 'all'): ").strip()
                
                if fields_to_fix.lower() == 'all':
                    fields_list = list(report_data.keys())
                else:
                    fields_list = [f.strip() for f in fields_to_fix.split(',') if f.strip()]
                
                if fields_list:
                    user_data = ask_user_for_data(fields_list)
                    if user_data:
                        update_syjon_data(user_data, force_update=True)
                        asked_user = True
                        continue
        
        print("Asking LLM to fix the issue...")
        
        # Ask LLM to fix based on error
        new_data = analyze_with_error_feedback(message, code)
        if new_data:
            update_syjon_data(new_data, force_update=True)
        
        # Wait before retry
        time.sleep(2)
    
    print(f"\n✗✗✗ Failed after {max_retries} attempts ✗✗✗")
    return None





def main():
    """Main execution flow"""
    print("="*60)
    print("RADIO MONITORING TASK - SYJON CITY INTELLIGENCE")
    print("="*60)
    
    # Check if user wants to load from previous session
    print("\nOptions:")
    print("1. Start new monitoring session (listen to radio)")
    print("2. Load from previously saved materials")
    
    choice = input("\nEnter choice (1/2, default=1): ").strip() or "1"
    
    if choice == "2":
        if load_collected_materials():
            print("\n✓ Loaded previous materials. Skipping listening phase.")
        else:
            print("\n✗ Could not load materials. Starting new session...")
            choice = "1"
    
    if choice == "1":
        # Step 1: Start session
        print("\nStep 1: Starting monitoring session...")
        start_result = send_command("start")
        
        # Code 110 means "Gotowy do nasłuchu" (Ready to listen) - success!
        if start_result.get('code') not in [0, 110]:
            print(f"Error starting session: {start_result}")
            return
        
        print(f"✓ Session started successfully: {start_result.get('message')}")
        
        # Step 2: Listen and collect materials
        print("\nStep 2: Listening to radio signals and collecting materials...")
        listen_and_collect()
        
        # Save collected materials to file
        save_collected_materials()
    
    # Step 3: Display collected information
    print("\n" + "="*60)
    print("COLLECTED INFORMATION ABOUT SYJON:")
    print(json.dumps(syjon_data, indent=2))
    print("="*60)
    
    # Step 4: Transmit report with retry logic
    print("\nStep 3: Transmitting final report (with retry on errors)...")
    final_result = transmit_report()
    
    if final_result:
        print("\n" + "="*60)
        print("FINAL RESULT:")
        print(json.dumps(final_result, indent=2))
        print("="*60)
    else:
        print("\n" + "="*60)
        print("FAILED TO SUBMIT REPORT")
        print("="*60)
    
    # Execution time
    elapsed_time = time.time() - start_time
    print(f"\nTotal execution time: {elapsed_time:.2f} seconds")


if __name__ == "__main__":
    main()
