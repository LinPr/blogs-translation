# 用 Grafana 及其他云原生方案实时监控机器人

> 原文标题：Monitoring robots in real time with Grafana and other cloud native solutions
> 原文链接：https://grafana.com/blog/monitoring-robots-in-real-time-with-grafana-and-other-cloud-native-solutions/
> 发布日期：2022-07-07

---

## 核心要点

- 作者用 Flask + GPIO Zero 把两台机器人（Linus 与 Torvalds）的控制接口做成 Web 应用，再灌入 Prometheus + Jaeger + Grafana 做实时监控。
- 指标链路依赖 Python 的 `prometheus_flask_exporter` 库：由 Prometheus 抓取 Flask 应用暴露的指标，再在 Grafana 里出图。
- 追踪链路用 Jaeger：机器人眨眼、手臂移动各触发一个 span，span 被送往 Grafana 消费，用来判断动作是否真的执行。
- 部署用 Helm chart 装 Jaeger / Prometheus / Grafana；测试阶段用 Kind，最终产品改用 k3s。
- 最终看板同时呈现 Jaeger span、每秒请求数、平均响应时间、内存占用、处理器利用率、Kubernetes Pod 存活时长七类信号。
- 作者的核心结论是：把 Grafana 看板用在创客项目上，能暴露错误、宕机和连接问题——这类诊断能力原本只存在于生产环境。

## 导读

这是一篇创客视角的实践记录：一个业余机器人玩家，如何把生产环境里那套 Prometheus + Grafana + Jaeger 搬到两台玩具机器人上。文章的价值不在于技术有多深，而在于它展示了一个完整的分层落地过程——从 Flask 控制接口、到容器化、到 Kubernetes 部署、再到看板设计，每一步都说明了「为什么需要这一层」。如果你正想把可观测性概念讲给不熟悉运维的人听，这个案例比任何架构图都直白。

---

*Edgardo Peregrino 是一位自由职业软件开发者、写作者、创客和 IT 技术员。*

六年来，我一直是个热情的创客，专注机器人方向。最近我进入了云原生计算的世界，这让我能把创客项目与 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt)、[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)、Jaeger 这类开源工具结合起来。

我从 2016 年买下第一块 Raspberry Pi 3、第一次学会点亮一颗 LED 起就拥抱了开源。此后我学会了用键盘、Android 手机、Intel Neural Compute Stick 2（用于目标检测）等方式控制机器人。后来我决定加上 Grafana 做实时监控，以确保机器人在任何时候都在运行，并且请求之间的延迟极小。此前确实没人尝试过这件事，所以我觉得该由我正面接下这个挑战。

尽管我只是把它当爱好，但对任何在装配工厂里用工业机器人、以 100% 可用性和最小请求延迟为目标的人来说，监控都尤其重要。当你处理非常精确的动作、必须避免任何错误时，它同样是关键。

我一直在做的项目涉及我的两台机器人：Linus（下左）和 Torvalds（下右）。是的，我用 Linux 创始人的名字给它们命名，因为他启发我走进开源。

![两台机器人 Linus 与 Torvalds](https://a-us.storyblok.com/f/1022730/46d09f21db/monitoringrobots1.png/m/filters:format(webp):quality(90)/)

接下来我带你走一遍搭建监控的经历，以及我一路学到的东西。

## 起步

我的旅程始于去年，当时我成功做出了一个控制机器人的图形界面（GUI）。那时我正在寻找控制它们的新方式——最初我用蓝牙键盘做键盘控制，也用 Android 智能手机当机器人控制器。我偶然看到[一篇文章](https://projects.raspberrypi.org/en/projects/python-web-server-with-flask)，讲如何用 Flask 这个 Python 库创建 Web 应用，于是我照着教程试了一遍，就这么上路了。

我拿几个示例应用来回折腾，然后决定把 Web 开发与 LED、舵机、电机的控制结合起来。跑通之后，我转向了机器人。我找到的那些教程（比如[这一篇](https://www.instructables.com/Python-WebServer-With-Flask-and-Raspberry-Pi/)，它创建一个 Web 服务器并用 LED 和按钮）都太老了，用的是 RPi.GPIO 库而不是更新的 GPIO Zero 库。由于找不到现成帮助，我决定自己搞明白。我最终通过折腾 GPIO Zero 而非更老的 RPi.GPIO 库，成功控制了 GPIO 引脚。

在控制机器人这件事上，帮了我大忙的另一样东西是 jQuery，因为它让我能做到「只有按住鼠标左键时才移动机器人」。这正是我做出一个可用机器人控制器所缺的那一块。

到那时我一直只用一台机器人，于是我决定把项目扩展到两台。为什么？因为控制一台机器人已经被做过很多次了，而能控制两台或更多机器人显然有用得多。

去年六月事情开始加速：我被 Udacity 设立的 SUSE 奖学金项目录取了。这个项目聚焦 Docker、Kubernetes、ArgoCD 这类云原生工具，当我学会用这些工具部署 Flask 应用时非常兴奋。我决定拿现有的示例应用去试这些额外的工具，把我已有的应用部署到云上。

这个 GitHub [仓库](https://github.com/sentairanger/Flask-Dual-Robot)记录了我的工作，这段[演示视频](https://youtu.be/0TcClWLh6TA)展示了机器人的实际动作。

## 更上一层

尽管一切都成功了，但还是缺了点什么。我自己琢磨：我怎样才能把它推得更远？

答案在去年八月以另一次机会的形式出现了：我被 Cloud Native Application Architecture Nanodegree 项目录取。在三个月里，我学习了消息传递、监控服务，以及服务的安全加固。也是在那时，我学会了如何使用 Grafana、Prometheus、Jaeger 这类服务。

完成课程后，我做了一个小测试应用。我的目标是先监控一个小应用，再一路搭到我的监控系统。我的打算是把 Grafana、Prometheus、Jaeger 应用到我自己的应用上，弄清楚这些云原生工具是怎么工作的。为此我必须在 Python 里用 Prometheus Flask Exporter [库](https://github.com/rycus86/prometheus_flask_exporter)，让指标能被 Prometheus 消费、再在 Grafana 里呈现为图表。我还决定给这个测试应用集成 Jaeger。

安装 Jaeger、Prometheus 和 Grafana 时，我依赖 Helm chart，然后确认这些服务都在运行。要把 Jaeger 与 Grafana 集成，我需要正确的查询代理（query agent），这需要在 Linux 上写一些老派的 shell 脚本。（顺便说，我所有的实验都在我的 Ubuntu 20.04 机器上做，并按要求装了 Docker。）测试阶段我最初用 Kind，但最终产品用了 k3s。

我从小的开始：先监控一个让 LED 闪烁的基础 Flask 应用。之后转到控制两个舵机，再到控制一个带调速的直流电机。最后，是时候测试我的机器人 Torvalds 了。在确认一切运转良好之后，我决定拿双机器人应用来改，对基础代码做一些必要的修改。

让这个应用跑起来花了好几步，所以我按每一层来分别解释它如何运作。

### 基础应用

这是运行我机器人的应用。下面的图片是该应用的截图。

![机器人控制应用的界面截图](https://a-us.storyblok.com/f/1022730/09f0dc1d00/monitoringrobots2.png/m/filters:format(webp):quality(90)/)

### Docker 层

这一层把应用打包、让它能作为容器运行。这是必需的，因为下一步要部署的正是 Docker 镜像，由 Kubernetes 来调度。

下面的示意图展示了 Jaeger、Prometheus 和 Grafana 是怎么部署的。Jaeger 与 Prometheus 从应用收集数据，然后呈现为人类可读的图表。

![Jaeger、Prometheus、Grafana 的部署示意](https://a-us.storyblok.com/f/1022730/a8c31576e3/monitoringrobots3.png/m/filters:format(webp):quality(90)/)

借助 Jaeger，每当 Linus 或 Torvalds 的某只「眼睛」被眨一下，就会触发一个 span 并送往 Grafana 消费。我也能用 Jaeger 在 Linus 的手臂移动时触发 span。这对于调试问题、确认机器人是否在正常运行很有用。

下面你可以看到一个被检测到的示例 span：

![被检测到的示例 span](https://a-us.storyblok.com/f/1022730/a4461f1557/monitoringrobots4.png/m/filters:format(webp):quality(90)/)

就像前面提到的，Prometheus Flask Exporter 是必需的，这样 Prometheus 才能消费应用产生的数据、并在 Grafana 里呈现为图表。为了让 Prometheus 消费应用里的指标，我必须确认所有服务都在运行，并确认我用一个 Kubernetes 集群部署的应用在跑。

有了集群之后，我把浏览器指向 localhost 的 5000 端口，然后来回移动机器人。这样就产生了 Prometheus 和 Jaeger 可以消费、并送往 Grafana 的数据。

![两台机器人的监控数据链路：Flask 应用把每次 GPIO 操作暴露成 HTTP 接口，Prometheus Flask Exporter 在其上暴露请求数与耗时指标，Prometheus 抓取后由 Grafana 查询呈现；Jaeger 的 span 走另一条链路，最终汇入同一块看板。](/images/posts/grafana/963-monitoring-robots-in-real-time-with-grafana-and-other-cloud-native-solutions/01-monitoring-pipeline.svg)

### 看板

当确认采样数据足够之后，我做出了自己的 Grafana [看板](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt)（下图），看到数据被呈现成各种图表。

![Grafana 看板](https://a-us.storyblok.com/f/1022730/ac56113ef7/monitoringrobots5.png/m/filters:format(webp):quality(90)/)

在这块看板里，我可视化了：

- Jaeger span
- 每秒总请求数
- 平均响应时间
- 内存占用
- 处理器利用率
- 每秒请求数
- Kubernetes Pod 存活时长

搭好之后，我又移动了机器人，确认图表工作正常、能看到数据实时更新。那时我就知道自己赢了一局。

## 机器人与云原生计算

用 Grafana 实时监控应用，再把这件事应用到机器人这样的创客项目上，是一段很棒的体验，也是一趟理解 Prometheus、Grafana 和 Jaeger 如何运作的旅程。它还帮我更多地了解了云原生计算。

Grafana 是为你的应用创建看板的好工具，也可以用来监控应用的任何问题。把 Grafana 看板用在创客项目上，能让用户看到如何诊断错误、宕机和连接问题这类故障。未来我很想做的一件事，是用一个跑 k3s 的 Raspberry Pi 集群来运行这个应用。

我希望了解我的项目能启发你自己动手实验、接下别人没试过的新挑战。如果你想了解更多关于我的双机器人监控的内容，可以看这个 GitHub [仓库](https://github.com/sentairanger/Dual-Robot-Monitoring)，以及这段[演示视频](https://youtu.be/_cv85P9eIwU)，它展示了最终产品的实际效果。

---

## 总结

- **分层拆解比整体架构更好讲**：文章按「基础应用 → Docker 层 → Kubernetes 部署 → 看板」逐层说明，每一层只回答一个问题。这种写法让读者能定位自己卡在哪一层，而不是被一整套栈压住。
- **指标和追踪在这个案例里是两条独立链路**：Prometheus 走 `/metrics` 抓取，回答「请求有多快、有多少」；Jaeger 走 span，回答「这个动作到底执行了没有」。二者在 Grafana 里汇合，但采集路径完全不同。
- **GPIO 动作被建模成 HTTP 请求**：这是整个方案能成立的前提。机器人控制本来是一条硬件信号，只有先把它包成 Web 应用的请求，才能被 Flask Exporter 度量、被 Prometheus 抓取、被 Jaeger 追踪。
- **Kind 到 k3s 的切换是实用选择**：测试阶段 Kind 够快，最终产品要长期跑在边缘设备上，k3s 更合适。这个细节说明工具选型要跟着运行环境走。
- **创客项目是讲可观测性的好教具**：机器人动作是可见的、延迟是能感知的、错误是能复现的，比抽象的微服务更容易让人理解「指标、追踪、看板各自解决什么问题」。

> 💡 **译注**：文中「眨眼触发 span」听起来像玩具式的设计，但它恰好展示了分布式追踪的最小可用形态——一个 span 只需要三样东西：操作名、起止时间、以及它属于哪条链路。机器人的一次眨眼是一个有明确边界的原子动作，把 `robot=Linus`、`action=blink`、耗时作为标签记下来，就得到了和微服务调用一模一样的结构。这也是为什么作者能顺手用 Jaeger 来「确认机器人是否在正常运行」：span 缺失本身就是故障信号。
