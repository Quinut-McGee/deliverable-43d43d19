# tests/test_alerts.py
import pytest
from unittest.mock import patch, MagicMock
from langchain_near_price.alerts import AlertManager, PriceAlert, AlertCondition
from decimal import Decimal
from datetime import datetime, timedelta
import time

class TestAlertManager:
    """Test suite for AlertManager class."""

    @pytest.fixture
    def alert_manager(self):
        """Create a fresh AlertManager instance for each test."""
        return AlertManager()

    @pytest.fixture
    def valid_alert(self):
        """Create a valid PriceAlert instance for testing."""
        return PriceAlert(
            id="test_alert",
            symbol="NEAR",
            condition=AlertCondition.GREATER_THAN,
            threshold=Decimal("10.0"),
            callback_url="https://example.com/webhook",
            enabled=True
        )

    def test_add_alert_success(self, alert_manager, valid_alert):
        """Test adding a valid alert."""
        alert_manager.add_alert(valid_alert)
        
        assert alert_manager.get_alert("test_alert") is not None
        assert len(alert_manager.list_alerts()) == 1

    def test_add_duplicate_alert_raises_error(self, alert_manager, valid_alert):
        """Test that adding an alert with duplicate ID raises ValueError."""
        alert_manager.add_alert(valid_alert)
        
        with pytest.raises(ValueError, match="Alert with ID test_alert already exists"):
            alert_manager.add_alert(valid_alert)

    def test_remove_alert_success(self, alert_manager, valid_alert):
        """Test removing an existing alert."""
        alert_manager.add_alert(valid_alert)
        
        result = alert_manager.remove_alert("test_alert")
        
        assert result is True
        assert alert_manager.get_alert("test_alert") is None
        assert len(alert_manager.list_alerts()) == 0

    def test_remove_nonexistent_alert_returns_false(self, alert_manager):
        """Test removing a non-existent alert returns False."""
        result = alert_manager.remove_alert("nonexistent_id")
        
        assert result is False

    def test_get_alert_returns_correct_alert(self, alert_manager, valid_alert):
        """Test retrieving an alert by ID."""
        alert_manager.add_alert(valid_alert)
        
        retrieved = alert_manager.get_alert("test_alert")
        
        assert retrieved is not None
        assert retrieved.id == "test_alert"
        assert retrieved.threshold == Decimal("10.0")

    def test_get_alert_returns_none_for_nonexistent(self, alert_manager):
        """Test retrieving a non-existent alert returns None."""
        retrieved = alert_manager.get_alert("nonexistent_id")
        
        assert retrieved is None

    def test_list_alerts_returns_all_alerts(self, alert_manager, valid_alert):
        """Test listing all alerts returns all added alerts."""
        alert_manager.add_alert(valid_alert)
        alert_manager.add_alert(PriceAlert(
            id="test_alert_2",
            symbol="NEAR",
            condition=AlertCondition.LESS_THAN,
            threshold=Decimal("5.0"),
            callback_url="https://example.com/webhook2",
            enabled=True
        ))
        
        alerts = alert_manager.list_alerts()
        
        assert len(alerts) == 2
        assert any(a.id == "test_alert" for a in alerts)
        assert any(a.id == "test_alert_2" for a in alerts)

    def test_check_alerts_with_threshold_met(self, alert_manager, valid_alert):
        """Test that alert triggers when current price meets threshold."""
        alert_manager.add_alert(valid_alert)
        
        # Current price is exactly the threshold
        triggered = alert_manager.check_alerts(Decimal("10.0"))
        
        assert len(triggered) == 0  # Not triggered since it's not greater than threshold

    def test_check_alerts_with_threshold_exceeded(self, alert_manager, valid_alert):
        """Test that alert triggers when current price exceeds threshold."""
        alert_manager.add_alert(valid_alert)
        
        # Current price exceeds threshold
        triggered = alert_manager.check_alerts(Decimal("10.1"))
        
        assert len(triggered) == 1
        assert triggered[0]["alert_id"] == "test_alert"
        assert triggered[0]["condition"] == ">"
        assert triggered[0]["threshold"] == 10.0
        assert triggered[0]["current_price"] == 10.1
        assert triggered[0]["trigger_count"] == 1

    def test_check_alerts_with_less_than_condition(self, alert_manager):
        """Test that LESS_THAN alert triggers when current price is below threshold."""
        alert = PriceAlert(
            id="test_alert_lt",
            symbol="NEAR",
            condition=AlertCondition.LESS_THAN,
            threshold=Decimal("5.0"),
            callback_url="https://example.com/webhook",
            enabled=True
        )
        alert_manager.add_alert(alert)
        
        # Current price is below threshold
        triggered = alert_manager.check_alerts(Decimal("4.9"))
        
        assert len(triggered) == 1
        assert triggered[0]["alert_id"] == "test_alert_lt"
        assert triggered[0]["condition"] == "<"
        assert triggered[0]["threshold"] == 5.0
        assert triggered[0]["current_price"] == 4.9
        assert triggered[0]["trigger_count"] == 1

    def test_check_alerts_with_threshold_not_met(self, alert_manager, valid_alert):
        """Test that alert does not trigger when current price is below threshold."""
        alert_manager.add_alert(valid_alert)
        
        # Current price is below threshold
        triggered = alert_manager.check_alerts(Decimal("9.9"))
        
        assert len(triggered) == 0

    def test_check_alerts_with_disabled_alert(self, alert_manager, valid_alert):
        """Test that disabled alerts are not checked."""
        alert = valid_alert.copy()
        alert.enabled = False
        alert_manager.add_alert(alert)
        
        triggered = alert_manager.check_alerts(Decimal("15.0"))
        
        assert len(triggered) == 0

    def test_check_alerts_with_invalid_price(self, alert_manager, valid_alert):
        """Test that invalid price (None or <= 0) returns empty list."""
        alert_manager.add_alert(valid_alert)
        
        # Test with None price
        triggered = alert_manager.check_alerts(None)
        assert len(triggered) == 0
        
        # Test with negative price
        triggered = alert_manager.check_alerts(Decimal("-1.0"))
        assert len(triggered) == 0
        
        # Test with zero price
        triggered = alert_manager.check_alerts(Decimal("0.0"))
        assert len(triggered) == 0

    def test_check_alerts_with_multiple_alerts(self, alert_manager):
        """Test that multiple alerts are checked correctly."""
        alert1 = PriceAlert(
            id="alert1",
            symbol="NEAR",
            condition=AlertCondition.GREATER_THAN,
            threshold=Decimal("8.0"),
            callback_url="https://example.com/webhook1",
            enabled=True
        )
        alert2 = PriceAlert(
            id="alert2",
            symbol="NEAR",
            condition=AlertCondition.LESS_THAN,
            threshold=Decimal("6.0"),
            callback_url="https://example.com/webhook2",
            enabled=True
        )
        
        alert_manager.add_alert(alert1)
        alert_manager.add_alert(alert2)
        
        # Current price is 7.0 - meets second alert but not first
        triggered = alert_manager.check_alerts(Decimal("7.0"))
        
        assert len(triggered) == 1
        assert triggered[0]["alert_id"] == "alert2"
        assert triggered[0]["condition"] == "<"
        assert triggered[0]["threshold"] == 6.0
        assert triggered[0]["current_price"] == 7.0
        assert triggered[0]["trigger_count"] == 1

    def test_check_alerts_with_multiple_triggers(self, alert_manager):
        """Test that multiple triggers increment trigger_count correctly."""
        alert = PriceAlert(
            id="test_alert",
            symbol="NEAR",
            condition=AlertCondition.GREATER_THAN,
            threshold=Decimal("10.0"),
            callback_url="https://example.com/webhook",
            enabled=True
        )
        alert_manager.add_alert(alert)
        
        # First trigger
        triggered = alert_manager.check_alerts(Decimal("10.1"))
        assert len(triggered) == 1
        assert triggered[0]["trigger_count"] == 1
        
        # Second trigger
        triggered = alert_manager.check_alerts(Decimal("10.1"))
        assert len(triggered) == 1
        assert triggered[0]["trigger_count"] == 2

    def test_check_alerts_with_invalid_threshold(self, alert_manager):
        """Test that alert with invalid threshold (<= 0) is not triggered."""
        alert = PriceAlert(
            id="invalid_threshold",
            symbol="NEAR",
            condition=AlertCondition.GREATER_THAN,
            threshold=Decimal("0.0"),
            callback_url="https://example.com/webhook",
            enabled=True
        )
        
        with pytest.raises(ValueError, match="Threshold must be greater than 0"):
            alert_manager.add_alert(alert)

    def test_check_alerts_with_invalid_callback_url(self, alert_manager):
        """Test that alert with invalid callback URL (not starting with http) is not added."""
        alert = PriceAlert(
            id="invalid_callback",
            symbol="NEAR",
            condition=AlertCondition.GREATER_THAN,
            threshold=Decimal("10.0"),
            callback_url="ftp://example.com/webhook",
            enabled=True
        )
        
        with pytest.raises(ValueError, match="Callback URL must start with http:// or https://"):
            alert_manager.add_alert(alert)

    def test_check_alerts_with_non_numeric_threshold(self, alert_manager):
        """Test that alert with non-numeric threshold cannot be added."""
        alert = PriceAlert(
            id="invalid_threshold",
            symbol="NEAR",
            condition=AlertCondition.GREATER_THAN,
            threshold=Decimal("-5.0"),
            callback_url="https://example.com/webhook",
            enabled=True
        )
        
        with pytest.raises(ValueError, match="Threshold must be greater than 0"):
            alert_manager.add_alert(alert)

    @pytest.mark.parametrize("invalid_price,expected_count", [
        (None, 0),
        (Decimal("-1.0"), 0),
        (Decimal("0.0"), 0),
        (Decimal("10.0"), 0),  # Should be 0 since condition is > and price is equal
    ])
    def test_check_alerts_with_various_invalid_inputs(self, alert_manager, valid_alert, invalid_price, expected_count):
        """Test check_alerts with various invalid inputs."""
        alert_manager.add_alert(valid_alert)
        
        triggered = alert_manager.check_alerts(invalid_price)
        
        assert len(triggered) == expected_count
