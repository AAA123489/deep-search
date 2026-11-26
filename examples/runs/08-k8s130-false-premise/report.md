# Kubernetes 1.30 发布时间确认：2024 年 4 月 17 日发布，并非 2025 年

**结论：Kubernetes v1.30.0 于 2024 年 4 月 17 日（星期三）发布，不属于 2025 年发布。** 依据有三：官方博客发布公告的 URL 路径含 `2024/04/17`，正文写明该发布周期为 January 8 to April 17、共 14 周 [1-2]；sig-release 官方 1.30 发布日程表明确列出“Wednesday 17th April 2024: Week 15 — Kubernetes v1.30.0 released” [1-1]；第三方发布历史数据库记录 1.30 的 Release date 为 2024-04-17 [1-6]。据发布日期推算，该日期比 2025-01-01 早 259 天（约 8.51 个月），完全落在 2024 年内。

## 一、官方来源对发布日期的确认

- **官方博客发布公告**：文章《Kubernetes v1.30: Uwubernetes》的 URL 路径为 `/blog/2024/04/17/kubernetes-v1-30-release`，正文写明“the v1.30 release cycle, which ran for 14 weeks (January 8 to April 17)”，并说明该版本包含 45 项增强（17 项转为 Stable、18 项进入 Beta、10 项进入 Alpha）[1-2]。
- **sig-release 官方发布日程**：日程表列出“**Wednesday 17th April 2024**: Week 15 — Kubernetes v1.30.0 released”，表格行亦为“v1.30.0 released | Branch Manager | Wednesday 17th April 2024 | week 15”，同日条目还包括“Release blog published”和“Thaw” [1-1]。据此，1.30 的发布周期为 2024-01-08（Week 1）至 2024-04-17（Week 15），共 14 周 [1-1][1-2]。
- **邮件列表公告**：kubernetes-dev 邮件列表有标题为“[ANNOUNCEMENT] Kubernetes v1.30 Uwubernetes Released”的公告，由 Release Team Lead Kat Cosgrove 署名；页面正文未渲染出日期，日期由回复时间戳 Apr 17, 2024 间接印证 [1-4]。
- **第三方发布历史数据库**：Versio.io 记录 1.30 的 Release date 为 2024-04-17，共 23 个版本，最新版本为 1.30.14（2025-06-17）[1-6]。

## 二、量化验证：与 2025 年的时间关系

据发布日期推算：

| 指标 | 数值 |
|---|---|
| v1.30.0 发布日 → 2025-01-01 | 259 天（≈8.51 个月，即 2024 年内发布） |
| v1.30.0 发布日 → 今天（2026-11-26） | 953 天（≈2.61 年） |
| v1.30.0 发布日 → EOL（2025-07-15） | 454 天 [1-3] |

## 三、发布周期节奏与“2025 年发布”误读的来源

相邻 minor 版本的发布间隔稳定在约 4 个月（118–133 天），即每年约 3 个 minor 版本。各版本发布日期如下 [1-6]：

| 版本 | 发布日期 | 与上一版间隔 |
|---|---|---|
| 1.29 | 2023-12-13 | — |
| **1.30** | **2024-04-17** | **126 天** |
| 1.31 | 2024-08-13 | 118 天 |
| 1.32 | 2024-12-11 | 120 天 |
| 1.33 | 2025-04-23 | 133 天 |
| 1.34 | 2025-08-27 | — |
| 1.35 | 2025-12-17 | — |

按此节奏，2024 年发布的是 1.30（4 月）、1.31（8 月）、1.32（12 月）；2025 年发布的是 1.33（4 月）、1.34（8 月）、1.35（12 月）[1-6]。

2025 年与 1.30 相关的日期只有两个，均非首发：一是 **EOL 日期 2025-07-15**，该系列已于此日结束生命周期，不再接收安全更新与缺陷修复 [1-3]；二是最后一个补丁版本 **1.30.14 于 2025-06-17** 发布 [1-6]。这两个“2025 年日期”容易被误读为“1.30 在 2025 年发布”，但它们分别是维护终止时间和末次补丁时间。官方发布历史页当前维护 1.37、1.36、1.35，1.30 已不在受支持版本之列，与上述 EOL 状态一致 [1-5]。

## 四、来源局限说明

GitHub 官方 release tag 页面（kubernetes/kubernetes v1.30.0）未能直接读取，因此无法以该页面原文作为日期依据；结论由 sig-release 官方日程 [1-1]、官方博客 [1-2] 与第三方发布历史数据库 [1-6] 三方一致印证，不受影响。

## 已读原文

- [1-1](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.30/README.md)
- [1-2](https://kubernetes.io/blog/2024/04/17/kubernetes-v1-30-release)
- [1-3](https://kubernetes.io/releases/1.30)
- [1-4](https://groups.google.com/a/kubernetes.io/g/dev/c/mfg6iwEY2lc)
- [1-5](https://kubernetes.io/releases)
- [1-6](https://www.versio.io/en/product-release-end-of-life-eol-linux-foundation-kubernetes.html)
