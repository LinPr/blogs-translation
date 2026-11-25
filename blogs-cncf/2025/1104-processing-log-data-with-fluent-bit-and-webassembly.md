# 用 Fluent Bit 与 WebAssembly 处理日志数据

> 原文标题：Processing log data with Fluent Bit and WebAssembly
> 原文链接：https://www.cncf.io/blog/2025/01/28/processing-log-data-with-fluent-bit-and-webassembly/
> 发布日期：2025-01-28

---

## 核心要点

- Fluent Bit 自带 **20 多个 filter** 覆盖常见转换场景，但内置 filter 只能改静态值；需要调用外部 API、做算术运算或写分支逻辑时，才轮到 WASM。
- Fluent Bit 的 WASM 插件把 `.wasm` 文件当 filter 加载，配置只有两个关键项：`WASM_Path` 指向编译产物，`Function_Name` 指定入口函数。
- 入口函数签名固定为 `(tag *uint8, tag_len uint, time_sec uint, time_nsec uint, record *uint8, record_len uint) *uint8`，记录以 JSON 字符串形式进出。
- 用 Go 写插件时，函数上必须有 `//export go_filter` 注释且注释名与函数名一致，`main()` 留空即可——它只是导出符号的载体。
- 编译命令随 TinyGo 版本分叉：**>= 0.33.0** 用 `tinygo build -target=wasi`，**< 0.33.0** 还要加 `-wasm-abi=generic`，产物是单个 `filter.wasm`。
- 示例用 5 个 `dummy` 输入喂入不同 IP，WASM filter 依据 `ipAddr` 算出 `region` 字段，运行 `cr.fluentbit.io/fluent/fluent-bit:3.1` 即可端到端验证。

## 导读

日志里能拿到的东西往往不够用：一台机器上跑着几十个 Pod，日志里有 IP 却没有地域，有容器 ID 却没有命名空间，排障时只能靠人脑拼接。这篇文章讲的是 Fluent Bit 在「内置 filter 不够用」之后的那条路——用 WebAssembly 写一个 filter：用 Go 写逻辑、用 TinyGo 编译成 WASI 模块、在 `[FILTER]` 段里加载。全文是一条完整可复现的实操链路，从 Go 源码、编译命令、五段 `dummy` 输入配置一直写到 `docker run`。读完你得到的不只是一个 IP 转地域的例子，而是一套「任意自定义流内逻辑」的模板：任何能写成函数的东西，都可以挂到日志管道上。

---

*本文原发表于 [Chronosphere 博客](https://chronosphere.io/learn/fluent-bit-and-webassembly/)，作者 Sharad Regoti*

*了解 WASM 如何扩展 Fluent Bit 的处理能力，让用户实现自定义逻辑与功能。*

[Fluent Bit](https://docs.chronosphere.io/pipeline-data/route/plugins/source-plugins/fluent-bit) 有 [20 多个 filter](https://docs.fluentbit.io/manual/pipeline/filters)，可以开箱即用地做数据转换。这些内置 filter 覆盖了大量场景，让开发者在把数据路由到后端之前就能方便地完成转换。

除了内置 filter，Fluent Bit 还允许开发者针对定制场景写一个新的 C 插件，或者用 Lua 做处理。C 插件和 Lua 都能交付定制逻辑，但都带着「要再学一门语言」的额外摩擦。于是有了新的 [Fluent Bit 插件](https://docs.chronosphere.io/pipeline-data/route/plugins/source-plugins/fluent-bit)：WebAssembly（WASM）。

过去几年 WASM 受到大量关注，因为它承诺更快的代码、更好的跨平台兼容性和更高的安全性。WASM 的做法是：让你用自己选的语言（Go、Rust、C++ [以及其他](https://webassembly.org/getting-started/developers-guide/)）写代码，同时保留汇编级的速度与灵活性。Fluent Bit 的 WebAssembly 插件让你能把这种极致灵活性与高速、可扩展的数据处理架构结合起来。

本文讲 [WASM](https://webassembly.org/) 如何扩展 Fluent Bit 的处理能力，让用户实现自定义逻辑与功能。借助 [WASM](https://webassembly.org/)，Fluent Bit 能覆盖一大批独特而复杂的场景。

## 在流内富化日志数据，缩短平均检测时间（MTTD）

在企业环境里，日志往往包含需要立即处置的关键信息。但在云优先、云原生的世界里，可能有数百个应用在分布式环境中产生数据，定位问题来源变得困难。

这正是日志富化能帮上忙的地方。一个常见场景是 Kubernetes 日志：日志可能分散在集群中任意数量的节点上，如果一个应用在集群里跑了 15 个实例，想精确定位问题会变得极其困难。

用 [Fluent Bit](https://chronosphere.io/fluent-bit/)，我们可以在收集日志的同时用它富化数据，比如补上地理信息与位置。给出命名空间、Pod 和容器 ID，就能更好地排障与定位。

Fluent Bit 也提供了用于富化的 filter，可以增删字段或修改字段的静态值，例如 [Expect](https://docs.fluentbit.io/manual/pipeline/filters/expect)、[Grep](https://docs.fluentbit.io/manual/pipeline/filters/grep)、[Record Modifier](https://docs.fluentbit.io/manual/pipeline/filters/record-modifier) 和 [Modify](https://docs.fluentbit.io/manual/pipeline/filters/modify) filter。但这些 filter 只支持修改静态值。

越来越多的场景要求做得比改静态值更多，比如调用第三方数据源，或者依据动态数据、新数据补上下文。这就是 WASM 的用武之地：WASM 支持从 API 取值、支持在运行时做计算。有了 WASM，你可以把编程语句直接写进处理管道。

[**Fluent Bit WASM 插件**](https://docs.fluentbit.io/manual/pipeline/filters/wasm) 可以创建一个包含逻辑与算术运算、跨越多个表达式的 filter——也就是我们平常编程时用的那些能力。

下面就从这个场景出发，动手写一个给 Fluent Bit 用的 WASM 程序。

下图是这个 filter 在管道中的位置：

{{< figure src="/images/posts/cncf/1104-processing-log-data-with-fluent-bit-and-webassembly/01-pipeline.svg"
    caption="记录被 input 采集后进入 wasm filter，go_filter 就地改写 JSON 并返回新记录，再交给 output 落地。" >}}

## 准备工作

- **Docker：** 用于运行 Fluent Bit
- **Golang（1.17 / 1.18）：** WASM 插件将用 Golang 编写
- [**Tinygo（v0.24.0 或更高版本）**](https://tinygo.org/getting-started/install/)**：** 用于构建 WASM 程序
- **熟悉 Fluent Bit 概念：** 例如 inputs、outputs、parsers 和 filters
  - 不熟悉的话，请参考[**官方文档**](https://docs.fluentbit.io/manual/concepts/data-pipeline)。

## 编写 WASM 程序

这个场景里，我们要用日志中已有的位置数据来富化日志。具体来说，应用产生的日志里已经包含 `IpAddr` 字段，我们要基于这个字段计算并添加一个 `region` 字段（例如 America/Asia）。

在 Fluent Bit 里执行 WASM 插件没有额外要求。我们需要用一门能编译到 WASM 的语言写程序，这里选 golang。

```
package main

import (
    "fmt"
    "net"
    "strings"
    "unsafe"

    "github.com/valyala/fastjson"
)

//export go_filter
func go_filter(tag *uint8, tag_len uint, time_sec uint, time_nsec uint, record *uint8, record_len uint) *uint8 {

    brecord := unsafe.Slice(record, record_len)

    br := string(brecord)

    var p fastjson.Parser
    value, err := p.Parse(br)
    if err != nil {
        fmt.Println(err)
        return nil
    }
    obj, err := value.Object()
    if err != nil {
        fmt.Println(err)
        return nil
    }

    var ar fastjson.Arena

    var ipAddr string

    if obj.Get("ipAddr") != nil {
        ipAddr = obj.Get("ipAddr").String()
    }

    ipAddrTrimmed := strings.Trim(ipAddr, `"`)
    fr, err := getRegion(ipAddrTrimmed)
    if err != nil {
        obj.Set("region", ar.NewString("unknown"))
    } else {
        obj.Set("region", ar.NewString(fr))
    }

    s := obj.String()
    s += string(rune(0)) // Note: explicit null terminator.
    rv := []byte(s)

    return &rv[0]
}

// Continent represents a continent and its IP range
type Continent struct {
    Name  string
    Start uint32
    End   uint32
}

// Function to convert an IPv4 address to a 32-bit integer
func ipToUint32(ip net.IP) uint32 {
    ip = ip.To4()
    return uint32(ip[0])<<24 + uint32(ip[1])<<16 + uint32(ip[2])<<8 + uint32(ip[3])
}

// Function to determine the continent for a given IP address
func getRegion(ipStr string) (string, error) {
    // List of continents
    continents := []Continent{
        {"Africa", 0, 613566758},                  // ~1/7th of the total range
        {"Asia", 613566759, 1227133516},           // ~1/7th of the total range
        {"Europe", 1227133517, 1840700274},        // ~1/7th of the total range
        {"North America", 1840700275, 2454267032}, // ~1/7th of the total range
        {"Australia", 2454267033, 3067833790},     // ~1/7th of the total range
        {"South America", 3067833791, 3681400548}, // ~1/7th of the total range
        {"Antarctica", 3681400549, 4294967295},    // ~1/7th of the total range
    }

    ip := net.ParseIP(ipStr)
    if ip == nil {
        return "", fmt.Errorf("invalid IP address")
    }

    ipInt := ipToUint32(ip)

    for _, continent := range continents {
        if ipInt >= continent.Start && ipInt <= continent.End {
            return continent.Name, nil
        }
    }
    return "", fmt.Errorf("IP address not in any continent range")
}

func main() {}
```

### 程序说明

1. 核心逻辑写在 `go_filter` 函数里。这个函数名后面在配置 WASM 插件时也要用到。
2. WASM 插件必须使用下面这个函数签名。

```
//export go_filter
func go_filter(tag *uint8, tag_len uint, time_sec uint, time_nsec uint, record *uint8, record_len uint) *uint8
```

**注意：** 函数上的 `//export go_filter` 注释是必须的，而且要与函数名一致。

3. 通过函数参数，我们能拿到原始**日志记录、tag 和时间戳**。下面是一个日志记录示例：

```
{
    "log": "2023-10-02T06:52:52.843524746Z stdout F 122.30.117.241 - - [02/Oct/2023:06:52:23 +0000] GET /vortals HTTP/1.0 204 12615",
    "ipAddr": "3.7.65.195"
}
```

4. **处理记录**：
   - 参数 **`record`** 是 byte slice 类型，里面应该装着一段 JSON 字符串，先把它转成 Go 的 string。
   - 再用 **`fastjson`** 包解析这个字符串。
5. **确定 `region`**：
   - `getRegion` 函数接收字符串形式的 IP 地址，解析后转成整数，再依据预定义的 IP 段判断它属于哪个区域。如果 IP 无效或不在任何区间内，返回错误。
6. **修改并返回**：
   - 把算出的 **`region`** 加进原始 JSON。修改后的记录长这样：

```
{
    "log": "2023-10-02T06:52:52.843524746Z stdout F 122.30.117.241 - - [02/Oct/2023:06:52:23 +0000] GET /vortals HTTP/1.0 204 12615",
    "ipAddr": "3.7.65.194",
    // 👇 New field added by WASM plugin
    "region": "Asia"
}
```

- 然后函数把修改后的 JSON 字符串转回 byte slice，并返回指向首字节的指针。
- 注意：转回 byte slice 之前，字符串末尾显式加了一个 null 终止符。这是为了与读取该输出的系统（可能是某个 C/C++ 框架）兼容。

7. **`main`** 函数是空的，因为这里的主角（**`go_filter`**）是要导出给插件调用的。

关于编写 WASM 插件的更多信息，见[官方文档](https://docs.fluentbit.io/manual/development/wasm-filter-plugins)。

> 💡 **译注**：为什么返回的是「指向首字节的指针」而不是一个 Go 的字符串或切片？因为 WASM 模块与宿主（Fluent Bit，C 写的）之间只认同一条极窄的 ABI：宿主把记录的内存地址和长度传进来，插件返回另一块内存的起始地址，宿主自己按 C 字符串的方式去读。Go 的 string/slice 头在跨语言边界时不是可移植的约定，所以这里用 `unsafe.Slice` 把裸指针包成切片、返回时取 `&rv[0]`，并手动补 `\0`——否则宿主可能一直读到越界内存才遇到「字符串结束」。这也解释了为什么 `rv` 必须逃逸到堆上：它得活过这次函数调用。

### 编译 WASM 程序的步骤

1. 用下面的命令初始化一个新的 Golang 项目

```
mkdir go-filter && go mod init go-filter
```

2. 把上面的 Golang 程序复制到名为 **`filter.go`** 的文件里
3. filter 程序写好了，用 **`tinygo`** 编译它

```
# Use the below command for tinygo version >= 0.33.0
tinygo build -target=wasi -o filter.wasm filter.go

# Use the below command for tinygo version < 0.33.0
tinygo build -wasm-abi=generic -target=wasi -o filter.wasm filter.go
```

4. 它会产出一个名为 **`filter.wasm`** 的文件。Fluent Bit 用这个编译好的 WASM 文件来执行插件。

下图是这条构建链：

{{< figure src="/images/posts/cncf/1104-processing-log-data-with-fluent-bit-and-webassembly/02-build-chain.svg"
    caption="Go 源码经 TinyGo 编译成 WASI 模块，运行时 Fluent Bit 只需挂载 .wasm 文件并按路径加载，不依赖 Go 工具链。" >}}

## 配置 Fluent Bit 使用 WASM 插件

这个场景对应的 Fluent Bit 配置如下：

```
[INPUT]
    Name             dummy
    Dummy            {"ipAddr":"41.0.0.1","log": "2023-08-11 19:56:44 W3SVC1 WIN-PC1 ::1 GET / - 80 ::1 Mozilla/5.0+(Windows+NT+10.0;+Win64;+x64)+AppleWebKit/537.36+(KHTML,+like+Gecko)+Chrome/115.0.0.0+Safari/537.36+Edg/115.0.1901.200 - - localhost 304 142 756 1078 -"}
    Tag              dummy

[INPUT]
    Name             dummy
    Dummy            {"ipAddr":"114.0.0.1","log": "2023-08-11 19:56:44 W3SVC1 WIN-PC1 ::1 GET / - 80 ::1 Mozilla/5.0+(Windows+NT+10.0;+Win64;+x64)+AppleWebKit/537.36+(KHTML,+like+Gecko)+Chrome/115.0.0.0+Safari/537.36+Edg/115.0.1901.200 - - localhost 304 142 756 1078 -"}
    Tag              dummy

[INPUT]
    Name             dummy
    Dummy            {"ipAddr":"185.0.0.1","log": "2023-08-11 19:56:44 W3SVC1 WIN-PC1 ::1 GET / - 80 ::1 Mozilla/5.0+(Windows+NT+10.0;+Win64;+x64)+AppleWebKit/537.36+(KHTML,+like+Gecko)+Chrome/115.0.0.0+Safari/537.36+Edg/115.0.1901.200 - - localhost 304 142 756 1078 -"}
    Tag              dummy

[INPUT]
    Name             dummy
    Dummy            {"ipAddr":"3.7.65.196","log": "2023-08-11 19:56:44 W3SVC1 WIN-PC1 ::1 GET / - 80 ::1 Mozilla/5.0+(Windows+NT+10.0;+Win64;+x64)+AppleWebKit/537.36+(KHTML,+like+Gecko)+Chrome/115.0.0.0+Safari/537.36+Edg/115.0.1901.200 - - localhost 304 142 756 1078 -"}
    Tag              dummy

[INPUT]
    Name             dummy
    Dummy            {"ipAddr":"196.0.0.1","log": "2023-08-11 19:56:44 W3SVC1 WIN-PC1 ::1 GET / - 80 ::1 Mozilla/5.0+(Windows+NT+10.0;+Win64;+x64)+AppleWebKit/537.36+(KHTML,+like+Gecko)+Chrome/115.0.0.0+Safari/537.36+Edg/115.0.1901.200 - - localhost 304 142 756 1078 -"}
    Tag              dummy

[FILTER]
    Name             wasm
    match            dummy
    WASM_Path        /fluent-bit/etc/filter.wasm
    Function_Name    go_filter

[OUTPUT]
    name             stdout
    match            dummy
```

逐段拆解上面的配置：

### Input 段

每个 `[INPUT]` 段指定一个输入插件的配置。这份配置里有五个 dummy 输入插件，各自生成带不同 IP 地址的日志数据。

```
[INPUT]
    Name             dummy
    Dummy            {"ipAddr":"41.0.0.1","log": "2023-08-11 19:56:44 W3SVC1 WIN-PC1 ::1 GET / - 80 ::1 Mozilla/5.0+(Windows+NT+10.0;+Win64;+x64)+AppleWebKit/537.36+(KHTML,+like+Gecko)+Chrome/115.0.0.0+Safari/537.36+Edg/115.0.1901.200 - - localhost 304 142 756 1078 -"}
    Tag              dummy
```

- **Name：** 指定输入插件名称（`dummy`）。
- **Dummy：** 提供该插件要生成的 dummy 数据。
- **Tag：** 给这个输入打上 tag（`dummy`），用于把它匹配到对应的 filter 与 output。

关于 **`dummy`** 插件的更多信息，见[**官方文档**](https://docs.fluentbit.io/manual/pipeline/inputs/dummy)。

### Filter 段

`[FILTER]` 段指定一个 filter 插件的配置。这份配置里只有一个 filter，用的是 `WASM` 插件。该插件选中所有匹配 tag **`dummy`** 的日志，并应用前面讲过的自定义处理规则。

```
[FILTER]
    Name             wasm
    match            dummy
    WASM_Path        /fluent-bit/etc/filter.wasm
    Function_Name    go_filter
```

- **Name：** 指定 filter 插件名称（`wasm`）。
- **match：** 匹配 tag（`dummy`），把该 filter 应用到打了 `dummy` 标签的输入数据上。
- **WASM_Path：** 包含 filter 逻辑的 WebAssembly（Wasm）文件路径。
- **Function_Name：** WASM 模块中要执行的函数（`go_filter`）。

关于 **`WASM`** 插件的更多信息，见[**官方文档**](https://docs.fluentbit.io/manual/pipeline/filters/wasm)。

### Output 段

`[OUTPUT]` 段指定一个输出插件的配置。这份配置里只有一个输出插件，把日志重定向到 Fluent Bit 的 stdout。

**注意：** 这里只为演示——实际场景中我们会把它发到 S3、Elasticsearch 或其他目的地。

```
[OUTPUT]
    name             stdout
    match            dummy
```

- **name：** 指定输出插件名称（`stdout`）。
- **match：** 匹配 tag（`dummy`），把过滤后、打了 `dummy` 标签的数据发到 stdout。

关于 **`stdout`** 插件的更多信息，见[**官方文档**](https://docs.fluentbit.io/manual/pipeline/outputs/standard-output)。

### 配置 Fluent Bit 的步骤

1. **创建配置文件**：新建一个名为 `fluent-bit.conf` 的文件，内容如下

```
[INPUT]
    Name             dummy
    Dummy            {"ipAddr":"41.0.0.1","log": "2023-08-11 19:56:44 W3SVC1 WIN-PC1 ::1 GET / - 80 ::1 Mozilla/5.0+(Windows+NT+10.0;+Win64;+x64)+AppleWebKit/537.36+(KHTML,+like+Gecko)+Chrome/115.0.0.0+Safari/537.36+Edg/115.0.1901.200 - - localhost 304 142 756 1078 -"}
    Tag              dummy

[INPUT]
    Name             dummy
    Dummy            {"ipAddr":"114.0.0.1","log": "2023-08-11 19:56:44 W3SVC1 WIN-PC1 ::1 GET / - 80 ::1 Mozilla/5.0+(Windows+NT+10.0;+Win64;+x64)+AppleWebKit/537.36+(KHTML,+like+Gecko)+Chrome/115.0.0.0+Safari/537.36+Edg/115.0.1901.200 - - localhost 304 142 756 1078 -"}
    Tag              dummy

[INPUT]
    Name             dummy
    Dummy            {"ipAddr":"185.0.0.1","log": "2023-08-11 19:56:44 W3SVC1 WIN-PC1 ::1 GET / - 80 ::1 Mozilla/5.0+(Windows+NT+10.0;+Win64;+x64)+AppleWebKit/537.36+(KHTML,+like+Gecko)+Chrome/115.0.0.0+Safari/537.36+Edg/115.0.1901.200 - - localhost 304 142 756 1078 -"}
    Tag              dummy

[INPUT]
    Name             dummy
    Dummy            {"ipAddr":"3.7.65.196","log": "2023-08-11 19:56:44 W3SVC1 WIN-PC1 ::1 GET / - 80 ::1 Mozilla/5.0+(Windows+NT+10.0;+Win64;+x64)+AppleWebKit/537.36+(KHTML,+like+Gecko)+Chrome/115.0.0.0+Safari/537.36+Edg/115.0.1901.200 - - localhost 304 142 756 1078 -"}
    Tag              dummy

[INPUT]
    Name             dummy
    Dummy            {"ipAddr":"196.0.0.1","log": "2023-08-11 19:56:44 W3SVC1 WIN-PC1 ::1 GET / - 80 ::1 Mozilla/5.0+(Windows+NT+10.0;+Win64;+x64)+AppleWebKit/537.36+(KHTML,+like+Gecko)+Chrome/115.0.0.0+Safari/537.36+Edg/115.0.1901.200 - - localhost 304 142 756 1078 -"}
    Tag              dummy

[FILTER]
    Name             wasm
    match            dummy
    WASM_Path        /fluent-bit/etc/filter.wasm
    Function_Name    go_filter

[OUTPUT]
    name             stdout
    match            dummy
```

2. **覆盖默认配置**

执行下面的命令在 docker 容器里运行 Fluent Bit，请确保 `filter.wasm` 二进制就在你执行命令的当前目录下。

```
docker run \\
  -v $(pwd)/filter.wasm:/fluent-bit/etc/filter.wasm \\
  -v $(pwd)/fluent-bit.conf:/fluent-bit/etc/fluent-bit.conf \\
  -ti cr.fluentbit.io/fluent/fluent-bit:3.1 \\
  /fluent-bit/bin/fluent-bit \\
  -c /fluent-bit/etc/fluent-bit.conf
```

3. **验证 Fluent Bit 日志**

Fluent Bit 容器会输出日志，你应该能看到如下图所示的、被修改过的 region。

想以编程方式验证插件结果，可以用 Expect filter，详见[校验数据与结构](https://docs.fluentbit.io/manual/local-testing/validating-your-data-and-structure)。

## 结语

本文考察了如何用 Fluent Bit 和 WASM，基于日志中已有的位置数据来富化日志。

WASM 插件只是 Fluent Bit 处理数据的一种选择。如果你想进一步了解 Fluent Bit 处理与转换流式数据的能力，推荐以下资源：

- "[Fluent Bit: Advanced Processing](https://www.youtube.com/watch?v=-gQ1111ONhU)" —— 这场点播 webinar 介绍如何用 Fluent Bit 做处理，并演示了日志数据脱敏、削减、富化和打标签的最佳实践与真实案例。
- "[Creating custom processing rules for Fluent Bit with Lua](https://chronosphere.io/learn/custom-processing-rules-for-fluent-bit-with-lua/)" —— 除了支持 WASM，Fluent Bit 也支持用 Lua 写自定义脚本。这篇教程带你逐步走完几个例子。

想了解更多，请访问 [The Fluent Bit Academy](https://chronosphere.io/fluent-bit-academy/)，那里汇集了 Fluent Bit 各方面的最佳实践与操作指南。

---

## 总结

- **WASM 补的是「动态逻辑」这块空白**：Expect、Grep、Record Modifier、Modify 这些 filter 只能改静态值，一旦要查表、调外部 API、做算术或写分支，就得写 WASM（或 C 插件、Lua）。
- **插件契约极简，反而是它好用的原因**：固定函数签名 + JSON 字符串进出 + 返回裸指针，没有复杂的序列化要求；代价是内存与 `\0` 终止符这类细节要自己负责，`unsafe` 用错就是崩溃或脏数据。
- **编译是唯一有版本坑的环节**：`tinygo < 0.33.0` 必须带 `-wasm-abi=generic`，否则加载时会报 ABI 不匹配；产物是单文件，部署只需挂载 `.wasm`，不必在运行环境装 Go。
- **配置面很小**：`[FILTER]` 里 `Name wasm` + `WASM_Path` + `Function_Name` 三行就够，`match` 决定作用范围——这也意味着性能问题通常来自被匹配的数据量，而不是插件本身。
- **示例里的 IP→区域映射是演示逻辑**：它把 IPv4 空间七等分当「大洲」，真实场景应换成 GeoIP 数据库或第三方接口；但换掉 `getRegion` 的实现并不影响管道其余部分，这正是把逻辑放进 WASM 的价值——改逻辑不必改 Fluent Bit 本身。
