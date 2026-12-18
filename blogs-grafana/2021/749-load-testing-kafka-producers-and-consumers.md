# 对 Kafka 生产者和消费者做负载测试

> 原文标题：Load testing Kafka producers and consumers
> 原文链接：https://grafana.com/blog/load-testing-kafka-producers-and-consumers/
> 发布日期：2021-09-21

---

## 核心要点

- 默认的 k6 二进制**不支持 Kafka**，必须用 `xk6 build --with github.com/mostafa/xk6-kafka@latest` 自己编一个带扩展的版本，前置只需 Go >= 1.7 和 Git。
- xk6-kafka 提供 6 个 API：`produce` / `consume` / `reader` / `writer` / `createTopic` / `listTopics`，读写各用一个实例即可覆盖生产与消费两类压测。
- 50 VUs 跑 5 秒的实测结果是 **15136 次迭代、30272 条消息（约 6035 msg/s）**，零错误；把 VU 提到 500、时长 1 分钟即可线性放大负载。
- 加入 `consume(consumer, 10)` 后同一份脚本变成「生产 + 消费」双向压测，吞吐降到 **3893 msg/s**，并开始出现 `kafka.reader.timeouts.count`（46 次）——这是消费侧瓶颈的第一个信号。
- 扩展按 reader / writer 分别输出 Counter 指标：writer 6 个（dial、error、message.bytes、message.count、rebalance、write），reader 7 个（额外多一个 timeouts），可直接进 k6 results output。
- 文中示例针对 **xk6-kafka v0.8.0 及更早版本**，新版本 API 有变更，需对照官方 api-docs 与 scripts 目录。

## 导读

压测消息系统时最容易被忽略的是两侧不对称：生产者压得动不代表消费者跟得上，而 Kafka 的瓶颈往往先出现在消费组的 rebalance 和 fetch 超时上。这篇文章用 k6 的扩展机制把 Kafka 客户端能力编进测试二进制，然后逐步把脚本从「只生产」扩到「又生产又消费」，并通过扩展自带的 reader/writer 指标把两端的健康状况分开观察。它的实用价值在于完整可复现：从 `xk6 build`、Docker 起 Kafka、写脚本、跑 50 VUs，到读输出的每一个数字，都能照着重跑一遍。读完你会知道该看哪几个指标判断是生产端还是消费端先撑不住。

*注：本文的步骤适用于 xk6-kafka **[v0.8.0](https://github.com/mostafa/xk6-kafka/releases/tag/v0.8.0)** 及更早版本。要使用 **[最新版 xk6-kafka](https://github.com/mostafa/xk6-kafka/releases/)**，请查看 **[API 文档](https://github.com/mostafa/xk6-kafka/tree/main/api-docs)** 和 **[示例](https://github.com/mostafa/xk6-kafka/tree/main/scripts)** 中的变更。*

最近，k6 开始支持 [k6 扩展](https://github.com/grafana/xk6)，以便覆盖社区需要的其它场景。社区已经构建了[大量扩展](https://grafana.com/docs/k6/latest/extensions/?pg=load-testing-kafka-producers-and-consumers&plcmt=in-text)。k6 扩展用 Go 编写，其中许多复用了已有的 Go 库。

这让 k6 成为一个多才多艺的[负载测试](https://grafana.com/load-testing/?pg=load-testing-kafka-producers-and-consumers&plcmt=in-text)工具，可以测试不同协议、适配多种场景。本文是我用 k6 测试各种系统的系列文章第三篇：

- [对 SQL 数据库做负载测试](https://k6.io/blog/load-testing-sql-databases-with-k6/)
- [Redis 基准测试](https://k6.io/blog/benchmarking-redis-with-k6/)

在这个[负载测试示例](https://grafana.com/load-testing/load-testing-examples/?pg=load-testing-kafka-producers-and-consumers&plcmt=in-text)中，我们聚焦于测试 [Apache Kafka](https://kafka.apache.org/intro)——一个强大的事件流平台，提供以下特性：

- 写入和读取事件流
- 按需长期存储事件流
- 事后并行地处理事件流

它的工作方式是：客户端应用把事件写入 Kafka 服务器。这类应用我们称为**生产者（producers）**。从 Kafka 服务器读取并处理事件的客户端应用则称为**消费者（consumers）**。

Kafka 本身在简单配置下就能平稳处理每秒数百到数百万个事件。但如果你想在上线前测试并观察 Kafka 服务的行为呢？

[xk6-kafka 扩展](https://github.com/mostafa/xk6-kafka)提供了一些便利的函数来与 Kafka 的生产者和消费者交互。它充当生产者，可以每秒发送大量消息，让你能监控被测系统（SUT），并测试应用能否跟上负载。

下图是这份压测脚本一次迭代里走过的路径：

![每个 VU 在同一个迭代内先 produce 再 consume，因此写入吞吐会被读取等待拖慢；两端指标由扩展分别上报，是判断瓶颈落在哪一侧的依据。](/images/posts/grafana/749-load-testing-kafka-producers-and-consumers/01-read-write-path.svg)

## xk6-kafka

在撰写本文时，xk6-kafka 扩展提供以下 API：

| 函数 | 说明 |
| --- | --- |
| `consume(reader, limit)` | 从 Kafka 服务器消费消息。 |
| `createTopic(address, topic)` | 创建一个新 topic。 |
| `listTopics(address)` | 返回去重后的 topic 集合。 |
| `produce(writer, messages)` | 向 Kafka 服务器生产消息。 |
| `reader(brokers, topic)` | 实例化一个新的 Reader。 |
| `writer(brokers, topic)` | 实例化一个新的 Writer。 |

上面提到的一些 API 还接受用于认证和消息压缩的额外可选参数。更多信息请参考下文的「更多示例」一节。

### 构建带 Kafka 扩展的 k6

默认情况下，k6 不支持测试 Kafka。用 [xk6-kafka 扩展](https://github.com/mostafa/xk6-kafka)构建 k6，会得到一个具备测试 Kafka 生产者与消费者能力的 k6 版本。

继续之前，请确保已安装并准备好以下内容：

- Go（>=1.7）
- Git

接下来，在终端中运行以下命令安装 xk6 模块：

```
go install go.k6.io/xk6/cmd/xk6@latest
```

命令成功执行后，你就可以这样为自己构建一个带 Kafka 能力的自定义 k6 二进制：

```
xk6 build --with github.com/mostafa/xk6-kafka@latest
```

这个过程需要一些时间，完成后会在你的工作目录里生成一个新的 k6 二进制。

> 排错：如果你在安装 xk6 扩展时遇到问题，请到 [GitHub 仓库](https://github.com/grafana/xk6/releases/)下载预编译的二进制文件。

## 运行 Kafka

推荐用 Docker，因为手动安装相当复杂且容易出错。你可以从 Docker Hub 拉取 [lensesio 的这个镜像](https://hub.docker.com/r/lensesio/fast-data-dev/tags?page=1&ordering=last_updated)。它包含了完整的 Kafka 开发环境。

```
docker pull lensesio/fast-data-dev:latest
```

然后运行以下命令，以 detached 模式启动 Docker：

```
sudo docker run -d --rm --name lenseio -p 2181:2181 -p 3030:3030 \
       -p 8081-8083:8081-8083 -p 9581-9585:9581-9585 -p 9092:9092  \
       -e ADV_HOST=127.0.0.1 lensesio/fast-data-dev

sudo docker logs -f -t lenseio
```

访问 [http://localhost:3030](http://localhost:3030/) 进入 fast-data-dev 环境。

## k6 测试

### 导入

现在，在 k6 二进制所在的同一目录下新建一个 JavaScript 文件，命名为 `test_script.js`。然后在文件顶部加入以下 import 语句：

```
import { check } from 'k6';
import { writer, produce, reader, consume, createTopic } from 'k6/x/kafka';
```

### 初始化

接着追加以下初始化代码：

```
const bootstrapServers = ['localhost:9092'];
const kafkaTopic = 'xk6_kafka_json_topic';

const producer = writer(bootstrapServers, kafkaTopic);
const consumer = reader(bootstrapServers, kafkaTopic);
```

这段代码会按指定的配置初始化 writer 和 reader 实例。如果你的 Kafka 服务器使用不同的 IP/主机地址和端口，请相应修改。

接下来调用 `createTopic` 函数创建一个新 topic。请放心，如果 topic 已存在，这个函数什么也不做。

```
createTopic(bootstrapServers[0], kafkaTopic);
```

我们再创建一个函数，用来生成随机整数，后续作为每条消息的唯一标识。请注意这是可选的，并非负载测试的强制要求。

```
function getRandomInt(max = 1000) {
  return Math.floor(Math.random() * max + 1);
}
```

### 默认函数

至于默认函数，定义如下：

```
export default function () {
  const messages = [
    {
      key: JSON.stringify({
        correlationId: 'test-id-sql-' + getRandomInt(),
      }),
      value: JSON.stringify({
        title: 'Load Testing SQL Databases with k6',
        url: 'https://k6.io/blog/load-testing-sql-databases-with-k6/',
        locale: 'en',
      }),
    },
    {
      key: JSON.stringify({
        correlationId: 'test-id-redis-' + getRandomInt(),
      }),
      value: JSON.stringify({
        title: 'Benchmarking Redis with k6',
        url: 'https://k6.io/blog/benchmarking-redis-with-k6/',
        locale: 'en',
      }),
    },
  ];

  const error = produce(producer, messages);
  check(error, {
    'is sent': (err) => err == undefined,
  });
}
```

上面这段代码的作用如下：

- 初始化一个消息列表
- 调用 `produce` 函数发布这些消息
- 检查消息是否成功发送

### Teardown

测试完成后，创建一个 teardown 函数并关闭连接：

```
export function teardown(data) {
  producer.close();
  consumer.close();
}
```

### 运行测试

保存文件，然后在终端运行以下命令：

```
./k6 run --vus 50 --duration 5s test_script.js
```

你应该会看到类似下面的输出：

```
running (05.0s), 00/50 VUs, 15136 complete and 0 interrupted iterations
default ✓ [======================================] 50 VUs  5s

    ✓ is sent

    █ teardown

    checks.........................: 100.00% ✓ 15136    ✗ 0
    data_received..................: 0 B    0 B/s
    data_sent......................: 0 B    0 B/s
    iteration_duration.............: avg=16.49ms min=31.9µs med=13.52ms max=1.14s p(90)=28.55ms p(95)=36.46ms
    iterations.....................: 15136   3017.4609/s
    kafka.writer.dial.count........: 151    30.102841/s
    kafka.writer.error.count.......: 0      0/s
    kafka.writer.message.bytes.....: 5.2 MB  1.0 MB/s
    kafka.writer.message.count.....: 30272   6034.9218/s
    kafka.writer.rebalance.count...: 0      0/s
    kafka.writer.write.count.......: 30272   6034.9218/s
    vus............................: 5      min=5       max=50
    vus_max........................: 50     min=50      max=50
```

### 放大负载

你可以通过增加 VU 数量轻松放大负载。例如，下面的命令用 500 个 VU 压测一分钟：

```
./k6 run --vus 500 --duration 1m test_script.js
```

> 如果你刚接触 k6，可以看看如何在脚本中[配置负载选项](https://grafana.com/docs/k6/latest/get-started/running-k6/?pg=load-testing-kafka-producers-and-consumers&plcmt=in-text#set-options)，或者用 k6 跑一次[压力测试](https://grafana.com/blog/2024/01/30/stress-testing/?pg=load-testing-kafka-producers-and-consumers&plcmt=in-text)。

### 扩展测试

上面的脚本只做一件事：向 Kafka 服务器生产消息。实际上，你可以轻松把代码改造成同时生产和消费消息的测试。

只需在 for 循环代码下面加上以下内容：

```
let result = consume(consumer, 10);
check(result, {
    "10 messages returned": (msgs) => msgs.length == 10,
});
```

这段代码每次会读取 10 条消息。如果你想消费更多消息，把这个值改大即可。

用同样的命令运行时，输出如下：

```
running (05.0s), 00/50 VUs, 9778 complete and 0 interrupted iterations
default ✓ [======================================] 50 VUs  5s

    ✓ is sent
    ✓ 10 messages returned

    █ teardown

    checks.........................: 100.00% ✓ 19556        ✗ 0
    data_received..................: 0 B    0 B/s
    data_sent......................: 0 B    0 B/s
    iteration_duration.............: avg=25.53ms min=41.4µs med=18ms max=1.41s p(90)=37.73ms p(95)=52.37ms
    iterations.....................: 9778   1946.80798/s
    kafka.reader.dial.count........: 50     9.955042/s
    kafka.reader.error.count.......: 0      0/s
    kafka.reader.fetches.count.....: 101    20.109184/s
    kafka.reader.message.bytes.....: 15 MB   2.9 MB/s
    kafka.reader.message.count.....: 97830   19478.034846/s
    kafka.reader.rebalance.count...: 0      0/s
    kafka.reader.timeouts.count....: 46     9.158638/s
    kafka.writer.dial.count........: 152    30.263327/s
    kafka.writer.error.count.......: 0      0/s
    kafka.writer.message.bytes.....: 3.4 MB  669 kB/s
    kafka.writer.message.count.....: 19556   3893.615961/s
    kafka.writer.rebalance.count...: 0      0/s
    kafka.writer.write.count.......: 19556   3893.615961/s
    vus............................: 50     min=50      max=50
    vus_max........................: 50     min=50      max=50
```

> 💡 **译注**：为什么读这两个输出的方式不一样？第一份只有 `kafka.writer.*`，说明压测压力全部落在生产端，6035 msg/s 是 Kafka 的写入上限。第二份里同时出现 `kafka.reader.*` 与 `kafka.writer.*`，而 writer 吞吐从 6035 掉到 3893，同时 `kafka.reader.timeouts.count` 从 0 变成 46——这不是 Kafka 挂了，而是每个 VU 在同一个迭代里先写、再同步读 10 条，读的开销（fetch 超时、日志拉取）拖慢了迭代节奏，反压到写入速率。实战里要区分「服务端到顶」和「客户端测试脚本自己成了瓶颈」，靠的就是看迭代耗时（`iteration_duration` 从 16ms 涨到 25ms）以及这类成对出现的读者/写者指标。

## k6 中的 Kafka 指标

默认情况下，k6 有自己[内建的指标](https://grafana.com/docs/k6/latest/using-k6/metrics/?pg=load-testing-kafka-producers-and-consumers&plcmt=in-text)，会自动收集。除此之外，你还可以创建[自己的自定义指标](https://grafana.com/docs/k6/latest/using-k6/metrics/create-custom-metrics/?pg=load-testing-kafka-producers-and-consumers&plcmt=in-text)。自定义指标可以归为以下几类：

- [Counter](https://grafana.com/docs/k6/latest/javascript-api/k6-metrics/counter/?pg=load-testing-kafka-producers-and-consumers&plcmt=in-text)：对累加值做累加的指标。
- [Gauge](https://grafana.com/docs/k6/latest/javascript-api/k6-metrics/gauge/?pg=load-testing-kafka-producers-and-consumers&plcmt=in-text)：存储所添加值的最小值、最大值和最后值的指标。
- [Rate](https://grafana.com/docs/k6/latest/javascript-api/k6-metrics/rate/?pg=load-testing-kafka-producers-and-consumers&plcmt=in-text)：跟踪所添加值中非零值百分比的指标。
- [Trend](https://grafana.com/docs/k6/latest/javascript-api/k6-metrics/trend/?pg=load-testing-kafka-producers-and-consumers&plcmt=in-text)：允许对所添加值计算统计量（最小值、最大值、平均值和百分位数）的指标。

除 k6 之外，k6 扩展也可以收集指标，并作为 [k6 结果输出](https://grafana.com/docs/k6/latest/get-started/results-output/?pg=load-testing-kafka-producers-and-consumers&plcmt=in-text)的一部分上报。在这个例子里，xk6-kafka 会分别收集 reader 和 writer 的统计信息。

### Reader

我们来看一下为 [reader](https://github.com/mostafa/xk6-kafka/blob/697dde73c0979eab0187dd81addbfd11ca8da448/consumer.go#L138) 准备的指标。

| 指标 | 类型 | 说明 |
| --- | --- | --- |
| `kafka.reader.dial.count` | Counter | reader 尝试连接 Kafka 的总次数。 |
| `kafka.reader.error.count` | Counter | 从 Kafka 读取时发生错误的总次数。 |
| `kafka.reader.fetches.count` | Counter | reader 从 Kafka 拉取消息批次的总次数。 |
| `kafka.reader.message.bytes` | Counter | 已消费的总字节数。 |
| `kafka.reader.message.count` | Counter | 已消费的消息总数。 |
| `kafka.reader.rebalance.count` | Counter | 消费者组中 topic 发生 rebalance 的总次数（*已废弃*）。 |
| `kafka.reader.timeouts.count` | Counter | 从 Kafka 读取时发生超时的总次数。 |

### Writer

至于 [writer](https://github.com/mostafa/xk6-kafka/blob/697dde73c0979eab0187dd81addbfd11ca8da448/producer.go#L135)，指标如下：

| 指标 | 类型 | 说明 |
| --- | --- | --- |
| `kafka.writer.dial.count` | Counter | writer 尝试连接 Kafka 的总次数。 |
| `kafka.writer.error.count` | Counter | 向 Kafka 写入时发生错误的总次数。 |
| `kafka.writer.message.bytes` | Counter | 已生产的消息总字节数。 |
| `kafka.writer.message.count` | Counter | 已生产的消息总数。 |
| `kafka.writer.rebalance.count` | Counter | topic 发生 rebalance 的总次数（*已废弃*）。 |
| `kafka.writer.write.count` | Counter | writer 向 Kafka 写入消息批次的总次数。 |

还有更多可用的 Kafka 指标，可以在[这里](https://github.com/mostafa/xk6-kafka/blob/master/stats.go)找到。不过该扩展目前还没有收集全部指标。你可以关注这个 [GitHub issue](https://github.com/mostafa/xk6-kafka/issues/23) 来跟踪新增进展。

## 更多示例

此外，xk6-kafka 仓库提供了[几个测试脚本](https://github.com/mostafa/xk6-kafka/tree/master/scripts)，新用户可以直接拿来运行。欢迎随意试验，并根据自己的用例修改代码。如果遇到问题，请[在 GitHub 上](https://github.com/mostafa/xk6-kafka/issues)反馈。

## 结论

总而言之，有了 k6，对 Apache Kafka 做负载测试变得容易多了。k6 提供了创建和扩展负载测试的基础，xk6-kafka 扩展则带来了与 Kafka 服务器交互的便利 API。

如果你想了解更多可用的 k6 扩展，直接去[浏览扩展页面](https://grafana.com/docs/k6/latest/extensions/explore/?pg=load-testing-kafka-producers-and-consumers&plcmt=in-text)即可。

如果你有任何问题，或者有兴趣构建扩展，欢迎在 Slack 上加入 k6 社区。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 Grafana k6 与性能测试最省事的方式。我们提供慷慨的永久免费额度，以及适配各种场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **先解决「有没有」，再谈压多少**：默认 k6 根本没有 Kafka 客户端，`xk6 build` 这一步不是可选优化，而是前提；把扩展编进二进制也意味着每次升级扩展都要重新构建。
- **两个数字要对比着看**：纯生产 6035 msg/s，加上同步消费后降到 3893 msg/s，且迭代耗时从 16.49ms 升到 25.53ms——测出来的「Kafka 上限」很大程度上是测试脚本自身的上限。
- **reader / writer 指标必须分开解读**：`kafka.reader.timeouts.count` 上升、`rebalance.count` 为零，说明问题在单次 fetch 的等待与频率，而不在消费者组频繁重平衡。
- **扩展的版本边界要盯住**：本文针对 v0.8.0 及更早，`kafka.reader.rebalance.count` 已标记废弃；升级前先对照官方 api-docs，否则脚本会静默跑出错误结果。
- **压测环境要专门准备**：文中的 `lensesio/fast-data-dev` 是单节点开发镜像（`ADV_HOST=127.0.0.1`），用它测出的吞吐不能代表生产多 broker 集群。
- 一句话：k6 + xk6-kafka 把 Kafka 压测变成一段可版本化的 JavaScript，但真正决定结论有效性的，是你能不能分清「服务端到顶」和「压测客户端自己先到顶」。
