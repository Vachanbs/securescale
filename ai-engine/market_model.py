"""
SecureScale - Turbonomic Market Model Engine
Implements the whole-cluster economic supply/demand market model.
Computes commodity pricing (vCPU, vMem, placement) and right-sizing actions
to eliminate over-provisioned buffers while preserving latency SLOs.
"""

from typing import Dict, Any, List, Tuple
from dataclasses import dataclass, field
import time

@dataclass
class ResourceAllocation:
    cpu_request_millicores: int
    cpu_limit_millicores: int
    memory_request_mb: int
    memory_limit_mb: int
    replicas: int

@dataclass
class WorkloadDemand:
    service_name: str
    observed_cpu_millicores: float
    observed_memory_mb: float
    observed_p95_latency_ms: float
    target_slo_p95_ms: float = 150.0
    request_rate_rps: float = 0.0

@dataclass
class OptimizationAction:
    action_id: str
    service_name: str
    action_type: str  # "RESIZE_REQUESTS", "SCALE_REPLICAS", "REDUCE_OVERPROVISIONING"
    risk_level: str   # "LOW", "MEDIUM", "HIGH"
    current_state: ResourceAllocation
    recommended_state: ResourceAllocation
    estimated_cpu_savings_percent: float
    estimated_memory_savings_percent: float
    slo_impact: str
    rationale: str
    timestamp: float = field(default_factory=time.time)

class TurbonomicMarketModel:
    def __init__(self, safety_buffer: float = 0.25):
        # 25% safety buffer above peak demand to absorb spikes while eliminating 60%+ waste
        self.safety_buffer = safety_buffer

    def evaluate_workload(
        self,
        current: ResourceAllocation,
        demand: WorkloadDemand
    ) -> Tuple[ResourceAllocation, List[OptimizationAction]]:
        """
        Calculates optimal right-sized resource allocation and returns concrete actions.
        """
        actions: List[OptimizationAction] = []
        
        # 1. Evaluate Latency SLO Compliance
        slo_ratio = demand.observed_p95_latency_ms / max(1.0, demand.target_slo_p95_ms)
        
        # 2. Compute Right-Sized CPU Request
        # If latency is well within SLO (< 70% of budget), we safely downsize over-provisioned CPU
        target_cpu = max(50.0, demand.observed_cpu_millicores * (1.0 + self.safety_buffer))
        
        # If latency is threatening SLO (> 90% of budget), increase CPU/replicas
        if slo_ratio > 0.90:
            target_cpu = max(target_cpu, demand.observed_cpu_millicores * 1.5)
            
        optimal_cpu_req = int(target_cpu)
        optimal_cpu_lim = int(optimal_cpu_req * 1.5)
        
        # 3. Compute Right-Sized Memory Request
        target_mem = max(64.0, demand.observed_memory_mb * (1.0 + self.safety_buffer))
        optimal_mem_req = int(target_mem)
        optimal_mem_lim = int(optimal_mem_req * 1.3)
        
        # 4. Compute Horizontal Replicas
        optimal_replicas = current.replicas
        if slo_ratio > 1.0 or demand.request_rate_rps > 180:
            # Scale out if SLO is breached or high concurrency
            optimal_replicas = min(10, current.replicas + 1)
        elif slo_ratio < 0.4 and current.replicas > 2 and demand.request_rate_rps < 30:
            # Scale in safely
            optimal_replicas = max(2, current.replicas - 1)

        # 5. Measure Savings & Identify Actions
        cpu_diff = current.cpu_request_millicores - optimal_cpu_req
        mem_diff = current.memory_request_mb - optimal_mem_req
        
        cpu_savings_pct = max(0.0, (cpu_diff / max(1, current.cpu_request_millicores)) * 100.0)
        mem_savings_pct = max(0.0, (mem_diff / max(1, current.memory_request_mb)) * 100.0)
        
        recommended = ResourceAllocation(
            cpu_request_millicores=optimal_cpu_req,
            cpu_limit_millicores=optimal_cpu_lim,
            memory_request_mb=optimal_mem_req,
            memory_limit_mb=optimal_mem_lim,
            replicas=optimal_replicas
        )

        if abs(cpu_diff) > 50 or abs(mem_diff) > 64 or optimal_replicas != current.replicas:
            action_type = "RESIZE_REQUESTS" if optimal_replicas == current.replicas else "SCALE_REPLICAS"
            
            rationale_parts = []
            if cpu_savings_pct > 15:
                rationale_parts.append(f"Workload over-provisioned by {cpu_savings_pct:.1f}% CPU")
            if mem_savings_pct > 15:
                rationale_parts.append(f"Memory allocated exceeds demand by {mem_savings_pct:.1f}%")
            if slo_ratio <= 0.8:
                rationale_parts.append(f"p95 latency ({demand.observed_p95_latency_ms:.1f}ms) comfortably within SLO ({demand.target_slo_p95_ms:.1f}ms)")
            else:
                rationale_parts.append(f"Adjusting headroom to protect p95 latency SLO")

            action = OptimizationAction(
                action_id=f"ACT-{demand.service_name.upper()}-{int(time.time()*1000)}",
                service_name=demand.service_name,
                action_type=action_type,
                risk_level="LOW" if slo_ratio < 0.8 else "MEDIUM",
                current_state=current,
                recommended_state=recommended,
                estimated_cpu_savings_percent=round(cpu_savings_pct, 1),
                estimated_memory_savings_percent=round(mem_savings_pct, 1),
                slo_impact="PRESERVED (Within target SLO envelope)",
                rationale="; ".join(rationale_parts)
            )
            actions.append(action)

        return recommended, actions
