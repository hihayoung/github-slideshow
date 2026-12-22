import Foundation

/// One entry in the library: a single HTML file or a whole folder (a small site).
/// Its files live in a copy inside the app, at `LibraryStore.folder(for:)`: a folder with a
/// readable name in the app's Documents, which the Files app shows as "HTML 포켓".
struct LibraryItem: Identifiable, Codable, Hashable {
    enum Kind: String, Codable {
        case file
        case folder
    }

    var id: UUID
    var name: String
    var kind: Kind
    /// Page opened first, relative to the item's folder.
    var entryPath: String
    var isFavorite: Bool
    var addedAt: Date
    /// Bookmark to the original file or folder, used by "원본에서 다시 불러오기".
    var sourceBookmark: Data?
    /// Every .html/.htm file in the item, relative paths, shallowest first.
    var pagePaths: [String]
    var byteSize: Int64
    /// When the item was last opened, and the page it was left on (nil until first opened;
    /// libraries saved before these existed decode them as nil).
    var lastOpenedAt: Date? = nil
    var lastPage: String? = nil
    /// The item's folder in Documents. Nil for libraries saved before the folders were
    /// visible in Files; those are moved there on the next launch.
    var folderName: String? = nil

    /// The list's order: most recently opened, or added if never opened.
    var recentAt: Date { lastOpenedAt ?? addedAt }
}
