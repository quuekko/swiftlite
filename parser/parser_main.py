import sys
import os

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common')) 

from lexer_module import lex, tableOfSymb 

# =========================================================================
# ГЛОБАЛЬНІ ЗМІННІ ПАРСЕРА
# =========================================================================

token_stream = None 
token_index = 0     
current_token_info = None # Зберігає (numLine, lexeme, token, index/id)

# =========================================================================
# БАЗОВІ ФУНКЦІЇ АНАЛІЗУ
# =========================================================================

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
    """
    token = get_current_token()
    print("-> Decl")

    if token == 'keyword' and current_token_info[1] in ('var', 'let'):
        # ... (решта логіки залишається) ...
        match(token) # Споживаємо 'var' або 'let'
        match('id')
        
        # Опціональний Type [: Type]
        if get_current_token() == 'colon':
            match('colon')
            parse_type()
            
        match('assign_op') # =
        parse_expression()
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
    match('block_op') # {
    
    while get_current_token() != 'block_op' or current_token_info[1] != '}':
        parse_statement()
        
    match('block_op') # }


# -------------------------------------------------------------------------
# ФУНКЦІЇ ДЛЯ ВИРАЗІВ (ЗА ПРІОРИТЕТОМ) - Ланцюгові правила (E1-E6)
# -------------------------------------------------------------------------

def parse_expression():
    """Expression -> LogAndExpr ( || LogAndExpr )* (E1)"""
    print("-> Expression")
    parse_log_and_expr()
    while get_current_token() == 'log_or': # ||
        match('log_or')
        parse_log_and_expr()

def parse_log_and_expr():
    """LogAndExpr -> RelExpr ( && RelExpr )* (E2)"""
    print("-> LogAndExpr")
    parse_rel_expr()
    while get_current_token() == 'log_and': # &&
        match('log_and')
        parse_rel_expr()

def parse_rel_expr():
    """RelExpr -> AddExpr [ ( == | != | < | <= | > | >= ) AddExpr ] (E3)"""
    print("-> RelExpr")
    parse_add_expr()
    
    rel_ops = ('eq_op', 'rel_op')
    if get_current_token() in rel_ops:
        match(get_current_token()) # ==, !=, <, <=, > або >=
        parse_add_expr()

def parse_add_expr():
    """AddExpr -> MultExpr [ (+ | -) MultExpr ]* (E4)"""
    print("-> AddExpr")
    parse_mult_expr()
    while get_current_token() == 'add_op': # + або -
        match('add_op')
        parse_mult_expr()

def parse_mult_expr():
    """MultExpr -> PowerExpr [ (* | /) PowerExpr ]* (E5)"""
    print("-> MultExpr")
    parse_power_expr()
    while get_current_token() == 'mult_op': # * або /
        match('mult_op')
        parse_power_expr()

def parse_power_expr():
    """PowerExpr -> UnaryExpr [ ^ PowerExpr ]"""
    print("-> PowerExpr")
    parse_unary_expr() 
    if get_current_token() == 'pow_op': # ^
        match('pow_op')
        parse_power_expr()

def parse_unary_expr():
    """UnaryExpr -> [-] Primary"""
    print("-> UnaryExpr")
    
    # [ - ] - опціонально
    if get_current_token() == 'add_op' and current_token_info[1] == '-':
        match('add_op')
        
    parse_primary()

def parse_primary():
    """
    Primary -> ( id | Literal ) | FuncCall | ( Expression ) (E7)
    Literal -> int | float | string | bool_literal (E8)
    FuncCall -> id ( [Args] )
    """
    token = get_current_token()
    print("-> Primary")
    
    if token == 'id':
        # Перевіряємо, чи це виклик функції
        if token_index < len(token_stream) and token_stream[token_index][2] == 'par_op' and token_stream[token_index][1] == '(':
            parse_func_call()
        else:
            match('id')
            
    elif token in ('int', 'float', 'string', 'bool_literal'):
        match(token) # Literal
        
    elif token == 'par_op' and current_token_info[1] == '(':
        match('par_op') # (
        parse_expression()
        match('par_op') # )
        
    else:
        error("Очікувався первинний вираз (id, константа або виклик функції)")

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
    """Assignment -> id = Expression ;"""
    print("-> Assignment")
    
    match('id')           # ліва частина
    match('assign_op')    # =
    parse_expression()    # права частина
    match('semicolon')    # ;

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
    """FuncDef -> func id ( [Params] ) [-> Type] Block"""
    print("-> FuncDef")
    match('keyword') # func
    match('id')
    match('par_op') # (
    
    # [Params] - опціонально
    if get_current_token() != 'par_op' or current_token_info[1] != ')':
        parse_params()
        
    match('par_op') # )
    
    # [-> Type] - опціонально
    if get_current_token() == 'arrow_op':
        match('arrow_op') # ->
        parse_type()
        
    parse_block()

def parse_params():
    """Params -> Param (, Param)*"""
    print("-> Params")
    parse_param()
    while get_current_token() == 'comma':
        match('comma')
        parse_param()
        
def parse_param():
    """Param -> id : Type"""
    print("-> Param")
    match('id')
    match('colon')
    parse_type()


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
    match('id')
    match('keyword') # in
    parse_range()
    parse_block()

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
    """ExprStmt -> FuncCall ; | (read | print) ( id | Literal ) ;"""
    token = get_current_token()
    print("-> ExprStmt")

    if token == 'id':
        # Якщо це 'id (', це FuncCall
        if token_index < len(token_stream) and token_stream[token_index][2] == 'par_op' and token_stream[token_index][1] == '(':
            parse_func_call()
        else:
            error("Неочікуваний ідентифікатор в ExprStmt. Можливо, пропущено присвоєння.")
    elif token == 'keyword' and current_token_info[1] in ('read', 'print'):
        match('keyword') # read або print
        match('par_op')  # (
        token_inner = get_current_token()
        if token_inner in ('id', 'int', 'float', 'string', 'bool_literal'):
            match(token_inner)
        else:
            error("Очікувався id або літерал у read/print")
        match('par_op')  # )
    else:
        error("Неочікуваний токен для ExprStmt")

    match('semicolon')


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