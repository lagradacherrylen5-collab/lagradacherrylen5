
import customtkinter as ctk
from tkinter import ttk, messagebox
from tkcalendar import Calendar
from datetime import date
from database import connect_database


def open_residents_page(parent, user_id):

    page = ctk.CTkFrame(parent, fg_color="#F8F3F0", corner_radius=0)
    page.pack(fill="both", expand=True)

    BURGUNDY = "#641E32"
    PLUM = "#71334F"
    WHITE = "#FFFFFF"
    TEXT = "#351722"
    MUTED = "#947D83"

    selected_resident_id = None
    household_options = {}

    # HEADER
    header = ctk.CTkFrame(page, fg_color="transparent")
    header.pack(fill="x", padx=25, pady=(15, 5))

    ctk.CTkLabel(
        header,
        text="Residents Management",
        font=("Arial", 27, "bold"),
        text_color=BURGUNDY
    ).pack(anchor="w")

    ctk.CTkLabel(
        header,
        text="Manage and maintain barangay resident records.",
        font=("Arial", 13),
        text_color=MUTED
    ).pack(anchor="w", pady=(3, 0))

    # FORM
    form = ctk.CTkFrame(page, fg_color=WHITE, corner_radius=14)
    form.pack(fill="x", padx=25, pady=8)

    ctk.CTkLabel(
        form,
        text="Resident Information",
        font=("Arial", 17, "bold"),
        text_color=BURGUNDY
    ).grid(row=0, column=0, columnspan=4, sticky="w",
           padx=18, pady=10)

    def make_entry(placeholder, row, column):
        entry = ctk.CTkEntry(
            form,
            placeholder_text=placeholder,
            width=190,
            height=35
        )
        entry.grid(row=row, column=column, padx=8, pady=6)
        return entry

    first_name = make_entry("First Name *", 1, 0)
    middle_name = make_entry("Middle Name", 1, 1)
    last_name = make_entry("Last Name *", 1, 2)
    suffix = make_entry("Suffix", 1, 3)

    sex = ctk.CTkComboBox(
        form,
        values=["Male", "Female"],
        width=190,
        height=35
    )
    sex.grid(row=2, column=0, padx=8, pady=6)
    sex.set("Select Sex")

    # DATE OF BIRTH
    birth_frame = ctk.CTkFrame(form, fg_color="transparent")
    birth_frame.grid(row=2, column=1, padx=8, pady=6)

    birth_date = ctk.CTkEntry(
        birth_frame,
        placeholder_text="Date of Birth",
        width=145,
        height=35,
        state="readonly"
    )
    birth_date.pack(side="left", padx=(0, 5))

    def set_birth_date(value):
        birth_date.configure(state="normal")
        birth_date.delete(0, "end")

        if value:
            birth_date.insert(0, value)

        birth_date.configure(state="readonly")

    def open_birth_calendar():
        calendar_window = ctk.CTkToplevel(page)
        calendar_window.title("Select Date of Birth")
        calendar_window.geometry("330x340")
        calendar_window.resizable(False, False)
        calendar_window.transient(page)
        calendar_window.grab_set()

        cal = Calendar(
            calendar_window,
            selectmode="day",
            date_pattern="yyyy-mm-dd",
            maxdate=date.today(),
            font=("Arial", 11),
            background=BURGUNDY,
            foreground="white",
            headersbackground=PLUM,
            headersforeground="white",
            selectbackground="#D98296",
            selectforeground=TEXT
        )
        cal.pack(fill="both", expand=True, padx=12, pady=12)

        def choose_date():
            selected = cal.selection_get()
            set_birth_date(selected.isoformat())
            calendar_window.destroy()

        ctk.CTkButton(
            calendar_window,
            text="Select Date",
            fg_color=BURGUNDY,
            hover_color="#4D1727",
            command=choose_date
        ).pack(pady=(0, 12))

    ctk.CTkButton(
        birth_frame,
        text="📅",
        width=38,
        height=35,
        fg_color=BURGUNDY,
        hover_color="#4D1727",
        command=open_birth_calendar
    ).pack(side="left")

    civil_status = ctk.CTkComboBox(
        form,
        values=["Single", "Married", "Widowed", "Separated", "Divorced"],
        width=190,
        height=35
    )
    civil_status.grid(row=2, column=2, padx=8, pady=6)
    civil_status.set("Select Civil Status")

    nationality = make_entry("Nationality", 2, 3)

    religion = make_entry("Religion", 3, 0)
    occupation = make_entry("Occupation", 3, 1)
    contact_number = make_entry("Contact Number", 3, 2)
    email = make_entry("Email Address", 3, 3)

    household = ctk.CTkComboBox(
        form,
        values=["Loading households..."],
        width=190,
        height=35
    )
    household.grid(row=4, column=0, padx=8, pady=6)
    household.set("Select Household")

    resident_status = ctk.CTkComboBox(
        form,
        values=["Active", "Inactive", "Moved Out", "Deceased"],
        width=190,
        height=35
    )
    resident_status.grid(row=4, column=1, padx=8, pady=6)
    resident_status.set("Active")

    date_registered = make_entry("Date Registered (YYYY-MM-DD)", 4, 2)
    date_registered.insert(0, date.today().isoformat())

    # BUTTONS
    buttons = ctk.CTkFrame(form, fg_color="transparent")
    buttons.grid(row=5, column=0, columnspan=4,
                 sticky="w", padx=8, pady=10)

    # TABLE CARD
    table_card = ctk.CTkFrame(page, fg_color=WHITE, corner_radius=14)
    table_card.pack(fill="both", expand=True, padx=25, pady=8)

    # SEARCH BAR - ABOVE TABLE
    search_frame = ctk.CTkFrame(
        table_card,
        fg_color="transparent"
    )
    search_frame.pack(fill="x", padx=15, pady=(15, 5))

    search_entry = ctk.CTkEntry(
        search_frame,
        placeholder_text="Search resident name, household, contact...",
        width=320,
        height=38
    )
    search_entry.pack(side="left", padx=(0, 8))

    # TABLE
    columns = (
        "ID", "Household", "First Name", "Middle Name",
        "Last Name", "Sex", "Age", "Civil Status",
        "Contact", "Status"
    )

    table = ttk.Treeview(
        table_card,
        columns=columns,
        show="headings",
        height=10
    )

    for col in columns:
        table.heading(col, text=col)
        table.column(col, width=105, anchor="center")

    table.column("ID", width=45)
    table.pack(fill="both", expand=True, padx=12, pady=12)

    style = ttk.Style()
    style.theme_use("default")

    style.configure(
        "Treeview",
        rowheight=28,
        background="white",
        fieldbackground="white",
        foreground=TEXT,
        font=("Arial", 9)
    )

    style.configure(
        "Treeview.Heading",
        background=BURGUNDY,
        foreground="white",
        font=("Arial", 9, "bold")
    )

    style.map(
        "Treeview",
        background=[("selected", "#D9A6B4")],
        foreground=[("selected", TEXT)]
    )

    # LOAD HOUSEHOLDS
    def load_households():
        household_options.clear()

        conn = connect_database()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT household_id, household_number,
                   sitio_purok, street
            FROM households
            ORDER BY household_id
        """)

        records = cursor.fetchall()
        conn.close()

        options = []

        for hid, number, purok, street_value in records:
            label = f"{hid} - {number or purok or street_value or 'Household'}"
            household_options[label] = hid
            options.append(label)

        household.configure(
            values=options if options else ["No households available"]
        )

        household.set(
            "Select Household" if options else "No households available"
        )

    # AGE CALCULATION
    def calculate_age(value):
        born = date.fromisoformat(value)
        today = date.today()

        if born > today:
            raise ValueError("Date of Birth cannot be in the future.")

        age = today.year - born.year

        if (today.month, today.day) < (born.month, born.day):
            age -= 1

        return age

    # ACTIVITY LOG
    def log_activity(activity):
        conn = connect_database()

        try:
            conn.execute("""
                INSERT INTO activity_logs (user_id, activity)
                VALUES (?, ?)
            """, (user_id, activity))

            conn.commit()
        finally:
            conn.close()

    # LOAD RESIDENTS
    def load_residents(keyword=""):
        for item in table.get_children():
            table.delete(item)

        conn = connect_database()
        cursor = conn.cursor()

        search = f"%{keyword}%"

        cursor.execute("""
            SELECT
                r.resident_id,
                h.household_number,
                r.first_name,
                r.middle_name,
                r.last_name,
                r.sex,
                r.age,
                r.civil_status,
                r.contact_number,
                r.resident_status
            FROM residents r
            LEFT JOIN households h
                ON r.household_id = h.household_id
            WHERE COALESCE(r.first_name, '') LIKE ?
               OR COALESCE(r.middle_name, '') LIKE ?
               OR COALESCE(r.last_name, '') LIKE ?
               OR COALESCE(h.household_number, '') LIKE ?
               OR COALESCE(r.contact_number, '') LIKE ?
            ORDER BY r.resident_id DESC
        """, (search, search, search, search, search))

        for record in cursor.fetchall():
            table.insert("", "end", values=record)

        conn.close()

    # SEARCH BUTTON
    def search_residents():
        load_residents(search_entry.get().strip())

    def show_all_residents():
        search_entry.delete(0, "end")
        load_residents()

    ctk.CTkButton(
        search_frame,
        text="Search",
        fg_color=BURGUNDY,
        hover_color="#4D1727",
        width=100,
        height=38,
        command=search_residents
    ).pack(side="left")

    ctk.CTkButton(
        search_frame,
        text="Show All",
        fg_color="#777777",
        hover_color="#555555",
        width=100,
        height=38,
        command=show_all_residents
    ).pack(side="left", padx=8)

    search_entry.bind("<Return>", lambda event: search_residents())

    # CLEAR FORM
    def clear_form():
        nonlocal selected_resident_id
        selected_resident_id = None

        entries = [
            first_name, middle_name, last_name, suffix,
            nationality, religion, occupation,
            contact_number, email, date_registered
        ]

        for entry in entries:
            entry.delete(0, "end")

        set_birth_date("")
        sex.set("Select Sex")
        civil_status.set("Select Civil Status")
        household.set("Select Household")
        resident_status.set("Active")
        date_registered.insert(0, date.today().isoformat())

        add_button.configure(state="normal")
        update_button.configure(state="disabled")
        delete_button.configure(state="disabled")

        for item in table.selection():
            table.selection_remove(item)

    # GET FORM DATA
    def get_form_data():
        first = first_name.get().strip()
        last = last_name.get().strip()
        birth = birth_date.get().strip()

        if not first or not last:
            raise ValueError("First Name and Last Name are required.")

        selected_household = household.get()

        if selected_household not in household_options:
            raise ValueError("Please select a valid Household.")

        age = calculate_age(birth) if birth else None

        return (
            household_options[selected_household],
            first,
            middle_name.get().strip(),
            last,
            suffix.get().strip(),
            sex.get() if sex.get() != "Select Sex" else None,
            birth or None,
            age,
            civil_status.get() if civil_status.get() != "Select Civil Status" else None,
            nationality.get().strip(),
            religion.get().strip(),
            occupation.get().strip(),
            contact_number.get().strip(),
            email.get().strip(),
            resident_status.get(),
            date_registered.get().strip() or None
        )

    # ADD RESIDENT
    def add_resident():
        try:
            data = get_form_data()

            conn = connect_database()

            conn.execute("""
                INSERT INTO residents (
                    household_id, first_name, middle_name,
                    last_name, suffix, sex, date_of_birth,
                    age, civil_status, nationality, religion,
                    occupation, contact_number, email,
                    resident_status, date_registered, created_by
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, data + (user_id,))

            conn.commit()
            conn.close()

            log_activity(f"Added resident: {data[1]} {data[3]}")

            messagebox.showinfo(
                "Success",
                "Resident added successfully!",
                parent=page
            )

            clear_form()
            load_residents()

        except ValueError as error:
            messagebox.showwarning(
                "Check Information", str(error), parent=page
            )

        except Exception as error:
            messagebox.showerror("Error", str(error), parent=page)

    # SELECT RESIDENT
    def select_resident(event=None):
        nonlocal selected_resident_id

        selected = table.selection()

        if not selected:
            return

        values = table.item(selected[0], "values")
        selected_resident_id = int(values[0])

        conn = connect_database()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT household_id, first_name, middle_name,
                   last_name, suffix, sex, date_of_birth,
                   civil_status, nationality, religion,
                   occupation, contact_number, email,
                   resident_status, date_registered
            FROM residents
            WHERE resident_id = ?
        """, (selected_resident_id,))

        record = cursor.fetchone()
        conn.close()

        if not record:
            return

        (
            household_id, first, middle, last, suffix_value,
            sex_value, birth, civil, nation, religion_value,
            job, contact, email_value, status, registered
        ) = record

        entries = [
            (first_name, first),
            (middle_name, middle),
            (last_name, last),
            (suffix, suffix_value),
            (nationality, nation),
            (religion, religion_value),
            (occupation, job),
            (contact_number, contact),
            (email, email_value),
            (date_registered, registered)
        ]

        for entry, value in entries:
            entry.delete(0, "end")
            entry.insert(0, value or "")

        set_birth_date(birth or "")
        sex.set(sex_value or "Select Sex")
        civil_status.set(civil or "Select Civil Status")
        resident_status.set(status or "Active")

        for label, hid in household_options.items():
            if hid == household_id:
                household.set(label)
                break

        add_button.configure(state="disabled")
        update_button.configure(state="normal")
        delete_button.configure(state="normal")

    table.bind("<<TreeviewSelect>>", select_resident)

    # UPDATE RESIDENT
    def update_resident():
        if selected_resident_id is None:
            return

        try:
            data = get_form_data()

            conn = connect_database()

            conn.execute("""
                UPDATE residents SET
                    household_id = ?,
                    first_name = ?,
                    middle_name = ?,
                    last_name = ?,
                    suffix = ?,
                    sex = ?,
                    date_of_birth = ?,
                    age = ?,
                    civil_status = ?,
                    nationality = ?,
                    religion = ?,
                    occupation = ?,
                    contact_number = ?,
                    email = ?,
                    resident_status = ?,
                    date_registered = ?
                WHERE resident_id = ?
            """, data + (selected_resident_id,))

            conn.commit()
            conn.close()

            log_activity("Updated a resident record.")

            messagebox.showinfo(
                "Success",
                "Resident updated successfully!",
                parent=page
            )

            clear_form()
            load_residents()

        except ValueError as error:
            messagebox.showwarning(
                "Check Information", str(error), parent=page
            )

        except Exception as error:
            messagebox.showerror("Error", str(error), parent=page)

    # DELETE RESIDENT
    def delete_resident():
        if selected_resident_id is None:
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            "Are you sure you want to delete this resident?",
            parent=page
        )

        if not confirm:
            return

        conn = connect_database()

        try:
            conn.execute("""
                DELETE FROM residents
                WHERE resident_id = ?
            """, (selected_resident_id,))

            conn.commit()
            conn.close()

            log_activity("Deleted a resident record.")

            messagebox.showinfo(
                "Success",
                "Resident deleted successfully!",
                parent=page
            )

            clear_form()
            load_residents()

        except Exception as error:
            conn.close()
            messagebox.showerror("Error", str(error), parent=page)

    # FORM BUTTONS
    add_button = ctk.CTkButton(
        buttons,
        text="Add Resident",
        fg_color=BURGUNDY,
        hover_color="#4D1727",
        width=125,
        command=add_resident
    )
    add_button.pack(side="left", padx=5)

    update_button = ctk.CTkButton(
        buttons,
        text="Update",
        fg_color=PLUM,
        hover_color="#54263B",
        width=100,
        state="disabled",
        command=update_resident
    )
    update_button.pack(side="left", padx=5)

    delete_button = ctk.CTkButton(
        buttons,
        text="Delete",
        fg_color="#B04455",
        hover_color="#8F3040",
        width=100,
        state="disabled",
        command=delete_resident
    )
    delete_button.pack(side="left", padx=5)

    ctk.CTkButton(
        buttons,
        text="Clear",
        fg_color="#777777",
        hover_color="#555555",
        width=90,
        command=clear_form
    ).pack(side="left", padx=5)

    # INITIAL LOAD
    load_households()
    load_residents()

    return page
