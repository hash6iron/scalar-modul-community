#!/usr/bin/env python3
"""SCALAR MODUL Studio — free editor for SCALAR calculation sheets (MODUL).

The preview runs the same sheet engine as the calculator (sheet.c), so what you
see is what the PicoCalc shows. Windows and Linux. MIT licence."""
import base64, ftplib, json, os, re, sys, zipfile, zlib
try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, simpledialog, ttk
except ImportError:      # --check works without a window system
    tk = None

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scalar_host as H

APP = 'SCALAR MODUL Studio'
VERSION = '1.0'
CONFIG = os.path.join(os.path.expanduser('~'), '.scalar_modul_studio.json')
SOURCE_MAX = 12288 - 2

T = {  # Spanish, English
    'file': ('Archivo', 'File'), 'new': ('Nueva hoja', 'New sheet'), 'open': ('Abrir…', 'Open…'),
    'save': ('Guardar', 'Save'), 'saveas': ('Guardar como…', 'Save as…'), 'zip': ('Exportar paquete ZIP…', 'Export ZIP package…'),
    'quit': ('Salir', 'Quit'), 'insert': ('Insertar', 'Insert'), 'tools': ('Herramientas', 'Tools'),
    'bmp': ('Convertir imagen a BMP de 16 colores…', 'Convert picture to 16-colour BMP…'),
    'folder': ('Validar una carpeta de hojas…', 'Check a folder of sheets…'),
    'ftp': ('Enviar a la SCALAR por Wi-Fi (FTP)…', 'Send to SCALAR over Wi-Fi (FTP)…'),
    'community': ('Módulos de la comunidad…', 'Community modules…'),
    'repo': ('Repositorio (URL o carpeta):', 'Repository (URL or folder):'), 'load': ('Cargar', 'Load'),
    'search': ('Buscar:', 'Search:'), 'lang': ('Idioma', 'Language'), 'cat': ('Categoría', 'Category'),
    'title': ('Título', 'Title'), 'author': ('Autor', 'Author'), 'openit': ('Abrir en el editor', 'Open in editor'),
    'download': ('Descargar a carpeta…', 'Download to folder…'), 'send': ('Enviar a la SCALAR…', 'Send to SCALAR…'),
    'count': ('{0} módulos', '{0} modules'), 'badsum': ('Suma de control incorrecta: {0}', 'Wrong checksum: {0}'),
    'got': ('Descargados {0} módulos en {1}', 'Downloaded {0} modules to {1}'),
    'view': ('Ver', 'View'), 'sheet_en': ('Hoja en inglés (textos del motor)', 'Sheet in English (engine texts)'),
    'ui_en': ('Interfaz en inglés', 'English interface'), 'zoom': ('Ampliación', 'Zoom'),
    'help': ('Ayuda', 'Help'), 'ref': ('Referencia de órdenes', 'Command reference'), 'about': ('Acerca de', 'About'),
    'calc': ('Calcular (F5)', 'Calculate (F5)'), 'reset': ('Restablecer', 'Reset'),
    'problems': ('Comprobación', 'Check'), 'ok': ('Hoja correcta', 'Sheet OK'),
    'line': ('Línea', 'Line'), 'usage': ('Uso: {0} de 12 288 bytes · {1}/120 elementos · {2}/16 campos · {3}/4 imágenes',
                                          'Use: {0} of 12,288 bytes · {1}/120 items · {2}/16 fields · {3}/4 pictures'),
    'nocalc': ('Al calcular con los valores iniciales: {0}', 'Calculating with the initial values: {0}'),
    'evalerr': ('No se pudo evaluar: {0}', 'Could not evaluate: {0}'),
    'cas': ('Las líneas CAS se calculan en la PicoCalc (instale sympy para verlas aquí).',
            'CAS lines are calculated on the PicoCalc (install sympy to see them here).'),
    'long_title': ('El título pasa de 47 bytes y se cortará.', 'The title is longer than 47 bytes and will be cut.'),
    'long_cat': ('La categoría pasa de 31 bytes y se cortará.', 'The category is longer than 31 bytes and will be cut.'),
    'big': ('La hoja pasa de 12 KB: la calculadora no la abrirá.', 'The sheet is over 12 KB: the calculator will not open it.'),
    'unsaved': ('Hay cambios sin guardar. ¿Guardarlos?', 'There are unsaved changes. Save them?'),
    'saved': ('Guardado: {0}', 'Saved: {0}'), 'needsave': ('Guarde antes la hoja.', 'Save the sheet first.'),
    'pillow': ('Para convertir imágenes hace falta Pillow (pip install pillow).', 'Converting pictures needs Pillow (pip install pillow).'),
    'width': ('Anchura en píxeles (máx. 304):', 'Width in pixels (max. 304):'),
    'ftp_host': ('Dirección IP de la SCALAR (FILE → FTP muestra la IP):', 'SCALAR IP address (FILE → FTP shows it):'),
    'ftp_user': ('Usuario FTP:', 'FTP user:'), 'ftp_pass': ('Contraseña FTP:', 'FTP password:'),
    'ftp_ok': ('Enviados {0} archivos a {1}. En la SCALAR: MODUL.', 'Sent {0} files to {1}. On the SCALAR: MODUL.'),
    'folder_res': ('{0} hojas, {1} con problemas.', '{0} sheets, {1} with problems.'),
    'hint': ('Haga clic en la pantalla y use el teclado como en la PicoCalc: ↑ ↓ Tab Enter F5 RePág AvPág',
             'Click the screen and type as on the PicoCalc: ↑ ↓ Tab Enter F5 PgUp PgDn'),
    'footer': ('ARR/ABA MOVER  ENTER SIGUE  F5 CALCULA  ESC SALE', 'UP/DN MOVE  ENTER NEXT  F5 CALCULATE  ESC EXIT'),
}

SNIPPETS = [  # (menu text ES, EN, text)
    ('Cabecera', 'Header', '#SCALAR-MODULE: 2\n#MODULE: Título\n#CATEGORY: Categoría\n'),
    ('H — título de sección', 'H — section heading', 'H Datos\n'),
    ('TEXT — párrafo', 'TEXT — paragraph', 'TEXT Texto; en resultados {expr} o {expr:4} insertan valores.\n'),
    ('BOX / OK / WARN — cuadros', 'BOX / OK / WARN — boxes', 'BOX Nota en un cuadro azul.\n'),
    ('FORMULA — fórmula centrada', 'FORMULA — centred formula', 'FORMULA P = V·I\n'),
    ('IMAGE — figura BMP 4 bits', 'IMAGE — 4-bit BMP picture', 'IMAGE img/figura.bmp\n'),
    ('LINE — separador', 'LINE — rule', 'LINE\n'),
    ('FIELD — campo numérico', 'FIELD — numeric field', 'FIELD R|Resistencia|ohm|100|0.001|1G\n'),
    ('CHOICE — lista de opciones', 'CHOICE — option list', 'CHOICE M|Material|1|Cobre=1.68e-8|Aluminio=2.65e-8\n'),
    ('BUTTON — calcular / restablecer', 'BUTTON — calculate / reset', 'BUTTON CALC|CALCULAR\nBUTTON RESET|RESTABLECER\n'),
    ('RESULTS — inicio de resultados', 'RESULTS — start of results', 'RESULTS\n'),
    ('LET — cálculo intermedio', 'LET — intermediate value', 'LET I|V/R\n'),
    ('CHECK — condición obligatoria', 'CHECK — required condition', 'CHECK R>0|La resistencia debe ser positiva\n'),
    ('OUT — resultado', 'OUT — result', 'OUT Corriente|I|A|4\n'),
    ('WARN ?cond — aviso condicional', 'WARN ?cond — conditional warning', 'WARN ?I>10|Corriente elevada: {I:3} A\n'),
    ('BARS — barras', 'BARS — bar chart', 'BARS Potencias|P1=V*I;P2=R*I^2\n'),
    ('TABLE — tabla en x', 'TABLE — table in x', 'TABLE Tabla|x;f(x)|0|10|6|f=x^2\n'),
    ('PLOT — gráfica en x', 'PLOT — graph in x', 'PLOT Curva|sin(x);cos(x)|0|2*pi|x|seno;coseno\n'),
    ('PLOTXY — curva paramétrica', 'PLOTXY — parametric curve', 'PLOTXY Lissajous|sin(3*x)|cos(2*x)|0|2*pi|x\n'),
    ('MARK — punto destacado', 'MARK — highlighted point', 'MARK 1|sin(1)|P\n'),
    ('FN — parte de una curva', 'FN — part of a curve', 'FN q|x^2/2\n'),
    ('STEP + SIM — simulación', 'STEP + SIM — simulation', 'LET v|0\nSTEP v|v+0.1*(1-v)\nSIM Carga|v|0.1|100|t (s)|v\n'),
    ('CAS — resultado simbólico', 'CAS — symbolic result', 'CAS Derivada|DERIV|x^3*sin(x)|x\n'),
    ('Fin de la hoja', 'End of sheet', '#END-MODULE\n'),
]

TEMPLATE = {False: """#SCALAR-MODULE: 2
#MODULE: Ley de Ohm
#CATEGORY: Electricidad
TEXT Corriente y potencia en una resistencia.
H Datos
FIELD V|Tensión|V|12|0|1k
FIELD R|Resistencia|ohm|4.7k|1m|1G
BUTTON CALC|CALCULAR
BUTTON RESET|RESTABLECER
RESULTS
LET I|V/R
H Resultados
OUT Corriente|I*1000|mA|4
OUT Potencia|V*I|W|4
WARN ?V*I>0.25|Supera 1/4 W: use una resistencia mayor.
PLOT Corriente (mA)|x/R*1000|0|2*V|V (V)|I
MARK V|I*1000|
#END-MODULE
""", True: """#SCALAR-MODULE: 2
#MODULE: Ohm's law
#CATEGORY: Electricity
TEXT Current and power in a resistor.
H Data
FIELD V|Voltage|V|12|0|1k
FIELD R|Resistance|ohm|4.7k|1m|1G
BUTTON CALC|CALCULATE
BUTTON RESET|RESET
RESULTS
LET I|V/R
H Results
OUT Current|I*1000|mA|4
OUT Power|V*I|W|4
WARN ?V*I>0.25|Over 1/4 W: use a larger resistor.
PLOT Current (mA)|x/R*1000|0|2*V|V (V)|I
MARK V|I*1000|
#END-MODULE
"""}

KEYS = {'Up': 0xB5, 'Down': 0xB6, 'Left': 0xB4, 'Right': 0xB7, 'Home': 0xD2, 'End': 0xD5, 'Delete': 0xD4,
        'BackSpace': 8, 'Tab': 9, 'Return': 13, 'KP_Enter': 13, 'F5': 0x85, 'Prior': 0x100 | 0xB5, 'Next': 0x100 | 0xB6}
WORDS = r'^\s*(#SCALAR-MODULE:|#MODULE:|#CATEGORY:|#END-MODULE|RESULTS|H|TEXT|BOX|WARN|OK|FORMULA|IMAGE|LINE|FIELD|CHOICE|BUTTON|LET|CHECK|OUT|CAS|PLOTXY|PLOT|MARK|BARS|TABLE|FN|STEP|SIM)\b'


def png(rgb, w, h):
    """Minimal PNG (Tk 8.6 reads it everywhere)."""
    raw = b''.join(b'\0' + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
    chunk = lambda t, d: len(d).to_bytes(4, 'big') + t + d + zlib.crc32(t + d).to_bytes(4, 'big')
    data = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', w.to_bytes(4, 'big') + h.to_bytes(4, 'big') + bytes((8, 2, 0, 0, 0))) + \
        chunk(b'IDAT', zlib.compress(raw, 1)) + chunk(b'IEND', b'')
    return base64.b64encode(data)


def text_ascii(s):
    return s.encode('ascii', 'replace').decode()


def check_source(source, directory, english=False):
    """All problems of a sheet: [(line or 0, message)], usage line, sheet."""
    tr = lambda k: T[k][1 if english else 0]
    out = []
    size = len(source.encode('utf-8'))
    if size > SOURCE_MAX:
        out.append((0, tr('big')))
    s = H.Sheet()
    if not s.open(source, directory, english):
        out.append((s.error_line, s.error))
        return out, '', s
    for line_no, line in enumerate(source.splitlines(), 1):
        if line.startswith('#MODULE:') and len(line[8:].strip().encode()) > 47:
            out.append((line_no, tr('long_title')))
        if line.startswith('#CATEGORY:') and len(line[10:].strip().encode()) > 31:
            out.append((line_no, tr('long_cat')))
    u = s.usage()
    usage = tr('usage').format(size, u[0], u[2], u[4])
    s.log.clear()
    if not s.calculate() or s.status_error:
        out.append((0, tr('nocalc').format(s.status or '?')))
        for l in s.log[-3:]:
            out.append((0, tr('evalerr').format(l)))
    if s.cas_used:
        try:
            import sympy  # noqa
        except ImportError:
            out.append((0, tr('cas')))
    # reopen so the preview starts clean
    s2 = H.Sheet()
    s2.open(source, directory, english)
    return out, usage, s2


class Studio(tk.Tk if tk else object):
    def __init__(self, path=None):
        super().__init__()
        self.cfg = {'repo': DEFAULT_REPO, 'ui_en': False, 'sheet_en': False, 'zoom': 2, 'ftp_host': '', 'ftp_user': '', 'ftp_port': 21}
        try:
            self.cfg.update(json.load(open(CONFIG, encoding='utf-8')))
        except (OSError, ValueError):
            pass
        self.path, self.dirty, self.sheet, self.job = None, False, None, None
        self.geometry('1280x820')
        self.build()
        if path:
            self.load(path)
        else:
            self.new()
        self.protocol('WM_DELETE_WINDOW', self.quit_app)

    def tr(self, k):
        return T[k][1 if self.cfg['ui_en'] else 0]

    # ------------------------------------------------------------ layout
    def build(self):
        for w in self.winfo_children():
            w.destroy()
        m = tk.Menu(self)
        f = tk.Menu(m, tearoff=0)
        f.add_command(label=self.tr('new'), command=self.new, accelerator='Ctrl+N')
        f.add_command(label=self.tr('open'), command=self.open_dialog, accelerator='Ctrl+O')
        f.add_command(label=self.tr('save'), command=self.save, accelerator='Ctrl+S')
        f.add_command(label=self.tr('saveas'), command=self.save_as)
        f.add_command(label=self.tr('zip'), command=self.export_zip)
        f.add_separator()
        f.add_command(label=self.tr('quit'), command=self.quit_app)
        m.add_cascade(label=self.tr('file'), menu=f)
        ins = tk.Menu(m, tearoff=0)
        for es, en, text in SNIPPETS:
            ins.add_command(label=en if self.cfg['ui_en'] else es, command=lambda t=text: self.insert(t))
        m.add_cascade(label=self.tr('insert'), menu=ins)
        tl = tk.Menu(m, tearoff=0)
        tl.add_command(label=self.tr('bmp'), command=self.convert_picture)
        tl.add_command(label=self.tr('folder'), command=self.check_folder)
        tl.add_command(label=self.tr('ftp'), command=self.send_ftp)
        tl.add_separator()
        tl.add_command(label=self.tr('community'), command=lambda: Community(self))
        m.add_cascade(label=self.tr('tools'), menu=tl)
        v = tk.Menu(m, tearoff=0)
        self.v_sheet_en = tk.BooleanVar(value=self.cfg['sheet_en'])
        self.v_ui_en = tk.BooleanVar(value=self.cfg['ui_en'])
        v.add_checkbutton(label=self.tr('sheet_en'), variable=self.v_sheet_en, command=self.toggle_sheet_en)
        v.add_checkbutton(label=self.tr('ui_en'), variable=self.v_ui_en, command=self.toggle_ui)
        z = tk.Menu(v, tearoff=0)
        for k in (1, 2, 3):
            z.add_command(label='%d×' % k, command=lambda k=k: self.set_zoom(k))
        v.add_cascade(label=self.tr('zoom'), menu=z)
        m.add_cascade(label=self.tr('view'), menu=v)
        hm = tk.Menu(m, tearoff=0)
        hm.add_command(label=self.tr('ref'), command=self.reference)
        hm.add_command(label=self.tr('about'), command=lambda: messagebox.showinfo(APP, '%s %s\nhttps://github.com/ (SCALAR)\nMIT' % (APP, VERSION)))
        m.add_cascade(label=self.tr('help'), menu=hm)
        self.config(menu=m)

        pane = ttk.PanedWindow(self, orient='horizontal')
        pane.pack(fill='both', expand=True)
        left = ttk.Frame(pane)
        pane.add(left, weight=1)
        edit = ttk.Frame(left)
        edit.pack(fill='both', expand=True)
        self.gutter = tk.Text(edit, width=5, padx=4, takefocus=0, border=0, background='#eeeeee', foreground='#888888',
                              state='disabled', font=('Consolas', 11) if os.name == 'nt' else ('DejaVu Sans Mono', 10))
        self.gutter.pack(side='left', fill='y')
        self.text = tk.Text(edit, undo=True, wrap='none', font=self.gutter['font'])
        ys = ttk.Scrollbar(edit, command=self.yview)
        self.text.configure(yscrollcommand=lambda a, b: (ys.set(a, b), self.gutter.yview_moveto(a)))
        ys.pack(side='right', fill='y')
        self.text.pack(side='left', fill='both', expand=True)
        self.text.tag_configure('cmd', foreground='#0b62c4')
        self.text.tag_configure('meta', foreground='#8a3ab9')
        self.text.tag_configure('sep', foreground='#c0392b')
        self.text.tag_configure('err', background='#ffd6d6')
        self.text.bind('<<Modified>>', self.on_modified)
        for key, fn in (('<Control-n>', self.new), ('<Control-o>', self.open_dialog), ('<Control-s>', self.save)):
            self.bind(key, lambda e, fn=fn: (fn(), 'break')[1])
        lf = ttk.LabelFrame(left, text=self.tr('problems'))
        lf.pack(fill='x')
        self.problems = tk.Listbox(lf, height=6)
        self.problems.pack(fill='x')
        self.problems.bind('<<ListboxSelect>>', self.goto_problem)
        self.usage = ttk.Label(lf, text='')
        self.usage.pack(fill='x')

        right = ttk.Frame(pane)
        pane.add(right, weight=0)
        z = self.cfg['zoom']
        self.canvas = tk.Canvas(right, width=320 * z, height=320 * z, background='black', highlightthickness=2,
                                highlightcolor='#2b8a3e', takefocus=1)
        self.canvas.pack(padx=8, pady=8)
        self.canvas.bind('<Button-1>', lambda e: self.canvas.focus_set())
        self.canvas.bind('<Key>', self.on_key)
        self.canvas.bind('<MouseWheel>', lambda e: self.scroll_by(-40 if e.delta > 0 else 40))
        self.canvas.bind('<Button-4>', lambda e: self.scroll_by(-40))
        self.canvas.bind('<Button-5>', lambda e: self.scroll_by(40))
        b = ttk.Frame(right)
        b.pack()
        ttk.Button(b, text=self.tr('calc'), command=lambda: self.press(0x85)).pack(side='left', padx=4)
        ttk.Button(b, text=self.tr('reset'), command=self.refresh).pack(side='left', padx=4)
        ttk.Label(right, text=self.tr('hint'), wraplength=320 * z, foreground='#555').pack(pady=4)
        self.photo = None

    def yview(self, *a):
        self.text.yview(*a)
        self.gutter.yview(*a)

    # ------------------------------------------------------------ files
    def set_text(self, s):
        self.text.delete('1.0', 'end')
        self.text.insert('1.0', s)
        self.text.edit_reset()
        self.text.edit_modified(False)
        self.dirty = False
        self.schedule(10)

    def new(self):
        if not self.confirm_discard():
            return
        self.path = None
        self.set_text(TEMPLATE[self.cfg['sheet_en']])
        self.update_title()

    def open_dialog(self):
        if not self.confirm_discard():
            return
        p = filedialog.askopenfilename(filetypes=[('SCALAR', '*.scalar'), ('*', '*')])
        if p:
            self.load(p)

    def load(self, p):
        with open(p, encoding='utf-8', errors='replace', newline='') as fh:
            self.set_text(fh.read().replace('\r\n', '\n'))
        self.path = p
        self.update_title()

    def save(self):
        if not self.path:
            return self.save_as()
        with open(self.path, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(self.source())
        self.dirty = False
        self.update_title()
        return True

    def save_as(self):
        p = filedialog.asksaveasfilename(defaultextension='.scalar', filetypes=[('SCALAR', '*.scalar')])
        if not p:
            return False
        self.path = p
        return self.save()

    def confirm_discard(self):
        if not self.dirty:
            return True
        r = messagebox.askyesnocancel(APP, self.tr('unsaved'))
        return r is not None and (not r or bool(self.save()))

    def quit_app(self):
        if self.confirm_discard():
            self.save_cfg()
            self.destroy()

    def save_cfg(self):
        try:
            json.dump(self.cfg, open(CONFIG, 'w', encoding='utf-8'))
        except OSError:
            pass

    def update_title(self):
        self.title('%s%s — %s' % ('*' if self.dirty else '', os.path.basename(self.path) if self.path else 'sin título', APP))

    def source(self):
        return self.text.get('1.0', 'end-1c')

    def directory(self):
        return os.path.dirname(self.path) if self.path else os.getcwd()

    def pictures(self, source):
        return [l.split(None, 1)[1].split('|')[0].strip() for l in source.splitlines()
                if l.strip().startswith('IMAGE ') and len(l.split(None, 1)) > 1]

    def export_zip(self):
        if not self.path and not self.save_as():
            return
        p = filedialog.asksaveasfilename(defaultextension='.zip', filetypes=[('ZIP', '*.zip')],
                                         initialfile=os.path.splitext(os.path.basename(self.path))[0] + '.zip')
        if not p:
            return
        with zipfile.ZipFile(p, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr(os.path.basename(self.path), self.source().encode('utf-8'))
            for img in self.pictures(self.source()):
                f = os.path.join(self.directory(), img)
                if os.path.exists(f):
                    z.write(f, img)
        messagebox.showinfo(APP, self.tr('saved').format(p))

    # ------------------------------------------------------------ editing
    def insert(self, t):
        self.text.insert('insert linestart', t)
        self.text.focus_set()

    def on_modified(self, _=None):
        if self.text.edit_modified():
            self.text.edit_modified(False)
            self.dirty = True
            self.update_title()
            self.schedule(450)

    def schedule(self, ms):
        if self.job:
            self.after_cancel(self.job)
        self.job = self.after(ms, self.refresh)

    def highlight(self, src):
        for tag in ('cmd', 'meta', 'sep', 'err'):
            self.text.tag_remove(tag, '1.0', 'end')
        for i, line in enumerate(src.splitlines(), 1):
            mm = re.match(WORDS, line)
            if mm:
                tag = 'meta' if line.lstrip().startswith('#') else 'sep' if mm.group(1) == 'RESULTS' else 'cmd'
                self.text.tag_add(tag, '%d.%d' % (i, mm.start(1)), '%d.%d' % (i, mm.end(1)))
        n = src.count('\n') + 1
        self.gutter.configure(state='normal')
        self.gutter.delete('1.0', 'end')
        self.gutter.insert('1.0', '\n'.join(str(i) for i in range(1, n + 1)))
        self.gutter.configure(state='disabled')

    def refresh(self):
        self.job = None
        src = self.source()
        self.highlight(src)
        en = self.cfg['sheet_en']
        problems, usage, sheet = check_source(src, self.directory(), en)
        self.problem_lines = []
        self.problems.delete(0, 'end')
        if not problems:
            self.problems.insert('end', '✔ ' + self.tr('ok'))
            self.problem_lines.append(0)
        for line, msg in problems:
            self.problems.insert('end', ('%s %d: %s' % (self.tr('line'), line, msg)) if line else msg)
            self.problem_lines.append(line)
            if line:
                self.text.tag_add('err', '%d.0' % line, '%d.end' % line)
        self.usage.configure(text=usage)
        self.sheet = sheet if sheet.title or not sheet.error else None
        self.ok = not sheet.error
        self.draw()

    def goto_problem(self, _=None):
        sel = self.problems.curselection()
        if sel and self.problem_lines[sel[0]]:
            ln = self.problem_lines[sel[0]]
            self.text.see('%d.0' % ln)
            self.text.mark_set('insert', '%d.0' % ln)
            self.text.focus_set()

    # ------------------------------------------------------------ preview
    def draw(self):
        z = self.cfg['zoom']
        c = self.canvas
        c.delete('all')
        bar = bytes((16, 24, 32)) * 320
        top = bytes((0, 0, 0)) * 320
        rows = bytearray()
        title = ''
        status, status_err = '', False
        if self.sheet is not None and self.ok:
            page = H.page_rgb(self.sheet)
            title = self.sheet.title
            status, status_err = self.sheet.status, self.sheet.status_error
            rows = bytearray(bar * 18 + top * 2) + page + bar * 24
        else:
            rows = bytearray(bar * 18 + top * 302)
        self.photo = tk.PhotoImage(data=png(bytes(rows), 320, 320), format='png')
        if z > 1:
            self.photo = self.photo.zoom(z, z)
        c.create_image(0, 0, image=self.photo, anchor='nw')
        font = ('DejaVu Sans Mono', 6 * z) if os.name != 'nt' else ('Consolas', 5 * z)
        c.create_text(6 * z, 9 * z, text='SCALAR · MODUL  ' + title, anchor='w', fill='#d0e6ff', font=font)
        if self.sheet is None or not self.ok:
            err = self.sheet.error if self.sheet else ''
            c.create_text(160 * z, 150 * z, text=err, fill='#ff9f43', font=font, width=300 * z)
        foot = status or T['footer'][1 if self.cfg['sheet_en'] else 0]
        c.create_text(8 * z, 309 * z, text=foot[:51], anchor='w', fill='#ff9f43' if status and status_err else '#8899aa', font=font)
        if self.sheet is not None and self.ok and self.sheet.height > H.VIEW:
            h, s = self.sheet.height, self.sheet.scroll
            y0 = 20 + s * H.VIEW // h
            y1 = 20 + (s + H.VIEW) * H.VIEW // h
            c.create_rectangle(317 * z, y0 * z, 319 * z, y1 * z, fill='#5a7088', outline='')

    def press(self, code):
        if self.sheet is None or not self.ok:
            return
        self.sheet.key(code)
        self.draw()

    def on_key(self, e):
        if e.keysym in KEYS:
            code = KEYS[e.keysym]
            if e.keysym == 'Tab' and e.state & 1:
                code = 0x109
            self.press(code)
            return 'break'
        if e.char and 32 <= ord(e.char) < 127:
            self.press(ord(e.char))
            return 'break'

    def scroll_by(self, d):
        if self.sheet is None or not self.ok:
            return
        top = max(0, min(self.sheet.height - H.VIEW, self.sheet.scroll + d))
        self.sheet.scroll = max(0, top)
        self.draw()

    # ------------------------------------------------------------ view options
    def toggle_sheet_en(self):
        self.cfg['sheet_en'] = self.v_sheet_en.get()
        self.refresh()

    def toggle_ui(self):
        self.cfg['ui_en'] = self.v_ui_en.get()
        src, dirty = self.source(), self.dirty
        self.build()
        self.set_text(src)
        self.dirty = dirty
        self.update_title()

    def set_zoom(self, k):
        self.cfg['zoom'] = k
        self.toggle_ui()

    # ------------------------------------------------------------ tools
    def convert_picture(self):
        try:
            from PIL import Image
        except ImportError:
            return messagebox.showerror(APP, self.tr('pillow'))
        p = filedialog.askopenfilename(filetypes=[('Images', '*.png *.jpg *.jpeg *.bmp *.gif'), ('*', '*')])
        if not p:
            return
        im = Image.open(p).convert('RGB')
        w = simpledialog.askinteger(APP, self.tr('width'), initialvalue=min(304, im.width), minvalue=8, maxvalue=304)
        if not w:
            return
        h = max(1, round(im.height * w / im.width))
        im = im.resize((w, h), Image.LANCZOS).quantize(16, dither=getattr(Image, 'Dither', Image).FLOYDSTEINBERG)
        out = filedialog.asksaveasfilename(defaultextension='.bmp', initialdir=os.path.join(self.directory(), 'img'),
                                           initialfile=os.path.splitext(os.path.basename(p))[0][:20] + '.bmp',
                                           filetypes=[('BMP', '*.bmp')])
        if not out:
            return
        write_bmp4(out, im)
        rel = os.path.relpath(out, self.directory()).replace(os.sep, '/')
        if not rel.startswith('..'):
            self.insert('IMAGE %s\n' % rel)
        messagebox.showinfo(APP, self.tr('saved').format(out))

    def check_folder(self):
        d = filedialog.askdirectory()
        if not d:
            return
        lines, bad, n = [], 0, 0
        for name in sorted(os.listdir(d)):
            if not name.lower().endswith('.scalar'):
                continue
            n += 1
            src = open(os.path.join(d, name), encoding='utf-8', errors='replace').read()
            probs, _, _ = check_source(src, d, self.cfg['sheet_en'])
            probs = [p for p in probs if p[1] != self.tr('cas')]
            if probs:
                bad += 1
                lines += ['%s — %s' % (name, ('%s %d: %s' % (self.tr('line'), l, m)) if l else m) for l, m in probs]
        Report(self, self.tr('folder_res').format(n, bad), '\n'.join(lines) or '✔')

    def ask_ftp(self):
        host = simpledialog.askstring(APP, self.tr('ftp_host'), initialvalue=self.cfg['ftp_host'])
        if not host:
            return None
        user = simpledialog.askstring(APP, self.tr('ftp_user'), initialvalue=self.cfg['ftp_user'])
        if user is None:
            return None
        pw = simpledialog.askstring(APP, self.tr('ftp_pass'), show='*')
        if pw is None:
            return None
        self.cfg.update(ftp_host=host, ftp_user=user)
        port = 21
        if ':' in host:
            host, port = host.rsplit(':', 1)
            port = int(port)
        return host, port, user, pw

    def send_ftp(self):
        if not self.path:
            return messagebox.showwarning(APP, self.tr('needsave'))
        self.save()
        a = self.ask_ftp()
        if not a:
            return
        try:
            n = upload(*a, [(self.path, os.path.basename(self.path))] +
                       [(os.path.join(self.directory(), i), i) for i in self.pictures(self.source())])
            messagebox.showinfo(APP, self.tr('ftp_ok').format(n, a[0]))
        except (OSError, ftplib.Error) as exc:
            messagebox.showerror(APP, str(exc))

    def reference(self):
        rows = ['%-34s %s' % ((en if self.cfg['ui_en'] else es), text.strip().replace('\n', '  ⏎  ')) for es, en, text in SNIPPETS]
        Report(self, self.tr('ref'), '\n'.join(rows) + '\n\n' + REFERENCE[1 if self.cfg['ui_en'] else 0])


REFERENCE = ("""Expresiones: + - * / ^, sqrt sin cos tan asin acos atan sinh cosh tanh exp ln log log2 abs floor ceil round
min(a,b) max(a,b) u(t) (escalón), pi, e. Numéricas: INTEG(f,a,b), BISECT(f,a,b) con x como variable.
Números con prefijo: 4.7k 10M 2.2u 100n 1G. Condiciones: < > <= >= = !=.
Los campos y las variables distinguen mayúsculas. x está reservada a las gráficas, tablas y simulaciones.
Archivo en la SD: /scalar/modules/nombre.scalar; figuras en /scalar/modules/img/ (BMP de 4 bits, hasta 304 px).
Límites: 12 KB, 120 elementos, 16 campos, 4 imágenes, 3 gráficas.""",
             """Expressions: + - * / ^, sqrt sin cos tan asin acos atan sinh cosh tanh exp ln log log2 abs floor ceil round
min(a,b) max(a,b) u(t) (step), pi, e. Numeric: INTEG(f,a,b), BISECT(f,a,b) with x as the variable.
Numbers with prefix: 4.7k 10M 2.2u 100n 1G. Conditions: < > <= >= = !=.
Fields and variables are case-sensitive. x is reserved for graphs, tables and simulations.
File on the SD: /scalar/modules/name.scalar; pictures in /scalar/modules/img/ (4-bit BMP, up to 304 px).
Limits: 12 KB, 120 items, 16 fields, 4 pictures, 3 graphs.""")


class Report(tk.Toplevel if tk else object):
    def __init__(self, master, title, body):
        super().__init__(master)
        self.title(title)
        t = tk.Text(self, width=110, height=30, wrap='word')
        t.insert('1.0', body)
        t.configure(state='disabled')
        t.pack(fill='both', expand=True)


def write_bmp4(path, im):
    """16-colour BMP with a 40-byte header, as the calculator reads it."""
    w, h = im.size
    pal = (im.getpalette() or [])[:48]
    pal += [0] * (48 - len(pal))
    stride = ((w + 7) // 8) * 4
    px = im.load()
    rows = bytearray()
    for y in range(h - 1, -1, -1):
        r = bytearray(stride)
        for x in range(w):
            v = px[x, y] & 15
            r[x // 2] |= v << 4 if x % 2 == 0 else v
        rows += r
    colors = b''.join(bytes((pal[i * 3 + 2], pal[i * 3 + 1], pal[i * 3], 0)) for i in range(16))
    offset = 14 + 40 + 64
    head = b'BM' + (offset + len(rows)).to_bytes(4, 'little') + b'\0\0\0\0' + offset.to_bytes(4, 'little')
    dib = (40).to_bytes(4, 'little') + w.to_bytes(4, 'little') + h.to_bytes(4, 'little') + (1).to_bytes(2, 'little') + \
        (4).to_bytes(2, 'little') + b'\0' * 4 + len(rows).to_bytes(4, 'little') + (2835).to_bytes(4, 'little') * 2 + \
        (16).to_bytes(4, 'little') + (0).to_bytes(4, 'little')
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'wb') as fh:
        fh.write(head + dib + colors + rows)


def upload(host, port, user, password, files, remote='/scalar/modules'):
    """files: [(local path, path relative to /scalar/modules)]."""
    ftp = ftplib.FTP()
    ftp.connect(host, port, timeout=15)
    ftp.login(user, password)
    ftp.set_pasv(True)

    def cd_make(path):
        ftp.cwd('/')
        for part in [p for p in path.split('/') if p]:
            try:
                ftp.cwd(part)
            except ftplib.error_perm:
                ftp.mkd(part)
                ftp.cwd(part)
    n = 0
    for local, rel in files:
        if not os.path.exists(local):
            continue
        folder, name = os.path.split(rel.replace('\\', '/'))
        cd_make(remote + '/' + folder)
        with open(local, 'rb') as fh:
            ftp.storbinary('STOR ' + name, fh)
        n += 1
    ftp.quit()
    return n


DEFAULT_REPO = 'https://raw.githubusercontent.com/hash6iron/scalar-modul-community/main/'


def repo_read(base, rel):
    """Bytes of a file of the repository (URL or local folder)."""
    if re.match(r'https?://', base):
        import urllib.request
        url = base.rstrip('/') + '/' + rel
        with urllib.request.urlopen(url, timeout=20) as r:
            return r.read()
    with open(os.path.join(base, *rel.split('/')), 'rb') as fh:
        return fh.read()


def repo_fetch(base, entries, folder):
    """Downloads sheets and pictures to folder (sheet.scalar, img/x.bmp), checking SHA-256."""
    import hashlib
    done = []
    for e in entries:
        for item, rel in [(e, e['name'])] + [(i, i['name']) for i in e.get('images', [])]:
            data = repo_read(base, item['path'])
            if hashlib.sha256(data).hexdigest() != item['sha256']:
                raise ValueError(item['path'])
            out = os.path.join(folder, *rel.split('/'))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, 'wb') as fh:
                fh.write(data)
            done.append((out, rel))
    return done


class Community(tk.Toplevel if tk else object):
    def __init__(self, app):
        super().__init__(app)
        self.app, self.tr, self.entries = app, app.tr, []
        self.title(app.tr('community'))
        self.geometry('900x560')
        top = ttk.Frame(self)
        top.pack(fill='x', padx=6, pady=6)
        ttk.Label(top, text=self.tr('repo')).pack(side='left')
        self.url = tk.StringVar(value=app.cfg.get('repo', DEFAULT_REPO))
        ttk.Entry(top, textvariable=self.url, width=70).pack(side='left', fill='x', expand=True, padx=4)
        ttk.Button(top, text=self.tr('load'), command=self.load).pack(side='left')
        bar = ttk.Frame(self)
        bar.pack(fill='x', padx=6)
        ttk.Label(bar, text=self.tr('search')).pack(side='left')
        self.q = tk.StringVar()
        self.q.trace_add('write', lambda *a: self.fill())
        ttk.Entry(bar, textvariable=self.q, width=30).pack(side='left', padx=4)
        self.lang = tk.StringVar(value='en' if app.cfg['ui_en'] else 'es')
        for l in ('es', 'en', '*'):
            ttk.Radiobutton(bar, text=l, value=l, variable=self.lang, command=self.fill).pack(side='left')
        self.count = ttk.Label(bar, text='')
        self.count.pack(side='right')
        cols = ('lang', 'cat', 'title', 'author')
        self.tree = ttk.Treeview(self, columns=cols, show='headings', selectmode='extended')
        for c, w in zip(cols, (50, 220, 420, 150)):
            self.tree.heading(c, text=self.tr(c))
            self.tree.column(c, width=w, stretch=c == 'title')
        self.tree.pack(fill='both', expand=True, padx=6, pady=4)
        self.tree.bind('<Double-1>', lambda e: self.open_one())
        b = ttk.Frame(self)
        b.pack(pady=6)
        ttk.Button(b, text=self.tr('openit'), command=self.open_one).pack(side='left', padx=4)
        ttk.Button(b, text=self.tr('download'), command=self.download).pack(side='left', padx=4)
        ttk.Button(b, text=self.tr('send'), command=self.send).pack(side='left', padx=4)
        self.load()

    def load(self):
        base = self.url.get().strip()
        try:
            self.entries = json.loads(repo_read(base, 'index.json').decode('utf-8'))['modules']
            self.app.cfg['repo'] = base
        except Exception as exc:  # network, missing file, bad JSON
            self.entries = []
            messagebox.showerror(APP, '%s\n%s' % (base, exc), parent=self)
        self.fill()

    def fill(self):
        self.tree.delete(*self.tree.get_children())
        q, lang, n = self.q.get().lower(), self.lang.get(), 0
        for i, e in enumerate(self.entries):
            if lang != '*' and e['lang'] != lang:
                continue
            if q and q not in (e['title'] + ' ' + e['category'] + ' ' + e.get('author', '')).lower():
                continue
            self.tree.insert('', 'end', iid=str(i), values=(e['lang'], e['category'], e['title'], e.get('author', '')))
            n += 1
        self.count.configure(text=self.tr('count').format(n))

    def selected(self):
        return [self.entries[int(i)] for i in self.tree.selection()]

    def fetch(self, folder):
        try:
            return repo_fetch(self.url.get().strip(), self.selected(), folder)
        except ValueError as exc:
            messagebox.showerror(APP, self.tr('badsum').format(exc), parent=self)
        except Exception as exc:
            messagebox.showerror(APP, str(exc), parent=self)

    def open_one(self):
        sel = self.selected()[:1]
        if not sel or not self.app.confirm_discard():
            return
        import tempfile
        folder = tempfile.mkdtemp(prefix='scalar_')
        self.tree.selection_set(self.tree.selection()[:1])
        got = self.fetch(folder)
        if got:
            self.app.load(got[0][0])

    def download(self):
        if not self.selected():
            return
        folder = filedialog.askdirectory(parent=self)
        if folder:
            got = self.fetch(folder)
            if got:
                messagebox.showinfo(APP, self.tr('got').format(len(self.selected()), folder), parent=self)

    def send(self):
        if not self.selected():
            return
        a = self.app.ask_ftp()
        if not a:
            return
        import tempfile
        got = self.fetch(tempfile.mkdtemp(prefix='scalar_'))
        if got:
            try:
                n = upload(*a, got)
                messagebox.showinfo(APP, self.app.tr('ftp_ok').format(n, a[0]), parent=self)
            except (OSError, ftplib.Error) as exc:
                messagebox.showerror(APP, str(exc), parent=self)


def cli(argv):
    """modul_studio.py --check FILE...  (no window; exit code 1 on problems)"""
    bad = 0
    english = '--en' in argv
    for p in [a for a in argv if not a.startswith('--')]:
        src = open(p, encoding='utf-8', errors='replace').read()
        probs, usage, _ = check_source(src, os.path.dirname(os.path.abspath(p)), english)
        probs = [q for q in probs if q[1] not in (T['cas'][0], T['cas'][1])]
        print('%s: %s' % (p, 'OK' if not probs else 'ERROR'))
        for l, m in probs:
            print('   %s%s' % ('line %d: ' % l if l else '', m))
        bad += bool(probs)
    return 1 if bad else 0


if __name__ == '__main__':
    if '--check' in sys.argv:
        sys.exit(cli(sys.argv[1:]))
    Studio(sys.argv[1] if len(sys.argv) > 1 else None).mainloop()
