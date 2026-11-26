# Node.js 18 与 Node.js 22 进入 LTS 的起始日期核实及天数差

**结论：** Node.js 18 于 2022-10-25 进入 Active LTS（v18.12.0 "Hydrogen"）[1-1]，Node.js 22 于 2024-10-29 进入 Active LTS（v22.11.0 "Jod"）[1-2]。两者相差 **735 天**，即 Node.js 22 的 LTS 起点比 Node.js 18 晚 735 天。

## 一、Node.js 18 的 LTS 起始日期

Node.js 18.x 的 LTS 起点为 **2022-10-25**，对应版本 v18.12.0，代号 "Hydrogen"。官方发布说明写明该版本标志着 18.x 进入长期支持（LTS），发布线转入 "Active LTS" [1-1]。

## 二、Node.js 22 的 LTS 起始日期

Node.js 22.x 的 LTS 起点为 **2024-10-29**，对应版本 v22.11.0，代号 "Jod"。官方博客同样说明该版本标志着 22.x 进入 LTS 并转入 "Active LTS" [1-2]。

## 三、日期差计算

以 2022-10-25 为起点、2024-10-29 为终点，按日历天数差（不含起点、含终点）计算，结果为 **735 天**；若两端均计入则为 736 天。方向上是 Node.js 22 的 LTS 起始日期晚于 Node.js 18。

核对：2022-10-25 至 2023-10-25 为 365 天，2023-10-25 至 2024-10-25 为 366 天（2024 年为闰年），再加 10-25 至 10-29 的 4 天，合计 365 + 366 + 4 = 735 天。

## 四、核对说明

Node.js 官方 previous-releases 页面仅列出各版本的首次发布与状态信息，并说明偶数版本在 6 个月 Current 期后转入 Active LTS，但未直接给出 LTS 起始日期字段 [1-3]，因此上述两个 LTS 起始日期均以对应版本的官方 LTS 发布说明为准 [1-1][1-2]。

## 已读原文

- [1-1](https://github.com/nodejs/node/releases/tag/v18.12.0)
- [1-2](https://nodejs.org/en/blog/release/v22.11.0)
- [1-3](https://nodejs.org/en/about/previous-releases)
