I chose Python because it is quick to write, has SQLite built in (no server to install), and supports object-oriented design and unit testing out of the box.
Python is an interpreted language: code runs line by line through an interpreter, which is easy to debug but slower than compiled languages like Java or C, which are translated to machine code or bytecode before running.
For a small order-management tool, Python's speed is more than enough.
In this application the menu in main.py is the frontend (what the user sees and types), while service.py, models.py and repository.py are the backend (business logic and data access).
Both run in one process on one machine, with SQLite as the embedded database, so there is no separate client-server network.