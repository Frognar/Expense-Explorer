using System.Globalization;
using System.Net;
using System.Text.Json;
using System.Text.RegularExpressions;
using ExpenseExplorer.Application.Receipts;
using ExpenseExplorer.Domain.Common;
using ExpenseExplorer.Domain.Receipts;

namespace ExpenseExplorer.Api.Receipts.Import.Allegro;

/// <summary>
/// Reads the Allegro e-mail sent after a purchase ("Kupiłeś i zapłaciłeś"). The e-mail carries a
/// schema.org <c>Order</c> in a JSON-LD script for mail programs; it is steadier than the visible
/// layout, so it is the only part read. Each order gives its products with unit price and quantity,
/// the seller and the amount paid. When the amount paid is more than the products (delivery), the
/// rest becomes a "Dostawa" line; when it is less (a coupon), the difference is spread over the
/// products as a discount. A cart from several sellers becomes one receipt, since it was one payment.
/// </summary>
internal static partial class AllegroOrderParser
{
    public const string Store = "Allegro";
    public const string DefaultCategory = "Inne";
    public const string DeliveryItem = "Dostawa";

    private static readonly CultureInfo Polish = new("pl-PL");

    public static Result<ImportReceipt> Parse(string email, DateOnly today, TimeZoneInfo timeZone)
    {
        if (string.IsNullOrWhiteSpace(email))
        {
            return Fail<ImportReceipt>("Import.EmptyFile", "The e-mail is empty.");
        }

        EmailMessage message = EmailMessage.Read(email);
        List<JsonElement> orders = [];
        foreach (string html in message.HtmlBodies)
        {
            orders.AddRange(OrdersIn(html));
        }

        if (orders.Count == 0)
        {
            return Fail<ImportReceipt>("Import.NotAllegroOrder", "The e-mail has no Allegro order in it.");
        }

        return ResultCombine.Combine(
            StoreName.Create(Store),
            PurchaseDateOf(orders, message.SentAt, timeZone).Bind(date => PurchaseDate.Create(date, today).ForTarget("file")),
            ResultCombine.Sequence(orders.Select(LinesOf))
                .Bind(lines => lines.SelectMany(line => line).ToList() is { Count: > 0 } all
                    ? Result.Success<IReadOnlyList<Line>>(all)
                    : Fail<IReadOnlyList<Line>>("Import.NoItems", "The order has no products."))
                .Bind(ToPurchases),
            (store, date, purchases) => new ImportReceipt(store, date, purchases));
    }

    private sealed record Line(string Name, decimal Quantity, decimal Amount, decimal Discount, string? Seller);

    /// <summary>Every schema.org Order in the JSON-LD scripts of the page; a script that is not JSON is skipped.</summary>
    private static IEnumerable<JsonElement> OrdersIn(string html)
    {
        foreach (Match script in JsonLdScript().Matches(html))
        {
            JsonElement root;
            try
            {
                using JsonDocument document = JsonDocument.Parse(script.Groups["json"].Value);
                root = document.RootElement.Clone();
            }
            catch (JsonException)
            {
                continue;
            }

            IEnumerable<JsonElement> candidates = root.ValueKind == JsonValueKind.Array ? root.EnumerateArray() : [root];
            foreach (JsonElement order in candidates.Where(IsOrder))
            {
                yield return order;
            }
        }
    }

    private static bool IsOrder(JsonElement candidate) =>
        string.Equals(Text(candidate, "@type"), "Order", StringComparison.OrdinalIgnoreCase);

    /// <summary>The order date ("1.12.2026, 20:07") is already in Polish time; the mail's own date is the fallback.</summary>
    private static Result<DateOnly> PurchaseDateOf(IEnumerable<JsonElement> orders, DateTimeOffset? sentAt, TimeZoneInfo timeZone)
    {
        DateOnly[] dates = [.. orders
            .Select(order => OrderDate().Match(Text(order, "orderDate") ?? ""))
            .Where(match => match.Success)
            .Select(match => DateOnly.TryParseExact(match.Value, "d.M.yyyy", CultureInfo.InvariantCulture, DateTimeStyles.None, out DateOnly date) ? date : (DateOnly?)null)
            .OfType<DateOnly>()];

        if (dates.Length > 0)
        {
            return Result.Success(dates.Min());
        }

        return sentAt is { } sent
            ? Result.Success(DateOnly.FromDateTime(TimeZoneInfo.ConvertTime(sent, timeZone).DateTime))
            : Fail<DateOnly>("Import.MissingDate", "The e-mail does not say when the purchase was made.");
    }

    private static Result<IReadOnlyList<Line>> LinesOf(JsonElement order)
    {
        string? seller = Property(order, "seller") is { } organization ? Clean(Text(organization, "name")) : null;
        JsonElement[] offers = Property(order, "acceptedOffer") switch
        {
            { ValueKind: JsonValueKind.Array } array => [.. array.EnumerateArray()],
            { ValueKind: JsonValueKind.Object } single => [single],
            _ => [],
        };

        Result<IReadOnlyList<Line>> products = ResultCombine.Sequence(offers.Select(offer => ProductLine(offer, seller)));
        if (!products.IsSuccess || Property(order, "price") is null)
        {
            return products;
        }

        return ResultCombine.Combine(
            products,
            AmountOf(order, "price"),
            (lines, paid) => (lines, paid))
            .Bind(parts => Settle(parts.lines, parts.paid, seller));
    }

    private static Result<Line> ProductLine(JsonElement offer, string? seller)
    {
        string name = Clean(Property(offer, "itemOffered") is { } product ? Text(product, "name") : null) ?? "";
        return ResultCombine.Combine(
                AmountOf(offer, "price"),
                QuantityOf(offer),
                (price, quantity) => (price, quantity))
            .Map(parts => new Line(
                Shorten(name, ItemName.MaxLength),
                parts.quantity,
                decimal.Round(parts.price * parts.quantity, Money.MaxDecimalPlaces, MidpointRounding.AwayFromZero),
                0m,
                seller));
    }

    /// <summary>Makes the lines add up to what was paid: delivery is added, a coupon lowers the products.</summary>
    private static Result<IReadOnlyList<Line>> Settle(IReadOnlyList<Line> lines, decimal paid, string? seller)
    {
        decimal products = lines.Sum(line => line.Amount);
        if (paid > products)
        {
            return Result.Success<IReadOnlyList<Line>>([.. lines, new Line(DeliveryItem, 1m, paid - products, 0m, seller)]);
        }

        if (paid < products)
        {
            IReadOnlyList<decimal> shares = Proportional.Split(products - paid, [.. lines.Select(line => line.Amount)]);
            return Result.Success<IReadOnlyList<Line>>([.. lines.Select((line, index) => line with { Discount = shares[index] })]);
        }

        return Result.Success(lines);
    }

    private static Result<IReadOnlyList<Purchase>> ToPurchases(IReadOnlyList<Line> lines) =>
        ResultCombine.Sequence(lines.Select(ToPurchase)).ForTarget("file");

    private static Result<Purchase> ToPurchase(Line line) =>
        ResultCombine.Combine(
            ItemName.Create(line.Name),
            CategoryName.Create(DefaultCategory),
            Domain.Receipts.Quantity.Create(line.Quantity)
                .Bind(quantity => ResultCombine.Combine(
                    Money.Create(line.Amount),
                    Money.Create(line.Discount),
                    (amount, discount) => (amount, discount))
                    .Bind(money => LinePrice.Create(quantity, money.amount, money.discount))),
            Description.CreateOptional(line.Seller is null ? null : Shorten(line.Seller, Description.MaxLength)),
            (item, category, price, seller) => new Purchase(item, category, price, seller));

    private static Result<decimal> QuantityOf(JsonElement offer)
    {
        JsonElement? value = Property(offer, "eligibleQuantity") is { } quantity ? Property(quantity, "value") : null;
        return value switch
        {
            null => Result.Success(1m),
            { ValueKind: JsonValueKind.Number } number when number.TryGetDecimal(out decimal count) && count > 0m => Result.Success(count),
            { ValueKind: JsonValueKind.String } text when TryDecimal(text.GetString(), out decimal count) && count > 0m => Result.Success(count),
            _ => Fail<decimal>("Import.InvalidQuantity", "A product has an invalid quantity."),
        };
    }

    /// <summary>Allegro writes amounts as strings in złote ("8.99").</summary>
    private static Result<decimal> AmountOf(JsonElement element, string name) =>
        Property(element, name) switch
        {
            { ValueKind: JsonValueKind.Number } number when number.TryGetDecimal(out decimal amount) && amount >= 0m => Result.Success(amount),
            { ValueKind: JsonValueKind.String } text when TryDecimal(text.GetString(), out decimal amount) && amount >= 0m => Result.Success(amount),
            _ => Fail<decimal>("Import.InvalidAmount", $"'{name}' is not a valid amount."),
        };

    private static bool TryDecimal(string? text, out decimal value)
    {
        string trimmed = (text ?? "").Trim().Replace(" ", "", StringComparison.Ordinal).Replace(" ", "", StringComparison.Ordinal);
        return decimal.TryParse(trimmed, NumberStyles.Number, CultureInfo.InvariantCulture, out value)
            || decimal.TryParse(trimmed, NumberStyles.Number, Polish, out value);
    }

    /// <summary>The script sits in HTML, so names come with entities such as "&amp;amp;"; spaces are collapsed.</summary>
    private static string? Clean(string? text)
    {
        if (text is null)
        {
            return null;
        }

        string clean = string.Join(' ', WebUtility.HtmlDecode(text).Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries));
        return clean.Length > 0 ? clean : null;
    }

    private static string Shorten(string text, int maxLength) => text.Length <= maxLength ? text : text[..maxLength].TrimEnd();

    private static JsonElement? Property(JsonElement element, string name) =>
        element.ValueKind == JsonValueKind.Object && element.TryGetProperty(name, out JsonElement value) ? value : null;

    private static string? Text(JsonElement element, string name) =>
        Property(element, name) is { ValueKind: JsonValueKind.String } text ? text.GetString() : null;

    private static Result<T> Fail<T>(string code, string message) =>
        Result.Failure<T>(new Error(code, message, Target: "file"));

    [GeneratedRegex(@"<script[^>]*type\s*=\s*[""']?application/ld\+json[""']?[^>]*>(?<json>.*?)</script>", RegexOptions.IgnoreCase | RegexOptions.Singleline, matchTimeoutMilliseconds: 1000)]
    private static partial Regex JsonLdScript();

    [GeneratedRegex(@"\d{1,2}\.\d{1,2}\.\d{4}", RegexOptions.None, matchTimeoutMilliseconds: 1000)]
    private static partial Regex OrderDate();
}
