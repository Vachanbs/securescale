# System Design & Key Decisions

## 1. AI-Driven Economic Scaling vs. Reactive HPA
- **Problem**: Native Kubernetes HPA evaluates individual metrics (CPU/Mem) reactively against static thresholds. This incentivizes engineers to over-provision requests with huge conservative buffers, wasting 60%+ of compute budget.
- **Solution**: SecureScale integrates IBM Turbonomic's economic market model. The optimizer continuously analyzes real-time cluster supply and workload demand across multiple dimensions, right-sizing requests/limits and adjusting replica count to keep workloads within target SLOs (p95 latency < 150ms) at lowest cost.

## 2. Zero-Trust Default-Deny Network Policies
- **Problem**: Kubernetes clusters allow uninhibited pod-to-pod communication by default, allowing attackers who compromise one container to move laterally.
- **Solution**: SecureScale deploys `default-deny-all` NetworkPolicies at namespace creation and explicitly whitelists only necessary service paths (`api-gateway` -> `order-service` -> `analytics-service`), blocking lateral exploration.

## 3. Dual-Shield Scanning: Trivy (Static) + Falco (Runtime)
- **Problem**: Static scanning cannot detect zero-day exploits or runtime insider misconfigurations; runtime monitoring alone cannot prevent vulnerable images from being deployed.
- **Solution**: Trivy enforces a strict pre-deployment gate (0 Critical/High CVEs), while Falco instruments eBPF probes in the Linux kernel to intercept suspicious runtime behavior (such as spawned shells or `/etc/shadow` file access).

## 4. Kubernetes Pod Security Standards (`restricted`)
- Enforces namespace-level admission rules requiring non-root execution (`runAsUser: 10001`), read-only root filesystems, and dropping all Linux capabilities (`capabilities.drop: ["ALL"]`).

## 5. Controlled Quantitative Benchmarking
- Uses scripted, identical k6 load profiles (ramp-up -> peak -> ramp-down) across both environments to produce defensible before/after measurements of resource efficiency, latency, and cost savings.
