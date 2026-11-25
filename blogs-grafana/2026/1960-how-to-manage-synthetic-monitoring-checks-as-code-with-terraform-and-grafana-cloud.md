# 如何用 Terraform 与 Grafana Cloud 以代码方式管理合成监控检查

> 原文标题：How to manage synthetic monitoring checks as code with Terraform and Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-manage-synthetic-monitoring-checks-as-code-with-terraform-and-grafana-cloud/
> 发布日期：2026-04-13

---


## 核心要点

- 1. 在 Grafana Cloud 中，导航到 Synthetic Monitoring，点击 Config
- 2. 点击 Generate access token 并复制该值
- Terraform 提供成熟的状态管理与广泛的生态支持，适合规模化的监控运维
- 用 Terraform 以代码方式管理检查，能为合成监控提供一致、可扩展、可重复的基础，随着系统增长，其关键收益包括
- 版本控制：在 Git 中跟踪监控配置的每一次变更

## 导读

1. 在 Grafana Cloud 中，导航到 Synthetic Monitoring，点击 Config；2. 点击 Generate access token 并复制该值；Terraform 提供成熟的状态管理与广泛的生态支持，适合规模化的监控运维。全文分 2 个小节展开。

---

## 为什么要以代码方式管理检查？

[Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=how-to-manage-synthetic-monitoring-checks-as-code-with-terraform-and-grafana-cloud&plcmt=in-text) 是一种 blackbox 监控方案，让你可以从全球分布的公有 probe 或自建的[私有 probe](https://grafana.com/blog/how-to-run-checks-on-internal-services-with-grafana-cloud-synthetic-monitoring/?pg=how-to-manage-synthetic-monitoring-checks-as-code-with-terraform-and-grafana-cloud&plcmt=in-text) 运行各种检查，例如[浏览器检查](https://grafana.com/blog/2025/06/03/optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring/?pg=how-to-manage-synthetic-monitoring-checks-as-code-with-terraform-and-grafana-cloud&plcmt=in-text)、[HTTP 检查](https://grafana.com/blog/how-to-perform-http-checks-in-grafana-cloud-synthetic-monitoring/?pg=how-to-manage-synthetic-monitoring-checks-as-code-with-terraform-and-grafana-cloud&plcmt=in-text) 和 [DNS 检查](https://grafana.com/blog/how-to-perform-real-time-dns-monitoring-in-grafana-cloud/?pg=how-to-manage-synthetic-monitoring-checks-as-code-with-terraform-and-grafana-cloud&plcmt=in-text)，以主动测量你服务的可用性、延迟与正确性。

当你的监控需求增长到超出少量检查时，基于 UI 的手动方式就难以为继了。每次修改某个检查，你都要冒各环境配置漂移的风险，而且修改没有审计轨迹。虽然 [Grizzly](https://github.com/grafana/grizzly) 或 [Grafana CLI](https://github.com/grafana/synthetic-monitoring-api-go-client/blob/main/docs/API.md) 这类工具也能帮助规模化地管理检查，但 [Terraform](https://registry.terraform.io/providers/grafana/grafana/latest/docs) 是我们推荐的方式。

Terraform 提供成熟的状态管理与广泛的生态支持，适合规模化的监控运维。用 Terraform 以代码方式管理检查，能为合成监控提供一致、可扩展、可重复的基础，随着系统增长，其关键收益包括：

- **版本控制**：在 Git 中跟踪监控配置的每一次变更
- **一致性**：确保检查在 dev、staging 与生产环境中配置完全相同
- **协作**：通过 pull request 在部署前评审变更
- **可扩展性**：用一条命令部署和管理数百个检查
- **可复用性**：把相似的检查模板化，按需修改参数

## 合成监控检查的 Terraform 工作流

合成监控检查常见的 Terraform 工作流如下：

**1. 在 Grafana UI 中原型验证**：先在 UI 中创建检查，以验证配置、测试功能并探索可用选项。这种原型方式比从零写配置文件更快。

**2. 配置 Terraform provider**：这一步告诉 Terraform 要管理哪个 Grafana Cloud stack。

**3. 把检查导出为 Terraform**：导出后，该检查会变成一个 Terraform resource，你可以修改和复用。

**4. 用 Terraform 部署和管理更新**：从这一刻起，Terraform 成为修改和管理检查的单一可信来源。

下面逐步讲解。

### 在 Grafana UI 中原型验证

先在 UI 中创建检查。创建完成后，我们要收集专用的 access token 与 probe API server URL。

1. 在 Grafana Cloud 中，导航到 **Synthetic Monitoring**，点击 **Config**。

2. 点击 **Generate access token** 并复制该值。

下图示意这套工作流的四个阶段：

```
   ① Prototype（UI）        快速试错，验证配置/功能/选项
        │                    └─ 产出：一个能跑通的 check
        ▼
   ② Configure provider     provider "grafana" { ... }
        │                    └─ 指向要管理的 Cloud stack
        ▼
   ③ Export to Terraform     UI 中的 check → .tf resource
        │                    └─ 获得 access token + probe API URL
        ▼
   ④ Terraform 接管         git commit → PR review → terraform apply
                             └─ 自此 .tf 成为唯一可信来源
```

> 💡 **译注**：这套"先在 UI 里点，再导出成代码"的流程看似绕，其实是最省力的落地路径。原因在于**合成监控的配置项语义复杂**——HTTP 检查的断言、超时、header、验证方式，浏览器检查的脚本，DNS 检查的记录类型与服务器，这些参数的组合很难靠读文档写对，但在 UI 里有即时校验和试运行。先跑通再导出，等于让 UI 充当了一个"配置生成器"，把学习成本从"读 schema"变成"点几下"。需要注意的是最后一步的纪律性：**导出之后就必须停止在 UI 中改**，否则下一次 `terraform apply` 会把你的手改覆盖掉，这就是"drift"。另外文中提到 Grizzly 与 Grafana CLI 也能做同样的事，区别在于 Terraform 有 state 与 plan 机制——`terraform plan` 能在应用前告诉你"将要改什么"，这在动辄几百个检查的场景里是刚需。

---

## 总结

**关键结论**

- 1. 在 Grafana Cloud 中，导航到 Synthetic Monitoring，点击 Config
- 2. 点击 Generate access token 并复制该值
- Terraform 提供成熟的状态管理与广泛的生态支持，适合规模化的监控运维

**行文脉络**

- 为什么要以代码方式管理检查？
- 合成监控检查的 Terraform 工作流

*（本段由正文结构与核心要点自动整理。）*
