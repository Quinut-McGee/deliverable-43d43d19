# langchain_near_price/aggregator.py
"""
Aggregation module for NEAR price and market data.
Provides functions to compute median prices and merge market metrics from multiple sources.
"""

from typing import List, Dict, Any, Optional
import numpy as np
from pydantic import ValidationError
from langchain_near_price.models import PriceResponse
from langchain_near_price.cache import PriceCache


def aggregate_prices(price_responses: List[PriceResponse]) -> PriceResponse:
    """
    Aggregate price data from multiple sources using median pricing and merge market metrics.
    
    Args:
        price_responses: List of PriceResponse objects from different data sources
        
    Returns:
        Aggregated PriceResponse with median price and merged metrics
        
    Raises:
        ValueError: If no valid price responses provided or all prices are missing
    """
    if not price_responses:
        raise ValueError("No price responses provided for aggregation")
    
    # Extract prices and source information
    prices_usd = []
    prices_btc = []
    sources = []
    
    for response in price_responses:
        if response.price_usd is not None and response.price_usd > 0:
            prices_usd.append(float(response.price_usd))
        if response.price_btc is not None and response.price_btc > 0:
            prices_btc.append(float(response.price_btc))
        sources.extend(response.sources)
    
    # Validate we have at least one valid price
    if not prices_usd:
        raise ValueError("No valid USD prices found across sources")
    
    # Calculate median price using numpy
    median_price_usd = np.median(prices_usd)
    
    # Calculate median BTC price if available
    median_price_btc = np.median(prices_btc) if prices_btc else None
    
    # Extract all sources without duplicates
    unique_sources = list(set(sources))
    
    # Initialize aggregated response with median values
    aggregated = PriceResponse(
        timestamp=PriceResponse.Config().default_factory(datetime.utcnow),
        currency="USD",
        price_usd=round(Decimal(str(median_price_usd)), 8),
        price_btc=Decimal(str(median_price_btc)) if median_price_btc is not None else None,
        sources=unique_sources,
        last_updated=datetime.utcnow(),
        confidence_score=0.0
    )
    
    # Handle market cap and volume - take median if available, otherwise take first non-null
    market_cap_values = []
    volume_24h_values = []
    
    for response in price_responses:
        if response.market_cap is not None and response.market_cap > 0:
            market_cap_values.append(float(response.market_cap))
        if response.volume_24h is not None and response.volume_24h > 0:
            volume_24h_values.append(float(response.volume_24h))
    
    # Set market cap and volume using median if available, otherwise first non-null
    if market_cap_values:
        aggregated.market_cap = Decimal(str(np.median(market_cap_values)))
    elif len(price_responses) > 0:
        # Fallback to first non-null value from first response
        first_response = price_responses[0]
        if first_response.market_cap is not None and first_response.market_cap > 0:
            aggregated.market_cap = first_response.market_cap
    
    if volume_24h_values:
        aggregated.volume_24h = Decimal(str(np.median(volume_24h_values)))
    elif len(price_responses) > 0:
        # Fallback to first non-null value from first response
        first_response = price_responses[0]
        if first_response.volume_24h is not None and first_response.volume_24h > 0:
            aggregated.volume_24h = first_response.volume_24h
    
    # Handle supply metrics (circulating, total, max) - take median if available
    circulating_supply_values = []
    total_supply_values = []
    max_supply_values = []
    
    for response in price_responses:
        if response.circulating_supply is not None and response.circulating_supply > 0:
            circulating_supply_values.append(float(response.circulating_supply))
        if response.total_supply is not None and response.total_supply > 0:
            total_supply_values.append(float(response.total_supply))
        if response.max_supply is not None and response.max_supply > 0:
            max_supply_values.append(float(response.max_supply))
    
    if circulating_supply_values:
        aggregated.circulating_supply = Decimal(str(np.median(circulating_supply_values)))
    if total_supply_values:
        aggregated.total_supply = Decimal(str(np.median(total_supply_values)))
    if max_supply_values:
        aggregated.max_supply = Decimal(str(np.median(max_supply_values)))
    
    # Handle price changes - take median if available
    change_24h_values = []
    change_7d_values = []
    change_30d_values = []
    
    for response in price_responses:
        if response.change_24h is not None:
            change_24h_values.append(float(response.change_24h))
        if response.change_7d is not None:
            change_7d_values.append(float(response.change_7d))
        if response.change_30d is not None:
            change_30d_values.append(float(response.change_30d))
    
    if change_24h_values:
        aggregated.change_24h = Decimal(str(np.median(change_24h_values)))
    if change_7d_values:
        aggregated.change_7d = Decimal(str(np.median(change_7d_values)))
    if change_30d_values:
        aggregated.change_30d = Decimal(str(np.median(change_30d_values)))
    
    # Handle high/low 24h - take median if available
    high_24h_values = []
    low_24h_values = []
    
    for response in price_responses:
        if response.high_24h is not None and response.high_24h > 0:
            high_24h_values.append(float(response.high_24h))
        if response.low_24h is not None and response.low_24h > 0:
            low_24h_values.append(float(response.low_24h))
    
    if high_24h_values:
        aggregated.high_24h = Decimal(str(np.median(high_24h_values)))
    if low_24h_values:
        aggregated.low_24h = Decimal(str(np.median(low_24h_values)))
    
    # Handle price history - merge all entries and deduplicate by timestamp
    all_price_history = []
    seen_timestamps = set()
    
    for response in price_responses:
        if response.price_history:
            for record in response.price_history:
                timestamp = record.get("timestamp")
                if timestamp and timestamp not in seen_timestamps:
                    all_price_history.append(record)
                    seen_timestamps.add(timestamp)
    
    # Sort by timestamp
    all_price_history.sort(key=lambda x: x.get("timestamp", ""))
    aggregated.price_history = all_price_history
    
    # Handle alerts - merge all alerts from sources
    all_alerts = []
    for response in price_responses:
        if response.alerts:
            all_alerts.extend(response.alerts)
    
    # Remove duplicates by alert ID
    seen_alert_ids = set()
    unique_alerts = []
    for alert in all_alerts:
        alert_id = alert.get("alert_id")
        if alert_id and alert_id not in seen_alert_ids:
            unique_alerts.append(alert)
            seen_alert_ids.add(alert_id)
    
    if unique_alerts:
        aggregated.alerts = unique_alerts
    
    # Calculate confidence score based on number of sources and consistency
    # Higher score if more sources and low variance
    valid_sources = len(unique_sources)
    variance_usd = np.var(prices_usd, ddof=1) if len(prices_usd) > 1 else 0
    confidence_score = 0.8 + (0.2 * min(valid_sources / 10, 1)) - (0.2 * min(variance_usd / 10, 1))
    aggregated.confidence_score = max(0.0, min(1.0, confidence_score))
    
    return aggregated
