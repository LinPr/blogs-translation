# 用 GreptimeDB 与 Streamlit 解读你的日常打字习惯

> 原文标题：Decoding your daily typing habits with GreptimeDB and Streamlit
> 原文链接：https://www.cncf.io/blog/2024/04/23/decoding-your-daily-typing-habits-with-greptimedb-and-streamlit/
> 发布日期：2024-04-23
> 原文作者：Tison

---

## 核心要点

- 整套方案只有三个部件：`pynput` 抓键盘事件、GreptimeDB 存事件、Streamlit 出图，代码在 `GreptimeTeam/demo-scene` 仓库的 `keyboard-monitor` 目录。
- 数据库连接通过 `.env` 里的 `DATABASE_URL=mysql://[username]:[password]@[hostname]:4002/[database]` 配置，走 GreptimeDB 的 MySQL 协议端口 **4002**，因此 SQLAlchemy 可以直接把它当普通 SQL 后端用。
- 事件以「按键标识」为核心字段写入 `keyboard_monitor` 表，组合键形如 `Key.cmd+'s'`、`Key.shift+'#'`，组合键会被 `WHERE hits NOT LIKE '%+%'` 过滤掉以便统计单键频率。
- 分钟级统计不需要外部聚合任务，直接用 GreptimeDB 的 `RANGE QUERY`：`COUNT(1) RANGE '1h' ... ALIGN '1h'`。
- 作者自述的意外发现：`Key.cmd + v`（粘贴）出现频率远高于 `Key.cmd + c`（复制），并且在编辑器已普遍自动保存的情况下仍会无意识地敲 `Key.cmd + s`。

## 导读

这是一篇短小的动手教程：把键盘事件写进时序库，再用 Streamlit 画成仪表盘。技术上没有难点——真正的看点是「选型为什么合适」：键盘事件天然是带时间戳、只追加、按时间窗口聚合的数据，正好落进 GreptimeDB 的 `RANGE QUERY`；而 Streamlit 只当 SQL 前端用，不需要为 GreptimeDB 单独写一层集成代码。跟着做完，你会得到一个能观察自己输入行为的本地面板，也会顺手理解「时序库 + 笔记本式 UI」这种组合的边界在哪。

---

如今对大多数人来说，打字几乎是每天都会发生的事。有意思的是，你的打字习惯可能和你以为的相差很远。下面是我自己打字倾向的一张可视化面板。

我一直在用 `Key.space` 确认输入、用 `Key.cmd + Key.tab` 在窗口之间切换，这在意料之中——因为我只有一块显示器。但让我意外的是，我敲 `Key.cmd + v` 的频率远高于 `Key.cmd + c`；而且尽管现在的编辑器大多都能自动保存，我还是会无意识地敲 `Key.cmd + s`。

如果你觉得这有意思，这篇文章会告诉你如何为自己搭一个同样的面板。

## 前置条件

搭建这个面板所需的全部源码都在 `GreptimeTeam/demo-scene` 仓库里。

## 什么是 Streamlit？

在这个 demo 里，我们用 Streamlit 来展示输入频率。

[Streamlit](https://streamlit.io/) 是一个免费开源的框架，用于快速构建并分享漂亮的数据科学 Web 应用。它是一个基于 Python 的库，专门为数据工程师设计。Streamlit 能轻松展示数据、收集建模所需的参数，让用户只用几行代码就能做出外观惊艳的应用。

## 什么是 GreptimeDB？

在这个 demo 里，我们把键盘打字事件存进一个 GreptimeDB 集群。

[**GreptimeDB**](https://github.com/GreptimeTeam/greptimedb) 是一个开源时序数据库，专注于效率、可扩展性与分析能力。GreptimeDB 面向云时代的基础设施而设计，凭借弹性与廉价存储为用户带来价值，提供了**对 InfluxDB 的快速、高性价比替代**，也可作为**Prometheus 的长期存储**。

## 准备环境

现在克隆源码并安装所有依赖：

```
git clone https://github.com/GreptimeTeam/demo-scene.git  
cd demo-scene/keyboard-monitor  
pip3 install -r requirements.txt
```

你会安装 Streamlit、用于连接 GreptimeDB 的 SQLAlchemy，以及用于监控键盘事件的 [pynput](https://pynput.readthedocs.io/en/latest/)。

## 免费获取一个 GreptimeDB 集群

获取 GreptimeDB 集群最快的方式，是在 [GreptimeCloud](https://console.greptime.cloud/) 上开一个 hobby plan 服务（完全免费，不需要信用卡信息）。

按指引创建一个新的 GreptimeDB 服务，然后进入它的「Connect」标签页，找到正在使用的 MySQL 连接串。

进入该服务的「Connect」标签页

创建一个名为 `.env` 的文件，内容如下（把相应字段替换成连接串里的值）：

```
DATABASE_URL=mysql://[username]:[password]@[hostname]:4002/[database]
```

至此所有配置都完成了。进入下一步，开始采集你的打字行为。

## 启动键盘监控

运行 agent 脚本以监听键盘输入：

```
python3 agent.py
```

你应该能看到类似这样的日志：

```
2024-03-07 20:57:53,799 INFO listener_thread Listening...
```

然后照常在任意窗口里打字，你会看到运行 agent 脚本的终端输出类似日志：

```
2024-03-07 20:58:01,510 INFO sender_thread sent: Key.backspace  
2024-03-07 20:58:01,947 INFO sender_thread sent: Key.enter  
2024-03-07 20:58:02,498 INFO sender_thread sent: Key.shift+'#'  
2024-03-07 20:58:02,938 INFO sender_thread sent: Key.space  
2024-03-07 20:58:03,377 INFO sender_thread sent: Key.cmd+Key.right  
2024-03-07 20:58:04,052 INFO sender_thread sent: Key.cmd+'s'  
...
```

下图是这套 demo 的完整数据链路：本机 agent 采集，GreptimeDB 存储，Streamlit 只做查询与绘图。

{{< figure src="/images/posts/cncf/799-decoding-your-daily-typing-habits-with-greptimedb-and-streamlit/01-data-flow.svg"
    caption="打字习惯仪表盘的数据链路：pynput 监听键盘事件，agent.py 通过 MySQL 协议 4002 写入 GreptimeDB 的 keyboard_monitor 表，Streamlit 用 SQLAlchemy 查询并渲染。" >}}

## 查询键盘输入统计

当你看到「sender_thread sent」日志时，说明 GreptimeDB 服务已经在接收打字事件了。你可以在 GreptimeCloud 的 Web Dashboard 上查询输入统计：

Portal → Web Dashboard

点击「+」按钮创建查询

例如，你可以用标准 SQL 找出出现频率最高的按键：

```
SELECT hits, COUNT(*) as times  
FROM keyboard_monitor  
WHERE hits NOT LIKE '%+%'  
GROUP BY hits  
ORDER BY times DESC limit 10;
```

> 💡 **译注**：为什么这里要加 `NOT LIKE '%+%'`？因为组合键在表里被记成 `Key.shift+'#'` 这种单条字符串，如果不过滤，`Key.cmd`、`Key.cmd+Key.right`、`Key.cmd+'s'` 会被当成三个互不相同的「按键」，榜首会被各种组合键占满，看不出哪个物理键最常被按下。过滤之后留下的才是单键，`GROUP BY hits` 才有意义。

要计算每分钟的敲击次数，你可以利用 GreptimeDB 强大的 [RANGE QUERY](https://docs.greptime.com/reference/sql/range)：

```
SELECT
    ts,
    COUNT(1) RANGE '1h' as times
FROM keyboard_monitor ALIGN '1h'
ORDER BY ts DESC
LIMIT 10;
```

## 用 Streamlit 可视化

把 GreptimeDB 与 Streamlit 集成非常容易，因为它可以被当作一个 SQL 后端，不需要额外开发一层集成代码。因此你可以轻松用 Streamlit 可视化你的输入频率。

运行下面的脚本：

```
streamlit run display.py
```

它会在浏览器里打开一个窗口（http://localhost:8501/），展示数据帧：

就这些！

总结一下，在这份指南里我们展示了如何创建一个监控打字习惯的仪表盘。我们邀请你踏上这段探索之旅，自己动手做实验。你可能会发现自己从未留意过的行为洞见。也欢迎用 GreptimeDB 探索其他行为，并在 X（Twitter）或我们的 Discussions 论坛上分享你的发现和 demo。

## **关于 Greptime**

我们帮助那些产生大量时序数据的行业——例如智能网联汽车（CV）、IoT 和可观测性——高效地实时挖掘数据中的隐藏价值。

在任意设备上访问[最新版本 v0.7](https://www.greptime.com/resources)即可上手，充分发挥数据的价值。

- [GreptimeDB](https://github.com/GreptimeTeam/greptimedb)，用 Rust 编写，是一个分布式的开源时序数据库，面向可扩展性、效率与强大的分析能力而设计。
- [GreptimeCloud](https://www.greptime.com/product/cloud) 提供全托管 DBaaS，与可观测性和 IoT 领域集成良好。
- [GreptimeAI](https://www.greptime.com/product/ai) 是为 LLM 应用量身定制的可观测性方案。

如果上面任何内容引起了你的兴趣，别犹豫，在 [GitHub](https://github.com/GreptimeTeam/greptimedb) 上给我们点个 star，或加入 GreptimeDB 社区的 [Slack](https://www.greptime.com/slack)。你也可以去我们的[贡献页](https://github.com/GreptimeTeam/greptimedb/contribute)找一些有意思的 issue 开始上手。

## 总结

- **这是「时序库当事件库用」的最小闭环**：键盘事件带时间戳、只追加、按窗口聚合，三个特征都正好对上时序数据库的模型，所以 `COUNT(1) RANGE '1h' ALIGN '1h'` 一行就能替代自己写定时聚合任务。
- **Streamlit 在这里的角色是 SQL 前端**：它不负责计算，只负责查询和渲染，所以整个 demo 没有「集成层」——这也是作者说集成很容易的真实原因。
- **数据建模的两个细节决定查询好不好写**：组合键被压成一个字符串（所以统计单键要过滤 `%+%`），按键标识放在 `hits` 字段（所以 `GROUP BY hits` 就是按物理键聚合）。字段设计比查询技巧更影响可用性。
- **容易踩的坑**：`.env` 里的端口是 MySQL 协议的 4002 而不是默认的 3306；`agent.py` 需要在本机前台跑才能抓到全局键盘事件，它不是常驻服务。
- **边界**：这类采集抓的是全局键盘事件，用来观察自己没问题；要在团队或生产环境使用，隐私与合规问题会立刻盖过技术问题。
