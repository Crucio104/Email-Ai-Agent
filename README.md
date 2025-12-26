# Local LLM Email Manager

A privacy-focused email assistant that uses a local LLM (Large Language Model) to analyze and summarize your emails directly on your computer, without sending data to external AI cloud providers.

## Prerequisites

1.  **Python 3.10+** installed.
2.  **LM Studio** installed and running.
    -   Download from [lmstudio.ai](https://lmstudio.ai/).
    -   Load a model (e.g., Llama 3, Mistral, or any instruction-tuned model).
    -   **Start the Local Server** on port `1234` (default).

## Installation

1.  Clone or download this repository.
2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

## Configuration

1.  Create a `.env` file in the project root (you can copy `.env.example`).
2.  Edit `.env` with your email credentials:

    ```ini
    EMAIL_USER=your_email@gmail.com
    EMAIL_PASS=your_app_password
    IMAP_SERVER=imap.gmail.com
    
    # LLM Configuration (Default is LM Studio)
    LLM_API_URL=http://localhost:1234/v1/chat/completions
    LLM_MODEL=local-model
    ```
    
    > **Note for Gmail Users**: You must use an **App Password** if you have 2-Factor Authentication enabled. Go to Google Account > Security > 2-Step Verification > App passwords to generate one.

### Common IMAP Servers

| Provider | IMAP Server | Port |
| :--- | :--- | :--- |
| **Gmail** | `imap.gmail.com` | 993 |
| **Outlook / Hotmail** | `outlook.office365.com` | 993 |
| **Yahoo Mail** | `imap.mail.yahoo.com` | 993 |
| **iCloud** | `imap.mail.me.com` | 993 |
| **Libero** | `imapmail.libero.it` | 993 |
| **Virgilio** | `in.virgilio.it` | 993 |

For other providers, search for "IMAP settings [provider name]" on Google.

## Usage
 
 ### 1. GUI Application (Recommended)
 Run the modern interface:
 ```bash
 python gui.py
 ```
 **Features:**
 -   **Privacy First**: All analysis happens locally.
 -   **Custom AI Rules**: Define your own rules for what constitutes an "Important" email directly in the app.
 -   **Interactive Cards**: Click on any email card to expand and read the full content (plain text or HTML).
 -   **Smart Links**: URLs in emails are automatically detected and clickable.
 -   **Premium UI**: Color-coded status indicators and "Premium" counters for important messages.
 
 ### 2. CLI / Headless Mode
 For servers or Docker, use the command-line interface:
 ```bash
 python main.py
 ```
 This will fetch emails, analyze them, and print a text summary to the console. It also respects `user_rules.txt` if present.

## App Statuses

The GUI displays the current status of the agent in the top bar:

-   **Monitoring**: The agent is active and listening for new emails.
-   **Fetching emails...**: Connecting to the mail server to download recent messages.
-   **Analyzing**: The local AI is currently reading and summarizing an email.
-   **Done**: A batch has finished processing.
    -   *No important messages*: No emails in the last batch required your attention.
    -   *X Important*: The AI found X important emails in the last batch.
-   **Next scan in Xs**: The agent is waiting for the next scheduled check (default 10 mins).
-   **Error encountered**: Something went wrong (check the console/terminal for details).

## Troubleshooting

### Gmail Error: `[ALERT] Application-specific password required`
If you see this error, it means you have **2-Factor Authentication (2FA)** enabled on your Google account (which is standard). You cannot use your regular password.

**Solution:**
1.  Go to your [Google Account Security page](https://myaccount.google.com/security).
2.  Under "How you sign in to Google", look for **2-Step Verification**.
3.  Scroll to the bottom to find **App passwords** (or search for "App passwords" in the search bar at the top).
4.  Create a new app password (e.g., name it "Local Email Agent").
5.  Copy the 16-character password (without spaces).
6.  Open your `.env` file and replace `EMAIL_PASS` with this new code.

### LLM Error: `[WinError 10061] Impossibile stabilire la connessione`
If you see this error (Connection Refused), it means the script cannot connect to LM Studio.

**Solution:**
1.  Open **LM Studio**.
2.  Go to the **Developer/Server** tab (icon with `<->` or "Server").
3.  Click **Start Server**.
4.  Ensure the port is set to `1234`.

### LLM Error: `Server Error 400: No models loaded`
This means LM Studio is running, but you haven't selected a model to use.

**Solution:**
1.  Open **LM Studio**.
2.  Go to the **AI Chat** tab (speech bubble icon) or **Server** tab.
3.  **Select a model** from the top dropdown menu (e.g., Llama 3, Mistral).
4.  Wait for the green bar to load (it must say "Loaded").

## Docker Usage

You can also run this application in a Docker container.

### 1. Build the Docker Image
```bash
docker build -t local-email-agent .
```

### 2. Run the Container
You need to pass your environment variables and ensure the container can reach your local LM Studio server.

**For Windows/Mac:**
```bash
docker run --rm -v %cd%/.env:/app/.env --add-host=host.docker.internal:host-gateway local-email-agent
```
*Note: Make sure your `.env` file uses `LLM_API_URL=http://host.docker.internal:1234/v1/chat/completions` if running inside Docker, OR override it in the command.*

**Example overriding LLM URL:**
```bash
docker run --rm --env-file .env -e LLM_API_URL=http://host.docker.internal:1234/v1/chat/completions --add-host=host.docker.internal:host-gateway local-email-agent
```

