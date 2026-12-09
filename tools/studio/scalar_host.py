"""Host side of the SCALAR sheet engine: expression evaluator compatible with
the calculator, optional CAS (sympy) and the ctypes binding to the engine
library (scalarsheet.dll / libscalarsheet.so) built from the firmware's sheet.c."""
import ctypes, math, os, sys

# ---------------------------------------------------------------- numbers
PREFIX = {'f': 1e-15, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'µ': 1e-6, 'm': 1e-3, 'k': 1e3, 'K': 1e3, 'M': 1e6,
          'G': 1e9, 'T': 1e12, 'P': 1e15, 'E': 1e18, 'Z': 1e21, 'Y': 1e24}


def parse_scaled(text):
    """script_module_parse_scaled_number: '4.7k' -> 4700, ',' as decimal point."""
    t = text.replace(',', '.')
    if not t or len(t.encode()) >= 32:
        return None
    for cut in range(len(t), 0, -1):
        try:
            v = float(t[:cut])
        except ValueError:
            continue
        rest = t[cut:]
        if t[:cut].strip() != t[:cut] or t[:cut].lower() in ('inf', 'nan', 'infinity'):
            return None
        if rest == '':
            return v if math.isfinite(v) else None
        if rest in PREFIX:
            r = v * PREFIX[rest]
            return r if math.isfinite(r) else None
        return None
    return None


def fmt(value, digits=6):
    """sheet_host_format of the firmware."""
    if digits < 1 or digits > 12:
        digits = 6
    m = abs(value)
    if m < 1e-300:
        return '0'
    if m >= 1e9 or m < 1e-4:
        t = '%.*e' % (digits - 1, value)
        mant, exp = t.split('e')
        if '.' in mant:
            mant = mant.rstrip('0').rstrip('.')
        return '%se%d' % (mant, int(exp))
    dec = max(0, digits - 1 - int(math.floor(math.log10(m) + 1e-12)))
    t = '%.*f' % (dec, value)
    if '.' in t:
        t = t.rstrip('0').rstrip('.')
    return '0' if t == '-0' else t


# ---------------------------------------------------------------- evaluator
class EvalError(Exception):
    pass


def _fact(n):
    if n < 0 or n != int(n) or n > 170:
        raise EvalError('fact')
    return float(math.factorial(int(n)))


FUNCS1 = {
    'sqrt': math.sqrt, 'sin': math.sin, 'cos': math.cos, 'tan': math.tan, 'asin': math.asin, 'acos': math.acos,
    'atan': math.atan, 'sinh': math.sinh, 'cosh': math.cosh, 'tanh': math.tanh, 'asinh': math.asinh,
    'acosh': math.acosh, 'atanh': math.atanh, 'exp': math.exp, 'ln': math.log, 'log': math.log10,
    'log10': math.log10, 'log2': math.log2, 'abs': abs, 'floor': math.floor, 'ceil': math.ceil,
    'round': lambda v: math.floor(v + 0.5), 'int': lambda v: float(int(v)), 'frac': lambda v: v - int(v),
    'sign': lambda v: (v > 0) - (v < 0), 'sgn': lambda v: (v > 0) - (v < 0), 'cbrt': lambda v: math.copysign(abs(v) ** (1 / 3), v),
    'u': lambda v: 1.0 if v >= 0 else 0.0, 'fact': _fact, 'gamma': math.gamma, 'erf': math.erf, 'erfc': math.erfc,
}
FUNCS2 = {'max': max, 'min': min, 'atan2': math.atan2, 'hypot': math.hypot, 'mod': lambda a, b: a - b * math.floor(a / b),
          'nCr': lambda n, r: float(math.comb(int(n), int(r))), 'nPr': lambda n, r: float(math.perm(int(n), int(r))),
          'pow': lambda a, b: a ** b, 'MIN': min, 'MAX': max}
NUMERIC = {'INTEG', 'BISECT', 'DERIV', 'D2', 'ARGMIN', 'ARGMAX'}
CONSTANTS = [3.14159265358979323846, 2.71828182845904523536, 1.61803398874989484820, 1.41421356237309504880,
             1.73205080756887729353, 0.57721566490153286061, 0.69314718055994530942, 299792458, 6.62607015e-34,
             1.054571817e-34, 6.67430e-11, 9.80665, 1.602176634e-19, 1.380649e-23, 8.8541878188e-12,
             1.25663706127e-6, 9.1093837139e-31, 1.67262192595e-27, 7.2973525643e-3, 6.02214076e23,
             8.31446261815324, 96485.3321233100184, 1.66053906892e-27, 100000, 376.730313412, 1.616255e-35,
             2.176434e-8, 5.391247e-44, 1.416784e32, 1.67492750056e-27, 1.883531627e-28, 3.3435837768e-27,
             6.6446573450e-27, 1836.152673426, 10973731.568157, 5.29177210544e-11, 2.8179403205e-15,
             2.42631023538e-12, 4.3597447222060e-18, 9.2740100657e-24, 5.0507837393e-27, -2.00231930436092,
             483597.8484e9, 25812.80745, 7.748091729e-5, 2.067833848e-15, 5.670374419e-8, 2.897771955e-3,
             3.741771852e-16, 1.438776877e-2, 22.71095464e-3, 2.686780111e25, 101325, 273.15, 1.602176634e-19]
CONST = {'pi': math.pi, 'e': math.e, 'π': math.pi}


class Evaluator:
    def __init__(self):
        self.vars = {}

    # tokenizer -------------------------------------------------------
    @staticmethod
    def tokens(src):
        out, i, n = [], 0, len(src)
        while i < n:
            c = src[i]
            if c in ' \t':
                i += 1
            elif c.isdigit() or (c == '.' and i + 1 < n and src[i + 1].isdigit()):
                j = i
                while j < n and (src[j].isdigit() or src[j] == '.'):
                    j += 1
                if j < n and src[j] in 'eE' and j + 1 < n and (src[j + 1].isdigit() or (src[j + 1] in '+-' and j + 2 < n and src[j + 2].isdigit())):
                    j += 2
                    while j < n and src[j].isdigit():
                        j += 1
                v = float(src[i:j])
                if j < n and src[j] in PREFIX and not (j + 1 < n and (src[j + 1].isalnum() or src[j + 1] == '_')):
                    v *= PREFIX[src[j]]
                    j += 1
                out.append(('n', v))
                i = j
            elif c.isalpha() or c == '_' or c == 'π':
                j = i
                while j < n and (src[j].isalnum() or src[j] == '_'):
                    j += 1
                out.append(('id', src[i:j]))
                i = j
            elif src.startswith(('<=', '>=', '!=', '<>', '==', '&&', '||'), i):
                out.append(('op', src[i:i + 2]))
                i += 2
            elif c == '"':
                j = src.find('"', i + 1)
                if j < 0:
                    raise EvalError('falta "')
                out.append(('str', src[i + 1:j]))
                i = j + 1
            elif c in '+-*/^(),<>=':
                out.append(('op', c))
                i += 1
            else:
                raise EvalError('caracter %r' % c)
        out.append(('end', None))
        return out

    def eval(self, src, x=0.0):
        self.toks, self.k, self.x, self.src = self.tokens(src), 0, x, src
        v = self.expr()
        if self.toks[self.k][0] != 'end':
            raise EvalError('sobra texto')
        if isinstance(v, complex) or not math.isfinite(v):
            raise EvalError('no finito')
        return float(v)

    def peek(self):
        return self.toks[self.k]

    def take(self, op=None):
        t = self.toks[self.k]
        if op is not None and t != ('op', op):
            raise EvalError('se esperaba %s' % op)
        self.k += 1
        return t

    def expr(self):
        v = self.term()
        while self.peek() in (('op', '+'), ('op', '-')):
            v = v + self.term() if self.take()[1] == '+' else v - self.term()
        return v

    def term(self):
        v = self.unary()
        while self.peek() in (('op', '*'), ('op', '/')):
            if self.take()[1] == '*':
                v *= self.unary()
            else:
                d = self.unary()
                if d == 0:
                    raise EvalError('division por cero')
                v /= d
        return v

    def unary(self):
        if self.peek() == ('op', '-'):
            self.take()
            return -self.unary()
        if self.peek() == ('op', '+'):
            self.take()
            return self.unary()
        return self.power()

    def power(self):
        b = self.atom()
        if self.peek() == ('op', '^'):
            self.take()
            e = self.unary()
            try:
                r = b ** e
            except (OverflowError, ZeroDivisionError):
                raise EvalError('potencia')
            if isinstance(r, complex):
                raise EvalError('potencia')
            return r
        return b

    def args_raw(self):
        """Raw text of the arguments of a numeric function (first one is an expression in x)."""
        self.take('(')
        parts, depth, start = [], 0, self.k
        while True:
            t = self.peek()
            if t[0] == 'end':
                raise EvalError('falta )')
            if t == ('op', '(') :
                depth += 1
            elif t == ('op', ')'):
                if depth == 0:
                    parts.append(self.toks[start:self.k])
                    self.take()
                    return parts
                depth -= 1
            elif t == ('op', ',') and depth == 0:
                parts.append(self.toks[start:self.k])
                start = self.k + 1
            self.k += 1

    def sub(self, toks, x):
        saved = self.toks, self.k, self.x
        self.toks, self.k, self.x = list(toks) + [('end', None)], 0, x
        try:
            v = self.expr()
            if self.peek()[0] != 'end':
                raise EvalError('argumento')
            return v
        finally:
            self.toks, self.k, self.x = saved

    def numeric(self, name):
        p = self.args_raw()
        f = lambda t: self.sub(p[0], t)
        a = [self.sub(q, self.x) for q in p[1:]]
        if name == 'INTEG' and len(a) == 2:
            lo, hi, n = a[0], a[1], 200   # composite Simpson
            h = (hi - lo) / n
            return h / 3 * (f(lo) + f(hi) + sum((4 if i % 2 else 2) * f(lo + i * h) for i in range(1, n)))
        if name == 'BISECT' and len(a) == 2:
            lo, hi = a
            flo = f(lo)
            if flo == 0:
                return lo
            # scan for a sign change, then bisect
            steps = 400
            prev_t, prev_v = lo, flo
            for i in range(1, steps + 1):
                t = lo + (hi - lo) * i / steps
                v = f(t)
                if v == 0:
                    return t
                if (v > 0) != (prev_v > 0):
                    a0, a1, v0 = prev_t, t, prev_v
                    for _ in range(80):
                        m = (a0 + a1) / 2
                        vm = f(m)
                        if (vm > 0) == (v0 > 0):
                            a0, v0 = m, vm
                        else:
                            a1 = m
                    return (a0 + a1) / 2
                prev_t, prev_v = t, v
            raise EvalError('sin raiz')
        if name == 'DERIV' and len(a) == 1:
            h = 1e-5 * max(1.0, abs(a[0]))
            return (f(a[0] + h) - f(a[0] - h)) / (2 * h)
        if name == 'D2' and len(a) == 1:
            h = 1e-4 * max(1.0, abs(a[0]))
            return (f(a[0] + h) - 2 * f(a[0]) + f(a[0] - h)) / h / h
        if name in ('ARGMIN', 'ARGMAX') and len(a) == 2:
            sgn = 1 if name == 'ARGMIN' else -1
            lo, hi = a
            best = min((lo + (hi - lo) * i / 200 for i in range(201)), key=lambda t: sgn * f(t))
            g = (math.sqrt(5) - 1) / 2
            a0, a1 = max(lo, best - (hi - lo) / 200), min(hi, best + (hi - lo) / 200)
            for _ in range(80):
                c, d = a1 - g * (a1 - a0), a0 + g * (a1 - a0)
                if sgn * f(c) < sgn * f(d):
                    a1 = d
                else:
                    a0 = c
            return (a0 + a1) / 2
        raise EvalError(name)

    def atom(self):
        t = self.take()
        if t[0] == 'n':
            return t[1]
        if t == ('op', '('):
            v = self.expr()
            self.take(')')
            return v
        if t[0] == 'id':
            name = t[1]
            if self.peek() == ('op', '(') and name.upper() == 'CONVERT':
                self.take('(')
                v = self.expr()
                units = []
                for _ in range(2):
                    self.take(',')
                    t = self.take()
                    if t[0] != 'str':
                        raise EvalError('CONVERT')
                    units.append(t[1])
                self.take(')')
                r = convert_units(v, *units)
                if r is None:
                    raise EvalError('unidades %s -> %s' % tuple(units))
                return r
            if self.peek() == ('op', '(') and name.upper() == 'CONST':
                self.take('(')
                n = self.expr()
                self.take(')')
                if n != int(n) or not 1 <= n <= len(CONSTANTS):
                    raise EvalError('CONST')
                return float(CONSTANTS[int(n) - 1])
            if self.peek() == ('op', '(') and stats_known(name):
                self.take('(')
                args = [self.expr()]
                while self.peek() == ('op', ','):
                    self.take()
                    args.append(self.expr())
                self.take(')')
                r = stats_call(name, args)
                if r is None:
                    raise EvalError('dominio de %s' % name)
                return r
            if self.peek() == ('op', '('):
                if name in NUMERIC or name.upper() in NUMERIC:
                    return self.numeric(name.upper())
                key = name if name in FUNCS1 or name in FUNCS2 else name.lower()
                self.take('(')
                args = [self.expr()]
                while self.peek() == ('op', ','):
                    self.take()
                    args.append(self.expr())
                self.take(')')
                try:
                    if key in FUNCS1 and len(args) == 1:
                        return float(FUNCS1[key](args[0]))
                    if key in FUNCS2 and len(args) == 2:
                        return float(FUNCS2[key](*args))
                    if key in ('max', 'min') and len(args) > 2:
                        return float(FUNCS2[key](*args))
                except (ValueError, OverflowError, ZeroDivisionError, TypeError):
                    raise EvalError('dominio de %s' % name)
                raise EvalError('funcion %s' % name)
            if name == 'x':
                return self.x
            if name in self.vars:
                return self.vars[name]
            if name in CONST:
                return CONST[name]
            raise EvalError('variable %s' % name)
        raise EvalError('sintaxis')

    def condition(self, src):
        s = src.strip()
        for sep in (' AND ', ' and ', '&&'):
            if sep in s:
                return all(self.condition(p) for p in s.split(sep))
        for sep in (' OR ', ' or ', '||'):
            if sep in s:
                return any(self.condition(p) for p in s.split(sep))
        for op in ('<=', '>=', '!=', '<>', '==', '<', '>', '='):
            i = s.find(op)
            if i > 0:
                a, b = self.eval(s[:i]), self.eval(s[i + len(op):])
                return {'<=': a <= b, '>=': a >= b, '!=': a != b, '<>': a != b, '==': a == b, '<': a < b,
                        '>': a > b, '=': a == b}[op]
        return self.eval(s) != 0


# ---------------------------------------------------------------- CAS
def cas(op, expression, variable):
    """SIMP, DERIV, INTEG, FACTOR, SOLVE with sympy when it is installed."""
    try:
        import sympy as sp
    except ImportError:
        return None
    try:
        v = sp.Symbol(variable or 'x')
        e = sp.sympify(expression.replace('^', '**').replace('ln(', 'log(').replace('u(', 'Heaviside('),
                       locals={variable or 'x': v, 'e': sp.E, 'pi': sp.pi})
        r = {'SIMP': lambda: sp.simplify(e), 'DERIV': lambda: sp.diff(e, v), 'INTEG': lambda: sp.integrate(e, v),
             'FACTOR': lambda: sp.factor(e), 'SOLVE': lambda: sp.solve(e, v)}[op]()
        t = str(r).replace('**', '^').replace('log(', 'ln(').replace('Heaviside(', 'u(')
        if op == 'INTEG':
            t += '+C'
        return t
    except Exception:
        return None


# ---------------------------------------------------------------- engine binding
EVAL = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_char_p, ctypes.c_double, ctypes.POINTER(ctypes.c_double))
COND = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_char_p, ctypes.POINTER(ctypes.c_bool))
SET = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_char_p, ctypes.c_double)
CAS = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t)
NUM = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_char_p, ctypes.POINTER(ctypes.c_double))
FMT = ctypes.CFUNCTYPE(None, ctypes.c_double, ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t)

RESERVED = set(FUNCS1) | set(FUNCS2) | NUMERIC | {'x', 'pi', 'e', 'TIME', 'DATE', 'ANS', 'CONVERT', 'CONST'}
MAX_VARS = 64


def convert_units(value, frm, to):
    lib = Sheet.library()
    out = ctypes.c_double()
    if lib.studio_units_convert(ctypes.c_double(value), frm.encode('utf-8'), to.encode('utf-8'), ctypes.byref(out)) != 0:
        return None
    return out.value


def stats_known(name):
    out = ctypes.c_double()
    arg = (ctypes.c_double * 3)()
    return Sheet.library().studio_stats(name.encode(), arg, 0, ctypes.byref(out)) != -1


def stats_call(name, args):
    if len(args) > 3:
        return None
    out = ctypes.c_double()
    arg = (ctypes.c_double * 3)(*args)
    return out.value if Sheet.library().studio_stats(name.encode(), arg, len(args), ctypes.byref(out)) == 1 else None


def _libpath():
    here = os.path.dirname(os.path.abspath(getattr(sys, '_MEIPASS', None) and os.path.join(sys._MEIPASS, 'x') or __file__))
    name = 'scalarsheet.dll' if os.name == 'nt' else 'libscalarsheet.so'
    for d in (here, os.path.join(here, 'lib'), os.path.dirname(sys.executable)):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(name)


class Sheet:
    """One sheet loaded in the calculator's engine."""
    _lib = None

    @classmethod
    def library(cls):
        if cls._lib is None:
            cls()
        return cls._lib

    def __init__(self):
        if Sheet._lib is None:
            lib = ctypes.CDLL(_libpath())
            lib.studio_new.restype = ctypes.c_void_p
            lib.studio_free.argtypes = [ctypes.c_void_p]
            lib.studio_open.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p, EVAL, COND, SET, CAS, NUM, FMT, ctypes.c_bool]
            lib.studio_open.restype = ctypes.c_bool
            lib.studio_render.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
            lib.studio_render.restype = ctypes.POINTER(ctypes.c_uint16)
            for n in ('studio_calculate', 'studio_calculated', 'studio_status_error'):
                getattr(lib, n).argtypes = [ctypes.c_void_p]
                getattr(lib, n).restype = ctypes.c_bool
            for n in ('studio_key',):
                getattr(lib, n).argtypes = [ctypes.c_void_p, ctypes.c_int]
                getattr(lib, n).restype = ctypes.c_int
            for n in ('studio_height', 'studio_scroll'):
                getattr(lib, n).argtypes = [ctypes.c_void_p]
                getattr(lib, n).restype = ctypes.c_int
            lib.studio_error_line.argtypes = [ctypes.c_void_p]
            lib.studio_error_line.restype = ctypes.c_uint
            lib.studio_set_scroll.argtypes = [ctypes.c_void_p, ctypes.c_int]
            for n in ('studio_error', 'studio_status', 'studio_title', 'studio_category'):
                getattr(lib, n).argtypes = [ctypes.c_void_p]
                getattr(lib, n).restype = ctypes.c_char_p
            lib.studio_units_convert.argtypes = [ctypes.c_double, ctypes.c_char_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_double)]
            lib.studio_units_convert.restype = ctypes.c_int
            lib.studio_stats.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_double), ctypes.c_uint, ctypes.POINTER(ctypes.c_double)]
            lib.studio_stats.restype = ctypes.c_int
            lib.studio_usage.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint * 8)]
            Sheet._lib = lib
        self.lib = Sheet._lib
        self.ptr = self.lib.studio_new()
        self.ev = Evaluator()
        self.log = []          # evaluation problems, for the validator
        self.cas_used = False
        self._cb = (EVAL(self._eval), COND(self._cond), SET(self._set), CAS(self._cas), NUM(self._num), FMT(self._fmt))

    def __del__(self):
        try:
            self.lib.studio_free(self.ptr)
        except Exception:
            pass

    # callbacks -------------------------------------------------------
    def _eval(self, src, x, out):
        s = src.decode('utf-8', 'replace')
        try:
            out[0] = self.ev.eval(s, x)
            return True
        except (EvalError, RecursionError, IndexError) as exc:
            self.log.append('%s  →  %s' % (s, exc))
            return False

    def _cond(self, src, out):
        s = src.decode('utf-8', 'replace')
        try:
            out[0] = self.ev.condition(s)
            return True
        except (EvalError, RecursionError, IndexError) as exc:
            self.log.append('%s  →  %s' % (s, exc))
            return False

    def _set(self, name, v):
        n = name.decode('utf-8', 'replace')
        if n in RESERVED:
            self.log.append('%s: nombre reservado' % n)
            return False
        if n not in self.ev.vars and len(self.ev.vars) >= MAX_VARS:
            return False
        self.ev.vars[n] = v
        return True

    def _cas(self, op, expression, variable, out, size):
        self.cas_used = True
        r = cas(op.decode(), expression.decode('utf-8', 'replace'), variable.decode())
        if r is None:
            r = '[CAS %s: se calcula en la PicoCalc]' % op.decode()
        b = r.encode('utf-8')[:size - 1] + b'\0'
        ctypes.memmove(out, b, len(b))
        return True

    def _num(self, src, out):
        s = src.decode('utf-8', 'replace')
        v = parse_scaled(s)
        if v is None:
            try:
                v = self.ev.eval(s, 0.0)
            except (EvalError, RecursionError, IndexError):
                return False
        out[0] = v
        return True

    def _fmt(self, v, digits, out, size):
        b = fmt(v, digits).encode()[:size - 1] + b'\0'
        ctypes.memmove(out, b, len(b))

    # API --------------------------------------------------------------
    def open(self, source, directory='.', english=False):
        self.ev.vars.clear()
        self.log.clear()
        self.cas_used = False
        return self.lib.studio_open(self.ptr, source.encode('utf-8'), directory.encode('utf-8'), *self._cb, english)

    def render(self, top, rows):
        p = self.lib.studio_render(self.ptr, top, rows)
        return p[:320 * rows]

    def calculate(self):
        return self.lib.studio_calculate(self.ptr)

    def key(self, code):
        return self.lib.studio_key(self.ptr, code)

    height = property(lambda s: s.lib.studio_height(s.ptr))
    scroll = property(lambda s: s.lib.studio_scroll(s.ptr), lambda s, v: s.lib.studio_set_scroll(s.ptr, v))
    error = property(lambda s: s.lib.studio_error(s.ptr).decode('utf-8', 'replace'))
    error_line = property(lambda s: s.lib.studio_error_line(s.ptr))
    status = property(lambda s: s.lib.studio_status(s.ptr).decode('utf-8', 'replace'))
    status_error = property(lambda s: s.lib.studio_status_error(s.ptr))
    title = property(lambda s: s.lib.studio_title(s.ptr).decode('utf-8', 'replace'))
    category = property(lambda s: s.lib.studio_category(s.ptr).decode('utf-8', 'replace'))
    calculated = property(lambda s: s.lib.studio_calculated(s.ptr))

    def usage(self):
        a = (ctypes.c_uint * 8)()
        self.lib.studio_usage(self.ptr, ctypes.byref(a))
        return list(a)


VIEW, BAND = 276, 46


def page_rgb(sheet, top=None, rows=VIEW):
    """RGB bytes (320 x rows) of the page from 'top' (default: current scroll)."""
    top = sheet.scroll if top is None else top
    out = bytearray()
    y = top
    while y < top + rows:
        n = min(BAND, top + rows - y)
        for p in sheet.render(y, n):
            out += bytes(((p >> 11) << 3 | p >> 13, (p >> 5 & 63) << 2 | (p >> 9 & 3), (p & 31) << 3 | (p & 31) >> 2))
        y += n
    return bytes(out)
