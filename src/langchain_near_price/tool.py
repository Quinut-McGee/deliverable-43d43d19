# langchain_near_price/tool.py
"""
LangChain tool for real-time NEAR price and market data.
Provides a comprehensive interface for fetching NEAR price data, market metrics,
historical trends, and managing price alerts through a unified API.
"""

from typing import Dict, Any, Optional, List, Union, Tuple
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field
from decimal import Decimal
from langchain_near_price.models import PriceResponse
from langchain_near_price.cache import PriceCache
from langchain_near_price.aggregator import aggregate_prices
from langchain_near_price.alerts import AlertManager, PriceAlert
from langchain_near_price.sources import get_price_data_from_source
import asyncio
import logging
from functools import lru_cache

logger = logging.getLogger(__name__)

class NEARPriceTool(BaseTool):
    """
    LangChain tool for retrieving real-time NEAR price and market data.
    
    This tool provides access to comprehensive NEAR cryptocurrency market data,
    including current price, market capitalization, trading volume, historical trends,
    and price alerts. It aggregates data from multiple sources to ensure accuracy
    and reliability, with built-in caching to handle rate limits.
    
    Attributes:
        cache: In-memory cache for storing price data with TTL expiration
        alert_manager: Manager for handling price alerts and trigger detection
        default_currency: Default currency for price data (default: USD)
        default_period: Default time period for historical data (default: 24h)
    """
    
    name: str = "near_price"
    description: str = (
        "Fetch real-time NEAR price data, market metrics, and historical trends. "
        "Accepts parameters for currency, time period, and price thresholds for alerts."
    )
    
    cache: PriceCache = Field(default_factory=lambda: PriceCache(ttl_seconds=15, maxsize=1000))
    alert_manager: AlertManager = Field(default_factory=AlertManager)
    default_currency: str = "USD"
    default_period: str = "24h"
    
    class Config:
        """Pydantic configuration for the tool."""
        arbitrary_types_allowed = True

    async def _get_price_data(
        self,
        token: str,
        currency: str = "USD",
        period: str = "24h",
        thresholds: Optional[Dict[str, float]] = None,
        sources: Optional[List[str]] = None
    ) -> Optional[PriceResponse]:
        """
        Retrieve price data from multiple sources and aggregate the results.
        
        This method orchestrates the data fetching process by calling multiple
        data sources in parallel and combining their responses into a single
        aggregated PriceResponse object. It handles errors gracefully and
        implements fallback logic when sources fail.
        
        Args:
            token: Token symbol to query (e.g., 'near', 'NEAR')
            currency: Currency for price data (default: USD)
            period: Time period for historical data (e.g., '24h', '7d', '30d')
            thresholds: Dictionary of threshold conditions for price alerts
            sources: List of specific sources to query (default: all available sources)
            
        Returns:
            Aggregated PriceResponse object containing comprehensive market data,
            or None if no valid data could be retrieved
            
        Raises:
            Exception: If all sources fail to return valid data
        """
        if not token:
            raise ValueError("Token is required")
            
        # Normalize token to lowercase for consistency
        token = token.lower()
        
        # Initialize list to store responses from all sources
        responses: List[PriceResponse] = []
        
        # Determine sources to query
        if sources is None:
            sources = ["coingecko", "coinmarketcap"]  # Default sources
        
        # Create tasks for fetching data from each source
        tasks = []
        for source in sources:
            task = asyncio.create_task(
                get_price_data_from_source(
                    token=token,
                    currency=currency,
                    period=period,
                    source=source
                )
            )
            tasks.append(task)
        
        # Wait for all tasks to complete (or fail)
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        for i, result in enumerate(results):
            source = sources[i]
            if isinstance(result, Exception):
                logger.warning(f"Failed to fetch data from {source}: {result}")
                continue
                
            # Validate the response
            if isinstance(result, PriceResponse) and result.price_usd is not None:
                # Add source information to the response
                if result.sources is None:
                    result.sources = []
                if source not in result.sources:
                    result.sources.append(source)
                responses.append(result)
            else:
                logger.warning(f"Invalid response from {source}: {result}")
        
        # Check if we have any valid responses
        if not responses:
            logger.error("No valid price responses from any sources")
            return None
            
        # Aggregate responses from multiple sources
        try:
            aggregated_response = aggregate_prices(responses)
            
            # Add alert configuration if thresholds provided
            if thresholds:
                for condition, threshold in thresholds.items():
                    alert_id = f"near_{condition}_{threshold}"
                    alert = PriceAlert(
                        id=alert_id,
                        symbol="NEAR",
                        condition=condition,
                        threshold=Decimal(str(threshold)),
                        enabled=True
                    )
                    self.alert_manager.add_alert(alert)
            
            return aggregated_response
            
        except Exception as e:
            logger.error(f"Error aggregating price data: {e}")
            return None

    async def _run(
        self,
        query: str,
        currency: Optional[str] = None,
        period: Optional[str] = None,
        thresholds: Optional[Dict[str, float]] = None,
        sources: Optional[List[str]] = None
    ) -> PriceResponse:
        """
        Execute the NEAR price tool with the specified parameters.
        
        This is the main entry point for the tool that processes user queries
        and returns market data. It handles parameter validation, caching,
        and orchestrates the data fetching process through the internal
        _get_price_data method.
        
        Args:
            query: Token identifier (e.g., 'near', 'NEAR', 'near token')
            currency: Currency for price data (default: USD)
            period: Time period for historical data (e.g., '24h', '7d', '30d')
            thresholds: Dictionary of threshold conditions for price alerts
            sources: List of specific sources to query (default: all available sources)
            
        Returns:
            PriceResponse object containing comprehensive market data
            
        Raises:
            Exception: If there's an error fetching or processing the data
        """
        # Normalize query to lowercase
        token = query.lower()
        
        # Set default values for optional parameters
        currency = currency or self.default_currency
        period = period or self.default_period
        
        # Create a cache key based on parameters
        cache_key = f"{token}:{currency}:{period}"
        
        # Try to get from cache first
        cached_response = self.cache.get(cache_key)
        if cached_response is not None:
            logger.info(f"Cache hit for {cache_key}")
            return cached_response
            
        # Get price data from sources
        response = await self._get_price_data(
            token=token,
            currency=currency,
            period=period,
            thresholds=thresholds,
            sources=sources
        )
        
        # Check if we got valid data
        if response is None:
            raise Exception("No valid price responses provided for aggregation")
            
        # Store in cache
        self.cache.set(cache_key, response)
        
        # Check alerts
        triggered_alerts = self.alert_manager.check_alerts(response.price_usd)
        if triggered_alerts:
            logger.info(f"Price alerts triggered: {len(triggered_alerts)}")
            # Store alerts in response
            if response.alerts is None:
                response.alerts = []
            response.alerts.extend(triggered_alerts)
        
        return response

    def run(
        self,
        query: str,
        currency: Optional[str] = None,
        period: Optional[str] = None,
        thresholds: Optional[Dict[str, float]] = None,
        sources: Optional[List[str]] = None
    ) -> PriceResponse:
        """
        Synchronous wrapper for the async _run method.
        
        This method provides a synchronous interface to the NEAR price tool
        by running the async _run method in the current event loop.
        
        Args:
            query: Token identifier (e.g., 'near', 'NEAR', 'near token')
            currency: Currency for price data (default: USD)
            period: Time period for historical data (e.g., '24h', '7d', '30d')
            thresholds: Dictionary of threshold conditions for price alerts
            sources: List of specific sources to query (default: all available sources)
            
        Returns:
            PriceResponse object containing comprehensive market data
            
        Raises:
            Exception: If there's an error fetching or processing the data
        """
        try:
            # Get the current event loop
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Run the async method
            return loop.run_until_complete(
                self._run(
                    query=query,
                    currency=currency,
                    period=period,
                    thresholds=thresholds,
                    sources=sources
                )
            )
        except Exception as e:
            raise e
