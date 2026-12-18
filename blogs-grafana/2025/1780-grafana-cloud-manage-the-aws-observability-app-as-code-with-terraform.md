# Grafana Cloud：用 Terraform 以代码方式管理 AWS Observability 应用

> 原文标题：Grafana Cloud: Manage the AWS Observability app as code with Terraform
> 原文链接：https://grafana.com/blog/grafana-cloud-manage-the-aws-observability-app-as-code-with-terraform/
> 发布日期：2025-06-25

---


## 核心要点

- 1. 访问 Grafana Cloud：登录你的 Grafana Cloud 账号
- ） 2. 进入 integrations：在你的 Grafana Cloud stack 中，展开主菜单里的 "Cloud provider"
- 3. 导出配置：点击 Actions，然后点击 Export as Terraform
- 4. 复制 Terraform 代码：点击 Copy to clipboard 复制全部代码，粘贴到你的文件里
- 5. 初始化 Terraform：在包含下载文件的目录中运行 terraform init

## 导读

想象一下手工在 Grafana Cloud 里通过点菜单配置 AWS 配置。当你只有几个服务时，这没什么大不了。但当你不断增加服务，追踪每一个小改动就变成了头痛事。很容易出错，而且不知不觉中配置就会失去同步，你的监控也就变得不可靠。（全文分 1 个小节展开。）

---

现在换用 Terraform 想象一下。你用简单、清晰的格式写下你希望 AWS 服务如何配置——就像写一份食谱。这份"食谱"被保存并追踪，所以你总能知道改了什么、什么时候改的。如果出了问题，你可以轻松回到之前的版本。新建监控配置变得快速且自动，确保每次结果都一致。

用代码管理你的 [AWS Observability](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/aws/?pg=blog&plcmt=body-txt) 应用，会让你在规模增长时顺利、可靠得多，本文就展示怎么做。

### 用 Terraform 管理 Grafana Cloud 中的 AWS 配置

基础设施即代码（infrastructure as code）对在云环境中维持一致性、可重现性和效率至关重要。如果你是使用我们 AWS 集成的 Grafana Cloud 用户，把当前配置导出为 Terraform 能带来极大好处。这让你能用声明式方式，把 Grafana Cloud 的配置与你的 AWS 基础设施一起管理。

为 Grafana Cloud 中的 AWS Observability 应用使用 Terraform 有多项好处。例如你可以：

- 用 Git 追踪 Grafana Cloud 配置的变更，实现版本控制。
- 自动化 Grafana Cloud-AWS 集成的部署与更新。
- 确保 Grafana Cloud 配置在各种环境中保持一致、减少重复配置，符合 DRY（Don't Repeat Yourself）原则。
- 便于团队就基础设施变更开展协作。

## 如何把 Grafana Cloud 中的 AWS 配置导出为 Terraform

按以下步骤开始：

1. **访问 Grafana Cloud：**登录你的 Grafana Cloud 账号。（如果还没有，你可以[今天注册一个永久免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。）
2. **进入 integrations：**在你的 Grafana Cloud stack 中，展开主菜单里的 "Cloud provider"。点击 **AWS**，然后点击 **Configuration** 标签页。点击 **AWS accounts** 卡片，选择你要导出 Terraform 配置的**账号**。
3. **导出配置：**点击 **Actions**，然后点击 **Export as Terraform**。会弹出一个包含 Terraform 代码的模态框。
4. **复制 Terraform 代码：**点击 **Copy to clipboard** 复制全部代码，粘贴到你的文件里。
5. **初始化 Terraform：**在包含下载文件的目录中运行 `terraform init`。
6. **规划变更：**执行 `terraform plan` 查看将要做的变更。
7. **应用变更：**用 `terraform apply` 应用配置。

开始时可使用下面这段示例作为你的 Terraform 配置：

```hcl
resource "grafana_cloud_provider_aws_account" "example_account" {
  stack_id = "your_stack_id"
  role_arn = "your_arn"
  regions  = ["us-east-2"]

  # ... other configuration details ...
}
```

从这里开始，按你的需求迭代。使用这种方式能增强控制力、自动化程度与协作性——最终带来更稳健、更高效的监控配置。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图示意"点击配置"与"代码配置"两条路径的差别：

```
 【手工点菜单】                          【Terraform 声明式】
 登录 Cloud → Cloud provider             values.tf（写在 Git 里）
   → AWS → Configuration                  resource "grafana_cloud_provider_aws_account"
   → AWS accounts                               │
   → 选账号                                     │ terraform plan（先看差异）
   → Actions → Export as Terraform              ▼
   → 复制代码                             terraform apply（应用）
        │                                        │
        │（每次改动都靠人记）                      │（每次改动都有 diff）
        ▼                                        ▼
  配置漂移风险高                           Git 历史 = 变更审计
  环境间不一致                            多环境同一份代码
  协作靠口口相传                          PR 评审 + 可回滚
```

> 💡 **译注**：本文推荐的工作流其实是**"先导出再接管"**：不要从零手写 Terraform，而是先在 Grafana Cloud 里配好一份正确的 AWS 账号接入，用 "Export as Terraform" 把它导出成代码，再把这个代码纳入版本控制。这样能避免手写资源定义时漏掉某个字段（例如 regions 列表），也保证导出的代码与实际运行状态一致。

> 💡 **译注**：导出后第一次 `terraform plan` 可能出现差异，原因通常有两类：一是导出时有字段被省略（Terraform 的默认值与 Grafana Cloud 的默认值不一致）；二是某些服务端自动生成的字段（如 ID、时间戳）无法在配置里声明。所以第 6 步"先 plan 再 apply"不是形式——它是确认"代码确实等价于当前状态"的唯一手段。

> 💡 **译注**：`grafana_cloud_provider_aws_account` 中的 `role_arn` 是关键：Grafana Cloud 通过**跨账号 IAM role** 读取你的 AWS 指标，因此需要在 AWS 侧配置信任关系允许 Grafana Cloud 的账号扮演该 role。这意味着 Terraform 只能管理 Grafana Cloud 这一侧的配置；AWS 侧的 role 与信任策略仍需在 AWS 的 IaC（CloudFormation/Terraform AWS provider）中管理。

> 💡 **译注**：注意"DRY"在这里的具体含义：同一条 AWS 接入配置需要在 dev/staging/prod 三个 stack 中各存在一份，如果手工复制，很容易出现"三个环境 regions 不一样"这种静默漂移。用变量 + 模块化 Terraform 后，差异被显式收敛到少数几个变量上——这才是 IaC 对多环境管理的真实价值。

---

## 总结

**关键结论**

- 1. 访问 Grafana Cloud：登录你的 Grafana Cloud 账号
- ） 2. 进入 integrations：在你的 Grafana Cloud stack 中，展开主菜单里的 "Cloud provider"
- 3. 导出配置：点击 Actions，然后点击 Export as Terraform

**行文脉络**

- 如何把 Grafana Cloud 中的 AWS 配置导出为 Terraform

*（本段由正文结构与核心要点自动整理。）*
