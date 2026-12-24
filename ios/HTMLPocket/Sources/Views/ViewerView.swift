import SwiftUI

/// Shows one library item: the rendered page or its source, with zoom, find,
/// a JavaScript switch, the folder's pages and the item's actions.
struct ViewerView: View {
    @EnvironmentObject private var store: LibraryStore
    let itemID: UUID

    @AppStorage("jsEnabled") private var jsEnabled = true
    @AppStorage("zoom") private var zoom = 1.0
    @AppStorage("darkPages") private var darkPages = false
    @State private var page: String?
    @State private var showSource = false
    @State private var findInSource = false
    @State private var sourceQuery = ""
    @State private var reloadToken = 0
    @State private var renaming = false
    @State private var newName = ""
    @State private var editing: EditTarget?
    @State private var cannotEdit = false
    @State private var exportURL: ExportFile?
    @State private var exportDir: URL?
    @StateObject private var web = WebController()

    var body: some View {
        if let item = store.item(itemID) {
            viewer(for: item)
        } else {
            ContentUnavailableView("삭제된 파일이에요", systemImage: "trash")
        }
    }

    private func viewer(for item: LibraryItem) -> some View {
        // Reopen on the page the reader left, if it still exists.
        let remembered = item.lastPage.flatMap { item.pagePaths.contains($0) ? $0 : nil }
        let current = page ?? remembered ?? item.entryPath
        let fileURL = store.url(for: item, page: current)

        return Group {
            if showSource {
                SourceView(url: fileURL, zoom: zoom, showFind: findInSource, query: $sourceQuery)
                    .id(reloadToken)
            } else {
                WebView(controller: web, fileURL: fileURL, readAccess: store.folder(for: item),
                        jsEnabled: jsEnabled, zoom: zoom, darkPage: darkPages) { url in
                    if let rel = store.relativePath(of: url, in: item), LibraryStore.isPage(rel) {
                        page = rel
                        if item.kind == .folder { store.setLastPage(item, page: rel) }
                    }
                } restoreY: { url in
                    store.relativePath(of: url, in: item).map { store.scrollPosition(item, page: $0) } ?? 0
                } onScroll: { url, y in
                    if let rel = store.relativePath(of: url, in: item) { store.setScrollPosition(item, page: rel, y: y) }
                }
                // A new web view after an edit or reload, so Markdown is rendered again too.
                .id(reloadToken)
            }
        }
        // Recorded on leaving, not on opening: moving the open row to the top while it is
        // on screen makes the iPhone's split view rebuild the viewer and drop the page.
        .onDisappear { store.markOpened(item) }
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
                .keyboardShortcut("d", modifiers: .command)
                Menu {
                    Button { newName = item.name; renaming = true } label: {
                        Label("이름 바꾸기", systemImage: "pencil")
                    }
                    Button { startEditing(fileURL, page: current) } label: {
                        Label("코드 편집", systemImage: "square.and.pencil")
                    }
                    if item.sourceBookmark != nil {
                        Button {
                            store.reloadFromSource(item)
                            reloadToken += 1
                        } label: {
                            Label("원본에서 다시 불러오기", systemImage: "arrow.clockwise")
                        }
                    }
                    Button {
                        do {
                            let pdf = try web.makePDF(named: pdfName(current, item))
                            exportDir = pdf.deletingLastPathComponent()
                            exportURL = ExportFile(url: pdf)
                        } catch {
                            store.errorMessage = String(localized: "PDF를 만들지 못했어요: \(error.localizedDescription)")
                        }
                    } label: {
                        Label("PDF로 저장", systemImage: "doc.richtext")
                    }
                    .disabled(showSource)
                    Toggle(isOn: $darkPages) {
                        Label("페이지 어둡게 보기", systemImage: "circle.lefthalf.filled")
                    }
                    Button { web.printPage(named: pdfName(current, item)) } label: {
                        Label("인쇄", systemImage: "printer")
                    }
                    .disabled(showSource)
                    Button {
                        UIPasteboard.general.string = (try? String(contentsOf: fileURL, encoding: .utf8)) ?? ""
                    } label: {
                        Label("소스 복사", systemImage: "doc.on.clipboard")
                    }
                    if item.kind == .folder {
                        ShareLink(item: fileURL) {
                            Label("이 페이지 공유", systemImage: "square.and.arrow.up")
                        }
                        Button {
                            do {
                                let zip = try store.exportZip(item)
                                exportDir = zip.deletingLastPathComponent()
                                exportURL = ExportFile(url: zip)
                            } catch {
                                store.errorMessage = String(localized: "내보내지 못했어요: \(error.localizedDescription)")
                            }
                        } label: {
                            Label("폴더를 ZIP으로 공유", systemImage: "doc.zipper")
                        }
                    } else {
                        ShareLink(item: fileURL) {
                            Label("공유", systemImage: "square.and.arrow.up")
                        }
                    }
                } label: {
                    Label("더보기", systemImage: "ellipsis.circle")
                }
            }
        }
        // Not a system bottom toolbar: the iOS 26+ look moves buttons that don't fit into an
        // overflow menu, and there the preview/source switch ignored some taps.
        .safeAreaInset(edge: .bottom, spacing: 0) { bottomBar }
        .focusedSceneValue(\.viewerActions, ViewerActions(
            edit: { startEditing(fileURL, page: current) },
            toggleSource: { showSource.toggle() },
            print: { web.printPage(named: pdfName(current, item)) },
            zoomIn: { setZoom(zoom + 0.1) },
            zoomOut: { setZoom(zoom - 0.1) },
            actualSize: { setZoom(1) },
            canPrint: !showSource))
        #if DEBUG
        .onAppear {
            // `-showSource YES` opens straight into the source view, for screenshots.
            if UserDefaults.standard.bool(forKey: "showSource") { showSource = true }
        }
        #endif
        .sheet(item: $editing) { target in
            EditorSheet(title: (target.page as NSString).lastPathComponent, text: target.text) { text in
                store.saveEdit(item, page: target.page, text: text)
                reloadToken += 1
            }
        }
        .sheet(item: $exportURL, onDismiss: {
            // The zip was a temporary copy; remove it once the share sheet closes.
            if let dir = exportDir { try? FileManager.default.removeItem(at: dir); exportDir = nil }
        }) { file in
            ActivitySheet(items: [file.url])
        }
        .alert("편집할 수 없어요", isPresented: $cannotEdit) {
            Button("확인", role: .cancel) {}
        } message: {
            Text("UTF-8 텍스트가 아닌 파일은 앱에서 편집할 수 없어요.")
        }
        .alert("이름 바꾸기", isPresented: $renaming) {
            TextField("이름", text: $newName)
            Button("취소", role: .cancel) {}
            Button("저장") { store.rename(item, to: newName) }
        }
    }

    private var bottomBar: some View {
        HStack(spacing: 12) {
            Picker("보기", selection: $showSource) {
                Text("미리보기").tag(false)
                Text("소스").tag(true)
            }
            .pickerStyle(.segmented)
            .fixedSize()
            Menu {
                // Stays open so the size can be stepped several times.
                Group {
                    Button { setZoom(zoom + 0.1) } label: {
                        Label("확대", systemImage: "plus.magnifyingglass")
                    }
                    Button { setZoom(zoom - 0.1) } label: {
                        Label("축소", systemImage: "minus.magnifyingglass")
                    }
                }
                .menuActionDismissBehavior(.disabled)
                Button { setZoom(1) } label: {
                    Label("100%로", systemImage: "1.magnifyingglass")
                }
            } label: {
                Text(zoomText).monospacedDigit().fixedSize().frame(minWidth: 52, minHeight: 44)
            }
            .accessibilityLabel("확대·축소")
            .accessibilityValue(zoomText)
            Button {
                if showSource { findInSource.toggle() } else { web.showFind() }
            } label: {
                Label("찾기", systemImage: "magnifyingglass").frame(minWidth: 44, minHeight: 44)
            }
            .keyboardShortcut("f", modifiers: .command)
            Button { jsEnabled.toggle() } label: {
                Label(jsEnabled ? LocalizedStringKey("JavaScript 켜짐") : LocalizedStringKey("JavaScript 꺼짐"),
                      systemImage: jsEnabled ? "bolt.fill" : "bolt.slash").frame(minWidth: 44, minHeight: 44)
            }
            .keyboardShortcut("j", modifiers: [.command, .shift])
        }
        .labelStyle(.iconOnly)
        .font(.body.weight(.medium))
        .imageScale(.large)
        .frame(maxWidth: .infinity)
        .padding(.vertical, 8)
        .background(.bar)
        .overlay(alignment: .top) { Divider() }
    }

    private var zoomText: String { "\(Int((zoom * 100).rounded()))%" }

    /// "about" for a folder's about.html, or the item's name without .html for one file.
    private func pdfName(_ page: String, _ item: LibraryItem) -> String {
        let base = item.kind == .folder ? (page as NSString).lastPathComponent : item.name
        return (base as NSString).deletingPathExtension
    }

    private func startEditing(_ fileURL: URL, page current: String) {
        if let text = try? String(contentsOf: fileURL, encoding: .utf8) {
            editing = EditTarget(page: current, text: text)
        } else {
            cannotEdit = true
        }
    }

    private func setZoom(_ value: Double) {
        zoom = min(3, max(0.5, (value * 10).rounded() / 10))
    }
}

/// The page being edited and its text when the editor opened.
private struct EditTarget: Identifiable {
    let page: String
    let text: String
    var id: String { page }
}

/// A file made for sharing, shown in the system share sheet.
private struct ExportFile: Identifiable {
    let url: URL
    var id: URL { url }
}

/// The system share sheet ("Save to Files", AirDrop, Mail and so on) for files made on demand.
struct ActivitySheet: UIViewControllerRepresentable {
    let items: [Any]
    func makeUIViewController(context: Context) -> UIActivityViewController {
        UIActivityViewController(activityItems: items, applicationActivities: nil)
    }
    func updateUIViewController(_ controller: UIActivityViewController, context: Context) {}
}
