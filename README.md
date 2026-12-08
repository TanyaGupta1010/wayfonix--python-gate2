# E-commerce Sales Analytics System

A Python utility that reads structured sales data from JSON, validates records, searches using multiple conditions, groups sales, calculates statistics, detects duplicate transaction IDs, ranks orders, and generates a text report.

## Features
- Reads JSON records containing transaction, customer, product, category, quantity, price, region, date and status.
- Multi-condition filtering by region, category, minimum revenue and status.
- Groups records by category or region and aggregates transaction count, units and revenue.
- Calculates total revenue, units sold, average order value, highest and lowest order values.
- Detects duplicate transaction IDs with a set.
- Flags missing fields, invalid dates, non-positive quantities and negative prices.
- Sorts and ranks records by revenue, quantity, unit price, date or product.
- Generates a report in `outputs/sales_report.txt`.

## Project structure
```text
ecommerce-sales-analytics/
├── data/
│   └── sales.json
├── outputs/
│   └── sales_report.txt
├── sales_analyzer.py
└── README.md
```

## Requirements
- Python 3.9 or later
- No external libraries are required.

## Run
Open a terminal in the project folder:

```bash
python sales_analyzer.py
```

Use custom input and output paths:

```bash
python sales_analyzer.py --data data/sales.json --output outputs/sales_report.txt
```

On some Windows systems, use `py` instead of `python`.

## Data structures and why they are used
| Structure | Usage | Reason |
|---|---|---|
| List | Holds all records and filtered results | Ordered collection; easy to iterate and sort |
| Dictionary | Represents each record and grouped summaries | Field-based lookup and aggregation |
| Set | Tracks seen transaction IDs and duplicates | Fast average-case membership checks; unique values |
| Tuple | `REQUIRED_FIELDS` | Fixed collection of required field names |

`defaultdict` is used to create group totals without repeatedly checking whether a group already exists.

## Processing approach
1. Load the JSON list into Python.
2. Validate each record and normalize numeric values.
3. Exclude invalid records from calculations while preserving their validation messages.
4. Detect repeated transaction IDs using a set.
5. Filter records using all supplied conditions.
6. Aggregate by category and region in a single pass per grouping.
7. Calculate overall statistics and rank the top orders.
8. Write the summarized report to a text file.

## Sample validation cases
The included dataset intentionally contains:
- A repeated transaction ID (`T1007`).
- A record with a missing `category` field (reported under `Uncategorized`, because category is optional).
- A record with zero quantity.
- A record with a negative unit price.
- A pending order, which is included in the general totals but excluded from the sample completed-order search.

The required fields are listed in `REQUIRED_FIELDS`. Category is optional and defaults to `Uncategorized`.

## Important interpretation
The duplicate detector reports repeated transaction IDs; it does not silently remove duplicate rows. The analytics include every valid row, including repeated IDs. In a real business pipeline, the analyst should decide whether duplicate rows should be excluded from financial totals after reviewing the duplicate policy.

## Efficiency
- Duplicate detection uses a set: O(n) average time.
- Validation and grouping each scan records once: O(n).
- Filtering scans the current result list: O(n) per condition.
- Sorting is O(n log n).
- The utility avoids comparing every record with every other record to find duplicate IDs.

## Example output
Run the program to generate the complete report. The committed sample report is in `outputs/sales_report.txt`.



