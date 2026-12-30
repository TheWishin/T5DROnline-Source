"""Where in a C++ source a game-address macro stands: inside a function body, or at namespace / class scope or in the
initializer of a namespace-scope variable (tests/test_addr_const.py; docs/ROLLBACK.md "The skip lists that were empty").

A small brace tracker, written for the style of src/: comments, string and character literals and preprocessor lines
are blanked first, then every `{` is classified by the text since the last `;`, `{` or `}`:

  namespace N {  /  extern "C" {            namespace scope
  struct / class / union / enum ... {       class scope
  ... ) [const noexcept override -> T] {    a function body (also a lambda, a constructor with an initializer list,
                                            else / do / try); everything inside it is function scope
  anything else                             an initializer (`= {`, `T name{`, a nested `{ a, b }`)

Not a C++ parser: a file it cannot follow (braces that do not balance) is reported, never silently passed."""
import re

_BLANK = re.compile(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])+\'', re.S)
_PREPROC = re.compile(r'(?m)^[ \t]*#(?:[^\n\\]|\\\n|\\.)*')
_FN_TAIL = re.compile(r'\)\s*(?:(?:const|noexcept|override|final|volatile|mutable|&&?)\s*)*(?:->\s*[\w:<>*&\s,]+?)?\s*$')
_FN_WORD = re.compile(r'(?:^|[^\w])(?:else|do|try)\s*$')
_NS = re.compile(r'^(?:inline\s+)?namespace\b[^=]*$|^extern\s*"\s*"\s*$')
_TYPE = re.compile(r'\b(?:struct|class|union|enum)\b')
_INIT_LIST = re.compile(r'\)\s*:\s*[\w:]+\s*[({]')      # a constructor's member initializer list before its body


def _one_branch(code, first):
    """Of every #if ... #else ... #endif keep one branch (the first, or the last), the other lines blanked: both
    branches of `struct S {` / `#if` / `a; };` / `#else` / `b; };` / `#endif` close the same brace."""
    out, stack = [], []          # stack of [this branch kept, a branch of this #if was kept before, parent kept]
    lines = code.split("\n")
    last = {}                     # the line of each #if's last branch start, found in a first pass
    if not first:
        opens = []
        for n, ln in enumerate(lines):
            d = re.match(r"\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b", ln)
            if not d:
                continue
            if d.group(1) in ("if", "ifdef", "ifndef"):
                opens.append(n)
                last[n] = n
            elif d.group(1) in ("elif", "else") and opens:
                last[opens[-1]] = n
            elif opens:
                opens.pop()
    for n, ln in enumerate(lines):
        d = re.match(r"\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b", ln)
        if d:
            k = d.group(1)
            if k in ("if", "ifdef", "ifndef"):
                parent = all(x[0] for x in stack)
                stack.append([first or last.get(n, n) == n, n, parent])
            elif k in ("elif", "else") and stack:
                stack[-1][0] = (not first) and last.get(stack[-1][1]) == n
            elif stack:
                stack.pop()
            out.append(ln)
            continue
        out.append(ln if all(x[0] for x in stack) else " " * len(ln))
    return "\n".join(out)


def blank(code, first=True):
    """The source with comments, literals and preprocessor lines replaced by spaces (same offsets, same lines); of
    conditional blocks one branch (`first`: the #if's, else the last #else's)."""
    def keep_newlines(m):
        s = m.group(0)
        if s[0] in "\"'":
            return s[0] + "".join("\n" if c == "\n" else " " for c in s[1:-1]) + s[-1]
        return "".join("\n" if c == "\n" else " " for c in s)
    code = _one_branch(_BLANK.sub(keep_newlines, code), first)
    return _PREPROC.sub(lambda m: "".join("\n" if c == "\n" else " " for c in m.group(0)), code)


def _classify(head, stack):
    if "fn" in stack:
        return "fn"
    h = head.strip()
    if _NS.match(h):
        return "ns"
    if _FN_TAIL.search(h) or _FN_WORD.search(h) or _INIT_LIST.search(h):
        return "fn"
    if h.endswith("]") and "=" in h and re.search(r'=\s*\[[^\]]*\]$', h):
        return "fn"                                    # `= [] {`: a lambda without a parameter list
    if stack and stack[-1] == "init":
        return "init"
    if _TYPE.search(h) and "=" not in h:
        return "type"
    return "init"


def scopes(code, first=True):
    """(blanked text, [(offset, kind)]) -- one entry for every position where the scope changes: kind is 'ns', 'type',
    'init' or 'fn', the innermost scope from that offset on ('ns' at the top; 'fn' for everything inside a function
    body). Raises ValueError when the braces do not balance."""
    text = blank(code, first)
    stack, start = [], 0
    out = [(0, "ns")]
    for m in re.finditer(r'[{};]', text):
        c, i = m.group(0), m.start()
        if c == ";":
            if "fn" not in stack:
                start = i + 1
            continue
        if c == "{":
            stack.append(_classify(text[start:i], stack))
        else:
            if not stack:
                raise ValueError("unbalanced '}' at offset %d" % i)
            stack.pop()
        start = i + 1
        out.append((i + 1, "fn" if "fn" in stack else (stack[-1] if stack else "ns")))
    if stack:
        raise ValueError("%d unclosed '{'" % len(stack))
    return text, out


def uses(code, pattern):
    """(line, kind, text) of every match of `pattern` in the blanked source, with the scope it stands in; both
    branches of conditional blocks are looked at."""
    res = set()
    for first in (True, False):
        text, marks = scopes(code, first)
        k = 0
        for m in re.finditer(pattern, text):
            while k + 1 < len(marks) and marks[k + 1][0] <= m.start():
                k += 1
            res.add((text.count("\n", 0, m.start()) + 1, marks[k][1], m.group(0), m.start()))
    return [(a, b, c) for a, b, c, _ in sorted(res, key=lambda r: (r[3], r[1]))]


def kind_at(marks, offset):
    """The scope kind at `offset` of the text scopes() returned."""
    kind = "ns"
    for at, k in marks:
        if at > offset:
            break
        kind = k
    return kind
