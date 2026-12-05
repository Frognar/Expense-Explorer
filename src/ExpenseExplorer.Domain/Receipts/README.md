# Receipts

[↑ Parent](../README.md)

## Purpose
The receipt aggregate and the value objects of a receipt and its lines. Every rule about what a valid
receipt is lives here; persistence, queries and HTTP are elsewhere.

## Contents
- `Receipt.cs` — aggregate root: store, purchase date and lines; all changes go through its methods.
- `ReceiptItem.cs` — a line of a receipt; changed only through its receipt.
- `ReceiptId.cs` — non-empty `Guid` identifier of a receipt; `New()` creates a GUID v7.
- `ReceiptItemId.cs` — non-empty `Guid` identifier of a line; `New()` creates a GUID v7.
- `Purchase.cs` — what was bought on a line: item, category, price, optional description.
- `LinePrice.cs` — quantity, amount for the whole quantity and discount; `Total` and display-only `UnitPrice`.
- `Money.cs` — non-negative amount with at most 2 decimal places.
- `Quantity.cs` — positive quantity with at most 4 decimal places.
- `PurchaseDate.cs` — date of purchase that cannot be in the future.
- `StoreName.cs` — store name: trimmed, required, at most 100 characters.
- `ItemName.cs` — item name: trimmed, required, at most 100 characters.
- `CategoryName.cs` — category name: trimmed, required, at most 100 characters.
- `Description.cs` — line description: trimmed, at most 500 characters; `CreateOptional` turns blank input into `null`.
- `ReceiptErrors.cs` — `Receipt.ItemNotFound` (NotFound) and `Receipt.ItemAlreadyExists` (Conflict).

## Public API
- `Receipt.Create(id, store, purchaseDate)` — an empty receipt.
- `Receipt.Restore(id, store, purchaseDate, items)` — rebuilds a stored receipt; fails with
  `Receipt.ItemAlreadyExists` when two lines share an identifier.
- `ChangeStore`, `ChangePurchaseDate`, `AddItem(id, purchase)`, `ChangeItem(id, purchase)`, `RemoveItem(id)`.
- `Duplicate(newId, purchaseDate, newItemId)` — copies the store and all lines to a new receipt with new
  identifiers and the given date.
- `Total` (sum of line totals) and `Discount` (sum of line discounts).
- `LinePrice.Create(quantity, amount, discount)`; `Total = Amount − Discount`;
  `UnitPrice = Amount / Quantity` rounded away from zero to 4 places.
- Factories returning `Result<T>`: `Money.Create`, `Quantity.Create`, `PurchaseDate.Create(value, today)`,
  `StoreName.Create`, `ItemName.Create`, `CategoryName.Create`, `Description.Create`,
  `Description.CreateOptional`, `ReceiptId.Create`, `ReceiptItemId.Create`.
- Error codes: `Money.Negative`, `Money.TooPrecise`, `Quantity.NotPositive`, `Quantity.TooPrecise`,
  `PurchaseDate.InFuture`, `<Name>.Empty`, `<Name>.TooLong`, `ReceiptId.Empty`, `ReceiptItemId.Empty`,
  `LinePrice.DiscountExceedsAmount`.

```csharp
Receipt receipt = Receipt.Create(ReceiptId.New(), store, purchaseDate);
Result<ReceiptItem> added = receipt.AddItem(ReceiptItemId.New(), purchase);
```

## Dependencies and flows
Depends on [../Common](../Common/README.md). The application use cases in
[../../ExpenseExplorer.Application/Receipts](../../ExpenseExplorer.Application/Receipts/README.md) load a
`Receipt` through `IReceiptRepository`, call its methods and save it; Infrastructure maps it to and from
database rows. `Money.MaxDecimalPlaces` is reused by [../Budget](../Budget/README.md).

## Decisions, invariants, pitfalls
- Invalid values cannot be constructed: the value objects and `Receipt` have private constructors and are
  created through factories that return `Result<T>`. `Purchase` has a public constructor, but it accepts
  only already valid parts and rejects `null` ones, so every combination is valid. `ReceiptItem` has an
  `internal` constructor and is created only by its `Receipt`.
- A line's amount is for the whole quantity, as printed on the receipt or invoice; the discount is taken
  from that amount and can never exceed it.
- `UnitPrice` is rounded and for display only; it may not multiply back to `Amount` exactly.
- `PurchaseDate.Create` needs `today` from the caller; the domain does not read the clock.
- `Money` has no currency. The owner pays in PLN; purchases in another currency are entered at the bank's
  exchange rate, with the conversion fee added to the receipt as a line.
