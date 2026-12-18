# 如何在 Red Hat OpenShift 上部署 Grafana Enterprise Logs

> 原文标题：How to deploy Grafana Enterprise Logs on Red Hat OpenShift
> 原文链接：https://grafana.com/blog/how-to-deploy-grafana-enterprise-logs-on-red-hat-openshift/
> 发布日期：2022-05-27

---

## 核心要点

- Grafana Enterprise Logs（GEL）从这一版开始正式支持 Red Hat OpenShift 4.x，可以跑在本地机房，也可以跑在 AWS、GCP、Azure 上。
- 部署只依赖 Helm Chart（`grafana/enterprise-logs`），但**必须使用 2.0.4 或更高版本**，低版本没有 OpenShift 支持。
- OpenShift 用 Security Context Constraints（SCC）取代了 Kubernetes 的 Pod Security Policy（PSP），所以部署时要显式设 `rbac.sccEnabled=true`、`rbac.pspEnabled=false`，两个开关必须成对出现。
- 安装后从 `tokengen` job 的日志里取管理员 token：`oc logs ${TOKEN_GEN_POD_NAME} -n ${PROJECT_NAME}`，这个 token 是后续所有 GEL 操作的入口。
- 默认配置用 Minio 存 chunk、memcache 全关，这只适合验证；上生产要关掉 `minio` 并为 `loki-distributed` 打开五组 memcached（chunks / frontend / index-queries / index-writes）。
- GEL 由 Loki 的开源实现驱动，查询侧因此直接复用 LogQL，可以从日志即时构建指标。

## 导读

这是一篇部署指南，回答的是「GEL 能不能装在 OpenShift 上、怎么装」。答案分两层：一是版本与安全模型的对齐——Helm Chart 要 2.0.4+，并且要在 SCC 和 PSP 之间明确选一个；二是部署完之后的「默认值陷阱」——Minio 和关闭的 memcache 只是为了让 `helm install` 能一次跑通，生产环境必须替换。跟着四条 `oc`/`helm` 命令走一遍，你能得到一个可用的 GEL 集群，也能理解那几个 `--set` 到底在改什么。

---

在 Grafana Labs，我们一直在想办法让客户可以选择在哪些平台上运行 [Grafana Enterprise Logs（GEL）](https://grafana.com/products/enterprise/logs/?pg=blog&plcmt=body-txt)。作为这项努力的一部分，我们很高兴地宣布 GEL 现已支持 Red Hat OpenShift 4.x。

[你可能已经了解](https://grafana.com/go/webinar/grafana-enterprise-logs-logging-with-security-and-scale/?pg=blog&plcmt=body-txt)，GEL 是一款领先的企业级日志方案。它在日志索引、存储和管理控制上有独特的设计，让企业能够安全地大规模运行，并显著降低运营成本。GEL 由云原生日志聚合开源项目 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 驱动，并由该项目的维护者构建。

Red Hat OpenShift 是领先的本地部署企业级 [Kubernetes](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 方案之一，也能运行在各种云环境中。现在，那些已经标准化到 OpenShift、或在云厂商或本地环境中使用 OpenShift 的客户都可以用上 GEL 了。

通过把 Red Hat OpenShift 与 GEL 结合起来，Grafana Labs 为你的企业日志方案提供了同时利用两者的机会。它确保日志被采集起来，并可以用 [LogQL](https://grafana.com/docs/enterprise-logs/latest/loki/logql/?pg=how-to-deploy-grafana-enterprise-logs-on-red-hat-openshift&plcmt=in-text#logql-log-query-language?pg=blog&plcmt=body-txt) 来获取信息——这是一种极其强大且灵活的日志查询语言。由此，你能够及时定位问题，也能分析那些仅用日志和 LogQL 就能构建出来的[指标](https://grafana.com/docs/enterprise-logs/latest/loki/logql/metric_queries/?pg=how-to-deploy-grafana-enterprise-logs-on-red-hat-openshift&plcmt=in-text#metric-queries?pg=blog&plcmt=body-txt)。

这套东西搭建起来很简单，我们开始吧。

## 在 OpenShift 上部署 GEL

下面的示例用默认配置在 OpenShift 上部署 GEL。这里假设你持有有效的 GEL license，并且用 Minio 提供 bucket，而不是 AWS、Google 或 Azure。

开始之前有几点需要注意：要支持 OpenShift，请确保你使用的是 [GEL Helm Chart](https://github.com/grafana/helm-charts/tree/main/charts/enterprise-logs) 2.0.4 或更高版本。另外，OpenShift 使用一个叫「project」的概念，它类似于 namespace。

与其他 Kubernetes 方案不同，OpenShift 使用 Security Context Constraints（SCC）而不是 Pod Security Policy（PSP）。为了让你能灵活选择任意一种安全模型来配合 GEL，Helm Chart 允许你显式指定用哪一种。

下图是从 project 到存储的四层结构：

![GEL 在 OpenShift 上的部署结构：project 提供隔离边界，Helm Chart 渲染出各组件的 Deployment，安全模型通过 sccEnabled / pspEnabled 二选一，块存储与缓存则需要在生产环境替换掉默认的 Minio。](/images/posts/grafana/934-how-to-deploy-grafana-enterprise-logs-on-red-hat-openshift/01-deploy-layers.svg)

**Step 1：** 创建一个用于部署 GEL 的项目：

`oc new-project ${PROJECT_NAME}`

**Step 2：** 添加 Grafana 的 Helm charts 仓库：

```
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
```

**Step 3：** 把 chart 部署到你的 OpenShift 集群。在这个示例中，`ocp-test-gel` 是创建 license 时的集群名称，同时也被用作下面 helm 命令里的 release 名（`${GEL_CLUSTER_NAME}`）。

```
helm install ${GEL_CLUSTER_NAME} \
 grafana/enterprise-logs \
 --set loki-distributed.rbac.sccEnabled=true \
 --set loki-distributed.rbac.pspEnabled=false \
 --set-file 'license.contents=./license.jwt' \
 --namespace ${PROJECT_NAME}
```

这两个属性分别用于关闭 Pod Security Policy（PSP）并启用 Security Context Constraints（SCC）：

```
--set loki-distributed.rbac.sccEnabled=true 
--set loki-distributed.rbac.pspEnabled=false
```

**Step 4：** 检查运行 `tokengen` job 的 Pod 状态，等它完成后，查看该 job 的日志以获取新的管理员 token：

`oc logs ${TOKEN_GEN_POD_NAME} -n ${PROJECT_NAME}`

几分钟后，运行 `oc get pods -n ${PROJECT_NAME}` 应该能看到各组件 Pod 陆续就绪（原文此处附有终端截图）。

下面是从 OpenShift UI 里看到的运行中 Pod 与已完成的 token job（原文此处附有界面截图）。

如果你要把 GEL 部署到生产环境使用，Grafana Enterprise Support 可以帮你配置成符合需求的样子。默认情况下，Minio 被用作块存储，仅供测试；而生产环境推荐的 memcache 是关闭的。要改动这些，请编辑 `values.yaml`，把 `minio.enabled` 设为 `false`（原文写作 `minio.enabled.false`），然后在 `loki-distributed` 段落下面为 memcache 添加以下内容：

```
memcachedExporter:
  enabled: true
memcachedChunks:
  enabled: true
memcachedFrontend:
  enabled: true
memcachedIndexQueries:
  enabled: true
memcachedIndexWrites:
  enabled: true
```

现在就可以开始了！其余你平时配置 GEL 要做的事（比如定义 bucket）照常处理即可。之后无论你把 OpenShift 跑在本地、AWS、GCP 还是 Azure，都可以部署它。

> 💡 **译注**：为什么这两个开关必须成对设置？因为它们是同一个问题的两种答案：Pod 要以什么身份、带哪些能力运行，由集群的安全策略决定。OpenShift 4.x 的安全模型是 SCC，它通过 `SecurityContextConstraints` 对象把权限授予 ServiceAccount；而 PSP 是上游 Kubernetes 早期的那套机制。chart 把二者做成互斥开关（`rbac.sccEnabled` / `rbac.pspEnabled`），就是为了让你在渲染模板时只生成其中一套 RBAC 资源——如果集群根本不认 PSP，生成的 RoleBinding 就指向一个不存在的资源，Pod 起不来；反过来只开 PSP 而集群只认 SCC，Pod 同样拿不到权限。所以部署前先用 `oc get scc` 确认集群的安全模型，再决定这两个值。另外 `--set-file 'license.contents=./license.jwt'` 是把整个 JWT 文件内容作为字符串注入，路径相对执行 `helm` 的当前目录，换机器部署时最容易错的就是这一步。

*如果你有兴趣试用 Grafana Enterprise Logs，请[联系我们](https://grafana.com/contact?about=grafana-enterprise-logs%3Fpg&plcmt=body-txt&pg=how-to-deploy-grafana-enterprise-logs-on-red-hat-openshift)！*

## 总结

- **先确认版本与安全模型。** GEL Helm Chart 必须 ≥ 2.0.4，`sccEnabled=true` 与 `pspEnabled=false` 必须成对设置；这是 OpenShift 与普通 Kubernetes 部署差异最大的地方，也是最容易漏的一步。
- **`project` 就是 namespace。** OpenShift 只是换了叫法并附加了额外的策略约束，`--namespace ${PROJECT_NAME}` 与 `oc new-project` 里的名字必须一致。
- **token 要从 `tokengen` 的 job 日志里取。** 装完之后执行 `oc logs ${TOKEN_GEN_POD_NAME} -n ${PROJECT_NAME}` 拿到管理员 token；这一步被跳过的话，GEL 起来了也用不了。
- **默认值是「能跑起来」，不是「能上生产」。** Minio 与关闭的 memcache 只适合验证；生产要换成对象存储，并按 chunk / frontend / index-queries / index-writes 分别开启 memcached，否则查询延迟会明显偏高。
- **平台无关性来自 Helm。** 同一套 chart 在本地、AWS、GCP、Azure 的 OpenShift 上通用，差异只在 storage class 与 bucket 配置。

一句话概括：在 OpenShift 上跑 GEL，难的从来不是那四条命令，而是记住「SCC 开、PSP 关」和「Minio 只用于测试」这两个前提。
