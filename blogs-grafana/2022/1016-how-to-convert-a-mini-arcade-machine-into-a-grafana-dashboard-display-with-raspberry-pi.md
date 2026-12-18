# 如何用树莓派把一台迷你街机改造成 Grafana dashboard 显示器

> 原文标题：How to convert a mini-arcade machine into a Grafana dashboard display with Raspberry Pi
> 原文链接：https://grafana.com/blog/how-to-convert-a-mini-arcade-machine-into-a-grafana-dashboard-display-with-raspberry-pi/
> 发布日期：2022-09-23

---

## 核心要点

- Wix 基础设施团队负责人 Yonatan Mevorach 疫情居家只剩一台显示器，于是把公司发的迷你街机改造成专属 Grafana 监控屏。
- 硬件替换方案是 **Raspberry Pi Zero** 当"新大脑"：可编程、USB 供电可常开、能带动其他元件、自带 Wi-Fi。
- 原电路板上 **10 个引脚**对应 10 个按键，第 11 个"神秘引脚"沿边缘串起所有按键，查证后确认是**接地引脚**（ground），用于闭合电路。
- 按键接 GPIO、屏幕换成同尺寸 **2.4 英寸 LCD**（附带接线指南），驱动代码从 Python 移植到 JavaScript。
- 最后一步是用 **Grafana API** 把图表渲染到 LCD 的 display driver，再用焊接工具把各部件连起来；整个过程"花了几个星期，但非常有成就感"。

## 导读

这是一篇人物故事，也是一个完整的"从零开始折腾硬件"的样本：一个只写 JavaScript 的后端工程师，为了给自己多一块 Grafana 屏，第一次拆电子设备、第一次焊接、第一次读 GPIO 文档。技术难度并不高——难的是把"我不懂硬件"这件事放下。文章按时间顺序走完了逆向拆解、选主控板、解引脚之谜、换屏移植驱动、用 API 出图这五步，每一步都踩到了新手最容易卡住的地方。如果你也想做一块挂在墙上的 dashboard 屏，这篇可以当路线图看。

---

新冠疫情来袭时，Yonatan Mevorach 面临一个意料之外的挑战，需要一个意料之外的解决方案。

作为 [Wix](https://www.wix.com/)（那家流行的建站平台）的基础设施团队负责人，他习惯了看办公室墙上挂着的多块显示器。这些显示器在 Grafana dashboard 之间轮播，帮团队盯住 Wix 的众多服务。"我们在办公室工作的时候，基本上整天都在盯着数据看，"Mevorach 说，"一旦有问题，我们就能抓到，避免给用户造成真正的麻烦。"

Wix 当时刚上线一个新服务，Mevorach 想格外关注对应的 dashboard，以便微调它们的指标和限额。但只有一个问题：突然被隔离在家办公，他手上只剩一台显示器。

在他最近的 GrafanaCONline 2022 演讲《给电子设备动手改造以显示 Grafana dashboard 的初学者指南》（[现已可点播](https://grafana.com/go/grafanaconline/2022/wix-electronics-hacking-to-display-grafana-dashboards-use-case/?pg=how-to-convert-a-mini-arcade-machine-into-a-grafana-dashboard-display-with-raspberry-pi&plcmt=in-text)）中，这位 web 开发者讲述了当新服务的流量开始涌进来时，他不得不发挥创造力。

"我环顾桌子，心想：'我真的很想念那块专门用来看 Grafana 的额外显示器'，尤其是在这个新服务的关键时期，"Mevorach 说，"然后我注意到我有这台印着 [Wix Engineering](https://www.wix.engineering/) 的迷你街机，是我们某次内部会议上发的。"

看着街机那块小屏幕，Mevorach 说自己有了一个"顿悟时刻"。如果把它改成一块 Grafana 显示器会怎样？这听起来不现实，但他还是跟着第一直觉走了——尤其是他知道同事们桌上也有同样的街机设备。他获得批准回办公室取机器，然后开始动手。"他们很乐意让我把一些机器带回家拆开，就为了看看我能不能靠猜摸清它们的工作原理，"Mevorach 说。

## 逆向工程一块 Grafana dashboard 显示器

尽管 Mevorach 此前从未改造过电子设备，他还是踏上了逆向工程这台机器的旅程，目标是让它显示 Grafana dashboard。首先，他把各个部件拆分开，看看哪些可以复用、哪些需要替换——比如原来的 CPU。

他还希望这台机器可编程、能联网，这样改造后的版本就不会被电池限制。于是他把 Raspberry Pi Zero 引入进来，作为"我机器的新大脑"，Mevorach 说。"它是我能写代码、能编程的东西。它通过 USB 供电，所以可以一直开着，还能给我接上的其他电子元件供电。"此外，它还能通过 Wi-Fi 接入互联网。

下图是他拆解后重新组装的部件连接关系，也是后面几节的技术主线：

![改造后的部件连接：街机原有的 10 个按键经排线接到 Raspberry Pi Zero 的 GPIO，2.4 英寸 LCD 通过 display driver 接收帧，而帧的来源是 Pi 上运行的代码向 Grafana API 取回渲染好的图表。](/images/posts/grafana/1016-how-to-convert-a-mini-arcade-machine-into-a-grafana-dashboard-display-with-raspberry-pi/01-parts-wiring.svg)

## 破解引脚之谜

接下来，他检查了电路板：上面有一排 10 个引脚，通过排线连到街机的主控制器。"我判断每个引脚对应一个按键，但有一个神秘引脚沿边缘把所有按键都连了起来，"Mevorach 说。一次 Google 搜索显示，那是接地引脚，用来闭合电路。

他研究了"Hello, World!"式的入门代码，学习如何把 Raspberry Pi 接到任意按键上。"最直接的接法，是把按键上的一个引脚接到 Raspberry Pi 的某个 GPIO 引脚（general-purpose input/output，通用输入输出）上，"Mevorach 说。

他还决定换上一块同样尺寸的 2.4 英寸 LCD 屏，这块屏幕附带了一份指南，说明 LCD 的各个按键应当如何接到 Raspberry Pi 的引脚上。由于示例代码是 Python 写的，而 Mevorach 主要是 JavaScript 用户，他最终把 Python 代码移植成了 JavaScript。"这帮我稍微理解了这些 display driver 在幕后是怎么工作的，"他说。

在搞明白如何用 Grafana API 把图表渲染到屏幕的 display driver 上之后，最后一步是用一套焊接工具把各部件连起来。他靠看 YouTube 视频学会了如何搭建这台物理 dashboard 机器。

最终，他的迷你街机显示器跑了起来，可以持续关注 Grafana dashboard 了。整个第一次搞电子改造的过程"花了几个星期，但非常有成就感"，Mevorach 说。而且这也不会是最后一次。"我觉得如果能做出靠电池或太阳能供电、同时还能看图表的东西，那会很酷。"

> 💡 **译注**：为什么这个项目对可观测性团队有参考价值？因为它把"监控的可见性"从屏幕里搬到了物理空间——值班室里那块一直在轮播的墙屏，比任何告警配置都更早让人注意到异常趋势。真正的技术门槛其实不在硬件：GPIO 接按键、LCD 接排线都是照着教程就能做的事，难的是最后一步"用 Grafana API 取渲染好的图"。这也是这类项目的通用模式：Raspberry Pi 只当浏览器/渲染终端，图表渲染放在服务端，屏上不过是把图片或 kiosk 页面刷出来——这样 dashboard 的定义仍然只有一份，不会在设备上分叉。

[观看完整演讲](https://grafana.com/go/grafanaconline/2022/wix-electronics-hacking-to-display-grafana-dashboards-use-case/?pg=how-to-convert-a-mini-arcade-machine-into-a-grafana-dashboard-display-with-raspberry-pi&plcmt=in-text)，看这位 Wix 开发者一步步改造显示 Grafana dashboard 的项目。我们的全部 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=how-to-convert-a-mini-arcade-machine-into-a-grafana-dashboard-display-with-raspberry-pi&plcmt=in-text) 场次现在都可以点播。

---

## 总结

- **需求很朴素，解法也很朴素**：目标只是"再多一块能一直显示 Grafana 的屏"。不需要专用硬件，一台 Raspberry Pi Zero 加一块同尺寸 LCD 就能顶替。
- **逆向拆解的顺序值得借鉴**：先分离部件、判断哪些能复用（外壳、按键、排线）与哪些必须换（CPU），再决定主控板；先确认供电与联网方式，再谈软件。
- **引脚排查的关键一步是找公共端**：10 个按键各占一个引脚，第 11 个把全部按键串起来的那根就是 ground——新手最容易在这一步绕远路，其实一次搜索就能确认。
- **驱动代码可以换语言**：厂商示例多是 Python，但逻辑就是"往 display driver 写帧"，移植到 JavaScript 只是把同样的寄存器操作重写一遍，顺带能真正看懂驱动在做什么。
- **渲染放在服务端**：用 Grafana API 出图而不是在设备上跑一套完整前端，dashboard 定义仍然只有一份，设备只是显示终端——这是这类墙屏项目能长期维护的前提。

一句话概括：这故事的技术含量不高，但它示范了一件事——可观测性的最后一公里往往不是查询和存储，而是"让人抬眼就能看见"。
