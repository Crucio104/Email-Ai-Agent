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
             # Since the prompt variable already contains the task and context, we can just put it all in system or split it. 
             # For simplicity given the previous code, we can treat the whole 'prompt' as the system instruction or user message.
             # However, the previous 'prompt' string was designed as a single block. 
             # Let's adjust slightly to be cleaner or just pass it as one user message if system is optional, 
             # but better: System = instructions, User = email data.
             # But to minimize diff and risk, I will pass the constructed prompt as the user message 
             # and a generic system message, or just the prompt as user message.
        ],
        "temperature": 0.0,
    }
    
    # Actually, let's restructure the prompt construction to be cleaner for Chat API if strictly needed, 
    # but the previous prompt string is fine as a single user message.
    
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
        # OpenAI format: choices[0].message.content
        llm_response = result_json["choices"][0]["message"]["content"]
        
        # Parse the JSON string returned by the LLM
        try:
            # Clean possible markdown formatting
            clean_response = llm_response.strip()
            
            # Remove <think> blocks common in reasoning models to be safe, though regex below handles most cases
            if "<think>" in clean_response:
                clean_response = re.sub(r'<think>.*?</think>', '', clean_response, flags=re.DOTALL)
            
            # Find JSON block using regex: looks for { ... }
            # We look for the FIRST occurrence of { up to the LAST occurrence of }
            json_match = re.search(r'(\{.*\})', clean_response, re.DOTALL)
            
            if json_match:
                json_str = json_match.group(1)
            else:
                # Fallback: maybe it's just the dict without braces? Unlikely but possible. 
                # Or assume the whole thing is JSON if no braces found (legacy behavior)
                json_str = clean_response

            # Clean markdown code blocks from the extracted string if present (though regex usually captures inside)
            # But if regex matched '{ ... }', it shouldn't have fences unless they are weirdly inside.
            # However, if fallback was used, we still need to strip fences.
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
