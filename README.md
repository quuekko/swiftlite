```markdown
# 🚀 Swiftlite Translator & Virtual Machine

A complete translation pipeline and execution environment for **Swiftlite**, a custom strongly-typed programming language. Written entirely in Python, this project covers the full lifecycle of code execution from raw source text to virtual machine instructions.

## ⚙️ Architecture

The project is divided into three core stages:
1. **Lexical Analyzer (Lexer):** Tokenizes the source code based on a defined state-transition machine.
2. **Syntax & Semantic Analyzer (Parser):** Implements a recursive descent parser. It builds a symbol table, handles scope/context management, enforces strict type-checking, and translates the AST into Reverse Polish Notation (Postfix code).
3. **Virtual Postfix Machine (PSM):** A custom stack-based virtual machine that loads the generated `.postfix` modules and executes them, supporting function calls, memory management, and I/O operations.

## ✨ Features Supported in Swiftlite
* **Data Types:** `Int`, `Double` (Float), `Bool`, `String`.
* **Variables & Constants:** Declaration via `var` and `let`.
* **Control Flow:** `if / else if / else` conditional blocks and `for ... in a..b` loops.
* **Functions:** Full support for parameterized functions with specific return types and isolated variable scopes.
* **Operations:** Standard arithmetic (`+`, `-`, `*`, `/`, `%`), exponentiation (`^`), relational (`==`, `!=`, `<`, `>`, `<=`, `>=`), and logical operators (`&&`, `||`, `!`).
* **I/O:** Built-in `read()` and `print()` functions.

## 📂 Project Structure

```text
swiftlite-translator/
├── common/
│   └── lexer_module.py       # Lexical analysis and token definitions
├── parser/
│   └── parser_psm1.py        # Recursive descent parser & postfix generator
├── tests/
│   └── test1.swl             # Source code examples in Swiftlite
├── PSM.py                    # Stack-based Virtual Postfix Machine
├── run.py                    # Main orchestrator script
├── .gitignore
└── README.md

```

## 🚀 Getting Started

### Prerequisites

* Python 3.8+
* No external dependencies required (uses only standard Python libraries).

### Running a Program

To compile and execute a Swiftlite program, use the main orchestrator script and pass the path to your `.swl` source file:

```bash
python run.py tests/test1.swl

```

**What happens under the hood?**

1. `run.py` invokes the Lexer and Parser.
2. The Parser validates syntax and semantics, outputting `{module_name}.postfix` files (including separate files for function contexts).
3. The Virtual Machine loads the `.postfix` artifacts and executes the program.

## 📝 Example Swiftlite Code

```swift
// test1.swl
program

func calculateFactorial(n: Int) -> Int {
    var result: Int = 1;
    var i: Int = 1;
    for i in 1 .. n {
        result = result * i;
    }
    return result;
}

print("Enter a number:");
var inputName: String = "";
read(inputName); // PSM handles input and dynamic type casting

var num: Int = 5;
var fact: Int = calculateFactorial(n: num);

print("Factorial is:");
print(fact);

end

```

```

```