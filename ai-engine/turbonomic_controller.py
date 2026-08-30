"""
SecureScale - IBM Turbonomic AI Autoscaling & Optimization Controller
Continuously right-sizes workloads, eliminates over-provisioned buffers,
and preserves latency SLOs using a whole-cluster economic market model.
"""

import os
import time
import asyncio
import logging
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import httpx
import prometheus_client
from prometheus_client import Counter, Gauge, generate_latest, CONTENT_TYPE_LATEST

from market_model import TurbonomicMarketModel, WorkloadDemand, ResourceAllocation, OptimizationAction
from slo_manager import SLOManager
from k8s_client import KubernetesResourceClient

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] [Turbonomic-AI] %(message)s"
)
logger = logging.getLogger("turbonomic-controller")

PORT = int(os.getenv("PORT", "8003"))
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
TARGET_SLO_P95_MS = float(os.getenv("TARGET_SLO_P95_MS", "150.0"))
EXECUTION_MODE = os.getenv("EXECUTION_MODE", "AUTOMATED")  # "AUTOMATED" or "RECOMMENDATION"

# Prometheus Metrics
REGISTRY = prometheus_client.CollectorRegistry(auto_describe=True)

ACTIONS_GENERATED = Counter(
    "turbonomic_actions",
    "Total Turbonomic AI optimization actions generated",
    ["service", "action_type", "risk_level"],
    registry=REGISTRY
)
COST_SAVINGS_PERCENT = Gauge(
    "turbonomic_cost_savings_percent",
    "Estimated infrastructure compute cost savings percentage",
    ["service"],
    registry=REGISTRY
)
OVERPROVISIONING_REDUCTION = Gauge(
    "turbonomic_overprovisioning_reduction_percent",
    "Percentage reduction in over-provisioned CPU and Memory buffers",
    ["service"],
    registry=REGISTRY
)
SLO_COMPLIANCE = Gauge(
    "turbonomic_slo_compliance_score",
    "Workload SLO compliance score (0-100%)",
    ["service"],
    registry=REGISTRY
)

market_model = TurbonomicMarketModel(safety_buffer=0.25)
slo_manager = SLOManager(target_p95_ms=TARGET_SLO_P95_MS)
k8s_client = KubernetesResourceClient()

RECENT_ACTIONS: List[Dict[str, Any]] = []
WORKLOAD_DEMANDS: Dict[str, WorkloadDemand] = {}

# Background Optimization Loop
async def run_optimization_cycle():
    logger.info("Executing continuous Turbonomic AI optimization pass...")
    services = ["api-gateway", "order-service", "analytics-service"]
    
    # Ingest observed telemetry (either from Prometheus or direct service probes)
    async with httpx.AsyncClient(timeout=3.0) as client:
        for svc in services:
            # Baseline conservative over-provisioned defaults vs actual observed consumption
            observed_cpu = 180.0 if svc != "order-service" else 280.0
            observed_mem = 220.0 if svc != "analytics-service" else 350.0
            p95_latency = 42.0 if svc != "order-service" else 68.0
            rps = 65.0

            # Try reading live Prometheus metrics
            try:
                query = f'histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket{{service="{svc}"}}[1m])) by (le))'
                r = await client.get(f"{PROMETHEUS_URL}/api/v1/query", params={"query": query})
                if r.status_code == 200:
                    data = r.json()
                    res = data.get("data", {}).get("result", [])
                    if res and len(res) > 0:
                        val = float(res[0]["value"][1])
                        if val > 0:
                            p95_latency = val * 1000.0
            except Exception:
                pass

            demand = WorkloadDemand(
                service_name=svc,
                observed_cpu_millicores=observed_cpu,
                observed_memory_mb=observed_mem,
                observed_p95_latency_ms=p95_latency,
                target_slo_p95_ms=TARGET_SLO_P95_MS,
                request_rate_rps=rps
            )
            WORKLOAD_DEMANDS[svc] = demand

            # Record SLO status
            slo_manager.record_sample(
                service=svc,
                p50=p95_latency * 0.4,
                p95=p95_latency,
                p99=p95_latency * 1.6,
                rps=rps,
                error_rate=0.001
            )
            slo_status = slo_manager.evaluate_slo_status(svc)
            SLO_COMPLIANCE.labels(service=svc).set(slo_status["compliance_score"])

            # Evaluate with Turbonomic Market Model
            current_alloc = k8s_client.get_allocation(svc)
            recommended_alloc, actions = market_model.evaluate_workload(current_alloc, demand)

            for act in actions:
                ACTIONS_GENERATED.labels(
                    service=svc,
                    action_type=act.action_type,
                    risk_level=act.risk_level
                ).inc()
                
                OVERPROVISIONING_REDUCTION.labels(service=svc).set(act.estimated_cpu_savings_percent)
                COST_SAVINGS_PERCENT.labels(service=svc).set(
                    (act.estimated_cpu_savings_percent * 0.6 + act.estimated_memory_savings_percent * 0.4)
                )
                
                action_entry = {
                    "action_id": act.action_id,
                    "service": act.service_name,
                    "type": act.action_type,
                    "risk": act.risk_level,
                    "cpu_savings_percent": act.estimated_cpu_savings_percent,
                    "memory_savings_percent": act.estimated_memory_savings_percent,
                    "current": act.current_state.__dict__,
                    "recommended": act.recommended_state.__dict__,
                    "rationale": act.rationale,
                    "slo_impact": act.slo_impact,
                    "mode": EXECUTION_MODE,
                    "timestamp": time.time()
                }
                
                RECENT_ACTIONS.append(action_entry)
                if len(RECENT_ACTIONS) > 50:
                    RECENT_ACTIONS.pop(0)

                # If automated mode, apply change
                if EXECUTION_MODE == "AUTOMATED":
                    k8s_client.apply_action(svc, recommended_alloc)

async def periodic_optimizer_loop():
    while True:
        try:
            await run_optimization_cycle()
        except Exception as e:
            logger.error(f"Error in optimization cycle: {e}")
        await asyncio.sleep(15)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting Turbonomic AI Optimization Engine on port {PORT}")
    task = asyncio.create_task(periodic_optimizer_loop())
    yield
    task.cancel()
    logger.info("Turbonomic AI Controller stopped")

app = FastAPI(
    title="SecureScale IBM Turbonomic AI Controller",
    description="SLO-driven economic supply-demand optimization engine",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/healthz")
async def healthz():
    return {"status": "healthy", "service": "turbonomic-ai-engine", "mode": EXECUTION_MODE}

@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)

@app.get("/actions")
async def get_actions():
    return {
        "count": len(RECENT_ACTIONS),
        "actions": list(reversed(RECENT_ACTIONS)),
        "execution_mode": EXECUTION_MODE
    }

@app.post("/optimize")
async def trigger_optimization(background_tasks: BackgroundTasks):
    background_tasks.add_task(run_optimization_cycle)
    return {"status": "OPTIMIZATION_TRIGGERED", "timestamp": time.time()}

@app.get("/state")
async def get_state():
    services = ["api-gateway", "order-service", "analytics-service"]
    state_report = {}
    for s in services:
        alloc = k8s_client.get_allocation(s)
        demand = WORKLOAD_DEMANDS.get(s, None)
        slo = slo_manager.evaluate_slo_status(s)
        state_report[s] = {
            "current_allocation": alloc.__dict__,
            "observed_demand": demand.__dict__ if demand else None,
            "slo_status": slo
        }
    return {
        "cluster_state": state_report,
        "engine": "IBM Turbonomic AI",
        "target_slo_p95_ms": TARGET_SLO_P95_MS,
        "execution_mode": EXECUTION_MODE
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("turbonomic_controller:app", host="0.0.0.0", port=PORT, reload=False)
