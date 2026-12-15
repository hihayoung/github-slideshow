import SwiftUI

@main
struct HTMLPocketApp: App {
    @StateObject private var store = LibraryStore()
    @Environment(\.scenePhase) private var scenePhase

    var body: some Scene {
        WindowGroup {
            LibraryView()
                .environmentObject(store)
        }
        .commands { PocketCommands() }
        // Pick up files added, edited or deleted in the Files app while the app was away.
        .onChange(of: scenePhase) { _, phase in
            if phase == .active { store.syncWithFiles() }
        }

        // A viewer in a window of its own, opened from a row's "새 창에서 열기" on iPad.
        WindowGroup(id: "viewer", for: UUID.self) { $itemID in
            NavigationStack {
                if let itemID {
                    ViewerView(itemID: itemID)
                }
            }
            .environmentObject(store)
        }
    }
}
