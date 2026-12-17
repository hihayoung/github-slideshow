import SwiftUI

/// Colours HTML source line by line. A small state machine carries comments and
/// tags that span several lines. Matches of `query` are marked on top.
enum SyntaxHighlighter {
    enum Kind {
        case text, tag, attrName, attrValue, comment

        var color: Color {
            switch self {
            case .text: .primary
            // Muted, low-glare colours that stay readable in light and dark.
            case .tag: Color("CodeTag")
            case .attrName: Color("CodeAttr")
            case .attrValue: Color("CodeValue")
            case .comment: Color("CodeComment")
            }
        }
    }

    private enum State {
        case text, comment, tagName, tagBody, valueStart, quoted(Character), unquoted
    }

    static func highlight(_ source: String, query: String) -> (lines: [AttributedString], matchLines: [Int]) {
        var state = State.text
        var lines: [AttributedString] = []
        var matchLines: [Int] = []

        for (number, line) in source.components(separatedBy: "\n").enumerated() {
            var out = AttributedString()
            var buffer = ""
            var kind = Kind.text

            func flush() {
                guard !buffer.isEmpty else { return }
                var part = AttributedString(buffer)
                part.foregroundColor = kind.color
                out += part
                buffer = ""
            }
            func emit(_ text: String, _ newKind: Kind) {
                if newKind != kind { flush(); kind = newKind }
                buffer += text
            }

            let chars = Array(line)
            func starts(_ s: String, at i: Int) -> Bool {
                let p = Array(s)
                return i + p.count <= chars.count && Array(chars[i..<i + p.count]) == p
            }

            var i = 0
            while i < chars.count {
                let c = chars[i]
                switch state {
                case .text:
                    if starts("<!--", at: i) {
                        emit("<!--", .comment); state = .comment; i += 4; continue
                    }
                    if c == "<", i + 1 < chars.count, chars[i + 1].isLetter || chars[i + 1] == "/" || chars[i + 1] == "!" {
                        emit("<", .tag); state = .tagName
                    } else {
                        emit(String(c), .text)
                    }
                case .comment:
                    if starts("-->", at: i) {
                        emit("-->", .comment); state = .text; i += 3; continue
                    }
                    emit(String(c), .comment)
                case .tagName:
                    if c == ">" { emit(">", .tag); state = .text }
                    else if c.isWhitespace { emit(String(c), .text); state = .tagBody }
                    else { emit(String(c), .tag) }
                case .tagBody:
                    if c == ">" { emit(">", .tag); state = .text }
                    else if c == "/" { emit("/", .tag) }
                    else if c == "=" { emit("=", .text); state = .valueStart }
                    else if c.isWhitespace { emit(String(c), .text) }
                    else { emit(String(c), .attrName) }
                case .valueStart:
                    if c == "\"" || c == "'" { emit(String(c), .attrValue); state = .quoted(c) }
                    else if c.isWhitespace { emit(String(c), .text) }
                    else if c == ">" { emit(">", .tag); state = .text }
                    else { emit(String(c), .attrValue); state = .unquoted }
                case .quoted(let quote):
                    emit(String(c), .attrValue)
                    if c == quote { state = .tagBody }
                case .unquoted:
                    if c.isWhitespace { emit(String(c), .text); state = .tagBody }
                    else if c == ">" { emit(">", .tag); state = .text }
                    else { emit(String(c), .attrValue) }
                }
                i += 1
            }
            flush()
            if out.characters.isEmpty { out = AttributedString(" ") }

            if !query.isEmpty, mark(query, in: &out) { matchLines.append(number) }
            lines.append(out)
        }
        return (lines, matchLines)
    }

    /// Highlights every case-insensitive match. Returns whether there was one.
    private static func mark(_ query: String, in text: inout AttributedString) -> Bool {
        var found = false
        var start = text.startIndex
        while start < text.endIndex,
              let range = text[start...].range(of: query, options: .caseInsensitive) {
            text[range].backgroundColor = Color(red: 1, green: 0.86, blue: 0.55)
            text[range].foregroundColor = Color.black
            found = true
            start = range.upperBound
        }
        return found
    }
}
