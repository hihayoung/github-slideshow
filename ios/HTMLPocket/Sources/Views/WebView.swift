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
            webView.loadFileURL(parent.fileURL, allowingReadAccessTo: parent.readAccess)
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
            decisionHandler(.allow, preferences)
        }

        func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
            guard let url = webView.url, url.isFileURL else { return }
            // Remember the page the user moved to, so SwiftUI doesn't load it a second time.
            loadedPath = Self.path(of: url)
            parent.onNavigate(url)
        }
    }
}
