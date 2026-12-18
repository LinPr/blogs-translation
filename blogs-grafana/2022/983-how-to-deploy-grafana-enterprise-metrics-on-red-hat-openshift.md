# 如何在 Red Hat OpenShift 上部署 Grafana Enterprise Metrics

> 原文标题：How to deploy Grafana Enterprise Metrics on Red Hat OpenShift
> 原文链接：https://grafana.com/blog/how-to-deploy-grafana-enterprise-metrics-on-red-hat-openshift/
> 发布日期：2022-08-05

---

## 核心要点

- Grafana Enterprise Metrics（GEM）新增 **Red Hat OpenShift 4.x** 支持；它是继 Grafana Enterprise Logs（2022 年 5 月）之后，第二个支持 OpenShift 的 Grafana Enterprise 产品。
- GEM 由开源项目 **Grafana Mimir** 驱动，由 Mimir 的 maintainer 构建，在指标采集、存储与管理控制上有专门设计，目标是安全地大规模运行并显著降低运维成本。
- 部署前提有两条：GEM Helm Chart 版本需 **≥ 3.0.0**；OpenShift 里叫「project」的东西等价于 Kubernetes 的 namespace。
- 关键差异是安全模型：OpenShift 用 **Security Context Constraints（SCC）** 而非 **Pod Security Policy（PSP）**。Helm Chart 通过 `rbac.type=scc` 让你显式选择。
- 一条 `helm install` 命令加三个 `--set` 就够：`enterprise.enabled=true`、`rbac.create=true`、`rbac.type=scc`；不设 `enterprise.enabled=true` 装上的会是开源版 Mimir。
- 默认配置面向测试：block storage 用 Minio，生产建议的 memcache 默认关闭，需要手动打开 5 个 memcached（含 exporter）。

## 导读

这是一篇实操向的部署指南，篇幅不长但把几个容易踩的点都点到了：Helm Chart 版本门槛、project 与 namespace 的对应关系、以及 OpenShift 与普通 Kubernetes 在安全模型上的分叉（SCC vs PSP）。命令本身只有四条，真正的信息量在「哪些默认值是给测试用的」——Minio 和关闭的 memcache 意味着照抄这套配置上生产会留隐患。如果你要把 Mimir 或 GEM 铺到 OpenShift 上，这篇可以当成一份最小可用的起点清单。

---

在 Grafana Labs，我们一直在想办法为客户提供更多运行 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=body-txt)（GEM）的平台选择。作为这项使命的一部分，我们很高兴地宣布 GEM 已新增对 Red Hat OpenShift 4.x 的支持。

你可能已经知道，GEM 是一款领先的企业级指标解决方案。它在指标采集、存储和管理控制上有独特的做法，让公司能够安全地大规模运行，并显著降低运维成本。GEM 由 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 开源项目驱动，用于云原生指标聚合，并由该项目的 maintainer 构建。

Red Hat OpenShift 是领先的本地部署（on-premises）企业级 [Kubernetes](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 方案之一，同时也能运行在各种云环境中。我们最近刚为 [Grafana Enterprise Logs 增加了 Red Hat OpenShift 4.x 支持](https://grafana.com/blog/2022/05/26/how-to-deploy-grafana-enterprise-logs-on-red-hat-openshift/?pg=blog&plcmt=body-txt)。现在，那些已经把 OpenShift 作为标准、或在云厂商环境或本地使用 OpenShift 的客户，都可以用上 Grafana Enterprise Metrics 了。

通过把 Red Hat OpenShift 和 GEM 结合起来，Grafana Labs 为你提供了一个将两者都用于企业级指标方案的机会。它保证指标被采集起来，并且可以用 [PromQL](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=blog&plcmt=body-txt) 这个极其强大灵活的查询语言来获取信息。这样一来，你就能及时定位问题，并仅凭采集到的指标与 PromQL 就完成指标分析。

把它配起来很容易，我们开始吧。

## 如何在 OpenShift 上部署 Grafana Enterprise Metrics

在下面的例子里，我们会用默认配置在 OpenShift 上部署 GEM。同时我们假设你持有有效的 GEM license，并且使用 Minio 作为 bucket，而不是 AWS、Google 或 Azure。

开始之前有几点需要注意：要支持 OpenShift，请确认你使用的是 3.0.0 或更高版本的 GEM Helm Chart。另外，OpenShift 里的「project」作用等同于 namespace。

与其他 Kubernetes 方案不同，OpenShift 使用 Security Context Constraints（SCC）而不是 Pod Security Policy（PSP）。为了让你能灵活选择这两种安全模型中的任意一种，Helm Chart 允许你显式指定。

下图是这套部署里各部分的对应关系——从 OpenShift 的安全模型到最终跑起来的 Mimir 组件：

![部署路径：先在 OpenShift 里建 project（等价于 namespace），再用 Helm 安装 mimir-distributed chart 并打开 enterprise 与 SCC 两个开关，chart 渲染出 GEM 全套组件，最后由 tokengen job 产出管理员 token。](/images/posts/grafana/983-how-to-deploy-grafana-enterprise-metrics-on-red-hat-openshift/01-deploy-steps.svg)

第 1 步：创建一个用于部署 GEM 的 project `oc new-project ${PROJECT_NAME}`

第 2 步：添加 Grafana Helm chart 仓库

```
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
```

第 3 步：把 chart 部署到你的 OpenShift 集群

在这个例子里，`ocp-gem` 是创建 license 时的集群名，同时也被用作下面 helm 命令里的 release 名（`${GEM_CLUSTER_NAME}`）。

```
helm install ${GEM_CLUSTER_NAME} \
grafana/mimir-distributed \
--set 'enterprise.enabled=true' \
--set 'rbac.create=true' \
--set 'rbac.type=scc' \
--set-file 'license.contents=./license.jwt' \
--namespace ${PROJECT_NAME}
```

这三个属性分别用于启用企业版 GEM、启用 RBAC、以及把安全策略设为 Security Context Constraints（SCC）：

```
--set 'enterprise.enabled=true'
--set 'rbac.create=true'
--set 'rbac.type=scc'
```

注意：如果没有把 `enterprise.enabled=true` 设为 true，装上的会是 Grafana Mimir 的开源版本。

第 4 步：检查运行 tokengen job 的那个 Pod 的状态。

一旦它完成，查看该 job 的日志以拿到新的管理员 token：

`oc logs ${TOKEN_GEN_POD_NAME} -n ${PROJECT_NAME}`

等上几分钟，再运行 `oc get pods -n ${PROJECT_NAME}`，你应该就能看到 GEM 的各组件 Pod 在运行，而 tokengen 那个 job 显示为已完成。在 OpenShift UI 里查看这些 Pod 和 token job 的状态，效果是一样的。

如果你部署 GEM 是为了在生产环境使用，Grafana Enterprise 支持团队可以帮你把它配置成符合你需求的样子。默认情况下 Minio 被用作测试用途的 block storage，而生产环境推荐的 memcache 是关闭的。要改这些设置，编辑 `values.yaml` 文件，把 `minio.enabled.false` 设上，然后为下面这 5 个 memcached 逐个启用 memcache：

```
memcachedExporter:
  # -- Whether memcached metrics should be exported
  enabled: true

chunks-cache:
  # -- Specifies whether memcached based chunks-cache should be enabled
  enabled: true

index-cache:
  # -- Specifies whether memcached based index-cache should be enabled
  enabled: true

metadata-cache:
  # -- Specifies whether memcached based metadata-cache should be enabled
  enabled: true

results-cache:
  # -- Specifies whether memcached based results-cache should be enabled
  enabled: true
```

现在你就准备好了！其他你平时配置 GEM 要做的事（比如定义 bucket）都可以照常处理。之后无论 OpenShift 跑在哪里——本地、AWS、GCP、Azure 等等——你都可以部署 GEM。

如果你有兴趣试用 Grafana Enterprise Metrics，请[联系我们](https://grafana.com/contact?pg=blog&plcmt=body-txt)！

> 💡 **译注**：为什么这里要专门提 SCC 和 PSP？因为 GEM/Mimir 的 Pod 需要以特定用户运行、需要读挂载的配置与 license，这些在 Pod 安全模型里都要被显式放行。PSP 在 Kubernetes 1.21 之后已被废弃、1.25 移除，而 OpenShift 上的准入控制走的是它自己的 SCC 机制，两套 API 不通用。Chart 让你用 `rbac.type` 选模型，本质是让同一份 chart 能在两种集群上生成各自合法的安全上下文对象，而不是让 GEM 去适配某个固定的默认值——这也是「支持 OpenShift」这件事里最容易被忽略的一处工作。

---

## 总结

- **支持范围**：GEM 现在支持 Red Hat OpenShift 4.x，无论 OpenShift 跑在本地、AWS、GCP 还是 Azure。它和 Grafana Enterprise Logs 一起，构成了 Grafana Enterprise 产品线对 OpenShift 的完整覆盖。
- **两个前置条件别漏**：GEM Helm Chart 必须 ≥ 3.0.0；OpenShift 的 project 就是 namespace，`oc new-project` 建的就是它。
- **三个 `--set` 决定装的是什么**：`enterprise.enabled=true` 决定 GEM 还是开源 Mimir，`rbac.create=true` 打开 RBAC，`rbac.type=scc` 切到 OpenShift 的安全模型。少设第一个，后面全部白做。
- **默认配置是测试配置**：Minio 只用于测试，生产推荐的 memcache 默认全关。上生产前要改 `values.yaml` 关掉 Minio、并打开 chunks/index/metadata/results 四个 cache 加 memcachedExporter。
- **token 在 job 日志里**：部署后不要等 Pod 全绿就结束，`oc logs ${TOKEN_GEN_POD_NAME} -n ${PROJECT_NAME}` 拿到的管理员 token 才是后续操作的凭据。
