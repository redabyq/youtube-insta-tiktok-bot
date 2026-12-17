import importlib.util
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'bot'))
import config
from users import UserStore


class BroadcastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('broadcast_test_bot', ROOT / 'bot' / 'bot.py')
        cls.app = importlib.util.module_from_spec(spec)
        with patch.object(config, 'BOT_TOKEN', '123456:test_token'):
            spec.loader.exec_module(cls.app)

    def message(self, user_id=42, text='/broadcast Hello <everyone> & friends', chat_type='private'):
        return SimpleNamespace(from_user=SimpleNamespace(id=user_id),
                               chat=SimpleNamespace(id=user_id, type=chat_type), text=text)

    def test_persistent_recipients_and_reactivation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / 'users.sqlite3')
            store = UserStore(path)
            store.remember(42)
            store.remember(42)
            self.assertEqual(UserStore(path).recipients(), [42])
            store.deactivate(42)
            self.assertEqual(store.recipients(), [])
            store.remember(42)
            self.assertEqual(store.recipients(), [42])

    def test_only_admin_in_private_chat_can_broadcast(self):
        with patch.object(config, 'ADMIN_ID', 42), patch.object(self.app, 'bot') as bot, patch.object(self.app, 'users') as users, patch.object(self.app.threading, 'Thread') as thread:
            self.app.on_broadcast(self.message(user_id=99))
            self.app.on_broadcast(self.message(chat_type='group'))
            self.app.on_broadcast(self.message(text='/broadcast'))
            thread.assert_not_called()
            users.recipients.assert_not_called()
            self.assertEqual(bot.reply_to.call_count, 3)

    def test_recipient_filter_and_background_dispatch(self):
        with patch.object(config, 'ADMIN_ID', 42), patch.object(config, 'ALLOW_ALL_USERS', False), patch.object(config, 'ALLOWED_USER_IDS', {10}), patch.object(self.app, 'bot'), patch.object(self.app, 'users') as users, patch.object(self.app.threading, 'Thread') as thread:
            users.recipients.return_value = [10, 20, 42]
            try:
                self.app.on_broadcast(self.message())
                self.assertEqual(thread.call_args.kwargs['args'][2], [10, 42])
                thread.return_value.start.assert_called_once()
                self.app.on_broadcast(self.message())
                self.assertEqual(thread.call_count, 1)
            finally:
                self.app._broadcast_lock.release()

    def test_delivery_retry_blocked_user_and_literal_text(self):
        api = self.app.apihelper
        flood = api.ApiTelegramException('sendMessage', None, {'error_code': 429, 'description': 'Too many requests', 'parameters': {'retry_after': 2}})
        blocked = api.ApiTelegramException('sendMessage', None, {'error_code': 403, 'description': 'Forbidden'})
        with patch.object(self.app, 'bot') as bot, patch.object(self.app, 'users') as users, patch.object(self.app.time, 'sleep') as sleep:
            bot.send_message.side_effect = [flood, Mock(), blocked, Mock(), Mock()]
            self.app._broadcast_lock.acquire()
            self.app._broadcast(42, '<hello> & friends', [10, 20, 30])
            self.assertFalse(self.app._broadcast_lock.locked())
            users.deactivate.assert_called_once_with(20)
            sleep.assert_any_call(3)
            self.assertEqual(bot.send_message.call_args_list[0].args[1], '&lt;hello&gt; &amp; friends')
            self.assertIn('Доставлено: 2. Ошибок: 1.', bot.send_message.call_args.args[1])


if __name__ == '__main__':
    unittest.main()
