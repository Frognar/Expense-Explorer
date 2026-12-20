using System.Globalization;
using ExpenseExplorer.Application.Receipts;
using ExpenseExplorer.Domain.Common;

namespace ExpenseExplorer.Api.Receipts.Import.Photo;

/// <summary>A receipt read from a photo, with what to check against the paper.</summary>
internal sealed record PhotoReceipt(
    ImportReceipt Receipt,
    decimal? PrintedTotal,
    bool PurchaseDateFound,
    IReadOnlyList<string> SkippedLines);

/// <summary>
/// Turns what was read from a photo into the JSON import format and reads it back with
/// <see cref="JsonReceiptParser"/>, so a photo is saved exactly like an imported JSON file.
/// </summary>
internal static class PhotoReceiptJson
{
    public const string UnknownStore = "Nieznany sklep";

    /// <summary>A missing date, or one after today (misread), becomes today.</summary>
    public static (string Json, bool PurchaseDateFound) Write(PhotoReading reading, DateOnly today)
    {
        DateOnly? read = DateOnly.TryParseExact(reading.PurchaseDate, "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out DateOnly date)
            ? date
            : null;
        bool found = read is { } day && day <= today;

        string json = ReceiptJson.Write(
            string.IsNullOrWhiteSpace(reading.Store) ? UnknownStore : reading.Store.Trim(),
            found ? read!.Value : today,
            reading.Lines.Select(line => new ReceiptJsonLine(
                line.Name,
                line.Quantity,
                line.UnitPrice,
                line.Amount,
                Math.Abs(line.Discount),
                string.IsNullOrWhiteSpace(line.Category) ? null : line.Category.Trim())));
        return (json, found);
    }

    public static Result<PhotoReceipt> Parse(string json, PhotoReading reading, bool purchaseDateFound, DateOnly today, TimeZoneInfo timeZone) =>
        reading.Lines.Count == 0
            ? Result.Failure<PhotoReceipt>(new Error("Import.NothingRead", "No receipt lines were read from the photo.", Target: "file"))
            : JsonReceiptParser.Parse(json, today, timeZone)
                .Map(receipt => new PhotoReceipt(receipt, reading.PrintedTotal, purchaseDateFound, reading.UnreadableLines));
}
