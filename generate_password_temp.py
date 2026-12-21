from werkzeug.security import generate_password_hash

password = "admin1234"

hashed_password = generate_password_hash(password)

print(hashed_password)