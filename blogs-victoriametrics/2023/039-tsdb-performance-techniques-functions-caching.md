# time series 数据库中的性能优化技巧：函数缓存

> 原文标题：Performance optimization techniques in time series databases: function caching
> 原文链接：https://victoriametrics.com/blog/tsdb-performance-techniques-functions-caching/
> 发布日期：2023-11-17

---


## 核心要点

- Relabeling是一项重要功能，它允许用户在采集到的 metric 真正进入数据库之前修改其 metadata（label）
- Relabeling 让你能把这一点统一起来，使数据库查询更易编写
- 在这种情况下，缓存 relabeling 函数的结果很可能降低 CPU 使用
- 在内部，我们通过一个叫 Transformer 的 struct 为 relabeling 函数实现缓存
- Transformer 实现了方法 Transform，我们在 relabeling 期间用它

## 导读

本篇博客也有[演讲录像](https://www.youtube.com/watch?v=NdjuW98ep_w&list=PLXT8DSiuv5ylmEbeWptT-512GpOF8_Ppj)版本，配有[幻灯片](https://docs.google.com/presentation/d/1hquMVEwuefqCefPI-A1YulitQvCaib1MVXUao9DzHxQ/edit)。

---

**目录**

time series 数据库中的性能优化技巧：

- [字符串 interning](https://victoriametrics.com/blog/tsdb-performance-techniques-strings-interning/)；
- 函数缓存（你在这里）；
- [为 CPU-bound 负载限制并发](https://victoriametrics.com/blog/tsdb-performance-techniques-limiting-concurrency/)；
- [用于 CPU-bound 操作的 sync.Pool](https://victoriametrics.com/blog/tsdb-performance-techniques-sync-pool/)。

---

[Relabeling](https://docs.victoriametrics.com/relabeling/)是一项重要功能，它允许用户在采集到的 metric 真正进入数据库之前修改其 metadata（label）。

举例来说，你的某些 scrape target 生成的 metric label 带下划线（`_`），另一些 target 生成的 label 带连字符（`-`）。Relabeling 让你能把这一点统一起来，使数据库查询更易编写：

[](https://victoriametrics.com/blog/tsdb-performance-techniques-function-caching/relabeling-example.webp)一条把连字符替换为下划线的 relabeling 规则示例。你可以在[我们的 playground](https://play.victoriametrics.com/select/accounting/1/6a716b0f-38bc-4856-90ce-448fd713e3fe/prometheus/graph/#/relabeling?config=-+action%3A+labelmap_all%0A++regex%3A+%22-%22%0A++replacement%3A+%22_%22&labels=%7B__name__%3D%22metric%22%2C+foo-bar-baz%3D%22qux%22%7D)里玩一玩 VictoriaMetrics 的 relabeling 功能。

Relabeling 一旦定义，就会在 `vmagent` 每次从你的 target 采集 metric 时发生；但正如我们之前所见，`vmagent` 很可能会多次看到同样的 metric label。这意味着如果我们曾经见到 `foo-bar-baz` 并把它改成 `foo_bar_baz`，那么在下一次 scrape 时我们极可能还要做同样的变换。在这种情况下，缓存 relabeling 函数的结果很可能降低 CPU 使用。

在内部，我们通过一个叫 `Transformer` 的 struct 为 relabeling 函数实现缓存：

```
type Transformer struct {
    m sync.Map
    transformFunc func(s string) string
}
```

`Transformer` 包含一个 [sync.Map](https://pkg.go.dev/sync#Map) 用于线程安全地访问缓存结果，以及一个函数 `transformFunc` 负责实际的 relabeling。

`Transformer` 实现了方法 `Transform`，我们在 relabeling 期间用它：

```
func (t *Transformer) Transform(s string) string {
    v, ok := t.m.Load(s)
    if ok {
         // Fast path - the transformed `s` is found in the cache.
         return v.(string)
    }
    // Slow path - transform `s` and store it in the cache.
    sTransformed := t.transformFunc(s)
    t.m.Store(s, sTransformed)
    return sTransformed
}
```

`Transform` 函数先用 `Load` 检查缓存。如果找到缓存结果，就直接从缓存返回；否则调用 `transformFunc` 做变换，把结果存入缓存并返回。

举个例子，这是一个把[Prometheus 数据模型中不允许的](https://prometheus.io/docs/concepts/data_model/#metric-names-and-labels)任何字符替换为下划线的 `Transformer`：

```
// SanitizeName replaces unsupported by Prometheus chars
// in metric names and label names with _.
func SanitizeName(name string) string {
    return promSanitizer.Transform(name)
}

var promSanitizer = NewTransformer(func(s string) string {
    return unsupportedPromChars.ReplaceAllString(s, "_")
})

var unsupportedPromChars = regexp.MustCompile(`[^a-zA-Z0-9_:]`)
```

在上面的例子里，`promSanitizer` 是用我们的 `Transformer` 构造函数创建的。这个构造函数会新建一个 `sync.Map`，并保存传入函数的引用。现在我们就可以在代码的「热路径」里调用 `SanitizeName` 来清洗采集到的 label 名了。

> 💡 **译注**：这里的「function」不是指 MetricsQL 的查询函数，而是指**一段被反复调用、但输入取值集合很小的纯函数**——具体到本文，就是把 label 名从 `foo-bar-baz` 规范化成 `foo_bar_baz` 的那个正则替换。关键洞察是：relabeling 的输入面很窄（label 名字的取值有限，且大多长期不变），而调用面很宽（每个 target 每次 scrape 都要跑一遍）。这正好符合「低基数输入 × 高频率调用」，所以用一个 `sync.Map` 做「输入 → 输出」的 memoization 就能用一个外置的 map 换掉大量正则运算。如果输入是查询语句这种近乎无限的取值（下文的数据库查询缓存），命中率会趋近于零，缓存反而只带来内存开销——这就是这一节结尾的结论。

函数结果缓存在某些情况下让你可以用更多内存换取更少 CPU 时间。它在缓存 **CPU 密集、且可能取值有限**的函数时效果最好。CPU 密集函数的例子包括做字符串变换或正则匹配的函数。

下图示意缓存命中与未命中两条路径：

```
   ┌────────────────────────────────────────────────────────────────────┐
   │  热路径：每次 scrape 都调用 SanitizeName(labelName)                │
   └──────────────────────────────────┬─────────────────────────────────┘
                                      ▼
                     ┌────────────────────────────────┐
                     │  t.m.Load(s)  查 sync.Map      │
                     └───────────────┬────────────────┘
                                     │
                 ┌───────────────────┴────────────────────┐
                 │ 命中（绝大多数情况）                   │ 未命中（首次见到）
                 ▼                                        ▼
   ┌─────────────────────────────┐      ┌─────────────────────────────────┐
   │  Fast path                  │      │  Slow path                      │
   │  直接返回缓存里的 string    │      │  transformFunc(s)               │
   │                             │      │  → regexp 替换（CPU 密集）      │
   │  开销：一次 map 查找        │      │  → t.m.Store(s, sTransformed)   │
   └──────────────┬──────────────┘      └────────────────┬────────────────┘
                  │                                      │
                  └──────────────────┬───────────────────┘
                                     ▼
   ┌────────────────────────────────────────────────────────────────────┐
   │  返回 sTransformed                                                 │
   └────────────────────────────────────────────────────────────────────┘

   缓存适合 / 不适合的分界：
   ┌────────────────────────────────────────────────────────────────────┐
   │  适合：输入取值集合有限 → 高命中率                                 │
   │    relabeling 的 label 名     ✓  取值就那几种，长期不变            │
   │    Prometheus 字符清洗        ✓                                   │
   │                                                                    │
   │  不适合：输入取值几乎无限 → 命中率≈0，只是白占内存                │
   │    数据库查询语句（MetricsQL）  ✗  每次查询几乎都不同              │
   └────────────────────────────────────────────────────────────────────┘
```

### 小结

VictoriaMetrics 为 relabeling 功能使用函数结果缓存，但**不**用它来缓存数据库查询。对数据库查询来说，可能取值的范围太大，我们的缓存命中率很可能很低。与 [字符串 interning](https://victoriametrics.com/blog/tsdb-performance-techniques-strings-interning/)一样，函数结果缓存只有**被缓存的变体数量有限**时才效果最好，这样才能达到**高缓存命中率**。

敬请期待本系列的新博客！

---

## 总结

**关键结论**

- Relabeling是一项重要功能，它允许用户在采集到的 metric 真正进入数据库之前修改其 metadata（label）
- Relabeling 让你能把这一点统一起来，使数据库查询更易编写
- 在这种情况下，缓存 relabeling 函数的结果很可能降低 CPU 使用

*（本段由正文结构与核心要点自动整理。）*
