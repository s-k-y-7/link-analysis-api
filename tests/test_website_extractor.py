import httpx
import pytest

from ai_powered_website_link_analysis_api.services import website_extractor


def test_validate_url_rejects_non_http_scheme():
    with pytest.raises(ValueError, match="Only HTTP and HTTPS"):
        website_extractor.validate_url("file:///etc/passwd")


def test_validate_url_rejects_credentials():
    with pytest.raises(ValueError, match="Credentials"):
        website_extractor.validate_url("https://user:password@example.com")


def test_validate_url_rejects_private_dns_result(monkeypatch):
    monkeypatch.setattr(
        website_extractor.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [(None, None, None, None, ("127.0.0.1", 80))],
    )

    with pytest.raises(ValueError, match="Private or internal"):
        website_extractor.validate_url("http://example.com")


@pytest.mark.asyncio
async def test_extract_website_parses_page_and_removes_noncontent(monkeypatch):
    real_async_client = httpx.AsyncClient

    def client_factory(*args, **kwargs):
        return real_async_client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(
                    200,
                    headers={"content-type": "text/html; charset=utf-8"},
                    text=(
                        "<html><head><title>Acme</title>"
                        '<meta name="description" content="Acme services"></head>'
                        "<body><nav>Navigation</nav><h1>Build better tools</h1>"
                        "<p>Useful product details.</p><script>secret()</script>"
                        "</body></html>"
                    ),
                )
            )
        )

    monkeypatch.setattr(website_extractor.httpx, "AsyncClient", client_factory)
    monkeypatch.setattr(website_extractor, "validate_url", lambda url: None)

    result = await website_extractor.extract_website("https://example.com")

    assert result["title"] == "Acme"
    assert result["description"] == "Acme services"
    assert result["headings"] == ["Build better tools"]
    assert "Useful product details." in result["content"]
    assert "Navigation" not in result["content"]
    assert "secret()" not in result["content"]


@pytest.mark.asyncio
async def test_extract_website_revalidates_redirect_destination(monkeypatch):
    real_async_client = httpx.AsyncClient
    requested_urls = []

    def handler(request):
        requested_urls.append(str(request.url))
        return httpx.Response(302, headers={"location": "http://127.0.0.1/admin"})

    def client_factory(*args, **kwargs):
        return real_async_client(transport=httpx.MockTransport(handler))

    def validate(url):
        if "127.0.0.1" in url:
            raise ValueError("Private or internal addresses are not allowed")

    monkeypatch.setattr(website_extractor.httpx, "AsyncClient", client_factory)
    monkeypatch.setattr(website_extractor, "validate_url", validate)

    with pytest.raises(ValueError, match="Private or internal"):
        await website_extractor.extract_website("https://example.com")

    assert requested_urls == ["https://example.com"]


@pytest.mark.asyncio
async def test_extract_website_rejects_oversized_body(monkeypatch):
    real_async_client = httpx.AsyncClient

    def client_factory(*args, **kwargs):
        return real_async_client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(
                    200,
                    headers={"content-type": "text/html"},
                    content=b"x" * 2_000_001,
                )
            )
        )

    monkeypatch.setattr(website_extractor.httpx, "AsyncClient", client_factory)
    monkeypatch.setattr(website_extractor, "validate_url", lambda url: None)

    with pytest.raises(ValueError, match="too large"):
        await website_extractor.extract_website("https://example.com")
