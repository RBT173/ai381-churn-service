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

# Lab 6: serving my own LLM

Measured with `python -m llm.benchmark` (8 requests per level, up to 128 tokens each) on 25 December 2026.
The laptop has an RTX 4050 with 6 GB. The cloud-size run is the image GitHub Actions built, run in Docker on my
laptop with `--cpus 2 --memory 4g` and no GPU (Option B).

| Where | Concurrency | TTFT median (s) | TTFT worst (s) | Tokens/s | $ per 1M tokens |
|---|---:|---:|---:|---:|---:|
| Laptop GPU, `qwen3:4b-instruct` | 1 | 0.03 | 0.05 | 54.4 | electricity only |
| Laptop GPU, `qwen3:4b-instruct` | 4 | 1.80 | 2.10 | 88.3 | electricity only |
| Cloud size (2 vCPU, 4 GiB), `qwen2.5:3b` | 1 | 0.51 | 0.60 | 2.2 | $26.79 |
| Cloud size (2 vCPU, 4 GiB), `qwen2.5:3b` | 4 | 48.45 | 51.11 | 4.0 | $14.91 |

Cost per 1M tokens = price per hour / (tokens per second x 3600) x 1,000,000. The price is $0.216 per hour, what
Azure Container Apps charges for 2 vCPU and 4 GiB while running. The dollar figures use the unrounded speed.
The laptop and the cloud size use different models, so this compares two setups, not only two machines.

**Laptop setting:** with 4 parallel slots the model needed 5.4 GB and 23% of it ran on the CPU. With 2 slots it needs
3.9 GB and runs 100% on the GPU. The price is a queue: at concurrency 4, two requests wait for the other two.

**Concurrency:** at the cloud size, 4 users make each token cheaper ($14.91 instead of $26.79) because the same hour
produces more tokens, but the median wait for the first word goes from 0.5 to 48 seconds.

**Cold start:** 6.5 seconds until the server answered, with the image already on my laptop and before the model was
loaded into memory. On Azure, scale to zero costs nothing while idle, but the first request would also wait for the
image pull and the model load, so it would take longer than this.

**When a hosted API is cheaper:** almost always at this size. Hosted Qwen2.5 7B, a bigger model, was listed at about
$0.07 to $0.30 per 1M output tokens in December 2026, against $14.91 here. To match $0.24, this $0.216 per hour
machine would need about 250 tokens per second, and it makes 4. Running my own server makes sense when the data must
stay private, or when a GPU is kept busy.
