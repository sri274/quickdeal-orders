# QuickDeal Order Manager: Debugging Log (B7)

## Entry 1: Runtime error (file not found, suspected OneDrive duplicate)

| Item | Details |
|---|---|
| Type | Runtime error (environment) |
| Symptom | `python setup_users.py` failed with `can't open file '...\quickdeal-orders\setup_users.py': [Errno 2] No such file or directory`, even though the project files were open in VS Code. |
| How the cause was found | The project sits inside a OneDrive-synced Desktop folder, so a duplicate or conflict copy of the file was suspected. I ran `dir` to list the folder the terminal was actually in, then searched the whole user profile with `Get-ChildItem -Path "$HOME" -Recurse -Filter setup_users.py`. The search found no second copy, and `dir` showed the real cause: the file was named `setup_users` with no `.py` extension. |
| Fix | `Rename-Item setup_users setup_users.py`. The script then ran. |
| Lesson | Check the exact file name and the current folder with `dir` before suspecting sync problems. A live SQLite database should also live outside a syncing folder, so the project is better kept in a path like `C:\dev\quickdeal-orders`. |

## Entry 2: Logical error (commit in the wrong place)

| Item | Details |
|---|---|
| Type | Logical error |
| Symptom | Login with a valid user returned "Invalid username or password.", because the users created by `setup_users.py` were not being saved. |
| How the cause was found | `setup_users.py` printed "User meera (CLERK) created" but never called `conn.commit()`, so SQLite threw the inserts away when the connection closed. While adding the fix, `conn.commit()` and `conn.close()` were first pasted at the end of `export_report` in `service.py`. Reading that code showed they sat after `return`, so they could never run. |
| Fix | Removed both lines from `service.py` and put `conn.commit()` before `conn.close()` at the end of `setup_users.py`. Re-running the script and checking the `users` table showed `meera` and `karthik`. |
| Lesson | A success message does not prove the data was saved. Check the table after writing, and place code in the file that actually owns the connection. |

## Entry 3: Syntax error

| Item | Details |
|---|---|
| Type | Syntax error |
| Symptom | (fill in a syntax error you actually met, for example the exact message Python printed) |
| How the cause was found | (what the error message pointed to, for example the line number) |
| Fix | (what you changed) |