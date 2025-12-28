# Инструкция по запуску на GitHub Codespaces

Эта версия оптимизирована для работы на мощных серверах (от 16 ГБ ОЗУ) и способна собрать 300 организаций примерно за 3 минуты.

## Шаги для запуска:

1. **Создайте новый репозиторий на GitHub** и загрузите туда содержимое папки `parser_repo`.
2. **Откройте репозиторий в Codespaces**:
   - Нажмите зеленую кнопку `<> Code`.
   - Выберите вкладку `Codespaces`.
   - Нажмите `Create codespace on main`.
3. **Настройте окружение**:
   В терминале Codespaces введите следующие команды:
   ```bash
   # Установка системных зависимостей (Chrome)
   sudo apt-get update
   sudo apt-get install -y google-chrome-stable

   # Установка Python зависимостей
   pip install -r requirements.txt
   ```
4. **Запустите приложение**:
   ```bash
   python web_app_extreme.py
   ```
5. **Откройте приложение**:
   GitHub покажет уведомление "Your application is running on port 5000". Нажмите **Open in Browser**.

## Технические настройки в этой версии:
- **Потоки (workers)**: 15 (одновременных браузеров).
- **Page Load Strategy**: eager (мгновенный старт парсинга).
- **Wait Time**: 1.5 сек (минимальное ожидание контента).
- **No Sleep**: убраны паузы при скроллинге ссылок.

**Важно**: Если на Codespaces будут ошибки "Chrome failed to start", уменьшите `self.max_workers` в файле `web_app_extreme.py` с 15 до 8-10.
