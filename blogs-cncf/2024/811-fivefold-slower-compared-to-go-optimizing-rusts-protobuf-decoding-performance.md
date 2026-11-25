# 比 Go 慢五倍？优化 Rust 的 protobuf 解码性能

> 原文标题：Fivefold slower compared to Go? Optimizing Rust’s protobuf decoding performance
> 原文链接：https://www.cncf.io/blog/2024/05/09/fivefold-slower-compared-to-go-optimizing-rusts-protobuf-decoding-performance/
> 发布日期：2024-05-09

---

## 核心要点

- GreptimeDB v0.7 优化写入性能时发现：用 PROST 解析 Prometheus 协议的 Protobuf 请求，CPU 时间占总量的 **12%**，而 Go 实现的 VictoriaMetrics 同类解析只占 **5%**。
- 同一份含 **10,000 条时间线**的 `WriteRequest`，Rust 基线需 **7.3 ms**，VictoriaMetrics 只需 **1.2 ms**，相差约 6 倍。
- 复用外层结构体几乎无效（7.3 → 7.16 ms），真正的大头在内层 `Vec` 被 `clear` 导致的 drop；改用 `RepeatedField` 后直接降到 **2.70 ms**，为基线的 36%。
- 把 `Label` 的 `String` 换成 `Bytes` 追求零拷贝反而**退化**到 3.43 ms——PROST 在 `BytesAdapter` 与 `Buf` 两个 trait 之间转了一圈，多拷贝了一次。
- 特化泛型参数消掉这次多余拷贝回到 2.76 ms；最后用 `unsafe` 的 `split_to` 绕开 `Bytes` 引用计数，最终 **1.62 ms**，只比 Go 慢 **33.3%**。
- 结论是「零成本抽象」不总成立；`unsafe` 方案能成立的前提是**输入缓冲区的生命周期确定长于解析结果**，因此不具备普适性。

## 导读

这篇文章记录了一次极端针对性的性能优化：一个时序数据库在写入路径上用 Rust 解析 Prometheus 的 `WriteRequest`，发现自己比 Go 同行慢了五倍，于是沿着火焰图一路往下挖。有意思的不是最终数字，而是中间那次「用了更先进的手段反而更慢」的失败——它把 Rust 生态里两个抽象层的适配成本暴露得非常清楚：`Bytes` 用引用计数换生命周期自由，代价是每次切片都在记账；PROST 为了同时支持 `Vec<u8>` 和 `Bytes`，在 trait 转换上多走了一趟。作者最后妥协性地用了 `unsafe`，但也明确说了这不是通用解法。对写 Rust 服务端、尤其是处理高频二进制协议的人来说，这是一份很好的「抽象成本账单」。

---

### *在优化 GreptimeDB v0.7 的写性能时，我们发现用 Prometheus 协议解析 Protobuf 数据所花的时间，比用 Go 实现的同类产品多了将近五倍。这促使我们考虑优化协议层的开销。本文介绍 GreptimeDB 团队为降低 Protobuf 反序列化开销尝试过的几种方法。*

## 背景

在优化 GreptimeDB v0.7 的写性能时，我们通过火焰图发现，解析 Prometheus 写请求消耗的 CPU 时间约占总量的 12%。相比之下，用 Go 实现的 VictoriaMetrics 在协议解析上只花约 5% 的 CPU 时间。这迫使我们开始考虑优化协议转换层的开销。

为简化讨论，所有测试代码都放在 GitHub 仓库 <https://github.com/v0y4g3r/prom-write-request-bench> 中。

```bash
git clone https://github.com/v0y4g3r/prom-write-request-bench 
cd prom-write-request-bench
export PROJECT_ROOT=$(pwd)
```

## 优化步骤

### 第 1 步：复现

首先，用一个最小可复现的 benchmark 建立基线。对应分支：

```bash
git checkout step1/reproduce
```

Rust 侧的 benchmark 代码（`benches/prom_decode.rs`）：

```rust
fn bench_decode_prom_request(c: &mut Criterion) {
    let mut d = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"));
    d.push("assets");
    d.push("1709380533560664458.data");
    let data = Bytes::from(std::fs::read(d).unwrap());
    let mut request_pooled = WriteRequest::default();
    c.benchmark_group("decode")
        .bench_function("write_request", |b| {
            b.iter(|| {
                let mut request = WriteRequest::default();
                let data = data.clone();
                request.merge(data).unwrap();
            });
        });
}
```

多次运行 benchmark 命令：

```bash
cargo bench -- decode/write_request
```

得到基线结果：

```
decode/write_request
time:   [7.3174 ms 7.3274 ms 7.3380 ms]
change: [+128.55% +129.11% +129.65%] (p = 0.00 < 0.05)
```

在当前目录下拉取 VictoriaMetrics 代码，建立 Go 性能测试环境：

```bash
git clone  https://github.com/VictoriaMetrics/VictoriaMetrics
cd VictoriaMetrics
cat <<EOF > ./lib/prompb/prom_decode_bench_test.go
package prompb

import (
        "io/ioutil"
        "testing"
)

func BenchmarkDecodeWriteRequest(b *testing.B) {
        data, _ := ioutil.ReadFile("${PROJECT_ROOT}/assets/1709380533560664458.data")
        wr := &WriteRequest{}
        for n := 0; n < b.N; n++ {
                b.StartTimer()
                wr.Reset()
                err := wr.UnmarshalProtobuf(data)
                if err != nil {
                        panic("failed to unmarshall")
                }
                b.StopTimer()
        }
}
EOF

go test github.com/VictoriaMetrics/VictoriaMetrics/lib/prompb --bench BenchmarkDecodeWriteRequest
```

> 数据文件路径指向 `prom-write-request-bench` 仓库 `assets` 目录下的 `1709380533560664458.data` 文件。

输出如下：

```
goos: linux
goarch: amd64
pkg: github.com/VictoriaMetrics/VictoriaMetrics/lib/prompb
cpu: AMD Ryzen 7 7735HS with Radeon Graphics
BenchmarkDecodeWriteRequest-16               961           1196101 ns/op
PASS
ok      github.com/VictoriaMetrics/VictoriaMetrics/lib/prompb   1.328s
```

可以看到，Rust 解析一个含 10,000 条时间线的 Prometheus 写请求大约要 7.3 ms，而 VictoriaMetrics 的 Go 版本只需 1.2 ms，仅为 Rust 版本耗时的 1/6。

**注意**：你可能会注意到，尽管做了下面所有这些努力，Go 版本仍然优于 Rust 版本。这是代码可维护性与性能之间的权衡。如果我们把所有 `Bytes` 换成 `&[u8]`，Rust 版本可以达到同样的性能。另外值得一提的是，VictoriaMetrics 团队在优化 Protobuf 性能上投入了很大精力，用了对象池之类的技术，他们甚至自己写了 [easyproto](https://github.com/VictoriaMetrics/easyproto) 来替代官方 Protobuf 实现。

到这里，你可能已经很快看出问题了：**在 Go 版本中，每次反序列化都复用同一个 WriteRequest 结构，只在反序列化前做一次 reset 以避免数据污染。而 Rust 每次反序列化都新建一个结构体。**

这是 VictoriaMetrics 为写性能做的优化之一：VictoriaMetrics 在写路径上大量使用池化技术（比如 `sync.Pool`）来降低垃圾回收的成本。如果 Go 版本也像 Rust 一样每次反序列化都新建结构体，那么耗时将增加到约 10 ms，比前面提到的 Rust 结果还差。

那么，Rust 版本能不能也用类似的池化技术？我们可以做个简单实验：`pooled_write_request`。

测试逻辑与 Go 版本类似：

```rust
let mut request_pooled = WriteRequest::default();
c.bench_function("pooled_write_request", |b| {
    b.iter(|| {
        let data = data.clone();
        request_pooled.clear();
        request_pooled.merge(data).unwrap();
    });
});
```

执行：

```bash
cargo bench -- decode/pooled_write_request
```

结果如下：

```
decode/pooled_write_request
time:   [7.1445 ms 7.1645 ms 7.1883 ms]
```

看起来并没有明显的性能提升。那这是为什么？

目前的性能回顾：

- Rust 基线耗时：7.3 ms
- Go 解析耗时：1.2 ms
- Rust 当前耗时：7.1 ms

### 第 2 步：RepeatedField

对应分支：

```bash
git checkout step2/repeated_field
```

为了回答上面的问题，我们先看看 Prometheus 的 [WriteRequest](https://github.com/prometheus/prometheus/blob/main/prompb/remote.proto#L22-L28) 的数据结构：

`WriteRequest` 里包含一个 `TimeSeries` 的 vector，而每个 `TimeSeries` 又持有 `Label`、`Sample` 和 `Exemplar` 的 vector。如果我们只复用最外层的 WriteRequest，那么每次清空它时，Labels、Samples、Exemplars 的 vector 也会被一起清空，于是我们没能复用内层结构体。

Go 是怎么做的？来看 [WriteRequest 的 Reset 方法](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/c005245741fc3d7d744f258959be2a5ae388f8ec/lib/prompb/prompb.go#L19-L37)：

```
wr.Timeseries = tss[:0]
```

Go 版本并没有把 TimeSeries 字段设为 nil，而是设为空切片。这意味着切片内原有的元素仍然被保留、不会被垃圾回收（只是 len 字段被设为 0），因此 Go 的对象复用机制能有效避免反复的内存分配。

Rust 能采用类似的机制吗？

这里就要提到 Rust 生态中另一个流行的 Protobuf 库 rust-protobuf v2.x 里的 [RepeatedField](https://docs.rs/protobuf/2.28.0/protobuf/struct.RepeatedField.html) 机制了。

它的设计目的是通过手工维护 `vec` 和 `len` 两个字段，来避免 `Vec::clear` 带来的 drop 开销。清空时它只把 `len` 设为 0，而不调用 `vec` 的 clear，从而保证 `vec` 里的元素、以及这些元素内部的 `vec` 都不会被 drop。

那么问题来了：怎么把 RepeatedField 机制集成进 PROST？显然 PROST 没有类似的配置项，所以我们只能手工展开 PROST 过程宏生成的代码。

在这个过程中我们发现，有些字段在写入流程中其实用不到，可以跳过。

```bash
cargo bench -- decode/pooled_write_request
```

```
decode/pooled_write_request
time:   [2.6941 ms 2.7004 ms 2.7068 ms]
change: [-66.969% -66.417% -65.965%] (p = 0.00 < 0.05)
Performance has improved.
```

哇！借助 `RepeatedField` 机制，我们成功把处理时间降到了原来的约 36%。

但还能不能进一步降低？Go 的代码里还有什么可学的？

> 值得一提的是，由于 `RepeatedField` 不如 `Vec` 好用，[rust-protobuf 3.x 版本已经把它移除了](https://github.com/stepancheg/rust-protobuf/issues/518#issuecomment-751870333)。不过[作者也提到](https://github.com/stepancheg/rust-protobuf/issues/503#issuecomment-1030822294)，未来可能会提供一个把 `RepeatedField` 加回来的选项。

目前的性能回顾：

- Rust 基线耗时：7.3 ms
- Go 解析耗时：1.2 ms
- Rust 当前耗时：2.7 ms

### 第 3 步：String 还是 Bytes？

对应分支：

```bash
git checkout step3/bytes
```

在 Go 里，string 只是对 `[]byte` 的一层简单封装，反序列化一个 string 字段只需把原始缓冲区的指针和长度赋给该字段。而 Rust 的 PROST 在反序列化 `String` 类型字段时，需要把数据从原始缓冲区拷贝进 `String`，以确保反序列化结构体的生命周期独立于原始缓冲区。这就引入了额外的数据拷贝开销。

那么我们能否把 Label 的字段从 `String` 改成 `Bytes`？我记得 [`PROST_build` 里有一个 `Config::bytes` 选项](https://docs.rs/prost-build/latest/prost_build/struct.Config.html#method.bytes)。在那个 PROST PR 中，增加了把 `bytes` 类型字段生成为 `Bytes`（而不是默认的 `Vec<u8>`）的支持，从而实现零拷贝解析。

我们同样可以把 `Label` 的 `name` 和 `value` 字段类型改成 `Bytes`。好处是省掉了拷贝，但问题也很清楚：在需要使用 `Label` 的地方，仍然得把 `Bytes` 转成 `String`。在这个转换步骤里，我们可以选择用 `String::from_utf8_unchecked` 跳过字符串合法性检查，以进一步提升性能。

当然，如果 GreptimeDB 实例暴露在公网上，这样的操作显然是不安全的。因此我们在 [#3435](https://github.com/GreptimeTeam/greptimedb/issues/3435) 中提到需要增加一个严格模式来校验字符串的合法性。

改完 `Label::name` 和 `Label::value` 的类型后，我们再次运行测试：

```bash
cargo bench -- decode/pooled_write_request
```

结果如下：

```
decode/pooled_write_request
time:   [3.4295 ms 3.4315 ms 3.4336 ms]
change: [+26.763% +27.076% +27.383%] (p = 0.00 < 0.05)
Performance has regressed.
```

等等。为什么性能反而更差了？我们生成火焰图来更好地理解底层问题。

很明显，大部分 CPU 时间花在了 `copy_to_bytes` 上。从 [PROST 解析 Bytes 字段的代码](https://github.com/tokio-rs/prost/blob/v0.12.4/src/encoding.rs#L989)可以看到：

```rust
pub fn merge<A, B>(
    wire_type: WireType,
    value: &mut A,
    buf: &mut B,
    _ctx: DecodeContext,
) -> Result<(), DecodeError>
where
    A: BytesAdapter,
    B: Buf,
{
    check_wire_type(WireType::LengthDelimited, wire_type)?;
    let len = decode_varint(buf)?;
    if len > buf.remaining() as u64 {
        return Err(DecodeError::new("buffer underflow"));
    }
    let len = len as usize;
    //...
    value.replace_with(buf.copy_to_bytes(len));
    Ok(())
}
```

[当 `value` 变量的类型是 `Bytes` 时，`value.replace_with` 调用会再次触发 `copy_to_bytes`。](https://github.com/tokio-rs/prost/blob/v0.12.4/src/encoding.rs#L912)

```rust
impl sealed::BytesAdapter for Bytes {
    fn replace_with<B>(&mut self, mut buf: B)
    where
        B: Buf,
    {
        *self = buf.copy_to_bytes(buf.remaining());
    }
}
```

我们能不能消掉一次拷贝操作？虽然 `Bytes::copy_to_bytes` 并不涉及真正的数据拷贝，而只是指针操作，但它的开销仍然相当可观。

目前的性能回顾：

- Rust 基线耗时：7.3 ms
- Go 解析耗时：1.2 ms
- Rust 当前耗时：3.4 ms

### 第 4 步：消掉一次拷贝

对应分支：

```bash
git checkout step4/bytes-eliminate-one-copy
```

既然我们是从 `Bytes` 解析 Prometheus 的 `WriteRequest`，就可以把泛型参数 `B: Buf` 直接特化成 Bytes。这样 `PROST::encoding::bytes::merge` 就变成了下面这个 `merge_bytes` 方法：

```rust
#[inline(always)]
fn copy_to_bytes(data: &mut Bytes, len: usize) -> Bytes {
    if len == data.remaining() {
        std::mem::replace(data, Bytes::new())
    } else {
        let ret = data.slice(0..len);
        data.advance(len);
        ret
    }
}

pub fn merge_bytes(value: &mut Bytes, buf: &mut Bytes) -> Result<(), DecodeError> {
    let len = decode_varint(buf)?;
    if len > buf.remaining() as u64 {
        return Err(DecodeError::new(format!(
            "buffer underflow, len: {}, remaining: {}",
            len,
            buf.remaining()
        )));
    }
    *value = copy_to_bytes(buf, len as usize);
    Ok(())
}
```

替换之后，再次运行 benchmark：

```bash
cargo bench -- decode/pooled_write_request
```

结果如下：

```
decode/pooled_write_request
time:   [2.7597 ms 2.7630 ms 2.7670 ms]
change: [-19.582% -19.483% -19.360%] (p = 0.00 < 0.05)
Performance has improved.
```

可以看到有提升，但幅度不大。看起来我们只是回到了刚才已经达到的性能水平。那么还能再进一步吗？

目前的性能回顾：

- Rust 基线耗时：7.3 ms
- Go 解析耗时：1.2 ms
- Rust 当前耗时：2.76 ms

### 第 5 步：`Bytes::slice` 为什么这么慢？

对应分支：

```bash
git checkout step5/bench-bytes-slice
```

主要原因是 PROST 的字段 trait bound 是 `BytesAdapter`，而反序列化出的 `Bytes` 的 trait bound 是 `Buf`。虽然 `Bytes` 同时实现了这两个 trait，但如果你想把一个类型赋给另一个，就需要走两遍 copy_to_bytes 来转换。在 `merge` 方法里，因为 `Buf` 的实际类型未知，它首先要用 `Buf::copy_to_bytes` 把 `Buf` 转成 Bytes；然后把 `Bytes` 传给 `BytesAdapter::replace_with`，那里又用 `<<Bytes as Buf>>::copy_to_bytes` 把 `Buf` 转成 `Bytes`。最终我们才得到实现了 `BytesAdapter` 的具体类型：`Bytes`。

从 PROST 的视角看，`Bytes::copy_to_bytes` 不涉及数据拷贝，因此可以视为零拷贝操作。然而这个零拷贝操作的开销并不低。

我们做个简单测试来验证：

```rust
c.benchmark_group("slice").bench_function("bytes", |b| {
    let mut data = data.clone();
    b.iter(|| {
        let mut bytes = data.clone();
        for _ in 0..10000 {
            bytes = black_box(bytes.slice(0..1));
        }
    });
});
```

```go
func BenchmarkBytesSlice(b *testing.B) {
    data, _ := ioutil.ReadFile("<any binary file>")
     for n := 0; n < b.N; n++ {
        b.StartTimer()
        bytes := data
        for i :=0; i < 10000; i++ {
            bytes = bytes[:1]
        }
        b.StopTimer()
     }
}
```

Go 里的执行时间是 2.93 微秒，而在 Rust 里是 103.31 微秒：

```
goos: linux
goarch: amd64
pkg: github.com/VictoriaMetrics/VictoriaMetrics/lib/prompb
cpu: AMD Ryzen 7 7735HS with Radeon Graphics
BenchmarkBytesSlice-16            497607              2930 ns/op
PASS
ok      github.com/VictoriaMetrics/VictoriaMetrics/lib/prompb   6.771s
```

```
slice/bytes
time:   [103.23 µs 103.31 µs 103.40 µs]
change: [+7.6697% +7.8029% +7.9374%] (p = 0.00 < 0.05)
```

可以观察到，Rust 里的 slice 操作比 Go 慢了两个数量级。

Go 的 slice 只包含三个字段：`ptr`、`cap` 和 `len`。它的切片操作只涉及这三个变量的修改。

而在 Rust 里，为了保证内存安全，反序列化的输出（`WriteRequest`）必须与输入数据（`Bytes`）的生命周期相互独立。为避免数据拷贝，`Bytes` 采用了引用计数机制。

从结构上看，两个 Bytes 实例 A 和 B 从根本上指向同一块底层内存区域。但它们各自还有一个 data 指针，指向存放引用计数信息的结构。只有当引用计数归零时，原始内存数组才会被释放。这种方式避免了拷贝，但也带来了一些开销。

- 通过 `From<Vec<u8>>` 创建的 `Bytes` 实例，其切片操作基于引用计数。每次切片都需要拷贝原始缓冲区的指针、长度、引用计数，以及切片返回值的指针和长度等等。相比 Go 基于可达性分析的垃圾回收，效率无疑低得多。
- 由于 Bytes 支持多种实现，[某些方法（比如 clone）依赖 vtable 做动态派发。](https://docs.rs/bytes/1.5.0/src/bytes/bytes.rs.html#529-534)
- 为保证切片操作的安全，[Bytes 在很多地方手工插入了边界检查。](https://docs.rs/bytes/1.5.0/src/bytes/bytes.rs.html#255-266)

下图把两者的成本结构摆在一起：Go 的 slice 只改三个字段，`Bytes` 每切一次都要维护引用计数，还要分担动态派发与边界检查的代价。

{{< figure src="/images/posts/cncf/811-fivefold-slower-compared-to-go-optimizing-rusts-protobuf-decoding-performance/01-slice-vs-bytes.svg"
    caption="Go 的 slice 与 Rust 的 Bytes 在做同一件事上的成本差异：前者是三个字段的结构体，后者靠引用计数换取生命周期独立，因此每次切片都在记账。" >}}

### 第 6 步：来一点点 unsafe

对应分支：

```bash
git checkout step6/optimize-slice
```

有没有办法进一步优化这部分开销？

GreptimeDB 写接口的一个显著特点是：`WriteRequest` 一旦被解析，就会立刻被转换成 GreptimeDB 自己的数据结构，而不是直接使用 `WriteRequest`。**这意味着反序列化输入 Bytes 的生命周期，总是长于解析出的结构体。**

因此，我们可以对切片操作做一些取巧的改造，直接用原始数组的指针和长度来组装返回的 `Bytes`。这样一来，只要原始 `A` 实例还活着，从它切出来的所有 `Bytes` 实例就都指向有效内存。

我们把 `data.slice(..len)` 操作替换成下面这个 `split_to` 方法：

```rust
pub fn split_to(buf: &mut Bytes, end: usize) -> Bytes {
    let len = buf.len();
    assert!(
        end <= len,
        "range end out of bounds: {:?} <= {:?}",
        end,
        len,
    );

    if end == 0 {
        return Bytes::new();
    }

    let ptr = buf.as_ptr();
    let x = unsafe { slice::from_raw_parts(ptr, end) };
    // `Bytes::drop` does nothing when it's built via `from_static`.
    Bytes::from_static(x)
}

// benchmark
c.bench_function("split_to", |b| {
    let data = data.clone();
    b.iter(|| {
        let mut bytes = data.clone();
        for _ in 0..10000 {
            bytes = black_box(unsafe { split_to(&bytes, 1) });
        }
    });
})
```

再跑一次 benchmark 看结果：

```
slice/bytes
time:   [103.23 µs 103.31 µs 103.40 µs]
change: [+7.6697% +7.8029% +7.9374%] (p = 0.00 < 0.05)
slice/split_to
time:   [24.061 µs 24.089 µs 24.114 µs]
change: [+0.2058% +0.4198% +0.6371%] (p = 0.00 < 0.05)
```

耗时从 103 µs 大幅降到 24 µs。那反序列化的整体开销呢？

```
decode/pooled_write_request
time:   [1.6169 ms 1.6181 ms 1.6193 ms]
change: [-37.960% -37.887% -37.815%] (p = 0.00 < 0.05)
Performance has improved.
```

**最终，我们成功把解析单个 WriteRequest 的耗时降到了约 1.6 ms，只比 Go 的 1.2 ms 慢 33.3%！**

当然还有优化空间。如果我们彻底放弃 `Bytes`、改用 Rust 的切片（`&[u8]`），可以获得接近 Go 的性能（仅考虑切片本身的开销）：

```rust
c.bench_function("slice", |b| {
    let data = data.clone();
    let mut slice = data.as_ref();
    b.iter(move || {
        for _ in 0..10000 {
            slice = black_box(&slice[..1]);
        }
    });
});
```

对应结果如下：

```
slice/slice
time:   [4.6192 µs 4.7333 µs 4.8739 µs]
change: [+6.1294% +9.8655% +13.739%] (p = 0.00 < 0.05)
Performance has regressed.
```

不过，这部分开销在整个写入路径中所占比例已经很低，继续优化也不会对总吞吐产生明显影响。

如果你有兴趣，也可以尝试用切片重构反序列化代码，如果你愿意分享经验，我们会很高兴。

目前的性能回顾：

- Rust 基线耗时：7.3 ms
- Go 解析耗时：1.2 ms
- Rust 当前耗时：1.62 ms

下图是这一路的耗时演进：注意第 3 步是唯一一次回退，也是全文最值得记住的一段。

{{< figure src="/images/posts/cncf/811-fivefold-slower-compared-to-go-optimizing-rusts-protobuf-decoding-performance/02-optimization-steps.svg"
    caption="六步优化中每一步的耗时变化：复用外层结构几乎无效，RepeatedField 一次性砍掉 64%，改用 Bytes 反而回退，最终靠 unsafe 切片拿到 1.62 ms。" >}}

## 小结

本文中我们尝试了各种手段来优化 Protobuf 编码的 `WriteRequest` 数据的反序列化开销。

首先，我们利用池化技术避免反复的内存分配与释放，直接把耗时降到基线的约 36%。接着，为了利用零拷贝特性，我们把 `Label` 的 `String` 字段换成了 `Bytes` 类型，却发现性能反而下降了。火焰图揭示出 PROST 为了让 `Bytes` 能在 `BytesAdapter` 和 `Buf` 两个 trait 之间转换，引入了一些额外开销。通过特化类型，我们消掉了这些开销。此外，我们从火焰图中注意到 `Bytes::slice` 本身为保证内存安全也引入了一些额外开销。结合我们的使用场景，我们对切片实现做了取巧的改造，最终把耗时降到基线的约 20%。

总的来说，Rust 在直接操作字节数组时，为保证内存安全施加了相当多的限制。使用 `Bytes` 可以通过引用计数绕开生命周期问题，但代价是效率降低；反过来，使用 `&[u8]` 则不得不处理生命周期的传染性问题。

本文采用的是一种折中方案：通过 `unsafe` 方法绕过 `Bytes` 的引用计数机制，人为保证输入缓冲区在输出的整个生命周期内始终有效。**需要注意的是，这并不是一种普适的优化方法，但当这部分成本落在热代码路径上时，值得一试。**

此外，「零成本抽象」是 Rust 语言的核心设计理念之一。然而并非所有抽象都是零成本的。本文中我们看到了 PROST 的 `BytesAdapter` 与 `Buf` 两个 trait 之间转换的开销，以及 `Bytes` 为了适配不同底层数据源而引入的动态派发成本等等。这提醒我们要更关注关键代码路径的底层实现，并通过持续的 profiling 来保障高性能。

除了优化反序列化之外，我们还在 GreptimeDB v0.7 的写路径上做了其他努力。起初，`WriteRequest` 必须先被完整解析，然后才转换成 GreptimeDB 的 `RowInsertRequest`。现在我们去掉了中间结构，在反序列化 `WriteRequest` 的过程中直接把 `TimeSeries` 结构转换成表维度的写入数据。这样既减少了对所有时间线的一次遍历（[#3425](https://github.com/GreptimeTeam/greptimedb/pull/3425)、[#3478](https://github.com/GreptimeTeam/greptimedb/pull/3478)），也降低了中间结构的内存开销。另外，Rust 默认基于 SipHash 的 HashMap 在构建表维度写入数据时表现并不理想。换成基于 aHash 的 HashMap 后，我们在表查找上获得了接近 40% 的性能提升。

性能优化本身是一个系统性的工作，它的特征是：即使在最小的细节上，改进也会通过细致积累最终带来可观的收益。GreptimeDB 团队坚定地投入在这条持续前进的路上，努力拓展效率与卓越的边界。

> 💡 **译注**：为什么 `unsafe` 的 `split_to` 能成立？因为 Rust 的借用检查只验证「编译期可证明」的生命周期关系，而 `Bytes::slice` 属于运行期方案——它用引用计数让每个切片独立持有内存所有权，所以慢。`split_to` 则把「输入比输出活得久」这个前提从编译器手里拿走，交给调用方用代码结构保证：写入路径上 `Bytes` 缓冲区在整条请求处理期间不会被释放。代价是一旦这个前提被破坏（比如把切片缓存到缓冲区释放之后），就会读到已释放内存——这正是它不能作为通用库 API 发布的原因。

## 关于 Greptime

我们帮助那些产生大量时间序列数据的行业——比如车联网（CV）、IoT 和可观测性——高效地实时挖掘数据中隐藏的价值。

从任何设备访问[最新的 v0.7](https://www.greptime.com/resources)，开始使用并充分发挥你数据的价值。

- [GreptimeDB](https://github.com/GreptimeTeam/greptimedb)，用 Rust 编写，是一个分布式开源时序数据库，为可扩展性、高效性和强大的分析能力而设计。
- [GreptimeCloud](https://www.greptime.com/product/cloud) 提供全托管的 DBaaS，与可观测性和 IoT 领域集成良好。
- [GreptimeAI](https://www.greptime.com/product/ai) 是面向 LLM 应用的定制化可观测性方案。

如果上面有任何内容引起你的兴趣，欢迎在 [GitHub](https://github.com/GreptimeTeam/greptimedb) 上给我们点星，或加入 GreptimeDB 社区的 [Slack](https://www.greptime.com/slack)。你也可以去我们的[贡献页面](https://github.com/GreptimeTeam/greptimedb/contribute)找一些有意思的 issue 上手。

---

## 总结

- **先测再改，别猜**：7.3 ms 的基线是靠最小可复现 benchmark 立的，后面每一步都要能解释「为什么快了 / 为什么反而慢了」。
- **池化要池化到内层**：只复用最外层 `WriteRequest` 收益近似为零，因为 `Vec::clear` 会把内层元素 drop 掉；`RepeatedField` 只把 `len` 置零，才真正保住内层分配。
- **「零拷贝」不等于「零成本」**：`Bytes` 用引用计数把生命周期问题从编译期挪到运行期，每次切片都在改计数，10,000 次切片比 Go 慢两个数量级。
- **trait 适配会偷偷加一趟拷贝**：PROST 同时支持 `Vec<u8>` 和 `Bytes`，导致 `Buf` → `BytesAdapter` 之间多走一次 `copy_to_bytes`；把泛型特化掉就消失了。
- **`unsafe` 的前提必须由调用方结构保证**：`split_to` 成立的前提是缓冲区生命期长于解析结果，这只在「解析完立刻转换成本地结构」的写入路径上成立，不能当作通用库优化。
- **热路径之外别再抠**：`&[u8]` 能把切片压到 4.7 µs，但此时它已不是瓶颈，继续优化对吞吐无意义。

一句话概括：Rust 的性能问题往往不在算法，而在抽象层的记账成本——看懂账单，才知道哪一笔可以赖掉。
