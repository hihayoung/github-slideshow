import SwiftUI
import WebKit

/// Lets the toolbar reach the web view for find and reload.
@MainActor
final class WebController: ObservableObject {
    weak var webView: WKWebView?

    func showFind() {
        webView?.findInteraction?.presentFindNavigator(showingReplace: false)
    }

    func reload() {
        webView?.reload()
    }
}

/// Renders a local HTML file. Read access covers the item's whole folder, so relative
/// CSS, scripts, images and links to other pages work as they do on disk.
struct WebView: UIViewRepresentable {
    let controller: WebController
    let fileURL: URL
    let readAccess: URL
    let jsEnabled: Bool
    let zoom: Double
    var onNavigate: (URL) -> Void

    func makeCoordinator() -> Coordinator { Coordinator(self) }

    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        config.defaultWebpagePreferences.allowsContentJavaScript = jsEnabled
        let webView = WKWebView(frame: .zero, configuration: config)
        webView.navigationDelegate = context.coordinator
        webView.isFindInteractionEnabled = true
        webView.allowsBackForwardNavigationGestures = true
        #if DEBUG
        webView.isInspectable = true
        #endif
        controller.webView = webView
        webView.pageZoom = zoom
        context.coordinator.load(into: webView)
        return webView
    }

    func updateUIView(_ webView: WKWebView, context: Context) {
        let coordinator = context.coordinator
        coordinator.parent = self
        if webView.pageZoom != zoom { webView.pageZoom = zoom }
        if coordinator.loadedPath != Coordinator.path(of: fileURL) || coordinator.loadedJS != jsEnabled {
            coordinator.load(into: webView)
        }
    }

    final class Coordinator: NSObject, WKNavigationDelegate {
        var parent: WebView
        var loadedPath: String?
        var loadedJS: Bool?

        init(_ parent: WebView) { self.parent = parent }

        static func path(of url: URL) -> String {
            url.standardizedFileURL.resolvingSymlinksInPath().path
        }

        func load(into webView: WKWebView) {
            loadedPath = Self.path(of: parent.fileURL)
            loadedJS = parent.jsEnabled
            var target = parent.fileURL
            // Markdown is rendered to a hidden HTML file beside it, so its relative
            // images and links resolve as they would for an HTML page there.
            if LibraryStore.isMarkdown(target.lastPathComponent),
               let rendered = try? MarkdownPage.render(target) {
                target = rendered
            }
            webView.loadFileURL(target, allowingReadAccessTo: parent.readAccess)
        }

        func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                     preferences: WKWebpagePreferences,
                     decisionHandler: @escaping @MainActor @Sendable (WKNavigationActionPolicy, WKWebpagePreferences) -> Void) {
            preferences.allowsContentJavaScript = parent.jsEnabled
            // Web links leave the app for Safari; the file's own pages stay here.
            if let url = action.request.url,
               let scheme = url.scheme?.lowercased(), ["http", "https", "mailto", "tel"].contains(scheme),
               action.navigationType == .linkActivated {
                UIApplication.shared.open(url)
                decisionHandler(.cancel, preferences)
                return
            }
            // A link to another Markdown file goes through the viewer, which renders it.
            if let url = action.request.url, url.isFileURL, action.navigationType == .linkActivated,
               LibraryStore.isMarkdown(url.lastPathComponent) {
                decisionHandler(.cancel, preferences)
                parent.onNavigate(url)
                return
            }
            decisionHandler(.allow, preferences)
        }

        /// iOS can stop a web view's content process (memory pressure, a crash in the page),
        /// which leaves a blank view. Load the page again instead of staying blank.
        func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
            load(into: webView)
        }

        func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
            guard var url = webView.url, url.isFileURL else { return }
            // Report a rendered Markdown page as the .md file it came from.
            if let source = MarkdownPage.sourceURL(forRendered: url) { url = source }
            // Remember the page the user moved to, so SwiftUI doesn't load it a second time.
            loadedPath = Self.path(of: url)
            parent.onNavigate(url)
        }
    }
}
