
import hashlib
import secrets
from getpass import getpass

from database import connect_database


# ==========================================
# PASSWORD HASHING
# ==========================================

def hash_password(password):

    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        600000
    ).hex()

    return f"{salt}${password_hash}"


# ==========================================
# CREATE ADMIN ACCOUNT
# ==========================================

def setup_admin():

    conn = None

    try:

        conn = connect_database()
        cursor = conn.cursor()

        # CHECK EXISTING ADMIN
        cursor.execute("""
            SELECT user_id
            FROM users
            WHERE user_type = 'Admin'
            LIMIT 1
        """)

        if cursor.fetchone():

            print("\nAn Admin account already exists!")
            return

        print("\n===================================")
        print("   CREATE FIRST ADMIN ACCOUNT")
        print("===================================\n")

        first_name = input("First Name: ").strip()
        middle_name = input("Middle Name (optional): ").strip()
        last_name = input("Last Name: ").strip()
        username = input("Username: ").strip()

        password = getpass("Password: ")
        confirm_password = getpass("Confirm Password: ")

        # VALIDATION
        if not first_name or not last_name or not username or not password:

            print("\nPlease complete all required fields.")
            return

        if not first_name.replace(" ", "").isalpha():

            print("\nInvalid first name.")
            return

        if not last_name.replace(" ", "").isalpha():

            print("\nInvalid last name.")
            return

        if len(username) < 4:

            print("\nUsername must contain at least 4 characters.")
            return

        if len(password) < 8:

            print("\nPassword must contain at least 8 characters.")
            return

        if password != confirm_password:

            print("\nPasswords do not match!")
            return

        # CHECK DUPLICATE USERNAME
        cursor.execute("""
            SELECT user_id
            FROM users
            WHERE username = ?
        """, (username,))

        if cursor.fetchone():

            print("\nThis username is already taken!")
            return

        # HASH PASSWORD
        password_hash = hash_password(password)

        # INSERT ADMIN
        cursor.execute("""
            INSERT INTO users (
                first_name,
                middle_name,
                last_name,
                username,
                password_hash,
                user_type,
                status
            )
            VALUES (?, ?, ?, ?, ?, 'Admin', 'Approved')
        """, (
            first_name,
            middle_name or None,
            last_name,
            username,
            password_hash
        ))

        conn.commit()

        print("\n===================================")
        print("  ADMIN ACCOUNT CREATED!")
        print("===================================")
        print("Name:", first_name, last_name)
        print("Username:", username)
        print("Account Type: Admin")
        print("Status: Approved")
        print("Password: Successfully Hashed")
        print("===================================\n")

    except Exception as e:

        if conn:
            conn.rollback()

        print("\nError creating Admin account:")
        print(e)

    finally:

        if conn:
            conn.close()


# ==========================================
# RUN PROGRAM
# ==========================================

if __name__ == "__main__":
    setup_admin()
