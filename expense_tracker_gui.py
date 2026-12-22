
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import json
import os
import csv
from datetime import date
from collections import defaultdict

FILE_NAME = "expenses.json"
CSV_FILE = "expenses_export.csv"


def load_expenses():
    if os.path.exists(FILE_NAME):
        try:
            with open(FILE_NAME, "r", encoding="utf-8") as file:
                data = json.load(file)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            messagebox.showerror(
                "File Error",
                "Could not read expenses.json. Starting with an empty list."
            )
    return []


def save_expenses():
    try:
        with open(FILE_NAME, "w", encoding="utf-8") as file:
            json.dump(expenses, file, indent=4)
    except OSError as error:
        messagebox.showerror("Save Error", str(error))


def refresh_table():
    for row in expense_table.get_children():
        expense_table.delete(row)

    for index, expense in enumerate(expenses):
        expense_table.insert(
            "",
            "end",
            iid=str(index),
            values=(
                expense.get("date", ""),
                expense.get("item", ""),
                f"₹{expense.get('amount', 0):.2f}",
                expense.get("category", "Other")
            )
        )

    update_total()


def update_total():
    total = sum(expense["amount"] for expense in expenses)
    total_label.config(text=f"Total Spending: ₹{total:.2f}")


def add_expense():
    item = item_entry.get().strip()
    amount_text = amount_entry.get().strip()
    category = category_combo.get().strip() or "Other"

    if not item:
        messagebox.showwarning("Missing Information", "Enter an expense name.")
        return

    try:
        amount = float(amount_text)
        if amount <= 0:
            raise ValueError
    except ValueError:
        messagebox.showwarning(
            "Invalid Amount",
            "Enter a valid amount greater than zero."
        )
        return

    expense = {
        "item": item,
        "amount": amount,
        "category": category,
        "date": str(date.today())
    }

    expenses.append(expense)
    save_expenses()
    refresh_table()

    item_entry.delete(0, tk.END)
    amount_entry.delete(0, tk.END)
    category_combo.set("Food")

    messagebox.showinfo("Success", "Expense added successfully!")


def delete_expense():
    selected = expense_table.selection()

    if not selected:
        messagebox.showwarning(
            "No Selection",
            "Select an expense from the table first."
        )
        return

    index = int(selected[0])
    expense = expenses[index]

    confirm = messagebox.askyesno(
        "Confirm Deletion",
        f"Delete '{expense['item']}'?"
    )

    if confirm:
        expenses.pop(index)
        save_expenses()
        refresh_table()
        messagebox.showinfo("Deleted", "Expense deleted successfully.")


def show_category_report():
    if not expenses:
        messagebox.showinfo("Report", "No expenses available.")
        return

    totals = defaultdict(float)

    for expense in expenses:
        totals[expense.get("category", "Other")] += expense["amount"]

    report = "CATEGORY-WISE SPENDING\n\n"

    for category, amount in sorted(totals.items()):
        report += f"{category}: ₹{amount:.2f}\n"

    messagebox.showinfo("Category Report", report)


def export_csv():
    if not expenses:
        messagebox.showinfo("Export", "No expenses available to export.")
        return

    try:
        with open(
            CSV_FILE, "w", newline="", encoding="utf-8-sig"
        ) as file:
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
            f"Your expenses were exported to {CSV_FILE}."
        )

    except OSError as error:
        messagebox.showerror("Export Error", str(error))


# Load existing data
expenses = load_expenses()

# Main application window
root = tk.Tk()
root.title("Personal Expense Tracker")
root.geometry("850x600")
root.minsize(700, 500)

# Application heading
heading = ttk.Label(
    root,
    text="PERSONAL EXPENSE TRACKER",
    font=("Arial", 20, "bold")
)
heading.pack(pady=15)

# Expense entry section
entry_frame = ttk.LabelFrame(root, text="Add New Expense", padding=12)
entry_frame.pack(fill="x", padx=20, pady=8)

ttk.Label(entry_frame, text="Item:").grid(row=0, column=0, padx=5, pady=5)
item_entry = ttk.Entry(entry_frame, width=22)
item_entry.grid(row=0, column=1, padx=5, pady=5)

ttk.Label(entry_frame, text="Amount (₹):").grid(row=0, column=2, padx=5, pady=5)
amount_entry = ttk.Entry(entry_frame, width=15)
amount_entry.grid(row=0, column=3, padx=5, pady=5)

ttk.Label(entry_frame, text="Category:").grid(row=1, column=0, padx=5, pady=5)
category_combo = ttk.Combobox(
    entry_frame,
    values=["Food", "Travel", "Shopping", "Bills", "Education", "Other"],
    width=19
)
category_combo.set("Food")
category_combo.grid(row=1, column=1, padx=5, pady=5)

add_button = ttk.Button(
    entry_frame,
    text="Add Expense",
    command=add_expense
)
add_button.grid(row=1, column=3, padx=5, pady=8)

# Expense table
table_frame = ttk.LabelFrame(root, text="Your Expenses", padding=10)
table_frame.pack(fill="both", expand=True, padx=20, pady=10)

columns = ("date", "item", "amount", "category")

expense_table = ttk.Treeview(
    table_frame,
    columns=columns,
    show="headings",
    height=12
)

expense_table.heading("date", text="Date")
expense_table.heading("item", text="Item")
expense_table.heading("amount", text="Amount")
expense_table.heading("category", text="Category")

expense_table.column("date", width=120, anchor="center")
expense_table.column("item", width=220)
expense_table.column("amount", width=140, anchor="center")
expense_table.column("category", width=150, anchor="center")

scrollbar = ttk.Scrollbar(
    table_frame,
    orient="vertical",
    command=expense_table.yview
)
expense_table.configure(yscrollcommand=scrollbar.set)

expense_table.pack(side="left", fill="both", expand=True)
scrollbar.pack(side="right", fill="y")

# Total spending
total_label = ttk.Label(
    root,
    text="Total Spending: ₹0.00",
    font=("Arial", 16, "bold")
)
total_label.pack(pady=8)

# Action buttons
button_frame = ttk.Frame(root)
button_frame.pack(pady=12)

ttk.Button(
    button_frame,
    text="Delete Selected",
    command=delete_expense
).pack(side="left", padx=8)

ttk.Button(
    button_frame,
    text="Category Report",
    command=show_category_report
).pack(side="left", padx=8)

ttk.Button(
    button_frame,
    text="Export CSV",
    command=export_csv
).pack(side="left", padx=8)

ttk.Button(
    button_frame,
    text="Exit",
    command=root.destroy
).pack(side="left", padx=8)

# Display previously saved expenses
refresh_table()

root.mainloop()
