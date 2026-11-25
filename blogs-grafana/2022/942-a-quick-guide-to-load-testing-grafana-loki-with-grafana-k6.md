# 用 Grafana k6 对 Grafana Loki 做负载测试的快速指南

> 原文标题：A quick guide to load testing Grafana Loki with Grafana k6
> 原文链接：https://grafana.com/blog/a-quick-guide-to-load-testing-grafana-loki-with-grafana-k6/
> 发布日期：2022-06-09

---

## 核心要点

- `xk6-loki` 扩展让 k6 变身 Loki 客户端：JS 脚本只负责编排，日志行的生成与网络请求由编译后的 Go 代码执行，兼顾性能与脚本灵活度。
- `client.push()` 每次推送 5 条 stream，未压缩日志总量在 800KB 到 1MB 之间；要控制规模就用 `pushParameterized(streams, minSize, maxSize)`。
- 日志内容由 `flog` 库生成，支持 `apache_common`、`syslog rfc5424`、`json` 等格式，格式由 stream 的 `format` 标签决定。
- stream 的基数不是加法而是乘法：单机 10 个 VU、`namespace=2`、`app=5` 时，唯一 stream 可达 10 × 3 × 6 × 2 × 5 = 1800 条。
- 查询侧提供 `instantQuery`、`rangeQuery`、`labelsQuery`、`labelValuesQuery`、`seriesQuery` 五个方法，与 Loki 的查询 API 端点一一对应。
- 多租户模式下 `X-Scope-OrgID` 的取值决定数据可见范围：不给用户名时每个 VU 用独立租户，写入与查询都只覆盖约 1/n 的数据。

## 导读

Loki 装机之后，几乎所有团队都会问同样两个问题：能吞多少日志、查得有多快。本文给出的是「不靠生产流量、靠压测回答」的路径：用 k6 加 `xk6-loki` 扩展，把写入路径和查询路径分开压。文章从最简的 `test.js` 讲到标签基数如何放大流数量，再到单租户与多租户下的数据可见性差异，最后说明哪些自定义指标能用来判断压测结果。

---

作为 Grafana Labs 的一名软件工程师，我发现每当有人开始搭建一套新的 [Loki](/oss/loki/?pg=blog&plcmt=body-txt) 时，通常会出现两个问题：「我的集群能吞下多少日志？」紧接着是「这些日志查起来有多快？」

有两个办法可以找到答案。

你可以改造现有的应用基础设施去推日志、然后看会发生什么——或者用更聪明的方式：[Grafana k6](https://k6.io/) 对系统做负载测试。

Grafana k6 是一个现代化的负载测试工具，它干净、易上手的脚本 API 既能在本地运行，也能在云端运行。幸运的是，还有一个 k6 扩展可以直接向 Loki 推日志、也从 Loki 查日志：它充当 Loki 客户端，模拟真实世界的负载，用来检验你这套 Loki 的可扩展性、可靠性和性能。

在本文中，我会解释具体怎么做，展示写入路径与查询路径测试的基本概念，以及一些关于如何用配置项来调优测试的进一步见解。讲解时我假设你已经对如何使用 k6 有基本了解（如果你是新手，去看[文档](https://k6.io/docs/)，写得很好！）。另外，我不会讲如何构建和安装 k6 的 Loki 扩展，但它没有你想象的那么难，安装说明在[这里](/docs/loki/latest/clients/k6/?pg=blog&plcmt=body-txt)。

{{< figure src="/images/posts/grafana/942-a-quick-guide-to-load-testing-grafana-loki-with-grafana-k6/01-loadtest-flow.svg"
    caption="压测调用链：k6 用 JS 脚本编排每个 VU，实际的日志生成与 push/query 请求由 Go 编译的 xk6-loki 执行，结果汇总成 loki_* 自定义指标输出。" >}}

扩展构建好之后，你就可以用产出的二进制去执行一个用 JavaScript 写的压测文件。在 JS 文件里，你可以使用 [xk6-loki 扩展提供的 API](https://github.com/grafana/xk6-loki#javascript-api)。这些指令本身并不是由 JS 运行时执行的，它们只是对二进制代码的函数调用。这样一来，它就把「编译型 Go 代码生成日志行、发起网络请求」的性能，和「用 JavaScript 写脚本」的灵活性结合了起来。

一个非常基础的 `test.js` 压测文件长这样：

```
import loki from 'k6/x/loki';

const timeout = 5000; // ms
const conf = loki.Config("http://localhost:3100", timeout);
const client = loki.Client(conf);

export default () => {
   client.push();
};
```

它可以这样执行：

`./k6 run test.js`

## 推送日志

先看看如何随机化推送请求，以模拟写入路径的负载。如上面的例子所示，`Client` 对象有一个 `push()` 方法。它会生成一个 push 请求，负载包含五条 [stream](https://docs.google.com/document/d/113nYDktZ0LGAkhWwkSQa4ebV--rgUocWEAz5jRLk60Q/edit#heading=h.wze0fsnl0gci)（标签值随机），日志文件的总未压缩大小在 800Kb 到 1Mb 之间。

需要调整请求参数？客户端还提供了 `pushParameterized(streams, minSize, maxSize)` 方法，正好做这件事。在下面的例子里，push 请求会随机生成 2 到 8 条 stream，日志总量在 1MB 到 2MB 之间。

```
import loki from 'k6/x/loki';

const conf = loki.Config("http://localhost:3100");
const client = loki.Client(conf);

export default () => {
   let streams = randInt(2, 8);
   client.pushParameterized(streams, 1024*1024, 2*1024*1024);
};

function randomInt(min, max) {
  return Math.floor(Math.random() * (max - min + 1) + min);
};
```

如果你想要固定的批次大小，把第二个和第三个参数设为相同的值即可。每条 stream 的大小等于总大小除以 stream 条数。

至于具体的日志行，xk6-loki 用 `flog` 库生成：它会按多种常见日志格式生成假日志行，例如 `apache_common`、`syslog rfc5424` 或 `json`。日志行的格式由 stream 的 `format` 标签定义。

## 标签与 stream

到目前为止，我们控制了实际日志的格式和大小，但还没看日志的元数据，也就是标签。一组唯一的键值对标签被称为一条 stream，一条 stream 包含很多日志行。当使用 `pushParameterized(n, minSize, maxSize)` 向 Loki 推日志时，xk6-loki 会创建 n 条带随机标签值的 stream。

一条 stream 总是包含三个预定义标签——`instance`、`os` 和 `format`，以及可选标签 `namespace`、`app`、`pod`、`language` 和 `word`。预定义标签 `instance` 被设为 VU 与主机名；`os` 取 `windows`、`linux` 或 `darwin` 之一；`format` 取 flog 支持的日志格式之一。

可选标签在实例化 `Config` 对象时通过一个「标签基数」（label cardinality）映射启用。这个映射定义给定标签名应该使用多少个不同的标签值，从而让你控制压测可能生成的唯一 stream 数量——它就是各标签可能取值的笛卡尔积。

下面的例子演示如何配置可选标签的基数：

```
import loki from 'k6/x/loki';

const labels = {
  "namespace": 2,
  "app": 5,
};
const conf = loki.Config("http://localhost:3100", 10000, labels);
const client = loki.Client(conf);
```

假设测试在单台机器上用 10 个 VU 运行，唯一 stream 的最大数量是：

```
# instance x os x format x namespace x app
10 x 3 x 6 x 2 x 5 = 1800 streams
```

{{< figure src="/images/posts/grafana/942-a-quick-guide-to-load-testing-grafana-loki-with-grafana-k6/02-stream-labels.svg"
    caption="stream 的构成：三条固定标签（instance / os / format）加上可选标签，唯一 stream 数是各标签取值数的乘积——所以调整一两个标签的基数，规模会成倍放大。" >}}

截至本文写作时，还没有办法自定义标签名。

> 💡 **译注**：为什么压测前必须先算这个乘积？Loki 的索引与内存开销主要取决于「活跃 stream 数」而不是日志总量，流数量翻十倍，可能让 ingester 的内存和索引写入压力同步翻十倍。所以把 `namespace`、`app` 的基数调大一点，往往会比把日志体积调大更容易把集群压垮——这正是压测脚本里最需要心里有数的一处放大系数。

## 查询日志

与推送日志类似，`Client` 对象也提供了从 Loki 查询日志和元数据的函数。就像 Loki 的查询 [API 端点](/docs/loki/latest/api/?pg=a-quick-guide-to-load-testing-grafana-loki-with-grafana-k6&plcmt=in-text)一样，这些方法有：

- instantQuery(query, limit)
- rangeQuery(query, duration, limit)
- labelsQuery(duration)
- labelValuesQuery(label, duration)
- seriesQuery(matchers, duration)

（它们做的事和名字基本一致。）

下面的例子用 `Config` 对象里的标签来生成随机的 LogQL 查询。由于标签池在 `Config` 对象实例化时就已经生成——而且是使用固定种子生成的——标签名和标签值会以可预测的方式产生。当你想把写入压测和读取压测分开跑时，这一点很有用。

```
import {check} from 'k6';
import loki from 'k6/x/loki';

const conf = loki.Config("http://localhost:3100");
const client = loki.Client(conf);

export default () => {

  // Pick a random log format from label pool
  let format = randomChoice(conf.labels["format"]);

  // Execute instant query with limit 1
  res = client.instantQuery(`count_over_time({format="${format}"}[15m])`, 1)
  // Check for successful read
  check(res, { 'successful instant query': (res) => res.status == 200 });

  // Execute range query over last 15m and limit 1000
  res = client.rangeQuery(`{format="${format}"}`, "15m", 1000)
  // Check for successful read
  check(res, { 'successful range query': (res) => res.status == 200 });
}

function randomChoice(items) {
  return items[Math.floor(Math.random() * items.length)];
}
```

做查询测试时，始终检查 API 调用的响应很重要，因为这样才能进一步判断查询是否成功。

## 单用户与多租户

Loki 可以以单租户和多租户模式运行。在单租户模式下，所有日志都存放在同一个租户下：`fake`。在多租户模式下，客户端可以指定 `X-Scope-OrgID` 请求头来标识自己属于哪个租户；某个租户存入的日志，只能被同一租户取回。xk6-loki 同时支持这两种工作模式。

如果 Loki 配置为多租户模式（启用了认证），而 `loki.Config` 方法的 URL 里没有携带用户名，那么 xk6-loki 会为每个虚拟用户（VU）使用不同的 `X-Scope-OrgID` 值（格式为 `xk6-tenant-$VU`）。这意味着用 n 个 VU 跑一次测试，每个 VU 大约会摄入总日志量的 1/n。查询也是同理：针对某个租户的查询只处理已摄入总数据的 1/n。

如果 Loki 配置为多租户模式，但你想以单用户模式使用 xk6-loki，可以在 URL 的 user info 部分指定用户名，以及可选的密码。它看起来像这样：

```
const conf = loki.Config("http://username[:password]@localhost:3100")
```

这样一来，压测中所有 VU 的每个请求——无论是推日志还是查日志——都会使用同一个 `X-Scope-OrgID` 请求头。

与可选接受密码的单用户模式不同，多租户模式不允许对单个租户做授权（密码）。

## 监控你的压测

最后一点同样重要：一场压测如果不能收集到可供分析和对比的硬数据，那还算什么压测？除了 k6 内置的指标，该扩展还会为 push 请求和 query 请求分别收集额外的自定义指标，并把它们打印在[测试结束摘要](https://k6.io/docs/results-visualization/end-of-test-summary/)里。

对于查询请求，暴露的指标是：

- loki\_bytes\_processed\_total
- loki\_bytes\_processed\_per\_second
- loki\_lines\_processed\_total
- loki\_lines\_processed\_per\_second

`loki_bytes_processed_total` 和 `loki_lines_processed_total` 分别是字节数与行数的计数器。

`loki_bytes_processed_per_second` 和 `loki_lines_processed_per_second` 分别是字节数与行数的吞吐速率。

这四个指标都由 Loki 服务端返回的查询响应统计派生而来。

而对于 push 请求，你会想用：

- loki\_client\_lines
- loki\_client\_uncompressed\_bytes

`loki_client_lines` 是一个计数器，统计压测期间推送到 Loki 的总行数；`loki_client_uncompressed_bytes` 统计被推送日志行的总字节数。

这些指标让你了解有多少数据被传输到 Loki、又有多少被 Loki 处理。

## 恭喜！

现在你应该能够为自己的 Loki 安装搭建并运行负载测试了。

如果想了解更多，GitHub 上的 [xk6-loki 扩展](https://github.com/grafana/xk6-loki)有大量信息和[完整参考文档](https://github.com/grafana/xk6-loki)。

## 总结

- **写入与查询要分开压。** 两条路径的瓶颈完全不同（写入看 ingester、对象存储与流基数，查询看 index/bloom 与 chunk 解码），混在一次测试里会让结果无法归因；固定种子让标签池可复现，正是为了支持这种分开压。
- **先算 stream 基数，再谈日志体积。** 10 VU、`namespace=2`、`app=5` 就能到 1800 条 stream；把基数调大一点，比把日志体积调大更容易压垮集群。
- **参数化是压测脚本的核心。** `pushParameterized(streams, minSize, maxSize)` 控制流数与体积；想让批次恒定，就把后两个参数设为同一个值。
- **多租户模式会「稀释」结果。** 不带用户名时每个 VU 拿独立租户，写入与查询都只覆盖约 1/n 的数据；要压满整套 Loki，就在 URL 里指定同一个用户。
- **用 `check()` 断言响应码。** 查询失败如果只看吞吐数字，会被误判成「性能很好」；一定要断言 `res.status == 200`。
- 判断压测是否「有效」，看的不是 QPS 数字本身，而是 `loki_lines_processed_*` 与 `loki_bytes_processed_*` 这组 Loki 服务端统计——它们才代表真的被处理了多少数据。
