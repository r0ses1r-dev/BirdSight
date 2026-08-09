# 🛠️ ebird.py — eBird API v2 CLI

无第三方依赖的 Python 3.8+ 命令行封装，覆盖全部 **20 个已验证端点**，仅使用标准库（`urllib` / `json` / `csv`）。

*A stdlib-only Python 3.8+ CLI covering all 20 verified eBird v2 endpoints.*

## 🚀 用法 / Usage

```bash
export EBIRD_API_KEY=yourkey        # 或用 --key yourkey
python ebird.py obs CN-11 --back 14 --sppLocale zh
python ebird.py geo-recent --lat 39.9 --lng 116.4 --dist 10
python ebird.py hotspot-region CN-11 --fmt json
python ebird.py taxon --species plured1 --locale zh
python ebird.py help                 # 列出全部命令
```

> 💡 flag 两种写法均可：`--back 14` 与 `--back=14`。

## 📖 命令一览 / Commands

### 观察记录

| 命令 | 端点 |
|------|------|
| `obs <regionCode>` | `/data/obs/{regionCode}/recent` |
| `obs-notable <regionCode>` | `/data/obs/{regionCode}/recent/notable` |
| `obs-species <regionCode> [speciesCode]` | `/data/obs/{regionCode}/recent/{speciesCode}` |
| `geo-recent` | `/data/obs/geo/recent` |
| `geo-recent-notable` | `/data/obs/geo/recent/notable` |
| `geo-species --species <code>` | `/data/obs/geo/recent/{speciesCode}` |
| `nearest --species <code>` | `/data/nearest/geo/recent/{speciesCode}` |

### 清单与统计

| 命令 | 端点 |
|------|------|
| `lists <regionCode>` | `/product/lists/{regionCode}` |
| `lists-date <regionCode> --y 2026 --m 7 --d 18` | `/product/lists/{regionCode}/{y}/{m}/{d}` |
| `top100 <regionCode> --y ... --m ... --d ...` | `/product/top100/{regionCode}/{y}/{m}/{d}` |
| `stats <regionCode> --y ... --m ... --d ...` | `/product/stats/{regionCode}/{y}/{m}/{d}` |
| `spplist <regionCode>` | `/product/spplist/{regionCode}` |

### 热点 / 区域 / 分类

| 命令 | 端点 |
|------|------|
| `hotspot-geo` | `/ref/hotspot/geo` |
| `hotspot-info <locId>` | `/ref/hotspot/info/{locId}` |
| `hotspot-region <regionCode>` | `/ref/hotspot/{regionCode}` |
| `region-info <regionCode>` | `/ref/region/info/{regionCode}` |
| `region-list <regionType> <parentCode>` | `/ref/region/list/{regionType}/{parentRegionCode}` |
| `adjacent <regionCode>` | `/ref/adjacent/{regionCode}` |
| `taxon --species <code> --locale zh` | `/ref/taxonomy/ebird` |
| `tax-versions` | `/ref/taxonomy/versions` |

> 💡 `obs-species` 的物种代码既可作位置参数，也可用 `--species` 指定（v2 起修复）：
> ```bash
> python ebird.py obs-species CN-11 plured1
> python ebird.py obs-species CN-11 --species plured1
> ```

## ⚙️ 通用选项 / Flags

| flag | 说明 |
|------|------|
| `--key <key>` | 指定 API key（优先级高于环境变量 `EBIRD_API_KEY`） |
| `--timeout <秒>` | 单次请求超时，默认 `30` |
| `--retries <n>` | 429/5xx 与网络错误重试次数，默认 `3` |
| `--<param> <值>` | 其余 flag 直接映射为 query 参数（如 `--back 14 --dist 10 --fmt json`） |

位置参数依次填充路径参数（`regionCode`、`speciesCode`、日期等）。

## 📏 行为 / Behavior

- **鉴权**：请求头 `X-eBirdApiToken: <key>`
- **热点端点**（`hotspot-*`）默认返回 CSV 并自动解析为 JSON 行；`--fmt json` 可让服务端直接返回 JSON
- **重试**：429/5xx 指数退避（0.5s→1s→2s，默认 3 次）；v2 起尊重 `Retry-After` 响应头
- **错误输出**：HTTP 错误时 stderr 输出 JSON——`{"error": "HTTP 401 ...", "detail": "<响应体前 500 字符>"}`（v2 起含响应体，便于诊断）
- **退出码**：`0` 成功 ｜ `1` HTTP 或网络错误（401 坏 key、429 限流等）｜ `2` 用法错误

## ✅ 离线测试 / Tests

```bash
python ../tests/test_ebird.py    # CLI 单元测试（mock 网络，无需 key）
python ../tests/check_docs.py    # 文档一致性校验（含与官方 API 文档交叉比对）
```
