#!/usr/bin/env python3
"""
MCP Server for Password Vault Operations

Provides secure credential storage and retrieval.
Supports 1Password CLI and Bitwarden CLI.

Usage:
  python mcp-servers/vault/server.py

Environment Variables:
  VAULT_TYPE: 1password or bitwarden (default: 1password)
  OP_SESSION: 1Password session token (for 1Password)
  BW_SESSION: Bitwarden session token (for Bitwarden)

Prerequisites:
  1Password CLI: brew install 1password-cli
  Bitwarden CLI: npm install -g @bitwarden/cli
"""

import asyncio
import subprocess
import json
import os
from typing import Dict, List, Optional
import secrets
import string

try:
    from mcp.server import Server
    from mcp.types import Tool, TextContent
except ImportError:
    print("Error: mcp not installed. Run: pip install mcp")
    exit(1)


class VaultServer:
    """MCP Server for vault operations"""

    def __init__(self):
        self.server = Server("vault-server")
        self.vault_type = os.getenv("VAULT_TYPE", "1password").lower()

        # Check if CLI is available
        if self.vault_type == "1password":
            self._check_cli("op", "1Password CLI not found. Install: brew install 1password-cli")
        elif self.vault_type == "bitwarden":
            self._check_cli("bw", "Bitwarden CLI not found. Install: npm install -g @bitwarden/cli")
        else:
            raise ValueError(f"Unknown vault type: {self.vault_type}")

        # Register tools
        self.register_tools()

    def _check_cli(self, command: str, error_msg: str):
        """Check if CLI tool is available"""
        try:
            subprocess.run([command, "--version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            print(error_msg)
            exit(1)

    def register_tools(self):
        """Register MCP tools"""

        @self.server.tool()
        async def store_credential(
            name: str,
            username: str,
            password: str,
            url: Optional[str] = None,
            notes: Optional[str] = None
        ) -> Dict:
            """
            Store credential in vault

            Args:
                name: Credential name/title
                username: Username or email
                password: Password
                url: Associated URL (optional)
                notes: Additional notes (optional)

            Returns:
                Status dictionary with credential ID
            """
            try:
                if self.vault_type == "1password":
                    return await self._store_1password(name, username, password, url, notes)
                elif self.vault_type == "bitwarden":
                    return await self._store_bitwarden(name, username, password, url, notes)
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def retrieve_credential(query: str) -> Dict:
            """
            Retrieve credential from vault

            Args:
                query: Search query (name, URL, or domain)

            Returns:
                Credential dictionary with username and password
            """
            try:
                if self.vault_type == "1password":
                    return await self._retrieve_1password(query)
                elif self.vault_type == "bitwarden":
                    return await self._retrieve_bitwarden(query)
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def list_credentials(filter_url: Optional[str] = None) -> List[Dict]:
            """
            List all credentials in vault

            Args:
                filter_url: Filter by URL/domain (optional)

            Returns:
                List of credential summaries (no passwords)
            """
            try:
                if self.vault_type == "1password":
                    return await self._list_1password(filter_url)
                elif self.vault_type == "bitwarden":
                    return await self._list_bitwarden(filter_url)
            except Exception as e:
                return [{'error': str(e)}]

        @self.server.tool()
        async def generate_password(
            length: int = 20,
            include_symbols: bool = True,
            include_numbers: bool = True
        ) -> Dict:
            """
            Generate secure random password

            Args:
                length: Password length (default 20)
                include_symbols: Include special characters
                include_numbers: Include numbers

            Returns:
                Generated password
            """
            try:
                chars = string.ascii_letters
                if include_numbers:
                    chars += string.digits
                if include_symbols:
                    chars += "!@#$%^&*()-_=+[]{}|;:,.<>?"

                password = ''.join(secrets.choice(chars) for _ in range(length))

                return {
                    'status': 'success',
                    'password': password,
                    'length': length
                }
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def delete_credential(credential_id: str) -> Dict:
            """
            Delete credential from vault

            Args:
                credential_id: ID of credential to delete

            Returns:
                Status dictionary
            """
            try:
                if self.vault_type == "1password":
                    return await self._delete_1password(credential_id)
                elif self.vault_type == "bitwarden":
                    return await self._delete_bitwarden(credential_id)
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

    # 1Password implementations
    async def _store_1password(self, name: str, username: str, password: str,
                               url: Optional[str], notes: Optional[str]) -> Dict:
        """Store credential in 1Password"""
        cmd = [
            "op", "item", "create",
            "--category", "login",
            "--title", name,
            f"username={username}",
            f"password={password}"
        ]

        if url:
            cmd.append(f"url={url}")
        if notes:
            cmd.extend(["--notes", notes])

        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            # Parse output to get ID
            output = json.loads(result.stdout)
            return {
                'status': 'success',
                'id': output.get('id'),
                'name': name
            }
        else:
            return {
                'status': 'error',
                'message': result.stderr
            }

    async def _retrieve_1password(self, query: str) -> Dict:
        """Retrieve credential from 1Password"""
        cmd = ["op", "item", "get", query, "--format", "json"]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            item = json.loads(result.stdout)

            # Extract username and password from fields
            username = None
            password = None

            for field in item.get('fields', []):
                if field.get('id') == 'username':
                    username = field.get('value')
                elif field.get('id') == 'password':
                    password = field.get('value')

            return {
                'status': 'success',
                'id': item.get('id'),
                'name': item.get('title'),
                'username': username,
                'password': password,
                'url': item.get('urls', [{}])[0].get('href') if item.get('urls') else None
            }
        else:
            return {
                'status': 'error',
                'message': f'Credential not found: {query}'
            }

    async def _list_1password(self, filter_url: Optional[str]) -> List[Dict]:
        """List credentials in 1Password"""
        cmd = ["op", "item", "list", "--categories", "login", "--format", "json"]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            items = json.loads(result.stdout)

            credentials = []
            for item in items:
                if filter_url and filter_url not in str(item.get('urls', [])):
                    continue

                credentials.append({
                    'id': item.get('id'),
                    'name': item.get('title'),
                    'url': item.get('urls', [{}])[0].get('href') if item.get('urls') else None
                })

            return credentials
        else:
            return [{'error': result.stderr}]

    async def _delete_1password(self, credential_id: str) -> Dict:
        """Delete credential from 1Password"""
        cmd = ["op", "item", "delete", credential_id]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            return {
                'status': 'success',
                'message': f'Deleted credential {credential_id}'
            }
        else:
            return {
                'status': 'error',
                'message': result.stderr
            }

    # Bitwarden implementations
    async def _store_bitwarden(self, name: str, username: str, password: str,
                               url: Optional[str], notes: Optional[str]) -> Dict:
        """Store credential in Bitwarden"""
        item = {
            "type": 1,  # Login type
            "name": name,
            "login": {
                "username": username,
                "password": password
            }
        }

        if url:
            item["login"]["uris"] = [{"uri": url}]
        if notes:
            item["notes"] = notes

        # Create item via CLI
        cmd = ["bw", "create", "item", json.dumps(item)]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            output = json.loads(result.stdout)
            return {
                'status': 'success',
                'id': output.get('id'),
                'name': name
            }
        else:
            return {
                'status': 'error',
                'message': result.stderr
            }

    async def _retrieve_bitwarden(self, query: str) -> Dict:
        """Retrieve credential from Bitwarden"""
        cmd = ["bw", "get", "item", query]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            item = json.loads(result.stdout)
            login = item.get('login', {})

            return {
                'status': 'success',
                'id': item.get('id'),
                'name': item.get('name'),
                'username': login.get('username'),
                'password': login.get('password'),
                'url': login.get('uris', [{}])[0].get('uri') if login.get('uris') else None
            }
        else:
            return {
                'status': 'error',
                'message': f'Credential not found: {query}'
            }

    async def _list_bitwarden(self, filter_url: Optional[str]) -> List[Dict]:
        """List credentials in Bitwarden"""
        cmd = ["bw", "list", "items"]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            items = json.loads(result.stdout)

            credentials = []
            for item in items:
                if item.get('type') != 1:  # Only login items
                    continue

                login = item.get('login', {})
                url = login.get('uris', [{}])[0].get('uri') if login.get('uris') else None

                if filter_url and filter_url not in str(url):
                    continue

                credentials.append({
                    'id': item.get('id'),
                    'name': item.get('name'),
                    'url': url
                })

            return credentials
        else:
            return [{'error': result.stderr}]

    async def _delete_bitwarden(self, credential_id: str) -> Dict:
        """Delete credential from Bitwarden"""
        cmd = ["bw", "delete", "item", credential_id]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            return {
                'status': 'success',
                'message': f'Deleted credential {credential_id}'
            }
        else:
            return {
                'status': 'error',
                'message': result.stderr
            }

    async def run(self):
        """Run the MCP server"""
        async with self.server:
            await self.server.run()


def main():
    """Entry point"""
    server = VaultServer()
    asyncio.run(server.run())


if __name__ == "__main__":
    main()
