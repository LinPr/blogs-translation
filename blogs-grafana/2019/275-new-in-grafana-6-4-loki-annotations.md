# Grafana 6.4 新特性：Loki 注解

> 原文标题：New in Grafana 6.4: Loki Annotations
> 原文链接：https://grafana.com/blog/new-in-grafana-6-4-loki-annotations/
> 发布日期：2019-10-11

---

## 核心要点

- Grafana 6.4 之前，Loki 的数据完全无法出现在 dashboard 上；6.4 起 Loki 同时成为 Logs 面板的数据源和 annotations 的查询来源。
- 注解查询本质上就是一条 LogQL 查询，命中的每条日志成为图上的一个事件点，因此「日志里的部署、panic、Kubernetes 事件」可以零成本叠加到指标曲线上。
- 已有的日志流可以直接用 LogQL 过滤出事件（如 `|= "panic"` 或 `|~ "\"kind\":\"Deployment\""`），不必新增埋点。
- 没有现成日志流的低频事件，用 Loki 的 push API 发一条 JSON（POST 到 `/api/prom/push`）即可，几行 bash 就能造出事件流。
- 配置路径是 dashboard settings → Annotations → Add Annotation Query，选 Loki 数据源并填入与 LogQL 相同的查询。

## 导读

这篇短文回答的是「日志系统能不能顺手当事件系统用」。Loki 的优势本来是高频日志的易运维与自动标签，但同一套机制也天然适合承载部署、开会、关门这类低频事件，Grafana 6.4 补上的正是最后一块拼图：让 Loki 成为注解查询的数据源。读完之后你能明白注解在 Grafana 里到底是什么、为什么一条 LogQL 就能把日志变成图上的标记，以及怎样用一段十几行的 bash 脚本把任意事件塞进 Loki 并立刻在 dashboard 上看到它。

---

自我们发布日志聚合系统 [Loki](https://grafana.com/oss/loki?pg=new-in-grafana-6-4-loki-annotations&plcmt=in-text) 以来，客户一直在问：能不能不只拿它存日志，也拿它存那些不那么频繁的事件？Loki 的强项确实在于易运维、能给高频日志自动打标签，但它开箱即可用于事件，这一点常被忽略。

不过在 Grafana 里一直缺一样东西：把 Loki 配成 annotations 的查询来源。注解（annotation）是 Grafana 里非常好用的功能，它允许你把任意类型的事件叠加到图表上，从而对系统获得更多洞察。比如，你可以把温室的窗户开合叠加到温度曲线上，把应用发布叠加到 Web 服务的错误率上，或者把家人进出叠加到智能家居的用电量上。

在 [Grafana 6.4](https://grafana.com/docs/guides/whats-new-in-v6-4/?pg=new-in-grafana-6-4-loki-annotations&plcmt=in-text) 之前，Loki 的数据在 dashboard 上根本无处可见。现在你不只可以在 Logs 面板里可视化日志，还可以让 Loki 提供注解：要么把现有日志流里的数据直接叠成注解，要么把 Loki 当成一个承载其他有价值事件的轻量方案。这能帮你更好地理解系统行为。

上手有两条路：如果事件本来就在你的日志流里，那就直接从现有日志中取；否则，你可以把事件作为一条新的日志流手动发进去。

如果要用现有日志，你可以用 [LogQL](https://grafana.com/docs/features/datasources/loki/?pg=new-in-grafana-6-4-loki-annotations&plcmt=in-text#querying-logs) 过滤日志，只留下相关事件。例如只筛出 panic 消息：

```
{app=your-app} |= "panic"
```

或者从 Kubernetes 里取出发布事件：

```
{job="default/eventrouter"} |~ "\"kind\":\"Deployment\""
```

> 💡 **译注**：注解查询之所以能直接复用 LogQL，是因为 Loki 里「事件」并不需要特殊类型——它只是标签集合相同、写入频率很低的一条日志流。Grafana 执行注解查询时拿到的是一批带时间戳的结果，于是每条日志自然就成了时间轴上的一个点。这也解释了为什么下面的脚本只做一件事：往 `/api/prom/push` 塞一条带时间戳的日志。

另一种做法是手动把事件发给 Loki。[Loki 的 API](https://grafana.com/docs/loki/latest/api?pg=new-in-grafana-6-4-loki-annotations&plcmt=in-text) 支持用简单的 POST 加 JSON 负载提交事件，因此很容易与你已有的工具集成。

下面就看看怎样通过手动生成事件，快速把 Loki 用起来做注解：

**1. 如果本地还没有 Loki 实例，先跑一个。** 你可以按[这里](https://grafana.com/docs/loki/latest/installation/local?pg=new-in-grafana-6-4-loki-annotations&plcmt=in-text)的说明安装，也可以直接用现成的 [Docker 镜像](https://hub.docker.com/r/grafana/loki)。

**2. 默认情况下 Loki 用 [Promtail agent](https://grafana.com/docs/loki/latest/clients/promtail/?pg=new-in-grafana-6-4-loki-annotations&plcmt=in-text) 抓取日志并给日志流打标签。** 本演示中我们用一个简单的 bash 脚本，从命令行手动把事件推给 Loki：

- 创建脚本（该脚本假定 Loki 运行在本地 3100 端口）

  ```bash
  $ cat > loki_push.sh << ENDOFFILE
  #!/bin/bash
  NOW=$(date -u +%FT%TZ)
  LINE=$1
  DATA="{\"streams\": [{ \"labels\": \"{application=\\\"my-test-application\\\", type=\\\"events\\\"}\", \"entries\": [{ \"ts\": \"${NOW}\", \"line\": \"${LINE}\" }] }]}"
  echo 'Seding ' ${DATA}
  curl \
    -H "Content-Type: application/json" \
    -XPOST "http://localhost:3100/api/prom/push" \
    --data-raw "$DATA"
  ENDOFFILE

  $ chmod +x loki_push.sh
  ```

- 推送消息到 Loki：

  ```bash
  $ ./loki_push.sh "My message"
  ```

**3. 如果还没配 Loki 数据源，先配上。** 参见[这里](https://grafana.com/docs/features/datasources/loki/?pg=new-in-grafana-6-4-loki-annotations&plcmt=in-text#adding-the-data-source-to-grafana)的说明。

**4. 可以用 [Explore](https://grafana.com/docs/features/explore/?pg=new-in-grafana-6-4-loki-annotations&plcmt=in-text) 加查询 `{application="my-test-application",type="events"}`，确认消息已经进了 Loki。** 查询语言的更多内容见[文档](https://grafana.com/docs/features/datasources/loki/?pg=new-in-grafana-6-4-loki-annotations&plcmt=in-text#querying-logs)。

**5. 创建一个带简单 Graph 面板的 dashboard。** 你可以用 [Test Data 数据源](https://grafana.com/docs/features/datasources/testdata/?pg=new-in-grafana-6-4-loki-annotations&plcmt=in-text)的 random walk。

**6. 打开 dashboard settings。**

**7. 打开 Annotations 标签页。**

**8. 点 Add Annotation Query，填名字，并在数据源选择器里选中你的 Loki 数据源。** 填入 LogQL 查询，过滤出我们在第 2 步推的测试事件：`{application="my-test-application",type="events"}`。

**9. 点 Add，回到 dashboard。** 我们创建的 Graph 面板上就应该能看到第 2 步推送的注解了。

下图是从「事件产生」到「图上出现标记」的完整链路：

![事件先进 Loki 成为一条日志流，Annotation Query 再用同一套 LogQL 把它读出来，每条命中日志在图上一个标记；链路的关键只在中间那一步。](/images/posts/grafana/275-new-in-grafana-6-4-loki-annotations/01-flow.svg)

链路的关键只在中间那一步：注解查询把「日志行」重新解释成「带时间戳的事件」，之后的渲染和普通注解没有区别。

---

希望这能帮你把 Loki 和 annotations 用起来。关于 Loki 以及如何在 Grafana dashboard 里使用注解，可以看各自的文档：

[Annotations](https://grafana.com/docs/reference/annotations/?pg=new-in-grafana-6-4-loki-annotations&plcmt=in-text)

[Loki documentation](https://grafana.com/docs/features/datasources/loki/?pg=new-in-grafana-6-4-loki-annotations&plcmt=in-text)

### 排错

- 确认 Loki 实例在运行并监听 3100 端口。如果不在，第 2 步推送消息或第 3 步配置数据源时都会报错。
- 如果在 dashboard 上看不到任何注解，先确认注解查询写对了，并且像第 4 步那样能在 Explore 里看到那条消息。同时确认 dashboard 的时间范围覆盖到了足够早的时间，能看到这条注解。

## 总结

- Grafana 6.4 把 Loki 提升为「日志数据源 + 注解数据源」，让日志系统兼职事件系统，无需另建一套事件管道。
- 注解查询与日志查询共用 LogQL，所以已有的过滤表达式（`|= "panic"`、`|~ "\"kind\":\"Deployment\""`）可以直接搬过来当注解查询。
- 低频事件建议单独用一组高辨识度标签（示例里的 `application="my-test-application", type="events"`），与业务日志流分开，避免注解查询被海量日志淹没。
- 最容易踩的坑是时间范围：注解写入后不会自动撑开 dashboard 的时间窗口，看不到标记时先查查询语句，再查时间选择器。
- 手动 push 只适合验证链路和偶发事件；持续性的运维事件仍应交给 Promtail 或应用侧的统一采集。
