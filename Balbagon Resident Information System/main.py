
import customtkinter as ctk
from login import show_login


def main():
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    root = ctk.CTk()
    show_login(root)

    root.mainloop()


if __name__ == "__main__":
    main()
