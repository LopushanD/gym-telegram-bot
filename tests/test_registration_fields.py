from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from src import messages
from src.admin_command_handlers import add_user_command_handler, update_user_command_handler
from src.command_handlers_utility import (
    UpdateUserUsageError,
    parse_update_user_command_arguments,
    process_gym_member_records,
)
from src.database import (
    add_gym_member,
    database_connection,
    get_gym_member_by_telegram_user_id,
    initialize_database,
    update_gym_member,
)
from src.models import GymMember


class RegistrationHandlerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(directory) / "test.sqlite3"
        initialize_database(self.path)
        with database_connection(self.path) as connection:
            connection.execute(
                """INSERT INTO gym_members
                   (telegram_user_id, name, surname, room_number, telegram_name, is_admin)
                   VALUES (100, 'Admin', 'User', 101, '@admin', 1)"""
            )
        self.enterContext(patch("src.admin_command_handlers.DATABASE_PATH", self.path))
        self.reply = AsyncMock()
        self.update = SimpleNamespace(
            effective_user=SimpleNamespace(id=100),
            effective_message=SimpleNamespace(reply_text=self.reply),
        )

    async def test_missing_username_shows_usage_without_registering_member(self):
        context = SimpleNamespace(args=["200", "Ada", "Lovelace", "1204"])
        await add_user_command_handler(self.update, context)

        self.reply.assert_awaited_once_with(messages.ADMIN_ADD_USER_USAGE_TEXT)
        self.assertIsNone(get_gym_member_by_telegram_user_id(self.path, 200))

    async def test_registration_saves_normalized_username(self):
        context = SimpleNamespace(args=["200", "Ada", "Lovelace", "1204", "ada"])
        await add_user_command_handler(self.update, context)

        self.reply.assert_awaited_once_with(messages.ADMIN_ADD_USER_COMPLETED_TEXT.format(
            member="Ada Lovelace", telegram_user_id=200, room_number=1204,
        ))
        member = get_gym_member_by_telegram_user_id(self.path, 200)
        self.assertEqual("@ada", member.telegram_name)
        self.assertEqual(1204, member.room_number)

    async def test_missing_username_value_leaves_other_requested_changes_unapplied(self):
        context = SimpleNamespace(args=["100", "-n", "Changed", "--telegram-name"])
        await update_user_command_handler(self.update, context)

        self.reply.assert_awaited_once_with(messages.ADMIN_UPDATE_USER_USAGE_TEXT)
        member = get_gym_member_by_telegram_user_id(self.path, 100)
        self.assertEqual("Admin", member.name)
        self.assertEqual("@admin", member.telegram_name)

    async def test_room_update_preserves_omitted_username(self):
        context = SimpleNamespace(args=["100", "--room", "202"])
        await update_user_command_handler(self.update, context)

        self.reply.assert_awaited_once_with(messages.ADMIN_UPDATE_USER_COMPLETED_TEXT.format(
            telegram_user_id=100, changes="Room: 101 -> 202",
        ))
        member = get_gym_member_by_telegram_user_id(self.path, 100)
        self.assertEqual(202, member.room_number)
        self.assertEqual("@admin", member.telegram_name)

    async def test_username_update_reports_and_saves_normalized_name(self):
        context = SimpleNamespace(args=["100", "--telegram-name", "new_admin"])
        await update_user_command_handler(self.update, context)

        self.reply.assert_awaited_once_with(messages.ADMIN_UPDATE_USER_COMPLETED_TEXT.format(
            telegram_user_id=100, changes="Telegram name: @admin -> @new_admin",
        ))
        member = get_gym_member_by_telegram_user_id(self.path, 100)
        self.assertEqual("@new_admin", member.telegram_name)


class RegistrationDatabaseFieldTests(unittest.TestCase):
    def test_creation_normalizes_telegram_name(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "test.sqlite3"
            initialize_database(database_path)
            for telegram_user_id, telegram_name in enumerate(("ada", "@ada", "  ada  ", "  @ada  "), start=200):
                with self.subTest(telegram_name=telegram_name):
                    add_gym_member(database_path, GymMember(
                        telegram_user_id=telegram_user_id, name="Ada", surname="Lovelace",
                        room_number=1204, telegram_name=telegram_name,
                    ))
                    member = get_gym_member_by_telegram_user_id(database_path, telegram_user_id)
                    self.assertEqual("@ada", member.telegram_name)

    def test_username_updates_preserve_prefix_and_reject_blank_names(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "test.sqlite3"
            initialize_database(database_path)
            add_gym_member(database_path, GymMember(
                telegram_user_id=123, name="Ada", surname="Lovelace",
                room_number=1204, telegram_name="@ada",
            ))
            for telegram_name in ("new_ada", "@new_ada"):
                with self.subTest(telegram_name=telegram_name):
                    members = update_gym_member(database_path, GymMember(
                        telegram_user_id=123, telegram_name=telegram_name,
                    ))
                    self.assertEqual("@new_ada", members[0].telegram_name)
                    self.assertEqual("@new_ada", get_gym_member_by_telegram_user_id(database_path, 123).telegram_name)
            for telegram_name in ("", "   "):
                with self.subTest(telegram_name=telegram_name):
                    with self.assertRaisesRegex(ValueError, "telegram name is required"):
                        update_gym_member(database_path, GymMember(
                            telegram_user_id=123, telegram_name=telegram_name,
                        ))
                    self.assertEqual("@new_ada", get_gym_member_by_telegram_user_id(database_path, 123).telegram_name)

    def test_fresh_database_has_telegram_name_and_no_phone_column(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "test.sqlite3"

            initialize_database(database_path)

            with closing(sqlite3.connect(database_path)) as connection, connection:
                columns = {
                    row[1]
                    for row in connection.execute("PRAGMA table_info(gym_members)")
                }

            self.assertIn("telegram_name", columns)
            self.assertNotIn("phone_number", columns)

    def test_initialization_discards_legacy_phone_data_and_preserves_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "test.sqlite3"
            with closing(sqlite3.connect(database_path)) as connection, connection:
                connection.executescript(
                    """
                    CREATE TABLE gym_members (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        telegram_user_id BIGINT UNIQUE NOT NULL,
                        name TEXT NOT NULL,
                        surname TEXT NOT NULL,
                        room_number INTEGER NOT NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        telegram_name TEXT,
                        phone_number TEXT,
                        is_admin INTEGER NOT NULL DEFAULT 0
                    );
                    INSERT INTO gym_members (
                        telegram_user_id, name, surname, room_number,
                        telegram_name, phone_number
                    ) VALUES (123, 'Ada', 'Lovelace', 1204, '@ada', '+49123');
                    CREATE TABLE keys (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        current_holder_id INTEGER NOT NULL,
                        owner_member_id INTEGER NOT NULL,
                        is_active INTEGER NOT NULL DEFAULT 1,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (current_holder_id) REFERENCES gym_members(id),
                        FOREIGN KEY (owner_member_id) REFERENCES gym_members(id)
                    );
                    INSERT INTO keys (current_holder_id, owner_member_id)
                    VALUES (1, 1);
                    """
                )

            initialize_database(database_path)

            with closing(sqlite3.connect(database_path)) as connection, connection:
                columns = {
                    row[1]
                    for row in connection.execute("PRAGMA table_info(gym_members)")
                }
                key_members = connection.execute(
                    "SELECT current_holder_id, owner_member_id FROM keys WHERE id = 1"
                ).fetchone()
                foreign_key_errors = connection.execute(
                    "PRAGMA foreign_key_check"
                ).fetchall()

            self.assertNotIn("phone_number", columns)
            self.assertEqual((1, 1), key_members)
            self.assertEqual([], foreign_key_errors)

    def test_add_gym_member_requires_non_empty_telegram_name(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "test.sqlite3"
            initialize_database(database_path)

            for telegram_user_id, telegram_name in enumerate((None, "", "   "), start=200):
                with self.subTest(telegram_name=telegram_name):
                    with self.assertRaisesRegex(
                        ValueError,
                        "telegram name is required",
                    ):
                        add_gym_member(database_path, GymMember(
                            telegram_user_id=telegram_user_id, name="Ada", surname="Lovelace",
                            room_number=1204, telegram_name=telegram_name,
                        ))
                    self.assertIsNone(get_gym_member_by_telegram_user_id(database_path, telegram_user_id))

            add_gym_member(database_path, GymMember(telegram_user_id=123, name="Ada", surname="Lovelace", room_number=1204, telegram_name="@ada"))

            member = get_gym_member_by_telegram_user_id(database_path, 123)
            self.assertEqual("@ada", member.telegram_name)
            self.assertFalse(hasattr(member, "phone_number"))
            self.assertEqual(
                member,
                get_gym_member_by_telegram_user_id(database_path, 123),
            )


class RegistrationCommandFieldTests(unittest.TestCase):
    def test_phone_update_option_is_rejected(self):
        with self.assertRaises(UpdateUserUsageError):
            parse_update_user_command_arguments(
                ["123", "--phone-number", "+49123"]
            )

    def test_member_output_contains_telegram_name_and_no_phone(self):
        member = GymMember(1, 123, "Ada", "Lovelace", 1204, "@ada", False)
        member_text = process_gym_member_records(
            [member],
            "\n---\n",
        )[0]

        self.assertIn("Telegram username: @ada", member_text)
        self.assertNotIn("Phone", member_text)
