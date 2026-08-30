"""
SecureScale - Analytics Microservice
Provides aggregation query processing, statistical computations,
background worker tasks, and Prometheus metric exporters.
"""

import os
import time
import math
import random
import logging
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response, HTTPException, status
from pydantic import BaseModel, Field
import prometheus_client
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s"
)
logger = logging.getLogger("analytics-service")

SERVICE_NAME = "analytics-service"
PORT = int(os.getenv("PORT", "8002"))

# Prometheus Metrics
REGISTRY = prometheus_client.CollectorRegistry(auto_describe=True)

RECORDS_PROCESSED = Counter(
    "analytics_records_processed",
    "Total analytical records processed",
    ["service", "metric_type"],
    registry=REGISTRY
)
QUERY_LATENCY = Histogram(
    "analytics_query_duration_seconds",
    "Time spent computing analytics aggregation in seconds",
    ["service", "metric_type"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0],
    registry=REGISTRY
)
QUEUE_SIZE = Gauge(
    "analytics_batch_queue_size",
    "Current queued items for background batch aggregation",
    ["service"],
    registry=REGISTRY
)
MEMORY_ALLOCATED = Gauge(
    "analytics_memory_allocated_bytes",
    "Simulated memory footprint in bytes",
    ["service"],
    registry=REGISTRY
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {SERVICE_NAME} on port {PORT}")
    QUEUE_SIZE.labels(service=SERVICE_NAME).set(0)
    MEMORY_ALLOCATED.labels(service=SERVICE_NAME).set(32 * 1024 * 1024)
    yield
    logger.info(f"Shutting down {SERVICE_NAME}")

app = FastAPI(
    title="SecureScale Analytics Service",
    description="Statistical & Batch Analytics Microservice with SLO Metrics",
    version="1.0.0",
    lifespan=lifespan
)

# --- Observability Endpoints ---

@app.get("/healthz")
async def healthz():
    return {"status": "healthy", "service": SERVICE_NAME, "timestamp": time.time()}

@app.get("/readyz")
async def readyz():
    return {"status": "ready", "service": SERVICE_NAME}

@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)

# --- Data Models ---

class AnalyticsQuery(BaseModel):
    metric_type: str = Field(default="revenue", example="revenue")
    time_window_hours: int = Field(default=24, ge=1, le=720)
    aggregate_functions: List[str] = Field(default=["sum", "avg", "p95"])
    sample_size: Optional[int] = Field(default=5000, ge=100, le=50000)

class BatchTask(BaseModel):
    batch_id: str
    record_count: int = Field(default=1000, ge=10, le=20000)

# --- Analytics Computations ---

@app.post("/analytics/query", summary="Compute Analytical Aggregation")
async def execute_query(query: AnalyticsQuery):
    start = time.time()
    
    # Generate synthetic data distribution
    n = query.sample_size or 5000
    data = [random.expovariate(0.05) * 10 for _ in range(n)]
    
    results = {}
    if "sum" in query.aggregate_functions:
        results["sum"] = round(sum(data), 2)
    if "avg" in query.aggregate_functions:
        results["avg"] = round(sum(data) / len(data), 2)
    if "p95" in query.aggregate_functions:
        sorted_data = sorted(data)
        idx = int(0.95 * len(sorted_data))
        results["p95"] = round(sorted_data[idx], 2)
    if "p99" in query.aggregate_functions:
        sorted_data = sorted(data)
        idx = int(0.99 * len(sorted_data))
        results["p99"] = round(sorted_data[idx], 2)
        
    duration = time.time() - start
    
    RECORDS_PROCESSED.labels(service=SERVICE_NAME, metric_type=query.metric_type).inc(n)
    QUERY_LATENCY.labels(service=SERVICE_NAME, metric_type=query.metric_type).observe(duration)
    
    return {
        "metric_type": query.metric_type,
        "time_window_hours": query.time_window_hours,
        "records_analyzed": n,
        "computation_time_ms": round(duration * 1000, 2),
        "results": results,
        "service": SERVICE_NAME
    }

@app.post("/analytics/batch/process", summary="Enqueue & Process Batch Job")
async def process_batch(task: BatchTask):
    QUEUE_SIZE.labels(service=SERVICE_NAME).inc()
    start = time.time()
    
    # Simulate heavy batch calculation
    matrix_sum = sum(math.sqrt(i) for i in range(task.record_count * 10))
    duration = time.time() - start
    
    QUEUE_SIZE.labels(service=SERVICE_NAME).dec()
    RECORDS_PROCESSED.labels(service=SERVICE_NAME, metric_type="batch").inc(task.record_count)
    
    return {
        "batch_id": task.batch_id,
        "status": "COMPLETED",
        "processed_records": task.record_count,
        "elapsed_seconds": round(duration, 4),
        "result_checksum": hex(int(matrix_sum))
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=PORT, reload=False, access_log=True)
