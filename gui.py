import webbrowser
import re
import customtkinter as ctk
import threading
import time
import json
import os
import email_service
import llm_client
import config
from datetime import datetime

# Persistence file for processed emails
PROCESSED_FILE = "processed_emails.json"

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Local LLM Email Agent")
        self.geometry("1000x700")

        # Configuration
        self.is_running = False
        self.thread = None
        self.processed_ids = set() # Start fresh every time (Session processing)
        
        # Clear the persistence file on startup if we want to ensure clean state, 
        # or just ignore it. We'll simply start with an empty set.
        if os.path.exists(PROCESSED_FILE):
            try:
                os.remove(PROCESSED_FILE)
            except:
                pass

        # Layout
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # --- Sidebar ---
        self.sidebar_frame = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(4, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="AI AGENT", font=ctk.CTkFont(size=24, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(30, 10))
        
        self.subtitle_label = ctk.CTkLabel(self.sidebar_frame, text="Email Manager", font=ctk.CTkFont(size=14))
        self.subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 20))

        self.start_button = ctk.CTkButton(self.sidebar_frame, text="START AGENT", font=ctk.CTkFont(weight="bold"), 
                                          command=self.toggle_agent, height=40)
        self.start_button.grid(row=2, column=0, padx=20, pady=20)

        self.status_label = ctk.CTkLabel(self.sidebar_frame, text="● Status: Stopped", text_color="gray", font=ctk.CTkFont(size=12))
        self.status_label.grid(row=3, column=0, padx=20, pady=10)

        self.batch_summary_label = ctk.CTkLabel(self.sidebar_frame, text="", font=ctk.CTkFont(size=12, weight="bold"))
        self.batch_summary_label.grid(row=4, column=0, padx=20, pady=(0, 10))

        # Stats
        self.stats_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.stats_frame.grid(row=4, column=0, padx=20, pady=20, sticky="s")
        
        # Custom Rules Input
        self.rules_label = ctk.CTkLabel(self.sidebar_frame, text="Custom AI Rules:", font=ctk.CTkFont(size=12, weight="bold"))
        self.rules_label.grid(row=5, column=0, padx=20, pady=(10, 5), sticky="w")
        
        self.rules_textbox = ctk.CTkTextbox(self.sidebar_frame, height=100, font=ctk.CTkFont(size=11))
        self.rules_textbox.grid(row=6, column=0, padx=20, pady=(0, 10), sticky="ew")
        self.load_user_rules()
        
        self.save_rules_button = ctk.CTkButton(self.sidebar_frame, text="Save Rules", height=24, 
                                               font=ctk.CTkFont(size=11), command=self.save_user_rules)
        self.save_rules_button.grid(row=7, column=0, padx=20, pady=(0, 20))

        # Premium Importance Counter (Initially Hidden or 0)
        self.importance_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.importance_frame.grid(row=8, column=0, padx=10, pady=10, sticky="ew")
        
        # We will dynamically update this frame content
        self.importance_label = ctk.CTkLabel(self.importance_frame, text="", font=ctk.CTkFont(size=14))
        self.importance_label.pack()

        self.processed_label = ctk.CTkLabel(self.stats_frame, text=f"Processed: {len(self.processed_ids)}")
        self.processed_label.pack()

        # --- Main Area ---
        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, sticky="nsew")
        self.main_frame.grid_rowconfigure(1, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        # Header
        self.header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, padx=30, pady=(30, 20), sticky="ew")
        
        self.title_label = ctk.CTkLabel(self.header_frame, text="Email Stream", font=ctk.CTkFont(size=24, weight="bold"))
        self.title_label.pack(side="left")

        self.loading_label = ctk.CTkLabel(self.header_frame, text="", text_color="#3B8ED0")
        self.loading_label.pack(side="right")

        # Scrollable Email List
        self.scrollable_frame = ctk.CTkScrollableFrame(self.main_frame, label_text="")
        self.scrollable_frame.grid(row=1, column=0, padx=30, pady=(0, 30), sticky="nsew")

    def save_processed_ids(self):
        with open(PROCESSED_FILE, "w") as f:
            json.dump(list(self.processed_ids), f)
        self.processed_label.configure(text=f"Processed: {len(self.processed_ids)}")

    def toggle_agent(self):
        if not self.is_running:
            self.start_agent()
        else:
            self.stop_agent()

    def start_agent(self):
        self.is_running = True
        self.start_button.configure(text="STOP AGENT", fg_color="#D84343", hover_color="#B03030")
        self.status_label.configure(text="● Status: Monitoring", text_color="#4CAF50")
        
        self.thread = threading.Thread(target=self.background_loop, daemon=True)
        self.thread.start()

    def stop_agent(self):
        self.is_running = False
        self.start_button.configure(text="START AGENT", fg_color=["#3B8ED0", "#1F6AA5"], hover_color=["#36719F", "#144870"])
        self.status_label.configure(text="● Status: Stopped", text_color="gray")
        self.loading_label.configure(text="Agent stopped")

    def background_loop(self):
        while self.is_running:
            try:
                self.update_loading_status("Fetching emails...")
                self.update_sidebar_status("● Status: Monitoring", "#4CAF50")
                self.process_emails()
                
                # Wait for next interval
                for i in range(config.CHECK_INTERVAL_SECONDS):
                    if not self.is_running:
                        break
                    
                    # Delay status update for 5 seconds to let the "Done" message persist
                    if i == 5:
                        self.update_loading_status(f"Next scan in {config.CHECK_INTERVAL_SECONDS - i}s")
                    elif i > 5 and i % 10 == 0:
                         self.update_loading_status(f"Next scan in {config.CHECK_INTERVAL_SECONDS - i}s")
                    time.sleep(1)
            except Exception as e:
                print(f"Error: {e}")
                self.update_loading_status("Error encountered")
                self.stop_agent_from_thread()
                break

    def stop_agent_from_thread(self):
        self.is_running = False
        self.after(0, lambda: self.stop_agent())

    def update_loading_status(self, text):
        self.after(0, lambda: self.loading_label.configure(text=text))

    def process_emails(self):
        try:
            emails = email_service.fetch_recent_emails()
            new_emails_count = 0
            important_count = 0
            
            for email_data in emails:
                if not self.is_running:
                    return

                e_id = email_data.get('id')
                if e_id in self.processed_ids:
                    continue  # Skip duplicate

                new_emails_count += 1
                self.update_loading_status(f"Analyzing: {email_data.get('subject')[:30]}...")
                
                # 1. Create Pending Card (Yellow)
                # We need to run this on the main thread to create widgets, but we are in a background thread.
                # Currently we use self.after(0, lambda: ...) which schedules it. 
                # But we need the widget references back to update them later. 
                # Since customtkinter isn't strictly thread-safe for creation return, we can pass a mutable container or 
                # just manage it differently. 
                # A simpler way for this architecture: 
                # Call a method that creates the card and stores references in a specific dictionary keyed by email ID, 
                # or just pass a "future" object.
                # Given the complexity of Tkinter threading, let's do this:
                # We define a helper that creates the card and attaches the widgets to the `email_data` object or a new wrapper.
                # However, we can't easily wait for the return value of `self.after`.
                # So we will define `create_pending_card` to create the UI, and it will need to know how to find it again?
                # Actually, we can just use a closure with `update_card_visuals` if we create the widgets first.
                
                # Correction: We can't easily get the return value from `after`.
                # Strategy: We will create a `Card` class or similar, but to keep it simple with functions:
                # We will queue the creation. We can't update it until it's created.
                # This is tricky with `after`.
                # ALTERNATIVE: Use a threading event or just simplistic "fire and forget" with a full redraw? No.
                
                # Better approach for this specific codebase:
                # We will define `create_card_and_analyze` which does:
                # 1. Create UI (Yellow)
                # 2. Run analysis (blocking this thread or separate?)
                # If we block the background thread, we can't update UI easily if we need the widget ref.
                
                # Let's try this:
                # We'll pass the whole logic to a UI-thread handler? No, we need analysis in background.
                
                # Best approach for Tkinter/CTk threads:
                # 1. `self.after(0, self.create_pending_card, email_data)`
                #    `create_pending_card` creates the frame and stores the label widgets in a `self.active_cards[email_id]` dict.
                # 2. `analysis = llm_client.analyze_email(email_data)` (Slow, in bg thread)
                # 3. `self.after(0, self.update_card, email_id, analysis)`
                #    `update_card` looks up the widgets in `self.active_cards` and updates them.
                
                self.after(0, self.create_pending_card, email_data)
                
                # Analyze
                custom_rules = self.rules_textbox.get("1.0", "end-1c")
                analysis = llm_client.analyze_email(email_data, custom_rules)
                
                if analysis.get('is_important'):
                    important_count += 1
                
                # Update UI
                self.after(0, self.update_card, e_id, analysis)
                
                # Mark as processed
                self.processed_ids.add(e_id)
                self.after(0, self.save_processed_ids)
            
            if new_emails_count == 0:
                self.update_loading_status("No new emails found.")
                # Sidebar updates
                self.update_sidebar_status("● Status: Done", "#4CAF50")
                self.update_batch_summary("No new emails", "gray")
            elif important_count == 0:
                 self.update_loading_status(f"Done: {new_emails_count} emails processed. No important messages.")
                 self.update_sidebar_status("● Status: Done", "#4CAF50")
                 self.update_batch_summary("✅ No important emails", "#4CAF50") # Green
                 # Update Sidebar with Premium Counter
                 self.update_sidebar_status("● Status: Done", "#4CAF50")
                 self.update_batch_summary("✅ No important emails", "#4CAF50") # Green
                 self.update_importance_display(0)
            else:
                 self.update_loading_status(f"Done: {new_emails_count} processed. {important_count} Important.")
                 self.update_sidebar_status("● Status: Done", "#4CAF50")
                 self.update_batch_summary("", "gray") # Hide simple label, use premium
                 self.update_importance_display(important_count)
    
        except Exception as e:
            print(f"Error processing emails: {e}")
            self.update_loading_status(f"Error: {e}")
            self.update_sidebar_status("● Status: Error", "#D84343")
            self.update_batch_summary("Check console/logs", "#D84343")

    def update_importance_display(self, count):
        # Clear previous
        for widget in self.importance_frame.winfo_children():
            widget.destroy()
            
        if count == 0:
            return
            
        # Create Premium Counter
        container = ctk.CTkFrame(self.importance_frame, fg_color="#FFA500", corner_radius=15)
        container.pack(fill="x", pady=5)
        
        count_lbl = ctk.CTkLabel(container, text=str(count), font=ctk.CTkFont(size=24, weight="bold"), text_color="white")
        count_lbl.pack(side="left", padx=(20, 10), pady=10)
        
        text_lbl = ctk.CTkLabel(container, text="IMPORTANT\nMESSAGES", font=ctk.CTkFont(size=10, weight="bold"), text_color="white", justify="left")
        text_lbl.pack(side="left", padx=(0, 20))

    def update_sidebar_status(self, text, color):
        self.after(0, lambda: self.status_label.configure(text=text, text_color=color))

    def update_batch_summary(self, text, color):
        self.after(0, lambda: self.batch_summary_label.configure(text=text, text_color=color))

    def create_pending_card(self, email_data):
        e_id = email_data.get('id')
        
        # Create Card Frame (Clickable)
        card = ctk.CTkFrame(self.scrollable_frame, fg_color=("gray85", "gray25"), corner_radius=10)
        card.pack(fill="x", padx=10, pady=5)
        
        # Make the card expandable
        card.bind("<Button-1>", lambda event, c=card, eid=e_id: self.toggle_card_expansion(c, eid))
        
        # Store widgets for update
        if not hasattr(self, 'active_cards'):
            self.active_cards = {}
            
        self.active_cards[e_id] = {'card': card}

        # Layout inside card
        card.grid_columnconfigure(1, weight=1)

        # Importance Indicator (Start Yellow)
        status_badge = ctk.CTkLabel(card, text="●", text_color="#FFA500", font=ctk.CTkFont(size=20))
        status_badge.grid(row=0, column=0, rowspan=2, padx=(15, 5), pady=10)
        status_badge.bind("<Button-1>", lambda event, c=card, eid=e_id: self.toggle_card_expansion(c, eid))
        self.active_cards[e_id]['badge'] = status_badge

        # Sender & Subject
        sender = email_data.get('sender', 'Unknown')
        subject = email_data.get('subject', 'No Subject')
        
        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.grid(row=0, column=1, sticky="w", padx=5, pady=(10, 0))
        # Pass clicks through
        info_frame.bind("<Button-1>", lambda event, c=card, eid=e_id: self.toggle_card_expansion(c, eid))

        sender_label = ctk.CTkLabel(info_frame, text=sender, font=ctk.CTkFont(size=12, weight="bold"))
        sender_label.pack(side="left")
        sender_label.bind("<Button-1>", lambda event, c=card, eid=e_id: self.toggle_card_expansion(c, eid))

        subject_label = ctk.CTkLabel(card, text=subject, font=ctk.CTkFont(size=14, weight="bold"))
        subject_label.grid(row=1, column=1, sticky="w", padx=5, pady=(0, 5))
        subject_label.bind("<Button-1>", lambda event, c=card, eid=e_id: self.toggle_card_expansion(c, eid))

        # Summary (Start with "Analyzing...")
        summary_label = ctk.CTkLabel(card, text="AI is analyzing content...", text_color="#FFA500", 
                                     font=ctk.CTkFont(size=12, slant="italic"), wraplength=500, justify="left")
        summary_label.grid(row=2, column=1, sticky="w", padx=5, pady=(0, 15))
        self.active_cards[e_id]['summary'] = summary_label
        
        # Details Frame (Hidden by default)
        details_frame = ctk.CTkFrame(card, fg_color="transparent")
        details_frame.grid(row=3, column=0, columnspan=2, sticky="ew", padx=15, pady=(0, 10))
        details_frame.grid_remove() # Hide initially
        
        body_text = ctk.CTkTextbox(details_frame, height=150, font=ctk.CTkFont(size=12), text_color="gray80")
        body_text.pack(fill="x")
        
        # Insert text and make links clickable
        full_body = email_data.get('body', 'No content.')
        body_text.insert("0.0", full_body)
        
        # URL Parsing
        urls = re.findall(r'(https?://\S+)', full_body)
        for url in urls:
            # CTkTextbox uses the underlying tkinter Text widget for tags
            # We need to find the range of the URL. This is a simple approximation finding first occurrences.
            # A more robust loop would track start indices.
            start_index = "1.0"
            while True:
                pos = body_text.search(url, start_index, stopindex="end")
                if not pos:
                    break
                end_pos = f"{pos}+{len(url)}c"
                
                # Create a unique tag for this URL instance or shared tag? Shared is easier for config.
                # But for binding correct URL, we need closure or unique tags.
                # Unique tag method:
                tag_name = f"url_{hash(url)}_{pos}" # unique-ish
                body_text.tag_add(tag_name, pos, end_pos)
                body_text.tag_config(tag_name, foreground="#3B8ED0", underline=True)
                body_text.tag_bind(tag_name, "<Button-1>", lambda e, u=url: webbrowser.open(u))
                
                start_index = end_pos
        
        body_text.configure(state="disabled") # Read-only
        
        self.active_cards[e_id]['details_frame'] = details_frame

        # Recursively bind click to expand for ALL children (except the body text which manages its own clicks)
        self.bind_recursive(card, lambda e: self.toggle_card_expansion(card, e_id), exclude_widgets=[body_text])

    def toggle_card_expansion(self, card, e_id):
         # If we find the details frame, toggle it
         if hasattr(self, 'active_cards') and e_id in self.active_cards:
             details_frame = self.active_cards[e_id].get('details_frame')
             if details_frame:
                 if details_frame.winfo_viewable():
                     details_frame.grid_remove()
                 else:
                     details_frame.grid()

    def bind_recursive(self, widget, command, exclude_widgets=None):
        if exclude_widgets and widget in exclude_widgets:
            return
            
        try:
            widget.bind("<Button-1>", command)
        except:
            pass # Some widgets might not support bind or be special
            
        for child in widget.winfo_children():
            self.bind_recursive(child, command, exclude_widgets)
                     
    def load_user_rules(self):
        if os.path.exists("user_rules.txt"):
            with open("user_rules.txt", "r") as f:
                self.rules_textbox.insert("0.0", f.read())

    def save_user_rules(self):
        rules = self.rules_textbox.get("1.0", "end-1c")
        with open("user_rules.txt", "w") as f:
            f.write(rules)
        print("Rules saved.")
        
    def update_card(self, e_id, analysis):
        if not hasattr(self, 'active_cards') or e_id not in self.active_cards:
            return

        widgets = self.active_cards[e_id]
        
        is_important = analysis.get('is_important', False)
        color = "#4CAF50" if is_important else "gray"
        
        # Update Badge
        if 'badge' in widgets:
            widgets['badge'].configure(text_color=color)
        
        # Update Summary
        if 'summary' in widgets:
            summary = analysis.get('summary', 'No summary available.')
            widgets['summary'].configure(text=summary, text_color=("gray40", "gray70"))
        
        # Cleanup - Removed to allow expansion
        # del self.active_cards[e_id]

if __name__ == "__main__":
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")
    
    app = App()
    app.mainloop()
