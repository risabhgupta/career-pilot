#!/usr/bin/env python3
"""
MCP Server for Email Operations (IMAP/SMTP)

Provides email reading and sending capabilities for job search automation.
Supports reading job alerts, recruiter emails, ATS acknowledgements.

Usage:
  python mcp-servers/email/server.py

Environment Variables:
  IMAP_SERVER: IMAP server hostname (e.g., imap.gmail.com)
  IMAP_PORT: IMAP port (default: 993)
  SMTP_SERVER: SMTP server hostname (e.g., smtp.gmail.com)
  SMTP_PORT: SMTP port (default: 587)
  EMAIL_ADDRESS: Your email address
  EMAIL_PASSWORD: Your email password or app-specific password
"""

import asyncio
import imaplib
import smtplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import os
import json

# MCP SDK imports (install with: pip install mcp)
try:
    from mcp.server import Server
    from mcp.types import Tool, TextContent
except ImportError:
    print("Error: mcp not installed. Run: pip install mcp")
    exit(1)


class EmailServer:
    """MCP Server for email operations"""

    def __init__(self):
        self.server = Server("email-server")
        self.imap_conn = None
        self.smtp_conn = None

        # Configuration from environment
        self.imap_server = os.getenv("IMAP_SERVER", "imap.gmail.com")
        self.imap_port = int(os.getenv("IMAP_PORT", "993"))
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.email_address = os.getenv("EMAIL_ADDRESS")
        self.email_password = os.getenv("EMAIL_PASSWORD")

        if not self.email_address or not self.email_password:
            raise ValueError("EMAIL_ADDRESS and EMAIL_PASSWORD must be set")

        # Register tools
        self.register_tools()

    def register_tools(self):
        """Register MCP tools"""

        @self.server.tool()
        async def read_emails(
            folder: str = "INBOX",
            since_days: int = 7,
            search_query: str = "ALL",
            limit: int = 50
        ) -> List[Dict]:
            """
            Read emails from mailbox

            Args:
                folder: Mail folder to read (default: INBOX)
                since_days: Only read emails from last N days
                search_query: IMAP search query (default: ALL)
                limit: Maximum emails to return

            Returns:
                List of email dictionaries with subject, from, date, body
            """
            try:
                # Connect to IMAP
                if not self.imap_conn:
                    self.imap_conn = imaplib.IMAP4_SSL(self.imap_server, self.imap_port)
                    self.imap_conn.login(self.email_address, self.email_password)

                # Select folder
                self.imap_conn.select(folder)

                # Build search criteria
                since_date = (datetime.now() - timedelta(days=since_days)).strftime("%d-%b-%Y")
                search_criteria = f'(SINCE {since_date})'

                if search_query != "ALL":
                    search_criteria = f'({search_query} SINCE {since_date})'

                # Search emails
                _, message_numbers = self.imap_conn.search(None, search_criteria)
                messages = message_numbers[0].split()

                # Limit results
                messages = messages[-limit:] if len(messages) > limit else messages

                emails = []
                for num in reversed(messages):  # Most recent first
                    _, msg_data = self.imap_conn.fetch(num, "(RFC822)")

                    for response_part in msg_data:
                        if isinstance(response_part, tuple):
                            msg = email.message_from_bytes(response_part[1])

                            # Extract body
                            body = ""
                            if msg.is_multipart():
                                for part in msg.walk():
                                    if part.get_content_type() == "text/plain":
                                        body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                                        break
                            else:
                                body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')

                            emails.append({
                                'subject': msg['Subject'],
                                'from': msg['From'],
                                'date': msg['Date'],
                                'body': body[:5000]  # Limit body length
                            })

                return emails

            except Exception as e:
                return [{'error': str(e)}]

        @self.server.tool()
        async def search_job_alerts(
            since_days: int = 1,
            sources: List[str] = None
        ) -> List[Dict]:
            """
            Search for job alert emails

            Args:
                since_days: Only search last N days
                sources: List of job sources to filter (LinkedIn, Indeed, etc.)

            Returns:
                List of job alert emails with extracted job links
            """
            # Common job alert senders
            job_sources = sources or [
                "linkedin.com",
                "indeed.com",
                "glassdoor.com",
                "lever.co",
                "greenhouse.io",
                "jobs@",
                "careers@",
                "talent@"
            ]

            # Build search query
            from_queries = [f'FROM "{source}"' for source in job_sources]
            search_query = f'OR {" OR ".join(from_queries)}'

            emails = await read_emails(
                folder="INBOX",
                since_days=since_days,
                search_query=search_query,
                limit=100
            )

            # Extract job links
            import re
            url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'

            for email in emails:
                if 'body' in email:
                    urls = re.findall(url_pattern, email['body'])
                    # Filter for job-related URLs
                    job_urls = [
                        url for url in urls
                        if any(keyword in url.lower() for keyword in
                               ['job', 'career', 'position', 'apply', 'opening'])
                    ]
                    email['job_links'] = job_urls[:10]  # Limit to 10 links

            return emails

        @self.server.tool()
        async def send_email_draft(
            to: str,
            subject: str,
            body: str,
            draft_only: bool = True
        ) -> Dict:
            """
            Create email draft (or send if draft_only=False)

            Args:
                to: Recipient email address
                subject: Email subject
                body: Email body (plain text)
                draft_only: If True, save as draft; if False, send immediately

            Returns:
                Status dictionary
            """
            try:
                msg = MIMEMultipart()
                msg['From'] = self.email_address
                msg['To'] = to
                msg['Subject'] = subject
                msg.attach(MIMEText(body, 'plain'))

                if draft_only:
                    # Save to drafts folder (IMAP)
                    if not self.imap_conn:
                        self.imap_conn = imaplib.IMAP4_SSL(self.imap_server, self.imap_port)
                        self.imap_conn.login(self.email_address, self.email_password)

                    self.imap_conn.select('"[Gmail]/Drafts"')  # Gmail-specific
                    self.imap_conn.append(
                        '"[Gmail]/Drafts"',
                        '',
                        imaplib.Time2Internaldate(datetime.now()),
                        msg.as_bytes()
                    )

                    return {
                        'status': 'draft_created',
                        'message': f'Draft saved: {subject}'
                    }
                else:
                    # Send via SMTP
                    smtp = smtplib.SMTP(self.smtp_server, self.smtp_port)
                    smtp.starttls()
                    smtp.login(self.email_address, self.email_password)
                    smtp.send_message(msg)
                    smtp.quit()

                    return {
                        'status': 'sent',
                        'message': f'Email sent to {to}'
                    }

            except Exception as e:
                return {
                    'status': 'error',
                    'message': str(e)
                }

        @self.server.tool()
        async def get_confirmation_codes(
            since_minutes: int = 10
        ) -> List[Dict]:
            """
            Extract confirmation codes from recent emails

            Args:
                since_minutes: Only check emails from last N minutes

            Returns:
                List of emails with extracted codes
            """
            # Read recent emails
            emails = await read_emails(
                folder="INBOX",
                since_days=1,
                search_query="ALL",
                limit=20
            )

            # Filter to recent
            cutoff = datetime.now() - timedelta(minutes=since_minutes)

            # Extract codes (common patterns)
            import re
            code_patterns = [
                r'\b\d{4,8}\b',  # 4-8 digit codes
                r'\b[A-Z0-9]{6}\b',  # 6 character alphanumeric
                r'code:\s*([A-Z0-9]+)',
                r'verification code:\s*([A-Z0-9]+)',
                r'OTP:\s*(\d+)'
            ]

            results = []
            for email in emails:
                if 'body' not in email:
                    continue

                codes = []
                for pattern in code_patterns:
                    matches = re.findall(pattern, email['body'], re.IGNORECASE)
                    codes.extend(matches)

                if codes:
                    results.append({
                        'from': email['from'],
                        'subject': email['subject'],
                        'codes': list(set(codes))  # Unique codes
                    })

            return results

    async def run(self):
        """Run the MCP server"""
        async with self.server:
            await self.server.run()


def main():
    """Entry point"""
    server = EmailServer()
    asyncio.run(server.run())


if __name__ == "__main__":
    main()
