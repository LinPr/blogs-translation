# 用 Pyroscope 的 pip 包做 Python 性能剖析

> 原文标题：Profiling in Python with Pyroscope’s Pip Package
> 原文链接：https://grafana.com/blog/profiling-in-python-with-pyroscopes-pip-package/
> 发布日期：2021-10-15

---

## 核心要点

- Pyroscope 的 Python SDK 用两行 `pyroscope.configure()` 完成接入，只需 `app_name`、`server_address` 和静态 `tags` 三个参数。
- 动态标签靠 `with pyroscope.tag_wrapper({...})` 上下文管理器：进入时加标签，退出时自动摘除，不用手工清理。
- 示例应用把「区域」做成静态标签（`region`）、把「车型」做成动态标签（`vehicle`），于是同一份火焰图可以按两个维度切片。
- 火焰图上三个下单函数占用的 CPU 与各自 `search_radius` 参数成正比，先看最大节点就能锁定 `order_car`。
- 用标签把范围收窄到 `us-west-1` 后，发现 `mutex_lock()` 在低负载时段占 51% CPU、高负载时段占 78%，锁竞争是根因。
- 「对比视图」和「diff 火焰图」是定位性能回归的关键手段：选两段时间区间直接看函数占比差异，比盯单张图更快。

## 导读

这是一篇带完整可运行示例的实操文：一个模拟网约车公司（`/bike`、`/car`、`/scooter` 三个 endpoint）跑在三个区域，用 Pyroscope 的 Python pip 包采集 CPU profile。文章的落脚点不在「怎么装」，而在「装好之后怎么用标签切数据」——先按 `vehicle` 找到最耗 CPU 的函数，再按 `region` 缩小到有问题的区域，最后用对比视图和 diff 视图确认锁竞争。读完你能照着 `docker-compose` 跑起来，也能理解持续剖析里「标签设计」为什么比采集本身更重要。

---

> *本文最初发表在 [pyroscope.io](http://pyroscope.io)。Grafana Labs 于 2023 年收购了 Pyroscope。*

## Pyroscope 的网约车示例

说明：Pyroscope pip 包的文档见我们的 [Python 文档](/docs/pyroscope/latest/?pg=profiling-in-python-with-pyroscopes-pip-package&plcmt=in-text)。

## 背景

在这个示例里，我们展示 Pyroscope 一个简化的基本用例。我们模拟一家「网约车」公司，`server.py` 里有三个 endpoint：

- `/bike`：调用 `order_bike(search_radius)` 函数叫一辆自行车
- `/car`：调用 `order_car(search_radius)` 函数叫一辆汽车
- `/scooter`：调用 `order_scooter(search_radius)` 函数叫一辆滑板车

我们还模拟了在 3 个不同区域跑 3 个独立的 server（见 [docker-compose.yml](https://github.com/grafana/pyroscope/blob/2959c0ddca93a2b0f47ec5113d37e6a24b607517/examples/language-sdk-instrumentation/python/simple/docker-compose.yml#L4)）：

- us-east-1
- us-west-1
- eu-west-1

Pyroscope 最有用的能力之一，是能按对你有意义的方式给数据打标签。在这个例子里，数据有两个天然的分组维度，于是我们「打标签」来表示它们：

- `region`：静态标记运行代码的 server 所在区域
- `vehicle`：动态标记 endpoint（类似有人给 Rails 的 controller 打标签的做法）

这两个标签一路被带进服务端，之后所有查询与聚合都靠它们切片：

{{< figure src="/images/posts/grafana/768-profiling-in-python-with-pyroscopes-pip-package/01-data-flow.svg"
    caption="Pyroscope 的数据流：SDK 采样时挂上 app_name 与 tag，服务端据此建索引，火焰图、标签过滤、对比视图都是在这份带标签的数据上做聚合。" >}}

## 给静态的 region 打标签

给静态的东西打标签，比如 `region`，可以在初始化代码里用 `config.tags` 变量完成：

```
import pyroscope
pyroscope.configure(
    app_name       = "ride-sharing-app",
    server_address = "http://pyroscope:4040",
    tags           = {
        "region":   f'{os.getenv("REGION")}', # Tags the region based off the environment variable
    }
)
```

## 在函数内部动态打标签

给更动态的东西打标签——比如我们对 `vehicle` 标签的做法——可以在工具函数 `find_nearest_vehicle()` 里用一个 `with pyroscope.tag_wrapper()` 代码块完成。

```
def find_nearest_vehicle(n, vehicle):
    with pyroscope.tag_wrapper({ "vehicle": vehicle}):
        i = 0
        start_time = time.time()
        while time.time() - start_time < n:
            i += 1
```

这个代码块做的事是：

1. 添加标签 `{ "vehicle" => "car" }`
2. 执行 `find_nearest_vehicle()` 函数
3. 代码块结束前，（在背后）把 `{ "vehicle" => "car" }` 从应用上移除，因为该代码块已执行完毕

> 💡 **译注**：用上下文管理器而不是手工 `add_tag` / `remove_tag`，原因在并发。这个 SDK 是把标签挂在当前执行上下文上的，手写增删一旦函数中途抛异常或提前 return，标签就会残留，之后所有采样都会被错误归因，「vehicle=car 的火焰图」里混进别的车型数据。`with` 保证了进入/退出成对出现，异常路径也能清理干净——这是标签型剖析工具正确性的前提。

## 示例产出的火焰图 / 性能结果

### 运行示例

跑这个示例，执行下面的命令：

```
# Pull latest pyroscope image:
docker pull pyroscope/pyroscope:latest

# Run the example project:
docker-compose up --build

# Reset the database (if needed):
# docker-compose down
```

这个示例会运行上面提到的所有代码，并给 3 个 server 及其各自的 3 个 endpoint 打一些模拟负载。如果你在下拉菜单里选择应用 `ride-sharing-app.cpu`，应该能看到一张像原文截图那样的火焰图。给火焰图 20 到 30 秒更新、然后点刷新按钮，我们就能看到三个函数在火焰图底部消耗的 CPU **与它们各自 `search_radius` 参数的大小成正比**。

### 性能瓶颈在哪？

分析应用输出的 profile 时，第一步是注意最大的那个节点——那是应用消耗资源最多的地方。在这个例子里，恰好是 `order_car` 函数。

用 Pyroscope 包的好处是，现在我们可以进一步查清 `order_car()` 函数*为什么*有问题。同时打上 `region` 和 `vehicle` 两个标签，让我们可以验证两个很有价值的假设：

- `/car` endpoint 的代码有问题
- 我们某个区域有问题

要分析这个，我们可以从「Select Tag」下拉框里选一个或多个标签：

## 用标签收窄问题范围

既然知道 `order_car()` 函数有问题，我们就自动选中那个标签。接着在检查多个 `region` 标签之后，从时间轴上可以清楚地看到 `us-west-1` 区域有问题——它在高 CPU 时间和低 CPU 时间之间来回跳。

我们还能看到，在这段时间里 `mutex_lock()` 函数消耗了近 70% 的 CPU 资源。

## 对比两个时间段

用 Pyroscope 的「对比视图」（comparison view），我们可以从时间轴上选两个不同的时间区间，对比各自产出的火焰图。左侧时间轴上的粉色区间对应左边的火焰图，右侧的蓝色区间对应右边的火焰图。

当我们选一段低 CPU 利用率的时段和一段高 CPU 利用率的时段，可以清楚看到 `mutex_lock()` 函数的行为明显不同：低 CPU 时段它占 **51% CPU**，高 CPU 时段占 **78% CPU**。

{{< figure src="/images/posts/grafana/768-profiling-in-python-with-pyroscopes-pip-package/02-compare.svg"
    caption="对比视图：同一份代码、同一组 tag，只改时间区间，mutex_lock 的 CPU 占比从 51% 涨到 78%，说明锁竞争随负载放大。" >}}

## 把两张火焰图的差异可视化

在这个例子里差异已经足够明显，直接在对比视图里就能看出来；但有时候两张火焰图之间的 diff 用叠加的方式展示会更清楚。不用改任何参数，只要选中 diff 视图标签页，就能看到用颜色编码表示的 diff 火焰图。

## 更多用例

我们一直在和多家公司做这个功能的 beta 测试，看到的一些性能数据打标签方式包括：

- 给 controller 打标签
- 给区域打标签
- 给来自 Redis / Sidekiq / RabbitMQ 队列的 job 打标签
- 给 commit 打标签
- 给 staging / production 环境打标签
- 给测试套件的不同部分打标签

## 未来路线图

我们很希望你来试试这个示例，看看能怎么把它适配到你的 Python 应用上。持续剖析（continuous profiling）已经成为监控和调试性能问题越来越流行的工具（可以说它是可观测性的第四支柱）。

我们很想继续改进这个 pip 包，比如加上与常用工具的集成、内存剖析等等，也很想听听*你希望*看到哪些特性。

---

## 总结

- **接入成本极低，收益在标签设计**：`configure()` 两行就能上报，但真正决定这套剖析有没有用的是「标签维度选得对不对」——静态维度（区域、环境、commit）和动态维度（endpoint、队列、job）要分清。
- **排查顺序是「先大后小」**：先在火焰图上找最大的节点定位函数（`order_car`），再用标签把范围缩到具体区域（`us-west-1`），最后拆到具体函数行为（`mutex_lock`）。
- **占比变化比绝对值更有信息量**：`mutex_lock` 在两个时段的 51% → 78% 说明问题随负载恶化，这是典型的锁竞争特征，单看一张图看不出来。
- **对比视图和 diff 视图要配合用**：差异明显时看并排对比，差异细微时切到 diff 叠加视图，颜色编码能直接指出哪个调用栈变粗了。
- **持续剖析的定位是「第四支柱」**：它回答的是「CPU 花在哪个函数上」，和 metrics / logs / traces 回答的问题不重叠，不能互相替代。
