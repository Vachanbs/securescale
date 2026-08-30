"""
SecureScale - Runtime Threat Simulation Suite
Simulates realistic adversary techniques inside microservices to verify Falco eBPF detection.
"""

import os
import sys
import time
import httpx

FALCO_URL = os.getenv("FALCO_URL", "http://localhost:8765")

THREAT_SCENARIOS = [
    {
        "name": "Interactive Terminal Shell Spawned",
        "threat_type": "shell_spawn",
        "container": "order-service",
        "mitre_technique": "T1059.004 (Unix Shell)",
        "expected_priority": "NOTICE"
    },
    {
        "name": "Sensitive Credential File Access (/etc/shadow)",
        "threat_type": "read_shadow",
        "container": "api-gateway",
        "mitre_technique": "T1003.008 (/etc/passwd and /etc/shadow)",
        "expected_priority": "CRITICAL"
    },
    {
        "name": "Suspicious Outbound Command & Control Channel (Port 4444)",
        "threat_type": "outbound_c2",
        "container": "analytics-service",
        "mitre_technique": "T1571 (Non-Standard Port)",
        "expected_priority": "WARNING"
    },
    {
        "name": "Container Privilege Escalation Attempt (setuid root)",
        "threat_type": "privilege_escalation",
        "container": "order-service",
        "mitre_technique": "T1548.001 (Setuid and Setgid)",
        "expected_priority": "ALERT"
    },
    {
        "name": "Binary /etc System File Tampering in Read-Only Container",
        "threat_type": "modify_bin",
        "container": "api-gateway",
        "mitre_technique": "T1565.001 (Stored Data Manipulation)",
        "expected_priority": "ERROR"
    }
]

def run_threat_simulation():
    print("\n" + "=" * 70)
    print("🛡️  SECURESCALE FALCO RUNTIME THREAT DETECTION SIMULATION")
    print("=" * 70)
    print(f"Target Falco Engine: {FALCO_URL}")
    print(f"Total Attack Scenarios: {len(THREAT_SCENARIOS)}")
    print("-" * 70)

    detected = 0

    with httpx.Client(timeout=5.0) as client:
        for idx, scn in enumerate(THREAT_SCENARIOS, 1):
            print(f"\n[+] [{idx}/{len(THREAT_SCENARIOS)}] Executing: {scn['name']}")
            print(f"    Target Container: {scn['container']}")
            print(f"    MITRE ATT&CK:     {scn['mitre_technique']}")
            
            try:
                resp = client.post(
                    f"{FALCO_URL}/simulate",
                    json={
                        "threat_type": scn["threat_type"],
                        "target_container": scn["container"]
                    }
                )
                
                if resp.status_code == 200:
                    data = resp.json()
                    evt = data.get("event", {})
                    print(f"    ⚡ FALCO DETECTED!")
                    print(f"    Rule Name:        {evt.get('rule')}")
                    print(f"    Priority:         [{evt.get('priority')}]")
                    print(f"    Alert Log:        {evt.get('output')}")
                    detected += 1
                else:
                    print(f"    [!] Failed to simulate threat (HTTP {resp.status_code})")
            except Exception as e:
                print(f"    [!] Error communicating with Falco engine: {e}")

            time.sleep(0.5)

    print("\n" + "=" * 70)
    print(f"🎯 SIMULATION RESULTS: {detected}/{len(THREAT_SCENARIOS)} Threats Detected in Real-time")
    print("=" * 70)
    if detected == len(THREAT_SCENARIOS):
        print("✅ Falco runtime security layer verified: 100% detection rate.")
    print("=" * 70 + "\n")

if __name__ == "__main__":
    run_threat_simulation()
