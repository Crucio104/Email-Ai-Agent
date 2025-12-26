import llm_client
import time

dummy_email = {
    "sender": "test@example.com",
    "subject": "Test Email",
    "body": "This is a test email to verify the LLM connection."
}

print("Sending request to LLM...")
start = time.time()
result = llm_client.analyze_email(dummy_email)
end = time.time()

print(f"Time taken: {end - start:.2f}s")
print("Result:", result)

if "is_important" in result:
    print("SUCCESS: Structure is valid.")
else:
    print("FAILURE: Invalid structure.")
