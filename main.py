import config
import email_service
import llm_client
import reporter
import sys

def main():
    print("--- Local LLM Email Manager ---")
    
    # Check config
    if not config.EMAIL_USER or not config.EMAIL_PASS:
        print("ERROR: Please set EMAIL_USER and EMAIL_PASS in .env file (or environment variables).")
        print("Copy .env.example to .env and edit it.")
        sys.exit(1)

    # 1. Fetch Emails
    print(f"Fetching last {config.MAX_EMAILS_TO_FETCH} emails from {config.IMAP_SERVER}...")
    try:
        raw_emails = email_service.fetch_recent_emails()
    except Exception as e:
        print(f"Error fetching emails: {e}")
        sys.exit(1)
        
    print(f"Successfully fetched {len(raw_emails)} emails.")

    # 1.5 Load Custom Rules (Optional)
    custom_rules = ""
    try:
        with open("user_rules.txt", "r") as f:
            custom_rules = f.read().strip()
            print("Loaded custom AI rules.")
    except FileNotFoundError:
        pass

    # 2. Analyze with LLM
    analyzed_emails = []
    print("Analyzing emails with local LLM...")
    
    for i, email_data in enumerate(raw_emails, 1):
        print(f"Processing ({i}/{len(raw_emails)}): {email_data['subject'][:50]}...")
        analysis = llm_client.analyze_email(email_data, custom_rules)
        
        # Store result
        email_data["analysis"] = analysis
        analyzed_emails.append(email_data)

    # 3. Report
    reporter.print_report(analyzed_emails)

if __name__ == "__main__":
    main()
