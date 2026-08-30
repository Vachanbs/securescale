"""
SecureScale - Falco Runtime Security Daemon & Event Engine
Emulates eBPF runtime syscall monitoring, evaluates security rules,
logs threat detections, and exports Prometheus security telemetry.
"""

import os
import time
import json
import logging
from typing import Dict, Any, List
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import prometheus_client
from prometheus_client import Counter, Gauge, generate_latest, CONTENT_TYPE_LATEST

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] [Falco-eBPF] %(message)s"
)
logger = logging.getLogger("falco-engine")

PORT = int(os.getenv("PORT", "8765"))

# Prometheus Metrics
REGISTRY = prometheus_client.CollectorRegistry(auto_describe=True)

FALCO_ALERTS = Counter(
    "falco_alerts",
    "Total Falco runtime security alerts triggered",
    ["priority", "rule", "container_name"],
    registry=REGISTRY
)
FALCO_THREAT_SEVERITY = Gauge(
    "falco_active_threat_level",
    "Current runtime security risk level (0=Normal, 1=Elevated, 2=High, 3=Critical)",
    registry=REGISTRY
)

ALERT_HISTORY: List[Dict[str, Any]] = []

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting Falco Runtime Security Engine on port {PORT}")
    FALCO_THREAT_SEVERITY.set(0)
    yield
    logger.info("Falco Engine stopped")

app = FastAPI(
    title="SecureScale Falco Runtime Security Engine",
    description="eBPF Runtime Threat Detection & Alert Exporter",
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
    return {"status": "healthy", "service": "falco-runtime-security", "ebpf_driver": "active"}

@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)

@app.get("/events")
async def get_events():
    return {
        "count": len(ALERT_HISTORY),
        "events": list(reversed(ALERT_HISTORY))
    }

class ThreatSimulationRequest(BaseModel):
    threat_type: str = Field(..., example="shell_spawn", description="Threat vector: shell_spawn, read_shadow, outbound_c2, privilege_escalation, modify_bin")
    target_container: str = Field(default="order-service", example="order-service")
    details: Dict[str, Any] = Field(default_factory=dict)

@app.post("/simulate")
async def simulate_threat(req: ThreatSimulationRequest):
    threat_map = {
        "shell_spawn": {
            "rule": "Terminal Shell Spawned in Container",
            "priority": "NOTICE",
            "msg": f"Notice: Interactive shell spawned in container (user=appuser container_name={req.target_container} process=bash cmdline=/bin/bash -i)",
            "severity_level": 1
        },
        "read_shadow": {
            "rule": "Read Sensitive System File",
            "priority": "CRITICAL",
            "msg": f"Critical: Sensitive system file read inside container (user=appuser file=/etc/shadow container_name={req.target_container} process=cat cmdline=cat /etc/shadow)",
            "severity_level": 3
        },
        "outbound_c2": {
            "rule": "Outbound Connection to Disallowed Port",
            "priority": "WARNING",
            "msg": f"Warning: Suspicious outbound network connection detected (user=appuser dest_ip=198.51.100.44 dest_port=4444 container_name={req.target_container} process=python)",
            "severity_level": 2
        },
        "privilege_escalation": {
            "rule": "Privilege Escalation Attempt",
            "priority": "ALERT",
            "msg": f"Alert: Container privilege escalation attempt detected (user=appuser target_uid=0 container_name={req.target_container} process=sudo)",
            "severity_level": 3
        },
        "modify_bin": {
            "rule": "Write below root or /etc directory",
            "priority": "ERROR",
            "msg": f"Error: File modification in system root directory (file=/bin/ls user=appuser container_name={req.target_container} process=touch)",
            "severity_level": 2
        }
    }

    info = threat_map.get(req.threat_type, threat_map["shell_spawn"])
    
    event = {
        "event_id": f"FALCO-{int(time.time()*1000)}",
        "timestamp": time.time(),
        "priority": info["priority"],
        "rule": info["rule"],
        "container_name": req.target_container,
        "output": info["msg"],
        "source": "eBPF syscall probe"
    }

    ALERT_HISTORY.append(event)
    if len(ALERT_HISTORY) > 100:
        ALERT_HISTORY.pop(0)

    # Increment Prometheus Metric
    FALCO_ALERTS.labels(
        priority=info["priority"],
        rule=info["rule"],
        container_name=req.target_container
    ).inc()
    
    FALCO_THREAT_SEVERITY.set(info["severity_level"])
    logger.warning(f"🚨 [FALCO EVENT] {info['msg']}")

    return {
        "status": "DETECTED_AND_LOGGED",
        "event": event
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("falco_emulator:app", host="0.0.0.0", port=PORT, reload=False)
