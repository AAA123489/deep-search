# Python 3.12 正式发布日期核实：“2024 年正式发布”说法不成立

**结论：Python 3.12 的正式版（3.12.0 final）发布于 2023 年 10 月 2 日，因此“Python 3.12 于 2024 年正式发布”这一说法不正确。** 依据是四个独立官方来源一致给出同一日期：python.org 的 Python 3.12.0 发布页标注“Release date: Oct. 2, 2023”并称其为 3.12.0 的稳定版 [2-4]；PEP 693 将“3.12.0 final: Monday, 2023-10-02”列在“Actual”（实际）而非“Expected”（计划）之下 [2-1]；What's New 文档写明“Python 3.12 was released on October 2, 2023” [1-5]；文档版本列表记为“Python 3.12.0, released on 2 October 2023” [2-2]。Python Insider 官方博客亦以“Python 3.12.0 (final) now available … Finally, it's final!”宣告该版本 [2-5]。

## 一、正式发布日期：2023-10-02

| 来源 | 原文表述 | 日期 |
|---|---|---|
| python.org 发布页 Python 3.12.0 [2-4] | “Release date: Oct. 2, 2023”；“This is the stable release of Python 3.12.0” | 2023-10-02 |
| PEP 693 [2-1] | “3.12.0 final: Monday, 2023-10-02”，列于“Actual”之下 | 2023-10-02 |
| What's New In Python 3.12 [1-5] | “Python 3.12 was released on October 2, 2023.” | 2023-10-02 |
| python.org 文档版本列表 [2-2] | “Python 3.12.0, released on 2 October 2023” | 2023-10-02 |
| Python Insider 官方博客 [2-5] | “Python 3.12.0 (final) now available” | 2023-10 |

PEP 693 中该日期位于“Actual”列表，说明计划日期与实际发布日期一致，不存在推迟到 2024 年的情况；预发布阶段也全部在 2023 年内结束，最后一个候选版 rc3 为 2023-09-19 [2-1]。

## 二、2024 年实际发生的 3.12 相关事件（误解的可能来源）

**1）2024 年发布的是 3.12 系列的维护版本，而非特性版本首发。** 2024 年内共发布 3.12.2 至 3.12.8 七个维护版本：3.12.2（2024-02-06）、3.12.3（2024-04-09）、3.12.4（2024-06-06）、3.12.5（2024-08-06）、3.12.6（2024-09-06）、3.12.7（2024-10-01）、3.12.8（2024-12-03）[2-1][2-2]。其中 3.12.2 发布页原文明确其性质：“Release date: Feb. 6, 2024”；“This is the second maintenance release of Python 3.12 … containing more than 350 bugfixes, build improvements and documentation changes since 3.12.1” [2-3]。

**2）2024 年起 3.12 成为部分主流发行版的默认解释器**，易被误读为“2024 年发布”：Ubuntu 24.04 LTS（Noble Numbat）可用 Python 3 版本仅 3.12，`python3-defaults` 版本为 3.12；Ubuntu 24.10（Oracular Oriole）可用 3.12、3.13，默认仍为 3.12 [2-6]。

**3）2024 年 10 月 7 日发布的是 Python 3.13.0，不是 3.12** [2-2][2-7]。年份与相邻版本号容易造成混淆。

## 三、3.12 的支持周期现状

依据 PEP 693 的“3.12 Lifespan”与 Python Developer's Guide 的版本状态表 [2-1][2-7]：

- **bugfix（维护）阶段**：约每 2 个月一次，持续约 18 个月。最后一个带二进制安装包的常规 bugfix 版本为 3.12.10（2025-04-08），PEP 693 标注为“Final regular bugfix release with binary installers” [2-1]。
- **security（仅安全修复、仅源码）阶段**：此后不定期发布源码安全版本，PEP 693 列出 3.12.11（2025-06-03）至 3.12.16（2026-10-25）等 [2-1][2-2]。
- DevGuide 状态表显示 3.12 当前状态为 **security**，首次发布 2023-10-02，终止支持（End of life）为 2028-10 [2-7]。

## 四、判定与表述建议

- 判定：**错误**。“2024 年正式发布”混淆了“特性版本首发（2023-10-02）”与“2024 年内的维护版本发布、发行版默认版本切换”。
- 建议表述：“Python 3.12.0 正式版于 2023 年 10 月 2 日发布；2024 年期间发布了 3.12.2–3.12.8 等维护版本，Ubuntu 24.04 LTS 亦以 3.12 为默认 Python 3；3.12 的常规 bugfix 支持以 3.12.10（2025-04-08）为最后一个带二进制安装包的版本收尾，此后仅提供源码安全修复至 2028 年 10 月。”

## 已读原文

- [1-1](https://peps.python.org/pep-0693)
- [1-2](https://www.python.org/downloads/release/python-3120)
- [1-3](https://www.python.org/downloads)
- [1-4](https://www.python.org/doc/versions)
- [1-5](https://docs.python.org/3/whatsnew/3.12.html)
- [2-1](https://peps.python.org/pep-0693)
- [2-2](https://www.python.org/doc/versions)
- [2-3](https://www.python.org/downloads/release/python-3122)
- [2-4](https://www.python.org/downloads/release/python-3120)
- [2-5](https://blog.python.org/2023/10/python-3120-final-now-available)
- [2-6](https://ubuntu.com/developers/docs/reference/availability/python)
- [2-7](https://devguide.python.org/versions)
