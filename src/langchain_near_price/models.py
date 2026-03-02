from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal

class PriceResponse(BaseModel):
    """
    Structured response model for NEAR price and market data.
    
    This model encapsulates comprehensive market data for NEAR, including current price,
    historical trends, market metrics, and alert configurations. Used as the primary
    data structure for all NEAR price-related operations.
    
    Attributes:
        timestamp: The timestamp when the response was generated
        currency: The currency in which prices are denominated (default: USD)
        price_usd: Current price in USD
        price_btc: Current price in BTC (optional)
        market_cap: Market capitalization
        volume_24h: 24-hour trading volume
        circulating_supply: Circulating supply of NEAR tokens
        total_supply: Total supply of NEAR tokens
        max_supply: Maximum supply of NEAR tokens
        change_24h: 24-hour price change percentage
        change_7d: 7-day price change percentage
        change_30d: 30-day price change percentage
        high_24h: 24-hour high price
        low_24h: 24-hour low price
        price_history: Historical price data with timestamp and price
        alerts: Active price alerts configuration
        sources: List of data sources used to generate this response
        last_updated: Timestamp of when the data was last updated
        confidence_score: Data confidence score (0.0 to 1.0)
    """
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    currency: str = Field(default="USD")
    price_usd: Decimal = Field(..., description="Current price in USD")
    price_btc: Optional[Decimal] = Field(None, description="Current price in BTC")
    market_cap: Optional[Decimal] = Field(None, description="Market capitalization")
    volume_24h: Optional[Decimal] = Field(None, description="24-hour trading volume")
    circulating_supply: Optional[Decimal] = Field(None, description="Circulating supply")
    total_supply: Optional[Decimal] = Field(None, description="Total supply")
    max_supply: Optional[Decimal] = Field(None, description="Maximum supply")
    change_24h: Optional[Decimal] = Field(None, description="24-hour price change percentage")
    change_7d: Optional[Decimal] = Field(None, description="7-day price change percentage")
    change_30d: Optional[Decimal] = Field(None, description="30-day price change percentage")
    high_24h: Optional[Decimal] = Field(None, description="24-hour high price")
    low_24h: Optional[Decimal] = Field(None, description="24-hour low price")
    price_history: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="Historical price data with timestamp and price"
    )
    alerts: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="Active price alerts configuration"
    )
    sources: List[str] = Field(default_factory=list, description="Data sources used")
    last_updated: Optional[datetime] = Field(None, description="Timestamp of last data update")
    confidence_score: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Data confidence score (0.0 to 1.0)"
    )

    class Config:
        # Allow decimal types
        arbitrary_types_allowed = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: float(v),
        }
