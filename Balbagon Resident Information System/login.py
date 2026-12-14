
import customtkinter as ctk
import hashlib
from tkinter import messagebox

from admin_dashboard import open_admin_dashboard
from database import connect_database


# ==========================================
# BURGUNDY COLOR THEME
# ==========================================

BURGUNDY = "#641E32"
DARK_BURGUNDY = "#451322"
LIGHT_BURGUNDY = "#8B3A50"
CREAM = "#F8F3F0"
WHITE = "#FFFFFF"
TEXT_DARK = "#351722"
MUTED = "#987B83"
INPUT_BG = "#F7F0F1"


# ==========================================
# PASSWORD VERIFICATION
# ==========================================

def verify_password(password, stored_hash):
    try:
        salt, original_hash = stored_hash.split("$")

        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            600000
        ).hex()

        return new_hash == original_hash

    except Exception:
        return False


# ==========================================
# LOGIN WINDOW
# ==========================================

def show_login(root):

    for widget in root.winfo_children():
        widget.destroy()

    root.unbind("<Return>")

    root.title("Balbagon Resident Information System")
    root.geometry("1100x700")
    root.minsize(900, 600)
    root.configure(fg_color=CREAM)
    root.state("zoomed")

    main_frame = ctk.CTkFrame(
        root,
        fg_color=CREAM,
        corner_radius=0
    )
    main_frame.pack(fill="both", expand=True)

    main_frame.grid_columnconfigure(0, weight=1)
    main_frame.grid_columnconfigure(1, weight=1)
    main_frame.grid_rowconfigure(0, weight=1)

    # ======================================
    # LEFT SIDE - BRANDING
    # ======================================

    left_frame = ctk.CTkFrame(
        main_frame,
        fg_color=BURGUNDY,
        corner_radius=0
    )
    left_frame.grid(row=0, column=0, sticky="nsew")

    branding = ctk.CTkFrame(
        left_frame,
        fg_color="transparent"
    )
    branding.place(
        relx=0.5,
        rely=0.5,
        anchor="center"
    )

    ctk.CTkLabel(
        branding,
        text="B",
        width=100,
        height=100,
        corner_radius=50,
        fg_color=WHITE,
        text_color=BURGUNDY,
        font=("Arial", 55, "bold")
    ).pack(pady=(0, 25))

    ctk.CTkLabel(
        branding,
        text="BALBAGON",
        font=("Arial", 38, "bold"),
        text_color=WHITE
    ).pack(pady=(0, 5))

    ctk.CTkLabel(
        branding,
        text="RESIDENT INFORMATION SYSTEM",
        font=("Arial", 15, "bold"),
        text_color="#F0DDE2"
    ).pack(pady=(0, 20))

    ctk.CTkFrame(
        branding,
        width=90,
        height=3,
        fg_color="#D9A8B5"
    ).pack(pady=10)

    ctk.CTkLabel(
        branding,
        text="Organizing resident records\nfor a better community.",
        font=("Arial", 16),
        text_color="#F4E7EA",
        justify="center"
    ).pack(pady=15)

    ctk.CTkLabel(
        left_frame,
        text="BARANGAY BALBAGON • CAMIGUIN",
        font=("Arial", 11, "bold"),
        text_color="#E8CBD2"
    ).place(
        relx=0.5,
        rely=0.95,
        anchor="center"
    )

    # ======================================
    # RIGHT SIDE - LOGIN
    # ======================================

    right_frame = ctk.CTkFrame(
        main_frame,
        fg_color=CREAM,
        corner_radius=0
    )
    right_frame.grid(row=0, column=1, sticky="nsew")

    login_card = ctk.CTkFrame(
        right_frame,
        width=410,
        height=550,
        fg_color=WHITE,
        corner_radius=20,
        border_width=1,
        border_color="#E8DADD"
    )

    login_card.place(
        relx=0.5,
        rely=0.5,
        anchor="center"
    )

    login_card.pack_propagate(False)

    # LOGIN HEADER

    ctk.CTkLabel(
        login_card,
        text="Welcome Back!",
        font=("Arial", 29, "bold"),
        text_color=BURGUNDY
    ).pack(pady=(35, 5))

    ctk.CTkLabel(
        login_card,
        text="Sign in to access your account",
        font=("Arial", 13),
        text_color=MUTED
    ).pack(pady=(0, 25))

    # USERNAME

    ctk.CTkLabel(
        login_card,
        text="Username",
        font=("Arial", 13, "bold"),
        text_color=TEXT_DARK,
        anchor="w"
    ).pack(fill="x", padx=35, pady=(0, 7))

    username_entry = ctk.CTkEntry(
        login_card,
        height=45,
        placeholder_text="Enter your username",
        font=("Arial", 14),
        fg_color=INPUT_BG,
        text_color=TEXT_DARK,
        placeholder_text_color=MUTED,
        border_color="#E2CED3",
        border_width=1,
        corner_radius=9
    )
    username_entry.pack(fill="x", padx=35, pady=(0, 18))

    # PASSWORD

    ctk.CTkLabel(
        login_card,
        text="Password",
        font=("Arial", 13, "bold"),
        text_color=TEXT_DARK,
        anchor="w"
    ).pack(fill="x", padx=35, pady=(0, 7))

    password_entry = ctk.CTkEntry(
        login_card,
        height=45,
        placeholder_text="Enter your password",
        show="*",
        font=("Arial", 14),
        fg_color=INPUT_BG,
        text_color=TEXT_DARK,
        placeholder_text_color=MUTED,
        border_color="#E2CED3",
        border_width=1,
        corner_radius=9
    )
    password_entry.pack(fill="x", padx=35, pady=(0, 12))

    # SHOW PASSWORD

    show_password = ctk.BooleanVar(value=False)

    def toggle_password():

        if show_password.get():
            password_entry.configure(show="")
        else:
            password_entry.configure(show="*")

    show_checkbox = ctk.CTkCheckBox(
        login_card,
        text="Show Password",
        variable=show_password,
        command=toggle_password,
        font=("Arial", 12),
        text_color=TEXT_DARK,
        fg_color=BURGUNDY,
        hover_color=LIGHT_BURGUNDY,
        border_color=BURGUNDY,
        checkbox_width=18,
        checkbox_height=18
    )
    show_checkbox.pack(
        anchor="w",
        padx=35,
        pady=(0, 22)
    )

    # ======================================
    # LOGIN FUNCTION
    # ======================================

    def login():

        username = username_entry.get().strip()
        password = password_entry.get()

        if not username or not password:
            messagebox.showwarning(
                "Missing Information",
                "Please enter your username and password."
            )
            return

        conn = None

        try:
            conn = connect_database()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT user_id, first_name, username,
                       password_hash, user_type, status
                FROM users
                WHERE username = ?
            """, (username,))

            user = cursor.fetchone()

        except Exception as e:
            messagebox.showerror(
                "Database Error",
                str(e)
            )
            return

        finally:
            if conn:
                conn.close()

        if user is None:
            messagebox.showerror(
                "Login Failed",
                "Incorrect username or password."
            )
            return

        user_id, first_name, db_username, stored_hash, user_type, status = user

        # VERIFY PASSWORD

        if not verify_password(password, stored_hash):
            messagebox.showerror(
                "Login Failed",
                "Incorrect username or password."
            )
            return

        # CHECK ACCOUNT STATUS

        if status == "Pending":
            messagebox.showwarning(
                "Account Pending",
                "Your account is still waiting for Admin approval."
            )
            return

        if status == "Rejected":
            messagebox.showerror(
                "Account Rejected",
                "Your account registration was rejected."
            )
            return

        if status != "Approved":
            messagebox.showerror(
                "Account Error",
                "Your account has an invalid status."
            )
            return

        # CHECK USER TYPE

        if user_type not in ("Admin", "Staff"):
            messagebox.showerror(
                "Access Restricted",
                "Invalid account type."
            )
            return

        # OPEN SHARED DASHBOARD

        open_admin_dashboard(
            root,
            user_id,
            first_name,
            db_username,
            user_type
        )

    # LOGIN BUTTON

    login_button = ctk.CTkButton(
        login_card,
        text="LOGIN",
        height=48,
        font=("Arial", 16, "bold"),
        fg_color=BURGUNDY,
        hover_color=DARK_BURGUNDY,
        text_color=WHITE,
        corner_radius=10,
        command=login
    )

    login_button.pack(
        fill="x",
        padx=35,
        pady=(0, 12)
    )

    # ======================================
    # SIGN UP BUTTON
    # ======================================

    def open_signup_page():

        from signup import show_signup
        show_signup(root)

    ctk.CTkButton(
        login_card,
        text="CREATE AN ACCOUNT",
        height=45,
        font=("Arial", 14, "bold"),
        fg_color=LIGHT_BURGUNDY,
        hover_color=BURGUNDY,
        text_color=WHITE,
        corner_radius=10,
        command=open_signup_page
    ).pack(
        fill="x",
        padx=35,
        pady=(0, 15)
    )

    ctk.CTkLabel(
        login_card,
        text="Don't have an account? Sign up above.",
        font=("Arial", 11),
        text_color=MUTED
    ).pack(pady=(0, 5))

    ctk.CTkLabel(
        login_card,
        text="BALBAGON RESIDENT INFORMATION SYSTEM",
        font=("Arial", 9, "bold"),
        text_color=MUTED
    ).pack(pady=(0, 12))

    username_entry.focus()

    root.bind(
        "<Return>",
        lambda event: login()
    )
