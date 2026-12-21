# Offline AI Chat (SSMS Style · Ollama + Qwen2.5-Coder)

Локальный оффлайн ИИ-чат для Windows в стиле GitHub Copilot Chat (SSMS 22) со схемами всех 20 экзаменационных карточек по базам данных (MS SQL Server / T-SQL).

## Требования
- Windows 10/11 + Python 3.11+
- [Ollama](https://ollama.com) + модель `qwen2.5-coder:3b`:
  ```powershell
  ollama pull qwen2.5-coder:3b
  ```

## Запуск
Двойной клик по `Запустить_SQL_ИИ.bat` (или `pythonw sql_ai_helper.pyw`).

## Горячие клавиши (RU + EN)
- `Enter` — отправить (`Shift+Enter` — новая строка)
- `Ctrl+Shift+C` — скопировать последний код
- `Ctrl+N` — новый чат
- `Ctrl+P` — поверх окон вкл/выкл
- `Ctrl+L` — очистить ввод
- `Ctrl+Q` — закрыть окно
