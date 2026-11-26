# Ubuntu 20.04 LTS 标准支持状态与当前支持阶段

**结论：Ubuntu 20.04 LTS（Focal Fossa）的标准支持已经结束，截至今天（2026-11-26）处于 ESM（扩展安全维护）阶段，需 Ubuntu Pro 订阅；该阶段将持续到 2030 年，之后进入付费的 Legacy 附加支持阶段，直至 2035 年。**

依据：Canonical 官方博客明确说明 20.04 LTS 的五年标准支持窗口已于 2025 年 5 月 31 日结束【1-1】；官方发布周期表列出其标准安全维护止于 2025 年 5 月、ESM 与 bug 支持止于 2030 年 5 月、Legacy 附加支持止于 2035 年 5 月【1-2】。按今天计算，标准支持已结束 544 天，ESM 阶段已进行 546 天、剩余 1244 天（约 3.41 年）。

## 标准支持：已结束

Ubuntu 20.04 LTS 于 2020 年 4 月发布，Canonical 为其 main 仓库提供五年免费安全维护。官方博客写明该标准五年支持窗口已于 2025 年 5 月 31 日结束【1-1】；官方发布周期表同样将 20.04 LTS 的标准安全维护标为 2025 年 5 月【1-2】。ubuntu-announce 邮件列表与 Ubuntu Discourse 公告进一步确认，自 2025 年 5 月 29 日起 20.04 LTS 标准支持结束，主归档不再接受新的软件包更新，并转入 ESM【1-5】【1-6】。第三方 endoflife.date 也记录其维护与安全支持已于 2025-05-31 结束【1-7】。

## 当前阶段：ESM 扩展安全维护（Ubuntu Pro）

20.04 LTS 目前处于 ESM 阶段，覆盖 main 与 universe 仓库，需要 Ubuntu Pro 订阅（个人用途可免费用于少量机器）【1-1】。ESM 自 2025 年 5 月底开始【1-5】【1-6】，官方发布周期表列出其扩展安全维护与 bug 支持均止于 2030 年 5 月【1-2】；Ubuntu 项目文档将 20.04 的 ESM 记为 2025 年 6 月起、止于 2030 年 4 月【1-3】；endoflife.date 精确到 2030-04-23【1-7】。按今天计算，ESM 已运行 546 天，约完成 30.5%，剩余 1244 天（约 3.41 年）；若按官方表记的 2030 年 5 月底计，则剩余 1282 天。

## Legacy 附加支持：2030–2035（尚未开始）

ESM 结束后进入付费的 Legacy 附加支持阶段。官方发布周期表列出 20.04 LTS 的 Legacy 附加支持止于 2035 年 5 月【1-2】。Canonical 于 2025 年 11 月 13 日宣布将 Legacy 附加支持由 2 年延长为 5 年，使 LTS 总覆盖达到 15 年，适用于 14.04 LTS 及之后的版本【1-4】。据此，20.04 LTS 的完整生命周期为 2020 年 4 月至 2035 年 5 月，约 15.1 年；距 Legacy 阶段结束还有 3108 天（约 8.51 年）。

## 各阶段起止时间汇总

| 阶段 | 开始 | 结束 | 当前状态 |
|---|---|---|---|
| 标准安全维护（免费，main 仓库） | 2020-04 | 2025-05-31 | 已结束 544 天 |
| ESM 扩展安全维护（Ubuntu Pro，main+universe） | 2025-05-29 | 2030-04/05 | 当前阶段，剩余约 3.41 年 |
| Legacy 附加支持（付费） | 2030-05 | 2035-05 | 尚未开始 |

注：标准支持终止日官方博客与发布周期表记为 2025-05-31，实际切换公告为 2025-05-29，相差 2 天，不影响阶段判定【1-1】【1-5】；ESM 结束日的月末/月初差异同理【1-2】【1-3】【1-7】。

## 已读原文

- [1-1](https://ubuntu.com/blog/ubuntu-20-04-lts-end-of-life-standard-support-is-coming-to-an-end-heres-how-to-prepare)
- [1-2](https://ubuntu.com/about/release-cycle)
- [1-3](https://ubuntu.com/project/docs/release-team/list-of-releases)
- [1-4](https://ubuntu.com/blog/canonical-expands-total-coverage-for-ubuntu-lts-releases-to-15-years-with-legacy-add-on)
- [1-5](https://lists.ubuntu.com/archives/ubuntu-announce/2025-May/000312.html)
- [1-6](https://discourse.ubuntu.com/t/extended-security-maintenance-for-ubuntu-20-04-focal-fossa-began-on-may-29-2025/61909)
- [1-7](https://endoflife.date/ubuntu)
