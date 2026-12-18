# 如何在 Grafana Cloud Synthetic Monitoring 中执行 HTTP 检查

> 原文标题：How to perform HTTP checks in Grafana Cloud Synthetic Monitoring
> 原文链接：https://grafana.com/blog/how-to-perform-http-checks-in-grafana-cloud-synthetic-monitoring/
> 发布日期：2025-12-24

---


## 核心要点

- 全球 endpoint 验证：从全球 20 多个托管位置，或从你自己网络内的私有探针测试 HTTP endpoint
- 它支持配置多种检查类型，包括 ping 检查、浏览器检查、脚本化检查、DNS 检查，以及 HTTP 检查
- 实时 endpoint 监控：从多个全球位置识别可用性、响应性和延迟问题，在影响用户之前就发现
- 全面的校验：用正则表达式校验返回的状态码、响应头与响应体
- Synthetic Monitoring 让你能从遍布全球的公有探针和私有探针主动监控应用与服务的性能

## 导读

全球 endpoint 验证：从全球 20 多个托管位置，或从你自己网络内的私有探针测试 HTTP endpoint；它支持配置多种检查类型，包括 ping 检查、浏览器检查、脚本化检查、DNS 检查，以及 HTTP 检查；实时 endpoint 监控：从多个全球位置识别可用性、响应性和延迟问题，在影响用户之前就发现。全文分 2 个小节展开。

---

## **什么是 HTTP 检查？**

Synthetic Monitoring 让你能从遍布全球的[公有探针和私有探针](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/public-probes/?pg=blog&plcmt=body-txt)主动监控应用与服务的性能。它支持配置多种检查类型，包括 [ping 检查](https://grafana.com/blog/2025/02/27/how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring/?pg=how-to-perform-http-checks-in-grafana-cloud-synthetic-monitoring&plcmt=in-text)、[浏览器检查](https://grafana.com/blog/2025/06/03/optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring/?pg=how-to-perform-http-checks-in-grafana-cloud-synthetic-monitoring&plcmt=in-text)、脚本化检查、[DNS 检查](https://grafana.com/blog/2025/09/23/how-to-perform-real-time-dns-monitoring-in-grafana-cloud/?pg=how-to-perform-http-checks-in-grafana-cloud-synthetic-monitoring&plcmt=in-text)，以及 HTTP 检查。

HTTP 检查是验证 HTTP endpoint 是否可用、是否正常响应的最简单方式之一。它背后的原理是向任意 HTTP 或 HTTPS endpoint 发送请求，以测量可用性、追踪响应延迟并捕获错误。这些检查也能配置成更高级的测试，比如站点是否使用了特定版本的 SSL、SSL 证书是否过期，或者 HTTP 是否自动重定向到 HTTPS。

当某个 endpoint 不响应或返回意料之外的状态码时，Grafana Cloud Synthetic Monitoring 中的 HTTP 检查能立刻发现这些问题，并告警给相应的团队成员。HTTP 检查的关键好处包括：

- **实时 endpoint 监控**：从多个全球位置识别可用性、响应性和延迟问题，在影响用户之前就发现。
- **全面的校验**：用正则表达式校验返回的状态码、响应头与响应体。
- **全球 endpoint 验证**：从全球 20 多个托管位置，或从你自己网络内的私有探针测试 HTTP endpoint。

下图示意 Synthetic Monitoring 的探针模型：

```
  ┌───────────────────────────────────────────────────┐
  │ Grafana Cloud Synthetic Monitoring                │
  │  检查定义：HTTP / PING / DNS / Browser / Scripted │
  └──────────────────┬────────────────────────────────┘
        ┌────────────┴────────────┐
        ▼                         ▼
  ┌──────────────┐          ┌──────────────┐
  │ 公有探针     │          │ 私有探针     │
  │ 全球 20+ 位置│          │ 你的内网     │
  └──────┬───────┘          └──────┬───────┘
         └───────────┬─────────────┘
                     ▼  主动请求
             ┌───────────────┐
             │ 目标 endpoint │
             └───────────────┘
                     │ 结果回传（状态码/延迟/证书）
                     ▼
      metrics → Mimir / logs → Loki / 告警规则
```

主动探测与被动观测互补：探针在你没有真实流量时也能发现问题。

## **执行一次 HTTP 检查**

下面走一遍在 Grafana Cloud Synthetic Monitoring 中配置 HTTP 检查的流程。这个过程包含几个关键配置步骤。

### **1. 创建 Grafana Cloud 账号**

如果你还没有账号，注册一个[免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。

### **2. 进入 Synthetic Monitoring**

在 Grafana Cloud UI 中，进入 **Testing & synthetics** 以访问性能测试与优化工具。

> 💡 **译注**：HTTP 检查记录的是"探针视角"的结果，包括 DNS 解析、TLS 握手、首字节时间（TTFB）与总耗时等粒度。这类数据适合做可用性 SLO 与多地域对比，但它并不代表真实用户（RUM）——需要端到端体验时仍应结合 Browser 检查或 Frontend Observability。

---

## 总结

**关键结论**

- 全球 endpoint 验证：从全球 20 多个托管位置，或从你自己网络内的私有探针测试 HTTP endpoint
- 它支持配置多种检查类型，包括 ping 检查、浏览器检查、脚本化检查、DNS 检查，以及 HTTP 检查
- 实时 endpoint 监控：从多个全球位置识别可用性、响应性和延迟问题，在影响用户之前就发现

**行文脉络**

- **什么是 HTTP 检查？**
- **执行一次 HTTP 检查**

*（本段由正文结构与核心要点自动整理。）*
