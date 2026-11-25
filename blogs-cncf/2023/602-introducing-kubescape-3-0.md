# Kubescape 3.0 发布：把安全扫描结果变回集群里的 Kubernetes 资源

> 原文标题：Introducing Kubescape 3.0
> 原文链接：https://www.cncf.io/blog/2023/11/14/introducing-kubescape-3-0/
> 发布日期：2023-11-14
> 原文作者：Craig Box

---

## 核心要点

- Kubescape 3.0 预览版把合规扫描与容器扫描的结果**以 Kubernetes 资源形式存进集群**（`ConfigurationScanSummary`、`WorkloadConfigurationScanSummary`），不再只能回传给厂商托管服务。
- 漏洞扫描下移到 CLI：可以只扫单个镜像，输出与集群内对象同格式的 `VulnerabilityManifest` JSON，便于在 CI 里按漏洞数量与等级卡流水线。
- 新增 overview/baseline 安全扫描模式（`kubescape scan --view=security`），先设安全基线，再用「风险接受」规则把刻意配置的项压到 0 分。
- 集群内数据经新写的 Prometheus exporter 暴露为 **workload / namespace / cluster 三级指标**，并可接 Alertmanager 按阈值告警。
- Helm chart 改为 **capabilities 开关式**：`relevancy`、`configurationScan`、`continuousScan`、`vulnerabilityScan`、`nodeScan` 各自可开关。
- 其他变化：改用 distroless 基础镜像、新 eBPF 引擎降低资源占用并提升内核兼容性、实验性的镜像 patch 能力。

## 导读

这是一篇项目发布公告，但它讲的不只是「加了几个功能」，而是一次架构取向的调整：Kubescape 从「把数据送去厂商 SaaS」变成「把数据留在集群里，用 Kubernetes 原生的方式暴露出来」。文章按功能逐条说明了这次变化——扫描结果落成 CRD、漏洞扫描进 CLI、新增基线扫描模式、接 Prometheus 与 Alertmanager、以及可以按需开关的 Helm 安装方式。对已经在用 Kubescape 的团队，重点看 Helm values 的 capabilities 段与新的默认扫描行为；对新用户，重点看「安全数据存哪儿」这个设计选择为什么重要。

---

我们很高兴宣布 Kubescape 3.0 的预览版发布，这是 CNCF [Kubernetes 安全态势管理](https://www.armosec.io/glossary/kubernetes-security-posture-management/)工具的下一代版本。

Kubescape 3.0 将新增：

- 合规与容器扫描结果以 Kubernetes 资源形式存储在集群内
- 从 CLI 扫描容器镜像漏洞
- 报告集群内所有镜像的漏洞情况
- 新的 overview 安全扫描，帮助你为集群安全设定基线
- 高亮高风险工作负载：一旦被攻破，它们能造成最大破坏
- 改进的展示输出
- 基于 capabilities 的新 Helm chart
- 按 workload、namespace、cluster 三个层级的 Prometheus 指标
- 通过 Prometheus Alertmanager 告警
- 把数据发往集群之外的托管服务

这些功能大部分已经落地，还有一些会在接下来几周内完成。

*[你在用 Kubescape 吗？想帮我们进入 CNCF 的 incubation 阶段吗？请帮忙填写我们的三题问卷！](https://kubescape.io/project/survey/)*

## 我们是怎么走到这里的

[Kubescape](http://kubescape.io/) 于 2021 年 9 月发布，当时是一个用来按 NSA 加固指南校验集群的工具，那份指南在它发布前不到一个月才出台。随着 Kubescape 最初的创建者 [ARMO](https://armosec.io/) 建设其托管产品，maintainer 们为支撑该产品给 Kubescape 增加了功能，包括漏洞扫描与访问控制规则分析。那些数据只能通过 ARMO 的商业产品获取。

Kubescape 项目于 2022 年捐赠给云原生计算基金会。现在，作为 CNCF 项目，我们把关键功能搬进了集群内，以 Kubernetes 原生格式暴露安全数据，从而支持更多面向 DevOps 的使用场景。

## 新功能

### 配置扫描结果存储在集群内

Kubescape 有两种方式扫描运行中的集群：通过 Helm chart 安装集群内 agent，或用命令行工具「无 agent」扫描。在以前的版本里，集群内扫描的结果数据只能发送给 ARMO 服务。

在 Kubescape 3.0 中，我们为扫描结果增加了集群内存储。安装 Kubescape 集群内组件后，你可以在 `ConfigurationScanSummary` 与 `WorkloadConfigurationScanSummary` 对象中查看扫描结果。这一块的增强还在继续，包括持续扫描——资源变化时结果随之更新。

### 漏洞扫描：集群内与 CLI

在以前的版本中，Kubescape 支持集群内的漏洞扫描。3.0 把这项能力带到了 Kubescape 命令行。

*（原文此处为一张截图）扫描单个镜像时的交互体验：输出可以是表格，也可以是 `VulnerabilityManifest` 的 JSON 格式。*

把镜像扫描带到命令行解锁了很多好用的场景。你可以在 CI 流水线里扫描一个 manifest 文件，并根据将要安装的容器中漏洞的数量与等级来标记或拒绝它。你也可以用 CLI 扫描单个镜像，并得到与集群内对象相同格式的 JSON 输出。

我们的集群内 agent 此前已支持扫描 Kubernetes 集群中的镜像。我们扩展了这项支持，把这些结果以 `VulnerabilityManifestSummary` 对象的形式在集群内暴露，并在相关联的 `VulnerabilityManifest` 对象中提供完整的 SBOM 与漏洞信息——包括每个容器的软件物料清单（SBOM），以及经 Kubescape relevancy engine 过滤后的输出。

```json
{
    "apiVersion": "spdx.softwarecomposition.kubescape.io/v1beta1",
    "kind": "VulnerabilityManifestSummary",
    "metadata": {
        "annotations": {
            "kubescape.io/image-id": "nginx@sha256:6926dd802f40e5e7257fded83e0d8030039642e4e10c4a98a6478e9c6fe06153",
            "kubescape.io/status": "",
            "kubescape.io/wlid": "wlid://cluster-docker-desktop/namespace-default/deployment-nginx-deployment",
            "kubescape.io/workload-container-name": "nginx"
        },
        "creationTimestamp": "2023-09-18T08:37:38Z",
        "labels": {
            "kubescape.io/context": "non-filtered",
            "kubescape.io/image-id": "nginx-sha256-6926dd802f40e5e7257fded83e0d8030039642e4e10c4a98a6",
            "kubescape.io/image-name": "nginx",
            "kubescape.io/workload-api-group": "apps",
            "kubescape.io/workload-api-version": "v1",
            "kubescape.io/workload-container-name": "nginx",
            "kubescape.io/workload-kind": "Deployment",
            "kubescape.io/workload-name": "nginx-deployment",
            "kubescape.io/workload-namespace": "default"
        },
        "name": "Deployment-nginx-deployment-nginx",
        "namespace": "default",
        "resourceVersion": "1",
        "uid": "3aea854d-8eea-4b8b-8a99-6472d3bc0521"
    },
    "spec": {
        "severities": {
            "critical": {
                "all": 0,
                "relevant": 0
            },
            "high": {
                "all": 4,
                "relevant": 0
            },
            "low": {
                "all": 4,
                "relevant": 0
            },
            "medium": {
                "all": 23,
                "relevant": 0
            },
            "negligible": {
                "all": 72,
                "relevant": 0
            },
            "unknown": {
                "all": 10,
                "relevant": 0
            }
        },
        "vulnerabilitiesRef": {
            "all": {
                "kind": "vulnerabilitymanifests",
                "name": "nginx-e06153",
                "namespace": "default"
            },
            "relevant": {
                "kind": "",
                "name": "",
                "namespace": ""
            }
        }
    },
    "status": {}
}
```

### 新的扫描模式

我们引入了新的集群概览/基线安全扫描：它执行一些关键安全检查，然后展示有多少资源拥有某些权限。你可以据此设置风险接受规则，允许那些你刻意安装或配置的东西。

例如，集群里的恶意软件常常会尝试创建一个 cluster admin 角色，或一个权限接近它的角色。用 Kubescape 的基线扫描，你可以识别出自己安装的哪些角色本就该有这些权限，然后在配置偏离安全基线时轻松看到或被通知。

如果你想预览这个新的安全扫描模式，把 Kubescape 升级到最新版本（2.9.x）并试试 `kubescape scan --view=security`。

这个扫描将在接下来几周内成为 `kubescape scan` 的默认行为。要使用之前的默认行为，可以运行 `kubescape scan framework allcontrols,nsa,mitre`。

*（原文此处为一张截图）新的 overview 安全扫描：用 Kubescape 的风险接受功能把所有评分降到 0，那么任何高于 0 的地方就是值得调查的问题。*

> 💡 **译注**：为什么「把评分压到 0」是个可行的运维模式？因为安全扫描的噪声主要来自「我们知道它存在、也接受它」的配置——比如监控 agent 需要 hostPath、日志采集器需要 privileged。风险接受规则把这些已知项显式登记下来，评分基准就变成了「除已接受项之外是否还有偏差」。这样告警信噪比才够高，否则团队会在几百条恒定的告警里把整个扫描关掉。

### 监控与告警增强

现在集群里有了关于环境配置与漏洞状态的数据，我们可以通过 Prometheus 把它暴露出来。我们出色的 LFX mentorship 学生 [Tejas Jamdade](https://github.com/0xt3j4s) 与 [Yash Raj Singh](https://github.com/yrs147) 构建了一个 Prometheus exporter 和若干看板。你可以按 workload、namespace 或 cluster 层级查看控制项失败与漏洞，也可以配置 [Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/)，在安全问题超过可配置阈值时通知你。

下图示意 3.0 里的数据路径——扫描结果先落成集群内资源，再由 exporter 转成指标：

{{< figure src="/images/posts/cncf/602-introducing-kubescape-3-0/01-incluster-scan-flow.svg" caption="Kubescape 3.0 的集群内数据路径：CLI 或集群内 agent 产出扫描结果，以 CRD 形式存储，再由 Prometheus exporter 暴露指标并接 Alertmanager 告警。" >}}

### 第三方集群数据服务

良好的安全实践是把集群的安全信息存到该集群之外，这样在遭到攻击时它不会被篡改。

作为 CNCF 项目对厂商中立的承诺，我们更新了把数据提交到采集集群之外的支持。以前这个功能与 Kubescape 创建者运营的服务紧密耦合。在 Kubescape 3.0 中，我们完整记录了运营一个 Kubescape 兼容服务所需的 API，并允许把数据提交到任何运行兼容服务的 URL。

### 基于 capabilities 的集群内安装

有了这些新的集群内能力，我们让它们在 Helm chart 里可以方便地开启与关闭。现在你可以在 `values` 中配置配置扫描、漏洞扫描、relevancy 和 node scanner。

```yaml
capabilities:
  relevancy: enable
  configurationScan: enable
  continuousScan: disable
  vulnerabilityScan: enable
  nodeScan: enable
```

### 其他新功能

- 使用 [distroless](https://github.com/GoogleContainerTools/distroless) 基础镜像以增强安全性
- 新的 eBPF 引擎，降低资源消耗并提升内核兼容性
- 实验性支持[给容器镜像打补丁](https://github.com/kubescape/kubescape/pull/1332)（感谢 LFX mentorship 学生 [Anubhav Gupta](https://github.com/anubhav06)）
- 更好的颜色与表格输出（感谢贡献者 [Anant Vijay](https://github.com/XDRAGON2002)）
- 改进空扫描与扫描已删除资源的行为

## Kubescape 3.1 及之后

我们当然还没做完！今年剩下的时间里，我们会完成合规与漏洞扫描的 roadmap，包括一个集群内 UI，用于更好地可视化已保存的结果。

*（原文此处为一张截图）集群内 UI 的进行中预览：最终 UI 大概会大不一样（也会好得多！）*

## 加入 Kubescape 社区

我们欢迎你的反馈与改进建议。我们在 Zoom 上举行[社区会议](https://kubescape.io/project/community/#monthly-meeting)，每月第一个周二 14:00 GMT。

感谢所有贡献者！查看我们的 [CONTRIBUTING](https://github.com/kubescape/kubescape/blob/master/CONTRIBUTING.md) 文件，了解如何加入他们。

- 欢迎从 [good first issue 列表](https://github.com/kubescape/kubescape/issues?q=is%3Aissue+is%3Aopen+label%3A%22open+for+contribution%22)里挑一个任务，并提出设计方案
- [开一个 issue](https://github.com/kubescape/kubescape/issues/new/choose)：我们的目标是在 48 小时内响应所有 issue
- [加入 CNCF Slack](https://slack.cncf.io/)，然后来我们的 [users](https://cloud-native.slack.com/archives/C04EY3ZF9GE) 或 [developers](https://cloud-native.slack.com/archives/C04GY6H082K) 频道
- 别忘了给我们的[仓库](https://github.com/kubescape/kubescape)点个 star：这对我们意义重大！

Kubescape 项目遵循 [CNCF 行为准则](https://github.com/cncf/foundation/blob/master/code-of-conduct.md)。

## 关注后续

接下来几周我们会发布更多详细文章，介绍 Kubescape 3.0 的新功能。敬请关注！

## 总结

- **这次发布的实质是数据主权的回归**：扫描结果从「只能送往厂商 SaaS」变成集群内的 CRD，团队可以用 `kubectl`、GitOps、备份策略等既有手段管理安全数据。
- **三级粒度的 Prometheus 指标是接进现有可观测性栈的关键**：workload / namespace / cluster 三个层级意味着既能做全局趋势，也能定位到具体 Deployment。
- **CLI 漏洞扫描是唯一能进 CI 的能力**：在流水线里扫描 manifest 并按漏洞等级拒绝，把安全左移落到实处，而不是等到运行时才被告知。
- **capabilities 开关降低了升级风险**：不需要集群内漏洞扫描的团队可以只开 `configurationScan`，不必为了一个功能把整套 agent 都装进集群。
- 注意边界：3.0 是**预览版**（preview release），部分能力仍在补齐；「发往任意兼容服务」依赖第三方实现该 API，而不是自动兼容所有后端。
- 一句话：Kubescape 3.0 把「安全数据存在哪儿」这个架构问题，从厂商手里交回给了集群。
