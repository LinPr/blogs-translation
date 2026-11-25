# 如何用 Workload Identity Federation 安全地把 Grafana 连接到 Google BigQuery

> 原文标题：How to securely connect Grafana to Google BigQuery using Workload Identity Federation
> 原文链接：https://grafana.com/blog/how-to-securely-connect-grafana-to-google-bigquery-using-workload-identity-federation/
> 发布日期：2024-12-18

---


## 核心要点

- 这支持大量场景，例如为日志分析、账单数据、销售指标、流量分析和数字营销活动跟踪创建 dashboard
- 在 GKE 集群中运行的工作负载，可以通过 GKE 的 Workload Identity Federation 安全访问 Google Cloud API
- 如果你在 Autopilot 模式下于 GKE 运行 Grafana，Workload Identity Federation 默认启用
- 必须先启用集群级别的 Workload Identity Federation，才能为节点池启用
- 借助 Grafana 的 Google BigQuery 数据源插件，你可以直接在 Grafana 中查询并可视化 BigQuery 的数据

## 导读

*Umesh Pawar 是 Searce 的高级云工程师，也是 Grafana and Friends Delhi 用户组的联合组织者。过去两年他专注于基础设施与应用现代化，以及包括 Grafana LGTM Stack 在内的可观测性方案。*（全文分 4 个小节展开。）

---

借助 Grafana 的 [Google BigQuery 数据源插件](https://grafana.com/grafana/plugins/grafana-bigquery-datasource/?pg=how-to-securely-connect-grafana-to-google-bigquery-using-workload-identity-federation&plcmt=in-text)，你可以直接在 Grafana 中查询并可视化 BigQuery 的数据。这支持大量场景，例如为日志分析、账单数据、销售指标、流量分析和数字营销活动跟踪创建 dashboard。

在 Google Kubernetes Engine（GKE）上运行 Grafana 并把 BigQuery 作为数据源连接时，务必把安全放在首位。本文探讨 Workload Identity Federation 如何帮助你把运行在 GKE 上的 Grafana 实例安全地连接到 Google BigQuery 服务，而无需暴露 service account key。

下图展示这种免密钥的认证路径：

```
   ┌──────────────── GKE 集群 ────────────────┐
   │  ┌──────────────┐    ┌─────────────────┐ │
   │  │ Grafana Pod  │───▶│ KSA（K8s SA）   │ │
   │  └──────────────┘    │ 注解指向 GSA    │ │
   │                      └────────┬────────┘ │
   └───────────────────────────────┼──────────┘
                                   │ ① 签发投射令牌
                                   ▼
                    ┌──────────────────────────────┐
                    │ Workload Identity 池         │
                    │ PROJECT_ID.svc.id.goog       │
                    └──────────────┬───────────────┘
                                   │ ② STS 交换
                                   ▼
                    ┌──────────────────────────────┐
                    │ GSA（IAM Service Account）   │
                    │ roles/bigquery.admin         │
                    └──────────────┬───────────────┘
                                   │ ③ 短期访问令牌
                                   ▼
                            ┌──────────────┐
                            │ BigQuery API │
                            └──────────────┘
```

全程没有下载任何 JSON 密钥文件——凭证通过集群内的投射令牌与 IAM 绑定即时换取。

## 使用 Workload Identity Federation 向 GCP 认证

在 GKE 集群中运行的工作负载，可以通过 GKE 的 [Workload Identity Federation](https://cloud.google.com/iam/docs/workload-identity-federation) 安全访问 Google Cloud API。

如果你在 [Autopilot](https://cloud.google.com/kubernetes-engine/docs/concepts/autopilot-overview) 模式下于 GKE 运行 Grafana，Workload Identity Federation 默认启用。若运行在 [Standard](https://cloud.google.com/kubernetes-engine/docs/concepts/choose-cluster-mode) 模式下，则需用 Google Cloud CLI 或 Google Cloud 控制台在集群和节点池上启用。必须先启用集群级别的 Workload Identity Federation，才能为节点池启用。

在新集群上启用：

```
gcloud container clusters create CLUSTER_NAME \
    --location=LOCATION \
    --workload-pool=PROJECT_ID.svc.id.goog
```

在已有集群上启用：

```
gcloud container clusters update CLUSTER_NAME \
    --location=LOCATION \
    --workload-pool=PROJECT_ID.svc.id.goog
```

## 配置 Grafana 使用 GKE 的 Workload Identity Federation

要让你的 GKE 应用——这里是 Grafana——使用 GKE 的 Workload Identity Federation 向 Google Cloud API 认证，你需要为具体 API 创建 IAM 策略。

如果你使用 Helm chart，直接把下面的代码改到 `values.yaml` 里。

如果你以 [Kubernetes Deployment](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) 方式部署，则为 Grafana 创建一个 [Kubernetes service account](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/) 来使用。你也可以用任意命名空间下已有的 Kubernetes service account。如果不给工作负载指派 service account，Kubernetes 会指派该命名空间下的 `default` service account。

给你的 IAM service account 授予它在具体 Google Cloud API 上所需的角色。在我们的场景中，Grafana 需要查询 BigQuery API，所以我们给它 [BigQuery Admin 角色](https://cloud.google.com/bigquery/docs/access-control#bigquery.admin)（但总体上，请始终遵循最小权限原则）。

```
gcloud projects add-iam-policy-binding IAM_SA_PROJECT_ID \
    --member "serviceAccount:IAM_SA_NAME@IAM_SA_PROJECT_ID.iam.gserviceaccount.com" \
    --role "ROLE_NAME"
```

创建一个 [IAM allow policy](https://cloud.google.com/iam/docs/policies)，让 Kubernetes service account 有权模拟（impersonate）该 IAM service account。作为良好实践，应只授予应用实际需要访问的 Google Cloud 资源的权限。你必须拥有在项目中创建 allow policy 的相关 IAM 权限。

在下面的代码块中，`KSA_NAME` 表示绑定到 Grafana 工作负载的 Kubernetes service account 名称，`NAMESPACE` 表示 Grafana 部署所在的命名空间。

```
gcloud iam service-accounts add-iam-policy-binding IAM_SA_NAME@IAM_SA_PROJECT_ID.iam.gserviceaccount.com \
    --role roles/iam.workloadIdentityUser \
    --member "serviceAccount:PROJECT_ID.svc.id.goog[NAMESPACE/KSA_NAME]"
```

现在我们需要给 Kubernetes service account 打注解，让 GKE 看到两个 service account 之间的关联。*注：如果你通过 Helm 部署，跳过这一步，改为在 Helm chart 上加注解，如上一步所示。*

```
kubectl annotate serviceaccount KSA_NAME \
    --namespace NAMESPACE \
iam.gke.io/gcp-service-account=IAM_SA_NAME@IAM_SA_PROJECT_ID.iam.gserviceaccount.com
```

## 为 Grafana 配置 Google BigQuery 数据源

如前所述，[Google BigQuery 数据源插件](https://grafana.com/grafana/plugins/grafana-bigquery-datasource/?pg=how-to-securely-connect-grafana-to-google-bigquery-using-workload-identity-federation&plcmt=in-text)让你可以在 Grafana 中查询和可视化 Google BigQuery 数据。

### 安装插件

1. 打开 BigQuery 插件主页。
2. 在右侧点击 **Install** 按钮。

### 确认插件已安装

1. 在 Grafana 中进入 **Configuration > Data sources**。
2. 在右上角点击 **Add data source** 按钮。
3. 在搜索框中搜索 Google BigQuery，并悬停在 Google BigQuery 搜索结果上。
4. 点击 Google BigQuery 的 **Select** 按钮。如果 **Select** 按钮可以点击，说明已安装。

### 认证

在 GKE 上运行 Grafana 时，通过 Workload Identity Federation 自动获取凭证，请确保该 service account 已被授予对 BigQuery API 的读取权限。

### 查询数据源

查询编辑器可用于查询 Google BigQuery 数据源。查询中可以使用[宏（macros）](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/query/macros/?pg=how-to-securely-connect-grafana-to-google-bigquery-using-workload-identity-federation&plcmt=in-text)，它能简化语法、让查询更加动态。SQL 查询编辑器对标准 SQL 支持完善，并提供以下自动补全：

- BigQuery 标准 SQL 语言语法
- BigQuery dataset、表和列
- 宏与模板变量

## 进一步学习

想深入这个话题，可以参考关于 GKE Workload Identity Federation 的[这些文档](https://cloud.google.com/kubernetes-engine/docs/how-to/workload-identity)，以及这个专讲 Grafana BigQuery 数据源插件的[页面](https://grafana.com/grafana/plugins/grafana-bigquery-datasource/?pg=how-to-securely-connect-grafana-to-google-bigquery-using-workload-identity-federation&plcmt=in-text)。

> 💡 **译注**：Workload Identity Federation 的核心是「信任委托 + 短期凭证」：Kubernetes service account（KSA）并不持有任何 Google 凭证，GKE 的 metadata server 会为它签发一个投射令牌（projected token），GCP 的 Security Token Service 校验该令牌的签发方（即 `PROJECT_ID.svc.id.goog` 这个 workload pool）后，换取一个短期的 federated token，再用它模拟 IAM service account 拿到最终访问令牌。整个链条的关键是 `roles/iam.workloadIdentityUser` 这个绑定——它决定了「哪些 KSA 可以扮演哪个 GSA」。相比把 JSON 密钥塞进 Secret，这种做法的好处是：没有长期密钥可泄露、审计日志能直接落到具体 Pod、密钥轮换由平台自动完成。需要注意的是，注解必须加在 Pod 实际使用的那个 KSA 上，加了注解却忘了授权绑定，或者授权绑定了却忘了注解，是两个最常见的失败点。

*想了解更多 Grafana 数据源？看看我们的[数据源文档](https://grafana.com/docs/grafana/latest/datasources/?pg=blog&plcmt=body-txt)。*

---

## 总结

**关键结论**

- 这支持大量场景，例如为日志分析、账单数据、销售指标、流量分析和数字营销活动跟踪创建 dashboard
- 在 GKE 集群中运行的工作负载，可以通过 GKE 的 Workload Identity Federation 安全访问 Google Cloud API
- 如果你在 Autopilot 模式下于 GKE 运行 Grafana，Workload Identity Federation 默认启用

**行文脉络**

- 使用 Workload Identity Federation 向 GCP 认证
- 配置 Grafana 使用 GKE 的 Workload Identity Federation
- 为 Grafana 配置 Google BigQuery 数据源
- 进一步学习

*（本段由正文结构与核心要点自动整理。）*
