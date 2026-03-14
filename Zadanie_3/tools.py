import requests
import json
import sys
import datetime
import re
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from api_key_openai import api_key_ai_devs_4_api

def get_package_id_from_session(session_id):
    """Extract the most recent package ID from session history
    
    Args:
        session_id: The session ID to look up
    
    Returns:
        Package ID string (e.g., 'PKG12345678') or None if not found
    """
    session_log_file = Path(__file__).parent / f"sessions/log_{session_id}.json"
    
    if not session_log_file.exists():
        print(f"Session log file not found: {session_log_file}")
        return None
    
    try:
        package_ids = []
        with open(session_log_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            
            # Split content by '}\n{' to separate JSON objects, then restore braces
            json_objects = content.split('}\n{')
            
            for i, obj_str in enumerate(json_objects):
                # Restore the braces that were removed during split
                if i > 0:
                    obj_str = '{' + obj_str
                if i < len(json_objects) - 1:
                    obj_str = obj_str + '}'
                
                try:
                    entry = json.loads(obj_str)
                    
                    # Get request and response text from the JSON entry
                    request_text = str(entry.get('request', ''))
                    response_text = str(entry.get('response', ''))
                    
                    # Combine both texts and search for package IDs
                    combined_text = request_text + ' ' + response_text
                    
                    # Find all package IDs matching pattern: PKG followed by exactly 8 digits
                    found_ids = re.findall(r'PKG\d{8}', combined_text)
                    
                    if found_ids:
                        print(f"Found package IDs: {found_ids}")
                        package_ids.extend(found_ids)
                        
                except json.JSONDecodeError as e:
                    print(f"Failed to parse JSON object: {e}")
                    continue
        
        if package_ids:
            # Return the most recent (last) package ID found
            most_recent = package_ids[-1]
            print(f"Found most recent package ID from session {session_id}: {most_recent}")
            return most_recent
        else:
            print(f"No package ID found in session {session_id}")
            return None
            
    except Exception as e:
        print(f"Error reading session history: {e}")
        return None

def check_package(payload):
    """Check package status via API call
    
    Args:
        payload: JSON dict with apikey, action, and packageid
                 e.g., {"apikey": "...", "action": "check", "packageid": "PKG12345678"}
    
    Returns:
        API response as JSON or error message
    """
    try:
        response = requests.post("https://hub.ag3nts.org/api/packages", json=payload)
        print("API PAYLOAD:", payload)
        print("API Response Status Code:", response.text)
        if response.status_code == 200:
            datetime_now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_file = Path(__file__).parent / f"packaged_logs/log_check_{payload.get('packageid', 'unknown')}.json"
            log_file.parent.mkdir(parents=True, exist_ok=True)
            json_format = {
                "timestamp": datetime_now,
                "request": payload,
                "response": response.json()
                }
            with open(log_file, mode='a+', encoding='utf-8') as file:
                json.dump(json_format, file, indent=2, ensure_ascii=False)
                file.write("\n")
            print(f"Saved log for package ID: {payload.get('packageid', 'unknown')} in {log_file}")
            return response.json()
        else:
            return {"error": f"API returned status code {response.status_code}", "details": response.text}
    except Exception as e:
        return {"error": f"Failed to check package: {str(e)}"}
    
def redirect_package(payload):
    """Redirect package to a new destination via API call
    
    Args:
        payload: JSON dict with apikey, action, packageid, destination, code, and session_id
                 e.g., {"apikey": "...", "action": "redirect", "packageid": "PKG12345678", "destination": "PWR3847PL", "code": "..."}
    
    Returns:
        API response as JSON or error message
    """

    try:
        response = requests.post("https://hub.ag3nts.org/api/packages", json=payload)
        
        print("API PAYLOAD:", payload)
        print("API Response Status Code:", response.text)
        if response.status_code == 200:
            print("TEST WE ARE HERE", payload)
            datetime_now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_file = Path(__file__).parent / f"packaged_logs/log_redirect_{payload.get('packageid', 'unknown')}.json"
            log_file.parent.mkdir(parents=True, exist_ok=True)
            json_format = {
                "timestamp": datetime_now,
                "request": payload,
                "response": response.json()
                }
            with open(log_file, mode='a+', encoding='utf-8') as file:
                json.dump(json_format, file, indent=2, ensure_ascii=False)
                file.write("\n")
            print(f"Saved log for package ID: {payload.get('packageid', 'unknown')} with session history in {log_file}")
            
            return response.json()
        else:
            try:
                error_data = response.json()
                return {"error": True, "status_code": response.status_code, "message": error_data.get("message", "Unknown error"), "code": error_data.get("code", -1)}
            except:
                return {"error": True, "status_code": response.status_code, "message": response.text}
    except Exception as e:
        return {"error": True, "message": f"Failed to redirect package: {str(e)}"}