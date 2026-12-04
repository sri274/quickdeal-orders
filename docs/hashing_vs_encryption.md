Hashing vs encryption: Hashing is one-way, so a stored hash cannot be turned back into the password; encryption is two-way, so the original data can be recovered with a key.
In QuickDeal, passwords belong to hashing: the app only needs to check that a typed password matches, never to read it back, so users.password_hash holds a salted PBKDF2 hash.
Encryption would belong to data the app must read again, such as customer contact details stored at rest or a backup of report.json; this application does not need it.
