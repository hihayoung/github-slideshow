import SwiftUI

/// Shows one library item: the rendered page or its source, with zoom, find,
/// a JavaScript switch, the folder's pages and the item's actions.
struct ViewerView: View {
    @EnvironmentObject private var store: LibraryStore
    let itemID: UUID

    @AppStorage("jsEnabled") private var jsEnabled = true
    @AppStorage("zoom") private var zoom = 1.0
    @State private var page: String?
    @State private var showSource = false
    @State private var findInSource = false
    @State private var sourceQuery = ""
    @State private var reloadToken = 0
    @State private var renaming = false
    @State private var newName = ""
    @StateObject private var web = WebController()

    var body: some View {
        if let item = store.item(itemID) {
            viewer(for: item)
        } else {
            ContentUnavailableView("삭제된 파일이에요", systemImage: "trash")
        }
    }

    private func viewer(for item: LibraryItem) -> some View {
        let current = page ?? item.entryPath
        let fileURL = store.url(for: item, page: current)

        return Group {
            if showSource {
                SourceView(url: fileURL, zoom: zoom, showFind: findInSource, query: $sourceQuery)
                    .id(reloadToken)
            } else {
                WebView(controller: web, fileURL: fileURL, readAccess: store.folder(for: item),
                        jsEnabled: jsEnabled, zoom: zoom) { url in
                    if let rel = store.relativePath(of: url, in: item), LibraryStore.isPage(rel) { page = rel }
                }
            }
        }
        .navigationTitle(item.kind == .folder ? (current as NSString).lastPathComponent : item.name)
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItemGroup(placement: .topBarTrailing) {
                if item.pagePaths.count > 1 {
                    Menu {
                        Picker("페이지", selection: Binding(get: { current }, set: { page = $0 })) {
                            ForEach(item.pagePaths, id: \.self) { Text($0).tag($0) }
                        }
                    } label: {
                        Label("페이지", systemImage: "doc.on.doc")
                    }
                }
                Button { store.toggleFavorite(item) } label: {
                    Label("즐겨찾기", systemImage: item.isFavorite ? "star.fill" : "star")
                }
                Menu {
                    Button { newName = item.name; renaming = true } label: {
                        Label("이름 바꾸기", systemImage: "pencil")
                    }
                    if item.sourceBookmark != nil {
                        Button {
                            store.reloadFromSource(item)
                            web.reload()
                            reloadToken += 1
                        } label: {
                            Label("원본에서 다시 불러오기", systemImage: "arrow.clockwise")
                        }
                    }
                    Button {
                        UIPasteboard.general.string = (try? String(contentsOf: fileURL, encoding: .utf8)) ?? ""
                    } label: {
                        Label("소스 복사", systemImage: "doc.on.clipboard")
                    }
                    ShareLink(item: fileURL) {
                        Label("공유", systemImage: "square.and.arrow.up")
                    }
                } label: {
                    Label("더보기", systemImage: "ellipsis.circle")
                }
            }
            ToolbarItemGroup(placement: .bottomBar) {
                Picker("보기", selection: $showSource) {
                    Text("미리보기").tag(false)
                    Text("소스").tag(true)
                }
                .pickerStyle(.segmented)
                .fixedSize()
                Spacer()
                Button { setZoom(zoom - 0.1) } label: {
                    Label("축소", systemImage: "minus.magnifyingglass")
                }
                Button { setZoom(1) } label: {
                    Text("\(Int((zoom * 100).rounded()))%").monospacedDigit()
                }
                .accessibilityLabel("100%로")
                .accessibilityValue("\(Int((zoom * 100).rounded()))%")
                Button { setZoom(zoom + 0.1) } label: {
                    Label("확대", systemImage: "plus.magnifyingglass")
                }
                Spacer()
                Button {
                    if showSource { findInSource.toggle() } else { web.showFind() }
                } label: {
                    Label("찾기", systemImage: "magnifyingglass")
                }
                Button { jsEnabled.toggle() } label: {
                    Label(jsEnabled ? LocalizedStringKey("JavaScript 켜짐") : LocalizedStringKey("JavaScript 꺼짐"),
                          systemImage: jsEnabled ? "bolt.fill" : "bolt.slash")
                }
            }
        }
        #if DEBUG
        .onAppear {
            // `-showSource YES` opens straight into the source view, for screenshots.
            if UserDefaults.standard.bool(forKey: "showSource") { showSource = true }
        }
        #endif
        .alert("이름 바꾸기", isPresented: $renaming) {
            TextField("이름", text: $newName)
            Button("취소", role: .cancel) {}
            Button("저장") { store.rename(item, to: newName) }
        }
    }

    private func setZoom(_ value: Double) {
        zoom = min(3, max(0.5, (value * 10).rounded() / 10))
    }
}
