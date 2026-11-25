# 用 Crane 声明式地建模、查看并降低工作负载碳排放

> 原文标题：Model, view, and reduce your workload carbon emission by Crane in a declarative way
> 原文链接：https://www.cncf.io/blog/2023/03/27/model-view-and-reduce-your-workload-carbon-emission-by-crane-in-a-declarative-way/
> 发布日期：2023-03-27
> 原文作者：Jesse Meng、Qiming Hu（腾讯）

---

## 核心要点

- Crane 把碳排放系数建模成 Kubernetes 资源 `CloudCarbonFootprint`（`co2e.gocrane.io/v1alpha1`），用 PUE、emissionFactor 与 min/max watts 等字段描述一个机房的能耗特征。
- 计算路径是：Prometheus 采集的 cpu / memory / storage / networking 用量 → 单机功耗 → IT 设备能耗 → 除以 PUE 得机房总能耗 → 乘排放因子得碳排放，全程用 PromQL 实时算出。
- 当存储与网络的能耗数据难以采集时，可用 `cpuEnergyConsumptionRatio` 估算比例，把总能耗简化为「CPU 能耗 ÷ 该比例」。
- 腾讯内部落地效果：某业务部门优化前占用 100 万核、平均利用率 15%，优化后降到 80 万核、利用率升到 19%，该部门每年减少碳排放 **2064 吨**。
- 模型仍是 v1alpha1 早期阶段，待解的开放问题包括 PUE 实为随时间变化的指标、实时结果是否需要落盘存储，以及如何把腾讯云「无境」这类休眠省电能力接进来。

## 导读

把「碳排放」变成一个可查询的 Kubernetes 指标，中间隔着的不是公式，而是**系数从哪来、精度到哪一层、算完给谁看**这三件事。这篇文章来自腾讯 Crane 团队，做法是把机房级的 PUE、电网排放因子、机型功耗曲线、存储与网络的每 TB / 每 GB 功耗全部声明进一个 CRD，再用 PromQL 把监控数据折算成每小时的碳排放。文中最实用的两点：一是当存储 / 网络用量采集不全时的降级算法（用 CPU 能耗占比反推总量），二是那套「100 万核 → 80 万核」的真实数据，它说明碳减排在多数集群上首先是一个利用率问题，而不是买绿电的问题。

---

## 引言

你知道吗？北极已经热到可以穿短袖，气温飙到 32.5 摄氏度。科学家说，随着全球变暖加剧，许多物种已到灭绝边缘；如果不立即行动，北极熊将在本世纪末灭绝。减少碳排放、保护地球已成为全人类的共识。

全球气候行动峰会发布的 Index Climate Action Roadmap 显示，能源、制造、农业、建筑、交通等领域的数字技术方案能帮助全球减少 15% 的碳排放，是实现碳减排的关键技术因素。云计算平台是数据中心基础设施的「操作系统」，连接着数据中心基础设施与上层应用。

如何在不影响业务功能的前提下提升整体能耗比，用更低的能耗让计算、存储、网络等资源满足同样的业务需求？提升整体能耗比、降低 PUE 是数据中心节能的关键。通过在云计算平台层面实施先进技术与管理措施，可以大幅提升云计算数据中心的能源利用率，推动降本增效，实现碳排放的显著降低。

越来越多的人关注全球变暖，也越来越多的人开始采取实际行动减少碳排放。作为云从业者，我们也希望通过云平台的能力唤醒用户的环保意识，帮助云用户节能减排。

为此，我们在 2021 年推出 Crane——一个开源的云原生 FinOps 项目，帮助 Kubernetes 用户感知自己所负责应用的碳足迹。我们希望通过分析应用的具体使用情况给出优化建议，并把优化结果与碳减排关联起来。

## 方法论

碳足迹（Carbon Footprint）已讨论多年，也有许多优秀的前人工作：主流云厂商的碳足迹计算方法与排放系数由 cloudcarbonfootprint.org 定义（参考 1）。

一个 Kubernetes 工作负载的实时碳排放可以按以下步骤计算：

- 工作负载的实际用量，由 Prometheus 等监控系统采集，包括 cpu、memory、storage 与 networking。

- 我们取主流云厂商的排放系数，以 AWS 为例：

```
平均最小瓦数（0% CPU 利用率）：0.74
平均最大瓦数（100% CPU 利用率）：3.5
超大规模数据中心的平均 CPU 利用率：50%
HDD 存储瓦时 / TB：0.65
SSD 存储瓦时 / TB：1.2
网络千瓦时 / GB：0.001
内存千瓦时 / GB：0.000392
平均 PUE：1.135
```

- 工作负载的 CPU 能耗可用以下公式计算：

```
AverageWatts = MinWatts + AverageCPUUsage * (MaxWatts - MinWatts)
CPUEnergyConsumption = AverageWatts * RunningHours
```

- 其他资源的能耗可用同样的方法计算：

```
MemEnergyConsumption = memoryWattsPerGB * MemUsage * RunningHours
NetworkingEnergyConsumption = wattsPerGB * NetworkingUsage * RunningHours
StorageEnergyConsumption = wattsPerTB * pvc.capacity * RunningHours
```

把上述各项汇总，就得到工作负载的全部能耗：

```
ITEquipmentEnergyConsumption = CPUEnergyConsumption + MemEnergyConsumption
                             + NetworkingEnergyConsumption + StorageEnergyConsumption
```

在很多场景下，我们发现存储与网络的能耗和用量信息非常难以采集。为简化能耗计算，我们在 DatacenterFootprint 中引入了 `cpuEnergyConsumptionRatio`，允许用户估算 CPU 能耗在总能耗中的占比。总能耗的计算可简化为：

```
ITEquipmentEnergyConsumption = CPUEnergyConsumption / cpuEnergyConsumptionRatio
```

接着，把 IT 设备能耗除以数据中心的 PUE 系数，就得到该工作负载对应的总设施能耗：

```
TotalFacilityEnergyConsumption = ITEquipmentEnergyConsumption / PUE
```

> 💡 **译注**：PUE（Power Usage Effectiveness）＝ 数据中心总用电 ÷ IT 设备用电，恒大于 1，差额是空调、配电损耗等。所以才要「除以 PUE」：监控里能拿到的只有 IT 设备这一侧的电，机房整体的电必须按比例放大。另一个细节是 `cpuEnergyConsumptionRatio`——它是一个反推假设，一旦某个业务的 CPU 占比偏离假定值（比如大量本地盘写入），估算就会系统性偏低。要在生产里用，最好按机房实测一遍这个比例，而不是沿用默认值。

最后乘以排放因子，就得到该工作负载的碳排放：

```
CarbonEmission = ITEquipmentEnergyConsumption * EmissionFactor
```

希望下图能帮你更好地理解这个模型：

{{< figure src="/images/posts/cncf/351-model-view-and-reduce-your-workload-carbon-emission-by-crane-in-a-declarative-way/01-emission-pipeline.svg"
    caption="Crane 的碳排放推算链路：从 Prometheus 的用量指标出发，经单机功耗与 PUE 折算得到机房总能耗，最后乘以区域排放因子。" >}}

## Crane

Crane 是一个面向 Kubernetes 集群的云资源分析与成本经济（FinOps）平台。它的目标不仅是帮用户更轻松地管理云成本，还要保证应用质量。

Crane 覆盖了 FinOps 从 inform、optimize 到 operate 的完整阶段，主要特性包括：

- 成本可视化与优化评估
- 推荐框架（Recommendation Framework）
- 预测驱动的水平自动扩缩
- 负载感知调度
- 带增强 QoS 的混部（Colocation）

Crane 是一个 CNCF Landscape 项目，充实了 Continuous Optimization 这一领域。它天然支持所有 Kubernetes 原生 API，能很好地融入云原生生态。Crane 与 Prometheus、Grafana、ArgoCD 集成。在 FinOps 领域，Crane 是 FinOps Foundation 的 FinOps 认证方案。

Crane 已被许多大型组织用于云资源利用率调优与成本优化，贡献者来自腾讯、Google、Tesla、eBay、NetEase 等公司。

### 建模

我们尝试把排放系数建模成 Crane 中的 Kubernetes API，并利用这个模型做运行时的碳足迹计算、可视化与优化。

CloudCarbonFootprint 是引入 Crane API 仓库的一个新模型（[https://github.com/gocrane/api/](https://github.com/gocrane/api/pull/79)）。它目前只支持手动（Manual）provider，也就是说系数由人工预定义；后续不同云厂商可以经由云 API 查询这些信息并动态填入。

```
kind: CloudCarbonFootprint
apiVersion: co2e.gocrane.io/v1alpha1
metadata:
  name: carbonFootprint-shanghai-dc
spec:
  provider: Manual
  region: shanghai
  zone: china-shanghai-az01
  locality: AP/China/Shanghai/AZ01
  pue: '1.5'
  emissionFactor: '0.5810'
  computeConfig:
  - nodeSelector:
      matchLabels:
        topology.kubernetes.io/zone: shanghai-zone-01
    minWattsPerCPU: '0.743'
    maxWattsPerCPU: '3.84'
    memoryWattsPerGB: '0.65'
  storageConfig:
  - storageClass: cloudBlockDevice
    wattsPerTB: '1.2'
  networkingConfig:
  - storageClass: golden
    wattsPerGB: '0.65'
```

单个 Kubernetes 集群里存在多种计算服务器类型是常态，因此 computeConfig 被定义为数组，用 nodeSelector 选取集群节点的一个子集。

一般来说，单个 Kubernetes 集群里会有多个 StorageClass，背后是不同的存储类型，比如本地或远程、HDD 或 SSD，以及不同的冗余级别，比如单副本或多副本。不同的 StorageClass 带来不同的能耗，因此可以为每个 StorageClass 定义 wattsPerTB。

我们把网络链路也按存储的方式处理：网络链路分三档——gold、silver、bronze，分别对应双向冗余、单向冗余与无冗余。我们把这类冗余级别定义为 networking class，显然它们的能耗并不相同。

下图展示这套模型如何把四类差异系数组织进同一个资源：

{{< figure src="/images/posts/cncf/351-model-view-and-reduce-your-workload-carbon-emission-by-crane-in-a-declarative-way/02-footprint-model.svg"
    caption="CloudCarbonFootprint 的结构：机房级系数只有一份，机型、存储、网络则各用数组按选择器 / 类别展开。" >}}

## 可视化

就数据中心容量而言，IT 设备的利用率通常非常低：服务器利用率只有 5–15%，处理器利用率 10–20%，存储设备利用率 20–40%，网络设备利用率 60–80%。但即便这些设备处于空闲状态，仍然消耗着大部分电力：一台标准服务器即使完全空闲，也要消耗最大功耗的 30–40%（空闲功耗 200W 以上）。要减少碳排放，除了为数据中心替换清洁能源，核心手段就是提升单机的资源利用率与能耗比。

Crane Carbon Emission Optimizer 可以帮你提升单机的资源利用率与能耗比。它从节点维度出发，聚焦能耗与碳排放的展示，并引导用户做资源优化。

Crane Carbon Emission Optimizer 能基于 Crane 的能力，以碳排放指标优化数据中心：合理提升单机的工作负载占比，降低整体能耗，达到低消耗、低排放、低碳的效果；它还能结合自建 IaaS 平台的能力，动态休眠物理服务器，从而优化在线物理服务器数量，降低数据中心的电费与碳排放。Crane Carbon Emission Optimizer 使用 Crane 的 Recommendation 能力分析工作负载的副本数与资源配置，推荐合适的副本数和资源配置。这能有效改善资源浪费问题，提升整体能耗比。

### 优化

使用上述公式与集群内 Prometheus Exporter 采集的工作负载数据，我们可以构造对应的 PromQL（Prometheus Query Language）语句，在 Dashboard 上实时展示集群的碳排放。

在 Dashboard 上，各工作负载的碳排放与能耗一目了然。如果某类工作负载占比过高，可以考虑把它调度到电价更低的数据中心。例如：广州区域数据中心里运行离线任务的工作负载能耗比过高，就可以考虑把这些离线任务迁到贵州区域的数据中心，也就是把任务从电价较高的地区迁到电价较低的地区——这与「东数西算」的理念一致。

实际数据还显示，手工配置与推荐配置之间存在很大差异，说明基于经验的资源配置并不准确，会造成大量资源浪费。Crane 在内部落地后，帮助业务优化了资源利用率，取得了显著的节能减排效果。优化前，某业务部门的应用占用 100 万核，平均利用率 15%；优化后核数降到 80 万，利用率提升到 19%。仅这一个业务部门每年就减少碳排放 2064 吨，Crane 为保护地球贡献了自己的一份力量。

## 小结

我们才刚刚开始用 Kubernetes 工作负载建模碳足迹这段旅程，目前用的是预定义的经验系数，模型还处于非常早期的阶段（v1alpha1）。我们非常希望你能去看看代码与定义，欢迎任何 issue 或 PR。

我们也面临一些需要与更多人讨论的挑战，期待更多人参与后能有更好的结果。

例如：

- PUE 目前在模型里是固定配置，但实际上它随时间变化，更像一个指标——我们应该采集它吗？怎么采集？
- 碳足迹信息目前是实时计算的，我们应该把结果存下来吗？存在哪里？
- 腾讯云操作系统有一些名为「无境」的节能特性，可以把进程迁移到相同的核上，让剩余空闲核心动态进入省电模式，能节省大量能源。这一特性未来会集成进 Crane。
- 预定义的系数只是主流云厂商的平均值。如果你运行的是自建数据中心，或许可以从标准性能评估组织（例如 <https://www.spec.org/>）查到服务器功耗信息，为自己的设备定义 CloudCarbonFootprint。

## 参考资料

1. [Methodology | Cloud Carbon Footprint](https://www.cloudcarbonfootprint.org/docs/methodology)
2. [SPEC.org](https://www.spec.org/)
3. [Crane](https://gocrane.io)

---

## 总结

- **把系数声明化是关键取舍。** 碳排放公式本身不复杂，难的是「这个机房、这批机型、这个存储类、这条链路的系数是多少」。把这些作为 CRD 字段暴露出来，等于把专家知识从代码移到了配置里，运维可以按机房逐个校准。
- **降级算法决定了它能不能落地。** 现实里存储与网络的用量常常采不全，`cpuEnergyConsumptionRatio` 用「CPU 能耗 ÷ 占比」的方式绕过了这个问题——精度下降，但让整条链路在第一天就能跑起来。
- **碳排放在多数集群上首先是利用率问题。** 100 万核、15% 利用率意味着 85% 的电力在服务空转；把核数压到 80 万、利用率提到 19%，减碳 2064 吨/年——这个收益比换绿电来得更快，也更便宜。
- **PUE 不该是常量。** 作者自己指出它随时间、季节、负载变化，理应作为指标采集；这是模型 v1alpha1 里最大的精度缺口。
- **示例 YAML 里字段名仍不统一。** `networkingConfig` 的条目写的是 `storageClass: golden`，与正文所说的 networking class 对不上，说明这是一份还在演进的 alpha 定义，落地时以仓库中的 API 类型为准。
- 一句话：Crane 的贡献不是「算出了碳」，而是把碳排放下沉成一个可以用 PromQL 查询、可以用 CRD 校准的常规 Kubernetes 指标。
