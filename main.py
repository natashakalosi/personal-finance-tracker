
import os
import math
import pandas as pd
import matplotlib.pyplot as plt



# CONFIGURATION

FILENAME = "my_finances.csv"

COLUMNS = ["Date", "Type", "Category", "Description", "Amount"]



# DATA MANAGEMENT

def load_data():
    """Load transactions from a CSV file."""

    if not os.path.exists(FILENAME):
        print("No previous financial records found. Starting fresh.")
        return pd.DataFrame(columns=COLUMNS)

    try:
        df = pd.read_csv(FILENAME)

        # Support the previous version of the project
        # Original columns: Date, Amount, Label, Type
        if "Label" in df.columns and "Description" not in df.columns:
            df["Description"] = df["Label"]
            df["Category"] = "Uncategorized"

        # Check required columns
        missing_columns = set(COLUMNS) - set(df.columns)

        if missing_columns:
            print(f"Missing columns in CSV: {missing_columns}")
            return pd.DataFrame(columns=COLUMNS)

        df = df[COLUMNS].copy()

        # Standardize data types
        df["Date"] = pd.to_datetime(
            df["Date"], dayfirst=True, errors="coerce"
        )

        df["Amount"] = pd.to_numeric(
            df["Amount"], errors="coerce"
        )

        df["Type"] = df["Type"].astype(str).str.strip().str.title()

        df["Category"] = df["Category"].fillna(
            "Uncategorized"
        ).astype(str).str.strip()

        df["Description"] = df["Description"].fillna(
            "No description"
        ).astype(str).str.strip()

        # Remove invalid transactions
        valid_types = ["Income", "Expense"]

        df = df[
            df["Date"].notna()
            & df["Amount"].notna()
            & (df["Amount"] > 0)
            & df["Type"].isin(valid_types)
        ].copy()

        print(f"Successfully loaded {len(df)} transactions.")

        return df.reset_index(drop=True)

    except (OSError, pd.errors.ParserError, ValueError) as e:
        print(f"Error loading data: {e}")
        return pd.DataFrame(columns=COLUMNS)


def save_data(df):
    """Save transactions to a CSV file."""

    try:
        df = df[COLUMNS].copy()
        df.to_csv(FILENAME, index=False, date_format="%Y-%m-%d")
        print("Financial data saved successfully.")

    except (OSError, ValueError) as e:
        print(f"Error saving data: {e}")


#  USER INPUT AND VALIDATION

def get_user_input(entry_type):
    """Collect and validate a financial transaction."""

    print(f"\n--- ADD {entry_type.upper()} ---")

    category = input("Category: ").strip()
    description = input("Description: ").strip()
    date_str = input("Date (DD/MM/YYYY): ").strip()
    amount_str = input("Amount: ").strip()

    if not category or not description:
        print("Category and description cannot be empty.")
        return None

    try:
        date = pd.to_datetime(
            date_str,
            format="%d/%m/%Y",
            errors="raise"
        )

        amount = float(amount_str.replace(",", "."))

        if not math.isfinite(amount) or amount <= 0:
            print("Amount must be a positive number.")
            return None

        return {
            "Date": date,
            "Type": entry_type,
            "Category": category,
            "Description": description,
            "Amount": amount
        }

    except (ValueError, TypeError):
        print("Invalid date or amount. Transaction cancelled.")
        return None


# FINANCIAL SUMMARY

def calculate_summary(df):
    """Calculate total income, expenses and net balance."""

    total_income = df.loc[
        df["Type"] == "Income", "Amount"
    ].sum()

    total_expenses = df.loc[
        df["Type"] == "Expense", "Amount"
    ].sum()

    net_balance = total_income - total_expenses

    savings_rate = (
        (net_balance / total_income) * 100
        if total_income > 0 else None
    )

    return total_income, total_expenses, net_balance, savings_rate


def display_summary(df):
    """Display the overall financial summary."""

    if df.empty:
        print("\nNo transactions available.")
        return

    income, expenses, balance, savings_rate = calculate_summary(df)

    print("\n" + "=" * 45)
    print("           FINANCIAL SUMMARY")
    print("=" * 45)

    print(f"Total Income:       €{income:,.2f}")
    print(f"Total Expenses:     €{expenses:,.2f}")
    print(f"Net Balance:        €{balance:,.2f}")

    if savings_rate is not None:
        print(f"Savings Rate:       {savings_rate:.2f}%")
    else:
        print("Savings Rate:       N/A")

    print("=" * 45)


# MONTHLY AND YEARLY ANALYSIS


def create_period_summary(df, period):
    """Aggregate income and expenses by month or year."""

    data = df.copy()

    if period == "month":
        data["Period"] = data["Date"].dt.to_period("M")

    elif period == "year":
        data["Period"] = data["Date"].dt.year

    summary = data.pivot_table(
        index="Period",
        columns="Type",
        values="Amount",
        aggfunc="sum",
        fill_value=0
    )

    summary = summary.reindex(
        columns=["Income", "Expense"],
        fill_value=0
    )

    summary["Net Balance"] = (
        summary["Income"] - summary["Expense"]
    )

    summary["Savings Rate (%)"] = (
        summary["Net Balance"]
        .div(summary["Income"].replace(0, float("nan")))
        * 100
    )

    return summary


def display_period_analysis(df):
    """Display monthly and yearly financial reports."""

    if df.empty:
        print("\nNo transactions available for analysis.")
        return

    print("\n--- MONTHLY ANALYSIS ---")

    monthly = create_period_summary(df, "month")
    print(monthly.to_string(float_format=lambda x: f"{x:,.2f}"))

    print("\n--- YEARLY ANALYSIS ---")

    yearly = create_period_summary(df, "year")
    print(yearly.to_string(float_format=lambda x: f"{x:,.2f}"))


# EXPENSE CATEGORY ANALYSIS

def analyze_expenses(df):
    """Analyze expenses by category."""

    expenses = df[df["Type"] == "Expense"].copy()

    if expenses.empty:
        print("\nNo expenses available.")
        return

    category_summary = (
        expenses.groupby("Category")["Amount"]
        .sum()
        .sort_values(ascending=False)
    )

    total_expenses = category_summary.sum()

    print("\n--- EXPENSE CATEGORY ANALYSIS ---")

    for category, amount in category_summary.items():

        percentage = (amount / total_expenses) * 100

        print(
            f"{category:<20} "
            f"€{amount:>10,.2f} "
            f"({percentage:.1f}%)"
        )


# DATA VISUALIZATION

def plot_dashboard(df):
    """Create a financial analytics dashboard."""

    if df.empty:
        print("\nNo data available for visualization.")
        return

    monthly = create_period_summary(df, "month")

    expenses = df[df["Type"] == "Expense"]

    income = df[df["Type"] == "Income"]

    fig, axes = plt.subplots(2, 2, figsize=(14, 9))

    fig.suptitle(
        "PERSONAL FINANCE ANALYTICS DASHBOARD",
        fontsize=16,
        fontweight="bold"
    )

    # Chart 1: Monthly Income vs Expenses

    x = range(len(monthly))
    width = 0.35

    axes[0, 0].bar(
        [i - width / 2 for i in x],
        monthly["Income"],
        width,
        label="Income"
    )

    axes[0, 0].bar(
        [i + width / 2 for i in x],
        monthly["Expense"],
        width,
        label="Expenses"
    )

    axes[0, 0].set_title("Monthly Income vs Expenses")
    axes[0, 0].set_xticks(list(x))
    axes[0, 0].set_xticklabels(
        monthly.index.astype(str),
        rotation=45
    )
    axes[0, 0].set_ylabel("Amount (€)")
    axes[0, 0].legend()

  
    # Chart 2: Monthly Net Balance

    axes[0, 1].bar(
        monthly.index.astype(str),
        monthly["Net Balance"]
    )

    axes[0, 1].axhline(y=0, linewidth=1)

    axes[0, 1].set_title("Monthly Net Balance")
    axes[0, 1].set_ylabel("Amount (€)")
    axes[0, 1].tick_params(axis="x", rotation=45)

    # Chart 3: Expense Distribution

    if not expenses.empty:

        category_data = (
            expenses.groupby("Category")["Amount"]
            .sum()
            .sort_values()
        )

        axes[1, 0].barh(
            category_data.index,
            category_data.values
        )

        axes[1, 0].set_title("Expenses by Category")
        axes[1, 0].set_xlabel("Amount (€)")

    else:
        axes[1, 0].text(
            0.5, 0.5, "No expense data",
            ha="center", va="center"
        )

    
    # Chart 4: Income Sources

    if not income.empty:

        income_data = (
            income.groupby("Category")["Amount"]
            .sum()
            .sort_values(ascending=False)
        )

        axes[1, 1].pie(
            income_data,
            labels=income_data.index,
            autopct="%1.1f%%",
            startangle=140
        )

        axes[1, 1].set_title("Income Distribution")

    else:
        axes[1, 1].text(
            0.5, 0.5, "No income data",
            ha="center", va="center"
        )

    plt.tight_layout()
    plt.show()


# MAIN APPLICATION

def main():

    print("\n" + "=" * 45)
    print("       PERSONAL FINANCE ANALYTICS")
    print("=" * 45)

    df = load_data()

    while True:

        print("\n[ MENU ]")
        print("1. Add Expense")
        print("2. Add Income")
        print("3. View Financial Summary")
        print("4. View Monthly & Yearly Analysis")
        print("5. View Expense Categories")
        print("6. Show Analytics Dashboard")
        print("7. Save and Exit")

        choice = input("\nSelect an option: ").strip()

        if choice == "1":

            entry = get_user_input("Expense")

            if entry:
                df.loc[len(df)] = entry
                save_data(df)

        elif choice == "2":

            entry = get_user_input("Income")

            if entry:
                df.loc[len(df)] = entry
                save_data(df)

        elif choice == "3":

            display_summary(df)

        elif choice == "4":

            display_period_analysis(df)

        elif choice == "5":

            analyze_expenses(df)

        elif choice == "6":

            plot_dashboard(df)

        elif choice == "7":

            save_data(df)
            print("\nThank you for using Personal Finance Analytics!")
            break

        else:

            print("Invalid selection. Please try again.")


#APPLICATION ENTRY POINT

if __name__ == "__main__":
    main()
