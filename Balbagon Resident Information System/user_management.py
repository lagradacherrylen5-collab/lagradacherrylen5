
import customtkinter as ctk
from tkinter import ttk, messagebox
from database import connect_database


def open_user_management_page(parent, user_id):

    BURGUNDY = "#641E32"
    PLUM = "#71334F"
    CREAM = "#F8F3F0"
    WHITE = "#FFFFFF"
    TEXT = "#351722"
    MUTED = "#947D83"
    BORDER = "#E9DDE0"

    page = ctk.CTkFrame(
        parent,
        fg_color=CREAM,
        corner_radius=0
    )
    page.pack(fill="both", expand=True)

    # HEADER
    ctk.CTkLabel(
        page,
        text="User Management",
        font=("Arial", 28, "bold"),
        text_color=BURGUNDY
    ).pack(anchor="w", padx=25, pady=(20, 3))

    ctk.CTkLabel(
        page,
        text="Manage registered accounts and account approvals.",
        font=("Arial", 12),
        text_color=MUTED
    ).pack(anchor="w", padx=25, pady=(0, 15))

    # SUMMARY
    summary_frame = ctk.CTkFrame(
        page,
        fg_color="transparent"
    )
    summary_frame.pack(fill="x", padx=20, pady=5)

    for i in range(3):
        summary_frame.grid_columnconfigure(i, weight=1)

    summary_cards = {}

    summary_data = [
        ("Total Accounts", "total", BURGUNDY),
        ("Pending Accounts", "pending", PLUM),
        ("Approved Accounts", "approved", BURGUNDY)
    ]

    for i, (title, key, color) in enumerate(summary_data):

        card = ctk.CTkFrame(
            summary_frame,
            fg_color=WHITE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
            height=100
        )

        card.grid(
            row=0,
            column=i,
            sticky="nsew",
            padx=5
        )

        card.grid_propagate(False)

        ctk.CTkLabel(
            card,
            text=title,
            font=("Arial", 11),
            text_color=MUTED
        ).pack(anchor="w", padx=15, pady=(15, 5))

        value_label = ctk.CTkLabel(
            card,
            text="0",
            font=("Arial", 24, "bold"),
            text_color=color
        )
        value_label.pack(anchor="w", padx=15)

        summary_cards[key] = value_label

    # TABLE CARD
    table_card = ctk.CTkFrame(
        page,
        fg_color=WHITE,
        corner_radius=12
    )
    table_card.pack(
        fill="both",
        expand=True,
        padx=25,
        pady=15
    )

    ctk.CTkLabel(
        table_card,
        text="Registered Accounts",
        font=("Arial", 16, "bold"),
        text_color=BURGUNDY
    ).pack(anchor="w", padx=18, pady=(15, 8))

    # SEARCH
    search_frame = ctk.CTkFrame(
        table_card,
        fg_color="transparent"
    )
    search_frame.pack(fill="x", padx=15, pady=8)

    search_entry = ctk.CTkEntry(
        search_frame,
        placeholder_text="Search name, username, or account type...",
        height=36,
        width=320,
        fg_color=CREAM,
        border_color=BORDER,
        text_color=TEXT
    )
    search_entry.pack(side="left", padx=5)

    # TABLE
    table_frame = ctk.CTkFrame(
        table_card,
        fg_color=WHITE
    )
    table_frame.pack(
        fill="both",
        expand=True,
        padx=15,
        pady=5
    )

    style = ttk.Style()
    style.theme_use("clam")

    style.configure(
        "Users.Treeview",
        background=WHITE,
        foreground=TEXT,
        fieldbackground=WHITE,
        rowheight=35,
        font=("Arial", 10)
    )

    style.configure(
        "Users.Treeview.Heading",
        background=BURGUNDY,
        foreground=WHITE,
        font=("Arial", 10, "bold"),
        padding=8
    )

    tree = ttk.Treeview(
        table_frame,
        columns=(
            "ID",
            "First Name",
            "Middle Name",
            "Last Name",
            "Username",
            "User Type",
            "Status"
        ),
        show="headings",
        style="Users.Treeview"
    )

    headings = [
        ("ID", 55),
        ("First Name", 120),
        ("Middle Name", 120),
        ("Last Name", 120),
        ("Username", 140),
        ("User Type", 100),
        ("Status", 100)
    ]

    for heading, width in headings:
        tree.heading(heading, text=heading)
        tree.column(
            heading,
            width=width,
            minwidth=60,
            anchor="center"
        )

    scrollbar = ttk.Scrollbar(
        table_frame,
        orient="vertical",
        command=tree.yview
    )

    tree.configure(yscrollcommand=scrollbar.set)

    tree.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    # SELECTED USER
    def get_selected_user():

        selected = tree.selection()

        if not selected:
            messagebox.showwarning(
                "No Selection",
                "Please select an account first.",
                parent=page
            )
            return None

        values = tree.item(selected[0], "values")

        return values

    # LOAD USERS
    def load_users(keyword=""):

        conn = None

        try:
            conn = connect_database()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT user_id, first_name, middle_name,
                       last_name, username, user_type, status
                FROM users
                ORDER BY user_id DESC
            """)

            users = cursor.fetchall()

            tree.delete(*tree.get_children())

            for user in users:

                searchable = " ".join(
                    str(value) for value in user if value is not None
                ).lower()

                if keyword.lower() in searchable:
                    tree.insert(
                        "",
                        "end",
                        values=[
                            "" if value is None else value
                            for value in user
                        ]
                    )

            cursor.execute("SELECT COUNT(*) FROM users")
            summary_cards["total"].configure(
                text=str(cursor.fetchone()[0])
            )

            cursor.execute("""
                SELECT COUNT(*) FROM users
                WHERE status = 'Pending'
            """)
            summary_cards["pending"].configure(
                text=str(cursor.fetchone()[0])
            )

            cursor.execute("""
                SELECT COUNT(*) FROM users
                WHERE status = 'Approved'
            """)
            summary_cards["approved"].configure(
                text=str(cursor.fetchone()[0])
            )

        except Exception as e:
            messagebox.showerror(
                "Database Error",
                str(e),
                parent=page
            )

        finally:
            if conn:
                conn.close()

    # SEARCH
    def search_users():
        load_users(search_entry.get().strip())

    def show_all_users():
        search_entry.delete(0, "end")
        load_users()

    # APPROVE
    def approve_user():

        user = get_selected_user()

        if user is None:
            return

        account_id = user[0]
        status = user[6]

        if status == "Approved":
            messagebox.showinfo(
                "Already Approved",
                "This account is already approved.",
                parent=page
            )
            return

        if not messagebox.askyesno(
            "Approve Account",
            "Are you sure you want to approve this account?",
            parent=page
        ):
            return

        conn = None

        try:
            conn = connect_database()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE users
                SET status = 'Approved'
                WHERE user_id = ?
            """, (account_id,))

            conn.commit()

            messagebox.showinfo(
                "Success",
                "Account approved successfully!",
                parent=page
            )

            load_users(search_entry.get().strip())

        except Exception as e:
            messagebox.showerror(
                "Database Error",
                str(e),
                parent=page
            )

        finally:
            if conn:
                conn.close()

    # REJECT
    def reject_user():

        user = get_selected_user()

        if user is None:
            return

        account_id = user[0]

        if user[6] == "Rejected":
            messagebox.showinfo(
                "Already Rejected",
                "This account is already rejected.",
                parent=page
            )
            return

        if not messagebox.askyesno(
            "Reject Account",
            "Are you sure you want to reject this account?",
            parent=page
        ):
            return

        conn = None

        try:
            conn = connect_database()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE users
                SET status = 'Rejected'
                WHERE user_id = ?
            """, (account_id,))

            conn.commit()

            messagebox.showinfo(
                "Success",
                "Account rejected successfully!",
                parent=page
            )

            load_users(search_entry.get().strip())

        except Exception as e:
            messagebox.showerror(
                "Database Error",
                str(e),
                parent=page
            )

        finally:
            if conn:
                conn.close()

    # DELETE
    def delete_user():

        user = get_selected_user()

        if user is None:
            return

        account_id = user[0]

        if str(account_id) == str(user_id):
            messagebox.showwarning(
                "Cannot Delete",
                "You cannot delete your own account.",
                parent=page
            )
            return

        if not messagebox.askyesno(
            "Delete Account",
            "Are you sure you want to permanently delete this account?",
            parent=page
        ):
            return

        conn = None

        try:
            conn = connect_database()
            cursor = conn.cursor()

            cursor.execute("""
                DELETE FROM users
                WHERE user_id = ?
            """, (account_id,))

            conn.commit()

            messagebox.showinfo(
                "Success",
                "Account deleted successfully!",
                parent=page
            )

            load_users(search_entry.get().strip())

        except Exception as e:
            messagebox.showerror(
                "Delete Error",
                "Unable to delete this account.\n\n" + str(e),
                parent=page
            )

        finally:
            if conn:
                conn.close()

    # BUTTONS
    button_frame = ctk.CTkFrame(
        table_card,
        fg_color="transparent"
    )
    button_frame.pack(fill="x", padx=15, pady=12)

    ctk.CTkButton(
        search_frame,
        text="Search",
        width=85,
        height=36,
        fg_color=BURGUNDY,
        hover_color=PLUM,
        command=search_users
    ).pack(side="left", padx=5)

    ctk.CTkButton(
        search_frame,
        text="Show All",
        width=85,
        height=36,
        fg_color="#EBD4DB",
        hover_color="#DDBBC5",
        text_color=BURGUNDY,
        command=show_all_users
    ).pack(side="left", padx=5)

    search_entry.bind(
        "<Return>",
        lambda event: search_users()
    )

    ctk.CTkButton(
        button_frame,
        text="Approve Account",
        fg_color=BURGUNDY,
        hover_color=PLUM,
        command=approve_user
    ).pack(side="left", padx=5)

    ctk.CTkButton(
        button_frame,
        text="Reject Account",
        fg_color="#A64B5D",
        hover_color="#843747",
        command=reject_user
    ).pack(side="left", padx=5)

    ctk.CTkButton(
        button_frame,
        text="Delete Account",
        fg_color="#777777",
        hover_color="#555555",
        command=delete_user
    ).pack(side="left", padx=5)

    ctk.CTkButton(
        button_frame,
        text="Refresh",
        fg_color=PLUM,
        hover_color=BURGUNDY,
        command=show_all_users
    ).pack(side="right", padx=5)

    # INITIAL LOAD
    load_users()

    return page
