# VictoriaMetrics 通过 Red Hat OpenShift Operator 认证

> 原文标题：VictoriaMetrics Achieves Red Hat OpenShift Operator Certification
> 原文链接：https://victoriametrics.com/blog/openshift-certification/
> 发布日期：2025-12-15

---


## 核心要点

- 此前，该 operator 已发布到社区目录，因此 k8s 与 OKD 用户都可以从 OperatorHub.io 安装它
- 该认证授予那些满足「为企业云部署提供可扩展、有支持、安全的 operator」要求的 Red Hat 合作伙伴
- 该项目将 VictoriaMetrics 认证为一种能够在混合云与多云环境中实现可移植性与运维效率的解决方案
- 该认证保证了高水平的安全性、可靠性与生命周期管理，使 VictoriaMetrics 成为 OpenShift 环境中关键业务监控的理想选择
- VictoriaMetrics 已获得 Red Hat OpenShift 认证

## 导读

VictoriaMetrics 已获得 Red Hat OpenShift 认证。该认证授予那些满足「为企业云部署提供可扩展、有支持、安全的 operator」要求的 Red Hat 合作伙伴。

---

[](https://victoriametrics.com/blog/openshift-certification/openshift-operatorhub.webp)VictoriaMetrics 已上架 Red Hat OpenShift OperatorHub

该项目将 VictoriaMetrics 认证为一种能够在混合云与多云环境中实现可移植性与运维效率的解决方案。

Red Hat OpenShift Operator 认证验证了我们的 Operator 符合 Red Hat 在质量、安全与集成方面的严格标准，确保 VictoriaMetrics 可以在 Red Hat OpenShift 环境中原生部署与管理。

这一认证为在 OpenShift 上运行 VictoriaMetrics 产品的用户带来了几项关键收益：

- 已验证的兼容性

  VictoriaMetrics Operator 在所有受支持的 OpenShift 平台版本上均已完整测试并受支持。

  [关于 VictoriaMetrics 在 OpenShift 中集成的细节见我们的文档](https://docs.victoriametrics.com/victoriametrics/integrations/openshift/)

- 简化部署

  通过 OpenShift OperatorHub 即可轻松发现、安装与管理你的 VictoriaMetrics、VictoriaLogs 或 VictoriaTraces 实例。

- 企业级保障

  该认证保证了高水平的安全性、可靠性与生命周期管理，使 VictoriaMetrics 成为 OpenShift 环境中关键业务监控的理想选择。

此前，[该 operator 已发布到社区目录](https://operatorhub.io/operator/victoriametrics-operator)，因此 k8s 与 OKD 用户都可以从 OperatorHub.io 安装它。

下图示意认证前后 operator 的分发渠道差异：

```
  认证前                                认证后
  ┌──────────────────────────┐        ┌──────────────────────────┐
  │ OperatorHub.io           │        │ Red Hat OpenShift        │
  │ （社区目录）             │        │ OperatorHub（官方认证）  │
  │  ├─ Kubernetes           │        │  ├─ OpenShift 全版本支持 │
  │  └─ OKD                  │        │  ├─ 安全与生命周期审查   │
  └──────────────────────────┘        │  └─ 企业级支持保障       │
                                       └──────────────────────────┘
             │                                     │
             └──────── 同一 operator 镜像 ─────────┘
```

> 💡 **译注**：Operator 认证与「镜像在 OpenShift 上能跑」不是一回事。Red Hat 的认证流程会审查 operator 的 CSV（ClusterServiceVersion）元数据、RBAC 权限范围、升级路径、以及镜像是否来自受信任仓库等，通过后才出现在 OpenShift 内置的 OperatorHub 中。这相当于给企业用户提供了一个「可在受支持平台上一键安装并获厂商支持」的保证。

---

## 总结

**关键结论**

- 此前，该 operator 已发布到社区目录，因此 k8s 与 OKD 用户都可以从 OperatorHub.io 安装它
- 该认证授予那些满足「为企业云部署提供可扩展、有支持、安全的 operator」要求的 Red Hat 合作伙伴
- 该项目将 VictoriaMetrics 认证为一种能够在混合云与多云环境中实现可移植性与运维效率的解决方案

*（本段由正文结构与核心要点自动整理。）*
