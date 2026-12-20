using System.Net;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using ExpenseExplorer.Api.Receipts.Import.Photo;
using ExpenseExplorer.Contracts.Receipts;
using ExpenseExplorer.Domain.Common;

namespace ExpenseExplorer.Api.Tests;

public class PhotoImportApiTests(ApiFixture api)
{
    private const string Import = "/api/v1/receipts/import/photo";

    /// <summary>What Claude read from a photo of an Auchan receipt: 16 items and a 24.00 discount on the toy car.</summary>
    private static readonly string AuchanReading = File.ReadAllText(
        Path.Combine(AppContext.BaseDirectory, "Import", "auchan-2026-09-19.reading.json"));

    [Fact]
    public async Task Photo_of_a_receipt_is_imported_as_read_with_its_categories()
    {
        HttpResponseMessage response = await Upload(api.Editor, AuchanReading);
        PhotoImportResponse imported = await response.Read<PhotoImportResponse>();

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        Assert.Equal("Auchan", imported.Receipt.Store);
        Assert.Equal(new DateOnly(2026, 9, 19), imported.Receipt.PurchaseDate);
        Assert.True(imported.PurchaseDateFound);
        Assert.Equal(16, imported.Receipt.Items.Count);
        Assert.Equal(273.10m, imported.Receipt.Total);
        Assert.Equal(273.10m, imported.PrintedTotal);
        Assert.Empty(imported.SkippedLines);
        ReceiptItemResponse car = Assert.Single(imported.Receipt.Items, item => item.Item == "Pojazd zdalnie sterowany");
        Assert.Equal("Zabawki", car.Category);
        Assert.Equal(24.00m, car.Discount);
        Assert.Equal(1.388m, Assert.Single(imported.Receipt.Items, item => item.Item == "Karp Patros").Quantity);
    }

    [Fact]
    public async Task Date_after_today_is_not_trusted_and_today_is_used()
    {
        PhotoReading reading = Reading() with { PurchaseDate = "2026-10-01" };

        PhotoImportResponse imported = await (await Upload(api.Editor, reading)).Read<PhotoImportResponse>();

        Assert.False(imported.PurchaseDateFound);
        Assert.Equal(ApiFixture.Today, imported.Receipt.PurchaseDate);
    }

    [Fact]
    public async Task Unreadable_lines_and_a_missing_store_are_reported_but_the_rest_is_imported()
    {
        PhotoReading reading = Reading() with { Store = " ", PrintedTotal = null, UnreadableLines = ["CHIPSY ??? 4 x8,99"] };

        PhotoImportResponse imported = await (await Upload(api.Editor, reading)).Read<PhotoImportResponse>();

        Assert.Equal(PhotoReceiptJson.UnknownStore, imported.Receipt.Store);
        Assert.Null(imported.PrintedTotal);
        Assert.Equal(["CHIPSY ??? 4 x8,99"], imported.SkippedLines);
    }

    [Fact]
    public async Task Photo_without_receipt_lines_is_refused()
    {
        HttpResponseMessage response = await Upload(api.Editor, Reading() with { Lines = [] });

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        Assert.Contains("Import.NothingRead", (await response.ErrorCodes())["file"]);
    }

    [Fact]
    public async Task Reader_cannot_import_a_photo()
    {
        HttpResponseMessage response = await Upload(api.Reader, AuchanReading);

        Assert.Equal(HttpStatusCode.Forbidden, response.StatusCode);
    }

    [Fact]
    public void Reading_is_written_in_the_json_import_format_with_discounts_and_categories()
    {
        (string json, bool dateFound) = PhotoReceiptJson.Write(Reading(), ApiFixture.Today);

        using JsonDocument document = JsonDocument.Parse(json);
        JsonElement root = document.RootElement;
        JsonElement[] body = [.. root.GetProperty("body").EnumerateArray()];
        Assert.True(dateFound);
        Assert.Equal("Auchan", root.GetProperty("store").GetString());
        Assert.Equal("2026-09-19", root.GetProperty("header")[0].GetProperty("headerData").GetProperty("date").GetString());
        Assert.Equal("Zabawki", body[0].GetProperty("sellLine").GetProperty("category").GetString());
        Assert.Equal(7999m, body[0].GetProperty("sellLine").GetProperty("total").GetDecimal());
        Assert.Equal(2400m, body[1].GetProperty("discountLine").GetProperty("value").GetDecimal());
        Assert.Equal(27310m, body[^1].GetProperty("sumInCurrency").GetProperty("fiscalTotal").GetDecimal());
    }

    [Fact]
    public void Missing_date_becomes_today()
    {
        (string json, bool dateFound) = PhotoReceiptJson.Write(Reading() with { PurchaseDate = null }, ApiFixture.Today);

        Assert.False(dateFound);
        Assert.Contains("\"2026-09-29\"", json, StringComparison.Ordinal);
    }

    private static PhotoReading Reading() =>
        JsonSerializer.Deserialize<PhotoReading>(AuchanReading, JsonSerializerOptions.Web)!;

    private static Task<HttpResponseMessage> Upload(HttpClient client, PhotoReading reading) =>
        Upload(client, JsonSerializer.Serialize(reading, JsonSerializerOptions.Web));

    private static async Task<HttpResponseMessage> Upload(HttpClient client, string reading)
    {
        using MultipartFormDataContent form = new();
        using ByteArrayContent file = new(Encoding.UTF8.GetBytes(reading));
        file.Headers.ContentType = new MediaTypeHeaderValue("image/jpeg");
        form.Add(file, "file", "paragon.jpg");
        return await client.PostAsync(new Uri(Import, UriKind.Relative), form, TestContext.Current.CancellationToken);
    }
}

/// <summary>Stands in for Claude: the uploaded "photo" is what Claude would have read from it.</summary>
internal sealed class UploadedPhotoReading : IReceiptPhotoReader
{
    public Task<Result<PhotoReading>> ReadAsync(
        byte[] photo,
        string contentType,
        IReadOnlyList<string> categories,
        CancellationToken cancellationToken) =>
        Task.FromResult(Result.Success(JsonSerializer.Deserialize<PhotoReading>(photo, JsonSerializerOptions.Web)!));
}
