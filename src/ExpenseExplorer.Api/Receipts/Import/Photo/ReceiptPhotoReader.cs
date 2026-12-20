using ExpenseExplorer.Domain.Common;

namespace ExpenseExplorer.Api.Receipts.Import.Photo;

/// <summary>Reads a photo of a paper receipt into its store, date and lines.</summary>
internal interface IReceiptPhotoReader
{
    /// <summary>Reads the photo; <c>categories</c> are those already used in the app, for the reader to pick from.</summary>
    Task<Result<PhotoReading>> ReadAsync(
        byte[] photo,
        string contentType,
        IReadOnlyList<string> categories,
        CancellationToken cancellationToken);
}

/// <summary>
/// What was read from a receipt photo. Also the shape Claude answers in (structured output); the SDK builds
/// the JSON schema from the properties but not from these comments, so what each field means is in the prompt.
/// </summary>
internal sealed record PhotoReading
{
    /// <summary>The name people use for the store or chain (for example "Auchan", "Castorama", "Media Expert"), not the legal company name.</summary>
    public string Store { get; init; } = "";

    /// <summary>Date of the purchase as yyyy-MM-dd, or null when it cannot be read.</summary>
    public string? PurchaseDate { get; init; }

    public IReadOnlyList<PhotoReadingLine> Lines { get; init; } = [];

    /// <summary>The total printed after "SUMA PLN", or null when it cannot be read.</summary>
    public decimal? PrintedTotal { get; init; }

    /// <summary>Item lines that could not be read reliably, as printed. Empty when everything was read.</summary>
    public IReadOnlyList<string> UnreadableLines { get; init; } = [];
}

/// <summary>One item of the receipt, amounts in złote.</summary>
internal sealed record PhotoReadingLine
{
    /// <summary>Readable product name in Polish: abbreviations expanded, only the first letter capitalized, except proper nouns and brands.</summary>
    public string Name { get; init; } = "";

    /// <summary>One of the app's categories; a new short Polish category only when none fits.</summary>
    public string Category { get; init; } = "";

    /// <summary>Quantity as printed: pieces, or kilograms for goods sold by weight.</summary>
    public decimal Quantity { get; init; }

    /// <summary>Unit price as printed.</summary>
    public decimal UnitPrice { get; init; }

    /// <summary>The line amount as printed, before any discount.</summary>
    public decimal Amount { get; init; }

    /// <summary>Total of the discounts that lower this item, as a positive number; 0 when none.</summary>
    public decimal Discount { get; init; }
}
