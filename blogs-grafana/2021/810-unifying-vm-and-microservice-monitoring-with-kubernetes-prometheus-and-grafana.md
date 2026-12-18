# 用 Kubernetes、Prometheus 与 Grafana 统一虚拟机与微服务监控

> 原文标题：Unifying VM and microservice monitoring with Kubernetes, Prometheus, and Grafana
> 原文链接：https://grafana.com/blog/unifying-vm-and-microservice-monitoring-with-kubernetes-prometheus-and-grafana/
> 发布日期：2021-12-10

---

## 核心要点

- Nutanix 的服务架构正从虚拟化环境迁向 Kubernetes 上的微服务，并自建了内部平台 MSP（microservices platform），内含日志、监控、负载均衡等附加能力。
- 容器监控有三个特有难点：容器是短暂的、容器共享资源、工具链不足。
- MSP 的监控栈采用开源项目 kube-prometheus（含 Alertmanager），而传统 VM 业务沿用自研的 Prism Alerts——两套告警体系并存。
- 解法不是给 Alertmanager 造 UI，而是用自研的 alerts-broker 把 Prometheus 告警转成 Prism 告警，靠 Prometheus rule 对象里的 annotations 携带 Prism 高级特性所需的元数据。
- 用得最多的 Grafana 面板是 pod resource dashboard：MSP 以用户 VM 作为节点，直接占用客户的 CPU 与内存，必须靠它确认既不过度消耗也不资源不足。

## 导读

这是一篇 ObservabilityCON 2021 演讲的总结，讲的是「历史包袱怎么和新技术共存」这个具体问题：Nutanix 一边是跑了多年的 VM 业务和自研告警系统 Prism，一边是新建的 Kubernetes 微服务平台和 Prometheus 生态。文章给出了他们不选「二选一」而选「桥接」的理由，以及桥接的具体做法——用 annotations 传元数据、用 alerts-broker 做转换。读完你能判断自己是否处在这种双栈状态，也能理解为什么 team 会选「在 YAML 里写一条 PQL 表达式」而不是维护两套告警定义。

---

根据 2020 年 [CNCF 调查](https://www.cncf.io/wp-content/uploads/2020/11/CNCF_Survey_Report_2020.pdf)，过去几年生产环境中的容器使用量一直在快速增长。

[Nutanix](https://www.nutanix.com/) 是全球云软件领域的领导者、超融合基础设施方案的先驱，也身处这股趋势之中。在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 上，Nutanix 软件工程师 Rohith Subramanyam 做了一场[演讲](https://grafana.com/go/observabilitycon/2021/nutanix/?pg=blog&plcmt=in-text)，介绍随着容器的引入，公司的服务架构发生了怎样的变化；其监控系统如何融合 Prometheus 与 Nutanix 自有遗留系统各自的优势；以及公司如何把 [Grafana](https://grafana.com/oss/grafana/?pg=unifying-vm-and-microservice-monitoring-with-kubernetes-prometheus-and-grafana&plcmt=in-text) 用作可观测性工具。

## 容器监控与传统监控的差异

Subramanyam 解释说，多年来 Nutanix 的服务架构从运行在虚拟化环境中，演进为微服务环境中的容器化应用。为支撑这一转变，Nutanix 构建了一个内部产品，称为微服务平台（microservices platform，MSP）。它包含 Kubernetes 平台以及若干附加功能（包括日志、监控和负载均衡），供运行在其上的服务使用。

随后他专门指出，与传统的监控方式相比，容器监控有其独特挑战，并重点提到三个主要问题：

- 容器是短暂的（ephemeral）
- 容器共享资源
- 工具链不足

## 告警上的「两全其美」

为解决其中一些问题，Nutanix 团队打造了一套自定义的告警方案。他们在 MSP 的监控栈中采用了 GitHub 上的开源项目 kube-prometheus。这套栈使用 Alertmanager，而公司传统的、基于 VM 的服务使用的是 Prism Alerts——Nutanix 管理控制台 Prism 上的自研监控与告警系统。

Prism Alerts 具备告警管理系统该有的全部基础能力，还有一些高级特性，例如告警实体可点击、分组与过滤、自动化动作。它还为顾客提供 UI，以便按需定制每一条告警策略。他表示，Prometheus 有类似的能力，但那意味着要和 YAML 打交道，没有 UI 集成。

Nutanix 的目标不是给 Alertmanager 造一个 UI，而是把 Prometheus 与 Prism 集成起来，「把两者的优点结合起来」。也就是说：仍然在 YAML 里用一条简单的 PQL 表达式定义告警，但同时获得 Prism 提供的全部高级特性。

为此，他们用一个自研的系统适配器搭了一座桥，称为 alerts-broker。

下图示意这条告警转换链路：

![Prometheus rule 的 annotations 携带 Prism 所需元数据，alerts-broker 把触发中的告警转换成 Prism 告警对象，从而复用 Prism 的分组、实体链接与自动化动作。](/images/posts/grafana/810-unifying-vm-and-microservice-monitoring-with-kubernetes-prometheus-and-grafana/01-alert-bridge.svg)

alerts-broker 的主要职责，就是把来自 Prometheus 的所有告警转换成 Prism 的告警。

他们是怎么做到的？Nutanix 借助 annotations，把 Prometheus 告警的所有信息提供给 Prism。Subramanyam 分享了下面这个示例：

> 💡 **译注**：原文此处是一张代码截图，抓取结果只剩图片 CDN 参数，无法还原具体 YAML。关键在于这种做法的取舍：annotations 是 Prometheus 告警规则里唯一可以自由携带非语义元数据的字段，因此它天然适合做「跨系统翻译层」——把 Prism 需要的分组键、实体引用、处置动作编码成 annotation，既不污染 PromQL 表达式，也不用改 Alertmanager 本身。代价是两边 schema 的耦合被藏进了字符串里：一旦 Prism 侧调整了元数据格式，错的不是编译，而是运行时的告警富化。对自建同类桥接的团队来说，这意味着必须给 annotations 的键名定一套版本化约定，并且为「缺字段」设计降级路径。

Prometheus rule 对象中嵌入的这些被高亮的 annotations，正是 Prism 告警高级特性的开关。Subramanyam 讲解了它的工作方式，并指出当 Prometheus 中的告警触发时，它会被无缝转换，并立刻出现在 Prism 上。

## Nutanix 最常用的 Grafana 面板

Nutanix 依赖多个 Grafana 面板来做可观测性，其中 pod resource dashboard 使用最多。「因为 Nutanix 的微服务平台实际上是以用户 VM 作为节点，它本质上是在消耗客户的 CPU 和内存资源，」Subramanyam 说。因此这个面板至关重要，公司要靠它确保自己的组件既不过度消耗资源，也不至于资源不足（后者可能导致停顿）。

每次 Nutanix 对组件做增强或新增功能时，pod resource dashboard 也是必看项。「我们会回来检查自己的组件在 CPU 和内存方面表现如何，以及 resource requests 和 limits 是否设得合适，」他说。如果不合适，他们就有依据相应调整。

「Grafana 是我们重度依赖的东西，」Subramanyam 总结道。

*想进一步了解 Nutanix 的监控实践，请查看完整的 [ObservabilityCON 演讲](https://grafana.com/go/observabilitycon/2021/nutanix/?pg=blog&plcmt=in-text)。我们在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 上的所有场次现在都可以点播观看。*

## 总结

- **双栈不是过渡态，而是长期状态**：VM 业务和 Kubernetes 微服务会共存很久，强行统一到 Alertmanager 或强行统一到 Prism 都要重写一方；桥接方案保留了各自的最佳部分。
- **annotations 是跨系统集成的天然接口**：它不是给 PromQL 用的，而是给告警富化用的；把它当作稳定的元数据契约，比在两边都加适配代码更容易维护。
- **三个容器监控难点对应不同的解法**：短暂性要靠服务发现与指标标签而非实例标识，资源共享要靠 requests/limits 与命名空间级配额，工具链不足则要靠 kube-prometheus 这类组合项目补齐。
- **资源归属是这类平台的隐性成本**：MSP 以用户 VM 作为节点，平台自身开销直接记在客户账上，pod resource dashboard 因此从「好看」变成了「必须」。
- **告警的值班体验取决于 UI 之外的东西**：分组、实体跳转、自动化动作这些能力不在 Prometheus 里，但它们决定了告警来了之后人是五分钟处理完还是五十分钟。
