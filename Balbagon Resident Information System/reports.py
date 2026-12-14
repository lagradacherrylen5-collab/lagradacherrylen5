
import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
from database import connect_database
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from datetime import date


def open_reports_page(parent, user_id):

    BURGUNDY = "#641E32"
    PLUM = "#71334F"
    CREAM = "#F8F3F0"
    WHITE = "#FFFFFF"
    TEXT = "#351722"
    MUTED = "#947D83"
    BORDER = "#E9DDE0"

    page = ctk.CTkFrame(parent, fg_color=CREAM, corner_radius=0)
    page.pack(fill="both", expand=True)

    selected_report = ctk.StringVar(value="Resident Report")
    search_var = ctk.StringVar()

    report_rows = []
    report_headers = []
    filtered_rows = []

    # HEADER
    ctk.CTkLabel(
        page,
        text="Reports",
        font=("Arial", 28, "bold"),
        text_color=BURGUNDY
    ).pack(anchor="w", padx=25, pady=(20, 3))

    ctk.CTkLabel(
        page,
        text="Generate, preview, search, and export community reports.",
        font=("Arial", 12),
        text_color=MUTED
    ).pack(anchor="w", padx=25, pady=(0, 12))

    # SUMMARY CARDS
    summary_frame = ctk.CTkFrame(
        page,
        fg_color="transparent"
    )
    summary_frame.pack(fill="x", padx=20, pady=5)

    for i in range(5):
        summary_frame.grid_columnconfigure(i, weight=1)

    summary_cards = {}

    summary_data = [
        ("Total Residents", "residents", BURGUNDY),
        ("Total Households", "households", PLUM),
        ("Senior Citizens", "seniors", BURGUNDY),
        ("Male Residents", "male", PLUM),
        ("Female Residents", "female", BURGUNDY)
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
        card.grid(row=0, column=i, sticky="nsew", padx=4)
        card.grid_propagate(False)

        ctk.CTkLabel(
            card,
            text=title,
            font=("Arial", 10),
            text_color=MUTED
        ).pack(anchor="w", padx=10, pady=(15, 5))

        value_label = ctk.CTkLabel(
            card,
            text="0",
            font=("Arial", 23, "bold"),
            text_color=color
        )
        value_label.pack(anchor="w", padx=10)

        summary_cards[key] = value_label

    def load_summary():

        conn = None

        try:
            conn = connect_database()
            cursor = conn.cursor()

            queries = {
                "residents": "SELECT COUNT(*) FROM residents",
                "households": "SELECT COUNT(*) FROM households",
                "seniors": """
                    SELECT COUNT(*) FROM residents WHERE age >= 60
                """,
                "male": """
                    SELECT COUNT(*) FROM residents
                    WHERE LOWER(TRIM(sex)) = 'male'
                """,
                "female": """
                    SELECT COUNT(*) FROM residents
                    WHERE LOWER(TRIM(sex)) = 'female'
                """
            }

            for key, query in queries.items():
                cursor.execute(query)
                summary_cards[key].configure(
                    text=str(cursor.fetchone()[0])
                )

        except Exception as e:
            print("Summary error:", e)

        finally:
            if conn:
                conn.close()

    # REPORT SELECTION
    selection_card = ctk.CTkFrame(
        page,
        fg_color=WHITE,
        corner_radius=12
    )
    selection_card.pack(fill="x", padx=25, pady=10)

    ctk.CTkLabel(
        selection_card,
        text="Select Report Type",
        font=("Arial", 14, "bold"),
        text_color=TEXT
    ).pack(anchor="w", padx=18, pady=(12, 5))

    report_options = [
        "Resident Report",
        "Household Report",
        "Senior Citizen Report",
        "Gender Report",
        "Age Group Report"
    ]

    controls = ctk.CTkFrame(
        selection_card,
        fg_color="transparent"
    )
    controls.pack(fill="x", padx=15, pady=(5, 12))

    report_menu = ctk.CTkOptionMenu(
        controls,
        values=report_options,
        variable=selected_report,
        fg_color=BURGUNDY,
        button_color=PLUM,
        button_hover_color="#451322",
        dropdown_fg_color=WHITE,
        dropdown_text_color=TEXT,
        text_color=WHITE,
        width=230,
        height=38
    )
    report_menu.pack(side="left", padx=5)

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
        pady=(5, 15)
    )

    ctk.CTkLabel(
        table_card,
        text="Report Preview",
        font=("Arial", 16, "bold"),
        text_color=BURGUNDY
    ).pack(anchor="w", padx=18, pady=(12, 8))

    # SEARCH BAR
    search_frame = ctk.CTkFrame(
        table_card,
        fg_color="transparent"
    )
    search_frame.pack(fill="x", padx=15, pady=(0, 10))

    search_entry = ctk.CTkEntry(
        search_frame,
        textvariable=search_var,
        placeholder_text="Search records...",
        height=36,
        width=300,
        border_color=BORDER,
        fg_color=CREAM,
        text_color=TEXT
    )
    search_entry.pack(side="left", padx=5)

    # TABLE
    table_frame = ctk.CTkFrame(
        table_card,
        fg_color=WHITE
    )
    table_frame.pack(fill="both", expand=True, padx=15, pady=5)

    style = ttk.Style()
    style.theme_use("clam")

    style.configure(
        "Reports.Treeview",
        background=WHITE,
        foreground=TEXT,
        rowheight=32,
        fieldbackground=WHITE,
        font=("Arial", 10)
    )

    style.configure(
        "Reports.Treeview.Heading",
        background=BURGUNDY,
        foreground=WHITE,
        font=("Arial", 10, "bold"),
        padding=8
    )

    style.map(
        "Reports.Treeview",
        background=[("selected", "#EBD4DB")],
        foreground=[("selected", TEXT)]
    )

    tree = ttk.Treeview(
        table_frame,
        show="headings",
        style="Reports.Treeview"
    )

    scrollbar_y = ttk.Scrollbar(
        table_frame,
        orient="vertical",
        command=tree.yview
    )

    scrollbar_x = ttk.Scrollbar(
        table_frame,
        orient="horizontal",
        command=tree.xview
    )

    tree.configure(
        yscrollcommand=scrollbar_y.set,
        xscrollcommand=scrollbar_x.set
    )

    tree.grid(row=0, column=0, sticky="nsew")
    scrollbar_y.grid(row=0, column=1, sticky="ns")
    scrollbar_x.grid(row=1, column=0, sticky="ew")

    table_frame.grid_rowconfigure(0, weight=1)
    table_frame.grid_columnconfigure(0, weight=1)

    count_label = ctk.CTkLabel(
        table_card,
        text="Total Records: 0",
        font=("Arial", 11, "bold"),
        text_color=MUTED
    )
    count_label.pack(anchor="e", padx=20, pady=(5, 10))

    # DISPLAY TABLE
    def display_rows(rows):

        tree.delete(*tree.get_children())

        for row in rows:
            tree.insert(
                "",
                "end",
                values=[
                    "" if value is None else value
                    for value in row
                ]
            )

        count_label.configure(
            text=f"Total Records: {len(rows)}"
        )

    # SEARCH FUNCTION
    def search_report():

        keyword = search_var.get().strip().lower()

        if not keyword:
            filtered_rows.clear()
            filtered_rows.extend(report_rows)
        else:
            filtered_rows.clear()

            for row in report_rows:
                if any(
                    keyword in str(value).lower()
                    for value in row if value is not None
                ):
                    filtered_rows.append(row)

        display_rows(filtered_rows)

    def show_all():

        search_var.set("")
        filtered_rows.clear()
        filtered_rows.extend(report_rows)
        display_rows(filtered_rows)

    # LOAD REPORT
    def load_report():

        nonlocal report_rows, report_headers

        report = selected_report.get()
        conn = None

        try:
            conn = connect_database()
            cursor = conn.cursor()

            if report == "Resident Report":

                cursor.execute("""
                    SELECT resident_id, first_name, middle_name,
                           last_name, sex, age, civil_status,
                           contact_number, date_registered
                    FROM residents
                    ORDER BY last_name, first_name
                """)

                report_headers = [
                    "ID", "First Name", "Middle Name",
                    "Last Name", "Sex", "Age",
                    "Civil Status", "Contact", "Date Registered"
                ]

            elif report == "Household Report":

                cursor.execute("""
                    SELECT household_id, household_number,
                           sitio_purok, street, barangay,
                           municipality, province
                    FROM households
                    ORDER BY household_id DESC
                """)

                report_headers = [
                    "ID", "Household No.", "Sitio/Purok",
                    "Street", "Barangay", "Municipality", "Province"
                ]

            elif report == "Senior Citizen Report":

                cursor.execute("""
                    SELECT resident_id, first_name, middle_name,
                           last_name, sex, age, contact_number
                    FROM residents
                    WHERE age >= 60
                    ORDER BY last_name, first_name
                """)

                report_headers = [
                    "ID", "First Name", "Middle Name",
                    "Last Name", "Sex", "Age", "Contact"
                ]

            elif report == "Gender Report":

                cursor.execute("""
                    SELECT sex, COUNT(*)
                    FROM residents
                    WHERE sex IS NOT NULL AND TRIM(sex) != ''
                    GROUP BY sex
                    ORDER BY sex
                """)

                report_headers = ["Gender", "Total Residents"]

            else:

                cursor.execute("""
                    SELECT
                        CASE
                            WHEN age < 13 THEN 'Children'
                            WHEN age BETWEEN 13 AND 19 THEN 'Teenagers'
                            WHEN age BETWEEN 20 AND 59 THEN 'Adults'
                            WHEN age >= 60 THEN 'Seniors'
                        END,
                        COUNT(*)
                    FROM residents
                    WHERE age IS NOT NULL
                    GROUP BY 1
                    ORDER BY 1
                """)

                report_headers = ["Age Group", "Total Residents"]

            report_rows = cursor.fetchall()

            tree["columns"] = report_headers

            for heading in report_headers:
                tree.heading(heading, text=heading)
                tree.column(
                    heading,
                    width=125,
                    minwidth=90,
                    anchor="center"
                )

            search_var.set("")
            filtered_rows.clear()
            filtered_rows.extend(report_rows)
            display_rows(filtered_rows)

        except Exception as e:
            messagebox.showerror(
                "Report Error",
                str(e),
                parent=page
            )

        finally:
            if conn:
                conn.close()

    # EXPORT PDF
    def export_pdf():

        if not filtered_rows:
            messagebox.showwarning(
                "No Data",
                "There are no records to export.",
                parent=page
            )
            return

        file_path = filedialog.asksaveasfilename(
            parent=page,
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")],
            initialfile=selected_report.get().replace(" ", "_") + ".pdf"
        )

        if not file_path:
            return

        try:
            document = SimpleDocTemplate(
                file_path,
                pagesize=landscape(A4),
                rightMargin=25,
                leftMargin=25,
                topMargin=30,
                bottomMargin=30
            )

            styles = getSampleStyleSheet()

            elements = [
                Paragraph(
                    "BALBAGON RESIDENT INFORMATION SYSTEM",
                    styles["Title"]
                ),
                Spacer(1, 8),
                Paragraph(
                    selected_report.get(),
                    styles["Heading2"]
                ),
                Paragraph(
                    f"Generated on: {date.today().strftime('%B %d, %Y')}",
                    styles["Normal"]
                ),
                Spacer(1, 15)
            ]

            data = [report_headers] + [
                ["" if value is None else str(value) for value in row]
                for row in filtered_rows
            ]

            pdf_table = Table(data, repeatRows=1)

            pdf_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(BURGUNDY)),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor(BORDER)),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                    colors.white,
                    colors.HexColor(CREAM)
                ]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 6)
            ]))

            elements.append(pdf_table)
            document.build(elements)

            messagebox.showinfo(
                "Success",
                "Report exported successfully!",
                parent=page
            )

        except Exception as e:
            messagebox.showerror(
                "Export Error",
                str(e),
                parent=page
            )

    # BUTTONS
    ctk.CTkButton(
        search_frame,
        text="Search",
        fg_color=BURGUNDY,
        hover_color=PLUM,
        height=36,
        width=90,
        command=search_report
    ).pack(side="left", padx=5)

    ctk.CTkButton(
        search_frame,
        text="Show All",
        fg_color="#EBD4DB",
        hover_color="#DDBBC5",
        text_color=BURGUNDY,
        height=36,
        width=90,
        command=show_all
    ).pack(side="left", padx=5)

    search_entry.bind(
        "<Return>",
        lambda event: search_report()
    )

    search_var.trace_add(
        "write",
        lambda *args: search_report()
    )

    button_frame = ctk.CTkFrame(
        selection_card,
        fg_color="transparent"
    )
    button_frame.pack(fill="x", padx=15, pady=(5, 12))

    ctk.CTkButton(
        button_frame,
        text="Generate Report",
        fg_color=BURGUNDY,
        hover_color=PLUM,
        height=38,
        command=lambda: [load_report(), load_summary()]
    ).pack(side="left", padx=5)

    ctk.CTkButton(
        button_frame,
        text="Export PDF",
        fg_color=PLUM,
        hover_color=BURGUNDY,
        height=38,
        command=export_pdf
    ).pack(side="left", padx=5)

    # INITIAL LOAD
    load_summary()
    load_report()

    return page
