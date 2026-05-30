import sys
import os

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common')) 

from lexer_module import lex, tableOfSymb 

tableOfVar = {
    'univ': {
        'declIn': '-'
    }
}
current_context = 'univ'              # Поточний контекст

# =========================================================================
# ГЛОБАЛЬНІ ЗМІННІ ПАРСЕРА
# =========================================================================

token_stream = None 
token_index = 0     
current_token_info = None # Зберігає (numLine, lexeme, token, index/id)
postfixCode = []  # Список для зберігання кортежів (лексема, токен)
label_count = 0
mainCode = []
functionsCode = {}

def create_label():
    global label_count
    label_count += 1
    return f"m{label_count}"

# Функція запису у файл (викликається в кінці run_parser)
def save_postfix(filename):
    with open(filename.replace('.psm1', '.postfix'), 'w') as f:
        for lex, tok in postfixCode:
            f.write(f"{lex} {tok}\n")

def postfixCodeGen(lexeme, token):
    """Додає інструкцію до відповідного списку залежно від контексту."""
    global mainCode, functionsCode
    
    if current_context == 'univ':
        mainCode.append((lexeme, token))
    else:
        # Визначаємо ім'я функції, піднімаючись по дереву контекстів
        func_context = current_context
        while func_context != 'univ' and func_context not in tableOfVar['univ']:
            func_context = tableOfVar[func_context]['declIn']
        
        # Записуємо код у відповідний кошик словника
        if func_context not in functionsCode:
            functionsCode[func_context] = []
        functionsCode[func_context].append((lexeme, token))

def print_tableOfVar():
    """Виводить вміст таблиці ідентифікаторів та список функцій"""
    global tableOfVar
    print("\n" + "="*60)
    print("*** РЕЗУЛЬТАТИ СЕМАНТИЧНОГО АНАЛІЗУ ***")
    
    # Вивід функцій (з глобального контексту)
    print("\nОГОЛОШЕНІ ФУНКЦІЇ:")
    if 'univ' in tableOfVar:
        for name, attr in tableOfVar['univ'].items():
            if isinstance(attr, tuple) and attr[1] == 'func':
                # attr: (index, kind, return_type, num_params, context_name)
                print(f"  • {name:<10} | Тип: {attr[2]:<7} | Параметрів: {attr[3]}")

    # Повний вивід таблиці (ваш існуючий код)
    for context, entries in tableOfVar.items():
        print(f"\nКонтекст: {context} (Батько: {entries.get('declIn', '-')})")
        for name, attr in entries.items():
            if name == 'declIn': continue
            print(f"  {name:<15} {attr}")
    print("="*60 + "\n")

def enter_context(name):
    """Вхід у новий контекст (функція або блок)."""
    global current_context
    tableOfVar[name] = {'declIn': current_context}
    current_context = name

def exit_context():
    """Вихід із поточного контексту."""
    global current_context
    current_context = tableOfVar[current_context]['declIn']

def error(message):
    """Виводить синтаксичну помилку і зупиняє роботу."""
    line = current_token_info[0] if current_token_info else 'EOF'
    token_type = get_current_token()
    print(f"\n*** СИНТАКСИЧНА ПОМИЛКА у рядку {line}: {message}")
    print(f"    Отримано токен: '{current_token_info[1]}' ({token_type})")
    sys.exit(1)

def get_current_token():
    """Повертає лише тип поточного токена."""
    if current_token_info is None:
        return 'EOF'
    return current_token_info[2] 

def next_token():
    """Споживає поточний токен і переходить до наступного."""
    global token_index, current_token_info
    
    if token_index < len(token_stream):
        current_token_info = token_stream[token_index]
        token_index += 1
    else:
        current_token_info = None # Досягнуто EOF
    
    return get_current_token()

def match(expected_token_type):
    """Перевіряє відповідність токена і споживає його."""
    if get_current_token() == expected_token_type:
        print(f"Match: {expected_token_type} ('{current_token_info[1]}')")
        next_token() 
    else:
        error(f"Очікувався токен '{expected_token_type}'")

def insert_variable(name, var_type, kind='var'): # ДОДАНО kind='var'
    """
    Додає змінну/функцію у поточний контекст.
    Повертає повідомлення про помилку при повторному оголошенні.
    """
    global tableOfVar, current_context
    if name in tableOfVar[current_context]:
        return f"Семантична помилка: повторне оголошення '{name}' у {current_context}"
    
    index = len(tableOfVar[current_context])  # унікальний індекс у контексті
    # Тепер kind використовується тут:
    tableOfVar[current_context][name] = (index, kind, var_type, 'undefined', '-') 
    return True

def find_variable(name):
    """
    Пошук змінної у поточному та батьківських контекстах.
    Повертає атрибути (кортеж) або повідомлення про помилку (рядок).
    """
    res = findName(name, tableOfVar, current_context, [])
    
    if isinstance(res, str):
        # findName повернув повідомлення про помилку
        return res
    else:
        # findName повернув ((cxt, name, attr), contexts)
        (context, name, attr), _ = res
        return attr # Повертаємо лише атрибути (кортеж)
    
def findName(name, table, cxt, contexts):
    """
    Пошук ідентифікатора у поточному та батьківських контекстах
    """
    try:
        contexts.append(cxt)
        attr = table[cxt][name]
        return ((cxt, name, attr), contexts)

    except KeyError:
        if cxt == 'univ':
            return f"Семантична помилка: ім'я '{name}' не знайдено в контекстах {contexts}"
        else:
            parent = table[cxt]['declIn']
            return findName(name, table, parent, contexts)

# =========================================================================
# 2. ФУНКЦІЇ РЕКУРСИВНОГО СПУСКУ (ЗА ГРАМАТИКОЮ)
# =========================================================================

def parse_program():
    print("-> Program")
    if get_current_token() == 'id' and current_token_info[1] == 'program':
        next_token()

    while get_current_token() != 'EOF':
        if get_current_token() == 'id' and current_token_info[1] == 'end':
            next_token()
            break
        parse_statement()


def assign_variable(var_name, expr_type):
    """
    Присвоєння значення змінній із перевіркою типу.
    """
    res = findName(var_name, tableOfVar, current_context, [])
    
    if isinstance(res, str):  # Якщо повертає повідомлення про помилку
        error(res)
    
    (context, name, attr), _ = res
    kind = attr[1]
    var_type = attr[2]

    if kind != 'var':
        error(f"Неможливо присвоїти значення {name}, це не змінна")
    
    if var_type != expr_type:
        error(f"Помилка типу: {name} має тип {var_type}, вираз типу {expr_type}")

    # Оновлюємо значення змінної
    tableOfVar[context][name] = (attr[0], kind, var_type, 'визначене значення', attr[4])


def parse_decl():
    print("-> Decl")
    if get_current_token() == 'keyword' and current_token_info[1] in ('var', 'let'):
        match('keyword')
        var_name = current_token_info[1]
        
        # 1. ГЕНЕРАЦІЯ: Адреса для ініціалізації
        postfixCodeGen(var_name, 'l-val')
        
        match('id')
        var_type = None
        if get_current_token() == 'colon':
            match('colon')
            type_name_raw = current_token_info[1] 
            parse_type()
            var_type = type_name_raw.lower()
            if var_type == 'double': var_type = 'float' 

        match('assign_op') # =
        expr_type = parse_expression() 

        if var_type is None: var_type = expr_type
        
        res = insert_variable(var_name, var_type)
        if res != True: error(res)

        # 2. ГЕНЕРАЦІЯ: Присвоєння початкового значення
        postfixCodeGen('=', 'assign_op')

def parse_type():
    """
    Type -> Int | Double | Bool | String
    """
    print("-> Type")
    if get_current_token() == 'type':
        match('type')
    else:
        error("Очікувався тип (Int, Double, Bool, String)")


def parse_block():
    """
    Block -> { (Statement)* }
    """
    print("-> Block")

    block_name = f"block_{token_index}"
    enter_context(block_name)

    match('block_op')  # {

    while get_current_token() != 'block_op' or current_token_info[1] != '}':
        parse_statement()

    match('block_op')  # }

    exit_context()



# -------------------------------------------------------------------------
# ФУНКЦІЇ ДЛЯ ВИРАЗІВ (ЗА ПРІОРИТЕТОМ) - Ланцюгові правила (E1-E6)
# -------------------------------------------------------------------------

def parse_expression():
    print("-> Expression")
    left_type = parse_log_and_expr()
    
    while get_current_token() == 'log_or':
        op_lexeme = current_token_info[1] # Зберігаємо '||'
        match('log_or')
        
        right_type = parse_log_and_expr()
        
        if left_type.lower() != 'bool' or right_type.lower() != 'bool': # Додано .lower()
            error(f"Помилка типу: '||' очікує Bool, отримано {left_type} || {right_type}")
        
        # ГЕНЕРАЦІЯ: додаємо логічне АБО в постфіксний список
        postfixCodeGen(op_lexeme, 'log_or')
        left_type = 'bool'
    
    return left_type

def get_label_addresses():
    """Рахує індекс кожної інструкції, ігноруючи самі мітки як команди"""
    labels_map = {}
    current_instr_ptr = 0
    
    # Перший прохід: визначаємо, на яку адресу вказує кожна мітка
    for lexeme, token in postfixCode:
        if token == 'colon':
            labels_map[lexeme] = current_instr_ptr
        else:
            current_instr_ptr += 1
    return labels_map

def parse_log_and_expr():
    print("-> LogAndExpr")
    left_type = parse_rel_expr()
    
    while get_current_token() == 'log_and':
        op_lexeme = current_token_info[1] # Зберігаємо '&&'
        match('log_and')
        
        right_type = parse_rel_expr()
        
        if left_type.lower() != 'bool' or right_type.lower() != 'bool': # Додано .lower()
            error(f"Помилка типу: '&&' очікує Bool, отримано {left_type} && {right_type}")
        
        # ГЕНЕРАЦІЯ: оператор іде в стек після значень
        postfixCodeGen(op_lexeme, 'log_and')
        left_type = 'bool'
    
    return left_type

def parse_rel_expr():
    """RelExpr -> AddExpr [ ( == | != | < | <= | > | >= ) AddExpr ]"""
    print("-> RelExpr")
    left_type = parse_add_expr()
    
    rel_ops = ('eq_op', 'rel_op')
    if get_current_token() in rel_ops:
        op = get_current_token()
        match(op)
        right_type = parse_add_expr()
        if left_type != right_type:
            error(f"Помилка типу: порівняння {left_type} {op} {right_type}")
        left_type = 'Bool'
    
    return left_type

def parse_add_expr():
    left = parse_mult_expr()
    while get_current_token() == 'add_op':
        op_lexeme = current_token_info[1] # Запам'ятовуємо лексему (+ або -)
        match('add_op')
        parse_mult_expr()
        postfixCodeGen(op_lexeme, 'add_op') # Додаємо ПІСЛЯ операндів
    return left

# parser.py
def parse_mult_expr():
    left_type = parse_power_expr() 

    while get_current_token() == 'mult_op':
        op_lexeme = current_token_info[1] # Зберігаємо лексему (*, /, %)
        match('mult_op')

        right_type = parse_power_expr() 

        if left_type != right_type:
            error(f"Помилка типу у множенні: {left_type} {op_lexeme} {right_type}")

        # ГЕНЕРАЦІЯ: додаємо оператор після обох операндів
        postfixCodeGen(op_lexeme, 'mult_op')

    return left_type

def parse_power_expr():
    """PowerExpr -> UnaryExpr [ ^ PowerExpr ]"""
    print("-> PowerExpr")
    # Отримуємо тип першого числа
    left_type = parse_unary_expr()
    
    if get_current_token() == 'pow_op':
        op_lexeme = current_token_info[1]
        match('pow_op')
        
        right_type = parse_power_expr()
        
        # ГЕНЕРАЦІЯ: записуємо оператор у постфіксний код
        postfixCodeGen(op_lexeme, 'pow_op')
        
        left_type = 'float' 
    
    return left_type


def parse_unary_expr():
    """UnaryExpr -> [-] Primary"""
    print("-> UnaryExpr")
    
    if get_current_token() == 'add_op' and current_token_info[1] == '-':
        match('add_op')
        operand_type = parse_primary() 
        if operand_type not in ('int', 'float'):
            error(f"Семантична помилка: унарний мінус не можна застосувати до типу {operand_type}")
        postfixCodeGen('NEG', 'math_op')
        
        return operand_type
    return parse_primary()


def parse_primary():
    token = get_current_token()
    lexeme = current_token_info[1] # Зберігаємо лексему для запису

    if token == 'int':
        postfixCodeGen(lexeme, 'int') # ГЕНЕРАЦІЯ
        match('int')
        return 'int'

    elif token == 'float':
        postfixCodeGen(lexeme, 'float') # ГЕНЕРАЦІЯ
        match('float')
        return 'float'

    elif token == 'bool_literal':
        val = lexeme.upper()
        postfixCodeGen(val, 'bool') # ГЕНЕРАЦІЯ
        match('bool_literal')
        return 'bool'

    elif token == 'string':
        postfixCodeGen(lexeme, 'string') # ГЕНЕРАЦІЯ
        match('string')
        return 'string'

    elif token == 'id':
        name = lexeme
        # Для змінної ми спочатку кладемо її ім'я (адресу) на стек
        match('id')

        res = find_variable(name)
        if isinstance(res, str):
            error(res)

        (_, kind, var_type, _, _) = res

        # Перевірка на виклик функції
        if get_current_token() == 'par_op' and current_token_info[1] == '(':
            if kind != 'func':
                 error(f"Семантична помилка: '{name}' не є функцією")
            
            match('par_op') # (
            if get_current_token() != 'par_op' or current_token_info[1] != ')':
                parse_args()
            match('par_op') # )
            
            # Після парсингу аргументів додаємо виклик функції
            postfixCodeGen(name, 'func_call') # ГЕНЕРАЦІЯ ВИКЛИКУ
            return var_type
        else:
            postfixCodeGen(name, 'r-val')
            return var_type

    elif token == 'par_op' and lexeme == '(':
        match('par_op')
        t = parse_expression()
        match('par_op')
        return t

    else:
        error("Очікувався ідентифікатор або константа")

def parse_func_call():
    """FuncCall -> id ( [Args] )"""
    print("-> FuncCall")
    match('id')
    match('par_op') # (
    
    # [Args] - опціонально
    if get_current_token() != 'par_op' or current_token_info[1] != ')':
        parse_args()
        
    match('par_op') # )

def parse_args():
    """Args -> id : Expression (, id : Expression)*"""
    print("-> Args")
    match('id')
    match('colon')
    parse_expression()
    
    while get_current_token() == 'comma':
        match('comma')
        match('id')
        match('colon')
        parse_expression()

# -------------------------------------------------------------------------
# ІНСТРУКЦІЇ ПОТОКУ ТА ІНШЕ (F1-L5)
# -------------------------------------------------------------------------
def parse_assignment():
    var_name = current_token_info[1]
    
    # 1. ГЕНЕРАЦІЯ: кладемо ім'я (адресу) на стек
    postfixCodeGen(var_name, 'l-val')
    
    match('id')
    match('assign_op')

    # 2. Парсимо вираз (його результат ляже на стек після адреси)
    expr_type = parse_expression()

    # Семантичні перевірки (з вашого коду)
    var_attr = find_variable(var_name)
    if isinstance(var_attr, str): error(var_attr)

    (_, kind, var_type, _, _) = var_attr
    if kind == 'const': error(f"Неможливо змінити константу '{var_name}'")
    if var_type != expr_type: error(f"Несумісні типи: {var_type} = {expr_type}")

    # 3. ГЕНЕРАЦІЯ: оператор присвоєння
    postfixCodeGen('=', 'assign_op')
    
    match('semicolon')

def parse_stmt():
    """Stmt -> FuncDef | FlowStmt | ExprStmt"""
    token = get_current_token()
    lexeme = current_token_info[1]
    print("-> Stmt")
    
    if token == 'keyword' and lexeme == 'func':
        parse_func_def()
        
    elif token == 'keyword' and lexeme in ('if', 'for', 'return'): # <--- ТІЛЬКИ Flow Control
        parse_flow_stmt()
        
    elif token == 'id':
        if token_index < len(token_stream) and token_stream[token_index][2] == 'assign_op':
            parse_assignment()
        else:
         parse_expr_stmt()
        
    elif token == 'keyword' and lexeme in ('read', 'print'): # <--- read/print є ExprStmt
        parse_expr_stmt()
        
    else:
        error("Неочікувана інструкція")
        
def parse_func_def():
    global current_context, tableOfVar

    match('keyword')  # func
    func_name = current_token_info[1]
    match('id')

    # Створюємо новий контекст для функції
    tableOfVar[func_name] = {'declIn': current_context}
    prev_context = current_context
    current_context = func_name

    match('par_op') # (
    # Підраховуємо кількість параметрів
    num_params = parse_params_and_count() 
    match('par_op') # )

    match('arrow_op') # ->
    
    # Зчитуємо тип повернення
    return_type_raw = current_token_info[1] 
    parse_type()
    return_type = return_type_raw.lower()
    if return_type == 'double': return_type = 'float'
        
    # Реєструємо функцію в батьківському контексті з усіма атрибутами
    # Формат: (index, 'func', тип_повернення, к-сть_параметрів, ім'я_контексту)
    index = len(tableOfVar[prev_context])
    tableOfVar[prev_context][func_name] = (index, 'func', return_type, num_params, func_name) 
    
    # Парсимо тіло функції
    match('block_op')  # {
    while get_current_token() != 'block_op' or current_token_info[1] != '}':
        parse_statement()
    match('block_op')  # }

    # Генеруємо інструкцію виходу для PSM
    postfixCodeGen('RET', 'RET')

    exit_context()

def parse_params_and_count():
    count = 0
    if get_current_token() == 'id':
        parse_param() # Ваша існуюча функція, що додає змінну в таблицю
        count += 1
        while get_current_token() == 'comma':
            match('comma')
            parse_param()
            count += 1
    return count

def parse_params():
    if get_current_token() == 'id':
        parse_param()
        while get_current_token() == 'comma':
            match('comma')
            parse_param()

        
def parse_param():
    name = current_token_info[1]
    match('id')

    match('colon')
    
    type_name_raw = current_token_info[1] 
    parse_type()

    # Нормалізуємо тип
    param_type = type_name_raw.lower()
    if param_type == 'double':
        param_type = 'float'
    
    # Виклик з kind='var' (тепер insert_variable приймає 3 аргументи)
    res = insert_variable(name, param_type, 'var') 
    if res != True:
        error(res)

def parse_flow_stmt():
    """FlowStmt -> IfStmt | ForLoop | ReturnStmt"""
    token = get_current_token()
    print("-> FlowStmt")
    
    if token == 'keyword' and current_token_info[1] == 'if':
        parse_if_stmt()
    elif token == 'keyword' and current_token_info[1] == 'for':
        parse_for_loop()
    elif token == 'keyword' and current_token_info[1] == 'return':
        parse_return_stmt()
    else:
        error("Очікувалася керуюча інструкція (if, for, return)")

def parse_if_stmt():
    """IfStmt -> if Expression Block [else (IfStmt | Block)]"""
    print("-> IfStmt")
    match('keyword') # if

    

    m1 = create_label()
    postfixCodeGen(m1, 'label')
    parse_expression()
    postfixCodeGen('JF', 'jf')

    parse_block()
    
    # [else (IfStmt | Block)] - опціонально
    if get_current_token() == 'keyword' and current_token_info[1] == 'else':
        m2 = create_label()

        postfixCodeGen(m2, 'label')
        postfixCodeGen('JMP', 'jmp')

        postfixCodeGen(m1, 'colon')

        match('keyword') # else
        if get_current_token() == 'keyword' and current_token_info[1] == 'if':
            parse_if_stmt() # else if
        else:
            parse_block() # else Block

        postfixCodeGen(m2, 'colon')
    else:
        postfixCodeGen(m1, 'colon')

def parse_range():
    """Range -> Expression .. Expression"""
    print("-> Range")
    parse_expression()
    match('range_op') # ..
    parse_expression()

def parse_return_stmt():
    """ReturnStmt -> return Expression ;"""
    print("-> ReturnStmt")
    match('keyword') # return
    parse_expression()
    match('semicolon')

def parse_statement():
    token = get_current_token()
    lexeme = current_token_info[1]
    
    # Якщо ми бачимо '}', ми не повинні намагатися парсити це як Statement
    if token == 'block_op' and lexeme == '}':
        return 

    if token == 'keyword' and lexeme in ('var', 'let'):
        parse_decl()
        match('semicolon')
    elif token == 'block_op' and lexeme == '{':
        parse_block()
    else:
        # Для всіх інших випадків (id, read, print, if, for)
        parse_stmt()

def parse_expr_stmt():
    """
    ExprStmt -> id [ Assignment | FuncCall ] ;
              | read ( id ) ;
              | print ( Expression ) ;
    """
    token = get_current_token()
    lexeme = current_token_info[1]
    print("-> ExprStmt")

    if token == 'id':
        # Перевірка: це присвоєння (x = ...) чи виклик функції (func(x))
        if token_index < len(token_stream) and token_stream[token_index][2] == 'assign_op':
            parse_assignment() # Вже містить match('semicolon')
        else:
            parse_func_call()
            match('semicolon')

    elif token == 'keyword' and lexeme in ('read', 'print'):
        instr = lexeme
        match('keyword')
        match('par_op') # match '('
        
        if instr == 'print':
            # Для print: обчислюємо вираз і виводимо результат
            parse_expression()
            postfixCodeGen('OUT', 'out_op')
        
        else: # інструкція 'read'
            var_name = current_token_info[1]
            match('id')
            
            # 1. ГЕНЕРАЦІЯ: Кладемо адресу (l-val) змінної на стек
            postfixCodeGen(var_name, 'l-val')
            
            # 2. ГЕНЕРАЦІЯ: Викликаємо зчитування (повертає string)
            postfixCodeGen('READ', 'inp_op')
            
            # 3. КОНВЕРТАЦІЯ: Оскільки READ повертає string, а змінна може бути Int/Float
            var_attr = find_variable(var_name)
            if not isinstance(var_attr, str): # Перевіряємо, чи знайдено змінну
                var_type = var_attr[2] # Атрибути: (index, kind, var_type, value, context)
                
                if var_type == 'int':
                    postfixCodeGen('s2i', 'conv') # Конвертація String -> Int
                elif var_type == 'float':
                    postfixCodeGen('s2f', 'conv') # Конвертація String -> Float
            
            # 4. ГЕНЕРАЦІЯ: Присвоєння конвертованого значення
            postfixCodeGen('=', 'assign_op')
            
        match('par_op')  # match ')'
        match('semicolon') # match ';'
        
    else:
        error("Очікувався ідентифікатор, 'read' або 'print'")

def save_postfix_to_file(filename):
    """Розподіляє код по файлах відповідно до вимог PSM."""
    base_name = filename.rsplit('.', 1)[0]
    
    # 1. Збереження головного модуля (наприклад, test1.postfix)
    write_module_file(base_name + '.postfix', mainCode, 'univ')

    # 2. Збереження кожної функції (наприклад, test1$add.postfix)
    for func_name, code in functionsCode.items():
        file_path = f"{base_name}${func_name}.postfix"
        write_module_file(file_path, code, func_name)

def write_module_file(target_name, code_list, context_name):
    """Записує структуру .postfix файлу, збираючи змінні з усіх вкладених блоків."""
    labels_map = {}
    current_instr_ptr = 0
    
    # Розрахунок адрес міток локально для цього файлу
    for lexeme, token in code_list:
        if token == 'colon': 
            labels_map[str(lexeme)] = current_instr_ptr
        else: 
            current_instr_ptr += 1

    with open(target_name, 'w', encoding='utf-8') as f:
        f.write(".vars(\n")
        
        # Рекурсивна функція для збору змінних із поточного контексту та всіх вкладених блоків
        def collect_vars(cxt):
            if cxt in tableOfVar:
                for name, attr in tableOfVar[cxt].items():
                    # Перевіряємо, що це змінна (kind == 'var')
                    if name != 'declIn' and isinstance(attr, tuple) and attr[1] == 'var':
                        f.write(f"   {name} {attr[2].lower()}\n")
                
                # Шукаємо всі блоки (if_block, for_block), які були створені всередині цього контексту
                for potential_block in tableOfVar:
                    if tableOfVar[potential_block].get('declIn') == cxt and 'block' in potential_block:
                        collect_vars(potential_block)

        collect_vars(context_name)
        f.write(")\n\n")

        # Секція міток
        f.write(".labels(\n")
        for lbl, addr in labels_map.items():
            f.write(f"   {lbl} {addr}\n")
        f.write(")\n\n")

        # Секція функцій (глобальні)
        f.write(".funcs(\n")
        if 'univ' in tableOfVar:
            for name, attr in tableOfVar['univ'].items():
                if isinstance(attr, tuple) and attr[1] == 'func':
                    f.write(f"   {name} {attr[2].lower()} {attr[3]}\n")
        f.write(")\n\n")

        # Секція коду
        f.write(".code(\n")
        for lexeme, token in code_list:
            if token == 'colon': continue
            out_token = token
            out_lexeme = lexeme
            
            if token in ('add_op', 'mult_op'): out_token = 'math_op'
            elif token in ('rel_op', 'eq_op'): out_token = 'rel_op'
            elif token == 'log_or': (out_token, out_lexeme) = ('bool_op', 'OR')
            elif token == 'log_and': (out_token, out_lexeme) = ('bool_op', 'AND')
            elif token == 'jmp': out_token = 'jump'
            elif token == 'jf': out_token = 'jf'
            elif token == 'func_call': out_token = 'CALL'
            if token == 'string':
                out_token = 'string'
                clean_text = out_lexeme.strip('"')
                out_lexeme = f'"{clean_text}"'
            
            f.write(f"   {out_lexeme} {out_token}\n")
        f.write(")\n")

def parse_for_loop():
    print("-> ForLoop")
    match('keyword') # for
    var_name = current_token_info[1]
    match('id')
    match('keyword') # in
    
    # Реєструємо ітератор у поточному контексті, щоб він потрапив у .vars
    insert_variable(var_name, 'int', 'var')
    
    postfixCodeGen(var_name, 'l-val')
    parse_expression() 
    postfixCodeGen('=', 'assign_op') 
    
    match('range_op') # ..
    
    m1, m2 = create_label(), create_label()
    postfixCodeGen(m1, 'colon')
    postfixCodeGen(var_name, 'r-val') 
    parse_expression() 
    postfixCodeGen('<=', 'rel_op')
    postfixCodeGen(m2, 'label')
    postfixCodeGen('JF', 'jf')
    
    # Входимо в блок
    block_name = f"for_block_{token_index}"
    enter_context(block_name)

    match('block_op') # {
    while get_current_token() != 'block_op' or current_token_info[1] != '}':
        parse_statement()
    match('block_op') # }
    
    exit_context()
    
    # Інкремент і стрибок
    postfixCodeGen(var_name, 'l-val')
    postfixCodeGen(var_name, 'r-val')
    postfixCodeGen('1', 'int')
    postfixCodeGen('+', 'math_op')
    postfixCodeGen('=', 'assign_op')
    postfixCodeGen(m1, 'label')
    postfixCodeGen('JMP', 'jump')
    postfixCodeGen(m2, 'colon')
    
# =========================================================================
# 3. ОСНОВНА ФУНКЦІЯ ЗАПУСКУ
# =========================================================================

def run_parser(filename):
    global token_stream
    
    try:
        # 1. Запуск лексера та отримання токенів
        print(f"--- Запуск лексичного аналізу файлу {filename} ---")
        lex(filename)
        
        # 2. Перетворення tableOfSymb (словник) на список
        token_stream = [tableOfSymb[i] for i in sorted(tableOfSymb.keys())]

 
        
        # 3. Ініціалізація парсера
        next_token() # Читаємо перший токен
        
        # 4. Початок синтаксичного аналізу
        print("\n--- Запуск синтаксичного аналізу (КП2) ---")
        parse_program() 
        print_tableOfVar()

        # 5. Фінальна перевірка
        if get_current_token() == 'EOF':
            print("\n*** Синтаксичний аналіз завершено успішно. Програма коректна. ***")
            save_postfix_to_file(filename)
        else:
            error("Неочікувані токени після завершення програми.")
            
    except SystemExit:
        pass 
    except Exception as e:
        print(f"\nКритична помилка виконання: {e}")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(f"\nПомилка: Не вказано ім'я вхідного файлу.")
        print(f"Використання: python {sys.argv[0]} <ім'я_файлу>")
        sys.exit(1)
    
    run_parser(sys.argv[1])