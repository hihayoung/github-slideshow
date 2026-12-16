import Foundation
import ZIPFoundation
import SwiftUI

enum PocketError: LocalizedError {
    case missing
    case noHTML
    case noSource
    case badZip
    case zipTooBig

    var errorDescription: String? {
        switch self {
        case .missing: String(localized: "파일을 찾을 수 없어요.")
        case .noHTML: String(localized: "HTML 파일이 들어 있지 않아요.")
        case .noSource: String(localized: "원본 위치를 찾을 수 없어요. 파일을 다시 열어 주세요.")
        case .badZip: String(localized: "ZIP 파일을 풀 수 없어요.")
        case .zipTooBig: String(localized: "ZIP 파일이 너무 커요. 압축을 푼 크기가 1GB 이하여야 해요.")
        }
    }
}

/// Keeps the library: copies of imported files in Documents/<name>/, which the Files app
/// shows under "HTML 포켓", and an index of items in Application Support/Library/library.json.
/// Changes made in Files are picked up by `syncWithFiles()`.
@MainActor
final class LibraryStore: ObservableObject {
    @Published private(set) var items: [LibraryItem] = []
    @Published var errorMessage: String?

    let root: URL
    /// The app's Documents folder, shown in the Files app.
    let docs: URL
    private let fm = FileManager.default
    private var indexURL: URL { root.appendingPathComponent("library.json") }

    init() {
        let support = fm.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        root = support.appendingPathComponent("Library", isDirectory: true)
        docs = fm.urls(for: .documentDirectory, in: .userDomainMask)[0]
        #if DEBUG
        // UI tests start from a fresh library with the samples and default settings.
        if ProcessInfo.processInfo.arguments.contains("-resetLibrary") {
            try? fm.removeItem(at: root)
            for url in (try? fm.contentsOfDirectory(at: docs, includingPropertiesForKeys: nil)) ?? [] {
                try? fm.removeItem(at: url)
            }
            for key in ["samplesInstalled", "jsEnabled", "zoom", Self.scrollKey, Self.failedZipsKey] { UserDefaults.standard.removeObject(forKey: key) }
        }
        #endif
        try? fm.createDirectory(at: root, withIntermediateDirectories: true)
        load()
        #if DEBUG
        // UI tests can't use the Files app, so this puts files in Documents the way it would.
        if ProcessInfo.processInfo.arguments.contains("-dropIntoDocuments") { dropIntoDocuments() }
        #endif
        syncWithFiles()
        if items.isEmpty && !UserDefaults.standard.bool(forKey: "samplesInstalled") {
            installSamples()
            UserDefaults.standard.set(true, forKey: "samplesInstalled")
        }
        #if DEBUG
        // UI tests can't drive the Files picker, so this imports a ZIP the way a picked one is.
        if ProcessInfo.processInfo.arguments.contains("-importSampleZip") { importSampleZip() }
        // Exports the folder sample as a ZIP and imports that ZIP again, to test both ways.
        if ProcessInfo.processInfo.arguments.contains("-zipRoundTrip"),
           let folder = items.first(where: { $0.kind == .folder }),
           let zip = try? exportZip(folder) {
            importURLs([zip])
            try? fm.removeItem(at: zip.deletingLastPathComponent())
        }
        if ProcessInfo.processInfo.arguments.contains("-addMarkdownSample") {
            _ = try? addItem(name: "notes.md", kind: .file, files: ["notes.md": """
                # 회의 메모

                - **결정**: 출시일 확정
                - 할 일 정리

                | 항목 | 담당 |
                |---|---|
                | 디자인 | 하늘 |
                """])
        }
        #endif
    }

    #if DEBUG
    /// Zips the portfolio sample inside a "my-site" folder, as Finder would, and imports it.
    private func importSampleZip() {
        let temp = fm.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        let site = temp.appendingPathComponent("my-site", isDirectory: true)
        let zip = temp.appendingPathComponent("my-site.zip")
        defer { try? fm.removeItem(at: temp) }
        do {
            for (path, text) in SampleContent.forCurrentLanguage.portfolio {
                let url = site.appendingPathComponent(path)
                try fm.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
                try text.write(to: url, atomically: true, encoding: .utf8)
            }
            try fm.zipItem(at: site, to: zip, shouldKeepParent: true)
            importURLs([zip])
        } catch {
            errorMessage = error.localizedDescription
        }
    }
    #endif

    // MARK: - Paths

    func item(_ id: UUID) -> LibraryItem? { items.first { $0.id == id } }

    func folder(for item: LibraryItem) -> URL {
        if let name = item.folderName { return docs.appendingPathComponent(name, isDirectory: true) }
        return root.appendingPathComponent(item.id.uuidString, isDirectory: true)
    }

    private func folderBase(for name: String, kind: LibraryItem.Kind) -> String {
        var base = kind == .file && Self.isPage(name) ? (name as NSString).deletingPathExtension : name
        base = base.replacingOccurrences(of: "/", with: "-").replacingOccurrences(of: ":", with: "-")
        while base.hasPrefix(".") { base.removeFirst() }
        base = base.precomposedStringWithCanonicalMapping.trimmingCharacters(in: .whitespaces)
        return base.isEmpty || base == "Inbox" ? "HTML" : base
    }

    /// A folder name in Documents for `name` that no other file there uses:
    /// "site", then "site 2", "site 3"… A one-page item drops its .html/.md extension.
    private func freeFolderName(for name: String, kind: LibraryItem.Kind) -> String {
        let base = folderBase(for: name, kind: kind)
        var candidate = base, n = 2
        while fm.fileExists(atPath: docs.appendingPathComponent(candidate).path) {
            candidate = "\(base) \(n)"; n += 1
        }
        return candidate
    }

    func url(for item: LibraryItem, page: String? = nil) -> URL {
        folder(for: item).appendingPathComponent(page ?? item.entryPath)
    }

    /// Path of `url` relative to the item's folder, or nil if it lies outside.
    func relativePath(of url: URL, in item: LibraryItem) -> String? {
        let base = canonicalPath(folder(for: item)) + "/"
        let path = canonicalPath(url)
        return path.hasPrefix(base) ? String(path.dropFirst(base.count)) : nil
    }

    // MARK: - Persistence

    private func load() {
        guard let data = try? Data(contentsOf: indexURL),
              let decoded = try? JSONDecoder().decode([LibraryItem].self, from: data) else { return }
        var loaded = decoded.filter { fm.fileExists(atPath: folder(for: $0).path) }
        // Move items kept inside the app before Documents was shown in Files.
        var moved = false
        for index in loaded.indices where loaded[index].folderName == nil {
            let old = folder(for: loaded[index])
            let name = freeFolderName(for: loaded[index].name, kind: loaded[index].kind)
            if (try? fm.moveItem(at: old, to: docs.appendingPathComponent(name, isDirectory: true))) != nil {
                loaded[index].folderName = name
                moved = true
            }
        }
        items = loaded
        if moved { persist() }
    }

    // MARK: - Files app

    /// Brings the library in line with Documents after changes made in the Files app:
    /// a folder deleted there leaves the library, an edited one is scanned again, and a
    /// folder, page or ZIP put there is added (a page moves into a folder of its own,
    /// and a ZIP is unpacked into one, then removed).
    func syncWithFiles() {
        var changed = false
        var kept: [LibraryItem] = []
        for var item in items {
            guard item.folderName == nil || fm.fileExists(atPath: folder(for: item).path) else {
                changed = true
                continue
            }
            let before = item
            // A folder with no pages right now (say, a page being replaced in Files) keeps
            // its item, with its favourite and history, until the folder itself is gone.
            if (try? scan(&item)) == nil { item = before }
            if let last = item.lastPage, !item.pagePaths.contains(last) { item.lastPage = nil }
            if item != before { changed = true }
            kept.append(item)
        }
        items = kept

        let claimed = Set(items.compactMap(\.folderName))
        let found = (try? fm.contentsOfDirectory(at: docs, includingPropertiesForKeys: [.isDirectoryKey],
                                                 options: [.skipsHiddenFiles])) ?? []
        for url in found.sorted(by: { $0.lastPathComponent < $1.lastPathComponent }) {
            let name = url.lastPathComponent
            guard !claimed.contains(name), name != "Inbox" else { continue }
            let isDir = (try? url.resourceValues(forKeys: [.isDirectoryKey]).isDirectory) == true
            if isDir {
                var item = LibraryItem(id: UUID(), name: name.precomposedStringWithCanonicalMapping, kind: .folder,
                                       entryPath: "", isFavorite: false, addedAt: .now, sourceBookmark: nil,
                                       pagePaths: [], byteSize: 0, folderName: name)
                if (try? scan(&item)) != nil { items.append(item); changed = true }
            } else if Self.isPage(name) {
                let folderName = freeFolderName(for: name, kind: .file)
                let dest = docs.appendingPathComponent(folderName, isDirectory: true)
                do {
                    try fm.createDirectory(at: dest, withIntermediateDirectories: true)
                    try fm.moveItem(at: url, to: dest.appendingPathComponent(name))
                    var item = LibraryItem(id: UUID(), name: name.precomposedStringWithCanonicalMapping, kind: .file,
                                           entryPath: "", isFavorite: false, addedAt: .now, sourceBookmark: nil,
                                           pagePaths: [], byteSize: 0, folderName: folderName)
                    try scan(&item)
                    items.append(item)
                    changed = true
                } catch {
                    errorMessage = String(localized: "“\(name)” 열기 실패: \(error.localizedDescription)")
                }
            } else if Self.isZip(name) {
                // A ZIP that failed once is reported once, not on every return to the app.
                let date = (try? url.resourceValues(forKeys: [.contentModificationDateKey]))?.contentModificationDate
                let key = name + "|" + String(date?.timeIntervalSince1970 ?? 0)
                var failed = UserDefaults.standard.stringArray(forKey: Self.failedZipsKey) ?? []
                guard !failed.contains(key) else { continue }
                do {
                    _ = try importOne(url)
                    try? fm.removeItem(at: url)
                    changed = true
                } catch {
                    failed.append(key)
                    UserDefaults.standard.set(failed, forKey: Self.failedZipsKey)
                    errorMessage = String(localized: "“\(name)” 열기 실패: \(error.localizedDescription)")
                }
            }
        }
        if changed { persist() }
    }

    private static let failedZipsKey = "failedZips"

    #if DEBUG
    private func dropIntoDocuments() {
        let site = docs.appendingPathComponent("dropped-site", isDirectory: true)
        try? fm.createDirectory(at: site, withIntermediateDirectories: true)
        try? "<h1>DROPPED-SITE</h1>".write(to: site.appendingPathComponent("index.html"), atomically: true, encoding: .utf8)
        try? "<h1>LOOSE-PAGE</h1>".write(to: docs.appendingPathComponent("loose.html"), atomically: true, encoding: .utf8)
    }
    #endif

    private func persist() {
        if let data = try? JSONEncoder().encode(items) {
            try? data.write(to: indexURL, options: .atomic)
        }
    }

    private func update(_ item: LibraryItem) {
        guard let index = items.firstIndex(where: { $0.id == item.id }) else { return }
        items[index] = item
        persist()
    }

    // MARK: - Import

    /// Imports files or folders picked in Files, dropped, or opened from another app.
    @discardableResult
    func importURLs(_ urls: [URL]) -> [LibraryItem] {
        var added: [LibraryItem] = []
        let docsPath = canonicalPath(docs) + "/"
        for url in urls {
            // A file already in the library's Documents (tapped in the Files app) opens its
            // item instead of being copied a second time.
            if canonicalPath(url).hasPrefix(docsPath) {
                syncWithFiles()
                if let owner = items.first(where: { relativePath(of: url, in: $0) != nil }) {
                    added.append(owner)
                    continue
                }
            }
            do {
                added.append(try importOne(url))
            } catch {
                errorMessage = String(localized: "“\(url.lastPathComponent)” 열기 실패: \(error.localizedDescription)")
            }
        }
        return added
    }

    private func importOne(_ source: URL) throws -> LibraryItem {
        let scoped = source.startAccessingSecurityScopedResource()
        defer { if scoped { source.stopAccessingSecurityScopedResource() } }

        let id = UUID()
        let isZipSource = Self.isZip(source.lastPathComponent)
        let isDirSource = (try? source.resourceValues(forKeys: [.isDirectoryKey]).isDirectory) == true
        let folderName = freeFolderName(
            for: isZipSource ? source.deletingPathExtension().lastPathComponent : source.lastPathComponent,
            kind: isZipSource || isDirSource ? .folder : .file)
        let dest = docs.appendingPathComponent(folderName, isDirectory: true)
        let isFolder = try copy(source, to: dest)
        let bookmark = try? source.bookmarkData(options: [], includingResourceValuesForKeys: nil, relativeTo: nil)

        // "site.zip" is listed as the folder "site".
        // File names can come back with Korean split into jamo (NFD), which looks the same
        // but doesn't match in search or comparisons, so store names composed (NFC).
        let name = (Self.isZip(source.lastPathComponent)
            ? source.deletingPathExtension().lastPathComponent : source.lastPathComponent)
            .precomposedStringWithCanonicalMapping
        var item = LibraryItem(id: id, name: name, kind: isFolder ? .folder : .file,
                               entryPath: "", isFavorite: false, addedAt: .now,
                               sourceBookmark: bookmark, pagePaths: [], byteSize: 0, folderName: folderName)
        do {
            try scan(&item)
        } catch {
            try? fm.removeItem(at: dest)
            throw error
        }
        items.append(item)
        persist()
        return item
    }

    /// Copies a file or a folder into `dest`, or unpacks a ZIP there.
    /// Returns true when the result is a folder (a folder or a ZIP).
    private func copy(_ source: URL, to dest: URL) throws -> Bool {
        var isDir: ObjCBool = false
        guard fm.fileExists(atPath: source.path, isDirectory: &isDir) else { throw PocketError.missing }
        if fm.fileExists(atPath: dest.path) { try fm.removeItem(at: dest) }
        if isDir.boolValue {
            try fm.copyItem(at: source, to: dest)
        } else if Self.isZip(source.lastPathComponent) {
            try unzip(source, to: dest)
            return true
        } else {
            guard Self.isPage(source.lastPathComponent) else { throw PocketError.noHTML }
            try fm.createDirectory(at: dest, withIntermediateDirectories: true)
            try fm.copyItem(at: source, to: dest.appendingPathComponent(source.lastPathComponent))
        }
        return isDir.boolValue
    }

    /// Largest unpacked size accepted, so a tiny "zip bomb" can't fill the phone.
    static let zipLimit: UInt64 = 1 << 30

    private func unzip(_ source: URL, to dest: URL) throws {
        let archive: Archive
        do { archive = try Archive(url: source, accessMode: .read) } catch { throw PocketError.badZip }
        var total: UInt64 = 0
        for entry in archive { total += UInt64(entry.uncompressedSize) }
        guard total <= Self.zipLimit else { throw PocketError.zipTooBig }
        do {
            try fm.createDirectory(at: dest, withIntermediateDirectories: true)
            // ZIPFoundation refuses entries whose path would land outside `dest`.
            try fm.unzipItem(at: source, to: dest)
        } catch {
            try? fm.removeItem(at: dest)
            throw PocketError.badZip
        }
        // Finder adds resource-fork copies under __MACOSX; they are never pages.
        try? fm.removeItem(at: dest.appendingPathComponent("__MACOSX"))
        do { try liftSingleFolder(in: dest) } catch { try? fm.removeItem(at: dest); throw PocketError.badZip }
    }

    /// A zipped folder unpacks to one folder holding everything ("site.zip" → "site/…").
    /// Move its contents up, so pages read "index.html" rather than "site/index.html".
    private func liftSingleFolder(in dest: URL) throws {
        let top = try fm.contentsOfDirectory(at: dest, includingPropertiesForKeys: [.isDirectoryKey],
                                             options: [.skipsHiddenFiles])
        guard top.count == 1,
              (try? top[0].resourceValues(forKeys: [.isDirectoryKey]).isDirectory) == true else { return }
        // Rename first, in case the folder holds an item with its own name ("site/site").
        let inner = dest.appendingPathComponent(".lift-" + UUID().uuidString, isDirectory: true)
        try fm.moveItem(at: top[0], to: inner)
        for child in try fm.contentsOfDirectory(at: inner, includingPropertiesForKeys: nil) {
            try fm.moveItem(at: child, to: dest.appendingPathComponent(child.lastPathComponent))
        }
        try fm.removeItem(at: inner)
    }

    /// Finds the pages, the entry page and the total size of an item's copied files.
    private func scan(_ item: inout LibraryItem) throws {
        let base = folder(for: item)
        let keys: [URLResourceKey] = [.isRegularFileKey, .fileSizeKey]
        var pages: [String] = []
        var size: Int64 = 0

        if let walker = fm.enumerator(at: base, includingPropertiesForKeys: keys, options: [.skipsHiddenFiles]) {
            for case let url as URL in walker {
                let values = try? url.resourceValues(forKeys: Set(keys))
                guard values?.isRegularFile == true else { continue }
                size += Int64(values?.fileSize ?? 0)
                if Self.isPage(url.lastPathComponent), let rel = relativePath(of: url, in: item) {
                    pages.append(rel)
                }
            }
        }
        guard !pages.isEmpty else { throw PocketError.noHTML }

        pages.sort { ($0.split(separator: "/").count, $0) < ($1.split(separator: "/").count, $1) }
        item.pagePaths = pages
        // A site's index page first, then a README, then any HTML page, then any page.
        let preferred = ["index.html", "index.htm", "readme.md", "index.md"]
        item.entryPath = preferred.lazy.compactMap { name in pages.first { $0.lowercased() == name } }.first
            ?? pages.first { Self.isHTML($0) } ?? pages[0]
        item.byteSize = size
    }

    /// Copies the original file or folder again, for files edited in another app.
    func reloadFromSource(_ item: LibraryItem) {
        guard var current = self.item(item.id), let bookmark = current.sourceBookmark else {
            errorMessage = PocketError.noSource.errorDescription
            return
        }
        let temp = root.appendingPathComponent(UUID().uuidString, isDirectory: true)
        do {
            var stale = false
            let source = try URL(resolvingBookmarkData: bookmark, options: [], relativeTo: nil, bookmarkDataIsStale: &stale)
            let scoped = source.startAccessingSecurityScopedResource()
            defer { if scoped { source.stopAccessingSecurityScopedResource() } }

            _ = try copy(source, to: temp)
            _ = try fm.replaceItemAt(folder(for: current), withItemAt: temp)
            if stale {
                current.sourceBookmark = try? source.bookmarkData(options: [], includingResourceValuesForKeys: nil, relativeTo: nil)
            }
            try scan(&current)
            update(current)
        } catch {
            try? fm.removeItem(at: temp)
            errorMessage = String(localized: "원본에서 다시 불러오지 못했어요: \(error.localizedDescription)")
        }
    }

    /// Saves HTML typed or pasted in the app as a new one-file item.
    func addPasted(name: String, code: String) -> LibraryItem? {
        var file = name.trimmingCharacters(in: .whitespacesAndNewlines)
            .replacingOccurrences(of: "/", with: "-")
        if file.isEmpty { file = String(localized: "붙여넣은 코드") }
        if !Self.isHTML(file) { file += ".html" }
        do {
            return try addItem(name: file, kind: .file, files: [file: code])
        } catch {
            errorMessage = String(localized: "저장하지 못했어요: \(error.localizedDescription)")
            return nil
        }
    }

    private func addItem(name: String, kind: LibraryItem.Kind, files: [String: String], addedAt: Date = .now, favorite: Bool = false) throws -> LibraryItem {
        let id = UUID()
        let folderName = freeFolderName(for: name, kind: kind)
        let dest = docs.appendingPathComponent(folderName, isDirectory: true)
        for (path, text) in files {
            let url = dest.appendingPathComponent(path)
            try fm.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
            try text.write(to: url, atomically: true, encoding: .utf8)
        }
        var item = LibraryItem(id: id, name: name, kind: kind, entryPath: "", isFavorite: favorite,
                               addedAt: addedAt, sourceBookmark: nil, pagePaths: [], byteSize: 0,
                               folderName: folderName)
        try scan(&item)
        items.append(item)
        persist()
        return item
    }

    // MARK: - Editing

    /// Saves text edited in the app over the item's copy of a page (the original is untouched).
    func saveEdit(_ item: LibraryItem, page: String, text: String) {
        guard var current = self.item(item.id) else { return }
        do {
            try text.write(to: url(for: current, page: page), atomically: true, encoding: .utf8)
            try scan(&current)
            update(current)
        } catch {
            errorMessage = String(localized: "저장하지 못했어요: \(error.localizedDescription)")
        }
    }

    func toggleFavorite(_ item: LibraryItem) {
        guard var current = self.item(item.id) else { return }
        current.isFavorite.toggle()
        update(current)
    }

    func rename(_ item: LibraryItem, to name: String) {
        let trimmed = name.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty, var current = self.item(item.id) else { return }
        current.name = trimmed.precomposedStringWithCanonicalMapping
        // Rename its folder in Files too, when the new name is free there.
        if let old = current.folderName, folderBase(for: current.name, kind: current.kind) != old {
            let newFolder = freeFolderName(for: current.name, kind: current.kind)
            if (try? fm.moveItem(at: folder(for: current), to: docs.appendingPathComponent(newFolder, isDirectory: true))) != nil {
                current.folderName = newFolder
            }
        }
        update(current)
    }

    func delete(_ item: LibraryItem) {
        // The folder may be the user's only copy (put in through the Files app), so it goes
        // to Files' Recently Deleted where possible rather than being erased.
        let target = folder(for: item)
        if (try? fm.trashItem(at: target, resultingItemURL: nil)) == nil {
            try? fm.removeItem(at: target)
        }
        items.removeAll { $0.id == item.id }
        persist()
        var positions = scrollPositions
        positions = positions.filter { !$0.key.hasPrefix(item.id.uuidString) }
        UserDefaults.standard.set(positions, forKey: Self.scrollKey)
    }

    // MARK: - Export

    /// Packs a folder item's files into "<name>.zip" in a fresh temporary folder, for sharing
    /// or saving to Files. Hidden files (such as rendered Markdown copies) are left out.
    func exportZip(_ item: LibraryItem) throws -> URL {
        let base = folder(for: item)
        let outDir = fm.temporaryDirectory.appendingPathComponent("export-" + UUID().uuidString, isDirectory: true)
        try fm.createDirectory(at: outDir, withIntermediateDirectories: true)
        let safeName = item.name.replacingOccurrences(of: "/", with: "-")
        let zipURL = outDir.appendingPathComponent(safeName + ".zip")
        let archive = try Archive(url: zipURL, accessMode: .create)
        let walker = fm.enumerator(at: base, includingPropertiesForKeys: [.isRegularFileKey], options: [.skipsHiddenFiles])
        while let url = walker?.nextObject() as? URL {
            guard (try? url.resourceValues(forKeys: [.isRegularFileKey]).isRegularFile) == true,
                  let rel = relativePath(of: url, in: item) else { continue }
            // Inside a top folder named after the item, the way Finder zips a folder.
            try archive.addEntry(with: safeName + "/" + rel, fileURL: url, compressionMethod: .deflate)
        }
        return zipURL
    }

    // MARK: - Where the reader left off

    /// Marks the item opened now, which moves it to the top of the list.
    func markOpened(_ item: LibraryItem) {
        guard var current = self.item(item.id) else { return }
        current.lastOpenedAt = .now
        update(current)
    }

    /// Remembers the page a folder was left on, so it reopens there.
    func setLastPage(_ item: LibraryItem, page: String) {
        guard var current = self.item(item.id), current.lastPage != page else { return }
        current.lastPage = page
        update(current)
    }

    /// Scroll offsets per item and page, kept apart from library.json because they change often.
    private static let scrollKey = "scrollPositions"
    private var scrollPositions: [String: Double] {
        UserDefaults.standard.dictionary(forKey: Self.scrollKey) as? [String: Double] ?? [:]
    }

    func scrollPosition(_ item: LibraryItem, page: String) -> Double {
        scrollPositions[item.id.uuidString + "|" + page] ?? 0
    }

    func setScrollPosition(_ item: LibraryItem, page: String, y: Double) {
        var positions = scrollPositions
        positions[item.id.uuidString + "|" + page] = y > 1 ? y : nil
        UserDefaults.standard.set(positions, forKey: Self.scrollKey)
    }

    // MARK: - Samples and helpers

    private func installSamples() {
        let samples = SampleContent.forCurrentLanguage
        _ = try? addItem(name: samples.portfolioName, kind: .folder, files: samples.portfolio,
                         addedAt: .now.addingTimeInterval(-86_400))
        _ = try? addItem(name: samples.todoName, kind: .file, files: ["todo.html": samples.todo],
                         favorite: true)
    }

    nonisolated static func isZip(_ name: String) -> Bool {
        (name as NSString).pathExtension.lowercased() == "zip"
    }

    nonisolated static func isHTML(_ name: String) -> Bool {
        ["html", "htm"].contains((name as NSString).pathExtension.lowercased())
    }

    nonisolated static func isMarkdown(_ name: String) -> Bool {
        ["md", "markdown"].contains((name as NSString).pathExtension.lowercased())
    }

    /// Files the viewer shows as pages: HTML, and Markdown rendered to HTML.
    nonisolated static func isPage(_ name: String) -> Bool { isHTML(name) || isMarkdown(name) }

    private func canonicalPath(_ url: URL) -> String {
        url.standardizedFileURL.resolvingSymlinksInPath().path
    }
}
