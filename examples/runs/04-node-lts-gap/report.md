# Node.js 18 与 Node.js 22 进入 LTS 的起始日期核实及天数差

**结论：** Node.js 18 于 2022-10-25 进入 Active LTS（代号 Hydrogen），Node.js 22 于 2024-10-29 进入 Active LTS（代号 Jod），两者相差 **735 天**，即 Node.js 22 比 Node.js 18 晚 735 天进入 LTS。

## Node.js 18 的 LTS 起始日期

Node.js 18.x 随 v18.12.0 发布转入长期支持，代号 Hydrogen。发布公告写明该版本标志着 18.x 进入 LTS，并转入 "Active LTS" [1-1][1-4]。发布日期为 2022-10-25 [1-4]。

## Node.js 22 的 LTS 起始日期

Node.js 22.x 随 v22.11.0 发布转入长期支持，代号 Jod。发布公告写明该版本标志着 22.x 进入 LTS，并转入 "Active LTS" [1-3]。官方发布日程表中 22.x 行的 Active LTS Start 同样为 2024-10-29 [1-2]，两处来源一致。

## 天数差计算

以两个日期相减（绝对差值）：

- 2022-10-25 → 2023-10-25：365 天
- 2023-10-25 → 2024-10-25：366 天（含 2024-02-29 闰日）
- 2024-10-25 → 2024-10-29：4 天

合计 365 + 366 + 4 = **735 天**。

## 说明

Node.js 18.x 已进入 End-of-Life，现行官方日程表不再列出该版本行，其 Active LTS 起始日以 v18.12.0 发布公告为准 [1-4]；Node.js 22.x 则有发布公告与日程表双重印证 [1-2][1-3]。

## 已读原文

- [1-1](https://nodejs.org/en/blog/release/v18.12.0)
- [1-2](https://github.com/nodejs/release?tab=readme-ov-file)
- [1-3](https://nodejs.org/en/blog/release/v22.11.0)
- [1-4](https://github.com/nodejs/node/releases/tag/v18.12.0)
