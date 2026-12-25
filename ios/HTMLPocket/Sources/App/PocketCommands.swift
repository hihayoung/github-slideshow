import SwiftUI

/// What the focused window's library can do, for the menu commands below.
struct LibraryActions {
    var open: () -> Void
    var paste: () -> Void
}

/// What the focused window's viewer can do, for the menu commands below.
struct ViewerActions {
    var edit: () -> Void
    var toggleSource: () -> Void
    var print: () -> Void
    var zoomIn: () -> Void
    var zoomOut: () -> Void
    var actualSize: () -> Void
    var canPrint: Bool
}

extension FocusedValues {
    @Entry var libraryActions: LibraryActions?
    @Entry var viewerActions: ViewerActions?
}

/// Keyboard shortcuts for actions that live inside menus in the app. Holding ⌘ on an
/// iPad with a keyboard lists them with the toolbar's own shortcuts.
struct PocketCommands: Commands {
    @FocusedValue(\.libraryActions) private var library
    @FocusedValue(\.viewerActions) private var viewer

    var body: some Commands {
        CommandGroup(after: .newItem) {
            Button("파일, 폴더, ZIP 열기") { library?.open() }
                .keyboardShortcut("o", modifiers: .command)
                .disabled(library == nil)
            // ⇧⌘V, as iPadOS keeps ⌘N for a new window.
            Button("HTML 코드 붙여넣기") { library?.paste() }
                .keyboardShortcut("v", modifiers: [.command, .shift])
                .disabled(library == nil)
        }
        CommandMenu("페이지") {
            Button("코드 편집") { viewer?.edit() }
                .keyboardShortcut("e", modifiers: .command)
                .disabled(viewer == nil)
            Button("미리보기와 소스 전환") { viewer?.toggleSource() }
                .keyboardShortcut("u", modifiers: [.command, .option])
                .disabled(viewer == nil)
            Button("인쇄") { viewer?.print() }
                .keyboardShortcut("p", modifiers: .command)
                .disabled(viewer?.canPrint != true)
            Divider()
            Button("확대") { viewer?.zoomIn() }
                .keyboardShortcut("=", modifiers: .command)
                .disabled(viewer == nil)
            Button("축소") { viewer?.zoomOut() }
                .keyboardShortcut("-", modifiers: .command)
                .disabled(viewer == nil)
            Button("100%로") { viewer?.actualSize() }
                .keyboardShortcut("0", modifiers: .command)
                .disabled(viewer == nil)
        }
    }
}
