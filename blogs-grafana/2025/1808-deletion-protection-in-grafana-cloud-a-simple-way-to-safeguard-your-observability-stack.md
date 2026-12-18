# Grafana Cloud 中的删除保护：保护你可观测性栈的简单方式

> 原文标题：Deletion protection in Grafana Cloud: a simple way to safeguard your observability stack
> 原文链接：https://grafana.com/blog/deletion-protection-in-grafana-cloud-a-simple-way-to-safeguard-your-observability-stack/
> 发布日期：2025-08-07

---


## 核心要点

- 从 provider 版本 v4.0.0 起，所有新创建的 Grafana Cloud stack 在 stack 资源中默认启用 delete_protection
- 当你从一个不支持删除保护的 provider 版本升级到支持的版本时，这种默认保护也会生效
- 为了保护你免于在 Grafana Cloud 中误删关键资源，我们引入了一个叫做删除保护（deletion protection）的特性
- 这意味着你必须显式禁用这层保护，之后 stack 才能被删除
- 删除保护在我们的基础设施即代码集成中得到完整支持：Terraform、Crossplane 与 Ansible

## 导读

我们都经历过那个"糟了"的瞬间。你按下 **Enter**，然后血都凉了，因为你意识到自己刚删掉了某个关键的东西。（全文分 4 个小节展开。）

---

对工程团队来说，这类灾难有很多形态。比如，你可能用了没有 `WHERE` 子句的 `DELETE` 语句去删数据库里的一行，结果把全部行都删了。

为了保护你免于在 Grafana Cloud 中误删关键资源，我们引入了一个叫做**[删除保护（deletion protection）](https://grafana.com/docs/grafana-cloud/developer-resources/api-reference/cloud-api/?pg=blog&plcmt=body-txt/#update-stack)**的特性。本文中我们会更仔细地看看删除保护是什么、如何启用、以及如何把它整合进你的基础设施即代码（infrastructure as code）工作流。

## Grafana Cloud 中的删除保护是什么？

删除保护是一项防护措施，用来阻止对你的 Grafana Cloud stack 的意外移除——stack 指的是你 Grafana Cloud 账号内使用的所有托管可观测性解决方案。

一旦启用，它就会在多个渠道上阻止删除尝试，包括：

- [Grafana Cloud UI（通过 grafana.com）](https://grafana.com/auth/sign-in?pg=deletion-protection-in-grafana-cloud-a-simple-way-to-safeguard-your-observability-stack&plcmt=in-text)
- [Grafana Terraform provider](https://github.com/grafana/terraform-provider-grafana)
- [Grafana Crossplane provider](https://github.com/grafana/crossplane-provider-grafana)
- [Grafana Ansible collection](https://github.com/grafana/grafana-ansible-collection)

如果一个 stack 受到保护，那么任何删除尝试都会被明确拒绝，直到删除保护被手动禁用。例如，如果你通过 UI 启用了删除保护，那么 Terraform 会拒绝删除 stack，除非你先显式移除这层保护。

## 如何启用删除保护

从上个月开始，所有新创建的 Grafana Cloud stack 在通过 [grafana.com](https://grafana.com/?pg=blog&plcmt=body-txt)、以及受支持版本的 Terraform、Crossplane 与 Ansible 创建时，都会**默认启用**删除保护。

这意味着你必须显式禁用这层保护，之后 stack 才能被删除。

要手动开关删除保护，你有几种方式：

- **使用 Grafana Cloud UI**：进入你的 stack 设置，勾选删除保护复选框以启用。取消勾选以禁用。
- **使用 Grafana Cloud API**：用 [Cloud API](https://grafana.com/docs/grafana-cloud/developer-resources/api-reference/cloud-api/?pg=blog&plcmt=body-txt/#update-stack) 发一个 `GET` 请求，并更新 `deleteProtection` 属性的值。值为 `true` 启用该特性，为 `false` 则禁用。
- **使用下面描述的某一种基础设施即代码方式**。

## 删除保护：基础设施即代码支持

在 Grafana Labs，我们相信自动化对于可观测性工作流获得健壮、可预测、可靠的结果是必不可少的。Grafana Cloud 通过提供若干工具与集成来支持基础设施即代码，让你能用代码以声明式方式管理与供给 Grafana 资源。

删除保护在我们的基础设施即代码集成中得到完整支持：[Terraform](https://grafana.com/docs/grafana-cloud/developer-resources/infrastructure-as-code/terraform/?pg=blog&plcmt=body-txt)、[Crossplane](https://grafana.com/docs/grafana-cloud/developer-resources/infrastructure-as-code/?pg=blog&plcmt=body-txt/#grafana-crossplane-provider) 与 [Ansible](https://grafana.com/docs/grafana-cloud/developer-resources/infrastructure-as-code/?pg=blog&plcmt=body-txt/#grafana-ansible-collection)。

### Terraform 支持

从 provider 版本 [v4.0.0](https://github.com/grafana/terraform-provider-grafana/releases/tag/v4.0.0) 起，所有新创建的 Grafana Cloud stack 在 stack 资源中默认启用 `delete_protection`。

```hcl
resource "grafana_cloud_stack" "my_stack" {
  provider = grafana.cloud

  delete_protection = true
  name              = "<stack-name>"
  slug              = "<stack-name>"
  region_slug       = "<region>" # Example "us","eu" etc
}
```

### Crossplane 支持

和 Terraform 一样，从受支持的 Crossplane 版本 [v0.31.0](https://github.com/grafana/crossplane-provider-grafana/releases/tag/v0.31.0) 起，`deleteProtection` 标志将在所有新创建的 Grafana Cloud stack 上默认启用。

```yaml
# Cloud Stack
apiVersion: cloud.grafana.crossplane.io/v1alpha1
kind: Stack
metadata:
  name: my-stack
spec:
  forProvider:
    slug: 'crossplanetest'
    name: 'crossplanetest'
    regionSlug: "us"
    deleteProtection: true
  providerConfigRef:
    name: grafana-cloud-provider
```

### Ansible 支持

与 Terraform 和 Crossplane 一致，从受支持的 Ansible 版本 [6.0.2](https://github.com/grafana/grafana-ansible-collection/releases/tag/6.0.2) 起，`delete_protection` 属性对新创建的 Grafana Cloud stack 默认启用（true）。

```yaml
- name: Using grafana collection
  tasks:
    - name: Create a Grafana Cloud stack
      grafana.grafana.cloud_stack:
        name: <name>
        stack_slug: <stack-slug>
        org_slug: <org-slug>
        cloud_api_key: "<api-key>"
        region: eu
        delete_protection: true
        state: present
```

### 默认即保护

为了更好地保护你的 Grafana Cloud stack，支持新 `delete_protection` 标志的 Terraform 与 Crossplane provider 会默认启用保护，即使该标志没有被显式设置。

这意味着如果你不去禁用它，它就会为你启用。

当你从一个不支持删除保护的 provider 版本升级到支持的版本时，这种默认保护也会生效。当你升级 Terraform 或 Crossplane provider 或 Ansible collection 时，会检测到 drift（漂移），因为期望状态中没有包含删除保护标志（而它默认为 `true`），而后端中的 stack 该值被设为 `false`（为了向后兼容）。

建议采取的行动是应用这些改动以消除 drift，让你的 stack 获得对意外删除的保护；但如果你不想要删除保护，也可以把该标志设为 `false`。

## 如何进一步了解

我们希望 Grafana Cloud 的这个新能力让你能更灵活、更安全地管理资源。

想了解更多，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/developer-resources/api-reference/cloud-api/?pg=deletion-protection-in-grafana-cloud-a-simple-way-to-safeguard-your-observability-stack&plcmt=in-text#delete-stack)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等最简单的方式。我们提供慷慨的永久免费额度，以及适用于各种场景的套餐。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

下图示意删除保护在各类入口上的拦截位置，以及升级引发的 drift：

```
 删除请求的来源                        Grafana Cloud Stack
 ┌──────────────────────────┐        ┌───────────────────────────────┐
 │ ① grafana.com 控制台 UI   │──┐     │  deleteProtection = true      │
 ├──────────────────────────┤  │     │        │                      │
 │ ② Terraform provider     │──┤     │        ▼                      │
 ├──────────────────────────┤  ├────▶│  ┌─────────────────────────┐  │
 │ ③ Crossplane provider    │──┤     │  │ 删除请求被明确拒绝        │  │
 ├──────────────────────────┤  │     │  └─────────────────────────┘  │
 │ ④ Ansible collection     │──┘     │                               │
 └──────────────────────────┘        └───────────────────────────────┘
                                                  ▲
                                    必须先显式关闭保护才能删除

 版本升级时的 drift 场景（重要）
 ┌────────────────────────────────────────────────────────────────┐
 │ 旧 provider（不认识该标志）──升级──▶ 新 provider（默认 true）      │
 │                                        │                       │
 │   期望状态：无 delete_protection 字段 ──┘  按默认 true 处理         │
 │   后端实际：false（为向后兼容而保留旧行为）                          │
 │                    │                                           │
 │                    ▼                                           │
 │            plan 检测到 drift ──▶ apply 后 stack 变为受保护         │
 └────────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：**"默认保护"在升级时造成的 drift 是这篇文章里最容易被忽略、也最容易引发事故的一点**。注意它的逻辑方向：升级 provider 之后，`delete_protection` 的**代码默认值**变成 `true`，而你已有的 stack 在后端仍是 `false`（为了不让升级本身改变线上行为）。于是 `terraform plan` 会显示"要把这个属性从 false 改成 true"——一次**看起来与删除保护无关、实则改变了删除语义**的变更。这属于"升级即引入计划外变更"的典型：建议在升级 provider 的那个 PR 里**单独把这次 drift 的 apply 列出来并写进说明**，而不是混在一堆无关改动里。

> 💡 **译注**：**"删除保护"防的是"误删"，不是"恶意删除"，这条边界要说清楚**。它要求删除前先手动关闭保护——对误操作（脚本写错、点错按钮、`terraform destroy` 打错 target）极其有效，因为它插入了一个**必须刻意为之的额外步骤**。但如果攻击者拿到了有权限改 stack 设置的凭证，他可以先关保护再删。所以它的正确位置是**纵深防御中的"防呆"层**，不能替代最小权限、MFA、审计日志。用一句话概括设计意图：**让"手滑"需要两次手滑。**

> 💡 **译注**：**为什么"在一次 `DELETE` 里漏了 `WHERE`"是最经典的删除事故**，值得作为工程习惯记下来。文中的例子并非虚构——`DELETE FROM orders;` 与 `DELETE FROM orders WHERE id = 1;` 只差几个字符，而前者会清空整张表。行业里通用的防护手段其实和这里的删除保护同构：**把"全量操作"变成需要显式确认的操作**（MySQL 的 `--safe-updates` 禁止无 `WHERE` 的 `UPDATE`/`DELETE`、`rm -rf` 前的 `--preserve-root`、Kubernetes 的 `--dry-run`）。判断一个系统是否成熟，可以看它对"最危险的那个操作"施加了什么摩擦。

> 💡 **译注**：注意这里对 **"stack"** 的定义：**不是一台机器，也不是一个 Grafana 实例，而是"你账号内使用的所有托管可观测性解决方案"的集合**（Grafana、Loki、Tempo、Mimir、Pyroscope 等的捆绑）。这解释了为什么删除保护的粒度是 stack 级——在 Grafana Cloud 上你通常不会单独删一个 Loki 而保留 Mimir，整个 stack 才是一个生命周期单位。设计自己的资源层级时也是同一个道理：**保护要施加在"人真正会整体删掉的那个单位"上**，而不是颗粒度更细的组件上，否则防护形同虚设（没人会去单独删一个组件，但会去删整个 stack）。

---

## 总结

**关键结论**

- 从 provider 版本 v4.0.0 起，所有新创建的 Grafana Cloud stack 在 stack 资源中默认启用 delete_protection
- 当你从一个不支持删除保护的 provider 版本升级到支持的版本时，这种默认保护也会生效
- 为了保护你免于在 Grafana Cloud 中误删关键资源，我们引入了一个叫做删除保护（deletion protection）的特性

**行文脉络**

- Grafana Cloud 中的删除保护是什么？
- 如何启用删除保护
- 删除保护：基础设施即代码支持
- 如何进一步了解

*（本段由正文结构与核心要点自动整理。）*
