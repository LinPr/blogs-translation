# Golang 应用的持续剖析

> 原文标题：Continuous Profiling for Golang applications
> 原文链接：https://grafana.com/blog/continuous-profiling-for-golang-applications/
> 发布日期：2022-01-23

---

## 核心要点

- 用一个「网约车」示例演示 Pyroscope 的两种标签：`region` 在 `pyroscope.Start()` 里静态注入（来自 `REGION` 环境变量），`vehicle` 在 `FindNearestVehicle()` 里用 `pyroscope.TagWrapper()` 动态附加、块结束自动摘除。
- 三个 region（us-east-1 / us-west-1 / eu-west-1）各跑一份应用，火焰图底部三个函数（`OrderBike`、`OrderCar`、`OrderScooter`）的 CPU 占比与其 `search_radius` 参数成正比。
- 定位瓶颈的顺序是：先找最大节点（本例是 `OrderCar`），再用标签二分假设——是 `/car` 端点的问题，还是某个 region 的问题。
- 对比视图给出量化结论：`mutexLock()` 在低 CPU 时段占 **33%**、高 CPU 时段占 **71%**，真正的元凶是 `us-west-1` 在高低 CPU 之间来回抖动。
- 标签的通用模式不局限于 region/vehicle：Kubernetes 属性、controller、队列里的 job、commit、staging/prod 环境、测试套件都能当标签。

## 导读

这是一篇带完整可跑示例的实操文：一个网约车应用怎么用 Pyroscope 的 Go SDK 打上「静态 region + 动态 vehicle」两层标签，再看火焰图找出热点函数。真正的干货不在 SDK API，而在后面的分析方法——先看最大节点锁定 `OrderCar`，再用标签把「代码问题」和「环境问题」拆开，最后用两个时间段的对比视图把 `mutexLock()` 从 33% 涨到 71% 的行为差异量化出来。读完你能照搬这套「标签 → 假设 → 对比」的排查路径，也能知道哪些维度值得提前打标签。

---

> *本文最初发布于 [pyroscope.io](http://pyroscope.io)。Grafana Labs 于 2023 年收购了 Pyroscope。*

> 说明：关于 Pyroscope 的 Golang 集成文档，请访问我们的网站查看 [Golang push 模式](https://grafana.com/docs/pyroscope/latest/?pg=continuous-profiling-for-golang-applications&plcmt=in-text) 或 [Golang pull 模式](https://grafana.com/docs/pyroscope/latest/?pg=continuous-profiling-for-golang-applications&plcmt=in-text)。

## 背景

在这个示例中，我们展示 Pyroscope 的一个简化、基础的使用场景。我们模拟一家「网约车」公司，它的 `main.go` 里有三个端点：

- `/bike`：调用 `OrderBike(search_radius)` 函数叫一辆单车
- `/car`：调用 `OrderCar(search_radius)` 函数叫一辆汽车
- `/scooter`：调用 `OrderScooter(search_radius)` 函数叫一辆滑板车

我们还模拟在 3 个不同区域运行 3 台独立的服务器（通过 [docker-compose.yml](https://github.com/pyroscope-io/pyroscope/blob/main/examples/golang-push/rideshare/docker-compose.yml)）：

- us-east-1
- us-west-1
- eu-west-1

Pyroscope 最有用的能力之一，是能按对你而言有意义的方式给数据打标签。在这个例子里，我们有两个自然的划分维度，于是把数据「打标」来表示它们：

- `region`：静态标记运行代码的服务器所在区域
- `vehicle`：动态标记端点

## 标记静态的 region

给静态的东西打标签（比如 region），可以放在 `main()` 函数的初始化代码里：

```go
    pyroscope.Start(pyroscope.Config{
        ApplicationName: "ride-sharing-app",
        ServerAddress:   serverAddress,
        Logger:          pyroscope.StandardLogger,
        Tags:            map[string]string{"region": os.Getenv("REGION")},
    })
```

## 在函数内部动态打标签

给更动态的东西打标签（就像我们对 vehicle 标签所做的），可以在工具函数 `FindNearestVehicle()` 里，用一个 `pyroscope.tag_wrapper()` 代码块完成。

```go
func FindNearestVehicle(search_radius int64, vehicle string) {
    pyroscope.TagWrapper(context.Background(), pyroscope.Labels("vehicle", vehicle), func(ctx context.Context) {

        // 模拟「干活」去找车
        var i int64 = 0
        start_time := time.Now().Unix()
        for (time.Now().Unix() - start_time) < search_radius {
            i++
        }
    })
}
```

这个代码块做的事情是：

1. 添加标签 `pyroscope.Labels("vehicle", vehicle)`
2. 执行 `FindNearestVehicle()` 函数
3. 在代码块结束之前，（在幕后）从应用中移除 `pyroscope.Labels("vehicle", vehicle)`，因为该代码块已完成

> 💡 **译注**：动态标签的本质是「作用域内改写当前 profiling 上下文的标签集」。为什么非这么做不可？因为同一个函数会被不同端点调用，只有在调用栈进入具体业务分支时才知道这次是 car 还是 bike；如果在进程启动时就把两个标签都设上，火焰图会把两条调用路径混在一起，热点就分不开了。

## 示例得到的火焰图 / 性能结果

要运行这个示例，请执行以下命令：

```bash
# 拉取最新的 pyroscope 镜像：
docker pull pyroscope/pyroscope:latest

# 运行示例项目：
docker-compose up --build

# 重置数据库（如果需要）：
# docker-compose down
```

这个示例会运行上面提到的所有代码，同时向 3 台服务器及其各自的 3 个端点发送一些模拟负载。如果你在应用下拉框里选择 `ride-sharing-app.cpu`，应该会看到类似下面这样的火焰图。等 20–30 秒让火焰图更新，然后点击刷新按钮，我们就能看到火焰图底部的三个函数占用的 CPU 资源，与其各自的 `search_radius` 参数大小成正比。

![示例的数据通路：三份带 region 静态标签的 Go 进程把 pprof 采样推给 Pyroscope server，server 转码落盘后由 FlameQL 按 region / vehicle 过滤出火焰图。](/images/posts/grafana/840-continuous-profiling-for-golang-applications/01-push-tags.svg)

## 性能瓶颈在哪？

分析应用输出的剖面时，第一步是留意最大的那个节点——那是应用消耗资源最多的地方。在这个例子里，它恰好是 `OrderCar` 函数。

使用 Pyroscope 包的好处在于：既然我们知道了 `OrderCar()` 有问题，就可以进一步深挖原因。同时给 `region` 和 `vehicle` 打标签，让我们能验证两个很自然的假设：

- `/car` 端点的代码有问题
- 我们的某个 region 有问题

为了分析这一点，我们可以从「Select Tag」下拉框中选择一个或多个标签：

## 用标签缩小问题范围

既然知道问题出在 `OrderCar()` 函数，我们就自动选中该标签。接着检查多个 `region` 标签后发现，从时间线上可以清楚地看到 `us-west-1` 区域存在问题——它在高 CPU 时段和低 CPU 时段之间来回交替。

我们还能看到，`mutexLock()` 函数在这段时间内消耗了近 70% 的 CPU 资源。

## 对比两个时间段

使用 Pyroscope 的「comparison view」，我们可以从时间轴上选择两个不同的时间范围，来对比生成的火焰图。左侧时间轴上的粉色区域对应左侧火焰图，右侧的蓝色区域对应右侧火焰图。

当我们选择一段低 CPU 利用率的时段和一段高 CPU 利用率的时段后，可以明显看到 `mutexLock()` 函数的行为差异显著：在低 CPU 时段它占用 **33% 的 CPU**，而在高 CPU 时段占用 **71% 的 CPU**。

## 更多使用场景

我们一直在与多家公司对这个特性做 beta 测试，其中一些公司给性能数据打标签的方式包括：

- 标记 Kubernetes 属性
- 标记 controller
- 标记 region
- 标记来自队列的 job
- 标记 commit
- 标记 staging / production 环境
- 标记测试套件的不同部分

## 未来路线图

我们非常希望你能试试这个示例，看看能怎样把它适配到自己的 Golang 应用上。这个示例聚焦于 CPU 调试，而 Golang 同样提供了内存剖析能力。持续剖析已经成为监控和调试性能问题越来越流行的工具（可以说它是可观测性的第四支柱）。

我们希望持续改进 Golang 集成，也非常乐意听到你希望看到哪些特性。

---

## 总结

- 标签要分两层设计：进程级不变的东西（region、环境、K8s 属性）放 `pyroscope.Start()`；随请求变化的东西（端点、job、commit）用 `pyroscope.TagWrapper()` 包住作用域。
- `TagWrapper` 的价值不只是「多一个维度」，而是让火焰图的同一份采样能在不同切片下重排——这才使得「先看整体最大节点、再按标签拆」成为可执行的方法论。
- 读火焰图先看最大节点（本例 `OrderCar`），不要一上来就翻代码；热点告诉你「哪里贵」，标签告诉你「什么时候贵」。
- 对比视图是把「感觉变慢了」变成数字的关键：33% → 71% 这种量级差异，比任何截图都更能说服人。
- 本例只覆盖 CPU，但同一套标签机制对 Go 的 heap/mutex 剖面同样适用；持续剖析号称「第四支柱」，前提是标签设计得当，否则数据只是堆在那里。
