# 感知副本的路由（Replica-aware routing）开启公开 Beta

> 原文标题：Replica-aware routing public beta
> 原文链接：https://clickhouse.com/blog/replica-aware-routing-public-beta
> 发布日期：2026-09-15
> 原文作者：Amy Chen and Jan Mensch

---

## 核心要点

- ClickHouse Cloud 的**副本感知路由**进入 Public Beta，面向 Enterprise 客户，通过服务设置页开启；标准云账号和 BYOC 都能用。
- 它只做一件事：把同一个路由 key 的请求固定发往**同一个副本**，从而让临时表、命名会话、以及「写后立即读」在多副本服务上成立。
- HTTP 侧用任意自定义 header（示例是 `X-ClickHouse-Replica-Tag`），native 侧用 `--tls-sni-override`；两者都落到 Envoy 的一致性哈希环上，不同取值会哈希到不同副本。
- 实现上从 L4 换到 L7：L4 代理只看得到 TCP 包，L7 的 Envoy 能读进请求内部；早期用 `session_id` 做 key 的方案放弃，因为 ClickHouse 在 HTTP 协议下一个 session 同时只允许一条查询。
- native 方案把「路由用的主机名（SNI）」和「校验证书用的主机名（`--host`）」解耦，因此可以复用已有的区域证书，不用为每个实例签发新证书。
- 粘性是**尽力而为**，不是保证：升级、重启、扩缩容都会重新洗牌，临时表和 session 设置可能需要重建；它也不是工作负载隔离——目标副本仍然服务其他流量。

## 导读

这篇文章回答一个很常见的困惑：为什么刚建的临时表，一秒后查就报「表不存在」。原因是多副本服务里，session 级对象只存在于创建它的那个副本上，而后续查询可能被负载均衡到别处。ClickHouse 的解法是把同一个 key 固定哈希到同一副本，这篇文章讲清了怎么用（HTTP header 与 SNI override）、为什么要从 L4 换成 L7、以及哪些场景值得用它、哪些坑必须提前知道。

---

## 引言 {#introduction}

想象你建了一张临时表，一秒后跑查询去读它，结果报错说表不存在。

这不算通常意义上的 bug。对于有多副本的服务，你的 ClickHouse 临时表和命名会话只存在于创建它们的那个副本上。后续查询有可能被负载均衡到另一个副本，于是看起来就像从来没建过一样。

这就是我们做副本感知路由的原因：让你始终能访问到自己的东西。它只做一件简单的事——把你的请求发往同一个副本。除了临时会话和临时表访问，它还为「写后读一致性」这类体验打开了门。

今天我们想展示怎么用它、我们是怎么实现的，当然还有什么时候该用它。副本感知路由现已向 Enterprise 客户开放 Public Beta，很快也会来到你附近的一个组织。

## 工作原理 {#how_it_works}

![replica-aware routing 的路由链路：L7 代理能读请求内容，所以路由键可以放在 header 或 SNI 里](/images/posts/clickhouse/blog-0806-replica-aware-routing-public-beta/01-flow.svg)


我们把它放进「写后读一致性」这个用例里讲。如果你走 HTTP，只需要在查询里带上一个你自选的 header；如果走 native，只需要覆写 SNI 值。

```bash
### Replica-aware routing over HTTP

# Write, tagged with a routing key
echo "INSERT INTO events VALUES (now(), 'signup')" | curl \
  -H 'X-ClickHouse-User: default' \
  -H 'X-ClickHouse-Key: <password>' \
  -H 'X-ClickHouse-Replica-Tag: amy_test' \
  'https://<host>:8443/' -d @-

# Read it back on the same replica, using the same tag
echo 'SELECT count() FROM events' | curl \
  -H 'X-ClickHouse-User: default' \
  -H 'X-ClickHouse-Key: <password>' \
  -H 'X-ClickHouse-Replica-Tag: amy_test' \
  'https://<host>:8443/' -d @-

### Replica-aware routing over native

# Write with routing key
clickhouse client --user default \
	--password <password> \
	--host <host> \
	--query "INSERT INTO events VALUES (now(), 'signup')" \
	--secure \
	--tls-sni-override jan_key.sticky.<host>

# Read with routing key
clickhouse client --user default \
	--password <password> \
	--host <host> \
	--query 'SELECT count() FROM events' \
	--secure \
	--tls-sni-override jan_key.sticky.<host>
```

就这些 🙂 请求带着相同的 `X-ClickHouse-Replica-Tag` 或 SNI 覆写值，因此会落到同一个副本上，读就能看到刚写的数据——即便其他副本还在追赶复制。换一个值就会独立哈希，可能落到别的地方。

> 💡 **译注**：这里的哈希 key 是「你自己定的」，不是 ClickHouse 生成的 session 标识。这一点很关键：它把「粘性」变成了客户端可控的属性，你可以让一个逻辑会话、一个 ETL 作业、甚至一整个租户共用一个 key；但也意味着粘性的正确性完全依赖客户端在整段交互里传同一个值，中途换了就等于换了副本。

## 什么时候该用它？ {#when_should_you_reach_for_it}

和任何工具一样，副本感知路由值得为特定任务拿出来用。有三类场景反复出现。

**你在用临时表或命名会话。** 会话作用域的对象只存在于创建它的那个副本上。整个会话复用同一个路由 key，查询就会在同一个副本上执行。

**你希望副本缓存保持热态。** 当同一个副本持续服务同一份工作负载，它的本地缓存会保持热态：文件系统缓存、解压后的块、惰性加载的主键和索引、查询缓存。（实话实说：我们的分布式缓存才是这件事的长期正解，但副本内存里依然有有价值的缓存。）

**写后读的一致性。** 在多副本服务上，一个副本上的写入在复制追上之前，可能在别的副本上不可见。用副本感知路由，你可以读到自己的写入，即使其他副本还在追赶。这对交互式应用、以及「插入后先校验再继续」的 ETL 作业很实用。与此相关，如果你改了 schema 而它还没同步到所有副本，用副本感知路由能确保你插入时用的是新 schema，避免报错。

## 我们是怎么实现的 {#how_we_built_this}

### 找一个可以哈希的 key

我们的代理层建立在 Istio 和 Envoy 之上。Istio（更准确说是 Istio Pilot）管理配置，Envoy 是数据平面，是真正搬字节的那个代理。

我们做粘性路由的初始方案是用基于 URL 的子域名。但这个方案扩不起来，因为证书服务商那边有证书数量限制。头脑风暴之后，我们想到：如果跑 L7 代理而不是 L4 代理，Envoy 就能读进请求本身，比如一个查询参数，并据此路由。L4 代理不行，因为 Envoy 只能看到 TCP 包。

第一种方案是用 `session_id`，但后来放弃了，因为 [ClickHouse 在一个 session 内同时只允许一条查询](https://clickhouse.com/docs/concepts/features/interfaces/http#using-clickhouse-sessions-in-the-http-protocol)。这显然不理想！

作为 `session_id` 的替代，我们选了一个 ClickHouse 会直接忽略的 header。我们为 ClickHouse 专有设置使用 [`X-ClickHouse` 命名空间](https://clickhouse.com/docs/reference/functions/regular-functions/other-functions#getClientHTTPHeader)。客户通过 header 传一个值 → Envoy 用它做一致性哈希 → 请求被路由到某个副本。

你可以自己试。下面的命令会反复调用你的实例并打印出服务它的副本主机名。启用基于 HTTP 的粘性路由后，你会一直看到同一个副本。请先确认集群里至少有两个副本；如果只有一个，这个演示就没那么精彩了 😉

```bash
while true; do
  echo 'select hostname()' | curl \
    'https://abcdefghij.eu-west-1.aws.clickhouse.cloud:8443' \
    -H 'X-ClickHouse-Replica-Tag: some-string' \
    -H 'X-ClickHouse-User: YOUR-USER' \
    -H 'X-ClickHouse-Key: YOUR-PASSWORD' \
    -d @-
done
```

### native 支持

但我们不能只停在 HTTP。我们的客户也会用 native 连接。

回想最初的限制：为每个使用粘性路由的实例签发新证书，扩不起来。那如果直接复用已有的证书呢？

ClickHouse 客户端提供了覆写 Server Name Indication（SNI）的方式。

```bash
clickhouse client --help | grep tls-sni-override
#  --tls-sni-override arg   Override the SNI host name used for TLS connections
```

如果在 TLS 连接过程中，你能校验那张全局证书，但把 SNI 用于路由呢？这正是我们 native 支持背后的想法。

```bash
while true; do
  clickhouse client \
    --host abcdefghij.eu-north-1.aws.clickhouse.cloud \
    --secure \
    --tls-sni-override some_string.sticky.abcdefghij.eu-north-1.aws.clickhouse.cloud \
    --query 'select hostname()'
done
```

`--host` 是我们在证书里要校验的主机名。`--secure` 表示这个连接应使用 TLS。`--tls-sni-override` 是拿来做路由的。客户端会校验区域证书；同时我们发出 SNI 值，Envoy 对它做哈希并据此路由。这跟最初方案是同一套「对主机名做环哈希」的机制，只是加了个新技巧：`--tls-sni-override` 把「用来路由的主机名（SNI）」和「用来校验证书的主机名（`--host`）」解耦了。

在 Golang 里大概是这样：

```go
tlsConfig.ServerName = sniOverride
// disable the default check. If we don't disable then our
// client will try to match some_string.sticky.abcdefghij.eu-north-1.aws.clickhouse.cloud
// which the cert does not cover
tlsConfig.InsecureSkipVerify = true

tlsConfig.VerifyPeerCertificate = func(rawCerts [][]byte, _ [][]*x509.Certificate) error {
	// get all the certs
	certs := make([]*x509.Certificate, 0, len(rawCerts))
	for _, raw := range rawCerts {
		cert, err := x509.ParseCertificate(raw)
		if err != nil {
			return err
		}
		certs = append(certs, cert)
	}

	// error if no certs
	if len(certs) == 0 {
		return fmt.Errorf("no certificate presented by %s", dialHost)
	}

	// check the --host instead of the SNI value
	// pool is for intermediate certs
	opts := x509.VerifyOptions{DNSName: dialHost, Intermediates: x509.NewCertPool()}

	for _, cert := range certs[1:] {
		opts.Intermediates.AddCert(cert)
	}

	// validate the leaf cert, which
	// abcdefghij.eu-north-1.aws.clickhouse.cloud
	_, err := certs[0].Verify(opts)
	return err
}
```

现在你有两种方式使用副本感知路由：一种走 HTTP 用 header，一种走 native 用 SNI 覆写。

## 几点需要留意 {#a_few_things_to_keep_in_mind}

几个诚实的提醒，免得生产上出现意外。

- **粘性是尽力而为，不是保证。** 任何改变服务形态的事情都可能打乱路由，让查询落到另一个副本。这包括升级、重启、扩容或缩容。发生这种情况时，一个 key 可能被迁到别的副本，你依赖的临时表或 session 设置就需要重建。一句 `SELECT hostName()` 随时能告诉你自己在哪。
- **它不是工作负载隔离。** 副本路由决定哪个副本处理某个请求，但那个副本仍在服务其他流量。
- **仅限 Enterprise。** 该功能正在向 Enterprise 套餐推出，可在服务设置页开启。如果你的账号还没轮到，可以提一张支持工单让它提前打开。

![在服务设置页启用副本感知路由](https://clickhouse.com/uploads/replica_aware_routing_sep2026_image1_bce123ed79.png)

## TLDR {#tldr}

如果你只想要要点，这里是 🙂 副本感知路由把你的查询路由到同一批副本。Enterprise 套餐账号可以通过 HTTP 或 native 连接使用，标准 ClickHouse Cloud 账号和 BYOC 都支持。只要记住粘性是尽力而为。更多信息见[文档](https://clickhouse.com/docs/products/cloud/features/infrastructure/replica-aware-routing)。查询愉快！

---

## 立即开始

想看看 ClickHouse 在你自己的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获赠 300 美元的免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1992-get-started-today-sign-up&utm_blogctaid=1992)

---

## 总结

- **先判断问题是不是「副本漂移」。** 临时表/命名会话突然消失、写完马上读不到、schema 变更后插入报错——这些症状同源，都是请求被均衡到了另一个副本。
- **客户端要保证 key 的语义边界。** 一个逻辑会话用一个 key、一个 ETL 作业用一个 key，中途千万别换；换了就等于换了副本，而 ClickHouse 不会给你任何提示。
- **L7 是这套方案的前提。** L4 代理只看到 TCP 包，无法读请求内容；把路由 key 放进 header 或 SNI，Envoy 才能在一致性哈希环上定位副本。
- **证书约束推动了 SNI 方案。** 按实例签发子域名证书无法规模化，把「校验用主机名」与「路由用主机名」解耦，才能复用区域证书。
- **不要把它当隔离或多副本一致性用。** 粘性会被扩缩容和升级打断，且目标副本依然服务其他流量；真正的缓存与一致性诉求应优先考虑分布式缓存与复制机制。

一句话概括：副本感知路由用一个客户端自选的 key 把请求钉在同一副本上，解决的是会话级状态与写后读，而不是隔离与强一致。
