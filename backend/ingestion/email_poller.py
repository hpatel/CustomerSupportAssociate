import os
import imaplib
import email
from email.header import decode_header
import time
from config import settings
from queue_manager import QueueManager

class EmailPoller:
    """Connects to IMAP server, safely fetches unread emails, and drops them into Redis queue."""
    def __init__(self):
        self.host = settings.IMAP_SERVER
        self.port = settings.IMAP_PORT
        self.user = settings.IMAP_USER
        self.password = settings.IMAP_PASSWORD

    def connect(self):
        if not self.host or not self.user or not self.password:
            print("WARNING: IMAP credentials missing. Email poller skipped.")
            return None
            
        try:
            mail = imaplib.IMAP4_SSL(self.host, self.port)
            mail.login(self.user, self.password)
            return mail
        except Exception as e:
            print(f"FAILED to connect to IMAP server: {e}")
            return None

    def _decode_string(self, text, encoding):
        if isinstance(text, bytes):
            return text.decode(encoding or 'utf-8', errors='ignore')
        return text

    def poll_unread(self):
        mail = self.connect()
        if not mail:
            return

        try:
            mail.select("inbox")
            status, messages = mail.search(None, "UNSEEN")
            if status != "OK" or not messages[0]:
                return
                
            msg_nums = messages[0].split()
            for num in msg_nums:
                status, msg_data = mail.fetch(num, "(RFC822)")
                if status != "OK":
                    continue
                    
                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        msg = email.message_from_bytes(response_part[1])
                        
                        # Extract Subject
                        subject, encoding = decode_header(msg["Subject"])[0]
                        subject = self._decode_string(subject, encoding)
                        
                        # Extract Sender
                        sender = msg.get("From", "")
                        
                        # Extract Body
                        body = ""
                        if msg.is_multipart():
                            for part in msg.walk():
                                content_type = part.get_content_type()
                                if content_type == "text/plain":
                                    body += part.get_payload(decode=True).decode('utf-8', errors='ignore')
                        else:
                            body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
                            
                        # Dump directly to queue
                        QueueManager.push_email_task(sender=sender, subject=subject, body=body)

        except Exception as e:
            print(f"Error while polling: {e}")
        finally:
            mail.close()
            mail.logout()

# In a real environment, this would run as a Celery beat worker or asyncio task loop.
def start_polling_loop(interval_sec=60):
    poller = EmailPoller()
    print("Starting IMAP Poller Loop...")
    while True:
        poller.poll_unread()
        time.sleep(interval_sec)
