# ⚠️ 限制、条款与常见坑

## 🚦 频率限制（Rate Limit）

- 免费 API key 实测**并发 6 会触发 `429 Too Many Requests`**。
- 建议：**并发 ≤3**，遇到 `429` 或 `5xx` 用**指数退避重试**（0.5s → 1s → 2s → 4s，最多重试 3–4 次）。
- 批量查询时串行或小并发，不要一口气并行发几十个请求。
- `scripts/ebird.py` 已内建上述退避重试，并尊重 `Retry-After` 响应头（v2 起）。

## 📜 使用条款

- 免费 key **限非商业用途**。商用需联系 eBird 授权。
- 数据时间范围：所有 `recent` 观察端点 `back` 最大 **30 天**。历史全量数据需申请 **eBird Basic Dataset (EBD)**（CSV 数据包，非 API）。

## 🕳️ 常见坑

| # | 坑 | 正确做法 |
|---|-----|----------|
| 1 | 路径后缀 `.json` 已废弃（v3.23, 2021-01-21 起） | 统一用 `?fmt=json` 或依赖默认 JSON |
| 2 | 大写 ID 字段已弃用（`locID`、`subID`） | 用小写 `locId`、`subId` |
| 3 | `locale=zh` / `sppLocale=zh` 返回**繁体台湾名**（如「鉛色水鶇」） | 大陆常用名（如「红尾水鸲」）需自行维护别名映射表 |
| 4 | 热点端点默认返回 **CSV** | 转 JSON 用 `?fmt=json`（部分端点支持） |
| 5 | 路径细节易错：地区热点 `/ref/hotspot/{regionCode}`（**无 `list` 中段**）；相邻地区 `/ref/adjacent/{regionCode}`（**无 `region` 中段**） | 以 `references/endpoints.md` 为准 |
| 6 | 某时间窗内无记录时返回空数组 `[]` | 这是正常空结果，不是错误 |

## ❓ FAQ

**Q: 如何申请 key？**
A: [ebird.org/api/keygen](https://ebird.org/api/keygen) 免费申请，不过期，仅限非商业用途。

**Q: 如何查某物种的 speciesCode？**
A: 调用 `/ref/taxonomy/ebird?species=...` 单查，或 `/ref/taxonomy/ebird?locale=zh` 拉全量名录本地搜索。

**Q: 为什么有些官方文档端点调不通？**
A: `/product/checklist/{subId}`（404）和 `/ref/taxon/find`（403）当前不可用，勿调用。

**Q: 离线/无 key 时能用吗？**
A: API 调用不能（所有端点都需要 key）。但仓库自带的离线验证可以：`python tests/test_ebird.py` 与 `python tests/check_docs.py` 均无需 key、无需网络。
