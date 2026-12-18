# Grafana 8.2 发布：动态插件目录、新的细粒度访问控制权限，以及更多

> 原文标题：Grafana 8.2 released: Dynamic plugin catalog, new fine-grained access control permissions, and more
> 原文链接：https://grafana.com/blog/grafana-8-2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more/
> 发布日期：2021-10-08

---

## 核心要点

- 插件目录（plugin catalog）在 8.2 中默认开启：可以在 Grafana 界面内直接查找、安装、卸载插件，**全程无需重启**。
- 时间范围菜单支持设置财年起始月份，从而按财年、财季选时间范围，适合 GTM、财务、BizOps 与高管看板，也适合 SLA / SLO 场景；快捷时间范围新增搜索框。
- image renderer 增加了性能指标与调优文档：按文档配置后，在并发渲染 10 张图的情况下，图像加载时间的 P95 从最高 **20 秒降到 5 秒以内**。
- Grafana Enterprise 新增合并版的 Stats and Licensing 页面，把许可证期限、用户数、看板与文件夹权限放在一个屏里，便于提前发现需要续期或扩容。
- 细粒度访问控制（fine-grained access control）扩展到数据源与 provisioning：可决定哪些角色（Viewer / Editor / Admin）能管理数据源及其权限、能重新加载 provisioning 配置。
- 使用洞察（usage insights）日志现在可以随常规服务器日志一起导出，不再只能直送 Loki；报表也能直接从任意看板的 Share 按钮创建。

## 导读

8.2 是一次「体验与治理」并重的发布，而不是新可视化组件的发布。三件事值得关注：插件目录默认开启把「装插件要改配置、重启进程」这件长期痛点抹平了；时间范围支持自定义财年，解决的是企业看板里长期靠手算时间戳绕过去的问题；细粒度访问控制继续从看板扩展到数据源与 provisioning，意味着「谁能改数据源」终于可以不再等同于「谁是 Admin」。企业版这边，Stats and Licensing 合屏与 usage insights 导出到服务器日志，都是给运维和管理员减负的改动。如果你在跑自建 Grafana 并依赖 image renderer 发送告警截图，这一版还附带了一份能把 P95 从 20 秒压到 5 秒的调优指南。

---

Grafana 8.2 来了！

这次发布标志着我们开始把工作重点放在**可度量地改进 Grafana 的无障碍（accessibility）体验**上——这也是我们持续推动「让每个人都能用上指标」这一使命的一部分。8.2 中对 Grafana 的初步改动集中在导航上，后续还会有更多。我们会在接下来的一篇博客中分享无障碍路线图的更多细节。

Grafana 8.2 还带来了新的插件目录、以及在时间范围控件中配置财年与财季的能力。Grafana Enterprise 则包含改版后的 Stats and Licensing 页面、新的细粒度访问控制权限，以及让使用洞察与报表更容易获取的改进。

[获取 8.2](https://grafana.com/get/?utm_source=blog&utm_campaign=v82)

用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-8-2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more&plcmt=in-text) 几分钟就能开始使用 Grafana。我们提供免费与付费的 Grafana Cloud 方案，适配各种使用场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

下面我们细看 8.2 的主要新特性。

## 动态插件目录与插件体验

插件目录现在在 Grafana 8.2 中默认开启，用户可以直接在 Grafana 内部查找并安装插件——**全程无需重启**。插件目录还通过清晰区分「已安装插件」与「全部可用插件」来简化插件管理。卸载插件同样无需重启。

## 定义并选择财年与财季

Grafana 8.2 对时间范围菜单做了一处重要改动：现在可以设置组织财年的起始月份。这让需要财年、财季时间范围的场景变得可配置。它对 Go To Market、财务、BizOps 或高管看板尤其有用，对 SLA 与 SLO 场景同样有价值。

随着时间范围选项越来越多，我们还给快捷时间范围（quick time ranges）加了搜索，进一步加快你的操作。

## image renderer 性能调优

你可以用 Grafana 的 image renderer 生成面板与看板的图像。Grafana 会把这些图像用于告警通知、Grafana Enterprise 的 PDF 导出，以及 Grafana 发送的报表（企业版功能）。我们为 image renderer 增加了额外的指标，帮你诊断它的性能；并在文档中给出了配置指引，帮你找到性能与资源占用的最佳平衡。按照这份指引，我们成功把图像加载时间从 95 分位最高 20 秒降到**不到 5 秒**（并发渲染 10 张图像的情况下）。关于 image renderer 与性能调优的更多内容，见[文档](https://grafana.com/docs/grafana/latest/administration/image_rendering/?pg=grafana-8-2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more&plcmt=in-text)。

![image renderer 的渲染链路：面板请求交给 headless 浏览器渲染成 PNG，同一批图像再分发给告警、PDF 导出与报表三类消费方——瓶颈在并发渲染，不在分发。](/images/posts/grafana/762-grafana-8-2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more/01-renderer.svg)

> 💡 **译注**：为什么 image renderer 这么容易成为瓶颈？因为每次渲染都要真的启一个 headless 浏览器去跑前端 JavaScript 画完整个看板，这是一次完整的页面加载，而不是服务端拼图。默认配置下渲染任务是串行的，10 张图就得排队十次；P95 变成 20 秒往往不是单张渲染慢，而是排队叠加的结果。文档里给的调优方向基本围绕两件事：提高并发渲染数（让多个浏览器实例并行干活），以及保证渲染进程有足够的内存与 CPU——因为无头浏览器对内存尤其敏感，内存不足时会触发 OOM 重启，表现就是「偶发超时」。所以「P95 降到 5 秒」这个数字要结合并发数一起看：单张变快是次要的，排队消失才是主因。

## Grafana Enterprise 的新特性

Grafana Enterprise 包含改版后的 Stats and Licensing 页面、新的细粒度访问控制权限，以及让使用洞察与报表更易获取的改进。

### 用合并的统计视图看清用户数与许可证

Grafana Enterprise 的 Stats 与 License 两部分现在合并为一个新页面，让你更容易理解许可证期限与用户数，并更早发现何时需要续期或扩容。实例内的看板数、数据源数、告警数等 Grafana 统计信息也更容易读懂。这个页面还提供了一个可交互的看板与文件夹权限列表——这些权限会影响用户在 Grafana 中被计入许可的角色。

Server Admin 区域的 Users 页面也会显示每个用户的许可角色。你可以借此查看每个用户因组织角色、看板或文件夹权限而如何被计入许可。

### 新的数据源与 provisioning 权限

新的细粒度访问控制权限现在覆盖数据源与 provisioning 权限。你可以决定哪些角色（Viewer、Editor、Admin）能管理 Grafana 中的数据源与数据源权限，以及哪些角色能为看板、数据源和其他 provisioning 资源重新加载 provisioning 配置。后续版本中，我们会继续把细粒度访问控制扩展到更多 Grafana 服务，例如看板与 API key。

### 把使用洞察日志导出为服务器日志

使用洞察（usage insights）日志包含关于用户看板访问、查询与前端错误的宝贵信息，这些信息在 Grafana 中原本无法追踪。现在你可以把这些日志随常规服务器日志一起导出，用以定位有问题的看板与数据源，改善用户使用 Grafana 的体验。此前这些指标只能直接导出到 Loki。

### 直接从看板创建报表

报表是把洞察送达人们邮箱的有力手段。现在你可以用 Share 按钮从任意看板直接创建报表。与细粒度访问控制结合时尤其有用——你可以授予 Editor 或 Viewer 在 Grafana 中创建报表的权限。更多内容见[关于报表的文档](https://grafana.com/docs/grafana/latest/enterprise/reporting/?pg=grafana-8-2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more&plcmt=in-text)。

## 获取更多信息

想快速了解更多的特性，可以看我们的 [8.2 新特性](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v8-2/?pg=grafana-8-2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more&plcmt=in-text)页面。完整的新特性、变更与缺陷修复列表，请查阅[文档](https://grafana.com/docs/?pg=grafana-8-2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more&plcmt=in-text)与[发布说明](https://grafana.com/docs/grafana/latest/release-notes/release-notes-8-2-0/?pg=grafana-8-2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more&plcmt=in-text)。也欢迎到我们的[社区论坛](https://community.grafana.com/?pg=grafana-8-2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more&plcmt=in-text)讨论任何新特性、工作流，或如何把这些改动融入你的看板、查询与可视化。

## 升级 Grafana

[现在下载或在云端试用 Grafana 8.2](https://grafana.com/get/?utm_source=blog&utm_campaign=v82&pg=grafana-8-2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more&plcmt=in-text)。

关于升级 Grafana 安装的更多信息，请参阅[升级指南](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=grafana-8-2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more&plcmt=in-text)。

## 致谢

衷心感谢所有通过提交 PR、缺陷报告和反馈做出贡献的 Grafana 用户！

## 总结

- **插件目录默认开启，是这个版本最实在的改动。** 它把「装插件 → 改配置 → 重启」三步变成了一次点选，代价是 Grafana 需要具备写入插件目录的权限；在只读文件系统或容器化部署里，这一点要先确认清楚。
- **财年起始月份是可配置项，不是自动推断。** 选完之后财季的边界才正确，默认设置不会替你的组织做决定；用 SLA/SLO 看板的话，别忘了把这项同步给团队。
- **image renderer 的 P95 数字要和并发数一起读。** 20 秒到 5 秒的改善主要来自消除排队，而不是把单张渲染变快；内存不足导致的无头浏览器崩溃，才是「偶发超时」的常见根因。
- **细粒度访问控制的意义在于解耦「能改数据源」与「是 Admin」。** 数据源权限一旦独立，就能让业务团队维护自己的查询源，而不用把人升成全局管理员。
- **usage insights 导出为服务器日志是一项兼容性很强的改动。** 它让原本只进 Loki 的数据可以走你已有的日志管道，等于把「谁在看哪块看板」纳入了现有排障链路。
- 一句话：8.2 没有新面板，但把插件安装、时间语义、权限粒度、渲染性能这四件日常摩擦最大的事各推了一步。

