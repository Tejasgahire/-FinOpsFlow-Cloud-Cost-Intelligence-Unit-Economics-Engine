from fastapi import APIRouter, HTTPException, Query
import logging

from backend.app.services.analytics import (
    get_provider_cost_summary,
    get_service_cost_breakdown,
    get_daily_cost_trends,
    get_negative_cost_summary,
    get_top_spending_services,
    get_region_cost_breakdown,
    get_cost_category_breakdown
)

from backend.app.schemas.analytics_schemas import (
    ProviderSummary,
    ServiceBreakdown,
    DailyTrend,
    NegativeCostSummary,
    TopService,
    RegionBreakdown,
    CategoryBreakdown
)

router = APIRouter(prefix="/api", tags=["Cloud Cost Analytics"])

logger = logging.getLogger(__name__)


def execute_analytics(operation, function, *args):
    """Execute analytics operations with centralized error handling."""

    try:
        return function(*args)

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Analytics execution failed for endpoint: %s",
            operation
        )

        raise HTTPException(
            status_code=500,
            detail="Analytics request failed. Check server logs."
        )


@router.get("/summary", response_model=list[ProviderSummary])
def provider_summary():
    return execute_analytics(
        "summary",
        get_provider_cost_summary
    )


@router.get("/service-breakdown", response_model=list[ServiceBreakdown])
def service_breakdown():
    return execute_analytics(
        "service-breakdown",
        get_service_cost_breakdown
    )


@router.get("/daily-trends", response_model=list[DailyTrend])
def daily_trends():
    return execute_analytics(
        "daily-trends",
        get_daily_cost_trends
    )


@router.get("/negative-costs", response_model=list[NegativeCostSummary])
def negative_costs():
    return execute_analytics(
        "negative-costs",
        get_negative_cost_summary
    )


@router.get("/top-services", response_model=list[TopService])
def top_services(
    top_n: int = Query(default=10, ge=1, le=100)
):
    return execute_analytics(
        "top-services",
        get_top_spending_services,
        top_n
    )


@router.get("/region-breakdown", response_model=list[RegionBreakdown])
def region_breakdown():
    return execute_analytics(
        "region-breakdown",
        get_region_cost_breakdown
    )


@router.get("/category-breakdown", response_model=list[CategoryBreakdown])
def category_breakdown():
    return execute_analytics(
        "category-breakdown",
        get_cost_category_breakdown
    )