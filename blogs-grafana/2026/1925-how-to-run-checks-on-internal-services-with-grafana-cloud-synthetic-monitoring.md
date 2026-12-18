# 如何用 Grafana Cloud Synthetic Monitoring 检查内部服务

> 原文标题：How to run checks on internal services with Grafana Cloud Synthetic Monitoring
> 原文链接：https://grafana.com/blog/how-to-run-checks-on-internal-services-with-grafana-cloud-synthetic-monitoring/
> 发布日期：2026-02-11

---


## 核心要点

- public probe（公有探针）：完全由 Grafana Labs 托管，分布在全球 20 多个位置
- 步骤 1： 部署 private probe agent
- 步骤 2： 配置合成检查使用该 private probe
- private probe（私有探针）：你自己部署在自己基础设施内的自托管 agent
- 预发（staging）或预生产环境

## 导读

public probe（公有探针）：完全由 Grafana Labs 托管，分布在全球 20 多个位置；步骤 1： 部署 private probe agent；步骤 2： 配置合成检查使用该 private probe。全文分 2 个小节展开。

---

## private probe 到底是什么？

Grafana Cloud Synthetic Monitoring 让你运行多种合成监控检查，例如 [browser](https://grafana.com/blog/optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring/?pg=how-to-run-checks-on-internal-services-with-grafana-cloud-synthetic-monitoring&plcmt=in-text)、[ping](https://grafana.com/blog/how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring/?pg=how-to-run-checks-on-internal-services-with-grafana-cloud-synthetic-monitoring&plcmt=in-text)、[DNS](https://grafana.com/blog/how-to-perform-real-time-dns-monitoring-in-grafana-cloud/?pg=how-to-run-checks-on-internal-services-with-grafana-cloud-synthetic-monitoring&plcmt=in-text)、HTTP 和 [TCP](https://grafana.com/blog/measuring-service-response-time-and-latency-how-to-perform-a-tcp-check-in-grafana-cloud-synthetic-monitoring/?pg=how-to-run-checks-on-internal-services-with-grafana-cloud-synthetic-monitoring&plcmt=in-text) 检查，可从以下两类探针发起：

- **public probe（公有探针）**：完全由 Grafana Labs 托管，分布[在全球 20 多个位置](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/public-probes/?pg=blog&plcmt=body-txt/#the-americas-amer)
- **private probe（私有探针）**：你自己部署在自己基础设施内的自托管 agent

private probe 在你的网络内部运行，执行你配置的检查，并把结果发回 Grafana Cloud。这让你对私有服务也能获得与公网服务相同的可观测性与告警能力。private probe 对监控不可公开访问的服务尤其有用，包括：

- 运行在私有网络上的服务
- 内部或私有 API
- 预发（staging）或预生产环境
- 位于认证之后的服务
- 被 IP 白名单或防火墙限制的端点

有了 private probe，你可以在用户或内部系统真正依赖的那个环境中验证服务可用性与性能，而无需把这些服务暴露到公网。

## 如何运行 private probe

搭建 private probe 包含两个主要步骤：

- **步骤 1：** 部署 private probe agent
- **步骤 2：** 配置合成检查使用该 private probe

private probe 可部署在多种环境中，包括 Kubernetes、Docker 以及 Ubuntu 或 Debian 系统。本次演练使用 Kubernetes。更多部署方式与代码示例见[文档](https://grafana.com/docs/grafana-cloud/testing/?pg=blog&plcmt=body-txt)。

### **步骤 1：部署 private probe**

**进入 Probes 页面**

在 Grafana Cloud Synthetic Monitoring 中进入 **Probes** 页面。该页面列出所有可用的 public probe 及其可达状态。

下图示意 public probe 与 private probe 的执行位置差异：

```
   Grafana Cloud
   ┌────────────────────────────────────┐
   │  Synthetic Monitoring 配置 + 告警  │
   └───────▲───────────────────▲────────┘
           │ 结果回传            │ 结果回传
   ┌───────┴────────┐   ┌──────┴──────────────────┐
   │ public probe   │   │ private probe（自托管） │
   │ 20+ 全球位置   │   │ 部署在你自己的 K8s/Docker│
   └───────┬────────┘   └──────┬──────────────────┘
           │ 公网可达            │ 内网可达
           ▼                    ▼
   ┌────────────────┐   ┌────────────────────────┐
   │ 公网 endpoint  │   │ 私有服务 / 内部 API    │
   │                │   │ 认证后端点 / 白名单    │
   └────────────────┘   └────────────────────────┘
```

> 💡 **译注**：public probe 与 private probe 的差别不只是"位置"，而是**信任边界**。public probe 从公网发起，只能验证"外部世界看得到的那一层"；private probe 跑在你的 VPC/集群里，能访问内部 DNS、私有地址和 mTLS 端点，因此它能验证"内部调用方真实的体验"。代价是你需要自己运维这些 agent（版本、网络出口、资源配额），并且它们必须能主动向外连到 Grafana Cloud 上报结果——通常只需出向 HTTPS，无需在任何防火墙上开入向端口，这也是它相对"把服务暴露出去"更安全的原因。

---

## 总结

**关键结论**

- public probe（公有探针）：完全由 Grafana Labs 托管，分布在全球 20 多个位置
- 步骤 1： 部署 private probe agent
- 步骤 2： 配置合成检查使用该 private probe

**行文脉络**

- private probe 到底是什么？
- 如何运行 private probe

*（本段由正文结构与核心要点自动整理。）*
