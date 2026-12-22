import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
import csv
import tempfile
from datetime import date, datetime
from collections import defaultdict

FILE_NAME = "expenses.json"
CSV_FILE = "expenses_export.csv"

# ---------- COLOUR THEME ----------
BG = "#F4F6FB"
WHITE = "#FFFFFF"
NAVY = "#17233F"
NAVY_LIGHT = "#263653"
BLUE = "#4169E1"
BLUE_HOVER = "#3154C8"
GREEN = "#16A085"
RED = "#E05260"
TEXT = "#202B45"
MUTED = "#8792A8"
BORDER = "#E8ECF3"

CATEGORIES = ["Food", "Travel", "Shopping", "Bills", "Education", "Other"]


def load_expenses():
    """Load existing data without overwriting a file that cannot be read."""
    if not os.path.exists(FILE_NAME):
        return []

    try:
        with open(FILE_NAME, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, list):
            raise ValueError("The expense file does not contain a list.")

        clean_data = []
        for entry in data:
            if not isinstance(entry, dict):
                continue
            try:
                amount = float(entry.get("amount", 0))
                if amount <= 0:
                    continue
                clean_data.append({
                    "date": str(entry.get("date", "")),
                    "item": str(entry.get("item", "Unnamed expense")),
                    "amount": amount,
                    "category": str(entry.get("category", "Other"))
                })
            except (TypeError, ValueError):
                continue
        return clean_data

    except (json.JSONDecodeError, OSError, ValueError) as error:
        messagebox.showerror(
            "File Error",
            f"Could not safely read {FILE_NAME}.\n\n{error}\n\n"
            "Your existing file has not been changed. Close the app and "
            "check the file before trying again."
        )
        return None


def save_expenses(data):
    """Save safely using a temporary file, then replace the old file."""
    temp_name = None
    try:
        folder = os.path.dirname(os.path.abspath(FILE_NAME))
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", newline="", delete=False,
            dir=folder, suffix=".tmp"
        ) as temp_file:
            json.dump(data, temp_file, indent=4, ensure_ascii=False)
            temp_name = temp_file.name

        os.replace(temp_name, FILE_NAME)
        return True
    except OSError as error:
        if temp_name and os.path.exists(temp_name):
            try:
                os.remove(temp_name)
            except OSError:
                pass
        messagebox.showerror("Save Error", f"Could not save expenses:\n{error}")
        return False


def money(value):
    return f"₹{value:,.2f}"


def make_button(parent, text, command, color=BLUE, width=None):
    return tk.Button(
        parent, text=text, command=command,
        bg=color, fg=WHITE,
        activebackground=BLUE_HOVER if color == BLUE else color,
        activeforeground=WHITE,
        relief="flat", bd=0,
        font=("Segoe UI", 9, "bold"),
        cursor="hand2", padx=16, pady=10, width=width
    )


def make_card(parent, title, value, accent):
    card = tk.Frame(
        parent, bg=WHITE,
        highlightbackground=BORDER, highlightthickness=1
    )
    tk.Frame(card, bg=accent, height=4).pack(fill="x")
    body = tk.Frame(card, bg=WHITE, padx=16, pady=13)
    body.pack(fill="both", expand=True)
    tk.Label(
        body, text=title.upper(), bg=WHITE, fg=MUTED,
        font=("Segoe UI", 8, "bold")
    ).pack(anchor="w")
    value_label = tk.Label(
        body, text=value, bg=WHITE, fg=TEXT,
        font=("Segoe UI", 18, "bold")
    )
    value_label.pack(anchor="w", pady=(7, 0))
    return card, value_label


# ---------- MAIN WINDOW ----------
root = tk.Tk()
root.title("ExpenseFlow | Personal Finance Dashboard")
root.geometry("1120x740")
root.minsize(900, 620)
root.configure(bg=BG)

loaded = load_expenses()
if loaded is None:
    root.destroy()
    raise SystemExit
expenses = loaded


def commit_expenses(updated):
    """Only update in-memory data after the disk save succeeds."""
    if save_expenses(updated):
        expenses[:] = updated
        refresh_table()
        return True
    return False


# ---------- UI HELPERS / ACTIONS ----------
def refresh_table():
    for row in expense_table.get_children():
        expense_table.delete(row)

    for index, expense in enumerate(expenses):
        expense_table.insert(
            "", "end", iid=str(index),
            values=(
                expense.get("date", ""),
                expense.get("item", ""),
                money(float(expense.get("amount", 0))),
                expense.get("category", "Other")
            ),
            tags=("even" if index % 2 == 0 else "odd",)
        )
    update_dashboard()


def update_dashboard():
    today_text = str(date.today())
    month_text = date.today().strftime("%Y-%m")
    total = sum(float(e["amount"]) for e in expenses)
    today_total = sum(
        float(e["amount"]) for e in expenses
        if e.get("date") == today_text
    )
    month_total = sum(
        float(e["amount"]) for e in expenses
        if str(e.get("date", "")).startswith(month_text)
    )

    total_value.config(text=money(total))
    today_value.config(text=money(today_total))
    month_value.config(text=money(month_total))
    count_value.config(text=str(len(expenses)))


def add_expense():
    item = item_entry.get().strip()
    amount_text = amount_entry.get().strip()
    category = category_combo.get().strip() or "Other"

    if not item:
        messagebox.showwarning("Missing Information", "Enter an expense name.", parent=root)
        item_entry.focus_set()
        return

    try:
        amount = float(amount_text)
        if not amount > 0 or not amount < float("inf"):
            raise ValueError
    except ValueError:
        messagebox.showwarning(
            "Invalid Amount",
            "Enter a valid amount greater than zero.",
            parent=root
        )
        amount_entry.focus_set()
        return

    new_expense = {
        "item": item,
        "amount": round(amount, 2),
        "category": category,
        "date": str(date.today())
    }

    if commit_expenses(expenses + [new_expense]):
        item_entry.delete(0, tk.END)
        amount_entry.delete(0, tk.END)
        category_combo.set("Food")
        item_entry.focus_set()
        messagebox.showinfo("Saved", "Expense added successfully.", parent=root)


def delete_expense():
    selected = expense_table.selection()
    if not selected:
        messagebox.showwarning(
            "No Selection", "Select an expense from the table first.", parent=root
        )
        return

    index = int(selected[0])
    expense = expenses[index]
    if messagebox.askyesno(
        "Confirm Deletion",
        f"Delete '{expense.get('item', 'this expense')}'?",
        parent=root
    ):
        updated = expenses[:]
        updated.pop(index)
        commit_expenses(updated)


def show_category_report():
    if not expenses:
        messagebox.showinfo("Category Report", "No expenses available.", parent=root)
        return

    totals = defaultdict(float)
    for expense in expenses:
        totals[expense.get("category", "Other")] += float(expense["amount"])

    report = tk.Toplevel(root)
    report.title("Category Report")
    report.geometry("430x440")
    report.minsize(360, 300)
    report.configure(bg=BG)
    report.transient(root)

    tk.Label(
        report, text="Spending by Category", bg=BG, fg=TEXT,
        font=("Segoe UI", 17, "bold")
    ).pack(anchor="w", padx=22, pady=(22, 5))
    tk.Label(
        report, text="A breakdown of all recorded expenses",
        bg=BG, fg=MUTED, font=("Segoe UI", 9)
    ).pack(anchor="w", padx=22, pady=(0, 15))

    for category, amount in sorted(totals.items()):
        card = tk.Frame(report, bg=WHITE, padx=15, pady=13)
        card.pack(fill="x", padx=20, pady=5)
        tk.Label(
            card, text=category, bg=WHITE, fg=TEXT,
            font=("Segoe UI", 10, "bold")
        ).pack(side="left")
        tk.Label(
            card, text=money(amount), bg=WHITE, fg=BLUE,
            font=("Segoe UI", 10, "bold")
        ).pack(side="right")

    total = sum(totals.values())
    tk.Label(
        report, text=f"TOTAL  {money(total)}", bg=BG, fg=TEXT,
        font=("Segoe UI", 11, "bold")
    ).pack(anchor="e", padx=22, pady=15)


def show_monthly_report():
    month = month_entry.get().strip()
    try:
        if len(month) != 7 or month[4] != "-":
            raise ValueError
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        messagebox.showwarning(
            "Invalid Month",
            "Enter a valid month in YYYY-MM format, for example 2026-12.",
            parent=root
        )
        month_entry.focus_set()
        return

    matching = [
        e for e in expenses
        if str(e.get("date", "")).startswith(month)
    ]
    total = sum(float(e["amount"]) for e in matching)
    messagebox.showinfo(
        "Monthly Report",
        f"MONTHLY REPORT: {month}\n\n"
        f"Number of expenses: {len(matching)}\n"
        f"Total spending: {money(total)}",
        parent=root
    )


def export_csv():
    if not expenses:
        messagebox.showinfo("Export", "No expenses available to export.", parent=root)
        return

    try:
        with open(CSV_FILE, "w", newline="", encoding="utf-8-sig") as file:
            fields = ["date", "item", "amount", "category"]
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            for expense in expenses:
                writer.writerow({
                    "date": expense.get("date", ""),
                    "item": expense.get("item", ""),
                    "amount": expense.get("amount", 0),
                    "category": expense.get("category", "Other")
                })
        messagebox.showinfo(
            "Export Successful",
            f"Your expenses were exported to:\n{os.path.abspath(CSV_FILE)}",
            parent=root
        )
    except OSError as error:
        messagebox.showerror("Export Error", str(error), parent=root)


def scroll_to(widget):
    """Scroll the dashboard so the requested section is visible."""
    root.update_idletasks()
    y = widget.winfo_rooty() - content.winfo_rooty()
    total_height = max(content.winfo_height(), 1)
    canvas.yview_moveto(max(0, min(1, y / total_height)))


def go_dashboard():
    canvas.yview_moveto(0)


def go_add_expense():
    scroll_to(form_card)
    item_entry.focus_set()


def go_transactions():
    scroll_to(table_card)
    expense_table.focus_set()


def go_reports():
    scroll_to(actions)
    month_entry.focus_set()


# ---------- SIDEBAR ----------
sidebar = tk.Frame(root, bg=NAVY, width=220)
sidebar.pack(side="left", fill="y")
sidebar.pack_propagate(False)

brand = tk.Frame(sidebar, bg=NAVY)
brand.pack(fill="x", padx=22, pady=(28, 35))
tk.Label(
    brand, text="EF", bg=BLUE, fg=WHITE,
    font=("Segoe UI", 17, "bold"), width=3, height=1
).pack(side="left", padx=(0, 10))
tk.Label(
    brand, text="ExpenseFlow", bg=NAVY, fg=WHITE,
    font=("Segoe UI", 15, "bold")
).pack(side="left")

tk.Label(
    sidebar, text="WORKSPACE", bg=NAVY, fg="#8492AA",
    font=("Segoe UI", 8, "bold")
).pack(anchor="w", padx=24, pady=(0, 12))

def sidebar_button(label, command, active=False):
    button = tk.Button(
        sidebar, text=label, command=command,
        bg=NAVY_LIGHT if active else NAVY,
        fg=WHITE if active else "#C0C9D8",
        activebackground=NAVY_LIGHT, activeforeground=WHITE,
        relief="flat", bd=0, anchor="w",
        padx=16, pady=12, font=("Segoe UI", 10, "bold" if active else "normal"),
        cursor="hand2"
    )
    button.pack(fill="x", padx=12, pady=2)
    return button

sidebar_button("▣   Dashboard", go_dashboard, True)
tk.Label(
    sidebar, text="TOOLS", bg=NAVY, fg="#8492AA",
    font=("Segoe UI", 8, "bold")
).pack(anchor="w", padx=24, pady=(25, 10))
sidebar_button("+   Add Expense", go_add_expense)
sidebar_button("▤   Transactions", go_transactions)
sidebar_button("◷   Reports", go_reports)

tk.Frame(sidebar, bg="#35435B", height=1).pack(
    fill="x", padx=20, pady=(30, 18)
)
tk.Label(
    sidebar, text="PERSONAL FINANCE", bg=NAVY, fg="#8492AA",
    font=("Segoe UI", 8, "bold")
).pack(anchor="w", padx=24)
tk.Label(
    sidebar, text="Manage your money\nwith clarity.",
    bg=NAVY, fg=WHITE, font=("Segoe UI", 10), justify="left"
).pack(anchor="w", padx=24, pady=12)


# ---------- MAIN CONTENT ----------
main = tk.Frame(root, bg=BG)
main.pack(side="left", fill="both", expand=True)

header = tk.Frame(main, bg=WHITE, height=76)
header.pack(fill="x")
header.pack_propagate(False)
header_left = tk.Frame(header, bg=WHITE)
header_left.pack(side="left", padx=28, pady=15)
tk.Label(
    header_left, text="Dashboard", bg=WHITE, fg=TEXT,
    font=("Segoe UI", 19, "bold")
).pack(anchor="w")
tk.Label(
    header_left, text="Overview of your personal finances",
    bg=WHITE, fg=MUTED, font=("Segoe UI", 9)
).pack(anchor="w")
tk.Label(
    header, text=date.today().strftime("%d %B %Y"),
    bg=WHITE, fg=MUTED, font=("Segoe UI", 9, "bold")
).pack(side="right", padx=28)

# Scrollable dashboard
canvas = tk.Canvas(main, bg=BG, highlightthickness=0)
scrollbar_main = ttk.Scrollbar(main, orient="vertical", command=canvas.yview)
canvas.configure(yscrollcommand=scrollbar_main.set)
scrollbar_main.pack(side="right", fill="y")
canvas.pack(side="left", fill="both", expand=True)

content = tk.Frame(canvas, bg=BG)
content_window = canvas.create_window((0, 0), window=content, anchor="nw")

def configure_scroll(_event=None):
    canvas.configure(scrollregion=canvas.bbox("all"))

def configure_width(event):
    canvas.itemconfigure(content_window, width=event.width)

content.bind("<Configure>", configure_scroll)
canvas.bind("<Configure>", configure_width)

inner = tk.Frame(content, bg=BG)
inner.pack(fill="both", expand=True, padx=28, pady=24)

tk.Label(
    inner, text="Your financial overview", bg=BG, fg=TEXT,
    font=("Segoe UI", 16, "bold")
).pack(anchor="w")
tk.Label(
    inner, text="Track your spending and stay in control.",
    bg=BG, fg=MUTED, font=("Segoe UI", 9)
).pack(anchor="w", pady=(3, 18))

# Summary cards
cards = tk.Frame(inner, bg=BG)
cards.pack(fill="x", pady=(0, 22))
card1, total_value = make_card(cards, "Total spending", "₹0.00", BLUE)
card2, today_value = make_card(cards, "Today's spending", "₹0.00", GREEN)
card3, month_value = make_card(cards, "This month", "₹0.00", "#E5A33D")
card4, count_value = make_card(cards, "Transactions", "0", "#8A68D8")
for card in (card1, card2, card3, card4):
    card.pack(side="left", fill="both", expand=True, padx=(0, 10))

# Add expense form
form_card = tk.Frame(
    inner, bg=WHITE, highlightbackground=BORDER, highlightthickness=1
)
form_card.pack(fill="x", pady=(0, 20))
tk.Label(
    form_card, text="Add a new expense", bg=WHITE, fg=TEXT,
    font=("Segoe UI", 12, "bold")
).pack(anchor="w", padx=18, pady=(15, 12))

form = tk.Frame(form_card, bg=WHITE)
form.pack(fill="x", padx=18, pady=(0, 17))
for text, column in (
    ("EXPENSE NAME", 0), ("AMOUNT (₹)", 1), ("CATEGORY", 2)
):
    tk.Label(
        form, text=text, bg=WHITE, fg=MUTED,
        font=("Segoe UI", 8, "bold")
    ).grid(row=0, column=column, sticky="w", padx=(0, 12))

item_entry = tk.Entry(
    form, font=("Segoe UI", 10), bg="#F8FAFD", fg=TEXT,
    relief="flat", highlightthickness=1,
    highlightbackground=BORDER, highlightcolor=BLUE
)
item_entry.grid(row=1, column=0, sticky="ew", padx=(0, 12), ipady=9)

amount_entry = tk.Entry(
    form, font=("Segoe UI", 10), bg="#F8FAFD", fg=TEXT,
    relief="flat", highlightthickness=1,
    highlightbackground=BORDER, highlightcolor=BLUE
)
amount_entry.grid(row=1, column=1, sticky="ew", padx=12, ipady=9)

category_combo = ttk.Combobox(
    form, values=CATEGORIES, state="readonly", font=("Segoe UI", 10)
)
category_combo.set("Food")
category_combo.grid(row=1, column=2, sticky="ew", padx=12, ipady=5)

add_button = make_button(form, "+  Add Expense", add_expense)
add_button.grid(row=1, column=3, padx=(12, 0), sticky="ew")
form.grid_columnconfigure(0, weight=2, minsize=150)
form.grid_columnconfigure(1, weight=1, minsize=100)
form.grid_columnconfigure(2, weight=1, minsize=120)

# Transactions table
table_card = tk.Frame(
    inner, bg=WHITE, highlightbackground=BORDER, highlightthickness=1
)
table_card.pack(fill="both", expand=True)
table_header = tk.Frame(table_card, bg=WHITE)
table_header.pack(fill="x", padx=18, pady=(15, 10))
tk.Label(
    table_header, text="Recent transactions", bg=WHITE, fg=TEXT,
    font=("Segoe UI", 12, "bold")
).pack(side="left")
tk.Label(
    table_header, text="Your recorded expenses", bg=WHITE, fg=MUTED,
    font=("Segoe UI", 9)
).pack(side="right")

style = ttk.Style()
style.theme_use("clam")
style.configure(
    "Treeview", background=WHITE, foreground=TEXT,
    fieldbackground=WHITE, rowheight=38,
    font=("Segoe UI", 9), borderwidth=0
)
style.configure(
    "Treeview.Heading", background="#F1F4FA", foreground="#56627A",
    font=("Segoe UI", 8, "bold"), relief="flat", padding=10
)
style.map(
    "Treeview",
    background=[("selected", "#DCE7FF")],
    foreground=[("selected", NAVY)]
)

table_area = tk.Frame(table_card, bg=WHITE)
table_area.pack(fill="both", expand=True, padx=18, pady=(0, 12))
expense_table = ttk.Treeview(
    table_area, columns=("date", "item", "amount", "category"),
    show="headings", height=8
)
for column, heading in (
    ("date", "DATE"), ("item", "EXPENSE"),
    ("amount", "AMOUNT"), ("category", "CATEGORY")
):
    expense_table.heading(column, text=heading)
expense_table.column("date", width=115, anchor="center")
expense_table.column("item", width=220)
expense_table.column("amount", width=130, anchor="center")
expense_table.column("category", width=140, anchor="center")
expense_table.tag_configure("even", background=WHITE)
expense_table.tag_configure("odd", background="#F8FAFD")
table_scroll = ttk.Scrollbar(
    table_area, orient="vertical", command=expense_table.yview
)
expense_table.configure(yscrollcommand=table_scroll.set)
expense_table.pack(side="left", fill="both", expand=True)
table_scroll.pack(side="right", fill="y")

# Action bar
actions = tk.Frame(inner, bg=BG)
actions.pack(fill="x", pady=16)
make_button(actions, "Delete Selected", delete_expense, RED).pack(side="left", padx=(0, 8))
make_button(actions, "Category Report", show_category_report, NAVY_LIGHT).pack(side="left", padx=8)
make_button(actions, "Export CSV", export_csv, GREEN).pack(side="left", padx=8)

month_entry = tk.Entry(
    actions, width=10, font=("Segoe UI", 9),
    relief="flat", bg=WHITE, fg=TEXT,
    highlightthickness=1, highlightbackground=BORDER
)
month_entry.insert(0, date.today().strftime("%Y-%m"))
month_entry.pack(side="right", ipady=9, padx=(5, 0))
make_button(actions, "Monthly Report", show_monthly_report, BLUE).pack(side="right", padx=5)
tk.Label(
    actions, text="Month:", bg=BG, fg=MUTED, font=("Segoe UI", 9)
).pack(side="right", padx=(5, 0))

# Keyboard shortcut: Enter adds only while typing in the form.
item_entry.bind("<Return>", lambda _event: add_expense())
amount_entry.bind("<Return>", lambda _event: add_expense())

# Initial display
refresh_table()
item_entry.focus_set()

root.mainloop()
