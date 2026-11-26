# React 19 与 Vue 3.5 稳定版正式发布日期及官方来源

**结论：** React 19 稳定版（v19.0.0）于 **2024-12-05** 发布，官方来源为 React 官方博客文章《React v19》[1-1]；Vue 3.5 稳定版（v3.5.0）于 **2024-09-03** 发布，官方来源为 Vue 官方 CHANGELOG 中的 `# 3.5.0 (2024-09-03)` 条目[2-1]，官方博客公告《Announcing Vue 3.5》可作佐证[2-2]。

**依据说明：** React 侧日期由官方博客原文直接确认（署名日期 December 05, 2024，正文称 v19 已在 npm 可用）[1-1]。Vue 侧存在两种官方口径：官方博客 RSS 元数据记为 2024-09-01[2-4]，而官方 CHANGELOG 的稳定版条目为 2024-09-03[2-1]。由于问题问的是“稳定版发布”，CHANGELOG 中 `# 3.5.0 (2024-09-03)` 直接对应稳定版标签，故采用 2024-09-03。

## React 19 稳定版

- **发布日期：** 2024-12-05（v19.0.0）。
- **官方来源：** React 官方博客文章《React v19》，署明 “December 05, 2024 by The React Team”，正文首句为 “React v19 is now available on npm!”[1-1]。
- **交叉核对情况：** 本次读取的 React 官方 GitHub Releases 列表页仅展示近期版本（最新为 19.3.1，2026-10-14），未见 v19.0.0 条目，因此无法从该页面直接核对 v19.0.0 的发布日期[1-2]。React 19 的日期仅由官方博客原文确认[1-1]。

## Vue 3.5 稳定版

- **发布日期：** 2024-09-03（v3.5.0，代号 “Tengen Toppa Gurren Lagann”）。
- **官方来源一（采用依据）：** Vue 官方 CHANGELOG 中稳定版条目 `# 3.5.0 (2024-09-03)`，其前一条为 `3.5.0-rc.1 (2024-08-29)`，后一条为 `3.5.1 (2024-09-04)`[2-1]。
- **官方来源二（佐证）：** Vue 官方博客文章《Announcing Vue 3.5》（作者 Evan You），正文称 “Today we are excited to announce the release of Vue 3.5 …”[2-2]。
- **日期口径说明：** 博客文章页面本身未渲染出可见的发布日期，其 RSS 元数据中该条目的时间为 2024-09-01[2-4]，这是博客侧唯一可读的日期；官方 CHANGELOG 记录的稳定版发布日为 2024-09-03[2-1]。两者分别对应“公告日”与“稳定版包发布日”，本报告按“稳定版发布”取 2024-09-03[2-1]。
- **Releases 列表页：** 本次读取的 Vue 官方 GitHub Releases 列表页展示的是 v3.5.45、v3.6.0-rc 系列等近期版本，并注明稳定版详情以 CHANGELOG 为准[2-3]。

## 缺项

- React 官方 GitHub Releases 中 v19.0.0 标签页的发布日期未能取得原文核对：本次读取的列表页不含该历史条目[1-2]，React 19 日期仅由官方博客确认[1-1]。

## 已读原文

- [1-1](https://react.dev/blog/2024/12/05/react-19)
- [1-2](https://github.com/react/react/releases)
- [2-1](https://github.com/vuejs/core/blob/main/CHANGELOG.md)
- [2-2](https://blog.vuejs.org/posts/vue-3-5)
- [2-3](https://github.com/vuejs/core/releases)
- [2-4](https://blog.vuejs.org/feed.rss)
