"""Lessons for each topic. Each exercise is (question, expected printed output)."""
def L(explain, urdu, example, steps, easy, hard, quiz, options, answer, buggy, bad_line, why):
    return dict(explain=explain, urdu=urdu, example=example, steps=steps, easy=easy, hard=hard,
                quiz=quiz, options=options, answer=answer, buggy=buggy, bad_line=bad_line, why=why)

LESSONS = {
"Variables and data types": L(
 "A variable is a name for a value. The value has a type: int, float, str or bool.",
 "Variable aik naam hai jo value ko yaad rakhta hai.",
 'age = 20\nname = "Ali"\nprint(name, age)', "Line 1 stores a number. Line 2 stores text. Line 3 prints both.",
 ("Store 5 in x and print x.", "5"), ("Set a=7, b=2. Print a // b and a % b on one line.", "3 1"),
 "What is type(3.0)?", ["int", "float", "str"], "float",
 'price = "100"\ntax = 20\nprint(price + tax)', 3, "Text and a number cannot be added (TypeError)."),
"Conditional statements": L(
 "if, elif and else run code only when a condition is true.",
 "Agar shart sach ho to code chalta hai, warna else.",
 'marks = 65\nif marks >= 50:\n    print("Pass")\nelse:\n    print("Fail")', "Line 1 sets marks. Line 2 checks them. Line 3 runs if true, else line 5.",
 ('Set n=4. Print "Even" if n is even.', "Even"), ('Set n=0. Print "Positive", "Negative" or "Zero".', "Zero"),
 "Which operator checks equality?", ["=", "==", "!="], "==",
 'x = 10\nif x > 5:\nprint("Big")', 3, "The line inside if must be indented."),
"Loops": L(
 "A loop repeats code. for goes over items; while repeats while a condition is true.",
 "Loop aik kaam ko baar baar karta hai.",
 'for i in range(3):\n    print(i)', "range(3) gives 0, 1, 2. The body runs once for each.",
 ("Print numbers 1 to 3, one per line.", "1\n2\n3"), ("Use a loop to print the sum of 1 to 10.", "55"),
 "How many times does range(2, 6) loop?", ["4", "5", "6"], "4",
 'total = 0\nfor i in range(1, 5):\n    total = i\nprint(total)  # should be 10', 3, "It replaces total; use total += i."),
"Lists and indexing": L(
 "A list holds many items. Indexing starts at 0; -1 is the last item.",
 "List mein bohat si values hoti hain. Pehla index 0 hai.",
 'nums = [10, 20, 30]\nprint(nums[0])\nprint(nums[-1])', "Line 1 makes a list. Line 2 prints the first item. Line 3 prints the last.",
 ("Make [4,5,6] and print the second item.", "5"), ("Print [1,2,3,4] reversed using slicing.", "[4, 3, 2, 1]"),
 "Index of the first item?", ["1", "0", "-1"], "0",
 'items = [1, 2, 3]\nlast = len(items)\nprint(items[last])', 3, "The last index is len - 1 (IndexError)."),
"Functions": L(
 "A function is reusable code. It takes inputs and can return a result.",
 "Function aik dobara istemal hone wala code hai.",
 'def add(a, b):\n    return a + b\nprint(add(2, 3))', "Line 1 defines add. Line 2 returns the sum. Line 3 calls it.",
 ("Write double(n) and print double(4).", "8"), ("Write big(nums) returning the largest; print big([3,9,2]).", "9"),
 "Which keyword sends a value back?", ["print", "return", "def"], "return",
 'def square(n):\n    n * n\nprint(square(3))', 2, "return is missing, so it prints None."),
}
LESSONS["Strings"] = L(
    "A string is text inside quotes. You can index it, but you cannot change one character.",
    "String text hota hai. Is ka aik harf seedha badla nahi ja sakta.",
    'word = "code"\nprint(word[0])\nprint(word.upper())',
    "Line 1 stores text. Line 2 prints the first letter. Line 3 prints it in capitals.",
    ('Print "hello" in capital letters.', "HELLO"),
    ('Print "python" reversed using slicing.', "nohtyp"),
    "What does len('abc') give?", ["2", "3", "4"], "3",
    'name = "ali"\nname[0] = "A"\nprint(name)', 2,
    "Strings cannot be changed in place (TypeError).")

LESSONS["Dictionaries"] = L(
    "A dictionary stores pairs of keys and values. You find a value using its key.",
    "Dictionary mein har value ki aik key hoti hai.",
    'ages = {"Ali": 20}\nages["Sara"] = 21\nprint(ages["Sara"])',
    "Line 1 makes a dictionary. Line 2 adds a pair. Line 3 prints Sara's value.",
    ('Make {"a": 1} and print the value of "a".', "1"),
    ('For {"a": 3, "b": 5, "c": 2}, print the sum of the values.', "10"),
    "Which brackets make a dictionary?", ["[]", "()", "{}"], "{}",
    'marks = {"Ali": 80}\nprint(marks["Sara"])', 2,
    "The key Sara does not exist (KeyError).")
LESSONS["Match, scope and lambda"] = L(
    "match picks a case. A variable made inside a function is local. lambda is a tiny function. *args and **kwargs take many arguments.",
    "Function ke andar bana variable sirf andar chalta hai.",
    'def show(*args, **kwargs):\n    print(args, kwargs)\nshow(1, 2, name="Ali")\nmatch 2:\n    case 2:\n        print("two")',
    "args is a tuple, kwargs is a dictionary, and case 2 matches.",
    ("Make a lambda called square and print square(6).", "36"),
    ("Write total(*args) and print total(1, 2, 3, 4).", "10"),
    "What type is *args inside a function?", ["list", "tuple", "dict"], "tuple",
    'count = 0\ndef add():\n    count += 1\nadd()', 3, "count is treated as local (UnboundLocalError).")

LESSONS["Tuples and sets"] = L(
    "A tuple cannot be changed. A set keeps only unique items.",
    "Tuple badalta nahi, set mein duplicate nahi hota.",
    't = (1, 2)\ns = {1, 1, 2}\nprint(t[0], s)', "Line 1 is a tuple, line 2 a set; the repeated 1 is removed.",
    ("Print how many unique items are in [1,1,2,3,3].", "3"),
    ("Print the sorted common items of {1,2,3} and {2,3,4}.", "[2, 3]"),
    "Which one can be changed?", ["tuple", "set", "str"], "set",
    't = (1, 2, 3)\nt[0] = 9\nprint(t)', 2, "Tuples cannot be changed (TypeError).")

LESSONS["Comprehensions"] = L(
    "A comprehension builds a list, set or dictionary in one line.",
    "Aik line mein nayi list banana.",
    'print([n * 2 for n in range(3)])', "It doubles 0, 1 and 2.",
    ("Print the squares of 1 to 4 as a list.", "[1, 4, 9, 16]"),
    ("Print the even numbers from 1 to 10 as a list.", "[2, 4, 6, 8, 10]"),
    "What does {x for x in 'aa'} create?", ["list", "set", "dict"], "set",
    'nums = [1, 2, 3]\ndouble = [n * 2 for nums in n]\nprint(double)', 2, "It should be: for n in nums.")

LESSONS["OOP"] = L(
    "A class is a blueprint and an object is made from it. A child class can inherit and override methods.",
    "Class aik naqsha hai, object us se banta hai.",
    'class Dog:\n    def __init__(self, name):\n        self.name = name\nprint(Dog("Tom").name)',
    "__init__ stores the name in the new object.",
    ('Make class Dog with bark() returning "Woof". Print the result.', "Woof"),
    ('Make Animal, then Cat(Animal) whose sound() returns "Meow". Print it.', "Meow"),
    "What does self mean?", ["The class", "The current object", "The module"], "The current object",
    'class P:\n    def __init__(self, name):\n        name = name\nprint(P("Ali").name)', 3, "Use self.name = name.")

LESSONS["Exception handling"] = L(
    "try runs risky code, except handles errors, else runs on success, finally always runs.",
    "Error aaye to program band hone ke bajaye usay sambhalta hai.",
    'try:\n    1 / 0\nexcept ZeroDivisionError:\n    print("No")', "Dividing by zero fails, so except runs.",
    ('Divide 1 by 0 and print "Error" using except.', "Error"),
    ('Convert "5" with try. Print "OK" in else and "Done" in finally.', "OK\nDone"),
    "Which block always runs?", ["else", "except", "finally"], "finally",
    'try:\n    x = int("abc")\nexcept KeyError:\n    print("Bad")', 3, "It should catch ValueError.")

LESSONS["File handling"] = L(
    "open reads or writes files. with closes the file automatically.",
    "with file ko khud band kar deta hai.",
    'with open("demo.txt", "w") as f:\n    f.write("hi")', "Opens demo.txt for writing and writes hi.",
    ('Write "hi" to demo.txt, then read and print it.', "hi"),
    ("Write 3 lines to demo.txt, then print the number of lines.", "3"),
    "What does with do at the end?", ["Deletes the file", "Closes the file", "Copies the file"], "Closes the file",
    'with open("a.txt", "w") as f:\n    f.write("x")\nf.write("y")', 3, "The file is already closed.")

LESSONS["Modules and venv"] = L(
    "import brings in code from a module. pip installs packages and venv keeps them separate.",
    "Module bana banaya code hota hai.",
    'import math\nprint(math.pi)', "Imports math and prints pi.",
    ("Use math to print the square root of 81.", "9.0"),
    ("Use datetime.date to print the year of 1 Jan 2026.", "2026"),
    "Which command creates a venv?", ["python -m venv venv", "pip make venv", "python venv new"], "python -m venv venv",
    'import math\nprint(sqrt(16))', 2, "Use math.sqrt.")

LESSONS["Iterators and generators"] = L(
    "A generator gives values one at a time using yield, which saves memory.",
    "Generator aik aik karke value deta hai.",
    'def g():\n    yield 1\n    yield 2\nprint(next(g()))', "next takes the first value.",
    ("Write a generator yielding 1 and 2. Print it as a list.", "[1, 2]"),
    ("Yield the squares of 0 to 3 and print their sum.", "14"),
    "Which keyword makes a generator?", ["return", "yield", "next"], "yield",
    'def g():\n    yield 1\nx = g()\nprint(x[0])', 4, "Generators cannot be indexed.")

LESSONS["Decorators"] = L(
    "A decorator adds behaviour to a function without changing its code.",
    "Decorator function mein extra kaam add karta hai.",
    'def loud(f):\n    def wrap():\n        return f().upper()\n    return wrap\n@loud\ndef hi():\n    return "hi"\nprint(hi())',
    "loud wraps hi and makes the result capital.",
    ('Decorate a function that prints "Hi" so "Start" prints first.', "Start\nHi"),
    ("Write a decorator that doubles a result. Apply it to a function returning 5 and print.", "10"),
    "Which symbol applies a decorator?", ["#", "@", "&"], "@",
    'def deco(f):\n    def wrap():\n        return f()\n    return wrap()\n@deco\ndef hi():\n    print("Hi")\nhi()', 4, "Return wrap, not wrap().")

LESSONS["Concurrency"] = L(
    "asyncio and threading help with waiting tasks. multiprocessing helps with heavy calculations.",
    "Intezar wale kaam aik saath chal sakte hain.",
    'import asyncio\nasync def hi():\n    print("Hi")\nasyncio.run(hi())', "async defines the task and run starts it.",
    ('Use asyncio to print "Hello".', "Hello"),
    ("Use asyncio.gather on two tasks returning 1 and 2. Print the sum.", "3"),
    "Best for heavy calculations?", ["asyncio", "threading", "multiprocessing"], "multiprocessing",
    'import asyncio\nasync def hi():\n    print("Hi")\nhi()', 4, "Use asyncio.run(hi()).")

LESSONS["Testing and type hints"] = L(
    "Tests check that code works. Type hints show expected types but do not force them.",
    "Test se pata chalta hai code sahi hai.",
    'def add(a: int, b: int) -> int:\n    return a + b\nassert add(1, 2) == 3', "assert fails if the answer is wrong.",
    ('Write add with type hints, assert add(2,3) == 5, then print "Passed".', "Passed"),
    ("Write is_even(n), assert is_even(4), then print is_even(7).", "False"),
    "Do type hints stop wrong types at runtime?", ["Yes", "No", "Only for int"], "No",
    'def add(a, b):\n    return a - b\nassert add(2, 3) == 5', 2, "It should add, not subtract.")

LESSONS["Popular libraries"] = L(
    "Data: NumPy, Pandas. AI: Scikit-learn, PyTorch. Web: FastAPI, Django, Flask. Automation: Requests, Playwright.",
    "Har kaam ke liye alag library hoti hai.",
    'import numpy as np\nprint(np.array([1, 2]) * 2)', "NumPy doubles every item.",
    ("Use NumPy to print the sum of [1,2,3].", "6"),
    ("Use a Pandas Series of [4,9,2] and print the maximum.", "9"),
    "Which one is for web APIs?", ["NumPy", "FastAPI", "Matplotlib"], "FastAPI",
    'import numpy as np\na = np.array([1, 2, 3])\nprint(a[3])', 3, "The last index is 2 (IndexError).")
LESSONS["String formatting"] = L(
    "An f-string puts values inside text.", "f-string text mein value daalta hai.",
    'x = 5\nprint(f"x is {x}")', "The braces are replaced by the value of x.",
    ("Print 3.14159 with 2 decimals.", "3.14"), ('Use an f-string to print "Age: 20".', "Age: 20"),
    "Which letter starts an f-string?", ["f", "s", "r"], "f",
    'name = "Ali"\nprint("Hi {name}")', 2, "The f is missing.")

LESSONS["While loops"] = L(
    "while repeats as long as a condition is true.", "Jab tak shart sach ho, loop chalta hai.",
    'i = 0\nwhile i < 3:\n    print(i)\n    i += 1', "i grows until the condition is false.",
    ("Count down from 3 to 1.", "3\n2\n1"), ("Use while to print the sum of 1 to 5.", "15"),
    "Which word exits a loop early?", ["skip", "break", "pass"], "break",
    'i = 3\nwhile i > 0:\n    print(i)\n    i += 1', 4, "Use i -= 1, or it never stops.")

LESSONS["Recursion"] = L(
    "Recursion is a function calling itself, with a base case to stop.", "Function khud ko call karta hai.",
    'def f(n):\n    if n == 0:\n        return 0\n    return n + f(n - 1)\nprint(f(3))', "It adds 3, 2, 1 and stops at 0.",
    ("Print the factorial of 5 using recursion.", "120"), ("Print the 7th Fibonacci number (start 1, 1).", "13"),
    "What stops recursion?", ["Base case", "Import", "Comment"], "Base case",
    'def f(n):\n    return n * f(n - 1)\nprint(f(3))', 2, "There is no base case (RecursionError).")

LESSONS["Sorting"] = L(
    "sorted returns a new list; sort changes the old one.", "sorted nayi list deta hai.",
    'print(sorted([3, 1, 2], reverse=True))', "It sorts from large to small.",
    ("Sort [3,1,2] and print it.", "[1, 2, 3]"), ('Sort ["ccc","a","bb"] by length.', "['a', 'bb', 'ccc']"),
    "What does list.sort() return?", ["A list", "None", "True"], "None",
    'nums = [3, 1, 2]\nnums = nums.sort()\nprint(nums[0])', 2, "sort returns None.")

LESSONS["Regular expressions"] = L(
    "The re module finds patterns in text.", "re text mein pattern dhoondta hai.",
    "import re\nprint(re.findall(r'\\d', 'a1b2'))", "\\d matches a digit.",
    ('Find all numbers in "a1b22".', "['1', '22']"), ('Replace spaces with "-" in "a b c".', "a-b-c"),
    "Which matches a digit?", ["\\d", "\\s", "\\w only"], "\\d",
    "import re\nprint(re.match(r'\\d+', 'a12').group())", 2, "match checks only the start; use search.")

LESSONS["JSON"] = L(
    "JSON is a text format for data.", "JSON data ko text mein rakhta hai.",
    '''import json\nprint(json.loads('{"a": 1}')["a"])''', "loads turns text into a dictionary.",
    ('Convert {"a": 1} to JSON and print it.', '{"a": 1}'), ('Load "[1,2,3]" and print the sum.', "6"),
    "Which turns text into Python data?", ["dumps", "loads", "open"], "loads",
    '''import json\ndata = '{"a": 1}'\nprint(data["a"])''', 3, "data is still text; use json.loads.")

LESSONS["Dates and time"] = L(
    "The datetime module works with dates.", "datetime tareekh ke liye hai.",
    'from datetime import date\nprint(date(2026, 1, 1).year)', "It makes a date and prints the year.",
    ("Print the days from 1 Jan 2026 to 11 Jan 2026.", "10"), ("Print the weekday name of 1 Jan 2026.", "Thursday"),
    "Which gives the current date?", ["date.today()", "date.now_day()", "time.date"], "date.today()",
    'from datetime import date\nd = date(2026, 13, 1)', 2, "There is no month 13 (ValueError).")

LESSONS["Map, filter and zip"] = L(
    "map changes items, filter selects them, zip pairs them.", "map badalta hai, filter chunta hai.",
    'print(list(zip([1, 2], ["a", "b"])))', "It pairs items by position.",
    ("Use map to double [1,2,3] and print the list.", "[2, 4, 6]"), ("Use filter to keep numbers above 2 in [1,2,3,4].", "[3, 4]"),
    "Which selects items?", ["map", "filter", "zip"], "filter",
    'nums = [1, 2]\nr = map(str, nums)\nprint(r[0])', 3, "A map object cannot be indexed.")

LESSONS["Stacks and queues"] = L(
    "A stack removes the last item first; a queue removes the first.", "Stack mein aakhri pehle nikalta hai.",
    's = [1, 2]\nprint(s.pop())', "pop removes and returns 2.",
    ("Push 1, 2, 3 on a list and pop once.", "3"), ("Use deque([1,2,3]) and print popleft().", "1"),
    "A queue follows which order?", ["LIFO", "FIFO", "Random"], "FIFO",
    'from collections import deque\nq = deque([1, 2])\nprint(q.popfirst())', 3, "The method is popleft.")

LESSONS["Searching"] = L(
    "Linear search checks each item; binary search halves a sorted list.", "Binary search sorted list par chalta hai.",
    'a = [3, 7, 9]\nprint(a.index(7))', "index returns the position.",
    ("Use a loop to print the index of 9 in [3,7,9].", "2"), ("Use bisect_left to print the position of 7 in [3,5,7,9].", "2"),
    "Binary search needs a list that is...", ["sorted", "empty", "reversed only"], "sorted",
    'def find(a, x):\n    for i in range(len(a)):\n        if a[i] == x:\n            return i\n        return -1', 5,
    "return -1 is inside the loop.")
def S(name, explain, urdu, code, speed, buggy, line, why):
    """Adds one sorting lesson."""
    title = name + " sort"
    LESSONS[title] = L(
        explain, urdu, code + "\nprint(sort([5, 2, 4, 1]))", explain,
        (f"Using {title}, sort [5,2,4,1] and print it.", "[1, 2, 4, 5]"),
        (f"Using {title}, sort [9,3,7,3,1] and print it.", "[1, 3, 3, 7, 9]"),
        f"Typical time of {title}?",
        ["O(n²)", "O(n log n)", "O(n + k)", "O(d(n + k))"], speed,
        buggy, line, why)

S("Bubble", "Swap neighbours that are in the wrong order, again and again.",
  "Saath wale items ko swap karte raho.",
  """def sort(a):
    for i in range(len(a)):
        for j in range(len(a) - i - 1):
            if a[j] > a[j+1]:
                a[j], a[j+1] = a[j+1], a[j]
    return a""", "O(n²)",
  """def sort(a):
    for i in range(len(a)):
        for j in range(len(a) - i):
            if a[j] > a[j+1]:
                a[j], a[j+1] = a[j+1], a[j]""", 4, "j+1 goes out of range.")

S("Selection", "Find the smallest remaining item and put it next.",
  "Sab se chota item chun kar aage rakho.",
  """def sort(a):
    for i in range(len(a)):
        m = min(range(i, len(a)), key=a.__getitem__)
        a[i], a[m] = a[m], a[i]
    return a""", "O(n²)",
  """def sort(a):
    for i in range(len(a)):
        m = max(range(i, len(a)), key=a.__getitem__)
        a[i], a[m] = a[m], a[i]
    return a""", 3, "Use min for ascending order.")

S("Insertion", "Move each item left until it is in its place.",
  "Har item ko us ki sahi jagah tak peeche le jao.",
  """def sort(a):
    for i in range(1, len(a)):
        j = i
        while j > 0 and a[j-1] > a[j]:
            a[j-1], a[j] = a[j], a[j-1]
            j -= 1
    return a""", "O(n²)",
  """def sort(a):
    for i in range(1, len(a)):
        j = i
        while j > 0 and a[j-1] > a[j]:
            a[j-1], a[j] = a[j], a[j-1]
            j += 1
    return a""", 6, "j must move left: j -= 1.")

S("Merge", "Split in halves, sort each, then merge them.",
  "Aadha karo, sort karo, phir jor do.",
  """def sort(a):
    if len(a) < 2:
        return a
    m = len(a) // 2
    left, right = sort(a[:m]), sort(a[m:])
    out = []
    while left and right:
        out.append((left if left[0] <= right[0] else right).pop(0))
    return out + left + right""", "O(n log n)",
  """def sort(a):
    if len(a) < 2:
        return a
    m = len(a) // 2
    left, right = sort(a[:m]), sort(a[m:])
    out = []
    while left and right:
        out.append((left if left[0] <= right[0] else right).pop(0))
    return out""", 9, "Leftover items are lost.")

S("Quick", "Pick a pivot, then sort the smaller and larger parts.",
  "Pivot chuno, chote aur bare alag karo.",
  """def sort(a):
    if len(a) < 2:
        return a
    p, rest = a[0], a[1:]
    low = [x for x in rest if x <= p]
    high = [x for x in rest if x > p]
    return sort(low) + [p] + sort(high)""", "O(n log n)",
  """def sort(a):
    if len(a) < 2:
        return a
    p, rest = a[0], a[1:]
    low = [x for x in rest if x <= p]
    high = [x for x in rest if x >= p]
    return sort(low) + [p] + sort(high)""", 6, "Values equal to p are counted twice.")

S("Heap", "Build a heap and keep removing the smallest.",
  "Heap se baar baar sab se chota nikalo.",
  """import heapq
def sort(a):
    heapq.heapify(a)
    return [heapq.heappop(a) for _ in range(len(a))]""", "O(n log n)",
  """import heapq
def sort(a):
    heapq.heapify(a)
    return [a.pop() for _ in range(len(a))]""", 4, "Use heapq.heappop(a).")

S("Counting", "Count each value (non-negative integers), then rebuild the list.",
  "Har number ko gino, phir list banao.",
  """def sort(a):
    count = [0] * (max(a) + 1)
    for x in a:
        count[x] += 1
    return [v for v, c in enumerate(count) for _ in range(c)]""", "O(n + k)",
  """def sort(a):
    count = [0] * max(a)
    for x in a:
        count[x] += 1""", 2, "The size must be max(a) + 1.")

S("Radix", "Sort non-negative integers digit by digit, from the right.",
  "Pehle aakhri digit, phir agla digit.",
  """def sort(a):
    p = 1
    while max(a) // p > 0:
        a = sorted(a, key=lambda x: x // p % 10)
        p *= 10
    return a""", "O(d(n + k))",
  """def sort(a):
    p = 1
    while max(a) // p > 0:
        a = sorted(a, key=lambda x: x // p % 10)
        p += 10
    return a""", 5, "Use p *= 10 to reach the next digit.")