SPECIAL = set('[]\\-')


class SpecError(Exception):
    pass

def parse_charset(text):

    """'[a-c_]' -> {'a', 'b', 'c', '_'}"""
    if len(text) < 3 or text[0] != '[' or text[-1] != ']':
        raise SpecError(f"expected a non-empty character set like [a-z], got {text!r}")
    body = text[1:-1]

    def read(i):
        if body[i] == '\\':
            if i + 1 >= len(body):
                raise SpecError(f"dangling '\\' in {text!r}")
            return body[i + 1], i + 2
        return body[i], i + 1

    result, i = set(), 0
    while i < len(body):
        first, i = read(i)
        if i + 1 < len(body) and body[i] == '-':
            last, i = read(i + 1)
            if ord(last) < ord(first):
                raise SpecError(f"invalid range {first}-{last} in {text!r}")
            result.update(chr(code) for code in range(ord(first), ord(last) + 1))
        else:
            result.add(first)
    return result


def _escape(char):
    return '\\' + char if char in SPECIAL else char


def format_charset(chars):

    codes = sorted(ord(c) for c in chars)
    parts, i = [], 0
    while i < len(codes):
        j = i
        while j + 1 < len(codes) and codes[j + 1] == codes[j] + 1:
            j += 1
        if j - i >= 2:
            parts.append(_escape(chr(codes[i])) + '-' + _escape(chr(codes[j])))
        else:
            parts.extend(_escape(chr(code)) for code in codes[i:j + 1])
        i = j + 1
    return '[' + ''.join(parts) + ']'


def tokenize(line):

    tokens, i = [], 0
    while i < len(line):
        c = line[i]
        if c.isspace():
            i += 1
        elif c == '[':
            j = i + 1
            while j < len(line) and line[j] != ']':
                j += 2 if line[j] == '\\' else 1
            if j >= len(line):
                raise SpecError(f"missing ']' in: {line}")
            tokens.append(line[i:j + 1])
            i = j + 1
        elif c == '|':
            tokens.append('|')
            i += 1
        else:
            j = i
            while j < len(line) and not line[j].isspace() and line[j] not in '[|':
                j += 1
            tokens.append(line[i:j])
            i = j
    return tokens


def read_spec(path, section):

    header, body, in_body = {}, [], False
    with open(path, encoding='utf-8') as f:
        for number, raw in enumerate(f, 1):
            line = raw.strip()
            if not line or line.startswith('#'):
                continue
            try:
                if in_body:
                    body.append((number, tokenize(line)))
                elif line == section:
                    in_body = True
                elif '=' in line:
                    key, value = line.split('=', 1)
                    header[key.strip()] = tokenize(value)
                else:
                    raise SpecError(f"expected 'key = value' or '{section}'")
            except SpecError as e:
                raise SpecError(f"{path}, line {number}: {e}") from None
    return header, body


def require(header, key, path):
    if key not in header or not header[key]:
        raise SpecError(f"{path}: missing '{key} = ...' line")
    return header[key]


def fresh_name(base, taken):

    name = base
    while name in taken:
        name += "'"
    return name
