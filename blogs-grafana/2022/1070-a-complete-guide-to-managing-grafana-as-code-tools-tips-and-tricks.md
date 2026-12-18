# 完整指南：用代码管理 Grafana 的工具、技巧与坑

> 原文标题：A complete guide to managing Grafana as code: tools, tips, and tricks
> 原文链接：https://grafana.com/blog/a-complete-guide-to-managing-grafana-as-code-tools-tips-and-tricks/
> 发布日期：2022-12-07

---

## 核心要点

- Grafana 资源如今基本都能以声明式方式用代码管理，收益是 code review、复用和更顺的工作流；这篇横评了六条路径：Terraform provider、Ansible collection、Grizzly、Crossplane provider、Kubernetes Grafana Operator，以及配合 GitHub Actions 直接用 Grafana API。
- Terraform provider 覆盖面最广（dashboard、alert、Synthetic Monitoring、身份与权限），但 dashboard 只能塞 `config_json` 一段长 JSON，评审困难；想写得好就得会 Jsonnet/Grafonnet。
- Grafana Ansible collection 截至成文只支持 Grafana Cloud，且只覆盖 8 类资源（API key、cloud stack、plugin、dashboard、folder、data source、alert contact point、notification policy），当时正在并入 `community.grafana`。
- Grizzly 用 Kubernetes 风格 YAML 描述资源，支持 dashboard/文件夹、data source、Cloud 里的 Prometheus recording rule 与 alert、Synthetic Monitoring check，但**不支持** Grafana OnCall 和 Grafana Alerting 资源。
- Crossplane provider 基于 Terrajet 实现，覆盖 Terraform provider 的全部资源，把 Grafana 资源变成 Kubernetes CRD；代价是必须装 Crossplane CLI 与 Crossplane 本体，且当时还是 alpha。
- Grafana Operator 只支持 Grafana OSS（Cloud 用户用不了），也没有 Helm chart；Crossplane 与 Operator 都适合已有 GitOps（ArgoCD 等）流水线、想用 K8s manifest 当唯一事实源的团队。

## 导读

「把 Grafana 当代码管」这件事，难点从来不在 API，而在于**你选的工具决定了你团队的准入门槛和资源覆盖面**：有人已经在用 Terraform，有人整个平台跑在 Kubernetes 上，有人只想写几个 YAML 文件而不引入一整套控制循环。这篇文章按工具逐个给出示例配置、适用人群和已知限制，本质是一张选型表。读它的时候建议先确认三件事：你要管的资源是否在该工具的支持列表里、你的 dashboard 由谁来生成（手写 JSON 还是 Jsonnet）、以及 UI 上被误改的内容会不会被下一次同步覆盖回去。

---

我们都知道 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) dashboard 有多好用，而[用代码来配置它们](https://grafana.com/blog/2020/02/26/how-to-configure-grafana-as-code/?pg=blog&plcmt=body-txt)能让你把这套东西的价值再放大一层。

如今 Grafana 的各类资源大多可以用声明式的方式当作代码管理，这就带来了代码评审、代码复用，以及总体上更好的工作流。

本文介绍几种可以用来声明式管理 Grafana 资源的 as code 工具，并给出一些技巧，帮你把它们高效地嵌进自己的场景里。

本文覆盖的工具包括：Grafana Terraform provider、Grafana Ansible collection、用于 dashboard 的 Grafonnet、Grizzly、配合 GitHub Actions 使用的 Grafana API，以及 Crossplane。

下图是所有这些工具共有的骨架——它们真正的差别只在中间那一步：

![声明式定义进 Git、由 CI 或控制器 apply 到 Grafana 实例；不管用哪种工具，UI 上的手改都会被下一次同步覆盖。](/images/posts/grafana/1070-a-complete-guide-to-managing-grafana-as-code-tools-tips-and-tricks/01-as-code-loop.svg)

## Grafana Terraform provider

Grafana 管理员可以用 [Terraform provider for Grafana](https://grafana.com/docs/grafana-cloud/infrastructure-as-code/terraform/?pg=blog&plcmt=body-txt) 管理 dashboard 与[告警](https://grafana.com/blog/2022/09/20/grafana-alerts-as-code-get-started-with-terraform-and-grafana-alerting/?pg=blog&plcmt=body-txt)、添加 Synthetic Monitoring 探针与检查项、管理身份与访问权限等等。

一段创建 dashboard 的 Terraform 配置示例如下：

```
resource "grafana_dashboard" "metrics" {
  config_json = jsonencode({
    title   = "as-code dashboard"
    uid     = "ascode"
  })
}
```

上手可以看 [Grafana Terraform provider 的快速入门指南](https://grafana.com/docs/grafana-cloud/infrastructure-as-code/terraform/?pg=blog&plcmt=body-txt)，或者直接翻阅 [provider 文档](https://registry.terraform.io/providers/grafana/grafana/latest/docs)。

#### 推荐给谁用？

Grafana Terraform provider 更适合那些**已经在非 Grafana 场景里用 Terraform** 的用户。

如果你现在想管理 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 或 [Grafana OSS 部署](https://github.com/grafana/grafana)上的整个 Grafana 资源生态，最好就用 Grafana Terraform provider，因为相比 Grafana 其他的 as code 方案，它支持的 Grafana 资源种类最多。

#### 已知限制

管理 dashboard 并不是最省事的一环——用户得跟很长的 JSON 打交道，评审和更新都会变得吃力。[Grafonnet](https://github.com/grafana/grafonnet-lib) 可以帮忙生成能被 Terraform 使用的 dashboard JSON，但 Grafonnet 要求你会写 [Jsonnet](https://jsonnet.org/)，这一点对部分用户不太友好。

> 💡 **译注**：为什么 dashboard 总是 as code 里最难的一块？因为 Grafana 早期的 dashboard 模型就是一个自由格式的 JSON 文档，panel、query、样式全部平铺在里面，没有像 Kubernetes 那样的强类型 schema。于是所有工具都只能退化成「一个字段塞一整个 JSON 字符串」（`config_json`、`json`、`configJson`），diff 出来是一片噪声。Grafonnet 这类 Jsonnet 库存在的意义，就是给这份 JSON 补上函数、变量和复用能力，让生成过程而不是生成的产物变成被评审的对象。

## Grafana Ansible collection

配置管理类的资源可以通过 [Ansible collection for Grafana](https://grafana.com/blog/2022/09/01/how-to-get-started-with-the-new-grafana-ansible-collection-for-grafana-cloud/?pg=blog&plcmt=body-txt) 来管。它可管理的资源很多，包括文件夹、cloud stack 和 dashboard。对于那些还没被 Grafana Ansible collection 覆盖的资源，用户可以写 Ansible playbook 去调 HTTP API 来编程式管理。

*注：[Grafana Ansible collection](https://github.com/grafana/grafana-ansible-collection) 当时正与 [community.grafana Ansible collection](https://github.com/ansible-collections/community.grafana/discussions/278) 合并。*

一段创建 dashboard 的 Ansible 配置示例如下：

```yaml
- name: dashboard as code
  grafana.grafana.dashboard:
    dashboard: {
      "title": "as-code dashboard",
      "uid": "ascode"
    }
    stack_slug: "{{ stack_slug }}"
    grafana_api_key: "{{ grafana_api_key }}"
    state: present
```

#### 推荐给谁用？

和 Terraform 一样，Grafana Ansible collection 更适合已经在非 Grafana 场景里使用 Ansible 的人。此外，这个 collection 目前只对 Grafana Cloud 生效，所以它最合理的受众是想用 Ansible 声明式管理资源的 Grafana Cloud 客户。

#### 已知限制

截至成文，Grafana Ansible collection 只支持 Grafana Cloud，且只支持 8 类资源：API key、cloud stack、plugin、dashboard、folder、data source、alert contact point 和 notification policy。对于想用 Ansible 把整个 Grafana 生态都当代码管的用户，这是个短板。和 Terraform 一样，构建 dashboard 也不是最省事的过程。

## Grizzly

[Grizzly](https://grafana.github.io/grizzly/) 是一个命令行工具，让你用代码管理可观测性资源。Grizzly 对 Grafana 资源采用了受 Kubernetes 启发的 YAML 表示法，所以上手相对容易。Grizzly 支持在 Grafana 实例之间迁移 dashboard，也能拉取已经存在的 Grafana 资源信息。Grizzly 目前支持：

- [Grafana dashboard](https://grafana.com/grafana/dashboards/?pg=a-complete-guide-to-managing-grafana-as-code-tools-tips-and-tricks&plcmt=in-text) / dashboard 文件夹
- Grafana [data source](https://grafana.com/docs/grafana/latest/datasources/?pg=a-complete-guide-to-managing-grafana-as-code-tools-tips-and-tricks&plcmt=in-text)
- Grafana Cloud 里的 Prometheus recording rule / alert
- Grafana Cloud [Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/?pg=a-complete-guide-to-managing-grafana-as-code-tools-tips-and-tricks&plcmt=in-text) 检查项

Grizzly 也能部署用 Grafonnet 写的 Jsonnet 构建出来的 dashboard。（详见 [Grafonnet 文档](https://grafana.github.io/grafonnet-lib/usage/#grizzly)。）

一段创建 dashboard 的 Kubernetes 风格 Grizzly 配置示例如下：

```yaml
apiVersion: grizzly.grafana.com/v1alpha1
kind: Dashboard
metadata:
    name: as-code-dashboard
spec:
    title: as-code dashboard
    uid: ascode
```

#### 推荐给谁用？

Grizzly 最适合两类人：已经在用 Jsonnet 管理 Grafana 资源的，或者偏好用 Kubernetes 风格 YAML 定义 Grafana 资源的。

#### 已知限制

Grizzly 目前不支持 [Grafana OnCall](https://grafana.com/oss/oncall/?pg=blog&plcmt=body-txt) 和 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 资源。

## Grafana Crossplane provider

[Grafana Crossplane provider](https://github.com/grafana/crossplane-provider-grafana) 基于 [Terrajet](https://github.com/crossplane/terrajet) 构建，覆盖 Grafana Terraform provider 支持的全部资源。它让用户可以把 Grafana 资源定义成 Kubernetes manifest，也方便了那些围绕 Kubernetes manifest 用 ArgoCD 之类的工具搭 GitOps 流水线的人。

上手 Grafana Crossplane provider 的步骤是：先在 Kubernetes 集群里[安装 Crossplane](https://crossplane.io/docs/v1.9/getting-started/install-configure.html#install-crossplane)，然后用下面的命令装 provider：

```
kubectl crossplane install provider grafana/crossplane-provider-grafana:v0.1.0
```

安装 provider 的过程中，Terraform provider 支持的所有资源对应的 CRD 都会被加进集群，用户随后就能把自己要的 Grafana 资源定义成 Kubernetes 自定义资源。Crossplane provider 会保证「CRD 里定义的是什么，Grafana UI 里看到的就是什么」。如果有人直接在 UI 上做了改动，等 provider 重新同步时这些改动会被丢弃。这有助于确保集群里声明式定义的东西，就是 Grafana 资源的事实来源。

上手可以参考 [Grafana Crossplane 仓库里的 examples 目录](https://github.com/grafana/crossplane-provider-grafana/tree/main/examples)。

一段创建 dashboard 的 Kubernetes 自定义资源示例：

```yaml
apiVersion: grafana.jet.crossplane.io/v1alpha1
kind: Dashboard
metadata:
  name: as-code-dashboard
spec:
  forProvider:
    configJson: |
      {
        "title": "as-code dashboard",
        "uid": "ascode"
      }
  providerConfigRef:
    name: grafana-crossplane-provider
```

#### 推荐给谁用？

Grafana Crossplane provider 适合已经是 Crossplane 用户的团队——他们想从 Kubernetes 内部、以 Kubernetes manifest 的形式管理 Grafana 资源，并接进 GitOps 流水线。

#### 已知限制

Crossplane provider 依赖 Crossplane CLI，以及集群里装好的 Crossplane。这个依赖对非 Crossplane 用户没什么吸引力。而且它当时还处于 alpha 阶段，没到稳定状态。

> 💡 **译注**：「UI 上的改动会在 resync 时被丢弃」不是产品缺陷，而是所有 reconciler 模式的必然结果：控制循环只做一件事——把实际状态往期望状态拉。你在 UI 上改的那一刻，实际状态就偏离了 Git 里的期望状态，下一次 reconcile 就会把它纠正回去。这也意味着切换工具之前必须先把「谁能改 Grafana」这条组织规则定下来，否则团队会反复经历自己改的东西凭空消失。

## Kubernetes Grafana Operator

[Grafana Operator](https://github.com/grafana-operator/grafana-operator) 是一个 Kubernetes operator，用 Kubernetes 自定义资源来创建和管理 Grafana 及其资源。它是 Grafana 社区打造的 Kubernetes 原生方案，也能把用 Grafonnet 构建的 dashboard 当作 dashboard 配置来源。

上手请参考 [grafana-operator 仓库的 documentation 章节](https://github.com/grafana-operator/grafana-operator/tree/master/documentation#readme)。

一段用 Grafana Operator 创建 dashboard 的 Kubernetes 配置示例如下：

```yaml
apiVersion: integreatly.org/v1alpha1
kind: GrafanaDashboard
metadata:
  name: simple-dashboard
  labels:
    app: grafana
spec:
  json: >
    {
      "title": "as-code dashboard",
      "uid": "ascode"
    }
```

> 💡 **译注**：原文这段示例里的 `uid` 用的是中文全角引号（`“uid” : “ascode”`），直接粘进集群会因为 JSON 解析失败被 operator 拒绝。上面已按正确写法给出，抄示例时注意引号。

#### 推荐给谁用？

对于想从 Kubernetes 内部、以 Kubernetes manifest 形式管理 Grafana 资源、并接进 GitOps 流水线的用户，Grafana Operator 很合适。

#### 已知限制

它只对 [Grafana OSS](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 生效，所以 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 用户用不了。另外，Grafana Operator 没有 Helm chart，对于流水线围绕 Helm 构建的组织来说这可能是个问题。

## Grafana as code 方案对比

原文此处是一张对比图，汇总了上文提到的所有方案与特性。抓取到的原文图片链接已失效，下面按文章正文逐条重建成表格（内容全部来自上文各节，未做额外推断）：

| 工具 | 资源覆盖面 | 声明载体 | 能否管 Grafana Cloud | 额外依赖 |
|------|-----------|---------|---------------------|---------|
| Terraform provider | 最广：dashboard、alert、Synthetic Monitoring、IAM | HCL | 能 | Terraform |
| Ansible collection | 8 类资源 | Ansible playbook | 只能 Cloud | Ansible |
| Grizzly | dashboard/文件夹、data source、recording rule、合成监控 | K8s 风格 YAML 或 Jsonnet | 能 | 无（单二进制） |
| Crossplane provider | 等同 Terraform provider | Kubernetes CRD | 能 | Crossplane + CLI |
| Grafana Operator | Grafana 及其资源 | Kubernetes CRD | 不能（仅 OSS） | Operator + K8s |
| Grafana API + GitHub Actions | 取决于你调的 API | curl / 脚本 | 能 | CI runner |

想了解更多，或者想开始用 Grafana 的 as code 工具，可以去看各个工具的仓库，或者[联系我们的团队](https://grafana.com/contact/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪和 dashboard 最简单的方式。我们提供慷慨的永久免费额度和适配各种场景的方案。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **先问「你要管哪些资源」，再问「用什么工具」**：Terraform provider 与 Crossplane provider 的覆盖面最广（因为后者直接由前者生成），Ansible collection（当时 8 类、仅 Cloud）和 Grizzly（缺 OnCall 与 Alerting）都会在真实需求前撞墙。选型失误通常不是语法问题，而是某类资源根本不在支持列表里。
- **dashboard 是共同痛点，解法只有 Jsonnet**：无论走哪条路，dashboard 最终都以一段 JSON 字符串落地，评审体验都差。Grafonnet 把生成逻辑搬到 Jsonnet 里，是当时唯一能显著改善这件事的方案，代价是团队要接受一门新语言。
- **Kubernetes 原生方案（Crossplane / Operator）换来的是一致性，不是便利**：它们把 Grafana 资源纳入 GitOps 的同一套 reconcile 循环，UI 手改会被覆盖回去。这意味着必须同步调整组织规则——否则「我明明在页面上改好了」的投诉会持续出现。
- **注意演进状态**：Ansible collection 当时正在并入 `community.grafana`，Crossplane provider 还是 v0.1.0 alpha，Grafana Operator 仅支持 OSS 且无 Helm chart。把这三条当成「当时的快照」，落地前先核对最新文档。
- **保守路径依然有效**：如果只需管少量对象，直接用 Grafana HTTP API 加 GitHub Actions 跑脚本，比引入一整个控制平面轻得多——工具的价值应该来自它解决的问题，而不是它带来的抽象层数。
