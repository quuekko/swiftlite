import os
import sys


tokenTable = {
    'let':'keyword', 'var':'keyword', 'func':'keyword', 'if':'keyword', 'else':'keyword', 
    'for':'keyword', 'in':'keyword', 'return':'keyword', 'read':'keyword', 'print':'keyword',
    'Int':'type', 'Double':'type', 'Bool':'type', 'String':'type', 
    'true':'bool_literal', 'false':'bool_literal', 
    '=':'assign_op', '==':'eq_op', '!=':'eq_op', 
    '<':'rel_op', '<=':'rel_op', '>':'rel_op', '>=':'rel_op', 
    '+':'add_op', '-':'add_op', '*':'mult_op', '/':'mult_op', '^':'pow_op',
    '&&':'log_and', '||':'log_or', '!':'log_not', 
    '->':'arrow_op', 
    '(':'par_op', ')':'par_op', '{':'block_op', '}':'block_op', '[':'sq_bracket', ']':'sq_bracket', 
    ',':'comma', ':':'colon', ';':'semicolon',
    '..':'range_op', 
    '.':'dot', '\t':'ws', ' ':'ws', '\n':'nl'
}

tokStateTable = {2:'id', 6:'float', 9:'int', 35: 'string', 106: 'dot'} # Додано 106

stf = {
    # 1. ID / CONSTANTS (Digits & Dots)
    (0, 'Letter'): 1, (1, 'Letter'): 1, (1, 'Digit'): 1, (1, '_'): 1, (1, 'other'): 2, 
    (0, 'Digit'): 4, (4, 'Digit'): 4, (4, 'dot'): 5, (4, 'other'): 9, 
    (5, 'Digit'): 5, 
    (5, 'dot'): 9,    
    (5, 'other'): 6, 
    
    # 2. Двосимвольні оператори
    (0, '='): 11, (11, '='): 14, (11, 'other'): 14, 
    (0, '<'): 15, (15, '='): 14, (15, 'other'): 14, 
    (0, '>'): 16, (16, '='): 14, (16, 'other'): 14, 
    (0, '!'): 17, (17, '='): 14, (17, 'other'): 14, 
    (0, '&'): 18, (18, '&'): 14, (18, 'other'): 103, 
    (0, '|'): 19, (19, '|'): 14, (19, 'other'): 104, 
    (0, '-'): 37, (37, '>'): 14, (37, 'other'): 14, 
    
    # 3. RANGE OP / DOT
    (0, 'dot'): 20, 
    (20, 'dot'): 14,  
    (20, 'other'): 106, 

    # 4. КОМЕНТАРІ (//, /* */)
    (0, '/'): 21, (21, 'other'): 14, (21, '/'): 22, (22, 'nl'): 30, (22, 'other'): 22, 
    (21, '*'): 23, (23, '*'): 24, (24, '/'): 30, 
    (23, 'other'): 23, (24, 'other'): 23, 
    
    # 5. РЯДКОВІ ЛІТЕРАЛИ ("...")
    (0, '"'): 33, (33, '"'): 35, (33, '\n'): 105, (33, 'other'): 33,
    
    # 6. ОДНОСИМВОЛЬНІ ОПЕРАТОРИ / WS / NL / ERROR
    (0, '+'): 14, (0, '*'): 14, (0, '^'): 14, 
    (0, '('): 14, (0, ')'): 14, (0, '{'): 14, (0, '}'): 14, 
    (0, '['): 14, (0, ']'): 14, (0, ','): 14, (0, ':'): 14, (0, ';'): 14,
    (0, 'ws'): 0, (0, 'nl'): 36, (0, 'other'): 101 
}

initState = 0   
F={2, 6, 9, 14, 30, 35, 36, 101, 103, 104, 105, 106}
Fstar={2, 6, 9, 106} 
Ferror={101, 103, 104, 105} 


tableOfId={}   
tableOfConst={} 
tableOfSymb={}  
state=initState 
sourceCode=''
lenCode=0
numLine=1                      
numChar=-1                      
char=''                         
lexeme='' 

def classOfChar(char):
    if char in '.': res = "dot"
    elif char in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_': res = "Letter"
    elif char in "0123456789": res = "Digit"
    elif char in " \t": res = "ws"
    elif char in "\n": res = "nl"
    elif char in "+-*/^=<>!&|(){}[],:;.\"\'": res = char
    else: res = 'other' 
    return res

def getToken(state,lexeme):
    try: return tokenTable[lexeme]
    except KeyError:
        try: return tokStateTable[state]
        except KeyError: return 'UNKNOWN'

def indexIdConst(state,lexeme):
    if state==2: 
        indx_val=tableOfId.get(lexeme)
        if indx_val is None:
            indx=len(tableOfId)+1
            tableOfId[lexeme]=indx
            return indx 
        else: return indx_val 
            
    if state in (6,9,35): 
        indx_pair=tableOfConst.get(lexeme)
        if indx_pair is None:
            indx_val=len(tableOfConst)+1
            tableOfConst[lexeme]=(tokStateTable[state],indx_val)
            return indx_val 
        else: return indx_pair[1]
    return 0
    
def nextChar():
    global numChar
    numChar+=1
    if numChar > lenCode: return '\0' 
    return sourceCode[numChar]

def putCharBack(numChar): return numChar-1
def is_final(state): return state in F

def nextState(state,classCh):
    try: return stf[(state,classCh)]
    except KeyError:
        try:
            if state in Fstar: return state 
            elif state in (11, 15, 16, 17, 18, 19, 20, 21, 37): return stf[(state, 'other')]
            elif state in (22, 23, 24, 33): return stf[(state,'other')]
            else: return stf[(state,'other')]
        except KeyError: return 101


def fail():
    global state,numLine,char
    if state == 101: print('Lexer: у рядку ',numLine,' неочікуваний символ '+char); sys.exit(101)
    if state == 103: print('Lexer: у рядку ',numLine,' очікувався символ &, а не '+char); sys.exit(103)
    if state == 104: print('Lexer: у рядку ',numLine,' очікувався символ |, а не '+char); sys.exit(104)
    if state == 105: print('Lexer: у рядку ',numLine,' незакритий рядковий літерал'); sys.exit(105)

def processing():
    global state, lexeme, char, numLine, numChar, tableOfSymb
    
    if state == 36: numLine += 1; state = initState; lexeme = ''; return
    if state == 30: state = initState; lexeme = ''; return

    # Fstar обробляє ID, INT, FLOAT, DOT 
    if state in Fstar:
        token = getToken(state, lexeme) 
        index = indexIdConst(state, lexeme) 
        
        if token not in ('keyword', 'type', 'bool_literal'):
            print('{0:<3d} {1:<10s} {2:<10s} {3:<5d} '.format(numLine, lexeme, token, int(index)))
        else:
            print('{0:<3d} {1:<10s} {2:<10s} '.format(numLine, lexeme, token)) 
            
        tableOfSymb[len(tableOfSymb)+1] = (numLine, lexeme, token, index if token not in ('keyword', 'type', 'bool_literal') else '')
        lexeme = ''; numChar = putCharBack(numChar); state = initState; return

    # Складні та прості оператори 
    if state == 14 or state == 37: 
        lexeme += char 
        token = getToken(state, lexeme)
        
        if token == 'UNKNOWN':
            lexeme = lexeme[:-1] 
            token = getToken(state, lexeme)
            numChar = putCharBack(numChar) 
        
        print('{0:<3d} {1:<10s} {2:<10s} '.format(numLine, lexeme, token))
        tableOfSymb[len(tableOfSymb)+1] = (numLine, lexeme, token, '')
        lexeme = ''; state = initState; return
    
    # Рядковий літерал 
    if state == 35: 
        token = getToken(state, lexeme) 
        index = indexIdConst(state, lexeme)
        print('{0:<3d} {1:<10s} {2:<10s} {3:<5d} '.format(numLine, lexeme, token, int(index)))
        tableOfSymb[len(tableOfSymb)+1] = (numLine, lexeme, token, index)
        lexeme = ''; state = initState; return

    if state in Ferror: fail()

def lex(filename):
    global state, numLine, char, lexeme, numChar, sourceCode, lenCode
    
    # 1. Читання файлу 
    current_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(current_dir, '..', 'tests', filename) 
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            sourceCode = f.read()
    except FileNotFoundError:
        print(f"Помилка: Файл '{file_path}' не знайдено. Переконайтеся, що він у папці tests/.")
        sys.exit(1)
        
    lenCode = len(sourceCode) - 1
    
    # 2. Основний цикл лексичного аналізу
    try:
        while numChar < lenCode: 
            char = nextChar()                 
            classCh = classOfChar(char)       
            state = nextState(state, classCh)  
            if (is_final(state)): processing()                  
            elif state == initState: lexeme = ''       
            else: lexeme += char    
        
        # Обробка останньої лексеми 
        if state in Fstar or state == 14 or state == 37: 
            processing()
        
        # ВИПРАВЛЕННЯ 3: Обробка незакритого рядка на EOF 
        if state == 33: 
            state = 105
            fail()
            
        print('\nLexer: Лексичний аналіз завершено успішно')
        
    except SystemExit:
        pass 

    # 3. Вивід таблиць
    print('-'*30)
    print('tableOfSymb:{0}'.format(tableOfSymb))
    print('tableOfId:{0}'.format(tableOfId))
    print('tableOfConst:{0}'.format(tableOfConst))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(f"\nПомилка: Не вказано ім'я вхідного файлу.")
        print(f"Використання: python {sys.argv[0]} <ім'я_файлу>")
        sys.exit(1)
    
    filename = sys.argv[1]
    print(f"Запуск лексичного аналізатора для файлу: {filename}")
    lex(filename)