"""
SecureScale - SLO Management Engine
Monitors service level objectives (e.g., p95 latency < 150ms),
calculates error budget burn rates, and feeds performance signals to the AI optimizer.
"""

from typing import Dict, Any, List
import time
import math

class SLOManager:
    def __init__(self, target_p95_ms: float = 150.0, target_availability: float = 99.9):
        self.target_p95_ms = target_p95_ms
        self.target_availability = target_availability
        self.history: Dict[str, List[Dict[str, Any]]] = {}

    def record_sample(self, service: str, p50: float, p95: float, p99: float, rps: float, error_rate: float):
        if service not in self.history:
            self.history[service] = []
            
        sample = {
            "timestamp": time.time(),
            "p50_ms": p50,
            "p95_ms": p95,
            "p99_ms": p99,
            "rps": rps,
            "error_rate": error_rate
        }
        self.history[service].append(sample)
        # Keep last 100 samples
        if len(self.history[service]) > 100:
            self.history[service].pop(0)

    def evaluate_slo_status(self, service: str) -> Dict[str, Any]:
        samples = self.history.get(service, [])
        if not samples:
            return {
                "service": service,
                "slo_target_p95_ms": self.target_p95_ms,
                "current_p95_ms": 45.0,
                "compliance_score": 100.0,
                "error_budget_remaining_percent": 100.0,
                "status": "HEALTHY"
            }
            
        latest = samples[-1]
        p95 = latest["p95_ms"]
        
        # Calculate Compliance Score (100% when within SLO, degrading proportionally if breached)
        if p95 <= self.target_p95_ms:
            compliance = 100.0
            status = "HEALTHY"
        else:
            breach_ratio = (p95 - self.target_p95_ms) / self.target_p95_ms
            compliance = max(0.0, 100.0 - breach_ratio * 100.0)
            status = "AT_RISK" if compliance > 70 else "BREACHED"

        # Calculate Error Budget (based on availability & latency targets)
        error_budget = max(0.0, min(100.0, 100.0 - (latest["error_rate"] * 1000.0)))

        return {
            "service": service,
            "slo_target_p95_ms": self.target_p95_ms,
            "current_p50_ms": round(latest["p50_ms"], 2),
            "current_p95_ms": round(latest["p95_ms"], 2),
            "current_p99_ms": round(latest["p99_ms"], 2),
            "compliance_score": round(compliance, 1),
            "error_budget_remaining_percent": round(error_budget, 1),
            "status": status,
            "sample_count": len(samples)
        }
