# 用 Argo Rollouts、Istio 与 Prometheus 在 Kubernetes 上演示自动化金丝雀发布

> 原文标题：Demo an Automated Canary Deployment on Kubernetes with Argo Rollouts, Istio, and Prometheus
> 原文链接：https://www.cncf.io/blog/2025/02/18/demo-an-automated-canary-deployment-on-kubernetes-with-argo-rollouts-istio-and-prometheus/
> 发布日期：2025-02-18
> 原文作者：Whitney Lee

---

## 核心要点

- 这套演示把三件事拼成一条闭环：**Argo Rollouts 控制流量比例**、**Istio 按权重分流**、**Prometheus 提供判定依据**。
- 判定条件写成 `AnalysisTemplate`（可复用），每次发布生成一个 `AnalysisRun` 实例；成功率 = 非 5xx 请求速率 ÷ 全部请求速率，无失败请求时等于 1。
- 演示用的 `Rollout` 在 10% 流量处**暂停等待人工 promote**，因此是「半自动」：指标判定自动，推进节奏手动。
- 换镜像用一条命令即可：`kubectl argo rollouts set image`；换成 `bad-purple` 镜像可在几分钟内触发失败与自动回滚。
- 失败后 Rollout 进入 `Degraded` 状态，必须把期望镜像改回稳定版本才能恢复 Healthy。
- 环境只要求一个带外部负载均衡器、支持 Istio Gateway 的集群；文中用 GKE，也可用 KIND 配合 cloud-provider-kind。

## 导读

金丝雀发布真正难的不是「把 10% 流量切给新版本」，而是「切过去之后，谁来判定它好不好、判定失败之后谁来退回来」。这篇文章用一套可跑起来的动手演示回答这个问题：Argo Rollouts 把 Deployment 换成带 `strategy` 的 Rollout 对象，Istio 负责按权重分流，Prometheus 里的成功率查询则被写成 AnalysisTemplate 的 successCondition。整个流程从建集群、装 Istio、灌压测流量开始，到换镜像、观察放量、手动 promote、故意触发失败回滚，每一步都有可直接复制的命令。读完你能得到一套完整的、可以拆开改的自动化发布骨架。

---

造东西很好玩！我们用 Argo Rollouts、Istio 和 Prometheus 在 Kubernetes 上把金丝雀发布自动化起来吧！

我们将运行的应用是 [Argo Rollouts Demo Application](https://github.com/argoproj/rollouts-demo/tree/master)，它对「流量如何从旧的稳定版本逐步转向新的 canary 版本」的可视化做得非常好。

## 前置条件

必需

- [Helm](https://helm.sh/docs/intro/install/)
- [hey](https://github.com/rakyll/hey)（HTTP 负载生成器）
- [kubectl](https://kubernetes.io/docs/tasks/tools/#kubectl)
- [yq](https://github.com/mikefarah/yq)（YAML 处理器）
- [Argo Rollouts Kubectl 插件](https://argoproj.github.io/argo-rollouts/installation/#kubectl-plugin-installation)

可选

- [已启用 Kubernetes API 的 Google Cloud 项目](https://console.cloud.google.com/marketplace/product/google/container.googleapis.com)
- [gcloud CLI](https://cloud.google.com/sdk/docs/install)，已获得访问 Google Cloud 的授权

## 准备环境

### 克隆仓库

```
git clone https://github.com/wiggitywhitney/argo-rollouts-istio-prometheus.git

cd argo-rollouts-istio-prometheus
```

### 创建集群

按下面的说明创建一个 GKE 集群。

或者你也可以自建任意类型的 Kubernetes 集群，只要它有支持 [Istio Gateway 资源](https://istio.io/latest/docs/tasks/traffic-management/ingress/ingress-control/#determining-the-ingress-ip-and-ports)的外部负载均衡器即可。

（顺带一提，你知道 [KIND 也有负载均衡器](https://github.com/kubernetes-sigs/cloud-provider-kind)吗？）

```
export KUBECONFIG=$PWD/kubeconfig.yaml

# 每次打开新终端窗口都需要重新执行这条命令，才能连上集群

export USE_GKE_GCLOUD_AUTH_PLUGIN=True

# 把 `[...]` 替换成你的 Google Cloud 项目 ID

export PROJECT_ID=[...]

export CLUSTER_NAME=rollouts-$(date +%Y%m%d%H%M)

gcloud container clusters create $CLUSTER_NAME --project $PROJECT_ID \
          --zone us-east1-b --machine-type e2-standard-4 \
          --enable-autoscaling --num-nodes 1 --min-nodes 1 \
          --max-nodes 3 --enable-network-policy \
          --no-enable-autoupgrade
```

**安装 Istio**

```
helm upgrade --install istio-base base \
    --repo https://istio-release.storage.googleapis.com/charts \
    --namespace istio-system --create-namespace --wait

helm upgrade --install istiod istiod \
    --repo https://istio-release.storage.googleapis.com/charts \
    --namespace istio-system --wait

helm upgrade --install istio-ingress gateway \
    --repo https://istio-release.storage.googleapis.com/charts \
    --namespace istio-system
```

**验证 Istio 安装并获取外部 IP**

```
kubectl -n istio-system get svc

# 等待 istio-ingress service 的 External IP 字段被填入 IP 地址

export ISTIO_IP=$(kubectl --namespace istio-system \
    get service istio-ingress \
    --output jsonpath="{.status.loadBalancer.ingress[0].ip}")

echo $ISTIO_IP
```

这是你从外部访问集群内应用的 IP 地址。

### 安装 Prometheus 并连接 Prometheus 面板

```
kubectl apply -f https://raw.githubusercontent.com/istio/istio/release-1.24/samples/addons/prometheus.yaml

kubectl port-forward svc/prometheus -n istio-system 9090:9090 &
```

在 <http://localhost:9090/> 打开 Prometheus，在表达式输入框中敲入 istio，看看下拉菜单里是否出现可用指标，以此确认它正在接收 Istio 指标。如果出现了 —— 那就可以继续了！

### 关于查询的说明

下面是我们稍后用来验证发布是否成功的 PromQL 查询。现在你不需要对它们做任何操作。

这条查询计算发往 istio-rollout-canary service 的成功请求（非 5xx 响应）的总速率：

```
sum(
  irate(
    istio_requests_total{destination_service=~"istio-rollout-canary.rollouts-demo-istio.svc.cluster.local",reporter="source",response_code!~"5.*"}[40s]
  )
)
```

这条查询计算发往 istio-rollout-canary service 的全部请求（不论响应码）的总速率：

```
sum(
  irate(
    istio_requests_total{destination_service=~"istio-rollout-canary.rollouts-demo-istio.svc.cluster.local",reporter="source"}[40s]
  )
)
```

稍后作为成功条件，我们会用成功请求的速率除以全部请求的速率，得到成功率。如果没有失败请求，成功率就是 1。

### 安装 Argo Rollouts

```
kubectl create ns argo-rollouts

kubectl apply -n argo-rollouts -f https://github.com/argoproj/argo-rollouts/releases/latest/download/install.yaml
```

### 创建网络资源

把主机名存进变量。

```
export HOST=wiggitywhitney.$ISTIO_IP.nip.io
```

验证一下。这就是我们稍后访问运行中应用的地址！

```
echo $HOST
```

修改 virtualservice.yaml，把 host 设为 $HOST。

```
yq --inplace ".spec.hosts[0] = \"$HOST\"" \
    virtualservice.yaml
```

应用 Namespace、Gateway、Services 与 VirtualService 资源。

```
kubectl apply -f namespace.yaml -f gateway.yaml -f services.yaml -f virtualservice.yaml
```

确认 Istio 工作正常。

```
curl -i $HOST
```

这会返回 503 错误，但同时也会告诉你请求确实打到了 istio-envoy 服务器上。

## 演示时间！

### 运行 Argo Rollouts 演示应用

启动压测工具。

```
hey -z 60m "http://$HOST/" &
```

应用 AnalysisTemplate 与 Rollout 资源。

```
kubectl apply -f analysis.yaml -f rollout.yaml
```

现在来想想我们刚刚部署了什么！

先看并讨论我们的 [Rollout](https://argoproj.github.io/argo-rollouts/features/specification/) 这个 Argo Rollouts 资源。Rollout 取代了 Kubernetes 的 Deployment 对象。

它的 spec 部分和 Kubernetes Deployment 非常相似，而 Rollout 资源还额外引入了 strategy 部分。

想了解 strategy 部分到底做了什么，去看 YAML 里的注释：

```
cat rollout.yaml
```

接着看并讨论 Argo Rollouts 的另一个资源 [AnalysisTemplate](https://argoproj.github.io/argo-rollouts/architecture/#analysistemplate-and-analysisrun)。它存放我们的成功条件，并且可以复用。

在这里你能看到我们前面讨论过的那些 PromQL 查询！

更具体的说明可以看 YAML 注释：

```
cat analysis.yaml
```

到这时，我们的应用应该已经完成部署了！

流量是这样被切开、又是这样被判定成败的：

{{< figure src="/images/posts/cncf/1117-demo-an-automated-canary-deployment-on-kubernetes-with-argo-rollouts-istio-and-prometheus/01-traffic-split.svg"
    caption="hey 持续打流量，Istio Gateway 按 VirtualService 的权重把请求分配给 stable 与 canary 两套 ReplicaSet；权重由 Rollout 的 strategy 控制，Argo Rollouts 本身不参与数据面转发。" >}}

{{< figure src="/images/posts/cncf/1117-demo-an-automated-canary-deployment-on-kubernetes-with-argo-rollouts-istio-and-prometheus/02-analysis-loop.svg"
    caption="换镜像触发新 ReplicaSet，Rollout 逐步放量并在每个 step 触发 AnalysisRun；AnalysisRun 查 Prometheus 的成功率，不达标就回滚到 stable。" >}}

### 可看的东西太多了！

运行中的应用！

```
echo "http://$HOST/"

# 打开输出里的 URL！
```

Argo Rollouts Dashboard！

```
kubectl argo rollouts dashboard -n rollouts-demo-istio &

# Argo Rollouts Dashboard 现在可以在 http://localhost:3100/rollouts 访问
```

观察发布状态！

```
# 在终端里开一个新标签页

# 你可能需要重新执行 `export KUBECONFIG=$PWD/kubeconfig.yaml` 才能连上集群

kubectl argo rollouts get rollout istio-rollout -n rollouts-demo-istio --watch
```

### 更新你的 rollout！把所有东西都看一遍！

这条命令把应用的颜色更新为黄色。刺激。

```
# 回到原来的终端标签页

kubectl argo rollouts -n rollouts-demo-istio set image istio-rollout "*=argoproj/rollouts-demo:yellow"
```

### 手动推进发布

按照我们 Rollout 的定义，10% 的流量会流向新版本。随后发布暂停，等待人工推进。

在运行中的应用里看到 10% 的黄色方块！

```
echo "http://$HOST/"

# 打开输出里的 URL！
```

用命令行或 Web UI 推进发布都行。

```
kubectl argo rollouts -n rollouts-demo-istio promote istio-rollout

# 或者按 UI 里的 'promote' 按钮！
```

然后我们就跑起来了！Wheeeeee！把这三样东西都看一遍：你的实时应用、Argo Rollouts dashboard，以及跑 watch 命令的那个终端标签页。

只要流量一直正常，新应用就会被推进，最终拿到 100% 的流量，此时旧应用会缩容。

在 UI 里点击当前 revision 对应的 Analysis-\* 按钮，或者运行下面的命令，可以看到 AnalysisRun 的进展：

```
kubectl -n rollouts-demo-istio get analysisrun

# 把 `[...]` 替换成你想查看的 analysisrun 名称

kubectl -n rollouts-demo-istio describe analysisrun [...]
```

……然后它们全黄了！♫

### 等一下，AnalysisRun 是什么？

AnalysisRun 是 AnalysisTemplate 的一个实例化。正如前面讲过的，AnalysisTemplate 里包含「查询哪些指标」的说明。真正的结果挂在某个具体 Rollout 上，那就是 AnalysisRun 这个自定义资源。AnalysisRun 是限定在某个 rollout 范围内的。

> 💡 **译注**：为什么要把模板和实例拆成两个对象？因为判定逻辑（查什么指标、阈值多少）在一次发布里是稳定的、跨发布是可复用的，而判定结果只对某一次发布有效。拆开之后，`AnalysisTemplate` 可以放进 Git 仓库长期维护、被多个 Rollout 引用；`AnalysisRun` 则由控制器按需创建、带上本次发布的时间戳与镜像信息，失败时能精确定位到「哪一次发布、哪一个 revision、哪一条指标没达标」。如果合并成一个对象，模板一改就会污染历史记录。

### 如果新应用很差劲怎么办？

来模拟一个失败的应用。这条命令把应用更新为运行 bad-purple 镜像。

```
kubectl argo rollouts -n rollouts-demo-istio set image istio-rollout "*=argoproj/rollouts-demo:bad-purple"
```

一两分钟后，发布会失败，应用会回滚到上一个稳定版本。

如果等了很久都没失败，试着杀掉压测工具 hey。

Argo Rollouts dashboard 有个 bug：我们没法点进 AnalysisRun 看具体是哪一项失败了。但用 kubectl 获取并 describe 相关的 AnalysisRun 就能看到。

```
kubectl -n rollouts-demo-istio get analysisrun

# 把 `[...]` 替换成你想查看的 analysisrun 名称

kubectl -n rollouts-demo-istio describe analysisrun [...]
```

失败之后，我们的 rollout 处于 Degraded 状态。要想继续做别的事，需要把期望状态改回上一个稳定版本，让 rollout 重新变回 Healthy。这样才能保证期望状态与实际状态一致。

```
kubectl argo rollouts -n rollouts-demo-istio set image istio-rollout "*=argoproj/rollouts-demo:yellow"
```

### 我们做到了！Huzzah！！！

就是这样！我们把这件事做成了！不过你完全可以继续在我们搭好的这个环境里玩。去吧，改点 YAML 看看会发生什么！也可以玩玩 rollouts-demo 应用的其他镜像。可用的颜色有 red、orange、yellow、green、blue 和 purple。此外还有高错误率镜像，名字以 bad 开头（例如 argoproj/rollouts-demo:bad-yellow），以及高延迟镜像，名字以 slow 开头（例如 argoproj/rollouts-demo:slow-yellow）。

再提醒一次，你可以用 argo rollouts set image 命令以命令式的方式更换 rollout 的镜像，像这样：

```
kubectl argo rollouts -n rollouts-demo-istio set image istio-rollout "*=argoproj/rollouts-demo:green"
```

### 进一步学习与玩耍

[Argo Rollouts 入门指南](https://argoproj.github.io/argo-rollouts/getting-started/)—— 平易近人！

[Argo Rollouts 演示应用](https://github.com/argoproj/rollouts-demo/tree/master)—— 你刚完成的这个演示就是基于其中的 [istio 示例](https://github.com/argoproj/rollouts-demo/tree/master/examples/istio)！

### 喜欢这篇文章？

Whitney 将在 4 月 1–4 日于伦敦举行的 [KubeCon + CloudNativeCon Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 上演讲！来听她的互动演讲 [Choose Your Own Adventure: The Dignified Pursuit of a Developer Platform](https://sched.co/1txFt)，或者看看她在 [Platform Engineering Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/platform-engineering-day/) 这个 CNCF 主办的同场活动上参与的[趣味圆桌讨论](https://sched.co/1u5m3)。♫

[今天就注册！](https://bit.ly/41rO7JB)

---

## 总结

- **三个组件分工清晰**：Argo Rollouts 管「放多少量、什么时候停、算不算成功」，Istio 管「数据面怎么按权重分」，Prometheus 管「指标从哪来」。任何一环缺失，自动化都不成立。
- **判定条件要写成可复用的模板**。成功率这种复合指标没法只靠一条即时查询，本文的做法是「成功速率 ÷ 全部速率」，并把两条查询都放进 AnalysisTemplate，便于复用到其他服务。
- **这套演示是半自动的**：`pause` 步骤等人工 promote。要全自动，就把该 step 换成带时长与指标的自动推进；先跑通半自动再放开，是更稳的路径。
- **失败是设计内的一等状态**。`Degraded` 不等于集群坏了，但它会阻塞后续操作——必须把期望状态改回稳定版本，Rollout 才会恢复 Healthy 并接受下一次变更。
- **细节坑**：`curl -i $HOST` 返回 503 是正常的（说明请求到了 istio-envoy 但还没有可用后端）；Dashboard 无法下钻 AnalysisRun，排障要回到 `kubectl describe analysisrun`。
