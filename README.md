# QuickDeal Order Manager

A Python command-line application for QuickDeal Electronics. It manages customers, products and sales orders on a SQLite database, with discount policies, stock control, role-based access, transactions, logging and a JSON report. This is Part B of the LevelShift QuickDeal mini project.

## Requirements

- Python 3.10 or newer (developed on Python 3.14)
- No external packages. SQLite, hashlib, unittest and json are part of Python.

## Project structure

| Path | Purpose |
|---|---|
| `schema.sql`, `seed.sql` | Table definitions and the shared sample data |
| `models.py` | Product, Customer, OrderItem, Order, discount policies, custom exceptions |
| `repository.py` | Database access (Repository interface and SQLite implementation) |
| `service.py` | Business rules: login, placing, shipping and cancelling orders, reports |
| `main.py` | Menu-driven command-line interface |
| `setup_users.py` | Creates the two login users with salted password hashes |
| `load_db_stdin.py` | Loads `schema.sql` and `seed.sql` into `quickdeal.db` |
| `tests/test_quickdeal.py` | Unit tests and the integration test |
| `docs/` | Requirements, diagrams, SDLC table, normalisation, ACID note, test report, debugging log, REST note, sample `app.log` and `report.json` |

## Setup

Run these in PowerShell from the project folder, one at a time:

```
Get-Content schema.sql, seed.sql -Raw | python load_db_stdin.py
python setup_users.py
```

This creates a freshly seeded `quickdeal.db` and the two users, `meera` (CLERK) and `karthik` (MANAGER). Their passwords are defined in `setup_users.py`.

## Run

```
python main.py
```

Log in, then choose from the menu: add customer, add product, place order, ship order, cancel order, view order, reports, search customer, export report (JSON), exit.

The acceptance scenario S1 to S11 must be run once, on a freshly seeded database, because order numbers 1007 and 1008 depend on it. To start again, delete `app.log` and `report.json`, then repeat the setup steps.

## Test

```
python -m unittest discover -s tests -v
```

The tests use an in-memory database, so the real `quickdeal.db` is not touched.

## Security: how passwords are set

Passwords are never stored in plain text. `setup_users.py` hashes each password with PBKDF2 (from `hashlib`) using a random salt and stores the result in `users.password_hash`. At login, the typed password is hashed the same way and compared with the stored value. To set or change a password, edit `USERS` in `setup_users.py` and run `python setup_users.py`, which recreates both users. All SQL uses parameterised queries. Only a MANAGER can give a discount above 10 percent or cancel an order that is already Approved.

## Version control

Work is committed in small steps. The bulk discount policy was developed on the branch `feature/discount-policy` and merged into `main`. `app.log`, the database file and `__pycache__` are listed in `.gitignore`.