# System Architecture

## Overview

SecureScale is an enterprise-grade, security-hardened microservices platform deployed on Kubernetes. It unites **AI-driven, SLO-based infrastructure optimization** (via IBM Turbonomic) with a **defense-in-depth container security stack** (RBAC, default-deny NetworkPolicies, Pod Security Standards `restricted`, Trivy, and Falco).

```
                                  ┌────────────────────────┐
                                  │   k6 Load Generator    │
                                  └───────────┬────────────┘
                                              │ (Simulated HTTP Traffic)
                                              ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ Kubernetes / Docker Environment (Namespace: securescale)                               │
│                                                                                        │
│   ┌──────────────────┐       ┌──────────────────┐       ┌──────────────────────────┐   │
│   │  API Gateway     │──────▶│  Order Service   │──────▶│   Analytics Service      │   │
│   │  (Port 8000)     │       │  (Port 8001)     │       │   (Port 8002)            │   │
│   └────────┬─────────┘       └────────┬─────────┘       └────────────┬─────────────┘   │
│            │                          │                              │                 │
│            └──────────────────────────┼──────────────────────────────┘                 │
│                                       │ (/metrics)                                     │
│                                       ▼                                                │
│   ┌────────────────────────────────────────────────────────────────────────────────┐   │
│   │ Defense-in-Depth Security Stack                                                │   │
│   │  • RBAC (Least-privilege ServiceAccounts)                                      │   │
│   │  • Default-Deny NetworkPolicies (Ingress/Egress isolation)                     │   │
│   │  • Pod Security Standards 'restricted' (non-root, drop ALL caps, read-only FS)  │   │
│   │  • Trivy (CI & Pre-deploy CVE scanner)                                         │   │
│   │  • Falco (Runtime eBPF anomaly detection & event simulator)                    │   │
│   └────────────────────────────────────────────────────────────────────────────────┘   │
└───────────────────────────────────────┬────────────────────────────────────────────────┘
                                        │ (Scrapes metrics & security events)
                                        ▼
                         ┌─────────────────────────────┐
                         │    Prometheus (Port 9090)   │
                         └──────────────┬──────────────┘
                                        │
                    ┌───────────────────┴───────────────────┐
                    ▼                                       ▼
    ┌───────────────────────────────┐       ┌───────────────────────────────┐
    │  IBM Turbonomic AI Controller │       │     Grafana Dashboards        │
    │  (Supply/Demand & SLO Market) │       │         (Port 5050)           │
    │  Continuous Vertical/Horiz.   │       │  • AI vs Baseline Comparison  │
    │  Right-sizing & Scaling       │       │  • Security Posture & Falco   │
    └───────────────────────────────┘       │  • Microservices Health       │
                                            └───────────────────────────────┘
```

## Core Components

### 1. Compute & Microservices Layer
- **API Gateway (`api-gateway:8000`)**: Reverse proxy, token-bucket rate limiting, JWT validation, latency histograms, and web dashboard hosting.
- **Order Service (`order-service:8001`)**: Transactional processing, synthetic compute scaling worker, DB read/write simulation, fine-grained SLO Prometheus instrumentation.
- **Analytics Service (`analytics-service:8002`)**: Aggregation query processing, statistical calculations (sum, avg, p95, p99), and asynchronous batch jobs.

### 2. AI Autoscaling Layer (IBM Turbonomic Engine)
- Employs a continuous economic market model that balances resource supply against workload demand.
- Calculates dynamic buying power for vCPU and vMem commodities based on observed consumption and latency SLO budget.
- Executes vertical right-sizing (adjusting container requests and limits) and horizontal scaling (replica count).

### 3. Defense-in-Depth Security Stack
| Layer | Mechanism | Enforcement Window | Protection Scope |
|---|---|---|---|
| **Identity** | RBAC | API Admission | Restricts ServiceAccounts to minimal required verbs/resources |
| **Network** | Default-Deny NetworkPolicies | CNI Plugin | Blocks all pod-to-pod and lateral traffic by default |
| **Workload** | Pod Security Standards (`restricted`) | Admission Controller | Disallows root UID, privilege escalation, host mounts |
| **Supply Chain** | Trivy | Pre-Deployment CI/CD | Static scan for CVEs; blocks high/critical vulnerabilities |
| **Runtime** | Falco | Kernel (eBPF) | Intercepts anomalous syscalls, unauthorized shells, data theft |

### 4. Observability & Benchmarking Backbone
- **Prometheus**: Real-time metric scraper capturing latency distributions, request rates, CPU/Memory consumption, and security alerts.
- **Grafana**: Pre-configured dashboards visualizing efficiency gains, latency SLO compliance, and threat events.
- **k6**: Automated load generator comparing baseline HPA with Turbonomic AI optimization.
