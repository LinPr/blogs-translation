# KubeInvaders——面向 Kubernetes 的游戏化混沌工程工具

> 原文标题：KubeInvaders - Gamified Chaos Engineering Tool for Kubernetes
> 原文链接：https://kubernetes.io/blog/2020/01/22/kubeinvaders-gamified-chaos-engineering-tool-for-kubernetes/
> 发布日期：2020-01-22
> 原文作者：Eugenio Marzo（Sourcesense）

---

## 核心要点

- KubeInvaders 是把「随机删 Pod」包装成太空侵略者玩法的混沌工程工具，外星人就是集群里的 Pod，飞船击落即删除。
- 支持三种安装方式：Helm Chart（推荐）、OpenShift 模板、Kubernetes 手工安装；Helm 安装用 `--set-string target_namespace="namespace1,namespace2"` 指定目标命名空间。
- 键盘操作共 5 个键：`a` 自动巡航、`m` 手动、`i` 显示 Pod 名、`h` 帮助、`n` 在命名空间之间跳转。
- 三个环境变量控制难度：`ALIENPROXIMITY`、`HITSLIMIT`、`UPDATETIME`（可取 0.5 这类小数）。
- 实际用途有三条：验证集群对意外 Pod 删除的韧性、采集 Pod 重启耗时之类的指标、调优 readiness probe。
- 作者计划把它扩展成「游戏化的混沌工程与开发工具」，例如瞄准外星人取 Pod 日志、射击特定对象来部署 Helm Chart。

## 导读

KubeInvaders 像太空侵略者，只不过被击落的外星人是集群里的 Pod——它把「随机删除 Pod」这个混沌工程动作包装成了一个能投在大屏幕上的小游戏。作者给出三条安装路径、五个键盘操作和三个难度参数，并在「Use cases」里坦白：这只是个游戏，别太当真。但随机删 Pod 确实能暴露三件正经事：集群对意外删除的韧性、Pod 重启要花多久、readiness probe 的取值是否让流量在 Pod 就绪前就打了进来。想找个轻量方式观察集群在 Pod 突然消失时如何自愈，十分钟就能跑起来；想要可编排、可复现的故障注入，它并不合适。

---

几个月前，我发布了自己最新的项目 KubeInvaders。我第一次把它分享给社区是在一场 Openshift Commons Briefing 会议上。KubeInvaders 是一个面向 Kubernetes 和 Openshift 的游戏化混沌工程工具，它用一种有趣的方式帮你测试 Kubernetes 集群的韧性。

它就像太空侵略者（Space Invaders），只不过外星人是 Pod。

![KubeInvaders 游戏界面：底下跑着 16 个 Pod，右上角是当前命名空间](https://github.com/lucky-sideburn/KubeInvaders-kubernetes-post/raw/master/img1.png)

在 Codemotion Milan 2019 的演讲上，我开场就说：「当然，你用几行 Bash 也能做到，但那太无聊了。」

（原文此处给的是代码截图，下面按原样转写。）

```bash
#!/bin/bash
while true
do
  echo "Choosing a pod to kill..."

  PODS=$(oc get pods | grep -v NAME | awk '{print $1}')
  POD_COUNT=$(oc get pods | grep -v NAME | wc -l)

  K=$(( ( RANDOM % $POD_COUNT ) + 1 ))

  TARGET_POD=$(oc get pods | grep -v NAME | awk '{print $1}' | head -n ${K} | tail -n 1)

  echo "Killing pod ${TARGET_POD}"
  oc delete pod $TARGET_POD

  sleep 1
done
```

用上面这几行代码，你可以在一个 Kubernetes 集群里随机杀掉 Pod，不过我觉得用 KubeInvaders 的飞船来干这件事要有趣得多。

我把代码发布在 <https://github.com/lucky-sideburn/KubeInvaders>，那里有一个正在逐渐成长的小社区。有些人喜欢在演示环节用它投在大屏幕上杀 Pod。

![投在影院大屏上的 KubeInvaders 演示](https://github.com/lucky-sideburn/KubeInvaders-kubernetes-post/raw/master/img3.png)

## 安装 KubeInvaders

我定义了几种安装方式：

1. Helm Chart
   <https://github.com/lucky-sideburn/KubeInvaders/tree/master/helm-charts/kubeinvaders>
2. 使用模板在 Openshift 上手工安装
   <https://github.com/lucky-sideburn/KubeInvaders#install-kubeinvaders-on-openshift>
3. 在 Kubernetes 上手工安装
   <https://github.com/lucky-sideburn/KubeInvaders#install-kubeinvaders-on-kubernetes>

当然，最推荐的方式是用 Helm Chart：

```bash
# Please set target_namespace to set your target namespace!
helm install --set-string target_namespace="namespace1,namespace2" \
--name kubeinvaders --namespace kubeinvaders ./helm-charts/kubeinvaders
```

从结构上看，这个工具本身也是跑在集群里的一个工作负载：它通过 Kubernetes API 去操作目标命名空间里的 Pod。下图是它的一次「射击」涉及的几方：

{{< figure src="/images/posts/kubernetes/316-kubeinvaders-gamified-chaos-engineering-tool-for-kubernetes/01-architecture.svg"
    caption="KubeInvaders 自身的 web 界面与 auto-pilot 逻辑通过 Kubernetes API Server 向 target_namespace 指定的命名空间发出删除 Pod 的请求，Pod 被删除后由控制器拉起重启，重启耗时就是它想测量的信号。" >}}

## 使用 KubeInvaders

在集群里安装好之后，你可以使用以下功能：

- 键 `a` —— 切换到自动巡航
- 键 `m` —— 切换到手动操作
- 键 `i` —— 显示 Pod 的名字。把飞船朝某个外星人移动
- 键 `h` —— 打印帮助
- 键 `n` —— 在不同的命名空间之间跳转（我最喜欢的功能！）

## 调整 KubeInvaders

在 Codemotion Milan 2019 上，我和同事们摆了一个展位，放了一台可以玩 KubeInvaders 的游戏机。人们必须跟 Kubernetes 打一场才能赢走一件 T 恤。

如果你有那种需要几秒钟才能启动的 Pod，你可能会输。可以在 Kubernetes Deployment 里通过环境变量来设置游戏难度：

- `ALIENPROXIMITY` —— 减小这个值会加大外星人之间的间距；
- `HITSLIMIT` —— 射击前等待的 CPU 时间秒数；
- `UPDATETIME` —— 更新 Pod 状态前等待的秒数（也可以设成 0.x，例如 0.5）；

结果就是一场与机器对抗的更艰难的游戏体验。

> 💡 **译注**：为什么 `HITSLIMIT` 和 `UPDATETIME` 能让游戏「更难」？因为这两个参数决定的是游戏对集群真实状态的采样频率：`UPDATETIME` 太长，屏幕上的外星人（Pod）与现实脱节，你看到的目标其实已经被删掉了；`HITSLIMIT` 卡住射击节奏，则在 Pod 重启很快的场景下直接压制了你的出手次数。这也正是它的局限——难度参数同时改变了「测量精度」，所以别把它测出的重启耗时当成精确基准。

## 使用场景

在生产环境采用混沌工程策略是非常有用的，因为这是唯一能验证系统是否扛得住意外破坏性事件的办法。

KubeInvaders 是个游戏——所以请不要把它太当真！——但它确实演示了几个重要的使用场景：

- 测试 Kubernetes 集群在 Pod 被意外删除时的韧性
- 采集 Pod 重启时间这类指标
- 调优 readiness probe

## 下一步

我想继续添加一些好玩的功能，并把它集成进 Kubernetes dashboard，因为我计划把它变成一个「面向 Kubernetes 的游戏化混沌工程与开发工具」，帮助开发者在 Kubernetes 环境里与 Deployment 交互。例如：

- 瞄准外星人以获取 Pod 日志
- 通过射击某些特定对象来部署 Helm Chart
- 读取存放在 Deployment 某个特定 label 里的消息

欢迎为 <https://github.com/lucky-sideburn/KubeInvaders> 做贡献，并在 [Twitter](https://twitter.com/luckysideburn) 上关注 #kubeinvaders 的最新消息。

---

## 总结

- **它验证的是「Pod 突然消失」这一种故障。** 随机删 Pod 能同时暴露三件事：控制器能否按预期重建、重建要花多久、readiness probe 的取值是否让流量在 Pod 就绪前就打进来。范围窄，但对这三个问题很直接。

- **难度参数会污染测量结果。** `UPDATETIME` 与 `HITSLIMIT` 同时控制「多难打」和「屏幕与真实集群差多远」，所以它适合做定性观察和演示，不适合当基准测试工具。

- **它是演示与教学工具，不是故障注入平台。** 没有故障编排、没有可复现的随机种子、没有与其他系统联动的能力。要可复现、可编排的混沌实验，应该用 Chaos Mesh、LitmusChaos 这类工具。

- **安装成本的判断很简单**：有 Helm 就用 Helm，一条命令带上 `target_namespace`；`n` 键在多个命名空间之间跳转，正好配合一次安装、多目标切换的用法。

- **一个容易被忽略的用法**：把 `ALIENPROXIMITY` 调大、`HITSLIMIT` 调小，让飞船更难打中，等于人为拉高「单位时间内被删 Pod 的密度」——这是在受控范围内加压的一种土办法。

一句话：把混沌工程做成游戏，最大的收益不是测出什么数字，而是让团队愿意真的去看集群在 Pod 消失时是怎么自愈的。
