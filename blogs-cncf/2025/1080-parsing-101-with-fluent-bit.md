# Fluent Bit 解析入门：把一行行原始日志变成可查询的结构化事件

> 原文标题：Parsing 101 with Fluent Bit
> 原文链接：https://www.cncf.io/blog/2025/01/06/parsing-101-with-fluent-bit/
> 发布日期：2025-01-06

---

## 核心要点

- Fluent Bit 内置解析器覆盖 Apache、Nginx、Docker、Syslog 等常见格式，按「配输入源 → 挂解析器 → 应用到输入」三步就能把原始日志行拆成字段。
- 多行解析把一段 6 行（异常头 + 5 层栈帧）的 Java 栈追踪合并成 **1 条**事件，内置 `docker`、`CRI`、`Go`、`Python`、`Java` 等 multiline parser。
- 自定义解析器只有 4 种 `Format` 可选：`json`、`regex`、`logfmt`、`ltsv`；正则用命名捕获组取字段，再用 `Types` 把 `key2` 定成 integer、`key3` 定成 float。
- 解析通常发生在 filter **之前**——filter 往往要靠解析产出的字段才能判断该留、该改、该丢。
- 在源头解析并过滤能直接砍掉数据量与传输成本，而多数日志厂商按摄入量和存储量计费，这是「别把原始日志全推给后端」的经济理由。
- Fluent Bit 的 Docker pull 已超 **150 亿**次，文中所有示例统一用 `cr.fluentbit.io/fluent/fluent-bit:3.1` 镜像跑通。

## 导读

日志的价值不在「收集到了」，而在「能被查询和判断」：一条 Apache 访问日志在工程师眼里是七个字段，在机器眼里只是一串字符。这篇文章把日志管道最容易被跳过的一步——解析——单独拎出来讲清楚：为什么非结构化数据、多数据源、格式差异和数据量会同时构成问题，Fluent Bit 用内置解析器、多行解析器、自定义正则三层手段分别覆盖到什么程度。文中的每个例子都是可复制的配置加一段真实输入输出对照，照着 `docker run` 就能验证；如果你正在处理 Java 栈追踪或自研分隔符格式，后半部分的多行与自定义解析是重点。

---

*本文原发表于 [Chronosphere 博客](https://chronosphere.io/learn/parsing-fluent-bit/)，作者 Sharad Regoti*

## 引言

[Fluent Bit](https://chronosphere.io/fluent-bit/) 是一个速度极快、轻量且可扩展的遥测数据 agent 与处理器，负责日志、指标和追踪。它的 Docker pull 已超过 150 亿次，这也让 Fluent Bit 成为日志处理、收集与转运的优先选择。

本文先讨论常见的日志挑战，再看 Fluent Bit 的解析能力如何有效地解决它们。

Fluent Bit 社区的一位成员就此主题做了一个视频，如果你更偏好视频形式，可以在[这里](https://www.youtube.com/watch?v=PZaL70vaCrg&t=3119s)观看。

## Fluent Bit 的解析如何带来清晰

在软件开发中，日志是无价的。收集日志的首要目标是支撑数据分析，进而驱动技术与业务两方面的决策。日志提供关于系统行为、用户交互和潜在问题的洞察。但从原始日志数据走到可行动的洞察，这条路上有不少障碍。下面逐一展开这些挑战，并说明为什么解析是日志管道里关键的一步。

![挑战 1：非结构化数据](https://www.cncf.io/wp-content/uploads/2025/01/Unstructured-Data-1024x344-1.jpg)

**挑战 1：非结构化数据**

原始日志数据往往是非结构化的，人和机器都难以高效解读。看这条 Apache HTTP Server 的日志：

```
66.249.65.129 -- [12/Sep/2024/:19:10:38 +0600] "GET /news/index.html HTTP/1.1" 200 177 "-" "Mozilla/5.0
```

工程师也许能把它读明白，但对最终用户或自动化分析工具来说并不友好。理想情况下，我们希望把它转成 JSON 这样的结构化格式：

```
{
    "ip_address": "66.249.65.129",
    "request_time": "12/Sep/2024/:19:10:38 +0600",
    "http_method": "GET",
    "request_uri": "/news/index.html",
    "http_version": 1.1,
    "http_code": 200,
    "content_size": 177,
    "user_agent": "Mozilla/5.0"
}
```

这种结构化格式让数据更容易被搜索、分析和可视化。

![挑战 2：多数据源](https://www.cncf.io/wp-content/uploads/2025/01/Multiple-Data-Sources-1024x570-1.jpg)

**挑战 2：多数据源**

现代 IT 环境是复杂的，日志来自各种各样的来源，包括：

- 应用日志
- Web 服务器日志（如 Apache、Nginx）
- 系统日志（如 syslog）
- 操作系统日志（Linux、Windows）
- 容器日志
- 云服务日志

而这些来源写入数据的位置又各不相同：

- 文件系统（如 `/var/log*`、`/dev/kmsg`）
- 本地 API 服务（如 `libsystemd`、Windows Event Logs API）
- 网络端点（如 Syslog receiver TCP/TLS、HTTP receiver）

![挑战 3：日志格式多样](https://www.cncf.io/wp-content/uploads/2024/12/Diverse-Log-Formats-1024x582-1.webp)

**挑战 3：日志格式多样**

数据源一多，就必然要应付各不相同的日志格式。常见的有：

- Apache Common Log Format
- Nginx access logs
- JSON 日志
- Syslog
- 应用自定义格式

要从这些日志里提取价值，就必须把它们标准化、解析成一致的格式。

![挑战 4：数据量与成本](https://www.cncf.io/wp-content/uploads/2025/01/Volume-and-Cost-1024x477-1.jpg)

**挑战 4：数据量与成本**

考虑到现代系统产生的日志量之大，把所有东西直接推到集中式数据库里处理是很诱人的做法。但这条路有几个缺点：

1. **可扩展性问题**：在目的地处理海量原始日志，会把你的系统压垮。
2. **成本考量**：多数日志管理厂商按数据摄入量和存储量收费。把未处理的日志原样发过去，费用会显著上升。
3. **降噪**：并非所有日志数据都同样有价值。在源头处理日志，才有机会过滤掉不必要的信息。

### 解法：用 Fluent Bit 做解析

这正是 Fluent Bit 解析能力的用武之处。解析把非结构化的日志行转换成 JSON 之类的结构化数据格式。把解析作为日志收集过程中的一环来实现，你可以：

1. 把来自不同来源的日志标准化
2. 只提取相关信息
3. 降低数据量与相应成本
4. 为高效的分析与可视化准备好数据

接下来的章节会深入介绍 Fluent Bit 如何通过解析能力帮你跨过这些障碍。

{{< figure src="/images/posts/cncf/1080-parsing-101-with-fluent-bit/01-parse-pipeline.svg"
    caption="Fluent Bit 的处理链路：原始日志行先经 Parser 变成带字段和时间戳的结构化记录，filter 才有字段可判断，最后交给 output 路由。" >}}

## Fluent Bit 解析器上手

### 内置解析器

Fluent Bit 为 Apache、Nginx、Docker、Syslog 等常见日志格式提供了[大量内置解析器](https://github.com/fluent/fluent-bit/blob/master/conf/parsers.conf)。这些解析器是预配置好的、开箱即用，能让你更快上手日志处理。使用内置解析器分三步：

1. 配置一个输入源（例如用 tail 插件读日志文件）
2. 把解析器加入 Fluent Bit 配置
3. 把解析器应用到该输入上

下面是一个解析 Apache 日志的例子：

```
pipeline:
  inputs:
    - name: tail
      path: /input/input.log
      refresh_interval: 1
      parser: apache
      read_from_head: true
      
  outputs:
    - name: stdout
      match: '*'
```

这份配置会把 Apache 日志行解析成结构化字段。以下面的 Apache 日志为例：

```
192.168.2.20 - - [29/Jul/2015:10:27:10 -0300] "GET /cgi-bin/try/ HTTP/1.0" 200 3395
192.168.2.20 - - [29/Jul/2015:10:27:10 -0300] "GET /cgi-bin/try/ HTTP/1.0" 200 3395
192.168.2.20 - - [29/Jul/2015:10:27:10 -0300] "GET /cgi-bin/try/ HTTP/1.0" 200 3395
```

Fluent Bit 会产出如下输出：

```
[0] tail.0: [[1438176430.000000000, {}], {"host"=>"192.168.2.20", "user"=>"-", "method"=>"GET", "path"=>"/cgi-bin/try/", "code"=>"200", "size"=>"3395"}]
[1] tail.0: [[1438176430.000000000, {}], {"host"=>"192.168.2.20", "user"=>"-", "method"=>"GET", "path"=>"/cgi-bin/try/", "code"=>"200", "size"=>"3395"}]
[2] tail.0: [[1438176430.000000000, {}], {"host"=>"192.168.2.20", "user"=>"-", "method"=>"GET", "path"=>"/cgi-bin/try/", "code"=>"200", "size"=>"3395"}]
```

想自己试一下，就把输入存成 `input.log`、Fluent Bit 配置存成 `fluent-bit.yaml`，然后执行下面的 docker 命令：

```
docker run \\
	-v $(pwd)/input.log:/input/input.log \\
	-v $(pwd)/fluent-bit.yaml:/fluent-bit/etc/fluent-bit.yaml \\
	-ti cr.fluentbit.io/fluent/fluent-bit:3.1 \\
	/fluent-bit/bin/fluent-bit -c /fluent-bit/etc/fluent-bit.yaml
```

## Fluent Bit 多行解析器

跨越多行的日志——比如栈追踪——用简单的按行解析器很难处理。Fluent Bit 的多行解析器正是为此设计的：它允许把相关联的日志行归组为一个事件。这在处理 Java 或 Python 这类应用的日志时特别有用，那里的错误和栈追踪常常横跨好几行。

### 内置多行解析器

Fluent Bit 为 Docker、CRI、Go、Python、Java 等常见日志格式提供了[大量内置多行解析器](https://docs.fluentbit.io/manual/administration/configuring-fluent-bit/multiline-parsing)。

下面是一个用内置多行解析器处理 Java 日志的例子：

```
pipeline:
  inputs:
    - name: tail
      path: /input/input.log
      refresh_interval: 1
      multiline.parser: java
      read_from_head: true
      
  outputs:
    - name: stdout
      match: '*'
```

这份配置会把相关的多行日志事件归到一起，例如 Java 异常及其栈追踪。以下面的 Java 日志为例：

```
single line...
Dec 14 06:41:08 Exception in thread "main" java.lang.RuntimeException: Something has gone wrong, aborting!
    at com.myproject.module.MyProject.badMethod(MyProject.java:22)
    at com.myproject.module.MyProject.oneMoreMethod(MyProject.java:18)
    at com.myproject.module.MyProject.anotherMethod(MyProject.java:14)
    at com.myproject.module.MyProject.someMethod(MyProject.java:10)
    at com.myproject.module.MyProject.main(MyProject.java:6)
another line...
```

Fluent Bit 会产出如下输出：

```
[0] tail.0: [[1724826442.826437982, {}], {"log"=>"single line...
"}]
[1] tail.0: [[1724826442.826444682, {}], {"log"=>"Dec 14 06:41:08 Exception in thread "main" java.lang.RuntimeException: Something has gone wrong, aborting!
    at com.myproject.module.MyProject.badMethod(MyProject.java:22)
    at com.myproject.module.MyProject.oneMoreMethod(MyProject.java:18)
    at com.myproject.module.MyProject.anotherMethod(MyProject.java:14)
    at com.myproject.module.MyProject.someMethod(MyProject.java:10)
    at com.myproject.module.MyProject.main(MyProject.java:6)
"}]
[2] tail.0: [[1724826442.826444682, {}], {"log"=>"another line...
"}]
```

想自己试一下，就把输入存成 `input.log`、Fluent Bit 配置存成 `fluent-bit.yaml`，然后执行下面的 docker 命令：

```
docker run \\
	-v $(pwd)/input.log:/input/input.log \\
	-v $(pwd)/fluent-bit.yaml:/fluent-bit/etc/fluent-bit.yaml \\
	-ti cr.fluentbit.io/fluent/fluent-bit:3.1 \\
	/fluent-bit/bin/fluent-bit -c /fluent-bit/etc/fluent-bit.yaml
```

{{< figure src="/images/posts/cncf/1080-parsing-101-with-fluent-bit/02-multiline.svg"
    caption="行式解析与多行解析的差别：同一段 Java 异常，行式解析产出 6 条独立记录，多行解析用「起始行 + 续行」规则合成 1 条。" >}}

## 自定义 Fluent Bit 解析器

### 为什么需要自定义解析器

面对独特或少见的日志格式，内置解析器可能不够用。Fluent Bit 允许你用正则表达式（Regex）定义自定义解析器。内置选项覆盖不到的格式，都可以靠自定义解析器补上。

#### 用例：处理自定义日志格式

考虑下面这条日志，它用分号（`;`）分隔键值对：

```
key1=some_text;key2=42;key3=3.14;time=2024-08-28T13:22:04 +0000
key1=some_text;key2=42;key3=3.14;time=2024-08-28T13:22:04 +0000
```

这行日志包含若干字段：一个文本字段（`key1`）、一个整数字段（`key2`）、一个浮点字段（`key3`），以及一个时间戳（`time`）。

#### 为什么内置解析器处理不了

Fluent Bit 的内置解析器——例如 JSON 或 Logfmt——不适用于这种格式，原因有三：

- 这条日志用分号（`;`）而不是逗号或空格作分隔符。
- 它混合了多种数据类型（字符串、整数、浮点、时间戳）。
- 没有任何一个默认解析器预期 `key=value;key=value` 这种结构。

这时就需要自定义解析器，由我们自己定义 Fluent Bit 该如何解读这种格式。

#### 步骤 1：编写自定义解析器配置

为处理这种自定义格式，我们在 `parsers.conf` 里用正则定义一个解析器。

```
[PARSER]
    Name        custom_kv_parser
    Format      regex
    Regex       ^key1=(?<key1>[^\\\\;]+);key2=(?<key2>[^\\\\;]+);key3=(?<key3>[^\\\\;]+);time=(?<time>[^;]+)$
    Time_Key    time
    Time_Format %Y-%m-%dT%H:%M:%S %z
    Types       key1:string key2:integer key3:float
```

- **Name**：把这个解析器命名为 `custom_kv_parser`，用于标识。
- **Format**：由于日志格式非标准，我们用 `regex` 来创建自定义解析器。
- **Regex**：正则 `^key1=(?<key1>[^\\\\;]+);key2=(?<key2>[^\\\\;]+);key3=(?<key3>[^\\\\;]+);time=(?<time>[^;]+)$` 匹配这行自定义日志并捕获相关字段。
  - 该表达式使用命名捕获组（如 `(?<key1>…)`）把值赋给具体字段。
- **Time\_Key** 与 **Time\_Format**：指定时间戳所在的键及其格式，以保证时间处理正确。
- **Types**：为提取出来的字段指定数据类型，保证它们被正确处理（例如把 `key2` 当整数、`key3` 当浮点）。

#### 步骤 2：配置 Fluent Bit 使用自定义解析器

接下来配置 Fluent Bit 用这个自定义解析器处理日志。在 Fluent Bit 主配置文件（`fluent-bit.yaml`）里指定输入源，并把它链接到我们的自定义解析器。

```
pipeline:
  inputs:
    - name: tail
      path: /input/input.log
      refresh_interval: 1
      parser: custom_kv_parser
      read_from_head: true
      
  outputs:
    - name: stdout
      match: '*'

service:  
  parsers_file: /custom/parser.conf
```

- **INPUT**：指定 `tail` 输入插件从 `/var/log/custom_logs.log` 读取日志文件。
- **Parser**：把 `custom_kv_parser` 链接到该日志源，用于解析日志。

**OUTPUT**：把解析后的日志条目以 JSON 格式送到标准输出。

#### 步骤 3：运行 Fluent Bit

配置文件（`fluent-bit.conf` 和 `parsers.conf`）就绪后，就可以运行 Fluent Bit 开始处理日志了。

```
docker run \\
	-v $(pwd)/custom_parsers.conf:/custom/parser.conf \\
	-v $(pwd)/input.log:/input/input.log \\
	-v $(pwd)/fluent-bit.yaml:/fluent-bit/etc/fluent-bit.yaml \\
	-ti cr.fluentbit.io/fluent/fluent-bit:3.1 \\
	/fluent-bit/bin/fluent-bit -c /fluent-bit/etc/fluent-bit.yaml
```

#### 步骤 4：检查输出

Fluent Bit 会按自定义解析器的规则处理日志，并输出结构化 JSON 数据。预期结果如下：

### 输出

```
[0] tail.0: [[1724851324.000000000, {}], {"key1"=>"some_text", "key2"=>42, "key3"=>3.140000}]
[1] tail.0: [[1724851324.000000000, {}], {"key1"=>"some_text", "key2"=>42, "key3"=>3.140000}]
```

输出表明 Fluent Bit 成功解析了日志行，并把它组织成字段类型正确的 JSON 对象。这种自定义解析器的做法，让即便是非标准的日志格式也能被处理并转发出去。

> 💡 **译注**：为什么值得为「一个分号分隔的格式」专门写正则？因为解析器是整个管道里唯一知道「这行字符串的哪一段是什么」的地方，字段一旦被拆出来，后面的 filter（按 level 丢日志）、output（按字段做路由）、以及后端存储（按字段建索引）全都能直接用；反过来，如果解析留在后端做，你付的是按字节计的摄入费，还要在后端 CPU 上跑一遍正则。同理，`Types` 不是装饰：没有它，`key2` 会以字符串 `"42"` 落地，后端做数值比较、聚合、建索引时要么多一次转换，要么直接查不出来。

### 理解不同的解析器格式

日志本质上是字符串，其结构由所选格式定义。Fluent Bit 支持四种解析格式。配置自定义解析器时，你必须从这四种里选一种：

- [**JSON**](https://docs.fluentbit.io/manual/pipeline/parsers/json)：适合本身就是 JSON 字符串的日志。如果你的应用直接输出 JSON 日志，就用这种格式。

**配置示例：**

```
[PARSER]
    Name        docker
    Format      json
    Time_Key    time
    Time_Format %Y-%m-%dT%H:%M:%S %z
```

**示例日志条目：**

```
{"key1": 12345, "key2": "abc", "time": "2006-07-28T13:22:04Z"}
```

#### **处理后的内部表示：**

```
[1154103724, {"key1"=>12345, "key2"=>"abc"}]
```

- [**Regex**](https://docs.fluentbit.io/manual/pipeline/parsers/regular-expression)：用正则做模式匹配、从复杂日志中提取数据。这种格式让你能按自定义模式解读并转换日志字符串，我们大多数内置解析器与自定义解析器都用它。
- [**Logfmt**](https://docs.fluentbit.io/manual/pipeline/parsers/logfmt)：把日志表示为键值对，是结构化日志里简单高效的一种选择。

**配置示例：**

```
[PARSER]
    Name        logfmt
    Format      logfmt
```

**示例日志条目：**

```
key1=val1 key2=val2 key3
```

### 处理后的内部表示：

```
[1540936693, {"key1"=>"val1", "key2"=>"val2", "key3"=>true}]
```

[**LTSV（Labeled Tab-Separated Values）**](https://docs.fluentbit.io/manual/pipeline/parsers/ltsv)：与 Logfmt 类似，但用制表符分隔字段。对字段很多的日志尤其合适。

**Apache 访问日志的配置示例：**

```
[PARSER]
    Name        access_log_ltsv
    Format      ltsv
    Time_Key    time
    Time_Format [%d/%b/%Y:%H:%M:%S %z]
    Types       status:integer size:integer
```

**示例日志条目：**

```
host:127.0.0.1  ident:- user:-  time:[10/Jul/2018:13:27:05 +0200] req:GET / HTTP/1.1 status:200 size:16218 referer:<http://127.0.0.1/> ua:Mozilla/5.0 (X11; Fedora; Linux x86_64; rv:59.0) Gecko/20100101 Firefox/59.0
```

**处理后的内部表示：**

```
[1531222025.000000000, {"host"=>"127.0.0.1", "ident"=>"-", "user"=>"-", "req"=>"GET / HTTP/1.1", "status"=>200, "size"=>16218, "referer"=>"<http://127.0.0.1/>", "ua"=>"Mozilla/5.0 (X11; Fedora; Linux x86_64; rv:59.0) Gecko/20100101 Firefox/59.0"}]
```

## Fluent Bit 的解析与过滤

先做哪个：过滤还是解析？

在 Fluent Bit 里，解析通常发生在过滤之前。这是因为 filter 往往依赖解析器产出的结构化数据，来决定从日志流里包含什么、修改什么、排除什么。

解析之后，就可以应用 filter 进一步精炼日志：

- **删除不必要的字段**：丢掉后续分析用不到的字段。
- **丢弃特定日志级别**：只关注某些严重级别的日志，例如 ERROR 或 WARN。
- **用额外元数据丰富日志**：补充环境、主机名、区域等字段，为日志加上上下文。

例如，你可以用 `grep` filter 只保留特定级别的日志，再用 `record_modifier` filter 加一个 `env` 字段：

```
filters:
  - name: grep
    match: '*'
    regex:
      level: ^(ERROR|WARN|INFO)$

  - name: record_modifier
    match: '*'
    records:
      - env: production
```

这样日志被精炼成只含指定级别，并多了一个带上下文的 `env` 字段，对下游分析更有用。

## 最佳实践

- 从检查你的原始日志数据开始
- 能用内置解析器就用内置解析器
- 彻底测试自定义正则
- 需要时借助工具（[rubular.com](http://rubular.com/) / AI）
- 用 filter 降噪并为数据补充上下文

## 结论

借助 Fluent Bit 的解析能力，你可以把日志转化为可行动的洞察，驱动技术与业务决策。利用它的内置解析器与可定制解析器，你可以标准化多样的日志格式、降低数据量、优化可观测性管道。落实这些策略，就能跨过常见的日志挑战，实现更有效的监控与分析。

---

## 总结

- **解析是管道的分水岭**：解析之前，每个事件只是 `{"log": "<原始字符串>"}`；解析之后才有 `host`、`method`、`code`、`size` 这些可被 filter、路由和后端索引消费的字段。
- **三层手段按成本递增**：内置单行解析器（Apache/Nginx/Docker/Syslog）→ 内置多行解析器（Java/Python/Go/CRI/Docker）→ 自定义 regex。前两层零维护，第三层才需要你写正则并测边界。
- **多行解析解决的是「事件边界」问题**：栈追踪被逐行切开后，下游要么按 traceback 做昂贵的聚合，要么根本看不出这是一次失败；`multiline.parser` 让「起始行 + 续行」重新成为一个事件。
- **四种 `Format` 覆盖绝大多数场景**：`json` 适合本身结构化的输出，`logfmt` 与 `ltsv` 适合键值对日志，`regex` 是兜底；选错格式的代价是字段拆不出来或拆错。
- **`Types` 与 `Time_Key`/`Time_Format` 决定下游能不能用**：字符串 `"42"` 与整数 `42` 在后端的查询、聚合、索引行为不同，时间戳解析错则事件会落在错误的时间窗口里。
- 一句话概括：解析不是日志管道的前置杂务，而是把「一堆文本」变成「可观测性数据」的唯一一道工序。
