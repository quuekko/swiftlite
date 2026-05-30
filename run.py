import sys
import os

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'parser'))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'common'))

from parser_psm1 import run_parser
from PSM import VirtualPostfixMachine

def main():
    if len(sys.argv) < 2:
        print("❌ Помилка: Не вказано файл для запуску.")
        print(f"💡 Використання: python {sys.argv[0]} <шлях_до_файлу.swl>")
        sys.exit(1)
    
    source_file = os.path.abspath(sys.argv[1]) # Беремо абсолютний шлях
    
    if not os.path.exists(source_file):
        print(f"❌ Помилка: Файл '{source_file}' не знайдено.")
        sys.exit(1)

    print(f"🚀 Запуск транслятора для: {source_file}\n" + "="*50)

    # Визначаємо робочу директорію (папка, де лежить test1.swl) та ім'я файлу
    work_dir = os.path.dirname(source_file)
    file_basename = os.path.basename(source_file)
    module_name = os.path.splitext(file_basename)[0]

    # Зберігаємо поточну директорію і переходимо в папку з тестами
    original_dir = os.getcwd()
    os.chdir(work_dir) 
    
    try:
        # Крок 1: Компіляція
        # Оскільки ми змінили директорію на 'tests', передаємо просто 'test1.swl'
        # Лексер все одно додасть 'tests/', тому він шукатиме 'tests/test1.swl'
        # Щоб це обійти, краще передати повний шлях
        run_parser(file_basename)

        # Перевіряємо, чи створився файл .postfix 
        postfix_file = f"{module_name}.postfix"
        if not os.path.exists(postfix_file):
            print("\n❌ Зупинка: Файл .postfix не згенеровано. Перевір наявність синтаксичних помилок у коді.")
            sys.exit(1)

        print("\n⚙️  Виконання коду (Virtual Postfix Machine) \n" + "="*50)
        
        # Крок 2: Виконання у віртуальній машині
        vm = VirtualPostfixMachine(module_name, symbolic_labels=False)
        vm.load_module()
        vm.run(debug=False)
        
    except Exception as e:
        print(f"\n❌ Критична помилка: {e}")
    finally:
        os.chdir(original_dir) # Завжди повертаємось назад

if __name__ == '__main__':
    main()