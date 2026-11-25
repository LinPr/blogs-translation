# 为 Chaos Mesh 打造日报系统，提升系统韧性

> 原文标题：Develop a daily reporting system for Chaos Mesh to improve system resilience
> 原文链接：https://www.cncf.io/blog/2022/03/01/develop-a-daily-reporting-system-for-chaos-mesh-to-improve-system-resilience/
> 发布日期：2022-03-01
> 原文作者：Lei Li

---

## 核心要点

- 痛点不是「跑不了混沌实验」，而是实验跑完没人读日志：日志量大、跨 Kubernetes 与应用两侧知识，开发者与 K8s 专家各缺一半。
- 整条链路只有四步：`kubectl logs --since=24h` 采集、脚本过滤 error/warning、gnuplot 出图、gopdf 生成 PDF，由 crond 每天清晨触发。
- 不建后端 API、不建数据库：报告是否异常直接编码进文件名（`report-2021-07-09-bad.pdf`），把系统的复杂度砍掉一个数量级。
- 该日报系统在生产环境已运行四个月，在多个项目的极端场景下提前发现缺陷；一次高比例网络重复 + 丢包实验中，应用在消息解析与请求分发处返回致命错误并异常退出。
- 本地用 kind 起集群会因节点是虚拟机而干扰网络类故障，且离线拉镜像更麻烦；作者改用多台物理机各当一个 worker 节点，并提前 `docker load`。

## 导读

Chaos Mesh 能在 Kubernetes 里注入网络、文件系统、Pod 故障，但每轮实验结束后的产物只有一堆日志，人工翻查既慢又不可靠。这篇文章记录了一个「日报系统」的设计：每天固定时间对每个项目的最新镜像自动跑一轮混沌实验，把日志过滤、绘图、拼成 PDF，清早放到 Web 页面等人来看。它真正值得借鉴的不是工具选型，而是取舍——作者刻意不做实时告警、不做数据库，用文件名承载状态。读完你能拿到一条可以照搬的自动化链路，以及两个具体的踩坑点：本地虚拟化集群会污染网络故障实验结果，以及审计与采集该怎么做才不至于淹死在日志里。

---

[Chaos Mesh](https://chaos-mesh.org/) 是一个云原生混沌工程平台，它在 Kubernetes 环境中编排混沌实验。你可以用它模拟网络故障、文件系统故障、Pod 故障等问题，来检验系统的韧性。每轮混沌实验结束后，你可以查看日志来回顾测试结果。

但这种方式既不直接也不高效。因此我决定开发一个日报系统，自动分析日志并生成报告。这样翻查日志、定位问题就轻松多了。

本文会讲混沌工程如何帮我们提升系统韧性、以及为什么需要日报系统来补 Chaos Mesh 的短板。我也会分享搭建日报系统的思路，还有过程中遇到的问题和修法。

## Chaos Mesh 是什么，它如何帮到我们

Chaos Mesh 是一个在 Kubernetes 中编排故障的混沌工程平台。有了它，我们可以方便地模拟业务中的极端场景，检验系统是否还能保持完好。

在我所在的公司 [Digital China](https://www.digitalchina.com/list-78-1.html)，我们把 Chaos Mesh 与 DevOps 平台结合起来，提供一键式 CI/CD 流程。开发者每提交一段代码就会触发这个流程：系统先构建代码，跑单元测试与 SonarQube 质量检查，然后打包镜像并发布到 Kubernetes。一天结束时，日报系统会拉取各项目的最新镜像，对它们执行混沌工程。

整个模拟过程不需要改动任何应用代码，累活都由 Chaos Mesh 承担。它把各种物理节点故障注入系统，比如网络延迟、网络丢包、网络重复报文；也注入 Kubernetes 层面的故障，比如 Pod 或容器故障。这些故障可能暴露应用代码或系统架构中的漏洞。漏洞浮出水面，我们就能在生产环境真正受损之前把它补掉。

然而发现这些漏洞并不容易：日志必须被仔细阅读和分析。无论对应用开发者还是 Kubernetes 专家，这都不是件轻松的事——开发者可能不熟 Kubernetes，而 Kubernetes 专家可能不懂应用逻辑。

Chaos Mesh 日报系统正是为此而生。每天完成混沌实验后，报告系统会采集日志、绘制图表，并提供一个 Web UI 用于分析系统中可能存在的漏洞。

下面几节，我会说明如何在 Kubernetes 上运行 Chaos Mesh、如何生成日报，以及如何构建一个用于日报的 Web 应用。你还会看到一个真实案例，看这套系统如何在我们的生产环境中发挥作用。

## 在 Kubernetes 上运行 Chaos Mesh

Chaos Mesh 是为 Kubernetes 设计的，这也是它能针对特定应用向文件系统、Pod 或网络注入故障的重要原因之一。

在早期的文档里，Chaos Mesh 提供了两种在你的机器上快速部署虚拟 Kubernetes 集群的方式：[kind](https://github.com/kubernetes-sigs/kind) 和 [minikube](https://minikube.sigs.k8s.io/docs/start/)。通常只需一行命令就能部署一个 Kubernetes 集群并安装 Chaos Mesh。但在本地启动的集群会影响网络类故障的实验结果。

如果你用官方脚本通过 kind 部署集群，那么所有 Kubernetes 节点都是虚拟机（VM）。这会让离线拉取镜像变得更困难。为解决这个问题，你可以改为在多台物理机上部署 Kubernetes 集群，每台物理机充当一个 worker 节点。为加快镜像拉取过程，你可以提前用 `docker load` 命令加载所需镜像。除上述两个问题外，按文档安装 [kubectl](https://kubernetes.io/docs/reference/kubectl/overview/) 和 [Helm](https://helm.sh/) 即可。

安装 Chaos Mesh 之前，需要先创建 CRD 资源：

```
git clone https://github.com/pingcap/chaos-mesh.git
cd chaos-mesh
# Create CRD resources
kubectl apply -f manifests/
```

之后用 Helm 安装 Chaos Mesh：

```
# For Helm 2.X
helm install chaos-mesh/chaos-mesh --name=chaos-mesh --namespace=chaos-testing
# For Helm 3.X
helm install chaos-mesh chaos-mesh/chaos-mesh --namespace=chaos-testing
```

要运行一个混沌实验，你得在 YAML 文件里定义实验，再用 `kubectl apply` 启动它。下面的例子用 [PodChaos](https://chaos-mesh.org/docs/simulate-pod-chaos-on-kubernetes/) 模拟一次 Pod 失败：

```yaml
apiVersion: chaos-mesh.org/v1alpha1
kind: PodChaos
metadata:
  name: pod-failure-example
  namespace: chaos-testing
spec:
  action: pod-failure
  mode: one
  value: ""
  duration: '30s'
  selector:
    namespaces:
      - chaos-demo-1
    labelSelectors:
      'app.kubernetes.io/component': 'tikv'
  scheduler:
    cron: '@every 2m'
```

应用这个实验：

```
kubectl apply -f podfail.yaml
```

## 生成日报

为便于演示，本文的所有混沌实验都跑在 [TiDB](http://github.com/pingcap/tidb) 上——一个开源的分布式 SQL 数据库。要生成日报，你需要采集日志、过滤 error 与 warning、绘制图表，最后输出 PDF。

{{< figure src="/images/posts/cncf/192-develop-a-daily-reporting-system-for-chaos-mesh-to-improve-system-resilience/01-daily-report-pipeline.svg"
    caption="日报系统的每日链路：CI/CD 产出的最新镜像在清晨被 Chaos Mesh 注入网络与 Pod 类故障，日志经采集、过滤后由 gnuplot 出图并生成 PDF，最终落到 static 目录供 Web 前端读取。" >}}

### 采集日志

通常，在 TiDB 集群上跑混沌实验会返回大量错误。要采集这些错误日志，执行 `kubectl logs`：

```
kubectl logs <podname> -n tidb-test --since=24h >> tidb.log
```

`tidb-test` 命名空间中该 Pod 过去 24 小时产生的所有日志都会被保存到 `tidb.log` 文件。

### 过滤错误与警告

这一步你要从日志中筛出 error 消息和 warning 消息。有两个选项：

- 用文本处理工具，比如 `awk`。这要求你熟练理解 Linux/Unix 命令。
- 写脚本。如果你不熟悉 Linux/Unix 命令，这是更好的选择。

提取出的 error 与 warning 消息会在下一步用于进一步分析。

### 绘制图表

绘图我推荐 [gnuplot](http://www.gnuplot.info/)，一个 Linux 命令行绘图工具。在下面的例子里，我导入压测结果并画了一条折线图，用来展示某个 Pod 不可用时每秒查询数（QPS）受到的影响。由于混沌实验是按周期执行的，QPS 数量呈现出一种规律：它会突然下跌，然后很快恢复正常。

*QPS 折线图*

> 💡 **译注**：为什么这条「锯齿波」比一行 error 日志更有价值？单条报错只告诉你「这里炸了」，而 QPS 的下跌—恢复曲线把问题量化成了两个可比较的量：故障期间业务被击穿到什么程度、恢复用了多久。韧性（resilience）本来就不是「会不会坏」，而是「坏了之后多快回来、损失多大」；只抓 error 关键字，恰恰丢掉了这两条维度。这也是为什么报告里必须有图，而不只是 `grep -c error` 的计数。

### 生成 PDF 报告

目前没有可用的 API 来生成 Chaos Mesh 报告或分析结果。我的建议是以 PDF 格式生成报告，这样它在不同浏览器上都能读。我这边用的是 [gopdf](https://github.com/signintech/gopdf)，一个支持用户创建 PDF 文件的库。它还允许插入图片或绘制表格，满足混沌工程报告的需要。

最后一步是把整个系统安排在每天固定时间运行。我选择 [crond](https://www.linux.org/docs/man8/cron.html)——一个在后台执行 cron 任务的命令行工具——在每天清晨执行这些命令。这样我一开始上班，就有一份日报在等着我。

## 构建日报 Web 应用

但我还想让报告更易读、更易访问。如果能在 Web 应用上查看报告，不是更好吗？起初我想加一个后端 API 和一个数据库来存储所有报告数据。听起来可行，但工作量可能太大，因为我想要的只是知道哪份报告需要进一步排查。而准确的信息其实就在文件名里，例如：`report-2021-07-09-bad.pdf`。于是报告系统的工作量和复杂度都大大降低。

当然，后端接口仍有必要改进，报告内容也有必要充实。但就目前而言，一个每天可用、能跑起来的日报系统就够了。

我这边用 [Vue.js](https://github.com/vuejs/vue) 搭配 UI 库 [antd](https://www.antdv.com/docs/vue/introduce/) 搭建了 Web 应用骨架。之后，我把自动生成的报告保存到静态资源目录 `static`，以此更新页面内容。这样 Web 应用就能读取静态报告并渲染到前端页面。细节参见 [Use antd in vue-cli 3](https://www.antdv.com/docs/vue/use-with-vue-cli/)。

下面是我为日报开发的 Web 应用示例。红色卡片表示我应该去看这份测试报告，因为跑完混沌实验后抛出了异常。

*日报 Web 应用*

点击卡片会打开报告，如下图所示。我用 [pdf.js](https://github.com/mozilla/pdf.js) 渲染 PDF。

*PDF 格式的日报*

> 💡 **译注**：把结论编码进文件名（`...-bad.pdf`）看起来土，实际上是这里最划算的一个决定。一旦引入数据库，你就得同时维护「报告文件的真实状态」和「数据库记录的状态」，两者一旦不一致就要写对账逻辑；而文件名是报告自身的一部分，移动、复制、归档都不会与内容脱节。用文件名承载状态的前提是状态空间很小（好/坏两态）、不需要按状态聚合查询——如果哪天要做「近 30 天失败率趋势」，那才轮到数据库上场。过早引入后端的代价往往不是写代码，而是此后每一次改动都要同步两边。

## 结语

Chaos Mesh 日报系统已经在我们公司上线四个月。幸运的是，这套系统帮我们在极端场景下发现了多个项目的 bug。比如有一次，我们向一个应用注入网络重复和网络丢包故障，并把重复率与丢包率设得很高。结果应用在消息解析和请求分发时遇到了意料之外的情况，返回了一个致命错误，程序异常退出。**借助日报，我们很快拿到了这个具体错误对应的图表和日志。用这些信息，我们轻松定位到异常原因，并修复了系统漏洞。**

Chaos Mesh 让你能模拟大多数云原生应用可能遇到的故障。本文中，我创建了一个 PodChaos 实验，并观察到 Pod 不可用时 TiDB 集群的 QPS 受到影响。分析日志之后，我就能增强系统的健壮性与高可用性。我构建了一个 Web 应用来生成日报，用于排查与调试。你也可以按自己的需求定制报告。

---

## 总结

- **日报系统的价值在「压缩注意力」，不在「多跑实验」。** 混沌实验本身已经是自动化的，真正的瓶颈是实验产出无人消费；把日志筛成一张图 + 一份 PDF，才让每天一轮实验变得可持续。
- **链路要短，状态要少。** 采集、过滤、绘图、拼 PDF 四步全用命令行工具与本地库，没有服务端、没有数据库，故障面就只有 crond 和脚本本身，出问题一眼能看出来。
- **别在虚拟化环境里验证网络类故障。** kind 起的节点是 VM，会引入宿主机侧的网络行为干扰；这也是作者改用多台物理机、并提前 `docker load` 镜像的原因。这个坑对任何做网络故障注入的人都成立。
- **日志采集窗口与实验周期必须对齐。** `--since=24h` 对应「每天一轮」，如果实验改成每小时一次，日志窗口和报告口径都要一起改，否则报告会把多轮实验结果混在一起。
- **适用边界：** 这是个人/小团队规模的方案，报告靠人点开看，没有告警、没有趋势存储；一旦要跨项目做失败率统计或接入值班流程，就必须补一个真正的元数据存储。
