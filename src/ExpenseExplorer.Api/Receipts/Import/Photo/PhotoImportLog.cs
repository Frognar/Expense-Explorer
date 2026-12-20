namespace ExpenseExplorer.Api.Receipts.Import.Photo;

internal static partial class PhotoImportLog
{
    /// <summary>Tokens show what a photo cost; the stop reason shows why one was not read.</summary>
    [LoggerMessage(Level = LogLevel.Information, Message = "Claude ({Model}) read a receipt photo: {InputTokens} input and {OutputTokens} output tokens, stop reason {StopReason}")]
    public static partial void PhotoRead(this ILogger logger, string model, long inputTokens, long outputTokens, string? stopReason);

    /// <summary>The receipt as written for the import helps to see why it was imported wrong.</summary>
    [LoggerMessage(Level = LogLevel.Information, Message = "Receipt read from a photo: {Json}")]
    public static partial void ReceiptRead(this ILogger logger, string json);

    [LoggerMessage(Level = LogLevel.Error, Message = "Claude could not read the photo")]
    public static partial void ClaudeFailed(this ILogger logger, Exception exception);
}
