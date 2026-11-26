import importlib

import httpx
import pytest


main = importlib.import_module("ai_powered_website_link_analysis_api.main")
schemas = importlib.import_module("ai_powered_website_link_analysis_api.schemas")


async def request(method, path, **kwargs):
    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://testserver"
    ) as client:
        return await client.request(method, path, **kwargs)


@pytest.mark.asyncio
async def test_root_health_endpoint():
    response = await request("GET", "/")

    assert response.status_code == 200
    assert response.json()["message"] == "Website Link Analysis API is running"


@pytest.mark.asyncio
async def test_link_analysis_rejects_invalid_url():
    response = await request(
        "POST",
        "/link-analysis", json={"url": "file:///etc/passwd"}
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_link_analysis_reports_missing_llm_configuration(monkeypatch):
    async def fake_extract(url):
        return {"url": url, "title": "Example", "content": "Example page"}

    async def fake_analyze(website_data):
        raise RuntimeError("GROQ_API_KEY is not configured")

    monkeypatch.setattr(main, "extract_website", fake_extract)
    monkeypatch.setattr(main, "analyze_website", fake_analyze)

    response = await request(
        "POST",
        "/link-analysis", json={"url": "https://example.com"}
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "GROQ_API_KEY is not configured"


@pytest.mark.asyncio
async def test_link_analysis_returns_brand_once_at_top_level(monkeypatch):
    async def fake_extract(url):
        return {"url": url, "title": "Example", "content": "Example page"}

    async def fake_analyze(website_data):
        return schemas.LLMAnalysis(
            brand={
                "name": "Example Co",
                "category": "Services",
                "summary": "A service provider.",
            },
            competitor_analysis={
                "brand_overview": "Example Co provides services.",
                "competitors": [],
                "strengths": [],
                "opportunities": [],
            },
            target_search_queries=[
                {
                    "query": f"example query {i}",
                    "platforms": ["Google"],
                    "intent": "Discovery",
                    "business_relevance": "Find a provider",
                    "target_audience": "Potential customers",
                }
                for i in range(5)
            ],
            seo_improvements={
                "primary_keyword": "example services",
                "secondary_keywords": [],
                "long_tail_keywords": [],
                "recommended_title": "Example Services",
                "meta_description": "Example services for your business.",
                "supporting_content": [],
            },
            top_services=[
                {
                    "name": f"Service {i}",
                    "description": "A service.",
                    "target_industry": "Business",
                    "target_customer": "Businesses",
                    "main_benefit": "Saves time",
                    "source": "inferred_recommendation",
                }
                for i in range(5)
            ],
            target_audience={
                "primary_audience": "Businesses",
                "secondary_audience": "Startups",
                "industries": [],
                "business_types": [],
                "customer_profiles": [],
                "geographical_focus": [],
                "customer_needs": [],
                "interests": [],
                "recommended_segments": [],
            },
        )

    monkeypatch.setattr(main, "extract_website", fake_extract)
    monkeypatch.setattr(main, "analyze_website", fake_analyze)

    response = await request(
        "POST", "/link-analysis", json={"url": "https://example.com"}
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["brand"]["name"] == "Example Co"
    assert "brand" not in payload["analysis"]
    assert len(payload["analysis"]["target_search_queries"]) == 5
    assert len(payload["analysis"]["top_services"]) == 5
