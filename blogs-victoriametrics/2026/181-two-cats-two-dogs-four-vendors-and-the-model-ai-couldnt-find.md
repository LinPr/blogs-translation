# 两只猫、两只狗、四家厂商，以及 AI 找不到的那个模型（Tech Talk 配套文章）

> 原文标题：Two cats, two dogs, four vendors, and the model the AI couldn't find (Tech Talk Companion)
> 原文链接：https://victoriametrics.com/blog/two-cats-two-dogs-four-vendors-and-the-model-ai-couldnt-find/
> 发布日期：2026-09-07

---


## 核心要点

- 他把查询写成 24 小时最大值，再做平均以平滑，每只猫一条序列
- 指标、日志、追踪、vmanomaly，以及它们之间所有的胶水，都跑在他实验室里 2 个 CPU、4 到 6 GB 内存上
- 整件事，包括调参与上线，他花了不到 90 分钟
- clip_predictions 把模型钉在一个合理区间内。下限是 0.001，因为用猫砂盆的次数不能是负数，但连续 2 天用 0 次仍然应该被标为异常
- Tech Talks 停更了几个月，在第 13 期里我终于有机会问为什么

## 导读

Tech Talks 停更了几个月，在[第 13 期](https://www.youtube.com/watch?v=n_aN4Z2Eb8I)里我终于有机会问为什么。Mathias Palmersheim 一脸正色地回答：他的用户对喂食器和猫砂盆的可用性与易用性不满意，在修好之前他不被允许回到直播。（全文分 8 个小节展开。）

---

这些用户是两只狗和两只猫，而且它们都有头衔。Maisie 是一只通过救助机构来到他家的柴犬，最近刚被晋升为首席「汪务官（chief executive pawofficer）」。Millie 是 `/dev/null` as a service 的负责人，理由是她是个吞掉一切、却怎么也长不胖的黑洞。Max 已经尽力了。Moxxie 是混乱工程师（chaos engineer），后面真正要紧的是她。

这是我加入 VictoriaMetrics 之后的第一次 tech talk。我本以为会看到一个可爱的 demo，结果听到了一个关于告警设计的论证，比大多数聊生产系统的人讲得都好。

## 解决方案工程团队住在 Home Assistant 里

Mathias 的同事 Zakhar 把咖啡机接进了 [Home Assistant](https://www.home-assistant.io/)，而 Home Assistant 知道他到底什么时候真的醒了。大多数咖啡机会让你设一个闹钟，于是每天 7:45 准时开始煮，包括周六；等你下楼时，加热盘已经把咖啡熬了一个小时。Zakhar 的咖啡机改成在他起床活动时才煮。另一位队友 Stephen 更进一步，给自己搭了一套钢铁侠式起床流程：灯光像温和的闹钟一样渐渐亮起，睁开眼时还能收到一份当天的简报。这个团队里没人每天早上被同一首歌惊醒。

我提这个是因为它解释了整场演讲的其余部分。这些人下班后也在玩这套东西，动机与工作毫无关系——所以那个「宠物项目」其实并不是玩具。

## 多家厂商、一块玻璃面板，以及一条关于云的硬规矩

买设备时带了一个约束，任何在云厂商故障期间上过支持班的人都会觉得眼熟。Mathias 希望 us-east-1 出事那天他家的灯照样能亮，而他对原因说得很直白：那正是他忙着帮那些自己系统挂掉的客户的时候。所以每个设备都必须能通过 LAN 控制，这一条就砍掉了大量本来不错的硬件。

也没有哪一家厂商把传感器做全。PetLibro 做饮水机和喂食器，Whisker 做 Litter-Robot，Roborock 负责善后，TP-Link 与 Aqara 管灯和开关。四家厂商、四个 app、四套数据模型，而房主不想为了查孩子有没有关灯、或者谁忘了照顾动物而打开四个 app。

Home Assistant 是把这一切粘住的东西。传感器推数据给它，或者它对少数只会讲云的设备轮询云 API。然后是我没预料到的部分。Mathias 把 Home Assistant 称作他最喜欢的 Prometheus exporter，而他是认真的：[Prometheus 集成](https://www.home-assistant.io/integrations/prometheus/)会在 `/api/prometheus` 上发布 Home Assistant 知道的一切，前面挂一个长期访问令牌。

之后就是一次普通的 scrape。他用的不是 scrape job 而是 Telegraf，这需要显式声明格式，因为 Telegraf 支持好几种；再加一个 field drop 过滤器，干的是 relabeling 规则的活。Home Assistant 会发出状态变更计数器以及一堆他用不上的元数据，而那些元数据的 cardinality 很高，所以他在源头就丢掉，而不是先存下来再过滤。Telegraf 推进单机版 VictoriaMetrics，Grafana 从那里读。

既然 Home Assistant 已经有仪表盘了，为什么还要折腾？因为在它上面做长时间范围很别扭，而在同一窗口里对比几个指标更糟。在 Grafana 里他调出了 90 天的猫体重，Moxxie 的线在往上飘。她好像在为过冬做准备，尽管她住的地方外面有 100 度（华氏）。

整条链路大致是这个样子：

```
  ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌───────────┐
  │ PetLibro  │  │  Whisker  │  │  Roborock │  │ TP-Link / │
  │ 喂食/饮水 │  │Litter-Robot│  │   扫地机  │  │   Aqara   │
  └─────┬─────┘  └─────┬─────┘  └─────┬─────┘  └─────┬─────┘
        │ LAN          │ LAN          │ LAN          │ LAN
        └──────────────┴──────┬───────┴──────────────┘
                              ▼
                  ┌───────────────────────┐
                  │    Home Assistant     │
                  │  /api/prometheus      │  ← 长期访问令牌
                  └───────────┬───────────┘
                              │ HTTP scrape
                              ▼
                  ┌───────────────────────┐
                  │       Telegraf        │
                  │ 声明格式 + field drop │  等价于 relabeling
                  └───────────┬───────────┘
                              │ remote write
                              ▼
                  ┌───────────────────────┐
                  │  VictoriaMetrics      │
                  │  （单机，2 vCPU）     │
                  └───────────┬───────────┘
                              │
                ┌─────────────┴─────────────┐
                ▼                           ▼
        ┌───────────────┐           ┌───────────────┐
        │    Grafana    │           │    vmalert    │
        │   90 天曲线   │           │  规则 + ALERTS│
        └───────────────┘           └───────┬───────┘
                                              │ webhook
                                              ▼
                                      ┌───────────────┐
                                      │ Alertmanager  │
                                      └───────┬───────┘
                                              │ POST
                                              ▼
                                      ┌───────────────┐
                                      │  ntfy（自建） │
                                      │ 全屋一条推送  │
                                      └───────────────┘
```

## 会自己消失的告警

第二个理由是设计层面的论证，也是这场演讲里我最想复述给「正在给团队搭告警」的人听的部分。

Home Assistant 有一个强大的自动化引擎，做「动作传感器触发就开灯」这类事非常棒。但对于「需要人介入的问题」——比如水碗空了要加水、猫砂盆满了要清理——Mathias 想要的是类似事件响应工具那样的东西：问题解决后通知会被更新或删除，这样他不必去翻仪表盘确认是不是别人已经处理了。Home Assistant 通知还缺的另一件东西是 `ALERTS` 指标，vmalert 用它来跟踪哪些规则在一段时间里处于 pending 或 firing 状态。这个指标是 VictoriaMetrics 维护的[告警统计仪表盘](https://grafana.com/grafana/dashboards/24553-victoriametrics-alert-statistics/)的骨架，Mathias 用它向他的利益相关者／宠物证明他们被照顾得很好，从而允许他继续做 tech talk。

于是指标住在 VictoriaMetrics，[vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/) 评估告警规则并把告警发给 Alertmanager，Alertmanager 向自建的 [ntfy](https://docs.ntfy.sh/) 服务器 POST 一个 webhook，全屋每个人收到一条推送。他承认用了 AI 写了个小服务，在 Alertmanager 解决告警之后把 ntfy 里的通知删掉。如果你不想写这层胶水，Alertmanager 也支持 email、Discord、Telegram，以及几乎所有事件响应工具。

我们看的那个告警叫 `Thicc Kitty`。Mathias 偷偷把阈值降到了 10.5 磅好让它在 demo 中触发，而我逮住了他，因为旁边那块仪表盘写着 11。他认了。通知落到他手机上时带一个直通 Grafana 面板的链接，所以至少这个关于猫体重的告警是可处置（actionable）的。

## 阈值放在 git 仓库里，由一个不用 IDE 的人编辑

这是我会直接偷走的技巧，而且它只有一个参数。

vmalert 从普通文件、Kubernetes 资源或一个 HTTP URL 加载规则。Mathias 让它指向 HTTP 上的一个 git 仓库。这意味着 `Thicc Kitty` 的阈值就是某个文件里的一行，而文件前面有个网页编辑器，他妻子不必住在 IDE 里也能改。她在浏览器里打开仓库，把 10.5 改成 11.25，提交，vmalert 在下次轮询时取到它——在他的配置里是一分钟一次——而我们在直播里两次熬过了这一分钟，等告警自己解除。有人还要求放点激昂的音乐。

Grafana 通过数据源配置查询 vmalert API，把这些显示为[数据源托管告警（data source managed alerts）](https://docs.victoriametrics.com/guides/vmalert-datasource-managed-alerts-grafana/)。如果你想跳过 Grafana，设置 `-vmalert.proxyURL` 也能在 VMUI 里露出同样的规则与状态。Stephen 在聊天里描述了他更喜欢的路径：他把 operator 的 [VMRule](https://docs.victoriametrics.com/operator/resources/vmrule/) 资源应用到集群，这会以同样支持热重载的方式把规则写成一个普通文件，Argo CD 每分钟拉一次。浏览器标签页或 GitOps，同一个思路。

这个思路值得直白说出来，因为它能推广到猫以外。**阈值是告警规则里最可能出错、又最不需要工程师来修的那一块。** 把它放在真正知道正确数字的人够得着的地方。在这个家里那个人是他妻子，转述兽医的说法。在工作里那大概是你应用／服务的 owner；无论哪种，你都把「最常发生的改动」从自己身上挪走了。

## 静态阈值的短板

兽医给了他一个体重数字。超过 11.25 磅，Moxxie 就需要更多玩耍、更少食物，或者换种食物。这是容易的情形，而且它比你想象的更少见。

兽医没给他猫砂盆访问次数的数字。太少可能意味着猫便秘或者根本去不了砂盆。太多可能指向感染。两个方向都不好，都没有公开数字，而正常范围取决于个体差异。Mathias 的总结是：猫在大多数时候太混乱了，不适合静态阈值——Moxxie 的混乱工程师头衔就是这么来的。

他把查询写成 24 小时最大值，再做平均以平滑，每只猫一条序列。光靠肉眼看图就知道，Millie 有两三段连续好几天完全没有访问，而 Moxxie 出现了一个尖峰。要用一条规则同时抓住这两种情况、又不误抓正常波动，你写出的是一个一年后团队里没人敢碰的互联规则集。

这里 [vmanomaly](https://docs.victoriametrics.com/anomaly-detection/) 就是答案。领导它的 Fred Navruzov 在直播前坐下来和 Mathias 一起调模型。他们用了 [Temporal Envelope](https://docs.victoriametrics.com/anomaly-detection/components/models/#temporal-envelope)，这是 v1.30.0 引入的自研模型，它从趋势、日历模式与节假日中学出一个期望区间，并在推理过程中持续适应，同时不让单个尖峰把它永久掰弯。Z-score 与中位数绝对偏差完全处理不了季节性。Prophet 能处理季节性，但不支持对模型的在线更新；Temporal Envelope 同时支持季节性与在线模型更新。

调参正是你自己知识的注入点，而且这些参数即使背后的统计看不懂，也依然可读。他们用到的几个：

- [`detection_direction`](https://docs.victoriametrics.com/anomaly-detection/components/models/#detection-direction)，这里设为 both，因为两个极端都有含义。对请求延迟你会设为只朝上。Mathias 说得更好：从来没有人因为网站加载太快而不高兴。
- [`clip_predictions`](https://docs.victoriametrics.com/anomaly-detection/components/models/#clip-predictions) 把模型钉在一个合理区间内。下限是 0.001，因为用猫砂盆的次数不能是负数，但连续 2 天用 0 次仍然应该被标为异常。
- [`min_deviation_from_expected`](https://docs.victoriametrics.com/anomaly-detection/components/models/#minimal-deviation-from-expected) 丢掉小到不值得关心的偏离。
- 季节性预设处理一天内小时级与一周内天级的形状，而节假日可以直接编码，这就是让 Black Friday 不被读成事故的办法。
- 一个 streaks 设置让条件持续一段时间才计数，于是孤零零的一个尖峰不会把人叫醒。

UI 会在你拧这些旋钮时把模型画在你的真实数据旁边，所以你能看着期望区间移动。看起来对了之后他们把它导出，要么是一份包含服务器信息与查询的完整独立配置，要么只是模型那一块。Mathias 取了模型块，因为他已经有 vmanomaly 在跑。

## 那个让人不太舒服的部分

Fred 和 Mathias 花了大约一小时。我问整个搭建过程花了多久，而他自己提出了那个更难的问题：如果你没有 Fred（我们的产品负责人）怎么办？

vmanomaly 为这种情形在 UI 里自带[一个助手](https://docs.victoriametrics.com/anomaly-detection/ui/#ai-assistance)。它接受任意 OpenAI 兼容端点、Anthropic 兼容端点、OpenRouter 或 Amazon Bedrock，而那些端点背后的模型可以驱动 vmanomaly UI。这次 Mathias 和 Fred 跑的是 Claude Fable 5。他输入一段自然语言提示，要求一个用 streaks 来发现猫砂盆使用过频或过少的模型，批准那些工具调用，然后我们看着它驱动界面、结果流式返回。

它把所有东西都选成了 Prophet 模型，而 Mathias 一眼就认出了这个失误，因为他和 Fred 在搭 [agent skills](https://docs.victoriametrics.com/ai-tools/#agent-skills) 时已经踩过。模型读取的上下文不管数据长什么样都会把它推向 Prophet 模型，而他上线前忘了更新自己的 skills。Mathias 还忘了加 vmanomaly assistant 的 MCP server URL，所以那个助手是「绑着一只手」在工作。这个错误配置让 vmanomaly assistant 以为它无权访问新的 `temporal_envelope` 模型，于是助手退而求其次选了 seasonal quantile 模型。seasonal quantile 模型的结果相当接近，抓住了尖峰和低谷，却从没找到 Temporal Envelope——这个问题也许会在下个月的 tech talk 里处理。

这是我在厂商直播里没想到会看到的。Mathias 把它说出来了：我们的专业知识比光靠 Claude 能拿到的要好，而我们今天验证了这一点。

即使在直播后 Mathias 修好了 MCP 问题、更新了 skills，Fable 给出的 Temporal Envelope 模型还是比 Mathias 和 Fred 不用助手搭出来的差一点。聊天里又把它磨得更锋利。Mark 指出你应该在问 agent 任何问题之前，先定义它的角色与护栏——这正是「模型自信地抓错工具」的解法。Stephen 指出，一个能让你看见模型在干什么的 UI，让这个模型几乎谁都能用。他说得对，也正是为什么错误答案在一分钟内就暴露了，而不是在经历一周的坏告警之后。一个丢给你一份你无法检视的配置的助手，比一个把输出画在你自己的数据上的助手风险高得多。

## 跑起来要多少成本

指标、日志、追踪、[vmanomaly](https://victoriametrics.com/products/enterprise/anomaly-detection/)，以及它们之间所有的胶水，都跑在他实验室里 2 个 CPU、4 到 6 GB 内存上。用他的话说：机器学习不必在地下室摆一机架 H100。如果你地下室真有一机架服务器——或者更可能的是一个需要被盯着的数据中心——同一套栈可以用 Kubernetes operator 与集群版本扩展上去。

上面大部分是开源核心。vmanomaly 是我们企业版的一部分，需要 license key；它读写你已经在跑的那个 VictoriaMetrics，无论开源还是企业版，vmalert 与 Grafana 都不用动。如果你想在家试试猫砂盆那件事，有个[试用 license](https://victoriametrics.com/products/enterprise/trial/)。

整件事，包括调参与上线，他花了不到 90 分钟。

## 现在我想给 Gizmo 也来一套

我的猫是一只住在我们车库里的户外猫。她在那里睡、在那里吃、也在那里「办别的事」，而我完全不知道她一天都在干什么。我想在她身上装个 GoPro，有戏的时候告警。

不过前面挡着一个真正的工程问题，而这正是这场演讲擅长暴露的那类问题。Gizmo 冬天更重，夏天换毛后更轻，所以她的体重波动原因完全与生存有关，与健康无关。而我首先根本没办法把她放上秤。Mathias 认为这是个后续直播的话题。Fred，开始热身吧。

下个月我们的联合创始人 Roman 会带 Tech Talk #14，用 AI agent 走一遍 VictoriaMetrics、VictoriaLogs 与 VictoriaTraces，用我们 MCP server 里的 skills 横跨整个栈，而不是只操作某一个组件的 UI。Mark 关于护栏的问题会在直播里、由写那些 skills 的人认真回答。

> 💡 **译注**：文中反复出现的 **agent skills** 与 **MCP server** 是两件事，容易混。MCP（Model Context Protocol）是模型访问外部工具的协议层，决定「agent 能调哪些工具」；而 skill 是写给 agent 的说明书／剧本，决定「什么时候该用哪个工具、参数怎么填」。Mathias 的翻车正是这两层同时出问题：skills 没更新（剧本过期）＋ MCP server URL 没配（工具根本没接上），于是模型只能凭上下文猜，猜成了它最熟悉的 Prophet。这也解释了为什么护栏要写在 skills 里、而不是指望模型自己判断。

Gizmo，我们那只住在车库的户外猫

九月底我们会在 WeAreDevelopers 有展位，十月在 Raleigh 的 All Things Open，十一月在 KubeCon。视频描述里有一个[Google Form](https://docs.google.com/forms/d/e/1FAIpQLSeshaBBdN3weXMcSYD7_xfvIssx0rj_0t00AWsXf34Uw2Mysw/viewform?usp=header)，可以提你想听的话题；发到 [michelle@victoriametrics.com](mailto:michelle@victoriametrics.com) 的内容我也会全部读。如果你发现了 VictoriaMetrics 一个我们没想到的用法，请发给我们。

另外，帮我定个性：你养了几只宠物，以及你是狗派还是猫派？聊天里是分裂的。

*由工程师写，为工程师而写。*

- [VictoriaMetrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [Tech Talk](https://victoriametrics.com/blog/tags/tech-talk/)
- [vmalert](https://victoriametrics.com/blog/tags/vmalert/)
- [vmanomaly](https://victoriametrics.com/blog/tags/vmanomaly/)
- [Home Assistant](https://victoriametrics.com/blog/tags/home-assistant/)
- [Video](https://victoriametrics.com/blog/tags/video/)

---

## 总结

**关键结论**

- 他把查询写成 24 小时最大值，再做平均以平滑，每只猫一条序列
- 指标、日志、追踪、vmanomaly，以及它们之间所有的胶水，都跑在他实验室里 2 个 CPU、4 到 6 GB 内存上
- 整件事，包括调参与上线，他花了不到 90 分钟

**行文脉络**

- 解决方案工程团队住在 Home Assistant 里
- 多家厂商、一块玻璃面板，以及一条关于云的硬规矩
- 会自己消失的告警
- 阈值放在 git 仓库里，由一个不用 IDE 的人编辑
- 静态阈值的短板
- 那个让人不太舒服的部分
- 跑起来要多少成本
- 现在我想给 Gizmo 也来一套

*（本段由正文结构与核心要点自动整理。）*
