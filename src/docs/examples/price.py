"""
Example: Real-time NEAR price query using NearPriceTool
Demonstrates how to use the NEARPriceTool to fetch real-time NEAR price data.
"""

from langchain_near_price import NEARPriceTool
from langchain_near_price.models import PriceResponse
from decimal import Decimal

def main():
    """Run a real-time NEAR price query and display the results."""
    # Initialize the NEAR price tool
    near_tool = NEARPriceTool()
    
    try:
        # Run the tool to get current NEAR price data
        response: PriceResponse = near_tool.run("near")
        
        # Display the results in a formatted way
        print("=" * 50)
        print("NEAR PRICE & MARKET DATA")
        print("=" * 50)
        print(f"Timestamp: {response.timestamp}")
        print(f"Current Price (USD): ${response.price_usd}")
        if response.price_btc:
            print(f"Current Price (BTC): {response.price_btc} BTC")
        print(f"Market Cap: ${response.market_cap:,}")
        print(f"24h Volume: ${response.volume_24h:,}")
        print(f"24h Change: {response.change_24h:+.2f}%")
        print(f"7d Change: {response.change_7d:+.2f}%")
        print(f"30d Change: {response.change_30d:+.2f}%")
        print(f"24h High: ${response.high_24h}")
        print(f"24h Low: ${response.low_24h}")
        print(f"Sources: {', '.join(response.sources)}")
        print(f"Confidence Score: {response.confidence_score:.2f}")
        
        # Display historical data if available
        if response.price_history:
            print(f"\nHistorical Data (last {len(response.price_history)} entries):")
            for i, record in enumerate(response.price_history[-5:], 1):
                print(f"  {i}. {record['timestamp']}: ${record['price']}")
        
        # Display active alerts if any
        if response.alerts:
            print(f"\nActive Alerts: {len(response.alerts)}")
            for alert in response.alerts:
                print(f"  Alert ID: {alert['alert_id']}")
                print(f"    Condition: {alert['condition']}")
                print(f"    Threshold: ${alert['threshold']}")
                print(f"    Trigger Count: {alert['trigger_count']}")
        
    except Exception as e:
        print(f"Error fetching NEAR price data: {e}")

if __name__ == "__main__":
    main()
