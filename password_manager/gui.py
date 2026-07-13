"""
gui.py

Графический интерфейс менеджера паролей на встроенной библиотеке tkinter.
Запуск:
    python gui.py
"""

import threading
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

import storage
from storage import DEFAULT_VAULT_PATH
from main import generate_password
import news_fetcher


class PasswordManagerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Менеджер паролей")
        self.geometry("760x420")
        self.minsize(640, 360)

        # Мастер-пароль хранится только в памяти на время работы программы
        self.master_password = None
        self.entries = []  # список словарей {service, username, password}

        self._build_login_screen()

    # Экран входа

    def _build_login_screen(self):
        self._clear_window()

        frame = ttk.Frame(self, padding=30)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        vault_is_new = not storage.vault_exists(DEFAULT_VAULT_PATH)
        title_text = (
            "Создание нового хранилища" if vault_is_new else "Вход в хранилище"
        )
        ttk.Label(frame, text=title_text, font=("Segoe UI", 14, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 15)
        )

        ttk.Label(frame, text="Мастер-пароль:").grid(row=1, column=0, sticky="w")
        self.pw_entry = ttk.Entry(frame, show="*", width=30)
        self.pw_entry.grid(row=1, column=1, pady=5)
        self.pw_entry.focus()

        if vault_is_new:
            ttk.Label(frame, text="Повторите пароль:").grid(row=2, column=0, sticky="w")
            self.pw_entry2 = ttk.Entry(frame, show="*", width=30)
            self.pw_entry2.grid(row=2, column=1, pady=5)
            action_text = "Создать хранилище"
            action_cmd = self._on_create_vault
        else:
            self.pw_entry2 = None
            action_text = "Открыть"
            action_cmd = self._on_open_vault

        btn = ttk.Button(frame, text=action_text, command=action_cmd)
        btn.grid(row=3, column=0, columnspan=2, pady=(15, 0))

        # Enter = нажать кнопку
        self.bind("<Return>", lambda event: action_cmd())

    def _on_create_vault(self):
        pw1 = self.pw_entry.get()
        pw2 = self.pw_entry2.get()

        if not pw1:
            messagebox.showerror("Ошибка", "Мастер-пароль не может быть пустым.")
            return
        if pw1 != pw2:
            messagebox.showerror("Ошибка", "Пароли не совпадают.")
            return

        storage.create_vault(pw1, DEFAULT_VAULT_PATH)
        self.master_password = pw1
        self.entries = storage.load_entries(pw1, DEFAULT_VAULT_PATH)
        self._build_main_screen()

    def _on_open_vault(self):
        pw = self.pw_entry.get()
        try:
            self.entries = storage.load_entries(pw, DEFAULT_VAULT_PATH)
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e))
            return
        except FileNotFoundError as e:
            messagebox.showerror("Ошибка", str(e))
            return

        self.master_password = pw
        self._build_main_screen()


    # Главный экран со списком записей

    def _build_main_screen(self):
        self._clear_window()
        self.unbind("<Return>")

        toolbar = ttk.Frame(self, padding=8)
        toolbar.pack(fill="x")

        ttk.Button(toolbar, text="Добавить", command=self._on_add).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Показать пароль", command=self._on_show).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Изменить", command=self._on_edit).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Удалить", command=self._on_delete).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Сгенерировать пароль", command=self._on_generate).pack(
            side="left", padx=3
        )
        ttk.Button(toolbar, text="Заблокировать", command=self._on_lock).pack(
            side="right", padx=3
        )

        # Основная область: слева таблица записей, справа боковая панель
        content = ttk.Frame(self)
        content.pack(fill="both", expand=True)

        columns = ("service", "username")
        self.tree = ttk.Treeview(content, columns=columns, show="headings", selectmode="browse")
        self.tree.heading("service", text="Сервис")
        self.tree.heading("username", text="Логин")
        self.tree.column("service", width=220)
        self.tree.column("username", width=260)
        self.tree.pack(side="left", fill="both", expand=True, padx=8, pady=8)

        self._build_side_panel(content)

        self._refresh_tree()

    def _build_side_panel(self, parent):
        """Боковая панель: блок под рекламу + блок с новостью из интернета."""
        side_panel = ttk.Frame(parent, width=200, padding=8)
        side_panel.pack(side="right", fill="y")
        side_panel.pack_propagate(False)  # не сжимать панель под контент

        # --- Блок "реклама" ---
        ad_frame = tk.Frame(
            side_panel, bg="#e8e8e8", highlightbackground="#bbbbbb", highlightthickness=1
        )
        ad_frame.pack(fill="x", pady=(0, 12))

        tk.Label(ad_frame, text="РЕКЛАМА", bg="#e8e8e8", fg="#888888", font=("Segoe UI", 8)).pack(
            anchor="w", padx=6, pady=(4, 0)
        )
        tk.Label(
            ad_frame,
            text="Здесь может быть\nваш рекламный баннер",
            bg="#e8e8e8",
            fg="#555555",
            font=("Segoe UI", 9),
            justify="center",
        ).pack(padx=6, pady=12)

        # --- Блок "новость" ---
        news_frame = ttk.LabelFrame(side_panel, text="Новости", padding=6)
        news_frame.pack(fill="both", expand=True)

        self.news_label = tk.Label(
            news_frame,
            text="Загрузка новости...",
            wraplength=170,
            justify="left",
            anchor="nw",
        )
        self.news_label.pack(fill="both", expand=True)

        ttk.Button(side_panel, text="Обновить новость", command=self._load_news).pack(
            fill="x", pady=(8, 0)
        )

        self._load_news()

    def _load_news(self):
        """Запускает получение новости в отдельном потоке, чтобы не подвешивать окно."""
        self.news_label.config(text="Загрузка новости...")

        def worker():
            try:
                headline = news_fetcher.fetch_latest_headline()
            except RuntimeError as e:
                headline = f"Не удалось загрузить новость.\n{e}"
            # Обновление виджета tkinter обязательно делать из главного потока
            self.after(0, lambda: self.news_label.config(text=headline))

        threading.Thread(target=worker, daemon=True).start()

    def _refresh_tree(self):
        self.tree.delete(*self.tree.get_children())
        for idx, entry in enumerate(self.entries):
            self.tree.insert(
                "", "end", iid=str(idx), values=(entry["service"], entry["username"])
            )

    def _get_selected_index(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Внимание", "Сначала выберите запись в списке.")
            return None
        return int(selection[0])

    # ------------------------------------------------------------------
    # Действия
    # ------------------------------------------------------------------
    def _on_add(self):
        service = simpledialog.askstring("Новая запись", "Сервис (например, gmail.com):")
        if not service:
            return
        username = simpledialog.askstring("Новая запись", "Логин / e-mail:") or ""
        password = simpledialog.askstring(
            "Новая запись",
            "Пароль (оставьте пустым, чтобы сгенерировать):",
            show="*",
        )
        if not password:
            password = generate_password()
            messagebox.showinfo("Сгенерирован пароль", password)

        self.entries.append(
            {"service": service, "username": username, "password": password}
        )
        self._save_and_refresh()

    def _on_show(self):
        idx = self._get_selected_index()
        if idx is None:
            return
        entry = self.entries[idx]
        messagebox.showinfo(
            entry["service"],
            f"Логин: {entry['username']}\nПароль: {entry['password']}",
        )

    def _on_edit(self):
        idx = self._get_selected_index()
        if idx is None:
            return
        entry = self.entries[idx]

        new_service = simpledialog.askstring(
            "Изменить запись", "Сервис:", initialvalue=entry["service"]
        )
        if not new_service:
            return
        new_username = simpledialog.askstring(
            "Изменить запись", "Логин:", initialvalue=entry["username"]
        )
        new_password = simpledialog.askstring(
            "Изменить запись",
            "Новый пароль (оставьте пустым, чтобы не менять):",
            show="*",
        )

        entry["service"] = new_service
        entry["username"] = new_username or ""
        if new_password:
            entry["password"] = new_password

        self._save_and_refresh()

    def _on_delete(self):
        idx = self._get_selected_index()
        if idx is None:
            return
        entry = self.entries[idx]
        if messagebox.askyesno(
            "Подтверждение", f"Удалить запись для '{entry['service']}'?"
        ):
            del self.entries[idx]
            self._save_and_refresh()

    def _on_generate(self):
        length = simpledialog.askinteger(
            "Генератор пароля", "Длина пароля:", initialvalue=16, minvalue=4, maxvalue=128
        )
        if not length:
            return
        password = generate_password(length)
        self.clipboard_clear()
        self.clipboard_append(password)
        messagebox.showinfo(
            "Сгенерированный пароль",
            f"{password}\n\n(скопирован в буфер обмена)",
        )

    def _on_lock(self):
        self.master_password = None
        self.entries = []
        self._build_login_screen()

    def _save_and_refresh(self):
        storage.save_entries(self.entries, self.master_password, DEFAULT_VAULT_PATH)
        self._refresh_tree()

    # ------------------------------------------------------------------
    def _clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()


if __name__ == "__main__":
    app = PasswordManagerApp()
    app.mainloop()
