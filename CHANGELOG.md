# 📋 Changelog

## [v2] — 2026-08-09

> 完整审核修订版。审核细节见 [AUDIT.md](AUDIT.md)。

### 🐞 Fixed

- **`scripts/ebird.py`**：修复 `obs-species CN-11 --species plured1` 被 `min_args=2` 误拦的缺陷（P0）
- **`references/limits.md` → `limitations.md`**：修复 `SKILL.md` / `README.md` 的断裂引用
- **`references/china-regions.md`**：移除错误的 `CN-71` / `CN-91` / `CN-92`，更正为 eBird 顶级代码 `TW` / `HK` / `MO`（中国台湾 / 中国香港 / 中国澳门）
- **`README.md`**：安装目录统一为 `skills/BirdSight`（与仓库同名，便于辨认）；frontmatter `name: birdsight` 为 skill 内部标识（仅限小写字母），与品牌名大小写无关

### ✨ Added

- `tests/test_ebird.py`：24 项 CLI 离线单元测试（mock 网络，无需 key）
- `tests/check_docs.py`：8 组文档一致性离线校验（含与官方 API 文档 HTML 交叉比对）
- `ebird.py` 支持 `--flag=value` 写法、`--timeout` / `--retries` 客户端 flag
- 429 重试尊重 `Retry-After` 响应头；HTTP 错误输出含响应体 `detail`
- `AUDIT.md`（审核报告）、`CHANGELOG.md`（本文件）

### 🎨 Docs

- 全套文档视觉升级：README 居中 hero + 徽章 + 导航目录、功能/快速上手表格化；AUDIT 问题清单表格化；endpoints/china-regions/limitations 统一图标分节与对齐表格；scripts/README 命令按类别分组

### 🔒 Unchanged

- 20 个端点的路径 / 参数 / 默认值 / 返回字段描述——经对照官方文档确认无误，未改动

---

## [v1] — 2026-07

- 初始版本：20 端点实测（2026-07-18 真实 key 全部返回 200）、SKILL.md 工作流、references 三件套、stdlib-only CLI
