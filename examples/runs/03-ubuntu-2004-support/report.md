# Ubuntu 20.04 LTS 标准支持状态与当前支持阶段

**结论：Ubuntu 20.04 LTS（Focal Fossa）的标准支持已经结束，截至今天（2026-11-26）处于 ESM（扩展安全维护）阶段，尚未进入 Legacy 阶段。** 标准安全维护已于 2025-05-31 结束，ESM 覆盖至 2030 年 5 月，Legacy add-on 覆盖至 2035 年 5 月 [1-4]。需注意 ESM 与 Legacy 均属 Ubuntu Pro 付费订阅内容，若不购买，ESM 结束后系统将不再获得安全更新 [1-2][1-5]。

## 一、各阶段时间线

| 阶段 | 起止时间 | 状态 |
|---|---|---|
| 发布 | 2020-04-23 | 已过（距今 2408 天，约 6.59 年） |
| 标准安全维护（Main 仓库，免费） | 2020-04-23 → 2025-05-31（最后一天） | 已结束（共 1864 天，约 5.1 年） |
| ESM 扩展安全维护（Ubuntu Pro，esm-infra + esm-apps） | 2025-06-01 起 → 2030 年 5 月 | **当前所处阶段** |
| Break/bug 支持（Ubuntu Pro 可选） | 与 ESM 同期至 2030 年 5 月 | 同期 |
| Legacy add-on（付费，再延 5 年） | 2030 年 5 月 → 2035 年 5 月 | 尚未开始 |

官方 release-cycle 页面给出的口径为：标准安全维护止于 2025 年 5 月，ESM 至 2030 年 5 月，Legacy add-on 至 2035 年 5 月 [1-4]。Canonical 博客宣布标准支持将于 2025-05-31 结束，并说明 ESM 可将支持期延至 2030 年 5 月 [1-2]。项目文档的发布列表将 20.04 的 End of Standard Support 记为 May 2025、End of Life 记为 Apr 2035 [1-1]。第三方 endoflife.date 给出精确日期：标准维护止于 2025-05-31，ESM 止于 2030-04-23 [1-3]。

## 二、当前阶段判定与关键时长

以今天（2026-11-26）为基准：

- 距标准支持结束已过 **544 天（约 17.9 个月）**；
- ESM 阶段总长 **1788 天**，已走过 **30.4%**，剩余约 69.6%；
- 距 ESM 结束还有 **1244 天（约 40.9 个月，约 3 年 5 个月）**；
- 距 Legacy 终点还有 **3070 天（约 8.4 年）**，Legacy 阶段本身长 **1826 天（5 年）**。

## 三、口径说明

- 官方页面只给到月份粒度（May 2025 / May 2030 / May 2035）[1-4]；项目文档的 End of Life 记为 Apr 2035 [1-1]，与 release-cycle 的 May 2035 存在月份差异，属不同页面的表述口径不同。
- 精确到日的日期（2025-05-31、2030-04-23）来自 endoflife.date [1-3]，属第三方推算，非 Canonical 原文。若按官方「May 2030 / May 2035」的月末口径，ESM 结束可视为 2030-05-31、Legacy 结束 2035-05-31，则上述剩余天数会各多约 38 天。
- 关于 Legacy 期限：2024 年 11 月的 Canonical 博客曾称 Legacy add-on 再延 2 年、至 2032 年 5 月 [1-2]；2025-11-13 的 Canonical 公告将 Legacy add-on 扩展为 5 年，LTS 总覆盖期达 15 年，自 14.04 LTS 起适用 [1-5]。因此 2035 为现行数据，2032 为旧数据。

## 四、缺项说明

- 未能直接读取 Ubuntu Wiki 的 FocalFossa 发布页，该页信息由官方 release-cycle 页与项目文档替代核对。
- 未取得 LWN 的独立报道，交叉核对使用了 endoflife.date [1-3] 与 Canonical 官方博客 [1-2][1-5]。

## 已读原文

- [1-1](https://ubuntu.com/project/docs/release-team/list-of-releases)
- [1-2](https://ubuntu.com/blog/ubuntu-20-04-lts-end-of-life-standard-support-is-coming-to-an-end-heres-how-to-prepare)
- [1-3](https://endoflife.date/ubuntu)
- [1-4](https://ubuntu.com/about/release-cycle)
- [1-5](https://ubuntu.com/blog/canonical-expands-total-coverage-for-ubuntu-lts-releases-to-15-years-with-legacy-add-on)
