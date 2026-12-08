# HTML 포켓 (iOS)

아이폰·아이패드에서 내 HTML 파일을 열어 보는 뷰어 앱입니다. SwiftUI와 WKWebView로 만들었고, iOS 17 이상에서 동작합니다.

## 기능

- **열기**: `.html` 파일이나 폴더를 통째로 열 수 있습니다. 파일 앱에서 고르거나, 아이패드에서 끌어다 놓거나, 다른 앱의 "공유 → 열기"로 열면 됩니다. HTML 코드를 붙여넣어 새 파일로 만들 수도 있습니다.
- **폴더**: 폴더 안의 CSS·JS·이미지를 그대로 읽어서 보여주고, 페이지끼리 링크로 이동할 수 있습니다. 페이지 메뉴에서 바로 고를 수도 있습니다.
- **소스 보기**: 줄 번호와 문법 색상이 있고, 검색하면 찾은 줄로 이동합니다.
- **미리보기 검색**: iOS 기본 찾기 막대를 씁니다.
- **확대·축소**: 50~300%
- **JavaScript**: 켜고 끌 수 있습니다.
- **라이브러리**: 즐겨찾기, 이름 검색, 이름 바꾸기, 삭제, 소스 복사, 공유
- **원본에서 다시 불러오기**: 다른 앱에서 수정한 파일을 다시 가져옵니다.
- **링크**: 웹 주소 링크는 Safari로 엽니다.

열어 둔 파일은 앱 안(Application Support/Library)에 복사해 두므로, 원본을 옮기거나 지워도 계속 볼 수 있습니다.

## 빌드하기 (Mac 필요)

1. Xcode 15 이상과 [XcodeGen](https://github.com/yonaskolb/XcodeGen)을 설치합니다. XcodeGen은 `brew install xcodegen`으로 설치할 수 있습니다.
2. 이 폴더에서 `xcodegen`을 실행합니다. 그러면 `HTMLPocket.xcodeproj`가 생깁니다.
3. Xcode에서 엽니다. Signing & Capabilities에서 Team을 고르고, 번들 ID(`com.example.htmlpocket`)를 내 것으로 바꿉니다.
4. 시뮬레이터나 기기를 고르고 ⌘R로 실행합니다.

XcodeGen 없이 하려면 Xcode에서 iOS App(SwiftUI) 프로젝트를 새로 만든 뒤 `Sources`와 `Resources` 폴더를 끌어다 넣으세요. 그다음 `project.yml`의 `info` 항목을 Info 탭에 옮겨 적으면 됩니다.

## 구조

```
Sources/
  App/HTMLPocketApp.swift        앱 시작점
  Models/LibraryItem.swift       라이브러리 항목 (파일 / 폴더)
  Store/LibraryStore.swift       가져오기, 저장, 즐겨찾기, 다시 불러오기
  Store/SampleContent.swift      처음 실행할 때 넣는 예시 2개
  Views/LibraryView.swift        목록 + 분할 화면
  Views/ViewerView.swift         뷰어와 도구막대
  Views/WebView.swift            WKWebView 래퍼
  Views/SourceView.swift         소스 보기와 검색
  Views/PasteSheet.swift         코드 붙여넣기
  Support/SyntaxHighlighter.swift HTML 색상
Resources/Assets.xcassets        앱 아이콘, 강조색
```
