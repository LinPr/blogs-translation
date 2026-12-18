# 用 OpenLIT Collector 与 VictoriaMetrics observability stack 做 GPU 可观测性

> 原文标题：GPU Observability with the OpenLIT Collector and the VictoriaMetrics observability stack
> 原文链接：https://victoriametrics.com/blog/victoriametrics-openlit-gpu-observability/
> 发布日期：2026-07-21

---


## 核心要点

- 你的 H100 有 80% 的时间在闲置吗？ 每个成本优化团队都想知道，但这件事很少被转化成告警规则
- 它不会告诉你哪个 CUDA kernel 热、有多少次 cudaMalloc 调用 是白费的，也不会告诉你每月 3 万美元的 H100 机群究竟有没有在干活
- 你的 AMD MI300X 集群在同一个 dashboard 里长什么样？ DCGM 只支持 NVIDIA
- 「厂商中立、OTel 原生、支持 eBPF、单二进制」用来监控一台家里的 RTX 4090 是不是杀鸡用牛刀？
- 但当你在每块 H100 上每小时烧 30 美元时，这些文章往往恰好停在最重要的问题之前

## 导读

本文由 [OpenLIT](http://openlit.io) 与 VictoriaMetrics 团队合作完成。OpenLIT 带来了面向 NVIDIA、AMD 与 Intel 硬件的 OTel 原生 [GPU collector](https://github.com/openlit/openlit/tree/main/opentelemetry-gpu-collector)， VictoriaMetrics 则为产生的 metrics 提供存储与查询层。我们一起撰写本文，展示这两个项目如何拼进一条自托管的 可观测性 pipeline，并分享过程中对我们行之有效的查询与规则。（全文分 11 个小节展开。）

---

本文由 [OpenLIT](http://openlit.io) 与 VictoriaMetrics 团队合作完成。OpenLIT 带来了面向 NVIDIA、AMD 与 Intel
硬件的 OTel 原生 [GPU collector](https://github.com/openlit/openlit/tree/main/opentelemetry-gpu-collector)，
VictoriaMetrics 则为产生的 metrics 提供存储与查询层。我们一起撰写本文，展示这两个项目如何拼进一条自托管的
可观测性 pipeline，并分享过程中对我们行之有效的查询与规则。

多数 GPU 监控教程都做同样三件事：安装 NVIDIA Data Center GPU Manager（DCGM）exporter、用 Prometheus 抓取它、
在 Grafana 里画一张温度图。这只告诉你 GPU 很热。它不会告诉你哪个 CUDA kernel 热、有多少次 `cudaMalloc` 调用
是白费的，也不会告诉你每月 3 万美元的 H100 机群究竟有没有在干活。本文把 OpenLIT 的
[OpenTelemetry GPU Collector](https://github.com/openlit/openlit/tree/main/opentelemetry-gpu-collector) 接入
VictoriaMetrics observability stack，并给出把这些遥测变成决策的 MetricsQL 查询与告警规则。

如果你喜欢边做边学，可以看 [VictoriaMetrics/gpu-observability](https://github.com/VictoriaMetrics/gpu-observability)
演示项目，其中包含用于监控 GPU 的 docker-compose manifest、告警规则与 Grafana dashboard。

本文是 [LLM 应用与 Agent 可观测性](https://victoriametrics.com/blog/victoriametrics-openlit-agents-observability/) 的姊妹篇，后者讲的是
用 VictoriaMetrics observability stack 与 OpenLIT 监控 LLM 与 agent。

## 问题：DCGM 告诉你 GPU 很热，但没告诉你它在干什么

多数 GPU 监控博客都遵循同一个模板：

1. `helm install dcgm-exporter`
2. 让 Prometheus 指向 `:9400/metrics`
3. 把 `DCGM_FI_DEV_GPU_TEMP` 拖进 Grafana
4. 在 85°C 上设一条告警
5. 收工发布

但当你在每块 H100 上每小时烧 30 美元时，这些文章往往恰好停在最重要的问题之前：

- **哪个 CUDA kernel 要为 Streaming Multiprocessor（SM）利用率尖峰负责？** DCGM 看不到 kernel；它读的是设备
  计数器，而不是 CUDA runtime。
- **你是否在用成千上万次细小的 `cudaMemcpy` 调用浪费内存带宽，而不是少量大传输？**
- **你的 AMD MI300X 集群在同一个 dashboard 里长什么样？** DCGM 只支持 NVIDIA。
- **训练那个模型花掉多少 kWh？** 「功率瓦数」是一个 gauge——没有一条 recording rule 把它转换成 counter，
  你就说不出来总量。
- **你的 H100 有 80% 的时间在闲置吗？** 每个成本优化团队都想知道，但这件事很少被转化成告警规则。

DCGM exporter 是一个扎实的 NVML 封装，但它继承了 NVML 的局限：只有硬件计数器、只支持 NVIDIA、没有 CUDA
层面的内省，而且 metric 名称（`DCGM_FI_DEV_GPU_UTIL`、`DCGM_FI_PROF_SM_ACTIVE`）与 OpenTelemetry 从你 LLM SDK
收集到的 `gen_ai.*` trace 完全不共享词汇。如果你想关联「vLLM p99 延迟尖峰」和「SM 利用率下降」，那只能手工做。

> 💡 **译注**：NVML（NVIDIA Management Library）是驱动提供的 C 库，暴露的是**设备级**计数器——SM 占用率、
> 显存、功耗、温度。它看不到「哪个 kernel 在跑」，因为 kernel 调度发生在 CUDA runtime 与驱动之间。要拿到
> kernel 级信息，要么改应用或用 profiler（如 Nsight），要么在 `libcudart.so` 的符号上下 uprobe（eBPF 方案）。
> 这正是本文后面 kprobe/uprobe 路径的价值所在。

## 解决方案：一个 OTel 原生、跨厂商、懂 eBPF 的 Collector

[OpenLIT OpenTelemetry GPU Collector](https://github.com/openlit/openlit/tree/main/opentelemetry-gpu-collector) 是
一个 Go 单二进制，它：

- 扫描 `/sys/bus/pci/devices/` 并把每块 GPU 路由到正确的后端——**NVIDIA 走 NVML、AMD 走 sysfs/hwmon、
  Intel 走 i915/Xe DRM**。一个工具，三家厂商。
- 按 [OpenTelemetry hardware 语义约定](https://opentelemetry.io/docs/specs/semconv/hardware/gpu/) 发出 metric——
  `hw.gpu.utilization`、`hw.gpu.power.draw`、`hw.gpu.energy.consumed`——因此它们与你 OTel 栈的其他部分共享
  label 与命名。
- 可选地通过 `libcudart.so` 上的 uprobe 开启 **eBPF CUDA tracing**：`cudaLaunchKernel`、`cudaMalloc`、
  `cudaMemcpy`。把 kernel 启动转成以 **kernel 名称**为 key 的 histogram metric。
- 在硬件指标路径上**不需要 DCGM daemon、不需要 Python、不需要 CUDA toolkit**。它是一个静态二进制，
  通过 `OTEL_*` 环境变量配置。

你可以用下面的命令运行它：

```
docker run --gpus all \
  -e OTEL_SERVICE_NAME=gpu-fleet \
  -e OTEL_RESOURCE_ATTRIBUTES="deployment.environment=prod,team=ml-platform" \
  -e OTEL_EXPORTER_OTLP_ENDPOINT="http://otel-collector:4317" \
  -e OTEL_GPU_EBPF_ENABLED=true \
  --cap-add SYS_ADMIN --cap-add SYS_RESOURCE \
  ghcr.io/openlit/otel-gpu-collector:latest
```

这条命令会启动 GPU exporter，并把输出指向 OpenTelemetry collector。本文余下部分，讲的就是把这股数据流指向
VictoriaMetrics 之后你会得到什么。

下图示意 GPU 遥测从硬件到存储的完整路径：

```
   GPU 主机（单二进制采集）              Collector 层                存储 / 查询
┌──────────────────────────────┐   ┌──────────────────┐   ┌────────────────────┐
│ otel-gpu-collector           │   │ otelcol          │   │ vmagent（可选）    │
│                              │   │                  │   │  stream aggregation│
│ /sys/bus/pci/devices/ 扫描   │   │ otlp receiver    │   │   ↓ 去掉高基数     │
│   ├─ NVIDIA  → NVML    ──┐   │──▶│ batch            │──▶│   ↓ label          │
│   ├─ AMD     → sysfs/hwmon│  │   │                  │   └────────┬───────────┘
│   └─ Intel   → i915/Xe  ──┘  │   └──────────────────┘            │
│                              │                                    ▼
│ eBPF uprobe on libcudart.so  │                        ┌────────────────────┐
│   cudaLaunchKernel ──┐       │                        │ VictoriaMetrics    │
│   cudaMalloc         ├──▶    │                        │ /opentelemetry/v1/ │
│   cudaMemcpy      ───┘       │                        │   metrics          │
│                              │                        └─────────┬──────────┘
│ hw.gpu.* / gpu_kernel_*      │                                  │
│ gpu_memory_copies_* / hw_errors_total                           ▼
└──────────────────────────────┘                        ┌────────────────────┐
                                                        │ vmalert → 告警     │
                                                        │ Grafana  → 看板    │
                                                        └────────────────────┘
```

## 为什么 GPU 遥测选 VictoriaMetrics

VictoriaMetrics 是这个负载的合适后端，有几个具体原因：

| 关注点 | 为什么对 GPU metric 重要 | VictoriaMetrics 的表现 |
| --- | --- | --- |
| Cardinality | eBPF tracing 会为每个 `cuda.kernel.name` 发一条 series。一个训练任务就能产生 1000+ 个唯一 kernel。 | 单节点可处理 10M+ 活跃 series，并可在 [cluster 模式](https://docs.victoriametrics.com/Cluster-VictoriaMetrics)下继续扩展。[Stream aggregation](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/) 帮助在保持遥测有用性的同时控制 cardinality。 |
| Retention | GPU 遥测常需要数月数据才能看出利用率趋势或性能回归。 | 凭借强压缩与资源效率，常被用作长期存储。 |
| OTLP 原生 | 避免 `otelcol → remote_write → Prometheus` 这层转接。 | 在 `/opentelemetry/v1/metrics` 直接接受 OTLP/HTTP。 |
| Push 原生 | 历史遥测或数据变换场景。 | 对回填时间范围与顺序没有限制，支持[对 recording 与 alerting 规则的追溯求值](https://docs.victoriametrics.com/victoriametrics/vmalert/#rules-backfilling)。 |

## 技术栈

*OpenLIT GPU collector 把 metrics 送入 VictoriaMetrics 栈*

这套栈的演示项目（含完整 docker-compose 文件、配置文件、告警规则与 Grafana dashboard）在 GitHub 上的
[VictoriaMetrics/gpu-observability](https://github.com/VictoriaMetrics/gpu-observability)：

```
services:
  # extract telemetry data from GPU devices
  otel-gpu-collector:
    image: ghcr.io/openlit/otel-gpu-collector:latest
    environment:
      OTEL_SERVICE_NAME: gpu-fleet
      OTEL_RESOURCE_ATTRIBUTES: "deployment.environment=prod,team=ml-platform"
      OTEL_EXPORTER_OTLP_ENDPOINT: "http://otelcol:4317"
      OTEL_GPU_EBPF_ENABLED: "true"
      OTEL_METRIC_EXPORT_INTERVAL: 10000
    cap_add: [ SYS_ADMIN, SYS_RESOURCE, BPF, PERFMON ]
    deploy:
      resources:
        reservations:
          devices:
            - { driver: nvidia, count: all, capabilities: [ gpu ] }

  # otel-gpu-collector => otelcol
  otelcol:
    image: otel/opentelemetry-collector-contrib:latest
    command: [ "--config=/etc/otelcol/config.yaml" ]
    volumes: [ "./otelcol.yaml:/etc/otelcol/config.yaml" ]
    ports: [ "4317:4317" ]

  # otelcol => vmagent 
  # Optional, push directly to VictoriaMetrics if you don't need 
  # metrics buffering or stream aggregation.
  vmagent:
    image: victoriametrics/vmagent:latest
    command:
      - "-opentelemetry.usePrometheusNaming" # convert OTel metric names to Prometheus-compatible names
      - "-remoteWrite.streamAggr.config=/etc/vm/aggr.yml" # apply stream aggregation
      - "-remoteWrite.url=http://victoriametrics:8428/api/v1/write" # forward to VictoriaMetrics
    volumes: [ "./stream-aggregation.yml:/etc/vm/aggr.yml" ]

  # vmagent => victoriametrics
  victoriametrics:
    image: victoriametrics/victoria-metrics:latest
    ports: [ "8428:8428" ]
    volumes: [ "vm-data:/victoria-metrics-data" ]

  # evaluates alerting and recording rules against victoriametrics
  vmalert:
    image: victoriametrics/vmalert:latest
    command:
      - "-datasource.url=http://victoriametrics:8428"
      - "-remoteWrite.url=http://victoriametrics:8428"
      - "-rule=/etc/vmalert/*.yml"
      - "-notifier.blackhole" # Replace "-notifier.blackhole" with an actual "-notifier.url=<alertmanager_url>"
    volumes: [ "./rules:/etc/vmalert" ]

  grafana:
    image: grafana/grafana:latest
    ports: [ "3000:3000" ]

volumes: { vm-data: { } }
```

这就是整套栈。在有 GPU 的实例上把它拉起来，几秒之内 metrics 就会落到 VictoriaMetrics 里。

[VictoriaMetrics/gpu-observability](https://github.com/VictoriaMetrics/gpu-observability) 包含完整示例与所有
配置文件，例如 [otelcol.yaml](https://github.com/VictoriaMetrics/gpu-observability/blob/main/otelcol.yaml)、
[stream-aggregation.yml](https://github.com/VictoriaMetrics/gpu-observability/blob/main/stream-aggregation.yml)、
[Grafana dashboard](https://github.com/VictoriaMetrics/gpu-observability/blob/main/provisioning/dashboards/openlit-demo.json)
与 [告警规则](https://github.com/VictoriaMetrics/gpu-observability/blob/main/rules/gpu.yml)。见
[如何运行](https://github.com/VictoriaMetrics/gpu-observability#quickstart)。

*展示 GPU metrics 的 Grafana dashboard 示例。*

## 你会得到什么：设备计数器之外的五个用例

请注意，在下面的示例中我们把 metric 名称转换成 Prometheus 兼容名称，这样查询更容易。做法只是在
VictoriaMetrics 侧设置 `-opentelemetry.usePrometheusNaming`，它就会自动把 `hw.gpu.power.draw` 转换成
`hw_gpu_power_draw_watts`。

### 1.「哪个 CUDA kernel 在吃我的 GPU？」

设置 `OTEL_GPU_EBPF_ENABLED=true` 后，collector 会给采集到的 metric 附加 `cuda_kernel_name` 之类的 label。

```
# Top-10 most frequently launched kernels across the fleet, by launch rate
topk(10,
  sum by (cuda_kernel_name) (
    rate(gpu_kernel_launch_calls_total[5m])
  )
)
```

对一个 vLLM 部署，你会看到 `flash_attention_kernel`、`rms_norm_kernel`、`paged_attention_v2_kernel`——
这些名字与你 CUDA 库里编译进去的符号一致。

### 2.「这个模型在浪费 GPU 内存带宽吗？」

```
# Bytes moved per second by direction - host↔device traffic is the expensive kind
sum by (cuda_memcpy_kind) (
  rate(gpu_memory_copies_bytes_sum[5m])
)
```

`cuda_memcpy_kind` 的取值为 `HostToHost`、`HostToDevice`、`DeviceToHost`、`DeviceToDevice` 之一。健康的训练循环
会把数据 pin 在 device 上，因此主要显示 `DeviceToDevice`。一条反复折腾 PCIe 总线的 pipeline 会让 `HostToDevice`
占主导——这是 dataloader 没有预热 pinned memory 的典型症状。拷贝大小的 histogram
（`gpu_memory_copies_bytes_bucket`）会告诉你，你是在做一次大传输还是上千次小传输；后者几乎总是 bug。

### 3.「这块 GPU 现在每小时花我多少钱？」

GPU 按小时计费，但你真正获得的价值取决于利用率：

```
# Dollars-per-hour wasted on idle SM time, per GPU
# Assumes an H100 at $2.80/hr; substitute your spot price.
(1 - avg_over_time(hw_gpu_utilization_ratio[1h])) * 2.80
```

在整个机群上求和：

```
# Total $/hr wasted, by team (from the team=… resource attribute)
sum by (team) (
  (1 - avg_over_time(hw_gpu_utilization_ratio[5m])) * 2.80
)
```

把它作为 Grafana stat 面板放在 GPU 账单旁边。它就是「有多少钱花在没做有用功的地方」的那个数字。

### 4.「这次训练跑掉多少 kWh？」

`hw_gpu_energy_consumed_joules_total` 是一个**以焦耳为单位的 counter**——即 NVML 的
`nvmlDeviceGetTotalEnergyConsumption` 字段，以 OTel `Counter` 的形式暴露，因此重启后能干净地延续。把它换成 kWh：

```
# kWh consumed in the last 24h, by host
sum by (host_name) (
  increase(hw_gpu_energy_consumed_joules_total[24h])
) / 3.6e6
```

乘以你数据中心的 `$/kWh`，你就有了一个真实的可持续性数字。很多博客止步于「这里是功率瓦数」。瓦数 gauge 无法
告诉你总能耗；焦耳 counter 可以。

### 5.「我的硬件会在保修期前就坏吗？」

ECC 与 PCIe replay 错误是那只金丝雀。collector 把它们作为 `hw_errors_total` 发出，`error_type` 为 `corrected`、
`uncorrected` 或 `pcie_replay`：

```
# Uncorrected ECC errors per hour - the "RMA this card" signal
sum by (hw_id, hw_name) (
  increase(hw_errors_total{error_type="uncorrected"}[1h])
)
```

不可纠正 ECC 错误的非零增长意味着这张卡该从资源池里摘出来了。某个 PCI 地址上 `pcie_replay` 错误率的持续上升，
说明线缆或插槽不稳定。

## 真正值得保留的 Recording 规则与告警

通用的「GPU 温度 > 85 就告警」规则价值不大。现代数据中心卡的降频做得很温和；温度告警触发时，SM 时钟早就已经
降下来了。下面这些告警则能对应到一次成本决策或一次硬件动作。

告警规则示例见 [rules/llm.yml](https://github.com/VictoriaMetrics/gpu-observability/blob/main/rules/gpu.yml)：

```
groups:
  - name: gpu.recording
    interval: 30s
    rules:
      - record: team:gpu_utilization_ratio:avg5m
        expr: avg by (team, hw_name, gpu_index) (avg_over_time(hw_gpu_utilization_ratio[5m]))

  - name: gpu.alerts
    rules:
      - alert: GPUUnderutilized
        expr: team:gpu_utilization_ratio:avg5m < 0.10
        for: 1h
        labels: { severity: warning, category: cost }
        annotations:
          summary: "GPU {{ $labels.gpu_index }} for team {{ $labels.team }} is <10% utilized for 1h"

      - alert: GPUMemoryPressure
        expr: (hw_gpu_memory_usage_bytes / hw_gpu_memory_limit_bytes) > 0.95
        for: 5m
        labels: { severity: warning, category: capacity }

      - alert: GPUErrorRate
        expr: sum(rate(hw_errors_total[5m])) by (error_type) > 0
        for: 5m
        labels: { severity: critical, category: hardware }
        annotations:
          summary: "Non-zero error rate on {{ $labels.hw_id }} - {{ $labels.error_type }}"

      - alert: GPUKernelChurn
        expr: sum by (host_name) (rate(gpu_kernel_launch_calls_total[1m])) > 50000
        for: 10m
        labels: { severity: info, category: workload }
        annotations:
          summary: "{{ $labels.host_name }} >50k kernel launches/sec - check for kernel fusion opportunity"
```

最后一条是只有 eBPF 才能做到的告警。每秒启动 5 万个 kernel 的工作负载，几乎总是那种应该做 kernel fusion 的
负载；这条告警是一个信号，让 ML 工程师去看 `torch.compile` 的设置。

## Cardinality：唯一真正的坑

eBPF 会把每个 CUDA kernel 名称变成一个 label `cuda_kernel_name`。一个 PyTorch 训练任务每个 epoch 能产生数百个
唯一 kernel 名称，而 `torch.compile` 会针对每种 shape 生成专属 kernel，于是数量可以上千。GPU exporter 还会
[以 histogram 发出](https://github.com/openlit/openlit/tree/dbb8373a7cb539fb6725b1c9687c7dd9621be975/opentelemetry-gpu-collector#ebpf-cuda-tracing-opt-in-linux-only)
每次启动的 grid/block 总线程数，而 bucket 数量会把 cardinality 再乘上更高倍数。

使用 [stream aggregation](https://docs.victoriametrics.com/stream-aggregation/) 我们可以通过把
`cuda_kernel_name` 聚合掉来降低这些 metric 的 cardinality：

```
# stream-aggregation.yml
- name: { __name__=~"gpu_kernel_grid_size_bucket|gpu_kernel_block_size_bucket" }
  match: '{cuda_kernel_name!=""}'
  interval: 1m
  without: [ cuda_kernel_name ]
  outputs: [ rate_sum ]
```

这条聚合规则会生成新的 `gpu_kernel_grid_size_bucket:1m_without_cuda_kernel_name_rate_sum` 与
`gpu_kernel_block_size_bucket:1m_without_cuda_kernel_name_rate_sum` metric，不带 `cuda_kernel_name` 维度，
但仍会以适合计算分位数的形式正确聚合 bucket：

```
histogram_quantile(0.99, sum(gpu_kernel_grid_size_bucket:1m_without_cuda_kernel_name_rate_sum by(le))
```

原始 metric `gpu_kernel_grid_size_bucket` 与 `gpu_kernel_block_size_bucket` 会被丢弃，从而降低整套部署的
总 cardinality。

这正是 vmagent 在[这套栈](https://victoriametrics.com/blog/victoriametrics-openlit-gpu-observability/#the-stack)中的用途。来自
OpenTelemetry collector 的所有 metric 都经过 vmagent，做预聚合后被推送给 VictoriaMetrics。不过这一步是可选的，
如果你不需要预聚合 metric，直接从 OpenTelemetry 推给 VictoriaMetrics 即可。

下图示意 stream aggregation 如何把「每 kernel 一条 series」压缩成「整体一条 series」：

```
   聚合前（cardinality 高）                 聚合后（cardinality 低）
┌──────────────────────────────┐      ┌──────────────────────────────┐
│ gpu_kernel_grid_size_bucket  │      │ gpu_kernel_grid_size_bucket: │
│   cuda_kernel_name="flash_attn"      │   1m_without_cuda_kernel_name│
│   cuda_kernel_name="rms_norm" │      │   _rate_sum{le="1"}          │
│   cuda_kernel_name="paged_v2" │ ───▶ │   _rate_sum{le="32"}         │
│   … 每个 shape 一个 kernel    │      │   _rate_sum{le="256"}        │
│   × N 个 le bucket            │      │   …（bucket 仍保留，可算分位）│
└──────────────────────────────┘      └──────────────────────────────┘
        N kernel × M bucket                M bucket（与 kernel 数无关）
```

## OpenLIT Collector 的对比

|  | DCGM Exporter | 各种 nvidia-smi exporter | OpenLIT OTel GPU Collector |
| --- | --- | --- | --- |
| NVIDIA 硬件指标 | ✅ | ✅（shell-out） | ✅（NVML，无 shell-out） |
| AMD 硬件指标 | ❌ | ❌ | ✅（sysfs/hwmon） |
| Intel 硬件指标 | ❌ | ❌ | ✅（i915/Xe + sysfs） |
| eBPF CUDA kernel tracing | ❌ | ❌ | ✅（`libcudart.so` 上的 uprobe） |
| daemon 依赖 | 需要 nv-hostengine | 无 | 无 |
| 运行时需要 Python / CUDA toolkit | 需要 | 需要 | 无 |
| 同一二进制内含主机 + 进程指标 | ❌ | ❌ | ✅（gopsutil） |

我们做这个，是因为自己也反复撞上同一堵墙——想把 OpenLIT 插桩的 LLM 服务上的 `gen_ai.completion.tokens` 与同一
主机上的 `gpu.kernel.launch.calls` 关联起来，结果发现这两个 metric 连 label 词汇都不共享。「厂商中立、OTel
原生、支持 eBPF、单二进制」用来监控一台家里的 RTX 4090 是不是杀鸡用牛刀？大概是。但对于混合了 H100、MI300X 与
Gaudi 3 的机群，它是不是正确的形状？我们认为是。你希望对自己的 GPU 机群提出哪些现有教程没有回答的问题？

## 什么时候该用这套方案

- **你运行不止一家厂商的 GPU。** AMD 的
  [device-metrics-exporter](https://github.com/ROCm/device-metrics-exporter)、Intel 的另一套工具，以及 DCGM
  exporter，是三条独立 pipeline、三套不同 metric schema。一个 OTel 原生 collector 就能把它们收拢起来。
- **你用 OpenTelemetry 给 LLM 应用插桩。** `hw.gpu.*` 下的 GPU metric 与 `gen_ai.*` trace、metric 进入同一个
  VictoriaMetrics 数据库——同样的 label、同样的 MetricsQL、同样的 Grafana 变量绑定。
- **你在意成本或可持续性。** `hw.gpu.energy.consumed` counter 加 `hw.gpu.utilization` gauge 是这两件事的最小
  可用遥测组合，而 DCGM 并不原生暴露 OTel 形状的版本。
- **你想要 kernel 级可见性但不想重造世界。** eBPF uprobe 附着在标准 CUDA runtime 上——不改应用、不重新编译，
  按主机用一个环境变量开启。

如果你只是跑一台单卡工作站、只想要一张温度图，`nvidia-smi` 加一个 Grafana 面板就够了。而在此之上的一切场景，
「硬件计数器」与「我的工作负载到底在干什么」之间的差距，比再多一个温度 gauge 重要得多。

## 下一步

- 看看[演示项目](https://github.com/VictoriaMetrics/gpu-observability)作为示例
- 拉取 collector：`docker pull ghcr.io/openlit/otel-gpu-collector:latest`
- 阅读[collector 文档](https://docs.openlit.io/latest/gpu-collector/overview)，包括
  [eBPF 小节](https://docs.openlit.io/latest/gpu-collector/configuration)
- 浏览这些 metric 名称所遵循的
  [OTel hardware 语义约定](https://opentelemetry.io/docs/specs/semconv/hardware/gpu/)
- 阅读姊妹篇 [LLM 应用与 Agent 可观测性](https://victoriametrics.com/blog/victoriametrics-openlit-agents-observability/)

## 常见问题

**这会替代 DCGM exporter 吗？**
对多数部署来说会。OpenLIT collector 覆盖了 DCGM 暴露的同一批 NVML 硬件面——利用率、内存、功耗、能耗、时钟、
ECC、PCIe replay——但没有 `nv-hostengine` 依赖，并在其上加了 AMD、Intel 与 eBPF。如果你依赖某个 DCGM 特有的
profiling metric（`DCGM_FI_PROF_PIPE_TENSOR_ACTIVE` 之类），那就为这些指标保留 DCGM——两者可以并行运行。

**eBPF tracing 会让我的训练任务变慢吗？**
eBPF uprobe 大约给每次被跟踪的 CUDA 调用增加 1-2µs。对启动频率低于 10k/sec 的训练负载来说，开销远低于 1%。
对启动速率更高的推理负载，在生产环境长期开启前先做 profile。开关只是一个环境变量（`OTEL_GPU_EBPF_ENABLED`）。

**这在 Kubernetes 上能用吗？**
可以——把 collector 作为 DaemonSet 部署，配合 NVIDIA device plugin（或 AMD/Intel 的对应插件），并以只读方式
挂载 `/sys`。对 eBPF，pod 需要 `CAP_BPF` + `CAP_PERFMON`（较老内核上则需要 `privileged: true`）。当你设置
`OTEL_RESOURCE_ATTRIBUTES_FROM=k8s.*` 时，OTel resource 属性会自动带上 `k8s.node.name`、`k8s.pod.name` 等。

**为什么选 VictoriaMetrics 而不是 Prometheus？**
Prometheus 也完全可用。VictoriaMetrics 有更大的 cardinality 余量（一旦开了 eBPF，这是一个实在的顾虑）、原生
OTLP 摄入，以及用于 label 管理的 stream aggregation——这些对机群规模的工作负载都有用。你的平台团队已经在跑
哪个就用哪个。

**没有 GPU 时 collector 还能工作吗？**
可以。在无 GPU 的主机上，它仍会通过 gopsutil 导出 CPU、内存、磁盘、文件系统与网络指标。GPU 发现每 30 秒重试
一次，所以之后插卡不需要重启。

- [gpu](https://victoriametrics.com/blog/tags/gpu/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [opentelemetry](https://victoriametrics.com/blog/tags/opentelemetry/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [ebpf](https://victoriametrics.com/blog/tags/ebpf/)
- [nvidia](https://victoriametrics.com/blog/tags/nvidia/)
- [ai](https://victoriametrics.com/blog/tags/ai/)
- [genai](https://victoriametrics.com/blog/tags/genai/)

---

## 总结

**关键结论**

- 你的 H100 有 80% 的时间在闲置吗？ 每个成本优化团队都想知道，但这件事很少被转化成告警规则
- 它不会告诉你哪个 CUDA kernel 热、有多少次 cudaMalloc 调用 是白费的，也不会告诉你每月 3 万美元的 H100 机群究竟有没有在干活
- 你的 AMD MI300X 集群在同一个 dashboard 里长什么样？ DCGM 只支持 NVIDIA

**行文脉络**

- 问题：DCGM 告诉你 GPU 很热，但没告诉你它在干什么
- 解决方案：一个 OTel 原生、跨厂商、懂 eBPF 的 Collector
- 为什么 GPU 遥测选 VictoriaMetrics
- 技术栈
- 你会得到什么：设备计数器之外的五个用例
- 真正值得保留的 Recording 规则与告警
- Cardinality：唯一真正的坑
- OpenLIT Collector 的对比

*（本段由正文结构与核心要点自动整理。）*
