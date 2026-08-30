"""
SecureScale - Kubernetes Resource Adapter
Applies right-sizing patches (requests/limits) and horizontal replica scaling
to live Kubernetes deployments or local cluster simulator state.
"""

import os
import json
import logging
import subprocess
from typing import Dict, Any, Optional
from market_model import ResourceAllocation

logger = logging.getLogger("k8s-adapter")

class KubernetesResourceClient:
    def __init__(self, namespace: str = "securescale", simulated: bool = False):
        self.namespace = namespace
        self.simulated = simulated or not self._detect_k8s_cluster()
        
        # Local cluster state for standalone/docker-compose execution
        self.state: Dict[str, ResourceAllocation] = {
            "api-gateway": ResourceAllocation(
                cpu_request_millicores=500,
                cpu_limit_millicores=1000,
                memory_request_mb=512,
                memory_limit_mb=1024,
                replicas=3
            ),
            "order-service": ResourceAllocation(
                cpu_request_millicores=800,
                cpu_limit_millicores=1500,
                memory_request_mb=1024,
                memory_limit_mb=2048,
                replicas=4
            ),
            "analytics-service": ResourceAllocation(
                cpu_request_millicores=1000,
                cpu_limit_millicores=2000,
                memory_request_mb=1024,
                memory_limit_mb=2048,
                replicas=3
            )
        }

    def _detect_k8s_cluster(self) -> bool:
        # Check for in-cluster service account or active kubectl context
        if os.path.exists("/var/run/secrets/kubernetes.io/serviceaccount/token"):
            return True
        try:
            res = subprocess.run(
                ["kubectl", "cluster-info"],
                capture_output=True,
                text=True,
                timeout=3
            )
            return res.returncode == 0
        except Exception:
            return False

    def get_allocation(self, service_name: str) -> ResourceAllocation:
        if not self.simulated:
            try:
                cmd = ["kubectl", "get", "deployment", service_name, "-n", self.namespace, "-o", "json"]
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
                if res.returncode == 0:
                    data = json.loads(res.stdout)
                    spec = data["spec"]["template"]["spec"]["containers"][0]["resources"]
                    replicas = data["spec"].get("replicas", 1)
                    
                    # Parse millicores and MB
                    cpu_req_str = spec.get("requests", {}).get("cpu", "500m")
                    cpu_req = int(cpu_req_str.replace("m", "")) if "m" in cpu_req_str else int(float(cpu_req_str)*1000)
                    
                    cpu_lim_str = spec.get("limits", {}).get("cpu", "1000m")
                    cpu_lim = int(cpu_lim_str.replace("m", "")) if "m" in cpu_lim_str else int(float(cpu_lim_str)*1000)
                    
                    mem_req_str = spec.get("requests", {}).get("memory", "512Mi").replace("Mi", "")
                    mem_req = int(mem_req_str)
                    
                    mem_lim_str = spec.get("limits", {}).get("memory", "1024Mi").replace("Mi", "")
                    mem_lim = int(mem_lim_str)
                    
                    return ResourceAllocation(cpu_req, cpu_lim, mem_req, mem_lim, replicas)
            except Exception as e:
                logger.warning(f"Error querying K8s API: {e}. Using cached state.")

        return self.state.get(
            service_name,
            ResourceAllocation(500, 1000, 512, 1024, 2)
        )

    def apply_action(self, service_name: str, new_alloc: ResourceAllocation) -> bool:
        logger.info(
            f"Applying Turbonomic optimization to {service_name}: "
            f"CPU Req: {new_alloc.cpu_request_millicores}m, "
            f"Mem Req: {new_alloc.memory_request_mb}Mi, "
            f"Replicas: {new_alloc.replicas}"
        )
        
        # Update local simulated cluster state
        self.state[service_name] = new_alloc

        if not self.simulated:
            try:
                patch = {
                    "spec": {
                        "replicas": new_alloc.replicas,
                        "template": {
                            "spec": {
                                "containers": [{
                                    "name": service_name,
                                    "resources": {
                                        "requests": {
                                            "cpu": f"{new_alloc.cpu_request_millicores}m",
                                            "memory": f"{new_alloc.memory_request_mb}Mi"
                                        },
                                        "limits": {
                                            "cpu": f"{new_alloc.cpu_limit_millicores}m",
                                            "memory": f"{new_alloc.memory_limit_mb}Mi"
                                        }
                                    }
                                }]
                            }
                        }
                    }
                }
                cmd = [
                    "kubectl", "patch", "deployment", service_name,
                    "-n", self.namespace,
                    "--type", "strategic",
                    "-p", json.dumps(patch)
                ]
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                if res.returncode == 0:
                    logger.info(f"Successfully patched Kubernetes deployment {service_name}")
                    return True
                else:
                    logger.error(f"kubectl patch failed: {res.stderr}")
                    return False
            except Exception as e:
                logger.error(f"Failed to apply K8s patch: {e}")
                return False

        return True
