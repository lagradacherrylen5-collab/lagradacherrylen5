
import customtkinter as ctk
from tkinter import ttk, messagebox
import sqlite3
from database import connect_database


def open_households_page(parent, user_id):

    page = ctk.CTkFrame(parent, fg_color="#F8F3F0", corner_radius=0)
    page.pack(fill="both", expand=True)

    BURGUNDY = "#641E32"
    PLUM = "#71334F"
    WHITE = "#FFFFFF"
    TEXT = "#351722"
    MUTED = "#947D83"

    selected_household_id = None

    # HEADER
    header = ctk.CTkFrame(page, fg_color="transparent")
    header.pack(fill="x", padx=25, pady=(18, 5))

    ctk.CTkLabel(
        header,
        text="Household Management",
        font=("Arial", 27, "bold"),
        text_color=BURGUNDY
    ).pack(anchor="w")

    ctk.CTkLabel(
        header,
        text="Manage household records in Barangay Balbagon.",
        font=("Arial", 13),
        text_color=MUTED
    ).pack(anchor="w", pady=(3, 0))

    # FORM CARD
    form = ctk.CTkFrame(page, fg_color=WHITE, corner_radius=14)
    form.pack(fill="x", padx=25, pady=8)

    ctk.CTkLabel(
        form,
        text="Household Information",
        font=("Arial", 17, "bold"),
        text_color=BURGUNDY
    ).grid(row=0, column=0, columnspan=3,
           sticky="w", padx=18, pady=10)

    def make_entry(placeholder, row, column):
        entry = ctk.CTkEntry(
            form,
            placeholder_text=placeholder,
            width=220,
            height=36
        )
        entry.grid(row=row, column=column, padx=12, pady=6)
        return entry

    household_number = make_entry("Household Number", 1, 0)
    sitio_purok = make_entry("Sitio / Purok", 1, 1)
    street = make_entry("Street", 1, 2)
    barangay = make_entry("Barangay", 2, 0)
    municipality = make_entry("Municipality", 2, 1)
    province = make_entry("Province", 2, 2)

    barangay.insert(0, "Balbagon")

    # TABLE CARD
    table_card = ctk.CTkFrame(page, fg_color=WHITE, corner_radius=14)
    table_card.pack(fill="both", expand=True, padx=25, pady=8)

    # SEARCH BAR - ABOVE TABLE
    search_frame = ctk.CTkFrame(
        table_card,
        fg_color="transparent"
    )
    search_frame.pack(fill="x", padx=15, pady=(15, 8))

    search_entry = ctk.CTkEntry(
        search_frame,
        placeholder_text="Search household number, sitio, street...",
        width=320,
        height=38
    )
    search_entry.pack(side="left", padx=(0, 8))

    # TABLE
    columns = (
        "ID", "Household Number", "Sitio/Purok",
        "Street", "Barangay", "Municipality", "Province"
    )

    table = ttk.Treeview(
        table_card,
        columns=columns,
        show="headings",
        height=10
    )

    for col in columns:
        table.heading(col, text=col)
        table.column(col, width=130, anchor="center")

    table.column("ID", width=55)

    # TABLE STYLE
    style = ttk.Style()
    style.theme_use("default")

    style.configure(
        "Treeview",
        rowheight=30,
        background="white",
        fieldbackground="white",
        foreground=TEXT,
        font=("Arial", 10)
    )

    style.configure(
        "Treeview.Heading",
        background=BURGUNDY,
        foreground="white",
        font=("Arial", 10, "bold")
    )

    style.map(
        "Treeview",
        background=[("selected", "#D9A6B4")],
        foreground=[("selected", TEXT)]
    )

    # TABLE DISPLAY
    table.pack(
        fill="both",
        expand=True,
        padx=12,
        pady=(5, 12)
    )

    # ACTIVITY LOG
    def log_activity(activity):
        conn = connect_database()

        try:
            conn.execute(
                "INSERT INTO activity_logs (user_id, activity) VALUES (?, ?)",
                (user_id, activity)
            )
            conn.commit()
        finally:
            conn.close()

    # LOAD HOUSEHOLDS
    def load_households(keyword=""):

        for item in table.get_children():
            table.delete(item)

        conn = connect_database()
        cursor = conn.cursor()

        search = f"%{keyword}%"

        cursor.execute("""
            SELECT household_id, household_number,
                   sitio_purok, street, barangay,
                   municipality, province
            FROM households
            WHERE COALESCE(household_number, '') LIKE ?
               OR COALESCE(sitio_purok, '') LIKE ?
               OR COALESCE(street, '') LIKE ?
               OR COALESCE(barangay, '') LIKE ?
               OR COALESCE(municipality, '') LIKE ?
               OR COALESCE(province, '') LIKE ?
            ORDER BY household_id DESC
        """, (search, search, search, search, search, search))

        for record in cursor.fetchall():
            table.insert("", "end", values=record)

        conn.close()

    # SEARCH FUNCTIONS
    def search_households():
        load_households(search_entry.get().strip())

    def show_all_households():
        search_entry.delete(0, "end")
        load_households()

    ctk.CTkButton(
        search_frame,
        text="Search",
        fg_color=BURGUNDY,
        hover_color="#4D1727",
        width=100,
        height=38,
        command=search_households
    ).pack(side="left")

    ctk.CTkButton(
        search_frame,
        text="Show All",
        fg_color="#777777",
        hover_color="#555555",
        width=100,
        height=38,
        command=show_all_households
    ).pack(side="left", padx=8)

    search_entry.bind(
        "<Return>",
        lambda event: search_households()
    )

    # CLEAR FORM
    def clear_form():
        nonlocal selected_household_id
        selected_household_id = None

        for entry in (
            household_number, sitio_purok, street,
            barangay, municipality, province
        ):
            entry.delete(0, "end")

        barangay.insert(0, "Balbagon")

        add_button.configure(state="normal")
        update_button.configure(state="disabled")
        delete_button.configure(state="disabled")

        for item in table.selection():
            table.selection_remove(item)

    # ADD HOUSEHOLD
    def add_household():

        number = household_number.get().strip() or None
        purok = sitio_purok.get().strip()
        street_value = street.get().strip()

        if not purok and not street_value:
            messagebox.showwarning(
                "Missing Information",
                "Enter at least a Sitio/Purok or Street.",
                parent=page
            )
            return

        conn = connect_database()

        try:
            conn.execute("""
                INSERT INTO households (
                    household_number, sitio_purok, street,
                    barangay, municipality, province
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                number,
                purok,
                street_value,
                barangay.get().strip() or "Balbagon",
                municipality.get().strip(),
                province.get().strip()
            ))

            conn.commit()
            conn.close()

            log_activity("Added a household record.")

            messagebox.showinfo(
                "Success",
                "Household added successfully!",
                parent=page
            )

            clear_form()
            load_households()

        except sqlite3.IntegrityError:
            conn.close()
            messagebox.showerror(
                "Duplicate",
                "That household number already exists.",
                parent=page
            )

        except sqlite3.Error as error:
            conn.close()
            messagebox.showerror(
                "Database Error", str(error), parent=page
            )

    # SELECT HOUSEHOLD
    def select_household(event=None):
        nonlocal selected_household_id

        selected = table.selection()

        if not selected:
            return

        values = table.item(selected[0], "values")
        selected_household_id = int(values[0])

        entries = (
            household_number, sitio_purok, street,
            barangay, municipality, province
        )

        for entry, value in zip(entries, values[1:]):
            entry.delete(0, "end")
            entry.insert(0, value if value else "")

        add_button.configure(state="disabled")
        update_button.configure(state="normal")
        delete_button.configure(state="normal")

    table.bind("<<TreeviewSelect>>", select_household)

    # UPDATE HOUSEHOLD
    def update_household():

        if selected_household_id is None:
            return

        if not sitio_purok.get().strip() and not street.get().strip():
            messagebox.showwarning(
                "Missing Information",
                "Enter at least a Sitio/Purok or Street.",
                parent=page
            )
            return

        conn = connect_database()

        try:
            conn.execute("""
                UPDATE households
                SET household_number = ?,
                    sitio_purok = ?,
                    street = ?,
                    barangay = ?,
                    municipality = ?,
                    province = ?
                WHERE household_id = ?
            """, (
                household_number.get().strip() or None,
                sitio_purok.get().strip(),
                street.get().strip(),
                barangay.get().strip() or "Balbagon",
                municipality.get().strip(),
                province.get().strip(),
                selected_household_id
            ))

            conn.commit()
            conn.close()

            log_activity("Updated a household record.")

            messagebox.showinfo(
                "Success",
                "Household updated successfully!",
                parent=page
            )

            clear_form()
            load_households()

        except sqlite3.IntegrityError:
            conn.close()
            messagebox.showerror(
                "Duplicate",
                "That household number already exists.",
                parent=page
            )

        except sqlite3.Error as error:
            conn.close()
            messagebox.showerror(
                "Database Error", str(error), parent=page
            )

    # DELETE HOUSEHOLD
    def delete_household():

        if selected_household_id is None:
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            "Are you sure you want to delete this household?",
            parent=page
        )

        if not confirm:
            return

        conn = connect_database()

        try:
            conn.execute(
                "DELETE FROM households WHERE household_id = ?",
                (selected_household_id,)
            )

            conn.commit()
            conn.close()

            log_activity("Deleted a household record.")

            messagebox.showinfo(
                "Success",
                "Household deleted successfully!",
                parent=page
            )

            clear_form()
            load_households()

        except sqlite3.IntegrityError:
            conn.close()
            messagebox.showerror(
                "Cannot Delete",
                "This household has residents connected to it.",
                parent=page
            )

        except sqlite3.Error as error:
            conn.close()
            messagebox.showerror(
                "Database Error", str(error), parent=page
            )

    # FORM BUTTONS
    buttons = ctk.CTkFrame(form, fg_color="transparent")
    buttons.grid(
        row=3,
        column=0,
        columnspan=3,
        sticky="w",
        padx=10,
        pady=10
    )

    add_button = ctk.CTkButton(
        buttons,
        text="Add Household",
        fg_color=BURGUNDY,
        hover_color="#4D1727",
        command=add_household,
        width=135
    )
    add_button.pack(side="left", padx=5)

    update_button = ctk.CTkButton(
        buttons,
        text="Update",
        fg_color=PLUM,
        hover_color="#54263B",
        command=update_household,
        width=100,
        state="disabled"
    )
    update_button.pack(side="left", padx=5)

    delete_button = ctk.CTkButton(
        buttons,
        text="Delete",
        fg_color="#B04455",
        hover_color="#8F3040",
        command=delete_household,
        width=100,
        state="disabled"
    )
    delete_button.pack(side="left", padx=5)

    ctk.CTkButton(
        buttons,
        text="Clear",
        fg_color="#777777",
        hover_color="#555555",
        command=clear_form,
        width=90
    ).pack(side="left", padx=5)

    # INITIAL LOAD
    load_households()

    return page
