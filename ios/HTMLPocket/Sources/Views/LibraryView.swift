import SwiftUI
import UniformTypeIdentifiers

/// Library list in the sidebar (iPad) or first screen (iPhone), viewer in the detail column.
struct LibraryView: View {
    @EnvironmentObject private var store: LibraryStore
    @Environment(\.supportsMultipleWindows) private var supportsMultipleWindows
    @Environment(\.openWindow) private var openWindow
    @State private var selection: UUID?
    @State private var query = ""
    @State private var favoritesOnly = false
    @State private var showImporter = false
    @State private var showPaste = false
    @State private var renaming: LibraryItem?
    @State private var newName = ""
    /// Item made in the paste sheet, opened once the sheet has finished closing.
    @State private var pastedID: UUID?
    /// Item waiting for the user to confirm its deletion.
    @State private var deleting: LibraryItem?

    private var filtered: [LibraryItem] {
        store.items
            .filter { !favoritesOnly || $0.isFavorite }
            .filter { query.isEmpty || $0.name.localizedCaseInsensitiveContains(query) }
            .sorted { $0.recentAt > $1.recentAt }
    }

    var body: some View {
        NavigationSplitView {
            List(selection: $selection) {
                Picker("보기", selection: $favoritesOnly) {
                    Text("전체").tag(false)
                    Text("즐겨찾기").tag(true)
                }
                .pickerStyle(.segmented)
                .listRowSeparator(.hidden)
                .listRowBackground(Color.clear)
                .listRowInsets(EdgeInsets(top: 4, leading: 16, bottom: 8, trailing: 16))

                ForEach(filtered) { item in
                    ItemRow(item: item)
                        .tag(item.id)
                        .swipeActions(edge: .trailing) {
                            Button(role: .destructive) { deleting = item } label: {
                                Label("삭제", systemImage: "trash")
                            }
                        }
                        .swipeActions(edge: .leading) {
                            Button { store.toggleFavorite(item) } label: {
                                Label("즐겨찾기", systemImage: item.isFavorite ? "star.slash" : "star")
                            }
                            .tint(.accentColor)
                        }
                        .contextMenu {
                            // iPad: a second window, to see two pages side by side.
                            if supportsMultipleWindows {
                                Button { openWindow(id: "viewer", value: item.id) } label: {
                                    Label("새 창에서 열기", systemImage: "macwindow.badge.plus")
                                }
                            }
                            Button { store.toggleFavorite(item) } label: {
                                Label(item.isFavorite ? LocalizedStringKey("즐겨찾기 해제") : LocalizedStringKey("즐겨찾기"), systemImage: "star")
                            }
                            Button { newName = item.name; renaming = item } label: {
                                Label("이름 바꾸기", systemImage: "pencil")
                            }
                            Button(role: .destructive) { deleting = item } label: {
                                Label("삭제", systemImage: "trash")
                            }
                        }
                }
            }
            .listStyle(.insetGrouped)
            .scrollContentBackground(.hidden)
            .background(Color("Canvas"))
            .navigationTitle("라이브러리")
            .focusedSceneValue(\.libraryActions, LibraryActions(open: { showImporter = true },
                                                                paste: { showPaste = true }))
            .searchable(text: $query, prompt: "파일 이름 검색")
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Menu {
                        Button { showImporter = true } label: {
                            Label("파일, 폴더, ZIP 열기", systemImage: "folder")
                        }
                        Button { showPaste = true } label: {
                            Label("HTML 코드 붙여넣기", systemImage: "chevron.left.forwardslash.chevron.right")
                        }
                    } label: {
                        Label("추가", systemImage: "plus")
                    }
                }
            }
            .overlay {
                if filtered.isEmpty {
                    if !query.isEmpty {
                        ContentUnavailableView.search(text: query)
                    } else {
                        ContentUnavailableView {
                            Label(favoritesOnly ? LocalizedStringKey("즐겨찾기가 없어요") : LocalizedStringKey("아직 파일이 없어요"), systemImage: "doc.richtext")
                        } description: {
                            Text("+ 버튼으로 HTML 파일이나 폴더를 열어 보세요.")
                        }
                    }
                }
            }
            .dropDestination(for: URL.self) { urls, _ in
                select(store.importURLs(urls))
            }
        } detail: {
            if let id = selection, store.item(id) != nil {
                NavigationStack {
                    ViewerView(itemID: id).id(id)
                }
            } else {
                ContentUnavailableView {
                    Label("파일을 골라 주세요", systemImage: "doc.richtext")
                } description: {
                    Text("목록에서 고르거나, HTML·Markdown 파일, 폴더, ZIP을 여기로 끌어다 놓으세요.")
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .background(Color("Canvas"))
            }
        }
        .fileImporter(isPresented: $showImporter, allowedContentTypes: [.html, .markdown, .folder, .zip], allowsMultipleSelection: true) { result in
            switch result {
            case .success(let urls): select(store.importURLs(urls))
            case .failure(let error): store.errorMessage = error.localizedDescription
            }
        }
        .onOpenURL { url in select(store.importURLs([url])) }
        #if DEBUG
        .onAppear {
            // Used by the CI screenshot step to show the viewer straight away.
            if ProcessInfo.processInfo.arguments.contains("-openFirst") {
                selection = filtered.first?.id
            }
            // `-openItem <part of name>` opens a given item, for App Store screenshots.
            if let name = UserDefaults.standard.string(forKey: "openItem") {
                selection = store.items.first { $0.name.contains(name) }?.id
            }
        }
        #endif
        .sheet(isPresented: $showPaste, onDismiss: {
            if let id = pastedID { selection = id; pastedID = nil }
        }) {
            PasteSheet { name, code in
                pastedID = store.addPasted(name: name, code: code)?.id
            }
        }
        .alert("이름 바꾸기", isPresented: Binding(get: { renaming != nil }, set: { if !$0 { renaming = nil } })) {
            TextField("이름", text: $newName)
            Button("취소", role: .cancel) {}
            Button("저장") { if let item = renaming { store.rename(item, to: newName) } }
        }
        .confirmationDialog(
            Text("“\(deleting?.name ?? "")”을(를) 삭제할까요?"),
            isPresented: Binding(get: { deleting != nil }, set: { if !$0 { deleting = nil } }),
            titleVisibility: .visible
        ) {
            Button("삭제하기", role: .destructive) { if let item = deleting { delete(item) } }
            Button("취소", role: .cancel) {}
        } message: {
            Text("파일 앱의 HTML 포켓 폴더에서도 지워져요.")
        }
        .alert("열 수 없어요", isPresented: Binding(get: { store.errorMessage != nil }, set: { if !$0 { store.errorMessage = nil } })) {
            Button("확인", role: .cancel) {}
        } message: {
            Text(store.errorMessage ?? "")
        }
    }

    /// Selects the last imported item. Returns whether anything was added.
    @discardableResult
    private func select(_ added: [LibraryItem]) -> Bool {
        if let last = added.last { selection = last.id }
        return !added.isEmpty
    }

    private func delete(_ item: LibraryItem) {
        if selection == item.id { selection = nil }
        store.delete(item)
    }
}

struct ItemRow: View {
    let item: LibraryItem
    @Environment(\.dynamicTypeSize) private var typeSize
    // The icon tile grows with the text so the glyph never spills out of it.
    @ScaledMetric(relativeTo: .title3) private var tile: CGFloat = 44

    /// At accessibility text sizes one line shows almost nothing, so let names wrap.
    private var lines: Int { typeSize.isAccessibilitySize ? 4 : 1 }

    var body: some View {
        HStack(spacing: 14) {
            Image(systemName: symbol)
                .font(.title3)
                // Cap the icon so at the largest sizes the name keeps most of the row's width.
                .dynamicTypeSize(...DynamicTypeSize.xxxLarge)
                .foregroundStyle(kindColor)
                .frame(width: min(tile, 58), height: min(tile, 58))
                .background(kindColor.opacity(0.13), in: RoundedRectangle(cornerRadius: 12, style: .continuous))
                // An opaque tile, so the icon still shows on the iPad's selected row, which is filled with the accent colour.
                .background(Color(.secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 12, style: .continuous))
            VStack(alignment: .leading, spacing: 3) {
                Text(item.name)
                    .font(.body.weight(.medium))
                    .foregroundStyle(.primary)
                    .lineLimit(lines)
                Text(meta)
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
                    .lineLimit(lines)
            }
            Spacer(minLength: 0)
            if item.isFavorite {
                Image(systemName: "star.fill")
                    .font(.footnote)
                    .foregroundStyle(Color(red: 0.86, green: 0.62, blue: 0.22))
                    .accessibilityLabel("즐겨찾기")
            }
        }
        .padding(.vertical, 6)
    }

    private var isMarkdown: Bool { LibraryStore.isMarkdown(item.entryPath) }

    private var symbol: String {
        item.kind == .folder ? "folder.fill" : isMarkdown ? "doc.text.fill" : "chevron.left.forwardslash.chevron.right"
    }

    /// A soft colour per kind, so files, folders and notes are told apart at a glance.
    private var kindColor: Color {
        item.kind == .folder ? Color(red: 0.78, green: 0.55, blue: 0.24)
            : isMarkdown ? Color(red: 0.36, green: 0.45, blue: 0.68) : Color("AccentColor")
    }

    private var meta: String {
        var parts = [
            item.recentAt.formatted(.relative(presentation: .named)),
            ByteCountFormatter.string(fromByteCount: item.byteSize, countStyle: .file),
        ]
        if item.kind == .folder { parts.append(String(localized: "페이지 \(item.pagePaths.count)개")) }
        return parts.joined(separator: " · ")
    }
}

extension UTType {
    /// Declared in Info.plist (UTImportedTypeDeclarations) so .md files can be picked and opened.
    static let markdown = UTType(importedAs: "net.daringfireball.markdown", conformingTo: .plainText)
}
