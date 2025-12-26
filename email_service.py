import imaplib
import email
from email.header import decode_header
import config
import re

def connect_imap():
    """Connect to IMAP server."""
    if not config.EMAIL_USER or not config.EMAIL_PASS:
        raise ValueError("Email credentials not found in environment variables.")
    
    mail = imaplib.IMAP4_SSL(config.IMAP_SERVER)
    mail.login(config.EMAIL_USER, config.EMAIL_PASS)
    return mail

def clean_html(html_content):
    """Simple HTML tag stripper"""
    if not html_content:
        return ""
    # Remove scripts and styles
    clean = re.sub(r'<(script|style).*?>.*?</\1>', '', html_content, flags=re.DOTALL)
    # Remove tags
    clean = re.sub(r'<.*?>', '', clean)
    # Fix entities (basic)
    clean = clean.replace('&nbsp;', ' ').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&')
    # Collapse whitespace
    clean = re.sub(r'\s+', ' ', clean).strip()
    return clean

def fetch_recent_emails(limit=None):
    """Fetch recent emails from inbox."""
    limit = limit or config.MAX_EMAILS_TO_FETCH
    
    mail = connect_imap()
    mail.select("inbox")

    # Search for all emails
    status, messages = mail.search(None, "ALL")
    
    if status != "OK":
        print("No emails found or error searching.")
        return []

    email_ids = messages[0].split()
    # Get the last 'limit' emails
    latest_email_ids = email_ids[-limit:]
    
    fetched_emails = []

    for e_id in reversed(latest_email_ids):
        try:
            res, msg_data = mail.fetch(e_id, "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    
                    # Decode Subject
                    subject_val = msg["Subject"]
                    subject, encoding = decode_header(subject_val)[0] if subject_val else ("No Subject", None)
                    if isinstance(subject, bytes):
                        try:
                            subject = subject.decode(encoding if encoding else "utf-8")
                        except:
                            subject = subject.decode("utf-8", errors="ignore")
                    
                    # Decode Sender
                    sender = msg.get("From")
                    
                    # Get Body
                    body = ""
                    html_body = ""
                    
                    if msg.is_multipart():
                        for part in msg.walk():
                            content_type = part.get_content_type()
                            content_disposition = str(part.get("Content-Disposition"))
                            
                            if "attachment" in content_disposition:
                                continue
                                
                            try:
                                payload = part.get_payload(decode=True)
                                if not payload: continue
                                
                                decoded_text = payload.decode(errors="ignore")
                                
                                if content_type == "text/plain":
                                    body += decoded_text
                                elif content_type == "text/html":
                                    html_body += decoded_text
                            except:
                                pass
                    else:
                        try:
                            payload = msg.get_payload(decode=True)
                            if payload:
                                decoded_text = payload.decode(errors="ignore")
                                if msg.get_content_type() == "text/plain":
                                    body = decoded_text
                                elif msg.get_content_type() == "text/html":
                                    html_body = decoded_text
                        except:
                            pass

                    # If no plain text, use HTML (stripped)
                    if not body.strip() and html_body:
                        body = clean_html(html_body)

                    fetched_emails.append({
                        "id": e_id.decode(),
                        "sender": sender,
                        "subject": subject,
                        "body": body.strip()[:3000] 
                    })
        except Exception as e:
            print(f"Error fetching specific email {e_id}: {e}")
            continue
    
    mail.close()
    mail.logout()
    return fetched_emails
