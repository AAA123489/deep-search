# PostgreSQL 15 官方支持截止日期（EOL）及当前支持状态

**结论：PostgreSQL 15 的官方 EOL 日期为 2027 年 11 月 11 日（November 11, 2027）。截至今天（2026-11-26），PostgreSQL 15 仍在官方支持期内，距 EOL 约 350 天（约 11.5 个月）。**

依据：PostgreSQL 官方版本政策页面（Versioning Policy）的版本表中，15 行明确列出首次发布为 2022 年 10 月 13 日、最终发布（Final Release）为 2027 年 11 月 11 日，Supported 列为 "Yes"，当前小版本为 15.20 [1-1]。官方政策原文为："The PostgreSQL Global Development Group supports a major version for 5 years after its initial release. After this, a final minor version will be released and the software will then be unsupported (end-of-life)." [1-1]

## 一、官方支持政策与 EOL 日期

官方政策规定：每个大版本自首次发布起获得 5 年支持；期满后会发布最后一个小版本（final minor release），此后该版本即进入 end-of-life、不再受支持 [1-1]。小版本至少每三个月发布一次，官方建议用户始终运行所属大版本的最新小版本 [1-1]。

PostgreSQL 15 的关键日期：

| 项目 | 值 | 来源 |
|---|---|---|
| 首次发布（GA） | 2022 年 10 月 13 日 | [1-1]、[1-2] |
| 最终发布 / EOL | 2027 年 11 月 11 日 | [1-1] |
| 当前小版本 | 15.20 | [1-1]、[1-5] |
| 支持状态 | Yes（受支持） | [1-1] |

GA 日期另有发布公告佐证：公告标题为 "PostgreSQL 15 Released!"，发布于 2022-10-13，正文写明 "October 13, 2022 - The PostgreSQL Global Development Group today announced the release of PostgreSQL 15" [1-2]，与政策表中的首次发布日期一致。

**边界含义**：2027-11-11 是 PostgreSQL 15 最后一个小版本的发布日，该版本发布后 15 即进入 EOL、不再接收安全与缺陷修复 [1-1]。因此 2027-11-11 当日发布最后小版本，此后不再受支持；当前（2026-11-26）距该日仍有约 11.5 个月。

## 二、截至今天的支持状态

**PostgreSQL 15 当前仍处于官方支持期内。** 直接证据如下：

- 官方版本政策页面抓取时显示 15 的 Supported 列为 "Yes"，当前小版本为 15.20 [1-1]。
- 2026-11-12 的季度更新公告将 15.20 列入"所有受支持版本"的更新范围（与 18.7、17.12、16.16、14.25 及 19 RC 2 一同发布）[1-5]。该公告日期早于今天（2026-11-26），是最近一次季度更新，可作为当前仍受支持的直接证据。该公告中的 EOL 通知仅针对 PostgreSQL 14（"This is the final release of PostgreSQL 14. PostgreSQL 14 is now end-of-life"），未对 15 宣告 EOL [1-5]。

弱旁证：CVE-2025-1094 在 15 分支的修复版本为 15.11，Fix Published 为 2025-02-13 [1-3]；该页并链接回版本政策页作为版本支持依据 [1-3]。此条仅说明该 CVE 在 15 分支有对应修复版本，不作为当前支持状态的主要依据。

## 三、剩余时间与支持周期进度

以今天 2026-11-26 计算：

- 今天早于 EOL 日期（2026-11-26 < 2027-11-11），仍在支持期内。
- 距 EOL 剩余 350 天，约 11.5 个月、约 0.96 年。
- 自 GA 已过 1505 天；GA 至 Final Release 区间共 1855 天。
- 按上述 GA→Final Release 区间计算，已过支持周期约 81.13%，剩余约 18.87%。

说明：该比例是按官方版本表给出的 GA（2022-10-13）至 Final Release（2027-11-11）区间计算的，该区间约 5 年 1 个月，略长于政策所述的 5 年，原因是政策规定 5 年期满后再发布最后一个小版本 [1-1]；因此该比例并非严格按 5 年周期计算。

## 四、说明

- 第三方追踪站 endoflife.date 的 PostgreSQL 页面正文未能成功抓取（仅取得导航栏内容），未包含 15 的版本行数据，故未在正文中作为证据采用。
- 官方安全公告主页面（postgresql.org/support/security/）正文未能直接读取，安全方面仅通过其子页 CVE-2025-1094 [1-3] 间接核对；EOL 日期以版本政策页 [1-1] 为准。
- 距 EOL 已不足一年，建议尽早规划升级到仍受支持的新版本。

## 已读原文

- [1-1](https://www.postgresql.org/support/versioning)
- [1-2](https://www.postgresql.org/about/news/postgresql-15-released-2526)
- [1-3](https://www.postgresql.org/support/security/CVE-2025-1094)
- [1-4](https://endoflife.date/postgresql)
- [1-5](https://www.postgresql.org/about/news/postgresql-187-1712-1616-1520-1425-and-19-rc-2-released-3442)
