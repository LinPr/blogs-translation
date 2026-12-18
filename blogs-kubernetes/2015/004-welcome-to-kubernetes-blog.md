# 欢迎来到 Kubernetes 博客！

> 原文标题：Welcome to the Kubernetes Blog!
> 原文链接：https://kubernetes.io/blog/2015/03/welcome-to-kubernetes-blog/
> 发布日期：2015-03-00

---

## 核心要点

- 这是 Kubernetes 官方博客的开篇文章，由 Google 的 Kit Merker 于 2015 年 3 月 20 日发布。
- 博客定位为发布 release notes、how-to 教程、活动信息，偶尔也会放一些与技术无关的轻松内容。
- 官方鼓励正在使用或参与贡献 Kubernetes 的人投稿客座文章。
- 开篇同时汇总了当时其他站点上的 9 篇 Kubernetes 相关文章，作为外部阅读入口。

## 导读

这是 Kubernetes 官方博客的开篇文章，由 Google 的 Kit Merker 于 2015 年 3 月 20 日发布；博客定位为发布 release notes、how-to 教程、活动信息，偶尔也会放一些与技术无关的轻松内容；官方鼓励正在使用或参与贡献 Kubernetes 的人投稿客座文章。

---

# 欢迎来到 Kubernetes 博客！

作者：**Kit Merker（Google）**
2015 年 3 月 20 日，星期五

欢迎来到全新的 Kubernetes 博客。关注这个博客，了解 Kubernetes 开源项目的最新动态。我们计划在这里发布版本说明、操作指南、活动信息，偶尔也会放一些与技术无关的轻松内容。

如果你正在使用 Kubernetes 或为项目做贡献，并且想写一篇客座文章，[请告诉我](mailto:kitm@google.com)。

作为开场，这里是其他站点上近期关于 Kubernetes 的文章汇总：

- [Scaling MySQL in the cloud with Vitess and Kubernetes](http://googlecloudplatform.blogspot.com/2015/03/scaling-MySQL-in-the-cloud-with-Vitess-and-Kubernetes.html)
- [Container Clusters on VMs](http://googlecloudplatform.blogspot.com/2015/02/container-clusters-on-vms.html)
- [Everything you wanted to know about Kubernetes but were afraid to ask](http://googlecloudplatform.blogspot.com/2015/01/everything-you-wanted-to-know-about-Kubernetes-but-were-afraid-to-ask.html)
- [What makes a container cluster?](http://googlecloudplatform.blogspot.com/2015/01/what-makes-a-container-cluster.html)
- [Integrating OpenStack and Kubernetes with Murano](https://www.mirantis.com/blog/integrating-openstack-and-kubernetes-with-murano/)
- [An introduction to containers, Kubernetes, and the trajectory of modern cloud computing](http://googlecloudplatform.blogspot.com/2015/01/in-coming-weeks-we-will-be-publishing.html)
- [What is Kubernetes and how to use it?](http://www.centurylinklabs.com/what-is-kubernetes-and-how-to-use-it/)
- [OpenShift V3, Docker and Kubernetes Strategy](https://blog.openshift.com/v3-docker-kubernetes-interview/)
- [An Introduction to Kubernetes](https://www.digitalocean.com/community/tutorials/an-introduction-to-kubernetes)

云上开发愉快！

> 💡 **译注**：这篇文章发布时 Kubernetes 仍托管在 `GoogleCloudPlatform/kubernetes` 仓库下，尚未捐给 CNCF（CNCF 成立于 2015 年 7 月）。文中链接指向的 `googlecloudplatform.blogspot.com` 也说明当时的叙事重心仍然是 Google Cloud 自家的容器服务。

下图示意 2015 年 3 月时 Kubernetes 相关内容的分散状态，以及这个博客想扮演的“聚合入口”角色：

```
     分散的一手内容源                     聚合层                  读者
  ┌────────────────────┐
  │ GCP Blog           │──┐
  ├────────────────────┤  │
  │ Mirantis Blog      │──┤       ┌────────────────┐      ┌──────────────┐
  ├────────────────────┤  ├──────▶│ Kubernetes     │─────▶│ 社区读者      │
  │ OpenShift Blog     │──┤       │ 官方博客        │      │ 开发者 / 运维 │
  ├────────────────────┤  │       │ （本篇为第 1 篇）│      └──────────────┘
  │ DigitalOcean       │──┤       └────────────────┘
  ├────────────────────┤  │                ▲
  │ CenturyLink Labs   │──┘                │
  └────────────────────┘                   │ 后续自主产出
                                     ┌─────┴──────┐
                                     │ Release    │
                                     │ Notes /    │
                                     │ How-to     │
                                     └────────────┘
```

开篇文章的性质决定了它不发布原创技术内容，而是先做一轮外部文章索引，把读者的注意力收拢到官方渠道上来。

- ←上一篇
- [下一篇→](https://kubernetes.io/blog/2015/03/kubernetes-gathering-videos/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

**关键结论**

- 这是 Kubernetes 官方博客的开篇文章，由 Google 的 Kit Merker 于 2015 年 3 月 20 日发布
- 博客定位为发布 release notes、how-to 教程、活动信息，偶尔也会放一些与技术无关的轻松内容
- 官方鼓励正在使用或参与贡献 Kubernetes 的人投稿客座文章

*（本段由正文结构与核心要点自动整理。）*
