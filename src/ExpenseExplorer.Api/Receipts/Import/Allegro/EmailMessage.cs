using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;

namespace ExpenseExplorer.Api.Receipts.Import.Allegro;

/// <summary>
/// The parts of an e-mail that matter for an import: its HTML bodies and the date it was sent.
/// Reads the raw message as a mail program saves it (an <c>.eml</c> file, or Gmail's "Show original"),
/// walking nested multipart sections and undoing quoted-printable and base64. Text that has no mail
/// headers is taken as the HTML body itself, so a saved page works too.
/// </summary>
internal sealed partial record EmailMessage(IReadOnlyList<string> HtmlBodies, DateTimeOffset? SentAt)
{
    public static EmailMessage Read(string raw)
    {
        string text = raw.Replace("\r\n", "\n", StringComparison.Ordinal).Replace('\r', '\n').TrimStart('﻿', '\n', ' ', '\t');
        if (!StartsWithHeader(text))
        {
            return new EmailMessage([text], null);
        }

        (Dictionary<string, string> headers, string _) = Split(text);
        List<string> bodies = [];
        CollectHtml(text, bodies);
        return new EmailMessage(bodies, SentAtOf(headers));
    }

    private static bool StartsWithHeader(string text) => HeaderLine().IsMatch(text);

    private static void CollectHtml(string part, List<string> bodies)
    {
        (Dictionary<string, string> headers, string body) = Split(part);
        string contentType = headers.GetValueOrDefault("content-type", "text/plain");
        string mediaType = contentType.Split(';')[0].Trim();

        if (mediaType.StartsWith("multipart/", StringComparison.OrdinalIgnoreCase))
        {
            if (Parameter(contentType, "boundary") is { Length: > 0 } boundary)
            {
                foreach (string section in Sections(body, boundary))
                {
                    CollectHtml(section, bodies);
                }
            }

            return;
        }

        if (string.Equals(mediaType, "text/html", StringComparison.OrdinalIgnoreCase))
        {
            bodies.Add(Decode(body, headers.GetValueOrDefault("content-transfer-encoding", ""), Parameter(contentType, "charset")));
        }
    }

    /// <summary>Headers (names in any case, folded lines joined) and the body after the first empty line.</summary>
    private static (Dictionary<string, string> Headers, string Body) Split(string part)
    {
        int end = part.IndexOf("\n\n", StringComparison.Ordinal);
        string head = end < 0 ? part : part[..end];
        string body = end < 0 ? "" : part[(end + 2)..];

        Dictionary<string, string> headers = new(StringComparer.OrdinalIgnoreCase);
        string? name = null;
        foreach (string line in head.Split('\n'))
        {
            if (line.Length > 0 && (line[0] == ' ' || line[0] == '\t') && name is not null)
            {
                headers[name] += " " + line.Trim();
            }
            else if (line.IndexOf(':', StringComparison.Ordinal) is var colon and > 0)
            {
                name = line[..colon].Trim();
                headers[name] = line[(colon + 1)..].Trim();
            }
        }

        return (headers, body);
    }

    private static IEnumerable<string> Sections(string body, string boundary)
    {
        string delimiter = "--" + boundary;
        StringBuilder? current = null;
        foreach (string line in body.Split('\n'))
        {
            string trimmed = line.TrimEnd();
            if (trimmed == delimiter + "--")
            {
                break;
            }

            if (trimmed == delimiter)
            {
                if (current is not null)
                {
                    yield return current.ToString();
                }

                current = new StringBuilder();
                continue;
            }

            current?.Append(line).Append('\n');
        }

        if (current is not null)
        {
            yield return current.ToString();
        }
    }

    private static string? Parameter(string header, string name) =>
        HeaderParameter().Matches(header)
            .FirstOrDefault(match => string.Equals(match.Groups["name"].Value, name, StringComparison.OrdinalIgnoreCase))
            ?.Groups["value"].Value;

    private static string Decode(string body, string transferEncoding, string? charset)
    {
        Encoding encoding = EncodingOf(charset);
        string transfer = transferEncoding.Trim();
        if (string.Equals(transfer, "quoted-printable", StringComparison.OrdinalIgnoreCase))
        {
            return encoding.GetString(QuotedPrintable(body));
        }

        return string.Equals(transfer, "base64", StringComparison.OrdinalIgnoreCase) && TryBase64(body) is { } bytes
            ? encoding.GetString(bytes)
            : body;
    }

    private static Encoding EncodingOf(string? charset)
    {
        try
        {
            return string.IsNullOrWhiteSpace(charset) ? Encoding.UTF8 : Encoding.GetEncoding(charset.Trim());
        }
        catch (ArgumentException)
        {
            return Encoding.UTF8;
        }
    }

    /// <summary>"=XX" is a byte, "=" at the end of a line joins it with the next one.</summary>
    private static byte[] QuotedPrintable(string body)
    {
        List<byte> bytes = new(body.Length);
        string[] lines = body.Split('\n');
        for (int index = 0; index < lines.Length; index++)
        {
            string line = lines[index];
            bool soft = line.EndsWith('=');
            string content = soft ? line[..^1] : line;
            int position = 0;
            while (position < content.Length)
            {
                char current = content[position];
                if (current == '='
                    && position + 2 < content.Length
                    && byte.TryParse(content.AsSpan(position + 1, 2), NumberStyles.HexNumber, CultureInfo.InvariantCulture, out byte value))
                {
                    bytes.Add(value);
                    position += 3;
                    continue;
                }

                if (current < 0x80)
                {
                    bytes.Add((byte)current);
                }
                else
                {
                    bytes.AddRange(Encoding.UTF8.GetBytes(current.ToString()));
                }

                position++;
            }

            if (!soft && index < lines.Length - 1)
            {
                bytes.Add((byte)'\n');
            }
        }

        return [.. bytes];
    }

    private static byte[]? TryBase64(string body)
    {
        try
        {
            return Convert.FromBase64String(string.Concat(body.Where(c => !char.IsWhiteSpace(c))));
        }
        catch (FormatException)
        {
            return null;
        }
    }

    private static DateTimeOffset? SentAtOf(Dictionary<string, string> headers)
    {
        if (!headers.TryGetValue("date", out string? date))
        {
            return null;
        }

        // "Tue, 1 Dec 2026 20:08:20 +0100 (CET)": the comment and the day name are not needed.
        string cleaned = DateComment().Replace(date, "").Trim();
        cleaned = DayName().Replace(cleaned, "");
        string[] formats = ["d MMM yyyy HH:mm:ss zzz", "d MMM yyyy HH:mm zzz"];
        string normalized = ZoneOffset().Replace(cleaned, "$1:$2");
        return DateTimeOffset.TryParseExact(normalized, formats, CultureInfo.InvariantCulture, DateTimeStyles.AllowWhiteSpaces, out DateTimeOffset sent)
            ? sent
            : null;
    }

    [GeneratedRegex(@"^[A-Za-z][A-Za-z0-9-]*:[ \t]", RegexOptions.None, matchTimeoutMilliseconds: 1000)]
    private static partial Regex HeaderLine();

    [GeneratedRegex(@";\s*(?<name>[A-Za-z*-]+)\s*=\s*(?:""(?<value>[^""]*)""|(?<value>[^;\s]+))", RegexOptions.None, matchTimeoutMilliseconds: 1000)]
    private static partial Regex HeaderParameter();

    [GeneratedRegex(@"\([^)]*\)", RegexOptions.None, matchTimeoutMilliseconds: 1000)]
    private static partial Regex DateComment();

    [GeneratedRegex(@"^[A-Za-z]{3},\s*", RegexOptions.None, matchTimeoutMilliseconds: 1000)]
    private static partial Regex DayName();

    [GeneratedRegex(@"([+-]\d{2})(\d{2})$", RegexOptions.None, matchTimeoutMilliseconds: 1000)]
    private static partial Regex ZoneOffset();
}
