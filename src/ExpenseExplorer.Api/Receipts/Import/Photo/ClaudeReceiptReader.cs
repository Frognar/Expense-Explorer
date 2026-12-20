using System.Globalization;
using System.Text;
using Anthropic;
using Anthropic.Exceptions;
using Anthropic.Models.Beta.Messages;
using Anthropic.Services.Beta;
using ExpenseExplorer.Domain.Common;

namespace ExpenseExplorer.Api.Receipts.Import.Photo;

/// <summary>The "Claude" section of appsettings.</summary>
internal sealed class ClaudeOptions
{
    public const string Section = "Claude";

    /// <summary>Claude API key; without it (and without <c>ANTHROPIC_API_KEY</c>) photos cannot be imported.</summary>
    public string? ApiKey { get; set; }

    public string Model { get; set; } = "claude-opus-5-5";

    /// <summary>A long receipt takes Claude a while to read.</summary>
    public TimeSpan Timeout { get; set; } = TimeSpan.FromMinutes(3);
}

/// <summary>
/// Sends the photo to Claude together with the app's categories and gets back the receipt in a fixed shape
/// (structured output), so the answer always parses. A request Claude declines for policy reasons is
/// retried on the server's default fallback model.
/// </summary>
internal sealed class ClaudeReceiptReader(
    AnthropicClient client,
    ClaudeOptions options,
    ILogger<ClaudeReceiptReader> logger) : IReceiptPhotoReader
{
    private const string Instructions = """
        You read photos of Polish paper receipts ("paragon fiskalny") for a home expense tracker.

        - store: the name people use for the shop or chain ("Auchan", "Castorama", "Media Expert", "Biedronka"),
          not the legal company name printed at the top ("Schiever Polska", "Euro-net", "Jeronimo Martins").
        - purchaseDate: the date of the purchase as yyyy-MM-dd; leave it out when it cannot be read.
        - printedTotal: the total printed after "SUMA PLN"; leave it out when it cannot be read.
        - Amounts are in złote with a decimal point, quantities as printed (pieces, or kilograms for goods sold by weight).

        Read every sold item: its name, quantity, unit price and the line amount exactly as printed.
        - The legally fixed item layout is: NAME, then "quantity x unit price amount VAT-letter"; a long name may wrap.
          Leave out product codes and the VAT letter from the name.
        - Names on receipts are abbreviated and in capitals. Write what the product most likely is, in Polish,
          readable: only the first letter capitalized, except proper nouns and brands (for example
          "MIÓD WIELO" -> "Miód wielokwiatowy", "BUDY WANI" -> "Budyń waniliowy", "KARP PATROS" -> "Karp Patros").
        - A discount line ("OPUST", "RABAT", a negative amount) lowers the item it belongs to: add it to that item's
          discount as a positive number. A discount for the whole receipt that does not name its item goes to the item
          it most likely belongs to (the same VAT letter, a promotion that matches the product); never make a discount
          larger than the item's amount.
        - A bottle or can deposit ("kaucja") is an item of its own.
        - Skip everything that is not an item: VAT summaries, totals, payment, card and loyalty lines.
        - Pick each item's category from the app's categories in the message. Only when none fits, use a new short
          Polish category name.

        Before answering, check that the sum of (amount - discount) over all items equals the printed total ("SUMA PLN").
        If it does not, read the receipt again. List in unreadableLines any item line you still could not read reliably.
        """;

    public async Task<Result<PhotoReading>> ReadAsync(
        byte[] photo,
        string contentType,
        IReadOnlyList<string> categories,
        CancellationToken cancellationToken)
    {
        if (MediaTypeOf(contentType) is not { } mediaType)
        {
            return Fail("Import.NotAnImage", "The file is not a photo.");
        }

        try
        {
            var response = await client.Beta.Messages.Create<PhotoReading>(
                new MessageCreateParams
                {
                    Model = options.Model,
                    MaxTokens = 16000,
                    Betas = ["server-side-fallback-2026-07-01"],
                    Fallbacks = new Default(),
                    System = Instructions,
                    Messages =
                    [
                        new BetaUserMessageParam
                        {
                            Content = new List<BetaContentBlockParam>
                            {
                                new BetaImageBlockParam
                                {
                                    Source = new BetaBase64ImageSource { Data = Convert.ToBase64String(photo), MediaType = mediaType },
                                },
                                new BetaTextBlockParam { Text = CategoriesText(categories) },
                            },
                        },
                    ],
                },
                cancellationToken);

            string? stopReason = response.StopReason?.Raw();
            if (logger.IsEnabled(LogLevel.Information))
            {
                logger.PhotoRead(response.Model.Raw(), response.Usage.InputTokens, response.Usage.OutputTokens, stopReason);
            }

            PhotoReading? reading = stopReason == "end_turn"
                ? response.Content.Select(block => block.Parsed()).OfType<PhotoReading>().FirstOrDefault()
                : null;

            return reading is null
                ? Fail("Import.PhotoNotRead", "The receipt could not be read from the photo.")
                : Result.Success(reading);
        }
        catch (AnthropicApiException exception)
        {
            logger.ClaudeFailed(exception);
            return Fail("Import.PhotoReaderUnavailable", "Reading photos is not available right now.");
        }
        catch (HttpRequestException exception)
        {
            logger.ClaudeFailed(exception);
            return Fail("Import.PhotoReaderUnavailable", "Reading photos is not available right now.");
        }
    }

    private static string CategoriesText(IReadOnlyList<string> categories)
    {
        if (categories.Count == 0)
        {
            return "The app has no categories yet.";
        }

        StringBuilder text = new("The app's categories:\n");
        foreach (string category in categories)
        {
            text.Append(CultureInfo.InvariantCulture, $"- {category}\n");
        }

        return text.ToString();
    }

    private static MediaType? MediaTypeOf(string contentType) =>
        contentType.Split(';')[0].Trim().ToUpperInvariant() switch
        {
            "IMAGE/JPEG" or "IMAGE/JPG" => MediaType.ImageJpeg,
            "IMAGE/PNG" => MediaType.ImagePng,
            "IMAGE/WEBP" => MediaType.ImageWebP,
            "IMAGE/GIF" => MediaType.ImageGif,
            _ => null,
        };

    private static Result<PhotoReading> Fail(string code, string message) =>
        Result.Failure<PhotoReading>(new Error(code, message, Target: "file"));
}

/// <summary>Used when no Claude API key is configured, so the rest of the app works without it.</summary>
internal sealed class MissingReceiptPhotoReader : IReceiptPhotoReader
{
    public Task<Result<PhotoReading>> ReadAsync(
        byte[] photo,
        string contentType,
        IReadOnlyList<string> categories,
        CancellationToken cancellationToken) =>
        Task.FromResult(Result.Failure<PhotoReading>(
            new Error("Import.PhotoReaderUnavailable", "No Claude API key is configured.", Target: "file")));
}

internal static class ReceiptPhotoReaderSetup
{
    /// <summary>The key is <c>Claude:ApiKey</c>, or the usual <c>ANTHROPIC_API_KEY</c> environment variable.</summary>
    public static void AddReceiptPhotoReader(this WebApplicationBuilder builder)
    {
        ClaudeOptions options = builder.Configuration.GetSection(ClaudeOptions.Section).Get<ClaudeOptions>() ?? new ClaudeOptions();
        options.ApiKey = string.IsNullOrWhiteSpace(options.ApiKey) ? builder.Configuration["ANTHROPIC_API_KEY"] : options.ApiKey;
        if (string.IsNullOrWhiteSpace(options.ApiKey))
        {
            builder.Services.AddSingleton<IReceiptPhotoReader, MissingReceiptPhotoReader>();
            return;
        }

        builder.Services.AddSingleton(options);
        builder.Services.AddSingleton(_ => new AnthropicClient { ApiKey = options.ApiKey, Timeout = options.Timeout });
        builder.Services.AddSingleton<IReceiptPhotoReader, ClaudeReceiptReader>();
    }
}
