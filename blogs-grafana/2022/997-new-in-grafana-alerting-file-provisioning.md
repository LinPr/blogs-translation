# Grafana Alerting 新特性：文件 provisioning

> 原文标题：New in Grafana Alerting: File provisioning
> 原文链接：https://grafana.com/blog/new-in-grafana-alerting-file-provisioning/
> 发布日期：2022-08-26

---

## 核心要点

- Grafana 9.1 为 Grafana Alerting 带来**文件 provisioning**：整套告警栈都可以用磁盘上的文件声明，和已有的数据源、dashboard provisioning 一致。
- 执行时机只有一次——**Grafana 启动时**读取 `<provisioning>/alerting` 目录，之后要重新应用必须调用 provisioning API 的 reload 端点。
- 语义是**声明式 diff**：读到的文件里新增的对象被插入、变化的被更新、文件中已删掉的对象会从 Grafana 侧删除。
- 被 provisioning 的对象在 UI 中标记为 **Provisioned** 且不可编辑，避免手工改动在下次启动时被覆盖。
- 在 Kubernetes 上可以把 ConfigMap 挂到 `/etc/grafana/provisioning/alerting`，于是**没有持久化数据库也能保住告警配置**，每次重启或重新部署后资源自动回来；Terraform Grafana provider 也已同步支持同一批告警资源。

## 导读

告警长期是 Grafana 里「最难版本化」的一块：dashboard 和数据源早就能用文件声明，告警规则却只能在 UI 里点。Grafana 9.1 补上了这个缺口，但它的行为边界需要说清楚——只在启动时生效、语义是删旧增新、被托管的对象在 UI 里变成只读。这篇文章交代了这套机制的执行细节、UI 上的可见影响，以及用 ConfigMap 挂载实现「无数据库的告警配置」这一在 Kubernetes 上很实用的组合。读完你应该能判断：哪些团队适合把告警搬进 Git，以及在容器化部署下要不要依赖它替代持久化存储。

---

我们很高兴地宣布，[Grafana Alerting](https://grafana.com/products/alerting/) 的文件 provisioning 已经在 [Grafana 9.1](https://grafana.com/blog/2022/08/16/grafana-9.1-release/) 中到来。这个特性让你可以用磁盘上的文件配置整套告警栈，就像你可能已经在[数据源](https://grafana.com/grafana/plugins/)或 [dashboard](https://grafana.com/grafana/dashboards/) 上做的那样。[Terraform Grafana provider](https://registry.terraform.io/providers/grafana/grafana/latest/docs) 也已更新，允许 provisioning Grafana Alerting 资源。

## Grafana Alerting 的文件 provisioning 如何工作

启动时，Grafana 会在 provisioning 目录的 `alerting` 子目录里查找所有文件。我们为你保留了组织数据的自由：你可以按团队划分，每个团队一个文件；也可以所有团队共用一个大文件；或者按对象类型一个文件——全凭你的偏好。

读取文件后，Grafana 会插入新对象、更新发生变化的对象，并删除旧对象。Provisioning 在启动时只发生一次；如果想重新跑一遍，可以用 [provisioning API](https://grafana.com/docs/grafana/latest/developers/http_api/admin/#reload-provisioning-configurations) 再次触发。

如果想了解如何准备这些文件、每种对象需要哪些字段，可以查阅我们为 Grafana Alerting 写的详细 [provisioning 文档](https://grafana.com/docs/grafana/latest/administration/provisioning/#alerting)。

下图是这条链路的执行顺序——注意「比对」这一步才是关键，它决定了你的文件是权威来源而不是一次性导入：

![文件 provisioning 的执行链：启动时读取 alerting 子目录，与数据库中已有对象做差集，再按增 / 改 / 删写回，结果在 UI 中标记为 Provisioned。](/images/posts/grafana/997-new-in-grafana-alerting-file-provisioning/01-provisioning.svg)

## 文件 provisioning 与 Grafana Alerting UI 的关系

使用文件 provisioning 时，相关对象会在 UI 中被标记为 **Provisioned**，一眼就能看出它们不是手工创建的。

被 provisioning 的对象是不可变的，无法通过 UI 编辑。要修改对象属性，只能改 provisioning 文件，然后重启 Grafana 或调用 reload 端点。这样避免了另一种麻烦：通过 UI 做的改动，会在下次启动或 reload 时被文件 provisioner 覆盖掉。

> 💡 **译注**：为什么这里必须做成「UI 只读」而不是「文件为初始值、UI 可改」？因为文件 provisioning 采用的是**全量声明**语义：每次启动都会把文件内容当作期望状态做一次 diff，文件里没有的对象直接删除。如果允许 UI 修改，那些改动在下一次重启时必然被回滚，读者会看到「改了又变回去」这种难以排查的现象。把它做成只读，是把「唯一事实来源」这件事显式地摆在界面上——代价是改一条告警的阈值也要走一次 Git 提交和 reload，收益是告警配置终于可以 code review、可以回滚。

## 用 Kubernetes 做文件 provisioning

如果你是众多 Kubernetes 用户之一，可以用 Kubernetes ConfigMap 来享受文件 provisioning。只需创建一个或多个 ConfigMap，如下所示：

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
    name: grafana-alerting
data:
    provisioning.yaml: |
        templates:
        - name: my_first_template
          template: the content for my template
```

这个 ConfigMap 可以挂载到你的 Grafana Pod 上，并会在启动时被读取。

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
    name: grafana
spec:
    replicas: 1
    selector:
        matchLabels:
            app: grafana
    template:
        metadata:
            name: grafana
            labels:
                app: grafana
        spec:
            containers:
                - name: grafana
                  image: grafana/grafana:latest
                  ports:
                      - name: grafana
                        containerPort: 3000
                  volumeMounts:
                      - mountPath: /etc/grafana/provisioning/alerting
                        name: grafana-alerting
                        readOnly: false
            volumes:
                - name: grafana-alerting
                  configMap:
                      defaultMode: 420
                      name: grafana-alerting
```

这样就不必为了在 Kubernetes 里使用 Grafana Alerting 而准备持久化数据库——每次重启或重新部署后，所有 provisioned 资源都会自动就位。

**免责声明**：如果你需要保留历史告警，或类似需要 Grafana 历史数据的场景，持久化数据库有时仍然有用。

想进一步了解如何开始使用 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/)——我们在 Grafana Cloud 中提供预置 dashboard、告警等完整能力的 Kubernetes 方案——可以访问 [Kubernetes Monitoring 方案页](https://grafana.com/solutions/kubernetes/)，或查阅 [Kubernetes Monitoring 文档](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/)。

## 进一步了解 Grafana Alerting

文件 provisioning 只是自 [Grafana 9.0](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/) 推出新版 Grafana Alerting 体验以来，我们引入的众多新特性与改进之一。要开始使用 Grafana Alerting，可以看看我们简单易懂的[如何创建 Grafana 告警的视频](https://grafana.com/blog/2022/08/01/grafana-alerting-video-how-to-create-alerts-in-grafana-9/)，点播我们的[ Grafana Alerting 深度讲解](https://grafana.com/go/grafanaconline/2022/grafana-cloud-creating-prometheus-style-alerts/)，或阅读详尽的 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/)。

如果你对文件 provisioning 或 Grafana Alerting 体验有任何反馈，欢迎在 [Grafana GitHub 仓库](https://github.com/grafana/grafana/issues)开 issue，或在我们的 [Grafana Labs Community Slack](https://slack.grafana.com/) 里发起讨论！

*[Grafana Cloud](https://grafana.com/products/cloud/) 是上手指标、日志、链路和 dashboard 最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/)！*

---

## 总结

- **一次启动，一次 diff**：文件 provisioning 不是持续 watch，只在 Grafana 启动时执行一次；改了文件必须重启或调 reload 端点才会生效，这一点和「数据库 provisioning 会自动同步」的直觉不同。
- **全量声明，删旧增新**：文件里不存在的对象会被删除，所以不能把手工创建的对象和文件里的对象混着管——一旦某个对象由文件接管，它就只能从文件里改。
- **UI 只读是有意设计**：Provisioned 标记防止「UI 改了又回滚」的困惑，换来的是告警配置可以进 Git、走 code review、可回滚。
- **Kubernetes 上的实用组合**：ConfigMap → `/etc/grafana/provisioning/alerting` 挂载，让告警配置随 Deployment 一起版本化，不需要为它单独准备持久化数据库；但需要历史告警数据时，数据库仍然不可省。
- **别忘了 Terraform 这条等价路径**：如果团队已经用 Terraform 管 Grafana 资源，provider 已支持同样的告警对象，不必再引入一套文件目录约定。
