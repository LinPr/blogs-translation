# 如何在 Loki 的 LogQL 中转义特殊字符

> 原文标题：How to escape special characters with Loki’s LogQL
> 原文链接：https://grafana.com/blog/how-to-escape-special-characters-with-lokis-logql/
> 发布日期：2021-01-06

---

## 核心要点

- LogQL 里到处是双引号字符串：label matchers、line filters、正则、label filters 都用它，因此一旦要过滤的内容本身含 `"`、`\`，就必须转义。
- 转义方式是在特殊字符前加 `\`：`|= "\""` 匹配一个双引号，`"c:\\Users\\test\\null"` 表示 Windows 路径里真实的单反斜杠。
- `\U`、`\t`、`\n` 在 LogQL 字符串里都是特殊字符序列，所以裸写 `"c:\Users\test\null"` 直接报错。
- 正则里的特殊字符更多（`\`、`.`、`+`、`?` 等），想匹配 `\d` 或字面点号都得再转义一层。
- 更好的办法是 **raw string**（反引号包裹），完全不需要转义，写正则时应该优先使用。
- raw string 唯一的限制：内容里不能出现反引号本身，因为反引号是它的定界符，这种情况只能退回双引号字符串。

## 导读

这篇是 Loki how-to 系列的一篇，回答的是一个看似琐碎但非常常见的问题：为什么我的 LogQL 一写到路径、JSON、正则就报 parse error。结论很简单——双引号字符串是「会解释转义的」，而反引号 raw string 是「不解释转义的」，把后者用在正则与文件路径上，绝大多数转义烦恼会直接消失。读完你会知道三种典型场景（匹配引号、匹配 Windows 路径、用正则抓 IP）各自的正确写法，以及 raw string 那条必须退回双引号的边界条件。

---

在我持续更新的 [Loki](https://grafana.com/oss/loki/?pg=how-to-escape-special-characters-with-lokis-logql&plcmt=in-text) how-to 系列里，我已经分享过写[快速过滤查询](https://grafana.com/blog/2020/12/08/how-to-create-fast-queries-with-lokis-logql-to-filter-terabytes-of-logs-in-seconds/?pg=how-to-escape-special-characters-with-lokis-logql&plcmt=in-text)的全部最佳技巧，那种查询能在几秒内过滤 TB 级数据。

这一篇里，我要讲讲如何在 Loki 的 LogQL 中正确转义字符串里的特殊字符。

写 LogQL 查询时你可能已经发现，很多地方都要用双引号包裹字符串。label matchers、line filters、[正则](https://grafana.com/blog/2020/06/08/how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x/?pg=how-to-escape-special-characters-with-lokis-logql&plcmt=in-text)和 [label filter](https://grafana.com/blog/2020/04/21/how-labels-in-loki-can-make-log-queries-faster-and-easier/?pg=how-to-escape-special-characters-with-lokis-logql&plcmt=in-text)——我们用双引号字符串的地方实在太多了。

但当你突然想过滤一行含有双引号的内容时，问题就来了。比如下面这条过滤查询：

```
{namespace="loki-ops",container="query-frontend"} |= """
```

……会返回 parse error，因为 Loki 认为你没把双引号字符串闭合。

再看一个例子：这次假设我们在看 Windows 容器。思路相同，这种查询：

```
{namespace="dev",container="win-broker"} |= "c:\Users\test\null"
```

……会报错，因为 `\U`、`\t`、`\n` 都被当作特殊字符。

所以你需要转义这些特殊字符。**转义的方法就是在特殊字符前面加 `\`。**

```
{namespace="loki-ops",container="query-frontend"} |= "\""
{namespace="dev",container="win-broker"} |= "c:\\Users\\test\\null"
```

> 💡 **译注**：这里要转义的根源是「字符串字面量的两层语义」。查询文本先被词法分析器读成字符串 token，这一步会处理 `\n`、`\t`、`\"`、`\\` 这类转义序列；得到的字符串再交给过滤器去做真正的匹配。所以想让 Loki 去匹配「一个字面反斜杠」，你在查询里必须写两个反斜杠——第一层给词法分析器，第二层留给匹配。正则更糟：它会在这两层之上再加一层自己的转义，于是匹配一个点号要写 `\\.`。反引号 raw string 之所以好用，就是因为它跳过了第一层，查询文本原封不动地传给正则引擎，思维负担从三层降回一层。

最后但同样重要的是，写正则时参与的还会更多（`\`、`.`、`+`、`?` 等）。例如你想匹配一个数字 `\d` 或一个点号 `.`，这些也都需要转义。

所以如果你想提取 IP 地址，查询会写成这样：

```
{namespace="grafana-com",container="nginx"} |= "/observabilitycon" != "assets" |  regexp "(?P<ipaddress>\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}\\.\\d{1,3})"
```

这一堆 `\` 看着就晕，非常容易搞错。

好消息是：在 Loki 里有个更酷的做法！**你可以使用我们称之为 raw string 的东西，它不需要任何转义。** raw string 是用反引号（`` ` ``）包裹的字符串。

上面三个例子用 raw string 写会简单得多：

```
{namespace="loki-ops",container="query-frontend"} |= `"`
{namespace="dev",container="win-broker"} |= `c:\Users\test\null`
{namespace="grafana-com",container="nginx"} |= "/observabilitycon" != "assets" |  regexp `(?P<ipaddress>\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})`
```

raw string 唯一的坑是：如果你确实需要转义反引号本身（因为它是 raw string 的起止标记），那做不到！这种情况下你就得用双引号字符串。

下图是这段处理流程：

![双引号字符串要先经过一次反转义才能交给过滤器与正则引擎，反引号 raw string 则跳过这一步直接透传，因此正则里的反斜杠不用再翻倍。](/images/posts/grafana/570-how-to-escape-special-characters-with-lokis-logql/01-escape.svg)

希望这能消除你对 LogQL 中转义字符的困惑。raw string 用起来非常简单，写正则时应该优先考虑。想看更多细节，请务必读完整的 [LogQL 文档](https://grafana.com/docs/loki/latest/logql?pg=how-to-escape-special-characters-with-lokis-logql&plcmt=in-text)。

如果你有兴趣，可以[自己安装 Loki](https://grafana.com/docs/loki/latest/installation/?pg=how-to-escape-special-characters-with-lokis-logql&plcmt=in-text)，也可以用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-escape-special-characters-with-lokis-logql&plcmt=in-text) 几分钟内上手 Loki。我们刚刚发布了新的免费与付费 Grafana Cloud 套餐，覆盖各种使用场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

---

## 总结

- **记住「两层语义」就不会再猜**：查询文本 → 字符串 token（处理 `\n` `\t` `\"` `\\`）→ 过滤器/正则匹配，每多一层就多一倍反斜杠。
- **写正则一律先用反引号**：`regexp \`...\`` 里的 `\d`、`\.` 就是正则引擎看到的原样，不要手动写成 `\\d`。
- **文件路径用 raw string 最省事**：`c:\Users\test\null` 反引号包裹后与直觉一致，不用区分哪个 `\t` 是分隔符、哪个是转义。
- **反引号是唯一硬边界**：要匹配的内容本身含反引号，只能退回双引号字符串并手工转义。
- 一句话：LogQL 的转义问题不是规则复杂，而是同一串 `\` 被两个解析层各吃一遍——选对引号类型就绕过了这个问题。
