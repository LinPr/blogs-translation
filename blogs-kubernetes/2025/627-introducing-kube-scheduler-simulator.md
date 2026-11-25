# 认识 kube-scheduler-simulator

> 原文标题：Introducing kube-scheduler-simulator
> 原文链接：https://kubernetes.io/blog/2025/04/07/introducing-kube-scheduler-simulator/
> 发布日期：2025-04-07
> 原文作者：Kensei Nakada（Tetrate）

---

## 核心要点

- kube-scheduler-simulator 起于 2021 年 Google Summer of Code，现由 Kubernetes SIG Scheduling 维护，只需装好 Docker 即可运行，**不需要真实的 Kubernetes 集群**。
- 核心机制是让一个 `debuggable scheduler` 替换原生调度器运行，把每个扩展点、每个插件的判断结果写成 Pod 注解（`filter-result`、`score-result`、`bind-result` 等），前端再据此渲染。
- 导入功能可以把生产集群的资源持续同步进 simulator，从而用**同一批资源**试跑新版本调度器，而不触碰线上工作负载。
- 自定义调度插件与 extender 都能接进 `debuggable scheduler`；它也可以独立跑在任意集群或集成测试里。
- 面向三类人：集群使用者验证 PodAffinity / PodTopologySpread 等约束、集群管理员评估调度器配置变更、插件开发者调试与压测。

## 导读

调度器决定 Pod 落到哪个节点，却几乎总是一个黑盒：一个 Pod 看起来被「正确」调度了，也可能只是歪打正着——同样的配置搬到大集群上就翻车。这篇介绍 kube-scheduler-simulator：它用一个可调试的调度器替换原生实现，把 Filter、Score 等每个扩展点上每个插件的结果都摊开给你看，还能导入生产资源做同构演练。读完你会知道它为什么存在、能看出什么、以及三行命令怎么跑起来。

---

Kubernetes 调度器是控制面上至关重要的组件，它决定一个 Pod 最终运行在哪个节点上。因此，任何使用 Kubernetes 的人都在依赖调度器。

[kube-scheduler-simulator](https://github.com/kubernetes-sigs/kube-scheduler-simulator) 是 Kubernetes 调度器的*模拟器*，最初是我（Kensei Nakada）在 [Google Summer of Code 2021](https://summerofcode.withgoogle.com/) 期间发起的项目，之后收到了大量贡献。这个工具让用户可以近距离审视调度器的行为与决策。

它既适合那些会用到调度约束（例如 [Pod 间亲和性](/docs/concepts/scheduling-eviction/assign-pod-node/#affinity-and-anti-affinity/#affinity-and-anti-affinity)）的普通用户，也适合用自定义插件扩展调度器的专家。

## 动机

调度器常常表现为一个黑盒：它由许多插件组成，每个插件从各自的视角参与调度决策过程。由于需要考虑的因素太多，理解它的行为并不容易。

即使在简单的测试集群里，一个 Pod 看起来被正确调度了，它也可能是在与你的预期不同的计算基础之上被调度的。这种偏差会在大规模生产环境中演变成意想不到的调度结果。

此外，测试调度器本身就是个复杂的挑战。真实集群里执行的操作模式数不胜数，用有限数量的测试去穷举所有场景并不现实。很多时候，只有在把调度器部署到真实集群之后，bug 才会被发现。事实上，即便是上游的 kube-scheduler，也有许多 bug 是用户在发版之后才发现的。

为测试调度器——其实也包括任何 Kubernetes 控制器——准备一套开发或沙箱环境是常见做法。然而这种办法抓不住生产集群里可能出现的全部场景，因为开发集群往往规模小得多，工作负载体量与伸缩动态都有明显差异。它永远不会经历与生产环境完全相同的使用方式，也不会表现出相同的行为。

kube-scheduler-simulator 旨在解决这些问题。它让用户可以测试自己的调度约束、调度器配置和自定义插件，同时检视调度决策的每一个细节。它还允许你创建一个模拟的集群环境，在其中用与生产集群相同的资源来测试调度器，而不影响真实工作负载。

## kube-scheduler-simulator 的特性

kube-scheduler-simulator 的核心能力，是把调度器的内部决策暴露出来。调度器基于[调度框架](/docs/concepts/scheduling-eviction/scheduling-framework/)工作，在不同扩展点上调用各种插件，过滤节点（Filter 阶段）、给节点打分（Score 阶段），最终为 Pod 确定最合适的节点。

simulator 允许用户创建 Kubernetes 资源，并观察每个插件如何影响 Pod 的调度决策。这种可见性帮助用户理解调度器的工作方式，并据此定义恰当的调度约束。

下图是调度框架主要扩展点的执行顺序：

{{< figure src="/images/posts/kubernetes/627-introducing-kube-scheduler-simulator/01-extension-points.svg" caption="一个 Pod 出队后依次经过 PreFilter、Filter、PostFilter、Score、Reserve/Permit、PreBind/Bind，simulator 在每个扩展点上都把插件结果落成注解。" >}}

#### simulator 的 Web 前端

在 simulator 内部，运行的并不是原生调度器，而是一个可调试的调度器（debuggable scheduler）。这个调度器会把每个调度插件在每个扩展点上的结果输出到 Pod 的注解中——正如下面这份 manifest 所示——Web 前端再基于这些注解把调度结果格式化、可视化出来。

```
kind: Pod
apiVersion: v1
metadata:
  # The JSONs within these annotations are manually formatted for clarity in the blog post. 
  annotations:
    kube-scheduler-simulator.sigs.k8s.io/bind-result: '{"DefaultBinder":"success"}'
    kube-scheduler-simulator.sigs.k8s.io/filter-result: >-
      {
        "node-jjfg5":{
            "NodeName":"passed",
            "NodeResourcesFit":"passed",
            "NodeUnschedulable":"passed",
            "TaintToleration":"passed"
        },
        "node-mtb5x":{
            "NodeName":"passed",
            "NodeResourcesFit":"passed",
            "NodeUnschedulable":"passed",
            "TaintToleration":"passed"
        }
      }
    kube-scheduler-simulator.sigs.k8s.io/finalscore-result: >-
      {
        "node-jjfg5":{
            "ImageLocality":"0",
            "NodeAffinity":"0",
            "NodeResourcesBalancedAllocation":"52",
            "NodeResourcesFit":"47",
            "TaintToleration":"300",
            "VolumeBinding":"0"
        },
        "node-mtb5x":{
            "ImageLocality":"0",
            "NodeAffinity":"0",
            "NodeResourcesBalancedAllocation":"76",
            "NodeResourcesFit":"73",
            "TaintToleration":"300",
            "VolumeBinding":"0"
        }
      } 
    kube-scheduler-simulator.sigs.k8s.io/permit-result: '{}'
    kube-scheduler-simulator.sigs.k8s.io/permit-result-timeout: '{}'
    kube-scheduler-simulator.sigs.k8s.io/postfilter-result: '{}'
    kube-scheduler-simulator.sigs.k8s.io/prebind-result: '{"VolumeBinding":"success"}'
    kube-scheduler-simulator.sigs.k8s.io/prefilter-result: '{}'
    kube-scheduler-simulator.sigs.k8s.io/prefilter-result-status: >-
      {
        "AzureDiskLimits":"",
        "EBSLimits":"",
        "GCEPDLimits":"",
        "InterPodAffinity":"",
        "NodeAffinity":"",
        "NodePorts":"",
        "NodeResourcesFit":"success",
        "NodeVolumeLimits":"",
        "PodTopologySpread":"",
        "VolumeBinding":"",
        "VolumeRestrictions":"",
        "VolumeZone":""
      }
    kube-scheduler-simulator.sigs.k8s.io/prescore-result: >-
      {
        "InterPodAffinity":"",
        "NodeAffinity":"success",
        "NodeResourcesBalancedAllocation":"success",
        "NodeResourcesFit":"success",
        "PodTopologySpread":"",
        "TaintToleration":"success"
      }
    kube-scheduler-simulator.sigs.k8s.io/reserve-result: '{"VolumeBinding":"success"}'
    kube-scheduler-simulator.sigs.k8s.io/result-history: >-
      [
        {
            "kube-scheduler-simulator.sigs.k8s.io/bind-result":"{\"DefaultBinder\":\"success\"}",
            "kube-scheduler-simulator.sigs.k8s.io/filter-result":"{\"node-jjfg5\":{\"NodeName\":\"passed\",\"NodeResourcesFit\":\"passed\",\"NodeUnschedulable\":\"passed\",\"TaintToleration\":\"passed\"},\"node-mtb5x\":{\"NodeName\":\"passed\",\"NodeResourcesFit\":\"passed\",\"NodeUnschedulable\":\"passed\",\"TaintToleration\":\"passed\"}}",
            "kube-scheduler-simulator.sigs.k8s.io/finalscore-result":"{\"node-jjfg5\":{\"ImageLocality\":\"0\",\"NodeAffinity\":\"0\",\"NodeResourcesBalancedAllocation\":\"52\",\"NodeResourcesFit\":\"47\",\"TaintToleration\":\"300\",\"VolumeBinding\":\"0\"},\"node-mtb5x\":{\"ImageLocality\":\"0\",\"NodeAffinity\":\"0\",\"NodeResourcesBalancedAllocation\":\"76\",\"NodeResourcesFit\":\"73\",\"TaintToleration\":\"300\",\"VolumeBinding\":\"0\"}}",
            "kube-scheduler-simulator.sigs.k8s.io/permit-result":"{}",
            "kube-scheduler-simulator.sigs.k8s.io/permit-result-timeout":"{}",
            "kube-scheduler-simulator.sigs.k8s.io/postfilter-result":"{}",
            "kube-scheduler-simulator.sigs.k8s.io/prebind-result":"{\"VolumeBinding\":\"success\"}",
            "kube-scheduler-simulator.sigs.k8s.io/prefilter-result":"{}",
            "kube-scheduler-simulator.sigs.k8s.io/prefilter-result-status":"{\"AzureDiskLimits\":\"\",\"EBSLimits\":\"\",\"GCEPDLimits\":\"\",\"InterPodAffinity\":\"\",\"NodeAffinity\":\"\",\"NodePorts\":\"\",\"NodeResourcesFit\":\"success\",\"NodeVolumeLimits\":\"\",\"PodTopologySpread\":\"\",\"VolumeBinding\":\"\",\"VolumeRestrictions\":\"\",\"VolumeZone\":\"\"}",
            "kube-scheduler-simulator.sigs.k8s.io/prescore-result":"{\"InterPodAffinity\":\"\",\"NodeAffinity\":\"success\",\"NodeResourcesBalancedAllocation\":\"success\",\"NodeResourcesFit\":\"success\",\"PodTopologySpread\":\"\",\"TaintToleration\":\"success\"}",
            "kube-scheduler-simulator.sigs.k8s.io/reserve-result":"{\"VolumeBinding\":\"success\"}",
            "kube-scheduler-simulator.sigs.k8s.io/score-result":"{\"node-jjfg5\":{\"ImageLocality\":\"0\",\"NodeAffinity\":\"0\",\"NodeResourcesBalancedAllocation\":\"52\",\"NodeResourcesFit\":\"47\",\"TaintToleration\":\"0\",\"VolumeBinding\":\"0\"},\"node-mtb5x\":{\"ImageLocality\":\"0\",\"NodeAffinity\":\"0\",\"NodeResourcesBalancedAllocation\":\"76\",\"NodeResourcesFit\":\"73\",\"TaintToleration\":\"0\",\"VolumeBinding\":\"0\"}}",
            "kube-scheduler-simulator.sigs.k8s.io/selected-node":"node-mtb5x"
        }
      ]
    kube-scheduler-simulator.sigs.k8s.io/score-result: >-
      {
        "node-jjfg5":{
            "ImageLocality":"0",
            "NodeAffinity":"0",
            "NodeResourcesBalancedAllocation":"52",
            "NodeResourcesFit":"47",
            "TaintToleration":"0",
            "VolumeBinding":"0"
        },
        "node-mtb5x":{
            "ImageLocality":"0",
            "NodeAffinity":"0",
            "NodeResourcesBalancedAllocation":"76",
            "NodeResourcesFit":"73",
            "TaintToleration":"0",
            "VolumeBinding":"0"
        }
      }
    kube-scheduler-simulator.sigs.k8s.io/selected-node: node-mtb5x
```

用户可以把自己的[自定义插件](/docs/concepts/scheduling-eviction/scheduling-framework/)或 [extender](https://github.com/kubernetes/design-proposals-archive/blob/main/scheduling/scheduler_extender.md) 接进这个可调试的调度器，并可视化它们的输出结果。

这个可调试的调度器也可以独立运行，例如跑在任意 Kubernetes 集群上，或用于集成测试。对于想测试自己插件、或想在真实集群里以更好的可调试性审视自定义调度器的插件开发者来说，这很有用。

> 💡 **译注**：为什么把结果写进 Pod 注解而不是打日志？注解是 Kubernetes 里少数几个「跟着对象一起被 API 读到、能被 `kubectl get -o yaml` 直接看到、还能被前端渲染」的载体。写日志你得自己把时间轴和 Pod 关联起来，而写注解让「这个 Pod 为什么落在这个节点」成为对象自身的一部分；注解里还有一份 `result-history`，用来保留历史调度结果。代价是注解有大小限制、也不适合存大规模数据，所以这个设计只在小规模仿真场景下成立。

整条链路上没有任何一步是「额外埋点」——调度器写完注解，前端读注解渲染，调试数据是调度过程的副产物：

{{< figure src="/images/posts/kubernetes/627-introducing-kube-scheduler-simulator/02-annotation-flow.svg" caption="可调试调度器把每个插件的判断写成 Pod 注解，Web 前端读取这些注解后渲染成逐插件、逐节点的可视化结果。" >}}

## simulator 作为更好的开发集群

如前所述，仅靠有限的测试无法预测真实集群里可能出现的所有场景。通常用户会先在小型开发集群上测试调度器，再部署到生产环境，指望不出问题。

[simulator 的导入功能](https://github.com/kubernetes-sigs/kube-scheduler-simulator/blob/master/simulator/docs/import-cluster-resources.md)给出了解决方案：让用户在不影响线上工作负载的前提下，模拟在类生产环境中部署新版本调度器。

通过在生产集群与 simulator 之间持续同步，用户可以安全地用生产集群所承载的同一批资源来测试新版本调度器。一旦对它的表现有信心，就可以推进生产部署，从而降低出现意外问题的风险。

{{< figure src="/images/posts/kubernetes/627-introducing-kube-scheduler-simulator/03-import-sync.svg" caption="导入功能的单向链路：simulator 只读拉取生产集群的资源状态，在同构资源上试跑新版本调度器，验证通过后才回到生产环境。" >}}

这条链路的关键是「单向」：simulator 只读取生产集群的状态来复现资源布局，不会把请求打回生产集群，所以试跑新版本调度器对线上是零影响。

> 💡 **译注**：为什么「同构资源」比「更大规模的压测」更重要？调度器的 bug 往往不是吞吐问题，而是拓扑与约束的组合问题——某个 zone 里节点标签的分布、某个节点上已存在的 Pod 亲和关系、某批 PVC 的可用区限制。这些恰恰是开发集群里复制不出来的。导入生产资源相当于把「输入」原样搬过来，让调度器在一模一样的状态上做决策，而不是在一个人为简化过的世界里跑得更快。

## 有哪些使用场景？

1. **集群使用者**：检查调度约束（例如 PodAffinity、PodTopologySpread）是否按预期生效。
2. **集群管理员**：评估修改调度器配置后集群会如何表现。
3. **调度器插件开发者**：测试自定义调度器插件或 extender；在集成测试或开发集群里使用可调试的调度器；或使用[同步](https://github.com/kubernetes-sigs/kube-scheduler-simulator/blob/simulator/v0.3.0/simulator/docs/import-cluster-resources.md)功能在类生产环境中测试。

## 上手

simulator 只要求机器上装了 Docker，不需要 Kubernetes 集群。

```
git clone git@github.com:kubernetes-sigs/kube-scheduler-simulator.git
cd kube-scheduler-simulator
make docker_up
```

然后你就可以在 `http://localhost:3000` 访问 simulator 的 Web UI。

更多细节请访问 [kube-scheduler-simulator 仓库](https://sigs.k8s.io/kube-scheduler-simulator)！

## 参与进来

调度器模拟器由 [Kubernetes SIG Scheduling](https://github.com/kubernetes/community/blob/master/sig-scheduling/README.md#kube-scheduler-simulator) 开发。欢迎你的反馈与贡献！

在 [kube-scheduler-simulator 仓库](https://sigs.k8s.io/kube-scheduler-simulator)提交 issue 或 PR。也可以到 [#sig-scheduling](https://kubernetes.slack.com/messages/sig-scheduling) Slack 频道参与讨论。

## 致谢

simulator 一直由热心的志愿工程师维护，他们克服了许多挑战才把它做到今天的样子。

特别感谢所有[出色的贡献者](https://github.com/kubernetes-sigs/kube-scheduler-simulator/graphs/contributors)！

---

## 总结

- **它解决的问题是可见性**：调度器的决策由多个插件共同做出，结果正确不代表过程正确，simulator 的价值在于把「过程」摊开。
- **它是仿真而非替代**：不要指望它替你压测真实集群的调度吞吐；它面向的是配置验证、约束验证与插件调试。
- **导入功能是它最有杀伤力的用法**：把生产资源同步进来，等于在类生产输入上做一次零风险的新版本演练，这是开发集群做不到的。
- **注解既是产物也是接口**：`filter-result`、`score-result`、`result-history` 这些注解构成了调试数据的契约，自定义插件接进来后同样按这个契约输出。
- **门槛低**：只要有 Docker，`make docker_up` 之后打开 `http://localhost:3000` 就能用，不需要先有集群。
