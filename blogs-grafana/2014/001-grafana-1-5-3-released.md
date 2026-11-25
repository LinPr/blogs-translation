# Grafana 1.5.3 发布

> 原文标题：Grafana 1.5.3 released.
> 原文链接：https://grafana.com/blog/grafana-1-5-3-released/
> 发布日期：2014-04-18

---

## 核心要点

- v1.5.3 没有任何大功能，只有一批小改进和 bug 修复，原因是作者的时间都花在了这个新站点上。
- 新增 error inspector：Graphite 查询失败弹出 `"Oops! Graphite HTTP Request Error"` 横幅时，多出一个 **view details** 链接可打开检查器。
- 检查器分两个 tab，分别放请求详情与完整错误响应；后者用 iframe 直接渲染 graphite-web 返回的原始 HTTP 响应。
- 想看到带描述的报错（而不只是状态码），必须在 graphite-web 的 `local_settings.py` 里设 `DEBUG=True`。
- InfluxDB 支持补上了 alias 等用法；scripted dashboard 支持异步脚本（例如用 jQuery ajax 取数），可做出更动态的面板。

## 导读

这篇是 1.5.3 的发布公告，回答的是「这次更新值不值得升级」。结论是功能上没什么可期待的，真正的收获在排障体验：Graphite 查询失败不再只丢给你一句笼统的 Oops，而是能看到实际发出去的请求和 graphite-web 返回的原始响应。读完你会知道 error inspector 怎么打开、为什么它必须先给 graphite-web 打开 `DEBUG`，以及 2014 年 Grafana 的能力边界——InfluxDB 支持还很初级，想要动态面板得自己在 scripted dashboard 里写 JS。

---

刚推了一个新版本！v1.5.3 现在可以[下载](/get?pg=grafana-1-5-3-released&plcmt=in-text)。这次没有大的新功能，只是一批小改进和 bug 修复。最近一直在忙做这个新站点，实在没时间做大功能。

这个版本里比较值得一提的新东西是错误检查器（error inspector）。现在遇到 `"Oops! Graphite HTTP Request Error"` 横幅时，你还会看到一个 **view details** 链接，点开就进入检查器。

检查器有两个 tab，一个放请求详情，一个放完整的错误响应。

Response tab 用 iframe 展示 graphite 返回的完整 HTTP 响应。想拿到像上面那样带描述的报错，需要在 graphite-web 的 `local_settings.py` 里配置 `DEBUG=True`。

> 💡 **译注**：2014 年的 Grafana 只是架在 graphite-web 之上的前端，查询是浏览器直接打 `/render` 接口完成的。接口一旦 500，前端只能拿到一个状态码，真正的异常堆栈躺在 graphite-web 的日志里——排查一次渲染失败要靠翻服务器。检查器把「发出去的请求」和「原始响应体」并排摆进浏览器，等于把调试器搬到了前端；而 `DEBUG=True` 之所以是前提，是因为只有它会让 graphite-web 把异常详情写进响应体，否则 iframe 里依旧只有一行 500。

这个版本还有别的改动！InfluxDB 支持有一些改进，比如使用 alias。scripted dashboard 也增强了：现在你可以写异步的 dashboard 脚本，例如用 jQuery 的 ajax 调用去取数据，从而做出更动态的 dashboard。

> 💡 **译注**：scripted dashboard 指的是用一个 `.js` 文件在服务端生成整份 dashboard JSON 的机制，URL 里加上 `script=` 参数即可加载。它支持异步（返回 Promise 或走回调）这一点的意义在于：脚本可以在渲染面板之前先去别的系统取一次元数据——比如从 CMDB 拉主机列表、按环境决定要展示哪些 row，这在当时没有模板变量联动、没有插件体系的情况下是唯一的动态化手段。

复活节快乐！

---

{{< figure src="/images/posts/grafana/001-grafana-1-5-3-released/01-error-inspector.svg" caption="Graphite 查询失败的链路：面板直接 GET `/render`，graphite-web 返回 500 后，1.5.3 把请求与原始响应体一起摊进 error inspector。" >}}

## 总结

- **这次升级买的是排障能力，不是功能**：v1.5.3 的实质增量全在「查询失败之后能看到什么」这一件事上，功能面基本原地踏步。
- **error inspector 的上限由 graphite-web 决定**：不配 `DEBUG=True` 就只有一个状态码，配了才能看到 traceback；生产环境是否打开要自己权衡信息暴露与可读性。
- **不要误判 InfluxDB 支持的程度**：1.5.3 里它仍然只是「能用 alias」的水平，group by、模板化查询要到 1.6.0 才补上。
- **动态面板要自己写代码**：异步 scripted dashboard 把灵活性交给 JS，代价是没有可视化配置，改一次面板就得改脚本。
- 一句话：这一版是 Grafana 把「查询失败」从服务器日志里搬到浏览器里的第一步。
