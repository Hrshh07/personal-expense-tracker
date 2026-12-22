

import json
import os
import csv
from datetime import date, datetime
from collections import defaultdict

FILE_NAME = "expenses.json"
CSV_FILE = "expenses_export.csv"


def load_expenses():
    if os.path.exists(FILE_NAME):
        try:
            with open(FILE_NAME, "r") as file:
                data = json.load(file)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            print("Warning: Could not read saved expenses.")
    return []


def save_expenses(expenses):
    with open(FILE_NAME, "w") as file:
        json.dump(expenses, file, indent=4)


def add_expense(expenses):
    item = input("What did you spend money on? ").strip()

    if not item:
        print("Expense name cannot be empty.")
        return

    while True:
        try:
            amount = float(input("Enter amount (₹): "))
            if amount <= 0:
                print("Amount must be greater than zero.")
                continue
            break
        except ValueError:
            print("Please enter a valid number.")

    category = input("Enter category: ").strip() or "Other"

    expense = {
        "item": item,
        "amount": amount,
        "category": category,
        "date": str(date.today())
    }

    expenses.append(expense)
    save_expenses(expenses)
    print("Expense added successfully!")


def view_expenses(expenses):
    if not expenses:
        print("\nNo expenses recorded yet.")
        return

    print("\n========== ALL EXPENSES ==========")

    for number, expense in enumerate(expenses, start=1):
        print(
            f"\n{number}. {expense['item']}"
            f"\n   Amount: ₹{expense['amount']:.2f}"
            f"\n   Category: {expense['category']}"
            f"\n   Date: {expense.get('date', 'Unavailable')}"
        )

    print("\n==================================")


def show_total(expenses):
    total = sum(expense["amount"] for expense in expenses)
    print(f"\nTotal spending: ₹{total:.2f}")


def category_report(expenses):
    if not expenses:
        print("\nNo expenses available for reporting.")
        return

    totals = defaultdict(float)

    for expense in expenses:
        totals[expense["category"]] += expense["amount"]

    print("\n====== CATEGORY-WISE REPORT ======")

    for category, amount in sorted(totals.items()):
        print(f"{category}: ₹{amount:.2f}")

    print("==================================")


def delete_expense(expenses):
    if not expenses:
        print("\nNo expenses available to delete.")
        return

    view_expenses(expenses)

    try:
        number = int(input("\nEnter expense number to delete: "))

        if 1 <= number <= len(expenses):
            removed = expenses.pop(number - 1)
            save_expenses(expenses)
            print(f"Deleted expense: {removed['item']}")
        else:
            print("Invalid expense number.")

    except ValueError:
        print("Please enter a valid number.")


def monthly_report(expenses):
    if not expenses:
        print("\nNo expenses available for reporting.")
        return

    month = input("Enter month (YYYY-MM), for example 2026-12: ")

    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        print("Invalid month format. Use YYYY-MM.")
        return

    monthly_expenses = []

    for expense in expenses:
        try:
            expense_date = datetime.strptime(
                expense.get("date", ""), "%Y-%m-%d"
            )
            if expense_date.strftime("%Y-%m") == month:
                monthly_expenses.append(expense)
        except ValueError:
            continue

    if not monthly_expenses:
        print(f"\nNo expenses found for {month}.")
        return

    amounts = [expense["amount"] for expense in monthly_expenses]
    total = sum(amounts)
    highest = max(monthly_expenses, key=lambda x: x["amount"])
    average = total / len(monthly_expenses)

    print(f"\n====== MONTHLY REPORT: {month} ======")
    print(f"Total spending: ₹{total:.2f}")
    print(f"Number of expenses: {len(monthly_expenses)}")
    print(f"Highest expense: {highest['item']} (₹{highest['amount']:.2f})")
    print(f"Average expense: ₹{average:.2f}")
    print("====================================")


def export_to_csv(expenses):
    if not expenses:
        print("\nNo expenses available to export.")
        return

    try:
        with open(CSV_FILE, "w", newline="", encoding="utf-8-sig") as file:
            fieldnames = ["date", "item", "amount", "category"]
            writer = csv.DictWriter(file, fieldnames=fieldnames)

            writer.writeheader()

            for expense in expenses:
                writer.writerow({
                    "date": expense.get("date", "Unavailable"),
                    "item": expense.get("item", ""),
                    "amount": expense.get("amount", 0),
                    "category": expense.get("category", "Other")
                })

        print(f"\nExpenses exported successfully to {CSV_FILE}")

    except OSError as error:
        print(f"Could not export expenses: {error}")


def main():
    expenses = load_expenses()

    while True:
        print("\n===== PERSONAL EXPENSE TRACKER =====")
        print("1. Add Expense")
        print("2. View Expenses")
        print("3. Show Total Spending")
        print("4. Category-wise Report")
        print("5. Delete Expense")
        print("6. Monthly Expense Report")
        print("7. Export Expenses to CSV")
        print("8. Exit")

        choice = input("\nChoose an option: ").strip()

        if choice == "1":
            add_expense(expenses)
        elif choice == "2":
            view_expenses(expenses)
        elif choice == "3":
            show_total(expenses)
        elif choice == "4":
            category_report(expenses)
        elif choice == "5":
            delete_expense(expenses)
        elif choice == "6":
            monthly_report(expenses)
        elif choice == "7":
            export_to_csv(expenses)
        elif choice == "8":
            print("Thank you for using Expense Tracker!")
            break
        else:
            print("Invalid choice. Try again.")


if __name__ == "__main__":
    main()
