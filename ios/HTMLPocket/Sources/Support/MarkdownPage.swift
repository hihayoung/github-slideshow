import Foundation
import Markdown

/// Shows Markdown files as pages: the text is turned into HTML with swift-markdown and
/// written to a hidden file beside the .md, so relative images and links still resolve.
/// Hidden files are skipped when the library lists pages, so the copy never shows up.
enum MarkdownPage {
    private static let suffix = ".pocket.html"

    static func renderedURL(for markdown: URL) -> URL {
        markdown.deletingLastPathComponent().appendingPathComponent("." + markdown.lastPathComponent + suffix)
    }

    /// The .md file a rendered page came from, or nil for any other URL.
    static func sourceURL(forRendered url: URL) -> URL? {
        let name = url.lastPathComponent
        guard name.hasPrefix("."), name.hasSuffix(suffix) else { return nil }
        let original = String(name.dropFirst().dropLast(suffix.count))
        return url.deletingLastPathComponent().appendingPathComponent(original)
    }

    /// Renders the file again on every load, so an edited or reloaded file is always current.
    static func render(_ markdown: URL) throws -> URL {
        let data = try Data(contentsOf: markdown)
        let text = String(decoding: data, as: UTF8.self)
        let body = HTMLFormatter.format(text)
        let html = """
        <!DOCTYPE html>
        <html><head><meta charset="utf-8">
        <meta name="viewport" content="width=device-width,initial-scale=1">
        <title>\(escape(markdown.lastPathComponent))</title>
        <style>\(css)</style>
        </head><body><article>
        \(body)
        </article></body></html>
        """
        let out = renderedURL(for: markdown)
        try html.write(to: out, atomically: true, encoding: .utf8)
        return out
    }

    private static func escape(_ s: String) -> String {
        s.replacingOccurrences(of: "&", with: "&amp;")
            .replacingOccurrences(of: "<", with: "&lt;")
            .replacingOccurrences(of: ">", with: "&gt;")
    }

    /// A plain reading style that follows the system's light or dark appearance.
    private static let css = """
    :root{color-scheme:light dark;--fg:#1d1d1f;--muted:#6e6e73;--line:#d2d2d7;--code:#f2f2f7;--link:#c8106f}
    @media (prefers-color-scheme:dark){:root{--fg:#f5f5f7;--muted:#a1a1a6;--line:#3a3a3c;--code:#1c1c1e;--link:#ff5aa8}}
    body{margin:0;font:17px/1.6 -apple-system,system-ui,sans-serif;color:var(--fg);-webkit-text-size-adjust:100%}
    article{max-width:760px;margin:0 auto;padding:20px 20px 48px;overflow-wrap:break-word}
    h1,h2,h3,h4{line-height:1.25;margin:1.4em 0 .5em}
    h1{font-size:1.9em;margin-top:.4em}h2{font-size:1.45em;border-bottom:1px solid var(--line);padding-bottom:.25em}
    a{color:var(--link)}
    img{max-width:100%;height:auto}
    code{font:0.88em ui-monospace,Menlo,monospace;background:var(--code);padding:.15em .35em;border-radius:5px}
    pre{background:var(--code);padding:14px 16px;border-radius:10px;overflow-x:auto}
    pre code{background:none;padding:0}
    blockquote{margin:1em 0;padding:0 1em;color:var(--muted);border-left:4px solid var(--line)}
    table{border-collapse:collapse;display:block;overflow-x:auto}
    th,td{border:1px solid var(--line);padding:6px 12px}th{background:var(--code)}
    hr{border:0;border-top:1px solid var(--line);margin:2em 0}
    li+li{margin-top:.25em}
    li>p{margin:0}
    li:has(>input[type=checkbox]){list-style:none}
    li>input[type=checkbox]{margin:0 .5em 0 -1.4em;vertical-align:-.1em}
    li>input[type=checkbox]+p{display:inline}
    """
}
