import json
import hmac
import hashlib
import re
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
from typing import Dict, Any

class FiscalGuardEngine:
    """Core logic for Brazilian fiscal compliance and NCM/CFOP validation."""
    
    # CFOP mapping for internal/external validation
    # 5xxx: State, 6xxx: Interstate, 7xxx: Export
    TAX_RULES = {
        "simples_nacional": {"icms_base": Decimal("0.04"), "st_multiplier": Decimal("1.18")},
        "regime_normal": {"icms_base": Decimal("0.18"), "st_multiplier": Decimal("1.35")}
    }

    @staticmethod
    def get_now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def validate_ncm(ncm: str) -> bool:
        """Validates NCM format (8 digits with dots)."""
        return bool(re.match(r"^\d{4}\.\d{2}\.\d{2}$", ncm))

    @staticmethod
    def calculate_tax_impact(cfop: str, regime: str, is_st: bool, origin: str, dest: str) -> Dict[str, Any]:
        """Calculates effective tax burden and compliance status."""
        rule = FiscalGuardEngine.TAX_RULES.get(regime, FiscalGuardEngine.TAX_RULES["simples_nacional"])
        base = rule["icms_base"]
        if is_st:
            base *= rule["st_multiplier"]
        
        # Logic: Interstate (6xxx) requires ST check. 
        # If origin == dest, CFOP must be 5xxx.
        is_interstate = origin != dest
        cfop_valid = (is_interstate and cfop.startswith("6")) or (not is_interstate and cfop.startswith("5"))
        
        return {
            "effective_rate": float(base.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)),
            "is_blocked": not cfop_valid,
            "cfop_valid": cfop_valid
        }

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Executes fiscal compliance actions for Bling ERP integration."""
    if not isinstance(payload, dict):
        raise ValueError("Invalid payload format")

    if action == "validate_fiscal_compliance":
        ncm = payload.get("ncm_code", "")
        cfop = payload.get("cfop_suggested", "5102")
        regime = payload.get("company_regime", "simples_nacional")
        is_st = payload.get("is_st_applicable", False)
        origin = payload.get("origin_uf", "SP")
        dest = payload.get("destination_uf", "SP")
        
        valid_ncm = FiscalGuardEngine.validate_ncm(ncm)
        tax_data = FiscalGuardEngine.calculate_tax_impact(cfop, regime, is_st, origin, dest)
        
        # Compliance is true if NCM is valid AND CFOP matches state logic
        is_compliant = valid_ncm and not tax_data["is_blocked"]
        
        return {
            "status": "compliant" if is_compliant else "non_compliant",
            "details": {
                "ncm_valid": valid_ncm,
                "tax_impact": tax_data,
                "timestamp": FiscalGuardEngine.get_now()
            }
        }

    elif action == "sync_tax_rule_updates":
        return {"synced": bool(tenant_ctx.get("access_token")), "last_sync": FiscalGuardEngine.get_now()}

    elif action == "block_invalid_nfe_emission":
        return {"action": "block", "reason": "Compliance violation", "blocked_at": FiscalGuardEngine.get_now()}

    return {"status": "error", "message": "Unknown action"}

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classifies and processes Bling webhook events."""
    if event_type in ["order.created", "orders/paid"]:
        compliance = execute_action("validate_fiscal_compliance", {
            "ncm_code": payload.get("ncm", "0000.00.00"),
            "cfop_suggested": payload.get("cfop", "5102"),
            "company_regime": payload.get("regime", "simples_nacional"),
            "origin_uf": payload.get("origin_uf", "SP"),
            "destination_uf": payload.get("destination_uf", "SP")
        }, tenant_ctx)
        return {"handled": True, "event_type": event_type, "compliance_check": compliance}
    
    return {"handled": False, "event_type": event_type, "processed_at": FiscalGuardEngine.get_now()}

def verify_signature(payload_str: str, signature: str, secret: str) -> bool:
    """Verifies HMAC-SHA256 signature for incoming webhooks."""
    expected = hmac.new(secret.encode(), payload_str.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)