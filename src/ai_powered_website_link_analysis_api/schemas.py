
from pydantic import BaseModel, HttpUrl, Field
from typing import Literal


class AnalysisRequest(BaseModel):
    url: HttpUrl


class Brand(BaseModel):
    name: str
    category: str
    summary: str


class Competitor(BaseModel):
    name: str
    overview: str
    strengths: list[str]
    weaknesses: list[str]
    source: Literal["website_mentioned", "ai_inferred"]


class CompetitorAnalysis(BaseModel):
    brand_overview: str
    competitors: list[Competitor]
    strengths: list[str]
    opportunities: list[str]


class SearchQuery(BaseModel):
    query: str
    platforms: list[
        Literal[
            "Google", "Facebook", "Instagram", "LinkedIn",
            "X", "Twitter", "YouTube", "Bing", "Reddit"
        ]
    ]
    intent: str
    business_relevance: str
    target_audience: str


class SEOImprovements(BaseModel):
    primary_keyword: str
    secondary_keywords: list[str]
    long_tail_keywords: list[str]
    recommended_title: str
    meta_description: str
    supporting_content: list[str]


class Service(BaseModel):
    name: str
    description: str
    target_industry: str
    target_customer: str
    main_benefit: str
    source: Literal["extracted_from_website", "inferred_recommendation"]

class CustomerProfile(BaseModel):
    role: str
    needs: str | list[str]


class TargetAudience(BaseModel):
    primary_audience: str
    secondary_audience: str
    industries: list[str]
    business_types: list[str]
    customer_profiles: list[str]
    geographical_focus: list[str]
    customer_needs: list[str]
    interests: list[str]
    recommended_segments: list[str]


class Analysis(BaseModel):
    competitor_analysis: CompetitorAnalysis
    target_search_queries: list[SearchQuery] = Field(min_length=5, max_length=5)
    seo_improvements: SEOImprovements
    top_services: list[Service] = Field(min_length=5, max_length=5)
    target_audience: TargetAudience


class LLMAnalysis(BaseModel):
    brand: Brand
    competitor_analysis: CompetitorAnalysis
    target_search_queries: list[SearchQuery] = Field(min_length=5, max_length=5)
    seo_improvements: SEOImprovements
    top_services: list[Service] = Field(min_length=5, max_length=5)
    target_audience: TargetAudience

    def to_response_parts(self) -> tuple[Brand, Analysis]:
        return self.brand, Analysis(
            competitor_analysis=self.competitor_analysis,
            target_search_queries=self.target_search_queries,
            seo_improvements=self.seo_improvements,
            top_services=self.top_services,
            target_audience=self.target_audience,
        )


class AnalysisResponse(BaseModel):
    success: bool = True
    website: str
    brand: Brand
    analysis: Analysis


