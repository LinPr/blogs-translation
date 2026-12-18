# 用 Python 写的 demo foobar 上手分布式追踪与 Grafana Tempo

> 原文标题：Get started with distributed tracing and Grafana Tempo using foobar, a demo written in Python
> 原文链接：https://grafana.com/blog/get-started-with-distributed-tracing-and-grafana-tempo-using-foobar-a-demo-written-in-python/
> 发布日期：2021-05-05
> 原文作者：Daniel，k6.io 站点可靠性工程师，关注可观测性、分布式系统与开源，业余时间参与维护 Grafana Tempo

---

## 核心要点

- foobar 是一个只有 foo、bar 两个 Python 微服务的 demo，把「插桩 → Collector → Tempo → Grafana 查询」整条链路打包好，`docker-compose up` 即可跑通。
- 两个服务都用 OpenTelemetry 插桩、用 OTLP gRPC Exporter 上报到同一个 OpenTelemetry Collector，Collector 再转发给 Tempo。
- 2021 年 5 月时 Tempo 只支持按 `trace_id` 查 trace，没有按服务名或标签检索的能力，所以工作流是「先从服务日志里 grep 出 trace_id，再贴进 Grafana」。
- 用 k6 跑 5 VU、20 秒的 smoke test 会暴露问题：部分请求返回 500，而 curl 单发一次永远是 200。
- 根因是 bar 服务里一行 `random() < 0.05` 的代码——5% 概率主动返回 500，是 demo 故意埋的故障。
- 排查路径完全靠 trace：k6 报告失败 → 日志里按 `status!=200` 过滤拿到 trace_id → 在 Grafana 里看 span，定位到 foo 调 bar 那一段返回 500。

## 导读

这篇是「分布式追踪怎么落地」的动手教程，回答的是「链路搭起来之后，它到底能帮我做什么」。结论是追踪的价值不在漂亮的火焰图，而在把散落在日志、指标里的失败串成一条可点击的证据链：k6 告诉你「有 500」，日志告诉你「哪个 trace_id」，trace 告诉你「是 foo 调 bar 这一步挂了」。读完你能拿到一套可以直接跑起来的本地环境、一个获取 trace_id 的土办法，以及一次完整的「从指标异常到代码行」的排障演示。

---

分布式追踪是一种跟踪请求在应用中流转路径的方法，在微服务架构里尤其有用。但真正上手并不容易：你得给服务插桩、把追踪数据采集进来、找地方存下所有 trace、选一种 trace 查找方式，然后祈祷这些环节能一起正常工作。除此之外，你还得向团队其他人解释这套新东西怎么用、怎么用得有效。

所以我做了 [foobar](https://github.com/dgzlopes/foobar-demo)——一个用 Python 写的小型微服务应用，把上手分布式追踪需要的东西全放了进去。

这篇博客里，我们会拿 foobar 做实验，并排查一些（完全）意料之外的问题。

## 准备工作

foobar demo 由两个**极其**复杂的服务组成：foo 和 bar。

两个服务都用 Python 编写，都用 OpenTelemetry 插桩，并使用 OTLP gRPC Exporter 把 trace 送到一个 OpenTelemetry Collector。这个 Collector 再把 trace 导出到 Grafana Tempo，之后我们就能在 Grafana 里通过 Tempo data source 查询追踪数据。

下图示意这条链路：

![foobar 的追踪链路：foo 与 bar 各自用 OTel SDK 插桩并通过 OTLP gRPC 上报，同一个 Collector 批量转发给 Tempo，最后由 Grafana 的 Tempo data source 按 trace_id 取回整条 trace。](/images/posts/grafana/653-get-started-with-distributed-tracing-and-grafana-tempo-using-foobar-a-demo-written-in-python/01-trace-path.svg)

> 💡 **译注**：这里用 Collector 做中转而不是让服务直连 Tempo，是有原因的。SDK 里的 exporter 只能做很有限的缓冲和重试，进程一退出，队列里没发出去的 span 就丢了；Collector 是个独立进程，能做 batching、重试、限流，还能按 pipeline 把同一批数据同时发给多个后端。代价是多了一跳和一份运维成本，但在本地 demo 里它恰好是「生产上应该长什么样」的最小示意。

## 本地运行

想跟着做的话，请确认你装了 Docker 和 Docker Compose。

先克隆仓库：

`➜ git clone https://github.com/dgzlopes/foobar-demo; cd foobar-demo`

然后用这条命令把整套环境跑起来：

```
➜ docker-compose up --build -d
# (this is going to take some minutes)
```

就这样！我们需要的东西都齐了。现在得确认 foobar 起来并且工作正常。有两种办法：

1. 用 Curl：执行 `curl http://localhost:5000/foo`
2. 用浏览器：打开 `http://localhost:5000/foo`

两种方式拿到的响应应该一样：`foobar`。哈！

## 找几条 trace 出来

这毕竟是一篇追踪教程，对吧？那我们来找几条 trace。

此时在 Tempo 上查 trace 的唯一办法，就是知道 `trace_id`——每条 trace 都有的唯一 ID。我们用 Docker Compose CLI 查 foo 服务的日志，再用 grep 把 `trace_id` 捞出来：

```
➜ docker-compose logs foo | grep trace_id
foo_1             | time="2021-04-18 09:08:26,543" service=foo level=INFO addr="172.19.0.1" method=GET scheme=http path="/foo?" status=200 trace_id=5ac85e3e517f7ff62ac5aaaacccfabe8
foo_1             | time="2021-04-18 09:08:26,545" service=foo level=INFO addr="172.19.0.1" method=GET scheme=http path="/foo?" status=200 trace_id=9e38679e1782a593eb60c3375496467b
foo_1             | time="2021-04-18 09:08:26,545" service=foo level=INFO addr="172.19.0.1" method=GET scheme=http path="/foo?" status=200 trace_id=61b93a71bf42369c988930847ba12381
```

随便挑一个，打开 Grafana（<http://localhost:3000>）→ Explore → 选择 Tempo，把 `trace_id` 粘进去，点 Run Query。你应该就能看到完整的 trace 展开在屏幕上！

> 💡 **译注**：为什么 Tempo 一开始只能按 ID 查？因为它把 trace 当成不可变的对象块存进对象存储，索引里只保留「trace_id → 块位置」这一层映射，代价极低、写入吞吐极高，但反查（按服务名、按耗时、按标签找 trace）需要另一套索引，成本高得多。这个限制直到后续版本加入 TraceQL / 按标签检索才真正缓解。所以本阶段「trace_id 从哪来」是被迫要解决的问题，作者的答案是从应用日志里带出来——这也是后来 exemplar 想彻底消灭的那一步。

## 再走一步

我们用 Curl（和/或浏览器）确认了 foobar 能工作，但这还不够。我们应该跑一次 smoke test。

### Smoke testing

smoke test 是一种常规负载测试，只是把负载配到最小，用来确认系统在低压力下不会抛错。

跑 smoke test 我们用 [k6](https://github.com/k6io/k6)——一个开源压测工具，可以用 JavaScript 把测试写成代码。我们的测试长这样：

```
import http from "k6/http";
import { check, sleep } from "k6";

export let options = {
	vus: 5,
	duration: "20s",
};

export default function () {
	let res = http.get("http://foo:5000/foo");
	check(res, {
		"is status 200": (r) => r.status === 200,
		"returns foobar": (r) => r.body == "foobar",
	});
	sleep(1);
}
```

这个测试会用 5 个虚拟用户跑 20 秒，向 foo 的端点发 HTTP GET 请求。同时它会检查响应状态码是否为 200、body 是否为 `foobar`。

跑测试用 k6 的 Docker 镜像：

`docker run -i --network=foobar-demo_default grafana/k6 run --quiet - <example.js`

测试结束后，k6 会给出这次运行的汇总，然后我们看到了……意料之外的东西。有一些 check 失败了！糟糕。

> 💡 **译注**：注意 k6 是跑在独立容器里的，`--network=foobar-demo_default` 让它进到 docker-compose 创建的那个网络，所以脚本里可以直接写 `http://foo:5000/foo` 用服务名寻址，而不是 `localhost`。另外 `check()` 失败并不会让 k6 中止——它只是累加失败计数，所以「跑完了」和「跑对了」是两件事，必须看汇总里的 check 通过率。

### 排查

先别慌，我们来弄清楚发生了什么。

我们知道状态码有时候不是 200，对吧？那就去看 foo 服务的日志，用 grep 把那些异常请求（`status!=200`）捞出来：

```
➜  docker-compose logs foo | grep trace_id | grep -v status=200
foo_1             | time="2021-04-18 10:28:11,142" service=foo level=INFO addr="172.19.0.7" method=GET scheme=http path="/foo?" status=500 trace_id=b9e61bb959353927062acf99ed0b2de2
foo_1             | time="2021-04-18 10:28:16,233" service=foo level=INFO addr="172.19.0.7" method=GET scheme=http path="/foo?" status=500 trace_id=ae6ed04f4aa4244065fb04955fdcc9af
```

拿到这些有问题请求的日志行之后，从中挑一个 `trace_id`，像前面演示的那样在 Grafana 里打开这条 trace。

可以看到里面有些感叹号。不妙！再往 span 里挖，能看到 foo 向 bar 发起的那个请求返回了 500 状态码。

所以基本可以断定问题出在 bar 服务以及它的实现上。确实如此！这段代码是 bar 服务的一部分：

```
@app.route("/bar")
def bar():
   random_value = random()  # random number in range [0.0,1.0)
   if random_value < 0.05:
       return "Edge case!", 500
   return "bar"
```

看来这个服务被写成会随机失败……真是个设计决策。

我们大概应该把它删掉。:)

> 💡 **译注**：这次排障之所以能收敛，关键在于同一条 trace 上「两个服务的 span 是被父子关系串起来的」——foo 的 span 里记录了它调用 bar 的子 span 以及那个子 span 的状态码。如果只靠日志，你得先在 foo 的日志里看到 500，再去 bar 的日志里按时间戳碰运气对齐；而 trace 把「因果」显式编码进了数据结构，一次点击就把跨进程的调用链摆在你面前。5% 这个概率也解释了为什么单发 curl 永远是好的、只有并发压测才会撞上。

## 收尾

这篇博客里我们玩了一会儿 foobar，借助分布式追踪和 k6 发现了一些奇怪的行为。如果你想更深入学分布式追踪，可以看之前那篇 "[A beginner's guide to distributed tracing](https://grafana.com/blog/2021/01/25/a-beginners-guide-to-distributed-tracing-and-how-it-can-increase-an-applications-performance/)"。

如果对 k6 有兴趣，可以看[文档](https://k6.io/docs/)和 [Github 仓库](https://github.com/k6io/k6)。

如果你觉得 Tempo 挺酷，可以点播观看 ["Getting started with tracing and Grafana Tempo" 网络研讨会](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo/)。你可以在 [Grafana Cloud](https://grafana.com/products/cloud/) 上免费获得 Tempo 的 open-beta 访问权限。我们有免费和付费的 Grafana Cloud 套餐，适配各种使用场景——[现在就免费注册](https://grafana.com/auth/sign-up/create-user)。

---

## 总结

- **这套 demo 的版本坐标是 2021 年 5 月**：Tempo 当时只能按 `trace_id` 查，取 ID 要靠日志 grep。今天用 Tempo 的话，按服务名/耗时/标签检索和 TraceQL 已经内置，教程里那一步手动 grep 可以省掉。
- **Collector 不是可选项而是标准姿势**：SDK 直连后端在 demo 里能跑，但 batching、重试、多后端分发这些能力都在 Collector 侧，生产环境少了它，进程退出就会丢 span。
- **smoke test 要当成功能测试用**：5 VU / 20 秒的最小负载就能把「5% 概率失败」这种平时手动点不出来的问题抖出来，前提是你看 check 通过率而不是只看脚本跑完。
- **trace 的核心价值是因果链**：它把 foo 和 bar 两个进程的调用关系编码成父子 span，排障从「对时间戳猜」变成「顺着链路走」。
- **demo 里的故障是精心埋的**：`random() < 0.05` 那行是故意留的坑，把 fail rate 调成 1.0 再跑一遍，就能完整复现从 k6 报告到代码行的整条排查路径。
