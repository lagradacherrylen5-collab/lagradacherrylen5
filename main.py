
import customtkinter as ctk
from login import show_login
from database import create_tables


def main():
    create_tables()

    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    root = ctk.CTk()
    show_login(root)

    root.mainloop()


if __name__ == "__main__":
    main()
