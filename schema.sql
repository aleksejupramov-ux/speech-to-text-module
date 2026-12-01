-- =============================================
-- Схема базы данных модуля транскрибации речи
-- СУБД: SQLite 3
-- =============================================

CREATE TABLE IF NOT EXISTS transcriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Индекс для ускорения выборки по дате добавления
CREATE INDEX IF NOT EXISTS idx_transcriptions_created_at 
ON transcriptions(created_at);

-- Пример SQL-запроса на добавление записи:
-- INSERT INTO transcriptions (filename, text) VALUES ('voice.mp3', 'Привет мир');

-- Пример SQL-запроса на получение истории:
-- SELECT id, filename, text, created_at FROM transcriptions ORDER BY id DESC;
