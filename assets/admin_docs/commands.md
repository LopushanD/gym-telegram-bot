*Available commands*

Command input format:
Required inputs are written without brackets\.
Optional inputs are written inside square brackets\.

Each command has `-h` or `--help` option, which will show detailed description and usage of the corresponding command\. If this option is included, all other options are ignored\.

If you enter a command that requires at least one input with no inputs, you will get a message with a short usage hint\.
\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=\=

`/adduser telegram_id name surname room telegram_name`
Alias: `/useradd`
Register a new gym member\.

`/addkey owner_telegram_id [key_name]`
Create one inactive key owned and held by a registered member\.
Key name defaults to "Unnamed"\.

`/updateuser telegram_id option value [option value ...]`
Alias: `/userupdate`
Update specific gym member fields\. Options can be supplied in any order\.
Available options: `-n` or `--name`, `-s` or `--surname`, `-r` or `--room`, `-t` or `--telegram-name`\.

`/keyupdate key_id option value [option value ...]`
Update specific key fields\. Options can be supplied in any order\.
Available options: `-c` or `--current-holder`, `-o` or `--owner`, `-a` or `--activate`, `-n` or `--name`, `-m` or `--mailbox`\.
Holder and owner values are Telegram IDs\. Active and mailbox values are `True` or `False`\.

`/users option value [option value ...]`
List gym members matching the optional filters\.
Available options: `-n` or `--name`, `-s` or `--surname`, `-r` or `--room`\.

`/givekey key_id telegram_id [-m/--mailbox True/False]`
Alias: `/keygive`
Record delivery to a registered member or their mailbox\.
Use `-m` or `--mailbox` with `False` for the member themselves or `True` for their mailbox\. Defaults to `False`\.

`/keyhistory key_id [last_n_records]`
List recent _n_ holder changes for a key\. _n_ defaults to 5\.

`/keystatus key_id`
Show a key's current holder, owner and active status\.

`/keychangeowner key_id telegram_id`
Change a key's owner\.

`/activatekey key_id`
Activate a key\.

`/deactivatekey key_id`
Deactivate a key\.

`/setadmin telegram_id True/False`
Grant or remove admin rights for a registered gym member\.
