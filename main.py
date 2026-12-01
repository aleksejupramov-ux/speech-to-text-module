import os
import shutil
import sqlite3
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydub import AudioSegment
import speech_recognition as sr

app = FastAPI(title="Модуль транскрибации речи")

# Лимит размера файла: 25 Мегабайт
MAX_FILE_SIZE_MB = 25
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

os.makedirs("uploads", exist_ok=True)
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

def get_db():
    conn = sqlite3.connect("history.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transcriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                text TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

init_db()

def convert_to_wav(input_path: str, output_path: str):
    sound = AudioSegment.from_file(input_path)
    sound = sound.set_channels(1)
    sound = sound.set_frame_rate(16000)
    sound.export(output_path, format="wav")

def recognize_speech(wav_path: str, language: str = "ru-RU") -> str:
    recognizer = sr.Recognizer()
    with sr.AudioFile(wav_path) as source:
        audio_data = recognizer.record(source)
    return recognizer.recognize_google(audio_data, language=language)

@app.get("/")
def home():
    return FileResponse("static/index.html")

@app.post("/api/transcribe")
async def transcribe(file: UploadFile = File(...), language: str = Form("ru-RU")):
    # 1. Валидация формата (включая webm для записи с браузера)
    allowed = [".wav", ".mp3", ".ogg", ".flac", ".m4a", ".webm"]
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed:
        raise HTTPException(status_code=400, detail=f"Неподдерживаемый формат. Разрешены: {', '.join(allowed)}")

    # 2. Валидация размера файла (макс 25 МБ)
    content = await file.read()
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=413, 
            detail=f"Файл слишком большой ({round(len(content)/(1024*1024), 1)} МБ). Лимит — {MAX_FILE_SIZE_MB} МБ"
        )

    raw_path = os.path.join("uploads", file.filename)
    wav_path = os.path.join("uploads", "temp_converted.wav")

    with open(raw_path, "wb") as buffer:
        buffer.write(content)

    try:
        convert_to_wav(raw_path, wav_path)
        text = recognize_speech(wav_path, language=language)

        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO transcriptions (filename, text) VALUES (?, ?)",
                (file.filename, text)
            )
            task_id = cursor.lastrowid

        return {"id": task_id, "filename": file.filename, "text": text}

    except sr.UnknownValueError:
        return {"id": None, "filename": file.filename, "text": "Речь не распознана (тишина или неразборчивый звук)"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")
    finally:
        if os.path.exists(wav_path):
            os.remove(wav_path)

@app.get("/api/history")
def get_history():
    with get_db() as conn:
        rows = conn.execute("SELECT id, filename, text, created_at FROM transcriptions ORDER BY id DESC").fetchall()
        return [dict(row) for row in rows]

@app.get("/api/export/{task_id}")
def export_txt(task_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT text FROM transcriptions WHERE id = ?", (task_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Запись не найдена")
        
        return PlainTextResponse(
            content=row["text"],
            headers={"Content-Disposition": f"attachment; filename=transcription_{task_id}.txt"}
        )

@app.delete("/api/history/{task_id}")
def delete_item(task_id: int):
    with get_db() as conn:
        conn.execute("DELETE FROM transcriptions WHERE id = ?", (task_id,))
    return {"status": "ok"}
