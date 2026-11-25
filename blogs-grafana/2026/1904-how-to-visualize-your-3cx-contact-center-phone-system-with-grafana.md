# 如何用 Grafana 可视化你的 3CX 呼叫中心电话系统

> 原文标题：How to visualize your 3CX contact center phone system with Grafana
> 原文链接：https://grafana.com/blog/how-to-visualize-your-3cx-contact-center-phone-system-with-grafana/
> 发布日期：2026-01-07

---


## 核心要点

- 3CX app 插件被设计为与 3CX Data Connectors 无缝配合，后者把 PBX 数据导出到任何受支持的数据库
- 3CX 为配置它们提供了详细指南，因此很容易适配你的基础设施需求
- 随后 Grafana 从该数据库读取数据，渲染出一整套专为 3CX 部署创建的仪表盘
- 这让你更容易定位瓶颈、优化排班、调整呼叫路由，并提升整体通信策略的可靠性与有效性
- 在 Grafana 中可视化这些指标，能让你更深入地理解电话系统实时的运行状况

## 导读

在 Grafana 中可视化这些指标，能让你更深入地理解电话系统实时的运行状况。那些在原始通话日志里很难看出的模式——比如呼入量激增、等待时间拉长、坐席负载不均，或重复出现的呼叫失败——会立刻变得可见。（全文分 1 个小节展开。）

---

这让你更容易定位瓶颈、优化排班、调整呼叫路由，并提升整体通信策略的可靠性与有效性。

## 3CX for Grafana 插件如何工作？

3CX app 插件被设计为与 **3CX Data Connectors** 无缝配合，后者把 PBX 数据导出到任何受支持的数据库。目前包括 [Google BigQuery](https://www.3cx.com/docs/google-bigquery-configuration/)、[Amazon RDS PostgreSQL](https://www.3cx.com/docs/aws-postgresql-configuration/)、[Standalone PostgreSQL](https://www.3cx.com/docs/postgresql-configuration/)、[MySQL](https://www.3cx.com/docs/mysql-configuration/) 和 [Microsoft SQL Server](https://www.3cx.com/docs/microsoft-sql-server-configuration/)。3CX 为配置它们提供了[详细指南](https://www.3cx.com/docs/)，因此很容易适配你的基础设施需求。

随后 Grafana 从该数据库读取数据，渲染出一整套专为 3CX 部署创建的仪表盘。

下图示意这条数据链路：

```
  ┌──────────────┐   导出 CDR/统计   ┌─────────────────────┐
  │  3CX PBX     │──────────────────▶│ 目标数据库          │
  │  呼叫中心    │  Data Connectors  │ BigQuery / PG /     │
  └──────────────┘                   │ MySQL / SQL Server  │
                                     └──────────┬──────────┘
                                                │ SQL 查询
                                                ▼
                                     ┌─────────────────────┐
                                     │  Grafana            │
                                     │  3CX 预置仪表盘     │
                                     │  （呼入/等待/坐席） │
                                     └─────────────────────┘
```

这种架构在性能、成本和存储策略上给了你灵活性，让你可以挑选最符合需求的数据库存储。

> 💡 **译注**：这里的关键设计是"解耦"——插件不直连 PBX，而是读数据库。好处是 Grafana 侧只承担查询与渲染，不介入通话链路，也不会因为看板查询压力影响电话系统；代价是数据有导出延迟（取决于 Data Connector 的同步频率），因此这套方案适合做运营分析与容量规划，不适合做秒级的实时告警。

---

## 总结

**关键结论**

- 3CX app 插件被设计为与 3CX Data Connectors 无缝配合，后者把 PBX 数据导出到任何受支持的数据库
- 3CX 为配置它们提供了详细指南，因此很容易适配你的基础设施需求
- 随后 Grafana 从该数据库读取数据，渲染出一整套专为 3CX 部署创建的仪表盘

**行文脉络**

- 3CX for Grafana 插件如何工作？

*（本段由正文结构与核心要点自动整理。）*
