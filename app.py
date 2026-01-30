# pip install tkcalendar

import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import Calendar
from datetime import datetime, time
import json
import os
from enum import Enum
import threading
import time as time_module
import winsound

# ================================================================
# КОНСТАНТЫ И КОНФИГУРАЦИЯ
# ================================================================

EVENTS_FILE = "events.json"
TASKS_FILE  = "tasks.json"

EVENT_TYPES = [
    "Мероприятие", "Событие", "День рождения", "Корпоратив", "Новый год"
]

class Theme(Enum):
    LIGHT = "light"
    DARK  = "dark"

DARK_THEME = {
    'bg': '#0d1b2a', 'fg': '#e8f0f7', 'accent': '#5dade2', 'accent_hover': '#85c1e9',
    'secondary_bg': '#1a2f45', 'border': '#2d4a6f', 'card_bg': '#16273b',
    'text_secondary': '#a8c9e8', 'success': '#52c99a', 'warning': '#ffb84d',
    'error': '#ff7675', 'shadow': '#0a0f17', 'hover_bg': '#253d55'
}

LIGHT_THEME = {
    'bg': '#f8f9fb', 'fg': '#1a2332', 'accent': '#3b82f6', 'accent_hover': '#2563eb',
    'secondary_bg': '#ffffff', 'border': '#e5e7eb', 'card_bg': '#ffffff',
    'text_secondary': '#6b7280', 'success': '#10b981', 'warning': '#f59e0b',
    'error': '#ef4444', 'shadow': '#00000015', 'hover_bg': '#f3f4f6'
}

# ================================================================
# ГЛАВНОЕ ПРИЛОЖЕНИЕ
# ================================================================

class ModernEventApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Event Manager — Календарь, Мероприятия и Задачи")
        self.root.geometry("1400x850")
        self.root.minsize(1200, 700)

        self.current_theme = Theme.LIGHT
        self.colors = LIGHT_THEME.copy()

        self.events = self.load_events()
        self.tasks  = self.load_tasks()
        self.selected_date = datetime.now().strftime("%Y-%m-%d")

        self.calendar_widget = None
        self.shown_notifications = set()  # чтобы не показывать одно событие многократно

        self.notification_thread = threading.Thread(target=self._check_events_background, daemon=True)
        self.notification_thread.start()

        self._create_ui()
        self._apply_theme()

    # ────────────────────────────────────────────────────────────
    # ЗАГРУЗКА / СОХРАНЕНИЕ
    # ────────────────────────────────────────────────────────────

    def load_events(self):
        if os.path.exists(EVENTS_FILE):
            try:
                with open(EVENTS_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for evs in data.values():
                        for ev in evs:
                            if 'time' in ev and 'start_time' not in ev:
                                ev['start_time'] = ev.pop('time')
                                ev['end_time']   = "23:59"
                            if 'attached_tasks' not in ev:
                                ev['attached_tasks'] = []
                    return data
            except:
                return {}
        return {}

    def save_events(self):
        with open(EVENTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.events, f, ensure_ascii=False, indent=2)

    def load_tasks(self):
        if os.path.exists(TASKS_FILE):
            try:
                with open(TASKS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return []
        return []

    def save_tasks(self):
        with open(TASKS_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.tasks, f, ensure_ascii=False, indent=2)

    # ────────────────────────────────────────────────────────────
    # ОСНОВНОЙ ИНТЕРФЕЙС
    # ────────────────────────────────────────────────────────────

    def _create_ui(self):
        main = tk.Frame(self.root)
        main.pack(fill="both", expand=True)

        self._create_header(main)

        self.notebook = ttk.Notebook(main)
        self.notebook.pack(fill="both", expand=True, padx=0, pady=0)

        self.tab_calendar = tk.Frame(self.notebook)
        self.tab_events   = tk.Frame(self.notebook)
        self.tab_tasks    = tk.Frame(self.notebook)

        self.notebook.add(self.tab_calendar, text="📅 Календарь")
        self.notebook.add(self.tab_events,   text="🎉 Мероприятия")
        self.notebook.add(self.tab_tasks,    text="✓ Задачи")

        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        self._show_calendar_tab()

    def _create_header(self, parent):
        header = tk.Frame(parent, height=70)
        header.pack(fill="x")
        header.pack_propagate(False)

        content = tk.Frame(header)
        content.pack(fill="both", expand=True, padx=25, pady=15)

        tk.Label(content, text="📅 Event Manager", font=("Segoe UI", 20, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(side="left")

        tk.Label(content, text="Календарь • Мероприятия • Задачи", font=("Segoe UI", 9),
                 bg=self.colors['bg'], fg=self.colors['text_secondary']).pack(side="left", padx=15)

        self.theme_btn = tk.Button(
            content, text="🌙 Ночной режим", font=("Segoe UI", 10, "bold"),
            relief="flat", bd=0, cursor="hand2", command=self._toggle_theme,
            padx=20, pady=8
        )
        self.theme_btn.pack(side="right")

    def _toggle_theme(self):
        if self.current_theme == Theme.LIGHT:
            self.current_theme = Theme.DARK
            self.colors = DARK_THEME.copy()
            self.theme_btn.config(text="☀️ Дневной режим")
        else:
            self.current_theme = Theme.LIGHT
            self.colors = LIGHT_THEME.copy()
            self.theme_btn.config(text="🌙 Ночной режим")
        self._apply_theme()
        self._refresh_all_tabs()

    def _apply_theme(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TNotebook', background=self.colors['bg'], borderwidth=0)
        style.configure('TNotebook.Tab', font=("Segoe UI", 11, "bold"), padding=[20,12])
        style.map('TNotebook.Tab', background=[("selected", self.colors['accent'])],
                  foreground=[("selected", "#ffffff")])

        self.root.config(bg=self.colors['bg'])
        for widget in self.root.winfo_children():
            self._apply_theme_recursive(widget)

    def _apply_theme_recursive(self, widget):
        try:
            if isinstance(widget, tk.Frame):
                widget.config(bg=self.colors['bg'])
            elif isinstance(widget, tk.Label):
                widget.config(bg=self.colors['bg'], fg=self.colors['fg'])
            elif isinstance(widget, tk.Button):
                widget.config(bg=self.colors['accent'], fg="white",
                              activebackground=self.colors['accent_hover'])
        except:
            pass
        for child in widget.winfo_children():
            self._apply_theme_recursive(child)

    # ────────────────────────────────────────────────────────────
    # УВЕДОМЛЕНИЯ — ИСПРАВЛЕННАЯ ЛОГИКА
    # ────────────────────────────────────────────────────────────

    def _check_events_background(self):
        while True:
            time_module.sleep(30)  # проверяем раз в 30 секунд
            now = datetime.now()
            today = now.strftime("%Y-%m-%d")
            cur_time = now.strftime("%H:%M")

            if today in self.events:
                for ev in self.events[today]:
                    start_time = ev.get('start_time')
                    if not start_time:
                        continue

                    # Уведомляем ТОЛЬКО когда текущее время = времени начала
                    if start_time == cur_time:
                        key = f"{today}_{start_time}_{ev.get('title','')}"
                        if key not in self.shown_notifications:
                            self.shown_notifications.add(key)
                            self.root.after(0, self._show_event_notification, ev, today)

    def _show_event_notification(self, event, date):
        try:
            winsound.Beep(1000, 1200)
            winsound.Beep(800, 1200)
        except:
            pass

        # Показываем уведомление (плашка исчезнет сама через 5.5 сек)
        self._show_corner_notification(
            event.get('title', 'Событие'),
            f"{event.get('start_time','??:??')} – {event.get('end_time','??:??')}",
            event.get('type', ''),
            event.get('description', ''),
            date
        )

        # !!! НЕ УДАЛЯЕМ событие !!!
        # Оно остаётся в списке, но уведомление больше не покажется благодаря shown_notifications

    def _show_corner_notification(self, title, timestr, etype, desc, date):
        top = tk.Toplevel(self.root)
        top.attributes('-topmost', True)
        top.overrideredirect(True)
        top.config(bg=self.colors['bg'])

        fr = tk.Frame(top, bg=self.colors['card_bg'], bd=1, relief='solid')
        fr.pack(padx=12, pady=12)

        tk.Label(fr, text="🎉 СОБЫТИЕ НАЧИНАЕТСЯ!", font=("Segoe UI", 12, "bold"),
                 bg=self.colors['card_bg'], fg=self.colors['accent']).pack(pady=6)

        tk.Label(fr, text=f"⏰ {timestr}\n{title}\n{etype}" + (f"\n{desc}" if desc else ""),
                 font=("Segoe UI", 10), bg=self.colors['card_bg'], fg=self.colors['fg'],
                 justify="left").pack(padx=15, pady=(0,12))

        top.update_idletasks()
        w, h = top.winfo_width(), top.winfo_height()
        x = self.root.winfo_screenwidth() - w - 40
        y = self.root.winfo_screenheight() - h - 60
        top.geometry(f"+{x}+{y}")

        def fade(step=0):
            if step <= 25:
                top.attributes('-alpha', 0.98 * (1 - step/25))
                self.root.after(50, lambda: fade(step+1))
            else:
                top.destroy()

        self.root.after(5500, fade)   # плашка исчезает через ~5.5 секунд

    # ────────────────────────────────────────────────────────────
    # КАЛЕНДАРЬ
    # ────────────────────────────────────────────────────────────

    def _show_calendar_tab(self):
        for w in self.tab_calendar.winfo_children():
            w.destroy()

        cont = tk.Frame(self.tab_calendar, bg=self.colors['bg'])
        cont.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(cont, text=datetime.now().strftime("Сегодня: %d %B %Y  (%A)"),
                 font=("Segoe UI", 12, "bold"), bg=self.colors['bg'], fg=self.colors['accent']
        ).pack(pady=(0,15))

        cal_fr = tk.Frame(cont, bg=self.colors['card_bg'])
        cal_fr.pack(fill="both", expand=True, pady=(0,15))

        cal = Calendar(
            cal_fr, selectmode="day", date_pattern="y-mm-dd",
            font=("Segoe UI", 10), locale="ru_RU",
            background=self.colors['card_bg'], foreground=self.colors['fg'],
            selectbackground=self.colors['accent'], selectforeground="white",
            weekendbackground=self.colors['hover_bg'],
            othermonthforeground=self.colors['text_secondary'],
            bordercolor=self.colors['border']
        )
        cal.pack(fill="both", expand=True, padx=10, pady=10)

        cal.tag_config('event', background=self.colors['hover_bg'], foreground=self.colors['accent'])

        self._update_calendar_events(cal)

        cal.selection_set(datetime.now())
        self.selected_date = cal.get_date()
        self.calendar_widget = cal

        cal.bind("<Button-1>", lambda e: setattr(self, 'selected_date', cal.get_date()))

        tk.Button(
            cont, text="✨ Создать мероприятие", font=("Segoe UI", 12, "bold"),
            bg=self.colors['accent'], fg="white", relief="flat", bd=0,
            padx=20, pady=12, cursor="hand2", command=self._open_event_modal
        ).pack(fill="x", pady=(0,10))

    def _update_calendar_events(self, cal=None):
        if cal is None:
            cal = self.calendar_widget
        if not cal:
            return

        for date_str in list(self.events.keys()):
            try:
                d = datetime.strptime(date_str, "%Y-%m-%d")
                cal.calevent_remove(d, 'event')
            except:
                pass

        for date_str in self.events:
            try:
                d = datetime.strptime(date_str, "%Y-%m-%d")
                cal.calevent_create(d, '', 'event')
            except:
                pass

    # ────────────────────────────────────────────────────────────
    # СОЗДАНИЕ МЕРОПРИЯТИЯ
    # ────────────────────────────────────────────────────────────

    def _open_event_modal(self):
        if self.calendar_widget:
            self.selected_date = self.calendar_widget.get_date()

        sel_dt = datetime.strptime(self.selected_date, "%Y-%m-%d")
        if sel_dt.date() < datetime.now().date():
            messagebox.showerror("Ошибка", "Нельзя создавать события в прошлом")
            return

        modal = tk.Toplevel(self.root)
        modal.title(f"Новое мероприятие — {self.selected_date}")
        modal.geometry("720x720")
        modal.transient(self.root)
        modal.grab_set()
        modal.config(bg=self.colors['bg'])

        tk.Label(modal, text=f"📅 {self.selected_date}", font=("Segoe UI", 16, "bold"),
                 bg=self.colors['bg'], fg=self.colors['accent']).pack(pady=20)

        form = tk.Frame(modal, bg=self.colors['bg'])
        form.pack(fill="both", expand=True, padx=40, pady=10)

        tk.Label(form, text="Название:", font=("Segoe UI", 11, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor="w", pady=(10,2))
        title_entry = tk.Entry(form, font=("Segoe UI", 11), width=55,
                               bg=self.colors['secondary_bg'], fg=self.colors['fg'])
        title_entry.pack(fill="x", pady=(0,14))
        title_entry.focus()

        tk.Label(form, text="Тип:", font=("Segoe UI", 11, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor="w", pady=(8,2))
        type_var = tk.StringVar(value=EVENT_TYPES[0])
        ttk.Combobox(form, textvariable=type_var, values=EVENT_TYPES, state="readonly",
                     font=("Segoe UI", 10), width=52).pack(fill="x", pady=(0,14))

        tk.Label(form, text="Время:", font=("Segoe UI", 11, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor="w", pady=(8,2))

        time_frame = tk.Frame(form, bg=self.colors['bg'])
        time_frame.pack(anchor="w", pady=(0,16))

        tk.Label(time_frame, text="Начало:", bg=self.colors['bg'], fg=self.colors['fg']).pack(side="left", padx=(0,8))
        start_h_var = tk.StringVar(value="09")
        start_m_var = tk.StringVar(value="00")
        tk.Spinbox(time_frame, from_=0, to=23, width=4, textvariable=start_h_var).pack(side="left", padx=(0,2))
        tk.Label(time_frame, text=":", bg=self.colors['bg']).pack(side="left")
        tk.Spinbox(time_frame, from_=0, to=59, increment=5, width=4, textvariable=start_m_var).pack(side="left", padx=(2,30))

        tk.Label(time_frame, text="Конец:", bg=self.colors['bg'], fg=self.colors['fg']).pack(side="left", padx=(30,8))
        end_h_var = tk.StringVar(value="10")
        end_m_var = tk.StringVar(value="30")
        tk.Spinbox(time_frame, from_=0, to=23, width=4, textvariable=end_h_var).pack(side="left", padx=(0,2))
        tk.Label(time_frame, text=":", bg=self.colors['bg']).pack(side="left")
        tk.Spinbox(time_frame, from_=0, to=59, increment=5, width=4, textvariable=end_m_var).pack(side="left")

        tk.Label(form, text="Описание:", font=("Segoe UI", 11, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor="w", pady=(8,2))
        desc_text = tk.Text(form, height=5, font=("Segoe UI", 10),
                            bg=self.colors['secondary_bg'], fg=self.colors['fg'])
        desc_text.pack(fill="both", expand=True, pady=(0,16))

        tk.Label(form, text="Прикреплённые задачи:", font=("Segoe UI", 11, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor="w", pady=(12,4))

        task_list_frame = tk.Frame(form, bg=self.colors['bg'])
        task_list_frame.pack(fill="x", pady=(0,12))

        attached_vars = []
        task_names = [f"{i}: {t.get('title', 'Без названия')}" for i, t in enumerate(self.tasks)]

        if not self.tasks:
            tk.Label(task_list_frame, text="Нет доступных задач", font=("Segoe UI", 10),
                     bg=self.colors['bg'], fg=self.colors['text_secondary']).pack(anchor="w")
        else:
            for i, name in enumerate(task_names):
                var = tk.BooleanVar(value=False)
                attached_vars.append(var)
                tk.Checkbutton(task_list_frame, text=name, variable=var,
                               bg=self.colors['bg'], fg=self.colors['fg'],
                               selectcolor=self.colors['secondary_bg']).pack(anchor="w")

        def save_event():
            try:
                title = title_entry.get().strip()
                if not title:
                    messagebox.showwarning("Ошибка", "Введите название мероприятия")
                    return

                start_time = f"{start_h_var.get().zfill(2)}:{start_m_var.get().zfill(2)}"
                end_time   = f"{end_h_var.get().zfill(2)}:{end_m_var.get().zfill(2)}"

                if end_time <= start_time:
                    messagebox.showerror("Ошибка", "Время окончания должно быть позже начала")
                    return

                if self.selected_date in self.events:
                    for existing in self.events[self.selected_date]:
                        if _time_overlap(start_time, end_time, existing['start_time'], existing['end_time']):
                            messagebox.showwarning("Конфликт", f"Время пересекается с: {existing['title']}")
                            return

                attached_tasks = []
                for i, var in enumerate(attached_vars):
                    if var.get():
                        attached_tasks.append(i)

                new_event = {
                    "title": title,
                    "type": type_var.get(),
                    "start_time": start_time,
                    "end_time": end_time,
                    "description": desc_text.get("1.0", tk.END).strip(),
                    "attached_tasks": attached_tasks
                }

                if self.selected_date not in self.events:
                    self.events[self.selected_date] = []

                self.events[self.selected_date].append(new_event)
                self.save_events()

                self._update_calendar_events()

                messagebox.showinfo("Успех", f"Мероприятие «{title}» добавлено на {self.selected_date}")
                modal.destroy()

                self.notebook.select(1)
                self.root.after(100, self._show_events_tab)

            except Exception as e:
                messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить:\n{str(e)}")

        button_frame = tk.Frame(modal, bg=self.colors['bg'])
        button_frame.pack(pady=20, fill="x")

        tk.Button(button_frame, text="Сохранить", font=("Segoe UI", 11, "bold"),
                  bg=self.colors['accent'], fg="white", relief="flat",
                  command=save_event).pack(side="left", padx=8, fill="x", expand=True)

        tk.Button(button_frame, text="Отмена", font=("Segoe UI", 11, "bold"),
                  bg=self.colors['text_secondary'], fg="white", relief="flat",
                  command=modal.destroy).pack(side="left", padx=8, fill="x", expand=True)

    # ────────────────────────────────────────────────────────────
    # ВКЛАДКА МЕРОПРИЯТИЙ
    # ────────────────────────────────────────────────────────────

    def _show_events_tab(self):
        for w in self.tab_events.winfo_children():
            w.destroy()

        cont = tk.Frame(self.tab_events, bg=self.colors['bg'])
        cont.pack(fill="both", expand=True, padx=20, pady=10)

        tk.Label(cont, text="🎉 Все мероприятия", font=("Segoe UI", 16, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor="w", pady=(0,12))

        canvas = tk.Canvas(cont, bg=self.colors['bg'], highlightthickness=0)
        sb = ttk.Scrollbar(cont, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=self.colors['bg'])

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0,0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)

        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        dates = sorted(self.events.keys(), reverse=True)

        if not dates:
            tk.Label(inner, text="Пока нет запланированных мероприятий",
                     font=("Segoe UI", 12), bg=self.colors['bg'], fg=self.colors['text_secondary']
            ).pack(pady=80)
            return

        for date in dates:
            tk.Label(inner, text=f"📅 {date}", font=("Segoe UI", 12, "bold"),
                     bg=self.colors['bg'], fg=self.colors['accent']
            ).pack(anchor="w", pady=(20,6))

            row = tk.Frame(inner, bg=self.colors['bg'])
            row.pack(fill="x")

            for i, ev in enumerate(self.events[date]):
                self._create_event_card(row, date, i, ev)

    def _create_event_card(self, parent, date, idx, event):
        card = tk.Frame(parent, bg=self.colors['card_bg'], bd=1, relief="solid")
        card.pack(side="left", fill="x", expand=True, padx=8, pady=8)
        card.pack_propagate(False)
        card.configure(width=340, height=260)

        color_map = {
            "Мероприятие": "#3b82f6",
            "Событие": "#8b5cf6",
            "День рождения": "#ef4444",
            "Корпоратив": "#f59e0b",
            "Новый год": "#10b981"
        }
        color = color_map.get(event['type'], self.colors['accent'])

        tk.Frame(card, bg=color, width=5).pack(side="left", fill="y")

        cont = tk.Frame(card, bg=self.colors['card_bg'])
        cont.pack(fill="both", expand=True, padx=14, pady=12)

        tk.Label(cont, text=event['title'], font=("Segoe UI", 13, "bold"),
                 bg=self.colors['card_bg'], fg=self.colors['fg']).pack(anchor="w")

        tk.Label(cont, text=f"⏰ {event['start_time']} – {event['end_time']}",
                 font=("Segoe UI", 10, "bold"), bg=self.colors['card_bg'], fg=color
        ).pack(anchor="w", pady=(4,0))

        tk.Label(cont, text=event['type'], font=("Segoe UI", 9),
                 bg=self.colors['card_bg'], fg=self.colors['text_secondary']
        ).pack(anchor="w")

        if event.get('description'):
            tk.Label(cont,
                     text=event['description'][:90] + ("..." if len(event['description']) > 90 else ""),
                     font=("Segoe UI", 9), bg=self.colors['card_bg'], fg=self.colors['text_secondary'],
                     wraplength=300, justify="left"
            ).pack(anchor="w", pady=(6,0))

        attached = event.get('attached_tasks', [])
        if attached:
            tk.Label(cont, text="Прикреплённые задачи:", font=("Segoe UI", 9, "bold"),
                     bg=self.colors['card_bg'], fg=self.colors['accent']
            ).pack(anchor="w", pady=(8,2))

            for task_idx in attached:
                if 0 <= task_idx < len(self.tasks):
                    task_title = self.tasks[task_idx].get('title', 'Без названия')
                    tk.Label(cont, text=f"• {task_title}", font=("Segoe UI", 9),
                             bg=self.colors['card_bg'], fg=self.colors['text_secondary']
                    ).pack(anchor="w", padx=(10,0))
                else:
                    tk.Label(cont, text=f"• (задача удалена)", font=("Segoe UI", 9, "italic"),
                             bg=self.colors['card_bg'], fg="#888888"
                    ).pack(anchor="w", padx=(10,0))

        # Прогресс-бар продолжительности мероприятия
        try:
            now = datetime.now()
            s = datetime.strptime(f"{date} {event['start_time']}", "%Y-%m-%d %H:%M")
            e = datetime.strptime(f"{date} {event['end_time']}", "%Y-%m-%d %H:%M")

            if now < s:
                progress = 0
            elif now > e:
                progress = 100
            else:
                total_sec = (e - s).total_seconds()
                passed_sec = (now - s).total_seconds()
                progress = max(0, min(100, int(passed_sec / total_sec * 100 + 0.5)))

            bar_frame = tk.Frame(cont, bg=self.colors.get('hover_bg', '#e5e7eb'), height=4)
            bar_frame.pack(fill="x", pady=(10,6))

            canvas_bar = tk.Canvas(bar_frame, height=4, bg=self.colors.get('hover_bg', '#e5e7eb'),
                                   highlightthickness=0)
            canvas_bar.pack(fill="x")

            fill_color = "#10b981" if progress < 40 else \
                         "#f59e0b" if progress < 80 else \
                         "#ef4444"

            canvas_bar.create_rectangle(0, 0, (progress / 100) * 300, 4, fill=fill_color, outline="")
        except Exception:
            pass

        # Кнопки действий
        btn_frame = tk.Frame(cont, bg=self.colors['card_bg'])
        btn_frame.pack(anchor="e", pady=(10,0))

        tk.Button(btn_frame, text="🖨 Печать", font=("Segoe UI", 9),
                  bg=self.colors['success'], fg="white", relief="flat", bd=0,
                  command=lambda: self._print_event(date, idx)
        ).pack(side="left", padx=4)

        tk.Button(btn_frame, text="🗑 Удалить", font=("Segoe UI", 9),
                  bg=self.colors['error'], fg="white", relief="flat", bd=0,
                  command=lambda: self._delete_event(date, idx)
        ).pack(side="left", padx=4)

    def _delete_event(self, date, idx):
        if messagebox.askyesno("Подтверждение", "Удалить мероприятие?"):
            del self.events[date][idx]
            if not self.events[date]:
                del self.events[date]
            self.save_events()
            self._update_calendar_events()
            self._show_events_tab()

    # ────────────────────────────────────────────────────────────
    # ПЕЧАТЬ МЕРОПРИЯТИЯ
    # ────────────────────────────────────────────────────────────

    def _print_event(self, date, event_idx):
        event = self.events[date][event_idx]

        preview = tk.Toplevel(self.root)
        preview.title(f"Предпросмотр печати: {event['title']}")
        preview.geometry("850x1100")
        preview.minsize(850, 1100)
        preview.config(bg="white")

        preview.lift()
        preview.focus_force()
        preview.attributes('-topmost', True)

        doc = tk.Frame(preview, bg="white", padx=60, pady=80)
        doc.pack(fill="both", expand=True)

        tk.Label(doc, text="Мероприятие", font=("Segoe UI", 28, "bold"),
                 bg="white", fg="#111827").pack(pady=(0, 30))

        tk.Label(doc, text=event['title'], font=("Segoe UI", 22, "bold"),
                 bg="white", fg=self.colors.get('accent', '#3b82f6')).pack(anchor="w")

        time_str = f"{event['start_time']} – {event['end_time']}"
        tk.Label(doc, text=f"Дата: {date}          Время: {time_str}",
                 font=("Segoe UI", 14), bg="white", fg="#4b5563").pack(anchor="w", pady=(8, 16))

        tk.Label(doc, text=f"Тип мероприятия: {event['type']}",
                 font=("Segoe UI", 13, "italic"), bg="white", fg="#6b7280").pack(anchor="w", pady=(0, 24))

        if event.get('description'):
            tk.Label(doc, text="Описание:", font=("Segoe UI", 14, "bold"),
                     bg="white", fg="#111827").pack(anchor="w", pady=(0, 8))
            tk.Label(doc, text=event['description'],
                     font=("Segoe UI", 12), bg="white", fg="#374151",
                     justify="left", wraplength=680).pack(anchor="w", pady=(0, 32))

        attached = event.get('attached_tasks', [])
        if attached:
            tk.Label(doc, text="Прикреплённые задачи:", font=("Segoe UI", 14, "bold"),
                     bg="white", fg="#111827").pack(anchor="w", pady=(0, 12))

            for task_idx in attached:
                if 0 <= task_idx < len(self.tasks):
                    t = self.tasks[task_idx]
                    status = "✓ Выполнена" if t.get('done', False) else "В работе"
                    prio = t.get('priority', '—')
                    tk.Label(doc, text=f"• {t.get('title', 'Без названия')}   ({prio})   — {status}",
                             font=("Segoe UI", 12), bg="white", fg="#374151").pack(anchor="w", padx=20)
                else:
                    tk.Label(doc, text="• (задача удалена)", font=("Segoe UI", 12, "italic"),
                             bg="white", fg="#9ca3af").pack(anchor="w", padx=20)

        footer = tk.Frame(doc, bg="white")
        footer.pack(side="bottom", fill="x", pady=(40, 0))

        tk.Label(footer, text=f"Распечатано: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
                 font=("Segoe UI", 10), bg="white", fg="#9ca3af").pack(side="right")

        btn_panel = tk.Frame(preview, bg="#f0f4f8", height=90)
        btn_panel.pack(side="bottom", fill="x", pady=20, padx=30)

        def trigger_print():
            preview.focus_force()
            preview.update_idletasks()
            preview.event_generate("<Control-p>")

        tk.Button(btn_panel, text="🖨 ОТПРАВИТЬ НА ПЕЧАТЬ",
                  font=("Segoe UI", 16, "bold"),
                  bg="#2563eb", fg="white",
                  activebackground="#1d4ed8",
                  relief="flat", bd=0,
                  padx=50, pady=20,
                  cursor="hand2",
                  command=trigger_print).pack(side="left", padx=20)

        tk.Button(btn_panel, text="Сохранить как PDF",
                  font=("Segoe UI", 12, "bold"),
                  bg="#059669", fg="white",
                  relief="flat", bd=0,
                  padx=30, pady=14,
                  cursor="hand2",
                  command=lambda: messagebox.showinfo("Как сохранить PDF",
                      "Нажмите большую синюю кнопку\nили Ctrl + P\nВыберите «Сохранить как PDF»")).pack(side="left", padx=15)

        tk.Button(btn_panel, text="Закрыть",
                  font=("Segoe UI", 11),
                  bg="#dc2626", fg="white",
                  relief="flat", bd=0,
                  padx=30, pady=14,
                  cursor="hand2",
                  command=preview.destroy).pack(side="right", padx=10)

        tk.Label(preview, text="Нажмите большую синюю кнопку — откроется окно печати",
                 font=("Segoe UI", 11), bg="#f0f4f8", fg="#1f2937").pack(side="bottom", pady=12, fill="x")

        preview.after(600, trigger_print)
        preview.after(700, lambda: preview.attributes('-topmost', False))

        preview.protocol("WM_DELETE_WINDOW", preview.destroy)

    # ────────────────────────────────────────────────────────────
    # ЗАДАЧИ
    # ────────────────────────────────────────────────────────────

    def _show_tasks_tab(self):
        for w in self.tab_tasks.winfo_children():
            w.destroy()

        cont = tk.Frame(self.tab_tasks, bg=self.colors['bg'])
        cont.pack(fill="both", expand=True, padx=20, pady=10)

        tk.Label(cont, text="📋 Мои задачи", font=("Segoe UI", 16, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor="w", pady=(0,12))

        tk.Button(cont, text="✨ Добавить задачу", font=("Segoe UI", 11, "bold"),
                  bg=self.colors['success'], fg="white", relief="flat", bd=0,
                  padx=15, pady=8, cursor="hand2", command=self._open_task_modal
        ).pack(anchor="e", pady=(0,12))

        canvas = tk.Canvas(cont, bg=self.colors['bg'], highlightthickness=0)
        sb = ttk.Scrollbar(cont, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=self.colors['bg'])

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0,0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)

        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        if not self.tasks:
            tk.Label(inner, text="✨ Все задачи выполнены!\nОтличная работа!",
                     font=("Segoe UI", 12), bg=self.colors['bg'], fg=self.colors['success']
            ).pack(pady=80)
            return

        for i, task in enumerate(self.tasks):
            self._create_task_card(inner, i, task)

    def _create_task_card(self, parent, idx, task):
        card = tk.Frame(parent, bg=self.colors['card_bg'], bd=1, relief="solid")
        card.pack(fill="x", padx=10, pady=8)

        prio_colors = {
            "Низкий": self.colors['success'],
            "Средний": self.colors['warning'],
            "Высокий": self.colors['error']
        }
        color = prio_colors.get(task.get('priority', 'Средний'), self.colors['accent'])

        tk.Frame(card, bg=color, width=5).pack(side="left", fill="y")

        cont = tk.Frame(card, bg=self.colors['card_bg'])
        cont.pack(fill="both", expand=True, padx=15, pady=10)

        done = tk.BooleanVar(value=task.get('done', False))
        tk.Checkbutton(cont, text=task['title'], variable=done,
                       font=("Segoe UI", 11, "bold"),
                       bg=self.colors['card_bg'],
                       fg=self.colors['text_secondary'] if done.get() else self.colors['fg'],
                       command=lambda: self._toggle_task_done(idx, done.get())
        ).pack(anchor="w")

        info_parts = []
        if task.get('time'):     info_parts.append(f"⏰ {task['time']}")
        if task.get('priority'): info_parts.append(f"⚡ {task['priority']}")
        if task.get('reminder'): info_parts.append(f"🔔 {task['reminder']}")
        if info_parts:
            tk.Label(cont, text="  •  ".join(info_parts), font=("Segoe UI", 9),
                     bg=self.colors['card_bg'], fg=self.colors['text_secondary']
            ).pack(anchor="w", pady=(4,0))

        if task.get('progress') is not None:
            p = max(0, min(100, task['progress']))

            bar = tk.Frame(cont, bg=self.colors.get('hover_bg', '#e5e7eb'), height=4)
            bar.pack(fill="x", pady=(8,6))

            c = tk.Canvas(bar, height=4, bg=self.colors.get('hover_bg', '#e5e7eb'),
                          highlightthickness=0)
            c.pack(fill="x")

            fill_c = "#10b981" if p < 40 else \
                     "#f59e0b" if p < 80 else \
                     "#ef4444"

            c.create_rectangle(0, 0, (p / 100) * 400, 4, fill=fill_c, outline="")

        if task.get('description'):
            tk.Label(cont,
                     text=task['description'][:100] + ("..." if len(task.get('description','')) > 100 else ""),
                     font=("Segoe UI", 9), bg=self.colors['card_bg'], fg=self.colors['text_secondary'],
                     wraplength=500, justify="left"
            ).pack(anchor="w", pady=(6,0))

        bf = tk.Frame(cont, bg=self.colors['card_bg'])
        bf.pack(anchor="e", pady=(8,0))

        tk.Button(bf, text="✏️ Изменить", font=("Segoe UI", 9),
                  bg=self.colors['accent'], fg="white", relief="flat", bd=0,
                  command=lambda: self._open_task_modal(idx)
        ).pack(side="left", padx=4)

        tk.Button(bf, text="🗑 Удалить", font=("Segoe UI", 9),
                  bg=self.colors['error'], fg="white", relief="flat", bd=0,
                  command=lambda: self._delete_task(idx)
        ).pack(side="left", padx=4)

    def _toggle_task_done(self, idx, done):
        self.tasks[idx]['done'] = done
        self.save_tasks()
        self._show_tasks_tab()

    def _delete_task(self, idx):
        if messagebox.askyesno("Подтверждение", "Удалить задачу?"):
            del self.tasks[idx]

            for date_events in self.events.values():
                for ev in date_events:
                    if 'attached_tasks' in ev:
                        ev['attached_tasks'] = [t for t in ev['attached_tasks'] if t != idx]
                        ev['attached_tasks'] = [t if t < idx else t-1 for t in ev['attached_tasks']]

            self.save_tasks()
            self.save_events()
            self._show_tasks_tab()
            self._show_events_tab()

    def _open_task_modal(self, idx=None):
        modal = tk.Toplevel(self.root)
        modal.title("Новая задача" if idx is None else "Редактировать задачу")
        modal.geometry("580x680")
        modal.transient(self.root)
        modal.grab_set()
        modal.config(bg=self.colors['bg'])

        tk.Label(modal, text="Задача", font=("Segoe UI", 16, "bold"),
                 bg=self.colors['bg'], fg=self.colors['accent']).pack(pady=20)

        form = tk.Frame(modal, bg=self.colors['bg'])
        form.pack(fill="both", expand=True, padx=40, pady=10)

        task_data = self.tasks[idx] if idx is not None else {}

        tk.Label(form, text="Название:", font=("Segoe UI", 11, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor="w", pady=(10,2))
        title = tk.Entry(form, font=("Segoe UI", 11), width=52,
                         bg=self.colors['secondary_bg'], fg=self.colors['fg'])
        title.insert(0, task_data.get('title', ''))
        title.pack(fill="x", pady=(0,14))
        title.focus()

        tk.Label(form, text="Описание:", font=("Segoe UI", 11, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor="w", pady=(8,2))
        desc = tk.Text(form, height=4, font=("Segoe UI", 10),
                       bg=self.colors['secondary_bg'], fg=self.colors['fg'])
        desc.insert("1.0", task_data.get('description', ''))
        desc.pack(fill="both", expand=True, pady=(0,14))

        tk.Label(form, text="Время:", font=("Segoe UI", 11, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor="w", pady=(8,2))
        t_entry = tk.Entry(form, font=("Segoe UI", 11), width=52,
                           bg=self.colors['secondary_bg'], fg=self.colors['fg'])
        t_entry.insert(0, task_data.get('time', ''))
        t_entry.pack(fill="x", pady=(0,14))

        tk.Label(form, text="Приоритет:", font=("Segoe UI", 11, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor="w", pady=(8,2))
        p_var = tk.StringVar(value=task_data.get('priority', 'Средний'))
        ttk.Combobox(form, textvariable=p_var, values=["Низкий","Средний","Высокий"],
                     state="readonly", font=("Segoe UI", 10), width=50).pack(fill="x", pady=(0,14))

        tk.Label(form, text="Напоминание:", font=("Segoe UI", 11, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor="w", pady=(8,2))
        r_entry = tk.Entry(form, font=("Segoe UI", 11), width=52,
                           bg=self.colors['secondary_bg'], fg=self.colors['fg'])
        r_entry.insert(0, task_data.get('reminder', ''))
        r_entry.pack(fill="x", pady=(0,14))

        tk.Label(form, text="Прогресс (%):", font=("Segoe UI", 11, "bold"),
                 bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor="w", pady=(8,2))
        prog_var = tk.StringVar(value=str(task_data.get('progress', 0)))
        tk.Spinbox(form, from_=0, to=100, textvariable=prog_var, width=10,
                   font=("Segoe UI", 11)).pack(anchor="w", pady=(0,20))

        def save_task():
            title_text = title.get().strip()
            if not title_text:
                messagebox.showwarning("Ошибка", "Введите название задачи")
                return
            try:
                pr = int(prog_var.get())
                if not 0 <= pr <= 100:
                    raise ValueError
            except:
                messagebox.showerror("Ошибка", "Прогресс — число от 0 до 100")
                return

            new_task = {
                "title": title_text,
                "description": desc.get("1.0", tk.END).strip(),
                "time": t_entry.get().strip(),
                "priority": p_var.get(),
                "reminder": r_entry.get().strip(),
                "progress": pr,
                "done": task_data.get("done", False)
            }

            if idx is not None:
                self.tasks[idx] = new_task
            else:
                self.tasks.append(new_task)

            self.save_tasks()
            messagebox.showinfo("Успех", "Задача сохранена")
            modal.destroy()
            self._show_tasks_tab()

        bf = tk.Frame(modal, bg=self.colors['bg'])
        bf.pack(pady=20, fill="x")

        tk.Button(bf, text="Сохранить", font=("Segoe UI", 11, "bold"),
                  bg=self.colors['accent'], fg="white", relief="flat",
                  command=save_task).pack(side="left", padx=8, fill="x", expand=True)
        tk.Button(bf, text="Отмена", font=("Segoe UI", 11, "bold"),
                  bg=self.colors['text_secondary'], fg="white", relief="flat",
                  command=modal.destroy).pack(side="left", padx=8, fill="x", expand=True)

    # ────────────────────────────────────────────────────────────
    # ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ
    # ────────────────────────────────────────────────────────────

    def _on_tab_changed(self, event):
        tab_id = self.notebook.select()
        tab_name = self.notebook.tab(tab_id, "text")

        if "Календарь"   in tab_name: self._show_calendar_tab()
        if "Мероприятия" in tab_name: self._show_events_tab()
        if "Задачи"      in tab_name: self._show_tasks_tab()

    def _refresh_all_tabs(self):
        self._on_tab_changed(None)

def _time_overlap(s1, e1, s2, e2):
    def to_t(hm):
        h, m = map(int, hm.split(":"))
        return time(h, m)

    t1s, t1e = to_t(s1), to_t(e1)
    t2s, t2e = to_t(s2), to_t(e2)

    return t1s < t2e and t2s < t1e

# ================================================================
# ЗАПУСК
# ================================================================

if __name__ == "__main__":
    root = tk.Tk()
    app = ModernEventApp(root)
    root.mainloop()