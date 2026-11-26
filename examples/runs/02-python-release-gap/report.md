# Python 3.8.0 与 3.13.0 正式发布日期核实及间隔天数计算

**结论：** Python 3.8.0 的正式发布日期为 **2019 年 10 月 14 日**，Python 3.13.0 的正式发布日期为 **2024 年 10 月 7 日**；后者比前者晚发布 **1820 天**。

**依据：** 两个日期均经官方发布日程 PEP 与 python.org 文档版本索引交叉核对一致——PEP 569 记载 "3.8.0 final: Monday, 2019-10-14" [1-2]，文档版本索引记载 "Python 3.8.0, released on 14 October 2019" [1-4]；PEP 719 记载 "3.13.0 final: Monday, 2024-10-07" [1-1]，文档版本索引记载 "Python 3.13.0, released on 7 October 2024" [1-4]，《What's New In Python 3.13》亦载明 "Python 3.13 was released on October 7, 2024" [1-3]。天数差由 Python 的 `datetime.date` 计算得出。

## 一、Python 3.8.0 的正式发布日期

Python 3.8.0 于 **2019 年 10 月 14 日**（星期一）正式发布。PEP 569《Python 3.8 Release Schedule》的发布日程表将其列为 "3.8.0 final: Monday, 2019-10-14"，此前最后一个候选版为 2019-10-01 的 3.8.0 candidate 1 [1-2]。python.org 文档版本索引同样记载 "Python 3.8.0, released on 14 October 2019" [1-4]。两个独立官方来源一致。

## 二、Python 3.13.0 的正式发布日期

Python 3.13.0 于 **2024 年 10 月 7 日**（星期一）正式发布。PEP 719《Python 3.13 Release Schedule》的发布日程表将其列为 "3.13.0 final: Monday, 2024-10-07"，此前最后一个候选版为 2024-10-01 的 3.13.0 candidate 3 [1-1]。python.org 文档版本索引记载 "Python 3.13.0, released on 7 October 2024" [1-4]，《What's New In Python 3.13》亦载明 "Python 3.13 was released on October 7, 2024" [1-3]。多个独立官方来源一致。

## 三、相差天数计算

以 Python 的 `datetime.date` 计算，所用表达式为 `(date(2024, 10, 7) - date(2019, 10, 14)).days`：

| 项目 | 值 |
|---|---|
| 2019-10-14 距 1970-01-01 的序数 | 18184 |
| 2024-10-07 距 1970-01-01 的序数 | 20004 |
| 序数差（校验） | 20004 − 18184 = 1820 |
| 直接日期差 | 1820 天 |

两种算法结果一致：**Python 3.13.0 比 Python 3.8.0 晚发布 1820 天**，即 1820 天 = 260 周整；按日历折算约为 4 年 11 个月 23 天。

## 四、补充印证

PEP 569 记载 Python 3.8 的源码安全更新提供至 "until October 7th 2024"，并写明 "As of 2024-10-07, 3.8 has reached the end-of-life phase" [1-2]；PEP 719 记载 3.13.0 final 为 2024-10-07 [1-1]。两者日期相同，即 3.8 的终止支持日恰为 3.13.0 的发布日，与上述两个发布日期相互印证。

## 已读原文

- [1-1](https://peps.python.org/pep-0719)
- [1-2](https://peps.python.org/pep-0569)
- [1-3](https://docs.python.org/3/whatsnew/3.13.html)
- [1-4](https://www.python.org/doc/versions)
