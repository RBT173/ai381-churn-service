# COST.md: what Lab 5 would cost on Azure

Same deployment as on minikube: 2–6 replicas of churn-api (100m CPU / 256 MiB requested each),
Gateway, Prometheus + Grafana. Region: East US, pay-as-you-go, Linux, 730 hours per month, USD.
Prices are from the Azure pricing calculator and the Azure pricing pages (December 2026); taxes and
outbound bandwidth are not included.

## Option A: AKS (always on)

| Item | Choice | Unit price | Per month |
|---|---|---|---:|
| AKS control plane | Free tier (no uptime SLA) | $0 | $0.00 |
| Worker nodes | 2 × Standard_B2s (2 vCPU, 4 GiB) | $0.0416 / hour each | $60.74 |
| Node OS disks | 2 × 128 GiB Standard SSD (E10) | ~$9.60 each | $19.20 |
| Load balancer | Standard LB, first 5 rules | $0.025 / hour | $18.25 |
| Public IP | 1 × Standard static IPv4 | $0.005 / hour | $3.65 |
| Monitoring | kube-prometheus-stack on the nodes, plus a small Log Analytics workspace (~2 GB/month) | | ~$6.00 |
| **Total** | | | **≈ $108 / month** |

With a 1-year savings plan on the two nodes (~$20.45 each instead of $30.37) the total drops to about $88.

## Option B: Azure Container Apps (consumption plan, scale to zero)

| Item | Assumption | Per month |
|---|---|---:|
| vCPU-seconds | 0.5 vCPU, active ~2 h/day → 108,000 vCPU-s (free grant: 180,000) | $0.00 |
| GiB-seconds | 1 GiB, active ~2 h/day → 216,000 GiB-s (free grant: 360,000) | $0.00 |
| Requests | ~300,000 (free grant: 2 million) | $0.00 |
| Log Analytics | ~1 GB of logs | ~$3.00 |
| **Total** | | **≈ $3 / month** |

At zero traffic the app scales to zero replicas and compute costs nothing; past the free grant it is billed
per second of vCPU and memory, plus per million requests.

## When each one wins

Container Apps wins for a small, spiky or classroom-sized service like this one: it scales to zero, the
free grant covers light traffic, and there is no cluster to patch. AKS wins once traffic is steady and high
enough that paying for always-on nodes is cheaper than per-second billing, or when you need what we used in
this lab (Argo CD, custom HPA rules, Prometheus, Gateway API, several services sharing one cluster).
The trade-off is the cold start: a scaled-to-zero Container App adds a few seconds to the first request,
which can break a 300 ms p95 SLO unless you keep `minReplicas: 1` (and then you pay idle charges all month).
