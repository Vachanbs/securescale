# Future Roadmap

1. **Multi-Cluster Federation**: Centralize Turbonomic AI policies and SLO budgets across multi-region Kubernetes clusters.
2. **GitOps Security Integration**: Manage NetworkPolicies and RBAC manifests via ArgoCD with automated drift detection.
3. **Continuous Running Image Re-Scanning**: Re-scan production images on a daily schedule to catch newly disclosed zero-day CVEs.
4. **SIEM & Slack Alert Forwarding**: Forward Falco security events and Turbonomic scaling actions to SIEM/Slack webhooks.
5. **eBPF Network Encryption**: Integrate Cilium WireGuard encryption transparently across all pod-to-pod channels.
