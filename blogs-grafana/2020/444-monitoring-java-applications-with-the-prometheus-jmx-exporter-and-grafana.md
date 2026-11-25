# 用 Prometheus JMX Exporter 与 Grafana 监控 Java 应用

> 原文标题：Monitoring Java applications with the Prometheus JMX exporter and Grafana
> 原文链接：https://grafana.com/blog/monitoring-java-applications-with-the-prometheus-jmx-exporter-and-grafana/
> 发布日期：2020-06-26

---

## 核心要点

- JMX Exporter 以 `-javaagent` 形式挂在 JVM 上，把 JMX 的 MBean 指标转成 Prometheus 文本格式，通过 HTTP 端口暴露，解决「Prometheus 说不了 JMX 的指标语言」这个断层。
- 启动参数形如 `-javaagent:jmx_prometheus_javaagent-<版本>.jar=8080:kafka-2_0_0.yml`：`8080` 是 metrics 端口，后面的 yml 决定抓哪些 MBean、映射成什么指标名。
- 示例以 Kafka 2.4.1 为载体，必须先起 Zookeeper；命令末尾的 `&` 不能漏，否则前台阻塞，开不出第二个终端跑 Kafka。
- 指标暴露到 `http://localhost:8080/metrics` 之后由 Prometheus 抓取，Grafana 侧直接套用 Grafana.com 上的现成 JMX dashboard 即可可视化与告警。
- 原文示例里 agent 版本写成 `0.12.1` 与 `0.12.1-SNAPSHOT` 两处不一致，实际以 `mvn package` 产出的文件名为准。

## 导读

这篇回答的是「一堆只会说 JMX 的 Java 服务，怎么接进 Prometheus + Grafana 这套云原生监控栈」。作者的路线很直接：用 Prometheus 官方的 JMX Exporter 当翻译层，以 javaagent 的方式塞进 Kafka 的 JVM，让它在进程内读 MBean、在本地 HTTP 端口上吐 Prometheus 格式，剩下的抓取和画图交给现成的 Prometheus 与 JMX dashboard。读完你能拿到一条完整可复现的命令链——clone、mvn package、起 Zookeeper、拼 `EXTRA_ARGS`、起 broker、验证端口，也能明白 yml 配置文件为什么是整个方案里最关键的一环。

---

我们都知道 [Prometheus](https://grafana.com/oss/prometheus/) 是一个流行的指标采集与查询系统，在 Kubernetes 和短生命周期实例构成的云原生世界里尤其如此。

但人们常常忘了一件事：Java 从 1995 年起就在跑企业软件，而 Prometheus 在这个舞台上算是新来者——它 2012 年才被创建出来。尽管 Java 早在 Prometheus 诞生之前就有自己的指标采集器，可我们这些新环境没有一种能说它的（指标）语言。

这道鸿沟该怎么接上？

这正是 Prometheus JMX Exporter 的活儿。这个 exporter 连接到 Java 原生的指标采集系统 Java Management Extensions（JMX），把指标转换成 Prometheus 能理解的格式。

本文我用 Kafka 作为「你想监控的 Java 应用」的例子：构建 JMX exporter、部署 Kafka，然后把它的指标带进 Grafana 做监控。

**注意：** 本教程假设你有一个包含 [maven](https://maven.apache.org/what-is-maven.html) 的 Java 开发环境，并且已经部署好一个 Grafana 实例。

你还需要下载一份 Kafka。Kafka 的二进制包已经为很多环境预编译好了。用 [Kafka quickstart 页面](https://kafka.apache.org/quickstart) 上的下载链接去下载 Kafka，但先别启动它。

如果你想拿 Java 原生的 JMX 输出和 Prometheus exporter 抓到的数据做对比，可以再装一个 [jconsole](https://openjdk.java.net/tools/svc/jconsole/)。

{{< figure src="/images/posts/grafana/444-monitoring-java-applications-with-the-prometheus-jmx-exporter-and-grafana/01-jmx-pipeline.svg" caption="JMX Exporter 以 javaagent 身份跑在 Kafka 的 JVM 内，就地读 MBean 并在 :8080/metrics 暴露；Prometheus 按 pull 模型抓取，Grafana 只负责查询与展示。" >}}

## 构建 JMX exporter

JMX exporter 在 [GitHub](https://github.com/prometheus/jmx_exporter) 上。要构建它，你需要克隆仓库并用 maven 打包：

```
git clone https://github.com/prometheus/jmx_exporter.git
cd jmx_exporter
mvn package
```

做完之后，你需要拿到构建出来的二进制（jar）文件名，后面启动 Kafka 时会用到：

`ls jmx_prometheus_javaagent/target/jmx*jar`

## 运行 Kafka

现在 JMX exporter 构建好了，你可以把它加进 Kafka 将要运行的那个 Java 环境。

Kafka 需要 Zookeeper，所以得先把它起起来。（它应该包含在 Kafka 的下载包里。你下载的 Kafka 版本不同，路径可能略有差异。）

`kafka_2.12-2.4.1/bin/zookeeper-server-start.sh kafka_2.12-2.4.1/config/zookeeper.properties &`

（务必带上末尾的 `&`，让 Zookeeper 在后台运行！否则你就得再开一个终端才能跑 Kafka。）

### 可选：启动 jconsole

如果你想拿 Java 原生 jconsole 的指标视图和 Prometheus/Grafana 的视图对比，可以启动 jconsole。你运行 Kafka 的时候，它会自动出现在 jconsole 窗口里。

### 配置 Java 环境

JMX Exporter 构建产物是一个 JAR 文件，必须加载进你的 Java 环境才能生效。好在 Java 让这件事很简单（虽然并不直观）：你可以在运行 Java 应用之前，把依赖加进它的环境。

你要同时引入原生 JMX 库和 JMX Exporter，并使用上面拿到的 jar 全名。（我这边是 `jmx_exporter/jmx_prometheus_javaagent/target/jmx_prometheus_javaagent-0.12.1`，但你如果下载的是另一个版本的 agent 代码，名字会不一样。）

你也可以改指标暴露的端口。我在示例里用 8080，如果你的环境里 8080 已被占用，尽管换。

```
export EXTRA_ARGS="-Dcom.sun.management.jmxremote \
    -Dcom.sun.management.jmxremote.authenticate=false \
    -Dcom.sun.management.jmxremote.ssl=false \
    -Djava.util.logging.config.file=logging.properties \
    -javaagent:./jmx_exporter/jmx_prometheus_javaagent/target/jmx_prometheus_javaagent-0.12.1-SNAPSHOT.jar=8080:jmx_exporter/example_configs/kafka-2_0_0.yml
```

> 💡 **译注**：这里的三个 `-Dcom.sun.management.jmxremote*` 参数和 `-javaagent` 是同一件事的两面。JMX 原生的远程访问走 RMI，要开端口、配认证、配 SSL、管 hostname 解析——在容器里几乎每次都要踩坑；而 `authenticate=false` / `ssl=false` 正是在把这些负担全关掉。之所以能这么「裸奔」，是因为 agent 就跑在同一个 JVM 进程里：它直接读本地 MBean，不需要从外部连 RMI，于是那个 `=8080:...yml` 里的端口只用来吐 HTTP 文本、yml 只用来决定暴露面。yml 才是真正决定成败的地方——MBean 名字长且带通配（`kafka.server:type=BrokerTopicMetrics,name=MessagesInPerSec`），直接用会变成一堆无法查询的指标名，必须靠 pattern 规则映射成稳定名字；反过来，若不加白名单把 MBean 全量导出，一个 Kafka broker 能轻松吐出几千条序列，抓取端直接撞上 cardinality 墙。

### 启动 Kafka

现在可以真正跑 Kafka 了。它会自动把上面指定的那些额外库加载进来。

`kafka_2.12-2.4.1/bin/kafka-server-start.sh kafka_2.12-2.4.1/config/server.properties &`

假设你每一步都做对了，你应该能看到 Kafka 启动起来。

如果报错，请仔细核对 JMX exporter 与 Kafka 配置的路径。

## 查看指标

现在访问 <http://localhost:8080>（或者你用的端口），应该就能看到指标了。

（原文此处附有一张 metrics 页面的截图。）

就是这样！

想监控别的通过 JMX 暴露指标的 Java 应用？用同一套流程即可。当然，指标一旦进了 Prometheus，把它们拉进 Grafana 做可视化和告警就很容易了——用 [Grafana.com](https://grafana.com/) 上现成的某个 [JMX dashboard](https://grafana.com/grafana/dashboards?dataSource=prometheus&direction=asc&orderBy=name&search=jmx) 就行。

## 总结

- **先分清两个「协议」再动手**：JMX 是 JVM 内部的对象模型，Prometheus 是 HTTP 上的 pull；JMX Exporter 之所以存在，就是因为这两者之间没有公共语言，而它选择跑在进程内当翻译，而不是从外面连 RMI。
- **yml 配置文件是重点，不是附属品**：同一份 agent jar 配不同的 yml，暴露出的指标名与序列数量可能差一个数量级；上线前先看 yml 里的 pattern，而不是先看 dashboard。
- **示例命令有两个已知坑**：agent 版本号在正文与 `EXTRA_ARGS` 里不一致（`0.12.1` vs `0.12.1-SNAPSHOT`），以及 Zookeeper 少了 `&` 会卡在前台。照抄前先 `ls` 确认 jar 真名。
- **它适用于任何 JMX 应用，不只是 Kafka**：Kafka 只是演示载体，把 yml 换成目标中间件的示例配置、端口不冲突即可复用。
- 一句话：Java 老应用的指标不缺，缺的只是一个把 MBean 翻译成 `/metrics` 文本的进程内 agent。
