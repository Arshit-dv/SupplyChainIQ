"""Method D: Market Basket Association Rules (FP-Growth).

Operates strictly at the `order_id` basket grain, filtering to multi-item orders
and deduplicating repeated products/categories within the same order.
Reports support, confidence, and lift.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
from mlxtend.frequent_patterns import association_rules, fpgrowth
from mlxtend.preprocessing import TransactionEncoder


def _mine_level(
    df: pd.DataFrame,
    item_col: str,
    min_support: float,
    min_confidence: float,
    min_lift: float,
    top_n: int,
) -> dict[str, Any]:
    """Run FP-Growth + association rules for a given item column at order_id grain."""
    order_sizes = df.groupby("order_id")[item_col].nunique()
    multi_orders = order_sizes[order_sizes >= 2].index
    multi_df = df[df["order_id"].isin(multi_orders)]

    if multi_df.empty:
        return {
            "multi_item_orders": 0,
            "unique_items": 0,
            "frequent_itemsets_count": 0,
            "rules": [],
        }

    baskets = (
        multi_df.groupby("order_id")[item_col]
        .apply(lambda s: sorted(set(s.astype(str))))
        .tolist()
    )

    te = TransactionEncoder()
    encoded = te.fit(baskets).transform(baskets, sparse=True)
    basket_df = pd.DataFrame.sparse.from_spmatrix(encoded, columns=te.columns_)

    freq = fpgrowth(basket_df, min_support=min_support, use_colnames=True, max_len=3)
    if freq.empty:
        return {
            "multi_item_orders": int(len(baskets)),
            "unique_items": int(len(te.columns_)),
            "frequent_itemsets_count": 0,
            "rules": [],
        }

    rules = association_rules(freq, metric="confidence", min_threshold=min_confidence)
    if rules.empty:
        return {
            "multi_item_orders": int(len(baskets)),
            "unique_items": int(len(te.columns_)),
            "frequent_itemsets_count": int(len(freq)),
            "rules": [],
        }

    rules = rules[rules["lift"] >= min_lift].copy()
    rules = rules.sort_values(["lift", "confidence", "support"], ascending=False).head(top_n)

    formatted_rules: list[dict[str, Any]] = []
    for _, row in rules.iterrows():
        formatted_rules.append(
            {
                "antecedents": sorted(list(row["antecedents"])),
                "consequents": sorted(list(row["consequents"])),
                "support": round(float(row["support"]), 4),
                "confidence": round(float(row["confidence"]), 4),
                "lift": round(float(row["lift"]), 4),
                "leverage": round(float(row["leverage"]), 4),
            }
        )

    return {
        "multi_item_orders": int(len(baskets)),
        "unique_items": int(len(te.columns_)),
        "frequent_itemsets_count": int(len(freq)),
        "rules": formatted_rules,
    }


def run_basket_association(df: pd.DataFrame) -> dict[str, Any]:
    """Mine category-level and product-level association rules at order_id grain."""
    work = df.copy()
    # Disambiguate colliding Category Name = 'Electronics' (id 13=Footwear, id 37=Outdoors)
    work["category_label"] = work["category_name"] + " [" + work["department_name"] + "]"

    total_orders = int(work["order_id"].nunique())
    category_res = _mine_level(
        work,
        item_col="category_label",
        min_support=0.005,
        min_confidence=0.10,
        min_lift=0.0,
        top_n=15,
    )
    product_res = _mine_level(
        work,
        item_col="product_name",
        min_support=0.003,
        min_confidence=0.08,
        min_lift=0.0,
        top_n=15,
    )

    return {
        "method": "FP-Growth Association Rules",
        "grain": "order_id (multi-item baskets, deduplicated per order)",
        "total_orders": total_orders,
        "category_level": category_res,
        "product_level": product_res,
        "notes": (
            "Category labels include department_name to disambiguate 'Electronics' "
            "(Category Id 13 under Footwear vs 37 under Outdoors). "
            "Support is computed over multi-item orders; lift <= 1.0x indicates no positive "
            "cross-sell affinity beyond individual item popularity in this dataset."
        ),
    }
