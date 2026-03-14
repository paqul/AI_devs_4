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

def check_package(api_key_ai_devs_4_api, packageid):
    """Check package status via API call
    
    Args:
        apikey: API key for authentication
        packageid: Package ID to check (e.g., PKG12345678)
    
    Returns:
        API response as JSON or error message
    """
    try:
        payload = {
            "apikey": api_key_ai_devs_4_api,
            "action": "check",
            "packageid": packageid
        }
        
        # Replace with actual API endpoint
        response = requests.post("https://hub.ag3nts.org/api/packages", json=payload)

        if response.status_code == 200:
            datetime_now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_file = Path(__file__).parent / f"packaged_logs/log_check_{packageid}.json"
            json_format = {
                "timestamp": datetime_now,
                "request": payload,
                "response": response.json()
                }
            with open(log_file, mode='a+', encoding='utf-8') as file:
                json.dump(json_format, file, indent=2, ensure_ascii=False)
                file.write("\n")
            print(f"Saved log for package ID: {packageid} in {log_file}")
            return response.json()
        else:
            return {"error": f"API returned status code {response.status_code}", "details": response.text}
    except Exception as e:
        return {"error": f"Failed to check package: {str(e)}"}
    
def redirect_package(packageid, destination, code):
    """Redirect package to a new destination via API call
    
    Args:
        packageid: Package ID to redirect (e.g., PKG12345678)
        destination: Destination code (e.g., PWR3847PL)
        code: Security code for the redirect action
    
    Returns:
        API response as JSON or error message
    """
    try:
        payload = {
            "apikey": api_key_ai_devs_4_api,
            "action": "redirect",
            "packageid": packageid,
            "destination": destination,
            "code": code
        }
        
        # API endpoint for package operations
        response = requests.post("https://hub.ag3nts.org/api/packages", json=payload)

        if response.status_code == 200:
            datetime_now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_file = Path(__file__).parent / f"packaged_logs/log_redirect_{packageid}.json"
            json_format = {
                "timestamp": datetime_now,
                "request": payload,
                "response": response.json()
                }
            with open(log_file, mode='a+', encoding='utf-8') as file:
                json.dump(json_format, file, indent=2, ensure_ascii=False)
                file.write("\n")
            print(f"Saved log for package ID: {packageid} in {log_file}")
            
            return response.json()
        else:
            return {"error": f"API returned status code {response.status_code}", "details": response.text}
    except Exception as e:
        return {"error": f"Failed to redirect package: {str(e)}"}