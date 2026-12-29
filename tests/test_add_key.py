import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from src import bot, messages
from src.admin_command_handlers import add_key_command_handler
from src.admin_commands import ADD_KEY_ADMIN_COMMAND, load_command_documentation
from src.database import (
    add_key,
    database_connection,
    get_key_history,
    get_key_status,
    initialize_database,
)


class AddKeyDatabaseTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(directory) / "keys.sqlite3"
        initialize_database(self.path)
        with database_connection(self.path) as connection:
            connection.execute(
                """INSERT INTO gym_members (id, telegram_user_id, name, surname, room_number)
                   VALUES (20, 200, 'Ada', 'Owner', 202)"""
            )
            connection.execute(
                """INSERT INTO keys (id, name, current_holder_id, owner_member_id, is_in_mailbox)
                   VALUES (7, 'Blue', 20, 20, 1)"""
            )
            connection.execute(
                """INSERT INTO key_holder_history (key_id, holder_id, taken_at, put_into_mailbox)
                   VALUES (7, 20, '2026-10-01 12:00:00', 1)"""
            )

    def test_adds_one_inactive_key_with_defaults_and_preserves_existing_data(self):
        previous_history = get_key_history(self.path, 7)

        key_id = add_key(self.path, 20)

        key, holder, owner = get_key_status(self.path, key_id)
        self.assertEqual(8, key_id)
        self.assertEqual("Unnamed", key.name)
        self.assertIs(key.is_active, False)
        self.assertIs(key.is_in_mailbox, False)
        self.assertEqual(20, key.current_holder_id)
        self.assertEqual(20, key.owner_member_id)
        self.assertEqual(holder, owner)
        self.assertEqual([], get_key_history(self.path, key_id))
        self.assertEqual(previous_history, get_key_history(self.path, 7))
        with database_connection(self.path) as connection:
            self.assertEqual(2, connection.execute("SELECT COUNT(*) FROM keys").fetchone()[0])
            self.assertTrue(connection.execute("SELECT created_at FROM keys WHERE id = ?", (key_id,)).fetchone()[0])
            self.assertEqual(
                {"gym_members", "keys", "key_holder_history"},
                {row[0] for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
                )},
            )
            self.assertEqual([], connection.execute("PRAGMA foreign_key_check").fetchall())

    def test_trims_custom_name_and_creates_a_new_key_on_each_call(self):
        first_key = add_key(self.path, 20, "  Spare  ")
        second_key = add_key(self.path, 20, "Spare2")

        self.assertNotEqual(first_key, second_key)
        self.assertEqual("Spare", get_key_status(self.path, first_key)[0].name)
        self.assertEqual("Spare2", get_key_status(self.path, second_key)[0].name)
        initialize_database(self.path)
        with database_connection(self.path) as connection:
            self.assertEqual(3, connection.execute("SELECT COUNT(*) FROM keys").fetchone()[0])

    def test_nonpositive_member_ids_and_blank_names_do_not_create_keys(self):
        for owner_id, name in ((0, None), (-1, None), (20, ""), (20, "   ")):
            with self.subTest(owner_id=owner_id, name=name):
                with self.assertRaises(ValueError):
                    add_key(self.path, owner_id, name)
                with database_connection(self.path) as connection:
                    self.assertEqual([(7,)], connection.execute("SELECT id FROM keys").fetchall())

    def test_missing_owner_violates_foreign_key_without_creating_a_key(self):
        with self.assertRaises(sqlite3.IntegrityError):
            add_key(self.path, 999)
        with database_connection(self.path) as connection:
            self.assertEqual([(7,)], connection.execute("SELECT id FROM keys").fetchall())


class AddKeyIntegrationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(directory) / "keys.sqlite3"
        initialize_database(self.path)
        with database_connection(self.path) as connection:
            connection.executemany(
                """INSERT INTO gym_members (id, telegram_user_id, name, surname, room_number, is_admin)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                [(10, 100, "Admin", "User", 101, 1), (20, 200, "Ada", "Owner", 202, 0)],
            )
            connection.execute(
                "INSERT INTO keys (id, current_holder_id, owner_member_id) VALUES (7, 10, 10)"
            )
        self.enterContext(patch("src.admin_command_handlers.DATABASE_PATH", self.path))
        self.message = SimpleNamespace(reply_text=AsyncMock())
        self.update = SimpleNamespace(
            effective_message=self.message, effective_user=SimpleNamespace(id=100),
        )

    def assert_no_key_added(self):
        with database_connection(self.path) as connection:
            self.assertEqual([(7,)], connection.execute("SELECT id FROM keys").fetchall())

    async def test_rejects_unregistered_and_non_admin_requesters(self):
        for requester, reply in (
            (999, messages.AUTH_USER_UNREGISTERED_TEXT),
            (200, messages.ADMIN_COMMAND_FORBIDDEN_TEXT),
        ):
            with self.subTest(requester=requester):
                self.update.effective_user.id = requester
                self.message.reply_text.reset_mock()
                await add_key_command_handler(self.update, SimpleNamespace(args=["200"]))
                self.message.reply_text.assert_awaited_once_with(reply)
                self.assert_no_key_added()

    async def test_help_options_show_documentation_without_adding_a_key(self):
        for option in ("-h", "--help"):
            with self.subTest(option=option):
                self.message.reply_text.reset_mock()
                await add_key_command_handler(self.update, SimpleNamespace(args=["bad-id", option]))
                self.message.reply_text.assert_awaited_once_with(
                    load_command_documentation(ADD_KEY_ADMIN_COMMAND), parse_mode="MarkdownV2",
                )
                self.assert_no_key_added()

    async def test_invalid_arguments_leave_keys_unchanged(self):
        for args, reply in (
            ([], messages.ADMIN_ADD_KEY_USAGE_TEXT),
            (["200", "Red", "spare"], messages.ADMIN_ADD_KEY_USAGE_TEXT),
            (["bad"], messages.ADMIN_BAD_VALUE_TEXT),
            (["0"], messages.ADMIN_BAD_VALUE_TEXT),
            (["-200"], messages.ADMIN_BAD_VALUE_TEXT),
            (["999"], messages.ADMIN_ADD_KEY_USER_NOT_REGISTERED_TEXT.format(telegram_user_id=999)),
        ):
            with self.subTest(args=args):
                self.message.reply_text.reset_mock()
                await add_key_command_handler(self.update, SimpleNamespace(args=args))
                self.message.reply_text.assert_awaited_once_with(reply)
                self.assert_no_key_added()

    async def test_creates_and_reports_default_and_named_keys_for_the_owner(self):
        for args, key_id, name in ((["200"], 8, "Unnamed"), (["200", "Spare"], 9, "Spare")):
            with self.subTest(args=args):
                self.message.reply_text.reset_mock()
                await add_key_command_handler(self.update, SimpleNamespace(args=args))
                self.message.reply_text.assert_awaited_once_with(
                    messages.ADMIN_ADD_KEY_COMPLETED_TEXT.format(
                        key_id=f"{key_id} ({name})", member="Ada Owner", telegram_user_id=200,
                    ),
                )
                key, holder, owner = get_key_status(self.path, key_id)
                self.assertEqual(name, key.name)
                self.assertEqual(20, owner.id)
                self.assertEqual(owner, holder)
                self.assertFalse(key.is_active)
                self.assertFalse(key.is_in_mailbox)
                self.assertEqual([], get_key_history(self.path, key_id))
        with database_connection(self.path) as connection:
            self.assertEqual(
                [(7,), (8,), (9,)],
                connection.execute("SELECT id FROM keys ORDER BY id").fetchall(),
            )

    async def test_database_failure_is_not_reported_as_success(self):
        with database_connection(self.path) as connection:
            connection.execute(
                """CREATE TRIGGER reject_key BEFORE INSERT ON keys
                   BEGIN SELECT RAISE(ABORT, 'insert rejected'); END"""
            )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "insert rejected"):
            await add_key_command_handler(self.update, SimpleNamespace(args=["200"]))

        self.message.reply_text.assert_not_called()
        self.assert_no_key_added()


class AddKeyRegistrationTests(unittest.TestCase):
    def test_bot_registers_add_key_handler(self):
        application = MagicMock()
        builder = MagicMock()
        for method in ("token", "concurrent_updates", "read_timeout", "write_timeout"):
            getattr(builder, method).return_value = builder
        builder.build.return_value = application
        with (
            patch.object(bot, "initialize_database"),
            patch.object(bot.Application, "builder", return_value=builder),
            patch("builtins.print"),
        ):
            bot.main()

        handlers = [call.args[0] for call in application.add_handler.call_args_list]
        handler = next(handler for handler in handlers if ADD_KEY_ADMIN_COMMAND in getattr(handler, "commands", ()))
        self.assertIs(handler.callback, add_key_command_handler)
