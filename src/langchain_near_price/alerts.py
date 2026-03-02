# langchain_near_price/alerts.py
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, validator
from decimal import Decimal
from datetime import datetime, timedelta
from enum import Enum

class AlertCondition(str, Enum):
    """Supported alert conditions."""
    GREATER_THAN = ">"
    LESS_THAN = "<"

class PriceAlert(BaseModel):
    """
    Model for a price alert configuration.
    
    This model represents a price alert for a specific token that triggers when
    the price crosses a specified threshold. Supports both greater-than and
    less-than conditions with callback URLs for integration with external systems.
    
    Attributes:
        id: Unique identifier for the alert
        symbol: Token symbol to monitor (default: NEAR)
        condition: Alert condition (GREATER_THAN or LESS_THAN)
        threshold: Price threshold to trigger alert
        callback_url: URL to call when alert triggers (optional)
        enabled: Whether the alert is active (default: True)
        created_at: Timestamp when the alert was created
        last_triggered: Timestamp of last trigger (optional)
        trigger_count: Number of times alert has triggered (default: 0)
    """
    id: str = Field(..., description="Unique identifier for the alert")
    symbol: str = Field(default="NEAR", description="Token symbol to monitor")
    condition: AlertCondition = Field(..., description="Alert condition: > or <")
    threshold: Decimal = Field(..., description="Price threshold to trigger alert")
    callback_url: Optional[str] = Field(None, description="URL to call when alert triggers")
    enabled: bool = Field(default=True, description="Whether the alert is active")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_triggered: Optional[datetime] = Field(None, description="Timestamp of last trigger")
    trigger_count: int = Field(default=0, description="Number of times alert has triggered")

    @validator('threshold')
    def validate_threshold(cls, v):
        """
        Validate that threshold is greater than 0.
        
        Args:
            v: Threshold value to validate
            
        Returns:
            Validated threshold value
            
        Raises:
            ValueError: If threshold is less than or equal to 0
        """
        if v <= 0:
            raise ValueError("Threshold must be greater than 0")
        return v

    @validator('callback_url')
    def validate_callback_url(cls, v):
        """
        Validate that callback URL starts with http:// or https://.
        
        Args:
            v: Callback URL to validate
            
        Returns:
            Validated callback URL
            
        Raises:
            ValueError: If URL doesn't start with http:// or https://
        """
        if v and not v.startswith(('http://', 'https://')):
            raise ValueError("Callback URL must start with http:// or https://")
        return v

class AlertManager:
    """
    Manages price alerts, checks thresholds, and triggers callbacks.
    
    This class provides a complete system for managing price alerts for cryptocurrency
    tokens. It supports adding, removing, retrieving and checking alerts against
    current market prices. When alerts are triggered, they update their state and
    return detailed information about the trigger event.
    
    Attributes:
        alerts: Dictionary mapping alert IDs to PriceAlert instances
    """
    
    def __init__(self):
        """
        Initialize an empty alert manager.
        """
        self.alerts: Dict[str, PriceAlert] = {}
    
    def add_alert(self, alert: PriceAlert) -> None:
        """
        Add a new price alert.
        
        Args:
            alert: PriceAlert instance to add
            
        Raises:
            ValueError: If alert ID already exists
        """
        if alert.id in self.alerts:
            raise ValueError(f"Alert with ID {alert.id} already exists")
        self.alerts[alert.id] = alert
    
    def remove_alert(self, alert_id: str) -> bool:
        """
        Remove an alert by ID.
        
        Args:
            alert_id: ID of the alert to remove
            
        Returns:
            True if removed, False if not found
        """
        if alert_id in self.alerts:
            del self.alerts[alert_id]
            return True
        return False
    
    def get_alert(self, alert_id: str) -> Optional[PriceAlert]:
        """
        Retrieve an alert by ID.
        
        Args:
            alert_id: ID of the alert
            
        Returns:
            PriceAlert if found, None otherwise
        """
        return self.alerts.get(alert_id)
    
    def list_alerts(self) -> List[PriceAlert]:
        """
        Get all active alerts.
        
        Returns:
            List of all price alerts in the manager
        """
        return list(self.alerts.values())
    
    def check_alerts(self, current_price: Decimal) -> List[Dict[str, Any]]:
        """
        Check all active alerts against the current price and trigger if needed.
        
        This method evaluates each active alert against the current price to determine
        if any conditions are met. When an alert condition is satisfied, the alert's
        state is updated (last_triggered timestamp and trigger_count) and a trigger
        event is returned.
        
        Args:
            current_price: Current price to compare against thresholds
            
        Returns:
            List of triggered alerts with details (id, condition, threshold, current_price, timestamp)
        """
        triggered_alerts = []
        
        # Handle invalid inputs
        if current_price is None or current_price <= 0:
            return triggered_alerts
        
        for alert in self.alerts.values():
            if not alert.enabled:
                continue
                
            try:
                # Check if condition is met
                triggered = False
                if alert.condition == AlertCondition.GREATER_THAN:
                    triggered = current_price > alert.threshold
                elif alert.condition == AlertCondition.LESS_THAN:
                    triggered = current_price < alert.threshold
                
                if triggered:
                    # Update alert state
                    alert.last_triggered = datetime.utcnow()
                    alert.trigger_count += 1
                    
                    # Create trigger response
                    trigger_info = {
                        "alert_id": alert.id,
                        "symbol": alert.symbol,
                        "condition": alert.condition,
                        "threshold": float(alert.threshold),
                        "current_price": float(current_price),
                        "timestamp": alert.last_triggered.isoformat(),
                        "trigger_count": alert.trigger_count
                    }
                    
                    triggered_alerts.append(trigger_info)
                    
            except Exception as e:
                # Log error but continue with other alerts
                continue
        
        return triggered_alerts
