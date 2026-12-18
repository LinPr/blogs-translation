# 如何在 Kubernetes 中管理 Grafana 实例

> 原文标题：How to manage Grafana instances within Kubernetes
> 原文链接：https://grafana.com/blog/how-to-manage-grafana-instances-within-kubernetes/
> 发布日期：2024-01-26

---


## 核心要点

- 3. 社区与支持：operator 挂上 Grafana 旗帜后，为更聚焦、更协作的社区努力铺平道路，带来更好的文档、更多示例与更广的采用
- 4. 特性开发：与 Grafana 产品演进直接关联，确保 operator 保持在前沿，快速适配 Grafana Labs 发布的新特性与能力
- 1. 信任与可靠性：作为官方认可的组件，用户把 operator 集成进基础设施时会更有信心
- 1. 前往快速入门或深入官方文档
- Grafana Operator 确保可观测性基础设施的管理始终以代码为中心 —— 维持唯一事实来源、改善审计轨迹，并实现自动化、可靠、可扩展的部署

## 导读

如果你同时在使用 Grafana 与 Kubernetes，我们有令人兴奋的消息 —— Grafana Labs 将维护和管理 [Grafana Operator](https://github.com/grafana/grafana-operator)，这个开源 Kubernetes operator 帮你管理 Kubernetes 内外部的 Grafana 实例。这一重要举措不仅把 Grafana Operator 提升为官方支持的工具，也巩固了它作为「以代码方式管理 Grafana（Grafana as code）」标配的地位 —— 对热衷于采用 GitOps 原则的用户尤其如此。（全文分 5 个小节展开。）

---

## Grafana Operator 一览

给还不熟悉的人介绍一下：[Grafana Operator](https://github.com/grafana/grafana-operator) 是一个 Kubernetes operator，你可以用它从 Kubernetes 环境内部管理 Grafana 实例及其各类资源 —— dashboard、数据源与文件夹。它利用 Kubernetes 自定义资源定义（CRD）的能力，帮你以声明式方式描述 Grafana 实例与资源，就像你在 Kubernetes 中管理应用与服务那样。这使它非常适合 GitOps 工作流与版本受控的基础设施。

### 为什么这次移交很重要

把 Grafana Operator 迁到 Grafana Labs 官方旗下带来几个好处：

1. **信任与可靠性**：作为官方认可的组件，用户把 operator 集成进基础设施时会更有信心。
2. **无缝集成**：当 operator 与 Grafana Labs 团队之间只是内部握手时，与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-manage-grafana-instances-within-kubernetes&plcmt=in-text) 及其他 Grafana Labs 产品的兼容会变得更顺畅。
3. **社区与支持**：operator 挂上 Grafana 旗帜后，为更聚焦、更协作的社区努力铺平道路，带来更好的文档、更多示例与更广的采用。
4. **特性开发**：与 Grafana 产品演进直接关联，确保 operator 保持在前沿，快速适配 Grafana Labs 发布的新特性与能力。

## 用 Grafana Operator 拥抱 GitOps

GitOps 方法论的核心是把 Git 仓库当作定义与控制软件基础设施的唯一事实来源。随着 Grafana Operator 获得官方支持，用户可以通过把 Grafana 配置与应用 manifest 一起管理，充分拥抱 GitOps 实践。

设想这个场景：使用流行的 GitOps 持续部署工具 [ArgoCD](https://argoproj.github.io/cd/)，你可以把 Grafana dashboard 配置从 Git 仓库直接同步进 Kubernetes 集群 —— Grafana Operator 会让你的 Grafana 实例保持更新，无需人工干预。这不仅促进一致性与可靠性，也增强了协作与审计基础设施变更的能力。

## Grafana Operator 入门

要开始把 Grafana Operator 用于 Grafana Cloud 或本地 Grafana 实例，按以下步骤操作：

1. **快速安装**

在集群中安装 Grafana Operator 最快的方式是用 Helm。在终端中运行以下命令：


```
helm upgrade -i grafana-operator oci://ghcr.io/grafana/helm-charts/grafana-operator --version v5.6.0
```

这条命令用 Helm 从指定仓库拉取最新的 Grafana Operator chart 并安装到你的集群中。你也可以用上述命令中的 `–version` 属性指定特定版本。如果你想改动某些配置，翻一下 [Helm chart](https://github.com/grafana-operator/grafana-operator/tree/master/deploy/helm/grafana-operator) 的 `values.yaml` 看自定义选项。

其他安装方式请参考 [Grafana Operator 安装文档](https://grafana-operator.github.io/grafana-operator/docs/installation/)。

1. **前往快速入门或深入官方文档**

装好 operator 之后，就该开始用它了。无论你是动手型学习者，还是喜欢先弄清所有细节的人，我们都为你准备了资源：

- 看看这些[快速入门指南](https://grafana.com/docs/grafana-cloud/developer-resources/infrastructure-as-code/grafana-operator/?pg=how-to-manage-grafana-instances-within-kubernetes&plcmt=in-text)。这些指南非常适合理解 operator 如何融入你的工作流。

  - [这份指南](https://grafana.com/docs/grafana-cloud/developer-resources/infrastructure-as-code/grafana-operator/operator-dashboards-folders-datasources/?pg=how-to-manage-grafana-instances-within-kubernetes&plcmt=in-text)会带你走一遍如何在 Kubernetes 环境内设置数据源、创建 dashboard 与文件夹。
  - 想用基于 Git 的工作流管理 dashboard？也有一份[指南](https://grafana.com/docs/grafana-cloud/developer-resources/infrastructure-as-code/grafana-operator/manage-dashboards-argocd/?pg=how-to-manage-grafana-instances-within-kubernetes&plcmt=in-text)！你会学到如何把 Grafana Operator 与 ArgoCD 之类的工具配合使用，让 dashboard 保持同步。
- 如果你希望完整了解能力与设置，[Grafana Operator 官方文档](https://grafana-operator.github.io/grafana-operator/docs/)是去处。它包含你需要了解的一切，从基础配置到更高级的配置与示例。

## 简化「Grafana as code」的工作

经过这次移交，Grafana Operator 成为「Grafana as code」工具箱中的一件核心工具 —— 与我们支持的 [Terraform](https://registry.terraform.io/providers/grafana/grafana/latest) 和 [Ansible](https://docs.ansible.com/ansible/latest/collections/grafana/grafana/) 等工具并列。作为 Kubernetes 原生方案，operator 非常适合已经使用 Kubernetes 资源的生态，为通过熟悉的 Kubernetes manifest 管理 Grafana 提供自然且高效的途径。

下图把这几种「Grafana as code」路径的差异摆在一起：

```
  ┌──────────────┬──────────────────────┬─────────────────────────┐
  │  工具         │  作用对象             │  适用场景                │
  ├──────────────┼──────────────────────┼─────────────────────────┤
  │ Terraform    │  Grafana HTTP API    │ 多云/混合环境，统一 IaC  │
  │ Ansible      │  Grafana HTTP API    │ 配置管理与批量下发        │
  │ Operator     │  Kubernetes CRD      │ 已在 K8s 上跑，GitOps    │
  └──────────────┴──────────────────────┴─────────────────────────┘
                             │
                             ▼
  Git 仓库（唯一事实来源）
     │
     │  ArgoCD 同步
     ▼
  ┌──────────────────────────────┐    reconcile    ┌────────────────┐
  │  K8s CRD：Grafana / Dashboard │───────────────▶│ Grafana 实例    │
  │          / DataSource        │                 │ (Cloud 或自建)  │
  └──────────────────────────────┘                 └────────────────┘
```

三者并不互斥：很多团队会用 Terraform 管理实例与权限，用 Operator 管理随应用一起发布的 dashboard。

## 展望未来

Grafana Operator 现在盖上了 Grafana Labs 官方印章，用户可以期待更紧密的集成、更强健的特性，以及一个不断壮大的贡献者社区 —— 大家共同努力，让 Grafana 资源的管理尽可能顺畅省力。

无论你是想简化运维的 DevOps 工程师、专注通过受控部署保障可靠性的 SRE，还是拥抱 GitOps 原则的基础设施架构师，Grafana Operator 都是你可观测性工具箱中必不可少的一员。

[Grafana Operator](https://github.com/grafana/grafana-operator) 确保可观测性基础设施的管理始终以代码为中心 —— 维持唯一事实来源、改善审计轨迹，并实现自动化、可靠、可扩展的部署。拥抱 Grafana Operator，为你的 Grafana 资源用上 GitOps 的力量。

> 💡 **译注**：Kubernetes Operator 的本质是「把运维知识写成控制器」—— 它持续对比「期望状态（CRD 声明）」与「实际状态」，并自动收敛两者，这个循环称为 reconcile。因此 Operator 带来的不只是「用 YAML 代替点击」，还包含持续纠偏：有人手动改坏了 Grafana 里的 dashboard，下一轮 reconcile 会把它改回 Git 里的版本。这也是它与 Terraform 的关键差别 —— Terraform 是「执行一次即结束」的 apply，Operator 则在集群里长期驻留。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 3. 社区与支持：operator 挂上 Grafana 旗帜后，为更聚焦、更协作的社区努力铺平道路，带来更好的文档、更多示例与更广的采用
- 4. 特性开发：与 Grafana 产品演进直接关联，确保 operator 保持在前沿，快速适配 Grafana Labs 发布的新特性与能力
- 1. 信任与可靠性：作为官方认可的组件，用户把 operator 集成进基础设施时会更有信心

**行文脉络**

- Grafana Operator 一览
- 用 Grafana Operator 拥抱 GitOps
- Grafana Operator 入门
- 简化「Grafana as code」的工作
- 展望未来

*（本段由正文结构与核心要点自动整理。）*
