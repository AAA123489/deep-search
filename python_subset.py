"""执行 Coder 生成的一个小段 Python：只有数据表达式、有限推导和白名单函数。"""  # 模块说明：自研沙箱解释器
import ast  # 用标准库把源码解析成语法树，而不是直接 exec
from operator import add, eq, floordiv, ge, gt, le, lt, mod, mul, ne, sub, truediv  # 算术与比较的实现函数

#是一个 自己实现的 Python 沙箱解释器 ，专门用来安全运行 LLM 生成的代码片段
MAX_CODE = 12_000  # 源码最大长度，防止超长代码
MAX_ITEMS = 30  # 列表推导、sorted/list/set/range 等序列操作的最大长度
OPERATIONS = {ast.Add: add, ast.Sub: sub, ast.Mult: mul, ast.Div: truediv,
              ast.FloorDiv: floordiv, ast.Mod: mod}  # 允许的二元运算符白名单
COMPARISONS = {ast.Eq: eq, ast.NotEq: ne, ast.Lt: lt, ast.LtE: le,
               ast.Gt: gt, ast.GtE: ge}  # 允许的比较运算符白名单
ALLOWED_SYNTAX = ("赋值、四则/整除/取模、比较、and/or/not、三元表达式、下标与切片、"
                  "列表/元组/字典字面量、单层列表推导、白名单函数调用")


def _as_items(value):  # 把有界序列转成 list；拒绝生成器和超大序列
    if isinstance(value, (list, tuple, range, set, str)):
        try:
            size = len(value)
        except OverflowError:  # 超大 range 的 len 会溢出
            raise ValueError(f"序列长度不能超过 {MAX_ITEMS}") from None
        if size > MAX_ITEMS:
            raise ValueError(f"序列长度不能超过 {MAX_ITEMS}")
        return list(value)
    raise ValueError("只能对列表/元组/集合/字符串/range 做这种操作")


def safe_list(value=()):  # 有界 list()：避免 list(range(10**9)) 直接吃光内存
    return _as_items(value)


def safe_tuple(value=()):  # 有界 tuple()
    return tuple(_as_items(value))


def safe_set(value=()):  # 有界 set()
    return set(_as_items(value))


def safe_sorted(value, key=None, reverse=False):  # 有界 sorted()，key 只能是作用域里的白名单函数
    if key is not None and not callable(key):
        raise ValueError("sorted 的 key 必须是白名单函数")
    return sorted(_as_items(value), key=key, reverse=reverse)


def safe_range(*args):  # 有界 range()：长度上限与列表推导一致
    result = range(*args)
    try:
        size = len(result)
    except OverflowError:
        raise ValueError(f"range 长度不能超过 {MAX_ITEMS}") from None
    if size > MAX_ITEMS:
        raise ValueError(f"range 长度不能超过 {MAX_ITEMS}")
    return result


def run_python(code, values, functions):  # 解析并求值一段受限代码，返回最终作用域
    """解析并运行白名单里的 Python 语法；不把生成内容交给 exec 或系统解释器。"""
    if len(code) > MAX_CODE:  # 代码过长
        raise ValueError(f"代码不能超过 {MAX_CODE} 字符")  # 直接拒绝
    tree = ast.parse(code)  # 解析成语法树（语法错误会在这里抛 SyntaxError）
    steps = 2_000  # 剩余可求值的节点数，防止指数级展开
    allowed = "、".join(sorted(functions))  # 报错时把所有可用函数列出来

    def expression(node, scope):  # 递归解释单个表达式节点
        nonlocal steps  # 需要修改外层 steps 计数
        steps -= 1  # 消耗一步
        if steps < 0:  # 步数耗尽
            raise ValueError("代码步数超限，请拆成更短的表达式或多次调用")  # 拒绝执行
        if isinstance(node, ast.Constant):  # 字面量
            if type(node.value) in (str, int, float, bool, type(None)):  # 只允许这几种基础类型（type 精确匹配，排除子类）
                return node.value  # 直接返回字面量值
            raise ValueError(f"不支持的常量类型：{type(node.value).__name__}")
        if isinstance(node, ast.Name):  # 变量名
            if node.id not in scope:  # 未定义变量给出可操作提示
                raise ValueError(f"未定义变量 {node.id}")
            return scope[node.id]  # 从作用域取值
        if isinstance(node, (ast.List, ast.Tuple)):  # 列表 / 元组字面量
            items = []  # 逐元素求值，元组统一返回 list
            for element in node.elts:
                if isinstance(element, ast.Starred):  # 支持 [*a, *b] 展开
                    spread = expression(element.value, scope)
                    if not isinstance(spread, (list, tuple, range, set, str)):
                        raise ValueError("展开运算只接受列表/元组/集合/字符串/range")
                    items.extend(spread)
                else:
                    items.append(expression(element, scope))
            return items
        if isinstance(node, ast.Dict):  # 字典字面量
            return {expression(k, scope): expression(v, scope) for k, v in zip(node.keys, node.values)}  # 键值分别求值
        if isinstance(node, ast.Subscript):  # 下标访问 a[i] 或切片 a[1:3]
            container = expression(node.value, scope)
            if isinstance(node.slice, ast.Slice):  # 切片：上下界与步长都可省略
                lower = expression(node.slice.lower, scope) if node.slice.lower else None
                upper = expression(node.slice.upper, scope) if node.slice.upper else None
                step = expression(node.slice.step, scope) if node.slice.step else None
                return container[lower:upper:step]
            return container[expression(node.slice, scope)]  # 普通下标
        if isinstance(node, ast.IfExp):  # 三元表达式 a if test else b
            return expression(node.body if expression(node.test, scope) else node.orelse, scope)  # 先判断条件再选分支求值
        if isinstance(node, ast.UnaryOp):  # 一元运算
            if isinstance(node.op, ast.Not):  # not：常用于布尔判断
                return not expression(node.operand, scope)
            if isinstance(node.op, (ast.UAdd, ast.USub)):  # 一元正负号，如 -5
                value = expression(node.operand, scope)  # 求操作数的值
                if type(value) not in (int, float) or abs(value) > 1e12:  # 只接受有界数值
                    raise ValueError("一元正负号只接受 1e12 以内的数值")
                return -value if isinstance(node.op, ast.USub) else value  # 按运算符返回正负
            raise ValueError(f"不支持的一元运算符：{type(node.op).__name__}")
        if isinstance(node, ast.BinOp):  # 二元运算：只放行四则、整除与取模
            if type(node.op) not in OPERATIONS:
                raise ValueError(f"不支持的运算符：{type(node.op).__name__}；只支持 + - * / // %")
            a, b = expression(node.left, scope), expression(node.right, scope)  # 先求左右操作数
            if type(a) not in (int, float) or type(b) not in (int, float) or max(abs(a), abs(b)) > 1e12:  # 只允许有界数值
                raise ValueError("四则运算只接受 1e12 以内的数值；不支持字符串拼接或重复")  # 拒绝字符串拼接 / 超大数
            return OPERATIONS[type(node.op)](a, b)  # 执行对应运算
        if isinstance(node, ast.Compare):  # 链式比较 a < b <= c
            if any(type(op) not in COMPARISONS for op in node.ops):
                raise ValueError("只支持 ==、!=、<、<=、>、>= 比较")
            left = expression(node.left, scope)
            for op, comparator in zip(node.ops, node.comparators):
                right = expression(comparator, scope)
                if not COMPARISONS[type(op)](left, right):
                    return False  # 短路返回，与 Python 语义一致
                left = right
            return True
        if isinstance(node, ast.BoolOp):  # and / or，按 Python 的短路语义返回操作数
            if not isinstance(node.op, (ast.And, ast.Or)):
                raise ValueError("只支持 and / or")
            value = expression(node.values[0], scope)
            for item in node.values[1:]:
                if isinstance(node.op, ast.And) and not value:
                    return value
                if isinstance(node.op, ast.Or) and value:
                    return value
                value = expression(item, scope)
            return value
        if isinstance(node, ast.ListComp) and len(node.generators) == 1:  # 只支持单层列表推导
            part = node.generators[0]  # 取出唯一的推导子句
            if isinstance(part.target, ast.Name) and not part.is_async and not part.ifs:  # 目标须是简单变量、非异步、无条件过滤
                items = expression(part.iter, scope)  # 求出被遍历的序列
                if not isinstance(items, (list, tuple, range, set, str)):
                    raise ValueError("列表推导只能遍历列表/元组/集合/字符串/range")
                items = list(items)
                if len(items) > MAX_ITEMS:  # 只遍历有界序列
                    raise ValueError(f"列表推导的序列不能超过 {MAX_ITEMS} 项")
                return [expression(node.elt, {**scope, part.target.id: item}) for item in items]  # 逐项求值，循环变量放入临时作用域
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):  # 函数调用：只允许白名单里的简单名字
            name = node.func.id
            if name not in functions:  # 函数必须在白名单里
                raise ValueError(f"不允许调用 {name}；可用函数：{allowed}")
            args = []
            for argument in node.args:
                if isinstance(argument, ast.Starred):  # 支持 f(*args)
                    spread = expression(argument.value, scope)
                    if not isinstance(spread, (list, tuple)):
                        raise ValueError("* 展开只接受列表或元组")
                    args.extend(spread)
                else:
                    args.append(expression(argument, scope))
            kwargs = {}
            for keyword in node.keywords:
                if keyword.arg is None:  # **kwargs 不允许
                    raise ValueError("不支持 **kwargs；请显式传参数")
                kwargs[keyword.arg] = expression(keyword.value, scope)
            return functions[name](*args, **kwargs)  # 调用白名单函数
        if isinstance(node, ast.Call):  # 方法调用 / 对表达式的调用不在白名单内
            raise ValueError("只允许调用白名单函数，不支持方法调用")
        raise ValueError(f"不允许的语法：{type(node).__name__}；只允许：{ALLOWED_SYNTAX}")  # 其余语法一律拒绝

    scope = dict(values)  # 复制一份输入变量，避免污染调用方的字典
    for line in tree.body:  # 逐行处理顶层语句（只允许赋值）
        if isinstance(line, ast.Expr):  # 模型常把 result 单独写一行；这种情况专门提示
            raise ValueError("顶层不要单独写表达式；请用 result = ... 交回结果")
        if (not isinstance(line, ast.Assign) or len(line.targets) != 1
                or not isinstance(line.targets[0], ast.Name)):
            raise ValueError("顶层只允许单变量赋值，如 result = ...；不支持 import、函数定义或循环语句")
        name = line.targets[0].id
        if name in values:  # 不能覆盖输入变量
            raise ValueError(f"不能覆盖输入变量 {name}；请使用新的变量名")
        scope[name] = expression(line.value, scope)  # 求右侧表达式并写入作用域
    return scope  # 返回最终作用域，调用方从里面取 result
