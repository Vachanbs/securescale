"""
SecureScale - Order Microservice
Handles business transactions, order fulfillment, pricing calculations,
synthetic CPU/Memory work, and fine-grained SLO Prometheus instrumentation.
"""

import os
import time
import math
import hashlib
import random
import logging
from typing import Dict, Any, Optional, List
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response, HTTPException, status
from pydantic import BaseModel, Field
import prometheus_client
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s"
)
logger = logging.getLogger("order-service")

SERVICE_NAME = "order-service"
PORT = int(os.getenv("PORT", "8001"))

# Prometheus Metrics
REGISTRY = prometheus_client.CollectorRegistry(auto_describe=True)

ORDERS_PROCESSED = Counter(
    "orders_processed",
    "Total orders processed",
    ["service", "status", "payment_method"],
    registry=REGISTRY
)
ORDER_PROCESSING_LATENCY = Histogram(
    "order_processing_duration_seconds",
    "Time spent processing order transaction in seconds",
    ["service", "item_type"],
    buckets=[0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3, 0.5, 1.0, 2.0],
    registry=REGISTRY
)
ACTIVE_TRANSACTIONS = Gauge(
    "order_active_transactions",
    "Current active transaction worker threads",
    ["service"],
    registry=REGISTRY
)
DB_OPERATIONS = Counter(
    "order_db_operations",
    "Total transactional DB queries executed",
    ["service", "operation"],
    registry=REGISTRY
)

# In-memory Transaction Storage
ORDER_STORE: Dict[str, Dict[str, Any]] = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {SERVICE_NAME} on port {PORT}")
    # Pre-populate sample items
    yield
    logger.info(f"Shutting down {SERVICE_NAME}")

app = FastAPI(
    title="SecureScale Order Service",
    description="Transactional Order Microservice with SLO Metrics",
    version="1.0.0",
    lifespan=lifespan
)

# Middleware for overall request latency
@app.middleware("http")
async def track_latency(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    response.headers["X-Process-Time"] = f"{duration * 1000:.2f}ms"
    return response

# --- Observability Endpoints ---

@app.get("/healthz")
async def healthz():
    return {"status": "healthy", "service": SERVICE_NAME, "uptime": time.time()}

@app.get("/readyz")
async def readyz():
    return {"status": "ready", "service": SERVICE_NAME, "orders_stored": len(ORDER_STORE)}

@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)

# --- Data Models ---

class OrderCreate(BaseModel):
    item_id: str = Field(..., example="ITEM-4421")
    quantity: int = Field(default=1, ge=1, le=1000)
    customer_id: str = Field(..., example="CUST-883")
    payment_method: str = Field(default="credit_card")
    compute_intensity: Optional[int] = Field(default=10, ge=1, le=100)

class OrderResponse(BaseModel):
    order_id: str
    item_id: str
    quantity: int
    unit_price: float
    total_price: float
    status: str
    processing_time_ms: float
    verification_hash: str

# --- Business Logic & CPU Workload Worker ---

def execute_synthetic_compute(intensity: int) -> str:
    """
    Executes controlled cryptographic & mathematical computation to model
    realistic CPU consumption under burst loads for autoscaling analysis.
    """
    iterations = max(10, intensity * 50)
    state = hashlib.sha256(b"securescale-init").hexdigest()
    for i in range(iterations):
        state = hashlib.sha256(f"{state}-{i}".encode("utf-8")).hexdigest()
    return state[:16]

@app.post("/orders", response_model=OrderResponse, summary="Process New Order")
async def create_order(order: OrderCreate):
    ACTIVE_TRANSACTIONS.labels(service=SERVICE_NAME).inc()
    start_time = time.time()
    
    item_type = "standard" if not order.item_id.startswith("PREMIUM") else "premium"
    base_price = 49.99 if item_type == "premium" else 19.99

    try:
        # Simulate transactional DB Read
        DB_OPERATIONS.labels(service=SERVICE_NAME, operation="SELECT").inc()
        
        # Execute compute workload
        verif_hash = execute_synthetic_compute(order.compute_intensity or 10)
        
        # Calculate pricing and apply business rules
        total = round(order.quantity * base_price, 2)
        order_id = f"ORD-{int(time.time()*1000)}-{random.randint(1000, 9999)}"
        
        # Simulate transactional DB Write
        DB_OPERATIONS.labels(service=SERVICE_NAME, operation="INSERT").inc()
        
        elapsed = time.time() - start_time
        ORDER_PROCESSING_LATENCY.labels(service=SERVICE_NAME, item_type=item_type).observe(elapsed)
        ORDERS_PROCESSED.labels(service=SERVICE_NAME, status="SUCCESS", payment_method=order.payment_method).inc()
        
        order_record = {
            "order_id": order_id,
            "item_id": order.item_id,
            "quantity": order.quantity,
            "unit_price": base_price,
            "total_price": total,
            "status": "CONFIRMED",
            "processing_time_ms": round(elapsed * 1000, 2),
            "verification_hash": verif_hash,
            "created_at": time.time()
        }
        
        ORDER_STORE[order_id] = order_record
        return OrderResponse(**order_record)
    except Exception as e:
        ORDERS_PROCESSED.labels(service=SERVICE_NAME, status="FAILED", payment_method=order.payment_method).inc()
        logger.error(f"Error processing order: {e}")
        raise HTTPException(status_code=500, detail="Transaction processing failed")
    finally:
        ACTIVE_TRANSACTIONS.labels(service=SERVICE_NAME).dec()

@app.get("/orders/{order_id}")
async def get_order(order_id: str):
    DB_OPERATIONS.labels(service=SERVICE_NAME, operation="SELECT").inc()
    if order_id in ORDER_STORE:
        return ORDER_STORE[order_id]
    raise HTTPException(status_code=404, detail="Order not found")

@app.get("/orders/stats/summary")
async def get_stats():
    return {
        "total_orders": len(ORDER_STORE),
        "recent_orders": list(ORDER_STORE.values())[-10:],
        "service": SERVICE_NAME
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=PORT, reload=False, access_log=True)
