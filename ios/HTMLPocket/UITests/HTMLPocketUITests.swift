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
        app.launchArguments = ["-resetLibrary"]
        app.launch()
    }

    /// Prints the screen's element tree with each failure, so CI logs show what was on screen.
    override func record(_ issue: XCTIssue) {
        print("UI HIERARCHY ON FAILURE (\(issue.compactDescription)):\n\(app.debugDescription)")
        super.record(issue)
    }

    private func open(_ name: String) {
        let row = app.staticTexts[name]
        XCTAssertTrue(row.waitForExistence(timeout: 10), "library row \(name)")
        row.tap()
    }

    private func waitWebText(_ text: String, timeout: TimeInterval = 10) -> Bool {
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
        let countButton = app.webViews.buttons["완료 개수 세기"]
        XCTAssertTrue(countButton.waitForExistence(timeout: 10))
        countButton.tap()
        XCTAssertTrue(waitWebText("1개 완료"), "page script ran")

        app.buttons["JavaScript 켜짐"].tap()
        XCTAssertTrue(app.buttons["JavaScript 꺼짐"].waitForExistence(timeout: 5))
        XCTAssertTrue(countButton.waitForExistence(timeout: 10))
        countButton.tap()
        XCTAssertFalse(waitWebText("1개 완료", timeout: 3), "script must not run with JavaScript off")
    }

    func testFolderLinksAndPageMenu() {
        open(portfolio)
        XCTAssertTrue(app.navigationBars["index.html"].waitForExistence(timeout: 10))
        // Styles and images from the folder loaded: the nav links come from the shared CSS page.
        let aboutLink = app.webViews.links["소개"]
        XCTAssertTrue(aboutLink.waitForExistence(timeout: 10))
        aboutLink.tap()
        XCTAssertTrue(app.navigationBars["about.html"].waitForExistence(timeout: 10), "followed link to sibling page")

        app.buttons["페이지"].tap()
        app.buttons["index.html"].tap()
        XCTAssertTrue(app.navigationBars["index.html"].waitForExistence(timeout: 10), "page menu switched page")
    }

    func testSourceViewAndFind() {
        open(todo)
        XCTAssertTrue(waitWebText("오늘 할 일"))
        app.segmentedControls.buttons["소스"].tap()
        app.buttons["찾기"].tap()
        let field = app.textFields["소스에서 찾기"]
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        field.tap()
        field.typeText("<li")
        let count = app.staticTexts.matching(NSPredicate(format: "label CONTAINS '/ ' AND label CONTAINS '줄'")).firstMatch
        XCTAssertTrue(count.waitForExistence(timeout: 5), "match counter shown")
        XCTAssertTrue(count.label.hasPrefix("1 / "), "got \(count.label)")
        app.buttons["다음"].tap()
        XCTAssertTrue(count.label.hasPrefix("2 / "), "next match, got \(count.label)")
    }

    func testZoom() {
        open(todo)
        XCTAssertTrue(app.buttons["100%로"].waitForExistence(timeout: 10))
        app.buttons["확대"].tap()
        XCTAssertEqual(app.buttons["100%로"].value as? String, "110%")
        app.buttons["100%로"].tap()
        XCTAssertEqual(app.buttons["100%로"].value as? String, "100%")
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
        XCTAssertTrue(app.navigationBars["index.html"].waitForExistence(timeout: 10))
        app.buttons["즐겨찾기"].firstMatch.tap()
        app.navigationBars.buttons["라이브러리"].tap()

        app.segmentedControls.buttons["즐겨찾기"].tap()
        XCTAssertTrue(app.staticTexts[portfolio].waitForExistence(timeout: 5), "newly starred item in favourites")
        XCTAssertTrue(app.staticTexts[todo].exists, "sample starred by default")

        app.segmentedControls.buttons["전체"].tap()
        app.staticTexts[portfolio].swipeLeft()
        app.buttons["삭제"].tap()
        XCTAssertFalse(app.staticTexts[portfolio].waitForExistence(timeout: 2), "deleted item gone")
        XCTAssertTrue(app.staticTexts[todo].exists)
    }
}
