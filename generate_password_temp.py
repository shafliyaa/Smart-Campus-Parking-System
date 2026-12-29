from werkzeug.security import generate_password_hash

password = "ahmad1234"

hashed_password = generate_password_hash(password)

print(hashed_password)