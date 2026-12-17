"""Persistent private-chat recipients; no names or message contents stored."""
from pathlib import Path
import sqlite3


class UserStore:
    def __init__(self, path):
        self.path = path

    def _connect(self):
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=30)
        db.execute('CREATE TABLE IF NOT EXISTS users (chat_id INTEGER PRIMARY KEY, active INTEGER NOT NULL DEFAULT 1)')
        return db

    def remember(self, chat_id):
        with self._connect() as db:
            db.execute('INSERT INTO users(chat_id) VALUES (?) ON CONFLICT(chat_id) DO UPDATE SET active=1', (chat_id,))
        db.close()

    def recipients(self):
        with self._connect() as db:
            result = [row[0] for row in db.execute('SELECT chat_id FROM users WHERE active=1 ORDER BY chat_id')]
        db.close()
        return result

    def deactivate(self, chat_id):
        with self._connect() as db:
            db.execute('UPDATE users SET active=0 WHERE chat_id=?', (chat_id,))
        db.close()
