# Technology Stack

| Layer | Technology | Role & Justification |
|---|---|---|
| **Containerization** | **Docker** | Multi-stage, minimal attack surface container builds using non-root `UID 10001`. |
| **Orchestration** | **Kubernetes** | Native platform primitives (Deployments, Services, RBAC, NetworkPolicies, PSS admission). |
| **AI Autoscaling** | **IBM Turbonomic** | Whole-cluster economic supply/demand market model with continuous SLO right-sizing. |
| **Metrics Collection** | **Prometheus** | Scrapes 5s time-series data across microservices, AI engine, and Falco security telemetry. |
| **Visualization** | **Grafana** | Auto-provisioned dashboards visualizing AI optimization, security posture, and latency distributions. |
| **Image Scanning** | **Trivy** | Shift-left CVE vulnerability scanner in CI/CD pipeline blocking High/Critical flaws. |
| **Runtime Security** | **Falco** | eBPF kernel-level threat detection engine catching unauthorized shells and credential theft. |
| **Load Testing** | **k6** | Scriptable virtual user load generation for quantitative before/after benchmarking. |
| **Application Layer** | **FastAPI / Python** | Asynchronous, high-throughput microservices with native Prometheus exporters. |
