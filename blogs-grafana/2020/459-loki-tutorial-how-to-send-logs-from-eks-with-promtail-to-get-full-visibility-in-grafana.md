# Loki 教程：用 Promtail 把 EKS 的日志送进 Grafana，拿到完整可见性

> 原文标题：Loki tutorial: How to send logs from EKS with Promtail to get full visibility in Grafana
> 原文链接：https://grafana.com/blog/loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana/
> 发布日期：2020-07-22

---

## 核心要点

- Promtail 以 DaemonSet 部署（chart `loki/promtail` 0.23.2 / app v1.5.0），每个节点一个 Pod，集群扩缩容时采集端自动跟随；集群本身用 `eksctl create cluster --name loki-promtail --managed` 建，约 15 分钟。
- Promtail 复用 Prometheus 的 service discovery，只要 `scrape_configs` 与 Prometheus 保持一致，日志与指标就会带上同一套 label，这是后续关联查询的前提。
- 三类日志分三步接入：容器 stdout（默认）→ 通过 systemd journal 抓 `kubelet.service` 等节点日志 → 通过 `eventrouter` 抓 Kubernetes Events。
- 抓 journal 需要额外挂载 `hostPath: /var/log/journal` 并配 `extraVolumes` / `extraVolumeMounts`，只改 `extraScrapeConfigs` 是不够的。
- 用 `pipelineStages` 的 `json` + `labels` stage 把 `event.metadata.namespace` 抽成 namespace label，之后 `{app="eventrouter",namespace="monitoring"}` 就能直接按命名空间筛事件。
- LogQL 的固定套路是先靠 label matcher 缩小范围，再用 `|=` 这类 filter 表达式在剩下的日志里做全文扫描，顺序反了会让 Loki 多扫大量 chunk。

## 导读

这篇回答的是「在 EKS 上怎么把集群里所有日志收进一个地方查」。结论是：一个 Promtail DaemonSet 加上几段 values.yaml 就够，不需要在应用侧改代码，也不需要 sidecar。它值得读的地方在于覆盖了三层日志——容器、节点（kubelet）、控制面事件——并且每一层都给出了可直接抄的配置片段。读完你能拿到完整的 Promtail values 文件结构、理解为什么 journal 抓取必须挂 hostPath、以及 LogQL 里 label matcher 与 filter 的分工。

---

Amazon Elastic Kubernetes Service（[Amazon EKS](https://aws.amazon.com/eks/)）是 AWS 上的全托管 Kubernetes 服务。如果你正在用它，并且想知道怎么在一个地方查询所有日志，答案就是 Loki。通过这篇教程，你会学到如何在 EKS 上部署 Promtail，从而在使用 Grafana 时对集群日志获得完整可见性。我们从转发 Pod 日志开始，然后是节点上的服务，最后是 Kubernetes events。

想在 AWS EC2 上部署 [Promtail agent](https://github.com/grafana/loki/tree/master/docs/clients/promtail) 来查找和分析日志？看我[上一篇教程](https://grafana.com/blog/2020/07/13/loki-tutorial-how-to-set-up-promtail-on-aws-ec2-to-find-and-analyze-your-logs/?pg=loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana&plcmt=in-text)。

想更深入了解 Loki？希望你能参加我们今天这场 [**Logging with Loki: Essential configuration settings**](https://grafana.com/go/logging-with-loki-essential-configuration-settings/?pg=blog&plcmt=body-txt&cta=upcoming-webinars) webinar。现在[注册](https://grafana.com/go/logging-with-loki-essential-configuration-settings/?pg=blog&plcmt=body-txt&cta=upcoming-webinars)，可以现场参加，也可以之后收到回放链接。

## 前提条件

开始之前你需要：

- 已配置好的 [AWS CLI](https://aws.amazon.com/cli/)（执行 `aws configure`）。
- 已安装 [kubectl](https://kubernetes.io/docs/tasks/tools/install-kubectl/) 与 [eksctl](https://kubernetes.io/docs/tasks/tools/install-kubectl/)。
- 一个已配置好 Loki 数据源的 Grafana 实例。

为简单起见，我们会使用 Grafana Cloud 的 Loki 与 Grafana 实例（在[这里](https://grafana.com/products/cloud/?pg=blog&cta=loki-promtail-tutorial&plcmt=in-text)获取 Grafana Cloud Loki 的 30 天免费试用），但如果你运行自己的 Loki 与 Grafana 实例，所有步骤完全一样。

## 搭建集群

本教程使用 [eksctl](https://docs.aws.amazon.com/eks/latest/userguide/getting-started-eksctl.html)，这是一个用于在 Amazon EKS 上创建和管理 Kubernetes 集群的简单命令行工具。AWS 要求创建大量资源，比如 IAM role、安全组和网络，用 eksctl 可以把这些全部简化。

> 我们不会使用 Fargate 集群。如果你想用 Fargate，请注意 DaemonSet 不被允许。在 EKS Fargate 上发送日志的唯一办法是把 fluentd、fluentbit 或 Promtail 作为 sidecar 运行，并把日志 tee 到文件里。具体做法见[这篇博客](https://aws.amazon.com/blogs/containers/how-to-capture-application-logs-when-using-amazon-eks-on-aws-fargate/)。

> 💡 **译注**：这里「tee 到文件」不是随口一说的技巧，而是 Loki 客户端模型决定的。Promtail 的容器采集靠的是发现 `/var/log/pods/...` 下的日志文件并 tail——它读的是文件，不是容器的 stdout 流。Fargate 上既不能跑 DaemonSet、也拿不到节点上的 `/var/log/pods`，所以 sidecar 方案必须先把 stdout 落到一个 Pod 内共享的 emptyDir 文件里，再让同 Pod 的 Promtail 去 tail 这个文件。跳过这一步，采集器会正常启动但永远抓不到任何行。

执行我们的第一条命令：

```
eksctl create cluster --name loki-promtail --managed
```

不妨去拿杯咖啡——这通常要 15 分钟。完成后，你的 kubectl context 应该已经配置好，可以与新建的集群通信。

验证一切正常：

```
kubectl version
Client Version: version.Info{Major:"1", Minor:"18", GitVersion:"v1.18.5", GitCommit:"e6503f8d8f769ace2f338794c914a96fc335df0f", GitTreeState:"clean", BuildDate:"2020-07-04T15:01:15Z", GoVersion:"go1.14.4", Compiler:"gc", Platform:"darwin/amd64"}
Server Version: version.Info{Major:"1", Minor:"16+", GitVersion:"v1.16.8-eks-fd1ea7", GitCommit:"fd1ea7c64d0e3ccbf04b124431c659f65330562a", GitTreeState:"clean", BuildDate:"2020-05-28T19:06:00Z", GoVersion:"go1.13.8", Compiler:"gc", Platform:"linux/amd64"}
```

## 添加 Promtail DaemonSet

要把所有 Pod 日志发出去，我们会在集群里把 [Promtail](https://github.com/cyriltovena/loki/blob/f1db6e61c67e11a622ff90556ee9c43692364176/docs/clients/promtail/README.md) 部署成 DaemonSet。这意味着它会在集群的每个节点上运行。然后我们配置它去宿主机上找到容器的日志。

Promtail 的好处是它使用与 [Prometheus 相同的 service discovery](https://prometheus.io/docs/prometheus/latest/configuration/configuration/)。请确保 Promtail 的 `scrape_configs` 与 Prometheus 的一致。这不仅配置起来更简单，还意味着指标与日志会带上由 Prometheus service discovery 附加的同一套元数据（label）。之后在 Grafana 里查询时，你就能非常快地关联指标与日志。（更多内容见[这里](https://grafana.com/blog/2020/03/31/how-to-successfully-correlate-metrics-logs-and-traces-in-grafana/?pg=loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana&plcmt=in-text)。）

我们使用 helm 3，但用 helm 2 也可以，只要确认已正确[安装 tiller](https://v2.helm.sh/docs/using_helm/)。

添加 Loki 仓库并列出所有可用 chart。

```
helm repo add loki https://grafana.github.io/loki/charts
"loki" has been added to your repositories

helm search repo

NAME                   CHART VERSION   APP VERSION     DESCRIPTION
loki/fluent-bit        0.1.4           v1.5.0          Uses fluent-bit Loki go plugin for gathering lo...
loki/loki              0.30.1          v1.5.0          Loki: like Prometheus, but for logs.
loki/loki-stack        0.38.1          v1.5.0          Loki: like Prometheus, but for logs.
loki/promtail          0.23.2          v1.5.0          Responsible for gathering logs and sending them...
```

如果你想一起安装 Loki、Grafana、[Prometheus](https://grafana.com/oss/prometheus/?pg=loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana&plcmt=in-text) 和 Promtail，可以用 `loki-stack` chart。现在我们先专注 Promtail。新建一个 helm values 文件，我们把[默认值](https://github.com/grafana/loki/blob/master/production/helm/promtail/values.yaml)拉下来，在它基础上改：

```
curl https://raw.githubusercontent.com/grafana/loki/master/production/helm/promtail/values.yaml > values.yaml
```

首先要告诉 Promtail 把日志发到我们的 Loki 实例。下面的例子演示如何发到 [GrafanaCloud](https://grafana.com/products/cloud/?pg=blog&cta=loki-promtail-tutorial&plcmt=in-text)。（替换成你自己的凭据。）如果你用的是 loki-chart 仓库，默认值会发到你自己的 Loki 与 Grafana 实例。

```
loki:
    serviceName: "logs-prod-us-central1.grafana.net"
    servicePort: 443
    serviceScheme: https
    user: <userid>
    password: <grafancloud apikey>
```

准备好之后就创建一个新的 namespace `monitoring`，把 Promtail 加进去：

```
kubectl create namespace monitoring
namespace/monitoring created

helm install promtail --namespace monitoring loki/promtail -f values.yaml

NAME: promtail
LAST DEPLOYED: Fri Jul 10 14:41:37 2020
NAMESPACE: default
STATUS: deployed
REVISION: 1
TEST SUITE: None
NOTES:
Verify the application is working by running these commands:
  kubectl --namespace default port-forward daemonset/promtail 3101
  curl http://127.0.0.1:3101/metrics
```

确认 promtail 的 Pod 正在运行。因为我们是两节点集群，你应该只看到两个。

```
kubectl get -n monitoring pods

NAME             READY   STATUS    RESTARTS   AGE
promtail-87t62   1/1     Running   0          35s
promtail-8c2r4   1/1     Running   0          35s
```

现在可以访问你的 Grafana 实例并开始探索日志了。比如想看 `monitoring` namespace 里的所有日志，用 `{namespace="monitoring"}`。你也可以展开单条日志，看看 Kubernetes service discovery 提供了哪些可用 label。

## 用 systemd 抓取 kubelet 日志

到目前为止我们抓的都是容器日志。如果想获得更多可见性，你还可以抓每台机器上的 [systemd](https://github.com/grafana/loki/tree/master/production/helm/promtail#run-promtail-with-systemd-journal-support) 日志。这意味着你也能拿到 `kubelet` 日志。

再次编辑 values 文件，用 `extraScrapeConfigs` 加上 [systemd](https://github.com/grafana/loki/tree/master/production/helm/promtail#run-promtail-with-systemd-journal-support) job：

```
extraScrapeConfigs:
    - job_name: journal
      journal:
          path: /var/log/journal
          max_age: 12h
          labels:
              job: systemd-journal
      relabel_configs:
          - source_labels: ["__journal__systemd_unit"]
            target_label: "unit"
          - source_labels: ["__journal__hostname"]
            target_label: "hostname"
```

> 可以按你实际环境的需要自由修改 [relabel_configs](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#relabel_config)。

接着要为访问 systemd 日志添加一个 volume：

```
extraVolumes:
    - name: journal
      hostPath:
          path: /var/log/journal
```

并在 Promtail 里加上新的 volume mount：

```
extraVolumeMounts:
    - name: journal
      mountPath: /var/log/journal
      readOnly: true
```

一切就绪，更新 promtail 部署：

```
helm upgrade  promtail loki/promtail -n monitoring -f values.yaml
```

回到 Grafana，输入下面的查询，抓取 kubelet 里所有与 Volume 相关的日志：

```
{unit="kubelet.service"} |= "Volume"
```

[Filter](https://grafana.com/docs/loki/latest/logql?pg=loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana&plcmt=in-text#filter-expression) 表达式在 [LogQL](https://grafana.com/docs/loki/latest/logql?pg=loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana&plcmt=in-text) 里非常强大——它们帮你扫描日志内容。在这个例子里，它会过滤掉所有不含 `Volume` 这个词的 [kubelet](https://kubernetes.io/docs/reference/command-line-tools-reference/kubelet/) 日志。

工作流很简单：永远先用一组 label matcher 缩小范围，这样能减少要扫描的数据量（比如某个应用、某个 namespace，甚至某个集群）。然后应用一组 [Filter](https://grafana.com/docs/loki/latest/logql?pg=loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana&plcmt=in-text#filter-expression) 找到你想要的日志。

> Promtail 也支持 [syslog](https://github.com/grafana/loki/tree/master/production/helm/promtail#run-promtail-with-syslog-support)。

## 添加 Kubernetes events

Kubernetes Events（`kubectl get events -n monitoring`）是调试和排查 Kubernetes 集群问题的好方法。Events 里包含 Node 重启、OOMKiller 和 Pod 失败等信息。

我们会部署 [Heptio](https://github.com/heptiolabs/eventrouter) 创建的 `eventrouter` 应用，它把这些事件写到 `stdout`。但首先需要配置 Promtail：我们想从日志内容里解析出 namespace 并加成 label，以便按 namespace 快速访问事件。

更新 `pipelineStages`，解析来自 `eventrouter` 的日志：

```
pipelineStages:
    - docker:
    - match:
          selector: '{app="eventrouter"}'
          stages:
              - json:
                    expressions:
                        namespace: event.metadata.namespace
              - labels:
                    namespace: ""
```

> Pipeline stage 是解析日志内容并创建 label 的好办法（label 是[被索引的](https://grafana.com/blog/2020/04/21/how-labels-in-loki-can-make-log-queries-faster-and-easier/?pg=loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana&plcmt=in-text)）。想配置更多 stage，见[文档](https://grafana.com/docs/loki/latest/clients/promtail/pipelines?pg=loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana&plcmt=in-text)。

再次更新 Promtail：

```
helm upgrade  promtail loki/promtail -n monitoring -f values.yaml
```

然后用下面的命令部署 `eventrouter`：

```
kubectl create -f https://raw.githubusercontent.com/grafana/loki/master/docs/clients/aws/eks/eventrouter.yaml

serviceaccount/eventrouter created
clusterrole.rbac.authorization.k8s.io/eventrouter created
clusterrolebinding.rbac.authorization.k8s.io/eventrouter created
configmap/eventrouter-cm created
deployment.apps/eventrouter created
```

进入 [Grafana Explore](https://grafana.com/docs/grafana/latest/features/explore/?pg=loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana&plcmt=in-text)，用 `{app="eventrouter",namespace="monitoring"}` 查询我们新建的 `monitoring` namespace 的事件。关于 `eventrouter` 的更多信息，请阅读 Goutham 的[这篇博客](https://grafana.com/blog/2019/08/21/how-grafana-labs-effectively-pairs-loki-and-kubernetes-events/?pg=loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana&plcmt=in-text)。

三条采集路径到此全部打通，下图把各自的来源与关键配置并排列出：

![EKS 上的三条采集路径：Promtail 以 DaemonSet 跑在每个节点，分别读容器 stdout、systemd journal（拿到 kubelet 日志）与 eventrouter 的 stdout（拿到 Kubernetes Events），统一 push 到 Loki 再由 Grafana 查询。](/images/posts/grafana/459-loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana/01-log-paths.svg)

## 结论

就是这样！如果需要，你可以下载最终完整的 [`values.yaml`](https://github.com/cyriltovena/loki/blob/f1db6e61c67e11a622ff90556ee9c43692364176/docs/clients/aws/eks/values.yaml)。

你的 EKS 集群现在就绪了，当前和未来所有应用日志都会由 Promtail 送到 Loki。你还能探索 [kubelet](https://kubernetes.io/docs/reference/command-line-tools-reference/kubelet/) 与 Kubernetes events。因为我们用的是 DaemonSet，随着节点扩缩容，你会自动抓到所有节点上的日志。

如果想更进一步，看看 [Joe 的博客](https://grafana.com/blog/2019/12/09/how-to-do-automatic-annotations-with-grafana-and-loki/?pg=loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana&plcmt=in-text)，讲的是在部署新的 Kubernetes 应用时如何用 Loki 自动创建 Grafana 仪表盘 annotation。

如果你需要删除 EKS 集群，直接执行 `eksctl delete cluster --name loki-promtail`。

---

## 总结

- **DaemonSet 是这套方案的支点**：每节点一个 Promtail，节点扩缩容即采集端扩缩容，避免了 sidecar 模式下「新应用忘了挂 sidecar 就丢日志」的问题；代价是无法用 Fargate。
- **label 一致性决定能不能关联**：Promtail 复用 Prometheus 的 service discovery 才有意义的前提是 `scrape_configs` 真的保持一致，否则同名概念被打成不同 label，日志与指标就切不成一跳。
- **三层日志各要一处额外配置**：容器日志零配置；journal 必须补 `extraVolumes` + `extraVolumeMounts`（少了挂载只会静默没有日志）；events 必须补 `pipelineStages` 把 namespace 解析成 label。
- **LogQL 的性能来自顺序**：先用 label matcher 缩小范围，再用 `|=` 全文过滤；反过来写会让 Loki 扫描远超必要的 chunk。
- **`helm install` 的输出别照抄**：示例里 `-n monitoring` 装完却打印 `NAMESPACE: default`，验证 Pod 时要用 `-n monitoring`，否则会以为没起来。
- 一句话：这是「不改应用代码就把 EKS 全部日志收进 Grafana」的最小可用方案，扩展点全在 values.yaml 里。
