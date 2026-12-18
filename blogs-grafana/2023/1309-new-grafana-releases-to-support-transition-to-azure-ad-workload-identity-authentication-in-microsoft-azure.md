# 新版 Grafana 发布，支持在 Microsoft Azure 中迁移到 Azure AD Workload Identity 认证

> 原文标题：New Grafana releases to support transition to Azure AD Workload Identity authentication in Microsoft Azure
> 原文链接：https://grafana.com/blog/new-grafana-releases-to-support-transition-to-azure-ad-workload-identity-authentication-in-microsoft-azure/
> 发布日期：2023-09-30

---


## 核心要点

- 下载 Grafana 10.1.4
- 下载 Grafana 9.5.12
- 希望使用 WI 认证的用户应升级到 Grafana 10.1、10.0 或 9.5 的最新版本
- 为帮助完成这一迁移，Grafana Labs 与 Microsoft 合作开发并发布了支持 WI 认证（替代 Pod Identity 认证）的 Grafana 更新
- 如有任何问题，请通过 Grafana Labs Community Slack 或你惯常的 Grafana 支持渠道联系我们

## 导读

2023 年 10 月 1 日（周日），Microsoft Azure 将停用 [Azure Active Directory (AAD) Pod Identity](https://learn.microsoft.com/en-us/azure/aks/use-azure-ad-pod-identity) 这一认证机制，改用 [Azure AD Workload Identity (WI) 认证](https://learn.microsoft.com/en-us/azure/aks/workload-identity-overview?tabs=dotnet)。

---

为帮助完成这一迁移，Grafana Labs 与 Microsoft 合作开发并发布了支持 WI 认证（替代 Pod Identity 认证）的 Grafana 更新。希望使用 WI 认证的用户应升级到 Grafana 10.1、10.0 或 9.5 的最新版本。

- [下载 Grafana 10.1.4](https://grafana.com/grafana/download/10.1.4?pg=new-grafana-releases-to-support-transition-to-azure-ad-workload-identity-authentication-in-microsoft-azure&plcmt=in-text)
- [下载 Grafana 10.0.8](https://grafana.com/grafana/download/10.0.8?pg=new-grafana-releases-to-support-transition-to-azure-ad-workload-identity-authentication-in-microsoft-azure&plcmt=in-text)
- [下载 Grafana 9.5.12](https://grafana.com/grafana/download/9.5.12?pg=new-grafana-releases-to-support-transition-to-azure-ad-workload-identity-authentication-in-microsoft-azure&plcmt=in-text)

使用 AAD Pod Identity 对 Azure 资源做认证的 Grafana 用户，应迁移到 WI 认证，以免在使用以 AAD 认证配置的数据源（Azure Monitor 与 Prometheus）时遇到潜在故障或问题。

WI 认证配置说明见 [Grafana 文档](https://grafana.com/docs/grafana/next/datasources/azure-monitor/?pg=new-grafana-releases-to-support-transition-to-azure-ad-workload-identity-authentication-in-microsoft-azure&plcmt=in-text#configure-workload-identity)。

下图示意两种认证方式凭据来源的差异：

```
   Pod Identity（已弃用）                 Workload Identity（推荐）
   ┌──────────────────────┐              ┌──────────────────────┐
   │  AKS Pod             │              │  AKS Pod             │
   │    │                 │              │    │                 │
   │    ▼                 │              │    ▼                 │
   │  NMI 拦截 IMDS 请求  │              │  投影的 SA token     │
   │    │                 │              │  （ServiceAccount）  │
   │    ▼                 │              │    │                 │
   │  Azure AD 换取 token │              │    ▼                 │
   └──────────────────────┘              │  Azure AD 换取 token │
      token 与 Pod 绑定较松               └──────────────────────┘
                                            基于 OIDC 联邦信任
```

Workload Identity 把身份绑定在 Kubernetes ServiceAccount 上，通过 OIDC 联邦信任换取 Azure token，不再依赖节点上运行的 NMI 组件。

> 💡 **译注**：Pod Identity 依赖 AKS 节点上的 NMI（Node Managed Identity）拦截 IMDS 请求，属于「节点侧代理」模式；Workload Identity 则用 Kubernetes 的 projected service account token 与 Azure AD 做 OIDC 联邦，属于「标准 OIDC」模式。后者可跨云、可在非 AKS 的 Kubernetes 上使用，也是微软当前主推的方向。

如有任何问题，请通过 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=new-grafana-releases-to-support-transition-to-azure-ad-workload-identity-authentication-in-microsoft-azure&plcmt=in-text) 或你惯常的 Grafana 支持渠道联系我们。

---

## 总结

**关键结论**

- 下载 Grafana 10.1.4
- 下载 Grafana 9.5.12
- 希望使用 WI 认证的用户应升级到 Grafana 10.1、10.0 或 9.5 的最新版本

*（本段由正文结构与核心要点自动整理。）*
