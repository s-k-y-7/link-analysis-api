# AI-Powered Website Link Analysis API

A FastAPI service that reads a publicly accessible website and returns structured brand, competitor, search query, SEO, service, and audience analysis. The response is grounded in extracted page content; competitor suggestions are explicitly labeled when inferred.

## Live Demo

The API is deployed on Render.

- **Base URL:** https://link-analysis-api-c5bz.onrender.com
- **Swagger Documentation:** https://link-analysis-api-c5bz.onrender.com/docs
- **Endpoint:** `POST /link-analysis`

### Deployment Screenshots

**API Documentation**

![Swagger API Documentation](screenshots/swagger-docs.png)

**Successful Website Analysis (HTTP 200)**

![Successful API Response](screenshots/successful-analysis.png)

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- A Groq API key

## Run locally

```bash
uv sync
cp .env.example .env
# Add your key to .env
uv run uvicorn ai_powered_website_link_analysis_api.main:app --host 0.0.0.0 --port 4000
```

Open the interactive API docs at <http://localhost:4000/docs>.

## Run tests

```bash
uv run pytest -q
```

## Configuration

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `GROQ_API_KEY` | Yes, for analysis | — | Groq API key; keep it private and out of version control. |
| `GROQ_MODEL` | No | `openai/gpt-oss-120b` | Model identifier available to your Groq account. |

The server can start without a key so `/` and `/docs` remain available. Analysis requests return `503` until `GROQ_API_KEY` is set.

## API

### `POST /link-analysis`

Request:

```json
{
  "url": "https://example.com"
}
```

Example with curl:

```bash
curl -X POST http://localhost:4000/link-analysis \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://example.com"}'
```

The successful response contains `success`, `website`, `brand`, and `analysis`. `analysis` includes:

- `competitor_analysis`: brand overview, competitor candidates, strengths, and opportunities.
- `target_search_queries`: five platform-tagged search queries with intent and audience details.
- `seo_improvements`: primary, secondary, and long-tail keywords, a proposed title and description, and supporting content ideas.
- `top_services`: five services, each labeled as extracted or inferred.
- `target_audience`: audience, industries, customer profiles, needs, and suggested segments.

Example response shape (values shortened for readability):

```json
{
  "success": true,
  "website": "https://example.com/",
  "brand": {
    "name": "Example Company",
    "category": "Business category",
    "summary": "Summary based on the page content."
  },
  "analysis": {
    "competitor_analysis": {
      "brand_overview": "Overview based on supplied page content.",
      "competitors": [],
      "strengths": [],
      "opportunities": []
    },
    "target_search_queries": [
      {"query": "example service provider", "platforms": ["Google"], "intent": "Service discovery", "business_relevance": "Find providers", "target_audience": "Potential customers"},
      {"query": "example services for small business", "platforms": ["Google"], "intent": "Commercial", "business_relevance": "Explore services", "target_audience": "Small businesses"},
      {"query": "example company reviews", "platforms": ["Google"], "intent": "Evaluation", "business_relevance": "Compare providers", "target_audience": "Prospective buyers"},
      {"query": "example business solutions", "platforms": ["LinkedIn"], "intent": "B2B discovery", "business_relevance": "Find solutions", "target_audience": "Business decision makers"},
      {"query": "example service near me", "platforms": ["Google"], "intent": "Local service discovery", "business_relevance": "Find local providers", "target_audience": "Local customers"}
    ],
    "seo_improvements": {
      "primary_keyword": "example service",
      "secondary_keywords": [],
      "long_tail_keywords": [],
      "recommended_title": "Recommended SEO title",
      "meta_description": "Recommended page description.",
      "supporting_content": []
    },
    "top_services": [
      {"name": "Service 1", "description": "Example service", "target_industry": "Relevant industry", "target_customer": "Potential customer", "main_benefit": "Example benefit", "source": "inferred_recommendation"},
      {"name": "Service 2", "description": "Example service", "target_industry": "Relevant industry", "target_customer": "Potential customer", "main_benefit": "Example benefit", "source": "inferred_recommendation"},
      {"name": "Service 3", "description": "Example service", "target_industry": "Relevant industry", "target_customer": "Potential customer", "main_benefit": "Example benefit", "source": "inferred_recommendation"},
      {"name": "Service 4", "description": "Example service", "target_industry": "Relevant industry", "target_customer": "Potential customer", "main_benefit": "Example benefit", "source": "inferred_recommendation"},
      {"name": "Service 5", "description": "Example service", "target_industry": "Relevant industry", "target_customer": "Potential customer", "main_benefit": "Example benefit", "source": "inferred_recommendation"}
    ],
    "target_audience": {
      "primary_audience": "Relevant audience",
      "secondary_audience": "Potential secondary audience",
      "industries": [],
      "business_types": [],
      "customer_profiles": [],
      "geographical_focus": [],
      "customer_needs": [],
      "interests": [],
      "recommended_segments": []
    }
  }
}
```

The API validates model output against Pydantic schemas. Invalid input URLs return `400`; fetch failures return `502`; the analysis service returns `503` when its key is missing.


## URL handling and limits

Only HTTP and HTTPS pages with public DNS addresses are fetched. Credentials in URLs are rejected, redirects are checked individually, and redirect loops, non-HTML pages, and bodies larger than 2 MB are rejected. Fetches use a 15-second timeout. Website content is untrusted input: it is sent to the configured LLM provider, so do not use this service for pages containing information you should not share with that provider.

## LLM provider comparison

Prices below are standard API rates in USD per million text tokens, checked against provider documentation on 26 November 2026. Costs exclude taxes and any hosting or extra tool charges. Speed and analysis quality are workload-dependent; no comparative latency or accuracy benchmark has been run for this project.

| Provider / model | Input / output | Context and structured output | Assessment |
| --- | --- | --- | --- |
| Google Gemini 2.5 Flash | $0.30 / $2.50 | 1M-token context; JSON mode supported | Strong balance for larger page extracts; Google lists its standard paid tier at these rates. |
| OpenAI GPT-4.1 mini | $0.40 / $1.60 | 1M-token context; Structured Outputs supported | Low cost and reliable schema-constrained output; a good candidate if using OpenAI directly. |
| Anthropic Claude Haiku 4.5 | $1.00 / $5.00 | 200K-token context; structured outputs supported | Capable and fast for extraction-style work, at a higher token price than the other two options. |

### Recommendation

For this prototype, keep Groq as the configured provider and use the default `openai/gpt-oss-120b` model when it is available on the account. The service requires one JSON response with several interrelated sections, so structured output quality and sufficient response budget matter more than minimizing input cost alone. If choosing among the three compared direct APIs for a production evaluation, start with **GPT-4.1 mini**: it combines a 1M context window, schema-constrained output support, and a moderate output price. Run a representative evaluation set before claiming it is more accurate or faster. Gemini 2.5 Flash is the cost-sensitive alternative, especially if measured output quality is comparable.

For a rough per-request estimate, assume 4,000 input tokens (page text plus instructions) and 1,500 output tokens (the structured analysis). At published rates this is approximately $0.00495 for Gemini 2.5 Flash, $0.004 for GPT-4.1 mini, and $0.0115 for Claude Haiku 4.5. These are arithmetic estimates, not observed invoices; actual token counts and provider billing determine actual cost. Groq pricing for the configured hosted model is provider-specific and should be checked in the Groq console.

Cost controls: strip navigation and scripts before prompting, cap extracted text, keep prompts concise, cache by normalized URL plus content hash, request only fields in the schema, and use deterministic validation instead of follow-up model calls where possible.

### Sources

- [Google Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing)
- [OpenAI API pricing](https://developers.openai.com/api/docs/pricing) and [GPT-4.1 mini model details](https://developers.openai.com/api/docs/models/gpt-4.1-mini)
- [Anthropic API pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- [Assignment specification](https://github.com/chivoxai/practical-test/blob/main/link-analysis.md)

## Limitations

- Competitor identification is LLM analysis of the submitted page, not independently verified market research. Inferred competitors are marked `ai_inferred`.
- Search query recommendations do not include search volumes or rank claims.
- The extractor reads one HTML page only; it does not crawl a site's sitemap or linked pages.
- The API is deployed on Render. See the Live Demo section for the public URL and interactive documentation.
