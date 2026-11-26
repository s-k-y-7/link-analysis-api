
from fastapi import FastAPI, HTTPException
import httpx

from .schemas import AnalysisRequest, AnalysisResponse
from .services.website_extractor import extract_website
from .services.llm_service import analyze_website
import logging


app = FastAPI(
    title="AI-Powered Website Link Analysis API",
    description="Analyze websites for business, competitor and SEO insights.",
    version="1.0.0",
)


@app.get("/")
async def root():
    return {"message": "Website Link Analysis API is running"}


@app.post("/link-analysis", response_model=AnalysisResponse)
async def link_analysis(request: AnalysisRequest):
    try:
        website_data = await extract_website(str(request.url))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="Website fetching failed. Check that the page is publicly accessible.",
        )

    try:
        llm_result = await analyze_website(website_data)
        brand, analysis = llm_result.to_response_parts()
        return AnalysisResponse(
            success=True,
            website=str(request.url),
            brand=brand,
            analysis=analysis,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception:
        logging.exception("Analysis failed")
        raise HTTPException(
            status_code=502,
            detail="Analysis failed. Check the configured LLM provider and try again."
    )
