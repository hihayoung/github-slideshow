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
        // Pick up files added, edited or deleted in the Files app while the app was away.
        .onChange(of: scenePhase) { _, phase in
            if phase == .active { store.syncWithFiles() }
        }
    }
}
