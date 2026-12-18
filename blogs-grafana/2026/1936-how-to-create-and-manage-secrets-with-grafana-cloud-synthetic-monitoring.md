# 如何用 Grafana Cloud Synthetic Monitoring 创建与管理 secrets

> 原文标题：How to create and manage secrets with Grafana Cloud Synthetic Monitoring
> 原文链接：https://grafana.com/blog/how-to-create-and-manage-secrets-with-grafana-cloud-synthetic-monitoring/
> 发布日期：2026-03-03

---


## 核心要点

- 凭据轮换方便：在一处更新凭据，无需修改各个测试脚本，降低测试中断风险，并确保安全更新无缝完成
- 它允许你设置多种检查，包括 ping 检查、browser 检查、HTTP 检查、TCP 检查 和 DNS 检查
- scripted browser 检查，但对 HTTP 检查的支持将在未来推出
- 在创建 secrets 之前，有一点很重要：默认情况下，拥有 Admin 角色的 Grafana Cloud 用户可以创建、编辑和删除 secrets
- 集中存储：所有凭据存放在一个安全位置，便于跨所有合成监控测试管理与更新敏感数据的访问

## 导读

凭据轮换方便：在一处更新凭据，无需修改各个测试脚本，降低测试中断风险，并确保安全更新无缝完成；它允许你设置多种检查，包括 ping 检查、browser 检查、HTTP 检查、TCP 检查 和 DNS 检查；scripted browser 检查，但对 HTTP 检查的支持将在未来推出。全文分 2 个小节展开。

---

## Synthetic Monitoring 中的 secrets 管理是什么？

Grafana Cloud Synthetic Monitoring 让你从遍布全球的 public probe 与 [private probe](https://grafana.com/blog/how-to-run-checks-on-internal-services-with-grafana-cloud-synthetic-monitoring/?pg=blog&plcmt=body-txt) 主动监控应用与服务的性能。它允许你设置多种检查，包括 [ping 检查](https://grafana.com/blog/2025/02/27/how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring/?pg=blog&plcmt=body-txt)、[browser 检查](https://grafana.com/blog/2025/06/03/optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring/?pg=blog&plcmt=body-txt)、[HTTP 检查](https://grafana.com/blog/how-to-perform-http-checks-in-grafana-cloud-synthetic-monitoring/?pg=how-to-create-and-manage-secrets-with-grafana-cloud-synthetic-monitoring&plcmt=in-text)、[TCP 检查](https://grafana.com/blog/2025/09/09/measuring-service-response-time-and-latency-how-to-perform-a-tcp-check-in-grafana-cloud-synthetic-monitoring/?pg=how-to-create-and-manage-secrets-with-grafana-cloud-synthetic-monitoring&plcmt=in-text) 和 [DNS 检查](https://grafana.com/blog/how-to-perform-real-time-dns-monitoring-in-grafana-cloud/?pg=how-to-create-and-manage-secrets-with-grafana-cloud-synthetic-monitoring&plcmt=in-text)。

有些检查需要敏感凭据，用来测试需要认证的 API、验证用户工作流，或访问外部服务。借助 secrets 管理，你可以集中、安全地存储检查中使用的 API key、密码、token 以及其它敏感数据。

在幕后，secrets 使用信封加密（envelope encryption）静态加密。当某个 secret 在测试中被引用时，其值会在 UI、脚本和日志中自动掩码，防止意外泄露。

secrets 管理的主要收益包括：

- **集中存储**：所有凭据存放在一个安全位置，便于跨所有合成监控测试管理与更新敏感数据的访问。
- **自动脱敏（Automatic redaction）**：secret 值在日志、错误消息与测试输出中自动掩码，防止意外暴露。
- **凭据轮换方便**：在一处更新凭据，无需修改各个测试脚本，降低测试中断风险，并确保安全更新无缝完成。

目前 secrets 只能用于 scripted 与 scripted browser 检查，但对 HTTP 检查的支持将在未来推出。

## 如何设置并使用 secrets 管理

我们来走一遍在 Grafana Cloud Synthetic Monitoring 中设置 secrets 并在检查中使用它们的过程。

在创建 secrets 之前，有一点很重要：默认情况下，拥有 **Admin** 角色的 Grafana Cloud 用户可以创建、编辑和删除 secrets。而拥有 **Editor** 与 **Checks writer** 角色的用户可以在编辑测试时使用 secrets。动手之前请务必先看一下 [RBAC 文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/manage-secrets/?pg=blog&plcmt=body-txt/#role-based-access-control)。

**1. 进入 secrets 配置**

在 Grafana Cloud UI 中，前往 **Testing & synthetics**，选择 **Synthetics**，点击 **Config**。接着点击 **Secrets** 标签页。这里就是你可以创建、更新和管理 secrets 的地方。

下图示意 secrets 从存储到在检查中使用的链路：

```
  ① 创建 secret              ② 检查脚本引用
  ┌──────────────────┐      ┌────────────────────────┐
  │ Config → Secrets │      │ scripted check         │
  │ API key / 密码 / │─────▶│ 以变量引用 secret      │
  │ token            │      │ （不落明文在脚本里）   │
  └────────┬─────────┘      └───────────┬────────────┘
           │ 信封加密（at rest）         │ 执行时解密
           ▼                            ▼
  ┌──────────────────┐      ┌────────────────────────┐
  │ 加密存储         │      │ probe 执行请求         │
  └──────────────────┘      └───────────┬────────────┘
                                        │ 输出回传
                                        ▼
                            ┌────────────────────────┐
                            │ UI / 日志 / 错误消息   │
                            │ 自动掩码，不显明文     │
                            └────────────────────────┘
```

> 💡 **译注**：这里有三层保护值得区分。**静态加密**（envelope encryption）保护的是存储介质——即密钥本身又被另一把密钥加密，泄露数据库不等于泄露明文；**自动脱敏**保护的是输出面——即便 secret 在运行时被正确使用，日志、错误消息与测试输出也不会把明文带出来；**集中轮换**保护的是长期可维护性——凭据只存在一处，轮换不必逐个改脚本脚本变量。注意当前的限制：secrets 只支持 scripted 与 scripted browser 检查，HTTP 检查还在路上；另外权限划分上，**Checks writer** 能用但不能管，只有 **Admin** 才能创建/删除，设计上应避免让写检查的人也掌握凭据生命周期。

---

## 总结

**关键结论**

- 凭据轮换方便：在一处更新凭据，无需修改各个测试脚本，降低测试中断风险，并确保安全更新无缝完成
- 它允许你设置多种检查，包括 ping 检查、browser 检查、HTTP 检查、TCP 检查 和 DNS 检查
- scripted browser 检查，但对 HTTP 检查的支持将在未来推出

**行文脉络**

- Synthetic Monitoring 中的 secrets 管理是什么？
- 如何设置并使用 secrets 管理

*（本段由正文结构与核心要点自动整理。）*
