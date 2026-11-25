# 上手全新的 Grafana Ansible collection：用 playbook 管理 Grafana Cloud

> 原文标题：How to get started with the new Grafana Ansible collection for Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-get-started-with-the-new-grafana-ansible-collection-for-grafana-cloud/
> 发布日期：2022-09-02

---

## 核心要点

- Grafana 发布官方 Ansible collection `grafana.grafana`，首发版本 **1.0.0**，已在 Ansible Galaxy 上架，Grafana Cloud 用户（含免费层）可直接使用。
- 首批提供 **8 个模块**，覆盖 alert contact point、通知策略树、Cloud API key、Cloud 插件、Cloud stack、dashboard、data source、folder，当前**只针对 Grafana Cloud**。
- 安装一条命令即可：`ansible-galaxy collection install grafana.grafana`；锁版本用 `grafana.grafana:1.0.0`，或写进 `requirements.yml` 批量装。
- 模块通过 **FQCN**（全限定集合名）调用，例如 `grafana.grafana.cloud_stack`，参数里需要 `cloud_api_key`、`region`、`stack_slug`、`org_slug`。
- 这意味着 Grafana Cloud 的 stack、面板、数据源、API key 都可以纳入既有的 IaC 流水线，与其它 Ansible 管理的资源走同一套变更流程。

## 导读

如果你已经把基础设施交给 Ansible 管，那么「Grafana 里的东西怎么跟着一起版本化」一直是个缺口：面板可以靠 API 或 Terraform，但 stack、插件、API key 这些 Cloud 侧资源往往还是手点。这个 collection 就是来补这个缺口的——8 个模块、1.0.0 首发、只覆盖 Grafana Cloud。文章很短，本质是一份上手清单：怎么装、有哪些模块、playbook 长什么样。读完你就能判断自己的场景是否已经落在覆盖范围内。

---

全球有两万多家公司把 [Ansible](https://www.ansible.com/) 用作基础设施即代码（IaC）与配置管理工具。随着用 IaC 和配置管理工具管理基础设施的做法越来越流行，Ansible 是最值得选择的优秀开源工具之一。

因此我们很高兴宣布推出全新的 [Grafana Ansible collection](https://grafana.com/docs/grafana-cloud/infrastructure-as-code/ansible/)，面向所有 [Grafana Cloud](https://grafana.com/products/cloud/) 用户开放，包括慷慨的免费层用户。（如果你还没有 Grafana Cloud 账号，现在就可以[免费注册](https://grafana.com/auth/sign-up/create-user)！）新的 Grafana Ansible collection 支持管理 Grafana Cloud 中的多种资源，例如插件、dashboard、API key 等等。

## 如何安装 Grafana Ansible collection for Grafana Cloud

Grafana Ansible collection 已在 Ansible Galaxy 上架。

你可以用下面的命令安装：

```
ansible-galaxy collection install grafana.grafana
```

如果要安装某个特定版本，用这条命令：

```
ansible-galaxy collection install grafana.grafana:1.0.0
```

你也可以把它写进 `requirements.yml`，然后用下面的命令安装：

```
ansible-galaxy collection install -r requirements.yml
```

文件格式为：

```
---
collections:
  - name: grafana.grafana
```

## Grafana Ansible collection 的模块

Grafana Ansible collection 目前有 8 个模块。这些模块目前仅用于管理 Grafana Cloud 上的资源：

- **`grafana.grafana.alert_contact_point`** — 管理 Grafana 中的 Grafana Alerting 联系人（contact point）。
- **`grafana.grafana.alert_notification_policy`** — 设置 Grafana Alerting 中的通知策略树。
- **`grafana.grafana.cloud_api_key`** — 管理 Grafana Cloud API key。
- **`grafana.grafana.cloud_plugin`** — 管理 Grafana Cloud 插件。
- **`grafana.grafana.cloud_stack`** — 管理 Grafana Cloud stack。
- **`grafana.grafana.dashboard`** — 管理 Grafana 中的 dashboard。
- **`grafana.grafana.datasource`** — 管理 Grafana 中的数据源。
- **`grafana.grafana.folder`** — 管理 Grafana 中的 folder。

随着 Grafana Ansible collection 的成长，我们会加入更多模块。

> 💡 **译注**：注意「目前仅针对 Grafana Cloud」这个限定。`cloud_api_key` / `cloud_stack` / `cloud_plugin` 走的是 Cloud 侧的 API，需要 `cloud_api_key` 和 `region`；而 `dashboard` / `datasource` / `folder` / `alert_*` 这些看起来像通用 Grafana 资源的模块，在 1.0.0 里也是按 Cloud 的凭证模型设计的。如果你自建 Grafana OSS，不要把这份模块清单直接当成「可以管我的实例」——这正是后续版本持续补齐的地方。

## 开始使用 Grafana Ansible collection

装好 collection 之后，你就可以开始用其中的模块了。可以用全限定集合名（Fully Qualified Collection Namespace，FQCN）调用模块，例如 `grafana.grafana.cloud_stack`：

```
- name: Using grafana collection
  hosts: localhost
  tasks:
    - name: Create a Grafana Cloud stack
      grafana.grafana.cloud_stack:
        name: mystack
        stack_slug: mystack
        org_slug: myorg
        cloud_api_key: "{{ cloud_api_key }}"
        region: eu
        state: present
```

想了解更多，可以阅读 [Grafana Ansible collection 的文档](https://grafana.github.io/grafana-ansible-collection/)。

## 进一步了解新的 Grafana Ansible collection

新的 Grafana Ansible collection 面向拥有 [Grafana Cloud](https://grafana.com/products/cloud/) 账号的用户。（还没有 Grafana Cloud 账号？[今天就免费注册](https://grafana.com/auth/sign-up/create-user)！）

在我们发布 Grafana Ansible collection 第一个大版本并持续改进它的过程中，我们鼓励用户参与项目，例如：

- 提交 bug 和功能请求，并帮助我们一起验证它们。
- 在 GitHub pull request 中提交并评审源码改动。
- 为更多 Grafana 资源添加新模块。

想了解更多或开始上手，请查看 Grafana Ansible collection 的 [GitHub 仓库](https://github.com/grafana/grafana-ansible-collection)，或者[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=NewRelic)。

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——* *[现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user)**，享受不限量的 metrics、logs、traces 与用户数、长期保留，以及一个 Enterprise 插件的使用权。*

---

## 总结

- **这是「Cloud 资源的 IaC 补位」**：collection 补的不是 Grafana 里画图的能力，而是 stack、插件、API key 这些以前只能手点的 Cloud 侧对象。
- **1.0.0 的边界要看清**：8 个模块、仅 Grafana Cloud、需要 `cloud_api_key`。自建 Grafana OSS 的用户不要按这份清单规划迁移。
- **安装与锁版本的成本很低**：一条 `ansible-galaxy collection install`，或用 `requirements.yml` 把 `grafana.grafana` 固定到具体版本，就能让 playbook 可复现。
- **FQCN 是必须遵守的调用方式**：`grafana.grafana.<module>` 这种写法同时解决了命名冲突和「模块到底从哪来」的可读性问题。
- **`state: present` 说明它是幂等的**：模块按声明式语义工作，重复执行 playbook 不会重复创建资源，这是它能进 CI/CD 流水线的前提。
