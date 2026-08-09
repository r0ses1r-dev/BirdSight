# 🔍 BirdSight v2 · 审核报告

| 项目 | 说明 |
|------|------|
| 📅 审核日期 | 2026-08-09 |
| 📦 审核范围 | v1 全部文件（SKILL.md、README.md、references/×3、scripts/×2） |
| 📖 对照基准 | 官方文档 `ebird_api_doc.html`（20 端点实测版，2026-07-18） |
| 🧪 审核方式 | 逐文件人工审读 + 自动化离线校验（`tests/check_docs.py`、`tests/test_ebird.py`） |

## ✅ 结论

> v1 的 API 端点描述（路径、参数、默认值、返回字段）与官方文档**逐条一致，无需改动**；
> 20 端点计数、不可用端点说明（`/product/checklist/{subId}` 404、`/ref/taxon/find` 403）均与官方文档吻合。
> **问题集中在工程一致性与脚本实现缺陷，已全部修复。**

## 🐞 发现的问题与修复

### P0 — 功能缺陷

<details open>
<summary><b>1. <code>obs-species</code> 的 <code>--species</code> flag 被误拦</b>（scripts/ebird.py）</summary>

- **现象**：v1 中 `obs-species` 的 `min_args=2`，`obs-species CN-11 --species plured1` 会在路径参数填充前直接报「needs at least 2 positional args」，尽管 flag 解析逻辑本身支持 `--species`。
- **修复**：`min_args` 改为 1，`species` 注册为 extra flag；位置参数与 `--species` 两种写法均可用，并有回归测试锁定。
</details>

### P1 — 文档 / 引用错误

| # | 问题 | 修复 |
|---|------|------|
| 2 | **参考文件索引指向不存在的文件**：`SKILL.md` 与 `README.md` 均写 `references/limitations.md`，实际文件名为 `limits.md` | 统一更名为 `limitations.md`；新增自动化检查防回退 |
| 3 | **中国地区代码表含错误代码**：v1 列出 `CN-71 台湾`、`CN-91 香港`、`CN-92 澳门`；eBird 实际将中国台湾、中国香港、中国澳门作为顶级区域代码 **`TW` / `HK` / `MO`**，`subnational1/CN` 实测 31 条为中国大陆省级行政区 | 更正为独立小节，明确顶级代码用法 |
| 4 | **安装目录与仓库名不一致**：安装示例 clone 到 `skills/BirdSight`，与仓库名一致即可；frontmatter `name: birdsight` 是 skill 内部触发标识（仅限小写），无需与目录名大小写一致 | 安装示例统一为 `skills/BirdSight` 并加注说明 |

### P2 — 健壮性增强（scripts/ebird.py）

| # | 问题 | 修复后行为 |
|---|------|-----------|
| 5 | HTTP 错误丢弃响应体 | stderr 输出 `{"error": "HTTP 401 ...", "detail": "<响应体前 500 字符>"}`，便于诊断 401/403 |
| 6 | 429 重试不看 `Retry-After` | 优先尊重该头（秒数形式），否则指数退避 0.5s→1s→2s |
| 7 | 不支持 `--flag=value` 写法 | 已支持（如 `--back=14`） |
| 8 | flag 缺值时把下一个 `--flag` 吞为值 | 明确报 `missing value for --flag` |
| 9 | 超时/重试次数硬编码 | 新增客户端 flag `--timeout`（默认 30s）、`--retries`（默认 3），不会发给 API |
| 10 | `main()` 无法注入 argv | 支持 `main(argv=None)`，便于测试与嵌入调用 |

### 🧪 新增 — 离线验证套件（tests/）

| # | 文件 | 覆盖 |
|---|------|------|
| 11 | `tests/test_ebird.py` | 24 项单元测试（mock 网络）：20 命令 URL 构造、参数解析、CSV（含 BOM）、429/5xx 重试与 Retry-After、错误响应体、退出码 0/1/2、`--flag=value`、客户端 flag 不外泄 |
| 12 | `tests/check_docs.py` | 8 组一致性校验：frontmatter、引用文件存在性、三处文档与脚本 20 端点互查、与官方 HTML 交叉比对（集合精确匹配）、README 布局核验、陈旧文件名检查、地区代码表 sanity、py_compile |

### 📮 对上游文档的反馈（非本仓库问题）

| # | 问题 |
|---|------|
| 13 | 官方 `ebird_api_doc.html` 的 `lists-date` 端点路径存在渲染 typo：`{y}`、`{m}`、`{d}` 被包裹在多余的 `<span class="m">` 中，页面实际显示为 `/product/lists/{regionCode}/{y}//{m}//{d}`（双斜杠）。本仓库文档路径正确；`check_docs.py` 已对该 typo 做归一化并输出 NOTE 提示。建议上游修正 HTML。 |

## 🏁 验证结果（2026-08-09，沙箱离线运行）

| 验证项 | 结果 |
|--------|------|
| `tests/test_ebird.py`（24 项单测） | ✅ **24/24 通过** |
| `tests/check_docs.py`（8 组校验，含官方 HTML 交叉比对） | ✅ **全部通过** |
| `py_compile`（全部 Python 文件） | ✅ **编译通过** |

## 📌 未改动项（确认无误）

- 20 个端点的路径、参数表、默认值、返回字段描述（与官方文档一致）
- 限流建议（并发 ≤3、指数退避）、`back` ≤30 天、EBD 说明、中文俗名（繁体台湾名）警示
- `.json` 路径后缀废弃、`locId`/`subId` 小写字段等版本注意事项
