# MCP Servers for Career Pilot

Model Context Protocol (MCP) servers providing job search automation capabilities.

## Overview

This directory contains 4 MCP servers that enable the career-pilot to interact with external services:

1. **Email** - Read job alerts, send drafts, extract confirmation codes
2. **Browser** - Automate web forms, fill applications, capture screenshots
3. **Vault** - Securely store and retrieve credentials (1Password/Bitwarden)
4. **Job Boards** - Search jobs across multiple platforms (Indeed, LinkedIn, Greenhouse, Lever)

## Installation

### Prerequisites

```bash
# Install Python dependencies
pip install mcp playwright aiohttp

# Install Playwright browsers
playwright install chromium

# Install vault CLIs (choose one)
brew install 1password-cli              # For 1Password
npm install -g @bitwarden/cli           # For Bitwarden
```

### Configuration

Each server requires specific environment variables:

#### Email Server

```bash
export IMAP_SERVER=imap.gmail.com
export IMAP_PORT=993
export SMTP_SERVER=smtp.gmail.com
export SMTP_PORT=587
export EMAIL_ADDRESS=your@email.com
export EMAIL_PASSWORD=app_specific_password  # Not your regular password!
```

**Gmail Setup:**

1. Enable 2-factor authentication
2. Generate app-specific password: https://myaccount.google.com/apppasswords
3. Use app password (not your regular Gmail password)

#### Browser Server

```bash
export BROWSER_HEADLESS=true  # Set to false for debugging
```

#### Vault Server

**For 1Password:**

```bash
export VAULT_TYPE=1password
# No session needed if using CLI interactively
```

**For Bitwarden:**

```bash
export VAULT_TYPE=bitwarden
export BW_SESSION=$(bw login --raw)
```

#### Job Boards Server

```bash
# Optional: Adzuna API (free tier available)
export ADZUNA_APP_ID=your_app_id
export ADZUNA_APP_KEY=your_app_key

# Sign up: https://developer.adzuna.com/
```

## Usage

### Running Servers Standalone

Each server can run independently:

```bash
# Email server
python mcp-servers/email/server.py

# Browser server
python mcp-servers/browser/server.py

# Vault server
python mcp-servers/vault/server.py

# Job boards server
python mcp-servers/job-boards/server.py
```

### Integration with Claude Desktop

Add to your Claude Desktop MCP configuration (`~/Library/Application Support/Claude/claude_desktop_config.json` on macOS):

```json
{
  "mcpServers": {
    "email": {
      "command": "python",
      "args": ["/path/to/career-pilot/mcp-servers/email/server.py"],
      "env": {
        "IMAP_SERVER": "imap.gmail.com",
        "SMTP_SERVER": "smtp.gmail.com",
        "EMAIL_ADDRESS": "your@email.com",
        "EMAIL_PASSWORD": "your_app_password"
      }
    },
    "browser": {
      "command": "python",
      "args": ["/path/to/career-pilot/mcp-servers/browser/server.py"],
      "env": {
        "BROWSER_HEADLESS": "true"
      }
    },
    "vault": {
      "command": "python",
      "args": ["/path/to/career-pilot/mcp-servers/vault/server.py"],
      "env": {
        "VAULT_TYPE": "1password"
      }
    },
    "job-boards": {
      "command": "python",
      "args": ["/path/to/career-pilot/mcp-servers/job-boards/server.py"],
      "env": {
        "ADZUNA_APP_ID": "your_id",
        "ADZUNA_APP_KEY": "your_key"
      }
    }
  }
}
```

## Server Details

### Email Server

**Tools:**

- `read_emails()` - Read emails from IMAP mailbox
- `search_job_alerts()` - Find job alerts from LinkedIn, Indeed, Glassdoor
- `send_email_draft()` - Create email draft (requires owner approval)
- `get_confirmation_codes()` - Extract OTP/verification codes

**Use Cases:**

- Monitor job alert emails
- Extract application confirmation codes
- Send follow-up emails (draft mode)
- Track responses from recruiters

### Browser Server

**Tools:**

- `navigate()` - Open URL in browser
- `fill_form()` - Fill application form fields
- `click_element()` - Click buttons, links
- `select_dropdown()` - Select dropdown options
- `upload_file()` - Upload resume/documents
- `screenshot()` - Capture page screenshot
- `extract_text()` - Extract page content
- `wait_for_element()` - Wait for page load
- `execute_javascript()` - Run custom JS
- `get_cookies()` / `set_cookies()` - Manage cookies

**Use Cases:**

- Fill job application forms
- Navigate multi-step applications
- Handle dynamic web pages
- Capture confirmation pages
- Manage session cookies

### Vault Server

**Tools:**

- `store_credential()` - Save username/password
- `retrieve_credential()` - Get credential by domain
- `list_credentials()` - Show stored items
- `generate_password()` - Create strong password
- `delete_credential()` - Remove stored item

**Supported:**

- 1Password CLI
- Bitwarden CLI

**Use Cases:**

- Store job site logins
- Auto-fill credentials on application forms
- Generate secure passwords for new accounts
- Manage multiple job board accounts

### Job Boards Server

**Tools:**

- `search_jobs()` - Search across multiple boards
- `get_job_details()` - Fetch full job posting
- `search_greenhouse()` - Search company's Greenhouse jobs
- `search_lever()` - Search company's Lever jobs

**Supported Sources:**

- Greenhouse API (public)
- Lever API (public)
- Adzuna API (requires free API key)

**Use Cases:**

- Discover new job postings
- Track company job boards
- Aggregate opportunities
- Monitor specific companies

## Security Best Practices

### Email

- ✅ Use app-specific passwords (not main password)
- ✅ Enable 2FA on email account
- ✅ Draft-only mode by default (no auto-sending)
- ❌ Never commit passwords to git

### Browser

- ✅ Runs in isolated browser context
- ✅ Anti-detection measures enabled
- ✅ Respects robots.txt
- ⚠️ Use headless mode in production

### Vault

- ✅ Credentials never logged or cached
- ✅ Uses system keychain for CLI auth
- ✅ Short-lived sessions
- ❌ Never store vault passwords in environment permanently

### Job Boards

- ✅ Respects API rate limits
- ✅ No scraping (uses public APIs only)
- ✅ Caches results to minimize requests

## Troubleshooting

### Email Server

**Problem:** Authentication failed

- **Solution:** Use app-specific password, not regular password
- **Gmail:** https://myaccount.google.com/apppasswords
- **Outlook:** https://account.live.com/proofs/AppPassword

**Problem:** Can't read emails

- **Solution:** Enable IMAP in email settings
- **Gmail:** Settings → Forwarding and POP/IMAP → Enable IMAP

### Browser Server

**Problem:** Browser fails to launch

- **Solution:** Run `playwright install chromium`
- **Check:** Ensure no other browser processes running

**Problem:** Element not found

- **Solution:** Increase timeout or wait for page load
- **Debug:** Set `BROWSER_HEADLESS=false` to see what's happening

### Vault Server

**Problem:** CLI not found

- **Solution:** Install 1Password CLI or Bitwarden CLI
- **1Password:** `brew install 1password-cli`
- **Bitwarden:** `npm install -g @bitwarden/cli`

**Problem:** Session expired

- **Solution:** Re-authenticate with CLI
- **1Password:** `eval $(op signin)`
- **Bitwarden:** `export BW_SESSION=$(bw unlock --raw)`

### Job Boards Server

**Problem:** No results returned

- **Solution:** Check API keys are set correctly
- **Adzuna:** Sign up for free tier at https://developer.adzuna.com/

**Problem:** Rate limit exceeded

- **Solution:** Reduce search frequency, cache results

## Development

### Adding New Tools

Each server follows this pattern:

```python
@self.server.tool()
async def your_tool_name(param: str) -> Dict:
    """
    Tool description

    Args:
        param: Parameter description

    Returns:
        Result dictionary
    """
    try:
        # Your implementation
        return {'status': 'success', 'data': result}
    except Exception as e:
        return {'status': 'error', 'message': str(e)}
```

### Testing

Run servers locally to test:

```bash
# Test email server
python mcp-servers/email/server.py

# In another terminal, test with MCP inspector (if available)
mcp inspect email
```

## Limitations

### Email

- IMAP/SMTP only (no Exchange/Office 365 native)
- Text emails only (no HTML parsing yet)
- Draft mode only (no direct sending without approval)

### Browser

- Chromium only (Firefox/Safari not supported)
- No CAPTCHA solving (escalates to owner)
- Single page context (no multi-tab yet)

### Vault

- CLI-based only (no native API integration)
- 1Password and Bitwarden only
- Requires CLI tools installed

### Job Boards

- Limited to public APIs
- No LinkedIn Jobs API (uses guest search instead)
- Indeed/Glassdoor require scraping (not included)

## Roadmap

### v0.4.0

- [ ] Email: HTML parsing, attachment support
- [ ] Browser: Multi-tab support, proxy configuration
- [ ] Vault: Native API integration (no CLI dependency)
- [ ] Job Boards: More sources (Indeed RSS, LinkedIn guest, Wellfound)

### v0.5.0

- [ ] Error retry logic with exponential backoff
- [ ] Telemetry and usage analytics
- [ ] Performance optimizations (connection pooling, caching)
- [ ] Additional vault providers (LastPass, Dashlane)

## Support

- **Issues:** https://github.com/risabhgupta/career-pilot/issues
- **Documentation:** See main repo README
- **MCP Specification:** https://modelcontextprotocol.io

---

**Version:** 0.3.0
**Last Updated:** 2026-11-23
