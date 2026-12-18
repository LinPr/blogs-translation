# Fleet Management 与 Terraform：在 Grafana Cloud 中管理 collector 的用例与最佳实践

> 原文标题：Fleet Management and Terraform: Use cases and best practices for managing collectors in Grafana Cloud
> 原文链接：https://grafana.com/blog/fleet-management-and-terraform-use-cases-and-best-practices-for-managing-collectors-in-grafana-cloud/
> 发布日期：2026-01-15

---


## 核心要点

- 给 pipeline 分配唯一名称以避免冲突（Fleet Management 会在服务端把它们包进 declare 块）
- 尽量减少本地 Alloy 配置
- 避免在 UI 中手工编辑由 Terraform 管理的资源，以防配置漂移
- 部署前预先注册 collector，实现无缝入驻
- 在构建一套完整的 fleet 管理方案时，你要确保它既能实现稳定、一致且可扩展的配置，又能集中强制执行企业标准

## 导读

给 pipeline 分配唯一名称以避免冲突（Fleet Management 会在服务端把它们包进 declare 块）；尽量减少本地 Alloy 配置；避免在 UI 中手工编辑由 Terraform 管理的资源，以防配置漂移。全文分 2 个小节展开。

---

## 最佳实践

在构建一套完整的 fleet 管理方案时，你要确保它既能实现稳定、一致且可扩展的配置，又能集中强制执行企业标准。本节聚焦能帮你达成这一目标的最佳实践。

### **1. 采用 GitOps 工作流**

- 把 Alloy pipeline 配置（`.alloy` 片段）存放在 [Git 仓库](https://grafana.com/docs/writers-toolkit/write/tooling-and-workflows/?pg=fleet-management-and-terraform-use-cases-and-best-practices-for-managing-collectors-in-grafana-cloud&plcmt=in-text#use-git)中
- 用 Terraform 在合并时把变更同步到 Fleet Management（例如通过 GitHub Actions 之类的 CI/CD 工具）
- 在应用前于 CI 中校验 Alloy 语法（使用 Fleet Management 的检查器或本地工具）

**注意：** 由 Terraform 管理的 pipeline 在 UI 中会带上 `Terraform` 来源标记。

**收益：** 实现可版本控制、同行评审、自动化的可观测性配置部署，减少错误并提升可审计性。

### **2. 模块化并版本化 pipeline 配置**

- 把 pipeline 内容放在单独的 `.alloy` 文件中（在 Terraform 里通过 `file()` 加载）
- 使用小而可复用的模块化 pipeline，而不是千篇一律的 pipeline
- 给 pipeline 分配唯一名称以避免冲突（Fleet Management 会在服务端把它们包进 declare 块）
- 把目录中的预构建 pipeline 作为标准化起点

**收益：** 提升可复用性与可维护性，也让单个监控组件的变更历史清晰可见，而不必牵动整个 fleet。

### **3. 有效使用基于属性的定向（targeting）**

- 用 `grafana_fleet_management_collector` 预先注册 collector，提前设置远端[属性](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/cost-attributions/labels/?pg=fleet-management-and-terraform-use-cases-and-best-practices-for-managing-collectors-in-grafana-cloud&plcmt=in-text)
- 定义表达力强的匹配器（例如：`"env=\"prod\" AND region=\"us-east\""`）
- 把本地属性（在 Alloy 的 `remotecfg` 块中）与远端属性（通过 Terraform）结合使用，以获得灵活性

**收益：** 无需硬编码或复制 pipeline，就能精确、动态且可扩展地把配置下发到正确的 collector。

### **4. 安全管理访问**

- 用 [Terraform](https://registry.terraform.io/providers/grafana/grafana/latest/docs/resources/cloud_access_policy) 的 `grafana_cloud_access_policy` 和 `grafana_cloud_access_policy_token` 创建限定范围的访问策略与 token
- 把 scope 限定为仅有 `fleet-management:read/write`
- *可选*：使用 Terraform 的 `local_file` resource 生成预填了 `remotecfg` 块的 Alloy 配置文件

**收益：** 以声明式、跨环境一致的方式预置最小权限凭证，把安全风险降到最低。

### **5. 混合配置策略**

- 尽量减少本地 Alloy 配置
- 避免在 UI 中手工编辑由 Terraform 管理的资源，以防配置漂移

**收益：** 在本地控制（用于关键/引导逻辑）与集中式远端管理之间取得平衡，既避免锁定，又能实现全 fleet 标准化。

### **6. 扩展与维护**

- 部署前预先注册 collector，实现无缝入驻
- [与 Kubernetes 集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/configuration/config-other-methods/helm-terraform-config/?pg=fleet-management-and-terraform-use-cases-and-best-practices-for-managing-collectors-in-grafana-cloud&plcmt=in-text)：用 Helm 部署 Alloy，用 Terraform 管理 fleet 资源
- 用 `terraform plan` 监控漂移；在 CI/CD 中自动 apply
- 密钥处理：在 pipeline 中集成 HashiCorp Vault

**收益：** 在大规模下确保无漂移、可重复的配置，自动化入驻与日常运维，并简化长期 fleet 管理。

## 扩展 Fleet Management 的覆盖范围

无论你如何实现 Fleet Management，它都能让每个 Grafana Cloud 产品在规模化时更易运营。

它标准化遥测的采集方式，在源头降低成本与风险，并让团队无需手工管理数千个 agent，就能充分受益于 metrics、logs、traces、alerting 和 IRM。

Fleet Management 还提供可立即启用的现成集成——无需逐个碰 agent。

我们为 Kubernetes、AWS、数据库和日志等常见技术提供了预构建的最佳实践采集 pipeline。你选定集成，告诉我们应该应用到哪些地方（例如"所有生产集群"或"仅 EU 区域"），Fleet 就会自动把它推广到正确的 collector 上。

如果你需要排障或控制成本，可以集中启用或停用这些 pipeline——无需重新部署、无需 SSH、不会产生配置漂移。

下图示意这套 GitOps + Terraform + Fleet 的控制路径：

```
  ┌────────────┐   PR / merge   ┌──────────────┐
  │ Git 仓库   │───────────────▶│ CI：语法校验 │
  │ .alloy 片段│                └──────┬───────┘
  └────────────┘                       │ terraform apply
                                       ▼
                              ┌──────────────────────┐
                              │ Fleet Management     │
                              │ pipeline + 属性定向  │
                              └──────────┬───────────┘
                                         │ 下发（remotecfg）
                     ┌───────────────────┼───────────────────┐
                     ▼                   ▼                   ▼
                ┌─────────┐         ┌─────────┐         ┌─────────┐
                │ Alloy   │         │ Alloy   │         │ Alloy   │
                │ prod/us │         │ prod/eu │         │ dev     │
                └─────────┘         └─────────┘         └─────────┘
```

> 💡 **译注**：这里的"混合策略"值得展开。Alloy 的 `remotecfg` 块只负责"从 Fleet 拉配置"，它本身必须写在本地配置文件里——这是不可远程化的引导点（bootstrapping）。所以真正的最佳实践是：本地只保留最小引导配置和少量必须就近决定的内容，其余全部通过属性定向下发。也正因如此，才要避免在 UI 里手改 Terraform 管理的资源，否则下次 `apply` 会把你的手工改动覆盖掉，形成"看不见的漂移"。

---

## 总结

**关键结论**

- 给 pipeline 分配唯一名称以避免冲突（Fleet Management 会在服务端把它们包进 declare 块）
- 尽量减少本地 Alloy 配置
- 避免在 UI 中手工编辑由 Terraform 管理的资源，以防配置漂移

**行文脉络**

- 最佳实践
- 扩展 Fleet Management 的覆盖范围

*（本段由正文结构与核心要点自动整理。）*
