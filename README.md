<div align="center">

# 🐦 BirdSight

**让 AI 助手直接查询康奈尔 eBird API v2 的真实观鸟数据**

[![Endpoints](https://img.shields.io/badge/端点-20_个实测可用-4caf50?style=flat-square)](https://documenter.getpostman.com/view/664302/S1ENwy59)
[![Python](https://img.shields.io/badge/Python-3.8+_纯标准库-3776ab?style=flat-square)](scripts/ebird.py)
[![Tests](https://img.shields.io/badge/离线测试-24_项单测_+_8_组校验-brightgreen?style=flat-square)](tests/)
[![License](https://img.shields.io/badge/License-MIT-orange?style=flat-square)](LICENSE)

[功能](#-功能) · [安装](#-安装) · [快速上手](#-快速上手) · [离线验证](#-离线验证) · [目录结构](#-目录结构) · [免责声明](#-免责声明)

*An AI assistant skill for Cornell's eBird API v2: recent observations, rarities, species tracking, hotspots, regions, taxonomy & stats.*

</div>

---

> **v2**（2026-08-09）完整审核修订版：修复脚本参数解析缺陷、文档引用断裂、地区代码表错误，新增离线测试套件。
> 详见 [CHANGELOG.md](CHANGELOG.md) 与 [AUDIT.md](AUDIT.md)。

## ✨ 功能

| 能力 | 说明 |
|------|------|
| 🔍 观察记录 | 按地区（国家/省/市/地点）或坐标（50km 内）查最近观察，每物种去重 |
| 🚨 稀有鸟 alert | 地区/坐标附近的 notable 记录，按时间、距离排序 |
| 🎯 物种追踪 | 某物种近期记录、「离我最近的观测点」跨地区按距离排序 |
| 📍 热点 Hotspot | 坐标附近热点、地区热点列表、单热点详情 |
| 🗺️ 区域体系 | 地区信息、子地区列表、相邻地区，内建中国省级代码表 |
| 📚 分类名录 | 17000+ 物种的 eBird 分类名录与版本列表 |
| 📊 清单统计 | 地区清单、某日 Top100 观察者、贡献者/物种数统计 |
| 🛠️ 附赠 CLI | `scripts/ebird.py` 纯标准库封装，20 端点一行调用 |

- **20 个端点全部实测可用**（2026-07-18 真实 key 验证返回 200）
- 内建限流策略与常见坑清单（[`references/limitations.md`](references/limitations.md)）

## 📦 安装

将本仓库 clone 到 AI 助手的 skills 目录（用户级或项目级均可）：

```bash
# 用户级（所有项目可用）
git clone https://github.com/r0ses1r-dev/BirdSight ~/.claude/skills/BirdSight

# 或项目级
git clone https://github.com/r0ses1r-dev/BirdSight .claude/skills/BirdSight
```

> [!NOTE]
> 目录名用 **`BirdSight`** 即可（与仓库同名，更易辨认）。`~/.claude/skills` 是宿主工具自身约定的路径，与 BirdSight 无品牌关联。

重启 AI 助手即完成注册。触发词：`ebird`、`观鸟`、`birding`、`稀有鸟`、`hotspot`…

## 🚀 快速上手

**第 1 步** — 申请免费 API key 👉 [ebird.org/api/keygen](https://ebird.org/api/keygen)（不过期，限非商业用途）

**第 2 步** — 提供 API key。按使用方式选择其一：

| 使用方式 | 做法 |
|----------|------|
| 🧑‍💻 用 AI 助手提问（skill 主用途） | 直接把 key 告诉助手（如「我的 key 是 `xxxx`」），助手会在本次会话内使用，不落盘、不过期 |
| 🔧 CLI 一次性查询 | 用脚本自带的 `--key` 参数，用完即弃，不污染环境：`python scripts/ebird.py obs CN-11 --key 你的key` |
| 💾 CLI 长期使用 | 写入环境变量（永久生效） |

```bash
# PowerShell（永久，写入当前用户环境变量）
setx EBIRD_API_KEY "你的key"
```

```bash
# bash（永久，追加到 ~/.bashrc）
echo 'export EBIRD_API_KEY=你的key' >> ~/.bashrc && source ~/.bashrc
```

**第 3 步** — 直接用自然语言提问：

| 你问 | skill 实际调用 |
|------|----------------|
| 北京最近有什么稀有鸟？ | `/data/obs/CN-11/recent/notable` |
| 我在 (39.9, 116.4) 附近能看到什么鸟？ | `/data/obs/geo/recent` |
| 红尾水鸲最近在哪能看到？ | `/data/nearest/geo/recent/plured1` |
| 北京有哪些热门观鸟点？ | `/ref/hotspot/CN-11` |

也可以绕过 AI 直接用 CLI：

```bash
python scripts/ebird.py obs CN-11 --sppLocale zh
python scripts/ebird.py geo-recent --lat 39.9 --lng 116.4 --dist 10
```

## ✅ 离线验证

无需 API key、无需网络：

```bash
python tests/test_ebird.py    # CLI 单元测试（24 项，mock 网络）
python tests/check_docs.py    # 文档一致性校验（8 组，可与官方 API 文档交叉比对）
```

## 📁 目录结构

```
BirdSight/
├── SKILL.md                    # 主入口：定位、端点速查表、调用规范、工作流
├── references/
│   ├── endpoints.md            # 20 端点完整参数与返回字段
│   ├── china-regions.md        # 中国地区代码表
│   └── limitations.md          # 限流、条款、常见坑
├── scripts/
│   ├── ebird.py                # 无依赖 Python CLI
│   └── README.md               # CLI 命令参考
├── tests/
│   ├── test_ebird.py           # CLI 离线单元测试
│   └── check_docs.py           # 文档一致性校验
├── AUDIT.md                    # v2 审核报告
├── CHANGELOG.md                # 变更清单
├── README.md
└── LICENSE                     # MIT
```

## ⚖️ 免责声明

eBird API 与所有 eBird 数据归 [Cornell Lab of Ornithology](https://www.birds.cornell.edu/) 所有。本 skill 仅封装官方公开 API，与康奈尔实验室无隶属关系。使用须遵守 [eBird API 使用条款](https://documenter.getpostman.com/view/664302/S1ENwy59)（免费 key 限非商业用途）。API 端点与返回格式可能随官方变更，以官方文档为准。

*eBird API and all eBird data are owned by the Cornell Lab of Ornithology. This skill merely wraps the official public API and is not affiliated with Cornell. Free keys are non-commercial only.*

---

<div align="center">
<a href="LICENSE">MIT License</a> © 2026 r0ses1r
</div>
