#!/usr/bin/env python3
"""
SecureScale - Unified Management CLI & Platform Orchestrator
Enables seamless execution of microservices, AI optimization cycles,
defense-in-depth security verification, and quantitative benchmark comparisons.
"""

import os
import sys
import time
import shutil
import signal
import subprocess
import webbrowser
from typing import List, Dict, Any

# Ensure root directory is in python path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT_DIR)

# Resolve virtualenv Python interpreter if available
def get_python_exe() -> str:
    venv_win = os.path.join(ROOT_DIR, ".venv", "Scripts", "python.exe")
    venv_unix = os.path.join(ROOT_DIR, ".venv", "bin", "python")
    if os.path.exists(venv_win):
        return venv_win
    if os.path.exists(venv_unix):
        return venv_unix
    return sys.executable

PYTHON_EXE = get_python_exe()
PROCESSES: List[subprocess.Popen] = []

def print_banner():
    banner = """
  ███████╗███████╗ ██████╗██╗   ██╗██████╗ ███████╗███████╗ ██████╗ █████╗ ██╗     ███████╗
  ██╔════╝██╔════╝██╔════╝██║   ██║██╔══██╗██╔════╝██╔════╝██╔════╝██╔══██╗██║     ██╔════╝
  ███████╗█████╗  ██║     ██║   ██║██████╔╝█████╗  ███████╗██║     ███████║██║     █████╗  
  ╚════██║██╔══╝  ██║     ██║   ██║██╔══██╗██╔══╝  ╚════██║██║     ██╔══██║██║     ██╔══╝  
  ███████║███████╗╚██████╗╚██████╔╝██║  ██║███████╗███████║╚██████╗██║  ██║███████╗███████╗
  ╚══════╝╚══════╝ ╚═════╝ ╚═════╝ ╚═╝  ╚═╝╚══════╝╚══════╝ ╚═════╝╚═╝  ╚═╝╚══════╝╚══════╝
    AI-Optimized & Security-Hardened Microservices Platform on Kubernetes
    """
    print(banner)

def is_docker_running() -> bool:
    try:
        res = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=3)
        return res.returncode == 0
    except Exception:
        return False

def start_native_stack():
    print("[*] Starting SecureScale Platform in Native Mode (No Docker required)...")
    
    services = [
        ("api-gateway", [PYTHON_EXE, os.path.join("services", "api-gateway", "main.py")], 8000),
        ("order-service", [PYTHON_EXE, os.path.join("services", "order-service", "main.py")], 8001),
        ("analytics-service", [PYTHON_EXE, os.path.join("services", "analytics-service", "main.py")], 8002),
        ("ai-engine", [PYTHON_EXE, os.path.join("ai-engine", "turbonomic_controller.py")], 8003),
        ("falco-engine", [PYTHON_EXE, os.path.join("security", "falco", "falco_emulator.py")], 8765)
    ]

    for name, cmd, port in services:
        print(f"  └── Launching {name:<20} on port {port}...")
        p = subprocess.Popen(cmd, cwd=ROOT_DIR)
        PROCESSES.append(p)
        time.sleep(0.8)

    print("\n" + "=" * 70)
    print("✅ All SecureScale microservices and AI controllers started successfully!")
    print("=" * 70)
    print("  🌐 Web Dashboard:         http://localhost:8000")
    print("  🚪 API Gateway:           http://localhost:8000/api/v1/orders")
    print("  📦 Order Microservice:    http://localhost:8001/orders")
    print("  📊 Analytics Service:     http://localhost:8002/analytics/query")
    print("  🤖 Turbonomic AI Engine:  http://localhost:8003/state")
    print("  🛡️ Falco Security Engine: http://localhost:8765/events")
    print("=" * 70)
    print("Press Ctrl+C to stop all services.\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop_native_stack()

def stop_native_stack():
    print("\n[*] Stopping all SecureScale native background processes...")
    for p in PROCESSES:
        try:
            p.terminate()
            p.wait(timeout=1)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass

    # Clean up any lingering processes on ports 8000, 8001, 8002, 8003, 8765
    try:
        import psutil
        ports = [8000, 8001, 8002, 8003, 8765]
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                for conns in proc.net_connections(kind='inet'):
                    if conns.laddr.port in ports:
                        proc.kill()
            except Exception:
                pass
    except Exception:
        pass
    print("✅ All processes stopped clean.")

def start_docker_stack():
    if not is_docker_running():
        print("[!] Docker daemon is not running. Falling back to native execution mode...")
        start_native_stack()
        return

    print("[*] Starting SecureScale Platform via Docker Compose...")
    cmd = ["docker", "compose", "up", "-d", "--build"]
    subprocess.run(cmd, cwd=ROOT_DIR)
    print("\n" + "=" * 70)
    print("✅ SecureScale Docker Compose Stack is running!")
    print("=" * 70)
    print("  🌐 Web Dashboard:    http://localhost:8000")
    print("  📊 Grafana Dashboards: http://localhost:5050 (admin/admin)")
    print("  📈 Prometheus:        http://localhost:9090")
    print("=" * 70 + "\n")

def run_benchmarks():
    bench_script = os.path.join(ROOT_DIR, "benchmarks", "benchmark_runner.py")
    subprocess.run([PYTHON_EXE, bench_script], cwd=ROOT_DIR)

def run_scans():
    scan_script = os.path.join(ROOT_DIR, "security", "trivy", "scan.py")
    subprocess.run([PYTHON_EXE, scan_script], cwd=ROOT_DIR)

def run_security_audit():
    rbac_script = os.path.join(ROOT_DIR, "security", "rbac", "audit_rbac.py")
    netpol_script = os.path.join(ROOT_DIR, "security", "network", "verify_policies.py")
    subprocess.run([PYTHON_EXE, rbac_script], cwd=ROOT_DIR)
    subprocess.run([PYTHON_EXE, netpol_script], cwd=ROOT_DIR)

def run_threat_simulation():
    threat_script = os.path.join(ROOT_DIR, "security", "falco", "simulate_threats.py")
    subprocess.run([PYTHON_EXE, threat_script], cwd=ROOT_DIR)

def check_status():
    import httpx
    print("\n" + "=" * 70)
    print("🔍 SECURESCALE PLATFORM HEALTH & TELEMETRY CHECK")
    print("=" * 70)
    
    endpoints = {
        "API Gateway": "http://localhost:8000/healthz",
        "Order Microservice": "http://localhost:8001/healthz",
        "Analytics Microservice": "http://localhost:8002/healthz",
        "Turbonomic AI Controller": "http://localhost:8003/healthz",
        "Falco Runtime Security": "http://localhost:8765/healthz"
    }

    with httpx.Client(timeout=2.0) as client:
        for name, url in endpoints.items():
            try:
                r = client.get(url)
                if r.status_code == 200:
                    print(f"  • {name:<26} [ONLINE]  (HTTP 200 OK)")
                else:
                    print(f"  • {name:<26} [ERROR]   (HTTP {r.status_code})")
            except Exception:
                print(f"  • {name:<26} [OFFLINE] (Connection Refused)")

    print("=" * 70 + "\n")

def print_help():
    print("""
Usage: python securescale.py [COMMAND] [OPTIONS]

Commands:
  start [--native|--docker]  Start full platform stack (defaults to auto-detecting Docker)
  stop                       Stop all running services and Docker containers
  benchmark                  Run quantitative k6 benchmark (Baseline vs AI-Optimized)
  scan                       Run Trivy pre-deployment CVE vulnerability scan
  audit-security             Audit RBAC least-privilege and NetworkPolicies
  threat-test                Simulate adversary techniques to verify Falco detection
  status                     Display real-time cluster health and service telemetry
  ui                         Open the Live Interactive Web Dashboard in browser
  help                       Show this help message

Examples:
  python securescale.py start --native
  python securescale.py benchmark
  python securescale.py scan
  python securescale.py threat-test
  python securescale.py status
    """)

if __name__ == "__main__":
    print_banner()
    args = sys.argv[1:]
    
    if not args or args[0] in ["help", "-h", "--help"]:
        print_help()
        sys.exit(0)

    cmd = args[0].lower()
    
    if cmd == "start":
        mode = "docker" if "--docker" in args else ("native" if "--native" in args else "auto")
        if mode == "native" or (mode == "auto" and not is_docker_running()):
            start_native_stack()
        else:
            start_docker_stack()
    elif cmd == "stop":
        stop_native_stack()
        if is_docker_running():
            subprocess.run(["docker", "compose", "down"], cwd=ROOT_DIR)
        print("✅ Environment stopped.")
    elif cmd == "benchmark":
        run_benchmarks()
    elif cmd == "scan":
        run_scans()
    elif cmd == "audit-security":
        run_security_audit()
    elif cmd == "threat-test":
        run_threat_simulation()
    elif cmd == "status":
        check_status()
    elif cmd == "ui":
        webbrowser.open("http://localhost:8000")
    else:
        print(f"[!] Unknown command: {cmd}")
        print_help()
        sys.exit(1)
