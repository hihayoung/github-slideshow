import Foundation

/// Example files put in the library on first launch, so the app opens with something to look at.
enum SampleContent {
    struct Samples {
        let todoName: String
        let todo: String
        let portfolioName: String
        let portfolio: [String: String]
    }

    /// Korean samples when the app runs in Korean, English ones otherwise.
    static var forCurrentLanguage: Samples {
        if Bundle.main.preferredLocalizations.first == "ko" {
            return Samples(todoName: "예시 · 오늘 할 일.html", todo: todo, portfolioName: "예시 · portfolio", portfolio: portfolio)
        }
        return Samples(todoName: "Sample · Today's tasks.html", todo: todoEnglish, portfolioName: "Sample · portfolio", portfolio: portfolioEnglish)
    }

    /// A Markdown page, for the Markdown test and the App Store screenshots.
    static var notesForCurrentLanguage: String {
        Bundle.main.preferredLocalizations.first == "ko" ? notes : notesEnglish
    }

    static let notes = """
    # 회의 메모

    > 12월 16일 · 제품 회의

    ## 결정한 것
    - **결정**: 출시일 확정
    - 할 일 정리
    - [ ] 앱스토어 문구 다듬기
    - [x] 아이콘 확정

    ## 담당
    | 항목 | 담당 | 상태 |
    |---|---|---|
    | 디자인 | 하늘 | 완료 |
    | 개발 | 바다 | 진행 중 |
    | 출시 | 산 | 예정 |

    ```swift
    let release = "다음 주 화요일"
    ```
    """

    static let notesEnglish = """
    # Meeting notes

    > December 16 · Product meeting

    ## Decisions
    - **Decided**: launch date set
    - Tidy up the to-do list
    - [ ] Polish the App Store text
    - [x] Final icon

    ## Owners
    | Item | Owner | Status |
    |---|---|---|
    | Design | Sky | Done |
    | Build | Sea | In progress |
    | Launch | Hill | Planned |

    ```swift
    let release = "next Tuesday"
    ```
    """

    static let todo = """
    <!DOCTYPE html>
    <html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>오늘 할 일</title>
    <style>
    body{font-family:-apple-system,system-ui,sans-serif;background:#fff4e6;margin:0;padding:32px 20px;color:#2b1d0e}
    .card{max-width:420px;margin:auto;background:#fff;border-radius:18px;padding:24px;box-shadow:0 10px 0 #f2c48d}
    h1{margin:0 0 6px;font-size:28px}p{color:#8a6a45;margin:0 0 16px}
    ul{padding:0;margin:0 0 16px}li{padding:12px 0;border-bottom:1px dashed #f0d9bb;list-style:none}
    li.done{text-decoration:line-through;color:#b9a184}
    .js{margin:16px 0 0;font-size:14px;color:#8a6a45}
    button{background:#e8590c;color:#fff;border:0;border-radius:10px;padding:10px 16px;font-size:16px}
    </style></head>
    <body><div class="card"><h1>오늘 할 일</h1><p>항목을 누르면 완료로 표시돼요. JavaScript를 끄면 동작하지 않아요.</p>
    <ul id="list"><li>장보기 목록 정리</li><li>디자인 시안 확인</li><li class="done">운동 30분</li></ul>
    <button id="count">완료 개수 세기</button> <span id="out"></span>
    <p id="js" class="js">JavaScript가 꺼져 있어요</p></div>
    <script>
    document.getElementById('js').textContent='JavaScript가 실행 중이에요';
    document.getElementById('list').onclick=e=>{if(e.target.tagName==='LI')e.target.classList.toggle('done')};
    document.getElementById('count').onclick=()=>{document.getElementById('out').textContent=document.querySelectorAll('.done').length+'개 완료'};
    </script>
    </body></html>
    """

    static let portfolio: [String: String] = [
        "index.html": """
        <!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>포트폴리오</title><link rel="stylesheet" href="css/style.css"></head>
        <body><header><img src="img/logo.svg" alt="" width="48"><nav><a href="index.html">홈</a> <a href="about.html">소개</a></nav></header>
        <main><h1>안녕하세요, 김하늘입니다</h1><p>브랜드와 웹을 만드는 디자이너예요. 위의 <b>소개</b>를 누르면 같은 폴더의 다른 페이지로 넘어가요.</p>
        <div class="grid"><div>브랜딩</div><div>웹사이트</div><div>포스터</div></div></main></body></html>
        """,
        "about.html": """
        <!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>소개</title><link rel="stylesheet" href="css/style.css"></head>
        <body><header><img src="img/logo.svg" alt="" width="48"><nav><a href="index.html">홈</a> <a href="about.html">소개</a></nav></header>
        <main><h1>소개</h1><p>서울에서 일하는 6년 차 디자이너. 연락은 hello@example.com</p><p><a href="index.html">← 홈으로</a></p></main></body></html>
        """,
        "css/style.css": """
        body{margin:0;font-family:-apple-system,system-ui,sans-serif;background:#eef6ff;color:#0d2140}
        header{display:flex;justify-content:space-between;align-items:center;padding:16px 24px;background:#0d2140}
        nav a{color:#fff;margin-left:16px;text-decoration:none;font-weight:600}
        main{padding:32px 24px;max-width:640px}h1{font-size:34px;margin:0 0 12px}
        .grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:24px}
        .grid div{background:url(../img/dots.svg) #2f7cf6;color:#fff;border-radius:14px;padding:40px 8px;text-align:center;font-weight:700}
        """,
        "img/logo.svg": """
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><circle cx="24" cy="24" r="22" fill="#2f7cf6"/><path d="M14 30l10-14 10 14z" fill="#fff"/></svg>
        """,
        "img/dots.svg": """
        <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><circle cx="4" cy="4" r="1.6" fill="rgba(255,255,255,.35)"/></svg>
        """,
    ]

    static let todoEnglish = """
    <!DOCTYPE html>
    <html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Today's tasks</title>
    <style>
    body{font-family:-apple-system,system-ui,sans-serif;background:#fff4e6;margin:0;padding:32px 20px;color:#2b1d0e}
    .card{max-width:420px;margin:auto;background:#fff;border-radius:18px;padding:24px;box-shadow:0 10px 0 #f2c48d}
    h1{margin:0 0 6px;font-size:28px}p{color:#8a6a45;margin:0 0 16px}
    ul{padding:0;margin:0 0 16px}li{padding:12px 0;border-bottom:1px dashed #f0d9bb;list-style:none}
    li.done{text-decoration:line-through;color:#b9a184}
    .js{margin:16px 0 0;font-size:14px;color:#8a6a45}
    button{background:#e8590c;color:#fff;border:0;border-radius:10px;padding:10px 16px;font-size:16px}
    </style></head>
    <body><div class="card"><h1>Today's tasks</h1><p>Tap an item to mark it done. This needs JavaScript.</p>
    <ul id="list"><li>Sort the shopping list</li><li>Review the design drafts</li><li class="done">30 minutes of exercise</li></ul>
    <button id="count">Count done</button> <span id="out"></span>
    <p id="js" class="js">JavaScript is off</p></div>
    <script>
    document.getElementById('js').textContent='JavaScript is running';
    document.getElementById('list').onclick=e=>{if(e.target.tagName==='LI')e.target.classList.toggle('done')};
    document.getElementById('count').onclick=()=>{document.getElementById('out').textContent=document.querySelectorAll('.done').length+' done'};
    </script>
    </body></html>
    """

    static let portfolioEnglish: [String: String] = [
        "index.html": """
        <!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Portfolio</title><link rel="stylesheet" href="css/style.css"></head>
        <body><header><img src="img/logo.svg" alt="" width="48"><nav><a href="index.html">Home</a> <a href="about.html">About</a></nav></header>
        <main><h1>Hi, I'm Sky Kim</h1><p>I design brands and websites. Tap <b>About</b> above to go to another page in the same folder.</p>
        <div class="grid"><div>Branding</div><div>Web</div><div>Posters</div></div></main></body></html>
        """,
        "about.html": """
        <!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>About</title><link rel="stylesheet" href="css/style.css"></head>
        <body><header><img src="img/logo.svg" alt="" width="48"><nav><a href="index.html">Home</a> <a href="about.html">About</a></nav></header>
        <main><h1>About</h1><p>A designer in Seoul, six years in. Say hello at hello@example.com</p><p><a href="index.html">← Home</a></p></main></body></html>
        """,
        "css/style.css": portfolio["css/style.css"]!,
        "img/logo.svg": portfolio["img/logo.svg"]!,
        "img/dots.svg": portfolio["img/dots.svg"]!,
    ]
}
