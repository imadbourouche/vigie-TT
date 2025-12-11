#!/usr/bin/env python3
import sys
import json
import argparse
from collections import defaultdict
from datetime import datetime, timezone
from typing import List, Dict, Tuple, Optional

def parse_orders(lines: List[str]) -> List[dict]:
    """Parse JSONL lines into list of order dicts. Fail on invalid JSON."""
    orders = []
    for i, line in enumerate(lines, start=1):
        line = line.strip()
        if not line:
            continue
        try:
            order = json.loads(line)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON on line {i}: {e.msg}") from e
        orders.append(order)
    return orders

def parse_iso8601(dt_str: str) -> datetime:
    """Parse ISO 8601 datetime string (with or without timezone)."""
    # Handles: "2024-11-01T10:15:00Z" and "2024-11-01T10:15:00+00:00"
    try:
        # Python <3.11 requires manual 'Z' → '+00:00' replacement
        if dt_str.endswith('Z'):
            dt_str = dt_str[:-1] + '+00:00'
        return datetime.fromisoformat(dt_str)
    except Exception as e:
        raise ValueError(f"Invalid ISO 8601 datetime: '{dt_str}'") from e

def validate_and_aggregate(orders: List[dict],
    from_date: Optional[datetime] = None
) -> Tuple[float, Dict[str, float], List[str]]:
    """
    Process orders to compute revenue and suspicious list.
    Optionally filter by `created_at >= from_date`.
    """
    total_cents = 0
    marketplace_revenue_cents = defaultdict(int)
    suspicious = []

    for order in orders:
        oid = order.get("id")
        if oid is None:
            raise ValueError(f"Order missing 'id' field: {order}")

        amount_cents = order.get("amount_cents")
        marketplace = order.get("marketplace")
        created_at_str = order.get("created_at")

        # Date filtering
        if from_date is not None:
            if not isinstance(created_at_str, str):
                # Cannot filter → treat as non-matching (exclude)
                continue
            try:
                created_at = parse_iso8601(created_at_str)
                # Normalize to UTC for comparison
                if created_at.tzinfo is None:
                    created_at = created_at.replace(tzinfo=timezone.utc)
                if created_at < from_date:
                    continue
            except ValueError:
                # Invalid date → exclude (and could be suspicious, but spec doesn't require it)
                continue

        reasons = []

        # Check amount_cents
        if not isinstance(amount_cents, (int, float)):
            reasons.append(f"invalid amount_cents type ({type(amount_cents).__name__}: {amount_cents})")
        elif amount_cents < 0:
            reasons.append(f"negative amount ({amount_cents})")

        # Check marketplace
        if not isinstance(marketplace, str) or marketplace.strip() == "":
            reasons.append("empty marketplace")

        if reasons:
            suspicious.append(f"- {oid}: " + ", ".join(reasons))

        # Include in revenue only if amount is non-negative integer
        if isinstance(amount_cents, (int, float)) and amount_cents >= 0:
            if isinstance(marketplace, str) and marketplace.strip():
                total_cents += amount_cents
                marketplace_revenue_cents[marketplace.strip()] += amount_cents

    # Sort marketplaces by revenue descending
    sorted_marketplaces = dict(
        sorted(marketplace_revenue_cents.items(), key=lambda x: x[1], reverse=True)
    )

    return total_cents / 100.0, {mp: cents / 100.0 for mp, cents in sorted_marketplaces.items()}, suspicious

def parse_date_arg(date_str: str) -> datetime:
    """Parse YYYY-MM-DD into UTC datetime (start of day)."""
    try:
        dt = datetime.fromisoformat(date_str)
        return dt.replace(tzinfo=timezone.utc)
    except Exception:
        raise argparse.ArgumentTypeError(f"Invalid date format (expected YYYY-MM-DD): {date_str}")

def main():
    parser = argparse.ArgumentParser(description="Compute revenue stats from orders JSONL.")
    parser.add_argument("file", help="Path to orders.json")
    parser.add_argument("-from=", dest="from_date", type=parse_date_arg, help="Filter orders from this date (YYYY-MM-DD)")
    args = parser.parse_args()


    try:
        with open(args.file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except FileNotFoundError:
        print(f"Error: File '{args.file}' not found.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading file: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        orders = parse_orders(lines)
        total, marketplace_rev, suspicious = validate_and_aggregate(orders, args.from_date)
    except ValueError as e:
        print(f"Data error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Processing error: {e}", file=sys.stderr)
        sys.exit(1)

    # Output
    print(f"Total revenue: {total:.2f} EUR\n")

    print("Revenue by marketplace:")
    if marketplace_rev:
        for mp, rev in marketplace_rev.items():
            print(f"- {mp}: {rev:.2f} EUR")
    else:
        print("(none)")

    print("\nSuspicious orders:")
    if suspicious:
        for msg in suspicious:
            print(msg)
    else:
        print("(none)")

if __name__ == "__main__":
    main()