# 📡 eBird API v2 · 端点完整参考

| 项目 | 值 |
|------|-----|
| **Base URL** | `https://api.ebird.org/v2` |
| **鉴权** | 请求头 `X-eBirdApiToken: <key>`，或 query 参数 `key=<key>` |
| **默认格式** | JSON（热点端点默认 CSV，可用 `fmt=json` 显式指定） |
| **端点总数** | 20（全部实测可用，2026-07-18） |

> ⚠️ 自 v3.23（2021-01-21）起，**不再支持路径后缀 `.json`**（如 `/recent.json`）。

**目录**： [A. 观察记录](#a-观察记录dataobs) · [B. 清单与统计](#b-清单与统计product) · [C. 热点](#c-热点-hotspotrefhotspot) · [D. 区域](#d-区域-regionrefregion) · [E. 分类](#e-分类-taxonomyreftaxonomy) · [实测基线](#实测验证基线2026-07-18)

---

## A. 🐦 观察记录（data/obs）

### A1. 地区最近观察
`GET /data/obs/{regionCode}/recent`

每物种最近 1 条记录（去重），最多回溯 30 天。

| 查询参数 | 默认 | 说明 |
|---------|------|------|
| `back` | 14 | 回溯天数，1–30 |
| `cat` | — | 分类筛选（如 `species`） |
| `hotspot` | false | 仅返回热点观察 |
| `includeProvisional` | false | 是否包含未审核观察 |
| `maxResults` | — | 1–10000 |
| `r` | — | 限定最多 10 个 locId |
| `sppLocale` | en | 物种俗名语言（zh 中文） |

返回字段：`speciesCode, comName, sciName, locId, locName, obsDt, howMany, lat, lng, obsValid, obsReviewed, locationPrivate, subId`

```bash
curl -s -H "X-eBirdApiToken: $EBIRD_API_KEY" \
  "https://api.ebird.org/v2/data/obs/CN-11/recent?back=2&maxResults=3&sppLocale=zh"
```

### A2. 地区稀有观察
`GET /data/obs/{regionCode}/recent/notable`

| 查询参数 | 默认 | 说明 |
|---------|------|------|
| `back` | 14 | 回溯天数 1–30 |
| `detail` | simple | `simple` / `full`（full 含完整字段） |
| `hotspot` | false | 仅热点 |
| `maxResults` | — | 1–10000 |
| `r` | — | 限定 locId |
| `sppLocale` | en | 俗名语言 |

### A3. 地区某物种最近观察
`GET /data/obs/{regionCode}/recent/{speciesCode}`

| 查询参数 | 默认 | 说明 |
|---------|------|------|
| `back` | 14 | 回溯天数 1–30 |
| `hotspot` | false | 仅热点 |
| `includeProvisional` | false | 含未审核 |
| `maxResults` | — | 1–10000 |
| `sppLocale` | en | 俗名语言 |

speciesCode 示例：`plured1`（红尾水鸲/Plumbeous Redstart）、`comcuc`（大杜鹃/Common Cuckoo）、`swagoo1`（鸿雁/Swan Goose）。

### A4. 坐标附近最近观察
`GET /data/obs/geo/recent`

按距离返回，每物种最近 1 条，50km 内。

| 查询参数 | 必填 | 默认 | 说明 |
|---------|------|------|------|
| `lat` | 是 | — | 纬度 |
| `lng` | 是 | — | 经度 |
| `dist` | — | 25 | 半径 km，0–50 |
| `back` | — | 14 | 回溯天数 1–30 |
| `cat` | — | — | 分类筛选 |
| `hotspot` | — | false | 仅热点 |
| `includeProvisional` | — | false | 含未审核 |
| `maxResults` | — | — | 1–10000 |
| `sortBy` | — | species | `species` / `date` |
| `sppLocale` | — | en | 俗名语言 |

### A5. 坐标附近稀有观察
`GET /data/obs/geo/recent/notable`

参数同 A4（无 `cat`、`sortBy`、`includeProvisional`），额外有 `detail`（simple/full）。

### A6. 坐标附近某物种
`GET /data/obs/geo/recent/{speciesCode}`

参数同 A4（无 `sortBy`、`cat`）。无该物种记录时返回空数组 `[]`。

### A7. 最近能见到某物种的地点
`GET /data/nearest/geo/recent/{speciesCode}`

按距离排序，跨地区。用于「离我最近的某鸟种观察点」。

| 查询参数 | 必填 | 默认 | 说明 |
|---------|------|------|------|
| `lat` | 是 | — | 纬度 |
| `lng` | 是 | — | 经度 |
| `back` | — | 14 | 回溯天数 1–30 |
| `maxResults` | — | — | 1–10000 |
| `sppLocale` | — | en | 俗名语言 |

---

## B. 📋 清单与统计（product）

### B1. 地区最近清单列表
`GET /product/lists/{regionCode}`

| 查询参数 | 默认 | 说明 |
|---------|------|------|
| `maxResults` | — | 返回条数 |

返回字段：`locId, subId, userDisplayName, numSpecies, obsDt, obsTime, isoObsDate, locName`

### B2. 地区某日清单（历史）
`GET /product/lists/{regionCode}/{y}/{m}/{d}`

路径参数：`y/m/d` 年/月/日，如 `2026/7/18`。结构同 B1。

### B3. Top100 观察者
`GET /product/top100/{regionCode}/{y}/{m}/{d}`

某日提交清单数/物种数 Top100 排名。返回字段：`userDisplayName, numSpecies, numCompleteChecklists, rowNum, userId`。

### B4. 地区某日统计
`GET /product/stats/{regionCode}/{y}/{m}/{d}`

返回：`numChecklists, numContributors, numSpecies`。

### B5. 地区物种列表
`GET /product/spplist/{regionCode}`

地区历史记录过的所有物种代码（**字符串数组**，非对象）。如北京共 547 个：`["bahgoo", "barowl1", "bkbmag1", ...]`

---

## C. 📍 热点 Hotspot（ref/hotspot）

> **注意：热点端点默认返回 CSV**。CSV 列：`locId,countryCode,subnational1Code,subnational2Code,lat,lng,name,latestObsDt,numSpeciesAllTime`

### C1. 坐标附近热点
`GET /ref/hotspot/geo`

| 查询参数 | 必填 | 默认 | 说明 |
|---------|------|------|------|
| `lat` | 是 | — | 纬度 |
| `lng` | 是 | — | 经度 |
| `dist` | — | 25 | 半径 km |
| `back` | — | — | 仅返回近期有观察的热点 |
| `fmt` | — | csv | `csv` / `json` |

### C2. 单个热点详情
`GET /ref/hotspot/info/{locId}`

返回 JSON。字段：`locId, name, latitude, longitude, countryCode, countryName, subnational1Name, ...`

### C3. 地区所有热点
`GET /ref/hotspot/{regionCode}`

**注意路径直接是 `/ref/hotspot/{regionCode}`，无 `list` 中段。**

| 查询参数 | 默认 | 说明 |
|---------|------|------|
| `fmt` | csv | `csv` / `json` |

---

## D. 🗺️ 区域 Region（ref/region）

### D1. 地区信息
`GET /ref/region/info/{regionCode}`

返回 JSON。字段：`bounds`（minX/maxX/minY/maxY）、`result`（名称）、`code`、`type`、`parent`。

```json
{
  "bounds": {"minX":115.41, "maxX":117.50, "minY":39.44, "maxY":41.06},
  "result": "Beijing, China", "code": "CN-11", "type": "subnational1",
  "parent": {"result":"China", "code":"CN"}
}
```

### D2. 子地区列表
`GET /ref/region/list/{regionType}/{parentRegionCode}`

路径参数：
- `regionType`：`country` / `subnational1` / `subnational2`
- `parentRegionCode`：父级代码，如 `CN`

| 查询参数 | 默认 | 说明 |
|---------|------|------|
| `fmt` | json | `json` / `csv` |

示例：列出中国所有省级行政区 → `/ref/region/list/subnational1/CN`（返回 31 条）。

### D3. 相邻地区
`GET /ref/adjacent/{regionCode}`

**注意路径是 `/ref/adjacent/{regionCode}`，无 `region` 中段。** 返回相邻地区 `{code, name}` 数组。如北京相邻：河北（CN-13）、天津（CN-12）。

---

## E. 📚 分类 Taxonomy（ref/taxonomy）

### E1. eBird 分类名录
`GET /ref/taxonomy/ebird`

完整名录约 17000+ 物种。可按物种单查，或拉全量本地搜索。

| 查询参数 | 默认 | 说明 |
|---------|------|------|
| `species` | — | 单个 speciesCode，仅返回该条 |
| `fmt` | json | `json` / `csv` |
| `locale` | en | 俗名语言（zh 中文、ja 日文等） |
| `cat` | — | 分类筛选（species / hybrid / issf 等） |

返回字段：`sciName, comName, speciesCode, category, taxonOrder, order, familyCode, familyComName`。

> **locale=zh 返回繁体台湾名**（如「鉛色水鶇」），大陆常用名（如「红尾水鸲」）需自行维护别名映射。

### E2. 分类版本列表
`GET /ref/taxonomy/versions`

返回 `[{authorityVer, latest}, ...]`，含当前最新版标记。

---

## 实测验证基线（2026-07-18）

- 本文档 20 个端点均用真实 API key 实测返回 200。
- **不可用端点（勿调用）**：
  - `/product/checklist/{subId}` → **404**
  - `/ref/taxon/find` → **403**
- 官方文档：https://documenter.getpostman.com/view/664302/S1ENwy59
