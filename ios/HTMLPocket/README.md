# HTML 포켓 (iOS)

아이폰·아이패드에서 내 HTML 파일을 열어 보는 뷰어 앱입니다. SwiftUI와 WKWebView로 만들었고, iOS 17 이상에서 동작합니다.

## 기능

- **열기**: `.html`·`.md` 파일, 폴더, ZIP 파일을 열 수 있습니다. ZIP은 압축을 풀어 폴더처럼 보여 주고, Markdown은 읽기 좋은 문서로 바꿔 보여 줍니다. 파일 앱에서 고르거나, 아이패드에서 끌어다 놓거나, 다른 앱의 "공유 → 열기"로 열면 됩니다. HTML 코드를 붙여넣어 새 파일로 만들 수도 있습니다.
- **페이지 어둡게 보기**: 더보기 메뉴의 스위치로, 다크 모드가 없는 페이지도 색을 뒤집어 어둡게 보여 줍니다. 사진·영상은 원래 색을 유지합니다.
- **PDF·인쇄**: 더보기 → "PDF로 저장"은 보고 있는 페이지를 A4 PDF로 만들어 공유 시트로 넘기고(파일 앱에 저장, AirDrop 등), "인쇄"는 시스템 인쇄 화면을 엽니다. 미리보기에서만 쓸 수 있습니다.
- **새 창** (아이패드): 목록에서 항목을 길게 눌러 "새 창에서 열기"를 고르면 그 페이지가 창 하나로 따로 열려, Split View나 스테이지 매니저로 두 페이지를 나란히 볼 수 있습니다.
- **키보드 단축키** (아이패드 + 키보드, ⌘를 누르고 있으면 목록이 보입니다): ⌘O 열기, ⇧⌘V 코드 붙여넣기, ⌘F 찾기, ⌘E 코드 편집, ⌥⌘U 미리보기·소스 전환, ⌘= / ⌘- / ⌘0 확대·축소·100%, ⌘D 즐겨찾기, ⌘P 인쇄, ⇧⌘J JavaScript 켜기·끄기
- **파일 앱**: 라이브러리는 파일 앱의 "나의 iPhone › HTML 포켓"에 항목마다 폴더 하나로 보입니다. 그곳에 폴더나 `.html`·`.md` 파일, ZIP을 넣으면 앱으로 돌아올 때 목록에 추가되고, 그곳에서 고친 내용은 다음에 열 때 반영됩니다. 그곳에서 폴더를 지우면 목록에서도 빠집니다. 낱개 페이지는 같은 이름의 폴더로 옮겨지고, ZIP은 폴더로 풀린 뒤 지워집니다.
- **편집**: 더보기 → 코드 편집에서 페이지 코드를 고치고 저장하면 미리보기에 바로 반영됩니다. 앱의 사본(파일 앱의 HTML 포켓 폴더)만 바뀌고 원본 파일은 그대로입니다 (원본에서 다시 불러오면 고친 내용은 사라집니다).
- **이어보기**: 목록은 최근에 연 순서로 정렬되고, 파일을 다시 열면 마지막으로 보던 페이지와 스크롤 위치로 돌아갑니다.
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

XcodeGen 없이 하려면 Xcode에서 iOS App(SwiftUI) 프로젝트를 새로 만든 뒤 `Sources`와 `Resources` 폴더를 끌어다 넣으세요. 그다음 `project.yml`의 `info` 항목을 Info 탭에 옮겨 적으면 됩니다. ZIP을 풀 때 쓰는 [ZIPFoundation](https://github.com/weichsel/ZIPFoundation) 패키지(0.9.19, MIT)와 Markdown을 바꾸는 [swift-markdown](https://github.com/swiftlang/swift-markdown) 패키지(0.6.0, Apache 2.0)도 File → Add Package Dependencies로 추가해야 합니다.

## TestFlight에 올리기 (자동)

`.github/workflows/testflight.yml`은 서명, 빌드, App Store Connect 업로드를 한 번에 합니다. GitHub에서 직접 실행할 때만 돌아가고, 평소 push로는 Apple에 아무것도 보내지 않습니다. 아래 준비는 처음 한 번만 하면 됩니다.

1. **Apple Developer Program 가입** (연 $99): https://developer.apple.com/programs/
2. **번들 ID 만들기**: developer.apple.com → Certificates, IDs & Profiles → Identifiers → + → App IDs. 예: `com.내이름.htmlpocket`
3. **앱 만들기**: App Store Connect → 앱 → + → 신규 앱. 플랫폼은 iOS, 이름은 `HTML 포켓`, 기본 언어는 한국어, 번들 ID는 2번에서 만든 것을 고릅니다. SKU는 아무 값이나 넣으면 됩니다(예: `htmlpocket`).
4. **API 키 만들기**: App Store Connect → 사용자 및 액세스 → 통합 → App Store Connect API → 팀 키 → +. 역할은 **관리자(Admin)**로 합니다. 클라우드 서명에 필요합니다.
   - `.p8` 파일은 **한 번만** 내려받을 수 있으니 잘 보관하세요.
   - 같은 화면의 **키 ID**와 **발급자 ID(Issuer ID)**를 적어 둡니다.
5. **GitHub에 넣기**: 저장소 Settings → Secrets and variables → Actions
   - Secrets 탭 → New repository secret
     - `ASC_KEY_ID`: 키 ID
     - `ASC_ISSUER_ID`: 발급자 ID
     - `ASC_KEY_P8`: `.p8` 파일을 텍스트 편집기로 열어 `-----BEGIN PRIVATE KEY-----`부터 끝까지 전부 붙여 넣기
   - Variables 탭 → New repository variable
     - `APPLE_TEAM_ID`: developer.apple.com → Account → Membership details의 Team ID (10자리)
     - `APP_BUNDLE_ID`: 2번의 번들 ID
6. **실행**: 이 워크플로가 `main` 브랜치에 합쳐진 뒤에 Actions 탭 → Upload to TestFlight → Run workflow. 빌드 번호는 실행 번호로 자동으로 올라갑니다.
7. 10~30분쯤 지나면 App Store Connect의 TestFlight 탭에 빌드가 보입니다. 내 아이폰의 TestFlight 앱으로 설치해 확인한 뒤, 앱스토어 탭에서 `AppStore/listing.md`의 문구와 `screenshots/appstore/`의 스크린샷을 넣고 심사를 제출하세요.

키 파일(.p8)과 각 ID는 GitHub Secrets에만 넣고, 채팅이나 코드에는 붙여 넣지 마세요.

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
