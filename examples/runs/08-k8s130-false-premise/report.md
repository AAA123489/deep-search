# Kubernetes 1.30 发布时间确认

**结论：Kubernetes v1.30.0 于 2024 年 4 月 17 日（星期三）正式发布，代号 “Uwubernetes”，并非在 2025 年发布。** 依据有三：官方博客公告的 URL 路径与正文均指向 2024-04-17 [1-2]；SIG Release 1.30 发布日程表明确列出 “v1.30.0 released — Wednesday 17th April 2024” [1-1]；1.30 系列的补丁版本时间线显示首发在 2024 年，2025 年内仅有补丁版本 [2-4]。2025 年对应的只是该系列的 EOL 时间（2025-07-15）[1-3]。

## 官方发布公告

官方博客文章标题为 “Kubernetes v1.30: Uwubernetes”，由 Kubernetes v1.30 Release Team 撰写，正文写明 “Announcing the release of Kubernetes v1.30: Uwubernetes, the cutest release!” [1-2]。文章 URL 路径为 `/blog/2024/04/17/kubernetes-v1-30-release`，日期即 2024 年 4 月 17 日 [1-2]。

代号释义为 “kubernetes” 与表情符号 “UwU” 的混成词，用于表达快乐或可爱 [1-2]。本次发布包含 45 项增强，其中 17 项转为 Stable、18 项进入 Beta、10 项进入 Alpha [1-2]。发布周期为 14 周，自 2024 年 1 月 8 日至 4 月 17 日 [1-2]。

## SIG Release 发布日程交叉核对

sig-release 的 1.30 发布 README 中两处一致记载发布日期：周期摘要行 “Wednesday 17th April 2024: Week 15 — Kubernetes v1.30.0 released”，以及日程表行 “v1.30.0 released | Branch Manager | Wednesday 17th April 2024 | week 15” [1-1]。同表还列出发布博客发布与 Thaw 均在同一天，周期起点为 2024 年 1 月 8 日 [1-1]。

## 补丁版本时间线佐证

CHANGELOG-1.30.md 的提交历史显示，1.30 分支在 2024 年的补丁节奏为 4-17、5-15、6-12、7-17、8-14、9-12、10-23、11-21、12-10；2025 年为 1-15、2-13、3-12、3-18、4-23、5-15、6-18（最后一次）[2-4]。第三方镜像站 GitClear 亦标注 “v1.30.0 Released April 17, 2024” [2-5]。可见 2025 年内 1.30 系列只发布补丁版本，没有任何首发事件。

## 2025 年内 1.30 系列的状态

官方 1.30 发布页显示：Release Status 为 End Of Life，最新补丁版本为 1.30.14，EOL 日期为 2025-07-15，此后不再接收安全更新或 bug 修复 [1-3]。按官方支持策略，各补丁系列的支持期约为十四个月 [2-3]。因此 “2025 年” 对应的是 1.30 系列的生命周期终止时间，而非发布年份。

## 已读原文

- [1-1](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.30/README.md)
- [1-2](https://kubernetes.io/blog/2024/04/17/kubernetes-v1-30-release)
- [1-3](https://kubernetes.io/releases/1.30)
- [1-4](https://github.com/kubernetes/kubernetes/releases)
- [2-1](https://kubernetes.io/blog/2024/04/17/kubernetes-v1-30-release)
- [2-2](https://kubernetes.io/releases/1.30)
- [2-3](https://kubernetes.io/releases/patch-releases)
- [2-4](https://github.com/kubernetes/kubernetes/commits/master/CHANGELOG/CHANGELOG-1.30.md)
- [2-5](https://www.gitclear.com/open_repos/kubernetes/kubernetes/release/v1.30.1)
- [2-6](https://v1-32.docs.kubernetes.io/releases/patch-releases)
