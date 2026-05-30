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

def postfixCodeGen(lexeme, token):
    """Додає інструкцію до результуючого списку."""
    postfixCode.append((lexeme, token))


def print_tableOfVar():
    """Виводить вміст таблиці змінних (tableOfVar)"""
    global tableOfVar
    
    print("\n*** ТАБЛИЦЯ ІДЕНТИФІКАТОРІВ (tableOfVar) ***")
    
    for context, entries in tableOfVar.items():
        print(f"\nКонтекст: **{context}** (Оголошено в: {entries.get('declIn', '-')})")
        
        # Виводимо змінні, пропускаючи мета-інформацію 'declIn'
        for name, attr in entries.items():
            if name == 'declIn':
                continue
            
            # Атрибути зберігаються як: (index, kind, var_type, value, decl_context)
            if len(attr) == 5:
                index, kind, var_type, value, _ = attr
                print(f"  {name:<15} [id:{index}, вид:{kind}, тип:{var_type}, значення:{value}]")
            else:
                 # Це може бути функція, яка має лише 'declIn'
                 print(f"  {name:<15} [Неповні атрибути: {attr}]")

    print("-" * 40)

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
    """Program -> [program] { Statement } [end]"""
    print("-> Program")

    # Пропустимо початковий 'program', якщо є
    if get_current_token() == 'id' and current_token_info[1] == 'program':
        next_token()

    while get_current_token() != 'EOF':
        # Пропускаємо 'end' як маркер кінця програми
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


def parse_statement():
    """
    Statement -> Decl ; | Assignment | Stmt | Block
    Assignment -> id = Expression ;
    Decl -> VarDecl | LetDecl
    """
    token = get_current_token()
    print("-> Statement")
    
    if token == 'keyword' and current_token_info[1] in ('var', 'let'): # <--- ТІЛЬКИ var/let
        parse_decl()
        match('semicolon')
        
    elif token in ('keyword', 'func', 'if', 'for', 'return', 'id', 'read', 'print'): # <--- ВКЛЮЧАЄ func
        parse_stmt()
        
    elif token == 'block_op' and current_token_info[1] == '{':
        parse_block()
        
    else:
        # Це кінець програми, або помилка
        if token == 'EOF':
            return
        error("Неочікуваний оператор або конструкція")


def parse_decl():
    """
    Decl -> VarDecl | LetDecl
    VarDecl / LetDecl -> (var | let) id [: Type] = Expression ;
    """
    token = get_current_token()
    print("-> Decl")
    
    if token == 'keyword' and current_token_info[1] in ('var', 'let'):
        decl_keyword = current_token_info[1]
        match('keyword')  # Споживаємо 'var' або 'let'

        # --- Зчитуємо ім'я змінної ---
        var_name = current_token_info[1]
        match('id')

        # --- Опційно зчитуємо тип ---
        var_type = None
        if get_current_token() == 'colon':
            match('colon')
            
            # ВИПРАВЛЕННЯ: Зберігаємо лексему типу перед її споживанням
            type_name_raw = current_token_info[1] 
            parse_type()                  # парсинг типу
            
            # ВИПРАВЛЕННЯ: Нормалізуємо тип та узгоджуємо Double -> float
            var_type = type_name_raw.lower()
            if var_type == 'double':
                var_type = 'float' 

        # --- Знак присвоєння і вираз ---
        match('assign_op')  # =
        expr_type = parse_expression()     # тип виразу

        # --- Визначаємо кінцевий тип змінної ---
        if var_type is None:
            var_type = expr_type           # тип беремо із виразу
        else:
            # Перевірка сумісності типів
            if var_type != expr_type:
                error(f"Несумісні типи: {var_type} = {expr_type}")

        # --- Вставка змінної у таблицю ---
        res = insert_variable(var_name, var_type)
        if res != True:
            error(res)  # семантична помилка: повторне оголошення

        # ВИДАЛЕНО: match('semicolon') тут, оскільки він має бути тільки в parse_statement()
        
    else:
        error("Оголошення має починатися з 'var' або 'let'")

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
    """Expression -> LogAndExpr ( || LogAndExpr )*"""
    print("-> Expression")
    left_type = parse_log_and_expr()
    
    while get_current_token() == 'log_or':  # ||
        match('log_or')
        right_type = parse_log_and_expr()
        if left_type != 'Bool' or right_type != 'Bool':
            error(f"Помилка типу: логічний '||' очікує Bool, отримано {left_type} || {right_type}")
        left_type = 'Bool'
    
    return left_type

def parse_log_and_expr():
    """LogAndExpr -> RelExpr ( && RelExpr )*"""
    print("-> LogAndExpr")
    left_type = parse_rel_expr()
    
    while get_current_token() == 'log_and':  # &&
        match('log_and')
        right_type = parse_rel_expr()
        if left_type != 'Bool' or right_type != 'Bool':
            error(f"Помилка типу: логічний '&&' очікує Bool, отримано {left_type} && {right_type}")
        left_type = 'Bool'
    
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
    # Змінено: left = parse_primary()
    left = parse_mult_expr() # <--- ВИПРАВЛЕННЯ

    while get_current_token() == 'add_op':
        op = current_token_info[1]
        match('add_op')

        # Змінено: right = parse_primary()
        right = parse_mult_expr() # <--- ВИПРАВЛЕННЯ

        if left != right:
            error(f"Помилка типу у додаванні: {left} {op} {right}")

        left = left

    return left

# parser.py
def parse_mult_expr():
    # Змінено: left_type = parse_primary()
    left_type = parse_power_expr() # <--- ВИПРАВЛЕННЯ

    while get_current_token() == 'mult_op':
        op = current_token_info[1]
        match('mult_op')

        # Змінено: right_type = parse_primary()
        right_type = parse_power_expr() # <--- ВИПРАВЛЕННЯ

        if left_type != right_type:
            error(f"Помилка типу у множенні: {left_type} {op} {right_type}")

        left_type = left_type

    return left_type

def parse_power_expr():
    """PowerExpr -> UnaryExpr [ ^ PowerExpr ]"""
    print("-> PowerExpr")
    left_type = parse_unary_expr()
    
    if get_current_token() == 'pow_op':
        match('pow_op')
        right_type = parse_power_expr()
        if left_type != 'int' or right_type != 'int':
            error(f"Помилка типу: оператор '^' очікує int, отримано {left_type} ^ {right_type}")
        left_type = 'int'
    
    return left_type


def parse_unary_expr():
    """UnaryExpr -> [-] Primary"""
    print("-> UnaryExpr")
    
    if get_current_token() == 'add_op' and current_token_info[1] == '-':
        match('add_op')
    
    return parse_primary()


def parse_primary():
    token = get_current_token()

    if token == 'int':
        match('int')
        return 'int'

    elif token == 'float':
        match('float')
        return 'float'

    elif token == 'bool_literal':
        match('bool_literal')
        return 'bool'

    elif token == 'string':
        match('string')
        return 'string'

    elif token == 'id':
        name = current_token_info[1]
        match('id')

        # 1. Пошук змінної/функції
        res = find_variable(name)
        if isinstance(res, str):
            error(res)

        (_, kind, var_type, _, _) = res

        # 2. Перевірка на виклик функції (наступний токен має бути '(')
        if get_current_token() == 'par_op' and current_token_info[1] == '(':
            
            # Семантична перевірка: чи є ідентифікатор функцією?
            if kind != 'func':
                 error(f"Семантична помилка: '{name}' є {kind}, але викликається як функція.")
            
            # --- Парсинг виклику функції ---
            match('par_op') # (
            
            # [Args] - опціонально
            if get_current_token() != 'par_op' or current_token_info[1] != ')':
                # Примітка: parse_args() парсить синтаксис іменованих аргументів
                parse_args()
                
            match('par_op') # )
            # --- Кінець парсингу виклику функції ---

            # Повертаємо тип результату функції (для 'add' це 'int')
            return var_type
        
        # 3. Якщо це не виклик функції, це посилання на змінну
        else:
            return var_type

    elif token == 'par_op':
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
    match('id')

    match('assign_op')

    expr_type = parse_expression()

    var_attr = find_variable(var_name)
    if isinstance(var_attr, str):
        error(var_attr)

    (_, kind, var_type, _, _) = var_attr

    if kind == 'const':
        error(f"Неможливо змінити константу '{var_name}'")

    if var_type != expr_type:
        error(f"Несумісні типи: {var_type} = {expr_type}")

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
    
    # ТИМЧАСОВА ВСТАВКА: insert_variable(func_name, 'func', 'func')

    tableOfVar[func_name] = {'declIn': current_context}
    prev_context = current_context
    current_context = func_name

    match('par_op')
    parse_params()
    match('par_op')

    match('arrow_op')
    
    # Зчитуємо та нормалізуємо тип повернення
    return_type_raw = current_token_info[1] 
    parse_type()
    
    return_type = return_type_raw.lower()
    if return_type == 'double':
        return_type = 'float'
        
    # --- ВИПРАВЛЕННЯ: Вставляємо функцію в батьківський контекст З ТИПОМ ПОВЕРНЕННЯ ---
    # Повертаємося до батьківського контексту для вставки
    current_context = prev_context
    
    # Атрибути функції будуть (index, 'func', return_type, 'defined', child_context)
    # Потрібно модифікувати insert_variable, щоб вона приймала контекст
    
    # Простіше рішення: Вставляємо функцію двічі (якщо це дозволено)
    # Або ж, якщо ви хочете зберегти лише одну вставку, потрібно переписати логіку:
    
    # Скидаємо контекст для вставки
    # (Це припускає, що insert_variable шукає ім'я в tableOfVar[current_context])
    if func_name in tableOfVar[current_context]:
        error(f"Повторне оголошення функції {func_name}")
        
    # ПЕРЕПИСАННЯ ВСТАВКИ: Використовуємо інший формат для функції:
    index = len(tableOfVar[current_context])
    tableOfVar[current_context][func_name] = (index, 'func', return_type, 'defined', func_name) 
    
    # Повертаємося до контексту функції для парсингу тіла
    current_context = func_name 
    
    # Кінець тіла
    match('block_op')  # {
    while get_current_token() != 'block_op':
        parse_statement()
    match('block_op')  # }

    # Виходимо з контексту функції
    exit_context()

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
    
    # Зберігаємо тип перед викликом parse_type() (як у parse_decl)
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
    parse_expression()
    parse_block()
    
    # [else (IfStmt | Block)] - опціонально
    if get_current_token() == 'keyword' and current_token_info[1] == 'else':
        match('keyword') # else
        if get_current_token() == 'keyword' and current_token_info[1] == 'if':
            parse_if_stmt() # else if
        else:
            parse_block() # else Block

def parse_for_loop():
    """ForLoop -> for id in Range Block"""
    print("-> ForLoop")
    match('keyword') # for
    
    # 1. Зберігаємо ім'я змінної
    var_name = current_token_info[1]
    match('id')
    
    match('keyword') # in
    parse_range()

    # 2. Входимо у контекст БЛОКУ
    block_name = f"for_block_{token_index}" # Нове ім'я для блоку
    enter_context(block_name) 
    
    # 3. Оголошуємо змінну циклу 'i' в новому контексті
    # Змінна циклу завжди Int у Range
    res = insert_variable(var_name, 'int', 'var') 
    if res != True:
        error(res) 

    # 4. Парсимо тіло блоку вручну
    match('block_op')  # {
    while get_current_token() != 'block_op' or current_token_info[1] != '}':
        parse_statement()
    match('block_op')  # }
    
    # 5. Виходимо з контексту
    exit_context()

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

def parse_expr_stmt():
    """ExprStmt -> Assignment ; | FuncCall ; | (read | print) ( Expression ) ;"""
    print("-> ExprStmt")

    # 1. Обробка інструкцій, що починаються з ID: Присвоєння (Assignment) або Виклик функції (FuncCall)
    if get_current_token() == 'id':
        # Перевіряємо, чи наступний токен є оператором присвоєння ('='), 
        # що вказує на Assignment
        if token_index < len(token_stream):
            next_tok = token_stream[token_index]

            if next_tok[2] == 'assign_op':
                # Це Assignment: id = Expression ;
                parse_assignment() # parse_assignment() містить match('semicolon')
            elif next_tok[2] == 'par_op' and next_tok[1] == '(':
                # Це FuncCall: id (Args) ;
                parse_func_call()
                match('semicolon')
            else:
                error("Неочікуваний ідентифікатор у ExprStmt: очікувався '=' або '('")
        else:
            error("Неочікуваний ідентифікатор у ExprStmt: очікувався '=' або '('")

    # 2. Обробка інструкцій read/print
    elif get_current_token() == 'keyword' and current_token_info[1] in ('read', 'print'):
        match('keyword') # Споживаємо 'read' або 'print'
        match('par_op')  # Споживаємо '('
        
        # --- ВИПРАВЛЕННЯ: Дозволяємо будь-який Expression (вираз), а не лише 'id' ---
        parse_expression() 
        
        match('par_op')  # Споживаємо ')'
        match('semicolon') # Споживаємо ';'

    else:
        error("Некоректний ExprStmt: очікувався 'id', 'read' або 'print'")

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
        else:
            error("Неочікувані токени після завершення програми.")
            
    except SystemExit:
        # Лексер або парсер викликали sys.exit(1)
        pass 
    except Exception as e:
        print(f"\nКритична помилка виконання: {e}")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(f"\nПомилка: Не вказано ім'я вхідного файлу.")
        print(f"Використання: python {sys.argv[0]} <ім'я_файлу>")
        sys.exit(1)
    
    run_parser(sys.argv[1])