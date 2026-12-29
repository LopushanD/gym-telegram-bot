from pathlib import Path

ALL_COMMANDS_ADMIN_COMMAND = "commands"
GIVE_KEY_ADMIN_COMMAND = "givekey"
GIVE_KEY_ADMIN_COMMAND_ALIAS = "keygive"
GIVE_KEY_ADMIN_COMMANDS = (GIVE_KEY_ADMIN_COMMAND, GIVE_KEY_ADMIN_COMMAND_ALIAS)
CHANGE_KEY_OWNER_ADMIN_COMMAND = "keychangeowner"
ADD_USER_ADMIN_COMMAND = "adduser"
ADD_USER_ADMIN_COMMAND_ALIAS = "useradd"
ADD_USER_ADMIN_COMMANDS = (ADD_USER_ADMIN_COMMAND, ADD_USER_ADMIN_COMMAND_ALIAS)
ADD_KEY_ADMIN_COMMAND = "addkey"
UPDATE_USER_ADMIN_COMMAND = "updateuser"
UPDATE_USER_ADMIN_COMMAND_ALIAS = "userupdate"
UPDATE_USER_ADMIN_COMMANDS = (UPDATE_USER_ADMIN_COMMAND, UPDATE_USER_ADMIN_COMMAND_ALIAS)
UPDATE_KEY_ADMIN_COMMAND = "keyupdate"
SET_ADMIN_ADMIN_COMMAND = "setadmin"
SHOW_USERS_ADMIN_COMMAND = "users"
SHOW_KEY_HISTORY_ADMIN_COMMAND = "keyhistory"
SHOW_KEY_STATUS_ADMIN_COMMAND = "keystatus"
ACTIVATE_KEY_ADMIN_COMMAND = "activatekey"
DEACTIVATE_KEY_ADMIN_COMMAND = "deactivatekey"
COMMAND_DOCS_ROOT = Path(__file__).resolve().parents[1] / "assets" / "admin_docs"
COMMAND_DOC_PATHS = {
    ALL_COMMANDS_ADMIN_COMMAND: COMMAND_DOCS_ROOT / "commands.md",
    GIVE_KEY_ADMIN_COMMAND: COMMAND_DOCS_ROOT / "givekey.md",
    CHANGE_KEY_OWNER_ADMIN_COMMAND: COMMAND_DOCS_ROOT / "keychangeowner.md",
    ADD_USER_ADMIN_COMMAND: COMMAND_DOCS_ROOT / "adduser.md",
    ADD_KEY_ADMIN_COMMAND: COMMAND_DOCS_ROOT / "addkey.md",
    UPDATE_USER_ADMIN_COMMAND: COMMAND_DOCS_ROOT / "updateuser.md",
    UPDATE_KEY_ADMIN_COMMAND: COMMAND_DOCS_ROOT / "keyupdate.md",
    SET_ADMIN_ADMIN_COMMAND: COMMAND_DOCS_ROOT / "setadmin.md",
    SHOW_USERS_ADMIN_COMMAND: COMMAND_DOCS_ROOT / "users.md",
    SHOW_KEY_HISTORY_ADMIN_COMMAND: COMMAND_DOCS_ROOT / "keyhistory.md",
    SHOW_KEY_STATUS_ADMIN_COMMAND: COMMAND_DOCS_ROOT / "keystatus.md",
    ACTIVATE_KEY_ADMIN_COMMAND: COMMAND_DOCS_ROOT / "activatekey.md",
    DEACTIVATE_KEY_ADMIN_COMMAND: COMMAND_DOCS_ROOT / "deactivatekey.md",
}
def load_command_documentation(command_name) -> str:
    try:
        command_doc_path = COMMAND_DOC_PATHS[command_name]
    except KeyError as exc:
        raise ValueError(f"Unknown admin command: {command_name}") from exc

    try:
        return command_doc_path.read_text(encoding="utf-8").strip()
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Admin doc asset not found: {command_doc_path}") from exc
