# D:\Translator\parser\ast.py

# =================================================================
# 1. БАЗОВІ ВУЗЛИ
# =================================================================

class ASTNode:
    """Базовий клас для всіх вузлів Абстрактного Синтаксичного Дерева."""
    def __init__(self):
        # Атрибут для зберігання типу, виведеного семантичним аналізатором
        self.inferred_type = None 
        # Додайте інші атрибути, як-от рядок/стовпець, якщо потрібно
        
    def __str__(self):
        return self.__class__.__name__

class Program(ASTNode):
    """Корінь дерева. Містить список усіх глобальних інструкцій."""
    def __init__(self, statements):
        super().__init__()
        self.statements = statements

# =================================================================
# 2. ВУЗЛИ ОГОЛОШЕНЬ (Declarations)
# =================================================================

class VarDeclaration(ASTNode):
    """Оголошення змінної або константи (let/var ID: Type = Expr)."""
    def __init__(self, keyword, name, type_name, expression=None):
        super().__init__()
        self.keyword = keyword       # 'let' або 'var'
        self.name = name             # Ім'я ідентифікатора
        self.type_name = type_name   # Явно оголошений тип (наприклад, 'Int')
        self.expression = expression # Вираз, що присвоюється

class FunctionDeclaration(ASTNode):
    """Оголошення функції (func name(params) -> Type { body })."""
    def __init__(self, name, parameters, return_type, body):
        super().__init__()
        self.name = name
        self.parameters = parameters # Список VarDeclaration або подібних вузлів
        self.return_type = return_type
        self.body = body             # Вузол BlockStatement

class Parameter(ASTNode):
    """Параметр функції (val_a: Int)."""
    def __init__(self, name, type_name):
        super().__init__()
        self.name = name
        self.type_name = type_name

# =================================================================
# 3. ВУЗЛИ ВИРАЗІВ (Expressions)
# =================================================================

class BinaryOp(ASTNode):
    """Бінарний оператор (наприклад, a + b, x == y, 1..n)."""
    def __init__(self, operator, left, right):
        super().__init__()
        self.operator = operator # '+', '-', '==', '..', etc.
        self.left = left
        self.right = right

class UnaryOp(ASTNode):
    """Унарний оператор (наприклад, -n_count)."""
    def __init__(self, operator, operand):
        super().__init__()
        self.operator = operator # '-'
        self.operand = operand

class Literal(ASTNode):
    """Літеральні значення (наприклад, 42, 3.14159, true)."""
    def __init__(self, value, literal_type):
        super().__init__()
        self.value = value
        self.literal_type = literal_type # 'Int', 'Double', 'Bool'

class Identifier(ASTNode):
    """Використання ідентифікатора (наприклад, val_a)."""
    def __init__(self, name):
        super().__init__()
        self.name = name
        # Додайте тут посилання на символ у SymbolTable, коли це буде відомо
        self.symbol = None 

# =================================================================
# 4. ВУЗЛИ ІНСТРУКЦІЙ (Statements)
# =================================================================

class BlockStatement(ASTNode):
    """Блок інструкцій, обмежений фігурними дужками ({...})."""
    def __init__(self, statements):
        super().__init__()
        self.statements = statements

class IfStatement(ASTNode):
    """Конструкція if-else if-else."""
    def __init__(self, condition, then_body, else_body=None):
        super().__init__()
        self.condition = condition
        self.then_body = then_body # BlockStatement
        self.else_body = else_body # IfStatement або BlockStatement

class ReturnStatement(ASTNode):
    """Інструкція повернення (return Expr)."""
    def __init__(self, expression):
        super().__init__()
        self.expression = expression

class FunctionCall(ASTNode):
    """Виклик функції (function_name(arg1, arg2))."""
    def __init__(self, name, arguments):
        super().__init__()
        self.name = name
        self.arguments = arguments # Список вузлів Expression