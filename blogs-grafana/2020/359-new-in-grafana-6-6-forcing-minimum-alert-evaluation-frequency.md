# Grafana 6.6 新特性：强制最小告警评估间隔

> 原文标题：New in Grafana 6.6: Forcing minimum alert evaluation frequency
> 原文链接：https://grafana.com/blog/new-in-grafana-6-6-forcing-minimum-alert-evaluation-frequency/
> 发布日期：2020-03-03

---

## 核心要点

- Grafana 6.6 新增配置项 `alerting.min_interval_seconds`，管理员可以给所有告警规则的评估间隔设一个下限。
- 默认情况下每条规则是 1 分钟评估一次，但用户此前可以随意把这个值改小，从而给后端制造无谓负载。
- 下限的优先级高于单条规则自身的频率：规则设成 30 秒、下限设成 60 秒时，实际按 60 秒执行。
- 该限制对**已存在**的规则同样生效，用户会在 UI 上收到「间隔将被全局值覆盖」的警告。
- 这个特性由社区贡献者 @Uepoch 完成主要改动，官方随后推进并在 v6.6 中发布。

## 导读

这篇短文回答一个很具体的运维问题：怎么防止用户把告警评估频率设得过密、把 Grafana 后端压垮。答案是 6.6 引入的全局最小间隔配置，它简单粗暴地覆盖单条规则的设置，并对存量规则一并生效。读完你会知道这个配置项叫什么、优先级怎么排、用户端会看到什么提示，以及它为什么不是「建议值」而是「强制值」。

---

长期以来，管理员一直[希望](https://github.com/grafana/grafana/issues/14447)能强制规定告警规则两次评估之间的最小间隔。这对于限制那些不切实际的用户自定义告警规则很有用——它们评估得过于频繁，会给后端带来不必要的负载。

[@Uepoch](https://github.com/uepoch) 主动承担了这项工作，[完成](https://github.com/grafana/grafana/pull/17279)了 Grafana 后端中这项配置所需的全部改动，我们最终[把它推了上去](https://github.com/grafana/grafana/pull/21188)，并在 Grafana [v6.6](https://grafana.com/blog/2020/01/27/grafana-v6.6-released/?pg=new-in-grafana-6-6-forcing-minimum-alert-evaluation-frequency&plcmt=in-text) 中引入了这个特性。

默认情况下，一条告警规则被设定为等待一分钟后再重新评估，但用户是可以改这个值的。现在，管理员可以通过设置新的配置项 `alerting.min_interval_seconds`，强制使用更契合自身服务器负载的间隔。

这项新设置也会优先于每条规则各自的评估频率。因此，如果某条规则的频率被设成了低于最小间隔的值，最终执行的是最小间隔。

假设管理员把最小间隔设为一分钟（60 秒）。

如果用户试图创建一条每 30 秒评估一次的告警规则，ta 会收到一条警告：这条规则将每 60 秒评估一次，而不是每 30 秒。

下图示意这个覆盖关系如何决定最终生效的间隔：

![规则自身频率与全局下限比较后取较大值：30 秒被抬到 60 秒，且存量的旧规则同样受这个下限约束。](/images/posts/grafana/359-new-in-grafana-6-6-forcing-minimum-alert-evaluation-frequency/01-min-interval.svg)

> 💡 **译注**：这里的关键词是「强制」而不是「默认」。Grafana 的告警评估是后端 scheduler 驱动的，每条规则一个 ticker，间隔越短意味着单位时间内对数据源的查询次数越多——而这些查询往往是整套监控里最贵的那部分（尤其接的是 CloudWatch、Stackdriver 这类按 API 调用计费的数据源）。把它做成管理员侧的全局配置而不是用户侧的默认值，是因为真正的成本承担者是平台方：单个用户看不到别人规则叠加后的总查询量，只有管理员有能力判断后端还能承受多密的评估。也正因为它会静默改变既有行为，UI 上那句「你的间隔会被覆盖」的警告不是装饰，而是避免用户误以为规则仍按 30 秒在跑。

请注意，这同样会影响已经存在的告警规则：也就是说，如果某条规则创建之后管理员又施加了一个更高的全局间隔，用户仍然会被告知自己的间隔将被全局设置覆盖。

进一步了解 [Grafana v6.6](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=v66&pg=new-in-grafana-6-6-forcing-minimum-alert-evaluation-frequency&plcmt=in-text) 稳定版，其中包含对 [Alerting](https://grafana.com/docs/grafana/latest/alerting/notifications/?pg=new-in-grafana-6-6-forcing-minimum-alert-evaluation-frequency&plcmt=in-text)、[CloudWatch](https://grafana.com/grafana/plugins/cloudwatch?pg=new-in-grafana-6-6-forcing-minimum-alert-evaluation-frequency&plcmt=in-text)、[Explore](https://grafana.com/docs/grafana/latest/features/explore/?pg=new-in-grafana-6-6-forcing-minimum-alert-evaluation-frequency&plcmt=in-text)、[Loki](https://grafana.com/oss/loki/?pg=new-in-grafana-6-6-forcing-minimum-alert-evaluation-frequency&plcmt=in-text)、[Graphite](https://grafana.com/oss/graphite/?pg=new-in-grafana-6-6-forcing-minimum-alert-evaluation-frequency&plcmt=in-text)、[Stackdriver](https://grafana.com/grafana/plugins/stackdriver?pg=new-in-grafana-6-6-forcing-minimum-alert-evaluation-frequency&plcmt=in-text) 等组件的改进。

---

## 总结

- **它是一个下限，不是一个默认值**：`alerting.min_interval_seconds` 只在规则频率更低时生效，频率高于下限的规则不受影响。
- **优先级是「全局 > 单条规则」**：配置文件里的值会覆盖 API/UI 中每条规则的 `frequency`，且不区分规则是新建的还是既有的。
- **容易踩的坑**：改这个配置会**追溯性地**改变存量规则的评估节奏，原本靠 30 秒间隔才能及时发现的短时抖动，可能因此被漏掉；上线前要确认关键规则的灵敏度还能接受。
- **它不是限流的替代品**：这只限制了评估的频率，不限制单次评估的查询开销；数据源侧的重查询仍然需要靠查询本身的优化来控制。
- 一句话：Grafana 6.6 把「告警评估能有多密」的决定权从用户手里收回到管理员手里。
