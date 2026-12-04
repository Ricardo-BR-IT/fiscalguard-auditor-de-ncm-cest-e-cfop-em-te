import pytest
from handler import execute_action, handle_webhook, FiscalGuardEngine

def test_validate_fiscal_compliance_primary_logic():
    """Test primary compliance logic with specific interstate/ST constraints."""
    payload = {
        "product_id": "12345678",
        "ncm_code": "8517.12.31",
        "destination_uf": "SP",
        "origin_uf": "SC",
        "is_st_applicable": True,
        "company_regime": "simples_nacional",
        "cfop_suggested": "5102"
    }
    # Origin SC != Dest SP, so CFOP 5102 is invalid (should be 6xxx)
    result = execute_action("validate_fiscal_compliance", payload, {})
    
    assert result["status"] == "non_compliant"
    assert result["details"]["ncm_valid"] is True
    assert result["details"]["tax_impact"]["is_blocked"] is True
    assert result["details"]["tax_impact"]["effective_rate"] == 0.0472  # 0.04 * 1.18

def test_secondary_actions_edge_cases():
    """Test sync and block actions with realistic B2B context."""
    # Test sync_tax_rule_updates
    ctx = {"access_token": "valid_token_123"}
    sync_res = execute_action("sync_tax_rule_updates", {}, ctx)
    assert sync_res["synced"] is True
    
    # Test block_invalid_nfe_emission
    block_res = execute_action("block_invalid_nfe_emission", {}, {})
    assert block_res["action"] == "block"
    assert "blocked_at" in block_res
    
    # Test unknown action
    unknown = execute_action("invalid_action", {}, {})
    assert unknown["status"] == "error"

def test_handle_webhook_integration():
    """Test webhook event processing for order creation."""
    payload = {
        "ncm": "1234.56.78",
        "cfop": "6102",
        "regime": "regime_normal",
        "origin_uf": "SP",
        "destination_uf": "RJ"
    }
    result = handle_webhook("order.created", payload, {"access_token": "x"})
    
    assert result["handled"] is True
    assert result["event_type"] == "order.created"
    assert result["compliance_check"]["status"] == "compliant"
    assert result["compliance_check"]["details"]["tax_impact"]["effective_rate"] == 0.18

def test_boundary_and_invalid_inputs():
    """Test resilience against malformed data and boundary conditions."""
    # Invalid NCM format
    res_ncm = execute_action("validate_fiscal_compliance", {"ncm_code": "123"}, {})
    assert res_ncm["details"]["ncm_valid"] is False
    
    # Invalid payload type
    with pytest.raises(ValueError, match="Invalid payload format"):
        execute_action("validate_fiscal_compliance", "not_a_dict", {})
        
    # Unhandled webhook event
    res_hook = handle_webhook("unknown.event", {}, {})
    assert res_hook["handled"] is False
    
    # FiscalGuardEngine direct validation
    assert FiscalGuardEngine.validate_ncm("1234.56.78") is True
    assert FiscalGuardEngine.validate_ncm("12345678") is False

def test_tax_calculation_precision():
    """Verify decimal rounding logic for tax rates."""
    # regime_normal: 0.18 * 1.35 = 0.243
    res = FiscalGuardEngine.calculate_tax_impact("6102", "regime_normal", True, "SP", "MG")
    assert res["effective_rate"] == 0.243
    
    # simples_nacional: 0.04 * 1.18 = 0.0472
    res2 = FiscalGuardEngine.calculate_tax_impact("6102", "simples_nacional", True, "SP", "MG")
    assert res2["effective_rate"] == 0.0472