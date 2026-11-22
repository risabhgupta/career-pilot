#!/usr/bin/env python3
"""
MCP Server for Job Board APIs

Aggregates job postings from multiple sources.

Usage:
  python mcp-servers/job-boards/server.py

Note: Most job boards require API keys or use rate-limited public endpoints.
This server uses publicly available methods where possible.
"""

import asyncio
import aiohttp
from typing import Dict, List, Optional
import os
from datetime import datetime, timedelta

try:
    from mcp.server import Server
    from mcp.types import Tool, TextContent
except ImportError:
    print("Error: mcp not installed. Run: pip install mcp aiohttp")
    exit(1)


class JobBoardsServer:
    """MCP Server for job board aggregation"""

    def __init__(self):
        self.server = Server("job-boards-server")
        self.session: Optional[aiohttp.ClientSession] = None

        # API keys from environment (optional)
        self.adzuna_app_id = os.getenv("ADZUNA_APP_ID")
        self.adzuna_app_key = os.getenv("ADZUNA_APP_KEY")

        # Register tools
        self.register_tools()

    async def _ensure_session(self):
        """Ensure aiohttp session exists"""
        if not self.session:
            self.session = aiohttp.ClientSession()

    def register_tools(self):
        """Register MCP tools"""

        @self.server.tool()
        async def search_jobs(
            query: str,
            location: str = "remote",
            max_results: int = 20
        ) -> List[Dict]:
            """
            Search for jobs across multiple boards

            Args:
                query: Job title or keywords
                location: Location or "remote"
                max_results: Maximum results to return

            Returns:
                List of job postings
            """
            await self._ensure_session()

            jobs = []

            # Search Adzuna if API keys available
            if self.adzuna_app_id and self.adzuna_app_key:
                adzuna_jobs = await self._search_adzuna(query, location, max_results)
                jobs.extend(adzuna_jobs)

            # Add other sources here (LinkedIn guest, Indeed RSS, etc.)

            return jobs[:max_results]

        @self.server.tool()
        async def get_job_details(job_url: str) -> Dict:
            """
            Fetch detailed job posting

            Args:
                job_url: URL of job posting

            Returns:
                Job details dictionary
            """
            await self._ensure_session()

            try:
                async with self.session.get(job_url, timeout=10) as response:
                    if response.status == 200:
                        html = await response.text()

                        # Basic extraction (can be improved with BeautifulSoup)
                        return {
                            'status': 'success',
                            'url': job_url,
                            'html_length': len(html),
                            'fetched': True
                        }
                    else:
                        return {
                            'status': 'error',
                            'message': f'HTTP {response.status}'
                        }
            except Exception as e:
                return {'status': 'error', 'message': str(e)}

        @self.server.tool()
        async def search_greenhouse(company_domain: str) -> List[Dict]:
            """
            Search Greenhouse jobs for a company

            Args:
                company_domain: Company's Greenhouse subdomain (e.g., "stripe")

            Returns:
                List of open positions
            """
            await self._ensure_session()

            url = f"https://boards-api.greenhouse.io/v1/boards/{company_domain}/jobs"

            try:
                async with self.session.get(url, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        jobs = data.get('jobs', [])

                        return [{
                            'title': job.get('title'),
                            'location': job.get('location', {}).get('name'),
                            'url': job.get('absolute_url'),
                            'id': job.get('id'),
                            'updated_at': job.get('updated_at'),
                            'source': 'greenhouse'
                        } for job in jobs]
                    else:
                        return [{'error': f'HTTP {response.status}'}]
            except Exception as e:
                return [{'error': str(e)}]

        @self.server.tool()
        async def search_lever(company_domain: str) -> List[Dict]:
            """
            Search Lever jobs for a company

            Args:
                company_domain: Company's Lever subdomain (e.g., "stripe")

            Returns:
                List of open positions
            """
            await self._ensure_session()

            url = f"https://api.lever.co/v0/postings/{company_domain}"

            try:
                async with self.session.get(url, timeout=10) as response:
                    if response.status == 200:
                        jobs = await response.json()

                        return [{
                            'title': job.get('text'),
                            'location': job.get('categories', {}).get('location'),
                            'url': job.get('hostedUrl'),
                            'id': job.get('id'),
                            'created_at': job.get('createdAt'),
                            'source': 'lever'
                        } for job in jobs]
                    else:
                        return [{'error': f'HTTP {response.status}'}]
            except Exception as e:
                return [{'error': str(e)}]

    async def _search_adzuna(self, query: str, location: str, max_results: int) -> List[Dict]:
        """Search Adzuna API"""
        if not (self.adzuna_app_id and self.adzuna_app_key):
            return []

        # Determine country (default US)
        country = "us"

        url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/1"

        params = {
            'app_id': self.adzuna_app_id,
            'app_key': self.adzuna_app_key,
            'results_per_page': min(max_results, 50),
            'what': query,
            'where': location if location != "remote" else "",
            'sort_by': 'date'
        }

        try:
            async with self.session.get(url, params=params, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    results = data.get('results', [])

                    return [{
                        'title': job.get('title'),
                        'company': job.get('company', {}).get('display_name'),
                        'location': job.get('location', {}).get('display_name'),
                        'url': job.get('redirect_url'),
                        'salary': job.get('salary_min'),
                        'created': job.get('created'),
                        'source': 'adzuna'
                    } for job in results]
        except Exception as e:
            print(f"Adzuna error: {e}")

        return []

    async def run(self):
        """Run the MCP server"""
        async with self.server:
            await self.server.run()

    async def cleanup(self):
        """Cleanup resources"""
        if self.session:
            await self.session.close()


def main():
    """Entry point"""
    server = JobBoardsServer()
    try:
        asyncio.run(server.run())
    finally:
        asyncio.run(server.cleanup())


if __name__ == "__main__":
    main()
