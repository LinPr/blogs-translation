# Grafana 2.0 正式发布

> 原文标题：Grafana 2.0 Released
> 原文链接：https://grafana.com/blog/grafana-2-0-released/
> 发布日期：2015-04-21

---

## 核心要点

- Grafana 2.0 stable 于 2015-04-21 发布，提供 `deb`、`rpm` 和通用二进制 tar 三种包，并同时维护 APT 与 YUM 仓库。
- 公告把入口明确分成两条：全新安装走各平台指南，已有 1.x 部署则必须先看《Migrating from 1.x to 2.x》。
- 平台不在打包范围内（自编译、非主流发行版）时，唯一路径是按《Building from source》自己构建。
- 官方为这次发布一次性放出了 5 集 screencast（第 3–7 集），覆盖新特性、Debian/Ubuntu 与 RHEL/CentOS 安装、数据源与用户/组织管理、以及 dashboard 入门。
- 发布公告同时点名了 4 家项目赞助方：Squarespace、Dreamhost、Demonware、Mediamath。

## 导读

这篇是 Grafana 2.0 的正式发布公告，回答的是「2.0 到底放出来了没有、我该从哪个入口开始」。结论很短：stable 已可下载，四种安装形态（deb、rpm、tar、Docker）齐备，官方仓库同步更新，此外还有一份新特性导览、一个在线 demo 和 5 集配套视频。读完你能确定自己该走「全新安装」还是「先迁移再安装」这条路，以及在没有官方包的情况下该怎么办。这篇公告本身信息密度不高，它的价值在于把散落在文档站各处的入口一次收拢。

---

Grafana 2.0 stable 现已发布，可以下载使用。

我们提供 `deb`、`rpm` 以及通用的二进制 tar 包供下载，同时也维护 APT 和 YUM 仓库。如果你的平台不在其中，请参阅[从源码构建](https://grafana.com/docs/v2.0/project/building_from_source/?pg=grafana-2-0-released&plcmt=in-text)指南。

- [下载页面](https://grafana.com/get?pg=grafana-2-0-released&plcmt=in-text)
- [在 Debian / Ubuntu 上安装](https://grafana.com/docs/installation/debian/?pg=grafana-2-0-released&plcmt=in-text)
- [在基于 RPM 的 Linux 上安装（CentOS、Fedora、OpenSuse、RedHat）](https://grafana.com/docs/installation/rpm/?pg=grafana-2-0-released&plcmt=in-text)
- [通过 Docker 安装](https://grafana.com/docs/installation/docker/?pg=grafana-2-0-released&plcmt=in-text)
- [从 1.x 迁移到 2.x](https://grafana.com/docs/v2.0/installation/migrating_to2/?pg=grafana-2-0-released&plcmt=in-text)

> 💡 **译注**：一个看起来只是「版本号 +1」的发布，为什么需要单独的迁移指南？因为 2.0 是 Grafana 第一次自带后端服务（Go 编写）。1.x 是一堆静态文件，扔给 nginx 就能跑，dashboard 存在 Elasticsearch / InfluxDB 或本地文件里；2.0 起多了一个需要启动的进程、一份 `grafana.ini`、以及内嵌数据库里的 dashboard 与用户数据。所谓「迁移」主要不是改 dashboard 的 JSON——那部分是向后兼容的——而是把安装布局、配置项和数据落点从「无状态前端」搬到「有状态服务」。这也是公告把安装指南和迁移指南并列在下载链接下面的原因：选错入口，后面每一步都会别扭。

![公告给出的获取路径：先判断现有部署是不是 1.x，是则先迁移再安装；否则按平台在 deb / rpm / Docker / 自编译四条渠道里选一条。](/images/posts/grafana/013-grafana-2-0-released/01-acquire-paths.svg)

## Grafana v2.0 的新特性

- 阅读 [Grafana 2.0 新特性](https://grafana.com/docs/guides/whats-new-in-v2/?pg=grafana-2-0-released&plcmt=in-text)一文
- 试用更新后的 [demo 站点](https://play.grafana.org)
- 观看 screencast《Grafana 2.0 有哪些新东西》（<https://www.youtube.com/watch?v=FC13uhFRsVw&list=PLDGkOdUX1Ujo3wHw9-z5Vo12YLqXRjzg2&index=3>）

## 新的 Grafana screencast 剧集

配合这次发布，现在新增了 5 集 screencast。

- [第 3 集 - Grafana 2.0 新特性](https://www.youtube.com/watch?v=FC13uhFRsVw&list=PLDGkOdUX1Ujo3wHw9-z5Vo12YLqXRjzg2&index=3)
- [第 4 集 - 在 Ubuntu / Debian 上安装与配置](https://www.youtube.com/watch?v=JY22EBOR9hQ&list=PLDGkOdUX1Ujo3wHw9-z5Vo12YLqXRjzg2&index=4)
- [第 5 集 - 在 Redhat / Centos 上安装与配置](https://www.youtube.com/watch?v=E-gMFv84FE8&index=5&list=PLDGkOdUX1Ujo3wHw9-z5Vo12YLqXRjzg2)
- [第 6 集 - 添加数据源、用户与组织](https://www.youtube.com/watch?v=9ZCMVNxUf6s&index=6&list=PLDGkOdUX1Ujo3wHw9-z5Vo12YLqXRjzg20)
- [第 7 集 - 构建 dashboard 的入门指南](https://www.youtube.com/watch?v=sKNZMtoSHN4&list=PLDGkOdUX1Ujo3wHw9-z5Vo12YLqXRjzg2&index=7)

> 💡 **译注**：第 3 到第 7 集是连着排的，而公告只说「新增 5 集」——说明这套 screencast 是围绕 2.0 重新录制的完整系列，第 1、2 集讲的是 1.x 时代的内容。对当时的使用者来说，视频比文档更重要：2.0 新增了数据源 UI、Organization 与角色这些「只在浏览器里操作」的东西，纯文字文档很难讲清点击顺序。第 6 集把「数据源、用户、组织」放进同一集，也顺带说明了 2.0 的一个隐含前提——你必须先有组织，才能往里挂数据源和用户。

## 感谢项目赞助方

- [Squarespace](http://www.squarespace.com)
- [Dreamhost](http://www.dreamhost.com)
- [Demonware](http://www.demonware.net)
- [Mediamath](https://developer.mediamath.com/OpenSource)

---

## 总结

- **发布公告是路由表，不是说明书**：这篇只负责告诉你「去哪」，真正的安装细节、新特性清单、迁移步骤全在外链的几篇文档里，照着点进去即可。
- **升级前先分清 1.x 与全新安装**：2.0 引入了后端进程与内嵌存储，1.x 的部署形态（静态目录 + 外部存储）不能原地复用，先读迁移指南能省掉大量「为什么起不来」。
- **优先用仓库而不是 tar 包**：APT / YUM 仓库意味着后续小版本可以跟着包管理器升级；手工 tar 包每次都要自己覆盖并处理配置，长期成本更高。
- **没有官方包的平台别硬试**：直接按《Building from source》编译，比想办法拆 `deb` 再改路径要干净。
- **视频是这一版的补充文档**：数据源 UI、Organization、角色这些纯浏览器侧的操作，5 集 screencast 讲得比文字直白，值得在部署前先过一遍第 3、6 集。
- 一句话：2.0 把 Grafana 从「一个前端」变成了「一个需要部署和运维的服务」，这篇公告的所有链接都是围绕这个转变组织的。
