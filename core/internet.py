import re
import httpx
from urllib.parse import urlparse
from typing import Optional, Tuple
from bs4 import BeautifulSoup
from config import config
from core.permissions import permission_manager, ActionType, PermissionStatus

class InternetAccessModule:
    def __init__(self):
        self.allowed_domains: set = set()
        self.blocked_domains: set = config.BLOCKED_DOMAINS.copy()
        self.allowed_tlds: set    = config.ALLOWED_TLDS.copy()

    def _parse(self, url: str) -> Tuple[str, str]:
        parsed = urlparse(url)
        domain = parsed.netloc.lower().replace("www.", "")
        tld    = domain.split(".")[-1] if "." in domain else ""
        return domain, tld

    def _is_allowed(self, domain: str, tld: str) -> bool:
        if domain in self.blocked_domains:
            return False
        if domain in self.allowed_domains:
            return True
        if tld in self.allowed_tlds:
            return True
        return False

    async def fetch(self, url: str, ws_manager=None, require_permission_for_new: bool = True) -> Optional[dict]:
        domain, tld = self._parse(url)
        if domain in self.blocked_domains:
            return {"success": False, "error": "Domain is blocked", "domain": domain}

        if not self._is_allowed(domain, tld) and require_permission_for_new:
            status = await permission_manager.request_permission(ActionType.NEW_DOMAIN, f"Fetch from new domain: {domain}", {"url": url, "domain": domain, "tld": tld}, ws_manager=ws_manager, timeout=120)
            if status != PermissionStatus.APPROVED:
                return {"success": False, "error": "Permission denied for domain", "domain": domain}
            self.allowed_domains.add(domain)

        try:
            async with httpx.AsyncClient(timeout=config.REQUEST_TIMEOUT, follow_redirects=True) as client:
                headers = {"User-Agent": "Mozilla/5.0 (compatible; ApexAI/1.0)"}
                response = await client.get(url, headers=headers)
                ct = response.headers.get("content-type", "")

                if "text/html" in ct:
                    soup = BeautifulSoup(response.text, "html.parser")
                    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
                        tag.decompose()
                    text  = soup.get_text(separator="\n", strip=True)
                    text  = re.sub(r'\n{3,}', '\n\n', text)
                    title = soup.title.string if soup.title else domain
                    return {"success": True, "url": url, "domain": domain, "title": title, "content": text[:8000], "full_length": len(text), "status_code": response.status_code}

                return {"success": True, "url": url, "domain": domain, "content": response.text[:6000], "status_code": response.status_code}

        except httpx.TimeoutException:
            return {"success": False, "error": "Timed out", "domain": domain}
        except Exception as e:
            return {"success": False, "error": str(e), "domain": domain}

    async def search(self, query: str, ws_manager=None) -> Optional[str]:
        url    = f"https://html.duckduckgo.com/html/?q={query.replace(' ', '+')}"
        result = await self.fetch(url, ws_manager=ws_manager, require_permission_for_new=False)
        if result and result.get("success"):
            return result.get("content", "")
        return None

    def add_allowed_domain(self, domain: str):
        self.allowed_domains.add(domain.lower().replace("www.", ""))

    def add_blocked_domain(self, domain: str):
        self.blocked_domains.add(domain.lower().replace("www.", ""))

internet = InternetAccessModule()
