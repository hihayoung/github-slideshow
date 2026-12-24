import XCTest

/// Presses the app's real buttons in the simulator, starting each test from a fresh
/// library holding the two samples ("예시 · 오늘 할 일.html" and "예시 · portfolio").
final class HTMLPocketUITests: XCTestCase {
    private var app: XCUIApplication!
    private let todo = "예시 · 오늘 할 일.html"
    private let portfolio = "예시 · portfolio"

    override func setUp() {
        continueAfterFailure = false
        app = XCUIApplication()
        // The tests read Korean labels, so run the app in Korean whatever the simulator language.
        app.launchArguments = ["-resetLibrary", "-AppleLanguages", "(ko)", "-AppleLocale", "ko_KR"]
        app.launch()
    }

    /// Prints the screen's element tree with each failure, so CI logs show what was on screen.
    override func record(_ issue: XCTIssue) {
        print("UI HIERARCHY ON FAILURE (\(issue.compactDescription)):\n\(app.debugDescription)")
        super.record(issue)
    }

    /// Taps a library row and waits for the viewer. The CI simulator is slow right after
    /// launch, so a tap that lands while the list is still settling is tried once more.
    private func open(_ name: String) {
        let row = app.staticTexts[name]
        XCTAssertTrue(row.waitForExistence(timeout: 20), "library row \(name)")
        let back = app.navigationBars.buttons["라이브러리"]
        for _ in 0..<2 {
            row.tap()
            if back.waitForExistence(timeout: 10) { return }
        }
        XCTFail("viewer did not open for \(name)")
    }

    private func waitWebText(_ text: String, timeout: TimeInterval = 25) -> Bool {
        app.webViews.staticTexts[text].waitForExistence(timeout: timeout)
    }

    func testSamplesAreListedAndOpen() {
        XCTAssertTrue(app.staticTexts[todo].waitForExistence(timeout: 10))
        XCTAssertTrue(app.staticTexts[portfolio].exists)
        open(todo)
        XCTAssertTrue(waitWebText("오늘 할 일"), "rendered page heading")
    }

    func testJavaScriptRunsAndCanBeTurnedOff() {
        open(todo)
        // The first web view of a run can take a while to start on the CI simulator.
        XCTAssertTrue(waitWebText("JavaScript가 실행 중이에요", timeout: 45), "page script ran on load")
        let countButton = app.webViews.buttons["완료 개수 세기"]
        XCTAssertTrue(countButton.waitForExistence(timeout: 10))
        // A tap that lands while the web view is still settling can be lost on the slow CI
        // simulator, so tap once more if needed (the button only writes the count).
        var counted = false
        for _ in 0..<2 where !counted {
            countButton.tap()
            counted = waitWebText("1개 완료", timeout: 10)
        }
        XCTAssertTrue(counted, "button click handled by page script")

        app.buttons["JavaScript 켜짐"].tap()
        XCTAssertTrue(app.buttons["JavaScript 꺼짐"].waitForExistence(timeout: 5))
        XCTAssertTrue(waitWebText("JavaScript가 꺼져 있어요"), "page reloaded without running its script")
    }

    func testFolderLinksAndPageMenu() {
        open(portfolio)
        XCTAssertTrue(app.navigationBars["index.html"].waitForExistence(timeout: 20))
        // Styles and images from the folder loaded: the nav links come from the shared CSS page.
        let aboutLink = app.webViews.links["소개"]
        XCTAssertTrue(aboutLink.waitForExistence(timeout: 45), "folder page loaded with its links")
        aboutLink.tap()
        XCTAssertTrue(app.navigationBars["about.html"].waitForExistence(timeout: 30), "followed link to sibling page")

        app.buttons["페이지"].tap()
        app.buttons["index.html"].tap()
        XCTAssertTrue(app.navigationBars["index.html"].waitForExistence(timeout: 30), "page menu switched page")
    }

    func testZipImportOpensAsFolder() {
        // Relaunch with the hook that imports a zipped copy of the portfolio sample,
        // packed inside a "my-site" folder the way Finder zips a folder.
        app.terminate()
        app.launchArguments += ["-importSampleZip"]
        app.launch()
        open("my-site")
        XCTAssertTrue(app.navigationBars["index.html"].waitForExistence(timeout: 20), "entry page found inside the zip's folder")
        XCTAssertTrue(waitWebText("안녕하세요, 김하늘입니다"), "unpacked page rendered")
        XCTAssertTrue(app.webViews.links["소개"].waitForExistence(timeout: 25), "sibling links work")
    }

    func testMarkdownRendersAsPage() {
        app.terminate()
        app.launchArguments += ["-addMarkdownSample"]
        app.launch()
        open("notes.md")
        // Headings and table cells only exist as text if the Markdown was turned into HTML.
        XCTAssertTrue(waitWebText("회의 메모"), "heading rendered")
        XCTAssertTrue(waitWebText("디자인"), "table rendered")
        // The source view still shows the Markdown as written.
        app.segmentedControls.buttons["소스"].tap()
        XCTAssertTrue(app.staticTexts.matching(NSPredicate(format: "label BEGINSWITH %@", "# 회의 메모")).firstMatch
            .waitForExistence(timeout: 10), "source shows the original Markdown")
    }

    func testEditCodeUpdatesPreview() {
        open(todo)
        app.navigationBars.buttons["더보기"].tap()
        app.buttons["코드 편집"].tap()
        let editor = app.textViews["codeEditor"]
        XCTAssertTrue(editor.waitForExistence(timeout: 10), "editor opened")
        // The editor opens focused with the caret at the start of the file.
        XCTAssertTrue(app.keyboards.firstMatch.waitForExistence(timeout: 10), "editor took keyboard focus")
        editor.typeText("<h2>EDITED-OK</h2>")
        app.buttons["저장"].tap()
        XCTAssertTrue(waitWebText("EDITED-OK", timeout: 45), "saved edit shows in the preview")
    }

    func testReopensOnLastPageAndListsRecentFirst() {
        open(portfolio)
        let aboutLink = app.webViews.links["소개"]
        XCTAssertTrue(aboutLink.waitForExistence(timeout: 45), "folder page loaded")
        aboutLink.tap()
        XCTAssertTrue(app.navigationBars["about.html"].waitForExistence(timeout: 30), "moved to about.html")

        app.navigationBars.buttons["라이브러리"].tap()
        // The portfolio was opened last, so it now sits above the starred todo sample.
        let portfolioRow = app.staticTexts[portfolio], todoRow = app.staticTexts[todo]
        XCTAssertTrue(portfolioRow.waitForExistence(timeout: 10))
        // The list re-sorts as the viewer closes, so give the move a moment.
        let deadline = Date().addingTimeInterval(10)
        while portfolioRow.frame.minY >= todoRow.frame.minY, Date() < deadline {
            RunLoop.current.run(until: Date().addingTimeInterval(0.5))
        }
        XCTAssertLessThan(portfolioRow.frame.minY, todoRow.frame.minY, "recently opened item listed first")

        open(portfolio)
        XCTAssertTrue(app.navigationBars["about.html"].waitForExistence(timeout: 30), "reopened on the page it was left on")
    }

    func testFolderExportsAsZipThatImportsBack() {
        app.terminate()
        app.launchArguments += ["-zipRoundTrip"]
        app.launch()
        // The exported ZIP holds the folder inside a top folder named after the item,
        // so importing it gives a second item of the same name with the same pages.
        let copies = app.staticTexts.matching(NSPredicate(format: "label == %@", portfolio))
        let two = expectation(for: NSPredicate(format: "count >= 2"), evaluatedWith: copies)
        XCTAssertEqual(XCTWaiter().wait(for: [two], timeout: 45), .completed, "exported zip imported as a second item")
        copies.element(boundBy: 0).tap()
        XCTAssertTrue(app.navigationBars["index.html"].waitForExistence(timeout: 30), "entry page found in the round-tripped zip")
        XCTAssertTrue(app.webViews.links["소개"].waitForExistence(timeout: 45), "pages and links survived the round trip")
    }

    func testFilesPutInDocumentsJoinTheLibrary() {
        app.terminate()
        app.launchArguments += ["-dropIntoDocuments"]
        app.launch()
        // A folder put in Documents (Files › HTML 포켓) is listed as it is, and a loose page
        // gets a folder of its own; both open like any imported item.
        XCTAssertTrue(app.staticTexts["dropped-site"].waitForExistence(timeout: 20), "folder from Files listed")
        let loose = app.staticTexts["loose.html"]
        XCTAssertTrue(loose.waitForExistence(timeout: 10), "page from Files listed")
        loose.tap()
        XCTAssertTrue(waitWebText("LOOSE-PAGE", timeout: 45), "page from Files opens")
    }

    func testSaveAsPDFOpensShareSheet() {
        open(todo)
        XCTAssertTrue(waitWebText("오늘 할 일", timeout: 45), "page loaded")
        app.buttons["더보기"].tap()
        let pdf = app.buttons["PDF로 저장"]
        XCTAssertTrue(pdf.waitForExistence(timeout: 10))
        pdf.tap()
        // The PDF is made from the page and handed to the system share sheet.
        let sheet = app.otherElements["ActivityListView"]
        let close = app.buttons["Close"]
        let shown = sheet.waitForExistence(timeout: 20) || close.waitForExistence(timeout: 5)
        XCTAssertTrue(shown, "share sheet with the PDF")
        XCTAssertFalse(app.alerts.firstMatch.exists, "no error making the PDF")
    }

    func testSourceViewAndFind() {
        open(todo)
        let source = app.segmentedControls.buttons["소스"]
        XCTAssertTrue(source.waitForExistence(timeout: 10))
        source.tap()
        app.buttons["찾기"].tap()
        let field = app.textFields["소스에서 찾기"]
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        field.tap()
        field.typeText("getElementById")  // on three separate script lines
        let count = app.staticTexts.matching(NSPredicate(format: "label CONTAINS '/ ' AND label CONTAINS '줄'")).firstMatch
        XCTAssertTrue(count.waitForExistence(timeout: 5), "match counter shown")
        XCTAssertEqual(count.label, "1 / 3줄")
        app.buttons["다음"].tap()
        XCTAssertEqual(count.label, "2 / 3줄", "next match")
    }

    private func waitValue(_ element: XCUIElement, _ value: String) -> Bool {
        let match = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", value), object: element)
        return XCTWaiter.wait(for: [match], timeout: 5) == .completed
    }

    func testZoom() {
        open(todo)
        let zoom = app.buttons["확대·축소"]
        XCTAssertTrue(zoom.waitForExistence(timeout: 10))
        zoom.tap()
        app.buttons["확대"].tap()
        app.buttons["확대"].tap()  // the menu stays open for repeated steps
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.3)).tap()
        XCTAssertTrue(waitValue(zoom, "120%"))
        zoom.tap()
        app.buttons["100%로"].tap()
        XCTAssertTrue(waitValue(zoom, "100%"))
    }

    func testPasteCodeCreatesFile() {
        XCTAssertTrue(app.staticTexts[todo].waitForExistence(timeout: 10))
        app.buttons["추가"].tap()
        app.buttons["HTML 코드 붙여넣기"].tap()
        let name = app.textFields["예: 메모.html"]
        XCTAssertTrue(name.waitForExistence(timeout: 5))
        name.tap()
        name.typeText("pasted-test")
        let editor = app.textViews.firstMatch
        editor.tap()
        editor.typeText("<h1>Hello Pocket</h1>")
        app.buttons["저장"].tap()
        XCTAssertTrue(waitWebText("Hello Pocket"), "pasted page opens")
        app.navigationBars.buttons["라이브러리"].tap()
        XCTAssertTrue(app.staticTexts["pasted-test.html"].waitForExistence(timeout: 5), "listed with .html added")
    }

    func testFavouriteFilterAndDelete() {
        open(portfolio)
        app.navigationBars.buttons["즐겨찾기"].tap()
        app.navigationBars.buttons["라이브러리"].tap()

        app.segmentedControls.buttons["즐겨찾기"].tap()
        XCTAssertTrue(app.staticTexts[portfolio].waitForExistence(timeout: 5), "newly starred item in favourites")
        XCTAssertTrue(app.staticTexts[todo].exists, "sample starred by default")

        app.segmentedControls.buttons["전체"].tap()
        app.staticTexts[portfolio].swipeLeft()
        app.buttons["삭제"].tap()
        let confirm = app.buttons["삭제하기"]
        XCTAssertTrue(confirm.waitForExistence(timeout: 5), "delete asks first")
        confirm.tap()
        XCTAssertFalse(app.staticTexts[portfolio].waitForExistence(timeout: 2), "deleted item gone")
        XCTAssertTrue(app.staticTexts[todo].exists)
    }
}
