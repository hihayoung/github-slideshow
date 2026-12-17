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

    /// The page laid out on A4 pages, as print would lay it out, saved as "<name>.pdf" in a
    /// fresh temporary folder.
    func makePDF(named name: String) throws -> URL {
        guard let webView else { throw PocketError.missing }
        let renderer = UIPrintPageRenderer()
        renderer.addPrintFormatter(webView.viewPrintFormatter(), startingAtPageAt: 0)
        let paper = CGRect(x: 0, y: 0, width: 595.2, height: 841.8)  // A4 in points
        // UIPrintPageRenderer reads its page size from these; there is no public setter.
        renderer.setValue(NSValue(cgRect: paper), forKey: "paperRect")
        renderer.setValue(NSValue(cgRect: paper.insetBy(dx: 36, dy: 36)), forKey: "printableRect")
        let data = NSMutableData()
        UIGraphicsBeginPDFContextToData(data, paper, nil)
        for index in 0..<max(1, renderer.numberOfPages) {
            UIGraphicsBeginPDFPage()
            renderer.drawPage(at: index, in: UIGraphicsGetPDFContextBounds())
        }
        UIGraphicsEndPDFContext()

        let dir = FileManager.default.temporaryDirectory
            .appendingPathComponent("pdf-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        let url = dir.appendingPathComponent(name.replacingOccurrences(of: "/", with: "-") + ".pdf")
        try data.write(to: url)
        return url
    }

    /// Opens the system print sheet for the page.
    func printPage(named name: String) {
        guard let webView else { return }
        let info = UIPrintInfo.printInfo()
        info.jobName = name
        info.outputType = .general
        let controller = UIPrintInteractionController.shared
        controller.printInfo = info
        controller.printFormatter = webView.viewPrintFormatter()
        controller.present(animated: true)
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
    /// Shows the page with its colours inverted (photos and video kept as they are),
    /// for pages that have no dark mode of their own.
    var darkPage = false
    var onNavigate: (URL) -> Void
    /// Where to scroll a page to once it has loaded (0 for the top).
    var restoreY: (URL) -> Double = { _ in 0 }
    /// Called a moment after the reader stops scrolling, with the page and its offset.
    var onScroll: (URL, Double) -> Void = { _, _ in }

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
        context.coordinator.watchScrolling(webView)
        context.coordinator.load(into: webView)
        return webView
    }

    func updateUIView(_ webView: WKWebView, context: Context) {
        let coordinator = context.coordinator
        coordinator.parent = self
        if webView.pageZoom != zoom { webView.pageZoom = zoom }
        if coordinator.appliedDark != darkPage { coordinator.applyDark(webView) }
        if coordinator.loadedPath != Coordinator.path(of: fileURL) || coordinator.loadedJS != jsEnabled {
            coordinator.load(into: webView)
        }
    }

    final class Coordinator: NSObject, WKNavigationDelegate {
        var parent: WebView
        var loadedPath: String?
        var loadedJS: Bool?
        var appliedDark: Bool?
        private var scrollWatch: NSKeyValueObservation?
        private var pendingSave: Task<Void, Never>?
        /// Saving stays off while a page loads and its old offset is put back.
        private var restoring = true

        init(_ parent: WebView) { self.parent = parent }

        /// The page on screen as the library knows it (a Markdown page as its .md file).
        private func currentPage(_ webView: WKWebView) -> URL? {
            guard let url = webView.url, url.isFileURL else { return nil }
            return MarkdownPage.sourceURL(forRendered: url) ?? url
        }

        func watchScrolling(_ webView: WKWebView) {
            scrollWatch = webView.scrollView.observe(\.contentOffset) { [weak self, weak webView] _, _ in
                Task { @MainActor in
                    guard let self, let webView, !self.restoring, let page = self.currentPage(webView) else { return }
                    let y = Double(webView.scrollView.contentOffset.y + webView.scrollView.adjustedContentInset.top)
                    self.pendingSave?.cancel()
                    self.pendingSave = Task { @MainActor [weak self] in
                        try? await Task.sleep(for: .milliseconds(600))
                        guard !Task.isCancelled else { return }
                        self?.parent.onScroll(page, y)
                    }
                }
            }
        }

        /// Adds or removes the inverting style. App scripts run even when the page's own
        /// JavaScript is off.
        func applyDark(_ webView: WKWebView) {
            let on = parent.darkPage
            appliedDark = on
            let css = "html{background:#fff;filter:invert(1) hue-rotate(180deg)}"
                + "img,video,picture,canvas,iframe,embed,object,[style*='background-image']{filter:invert(1) hue-rotate(180deg)}"
            let script = """
            (function(){var s=document.getElementById('__pocket_dark');
            if(\(on)){if(!s){s=document.createElement('style');s.id='__pocket_dark';
            s.textContent="\(css)";(document.head||document.documentElement).appendChild(s);}}
            else if(s){s.remove();}})();
            """
            webView.evaluateJavaScript(script)
        }

        static func path(of url: URL) -> String {
            url.standardizedFileURL.resolvingSymlinksInPath().path
        }

        func load(into webView: WKWebView) {
            restoring = true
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
            // Put the reader back where they left this page, once its layout has settled.
            applyDark(webView)
            let y = parent.restoreY(url)
            restoring = true
            Task { @MainActor [weak self, weak webView] in
                try? await Task.sleep(for: .milliseconds(350))
                guard let self, let webView else { return }
                if y > 0 {
                    let scroll = webView.scrollView
                    let maxY = max(0, scroll.contentSize.height - scroll.bounds.height + scroll.adjustedContentInset.bottom)
                    scroll.setContentOffset(CGPoint(x: scroll.contentOffset.x,
                                                    y: min(y, maxY) - scroll.adjustedContentInset.top), animated: false)
                }
                self.restoring = false
            }
        }
    }
}
