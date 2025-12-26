def print_report(analyzed_emails):
    """Prints a summary report of important emails."""
    
    important_emails = [e for e in analyzed_emails if e.get("analysis", {}).get("is_important")]
    
    print("\n" + "="*50)
    print(f"EMAIL SUMMARY REPORT")
    print("="*50)
    
    if not important_emails:
        print("\nNo important emails found.")
    else:
        print(f"\nFound {len(important_emails)} important email(s):\n")
        for i, email in enumerate(important_emails, 1):
            analysis = email.get("analysis", {})
            print(f"{i}. FROM: {email.get('sender')}")
            print(f"   SUBJECT: {email.get('subject')}")
            print(f"   SUMMARY: {analysis.get('summary')}")
            print("-" * 30)

    print("\n" + "="*50)
