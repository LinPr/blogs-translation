# 把图表、查询和上下文放进一份可分享的文档：Grafana Notebooks 登场

> 原文标题：Bring charts, queries, and context into one shareable document: Introducing Grafana Notebooks
> 原文链接：https://grafana.com/blog/bring-charts-queries-and-context-into-one-shareable-document-introducing-grafana-notebooks/
> 发布日期：2026-11-19

---

## 核心要点

- Grafana Notebooks 把 panel、Explore 查询、Assistant 生成的可视化和文字说明拼成一份可重排、自动保存的文档。
- 随 **Grafana 13.3** 发布进入 public preview，Grafana Cloud 与自管理版 Grafana 都可用；Cloud 侧访问权限在接下来几周逐步开放。
- 自管理版需要打开 `dashboard.notebooks` feature toggle，然后从 Notebooks 页面新建。
- 入口很轻：从 dashboard 菜单或 Explore 的 Add 菜单选 Add to notebook，就能把已经找到的面板/查询带进文档。
- 官方明确下一步在做评论与实时协作，目标是把「证据 + 讨论」放在同一处，并让 AI agent 也参与进来。

## 导读

排障时的证据通常是散的：几张截图、几条查询链接、一段自己的推理，靠聊天工具发给同事，对方得自己拼回上下文。Grafana Notebooks 想解决的就是这个断裂——在 Grafana 内部开一份工作文档，把面板、查询、Assistant 产出和解释文字并排放，自动保存，贴个链接就能评审。这篇文章用一个「结账报错率上升」的例子走完整流程，再延伸到发布决策与事后复盘两种用法。文末给了 Cloud 与自管理版的启用路径。

---

一位同事问你，凭什么认为某次部署导致了结账失败。你手上有一张仪表盘里的错误率图表、一条把失败收窄到某个支付服务商的查询，还有一段你和 Grafana Assistant 一起琢磨出来的解释。为了让同事跟上进度，你开始收集截图和查询链接，然后写下它们之间是怎么串起来的。

这份解释本身就是分析的一部分。同事需要看到什么支撑了这个结论、以及你在哪一步仍然只是在假设。当发现同时来自你自己在 Grafana 里的探索和 AI 辅助的工作时，有一个地方能把它们放在一起审视，就变得很关键。

Grafana Notebooks 做的就是这件事：把来自 Assistant 的图表、查询和发现汇聚到一份工作文档里，让同事能顺着你的推理走，并评估下一步。本文用上面这个结账的例子演示它在实践中怎么用，然后看看 Notebooks 如何支撑发布决策与事后复盘（post-incident review）。

## Notebooks 怎么工作：在一份工作文档里把分析做出来

在和用户交流的过程中，我们反复听到同一个需求：想要一个轻量的地方，把某个问题推演清楚，并把结果分享出去。Notebooks 给了这份工作在 Grafana 内部生长的空间——从最初的观察，到一条别人可以评估的建议。

你可以从已经找到的面板开始。在它的 dashboard 菜单里选 **Add to notebook**，或者在 Explore 的 **Add** 菜单里选同一项，然后挑一个新建或已有的 notebook。接着补上你的解释，并随着论证成形重排这些 block。你的编辑会自动保存。

Assistant 也能为你的工作文档做贡献。在 Assistant 会话里生成的可视化，可以直接加进 notebook——不管你用的是 side pane 还是 Workspace。进入 notebook 之后，打开 Assistant side pane，就能要求修改某个可视化，或者让它帮忙打磨这份文档。随着分析推进，你也可以直接编辑内容。

{{< figure src="/images/posts/grafana/2056-bring-charts-queries-and-context-into-one-shareable-document-introducing-grafana-notebooks/01-notebook-vs-screenshots.svg"
    caption="Notebook 与传统「截图 + 链接」的差别：证据和推理落在同一份可重排的文档里，读者能顺着结论回看到原始查询。" >}}

## 把一个问题推演清楚，并分享你的结论

让我们回到结账那个例子。你的 notebook 从错误率面板和一句问题开始：最近这次 payment-service 部署能否解释这波上涨？

在面板旁边，你引入一条 Explore 查询，把错误收窄到发往某一个支付服务商的请求上。你可以在 notebook 里细化这条查询，而不改动源 dashboard；也可以给错误率面板设一个绝对的起止时间，让读者专注于部署前后那段时间。

你让 Assistant 把部署前后的支付服务商超时情况画成图，然后把这个可视化直接从会话里加进 notebook。在 notebook 内，你打开 Assistant side pane 问：「Break this chart down by payment provider.」在这个例子里，拆分结果显示你之前在 Explore 里定位到的那个服务商确实上涨了。你补上一条来自部署记录的细节：这次发布改动了该服务商的 timeout 设置。你解释为什么这个关联值得测试。

分享之前，你把怀疑的原因和建议的测试放到靠前位置，把支撑用的图表和解释放在下面。读者能先看到你在建议什么，再顺着证据往下看。下一步是用旧的和当前的 timeout 设置各复现一次这个行为。

你把 notebook 链接分享给 payment-service 团队。有权限的同事可以读这份分析、在规划测试时检视这些查询。他们的下一步动作发生在该服务的测试环境里，而你整理出来的这些工作，成了他们的输入。

## 支撑发布决策、事后复盘，以及更多场景

同样的方法也适用于排障之外的问题。比如在一次旨在提升性能的部署之后，你可以把延迟和资源占用的图表放在一起，解释你观察到的差异，并把任何取舍记录下来。把 notebook 分享给服务负责人，帮他们判断是扩大发布范围还是再做一次改动。

对于事后复盘（post-incident review），notebook 可以把相关查询和一份「发生了什么」的叙述放在一起。把你的解释摆在证据旁边，读者就能在讨论后续工作之前先理解结论。比如一个关于反复超时的发现，可能支撑「改变重试行为」或「补一个压测」的提议。

## 从一个你团队真正需要回答的问题开始

你的第一个 notebook，就从一件你已经在 Grafana 里推进的事情开始。把你找到的证据加进去，解释你认为它意味着什么，并把下一个问题或建议讲清楚。把它分享给你需要其专业判断的人。

我们也在探索 Notebooks 里更丰富的协作方式，包括评论和实时编辑。我们的目标是给人和 agent 更多一起推进工作的方式，让证据和讨论待在同一个地方。

Notebooks 在 Grafana Cloud 和自管理版 Grafana 中都处于 public preview，自 [Grafana 13.3 发布](https://grafana.com/blog/grafana-13-3-release-all-the-latest-features/?pg=bring-charts-queries-and-context-into-one-shareable-document-introducing-grafana-notebooks&plcmt=in-text)起生效。Grafana Cloud 的访问权限会在接下来几周逐步放开。

对自管理版 Grafana，按 [Notebooks 指南](https://grafana.com/docs/grafana/latest/visualizations/notebooks/?pg=bring-charts-queries-and-context-into-one-shareable-document-introducing-grafana-notebooks&plcmt=in-text)启用 `dashboard.notebooks` feature toggle。一旦可用，就从 Notebooks 页面新建一份 notebook。你也可以从一段 Assistant 会话里的发现开始。

关于安装配置的更多细节，以及从 dashboard、Explore 和 Assistant 添加内容的示例，请读 [Notebooks 指南](https://grafana.com/docs/grafana/latest/visualizations/notebooks/?pg=bring-charts-queries-and-context-into-one-shareable-document-introducing-grafana-notebooks&plcmt=in-text)。

> 💡 **译注**：为什么 Grafana 要特地做「文档」，而不是把结论直接写进 dashboard annotation 或工单？因为排障产物的读者不是当时那个人。dashboard 回答「现在怎么样」，工单回答「谁在什么时候做什么」，而这次要传的是**推理链**：哪张图、哪条查询、哪一步还只是假设、建议下一步测什么。截图 + 链接的组合恰恰把这条链打断了——读者拿到的是一堆并列的证据，没有先后和理由，也没法点开查询复核。Notebook 把「证据」和「解释」按 block 并排组织、可重排，本质上是给可观测性数据补了一层**叙述结构**。另一个值得注意的细节是 Assistant 在其中的位置：它不只是生成内容的工具，还能读到 notebook 现有的 block 并按上下文继续改，这也解释了为什么官方下一步要做评论和实时编辑——一旦 AI agent 与人共处同一份文档，协作原语的缺失就变成瓶颈。

---

## 总结

- **定位是「工作文档」，不是新仪表盘**：它承载的是推理过程与结论，图表和查询只是被引用的证据。
- **入口成本很低**：dashboard 菜单、Explore 的 Add 菜单、Assistant 会话三处都能一键把已有内容送进 notebook，不必重做。
- **编辑器行为关键**：block 可重排、自动保存、面板可设绝对时间窗、查询可在 notebook 内细化而不影响源 dashboard——这几点决定了它能否当「笔记本」用。
- **三种现实用法**：排障时同步结论、发布后评估是否扩大范围、事后复盘把查询与叙述并排。
- **状态要记清**：public preview，随 Grafana 13.3 落地；Cloud 侧权限分批放开，自管理版要手动开 `dashboard.notebooks`。
- 官方路线图指向评论与实时编辑，说明它现在仍是单人写作 + 分享评审的阶段，别指望替代成熟的协作文档。
