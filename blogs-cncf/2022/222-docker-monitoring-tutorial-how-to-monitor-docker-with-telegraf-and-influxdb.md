# Docker 监控教程：用 Telegraf 与 InfluxDB 监控 Docker

> 原文标题：Docker monitoring tutorial – How to monitor Docker with Telegraf and InfluxDB
> 原文链接：https://www.cncf.io/blog/2022/06/10/docker-monitoring-tutorial-how-to-monitor-docker-with-telegraf-and-influxdb/
> 发布日期：2022-06-10

---

## 核心要点

- 容器抽象掉了进程与宿主机之间的对应关系，传统的主机级监控往往看不到「哪个容器在吃资源」，这是 Docker 需要专门监控方案的根本原因。
- 整套栈只需要三个容器：Telegraf、InfluxDB 2.1.1，以及一条用户自定义的 bridge 网络 `influxdb-net`，让 Telegraf 用容器名 `influxdb` 直接做 DNS 解析。
- Telegraf 的采集靠挂载 `/var/run/docker.sock`；它默认以 `telegraf` 用户运行，所以启动时必须用 `--user telegraf:$(stat -c '%g' /var/run/docker.sock)` 对齐宿主机 socket 的组 ID。
- InfluxDB 的 UI「Load your data → Telegraf → Docker」可以直接生成一份配置和一个 API token，这是把二者接起来最快的路径。
- 采集间隔由 `[agent]` 段的 `interval = "10s"` 决定，写入侧由 `[[outputs.influxdb_v2]]` 的 `urls`、`token`、`organization`、`bucket` 四个字段决定。
- macOS 上 `stat` 的参数是 `-f` 而非 `-c`，照抄 Linux 命令会在创建 Telegraf 容器时失败。

## 导读

这篇文章给出一条可以照着敲的完整路径：从零搭一个用 Telegraf 采集、InfluxDB 存储与可视化的 Docker 监控栈。它先解释为什么容器化工作负载不能直接套用传统监控，再逐步创建网络、启动 InfluxDB、生成 token、写 Telegraf 配置、跑起来并排错。读完你能拿到一份可运行的 `telegraf.conf` 和一组排障命令，也能明白每个挂载和参数为什么必须存在。

---

## 如何用 Telegraf 与 InfluxDB 监控 Docker

[Docker](https://www.docker.com) 在需要处理容器化应用的企业中越来越受欢迎。然而，和任何新技术一样，Docker 也引入了需要管理的复杂性。其中一部分复杂性与基础设施和[应用监控](https://www.influxdata.com/solutions/application-performance-monitoring-apm/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-05_spnsr-ctn_monitor-docker_cncf)有关。由于容器提供的抽象层，传统监控方案可能并不适合基于 Docker 的工作负载。

好在像 [InfluxDB](https://www.influxdata.com/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-05_spnsr-ctn_monitor-docker_cncf) 和 [Telegraf](https://www.influxdata.com/time-series-platform/telegraf/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-05_spnsr-ctn_monitor-docker_cncf) 这样的工具能帮你化解这种复杂性，让你轻松监控基于 Docker 的应用。本教程会教你如何设置和配置 InfluxDB 与 Telegraf，从一套 Docker 安装中采集指标。

### 为什么要监控 Docker

与传统的非容器化工作负载一样，监控基于 Docker 的应用有几个关键理由。持续关注应用的关键指标，能让你在性能问题和资源分配优化上变得主动。如果你的应用例行消耗的资源远超预期，你需要尽早而不是尽晚知道这件事。如果放任不管，这些问题可能导致云厂商账单意外飙升，或者（在有底层性能问题时）招来不满客户的工单。

如果你掌握了应用运行时行为的详细指标，就具备了提前解决问题的条件。通常你会采集 CPU 与内存使用率，以及磁盘与网络 I/O，并根据应用需要再采集任意数量的、更具体的指标。

然而，大量采集这类数据很快就会变得棘手。你需要把数据采集下来，以有意义的方式存储，并有一个机制把数据取出来做分析和可视化。InfluxDB 和 Telegraf 正是为此而生。

InfluxDB 是专为[时序数据库](https://www.influxdata.com/time-series-database/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-05_spnsr-ctn_monitor-docker_cncf)场景打造的，功能非常丰富。尤其是内置的[数据可视化](https://www.influxdata.com/how-to-visualize-time-series-data/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-05_spnsr-ctn_monitor-docker_cncf)工具和强大的 [Flux](https://docs.influxdata.com/influxdb/cloud/query-data/get-started/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-05_spnsr-ctn_monitor-docker_cncf) 数据脚本语言，为本已健壮的时序数据库能力锦上添花。InfluxDB 可以与 Telegraf 搭配使用，后者是一个基于服务器的 agent，用来从各种系统采集指标。得益于灵活的插件架构，Telegraf 已经支持[超过 300 个插件](https://docs.influxdata.com/telegraf/v1.22/plugins/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-05_spnsr-ctn_monitor-docker_cncf)，可从不同端点（包括 Docker）采集指标。

### 前置条件

开始本教程前，你需要在系统上安装并正确配置 Docker。可以参照[官方文档](https://docs.docker.com/get-docker/)，按你所用的操作系统安装 Docker。如果你用的是类 Unix 系统，还可以[把用户加入 Docker 组](https://docs.docker.com/engine/install/linux-postinstall/#manage-docker-as-a-non-root-user)，以便以非 root 用户身份使用 Docker。

安装并配置好 Docker 后，可以运行下列命令来验证它工作正常：

```
docker run hello-world
```

该命令应当打印一些输出，确认一切运转正常：

[Docker run hello-world 的输出](https://i.imgur.com/4DsUvrS.png)

还要注意，本教程假定你使用类 Linux 的操作系统（如 [Ubuntu](https://ubuntu.com)）来执行代码片段和命令。教程后文中有一节，如果你使用 macOS，其中一个命令会失败；但请放心，有简单的解决办法。

### 用 InfluxDB 与 Telegraf 监控 Docker

Docker 装好后，接下来可以安装并配置 InfluxDB 与 Telegraf。虽然你可以把这两个软件直接装在机器上，本教程演示的是把它们作为 Docker 容器安装并集成。

创建容器之前，需要先创建一个 Docker 网络，让它们能互相通信。可以用以下命令完成：

```
docker network create --driver bridge influxdb-net
```

下图是这套栈里各组件之间的连接关系：

{{< figure src="/images/posts/cncf/222-docker-monitoring-tutorial-how-to-monitor-docker-with-telegraf-and-influxdb/01-stack-topology.svg"
    caption="Telegraf 通过挂载进来的 docker.sock 读取 Docker Engine 的指标，转换后写入同一 bridge 网络里的 InfluxDB；宿主机端口 8086 只是给浏览器访问 UI 用。" >}}

#### InfluxDB

现在需要创建一个新的 **influx-data/** 目录。你之后会把这个目录挂载到该容器使用的 Docker volume 上，这样即使容器停止运行，数据也能持久保留：

```
mkdir influx-data && cd influx-data
```

进入该目录后，可以运行以下命令拉取 **influxdb** Docker 镜像并用它创建容器（你的 **influx-data/** 目录被映射到容器的 volume）：

```
docker run \
	--name influxdb \
	-p 8086:8086 \
	--volume $PWD:/var/lib/influxdb2 \
	--net=influxdb-net \
	-d \
	influxdb:2.1.1
```

这条命令会在容器中启动一个 InfluxDB 实例，可通过宿主机 IP 的 8086 端口访问。在配置 Telegraf 之前，需要先完成 InfluxDB 的初始化设置并设定一些参数，比如 bucket 名称。

##### 配置 InfluxDB

在浏览器中访问 Docker 宿主机 IP 的 8086 端口（如果你在本地运行 Docker，试试 http://127.0.0.1:8086/）。此时应该能看到 InfluxDB 的欢迎界面。点击 **Get started**，系统会提示你创建初始用户。请记下你在此处填写的 **Initial Organization Name** 和 **Initial Bucket Name**，稍后配置 Telegraf 时要用到：

[设置初始用户](https://imgur.com/b97JucX.png)

填完这些信息后点击 **Continue**，在最后一个界面选择 **Configure Later**。随后你会被带回主面板。在那里选择 **Load your data**，在接下来的页面上选择 **Telegraf** 标签页：

[创建一份 Telegraf 配置](https://i.imgur.com/cvs7i9B.png)

在这个标签页里选择 **+ Create Configuration**。系统会问你想监控哪种系统。选择 **Docker** 并点击 **Continue**。给这份配置起一个有语义的名字（比如 "Docker"），点击 **Create and verify**。随后 InfluxDB 会给你一个 API token 和一个 URL，后者能提供一份给 Telegraf 用的部分配置文件：

[配置你的 API key](https://imgur.com/yxZZhQl.png)

请记下这个 API key，稍后会用到。

有了这个 API key，配置 Telegraf 容器所需的最后一块就齐了，可以开始记录指标了。本教程用不到 InfluxDB 给出的那份配置文件，因为我们会提供一份额外包含几个片段的配置。

#### Telegraf

回到终端，如果你还在 **influx-data/** 目录里，先离开该目录，再创建一个名为 **telegraf-data/** 的新目录。这个目录用来存放 Telegraf 配置文件，Docker 会把它挂载进容器：

```
# If you’re still in the influx-data/ directory
cd ..

mkdir telegraf-data && cd telegraf-data
```

在这个目录下创建名为 **telegraf.conf** 的文件，内容如下：

```
[agent]
  interval = "10s"
  round_interval = true
  metric_batch_size = 1000
  metric_buffer_limit = 10000
  collection_jitter = "0s"
  flush_interval = "10s"
  flush_jitter = "0s"
  precision = ""
  hostname = ""
  omit_hostname = false
 
[[inputs.docker]]
  endpoint = "unix:///var/run/docker.sock"
  gather_services = false
  container_names = []
  source_tag = false
  container_name_include = []
  container_name_exclude = []
  timeout = "5s"
  perdevice = true
  total = false
  docker_label_include = []
  docker_label_exclude = []
  tag_env = ["JAVA_HOME", "HEAP_SIZE"]

[[outputs.influxdb_v2]]
  urls = ["http://influxdb:8086"]
  token = "$INFLUX_TOKEN"
  organization = "influx-docker-demo"
  bucket = "influx-docker-demo"
```

如果你用了不同的 **organization** 或 **bucket** 名称，可能需要修改这个文件的最后一个块。同样，如果你给 InfluxDB 容器起的名字不是 **influxdb**，也需要在 **urls** 键的值里相应地改掉。

创建好这个文件后，在 **telegraf-data/** 目录下运行以下命令来创建容器：

```
docker run -d --name=telegraf \
	-v $(pwd)/telegraf.conf:/etc/telegraf/telegraf.conf \
	-v /var/run/docker.sock:/var/run/docker.sock \
	--net=influxdb-net \
	--user telegraf:$(stat -c '%g' /var/run/docker.sock) \
	--env INFLUX_TOKEN=<your_api_key> \
	telegraf
```

注意：如果你使用 macOS，这条命令可能失败，因为 **stat** 命令在 Mac 和 Linux 上略有差异。如果遇到这种情况，试着把 **-c** 参数换成 **-f**，像这样：**–user telegraf:$(stat -f ‘%g’ /var/run/docker.sock) \**。

上一条命令做了几件重要的事，才让它能正确工作。逐行解释如下：

- 第一个 **-v** 参数挂载你刚创建的配置文件。
- 第二个 **-v** 参数挂载宿主机的 Docker socket，这是让 Telegraf 能采集 Docker 服务器详情的原因。
- **–net** 参数确保这个容器与之前创建的 InfluxDB 容器在同一个网络上，这也是你创建的配置文件能用 DNS 名称 **influxdb** 引用 InfluxDB 容器的原因。
- **–user** 参数是必需的，因为 Telegraf 镜像内部使用名为 **telegraf** 的用户和组，所以你必须把它映射到一个有权限访问 **docker.sock** 文件的用户。
- **–env** 参数指定一个包含 InfluxDB 实例 API key 的环境变量，供你创建的配置文件使用。

运行这条命令后，可以查看 Docker 日志，看有没有意外的错误：

```
docker logs telegraf
```

如果一切正常，你应该会看到类似下面的输出，且没有报错：

[Docker 日志](https://i.imgur.com/SOfLPTf.png)

如果一切看起来正常，就可以在 InfluxDB 里可视化数据了。

如果你看到访问 **/var/run/docker.sock** 时权限被拒绝的报错，可以运行以下命令解决。它会修改容器内 socket 的权限，让 **telegraf** 用户能正常访问：

```
docker exec -u root -it telegraf /bin/sh -c "chmod 666 /var/run/docker.sock"
```

> 💡 **译注**：为什么这个权限问题几乎一定会出现，而且只在容器里出现？`docker.sock` 是宿主机的 Unix socket，它的属组通常是一个宿主机的组 ID（比如 999，也可能随发行版变化）。容器里 `telegraf` 用户的组 ID 是镜像构建时写死的，两者一般对不上，于是「以 telegraf 身份打开 socket」就变成「以任意用户打开」，要么失败，要么（某些配置下）被直接拒绝。`--user telegraf:$(stat -c '%g' ...)` 的做法是把容器进程的附加组设成宿主机 socket 的组 ID，从根上对齐，比事后 `chmod 666` 更干净——后者相当于把 socket 对容器内所有用户开放。

##### 可视化数据

在浏览器中回到 InfluxDB，从侧边栏选择 **Data**。接着选择 **Buckets** 标签页，然后选择你配置给 Telegraf 使用的那个 bucket 的名称：

[Data buckets](https://imgur.com/zRQuHI3.png)

这会带你进入 **Data Explorer** 页面，在那里你应该能看到 Telegraf 正在写入 InfluxDB 的数据。默认情况下会捕获相当多的指标，包括 CPU 与内存使用率以及网络统计。你可以点击屏幕底部的不同过滤器，查看其他所有可用数据：

[Data explorer](https://i.imgur.com/PR9iaoA.png)

关于如何从数据中得出有意义的可视化，可以参阅[官方文档](https://docs.influxdata.com/influxdb/cloud/visualize-data/visualization-types/graph/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-05_spnsr-ctn_monitor-docker_cncf)了解更多。

### 收尾

在本教程中，你学会了用 [Telegraf](https://www.influxdata.com/time-series-platform/telegraf/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-05_spnsr-ctn_monitor-docker_cncf) 和 [InfluxDB](https://www.influxdata.com/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-05_spnsr-ctn_monitor-docker_cncf) 监控 [Docker](https://www.docker.com) 的关键指标。

作为时序数据库，InfluxDB 在存储和可视化应用监控常见的这类指标上是天然合适的，因为这类数据通常就是[大量按固定间隔产生的数据点](https://www.influxdata.com/what-is-time-series-data/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-05_spnsr-ctn_monitor-docker_cncf)。面对如此大量的数据，你必须有一个机制来做可视化、检索与理解，才能提炼出洞察。在这方面 InfluxDB 恰好符合要求：它易于配置的可视化，加上能查询和分析数据的强大 Flux 数据脚本语言。

### 作者简介

Cameron 是一位在墨尔本生活和工作的全栈开发者。他投身于一条没有终点的旅程：理解优质代码的细节、开发者生产力以及工作满意度。

## 总结

- **容器指标要看「容器维度」，不是只看宿主机维度。** Telegraf 的 `[[inputs.docker]]` 把 Docker Engine API 返回的 stats 转成带 `container_name` 等 tag 的指标，没有这一层，你就只有宿主机总量，看不出哪个服务在吃内存。
- **网络与 DNS 是这套栈能跑起来的隐含前提。** 配置里写的是 `http://influxdb:8086` 而不是 IP，只有两个容器同在 `influxdb-net` 上才解析得通；改用 `--net` 之外的网络或改名都会静默写失败。
- **权限对齐比事后 chmod 更可靠。** 用 `--user telegraf:$(stat -c '%g' /var/run/docker.sock)` 让容器进程的组 ID 匹配宿主机 socket，避免 `chmod 666` 把 socket 暴露给容器内所有用户。
- **容易踩的坑：macOS 的 `stat -c`。** 该参数只存在于 GNU coreutils，macOS 上是 `-f`；此外 `$(pwd)` 挂载配置文件时路径含空格也会挂错。
- **采集间隔与写入间隔要分开看。** `interval = "10s"` 决定 Telegraf 多久采一次，`[[outputs.influxdb_v2]]` 决定写到哪；调小 interval 会同时放大 Docker API 的调用压力与写入量。
- **这套栈适合起步与自建场景**，但没有告警、没有高可用；生产环境通常会转向 InfluxDB Cloud、或把 Telegraf 换成 OpenTelemetry Collector 以复用统一的 pipeline。

一句话：Docker 监控的难点不在采集，而在打通「socket 权限 → 网络可达 → token 授权」这三道关卡。
