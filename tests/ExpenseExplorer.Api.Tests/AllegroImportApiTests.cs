using System.Net;
using System.Net.Http.Headers;
using System.Text;
using ExpenseExplorer.Api.Receipts.Import.Allegro;
using ExpenseExplorer.Application.Receipts;
using ExpenseExplorer.Contracts.Receipts;
using ExpenseExplorer.Domain.Common;

namespace ExpenseExplorer.Api.Tests;

public class AllegroImportApiTests(ApiFixture api)
{
    private const string Import = "/api/v1/receipts/import/allegro";

    private static readonly TimeZoneInfo Warsaw = TimeZoneInfo.FindSystemTimeZoneById("Europe/Warsaw");

    /// <summary>
    /// A real "Kupiłeś i zapłaciłeś" e-mail saved as .eml, with the buyer's details replaced: a multipart
    /// message whose HTML is quoted-printable UTF-8 and carries the order as schema.org JSON-LD.
    /// </summary>
    private static readonly string Email = File.ReadAllText(
        Path.Combine(AppContext.BaseDirectory, "Import", "allegro-2026-09-28.eml"));

    [Fact]
    public async Task Allegro_email_is_imported_with_products_quantities_and_prices()
    {
        HttpResponseMessage response = await Upload(api.Editor, Email);
        ReceiptResponse receipt = await response.Read<ReceiptResponse>();

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        Assert.Equal("Allegro", receipt.Store);
        Assert.Equal(new DateOnly(2026, 9, 28), receipt.PurchaseDate);
        Assert.Equal(
            [
                ("Słonecznik Łuskany 1kg Naturalny Wysoka Jakość Świeży Promienie Słońca", 3m, 26.97m),
                ("Śliwki Suszone 1kg Bez Pestek Śliwka Suszona Wysoka Jakość", 1m, 24.99m),
                ("DAKTYLE 1kg Daktyle Suszone Bez Pestek Wysoka Jakość BEZ KONSERWANTÓW", 1m, 15.59m),
                ("Pasta z Orzechów Ziemnych 1kg Peanut Butter Smooth Orzechy Ziemne 100%", 1m, 24.19m),
                ("Polskie Pestki Dyni Łuskane 1kg Naturalne Świeże Wysoka Jakość", 1m, 29.39m),
                ("Sezam Biały 1kg Łuskany Naturalny Ziarno Wysoka Jakość", 1m, 17.39m),
                ("TAHINI Pasta Sezamowa 100% Bez Dodatków i Konserwantów 500 g", 1m, 20.29m),
            ],
            receipt.Items.Select(item => (item.Item, item.Quantity, item.Amount)));
        Assert.All(receipt.Items, item => Assert.Equal("POL-ENSA Sp. Z o.o.", item.Description));
        Assert.Equal(158.81m, receipt.Total);
    }

    [Fact]
    public void Delivery_paid_on_top_of_the_products_becomes_a_line_of_its_own()
    {
        ImportReceipt receipt = Parse(Script(Order("Sklep A", "41.48", ("Kabel USB", "15.50", "2"), ("Ładowarka", "0.99", "1"))));

        Assert.Equal(
            [("Kabel USB", 2m, 31.00m, 0m), ("Ładowarka", 1m, 0.99m, 0m), ("Dostawa", 1m, 9.49m, 0m)],
            receipt.Purchases.Select(p => (p.Item.Value, p.Price.Quantity.Value, p.Price.Amount.Value, p.Price.Discount.Value)));
        Assert.All(receipt.Purchases, purchase => Assert.Equal("Inne", purchase.Category.Value));
    }

    [Fact]
    public void Coupon_is_spread_over_the_products_as_a_discount()
    {
        ImportReceipt receipt = Parse(Script(Order("Sklep A", "20.00", ("Etui", "15.00", "1"), ("Folia", "10.00", "1"))));

        Assert.Equal(
            [("Etui", 15.00m, 3.00m), ("Folia", 10.00m, 2.00m)],
            receipt.Purchases.Select(p => (p.Item.Value, p.Price.Amount.Value, p.Price.Discount.Value)));
    }

    [Fact]
    public void Cart_from_two_sellers_becomes_one_receipt_with_the_seller_in_the_description()
    {
        string html = $"""
            <html><head><script type="application/ld+json">
            [{Order("Ben &amp; Syn", "10.00", ("Kubek", "10.00", "1"))}, {Order("Sklep B", "5.00", ("Łyżka", "5.00", "1"))}]
            </script></head></html>
            """;

        ImportReceipt receipt = Parse(html);

        Assert.Equal(
            [("Kubek", "Ben & Syn"), ("Łyżka", "Sklep B")],
            receipt.Purchases.Select(p => (p.Item.Value, p.Description?.Value)));
    }

    [Fact]
    public void Email_date_is_used_when_the_order_has_none()
    {
        string html = Script(Order("Sklep", "5.00", ("Łyżka", "5.00", "1")))
            .Replace("\"orderDate\": \"28.9.2026, 20:07\",", "", StringComparison.Ordinal);
        string email = "Date: Sun, 27 Sep 2026 23:30:00 +0000\r\n"
            + "Content-Type: text/html; charset=UTF-8\r\n"
            + "Content-Transfer-Encoding: base64\r\n\r\n"
            + Convert.ToBase64String(Encoding.UTF8.GetBytes(html), Base64FormattingOptions.InsertLineBreaks);

        ImportReceipt receipt = Parse(email);

        Assert.Equal(new DateOnly(2026, 9, 28), receipt.PurchaseDate.Value);
        Assert.Equal("Łyżka", Assert.Single(receipt.Purchases).Item.Value);
    }

    [Fact]
    public async Task Email_without_an_order_is_refused()
    {
        HttpResponseMessage response = await Upload(api.Editor, "Subject: Hello\r\nContent-Type: text/html\r\n\r\n<p>Cześć!</p>");

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        Assert.Contains("Import.NotAllegroOrder", (await response.ErrorCodes())["file"]);
    }

    [Fact]
    public async Task Reader_cannot_import_an_email()
    {
        HttpResponseMessage response = await Upload(api.Reader, Email);

        Assert.Equal(HttpStatusCode.Forbidden, response.StatusCode);
    }

    private static ImportReceipt Parse(string email)
    {
        Result<ImportReceipt> result = AllegroOrderParser.Parse(email, ApiFixture.Today, Warsaw);
        Assert.True(result.IsSuccess, string.Join(", ", result.Errors.Select(error => error.Code)));
        return result.Match(receipt => receipt, _ => null!);
    }

    private static string Order(string seller, string paid, params (string Name, string Price, string Quantity)[] products) => $$"""
        {
          "@context": "http://schema.org",
          "@type": "Order",
          "seller": { "@type": "Organization", "name": "{{seller}}" },
          "price": "{{paid}}",
          "priceCurrency": "PLN",
          "orderDate": "28.9.2026, 20:07",
          "acceptedOffer": [{{string.Join(",", products.Select(product => $$"""
            {
              "@type": "Offer",
              "itemOffered": { "@type": "Product", "name": "{{product.Name}}" },
              "price": "{{product.Price}}",
              "eligibleQuantity": { "@type": "QuantitativeValue", "value": "{{product.Quantity}}" }
            }
            """))}}]
        }
        """;

    private static string Script(string json) => $"""<html><script type="application/ld+json">{json}</script></html>""";

    private static async Task<HttpResponseMessage> Upload(HttpClient client, string email)
    {
        using MultipartFormDataContent form = new();
        using ByteArrayContent file = new(Encoding.UTF8.GetBytes(email));
        file.Headers.ContentType = new MediaTypeHeaderValue("message/rfc822");
        form.Add(file, "file", "zakup.eml");
        return await client.PostAsync(new Uri(Import, UriKind.Relative), form, TestContext.Current.CancellationToken);
    }
}
