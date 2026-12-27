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

router = APIRouter(prefix="/api", tags=["Cloud Cost Analytics"])

logger = logging.getLogger(__name__)


def execute_analytics(function, *args):
    try:
        return function(*args)
    except Exception:
        logger.exception("Analytics execution failed")
        raise HTTPException(
            status_code=500,
            detail="Analytics request failed. Check server logs."
        )


@router.get("/summary")
def provider_summary():
    return execute_analytics(get_provider_cost_summary)


@router.get("/service-breakdown")
def service_breakdown():
    return execute_analytics(get_service_cost_breakdown)


@router.get("/daily-trends")
def daily_trends():
    return execute_analytics(get_daily_cost_trends)


@router.get("/negative-costs")
def negative_costs():
    return execute_analytics(get_negative_cost_summary)


@router.get("/top-services")
def top_services(
    top_n: int = Query(default=10, ge=1, le=100)
):
    return execute_analytics(get_top_spending_services, top_n)


@router.get("/region-breakdown")
def region_breakdown():
    return execute_analytics(get_region_cost_breakdown)


@router.get("/category-breakdown")
def category_breakdown():
    return execute_analytics(get_cost_category_breakdown)