# 用 metrics2docs 工具从代码注解生成指标文档

> 原文标题：Metrics Documentation with the metrics2docs Tool
> 原文链接：https://grafana.com/blog/metrics-documentation-with-the-metrics2docs-tool/
> 发布日期：2019-11-06
> 原文作者：Dieter Plaetinck

---

## 核心要点

- Metrictank 暴露的指标很多，团队要同时满足三个约束：公开文档说清有哪些指标、代码注释说清每个指标的含义、两者永不过期。
- 解法是自研工具 metrics2docs：解析 Go 代码里紧贴 metrics 声明的注释（行尾注释或块注释），直接生成 `docs/metrics.md`。
- 因为文档是从代码注解生成的，写文档的动作被绑在「声明指标」那一刻，过期问题在流程上被消除。
- 落地靠两个脚本：开发者本地的 `sync-configs.sh` 负责重新生成，QA 的 `docs.sh` 负责校验所有自动生成文档是否为最新。
- 工具只解决「生成」这一半，Grafana 里按指标搜索文档、随查随看的能力当时还没有，只是有了想法。

## 导读

这篇是 Metrictank 作者对一个小工具的说明：指标文档怎么才能不过期。它回答的问题是——当软件暴露几百个指标、又同时面向内部 on-call 与外部自建客户时，文档应该写在哪、由谁维护、怎么防止代码改了文档没改。结论是把文档写进代码、贴着指标声明，再用 `go/parser` + `go/ast` 解析出来生成 Markdown，并在 CI 里做一次「重新生成后 diff 必须为空」的校验。读完你能拿到一个可以直接照抄的文档治理模式：单一事实来源在代码里，文档只是产物。文末也交代了没做完的部分——在 Grafana 里做指标文档检索。

---

[Metrictank](https://github.com/grafana/metrictank) 暴露了大量指标，用来帮助在生产环境运维这套软件。随着 [Metrictank 团队](/oss/metrictank/?pg=metrics-documentation-with-the-metrics2docs-tool&plcmt=in-text)（Grafana Labs 内部 Metrictank 的主要 on-call 团队）不断扩张、新人陆续加入，加之越来越多客户在自己机房部署这套软件，我们在 Metrictank 暴露的指标上需要解决几个问题：

- 公开文档应当说明存在哪些指标、以及每个指标的含义。
- 代码里应当有注释说明每个指标的含义。
- 文档与代码里的指标描述永远不应该过期。

我们最终拿出的方案是做一个工具，名字就叫 [metrics2docs](https://github.com/Dieterbe/metrics2docs)：它从 Golang 代码注解生成指标文档。这个做法把「写文档」这件事推到代码层、与指标声明放在一起（这样最容易保持同步），再以注解为输入生成文档。

它支持行尾注释：

```
          statUpdate = stats.NewCounter32("idx.memory.ops.update") // metric idx.memory.ops.update is the number of updates to the memory idx
```

也支持块注释：

```
    // metric tank.metrics_reordered is the number of points received that are going back in time, but are still
    // within the reorder window. in such a case they will be inserted in the correct order.
    // E.g. if the reorder window is 60 (datapoints) then points may be inserted at random order as long as their
    // timestamp is not older than the 60th datapoint counting from the newest.
    metricsReordered = stats.NewCounter32("tank.metrics_reordered")
```

接着我们有一个[供开发者运行的脚本](https://github.com/grafana/metrictank/blob/f287569103ecd3ef5f5173fa75d5945c1c9f1c58/scripts/dev/sync-configs.sh)，用来保证文档是最新的。

它会根据当前配置文件生成配置文档，同时非常简单地执行一句 `metrics2docs . > docs/metrics.md`，保证指标文档也是最新的。我们还有[另一个脚本](https://github.com/grafana/metrictank/blob/f287569103ecd3ef5f5173fa75d5945c1c9f1c58/scripts/qa/docs.sh)，用来确保所有自动生成的文档都是最新的。（我们用 metrics2docs 生成文档，此外还有自动生成的配置文档、关于所有二进制及其选项的文档等等。）

最终产物落在 [`/docs/metrics.md`](https://github.com/grafana/metrictank/blob/master/docs/metrics.md)。

整条链路的形状很固定：源码是唯一事实来源，工具只负责「读注解 → 排版」，校验步骤负责防止有人忘了重跑。

{{< figure src="/images/posts/grafana/291-metrics-documentation-with-the-metrics2docs-tool/01-flow.svg" caption="指标声明旁的注解是唯一事实来源：metrics2docs 用 go/parser 解析出注释与指标名的对应关系，渲染成 docs/metrics.md；QA 脚本再重新生成一次并比对，diff 不为空即视为文档过期。" >}}

> 💡 **译注**：为什么注解一定要「贴着」指标声明？因为这类文档生成器本质上是在 Go 的 AST 上做匹配：注释只有挂在声明节点（`GenDecl`/`AssignStmt`）上，工具才能把「这段文字」和「这个指标名」无损地绑定起来，中间隔着几行、跨了函数就匹配不上了。更关键的是位置本身带来的约束——声明指标的人在同一行写完注释，是成本最低的时刻；而单独的 wiki 页面既没有机制感知字段改名，也没有 CI 能判定它已经漂移，这就是「文档永远滞后」的根因。用生成物替代手写文档，等于把「一致性」从人的自觉变成了构建步骤。

当然，下一个顺理成章的问题是：我们要怎么在 Grafana 里把这些信息暴露出来？怎么保证用户在需要时能看到每个指标的文档，或者通过搜索文档来找到自己想要的指标？这个话题我们已经有了一些初步的构想，预计不久就会开始动手。

如果你想进一步了解运维 Metrictank 的最佳实践（尤其是哪些指标值得设置告警），[运维指南](https://github.com/grafana/metrictank/blob/master/docs/operations.md)也是一份有用的资料。

最后，我想提一句：Go 提供了 [go/parser](https://godoc.org/go/parser) 和 [go/ast](https://godoc.org/go/ast) 这样的包，这实在太好了——当你要写一个解析 Go 代码、再拿解析结果做点有意思的事情的工具时，它带来的帮助非常大。

## 总结

- 这套方案的关键判断是「文档不该是独立资产」：一旦文档与代码分居两处，就必然出现滞后；把它变成代码注解的渲染结果，一致性就从流程要求变成了工具保证。
- 两个脚本分工明确：开发者侧脚本负责「生成并提交」，QA 脚本负责「重新生成后比对」，后者才是真正的防线——它让「忘记更新文档」在 CI 里表现为失败，而不是几周后被人发现。
- 成本极低：核心命令就是 `metrics2docs . > docs/metrics.md`，注解格式只有 `// metric <name> is ...` 一种约定，新人上手没有额外学习负担。
- 边界要说清：这个工具只生成静态 Markdown，不解决查询与发现。想在 Grafana 里按指标搜文档，得另做（文中明确说当时还只是想法）。
- 同样的模式可以迁移到任何有大量配置项/指标/参数需要文档化的项目：把描述写在声明处，用 AST 或反射抽出来，再在 CI 里校验生成物。

