import Foundation
import SwiftUI

enum PocketError: LocalizedError {
    case missing
    case noHTML
    case noSource

    var errorDescription: String? {
        switch self {
        case .missing: String(localized: "파일을 찾을 수 없어요.")
        case .noHTML: String(localized: "HTML 파일이 들어 있지 않아요.")
        case .noSource: String(localized: "원본 위치를 찾을 수 없어요. 파일을 다시 열어 주세요.")
        }
    }
}

/// Keeps the library: copies of imported files under Application Support/Library/<id>/,
/// and an index of items in library.json beside them.
@MainActor
final class LibraryStore: ObservableObject {
    @Published private(set) var items: [LibraryItem] = []
    @Published var errorMessage: String?

    let root: URL
    private let fm = FileManager.default
    private var indexURL: URL { root.appendingPathComponent("library.json") }

    init() {
        let support = fm.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        root = support.appendingPathComponent("Library", isDirectory: true)
        #if DEBUG
        // UI tests start from a fresh library with the samples and default settings.
        if ProcessInfo.processInfo.arguments.contains("-resetLibrary") {
            try? fm.removeItem(at: root)
            for key in ["samplesInstalled", "jsEnabled", "zoom"] { UserDefaults.standard.removeObject(forKey: key) }
        }
        #endif
        try? fm.createDirectory(at: root, withIntermediateDirectories: true)
        load()
        if items.isEmpty && !UserDefaults.standard.bool(forKey: "samplesInstalled") {
            installSamples()
            UserDefaults.standard.set(true, forKey: "samplesInstalled")
        }
    }

    // MARK: - Paths

    func item(_ id: UUID) -> LibraryItem? { items.first { $0.id == id } }

    func folder(for item: LibraryItem) -> URL {
        root.appendingPathComponent(item.id.uuidString, isDirectory: true)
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
        items = decoded.filter { fm.fileExists(atPath: folder(for: $0).path) }
    }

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
        for url in urls {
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
        let dest = root.appendingPathComponent(id.uuidString, isDirectory: true)
        let isFolder = try copy(source, to: dest)
        let bookmark = try? source.bookmarkData(options: [], includingResourceValuesForKeys: nil, relativeTo: nil)

        var item = LibraryItem(id: id, name: source.lastPathComponent, kind: isFolder ? .folder : .file,
                               entryPath: "", isFavorite: false, addedAt: .now,
                               sourceBookmark: bookmark, pagePaths: [], byteSize: 0)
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

    /// Copies a file or a folder into `dest`. Returns true when the source is a folder.
    private func copy(_ source: URL, to dest: URL) throws -> Bool {
        var isDir: ObjCBool = false
        guard fm.fileExists(atPath: source.path, isDirectory: &isDir) else { throw PocketError.missing }
        if fm.fileExists(atPath: dest.path) { try fm.removeItem(at: dest) }
        if isDir.boolValue {
            try fm.copyItem(at: source, to: dest)
        } else {
            guard Self.isHTML(source.lastPathComponent) else { throw PocketError.noHTML }
            try fm.createDirectory(at: dest, withIntermediateDirectories: true)
            try fm.copyItem(at: source, to: dest.appendingPathComponent(source.lastPathComponent))
        }
        return isDir.boolValue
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
                if Self.isHTML(url.lastPathComponent), let rel = relativePath(of: url, in: item) {
                    pages.append(rel)
                }
            }
        }
        guard !pages.isEmpty else { throw PocketError.noHTML }

        pages.sort { ($0.split(separator: "/").count, $0) < ($1.split(separator: "/").count, $1) }
        item.pagePaths = pages
        item.entryPath = pages.first { ["index.html", "index.htm"].contains($0.lowercased()) } ?? pages[0]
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
        let dest = root.appendingPathComponent(id.uuidString, isDirectory: true)
        for (path, text) in files {
            let url = dest.appendingPathComponent(path)
            try fm.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
            try text.write(to: url, atomically: true, encoding: .utf8)
        }
        var item = LibraryItem(id: id, name: name, kind: kind, entryPath: "", isFavorite: favorite,
                               addedAt: addedAt, sourceBookmark: nil, pagePaths: [], byteSize: 0)
        try scan(&item)
        items.append(item)
        persist()
        return item
    }

    // MARK: - Editing

    func toggleFavorite(_ item: LibraryItem) {
        guard var current = self.item(item.id) else { return }
        current.isFavorite.toggle()
        update(current)
    }

    func rename(_ item: LibraryItem, to name: String) {
        let trimmed = name.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty, var current = self.item(item.id) else { return }
        current.name = trimmed
        update(current)
    }

    func delete(_ item: LibraryItem) {
        try? fm.removeItem(at: folder(for: item))
        items.removeAll { $0.id == item.id }
        persist()
    }

    // MARK: - Samples and helpers

    private func installSamples() {
        let samples = SampleContent.forCurrentLanguage
        _ = try? addItem(name: samples.portfolioName, kind: .folder, files: samples.portfolio,
                         addedAt: .now.addingTimeInterval(-86_400))
        _ = try? addItem(name: samples.todoName, kind: .file, files: ["todo.html": samples.todo],
                         favorite: true)
    }

    static func isHTML(_ name: String) -> Bool {
        ["html", "htm"].contains((name as NSString).pathExtension.lowercased())
    }

    private func canonicalPath(_ url: URL) -> String {
        url.standardizedFileURL.resolvingSymlinksInPath().path
    }
}
