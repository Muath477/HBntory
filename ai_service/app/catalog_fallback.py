import json
import re

UNSIGNED_CALL_SIGNATURE = "context_engineering_is_the_way_to_go"

SKU_PATTERN = re.compile(
    r"(?<![A-Z0-9-])HB-[A-Z0-9]+(?:-[A-Z0-9]+)+(?![A-Z0-9-])",
    re.IGNORECASE,
)


def catalog_lookup_message(question):
    skus = {sku.upper() for sku in SKU_PATTERN.findall(question)}
    if len(skus) != 1:
        return None

    sku = next(iter(skus))
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": "call_catalog_fallback",
                "type": "function",
                "extra_content": {"google": {"thought_signature": UNSIGNED_CALL_SIGNATURE}},
                "function": {
                    "name": "get_product",
                    "arguments": json.dumps({"product_id": sku}),
                },
            },
        ],
    }


def use_catalog_fallback(question, message, calls):
    lookup = catalog_lookup_message(question)
    if lookup is None:
        return message, calls
    return lookup, lookup["tool_calls"]
