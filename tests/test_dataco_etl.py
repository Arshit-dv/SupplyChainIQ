"""Unit tests for DataCo ETL transformation and validation logic."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ETL_ROOT = Path(__file__).resolve().parents[1] / "data-engineering"
for sub in ("transformations", "validation"):
    sys.path.insert(0, str(ETL_ROOT / sub))

from transform_dataco import (  # noqa: E402
    build_dim_date,
    build_dim_product,
    transform_dataco,
)
from validate_dataco import validate_dataco  # noqa: E402


def _sample_raw_row(**overrides) -> dict:
    row = {
        "Order Item Id": 1,
        "Order Id": 100,
        "order date (DateOrders)": "2017-05-10 10:15:00",
        "shipping date (DateOrders)": "2017-05-13 10:15:00",
        "Order Item Cardprod Id": 501,
        "Product Card Id": 501,
        "Product Name": "Smart watch ",
        "Category Id": 13,
        "Product Category Id": 13,
        "Category Name": "Electronics",
        "Department Id": 4,
        "Department Name": "Footwear",
        "Product Image": "http://example.com/img.png",
        "Product Description": None,
        "Product Status": 0,
        "Order Item Product Price": 100.0,
        "Product Price": 100.0,
        "Customer Id": 200,
        "Order Customer Id": 200,
        "Customer Fname": "Alice",
        "Customer Lname": "Smith",
        "Customer Email": "XXXXXXXXX",
        "Customer Password": "XXXXXXXXX",
        "Customer Street": "123 Main St",
        "Customer Zipcode": "12345",
        "Latitude": 18.25,
        "Longitude": -66.03,
        "Customer Segment": "Consumer",
        "Customer City": "Caguas",
        "Customer State": "PR",
        "Customer Country": "Puerto Rico",
        "Market": "USCA",
        "Order Region": "West of USA ",
        "Order Country": "United States",
        "Order State": "California",
        "Order City": "Los Angeles",
        "Order Zipcode": None,
        "Type": "DEBIT",
        "Shipping Mode": "Standard Class",
        "Order Status": "COMPLETE",
        "Delivery Status": "Late delivery",
        "Late_delivery_risk": 1,
        "Days for shipping (real)": 3,
        "Days for shipment (scheduled)": 2,
        "Order Item Quantity": 2,
        "Sales": 200.0,
        "Order Item Discount": 20.0,
        "Order Item Discount Rate": 0.1,
        "Order Item Total": 180.0,
        "Sales per customer": 180.0,
        "Order Profit Per Order": 45.0,
        "Benefit per order": 45.0,
        "Order Item Profit Ratio": 0.25,
    }
    row.update(overrides)
    return row


def test_transform_drops_pii_and_trims_strings() -> None:
    raw = pd.DataFrame([_sample_raw_row()])
    df = transform_dataco(raw)

    for forbidden in (
        "Customer Fname",
        "Customer Lname",
        "Customer Email",
        "Customer Password",
        "Customer Street",
        "Product Description",
        "Product Status",
        "Sales per customer",
        "Benefit per order",
    ):
        assert forbidden not in df.columns

    assert df.loc[0, "product_name"] == "Smart watch"
    assert df.loc[0, "order_region"] == "West of USA"
    assert df.loc[0, "order_date_key"] == 20170510
    assert df.loc[0, "shipping_date_key"] == 20170513


def test_validate_accepts_valid_and_rejects_bad_rows() -> None:
    raw = pd.DataFrame(
        [
            _sample_raw_row(**{"Order Item Id": 1}),
            # Duplicate PK
            _sample_raw_row(**{"Order Item Id": 1}),
            # Invalid quantity
            _sample_raw_row(**{"Order Item Id": 2, "Order Item Quantity": 0}),
            # Impossible date order (shipped before ordered)
            _sample_raw_row(
                **{
                    "Order Item Id": 3,
                    "order date (DateOrders)": "2017-05-10 10:00:00",
                    "shipping date (DateOrders)": "2017-05-09 10:00:00",
                }
            ),
            # Missing required value
            _sample_raw_row(**{"Order Item Id": 4, "Order City": None}),
        ]
    )
    transformed = transform_dataco(raw)
    valid_df, rejected_df = validate_dataco(transformed)

    assert len(valid_df) == 1
    assert valid_df.loc[0, "order_item_id"] == 1
    assert bool(valid_df.loc[0, "late_delivery_risk"]) is True

    assert len(rejected_df) == 4
    codes = set(rejected_df["reason_code"])
    assert codes == {"DUPLICATE_PK", "INVALID_QUANTITY", "INVALID_DATE_ORDER", "MISSING_REQUIRED"}


def test_dimension_builders_produce_unique_keys() -> None:
    raw = pd.DataFrame(
        [
            _sample_raw_row(**{"Order Item Id": 1, "Order Item Cardprod Id": 501, "Category Id": 13}),
            _sample_raw_row(
                **{
                    "Order Item Id": 2,
                    "Order Item Cardprod Id": 502,
                    "Category Id": 37,
                    "Department Name": "Outdoors",
                    "Department Id": 6,
                }
            ),
        ]
    )
    valid_df, _ = validate_dataco(transform_dataco(raw))
    dim_prod = build_dim_product(valid_df)
    dim_date = build_dim_date(valid_df)

    assert len(dim_prod) == 2
    assert set(dim_prod["category_id"]) == {13, 37}
    assert dim_date["date_key"].is_unique
    assert len(dim_date) == 2
