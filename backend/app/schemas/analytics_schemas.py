from pydantic import BaseModel


class ProviderSummary(BaseModel):
    provider: str
    total_records: int
    positive_cost: float
    negative_cost: float
    net_cost: float
    spending_percentage: float


class ServiceBreakdown(BaseModel):
    provider: str
    service: str
    total_records: int
    positive_cost: float
    negative_cost: float
    net_cost: float
    spending_percentage: float


class DailyTrend(BaseModel):
    provider: str
    usage_date: str
    total_records: int
    positive_cost: float
    negative_cost: float
    net_cost: float


class NegativeCostSummary(BaseModel):
    provider: str
    total_records: int
    negative_records: int
    total_negative_cost: float
    affected_services: int
    negative_record_percentage: float


class TopService(BaseModel):
    provider: str
    service: str
    total_records: int
    net_cost: float
    rank: int


class RegionBreakdown(BaseModel):
    provider: str
    region: str
    total_records: int
    net_cost: float
    negative_cost: float


class CategoryBreakdown(BaseModel):
    provider: str
    category: str
    total_records: int
    net_cost: float
    positive_cost: float
    negative_cost: float