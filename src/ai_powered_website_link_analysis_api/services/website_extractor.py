
import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup


def validate_url(url: str) -> None:
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS URLs are allowed")

    if not parsed.hostname:
        raise ValueError("Invalid URL")

    if parsed.username or parsed.password:
        raise ValueError("Credentials in URLs are not allowed")

    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        addresses = socket.getaddrinfo(
            parsed.hostname, port, type=socket.SOCK_STREAM
        )
    except socket.gaierror:
        raise ValueError("Unable to resolve website hostname")

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])

        if not ip.is_global:
            raise ValueError("Private or internal addresses are not allowed")


async def extract_website(url: str):
    current_url = url
    html = b""
    encoding = "utf-8"
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(15),
        follow_redirects=False,
        trust_env=False,
        headers={"User-Agent": "Mozilla/5.0 LinkAnalysisBot/1.0"},
    ) as client:
        # Redirects are followed manually so every destination gets the same
        # scheme, credential, and public-IP checks as the submitted URL.
        for _ in range(6):
            validate_url(current_url)
            async with client.stream("GET", current_url) as response:
                if response.is_redirect:
                    location = response.headers.get("location")
                    if not location:
                        raise ValueError(
                            "Website returned a redirect without a destination"
                        )
                    current_url = urljoin(current_url, location)
                    continue

                response.raise_for_status()
                if "text/html" not in response.headers.get(
                    "content-type", ""
                ).lower():
                    raise ValueError("URL does not return an HTML page")

                chunks = []
                size = 0
                async for chunk in response.aiter_bytes():
                    size += len(chunk)
                    if size > 2_000_000:
                        raise ValueError("Website response is too large")
                    chunks.append(chunk)
                html = b"".join(chunks)
                encoding = response.encoding or "utf-8"
                break
        else:
            raise ValueError("Website redirected too many times")

    soup = BeautifulSoup(html.decode(encoding, errors="replace"), "html.parser")

    for tag in soup(["script", "style", "noscript", "svg", "nav", "footer"]):
        tag.decompose()

    title = soup.title.get_text(strip=True) if soup.title else ""

    description_tag = soup.find("meta", attrs={"name": "description"})
    description = description_tag.get("content", "") if description_tag else ""

    headings = [
        heading.get_text(" ", strip=True)
        for heading in soup.find_all(["h1", "h2", "h3"])
    ]

    return {
        "url": current_url,
        "title": title,
        "description": description,
        "headings": headings[:40],
        "content": soup.get_text(" ", strip=True)[:12000],
    }
