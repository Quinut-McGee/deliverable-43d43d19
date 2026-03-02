"""
Example: Price alerts using NearPriceTool
Demonstrates how to use the NearPriceTool with price alerts to monitor NEAR price thresholds.
"""

from langchain_near_price import NEARPriceTool, AlertManager, PriceAlert, AlertCondition
from decimal import Decimal

def main():
    """Run a price alert example using NearPriceTool."""
    # Initialize the NEAR price tool
    near_tool = NEARPriceTool()
    
    # Initialize alert manager
    alert_manager = AlertManager()
    
    # Create a price alert for when NEAR price exceeds $10.00
    alert = PriceAlert(
        id="near_above_10",
        symbol="NEAR",
        condition=AlertCondition.GREATER_THAN,
        threshold=Decimal("10.0"),
        callback_url="https://your-webhook.com/alert",
        enabled=True
    )
    
    # Add the alert to the manager
    alert_manager.add_alert(alert)
    
    try:
        # Run the tool with price alerts configuration
        # This will check if the current price meets the alert threshold
        response = near_tool.run("near", thresholds={">": 10.0})
        
        # Check if any alerts were triggered
        current_price = response.price_usd
        triggered_alerts = alert_manager.check_alerts(current_price)
        
        # Display the results
        print("=" * 50)
        print("PRICE ALERT EXAMPLE")
        print("=" * 50)
        print(f"Current NEAR Price: ${current_price}")
        print(f"Alert Threshold: > $10.00")
        
        if triggered_alerts:
            print(f"\n✅ ALERT TRIGGERED!")
            for alert in triggered_alerts:
                print(f"  Alert ID: {alert['alert_id']}")
                print(f"  Condition: {alert['condition']}")
                print(f"  Threshold: ${alert['threshold']}")
                print(f"  Current Price: ${alert['current_price']}")
                print(f"  Trigger Count: {alert['trigger_count']}")
                print(f"  Timestamp: {alert['timestamp']}")
        else:
            print(f"\n❌ No alerts triggered. Current price (${current_price}) is below threshold.")
            
        # Display the full response from the tool
        print(f"\nTool Response: {response}")
        
    except Exception as e:
        print(f"Error during price alert check: {e}")

if __name__ == "__main__":
    main()
