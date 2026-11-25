# 用 Grafana Pyroscope 的 RubyGem 做 Ruby 持续性能剖析

> 原文标题：Profiling in Ruby with Grafana Pyroscope’s RubyGem
> 原文链接：https://grafana.com/blog/profiling-in-ruby-with-grafana-pyroscopes-rubygem/
> 发布日期：2021-10-05

---

## 核心要点

- Pyroscope 的 RubyGem 把连续剖析（continuous profiling）接到 Ruby 进程里：一个 `Pyroscope.configure` 块配好 `app_name` 与服务端地址，就能持续采集 CPU profile。
- 两种 tag 决定了火焰图能不能切片：`config.tags` 做静态标记（如 `region`），`Pyroscope.tag_wrapper` 做动态标记（如 `vehicle`），后者进出代码块时自动增删。
- 示例里的「打车公司」有 `/bike`、`/car`、`/scooter` 三个端点，分别跑在 `us-east-1`、`us-west-1`、`eu-west-1` 三个区域，共 6 个 tag 组合。
- 定位路径是「先找最大节点、再按 tag 收窄、最后对比时间段」：`order_car()` 是最大的节点，`us-west-1` 是异常区域，`mutex_lock()` 在低 CPU 时段占 23%、高 CPU 时段占 70%。
- 对比（comparison）视图并排看两个时间段的火焰图，Diff 视图直接把两张图叠成一张带颜色的差异图，省去肉眼比对。

## 导读

一份 CPU 火焰图只能告诉你「谁最宽」，却回答不了「为什么是它」——除非你采集的每份 profile 上都带着能切分的标签。这篇 Pyroscope（2023 年被 Grafana Labs 收购）的教程用一个刻意简化的打车应用，演示静态 tag 与动态 tag 各自怎么写、怎么在查询时组合使用。真正的收获不在于 API 怎么调，而在于一条可复用的排障路径：先看最大节点定方向，再用 tag 把范围从「某个函数」收窄到「某个区域的某个函数」，最后用时间段对比确认差异。读完你能照着 `docker-compose` 把示例跑起来，也能把同一套思路套到自己的 Ruby 服务上。

---

*本文最初发表于 [pyroscope.io](http://pyroscope.io)。Grafana Labs 于 2023 年收购了 Pyroscope。*

本文要讲的是如何用 Grafana Pyroscope 的 RubyGem 在 Ruby 里做持续性能剖析。关于这个 RubyGem 的更多信息，可以查阅我们的 [Ruby 文档](/docs/pyroscope/latest/configure-client/language-sdks/ruby/)。

## 背景

这个示例展示的是 Pyroscope 一个简化过的基本用法。我们模拟一家「打车公司」，它的三个端点在 `server.rb` 里：

- `/bike`：调用 `order_bike(search_radius)` 函数下单车
- `/car`：调用 `order_car(search_radius)` 函数下单车
- `/scooter`：调用 `order_scooter(search_radius)` 函数下单滑板车

我们还通过 [docker-compose.yml](https://github.com/grafana/pyroscope/blob/main/examples/ruby/docker-compose.yml) 模拟了三个不同区域的独立服务器：

- us-east-1
- us-west-1
- eu-west-1

Pyroscope 最有用的能力之一，是能按对你而言有意义的方式给数据打标签。在这个例子里数据有两个天然的划分维度，于是我们给它们各打一个 tag：

- `region`：静态地标记运行代码的服务器所在区域
- `vehicle`：动态地标记端点（类似给 Rails 的 controller 打 tag）

## 给静态的 region 打 tag

给 `region` 这种静态的东西打 tag，可以在初始化代码里通过 `config.tags` 变量完成：

```
require "pyroscope"
Pyroscope.configure do |config|
  config.app_name = "ride-sharing-app"
  config.server_address = "http://pyroscope:4040"
  config.tags = {
    "region": ENV["REGION"],                     # Tags the region based of the environment variable
  }
end
```

## 在函数内动态打 tag

像 `vehicle` 这种更偏动态的 tag，可以在工具函数 `find_nearest_vehicle()` 里用一个 `Pyroscope.tag_wrapper` 块来完成：

```
def find_nearest_vehicle(n, vehicle)
  Pyroscope.tag_wrapper({ "vehicle" => vehicle }) do
    ...code to find nearest vehicle
  end
end
```

这个块做的事情是：

1. 添加 tag `{ "vehicle" => "car" }`
2. 执行 `find_nearest_vehicle()` 函数
3. 在块结束之前，由于该代码块已经执行完毕，它会在后台把 `{ "vehicle" => "car" }` 从应用中移除

> 💡 **译注**：为什么一定要在采集端打 tag，而不能在查询端事后补？因为 profile 是**聚合后的采样计数**——一条样本只记「哪个栈、出现几次」，一旦聚合完，原本属于某次 `order_car` 调用的样本就和 `order_scooter` 的混在同一个栈节点里，事后无法再拆开。`tag_wrapper` 的做法是在采样那一刻把当前 tag 集合一并写进样本，等于给每条样本预先留好了切分维度。这也是为什么它必须用「块」而不是「设置后长期生效」：tag 的语义随调用栈变化，块结束时若不撤销，后续无关代码的样本就会被错误地算进 `vehicle=car`。

## 火焰图与性能结果

### 运行示例

运行这个示例，执行以下命令：

```
# Pull latest pyroscope image:
docker pull pyroscope/pyroscope:latest

# Run the example project:
docker-compose up --build

# Reset the database (if needed):
# docker-compose down
```

这个示例会运行上面提到的全部代码，同时向三台服务器及其各自的三个端点发送一些模拟流量。在应用下拉菜单里选择 `ride-sharing-app.cpu`，你应该能看到这样的火焰图：给火焰图 20 到 30 秒刷新，再点击刷新按钮，就能看到底部这三个函数在消耗 CPU，且耗用量**与各自 `search_radius` 参数的大小成正比**。

下图是这条剖析链路的走向，也解释了 tag 为什么能一路带到查询端：

{{< figure src="/images/posts/grafana/759-profiling-in-ruby-with-grafana-pyroscopes-rubygem/01-pipeline.svg"
    caption="应用进程内的 RubyGem 周期性采样调用栈并打上 tag，上报到 Pyroscope server；查询端按 app 与 tag 切片，才画得出指定区域的火焰图。" >}}

## 性能瓶颈在哪？

分析应用 profile 的第一步，是留意**最大的那个节点**，也就是应用开销最集中的地方。这个例子里恰好是 `order_car` 函数。

用 Pyroscope 这个包的好处是，现在我们能进一步查清 `order_car()` 到底*为什么*有问题。同时给 `region` 和 `vehicle` 打 tag，让我们可以验证两个很合理的假设：

- `/car` 端点的代码有问题
- 我们某个区域的服务器有问题

要分析这一点，可以从 **Select Tag** 下拉菜单中选择一个或多个 tag。

## 用 tag 收窄问题范围

既然知道是 `order_car()` 函数出了问题，我们就直接选中这个 tag。接着检查多个 `region` tag 之后，从时间线上就能明显看出 `us-west-1` 这个区域有问题——它在高 CPU 与低 CPU 之间来回摆动。

我们还能看到，在这段时间里 `mutex_lock()` 函数消耗了将近 70% 的 CPU 资源。

## 对比两个时间段

用 Pyroscope 的「对比视图」（comparison view），可以从时间线上选出两个不同的时间范围，对比它们各自的火焰图。左侧时间线上的粉色区段对应左边的火焰图，右侧的蓝色区段对应右边的火焰图。

当我们分别选取一段 CPU 利用率低和一段利用率高的时期，就能清楚看到 `mutex_lock()` 函数的行为明显不同：在 CPU 低的时段它占 **23% 的 CPU**，在 CPU 高的时段占 **70%**。

## 可视化两张火焰图之间的差异

虽然*这个*例子里的差异用对比视图已经足够明显，但有时候两张火焰图的差异用叠加的方式看更清楚。不用改任何参数，直接切到 **Diff view** 标签页，就能看到以颜色区分差异的 diff 火焰图。

## 更多使用场景

我们在几家公司对这项能力做了 beta 测试，以下是一些他们给性能数据打 tag 的方式：

- 给 controller 打 tag
- 给 region 打 tag
- 给来自 redis 或 sidekiq 队列的 job 打 tag
- 给 commit 打 tag
- 给 staging / production 环境打 tag
- 给测试套件的不同部分打 tag

{{< figure src="/images/posts/grafana/759-profiling-in-ruby-with-grafana-pyroscopes-rubygem/02-tag-scope.svg"
    caption="静态 tag 在初始化时写一次、跟着实例活到底；动态 tag 只覆盖一段代码块，进出块自动增删——两者的作用范围决定了它们能回答哪一类问题。" >}}

## 未来路线图

我们非常希望你去试试这个示例，看看能怎么把它适配到自己的 Ruby 应用上。持续性能剖析已经成为监控与调试性能问题越来越流行的工具（可以说是可观测性的第四根支柱）。

我们还会继续改进这个 gem，比如加上与流行工具的集成、内存剖析等能力，也很想听到你希望看到哪些特性。

## 总结

- **先定方向，再收窄范围。** 火焰图上先找最宽的节点（这里是 `order_car`），然后才轮到 tag 出场；一上来就按 tag 排列组合地翻，只是在浪费时间。
- **tag 的维度要事先想好，因为它无法事后补。** 只有采集那一刻写进样本的 tag 才能用于切片；没打的 tag 只能靠重新发版、重新采集来补救。
- **静态 tag 服务「机器是谁」，动态 tag 服务「这段代码在干什么」。** 前者放在 `config.tags`，后者用 `tag_wrapper` 包住代码块；混用会让某类查询退化成全表扫描式的猜测。
- **时间段对比比单张火焰图更有信息量。** 同一个 `mutex_lock()` 在低负载时段占 23%、高负载时段占 70%，这个反差才是锁竞争的指纹，单看任一张图都看不出来。
- **对比视图与 Diff 视图是两种不同的读法。** 前者便于逐层核对栈结构，后者便于一眼扫出哪一层变宽了；差异明显时用前者，差异细碎时用后者。
- 一句话：持续剖析的价值不在「有一张火焰图」，而在于「每一份 profile 都带着可切分的标签」，让排障从猜测变成按维度下钻。
