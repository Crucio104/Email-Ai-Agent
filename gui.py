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

PROCESSED_FILE = "processed_emails.json"

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Local LLM Email Agent")
        self.geometry("1100x800")
        
        self.c_bg_sidebar = "#1a1b1e"       
        self.c_bg_main = "#212529"          
        self.c_accent = "#3B8ED0"           
        self.c_accent_hover = "#36719F"
        self.c_stop = "#e03131"             
        self.c_stop_hover = "#c92a2a"
        self.c_success = "#2f9e44"          
        self.c_card_bg = "#2C2E33"          
        self.c_card_hover = "#373A40"
        self.c_text_main = "#e9ecef"
        self.c_text_dim = "#adb5bd"

        self.is_running = False
        self.thread = None
        self.processed_ids = set() 
        
        if os.path.exists(PROCESSED_FILE):
            try:
                os.remove(PROCESSED_FILE)
            except:
                pass

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color=self.c_bg_sidebar)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(4, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="AI AGENT", 
                                     font=ctk.CTkFont(family="Roboto", size=26, weight="bold"),
                                     text_color="white")
        self.logo_label.grid(row=0, column=0, padx=20, pady=(40, 5))
        
        self.subtitle_label = ctk.CTkLabel(self.sidebar_frame, text="Email Manager", 
                                           font=ctk.CTkFont(family="Roboto", size=13),
                                           text_color=self.c_text_dim)
        self.subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 30))

        self.start_button = ctk.CTkButton(self.sidebar_frame, text="START AGENT", 
                                          font=ctk.CTkFont(size=14, weight="bold"), 
                                          fg_color=self.c_accent, hover_color=self.c_accent_hover,
                                          corner_radius=8, height=45,
                                          command=self.toggle_agent)
        self.start_button.grid(row=2, column=0, padx=20, pady=10, sticky="ew")

        self.status_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.status_frame.grid(row=3, column=0, padx=20, pady=10)
        
        self.status_dot = ctk.CTkLabel(self.status_frame, text="●", font=ctk.CTkFont(size=18), text_color="gray")
        self.status_dot.pack(side="left", padx=(0, 5))
        
        self.status_label = ctk.CTkLabel(self.status_frame, text="Stopped", 
                                         font=ctk.CTkFont(size=13, weight="bold"), text_color="gray")
        self.status_label.pack(side="left")

        self.batch_summary_label = ctk.CTkLabel(self.sidebar_frame, text="", 
                                                font=ctk.CTkFont(size=12), text_color=self.c_text_dim)
        self.batch_summary_label.grid(row=4, column=0, padx=20, pady=(0, 10))

        self.stats_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.stats_frame.grid(row=5, column=0, padx=20, pady=10, sticky="s")
        
        self.rules_label = ctk.CTkLabel(self.sidebar_frame, text="CUSTOM RULES", 
                                        font=ctk.CTkFont(size=11, weight="bold"), text_color=self.c_text_dim)
        self.rules_label.grid(row=6, column=0, padx=25, pady=(20, 5), sticky="w")
        
        self.rules_textbox = ctk.CTkTextbox(self.sidebar_frame, height=120, 
                                            fg_color="#25262b", text_color="#e9ecef",
                                            font=ctk.CTkFont(size=12), corner_radius=8)
        self.rules_textbox.grid(row=7, column=0, padx=20, pady=(0, 10), sticky="ew")
        self.load_user_rules()
        
        self.save_rules_button = ctk.CTkButton(self.sidebar_frame, text="Save Rules", height=32, 
                                               font=ctk.CTkFont(size=12), fg_color="#343a40", hover_color="#495057",
                                               command=self.save_user_rules)
        self.save_rules_button.grid(row=8, column=0, padx=20, pady=(0, 30), sticky="ew")

        self.importance_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.importance_frame.grid(row=9, column=0, padx=15, pady=20, sticky="ew")
        
        self.processed_label = ctk.CTkLabel(self.stats_frame, text=f"Processed: {len(self.processed_ids)}", text_color=self.c_text_dim)
        self.processed_label.pack()

        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color=self.c_bg_main)
        self.main_frame.grid(row=0, column=1, sticky="nsew")
        self.main_frame.grid_rowconfigure(1, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        self.header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, padx=40, pady=(40, 20), sticky="ew")
        
        self.title_label = ctk.CTkLabel(self.header_frame, text="Live Feed", 
                                        font=ctk.CTkFont(family="Roboto", size=28, weight="bold"), text_color="white")
        self.title_label.pack(side="left")

        self.loading_label = ctk.CTkLabel(self.header_frame, text="Ready", 
                                          font=ctk.CTkFont(size=14), text_color=self.c_accent)
        self.loading_label.pack(side="right")

        self.scrollable_frame = ctk.CTkScrollableFrame(self.main_frame, label_text="", fg_color="transparent")
        self.scrollable_frame.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="nsew")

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
        self.start_button.configure(text="STOP AGENT", fg_color=self.c_stop, hover_color=self.c_stop_hover)
        self.update_sidebar_status("Monitoring", self.c_success)
        
        self.thread = threading.Thread(target=self.background_loop, daemon=True)
        self.thread.start()

    def stop_agent(self):
        self.is_running = False
        self.start_button.configure(text="START AGENT", fg_color=self.c_accent, hover_color=self.c_accent_hover)
        self.update_sidebar_status("Stopped", "gray")
        self.loading_label.configure(text="Agent stopped")

    def background_loop(self):
        while self.is_running:
            try:
                self.update_loading_status("Fetching emails...")
                self.update_sidebar_status("Scanning...", self.c_success)
                self.process_emails()
                
                for i in range(config.CHECK_INTERVAL_SECONDS):
                    if not self.is_running:
                        break
                    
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
                    continue  

                new_emails_count += 1
                self.update_loading_status(f"Analyzing: {email_data.get('subject')[:30]}...")
                
                self.after(0, self.create_pending_card, email_data)
                
                custom_rules = self.rules_textbox.get("1.0", "end-1c")
                analysis = llm_client.analyze_email(email_data, custom_rules)
                
                if analysis.get('is_important'):
                    important_count += 1
                
                self.after(0, self.update_card, e_id, analysis)
                
                self.processed_ids.add(e_id)
                self.after(0, self.save_processed_ids)
            
            if new_emails_count == 0:
                self.update_loading_status("No new emails found")
                self.update_sidebar_status("Idle", "gray")
                self.update_batch_summary("No new emails", "gray")
            elif important_count == 0:
                 self.update_loading_status(f"Done: {new_emails_count} processed. Clean inbox.")
                 self.update_sidebar_status("Idle", "gray")
                 self.update_batch_summary("Done", self.c_success)
                 self.update_importance_display(0)
            else:
                 self.update_loading_status(f"Done: {new_emails_count} processed. {important_count} Important.")
                 self.update_sidebar_status("Active", self.c_success)
                 self.update_batch_summary("", "gray") 
                 self.update_importance_display(important_count)
    
        except Exception as e:
            print(f"Error processing emails: {e}")
            self.update_loading_status(f"Error: {e}")
            self.update_sidebar_status("Error", self.c_stop)
            self.update_batch_summary("Check console/logs", self.c_stop)

    def update_importance_display(self, count):
        for widget in self.importance_frame.winfo_children():
            widget.destroy()
            
        if count == 0:
            container = ctk.CTkFrame(self.importance_frame, fg_color="#2f9e44", corner_radius=12)
            container.pack(fill="x", pady=5)
            
            content_frame = ctk.CTkFrame(container, fg_color="transparent")
            content_frame.pack(padx=15, pady=15, fill="x")
            
            icon = ctk.CTkLabel(content_frame, text="✓", font=ctk.CTkFont(size=28, weight="bold"), text_color="white")
            icon.pack(side="left", padx=(0, 10))
            
            text_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
            text_frame.pack(side="left")
            
            lbl1 = ctk.CTkLabel(text_frame, text="ALL CLEAR", font=ctk.CTkFont(size=14, weight="bold"), text_color="white", justify="left")
            lbl1.pack(anchor="w")
            lbl2 = ctk.CTkLabel(text_frame, text="No important emails", font=ctk.CTkFont(size=11), text_color="white", justify="left")
            lbl2.pack(anchor="w")
            
        else:
            container = ctk.CTkFrame(self.importance_frame, fg_color="#e67700", corner_radius=12)
            container.pack(fill="x", pady=5)
            
            content_frame = ctk.CTkFrame(container, fg_color="transparent")
            content_frame.pack(padx=15, pady=12, fill="x")
            
            count_lbl = ctk.CTkLabel(content_frame, text=str(count), font=ctk.CTkFont(family="Roboto", size=32, weight="bold"), text_color="white")
            count_lbl.pack(side="left", padx=(0, 10))
            
            text_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
            text_frame.pack(side="left")
            
            lbl1 = ctk.CTkLabel(text_frame, text="ACTION NEEDED", font=ctk.CTkFont(size=12, weight="bold"), text_color="white", justify="left")
            lbl1.pack(anchor="w")
            lbl2 = ctk.CTkLabel(text_frame, text="Important Emails", font=ctk.CTkFont(size=11), text_color="white", justify="left")
            lbl2.pack(anchor="w")

    def update_sidebar_status(self, text, color):
        def _update():
            self.status_dot.configure(text_color=color)
            self.status_label.configure(text=text, text_color=color)
        self.after(0, _update)

    def update_batch_summary(self, text, color):
        self.after(0, lambda: self.batch_summary_label.configure(text=text, text_color=color))

    def create_pending_card(self, email_data):
        e_id = email_data.get('id')
        
        card = ctk.CTkFrame(self.scrollable_frame, fg_color=self.c_card_bg, corner_radius=10)
        card.pack(fill="x", padx=10, pady=8)
        
        def on_enter(e): card.configure(fg_color=self.c_card_hover)
        def on_leave(e): card.configure(fg_color=self.c_card_bg)
        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)
        
        card.bind("<Button-1>", lambda event, c=card, eid=e_id: self.toggle_card_expansion(c, eid))
        
        if not hasattr(self, 'active_cards'):
            self.active_cards = {}
        self.active_cards[e_id] = {'card': card}

        card.grid_columnconfigure(1, weight=1)
        
        stripe = ctk.CTkFrame(card, width=4, fg_color="#F08C00", corner_radius=0) 
        stripe.grid(row=0, column=0, rowspan=3, sticky="ns", padx=(0, 10))
        self.active_cards[e_id]['badge'] = stripe

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.grid(row=0, column=1, sticky="nsew", padx=5, pady=12)
        content.grid_columnconfigure(0, weight=1)
        
        header_row = ctk.CTkFrame(content, fg_color="transparent")
        header_row.pack(fill="x")
        
        sender = email_data.get('sender', 'Unknown')
        sender_label = ctk.CTkLabel(header_row, text=sender, font=ctk.CTkFont(family="Roboto", size=13, weight="bold"), 
                                    text_color=self.c_text_main)
        sender_label.pack(side="left")
        
        chevron = ctk.CTkLabel(header_row, text="▼", font=ctk.CTkFont(size=10), text_color="gray")
        chevron.pack(side="right", padx=10)
        self.active_cards[e_id]['chevron'] = chevron

        subject = email_data.get('subject', 'No Subject')
        subject_label = ctk.CTkLabel(content, text=subject, font=ctk.CTkFont(family="Roboto", size=15), 
                                     text_color="white", anchor="w")
        subject_label.pack(fill="x", pady=(2, 5))

        summary_label = ctk.CTkLabel(content, text="• Analyzing content...", text_color="#F08C00", 
                                     font=ctk.CTkFont(size=12, slant="italic"), anchor="w", justify="left")
        summary_label.pack(fill="x")
        self.active_cards[e_id]['summary'] = summary_label

        details_frame = ctk.CTkFrame(card, fg_color="transparent")
        details_frame.grid(row=1, column=1, sticky="ew", padx=(5, 15), pady=(0, 15))
        details_frame.grid_remove() 
        
        body_text = ctk.CTkTextbox(details_frame, height=150, font=ctk.CTkFont(size=13), 
                                   text_color="#ced4da", fg_color="#212529", corner_radius=6)
        body_text.pack(fill="x", pady=(10, 0))
        
        full_body = email_data.get('body', 'No content.')
        body_text.insert("0.0", full_body)
        
        urls = re.findall(r'(https?://\S+)', full_body)
        for url in urls:
            start_index = "1.0"
            while True:
                pos = body_text.search(url, start_index, stopindex="end")
                if not pos: break
                end_pos = f"{pos}+{len(url)}c"
                tag_name = f"url_{hash(url)}_{pos}"
                body_text.tag_add(tag_name, pos, end_pos)
                body_text.tag_config(tag_name, foreground="#339af0", underline=True)
                body_text.tag_bind(tag_name, "<Button-1>", lambda e, u=url: webbrowser.open(u))
                start_index = end_pos
        
        body_text.configure(state="disabled")
        self.active_cards[e_id]['details_frame'] = details_frame

        self.bind_recursive(card, lambda e: self.toggle_card_expansion(card, e_id), exclude_widgets=[body_text])

    def toggle_card_expansion(self, card, e_id):
         if hasattr(self, 'active_cards') and e_id in self.active_cards:
             details_frame = self.active_cards[e_id].get('details_frame')
             chevron = self.active_cards[e_id].get('chevron')
             
             if details_frame:
                 if details_frame.winfo_viewable():
                     details_frame.grid_remove()
                     if chevron: chevron.configure(text="▼")
                 else:
                     details_frame.grid()
                     if chevron: chevron.configure(text="▲")

    def bind_recursive(self, widget, command, exclude_widgets=None):
        if exclude_widgets and widget in exclude_widgets:
            return
            
        try:
            widget.bind("<Button-1>", command)
        except:
            pass 
            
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
        color = self.c_success if is_important else "#495057" 
        
        if 'badge' in widgets:
            widgets['badge'].configure(fg_color=color)
        
        if 'summary' in widgets:
            summary = analysis.get('summary', 'No summary available.')
            widgets['summary'].configure(text=summary, text_color="gray80" if not is_important else "white", font=ctk.CTkFont(size=12))

if __name__ == "__main__":
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")
    
    app = App()
    app.mainloop()
