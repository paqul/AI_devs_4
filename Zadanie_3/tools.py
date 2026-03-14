import requests
import json
import sys
import datetime
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from api_key_openai import api_key_ai_devs_4_api

def check_file_with_session_id(file_path, session_id):
    if file_path.exists():
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            if session_id in content:
                return f"Session ID '{session_id}' and {content}."
            else:
                return f"Session ID '{session_id}' not found in {file_path.name}."
    else:
        return f"File {file_path.name} does not exist."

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
        payload: JSON dict with apikey, action, packageid, destination, and code
                 e.g., {"apikey": "...", "action": "redirect", "packageid": "PKG12345678", "destination": "PWR3847PL", "code": "..."}
    
    Returns:
        API response as JSON or error message
    """
    try:
        response = requests.post("https://hub.ag3nts.org/api/packages", json=payload)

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
            print(f"Saved log for package ID: {payload.get('packageid', 'unknown')} in {log_file}")
            
            return response.json()
        else:
            try:
                error_data = response.json()
                return {"error": True, "status_code": response.status_code, "message": error_data.get("message", "Unknown error"), "code": error_data.get("code", -1)}
            except:
                return {"error": True, "status_code": response.status_code, "message": response.text}
    except Exception as e:
        return {"error": True, "message": f"Failed to redirect package: {str(e)}"}