# Python 3.8.0 与 Python 3.13.0 正式发布日期查证

Python 3.8.0 的正式发布日期为 **2019 年 10 月 14 日**，Python 3.13.0 的正式发布日期为 **2024 年 10 月 7 日**。两个日期均在 python.org 下载页与对应 PEP 发布日程中以明确文字给出，且相互一致：3.8.0 见下载页“Release date: Oct. 14, 2019”与 PEP 569 的“3.8.0 final: Monday, 2019-10-14”[1-1][1-2]；3.13.0 见下载页“Release date: Oct. 7, 2024”、PEP 719 的“3.13.0 final: Monday, 2024-10-07”以及 What's New 文档的“released on October 7, 2024”[2-2][2-1][2-3]。

## Python 3.8.0：2019-10-14

python.org 下载页《Python 3.8.0》标注“**Release date:** Oct. 14, 2019”，并说明“This is the stable release of Python 3.8.0”[1-1]。PEP 569《Python 3.8 Release Schedule》（作者 Łukasz Langa，Status: Final）在“Actual:”实际日期下列出“3.8.0 final: Monday, 2019-10-14”[1-2]。两者一致，不存在计划日期与实际发布日的差异；同一日程中相邻节点为 3.8.0 candidate 1（2019-10-01）与 beta 4（2019-08-30）[1-2]。

官方博客公告《Python 3.8.0 is now available》宣布“the availability of Python 3.8.0”并链接至上述下载页，可佐证发布事实；其正文未印出具体日期，日期以 URL 路径 `/2019/10/` 与下载页、PEP 569 相符[1-3][1-1][1-2]。

生命周期方面：下载页提示 3.8.0 已于 2024-10-07 到达生命周期终点（end-of-life），不再接收安全更新，并已被 Python 3.8.20 取代[1-1]；PEP 569 记载最终安全版本 3.8.20 的发布日期为 2024-09-06[1-2]。

## Python 3.13.0：2024-10-07

python.org 下载页《Python 3.13.0》标注“**Release date:** Oct. 7, 2024”，并说明“This is the stable release of Python 3.13.0”[2-2]。PEP 719《Python 3.13 Release Schedule》（作者 Thomas Wouters）在“Actual:”实际日期下列出“3.13.0 final: Monday, 2024-10-07”[2-1]。docs.python.org 的《What's New In Python 3.13》亦写明“Python 3.13 was released on October 7, 2024”[2-3]。三个来源日期完全一致。

发布公告方面，Python Insider 博客《Python 3.13.0 (final) released》与 discuss.python.org 发布帖《Python 3.13.0 (final) has been released》均以“Python 3.13.0 is now available”宣布发布并指向该下载页，正文未印出具体日期；博客 URL 路径含 `/2024/10/`，与 2024-10-07 相符[2-5][2-4]。发布帖提到 rc2 之后“everyone discovering nasty little problems in release candidate 2”，随后发布了 rc3[2-4]；PEP 719 记载 rc3 日期为 2024-10-01，最终版为 2024-10-07[2-1]。

生命周期方面：PEP 719 称 3.13 的安全更新将持续到约 2029 年 10 月，即 3.13.0 最终版发布后约五年[2-1]；下载页现提示 3.13.0 已被 Python 3.13.18 取代[2-2]，PEP 719 记载 3.13.18 的日期为 2026-10-25，截至查证日（2026-11-25）为最新版本[2-1]。

## 已读原文

- [1-1](https://www.python.org/downloads/release/python-380)
- [1-2](https://peps.python.org/pep-0569)
- [1-3](https://blog.python.org/2019/10/python-380-is-now-available)
- [2-1](https://peps.python.org/pep-0719)
- [2-2](https://www.python.org/downloads/release/python-3130)
- [2-3](https://docs.python.org/3/whatsnew/3.13.html)
- [2-4](https://discuss.python.org/t/python-3-13-0-final-has-been-released/66972)
- [2-5](https://blog.python.org/2024/10/python-3130-final-released)
