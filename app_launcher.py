import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import json
import os
import subprocess
import webbrowser
from pathlib import Path
from datetime import datetime
import logging

class AppLauncher:
    def __init__(self, root):
        self.root = root
        self.root.title("Лаунчер приложений")
        self.root.geometry("800x600")
        self.root.configure(bg='#f0f0f0')
        
        self.apps_file = "apps.json"
        self.history_file = "history.json"
        self.log_file = "app_launcher.log"
        self.apps = self.load_apps()
        self.filtered_apps = self.apps.copy()
        self.launch_history = self.load_history()
        
        # Настройка логирования
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        self.logger.info("Application launcher started")
        
        # Инициализируем счетчики запусков если их нет
        for app in self.apps:
            if 'launch_count' not in app:
                app['launch_count'] = 0
            if 'favorite' not in app:
                app['favorite'] = False
        
        self.create_widgets()
        self.refresh_apps_list()
    
    def create_widgets(self):
        # Заголовок
        header = tk.Label(
            self.root, 
            text="🚀 Лаунчер приложений", 
            font=("Arial", 20, "bold"),
            bg='#f0f0f0',
            fg='#333'
        )
        header.pack(pady=10)
        
        # Фрейм для кнопок управления
        control_frame = tk.Frame(self.root, bg='#f0f0f0')
        control_frame.pack(pady=10)
        
        # Кнопки управления
        btn_add = tk.Button(
            control_frame,
            text="➕ Добавить",
            command=self.add_app,
            bg='#4CAF50',
            fg='white',
            font=("Arial", 10, "bold"),
            padx=15,
            pady=5,
            cursor='hand2'
        )
        btn_add.pack(side=tk.LEFT, padx=5)
        
        btn_edit = tk.Button(
            control_frame,
            text="✏️ Редактировать",
            command=self.edit_app,
            bg='#2196F3',
            fg='white',
            font=("Arial", 10, "bold"),
            padx=15,
            pady=5,
            cursor='hand2'
        )
        btn_edit.pack(side=tk.LEFT, padx=5)
        
        btn_delete = tk.Button(
            control_frame,
            text="🗑️ Удалить",
            command=self.delete_app,
            bg='#f44336',
            fg='white',
            font=("Arial", 10, "bold"),
            padx=15,
            pady=5,
            cursor='hand2'
        )
        btn_delete.pack(side=tk.LEFT, padx=5)
        
        btn_favorite = tk.Button(
            control_frame,
            text="⭐ Избранное",
            command=self.toggle_favorite,
            bg='#FFC107',
            fg='white',
            font=("Arial", 10, "bold"),
            padx=15,
            pady=5,
            cursor='hand2'
        )
        btn_favorite.pack(side=tk.LEFT, padx=5)
        
        btn_export = tk.Button(
            control_frame,
            text="📤 Экспорт",
            command=self.export_apps,
            bg='#9C27B0',
            fg='white',
            font=("Arial", 10, "bold"),
            padx=15,
            pady=5,
            cursor='hand2'
        )
        btn_export.pack(side=tk.LEFT, padx=5)
        
        btn_import = tk.Button(
            control_frame,
            text="📥 Импорт",
            command=self.import_apps,
            bg='#9C27B0',
            fg='white',
            font=("Arial", 10, "bold"),
            padx=15,
            pady=5,
            cursor='hand2'
        )
        btn_import.pack(side=tk.LEFT, padx=5)
        
        # Поиск
        search_frame = tk.Frame(self.root, bg='#f0f0f0')
        search_frame.pack(pady=10, padx=20, fill=tk.X)
        
        tk.Label(
            search_frame,
            text="🔍 Поиск:",
            bg='#f0f0f0',
            font=("Arial", 10)
        ).pack(side=tk.LEFT, padx=5)
        
        self.search_var = tk.StringVar()
        self.search_var.trace('w', lambda *args: self.filter_apps())
        search_entry = tk.Entry(
            search_frame,
            textvariable=self.search_var,
            font=("Arial", 10),
            width=30
        )
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        btn_clear_search = tk.Button(
            search_frame,
            text="✖️",
            command=lambda: self.search_var.set(""),
            bg='#757575',
            fg='white',
            font=("Arial", 9),
            width=3,
            cursor='hand2'
        )
        btn_clear_search.pack(side=tk.LEFT, padx=2)
        
        # Сортировка
        sort_frame = tk.Frame(self.root, bg='#f0f0f0')
        sort_frame.pack(pady=5, padx=20, fill=tk.X)
        
        tk.Label(
            sort_frame,
            text="Сортировка:",
            bg='#f0f0f0',
            font=("Arial", 9)
        ).pack(side=tk.LEFT, padx=5)
        
        self.sort_var = tk.StringVar(value="name")
        self.sort_var.trace('w', lambda *args: self.sort_and_refresh())
        
        tk.Radiobutton(
            sort_frame,
            text="По имени",
            variable=self.sort_var,
            value="name",
            bg='#f0f0f0',
            font=("Arial", 9),
            command=self.sort_and_refresh
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Radiobutton(
            sort_frame,
            text="По типу",
            variable=self.sort_var,
            value="type",
            bg='#f0f0f0',
            font=("Arial", 9),
            command=self.sort_and_refresh
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Radiobutton(
            sort_frame,
            text="По популярности",
            variable=self.sort_var,
            value="popularity",
            bg='#f0f0f0',
            font=("Arial", 9),
            command=self.sort_and_refresh
        ).pack(side=tk.LEFT, padx=5)
        
        # Фрейм для списка приложений
        list_frame = tk.Frame(self.root, bg='#f0f0f0')
        list_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Скроллбар
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Список приложений
        self.apps_listbox = tk.Listbox(
            list_frame,
            font=("Arial", 11),
            bg='white',
            selectmode=tk.SINGLE,
            yscrollcommand=scrollbar.set,
            height=15
        )
        self.apps_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.apps_listbox.yview)
        
        # Двойной клик для запуска
        self.apps_listbox.bind('<Double-Button-1>', lambda e: self.launch_selected())
        
        # Контекстное меню (правый клик)
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="▶️ Запустить", command=self.launch_selected)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="✏️ Редактировать", command=self.edit_app)
        self.context_menu.add_command(label="⭐ Избранное", command=self.toggle_favorite)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="🗑️ Удалить", command=self.delete_app)
        
        self.apps_listbox.bind('<Button-3>', self.show_context_menu)
        
        # Горячие клавиши
        self.root.bind('<Return>', lambda e: self.launch_selected())
        self.root.bind('<Control-n>', lambda e: self.add_app())
        self.root.bind('<Control-e>', lambda e: self.edit_app())
        self.root.bind('<Delete>', lambda e: self.delete_app())
        self.root.bind('<Control-f>', lambda e: search_entry.focus())
        self.root.bind('<Escape>', lambda e: self.search_var.set("") if self.search_var.get() else self.root.quit())
        
        # Кнопка запуска
        btn_launch = tk.Button(
            self.root,
            text="▶️ Запустить",
            command=self.launch_selected,
            bg='#FF9800',
            fg='white',
            font=("Arial", 12, "bold"),
            padx=30,
            pady=10,
            cursor='hand2'
        )
        btn_launch.pack(pady=10)
        
        # История запусков
        history_frame = tk.Frame(self.root, bg='#f0f0f0')
        history_frame.pack(pady=5, padx=20, fill=tk.X)
        
        tk.Label(
            history_frame,
            text="📜 Последние запуски:",
            bg='#f0f0f0',
            font=("Arial", 9, "bold")
        ).pack(side=tk.LEFT, padx=5)
        
        self.history_label = tk.Label(
            history_frame,
            text="",
            bg='#f0f0f0',
            font=("Arial", 9),
            fg='#666',
            wraplength=600
        )
        self.history_label.pack(side=tk.LEFT, padx=5)
        
        btn_clear_history = tk.Button(
            history_frame,
            text="Очистить",
            command=self.clear_history,
            bg='#757575',
            fg='white',
            font=("Arial", 8),
            padx=10,
            pady=2,
            cursor='hand2'
        )
        btn_clear_history.pack(side=tk.LEFT, padx=5)
        
        self.update_history_display()
    
    def show_context_menu(self, event):
        """Показать контекстное меню"""
        try:
            selection = self.apps_listbox.curselection()
            if selection:
                self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()
    
    def load_history(self):
        """Загрузка истории запусков"""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    history = json.load(f)
                    if isinstance(history, list):
                        return history[-10:]  # Последние 10 запусков
                    return []
            except:
                return []
        return []
    
    def save_history(self):
        """Сохранение истории запусков"""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.launch_history[-20:], f, ensure_ascii=False, indent=2)  # Храним последние 20
        except Exception as e:
            pass  # Не критично если не сохранится
    
    def add_to_history(self, app_name):
        """Добавление в историю"""
        from datetime import datetime
        entry = {
            'name': app_name,
            'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        self.launch_history.append(entry)
        self.launch_history = self.launch_history[-20:]  # Ограничиваем 20 записями
        self.save_history()
        self.update_history_display()
    
    def update_history_display(self):
        """Обновление отображения истории"""
        if not self.launch_history:
            self.history_label.config(text="История пуста")
            return
        
        recent = self.launch_history[-5:]  # Показываем последние 5
        history_text = " | ".join([f"{item['name']} ({item['time'].split()[1]})" for item in recent])
        self.history_label.config(text=history_text)
    
    def clear_history(self):
        """Очистка истории"""
        if messagebox.askyesno("Подтверждение", "Очистить историю запусков?"):
            self.launch_history = []
            self.save_history()
            self.update_history_display()
    
    def export_apps(self):
        """Экспорт списка приложений"""
        filename = filedialog.asksaveasfilename(
            title="Экспорт приложений",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(self.apps, f, ensure_ascii=False, indent=2)
                messagebox.showinfo("Успех", f"Приложения экспортированы в:\n{filename}")
                self.logger.info(f"Exported {len(self.apps)} apps to {filename}")
            except Exception as e:
                error_msg = f"Не удалось экспортировать:\n{str(e)}"
                self.logger.error(f"Export failed: {str(e)}")
                messagebox.showerror("Ошибка", error_msg)
    
    def import_apps(self):
        """Импорт списка приложений"""
        filename = filedialog.askopenfilename(
            title="Импорт приложений",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    imported_apps = json.load(f)
                
                if not isinstance(imported_apps, list):
                    messagebox.showerror("Ошибка", "Неверный формат файла")
                    return
                
                if messagebox.askyesno("Подтверждение", 
                    f"Найдено {len(imported_apps)} приложений.\n"
                    f"Добавить к существующим или заменить?"):
                    # Добавить к существующим
                    self.apps.extend(imported_apps)
                else:
                    # Заменить
                    self.apps = imported_apps
                
                # Инициализируем поля
                for app in self.apps:
                    if 'launch_count' not in app:
                        app['launch_count'] = 0
                    if 'favorite' not in app:
                        app['favorite'] = False
                
                self.save_apps()
                self.filter_apps()
                messagebox.showinfo("Успех", f"Импортировано {len(imported_apps)} приложений")
                self.logger.info(f"Imported {len(imported_apps)} apps from {filename}")
            except json.JSONDecodeError:
                error_msg = "Неверный формат JSON файла"
                self.logger.error(f"Import failed: Invalid JSON format in {filename}")
                messagebox.showerror("Ошибка", error_msg)
            except Exception as e:
                error_msg = f"Не удалось импортировать:\n{str(e)}"
                self.logger.error(f"Import failed: {str(e)}")
                messagebox.showerror("Ошибка", error_msg)
    
    def load_apps(self):
        """Загрузка списка приложений из файла"""
        if os.path.exists(self.apps_file):
            try:
                with open(self.apps_file, 'r', encoding='utf-8') as f:
                    apps = json.load(f)
                    if not isinstance(apps, list):
                        return []
                    return apps
            except json.JSONDecodeError as e:
                messagebox.showerror("Ошибка", f"Ошибка чтения файла {self.apps_file}:\n{str(e)}\n\nФайл будет пересоздан.")
                return []
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось загрузить приложения:\n{str(e)}")
                return []
        return []
    
    def save_apps(self):
        """Сохранение списка приложений в файл"""
        try:
            with open(self.apps_file, 'w', encoding='utf-8') as f:
                json.dump(self.apps, f, ensure_ascii=False, indent=2)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить приложения:\n{str(e)}")
    
    def sort_and_refresh(self):
        """Сортировка и обновление списка"""
        self.filter_apps()
    
    def filter_apps(self):
        """Фильтрация приложений по поисковому запросу"""
        search_text = self.search_var.get().lower().strip()
        if not search_text:
            self.filtered_apps = self.apps.copy()
        else:
            self.filtered_apps = [
                app for app in self.apps
                if search_text in app['name'].lower() or
                   search_text in app.get('type', '').lower()
            ]
        
        # Применяем сортировку
        sort_by = self.sort_var.get() if hasattr(self, 'sort_var') else 'name'
        if sort_by == 'name':
            # Избранные сверху, затем по имени
            self.filtered_apps.sort(key=lambda x: (not x.get('favorite', False), x['name'].lower()))
        elif sort_by == 'type':
            # Избранные сверху, затем по типу и имени
            self.filtered_apps.sort(key=lambda x: (not x.get('favorite', False), x.get('type', ''), x['name'].lower()))
        elif sort_by == 'popularity':
            # Избранные сверху, затем по количеству запусков
            self.filtered_apps.sort(key=lambda x: (not x.get('favorite', False), -x.get('launch_count', 0), x['name'].lower()))
        
        self.refresh_apps_list()
    
    def refresh_apps_list(self):
        """Обновление списка приложений в интерфейсе"""
        self.apps_listbox.delete(0, tk.END)
        for app in self.filtered_apps:
            app_type_icon = {
                'app': '💻',
                'cmd': '⚙️',
                'web': '🌐'
            }
            icon = app_type_icon.get(app.get('type', 'app'), '📌')
            favorite_icon = '⭐' if app.get('favorite', False) else ''
            launch_count = app.get('launch_count', 0)
            count_text = f" ({launch_count})" if launch_count > 0 else ""
            self.apps_listbox.insert(tk.END, f"{favorite_icon}{icon} {app['name']}{count_text}")
    
    def add_app(self):
        """Добавление нового приложения"""
        dialog = AppDialog(self.root, "Добавить приложение")
        if dialog.result:
            # Инициализируем поля по умолчанию
            if 'launch_count' not in dialog.result:
                dialog.result['launch_count'] = 0
            if 'favorite' not in dialog.result:
                dialog.result['favorite'] = False
            self.apps.append(dialog.result)
            self.save_apps()
            self.filter_apps()  # Обновляем фильтр
            self.logger.info(f"Added app: {dialog.result['name']} (type: {dialog.result['type']})")
    
    def edit_app(self):
        """Редактирование выбранного приложения"""
        selection = self.apps_listbox.curselection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите приложение для редактирования")
            return
        
        index = selection[0]
        filtered_app = self.filtered_apps[index]
        # Находим индекс в основном списке
        app_index = self.apps.index(filtered_app)
        dialog = AppDialog(self.root, "Редактировать приложение", self.apps[app_index])
        if dialog.result:
            old_name = self.apps[app_index]['name']
            self.apps[app_index] = dialog.result
            self.save_apps()
            self.filter_apps()  # Обновляем фильтр
            self.logger.info(f"Edited app: {old_name} -> {dialog.result['name']}")
    
    def delete_app(self):
        """Удаление выбранного приложения"""
        selection = self.apps_listbox.curselection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите приложение для удаления")
            return
        
        index = selection[0]
        filtered_app = self.filtered_apps[index]
        # Находим индекс в основном списке
        app_index = self.apps.index(filtered_app)
        if messagebox.askyesno("Подтверждение", f"Удалить '{filtered_app['name']}'?"):
            app_name = filtered_app['name']
            del self.apps[app_index]
            self.save_apps()
            self.filter_apps()  # Обновляем фильтр
            self.logger.info(f"Deleted app: {app_name}")
    
    def launch_selected(self):
        """Запуск выбранного приложения"""
        selection = self.apps_listbox.curselection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите приложение для запуска")
            return
        
        index = selection[0]
        filtered_app = self.filtered_apps[index]
        # Находим индекс в основном списке
        app_index = self.apps.index(filtered_app)
        app = self.apps[app_index]
        app_type = app.get('type', 'app')
        
        try:
            if app_type == 'app':
                self.launch_application(app)
            elif app_type == 'cmd':
                self.launch_command(app)
            elif app_type == 'web':
                self.launch_web(app)
            
            # Увеличиваем счетчик запусков
            app['launch_count'] = app.get('launch_count', 0) + 1
            self.save_apps()
            # Добавляем в историю
            self.add_to_history(app['name'])
            self.filter_apps()  # Обновляем список для отображения счетчика
            self.logger.info(f"Launched app: {app['name']} (type: {app_type})")
        except Exception as e:
            error_msg = f"Не удалось запустить: {str(e)}"
            self.logger.error(f"Failed to launch {app.get('name', 'unknown')}: {str(e)}")
            messagebox.showerror("Ошибка", error_msg)
    
    def toggle_favorite(self):
        """Переключение избранного статуса"""
        selection = self.apps_listbox.curselection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите приложение")
            return
        
        index = selection[0]
        filtered_app = self.filtered_apps[index]
        # Находим индекс в основном списке
        app_index = self.apps.index(filtered_app)
        app = self.apps[app_index]
        
        app['favorite'] = not app.get('favorite', False)
        self.save_apps()
        self.filter_apps()  # Обновляем список
        status = "added to" if app['favorite'] else "removed from"
        self.logger.info(f"App '{app['name']}' {status} favorites")
    
    def launch_application(self, app):
        """Запуск приложения"""
        path = app.get('path', '')
        if not path:
            messagebox.showerror("Ошибка", "Путь к приложению не указан")
            return
        
        if not os.path.exists(path):
            messagebox.showerror("Ошибка", f"Файл не найден: {path}\n\nПроверьте правильность пути.")
            return
        
        # Получаем аргументы
        args_str = app.get('args', '').strip()
        args_list = []
        if args_str:
            # Простой парсинг аргументов (разделение по пробелам)
            args_list = args_str.split()
        
        # Запуск приложения
        try:
            if os.name == 'nt':  # Windows
                cmd = [path] + args_list
                subprocess.Popen(cmd, shell=True)
            else:  # Linux/Mac
                cmd = [path] + args_list
                subprocess.Popen(cmd)
        except Exception as e:
            messagebox.showerror("Ошибка запуска", f"Не удалось запустить приложение:\n{str(e)}")
    
    def expand_env_vars(self, text):
        """Подстановка переменных окружения"""
        import re
        if os.name == 'nt':  # Windows: %VAR%
            pattern = r'%(\w+)%'
            def replace_var(match):
                var_name = match.group(1)
                return os.environ.get(var_name, match.group(0))
            return re.sub(pattern, replace_var, text)
        else:  # Linux/Mac: ${VAR} или $VAR
            # Поддержка ${VAR}
            pattern = r'\$\{(\w+)\}'
            def replace_var(match):
                var_name = match.group(1)
                return os.environ.get(var_name, match.group(0))
            text = re.sub(pattern, replace_var, text)
            # Поддержка $VAR
            pattern = r'\$(\w+)'
            def replace_var_simple(match):
                var_name = match.group(1)
                return os.environ.get(var_name, match.group(0))
            return re.sub(pattern, replace_var_simple, text)
    
    def launch_command(self, app):
        """Запуск команды в cmd/терминале"""
        command = app.get('command', '')
        if not command:
            messagebox.showerror("Ошибка", "Команда не указана")
            return
        
        # Подстановка переменных окружения
        command = self.expand_env_vars(command)
        
        # Запуск команды в новом окне cmd
        try:
            if os.name == 'nt':  # Windows
                subprocess.Popen(
                    ['cmd', '/c', 'start', 'cmd', '/k', command],
                    shell=True
                )
            else:  # Linux/Mac
                subprocess.Popen(['x-terminal-emulator', '-e', 'bash', '-c', f'{command}; exec bash'])
        except Exception as e:
            messagebox.showerror("Ошибка запуска", f"Не удалось выполнить команду:\n{str(e)}")
    
    def launch_web(self, app):
        """Открытие веб-страницы"""
        url = app.get('url', '')
        if not url:
            messagebox.showerror("Ошибка", "URL не указан")
            return
        
        # Добавляем http:// если протокол не указан
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        try:
            webbrowser.open(url)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось открыть веб-страницу:\n{str(e)}")


class AppDialog:
    def __init__(self, parent, title, app_data=None):
        self.result = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("500x400")
        self.dialog.configure(bg='#f0f0f0')
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Центрирование окна
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (400 // 2)
        self.dialog.geometry(f"500x400+{x}+{y}")
        
        # Данные приложения
        if app_data:
            self.name = app_data.get('name', '')
            self.type = app_data.get('type', 'app')
            self.path = app_data.get('path', '')
            self.command = app_data.get('command', '')
            self.url = app_data.get('url', '')
            self.args = app_data.get('args', '')
        else:
            self.name = ''
            self.type = 'app'
            self.path = ''
            self.command = ''
            self.url = ''
            self.args = ''
        
        self.create_widgets()
        
        # Ожидание закрытия окна
        self.dialog.wait_window()
    
    def create_widgets(self):
        # Название
        tk.Label(
            self.dialog,
            text="Название:",
            bg='#f0f0f0',
            font=("Arial", 10)
        ).pack(pady=5)
        
        self.name_entry = tk.Entry(self.dialog, font=("Arial", 10), width=50)
        self.name_entry.pack(pady=5)
        self.name_entry.insert(0, self.name)
        
        # Тип
        tk.Label(
            self.dialog,
            text="Тип:",
            bg='#f0f0f0',
            font=("Arial", 10)
        ).pack(pady=5)
        
        self.type_var = tk.StringVar(value=self.type)
        type_frame = tk.Frame(self.dialog, bg='#f0f0f0')
        type_frame.pack(pady=5)
        
        tk.Radiobutton(
            type_frame,
            text="💻 Приложение",
            variable=self.type_var,
            value="app",
            bg='#f0f0f0',
            font=("Arial", 10),
            command=self.on_type_change
        ).pack(side=tk.LEFT, padx=10)
        
        tk.Radiobutton(
            type_frame,
            text="⚙️ Команда CMD",
            variable=self.type_var,
            value="cmd",
            bg='#f0f0f0',
            font=("Arial", 10),
            command=self.on_type_change
        ).pack(side=tk.LEFT, padx=10)
        
        tk.Radiobutton(
            type_frame,
            text="🌐 Веб-страница",
            variable=self.type_var,
            value="web",
            bg='#f0f0f0',
            font=("Arial", 10),
            command=self.on_type_change
        ).pack(side=tk.LEFT, padx=10)
        
        # Путь/Команда/URL
        self.path_frame = tk.Frame(self.dialog, bg='#f0f0f0')
        self.path_frame.pack(pady=10, fill=tk.X, padx=20)
        
        self.path_label = tk.Label(
            self.path_frame,
            text="Путь к приложению:",
            bg='#f0f0f0',
            font=("Arial", 10)
        )
        self.path_label.pack(anchor=tk.W)
        
        path_input_frame = tk.Frame(self.path_frame, bg='#f0f0f0')
        path_input_frame.pack(fill=tk.X, pady=5)
        
        self.path_entry = tk.Entry(path_input_frame, font=("Arial", 10))
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        if self.type == 'app':
            self.path_entry.insert(0, self.path)
            btn_browse = tk.Button(
                path_input_frame,
                text="Обзор...",
                command=self.browse_file,
                bg='#2196F3',
                fg='white',
                font=("Arial", 9)
            )
            btn_browse.pack(side=tk.LEFT, padx=5)
        elif self.type == 'cmd':
            self.path_entry.insert(0, self.command)
        elif self.type == 'web':
            self.path_entry.insert(0, self.url)
        
        # Аргументы (только для приложений)
        self.args_frame = tk.Frame(self.dialog, bg='#f0f0f0')
        self.args_frame.pack(pady=5, fill=tk.X, padx=20)
        
        self.args_label = tk.Label(
            self.args_frame,
            text="Аргументы командной строки (опционально):",
            bg='#f0f0f0',
            font=("Arial", 9)
        )
        self.args_label.pack(anchor=tk.W)
        
        self.args_entry = tk.Entry(self.args_frame, font=("Arial", 9), width=50)
        self.args_entry.pack(fill=tk.X, pady=2)
        if self.type == 'app':
            self.args_entry.insert(0, self.args)
            self.args_frame.pack(pady=5, fill=tk.X, padx=20)
        else:
            self.args_frame.pack_forget()
        
        # Подсказка для переменных окружения
        if self.type == 'cmd':
            hint_label = tk.Label(
                self.dialog,
                text="💡 Подсказка: Используйте %VAR% для переменных окружения (Windows)\n   или ${VAR} для переменных окружения (Linux/Mac)",
                bg='#f0f0f0',
                font=("Arial", 8),
                fg='#666',
                justify=tk.LEFT
            )
            hint_label.pack(pady=5, padx=20, anchor=tk.W)
        
        # Кнопки
        btn_frame = tk.Frame(self.dialog, bg='#f0f0f0')
        btn_frame.pack(pady=20)
        
        tk.Button(
            btn_frame,
            text="Сохранить",
            command=self.save,
            bg='#4CAF50',
            fg='white',
            font=("Arial", 10, "bold"),
            padx=20,
            pady=5,
            cursor='hand2'
        ).pack(side=tk.LEFT, padx=10)
        
        tk.Button(
            btn_frame,
            text="Отмена",
            command=self.cancel,
            bg='#757575',
            fg='white',
            font=("Arial", 10, "bold"),
            padx=20,
            pady=5,
            cursor='hand2'
        ).pack(side=tk.LEFT, padx=10)
    
    def on_type_change(self):
        """Обновление интерфейса при изменении типа"""
        self.type = self.type_var.get()
        
        # Очистка поля ввода
        self.path_entry.delete(0, tk.END)
        
        if self.type == 'app':
            self.path_label.config(text="Путь к приложению:")
            self.path_entry.insert(0, self.path)
            # Показываем кнопку обзора
            for widget in self.path_frame.winfo_children():
                if isinstance(widget, tk.Frame):
                    for child in widget.winfo_children():
                        if isinstance(child, tk.Button):
                            child.pack(side=tk.LEFT, padx=5)
            # Показываем поле аргументов
            self.args_frame.pack(pady=5, fill=tk.X, padx=20)
            self.args_entry.delete(0, tk.END)
            self.args_entry.insert(0, self.args)
        elif self.type == 'cmd':
            self.path_label.config(text="Команда для выполнения:")
            self.path_entry.insert(0, self.command)
            # Скрываем кнопку обзора
            for widget in self.path_frame.winfo_children():
                if isinstance(widget, tk.Frame):
                    for child in widget.winfo_children():
                        if isinstance(child, tk.Button):
                            child.pack_forget()
            # Скрываем поле аргументов
            self.args_frame.pack_forget()
        elif self.type == 'web':
            self.path_label.config(text="URL веб-страницы:")
            self.path_entry.insert(0, self.url)
            # Скрываем кнопку обзора
            for widget in self.path_frame.winfo_children():
                if isinstance(widget, tk.Frame):
                    for child in widget.winfo_children():
                        if isinstance(child, tk.Button):
                            child.pack_forget()
            # Скрываем поле аргументов
            self.args_frame.pack_forget()
    
    def browse_file(self):
        """Выбор файла приложения"""
        filename = filedialog.askopenfilename(
            title="Выберите приложение",
            filetypes=[
                ("Все файлы", "*.*"),
                ("Исполняемые файлы", "*.exe"),
                ("Ярлыки", "*.lnk")
            ]
        )
        if filename:
            self.path_entry.delete(0, tk.END)
            self.path_entry.insert(0, filename)
    
    def validate_path(self, path):
        """Валидация пути к приложению"""
        if not path:
            return False, "Путь не может быть пустым"
        if not os.path.exists(path):
            return False, f"Файл не найден: {path}"
        if not os.path.isfile(path):
            return False, f"Указанный путь не является файлом: {path}"
        return True, ""
    
    def validate_url(self, url):
        """Валидация URL"""
        if not url:
            return False, "URL не может быть пустым"
        # Простая проверка формата URL
        url_lower = url.lower()
        if url_lower.startswith(('http://', 'https://')):
            return True, ""
        # Если нет протокола, проверим что это похоже на домен
        if '.' in url and len(url.split('.')) >= 2:
            return True, ""
        return False, "Неверный формат URL"
    
    def validate_command(self, command):
        """Валидация команды"""
        if not command:
            return False, "Команда не может быть пустой"
        if len(command.strip()) < 1:
            return False, "Команда слишком короткая"
        return True, ""
    
    def save(self):
        """Сохранение данных"""
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("Предупреждение", "Введите название")
            return
        
        app_type = self.type_var.get()
        path_value = self.path_entry.get().strip()
        
        if not path_value:
            messagebox.showwarning("Предупреждение", "Заполните поле пути/команды/URL")
            return
        
        # Валидация в зависимости от типа
        if app_type == 'app':
            is_valid, error_msg = self.validate_path(path_value)
            if not is_valid:
                if messagebox.askyesno("Предупреждение", 
                    f"{error_msg}\n\nСохранить все равно?"):
                    pass  # Пользователь подтвердил
                else:
                    return
        elif app_type == 'cmd':
            is_valid, error_msg = self.validate_command(path_value)
            if not is_valid:
                messagebox.showwarning("Ошибка валидации", error_msg)
                return
        elif app_type == 'web':
            is_valid, error_msg = self.validate_url(path_value)
            if not is_valid:
                if messagebox.askyesno("Предупреждение", 
                    f"{error_msg}\n\nСохранить все равно?"):
                    pass  # Пользователь подтвердил
                else:
                    return
        
        self.result = {
            'name': name,
            'type': app_type
        }
        
        if app_type == 'app':
            self.result['path'] = path_value
            self.result['args'] = self.args_entry.get().strip()
        elif app_type == 'cmd':
            self.result['command'] = path_value
        elif app_type == 'web':
            self.result['url'] = path_value
        
        self.dialog.destroy()
    
    def cancel(self):
        """Отмена"""
        self.dialog.destroy()


def main():
    root = tk.Tk()
    app = AppLauncher(root)
    root.mainloop()


if __name__ == "__main__":
    main()


