import requests
import json
import re
import config

def analyze_email(email_data, custom_rules=""):
    """
    Sends email content to local LLM for analysis.
    Returns a dict with 'is_important' (bool) and 'summary' (str).
    """
    prompt = f"""
    You are a personal email assistant. Analyze the following email and determine if it is important.
    
    Important emails are: personal messages from real people, job offers, critical alerts, bills due soon.
    Unimportant emails are: newsletters, marketing, spam, automated notifications, promotions.

    USER CUSTOM RULES (Override default behavior):
    {custom_rules}

    Email Sender: {email_data.get('sender')}
    Email Subject: {email_data.get('subject')}
    Email Body: {email_data.get('body')}

    Respond ONLY with a JSON object in this format:
    {{
        "is_important": true/false,
        "summary": "A very brief summary of the email content (max 1 sentence)."
    }}
    """

    payload = {
        "model": config.LLM_MODEL,
        "messages": [
            {"role": "system", "content": prompt},
        ],
        "temperature": 0.0,
    }
    
    chat_payload = {
        "model": config.LLM_MODEL,
        "messages": [
            {
                "role": "system", 
                "content": "You are a personal email assistant. You output ONLY valid JSON."
            },
            {
                "role": "user", 
                "content": prompt
            }
        ],
        "temperature": 0.7,
        "max_tokens": 4000
    }

    try:
        response = requests.post(config.LLM_API_URL, json=chat_payload, timeout=120)
        
        if not response.ok:
            print(f"Server Error {response.status_code}: {response.text}")
        
        response.raise_for_status()
        
        result_json = response.json()
        llm_response = result_json["choices"][0]["message"]["content"]
        
        try:
            clean_response = llm_response.strip()
            
            if "<think>" in clean_response:
                clean_response = re.sub(r'<think>.*?</think>', '', clean_response, flags=re.DOTALL)
            
            json_match = re.search(r'(\{.*\})', clean_response, re.DOTALL)
            
            if json_match:
                json_str = json_match.group(1)
            else:
                json_str = clean_response

            if json_str.startswith("```json"):
                json_str = json_str[7:]
            elif json_str.startswith("```"):
                json_str = json_str[3:]
            if json_str.endswith("```"):
                json_str = json_str[:-3]
                
            parsed_result = json.loads(json_str)
            return parsed_result
        except json.JSONDecodeError:
            print(f"Failed to parse LLM response. Raw:\n{llm_response}")
            return {"is_important": False, "summary": "Error parsing AI response"}

    except requests.exceptions.RequestException as e:
        print(f"Error communicating with LLM: {e}")
        return {"is_important": False, "summary": "LLM Connection Error"}
