"""执行 Coder 生成的一个小段 Python：只有数据表达式、有限推导和白名单函数。"""  # 模块说明：自研沙箱解释器
import ast  # 用标准库把源码解析成语法树，而不是直接 exec
from operator import add, floordiv, mod, mul, sub, truediv  # 四则运算与整除/取模的实现函数

#是一个 自己实现的 Python 沙箱解释器 ，专门用来安全运行 LLM 生成的代码片段
MAX_CODE = 12_000  # 源码最大长度，防止超长代码
OPERATIONS = {ast.Add: add, ast.Sub: sub, ast.Mult: mul, ast.Div: truediv,
              ast.FloorDiv: floordiv, ast.Mod: mod}  # 允许的二元运算符白名单


def run_python(code, values, functions):  # 解析并求值一段受限代码，返回最终作用域
    """解析并运行白名单里的 Python 语法；不把生成内容交给 exec 或系统解释器。"""
    if len(code) > MAX_CODE:  # 代码过长
        raise ValueError("代码太长")  # 直接拒绝
    tree = ast.parse(code)  # 解析成语法树（语法错误会在这里抛 SyntaxError）
    steps = 2_000  # 剩余可求值的节点数，防止指数级展开

    def expression(node, scope):  # 递归解释单个表达式节点
        nonlocal steps  # 需要修改外层 steps 计数
        steps -= 1  # 消耗一步
        if steps < 0:  # 步数耗尽
            raise ValueError("代码步数超限")  # 拒绝执行
        if isinstance(node, ast.Constant):  # 字面量
            if type(node.value) in (str, int, float, bool, type(None)):  # 只允许这几种基础类型（type 精确匹配，排除子类）
                return node.value  # 直接返回字面量值
        if isinstance(node, ast.Name):  # 变量名
            return scope[node.id]  # 从作用域取值，取不到会抛 KeyError
        if isinstance(node, (ast.List, ast.Tuple)):  # 列表 / 元组字面量
            return [expression(v, scope) for v in node.elts]  # 逐元素求值（元组统一返回 list）
        if isinstance(node, ast.Dict):  # 字典字面量
            return {expression(k, scope): expression(v, scope) for k, v in zip(node.keys, node.values)}  # 键值分别求值
        if isinstance(node, ast.Subscript):  # 下标访问 a[i]
            return expression(node.value, scope)[expression(node.slice, scope)]  # 先求容器再求下标
        if isinstance(node, ast.IfExp):  # 三元表达式 a if test else b
            return expression(node.body if expression(node.test, scope) else node.orelse, scope)  # 先判断条件再选分支求值
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):  # 一元正负号，如 -5
            value = expression(node.operand, scope)  # 求操作数的值
            if type(value) not in (int, float) or abs(value) > 1e12:  # 只接受有界数值
                raise ValueError("一元运算只接受有界数值")  # 拒绝字符串或超大数
            return -value if isinstance(node.op, ast.USub) else value  # 按运算符返回正负
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATIONS:  # 四则运算且运算符在白名单
            a, b = expression(node.left, scope), expression(node.right, scope)  # 先求左右操作数
            if type(a) not in (int, float) or type(b) not in (int, float) or max(abs(a), abs(b)) > 1e12:  # 只允许有界数值
                raise ValueError("运算只接受有界数值")  # 拒绝字符串拼接 / 超大数
            return OPERATIONS[type(node.op)](a, b)  # 执行对应运算
        if isinstance(node, ast.ListComp) and len(node.generators) == 1:  # 只支持单层列表推导
            part = node.generators[0]  # 取出唯一的推导子句
            if isinstance(part.target, ast.Name) and not part.is_async and not part.ifs:  # 目标须是简单变量、非异步、无条件过滤
                items = expression(part.iter, scope)  # 求出被遍历的列表
                if isinstance(items, list) and len(items) <= 30:  # 只遍历长度 ≤30 的列表
                    return [expression(node.elt, {**scope, part.target.id: item}) for item in items]  # 逐项求值，循环变量放入临时作用域
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:  # 函数调用：只允许简单名字、不支持关键字参数
            if node.func.id in functions:  # 函数必须在白名单里
                return functions[node.func.id](*(expression(a, scope) for a in node.args))  # 求实参后调用
        raise ValueError(f"不允许的 Python 语法：{type(node).__name__}")  # 其余语法一律拒绝

    scope = dict(values)  # 复制一份输入变量，避免污染调用方的字典
    for line in tree.body:  # 逐行处理顶层语句（只允许赋值）
        if (not isinstance(line, ast.Assign) or len(line.targets) != 1  # 必须是单目标赋值
                or not isinstance(line.targets[0], ast.Name) or line.targets[0].id in values):  # 目标须是新变量名，不能覆盖输入
            raise ValueError("只允许给局部变量赋值")  # 其他语句一律拒绝
        scope[line.targets[0].id] = expression(line.value, scope)  # 求右侧表达式并写入作用域
    return scope  # 返回最终作用域，调用方从里面取 result
