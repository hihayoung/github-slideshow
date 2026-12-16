import SwiftUI

/// The file's source with line numbers, colouring and find.
struct SourceView: View {
    let url: URL
    let zoom: Double
    let showFind: Bool
    @Binding var query: String

    @State private var text = ""
    @State private var lines: [AttributedString] = []
    @State private var matchLines: [Int] = []
    @State private var current = 0
    // Follow the phone's text-size setting; zoom multiplies on top.
    @ScaledMetric(relativeTo: .footnote) private var fontSize: CGFloat = 13
    @ScaledMetric(relativeTo: .footnote) private var numberWidth: CGFloat = 32

    var body: some View {
        VStack(spacing: 0) {
            if showFind { findBar }
            ScrollViewReader { proxy in
                ScrollView([.vertical]) {
                    LazyVStack(alignment: .leading, spacing: 0) {
                        ForEach(lines.indices, id: \.self) { index in
                            HStack(alignment: .firstTextBaseline, spacing: 12) {
                                Text("\(index + 1)")
                                    .foregroundStyle(.quaternary)
                                    .frame(minWidth: numberWidth, alignment: .trailing)
                                Text(lines[index])
                                    .frame(maxWidth: .infinity, alignment: .leading)
                            }
                            .padding(.horizontal, 12)
                            .padding(.vertical, 1.5)
                            .background(matchLines.indices.contains(current) && matchLines[current] == index
                                        ? Color.accentColor.opacity(0.14) : .clear)
                            .id(index)
                        }
                    }
                    .font(.system(size: fontSize * zoom, design: .monospaced))
                    .textSelection(.enabled)
                    .lineSpacing(2)
                    .padding(.vertical, 12)
                }
                .onChange(of: current) { jump(proxy) }
                .onChange(of: matchLines) { jump(proxy) }
            }
        }
        .background(Color("Canvas"))
        .task(id: url) {
            text = (try? String(contentsOf: url, encoding: .utf8))
                ?? (try? String(contentsOf: url, encoding: .isoLatin1)) ?? ""
            rebuild()
        }
        .onChange(of: query) { rebuild() }
        .onChange(of: showFind) { if !showFind { query = "" } }
    }

    private var findBar: some View {
        HStack(spacing: 8) {
            Image(systemName: "magnifyingglass").foregroundStyle(.secondary)
            TextField("소스에서 찾기", text: $query)
                .textInputAutocapitalization(.never)
                .autocorrectionDisabled()
                .onSubmit { step(1) }
            Text(countText)
                .font(.footnote)
                .foregroundStyle(.secondary)
                .monospacedDigit()
            Button { step(-1) } label: { Image(systemName: "chevron.up") }
                .disabled(matchLines.isEmpty)
                .accessibilityLabel("이전")
            Button { step(1) } label: { Image(systemName: "chevron.down") }
                .disabled(matchLines.isEmpty)
                .accessibilityLabel("다음")
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .background(.bar)
    }

    private var countText: String {
        if query.isEmpty { return "" }
        return matchLines.isEmpty ? String(localized: "없음") : String(localized: "\(current + 1) / \(matchLines.count)줄")
    }

    private func rebuild() {
        let result = SyntaxHighlighter.highlight(text, query: query)
        lines = result.lines
        matchLines = result.matchLines
        current = 0
    }

    private func step(_ delta: Int) {
        guard !matchLines.isEmpty else { return }
        current = (current + delta + matchLines.count) % matchLines.count
    }

    private func jump(_ proxy: ScrollViewProxy) {
        guard matchLines.indices.contains(current) else { return }
        withAnimation { proxy.scrollTo(matchLines[current], anchor: .center) }
    }
}
