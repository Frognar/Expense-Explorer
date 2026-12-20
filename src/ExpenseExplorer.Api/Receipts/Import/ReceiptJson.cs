using System.Globalization;
using System.Text.Json;
using System.Text.Json.Nodes;
using ExpenseExplorer.Domain.Receipts;

namespace ExpenseExplorer.Api.Receipts.Import;

/// <summary>A receipt line to write: amounts in złote, <paramref name="Amount"/> before the discount.</summary>
internal sealed record ReceiptJsonLine(
    string Name,
    decimal Quantity,
    decimal UnitPrice,
    decimal Amount,
    decimal Discount,
    string? Category = null,
    string? Description = null);

/// <summary>
/// Writes a receipt in the JSON format that <see cref="JsonReceiptParser"/> reads, so that every import
/// (a photo, an Allegro e-mail) is saved the same way as an imported JSON file. Amounts become grosze;
/// a discount is a discount line after its item. Texts too long for the domain are shortened.
/// </summary>
internal static class ReceiptJson
{
    private static readonly JsonSerializerOptions Indented = new() { WriteIndented = true };

    public static string Write(string store, DateOnly purchaseDate, IEnumerable<ReceiptJsonLine> lines)
    {
        JsonArray body = [];
        decimal total = 0m;
        foreach (ReceiptJsonLine line in lines)
        {
            JsonObject sell = new()
            {
                ["name"] = Shorten(line.Name, ItemName.MaxLength),
                ["quantity"] = line.Quantity.ToString(CultureInfo.InvariantCulture),
                ["price"] = Grosze(line.UnitPrice),
                ["total"] = Grosze(line.Amount),
            };
            if (line.Category is { } category)
            {
                sell["category"] = Shorten(category, CategoryName.MaxLength);
            }

            if (line.Description is { } description)
            {
                sell["description"] = Shorten(description, Description.MaxLength);
            }

            body.Add(new JsonObject { ["sellLine"] = sell });
            if (line.Discount > 0m)
            {
                body.Add(new JsonObject
                {
                    ["discountLine"] = new JsonObject
                    {
                        ["base"] = Grosze(line.Amount),
                        ["value"] = Grosze(line.Discount),
                        ["isDiscount"] = true,
                        ["isPercent"] = false,
                    },
                });
            }

            total += line.Amount - line.Discount;
        }

        body.Add(new JsonObject { ["sumInCurrency"] = new JsonObject { ["fiscalTotal"] = Grosze(total), ["currency"] = "PLN" } });

        JsonObject receipt = new()
        {
            ["store"] = Shorten(store, StoreName.MaxLength),
            ["header"] = new JsonArray(new JsonObject
            {
                ["headerData"] = new JsonObject { ["date"] = purchaseDate.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture) },
            }),
            ["body"] = body,
        };

        return receipt.ToJsonString(Indented);
    }

    private static decimal Grosze(decimal amount) => amount * 100m;

    private static string Shorten(string text, int maxLength) => text.Length <= maxLength ? text : text[..maxLength].TrimEnd();
}
