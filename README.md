# web-access-troubleshooting

「网站打不开」的分层排查清单。按 **DNS → TCP → TLS → HTTP** 四层逐层排除，
每一层都有对应的验证命令，能定位到具体哪一环断了，而不是在浏览器里反复刷新。

## 为什么分层

浏览器只给你一句「无法访问此网站」，这句话覆盖了至少六种完全不同的故障。
真正有用的是错误码和它所属的层：

| 错误 | 所属层 | 典型原因 |
|---|---|---|
| `ERR_NAME_NOT_RESOLVED` | DNS | 记录不存在，或本地缓存过期 |
| `ERR_CONNECTION_TIMED_OUT` | TCP | 链路阻断，或服务端无响应 |
| `ERR_CONNECTION_RESET` | TCP | 中间设备主动切断 |
| `ERR_CERT_DATE_INVALID` | TLS | 证书过期，或系统时间偏差 |
| `ERR_CERT_AUTHORITY_INVALID` | TLS | 签发机构不在信任链 |
| `ERR_EMPTY_RESPONSE` | HTTP | 后端进程崩溃，或反代缺 upstream |
| `ERR_TOO_MANY_REDIRECTS` | HTTP | 跳转互指，或 Cookie 失效 |
| `HTTP 502 / 503 / 504` | HTTP | 网关拿不到后端 / 过载 / 超时 |

## 四层验证命令

### 一、DNS

```bash
nslookup example.com 223.5.5.5
nslookup example.com 8.8.8.8
dig +short example.com @119.29.29.29
```

两个解析器返回不一致，说明本地 DNS 缓存或运营商 LocalDNS 有问题。
清缓存：

```bash
# Windows
ipconfig /flushdns

# macOS
sudo dscacheutil -flushcache
sudo killall -HUP mDNSResponder
```

运营商 LocalDNS 缓存已下线节点的记录，表现是「解析出 IP 但连不上」——本地看着一切正常，
实际指向一台已经迁走的机器。

### 二、TCP

```bash
nc -zv example.com 443
curl -s -o /dev/null -w 'connect=%{time_connect} total=%{time_total}\n' https://example.com
```

`time_connect` 超过 1 秒，说明握手阶段就有问题，通常是链路质量或对方拥塞。
`nc` 超时且 `curl` 也超时，基本可以排除浏览器侧的嫌疑。

注意 `ping` 不通不代表站点挂了。很多站点为防扫描本来就禁 ICMP。

### 三、TLS

```bash
openssl s_client -connect example.com:443 -servername example.com </dev/null 2>&1 | head -20
```

看三件事：证书有效期、证书链是否完整、SAN 是否包含你访问的域名。

三个高频坑：

1. 证书过期但服务端没换
2. 中间设备做了 SSL 解密并替换证书，签发机构不在信任列表
3. 系统时间偏差过大，本地判定证书未生效或已过期（虚拟机和长期休眠的机器常见）

```bash
# 校时
sudo ntpdate -u ntp.aliyun.com
```

### 四、HTTP

```bash
curl -I https://example.com
curl -s -o /dev/null -w '%{http_code} %{time_total}\n' https://example.com
```

- `502` 网关拿不到后端响应，通常是后端挂了或 upstream 写错
- `503` 服务过载或维护中
- `504` 网关等后端超时

以上三个都是服务端问题，本地怎么折腾都没用。

- `403` 明确拒绝，看是 IP 被封、UA 被拦还是地区限制
- `404` 路径不存在，多半是地址写错或页面被删且没做跳转

## 常见误判

- **重装浏览器**：覆盖不到 DNS / TCP / TLS，属无效操作
- **清「所有浏览数据」**：真正脏的是 DNS 缓存或会话，不是历史记录
- **重启路由器**：只对本地网络故障有效
- **微信里打不开就判定站点故障**：容器会拦 `X-Frame-Options`、改写 UA，换系统浏览器即可验证

## 排查顺序

固定为 `DNS → TCP → TLS → HTTP`，**不要跳层**。跳层的代价是时间：换浏览器、重装系统
覆盖不到前三层，做完问题还在。

## 延伸材料

- 错误码逐条对照与处理方向：<https://www.2132027.company/errcode.html>
- 五步顺序排查流程：<https://www.2132027.company/steps.html>
- 分地区、分运营商的差异记录：<https://www.2132027.company/diqu/beijing-dabukai.html>

## License

MIT