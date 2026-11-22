#!/usr/bin/env python3
"""
MCP Server for Browser Automation (Playwright)

Provides web automation capabilities for filling job applications.

Usage:
  python mcp-servers/browser/server.py

Installation:
  pip install playwright mcp
  playwright install chromium
"""

import asyncio
from typing import Dict, List, Optional, Any
import os
import json
from pathlib import Path

try:
    from playwright.async_api import async_playwright, Browser, Page, TimeoutError
    from mcp.server import Server
    from mcp.types import Tool, TextContent
except ImportError:
    print("Error: playwright or mcp not installed")
    print("Run: pip install playwright mcp && playwright install chromium")
    exit(1)


class BrowserServer:
    """MCP Server for browser automation"""

    def __init__(self):
        self.server = Server("browser-server")
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.headless = os.getenv("BROWSER_HEADLESS", "true").lower() == "true"

        # Register tools
        self.register_tools()

    def register_tools(self):
        """Register MCP tools"""

        @self.server.tool()
        async def navigate(url: str, wait_for: str = "load") -> Dict:
            """
            Navigate to a URL

            Args:
                url: URL to navigate to
                wait_for: Wait state (load, domcontentloaded, networkidle)

            Returns:
                Status dictionary with page title
            """
            try:
                await self._ensure_browser()
                await self.page.goto(url, wait_until=wait_for)
                title = await self.page.title()

                return {
                    'status': 'success',
                    'url': self.page.url,
                    'title': title
                }
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def fill_form(fields: List[Dict[str, str]]) -> Dict:
            """
            Fill form fields on current page

            Args:
                fields: List of {selector, value} dictionaries

            Returns:
                Status with number of fields filled
            """
            try:
                await self._ensure_browser()
                filled = 0
                errors = []

                for field in fields:
                    selector = field.get('selector')
                    value = field.get('value')

                    if not selector or value is None:
                        continue

                    try:
                        # Try different input methods
                        element = await self.page.wait_for_selector(selector, timeout=5000)

                        # Clear existing value
                        await element.fill('')

                        # Type new value
                        await element.type(value, delay=50)  # Natural typing speed
                        filled += 1

                    except Exception as e:
                        errors.append({
                            'selector': selector,
                            'error': str(e)
                        })

                return {
                    'status': 'success',
                    'filled': filled,
                    'total': len(fields),
                    'errors': errors
                }
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def click_element(selector: str, wait_for_navigation: bool = False) -> Dict:
            """
            Click an element

            Args:
                selector: CSS selector for element
                wait_for_navigation: Wait for page navigation after click

            Returns:
                Status dictionary
            """
            try:
                await self._ensure_browser()

                element = await self.page.wait_for_selector(selector, timeout=10000)

                if wait_for_navigation:
                    async with self.page.expect_navigation():
                        await element.click()
                else:
                    await element.click()

                return {
                    'status': 'success',
                    'message': f'Clicked {selector}'
                }
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def select_dropdown(selector: str, value: str) -> Dict:
            """
            Select option from dropdown

            Args:
                selector: CSS selector for select element
                value: Value or label to select

            Returns:
                Status dictionary
            """
            try:
                await self._ensure_browser()

                # Try selecting by value first, then by label
                try:
                    await self.page.select_option(selector, value=value)
                except:
                    await self.page.select_option(selector, label=value)

                return {
                    'status': 'success',
                    'message': f'Selected "{value}" in {selector}'
                }
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def upload_file(selector: str, file_path: str) -> Dict:
            """
            Upload file to file input

            Args:
                selector: CSS selector for file input
                file_path: Path to file to upload

            Returns:
                Status dictionary
            """
            try:
                await self._ensure_browser()

                if not Path(file_path).exists():
                    return {
                        'status': 'error',
                        'message': f'File not found: {file_path}'
                    }

                await self.page.set_input_files(selector, file_path)

                return {
                    'status': 'success',
                    'message': f'Uploaded {file_path}'
                }
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def screenshot(
            path: Optional[str] = None,
            full_page: bool = False
        ) -> Dict:
            """
            Take screenshot of current page

            Args:
                path: Path to save screenshot (optional, returns base64 if None)
                full_page: Capture full scrollable page

            Returns:
                Status with path or base64 data
            """
            try:
                await self._ensure_browser()

                if path:
                    await self.page.screenshot(path=path, full_page=full_page)
                    return {
                        'status': 'success',
                        'path': path
                    }
                else:
                    screenshot_bytes = await self.page.screenshot(full_page=full_page)
                    import base64
                    return {
                        'status': 'success',
                        'data': base64.b64encode(screenshot_bytes).decode('utf-8')
                    }
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def extract_text(selector: Optional[str] = None) -> Dict:
            """
            Extract text content from page or element

            Args:
                selector: CSS selector (optional, extracts from body if None)

            Returns:
                Extracted text content
            """
            try:
                await self._ensure_browser()

                if selector:
                    element = await self.page.wait_for_selector(selector, timeout=5000)
                    text = await element.inner_text()
                else:
                    text = await self.page.inner_text('body')

                return {
                    'status': 'success',
                    'text': text
                }
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def wait_for_element(
            selector: str,
            timeout: int = 30000,
            state: str = "visible"
        ) -> Dict:
            """
            Wait for element to appear

            Args:
                selector: CSS selector
                timeout: Timeout in milliseconds
                state: Element state (visible, attached, hidden)

            Returns:
                Status when element is ready
            """
            try:
                await self._ensure_browser()

                await self.page.wait_for_selector(
                    selector,
                    timeout=timeout,
                    state=state
                )

                return {
                    'status': 'success',
                    'message': f'Element {selector} is {state}'
                }
            except TimeoutError:
                return {
                    'status': 'timeout',
                    'message': f'Element {selector} did not become {state} within {timeout}ms'
                }
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def execute_javascript(script: str) -> Dict:
            """
            Execute JavaScript on page

            Args:
                script: JavaScript code to execute

            Returns:
                Result of script execution
            """
            try:
                await self._ensure_browser()

                result = await self.page.evaluate(script)

                return {
                    'status': 'success',
                    'result': result
                }
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def get_cookies() -> List[Dict]:
            """
            Get all cookies for current domain

            Returns:
                List of cookie dictionaries
            """
            try:
                await self._ensure_browser()
                cookies = await self.page.context.cookies()
                return cookies
            except Exception as e:
                return [{'error': str(e)}]

        @self.server.tool()
        async def set_cookies(cookies: List[Dict]) -> Dict:
            """
            Set cookies for current domain

            Args:
                cookies: List of cookie dictionaries

            Returns:
                Status dictionary
            """
            try:
                await self._ensure_browser()
                await self.page.context.add_cookies(cookies)
                return {
                    'status': 'success',
                    'message': f'Set {len(cookies)} cookies'
                }
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def close_browser() -> Dict:
            """
            Close browser and cleanup

            Returns:
                Status dictionary
            """
            try:
                if self.browser:
                    await self.browser.close()
                    self.browser = None
                    self.page = None

                if self.playwright:
                    await self.playwright.stop()
                    self.playwright = None

                return {
                    'status': 'success',
                    'message': 'Browser closed'
                }
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

    async def _ensure_browser(self):
        """Ensure browser is launched and page is ready"""
        if not self.playwright:
            self.playwright = await async_playwright().start()

        if not self.browser:
            self.browser = await self.playwright.chromium.launch(
                headless=self.headless,
                args=['--disable-blink-features=AutomationControlled']  # Anti-detection
            )

        if not self.page:
            context = await self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            )
            self.page = await context.new_page()

    async def run(self):
        """Run the MCP server"""
        async with self.server:
            await self.server.run()


def main():
    """Entry point"""
    server = BrowserServer()
    asyncio.run(server.run())


if __name__ == "__main__":
    main()
