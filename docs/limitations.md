# Known Limitations & Trade-Offs

1. **Default-Deny Operational Overhead**: Any new microservice dependency requires an explicit NetworkPolicy update. Missed rules result in hard traffic drops rather than soft warnings.
2. **eBPF Kernel Requirements**: Falco requires Linux kernel headers with eBPF support; on Windows/macOS native hosts, containerized emulation is utilized.
3. **Turbonomic Policy Calibration**: Initial calibration of SLO safety buffers requires 1-2 load test iterations to tune optimal cost vs latency performance.
