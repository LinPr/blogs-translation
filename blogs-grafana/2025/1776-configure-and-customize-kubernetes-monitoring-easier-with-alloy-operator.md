# 用 Alloy Operator 更轻松地配置与定制 Kubernetes Monitoring

> 原文标题：Configure and customize Kubernetes Monitoring easier with Alloy Operator
> 原文链接：https://grafana.com/blog/configure-and-customize-kubernetes-monitoring-easier-with-alloy-operator/
> 发布日期：2025-06-18

---


## 核心要点

- 于是为 Kubernetes Monitoring Helm chart 的 3.0 版本创建了 Alloy Operator 及其 Helm chart
- 在 3.0 版本中，tail sampling 变得只需在你 otlp 类型的 destination 中启用即可
- 在 3.0 之前，这需要配置 Kubernetes Monitoring Helm chart 与至少一个或多个额外 Alloy 实例之间的复杂交互
- 1. 创建该对象所需的组件（例如文件系统访问、权限，或读取 secret 的能力） 2. 对该 Alloy 对象及其组件执行 Helm install
- 下图展示了截至 3.0 已安装的所有可用 Alloy 对象

## 导读

如果你能直接告诉 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=configure-and-customize-kubernetes-monitoring-easier-with-alloy-operator&plcmt=in-text) 你想要什么，系统就按你的选择去配置 collector，会怎么样？我们也这么想过——想得够多，于是为 [Kubernetes Monitoring Helm chart](https://github.com/grafana/k8s-monitoring-helm/tree/main/charts/k8s-monitoring) 的 3.0 版本创建了 [Alloy Operator](https://github.com/grafana/alloy-operator) 及其 [Helm chart](https://github.com/grafana/alloy-operator/tree/main/charts/alloy-operator)。（全文分 6 个小节展开。）

---

我们很高兴分享：新的 Kubernetes Monitoring Helm chart 现已可用，它通过 Alloy Operator 引入了一种动态建立遥测数据采集的方式。本文会看看我们为什么要做这个改动，以及它如何让配置与定制变得更贴合你的需求。

## 为什么要改？

先谈谈我们最初为什么要创建 Alloy Operator：

- Helm chart 的主 `values.yaml` 文件太庞大了。在 1.6 版本里有将近 3,000 行代码，想找到你关心的那几行简直令人望而生畏。即便在 2.0 版本，71% 的 values 文件都是 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=configure-and-customize-kubernetes-monitoring-easier-with-alloy-operator&plcmt=in-text) 的字段。
- 每个 Alloy 实例都需要一个 Helm 子 chart。Helm 对子 chart 的处理有限制：你想传给子 chart values 的任何修改，都必须在父级 `values.yaml` 中定义。而 `values.yaml` 文件本身不会"自行模板化"。结果不仅代码量大，而且其中相当一部分取决于你的配置、某些用户永远用不到。
- 我们有新特性要引入，那意味着又一个 Helm chart。除此之外，未来还会有新的 Alloy 实例。

## 动态的"特性影响力"

Alloy Operator 还能依据 Kubernetes Monitoring Helm chart 的指令，动态配置传统的 Alloy 对象。当你选择要启用的特性时，Alloy Operator 会配置相应的 Alloy collector 及其依赖。依赖可能是特定权限、端口、环境变量等等。

例如，如果你启用 [Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=configure-and-customize-kubernetes-monitoring-easier-with-alloy-operator&plcmt=in-text) 特性，`alloy-receiver` 实例就会自动打开对应 receiver 所需的端口。

```yaml
# Set by you:
applicationObservability:
 enabled: true
 receivers:
  zipkin:
   enabled: true
   port: 9411

# Automatically set by the Alloy Operator:
alloy-receiver:
 alloy:
  extraPorts:
   - name: zipkin
     port: 9411
     targetPort: 9411
     protocol: TCP
```

我们计划在更多地方实现"启用并配置特性即自动配置你的 Alloy 实例"。

## Tail sampling 现已可用

我们很自豪地宣布，在 3.0 版本中，[tail sampling](https://github.com/grafana/k8s-monitoring-helm/blob/main/charts/k8s-monitoring/docs/destinations/otlp.md#tail-sampling) 变得只需在你 `otlp` 类型的 destination 中启用即可。在 3.0 之前，这需要配置 Kubernetes Monitoring Helm chart 与至少一个或多个额外 Alloy 实例之间的复杂交互。Tail sampling 允许用多种策略对 trace 进行"采样"。常见选项包括按百分比、状态码或 span 属性过滤。Tail sampling 在 destinations 下启用：

```yaml
destinations:
 - name: tempo
   type: otlp
   url: tempo.tempo.svc:4317
   traces: {enabled: true}
   processors:
     tailSampling:
       enabled: true
```

这会自动部署所需的额外 Alloy 实例，在你原本要投递到的目标之前正确应用 tail sampling 策略。没有 Alloy Operator，这种动态部署 Alloy 是不可能的。

## Alloy Operator 如何工作

Alloy Operator 是一个基于 Helm、占用很小的 operator，用 [Operator SDK](https://sdk.operatorframework.io/docs/building-operators/helm/) 创建。它不需要你提供一个 Alloy 实例加一个 Helm chart，而是作用于 `kind: Alloy` 对象。当 Kubernetes Monitoring Helm chart 把一个 Alloy 对象部署到集群时，Alloy Operator 会：

1. 创建该对象所需的组件（例如文件系统访问、权限，或读取 secret 的能力）
2. 对该 Alloy 对象及其组件执行 Helm install

要查看装了什么，可以用 `Helm list` 命令。下图展示了截至 3.0 已安装的所有可用 Alloy 对象。

## Helm chart 3.0：与之前相同的最佳实践

Helm chart 3.0 遵循与之前版本相同的最佳实践，并确保[封装（encapsulation）](https://www.twingate.com/blog/glossary/Encapsulation)以维持模块化与安全性。这意味着每个对象——无论是 Alloy、Node Exporter 还是 cAdvisor——都被限制在它履行功能所需的权限范围内。

### 从 Helm chart v1 升级

尽管有这些变化，我们仍尽力让迁移尽可能简单。v1 的大多数设置会直接映射到 v2 中的某个设置。此外，你可以参考[迁移指南](https://github.com/grafana/k8s-monitoring-helm/blob/main/charts/k8s-monitoring/docs/Migration.md)了解做法。我们还在构建一个[迁移工具](https://grafana.github.io/k8s-monitoring-helm-migrator/)，它应当能接收你的 v1 `values.yaml` 文件并返回合法的 v3 `values.yaml` 文件。

### 从 Helm chart v2.x 升级

Alloy Operator 需要使用新的 Alloy CRD，而该 CRD 只会在全新安装时被应用。升级时，你必须先部署 CRD。Kubernetes Monitoring Helm chart 会检测是否需要该 CRD，并打印出 CRD 的安装位置。或者，你也可以从 [Alloy Operator releases](https://github.com/grafana/alloy-operator/releases) 下载 CRD manifest，用 `kubectl` 应用。

## 反馈

我们很想听到你的声音！[Kubernetes Monitoring Helm chart](https://github.com/grafana/k8s-monitoring-helm/tree/main/charts/k8s-monitoring) 的所有改动以及 Alloy Operator 的创建，都源于我们从出色社区听到的反馈与评论。如果你在用这个 Helm chart，请告诉我们你的想法。我们依靠反馈与贡献推动开发。来 Grafana 公开 Slack 的 #kubernetes 频道找我们，或参加我们的 [k8s-monitoring Helm chart office hours](https://github.com/grafana/k8s-monitoring-helm#office-hours)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图对比 2.x 与 3.0 的架构差异：

```
 【2.x：静态生成】                        【3.0：Operator 动态编排】
 Helm chart（巨大 values.yaml）           Helm chart（声明「要什么特性」）
        │                                        │
        │ 渲染出全部子 chart                      │ 创建 kind: Alloy 对象
        │ （用不到的也渲染）                      ▼
        ▼                                  ┌──────────────────────┐
 ┌──────────────┐                          │  Alloy Operator      │
 │ Alloy 实例 A │                          │  （Operator SDK 构建）│
 │ Alloy 实例 B │                          └──────────┬───────────┘
 │ Alloy 实例 C │                                     │ 按需
 └──────────────┘                          ┌──────────┴───────────┐
                                           ▼          ▼           ▼
 问题：                                   只装你启用的：          自动创建依赖：
 · values.yaml ~3000 行                    · alloy-receiver       · 权限 / RBAC
 · 71% 是 Alloy 字段                       · alloy-logs           · 端口
 · 新增特性 = 又一个 chart                  · tail-sampling        · 环境变量
                                           · （仅启用时）          · secret 读取权限
```

> 💡 **译注**：本文的核心痛点是 **Helm 的 `values.yaml` 不会自行模板化**。这句话的意思是：Helm 的 values 是纯静态 YAML，没法在 values 内部写条件判断或引用；而子 chart 又必须由父 chart 的 values 完整定义。所以"按需渲染"在 Helm 里做不到——想要只装一部分组件，就得在父级 values 里把所有可能组合写出来，这就是 3000 行的来源。Operator 通过"监听 CRD 对象再按需创建资源"绕开了这个限制。

> 💡 **译注**：tail sampling 是**尾部采样**——它必须先看完整条 trace 才能决定是否保留（例如"只保留有错误的 trace"或"保留耗时超过 1s 的 trace"）。这意味着采样器必须自己先接收、缓冲全部数据，再决定丢弃。所以"需要额外 Alloy 实例"不是设计缺陷，而是 tail sampling 的本质要求：采样点必须集中，且需要有缓冲与等待窗口。

> 💡 **译注**：`kind: Alloy` 是 CRD（Custom Resource Definition）自定义资源。注意升级路径的差异：**全新安装**会自动应用 CRD，但**升级**时 CRD 必须手动先部署。这是所有基于 CRD 的 Operator 的通用坑——Helm 的 `upgrade` 不会安装 CRD（历史上 Helm 有意如此，避免误删 CRD 导致数据丢失）。

> 💡 **译注**："每个对象被限制在履行功能所需的权限内"是这条架构改动最重要的安全收益。此前一个巨大的 Alloy 实例往往拥有宽泛权限（读所有 secret、访问所有 namespace）；现在按对象拆分后，日志采集器只需要读 Pod 日志，receiver 只需要监听端口。这是**最小权限原则**在采集层落地的实际方式。

---

## 总结

**关键结论**

- 于是为 Kubernetes Monitoring Helm chart 的 3.0 版本创建了 Alloy Operator 及其 Helm chart
- 在 3.0 版本中，tail sampling 变得只需在你 otlp 类型的 destination 中启用即可
- 在 3.0 之前，这需要配置 Kubernetes Monitoring Helm chart 与至少一个或多个额外 Alloy 实例之间的复杂交互

**行文脉络**

- 为什么要改？
- 动态的"特性影响力"
- Tail sampling 现已可用
- Alloy Operator 如何工作
- Helm chart 3.0：与之前相同的最佳实践
- 反馈

*（本段由正文结构与核心要点自动整理。）*
