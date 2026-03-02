"""
Example: Historical NEAR price data query using NearPriceTool
Demonstrates how to use the NearPriceTool to fetch historical NEAR price data.
"""

from langchain_near_price import NEARPriceTool
from langchain_near_price.models import PriceResponse
from decimal import Decimal

def main():
    """Run a historical NEAR price query and display the results."""
    # Initialize the NEAR price tool
    near_tool = NEARPriceTool()
    
    try:
        # Run the tool to get historical NEAR price data for the last 7 days
        response: PriceResponse = near_tool.run("near", period="7d")
        
        # Display the results in a formatted way
        print("=" * 60)
        print("HISTORICAL NEAR PRICE DATA (LAST 7 DAYS)")
        print("=" * 60)
        print(f"Timestamp: {response.timestamp}")
        print(f"Current Price (USD): ${response.price_usd}")
        print(f"7-day Change: {response.change_7d:+.2f}%")
        print(f"Sources: {', '.join(response.sources)}")
        print(f"Confidence Score: {response.confidence_score:.2f}")
        
        # Display historical price data
        if response.price_history:
            print(f"\nHistorical Price Data (last {len(response.price_history)} days):")
            print(f"{'Date':<12} {'Price (USD)':<15} {'Change (%)':<12}")
            print("-" * 40)
            
            # Sort by timestamp in descending order (most recent first)
            sorted_history = sorted(response.price_history, key=lambda x: x['timestamp'], reverse=True)
            
            for i, record in enumerate(sorted_history, 1):
                timestamp = record['timestamp']
                price = record['price']
                # Calculate change from previous day if available
                change = "N/A"
                if i < len(sorted_history):
                    prev_price = sorted_history[i]['price']
                    change = f"{(Decimal(str(price)) - Decimal(str(prev_price))) / Decimal(str(prev_price)) * 100:.2f}%"
                
                # Format date from ISO timestamp
                date_str = timestamp.split('T')[0] if 'T' in timestamp else timestamp
                
                print(f"{date_str:<12} ${price:<14.2f} {change:<12}")
        
        # Display additional market metrics
        if response.market_cap:
            print(f"\nMarket Cap: ${response.market_cap:,}")
        if response.volume_24h:
            print(f"24h Volume: ${response.volume_24h:,}")
            
    except Exception as e:
        print(f"Error fetching historical NEAR price data: {e}")

if __name__ == "__main__":
    main()
