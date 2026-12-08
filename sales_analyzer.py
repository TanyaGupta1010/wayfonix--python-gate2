import argparse
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path


REQUIRED_FIELDS = (
    "transaction_id", "customer_id", "product", "quantity",
    "unit_price", "region", "date", "status"
)


def load_records(file_path):
    """Load JSON records and return a list of dictionaries."""
    with open(file_path, "r", encoding="utf-8") as file:
        records = json.load(file)
    if not isinstance(records, list):
        raise ValueError("Dataset must contain a JSON list of records.")
    return records


def validate_records(records):
    """Separate valid records from invalid/incomplete ones."""
    valid, issues = [], []
    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            issues.append(f"Row {index}: record is not a JSON object.")
            continue

        missing = [field for field in REQUIRED_FIELDS if field not in record or record[field] in (None, "")]
        if missing:
            issues.append(f"Row {index}: missing required field(s): {', '.join(missing)}")
            continue

        try:
            quantity = int(record["quantity"])
            unit_price = float(record["unit_price"])
            datetime.strptime(record["date"], "%Y-%m-%d")
            if quantity <= 0:
                raise ValueError("quantity must be greater than zero")
            if unit_price < 0:
                raise ValueError("unit_price cannot be negative")
            if not str(record["transaction_id"]).strip():
                raise ValueError("transaction_id cannot be blank")
        except (TypeError, ValueError) as error:
            issues.append(f"Row {index}: invalid value ({error}).")
            continue

        cleaned = dict(record)
        cleaned["quantity"] = quantity
        cleaned["unit_price"] = unit_price
        cleaned["category"] = str(cleaned.get("category") or "Uncategorized").strip()
        cleaned["revenue"] = quantity * unit_price
        valid.append(cleaned)

    return valid, issues


def find_duplicate_ids(records):
    """Find repeated transaction IDs in one pass."""
    seen, duplicates = set(), set()
    for record in records:
        transaction_id = record.get("transaction_id")
        if transaction_id in seen:
            duplicates.add(transaction_id)
        else:
            seen.add(transaction_id)
    return sorted(duplicates)


def filter_records(records, region=None, category=None, min_revenue=None, status=None):
    # """Apply any combination of optional search conditions."""
    result = records
    if region:
        result = [r for r in result if r["region"].casefold() == region.casefold()]
    if category:
        result = [r for r in result if r["category"].casefold() == category.casefold()]
    if min_revenue is not None:
        result = [r for r in result if r["revenue"] >= min_revenue]
    if status:
        result = [r for r in result if r["status"].casefold() == status.casefold()]
    return result


def group_revenue(records, attribute):
    """Aggregate revenue and transaction count by a selected field."""
    grouped = defaultdict(lambda: {"transactions": 0, "units": 0, "revenue": 0.0})
    for record in records:
        key = record.get(attribute, "Unknown")
        grouped[key]["transactions"] += 1
        grouped[key]["units"] += record["quantity"]
        grouped[key]["revenue"] += record["revenue"]
    return dict(grouped)


def calculate_statistics(records):
    """Calculate overall sales metrics."""
    if not records:
        return {
            "transactions": 0, "units_sold": 0, "total_revenue": 0.0,
            "average_order_value": 0.0, "highest_order": 0.0, "lowest_order": 0.0
        }
    revenues = [record["revenue"] for record in records]
    return {
        "transactions": len(records),
        "units_sold": sum(record["quantity"] for record in records),
        "total_revenue": sum(revenues),
        "average_order_value": sum(revenues) / len(revenues),
        "highest_order": max(revenues),
        "lowest_order": min(revenues)
    }


def rank_records(records, sort_by="revenue", descending=True):
    """Return a sorted copy using a configurable field."""
    allowed = {"revenue", "quantity", "unit_price", "date", "product"}
    if sort_by not in allowed:
        raise ValueError(f"sort_by must be one of: {', '.join(sorted(allowed))}")
    return sorted(records, key=lambda record: record[sort_by], reverse=descending)


def build_report(raw_count, valid_records, issues, duplicates):
    """Create a readable text report from the processed records."""
    stats = calculate_statistics(valid_records)
    by_category = group_revenue(valid_records, "category")
    by_region = group_revenue(valid_records, "region")
    top_orders = rank_records(valid_records, "revenue")[:5]

    lines = [
        "=" * 58,
        "             E-COMMERCE SALES ANALYTICS REPORT",
        "=" * 58,
        f"Records read: {raw_count}",
        f"Valid records analyzed: {len(valid_records)}",
        f"Invalid/incomplete records: {len(issues)}",
        f"Duplicate transaction IDs: {len(duplicates)}",
        "",
        "OVERALL STATISTICS",
        "-" * 58,
        f"Transactions analyzed : {stats['transactions']}",
        f"Units sold            : {stats['units_sold']}",
        f"Total revenue         : Rs. {stats['total_revenue']:,.2f}",
        f"Average order value   : Rs. {stats['average_order_value']:,.2f}",
        f"Highest order value   : Rs. {stats['highest_order']:,.2f}",
        f"Lowest order value    : Rs. {stats['lowest_order']:,.2f}",
        "",
        "REVENUE BY CATEGORY",
        "-" * 58,
    ]
    for category, values in sorted(by_category.items(), key=lambda item: item[1]["revenue"], reverse=True):
        lines.append(f"{category:18} | {values['transactions']:2} transactions | Rs. {values['revenue']:,.2f}")

    lines += ["", "REVENUE BY REGION", "-" * 58]
    for region, values in sorted(by_region.items(), key=lambda item: item[1]["revenue"], reverse=True):
        lines.append(f"{region:18} | {values['transactions']:2} transactions | Rs. {values['revenue']:,.2f}")

    lines += ["", "TOP 5 ORDERS BY REVENUE", "-" * 58]
    for rank, record in enumerate(top_orders, start=1):
        lines.append(
            f"{rank}. {record['transaction_id']} - {record['product']} "
            f"({record['quantity']} units) - Rs. {record['revenue']:,.2f}"
        )

    lines += ["", "DATA QUALITY CHECKS", "-" * 58]
    lines.append("Duplicate IDs: " + (", ".join(duplicates) if duplicates else "None"))
    if issues:
        lines.extend(f"- {issue}" for issue in issues)
    else:
        lines.append("No invalid or incomplete records found.")

    lines += ["", "SAMPLE MULTI-CONDITION SEARCH", "-" * 58]
    matches = filter_records(valid_records, region="North", min_revenue=1000, status="completed")
    lines.append(f"Completed orders in North with revenue >= Rs. 1,000: {len(matches)}")
    for record in matches:
        lines.append(f"- {record['transaction_id']}: {record['product']} - Rs. {record['revenue']:,.2f}")

    lines.append("=" * 58)
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Analyze e-commerce sales stored in JSON.")
    parser.add_argument("--data", default="data/sales.json", help="Path to input JSON file")
    parser.add_argument("--output", default="outputs/sales_report.txt", help="Path for generated report")
    args = parser.parse_args()

    try:
        raw_records = load_records(args.data)
        valid_records, issues = validate_records(raw_records)
        duplicates = find_duplicate_ids(raw_records)
        report = build_report(len(raw_records), valid_records, issues, duplicates)

        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report, encoding="utf-8")
        print(report)
        print(f"\nReport saved to: {output_path}")
    except (OSError, json.JSONDecodeError, ValueError) as error:
        raise SystemExit(f"Error: {error}")


if __name__ == "__main__":
    main()
