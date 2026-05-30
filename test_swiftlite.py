import sys
import os

# Додаємо шляхи, щоб Python знайшов твої модулі
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'parser'))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'common'))

from parser_psm1 import run_parser
from PSM import VirtualPostfixMachine

def main():
    if len(sys.argv) < 2:
        print("❌ Помилка: Не вказано файл для запуску.")
        print(f"💡 Використання: python {sys.argv[0]} <шлях_до_файлу.swl>")
        sys.exit(1)
    
    source_file = sys.argv[1]
    
    if not os.path.exists(source_file):
        print(f"❌ Помилка: Файл '{source_file}' не знайдено. Перевір правильність шляху.")
        sys.exit(1)

    print(f"🚀 Запуск транслятора для: {source_file}\n" + "="*50)

    # Витягуємо чисте ім'я файлу (наприклад, 'test1.swl'), бо лексер сам додає папку 'tests/'
    file_basename = os.path.basename(source_file)
    
    # Крок 1: Компіляція (Лексер + Парсер + Генерація постфіксного коду)
    run_parser(file_basename)

    # Отримуємо ім'я модуля (test1) та директорію (tests)
    module_name = os.path.splitext(file_basename)[0]
    work_dir = os.path.dirname(os.path.abspath(source_file)) or '.'

    # Перевіряємо, чи створився файл .postfix (щоб не запускати PSM у разі синтаксичної помилки)
    postfix_file = os.path.join(work_dir, f"{module_name}.postfix")
    if not os.path.exists(postfix_file):
        print("\n❌ Зупинка: Файл .postfix не згенеровано. Перевір наявність синтаксичних помилок у коді.")
        sys.exit(1)

    print("\n⚙️  Виконання коду (Virtual Postfix Machine) \n" + "="*50)
    
    # Крок 2: Виконання у віртуальній машині
    original_dir = os.getcwd()
    os.chdir(work_dir) # PSM очікує, що ми в папці зі згенерованими .postfix файлами
    
    try:
        vm = VirtualPostfixMachine(module_name, symbolic_labels=False)
        vm.load_module()
        vm.run(debug=False)
    except Exception as e:
        print(f"\n❌ Критична помилка віртуальної машини: {e}")
    finally:
        os.chdir(original_dir) # Повертаємось у початкову директорію

if __name__ == '__main__':
    main()