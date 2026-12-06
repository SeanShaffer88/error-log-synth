import unittest

from error_log_synth.parsers import parse_text

PY = """Traceback (most recent call last):
  File "/app/main.py", line 12, in <module>
    result = process(data)
  File "/app/process.py", line 30, in process
    return items[key]
KeyError: 'missing_key'
"""

JAVA = """Exception in thread "main" java.lang.NullPointerException: Cannot invoke "User.getName()" because "user" is null
	at com.example.App.run(App.java:42)
	at com.example.App.main(App.java:10)
"""

NODE = """TypeError: Cannot read properties of undefined (reading 'id')
    at getUser (/srv/app/users.js:15:9)
    at handler (/srv/app/server.js:40:12)
"""

GO = """panic: runtime error: index out of range [3] with length 3

goroutine 1 [running]:
main.process(0xc000010200)
	/home/dev/app/main.go:25 +0x1a
main.main()
	/home/dev/app/main.go:12 +0x20
"""

RUST = """thread 'main' panicked at 'called `Result::unwrap()` on an `Err` value: ParseError', src/parser.rs:18:5
stack backtrace:
   0: parser::parse
   1: main
"""

DOTNET = """Unhandled exception. System.NullReferenceException: Object reference not set to an instance of an object.
   at MyApp.Service.Handle(Request req) in /src/Service.cs:line 88
"""

GENERIC = """2026-01-01 10:00:00 ERROR Failed to connect to database: connection refused
2026-01-01 10:00:01 INFO retrying
"""


class TestParsers(unittest.TestCase):
    def test_python(self):
        events = parse_text(PY, "py.log")
        self.assertEqual(len(events), 1)
        e = events[0]
        self.assertEqual(e.ecosystem, "python")
        self.assertEqual(e.exception_type, "KeyError")
        self.assertEqual(e.message, "'missing_key'")
        self.assertEqual(len(e.frames), 2)
        self.assertEqual(e.frames[-1].function, "process")
        self.assertEqual(e.frames[-1].line, 30)

    def test_python_multiple_tracebacks(self):
        events = parse_text(PY + "\n" + PY, "py.log")
        self.assertEqual(len(events), 2)

    def test_java(self):
        events = parse_text(JAVA, "java.log")
        self.assertEqual(len(events), 1)
        e = events[0]
        self.assertEqual(e.ecosystem, "jvm")
        self.assertEqual(e.exception_type, "NullPointerException")
        self.assertIn("user", e.message)
        self.assertEqual(e.frames[0].function, "com.example.App.run")
        self.assertEqual(e.frames[0].line, 42)

    def test_node(self):
        events = parse_text(NODE, "node.log")
        self.assertEqual(len(events), 1)
        e = events[0]
        self.assertEqual(e.ecosystem, "javascript")
        self.assertEqual(e.exception_type, "TypeError")
        self.assertEqual(e.frames[0].file, "/srv/app/users.js")
        self.assertEqual(e.frames[0].line, 15)

    def test_go(self):
        events = parse_text(GO, "go.log")
        self.assertEqual(len(events), 1)
        e = events[0]
        self.assertEqual(e.ecosystem, "go")
        self.assertIn("index out of range", e.exception_type)
        self.assertEqual(e.frames[0].function, "main.process")
        self.assertEqual(e.frames[0].file, "/home/dev/app/main.go")
        self.assertEqual(e.frames[0].line, 25)

    def test_rust(self):
        events = parse_text(RUST, "rust.log")
        self.assertEqual(len(events), 1)
        e = events[0]
        self.assertEqual(e.ecosystem, "rust")
        self.assertIn("unwrap", e.exception_type)
        self.assertEqual(e.frames[0].file, "src/parser.rs")
        self.assertEqual(e.frames[0].line, 18)

    def test_dotnet(self):
        events = parse_text(DOTNET, "dotnet.log")
        self.assertEqual(len(events), 1)
        e = events[0]
        self.assertEqual(e.ecosystem, "dotnet")
        self.assertEqual(e.exception_type, "NullReferenceException")
        self.assertEqual(e.frames[0].line, 88)

    def test_generic(self):
        events = parse_text(GENERIC, "app.log")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].ecosystem, "generic")
        self.assertEqual(events[0].exception_type, "ERROR")
        self.assertIn("connection refused", events[0].message)

    def test_no_crash(self):
        self.assertEqual(parse_text("all good\nnothing to see\n"), [])


if __name__ == "__main__":
    unittest.main()
