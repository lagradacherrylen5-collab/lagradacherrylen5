
import customtkinter as ctk
import tkinter as tk
from datetime import date
from database import connect_database


def open_admin_dashboard(root, user_id, first_name, username, user_type):

    for widget in root.winfo_children():
        widget.destroy()

    root.title("Balbagon Resident Information System")
    root.state("zoomed")
    root.minsize(1100, 700)

    # COLORS
    BURGUNDY = "#641E32"
    PLUM = "#71334F"
    PINK = "#D98296"
    LIGHT_PINK = "#F3DCE2"
    CREAM = "#F8F3F0"
    WHITE = "#FFFFFF"
    TEXT = "#351722"
    MUTED = "#947D83"
    BORDER = "#E9DDE0"

    current_year = date.today().year

    # DATABASE DATA
    total_residents = 0
    total_households = 0
    senior_citizens = 0
    pending_accounts = 0

    monthly_data = [0] * 12
    gender_data = []
    age_data = []
    activities = []
    alerts = []

    conn = None

    try:
        conn = connect_database()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM residents")
        total_residents = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM households")
        total_households = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*) FROM residents
            WHERE age >= 60
        """)
        senior_citizens = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*) FROM users
            WHERE status = 'Pending'
        """)
        pending_accounts = cursor.fetchone()[0]

        cursor.execute("""
            SELECT CAST(strftime('%m', date_registered) AS INTEGER),
                   COUNT(*)
            FROM residents
            WHERE strftime('%Y', date_registered) = ?
            GROUP BY strftime('%m', date_registered)
        """, (str(current_year),))

        for month, count in cursor.fetchall():
            if month and 1 <= month <= 12:
                monthly_data[month - 1] = count

        cursor.execute("""
            SELECT sex, COUNT(*)
            FROM residents
            WHERE sex IS NOT NULL AND TRIM(sex) != ''
            GROUP BY sex
        """)
        gender_data = cursor.fetchall()

        cursor.execute("""
            SELECT
                CASE
                    WHEN age < 13 THEN 'Children'
                    WHEN age BETWEEN 13 AND 19 THEN 'Teenagers'
                    WHEN age BETWEEN 20 AND 59 THEN 'Adults'
                    WHEN age >= 60 THEN 'Seniors'
                    ELSE 'Unknown'
                END AS age_group,
                COUNT(*)
            FROM residents
            WHERE age IS NOT NULL
            GROUP BY age_group
        """)

        age_results = dict(cursor.fetchall())

        age_data = [
            ("Children", age_results.get("Children", 0)),
            ("Teenagers", age_results.get("Teenagers", 0)),
            ("Adults", age_results.get("Adults", 0)),
            ("Seniors", age_results.get("Seniors", 0))
        ]

        cursor.execute("""
            SELECT activity, activity_date
            FROM activity_logs
            ORDER BY log_id DESC
            LIMIT 5
        """)
        activities = cursor.fetchall()

        cursor.execute("""
            SELECT first_name, last_name, created_at
            FROM users
            WHERE status = 'Pending'
            ORDER BY user_id DESC
            LIMIT 5
        """)
        alerts = cursor.fetchall()

    except Exception as e:
        print("Dashboard database error:", e)

    finally:
        if conn:
            conn.close()

    # MAIN WINDOW
    main = ctk.CTkFrame(
        root,
        fg_color=CREAM,
        corner_radius=0
    )
    main.pack(fill="both", expand=True)

    main.grid_columnconfigure(1, weight=1)
    main.grid_rowconfigure(0, weight=1)

    # SIDEBAR
    sidebar = ctk.CTkFrame(
        main,
        width=220,
        fg_color=WHITE,
        corner_radius=0
    )
    sidebar.grid(row=0, column=0, sticky="ns")
    sidebar.grid_propagate(False)

    logo_frame = ctk.CTkFrame(
        sidebar,
        fg_color="transparent"
    )
    logo_frame.pack(fill="x", padx=20, pady=(25, 30))

    ctk.CTkLabel(
        logo_frame,
        text="B",
        width=38,
        height=38,
        corner_radius=10,
        fg_color=BURGUNDY,
        text_color=WHITE,
        font=("Arial", 21, "bold")
    ).pack(side="left", padx=(0, 10))

    ctk.CTkLabel(
        logo_frame,
        text="Balbagon",
        font=("Arial", 19, "bold"),
        text_color=BURGUNDY
    ).pack(side="left")

    ctk.CTkLabel(
        sidebar,
        text="WORKSPACE",
        font=("Arial", 10, "bold"),
        text_color=MUTED
    ).pack(anchor="w", padx=23, pady=(0, 10))

    # ROLE-BASED NAVIGATION
    if user_type == "Admin":
        navigation = [
            ("Dashboard", "▦"),
            ("Households", "⌂"),
            ("Residents", "♙"),
            ("Reports", "▤"),
            ("User Management", "♙")
        ]
    else:
        navigation = [
            ("Dashboard", "▦"),
            ("Households", "⌂"),
            ("Residents", "♙"),
            ("Reports", "▤")
        ]

    nav_buttons = {}

    def select_menu(selected):
        for menu_name, button in nav_buttons.items():
            if menu_name == selected:
                button.configure(
                    fg_color=BURGUNDY,
                    text_color=WHITE
                )
            else:
                button.configure(
                    fg_color="transparent",
                    text_color=TEXT
                )

    # CONTENT AREA
    content = ctk.CTkFrame(
        main,
        fg_color=CREAM,
        corner_radius=0
    )
    content.grid(row=0, column=1, sticky="nsew")

    current_page = None
    dashboard = None

    def handle_navigation(page_name):
        nonlocal current_page

        # SECURITY CHECK
        if page_name == "User Management" and user_type != "Admin":
            return

        select_menu(page_name)

        if current_page is not None:
            current_page.destroy()
            current_page = None

        if page_name == "Dashboard":
            if dashboard is not None:
                dashboard.pack(
                    fill="both",
                    expand=True,
                    padx=25,
                    pady=20
                )

        else:
            if dashboard is not None:
                dashboard.pack_forget()

            if page_name == "Households":
                from household import open_households_page
                current_page = open_households_page(content, user_id)

            elif page_name == "Residents":
                from resident import open_residents_page
                current_page = open_residents_page(content, user_id)

            elif page_name == "Reports":
                from reports import open_reports_page
                current_page = open_reports_page(content, user_id)

            elif page_name == "User Management":
                from user_management import open_user_management_page
                current_page = open_user_management_page(content, user_id)

    # NAVIGATION BUTTONS
    for menu_name, symbol in navigation:

        button = ctk.CTkButton(
            sidebar,
            text=f"  {symbol}    {menu_name}",
            height=42,
            anchor="w",
            fg_color=BURGUNDY if menu_name == "Dashboard" else "transparent",
            hover_color=LIGHT_PINK,
            text_color=WHITE if menu_name == "Dashboard" else TEXT,
            font=("Arial", 13),
            corner_radius=8,
            command=lambda selected_name=menu_name: handle_navigation(selected_name)
        )

        button.pack(fill="x", padx=13, pady=4)
        nav_buttons[menu_name] = button

    # SIDEBAR FOOTER
    def logout():
        from login import show_login
        show_login(root)

    footer = ctk.CTkFrame(
        sidebar,
        fg_color="transparent"
    )
    footer.pack(side="bottom", fill="x", padx=15, pady=20)

    ctk.CTkLabel(
        footer,
        text=f"Logged in as\n{username}",
        font=("Arial", 11),
        text_color=MUTED
    ).pack(pady=(0, 12))

    ctk.CTkButton(
        footer,
        text="↪  Logout",
        height=40,
        fg_color=LIGHT_PINK,
        hover_color="#E8C5CE",
        text_color=BURGUNDY,
        font=("Arial", 13, "bold"),
        corner_radius=8,
        command=logout
    ).pack(fill="x")

    # SCROLLABLE DASHBOARD
    dashboard = ctk.CTkScrollableFrame(
        content,
        fg_color=CREAM,
        corner_radius=0
    )
    dashboard.pack(
        fill="both",
        expand=True,
        padx=25,
        pady=20
    )

    # HEADER
    header = ctk.CTkFrame(
        dashboard,
        fg_color="transparent"
    )
    header.pack(fill="x", pady=(0, 20))

    ctk.CTkLabel(
        header,
        text="Dashboard",
        font=("Arial", 27, "bold"),
        text_color=BURGUNDY
    ).pack(side="left")

    ctk.CTkLabel(
        header,
        text=f"Welcome back, {first_name}!",
        font=("Arial", 13),
        text_color=MUTED
    ).pack(side="right", padx=5)

    # STATISTIC CARDS
    cards_frame = ctk.CTkFrame(
        dashboard,
        fg_color="transparent"
    )
    cards_frame.pack(fill="x", pady=(0, 15))

    cards_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

    card_data = [
        ("Total Residents", total_residents, "♙"),
        ("Total Households", total_households, "⌂"),
        ("Senior Citizens", senior_citizens, "♡"),
        ("Pending Accounts", pending_accounts, "◷")
    ]

    for i, (title, value, symbol) in enumerate(card_data):

        card = ctk.CTkFrame(
            cards_frame,
            fg_color=WHITE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
            height=115
        )

        card.grid(row=0, column=i, sticky="nsew", padx=5)
        card.grid_propagate(False)

        ctk.CTkLabel(
            card,
            text=symbol,
            width=34,
            height=34,
            corner_radius=9,
            fg_color=LIGHT_PINK,
            text_color=BURGUNDY,
            font=("Arial", 19, "bold")
        ).pack(anchor="w", padx=15, pady=(13, 5))

        ctk.CTkLabel(
            card,
            text=title,
            font=("Arial", 11),
            text_color=MUTED
        ).pack(anchor="w", padx=15)

        ctk.CTkLabel(
            card,
            text=str(value),
            font=("Arial", 25, "bold"),
            text_color=BURGUNDY
        ).pack(anchor="w", padx=15)

    # CHART SECTION
    chart_row = ctk.CTkFrame(
        dashboard,
        fg_color="transparent"
    )
    chart_row.pack(fill="x", pady=5)

    chart_row.grid_columnconfigure(0, weight=2)
    chart_row.grid_columnconfigure(1, weight=1)

    def make_chart_card(parent, title):
        frame = ctk.CTkFrame(
            parent,
            fg_color=WHITE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER
        )

        ctk.CTkLabel(
            frame,
            text=title,
            font=("Arial", 15, "bold"),
            text_color=TEXT
        ).pack(anchor="w", padx=17, pady=(14, 5))

        return frame

    # MONTHLY REGISTRATION CHART
    monthly_card = make_chart_card(
        chart_row,
        "Monthly Resident Registrations"
    )

    monthly_card.grid(
        row=0,
        column=0,
        sticky="nsew",
        padx=5,
        pady=5
    )

    monthly_canvas = tk.Canvas(
        monthly_card,
        height=235,
        bg=WHITE,
        highlightthickness=0
    )
    monthly_canvas.pack(
        fill="both",
        expand=True,
        padx=10,
        pady=5
    )

    def draw_monthly_chart(event=None):
        canvas = monthly_canvas
        canvas.delete("all")

        width = canvas.winfo_width()
        height = canvas.winfo_height()

        if width < 100:
            return

        left = 42
        right = width - 15
        top = 20
        bottom = height - 35

        max_value = max(monthly_data + [1])
        max_value = max(5, ((max_value + 4) // 5) * 5)

        for i in range(6):
            y = bottom - (bottom - top) * i / 5
            value = max_value * i / 5

            canvas.create_line(
                left, y, right, y,
                fill="#EEE5E8"
            )

            canvas.create_text(
                left - 10, y,
                text=str(int(value)),
                fill=MUTED,
                anchor="e",
                font=("Arial", 8)
            )

        months = [
            "Jan", "Feb", "Mar", "Apr",
            "May", "Jun", "Jul", "Aug",
            "Sep", "Oct", "Nov", "Dec"
        ]

        points = []

        for i, value in enumerate(monthly_data):
            x = left + (right - left) * i / 11
            y = bottom - (bottom - top) * value / max_value

            points.append((x, y))

            canvas.create_text(
                x, bottom + 17,
                text=months[i],
                fill=MUTED,
                font=("Arial", 8)
            )

        for i in range(len(points) - 1):
            canvas.create_line(
                *points[i],
                *points[i + 1],
                fill=BURGUNDY,
                width=3
            )

        for x, y in points:
            canvas.create_oval(
                x - 4, y - 4,
                x + 4, y + 4,
                fill=PINK,
                outline=BURGUNDY,
                width=1
            )

    monthly_canvas.bind("<Configure>", draw_monthly_chart)

    # GENDER PIE CHART
    gender_card = make_chart_card(
        chart_row,
        "Gender Distribution"
    )

    gender_card.grid(
        row=0,
        column=1,
        sticky="nsew",
        padx=5,
        pady=5
    )

    pie_canvas = tk.Canvas(
        gender_card,
        height=235,
        bg=WHITE,
        highlightthickness=0
    )
    pie_canvas.pack(
        fill="both",
        expand=True,
        padx=5,
        pady=5
    )

    def draw_pie_chart(event=None):
        pie_canvas.delete("all")

        width = pie_canvas.winfo_width()

        if width < 100:
            return

        total = sum(value for label, value in gender_data)

        pie_colors = [BURGUNDY, PINK, "#D9A6B4", "#A66B83"]

        center_x = width / 2
        center_y = 95
        radius = min(68, width / 3)

        if total == 0:
            pie_canvas.create_oval(
                center_x-radius,
                center_y-radius,
                center_x+radius,
                center_y+radius,
                fill="#E9DDE0",
                outline=""
            )

            pie_canvas.create_text(
                center_x,
                center_y,
                text="No data",
                fill=MUTED
            )

        else:
            start = 0

            for i, (label, value) in enumerate(gender_data):
                extent = (value / total) * 360

                pie_canvas.create_arc(
                    center_x-radius,
                    center_y-radius,
                    center_x+radius,
                    center_y+radius,
                    start=start,
                    extent=extent,
                    fill=pie_colors[i % len(pie_colors)],
                    outline=WHITE,
                    width=2,
                    style=tk.PIESLICE
                )

                start += extent

        legend_y = 185

        for i, (label, value) in enumerate(gender_data):
            color = pie_colors[i % len(pie_colors)]

            pie_canvas.create_oval(
                15, legend_y,
                24, legend_y + 9,
                fill=color,
                outline=""
            )

            pie_canvas.create_text(
                30, legend_y + 5,
                text=f"{label}: {value}",
                anchor="w",
                fill=TEXT,
                font=("Arial", 9)
            )

            legend_y += 17

    pie_canvas.bind("<Configure>", draw_pie_chart)

    # AGE GROUP BAR CHART
    age_card = make_chart_card(
        dashboard,
        "Residents by Age Group"
    )

    age_card.pack(fill="x", padx=5, pady=8)

    age_canvas = tk.Canvas(
        age_card,
        height=190,
        bg=WHITE,
        highlightthickness=0
    )
    age_canvas.pack(
        fill="x",
        expand=True,
        padx=15,
        pady=10
    )

    def draw_age_chart(event=None):
        age_canvas.delete("all")

        width = age_canvas.winfo_width()

        if width < 100:
            return

        height = age_canvas.winfo_height()

        left = 55
        right = width - 20
        top = 15
        bottom = height - 30

        maximum = max(
            [value for label, value in age_data] + [1]
        )

        maximum = max(5, ((maximum + 4) // 5) * 5)

        for i in range(5):
            y = bottom - (bottom - top) * i / 4

            age_canvas.create_line(
                left, y, right, y,
                fill="#EEE5E8"
            )

            age_canvas.create_text(
                left - 10, y,
                text=str(int(maximum * i / 4)),
                fill=MUTED,
                anchor="e",
                font=("Arial", 9)
            )

        bar_width = min(75, (right - left) / 7)
        spacing = (right - left) / max(len(age_data), 1)

        for i, (label, value) in enumerate(age_data):
            center = left + spacing * (i + 0.5)
            bar_height = (bottom - top) * value / maximum

            x1 = center - bar_width / 2
            x2 = center + bar_width / 2
            y1 = bottom - bar_height

            age_canvas.create_rectangle(
                x1, y1, x2, bottom,
                fill=BURGUNDY if i % 2 == 0 else PINK,
                outline=""
            )

            age_canvas.create_text(
                center, y1 - 12,
                text=str(value),
                fill=TEXT,
                font=("Arial", 9, "bold")
            )

            age_canvas.create_text(
                center, bottom + 15,
                text=label,
                fill=MUTED,
                font=("Arial", 9)
            )

    age_canvas.bind("<Configure>", draw_age_chart)

    # BOTTOM SECTION
    bottom_row = ctk.CTkFrame(
        dashboard,
        fg_color="transparent"
    )
    bottom_row.pack(fill="x", pady=(5, 15))

    bottom_row.grid_columnconfigure(0, weight=1)
    bottom_row.grid_columnconfigure(1, weight=1)

    # RECENT ACTIVITIES
    activity_card = make_chart_card(
        bottom_row,
        "Recent Activities"
    )

    activity_card.grid(
        row=0,
        column=0,
        sticky="nsew",
        padx=5,
        pady=5
    )

    if activities:
        for activity, activity_date in activities:
            ctk.CTkLabel(
                activity_card,
                text=f"•  {activity}",
                font=("Arial", 11),
                text_color=TEXT,
                anchor="w",
                wraplength=350
            ).pack(fill="x", padx=17, pady=5)

            ctk.CTkLabel(
                activity_card,
                text=str(activity_date),
                font=("Arial", 9),
                text_color=MUTED
            ).pack(anchor="e", padx=17)

    else:
        ctk.CTkLabel(
            activity_card,
            text="No recent activities yet.",
            font=("Arial", 12),
            text_color=MUTED
        ).pack(anchor="w", padx=17, pady=20)

    # RECENT ALERTS
    alerts_card = make_chart_card(
        bottom_row,
        "Recent Alerts"
    )

    alerts_card.grid(
        row=0,
        column=1,
        sticky="nsew",
        padx=5,
        pady=5
    )

    if alerts:
        for alert_first, alert_last, created_at in alerts:
            ctk.CTkLabel(
                alerts_card,
                text=f"Pending account: {alert_first} {alert_last}",
                font=("Arial", 11),
                text_color=BURGUNDY,
                anchor="w",
                wraplength=350
            ).pack(fill="x", padx=17, pady=(7, 2))

            ctk.CTkLabel(
                alerts_card,
                text=str(created_at),
                font=("Arial", 9),
                text_color=MUTED
            ).pack(anchor="w", padx=17)

    else:
        ctk.CTkLabel(
            alerts_card,
            text="No pending account alerts.",
            font=("Arial", 12),
            text_color=MUTED
        ).pack(anchor="w", padx=17, pady=20)

    # INITIAL MENU
    select_menu("Dashboard")
