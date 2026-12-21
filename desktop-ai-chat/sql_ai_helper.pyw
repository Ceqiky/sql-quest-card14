import ctypes
import json
import os
import re
import threading
import urllib.request
import tkinter as tk

# Razor-sharp Windows HiDPI rendering matching SSMS 22
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OLLAMA_URL = "http://127.0.0.1:11434"
MODELS = [
    ("Fast (1.5b)", "qwen2.5-coder:1.5b"),
    ("Smart (3b)",  "qwen2.5-coder:3b"),
]
DEFAULT_MODEL_IDX = 1  # Start on Smart (3b); switch to Fast (1.5b) anytime
# Turbo mode tuned for ASUS Vivobook S 16 (Intel Core i7-13620H: 6 P-cores, 16 GB RAM)
OLLAMA_OPTIONS = {
    "temperature": 0.1,
    "num_thread": 6,     # 6 physical P-cores
    "num_ctx": 1024,     # Minimal context = instant prefill
    "num_batch": 512,
    "num_predict": 140,  # Pure SQL only (2-3x faster!)
}
KEEP_ALIVE = "30m"

CARDS = {
    1: ("№1 Библиотека", "БД: Библиотека\n- Студенты (ID_студента, Фамилия, Имя, Группа, Курс)\n- Книги (ID_книги, Название, Автор, Жанр, Год_издания, Количество_экз)\n- Выдачи (ID_выдачи, ID_студента, ID_книги, Дата_выдачи, Дата_возврата)"),
    2: ("№2 Страхование", "БД: Страхование\n- Виды_страховок (ID_вида, Название, Тариф_процент, Срок_мес)\n- Клиенты (ID_клиента, Фамилия, Имя, Город, Год_рождения, Телефон)\n- Договоры (ID_договора, ID_клиента, ID_вида, Дата_заключения, Страховая_сумма, Агент)"),
    3: ("№3 Недвижимость", "БД: Недвижимость\n- Объекты (ID_объекта, Тип, Район, Адрес, Площадь, Комнаты, Цена)\n- Клиенты (ID_клиента, Фамилия, Имя, Телефон)\n- Продажи (ID_продажи, ID_объекта, ID_клиента, Дата_продажи, Цена_продажи, Риелтор)"),
    4: ("№4 ГИБДД", "БД: ГИБДД\n- Водители (ID_водителя, Фамилия, Имя, Дата_рождения, Год_получения_прав, Город)\n- Автомобили (ID_автомобиля, ID_водителя, Марка, Модель, Госномер, Год_выпуска, Цвет)\n- Штрафы (ID_штрафа, ID_автомобиля, Дата_нарушения, Нарушение, Сумма, Дата_оплаты)"),
    5: ("№5 Деканат ВУЗа", "БД: Деканат\n- Студенты (ID_студента, Фамилия, Имя, Группа, Курс, Стипендия)\n- Предметы (ID_предмета, Название, Преподаватель, Часы)\n- Сессия (ID_записи, ID_студента, ID_предмета, Дата_экзамена, Оценка)"),
    6: ("№6 Отдел кадров", "БД: Кадры\n- Отделы (ID_отдела, Название, Тип, Корпус)\n- Штатное_расписание (ID_должности, Должность, Категория, Оклад)\n- Сотрудники (ID_сотрудника, Фамилия, Имя, Отчество, ID_отдела, ID_должности, Дата_приема)"),
    7: ("№7 Автосалон", "БД: Автосалон\n- Автомобили (ID_автомобиля, Марка, Модель, Год_выпуска, Пробег_км, Цвет, Цена_покупки)\n- Клиенты (ID_клиента, Фамилия, Имя, Город, Email)\n- Продажи (ID_продажи, ID_автомобиля, ID_клиента, Дата_продажи, Цена_продажи, Способ_оплаты)"),
    8: ("№8 Гостиница", "БД: Гостиница\n- Номера (ID_номера, Тип, Этаж, Мест, Цена_сутки)\n- Клиенты (ID_клиента, Фамилия, Имя, Город)\n- Счета (ID_счета, ID_клиента, ID_номера, Дата_заезда, Дата_выезда)"),
    9: ("№9 Квартплата ТСЖ", "БД: ТСЖ\n- Жильцы (ID_жильца, Фамилия, Имя, Квартира, Площадь, Проживает_человек)\n- Тарифы (ID_тарифа, Услуга, Единица, Цена_за_единицу)\n- Оплаты (ID_оплаты, ID_жильца, ID_тарифа, Дата_оплаты, Объем, Сумма)"),
    10: ("№10 ЖД кассы", "БД: ЖД_кассы\n- Направления (ID_направления, Станция_отправления, Станция_назначения, Расстояние_км, Номер_поезда, Время_в_пути_ч)\n- Пассажиры (ID_пассажира, Фамилия, Имя, ИИН, Год_рождения)\n- Продажи (ID_билета, ID_пассажира, ID_направления, Дата_поездки, Тип_вагона, Вагон, Место, Цена)"),
    11: ("№11 Авиаперевозки", "БД: Авиаперевозки\n- Самолеты (ID_самолета, Модель, Производитель, Мест, Год_выпуска)\n- Рейсы (ID_рейса, Номер_рейса, Откуда, Куда, ID_самолета, Дата_вылета, Время_в_пути_мин)\n- Продажи (ID_билета, ID_рейса, Фамилия, Имя, Класс, Цена, Багаж_кг)"),
    12: ("№12 Музей", "БД: Музей\n- Авторы (ID_автора, Фамилия, Имя, Страна, Год_рождения, Год_смерти)\n- Экспозиции (ID_экспозиции, Название, Зал, Дата_открытия)\n- Экспонаты (ID_экспоната, Название, ID_автора, ID_экспозиции, Вид, Год_создания, Стоимость)"),
    13: ("№13 Спорткомплексы", "БД: Спорткомплексы\n- Спортсмены (ID_спортсмена, Фамилия, Имя, Год_рождения, Вид_спорта, Разряд)\n- Соревнования (ID_соревнования, Название, Комплекс, Дата, Вид_спорта)\n- Результаты (ID_результата, ID_спортсмена, ID_соревнования, Место, Очки)"),
    14: ("№14 Сессия", "БД: Сессия (Карточка №14)\n- Студенты (ID_студента, Фамилия, Имя, Группа, Специальность, Форма_обучения)\n  Форма_обучения: N'Грант' / N'Платное'; Специальность: N'Информатика' / N'Экономика'; Группа: N'ИТ-21', N'ИТ-22', N'ЭК-21', N'ЭК-22'.\n- Предметы (ID_предмета, Название, Преподаватель, Форма_контроля, Кредиты)\n  Форма_контроля: N'Экзамен' / N'Зачет'.\n- Оценки (ID_оценки, ID_студента, ID_предмета, Дата, Балл)"),
    15: ("№15 Турагентство", "БД: Турагентство\n- Туры (ID_тура, Страна, Город, Отель, Звезд, Дней, Цена)\n- Клиенты (ID_клиента, Фамилия, Имя, Телефон, Город)\n- Продажи (ID_продажи, ID_тура, ID_клиента, Дата_продажи, Человек, Скидка_процент)"),
    16: ("№16 Аптека", "БД: Аптека\n- Поставщики (ID_поставщика, Название, Город, Телефон)\n- Товары (ID_товара, Название, Категория, ID_поставщика, Цена, Рецептурный, Остаток)\n- Продажи (ID_продажи, ID_товара, Дата_продажи, Количество)"),
    17: ("№17 Компьютеры", "БД: Компьютеры\n- Продукция (ID_продукции, Модель, Тип, Процессор, ОЗУ_ГБ, Цена)\n- Клиенты (ID_клиента, Название, Тип_клиента, Город)\n- Заказы (ID_заказа, ID_клиента, ID_продукции, Дата_заказа, Количество, Дата_выдачи)"),
    18: ("№18 Магазины", "БД: Магазины\n- Отделы (ID_отдела, Название, Магазин, Заведующий)\n- Товары (ID_товара, Название, ID_отдела, Цена, Единица, Срок_годности_дней)\n- Продажи (ID_продажи, ID_товара, Дата, Количество)"),
    19: ("№19 Больница", "БД: Больница\n- Врачи (ID_врача, Фамилия, Имя, Специальность, Стаж, Кабинет)\n- Диагнозы (ID_диагноза, Название, Код_МКБ, Срок_лечения_дней)\n- Больные (ID_больного, Фамилия, Имя, Год_рождения, Палата, ID_врача, ID_диагноза, Дата_поступления, Дата_выписки)"),
    20: ("№20 Видеотека", "БД: Видеотека\n- Артисты (ID_артиста, Фамилия, Имя, Страна, Год_рождения)\n- Фильмы (ID_фильма, Название, Жанр, Год_выпуска, Режиссер, ID_артиста, Цена)\n- Продажи (ID_продажи, ID_фильма, Дата, Количество, Формат)"),
}


def build_system_prompt(card_num: int) -> str:
    _, schema = CARDS.get(card_num, CARDS[14])
    return (
        "Ты генератор чистого Microsoft SQL Server (T-SQL).\n"
        f"Схема:\n{schema}\n"
        "Правила:\n"
        "1. Выводи ТОЛЬКО чистый T-SQL код внутри ```sql ... ``` без каких-либо пояснений, заголовков и лишнего текста.\n"
        "2. Кириллические строки всегда пиши с префиксом N'...'.\n"
        "3. Если вопрос НЕ про SQL, ответь максимально кратко в 1-2 предложения."
    )


def detect_card_from_prompt(prompt: str, current_card: int) -> int:
    m = re.search(r"(?:карточк[аеуи]|№|#)\s*(\d{1,2})\b", prompt, re.I)
    if m:
        num = int(m.group(1))
        if num in CARDS:
            return num
    low = prompt.lower()
    keywords = [
        (1, ("библиотек", "книг", "выдач")),
        (2, ("страхов", "договор", "полис")),
        (3, ("недвижим", "риелтор", "объект")),
        (4, ("гибдд", "водител", "штраф", "госномер")),
        (5, ("деканат", "стипенд", "часы")),
        (6, ("кадр", "штатн", "сотрудник", "оклад")),
        (7, ("автосалон", "пробег", "способ_оплаты")),
        (8, ("гостиниц", "номер", "заезд", "выезд")),
        (9, ("тсж", "квартплат", "жильц", "тариф")),
        (10, ("поезд", "пассажир", "вагон", "станци")),
        (11, ("самолет", "рейс", "airbus", "boeing", "багаж")),
        (12, ("музей", "экспонат", "экспозиц", "автор")),
        (13, ("спортсмен", "соревнован", "разряд")),
        (14, ("сессия", "кредит", "форма_контроля", "грант")),
        (15, ("турагент", "отель", "звезд", "туры", "id_тура")),
        (16, ("аптек", "рецептурн", "поставщик")),
        (17, ("компьютер", "процессор", "озу", "продукц")),
        (18, ("магазин", "отдел", "заведующ", "годности")),
        (19, ("больниц", "врач", "диагноз", "больн", "палат")),
        (20, ("видеотек", "артист", "фильм", "режиссер")),
    ]
    for num, words in keywords:
        if any(w in low for w in words):
            return num
    return current_card


ICON_FONT = "Segoe Fluent Icons"


def make_fluent_btn(parent, glyph, command=None, bg="#ffffff", fg="#424242", hover_bg="#eceef0", size=10, w=28, h=26):
    lbl = tk.Label(
        parent, text=glyph, bg=bg, fg=fg,
        font=(ICON_FONT, size), width=3, cursor="hand2" if command else ""
    )
    lbl._disabled = False
    if command:
        lbl.bind("<Enter>", lambda _: lbl.configure(bg=hover_bg) if not lbl._disabled else None)
        lbl.bind("<Leave>", lambda _: lbl.configure(bg=bg))
        lbl.bind("<Button-1>", lambda _: command() if not lbl._disabled else None)
    return lbl


class CopilotStyleSqlChat:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("GitHub Copilot Chat")
        # Exact measured SSMS 22 right-docked slot on ASUS Vivobook S 16 (1920x1200)
        self.root.geometry("533x1070+1382+99")
        self.root.overrideredirect(True)
        self.root.configure(bg="#4a76a8")  # Exact crisp SSMS 22 active pane border color

        self.ssms_icon = None
        self.ssms_icon_32 = None
        p16 = os.path.join(BASE_DIR, "ssms_16.png")
        p32 = os.path.join(BASE_DIR, "ssms_32.png")
        if os.path.exists(p16):
            self.ssms_icon = tk.PhotoImage(file=p16)
        if os.path.exists(p32):
            self.ssms_icon_32 = tk.PhotoImage(file=p32)
            self.root.iconphoto(True, self.ssms_icon_32)

        self.pinned = True
        self.root.attributes("-topmost", True)
        self.alpha = 1.0
        self.last_alpha = 1.0
        self.busy = False
        self.messages = []
        self.last_sql = ""
        self.active_card = 14
        self.model_idx = DEFAULT_MODEL_IDX
        self._drag = (0, 0)
        self._rsz = None

        self._build_ui()
        self.root.bind_all("<Control-KeyPress>", self._on_global_ctrl)
        self.root.after(10, self._show_in_taskbar)
        self.root.after(150, self._warmup_model)

    def _current_model(self) -> str:
        return MODELS[self.model_idx][1]

    def _warmup_model(self):
        """Preload active model into RAM so the first answer is instant."""
        model_name = self._current_model()
        def worker():
            try:
                payload = json.dumps({
                    "model": model_name,
                    "keep_alive": KEEP_ALIVE,
                    "options": OLLAMA_OPTIONS,
                    "messages": []
                }).encode("utf-8")
                req = urllib.request.Request(
                    f"{OLLAMA_URL}/api/chat",
                    data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=20):
                    pass
            except Exception:
                pass
        threading.Thread(target=worker, daemon=True).start()

    def _show_in_taskbar(self):
        """Show frameless window in taskbar/Alt+Tab and apply Windows 11 rounded corners + SSMS border."""
        try:
            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)

            # Native Windows 11 DWM rounded corners (DWMWCP_ROUNDSMALL = 3, ~4px like SSMS panes)
            DWMWA_WINDOW_CORNER_PREFERENCE = 33
            DWMWA_BORDER_COLOR = 34
            corner = ctypes.c_int(3)  # DWMWCP_ROUNDSMALL
            # COLORREF is 0x00BBGGRR for #4a76a8 -> 0x00A8764A
            border_color = ctypes.c_uint32(0x00A8764A)
            dwm = ctypes.windll.dwmapi
            dwm.DwmSetWindowAttribute(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, ctypes.byref(corner), ctypes.sizeof(corner))
            dwm.DwmSetWindowAttribute(hwnd, DWMWA_BORDER_COLOR, ctypes.byref(border_color), ctypes.sizeof(border_color))

            self.root.withdraw()
            self.root.after(10, self.root.deiconify)
        except Exception:
            pass

    def minimize_window(self):
        """Safely minimize a frameless window on Windows."""
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            ctypes.windll.user32.ShowWindow(hwnd, 6)  # SW_MINIMIZE
        except Exception:
            self.root.iconify()

    def _make_icon_lbl(self, parent, bg="#ffffff"):
        if self.ssms_icon:
            return tk.Label(parent, image=self.ssms_icon, bg=bg, bd=0)
        return tk.Label(parent, text="◈", bg=bg, fg="#2563eb", font=("Segoe UI", 10))

    def _start_drag(self, event):
        self._drag = (event.x_root - self.root.winfo_x(), event.y_root - self.root.winfo_y())

    def _do_drag(self, event):
        x = event.x_root - self._drag[0]
        y = event.y_root - self._drag[1]
        self.root.geometry(f"+{x}+{y}")

    def _start_resize(self, edge, event):
        self._rsz = (
            edge,
            event.x_root, event.y_root,
            self.root.winfo_x(), self.root.winfo_y(),
            self.root.winfo_width(), self.root.winfo_height()
        )

    def _do_resize(self, event):
        if not self._rsz:
            return
        edge, x0, y0, wx, wy, w0, h0 = self._rsz
        dx = event.x_root - x0
        dy = event.y_root - y0
        nx, ny, nw, nh = wx, wy, w0, h0

        if "e" in edge:
            nw = max(320, w0 + dx)
        if "s" in edge:
            nh = max(420, h0 + dy)
        if "w" in edge:
            nw = max(320, w0 - dx)
            nx = wx + (w0 - nw)
        if "n" in edge:
            nh = max(420, h0 - dy)
            ny = wy + (h0 - nh)
        self.root.geometry(f"{nw}x{nh}+{nx}+{ny}")

    def _build_ui(self):
        # Inner white container inside 1px SSMS outer border
        shell = tk.Frame(self.root, bg="#ffffff")
        shell.pack(fill="both", expand=True, padx=1, pady=1)

        # ROW 1: Exact SSMS pane header (GitHub Copilot Chat | ⌄  📌  ×)
        top1 = tk.Frame(shell, bg="#ffffff", height=30, padx=10)
        top1.pack(fill="x")
        top1.pack_propagate(False)
        top1.bind("<Button-1>", self._start_drag)
        top1.bind("<B1-Motion>", self._do_drag)

        title_lbl = tk.Label(
            top1, text="GitHub Copilot Chat", bg="#ffffff", fg="#424242",
            font=("Segoe UI", 9)
        )
        title_lbl.pack(side="left", pady=5)
        title_lbl.bind("<Button-1>", self._start_drag)
        title_lbl.bind("<B1-Motion>", self._do_drag)

        close_btn = make_fluent_btn(top1, "\uE8BB", self.root.destroy, size=8)
        close_btn.pack(side="right", fill="y")

        self.pin_btn = make_fluent_btn(top1, "\uE840", self.toggle_pin, size=9)
        self.pin_btn.pack(side="right", fill="y")

        chev_btn = make_fluent_btn(top1, "\uE70D", self.minimize_window, size=8)
        chev_btn.pack(side="right", fill="y")

        # ROW 2: Sub-header (thread name | history  new-chat  more)
        top2 = tk.Frame(shell, bg="#ffffff", height=32, padx=10)
        top2.pack(fill="x")
        top2.pack_propagate(False)

        self.thread_lbl = tk.Label(
            top2, text="Copilot", bg="#ffffff", fg="#1f1f1f",
            font=("Segoe UI", 10)
        )
        self.thread_lbl.pack(side="left", pady=5)

        dots_btn = make_fluent_btn(top2, "\uE712", None, size=10)
        dots_btn.pack(side="right", fill="y")

        new_btn = make_fluent_btn(top2, "\uE90A", self.new_chat, size=10)
        new_btn.pack(side="right", fill="y")

        hist_btn = make_fluent_btn(top2, "\uE81C", self.new_chat, size=10)
        hist_btn.pack(side="right", fill="y")

        # FEED: Pure white scrollable chat area with thin 4px scrollbar
        feed_wrap = tk.Frame(shell, bg="#ffffff")
        feed_wrap.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(feed_wrap, bg="#ffffff", highlightthickness=0, bd=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.sb = tk.Canvas(feed_wrap, width=6, bg="#ffffff", highlightthickness=0, bd=0)
        self.sb.pack(side="right", fill="y", padx=(0, 3), pady=4)

        self.feed = tk.Frame(self.canvas, bg="#ffffff")
        self.feed_win = self.canvas.create_window((0, 0), window=self.feed, anchor="nw")

        self.canvas.configure(yscrollcommand=self._update_sb)
        self.feed.bind("<Configure>", lambda _: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.feed_win, width=e.width))
        self.canvas.bind_all("<MouseWheel>", self._on_wheel)

        # BOTTOM COMPOSER (Exact SSMS match)
        outer = tk.Frame(shell, bg="#ffffff", padx=12, pady=10)
        outer.pack(fill="x", side="bottom")

        self.composer = tk.Frame(
            outer, bg="#ffffff",
            highlightthickness=1, highlightbackground="#d4d7dc", highlightcolor="#b0b8c4"
        )
        self.composer.pack(fill="x")

        # Composer Row 1: [+] [Document Активный документ | ×] ... [ring]
        chip_row = tk.Frame(self.composer, bg="#ffffff", padx=8, pady=7)
        chip_row.pack(fill="x")

        tk.Label(
            chip_row, text="\uE710", bg="#ffffff", fg="#16a34a",
            font=(ICON_FONT, 10), padx=6, pady=3,
            highlightthickness=1, highlightbackground="#e2e4e8"
        ).pack(side="left")

        chip = tk.Frame(
            chip_row, bg="#ffffff",
            highlightthickness=1, highlightbackground="#e2e4e8", cursor="hand2"
        )
        chip.pack(side="left", padx=(6, 0))
        doc_ico = tk.Label(
            chip, text="\uE8A5", bg="#ffffff", fg="#555555",
            font=(ICON_FONT, 9), padx=4, pady=3, cursor="hand2"
        )
        doc_ico.pack(side="left", padx=(3, 0))
        self.doc_lbl = tk.Label(
            chip, text="Активный документ", bg="#ffffff", fg="#2c2c2c",
            font=("Segoe UI", 9), padx=4, pady=2, cursor="hand2"
        )
        self.doc_lbl.pack(side="left", padx=(0, 3))
        tk.Frame(chip, bg="#e2e4e8", width=1).pack(side="left", fill="y", pady=2)
        tk.Label(
            chip, text="\uE8BB", bg="#ffffff", fg="#6e6e6e",
            font=(ICON_FONT, 7), padx=6, pady=3
        ).pack(side="left")

        for w in (chip, doc_ico, self.doc_lbl):
            w.bind("<Button-1>", self._open_card_menu)

        tk.Label(
            chip_row, text="\uEA3A", bg="#ffffff", fg="#b0b5bc",
            font=(ICON_FONT, 11)
        ).pack(side="right", padx=2)

        # Composer Row 2: Input
        self.input_box = tk.Text(
            self.composer, height=3, bg="#ffffff", fg="#1f1f1f",
            insertbackground="#1f1f1f", relief="flat", bd=0, undo=True,
            font=("Segoe UI", 10), wrap="word", padx=9, pady=2
        )
        self.input_box.pack(fill="x")
        self.input_box.bind("<Return>", self._on_enter)
        self.input_box.bind("<Shift-Return>", lambda e: None)
        self._bind_context_menu(self.input_box)
        self.input_box.focus_set()

        # Composer Row 3: [SSMS icon Agent ⌄] ... [🔧] [➤]
        bar = tk.Frame(self.composer, bg="#ffffff", padx=8, pady=6)
        bar.pack(fill="x")

        agent_pill = tk.Frame(
            bar, bg="#ffffff",
            highlightthickness=1, highlightbackground="#e6e8ec"
        )
        agent_pill.pack(side="left")

        self._make_icon_lbl(agent_pill, bg="#ffffff").pack(side="left", padx=(6, 4), pady=2)
        tk.Label(
            agent_pill, text="Agent", bg="#ffffff", fg="#2c2c2c",
            font=("Segoe UI", 9), padx=2, pady=2
        ).pack(side="left")
        tk.Label(
            agent_pill, text="\uE70D", bg="#ffffff", fg="#616161",
            font=(ICON_FONT, 7), padx=4, pady=3
        ).pack(side="left", padx=(0, 2))

        # Sleek model switcher pill (Fast 1.5b / Smart 3b)
        model_pill = tk.Frame(
            bar, bg="#ffffff",
            highlightthickness=1, highlightbackground="#e6e8ec", cursor="hand2"
        )
        model_pill.pack(side="left", padx=(6, 0))
        self.model_lbl = tk.Label(
            model_pill, text=MODELS[self.model_idx][0], bg="#ffffff", fg="#2c2c2c",
            font=("Segoe UI", 9), padx=6, pady=2, cursor="hand2"
        )
        self.model_lbl.pack(side="left")
        m_chev = tk.Label(
            model_pill, text="\uE70D", bg="#ffffff", fg="#616161",
            font=(ICON_FONT, 7), padx=4, pady=3, cursor="hand2"
        )
        m_chev.pack(side="left", padx=(0, 2))
        for w in (model_pill, self.model_lbl, m_chev):
            w.bind("<Button-1>", self._open_model_menu)

        self.busy_lbl = tk.Label(bar, text="", bg="#ffffff", fg="#8a8a8a", font=("Segoe UI", 9), padx=6)
        self.busy_lbl.pack(side="left")

        self.send_btn = make_fluent_btn(bar, "\uE724", self.send, fg="#555555", hover_bg="#f2f3f5", size=11)
        self.send_btn.pack(side="right")

        wrench_btn = make_fluent_btn(bar, "\uE90F", None, fg="#616161", size=10)
        wrench_btn.pack(side="right", padx=(0, 2))

        # Smooth invisible resize edges on all 4 sides + corners
        grips = [
            ("w",  dict(x=0, y=6, width=4, relheight=1.0, height=-12), "size_we"),
            ("e",  dict(relx=1.0, x=-4, y=6, width=4, relheight=1.0, height=-12), "size_we"),
            ("s",  dict(x=6, rely=1.0, y=-4, relwidth=1.0, width=-12, height=4), "size_ns"),
            ("n",  dict(x=6, y=0, relwidth=1.0, width=-12, height=4), "size_ns"),
            ("se", dict(relx=1.0, x=-10, rely=1.0, y=-10, width=10, height=10), "size_nw_se"),
            ("sw", dict(x=0, rely=1.0, y=-10, width=10, height=10), "size_ne_sw"),
        ]
        for edge, pos, cur in grips:
            g = tk.Frame(shell, bg="#ffffff", cursor=cur)
            g.place(**pos)
            g.bind("<Button-1>", lambda e, ed=edge: self._start_resize(ed, e))
            g.bind("<B1-Motion>", self._do_resize)

    def _update_sb(self, first, last):
        self.sb.delete("all")
        f, l = float(first), float(last)
        if f <= 0.0 and l >= 1.0:
            return
        h = max(1, self.sb.winfo_height())
        y1, y2 = int(f * h), max(int(l * h), int(f * h) + 26)
        self.sb.create_rectangle(1, y1, 5, y2, fill="#d4d4d8", outline="")

    def _on_wheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_enter(self, event):
        if event.state & 0x1:
            return None
        self.send()
        return "break"

    def _on_global_ctrl(self, event):
        # Layout-independent hotkeys (work on BOTH Russian and English keyboards!)
        kc = event.keycode
        shift = bool(event.state & 0x1)
        w = event.widget

        # Global app shortcuts
        if (kc == 67 and shift) or kc == 69:  # Ctrl+Shift+C or Ctrl+E -> copy last reply
            self._copy_last_reply()
            return "break"
        if kc in (78, 75):  # Ctrl+N or Ctrl+K -> clear chat (RU + EN)
            self.new_chat()
            return "break"
        if kc == 80:  # Ctrl+P -> toggle always-on-top pin
            self.toggle_pin()
            return "break"
        if kc == 76:  # Ctrl+L -> focus & clear input
            self.input_box.delete("1.0", "end")
            self.input_box.focus_set()
            return "break"
        if kc == 81:  # Ctrl+Q -> close window
            self.root.destroy()
            return "break"
        if kc == 38:  # Ctrl+Up -> more opaque (up to 1.0)
            self.alpha = min(1.0, round(self.alpha + 0.1, 2))
            if self.alpha > 0:
                self.last_alpha = self.alpha
            self.root.attributes("-alpha", self.alpha)
            return "break"
        if kc == 40:  # Ctrl+Down -> more transparent (down to 0.0)
            self.alpha = max(0.0, round(self.alpha - 0.1, 2))
            if self.alpha > 0:
                self.last_alpha = self.alpha
            self.root.attributes("-alpha", self.alpha)
            return "break"
        if kc == 37:  # Ctrl+Left -> hide (opacity 0.0, keep last_alpha)
            if self.alpha > 0:
                self.last_alpha = self.alpha
            self.alpha = 0.0
            self.root.attributes("-alpha", 0.0)
            return "break"
        if kc == 39:  # Ctrl+Right -> restore to last_alpha
            self.alpha = self.last_alpha if self.last_alpha > 0 else 0.5
            self.root.attributes("-alpha", self.alpha)
            return "break"

        # Text editing shortcuts (work inside Text widgets on RU + EN)
        if isinstance(w, tk.Text):
            if kc == 86:  # Ctrl+V / Ctrl+М
                self._paste_into(w)
                return "break"
            if kc == 67:  # Ctrl+C / Ctrl+С -> copy selection, or last reply if nothing selected
                try:
                    w.get("sel.first", "sel.last")
                    w.event_generate("<<Copy>>")
                except tk.TclError:
                    self._copy_last_reply()
                return "break"
            if kc == 88:  # Ctrl+X / Ctrl+Ч
                w.event_generate("<<Cut>>")
                return "break"
            if kc == 65:  # Ctrl+A / Ctrl+Ф
                w.tag_add("sel", "1.0", "end-1c")
                return "break"
            if kc == 90:  # Ctrl+Z / Ctrl+Я
                try:
                    w.edit_undo()
                except tk.TclError:
                    pass
                return "break"
        return None

    def _copy_last_reply(self):
        if not self.last_sql:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(self.last_sql)
        self.busy_lbl.config(text="Скопировано ✓")
        self.root.after(1200, lambda: self.busy_lbl.config(text=""))

    def _bind_context_menu(self, widget):
        menu = tk.Menu(widget, tearoff=0, bg="#ffffff", fg="#1f1f1f", font=("Segoe UI", 9))
        menu.add_command(label="Вставить", command=lambda: self._paste_into(widget))
        menu.add_command(label="Копировать", command=lambda: widget.event_generate("<<Copy>>"))
        menu.add_command(label="Вырезать", command=lambda: widget.event_generate("<<Cut>>"))
        menu.add_separator()
        menu.add_command(label="Выделить всё", command=lambda: widget.tag_add("sel", "1.0", "end-1c"))
        widget.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))

    def _paste_into(self, widget):
        try:
            clip = self.root.clipboard_get()
            try:
                widget.delete("sel.first", "sel.last")
            except tk.TclError:
                pass
            widget.insert("insert", clip)
        except tk.TclError:
            pass

    def _open_card_menu(self, event):
        menu = tk.Menu(self.root, tearoff=0, bg="#ffffff", fg="#1f1f1f", font=("Segoe UI", 9))
        for num, (label, _) in CARDS.items():
            prefix = "✓ " if num == self.active_card else "   "
            menu.add_command(label=f"{prefix}{label}", command=lambda n=num: self._select_card(n))
        menu.tk_popup(event.x_root, event.y_root)

    def _select_card(self, num: int):
        self.active_card = num
        label, _ = CARDS[num]
        self.doc_lbl.configure(text=label if num != 14 else "Активный документ")

    def _open_model_menu(self, event):
        menu = tk.Menu(self.root, tearoff=0, bg="#ffffff", fg="#1f1f1f", font=("Segoe UI", 9))
        for idx, (label, _) in enumerate(MODELS):
            prefix = "✓ " if idx == self.model_idx else "   "
            menu.add_command(label=f"{prefix}{label}", command=lambda i=idx: self._select_model(i))
        menu.tk_popup(event.x_root, event.y_root)

    def _select_model(self, idx: int):
        self.model_idx = idx
        self.model_lbl.configure(text=MODELS[idx][0])
        self._warmup_model()

    def toggle_pin(self):
        self.pinned = not self.pinned
        self.root.attributes("-topmost", self.pinned)
        self.pin_btn.configure(text="\uE840" if self.pinned else "\uE718", fg="#1f1f1f" if self.pinned else "#9e9e9e")

    def new_chat(self):
        if self.busy:
            return
        self.messages = []
        for w in self.feed.winfo_children():
            w.destroy()
        self.thread_lbl.config(text="Copilot")
        self.input_box.focus_set()

    def _scroll_bottom(self):
        self.root.update_idletasks()
        self.canvas.yview_moveto(1.0)

    def _add_user_bubble(self, text: str):
        if len(self.messages) == 0:
            short = text.strip().replace("\n", " ")
            self.thread_lbl.config(text=(short[:24] + "…") if len(short) > 24 else short)
        row = tk.Frame(self.feed, bg="#ffffff", padx=12, pady=8)
        row.pack(fill="x")
        bubble = tk.Label(
            row, text=text, bg="#eef1fb", fg="#1f1f1f",
            font=("Segoe UI", 10), justify="left", wraplength=300,
            padx=12, pady=9, anchor="w"
        )
        bubble.pack(side="right")
        self._scroll_bottom()

    def _add_assistant_block(self):
        wrap = tk.Frame(self.feed, bg="#ffffff", padx=14, pady=8)
        wrap.pack(fill="x")

        head = tk.Frame(wrap, bg="#ffffff")
        head.pack(fill="x", pady=(0, 6))
        self._make_icon_lbl(head, bg="#ffffff").pack(side="left", padx=(0, 6))
        tk.Label(
            head, text="SSMS", bg="#ffffff", fg="#424242",
            font=("Segoe UI", 9)
        ).pack(side="left")

        # Clean borderless, ultra-light code block (blends smoothly into white canvas)
        code_card = tk.Frame(wrap, bg="#ffffff")

        code_head = tk.Frame(code_card, bg="#ffffff", height=22, padx=2)
        code_head.pack(fill="x")
        code_head.pack_propagate(False)

        lang_lbl = tk.Label(
            code_head, text="sql", bg="#ffffff", fg="#b0b7c3",
            font=("Consolas", 8)
        )
        lang_lbl.pack(side="left", pady=2)

        copy_btn = make_fluent_btn(code_head, "\uE8C8", None, bg="#ffffff", fg="#9ca3af", hover_bg="#f3f4f6", size=9)
        copy_btn.pack(side="right", fill="y")

        code_txt = tk.Text(
            code_card, bg="#ffffff", fg="#6b7280", relief="flat", bd=0,
            font=("Consolas", 10), wrap="word", height=2, padx=2, pady=4
        )
        code_txt.pack(fill="x")
        code_txt.configure(state="disabled")

        # Ultra-light prose below
        note_lbl = tk.Label(
            wrap, text="…", bg="#ffffff", fg="#7c8594",
            font=("Segoe UI", 10), justify="left", wraplength=440, anchor="w"
        )
        note_lbl.pack(fill="x", pady=(2, 0))

        self._scroll_bottom()
        return code_card, lang_lbl, code_txt, note_lbl, copy_btn

    def _parse_reply(self, raw: str):
        text = raw.strip()
        lang = "code"
        m_full = re.search(r"```([a-zA-Z0-9_+-]*)\s*\n?([\s\S]*?)```", text)
        if m_full:
            lang = (m_full.group(1) or "sql").lower()
            code = m_full.group(2).strip()
            note = (text[:m_full.start()] + "\n" + text[m_full.end():]).strip()
        elif "```" in text:
            parts = text.split("```", 1)
            m_lang = re.match(r"^([a-zA-Z0-9_+-]*)\s*\n?", parts[1])
            lang = (m_lang.group(1) or "sql").lower() if m_lang else "sql"
            code = parts[1][m_lang.end():].strip() if m_lang else parts[1].strip()
            note = parts[0].strip()
        else:
            code = ""
            note = text

        note = re.sub(r"\*\*(.*?)\*\*", r"\1", note)
        note = re.sub(r"`([^`]+)`", r"\1", note)
        note = re.sub(r"^\s*Пояснение\s*:\s*", "", note, flags=re.I).strip()
        return lang, code, note

    def _render_reply(self, code_card, lang_lbl, code_txt, note_lbl, raw: str):
        lang, code, note = self._parse_reply(raw)
        if code:
            lang_lbl.configure(text=lang)
            if not code_card.winfo_ismapped():
                code_card.pack(fill="x", before=note_lbl, pady=(0, 6))
            code_txt.configure(state="normal")
            code_txt.delete("1.0", "end")
            code_txt.insert("1.0", code)
            code_txt.configure(height=min(18, max(1, code.count("\n") + 1)))
            code_txt.configure(state="disabled")
        else:
            if code_card.winfo_ismapped():
                code_card.pack_forget()

        note_lbl.configure(text=note if note else ("" if code else "…"))
        self._scroll_bottom()

    def _copy_sql(self, btn: tk.Label, sql: str):
        if not sql:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(sql)
        btn.configure(text="\uE73E", fg="#16a34a")
        self.root.after(1400, lambda: btn.configure(text="\uE8C8", fg="#555555"))

    def send(self):
        if self.busy:
            return
        prompt = self.input_box.get("1.0", "end").strip()
        if not prompt:
            return
        self.input_box.delete("1.0", "end")
        self._add_user_bubble(prompt)
        self.messages.append({"role": "user", "content": prompt})

        detected = detect_card_from_prompt(prompt, self.active_card)
        if detected != self.active_card:
            self._select_card(detected)
        sys_prompt = build_system_prompt(self.active_card)

        code_card, lang_lbl, code_txt, note_lbl, copy_btn = self._add_assistant_block()
        self.busy = True
        self.send_btn._disabled = True
        self.send_btn.configure(fg="#c8c8c8")
        self.busy_lbl.config(text="…")

        model_name = self._current_model()

        def worker():
            chunks = []
            try:
                payload = json.dumps({
                    "model": model_name,
                    "stream": True,
                    "keep_alive": KEEP_ALIVE,
                    "options": OLLAMA_OPTIONS,
                    "messages": [
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": prompt}
                    ]
                }).encode("utf-8")
                req = urllib.request.Request(
                    f"{OLLAMA_URL}/api/chat",
                    data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=120) as resp:
                    for raw_line in resp:
                        if not raw_line.strip():
                            continue
                        obj = json.loads(raw_line.decode("utf-8"))
                        tok = obj.get("message", {}).get("content", "")
                        if tok:
                            chunks.append(tok)
                            cur = "".join(chunks)
                            self.root.after(0, lambda c=cur: self._render_reply(code_card, lang_lbl, code_txt, note_lbl, c))
                final_text = "".join(chunks).strip()
                _, code, _ = self._parse_reply(final_text)
                self.last_sql = code or final_text
                self.messages.append({"role": "assistant", "content": final_text})

                def bind_copy(b=copy_btn, s=self.last_sql):
                    b.bind("<Button-1>", lambda _: self._copy_sql(b, s))
                    b.configure(cursor="hand2")
                self.root.after(0, bind_copy)
            except Exception as e:
                err_msg = f"Нет связи с локальной Ollama ({OLLAMA_URL}).\n{e}"
                self.root.after(0, lambda m=err_msg: note_lbl.configure(text=m))
            finally:
                self.root.after(0, self._finish)

        threading.Thread(target=worker, daemon=True).start()

    def _finish(self):
        self.busy = False
        self.send_btn._disabled = False
        self.send_btn.configure(fg="#555555")
        self.busy_lbl.config(text="")
        self.input_box.focus_set()


if __name__ == "__main__":
    root = tk.Tk()
    CopilotStyleSqlChat(root)
    root.mainloop()
