
import customtkinter as ctk
from tkinter import messagebox
import sqlite3
import hashlib
import secrets
from database import connect_database


BURGUNDY = "#641E32"
PLUM = "#71334F"
PINK = "#D98296"
LIGHT_PINK = "#F3DCE2"
CREAM = "#F8F3F0"
WHITE = "#FFFFFF"
TEXT = "#351722"
MUTED = "#947D83"


# ==========================================
# PASSWORD HASHING
# ==========================================

def hash_password(password):
    salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        600000
    )

    return salt + "$" + hashed.hex()


# ==========================================
# SIGNUP WINDOW
# ==========================================

def show_signup(root):

    for widget in root.winfo_children():
        widget.destroy()

    root.title("Create Account - Balbagon Resident Information System")
    root.geometry("1100x720")
    root.minsize(900, 650)
    root.configure(fg_color=CREAM)
    root.state("zoomed")

    # ======================================
    # BACK TO LOGIN
    # ======================================

    def show_login_page():
        from login import show_login
        show_login(root)

    # ======================================
    # MAIN CONTAINER
    # ======================================

    main_frame = ctk.CTkFrame(
        root,
        fg_color=CREAM,
        corner_radius=0
    )
    main_frame.pack(fill="both", expand=True)

    # ======================================
    # LEFT PANEL
    # ======================================

    left_panel = ctk.CTkFrame(
        main_frame,
        fg_color=BURGUNDY,
        corner_radius=0,
        width=400
    )
    left_panel.pack(side="left", fill="both")
    left_panel.pack_propagate(False)

    ctk.CTkLabel(
        left_panel,
        text="B",
        width=75,
        height=75,
        corner_radius=18,
        fg_color=WHITE,
        text_color=BURGUNDY,
        font=("Arial", 42, "bold")
    ).pack(pady=(140, 20))

    ctk.CTkLabel(
        left_panel,
        text="BALBAGON",
        font=("Arial", 29, "bold"),
        text_color=WHITE
    ).pack()

    ctk.CTkLabel(
        left_panel,
        text="RESIDENT INFORMATION SYSTEM",
        font=("Arial", 12, "bold"),
        text_color=LIGHT_PINK
    ).pack(pady=5)

    ctk.CTkLabel(
        left_panel,
        text="Building a connected\nand organized community.",
        font=("Arial", 16),
        text_color=WHITE,
        justify="center"
    ).pack(pady=35)

    # ======================================
    # RIGHT PANEL
    # ======================================

    right_panel = ctk.CTkFrame(
        main_frame,
        fg_color=CREAM,
        corner_radius=0
    )
    right_panel.pack(
        side="right",
        fill="both",
        expand=True
    )

    # ======================================
    # SCROLLABLE SIGNUP CARD
    # ======================================

    signup_card = ctk.CTkScrollableFrame(
        right_panel,
        width=480,
        height=650,
        fg_color=WHITE,
        corner_radius=18,
        border_width=1,
        border_color="#E9DDE0",
        scrollbar_button_color=LIGHT_PINK,
        scrollbar_button_hover_color=PINK
    )

    signup_card.place(
        relx=0.5,
        rely=0.5,
        anchor="center"
    )

    # ======================================
    # BACK BUTTON
    # ======================================

    ctk.CTkButton(
        signup_card,
        text="← BACK TO LOGIN",
        width=160,
        height=35,
        fg_color="transparent",
        hover_color=LIGHT_PINK,
        text_color=BURGUNDY,
        font=("Arial", 12, "bold"),
        anchor="w",
        command=show_login_page
    ).pack(
        anchor="w",
        padx=35,
        pady=(20, 5)
    )

    # ======================================
    # HEADER
    # ======================================

    ctk.CTkLabel(
        signup_card,
        text="Create Your Account",
        font=("Arial", 25, "bold"),
        text_color=BURGUNDY
    ).pack(pady=(10, 5), padx=35)

    ctk.CTkLabel(
        signup_card,
        text="Fill in your information to register.",
        font=("Arial", 12),
        text_color=MUTED
    ).pack(pady=(0, 15))

    # ======================================
    # FORM
    # ======================================

    form = ctk.CTkFrame(
        signup_card,
        fg_color="transparent"
    )
    form.pack(fill="x", padx=35)

    def create_label(text):

        ctk.CTkLabel(
            form,
            text=text,
            font=("Arial", 11, "bold"),
            text_color=TEXT
        ).pack(anchor="w", pady=(5, 3))

    def create_entry(placeholder, show=None):

        entry = ctk.CTkEntry(
            form,
            height=38,
            placeholder_text=placeholder,
            fg_color="#FBF8F8",
            border_color="#E5D5DA",
            text_color=TEXT,
            corner_radius=8,
            show=show
        )

        entry.pack(fill="x", pady=(0, 3))

        return entry

    # FIRST NAME

    create_label("First Name")
    first_name_entry = create_entry("Enter first name")

    # MIDDLE NAME

    create_label("Middle Name (Optional)")
    middle_name_entry = create_entry("Enter middle name")

    # LAST NAME

    create_label("Last Name")
    last_name_entry = create_entry("Enter last name")

    # USERNAME

    create_label("Username")
    username_entry = create_entry("Create a username")

    # PASSWORD

    create_label("Password")
    password_entry = create_entry(
        "Create a password",
        show="●"
    )

    # CONFIRM PASSWORD

    create_label("Confirm Password")
    confirm_password_entry = create_entry(
        "Confirm your password",
        show="●"
    )

    # ACCOUNT TYPE

    create_label("Account Type")

    account_type_entry = ctk.CTkEntry(
        form,
        height=38,
        fg_color="#F3ECEE",
        border_color="#E5D5DA",
        text_color=MUTED,
        corner_radius=8
    )

    account_type_entry.insert(0, "Staff")
    account_type_entry.configure(state="disabled")
    account_type_entry.pack(fill="x", pady=(0, 5))

    # ======================================
    # SHOW PASSWORD
    # ======================================

    show_password_var = ctk.BooleanVar(value=False)

    def toggle_password():

        if show_password_var.get():
            password_entry.configure(show="")
            confirm_password_entry.configure(show="")
        else:
            password_entry.configure(show="●")
            confirm_password_entry.configure(show="●")

    ctk.CTkCheckBox(
        form,
        text="Show Password",
        variable=show_password_var,
        command=toggle_password,
        font=("Arial", 11),
        text_color=MUTED,
        fg_color=BURGUNDY,
        hover_color=PLUM,
        checkmark_color=WHITE
    ).pack(
        anchor="w",
        pady=8
    )

    # ======================================
    # SAVE ACCOUNT FUNCTION
    # ======================================

    def register_account():

        first_name = first_name_entry.get().strip()
        middle_name = middle_name_entry.get().strip()
        last_name = last_name_entry.get().strip()
        username = username_entry.get().strip()
        password = password_entry.get()
        confirm_password = confirm_password_entry.get()

        # REQUIRED FIELDS

        if not first_name or not last_name or not username or not password or not confirm_password:
            messagebox.showwarning(
                "Missing Information",
                "Please fill in all required fields."
            )
            return

        # NAME VALIDATION

        if not first_name.replace(" ", "").isalpha():
            messagebox.showwarning(
                "Invalid Name",
                "Please enter a valid first name."
            )
            return

        if not last_name.replace(" ", "").isalpha():
            messagebox.showwarning(
                "Invalid Name",
                "Please enter a valid last name."
            )
            return

        # USERNAME VALIDATION

        if len(username) < 4:
            messagebox.showwarning(
                "Invalid Username",
                "Username must contain at least 4 characters."
            )
            return

        # PASSWORD VALIDATION

        if len(password) < 8:
            messagebox.showwarning(
                "Weak Password",
                "Password must contain at least 8 characters."
            )
            return

        if password != confirm_password:
            messagebox.showerror(
                "Password Error",
                "Passwords do not match."
            )
            return

        conn = None

        try:

            conn = connect_database()
            cursor = conn.cursor()

            # CHECK DUPLICATE USERNAME

            cursor.execute("""
                SELECT user_id
                FROM users
                WHERE username = ?
            """, (username,))

            if cursor.fetchone():

                messagebox.showerror(
                    "Username Taken",
                    "This username is already registered."
                )
                return

            # HASH PASSWORD

            password_hash = hash_password(password)

            # SAVE STAFF ACCOUNT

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
                VALUES (?, ?, ?, ?, ?, 'Staff', 'Pending')
            """, (
                first_name,
                middle_name if middle_name else None,
                last_name,
                username,
                password_hash
            ))

            conn.commit()

            messagebox.showinfo(
                "Registration Successful",
                "Your account has been saved successfully!\n\n"
                "Account Type: Staff\n"
                "Status: Pending\n\n"
                "Please wait for the Admin to approve your account."
            )

            show_login_page()

        except sqlite3.Error as e:

            if conn:
                conn.rollback()

            messagebox.showerror(
                "Database Error",
                f"Unable to save account:\n{e}"
            )

        finally:

            if conn:
                conn.close()

    # ======================================
    # SAVE ACCOUNT BUTTON
    # ======================================

    ctk.CTkButton(
        signup_card,
        text="SAVE ACCOUNT",
        height=46,
        fg_color=BURGUNDY,
        hover_color=PLUM,
        text_color=WHITE,
        font=("Arial", 14, "bold"),
        corner_radius=9,
        command=register_account
    ).pack(
        fill="x",
        padx=35,
        pady=(15, 10)
    )

    # ======================================
    # BACK TO LOGIN BUTTON - BOTTOM
    # ======================================

    ctk.CTkButton(
        signup_card,
        text="← BACK TO LOGIN",
        height=40,
        fg_color=LIGHT_PINK,
        hover_color=PINK,
        text_color=BURGUNDY,
        font=("Arial", 12, "bold"),
        corner_radius=9,
        command=show_login_page
    ).pack(
        fill="x",
        padx=35,
        pady=(0, 25)
    )

    username_entry.focus()
