# tests/test_tool.py
import pytest
from unittest.mock import patch, MagicMock
from langchain_near_price.tool import NearPriceTool
from langchain_near_price.models import PriceResponse
from decimal import Decimal
import asyncio

class TestNearPriceTool:
    """Test suite for NearPriceTool class."""

    @pytest.fixture
    def tool(self):
        """Create a fresh NearPriceTool instance for each test."""
        return NearPriceTool()

    @pytest.fixture
    def mock_price_response(self):
        """Create a mock PriceResponse for testing."""
        return PriceResponse(
            timestamp="2023-12-01T12:00:00Z",
            currency="USD",
            price_usd=Decimal("7.42"),
            price_btc=Decimal("0.00000521"),
            market_cap=Decimal("1200000000"),
            volume_24h=Decimal("85000000"),
            circulating_supply=Decimal("161900000"),
            total_supply=Decimal("161900000"),
            max_supply=Decimal("161900000"),
            change_24h=Decimal("2.34"),
            change_7d=Decimal("5.67"),
            change_30d=Decimal("12.89"),
            high_24h=Decimal("7.55"),
            low_24h=Decimal("7.32"),
            sources=["CoinGecko", "CoinMarketCap"],
            last_updated="2023-12-01T12:00:00Z",
            confidence_score=0.95
        )

    @pytest.mark.asyncio
    async def test_run_with_valid_token_and_default_currency(self, tool, mock_price_response):
        """Test that NearPriceTool runs successfully with 'near' token and default USD currency."""
        # Mock the async methods that would make actual API calls
        with patch.object(tool, '_get_price_data', return_value=mock_price_response):
            # Run the tool with valid input
            result = await tool.arun("near")
            
            # Verify the result is a PriceResponse instance
            assert isinstance(result, PriceResponse)
            
            # Verify the response contains valid data
            assert result.price_usd == Decimal("7.42")
            assert result.currency == "USD"
            assert result.price_btc == Decimal("0.00000521")
            assert result.market_cap == Decimal("1200000000")
            assert result.volume_24h == Decimal("85000000")
            assert result.change_24h == Decimal("2.34")
            assert result.sources == ["CoinGecko", "CoinMarketCap"]
            assert result.confidence_score == 0.95
            
            # Verify the timestamp is set
            assert result.timestamp is not None
            
            # Verify the response includes expected fields
            assert hasattr(result, "price_usd")
            assert hasattr(result, "market_cap")
            assert hasattr(result, "volume_24h")
            assert hasattr(result, "change_24h")

    @pytest.mark.asyncio
    async def test_run_with_currency_parameter(self, tool, mock_price_response):
        """Test that NearPriceTool accepts currency parameter."""
        # Mock the async method that would make actual API calls
        with patch.object(tool, '_get_price_data', return_value=mock_price_response):
            # Run the tool with currency parameter
            result = await tool.arun("near", currency="EUR")
            
            # Verify the result is a PriceResponse instance
            assert isinstance(result, PriceResponse)
            
            # Verify the currency is set to EUR
            assert result.currency == "EUR"

    @pytest.mark.asyncio
    async def test_run_with_period_parameter(self, tool, mock_price_response):
        """Test that NearPriceTool accepts period parameter."""
        # Mock the async method that would make actual API calls
        with patch.object(tool, '_get_price_data', return_value=mock_price_response):
            # Run the tool with period parameter
            result = await tool.arun("near", period="7d")
            
            # Verify the result is a PriceResponse instance
            assert isinstance(result, PriceResponse)

    @pytest.mark.asyncio
    async def test_run_with_thresholds_parameter(self, tool, mock_price_response):
        """Test that NearPriceTool accepts thresholds parameter."""
        # Mock the async method that would make actual API calls
        with patch.object(tool, '_get_price_data', return_value=mock_price_response):
            # Run the tool with thresholds parameter
            result = await tool.arun("near", thresholds={">": 7.0})
            
            # Verify the result is a PriceResponse instance
            assert isinstance(result, PriceResponse)

    @pytest.mark.asyncio
    async def test_run_with_invalid_token(self, tool):
        """Test that NearPriceTool handles invalid token gracefully."""
        # Mock the async method that would make actual API calls
        with patch.object(tool, '_get_price_data', side_effect=Exception("Invalid token")):
            # Run the tool with invalid token
            with pytest.raises(Exception, match="Invalid token"):
                await tool.arun("invalid_token")

    @pytest.mark.asyncio
    async def test_run_with_no_data(self, tool):
        """Test that NearPriceTool handles no data from sources gracefully."""
        # Mock the async method that would make actual API calls
        with patch.object(tool, '_get_price_data', return_value=None):
            # Run the tool with no data
            with pytest.raises(Exception, match="No valid price responses provided"):
                await tool.arun("near")

    @pytest.mark.asyncio
    async def test_run_with_no_valid_prices(self, tool):
        """Test that NearPriceTool handles no valid prices from sources gracefully."""
        # Create mock response with no valid USD prices
        mock_response = PriceResponse(
            timestamp="2023-12-01T12:00:00Z",
            currency="USD",
            price_usd=None,
            price_btc=Decimal("0.00000521"),
            market_cap=Decimal("1200000000"),
            volume_24h=Decimal("85000000"),
            sources=["CoinGecko", "CoinMarketCap"],
            last_updated="2023-12-01T12:00:00Z",
            confidence_score=0.95
        )
        
        # Mock the async method that would make actual API calls
        with patch.object(tool, '_get_price_data', return_value=mock_response):
            # Run the tool with no valid USD prices
            with pytest.raises(Exception, match="No valid USD prices found across sources"):
                await tool.arun("near")

    @pytest.mark.asyncio
    async def test_run_with_case_insensitive_token_input(self, tool, mock_price_response):
        """Test that NearPriceTool normalizes case-insensitive token input like 'NEAR' and 'Near'."""
        # Mock the async method that would make actual API calls
        with patch.object(tool, '_get_price_data', return_value=mock_price_response):
            # Test with uppercase 'NEAR'
            result_upper = await tool.arun("NEAR")
            assert isinstance(result_upper, PriceResponse)
            assert result_upper.price_usd == Decimal("7.42")
            
            # Test with mixed case 'Near'
            result_mixed = await tool.arun("Near")
            assert isinstance(result_mixed, PriceResponse)
            assert result_mixed.price_usd == Decimal("7.42")
            
            # Test with lowercase 'near'
            result_lower = await tool.arun("near")
            assert isinstance(result_lower, PriceResponse)
            assert result_lower.price_usd == Decimal("7.42")
            
            # Verify all responses are identical
            assert result_upper == result_mixed == result_lower

    @pytest.mark.asyncio
    async def test_run_with_fallback_to_remaining_source(self, tool, mock_price_response):
        """Test that NearPriceTool falls back to remaining source when two sources fail."""
        # Mock responses from multiple sources
        failed_response_1 = Exception("Source 1 failed")
        failed_response_2 = Exception("Source 2 failed")
        successful_response = mock_price_response
        
        # Mock the _get_price_data method to simulate failures
        with patch.object(tool, '_get_price_data', side_effect=[
            failed_response_1,  # First source fails
            failed_response_2,  # Second source fails
            successful_response  # Third source succeeds
        ]):
            # Run the tool with valid input
            result = await tool.arun("near")
            
            # Verify the result is a PriceResponse instance
            assert isinstance(result, PriceResponse)
            
            # Verify the response contains valid data from the successful source
            assert result.price_usd == Decimal("7.42")
            assert result.currency == "USD"
            assert result.sources == ["CoinGecko", "CoinMarketCap"]
            assert result.confidence_score == 0.95
            
            # Verify the timestamp is set
            assert result.timestamp is not None
            
            # Verify the response includes expected fields
            assert hasattr(result, "price_usd")
            assert hasattr(result, "market_cap")
            assert hasattr(result, "volume_24h")
            assert hasattr(result, "change_24h")
