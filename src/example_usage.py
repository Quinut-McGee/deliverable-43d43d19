# example_usage.py
from langchain_near_price import NearPriceTool
from langchain_near_price.models import PriceResponse

async def main():
    # Initialize the NearPriceTool
    near_tool = NearPriceTool()
    
    try:
        # Run a simple query for NEAR price data
        response: PriceResponse = await near_tool.arun("near")
        
        # Print the current NEAR price in USD
        print(f"Current NEAR price: ${response.price_usd}")
        
        # Verify the response contains valid data
        assert response.price_usd > 0
        assert response.currency == "USD"
        assert len(response.sources) > 0
        
        print("NearPriceTool query successful with valid output")
        
    except Exception as e:
        print(f"Error during NearPriceTool execution: {e}")

# Run the example
if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
